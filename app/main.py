"""Live API: Telco churn model (logistic regression exported from pipeline.py)."""
import csv
import io
import json
import math
import os

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from pydantic import BaseModel

from . import aggregates
from . import scenarios
from . import audit
from . import errors
from . import demo_page
from . import limits
from . import hardening
from . import observability as obs
from . import status_page as status_page_mod
from .ui import PAGE

_PAYLOAD = {"data": None}


def payload():
    """Every figure here is a query over the customer and model tables; no file is read."""
    if _PAYLOAD["data"] is None:
        if not aggregates.enabled():
            raise HTTPException(503, "database not configured")
        aggregates.ensure_seeded()
        _PAYLOAD["data"] = aggregates.load()
    return _PAYLOAD["data"]


def model():
    return payload()["model"]


def held_out():
    return payload()["test"]

app = FastAPI(title="Telco churn", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app)
app.add_middleware(obs.AccessLog)


def pick_section(data, section):
    """?section= returns one part of the summary instead of the whole payload."""
    if not section:
        return data
    if section not in data:
        from fastapi import HTTPException
        raise HTTPException(400, "unknown section; available: " + ", ".join(sorted(data)))
    return {section: data[section]}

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
    M = model()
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
    for p, y, mc in held_out():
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


def _db_check():
    """The one dependency this deployment has: the database behind the visitor features."""
    if not scenarios.enabled():
        raise RuntimeError("DATABASE_URL is not set")
    scenarios.init()
    aggregates.ensure_seeded()


def _health_facts():
    try:
        data = payload()
        return {("customers", data["n"]), ("churn_rate", data["churn_rate"])}
    except Exception:
        return {("customers", None)}


@app.get("/api/health")
def health():
    body, code = obs.health_answer("telco-churn", _db_check, _health_facts())
    return JSONResponse(body, status_code=code)


@app.get("/api/ops/status")
def ops_status():
    return obs.status_answer("telco-churn", _db_check, errors_count=errors.count_24h)


CORS_ORIGIN = "https://moamen-altanahy.github.io"


@app.get("/status.json")
def status_json():
    """The same numbers the status page shows, as JSON.

    The portfolio reads this at request time, so the numbers cannot drift from the run that
    produced them. It is public and carries no secret; the browser only needs the origin allowed.
    """
    # No database call here on purpose: this file is read on every portfolio page view, and its
    # numbers are the CI record committed in status.json, not a live query. A reader who wants the
    # live check can ask /api/health, which is where it belongs.
    record = obs.ci_status()
    # The record itself at the top level, so a reader that opens this URL finds coverage, load and
    # staging where the file puts them instead of behind an extra key. "ci" stays as the same
    # object for anything already reading it that way.
    body = dict(record)
    body["app"] = "telco-churn"
    body["ci"] = record
    body["live"] = {"note": "served from the committed CI record; /api/health runs the live check"}
    return JSONResponse(body, headers={"Access-Control-Allow-Origin": CORS_ORIGIN, "Vary": "Origin"})



def _scalar(sql: str):
    """One number out of the database, for the status page's evidence rows."""
    with __import__("psycopg").connect(os.environ["DATABASE_URL"]) as conn:
        row = conn.execute(sql).fetchone()
    return int(row[0]) if row else None


class ErrorReport(BaseModel):
    message: str | None = None
    stack: str | None = None
    url: str | None = None
    requestId: str | None = None


@app.get("/api/errors/summary")
def errors_summary():
    """How many errors arrived in the last day, read from the database."""
    try:
        return {"count": errors.count_24h()}
    except Exception:  # noqa: BLE001 - the answer says the count is unavailable
        return {"count": None}


@app.post("/api/errors")
def report_error(body: ErrorReport, request: Request):
    """A browser error report. Stored in this project's own database, not a third party."""
    if not body.message:
        raise HTTPException(400, "message is required")
    try:
        errors.record(body.message, body.stack, body.url, request.headers.get("user-agent"), body.requestId)
    except Exception:  # noqa: BLE001 - a failed report must not fail the page that sent it
        return JSONResponse({"stored": False}, status_code=202)
    return JSONResponse({"stored": True}, status_code=202)

@app.get("/api/limits")
def api_limits():
    """The limits the app enforces: from the database when it is seeded, from configuration otherwise."""
    return limits.all()


STATUS_CFG = {
    "name_en": "Customer Churn Analysis: Telco",
    "name_ar": "تحليل فقدان العملاء",
    "repo": "https://github.com/moamen-altanahy/telco-churn-prediction",
    "live": "https://telco-churn-prediction-gules.vercel.app",
    "staging": os.environ.get("STAGING_URL", ""),
    "data_path": "/api/summary",
    "cache_text": "cache: the aggregate payload is loaded once per process and reused by every request",
    "audit_text": "admin key on the scenarios write route, write rate limit",
    "index_query": lambda: _scalar("select count(*) from pg_indexes where schemaname = 'public'"),
    "errors_query": lambda: errors.count_24h(),
    "db_check": _db_check,
    "seed_query": lambda: __import__("psycopg").connect(os.environ["DATABASE_URL"]).execute(
        "select (select count(*) from campaign_scenarios)::int + (select count(*) from telco_customer)::int").fetchone()[0],
}


