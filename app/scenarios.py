"""Campaign scenarios saved in Postgres: a visitor pins a contact threshold and offer assumptions."""
import os
import time

TABLE = "campaign_scenarios"
ROW_CAP = 500

_ready = False


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    """The database sleeps when idle; retry the first cold connection instead of failing the request."""
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS " + TABLE + """ (
                id BIGSERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                threshold NUMERIC(4,2) NOT NULL,
                offer_cost NUMERIC(10,2) NOT NULL,
                success_pct NUMERIC(5,1) NOT NULL,
                months NUMERIC(5,1) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def _clean(rows):
    for r in rows:
        for k in ("threshold", "offer_cost", "success_pct", "months"):
            if r.get(k) is not None:
                r[k] = float(r[k])
        if r.get("created_at") is not None:
            r["created_at"] = r["created_at"].isoformat()
    return rows


def list_scenarios(limit=100):
    init()

    def run():
        con = _connect()
        try:
            rows = con.execute("SELECT id, name, threshold, offer_cost, success_pct, months, created_at FROM " +
                               TABLE + " ORDER BY id DESC LIMIT " + str(int(limit))).fetchall()
            return _clean(rows)
        finally:
            con.close()

    return _retry(run)


def add_scenario(name, threshold, offer_cost, success_pct, months):
    init()

    def run():
        con = _connect()
        try:
            n = con.execute("SELECT count(*) AS n FROM " + TABLE).fetchone()["n"]
            if n >= ROW_CAP:
                return None
            row = con.execute("INSERT INTO " + TABLE + " (name, threshold, offer_cost, success_pct, months) "
                              "VALUES (%s, %s, %s, %s, %s) RETURNING id, name, threshold, offer_cost, success_pct, months, created_at",
                              (name, threshold, offer_cost, success_pct, months)).fetchone()
            con.commit()
            return _clean([row])[0]
        finally:
            con.close()

    return _retry(run)
