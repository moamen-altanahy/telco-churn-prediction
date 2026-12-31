"""The star schema is exported from the database, and its keys hold."""
import csv
from pathlib import Path

import pytest

from app import aggregates
from scripts.export_star import export

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture()
def exported(tmp_path):
    return export(tmp_path), tmp_path


@needs_db
def test_the_export_writes_one_row_per_row_in_the_database(exported):
    counts, _ = exported
    conn = aggregates._connect()
    for table, name in (("telco_customer", "fact_customer"), ("telco_model", "fact_model"),
                        ("telco_confusion", "fact_confusion")):
        n = conn.execute("SELECT COUNT(*) AS n FROM " + table).fetchone()["n"]
        assert counts[name] == n, f"{name} is {counts[name]} rows, the database has {n}"


@needs_db
def test_every_fact_key_has_its_dimension_row(exported):
    _, path = exported
    customers = {r["customer_id"] for r in _read(path / "dim_customer.csv")}
    contracts = {r["contract"] for r in _read(path / "dim_contract.csv")}
    payments = {r["payment_method"] for r in _read(path / "dim_payment.csv")}
    internets = {r["internet_service"] for r in _read(path / "dim_internet.csv")}

    facts = _read(path / "fact_customer.csv")
    assert facts, "the customer fact is empty"
    assert {r["customer_id"] for r in facts} <= customers
    assert {r["contract"] for r in facts} <= contracts
    assert {r["payment_method"] for r in facts} <= payments
    assert {r["internet_service"] for r in facts} <= internets


@needs_db
def test_every_customer_carries_the_models_probability(exported):
    _, path = exported
    facts = _read(path / "fact_customer.csv")
    missing = [r["customer_id"] for r in facts if not r["churn_prob"]]
    assert not missing, f"{len(missing)} customers have no churn probability, e.g. {missing[:3]}"


@needs_db
def test_no_value_came_back_as_a_python_bytes_literal(exported):
    counts, path = exported
    for name in counts:
        for row in _read(path / f"{name}.csv"):
            for value in row.values():
                assert not value.startswith("b'") and not value.startswith('b"'), f"{name}.csv carries {value!r}"


@needs_db
def test_the_committed_files_are_that_export(exported):
    counts, path = exported
    committed = Path(__file__).resolve().parents[1] / "data" / "star"
    for name, n in counts.items():
        shipped = _read(committed / f"{name}.csv")
        assert list(shipped[0].keys()) == list(_read(path / f"{name}.csv")[0].keys())
        assert len(shipped) == n, f"data/star/{name}.csv is stale: {n} rows in the database"
