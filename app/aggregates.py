"""Churn figures, served from Postgres.

The customer table is the raw dataset (data/Telco-Customer-Churn.csv) loaded once;
the model artifacts the pipeline exported (per-customer scores, held-out
predictions, ROC points, confusion matrix, coefficients) are rows too.  Every
number the API returns is a query over those tables - data/summary.json is only
the seed for the model side.
"""
import csv
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "Telco-Customer-Churn.csv")
ARTIFACT = os.path.join(ROOT, "data", "summary.json")

TABLES = (
    "telco_customer",
    "telco_score",
    "telco_test",
    "telco_roc",
    "telco_confusion",
    "telco_model",
    "telco_coef",
    "telco_meta",
)

DDL = (
    """CREATE TABLE IF NOT EXISTS telco_customer (
        row_no INTEGER PRIMARY KEY,
        customer_id TEXT NOT NULL UNIQUE,
        gender TEXT NOT NULL,
        senior_citizen INTEGER NOT NULL,
        partner TEXT NOT NULL,
        dependents TEXT NOT NULL,
        tenure INTEGER NOT NULL,
        phone_service TEXT NOT NULL,
        multiple_lines TEXT NOT NULL,
        internet_service TEXT NOT NULL,
        online_security TEXT NOT NULL,
        online_backup TEXT NOT NULL,
        device_protection TEXT NOT NULL,
        tech_support TEXT NOT NULL,
        streaming_tv TEXT NOT NULL,
        streaming_movies TEXT NOT NULL,
        contract TEXT NOT NULL,
        paperless_billing TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        monthly_charges NUMERIC(10,2) NOT NULL,
        total_charges NUMERIC(12,2),
        churn INTEGER NOT NULL,
        held_out INTEGER NOT NULL DEFAULT 0)""",
    """CREATE TABLE IF NOT EXISTS telco_score (
        customer_id TEXT PRIMARY KEY,
        churn_prob NUMERIC(8,4) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telco_test (
        row_no INTEGER PRIMARY KEY,
        prob NUMERIC(8,4) NOT NULL,
        actual INTEGER NOT NULL,
        monthly_charge NUMERIC(10,2) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telco_roc (
        rank INTEGER PRIMARY KEY,
        fpr NUMERIC(8,4) NOT NULL,
        tpr NUMERIC(8,4) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telco_confusion (
        actual INTEGER NOT NULL,
        predicted INTEGER NOT NULL,
        n INTEGER NOT NULL,
        PRIMARY KEY (actual, predicted))""",
    """CREATE TABLE IF NOT EXISTS telco_model (
        name TEXT PRIMARY KEY,
        auc NUMERIC(6,4) NOT NULL,
        accuracy NUMERIC(6,4) NOT NULL,
        precision NUMERIC(6,4) NOT NULL,
        recall NUMERIC(6,4) NOT NULL,
        f1 NUMERIC(6,4) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telco_coef (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        col TEXT NOT NULL,
        level TEXT,
        w DOUBLE PRECISION NOT NULL,
        std_w DOUBLE PRECISION NOT NULL,
        mu DOUBLE PRECISION NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telco_meta (
        key TEXT PRIMARY KEY,
        value JSONB NOT NULL)""",
)

CSV_COLUMNS = (
    ("customerID", "customer_id", "text"),
    ("gender", "gender", "text"),
    ("SeniorCitizen", "senior_citizen", "int"),
    ("Partner", "partner", "text"),
    ("Dependents", "dependents", "text"),
    ("tenure", "tenure", "int"),
    ("PhoneService", "phone_service", "text"),
    ("MultipleLines", "multiple_lines", "text"),
    ("InternetService", "internet_service", "text"),
    ("OnlineSecurity", "online_security", "text"),
    ("OnlineBackup", "online_backup", "text"),
    ("DeviceProtection", "device_protection", "text"),
    ("TechSupport", "tech_support", "text"),
    ("StreamingTV", "streaming_tv", "text"),
    ("StreamingMovies", "streaming_movies", "text"),
    ("Contract", "contract", "text"),
    ("PaperlessBilling", "paperless_billing", "text"),
    ("PaymentMethod", "payment_method", "text"),
    ("MonthlyCharges", "monthly_charges", "num"),
    ("TotalCharges", "total_charges", "num_null"),
    ("Churn", "churn", "yesno"),
)

_ready = False


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            for stmt in DDL:
                con.execute(stmt)
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def is_seeded():
    init()

    def run():
        con = _connect()
        try:
            return con.execute("SELECT count(*)::int AS n FROM telco_customer").fetchone()["n"] > 0
        finally:
            con.close()

    return _retry(run)


def _csv_rows():
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as fh:
        for i, raw in enumerate(csv.DictReader(fh), start=1):
            out = [i]
            for src, _col, kind in CSV_COLUMNS:
                value = raw[src]
                if kind == "int":
                    out.append(int(value))
                elif kind == "num":
                    out.append(float(value))
                elif kind == "num_null":
                    # eleven customers have a blank TotalCharges (they are new); keep them null
                    out.append(float(value) if value.strip() else None)
                elif kind == "yesno":
                    out.append(1 if value.strip().lower() == "yes" else 0)
                else:
                    out.append(value)
            rows.append(tuple(out))
    return rows


