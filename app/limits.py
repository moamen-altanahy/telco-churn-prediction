"""The limits this app enforces, kept in the database so a visitor can read them and try them.

The same numbers are enforced in code; this table is the published copy, seeded by
scripts/seed-aggregates.py, and /api/limits answers from it. When the table is not there yet the
endpoint falls back to the constants below and says so, so the answer never invents a limit.
"""
from __future__ import annotations

import os

import psycopg

TABLE = """
create table if not exists company_limits (
  key text primary key,
  value numeric not null,
  note_ar text,
  note_en text
)
"""

# key, value, note_ar, note_en
DEFAULTS = [
    ("threshold_min", 0.05, "\u0623\u0642\u0644 \u0639\u062a\u0628\u0629 \u062e\u0637\u0631 \u0645\u0642\u0628\u0648\u0644\u0629", "lowest churn threshold"),
    ("threshold_max", 0.95, "\u0623\u0643\u0628\u0631 \u0639\u062a\u0628\u0629 \u062e\u0637\u0631 \u0645\u0642\u0628\u0648\u0644\u0629", "highest churn threshold"),
    ("cost_min", 1, "\u0623\u0642\u0644 \u062a\u0643\u0644\u0641\u0629 \u0639\u0631\u0636", "lowest offer cost"),
    ("cost_max", 1000, "\u0623\u0643\u0628\u0631 \u062a\u0643\u0644\u0641\u0629 \u0639\u0631\u0636", "highest offer cost"),
    ("success_min", 1, "\u0623\u0642\u0644 \u0646\u0633\u0628\u0629 \u0646\u062c\u0627\u062d", "lowest success rate"),
    ("success_max", 100, "\u0623\u0643\u0628\u0631 \u0646\u0633\u0628\u0629 \u0646\u062c\u0627\u062d", "highest success rate"),
    ("months_min", 1, "\u0623\u0642\u0644 \u0645\u062f\u0629 \u062d\u0645\u0644\u0629", "shortest campaign in months"),
    ("months_max", 60, "\u0623\u0643\u0628\u0631 \u0645\u062f\u0629 \u062d\u0645\u0644\u0629", "longest campaign in months"),
]


def enabled() -> bool:
    return bool(os.environ.get("DATABASE_URL"))


def _connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def seed() -> int:
    """Write the limits, idempotently, and return how many rows the table holds."""
    init()
    with _connect() as con:
        for key, value, note_ar, note_en in DEFAULTS:
            con.execute(
                "insert into company_limits (key, value, note_ar, note_en) values (%s,%s,%s,%s) "
                "on conflict (key) do update set value = excluded.value, note_ar = excluded.note_ar, note_en = excluded.note_en",
                (key, value, note_ar, note_en),
            )
        row = con.execute("select count(*) from company_limits").fetchone()
    return int(row[0]) if row else 0


def init() -> None:
    with _connect() as con:
        con.execute(TABLE)


def all() -> dict:
    """The limits, from the database when it has them, from the constants otherwise."""
    if enabled():
        try:
            init()
            with _connect() as con:
                rows = con.execute("select key, value, note_ar, note_en from company_limits order by key").fetchall()
            if rows:
                return {"source": "database", "limits": [
                    {"key": r[0], "value": float(r[1]), "note_ar": r[2], "note_en": r[3]} for r in rows]}
        except Exception:  # noqa: BLE001 - the fallback below is the answer, and it says so
            pass
    return {"source": "configuration", "limits": [
        {"key": k, "value": v, "note_ar": a, "note_en": e} for k, v, a, e in DEFAULTS]}