@app.get("/status", response_class=HTMLResponse)
def status_page():
    return HTMLResponse(status_page_mod.render(STATUS_CFG))


@app.get("/demo", response_class=HTMLResponse)
def demo_page_route():
    return HTMLResponse(demo_page.render(STATUS_CFG))

@app.get("/demo/video")
def demo_video():
    """The walkthrough recording that lives in this repo, served by the app itself.

    The deployment's static output is not served, so the app has to answer the route; the file is
    put in the build by includeFiles in vercel.json.
    """
    from pathlib import Path

    from fastapi.responses import FileResponse

    recording = Path(__file__).resolve().parents[1] / "docs" / "walkthrough-video.mp4"
    if not recording.exists():
        raise HTTPException(status_code=404, detail="the recording is not in this build")
    return FileResponse(str(recording), media_type="video/mp4",
                        headers={"Cache-Control": "public, max-age=300"})



@app.get("/api/summary")
def summary(section: str = ""):
    data = payload()
    M = data["model"]
    out = {"drivers": sorted([{"feature": f["name"], "weight": round(f["std_w"], 4)} for f in M["features"]],
                             key=lambda d: -abs(d["weight"]))[:10],
           "contract": data["eda"]["Contract"], "tenure_band": data["eda"]["tenure_band"], "levels": M["levels"]}
    return pick_section(out, section)


@app.get("/api/predict")
async def predict(request: Request):
    q = dict(request.query_params)
    M = model()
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
    r["held_out_customers"] = len(held_out())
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
    rows = sorted(held_out(), key=lambda r: -r[0])
    return _csv("held_out_risk_list.csv", ["churn_probability", "churned", "monthly_charge"],
                [[r[0], r[1], r[2]] for r in rows])


class ScenarioIn(BaseModel):
    name: str
    threshold: float
    cost: float
    success: float
    months: float = 12


def _with_metrics(row):
    r = campaign_calc(row["threshold"], row["offer_cost"], row["success_pct"], row["months"])
    out = dict(row)
    out["net"] = r["net"]
    out["revenue_kept"] = r["revenue_kept"]
    out["offer_cost_total"] = r["offer_cost"]
    out["contacted"] = r["contacted"]
    return out


@app.get("/api/audit")
def get_audit(request: Request):
    if not audit.is_admin(request):
        raise HTTPException(401, "audit log is admin only (X-Admin-Key)")
    return {"entries": audit.entries()}


@app.get("/api/audit/summary")
def get_audit_summary():
    """Public and redacted: every write is recorded, and here is the last one.

    The full log stays behind the admin key; this is the part a stranger can check without it.
    """
    return audit.summary()


@app.get("/api/scenarios")
def get_scenarios():
    if not scenarios.enabled():
        raise HTTPException(503, "database not configured")
    return {"scenarios": [_with_metrics(r) for r in scenarios.list_scenarios()]}


@app.post("/api/scenarios", status_code=201)
def post_scenario(sc: ScenarioIn, request: Request):
    allowed, retry = _WRITE_LIMITER.allow(hardening.client_ip(request))
    if not allowed:
        raise HTTPException(429, "Too many scenarios from this address; try again in %d seconds" % retry,
                            headers={"Retry-After": str(retry),
                                     "X-RateLimit-Limit": str(_WRITE_LIMITER.limit),
                                     "X-RateLimit-Remaining": "0"})
    if not scenarios.enabled():
        raise HTTPException(503, "database not configured")
    name = " ".join(sc.name.split())
    if len(name) < 2 or len(name) > 60:
        raise HTTPException(400, "name must be 2 to 60 characters")
    if not (0.05 <= sc.threshold <= 0.95):
        raise HTTPException(400, "threshold must be between 0.05 and 0.95")
    if not (1 <= sc.cost <= 1000):
        raise HTTPException(400, "offer cost must be between 1 and 1000")
    if not (1 <= sc.success <= 100):
        raise HTTPException(400, "success rate must be between 1 and 100")
    if not (1 <= sc.months <= 60):
        raise HTTPException(400, "months must be between 1 and 60")
    row = scenarios.add_scenario(name, round(sc.threshold, 2), round(sc.cost, 2), round(sc.success, 1), round(sc.months, 1))
    if row is None:
        raise HTTPException(429, "scenario limit reached")
    audit.record(request, "create", "scenario", row.get("id"), {"name": name, "threshold": row.get("threshold")})
    return _with_metrics(row)
