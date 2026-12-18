"""The churn figures come from Postgres, and they match the pipeline artifact.

 1. parity - every section the API serves, rebuilt by SQL from the seeded rows,
    equals the numbers the pipeline published;
 2. no file fallback - with no database configured the API refuses with 503.
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from app import aggregates, main as main_mod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLISHED = json.load(open(os.path.join(ROOT, "data", "summary.json"), encoding="utf-8"))

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


@pytest.fixture(scope="module")
def served():
    aggregates.seed()
    return aggregates.load()


def _close(a, b, path="$"):
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), "%s: keys differ: %s" % (path, set(a) ^ set(b))
        for k in a:
            _close(a[k], b[k], path + "." + str(k))
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), "%s: length %d != %d" % (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, path + "[%d]" % i)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        assert abs(float(a) - float(b)) <= 0.011, "%s: %r != %r" % (path, a, b)
    else:
        assert a == b, "%s: %r != %r" % (path, a, b)


@needs_db
@pytest.mark.parametrize("section", sorted(PUBLISHED))
def test_section_from_sql_matches_the_published_numbers(served, section):
    _close(served[section], PUBLISHED[section], "$." + section)


@needs_db
def test_the_churn_totals_are_aggregates_over_the_customer_rows(served):
    assert served["n"] == len(PUBLISHED["customers"])
    assert served["churned"] == sum(r[5] for r in PUBLISHED["customers"])
    assert served["churn_rate"] == round(served["churned"] / served["n"], 4)


@needs_db
def test_the_raw_dataset_is_in_the_database_not_in_the_response(served):
    """The customer table is the dataset itself: 7043 rows, 11 of them with a blank TotalCharges."""
    assert served["cleaning"]["raw_rows"] == 7043
    assert served["cleaning"]["blank_total_charges"] == 11


@needs_db
def test_the_api_serves_the_sql_payload(served):
    client = TestClient(main_mod.app)
    body = client.get("/api/summary").json()
    assert body["contract"] == served["eda"]["Contract"]
    assert body["drivers"][0]["feature"] == sorted(
        [{"feature": f["name"], "weight": round(f["std_w"], 4)} for f in served["model"]["features"]],
        key=lambda d: -abs(d["weight"]))[0]["feature"]
    campaign = client.get("/api/campaign").json()
    assert campaign["held_out_customers"] == len(served["test"])


def test_without_a_database_the_api_refuses_instead_of_reading_the_file(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(main_mod, "_PAYLOAD", {"data": None})
    client = TestClient(main_mod.app, raise_server_exceptions=False)
    r = client.get("/api/summary")
    assert r.status_code == 503
    assert "database" in r.text.lower()