def _build_rows():
    artifact = json.load(open(ARTIFACT, encoding="utf-8"))
    customers = _csv_rows()
    scores = [(r[0], r[4]) for r in artifact["customers"]]
    held_out = [(1 if r[6] else 0, r[0]) for r in artifact["customers"]]
    test = [(i, r[0], r[1], r[2]) for i, r in enumerate(artifact["test"], start=1)]
    roc = [(i, p[0], p[1]) for i, p in enumerate(artifact["roc"], start=1)]
    confusion = [(a, p, n) for a, row in enumerate(artifact["confusion_05"]) for p, n in enumerate(row)]
    models = [(name, m["auc"], m["accuracy"], m["precision"], m["recall"], m["f1"])
              for name, m in artifact["models"].items()]
    coefs = [(f["name"], f["col"], f["level"], f["w"], f["std_w"], f["mu"]) for f in artifact["model"]["features"]]
    meta = {
        "intercept": artifact["model"]["intercept"],
        "levels": artifact["model"]["levels"],
        "cat": artifact["model"]["cat"],
        "num": artifact["model"]["num"],
        "baseline_accuracy": artifact["baseline_accuracy"],
        "test_size": artifact["test_size"],
    }
    return {"customers": customers, "scores": scores, "held_out": held_out, "test": test, "roc": roc,
            "confusion": confusion, "models": models, "coefs": coefs}, meta


def _seed_into(con, rows, meta):
    cols = ", ".join(["row_no"] + [c for _s, c, _k in CSV_COLUMNS] + ["held_out"])
    marks = ",".join(["%s"] * (len(CSV_COLUMNS) + 2))
    with con.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(TABLES))
        # held_out starts at 0; the artifact below marks the rows the model was scored blind on
        cur.executemany("INSERT INTO telco_customer (" + cols + ") VALUES (" + marks + ")",
                        [tuple(list(r) + [0]) for r in rows["customers"]])
        cur.executemany("INSERT INTO telco_score (customer_id, churn_prob) VALUES (%s,%s)", rows["scores"])
        cur.executemany("UPDATE telco_customer SET held_out = %s WHERE customer_id = %s", rows["held_out"])
        cur.executemany("INSERT INTO telco_test (row_no, prob, actual, monthly_charge) VALUES (%s,%s,%s,%s)",
                        rows["test"])
        cur.executemany("INSERT INTO telco_roc (rank, fpr, tpr) VALUES (%s,%s,%s)", rows["roc"])
        cur.executemany("INSERT INTO telco_confusion (actual, predicted, n) VALUES (%s,%s,%s)", rows["confusion"])
        cur.executemany("INSERT INTO telco_model (name, auc, accuracy, precision, recall, f1) VALUES (%s,%s,%s,%s,%s,%s)",
                        rows["models"])
        cur.executemany("INSERT INTO telco_coef (name, col, level, w, std_w, mu) VALUES (%s,%s,%s,%s,%s,%s)",
                        rows["coefs"])
        cur.executemany("INSERT INTO telco_meta (key, value) VALUES (%s, %s::jsonb)",
                        [(k, json.dumps(v)) for k, v in meta.items()])


def seed():
    init()
    rows, meta = _build_rows()

    def run():
        con = _connect()
        try:
            _seed_into(con, rows, meta)
            con.commit()
        finally:
            con.close()

    _retry(run)
    return {k: len(v) for k, v in rows.items()}


def ensure_seeded():
    """A fresh database fills itself once, under a lock so two cold starts cannot race."""
    if is_seeded():
        return False
    rows, meta = _build_rows()

    def run():
        con = _connect()
        try:
            con.execute("SELECT pg_advisory_lock(%s)", (918273646,))
            try:
                if con.execute("SELECT count(*)::int AS n FROM telco_customer").fetchone()["n"]:
                    return False
                _seed_into(con, rows, meta)
                con.commit()
                return True
            finally:
                con.execute("SELECT pg_advisory_unlock(%s)", (918273646,))
                con.commit()
        finally:
            con.close()

    return _retry(run)


def _rows(con, sql, args=None):
    with con.cursor() as cur:
        cur.execute(sql, args or ())
        return cur.fetchall()


def _num(value, digits):
    return None if value is None else round(float(value), digits)


def load():
    init()

    def run():
        con = _connect()
        try:
            return _build(con)
        finally:
            con.close()

    return _retry(run)


EDA_DIMENSIONS = (
    ("Contract", "contract"),
    ("InternetService", "internet_service"),
    ("PaymentMethod", "payment_method"),
    ("TechSupport", "tech_support"),
    ("OnlineSecurity", "online_security"),
    ("PaperlessBilling", "paperless_billing"),
    ("SeniorCitizen", "CASE WHEN senior_citizen = 1 THEN 'Yes' ELSE 'No' END"),
    ("Dependents", "dependents"),
    ("Partner", "partner"),
)

