"""Export the churn model's star schema from Postgres, as CSV a BI tool can load.

The dashboard's own tables are already in the database (app/aggregates.py loads the published
dataset and the model's outputs into them); this writes them out as a star: one fact per customer,
and the dimensions a churn review filters by. Nothing here is typed by hand.

    DATABASE_URL=... python scripts/export_star.py [out_dir]
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "star"

# Dimensions first, then the facts that point at them. Each dimension is written from what the
# facts reference, so the model never carries a key with no row behind it.
FILES: list[tuple[str, str]] = [
    ("dim_customer", """
        SELECT c.customer_id, c.gender, c.senior_citizen, c.partner, c.dependents,
               c.contract, c.payment_method, c.internet_service
        FROM telco_customer c
        ORDER BY c.customer_id
    """),
    ("dim_contract", "SELECT DISTINCT contract FROM telco_customer ORDER BY contract"),
    ("dim_payment", "SELECT DISTINCT payment_method FROM telco_customer ORDER BY payment_method"),
    ("dim_internet", "SELECT DISTINCT internet_service FROM telco_customer ORDER BY internet_service"),
    ("fact_customer", """
        SELECT c.customer_id, c.contract, c.payment_method, c.internet_service,
               c.tenure, c.monthly_charges, c.total_charges, c.churn, c.held_out,
               s.churn_prob,
               CASE WHEN s.churn_prob >= 0.5 THEN 1 ELSE 0 END AS predicted_churn,
               ROUND(COALESCE(c.total_charges, c.tenure * c.monthly_charges), 2) AS lifetime_value
        FROM telco_customer c
        LEFT JOIN telco_score s ON s.customer_id = c.customer_id
        ORDER BY c.customer_id
    """),
    ("fact_model", """
        SELECT name, auc, accuracy, precision, recall, f1 FROM telco_model ORDER BY name
    """),
    ("fact_confusion", """
        SELECT actual, predicted, n FROM telco_confusion ORDER BY actual, predicted
    """),
]


def _cell(value):
    """A driver can hand back bytes on a database whose encoding it cannot read; CSV needs text."""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def _connect():
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def export(out: Path, conn=None) -> dict:
    """Write every file above and return the row count written for each."""
    conn = conn or _connect()
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, sql in FILES:
        rows = conn.execute(sql).fetchall()
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if rows:
                writer.writerow(list(rows[0].keys()))
                for row in rows:
                    writer.writerow([_cell(row[k]) for k in rows[0].keys()])
        counts[name] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://")):
        print("DATABASE_URL is required: this exports the real database, not a sample", file=sys.stderr)
        return 2
    counts = export(Path(argv[0]) if argv else DEFAULT_OUT)
    for name, n in counts.items():
        print(f"{name}: {n} rows")
    if not counts.get("fact_customer"):
        print("no customers: the export is only headers", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
