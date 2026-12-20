# Architecture — Telco churn dashboard

**What it is.** A churn workbench over IBM's public Telco Customer Churn dataset: 7,043 customers, 1,869 of
them churned (26.54%). It shows the drivers, the model's metrics on a held-out split, a live what-if
predictor, and a retention campaign calculator that runs on the real held-out customers. The logistic
regression is exported as raw-feature weights, so the browser scores a customer without calling Python.

**Live dashboard.** https://moamen-altanahy.github.io/telco-churn-prediction/ ·
**Status.** https://moamen-altanahy.github.io/telco-churn-prediction/status.html ·
**Code.** https://github.com/moamen-altanahy/telco-churn-prediction

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| Pipeline | `pipeline.py` (pandas, scikit-learn) | training, the 80/20 stratified split (seed 42) and the export are one reproducible script |
| Dataset artifact | `data/summary.json` (and a copy under `docs/data/`) | the dashboard is static; the pipeline writes the aggregate it reads |
| API | FastAPI (`app/main.py`) with `app/aggregates.py`, `app/scenarios.py`, `app/audit.py`, `app/hardening.py`, `app/observability.py` | the same aggregates over HTTP, plus scenarios and the audit log |
| Writable state | PostgreSQL through `psycopg` when `DATABASE_URL` is set (`app/audit.py`) | saved scenarios and audit rows need a store; the dataset itself does not |
| Frontend | static page under `docs/` (Arabic/English, phone-first) | one deploy on GitHub Pages, no build step |
| Hosting | GitHub Pages for the page, a Python runtime for `api/index.py` | the dashboard is the product; the API serves the same data to a client |

## What the model is, and what it is not

Logistic regression on the raw features, 80/20 stratified split with seed 42, evaluated on 1,409 held-out
customers: AUC 0.838, accuracy 79.4% against a 73.5% majority baseline, recall 52.9%, precision 63.5%.
Random forest and gradient boosting reach AUC 0.842 and 0.844 on the same split, so the simple model ships:
0.006 AUC is not worth losing readable coefficients. The exported weights reproduce scikit-learn's
probabilities within 0.001, which is the test that keeps the browser and the notebook honest.

## Data model

The dataset is a pipeline artifact, not a table: `pipeline.py` reads `data/Telco-Customer-Churn.csv` and
writes `data/summary.json` with the aggregates, the model metrics, the ROC points and the per-customer
scores. Writable state lives in Postgres when `DATABASE_URL` is set:

| Table | Carries |
| --- | --- |
| `scenarios` | a saved what-if customer and its score |
| `audit_log` | who wrote a scenario, with the request id |

Invariants: the pipeline is deterministic (same seed, same output), the 11 blank `TotalCharges` rows are
new customers with tenure 0 and are kept rather than dropped, and every EDA breakdown adds up to 7,043.

## Routes

- `GET /` the page, `GET /api/health`, `GET /api/ops/status`, `GET /status`, `GET /demo`
- `GET /api/summary`, `GET /api/predict`, `GET /api/campaign`, `GET /api/campaign.csv`, `GET /api/customers.csv`
- `GET /api/scenarios`, `POST /api/scenarios`, `GET /api/audit`

## Where the numbers on the status page come from

`.github/workflows/ci.yml` runs `python -m unittest` (the pipeline tests plus the API tests) with coverage,
runs `tests/e2e.py` against the started app, and runs the load test (200 requests). `status.json` is written
from those outputs and rendered by `app/status_page.py`. There is no database restore drill here because the
dataset is a generated file, not a database: that is a limit, not an omission to hide.

## Known limits

- The dataset is served from a JSON artifact produced by the pipeline; there is no Postgres table holding the
  7,043 customers, so a restore drill would have nothing to compare.
- The campaign inputs (offer cost, success rate, months kept) are the user's assumptions, labelled as such in
  the UI; only the customers and their outcomes are real.
- Scenarios saved on the device do not sync; saved through the API they need `DATABASE_URL`.
- No staging deployment with its own database.
