# Runbook — Telco churn

## 1. Check the service

```bash
curl -s <api>/api/health | jq .
curl -s <api>/api/ops/status | jq '.tests, .load.p95Ms'
```

The dashboard itself is static: if the page loads, the data is in it. The API adds the same aggregates over
HTTP, the scenario store and the audit log.

## 2. Run the pipeline and the dashboard locally

```bash
pip install -r requirements-pipeline.txt
python pipeline.py                          # trains, writes data/summary.json and docs/data/summary.json
cd docs && python -m http.server            # http://localhost:8000
```

The API on its own:

```bash
export DATABASE_URL="postgresql://user:pass@host/db"   # only needed for scenarios and the audit log
uvicorn app.main:app --reload
```

## 3. Environment

| Variable | Meaning |
| --- | --- |
| `DATABASE_URL` | Postgres for saved scenarios and the audit log; unset means those routes answer with an error |
| `APP_VERSION` | reported on `/api/health` |
| `RATE_LIMIT` | request budget, raised in CI |

## 4. Tests, the way CI runs them

```bash
python pipeline.py                            # regenerate the artifact the tests read
python -m unittest tests.test_churn -v        # the 9 pipeline tests
python -m unittest discover -s tests          # the API and aggregate tests
python tests/e2e.py                           # end-to-end against a running app
node scripts/load-test.mjs                    # 200 requests
```

The test that matters most: the exported raw-feature weights reproduce scikit-learn's probabilities within
0.001.

## 5. Deploy

The page is published to GitHub Pages from `docs/`; the API deploys `api/index.py` to a Python runtime.
Re-run `pipeline.py` before a deploy that changes the data or the model, otherwise the page keeps the old
artifact.

## 6. Rollback

Revert the commit and push; Pages republishes and the API redeploys. Because the data is an artifact in the
repo, rolling back the commit rolls back the numbers on the page as well — which is the point.

## 7. Data refresh

`data/Telco-Customer-Churn.csv` is the IBM dataset (7,043 customers). `pipeline.py` is deterministic: the
same CSV and seed 42 produce the same split, the same metrics and the same JSON. A new dataset means a new
commit and a new set of numbers, not a silent overwrite.

## 8. When something looks wrong

1. Open the status page: it carries the test count, the coverage and the last run link.
2. If the predictor disagrees with the notebook, run `python -m unittest tests.test_churn -v`; the weight
   test is what catches a drifted export.
3. If a saved scenario is missing, check `DATABASE_URL` on the API host — with no database the write route
   refuses instead of pretending.
4. `GET /api/audit` lists the scenario writes with their request ids.

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Page shows old numbers | `pipeline.py` was not re-run before the deploy | re-run it, commit the artifact |
| Predictor and notebook disagree | the exported weights drifted | the weight test fails; re-export |
| Scenario save returns an error | `DATABASE_URL` unset | set it, or use the device-local save |
| Campaign numbers look impossible | the assumptions (cost, success rate) are out of range | they are inputs; check them first |
| API 429 | the request budget | wait, or raise `RATE_LIMIT` for a test run |