BANDS = (
    ("tenure_band",
     "CASE WHEN tenure <= 5 THEN '0-5' WHEN tenure <= 11 THEN '6-11' WHEN tenure <= 23 THEN '12-23' "
     "WHEN tenure <= 47 THEN '24-47' ELSE '48+' END",
     ("0-5", "6-11", "12-23", "24-47", "48+")),
    ("charge_band",
     # the pipeline used pandas cut(), whose bins are closed on the right: 35.00 lands in the
     # first band, so the SQL boundaries are <= rather than <
     "CASE WHEN monthly_charges <= 35 THEN '<35' WHEN monthly_charges <= 55 THEN '35-55' "
     "WHEN monthly_charges <= 75 THEN '55-75' WHEN monthly_charges <= 95 THEN '75-95' ELSE '95+' END",
     ("<35", "35-55", "55-75", "75-95", "95+")),
)


def _build(con):
    meta = {r["key"]: r["value"] for r in _rows(con, "SELECT key, value FROM telco_meta")}

    totals = _rows(con, """SELECT count(*)::int AS n,
                                  sum(churn)::int AS churned,
                                  round(avg(churn), 4) AS churn_rate,
                                  round(avg(monthly_charges) FILTER (WHERE churn = 1), 2) AS charge_churned,
                                  round(avg(monthly_charges) FILTER (WHERE churn = 0), 2) AS charge_stayed,
                                  round(sum(monthly_charges) FILTER (WHERE churn = 1), 2) AS lost
                             FROM telco_customer""")[0]
    cleaning = _rows(con, """SELECT count(*)::int AS raw_rows,
                                    count(*) FILTER (WHERE total_charges IS NULL)::int AS blank_total_charges,
                                    (count(*) - count(DISTINCT customer_id))::int AS duplicate_customer_ids
                               FROM telco_customer""")[0]

    eda = {}
    for name, expr in EDA_DIMENSIONS:
        eda[name] = [{"k": r["k"], "rate": _num(r["rate"], 4), "n": r["n"]}
                     for r in _rows(con, "SELECT " + expr + " AS k, round(avg(churn), 4) AS rate, count(*)::int AS n "
                                         "FROM telco_customer GROUP BY 1 ORDER BY 1")]
    for name, expr, order in BANDS:
        found = {r["k"]: r for r in _rows(con, "SELECT " + expr + " AS k, round(avg(churn), 4) AS rate, "
                                               "count(*)::int AS n FROM telco_customer GROUP BY 1")}
        eda[name] = [{"k": k, "rate": _num(found[k]["rate"], 4), "n": found[k]["n"]} for k in order if k in found]

    models = {r["name"]: {"auc": _num(r["auc"], 4), "accuracy": _num(r["accuracy"], 4),
                          "precision": _num(r["precision"], 4), "recall": _num(r["recall"], 4),
                          "f1": _num(r["f1"], 4)}
              for r in _rows(con, "SELECT * FROM telco_model")}

    coefs = [{"name": r["name"], "col": r["col"], "level": r["level"], "w": r["w"],
              "std_w": r["std_w"], "mu": r["mu"]}
             for r in _rows(con, "SELECT * FROM telco_coef ORDER BY id")]

    customers = [[r["customer_id"], r["tenure"], r["contract"], _num(r["monthly_charges"], 2),
                  _num(r["churn_prob"], 4), r["churn"], r["held_out"]]
                 for r in _rows(con, """SELECT c.customer_id, c.tenure, c.contract, c.monthly_charges,
                                               s.churn_prob, c.churn, c.held_out
                                          FROM telco_customer c JOIN telco_score s USING (customer_id)
                                      ORDER BY c.row_no""")]

    test = [[_num(r["prob"], 4), r["actual"], _num(r["monthly_charge"], 2)]
            for r in _rows(con, "SELECT prob, actual, monthly_charge FROM telco_test ORDER BY row_no")]

    roc = [[_num(r["fpr"], 4), _num(r["tpr"], 4)] for r in _rows(con, "SELECT fpr, tpr FROM telco_roc ORDER BY rank")]

    grid = [[0] * 2 for _ in range(2)]
    for r in _rows(con, "SELECT actual, predicted, n FROM telco_confusion"):
        grid[r["actual"]][r["predicted"]] = r["n"]

    return {
        "cleaning": {"raw_rows": cleaning["raw_rows"], "blank_total_charges": cleaning["blank_total_charges"],
                     "duplicate_customer_ids": cleaning["duplicate_customer_ids"]},
        "n": totals["n"],
        "churn_rate": _num(totals["churn_rate"], 4),
        "churned": totals["churned"],
        "monthly_charge_churned": _num(totals["charge_churned"], 2),
        "monthly_charge_stayed": _num(totals["charge_stayed"], 2),
        "revenue_lost_per_month": _num(totals["lost"], 2),
        "eda": eda,
        "models": models,
        "baseline_accuracy": meta["baseline_accuracy"],
        "test_size": meta["test_size"],
        "model": {"intercept": meta["intercept"], "features": coefs, "levels": meta["levels"],
                  "cat": meta["cat"], "num": meta["num"]},
        "test": test,
        "roc": roc,
        "confusion_05": grid,
        "customers": customers,
    }
