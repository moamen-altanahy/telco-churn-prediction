"""Live API: Telco churn model (logistic regression exported from pipeline.py)."""
import csv
import io
import json
import math
import os

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, Response

from .ui import PAGE

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "summary.json")
with open(DATA, encoding="utf-8") as fh:
    S = json.load(fh)
M = S["model"]
TEST = S["test"]

app = FastAPI(title="Telco churn", docs_url="/docs", redoc_url=None)

def _csv(name, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=" + name})


def sig(z):
    return 1.0 / (1.0 + math.exp(-z))


def score(c):
    z = M["intercept"]
    parts = []
    for f in M["features"]:
        if f["level"] is None:
            x = float(c.get(f["col"], f["mu"]))
        else:
            x = 1.0 if c.get(f["col"]) == f["level"] else 0.0
        z += f["w"] * x
        parts.append({"feature": f["name"], "effect": round(f["w"] * (x - f["mu"]), 4)})
    parts.sort(key=lambda p: -abs(p["effect"]))
    return sig(z), parts[:5]


def campaign_calc(t, cost, succ, months):
    fl = tp = fn = 0
    gain = 0.0
    for p, y, mc in TEST:
        if p >= t:
            fl += 1
            if y:
                tp += 1
                gain += succ / 100.0 * mc * months
        elif y:
            fn += 1
    return {"threshold": t, "contacted": fl, "churners_reached": tp, "churners_missed": fn,
            "revenue_kept": round(gain, 2), "offer_cost": round(fl * cost, 2), "net": round(gain - fl * cost, 2)}


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


@app.get("/api/health")
def health():
    return {"ok": True, "customers": S["n"], "churn_rate": S["churn_rate"], "dataset": "IBM Telco Customer Churn"}


@app.get("/api/summary")
def summary():
    return {"n": S["n"], "churn_rate": S["churn_rate"], "churned": S["churned"], "models": S["models"],
            "drivers": sorted([{"feature": f["name"], "weight": round(f["std_w"], 4)} for f in M["features"]],
                              key=lambda d: -abs(d["weight"]))[:10],
            "contract": S["eda"]["Contract"], "tenure_band": S["eda"]["tenure_band"], "levels": M["levels"]}


@app.get("/api/predict")
async def predict(request: Request):
    q = dict(request.query_params)
    c = {"tenure": q.get("tenure", 12), "MonthlyCharges": q.get("MonthlyCharges", 70)}
    for k in M["cat"]:
        c[k] = q.get(k, M["levels"][k][0])
    p, parts = score(c)
    return {"probability": round(p, 4), "risk": "high" if p >= 0.5 else ("medium" if p >= 0.25 else "low"),
            "top_effects": parts, "input": c}


@app.get("/api/campaign")
def campaign(threshold: float = Query(default=0.5), cost: float = Query(default=20), success: float = Query(default=30),
             months: float = Query(default=12)):
    r = campaign_calc(threshold, cost, success, months)
    best = max((campaign_calc(i / 100.0, cost, success, months) for i in range(5, 96, 5)), key=lambda x: x["net"])
    r["best_threshold"] = best["threshold"]
    r["assumptions"] = {"offer_cost": cost, "success_pct": success, "months_kept": months}
    r["held_out_customers"] = len(TEST)
    return r


@app.get("/api/campaign.csv")
def campaign_csv(cost: float = Query(default=20), success: float = Query(default=30), months: float = Query(default=12)):
    rows = []
    for i in range(5, 96, 5):
        r = campaign_calc(i / 100.0, cost, success, months)
        rows.append([r["threshold"], r["contacted"], r["churners_reached"], r["churners_missed"], r["revenue_kept"], r["offer_cost"], r["net"]])
    return _csv("campaign.csv", ["threshold", "contacted", "churners_reached", "churners_missed", "revenue_kept", "offer_cost", "net_benefit"], rows)


@app.get("/api/customers.csv")
def customers_csv():
    rows = sorted(TEST, key=lambda r: -r[0])
    return _csv("held_out_risk_list.csv", ["churn_probability", "churned", "monthly_charge"],
                [[r[0], r[1], r[2]] for r in rows])
