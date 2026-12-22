# Technical decisions — Telco churn

Format: what was chosen, what was rejected, why, and what it costs. The file that carries each decision is
named so the reader can check it.

## D-001 — Ship logistic regression, not the best AUC

**Chosen.** Logistic regression, exported as raw-feature weights and scored in the browser.
**Rejected.** Random forest or gradient boosting, which reach AUC 0.842 and 0.844 against 0.838.
**Why.** 0.006 AUC is inside the noise for this dataset, and a coefficient can be read and argued with by a
retention manager. A tree ensemble cannot.
**Cost.** Recall stays at 52.9%: half the churners in the test set are missed, and the dashboard says so
instead of hiding behind accuracy.

## D-002 — The model runs in the browser from exported weights

**Chosen.** `pipeline.py` writes the weights; the page scores a customer locally; a test asserts the exported
weights reproduce scikit-learn's probabilities within 0.001.
**Rejected.** Calling a Python endpoint for every slider move.
**Why.** A what-if panel that waits for a round trip is not a what-if panel, and the test keeps the two
implementations from drifting.
**Cost.** Two implementations of the same formula, held together by one test.

## D-003 — The campaign calculator is labelled as assumptions

**Chosen.** Threshold, offer cost, success rate and months kept are user inputs, marked as assumptions in the
UI; contacted customers, churners reached, revenue kept and net benefit are computed on the real held-out
customers.
**Rejected.** Presenting a single expected ROI as if it came from the data.
**Why.** The dataset has no campaign history and no offer economics. The arithmetic is real; the inputs are
the user's, and the screen has to say which is which.
**Cost.** The output is a scenario, not a forecast.

## D-004 — The dataset is a pipeline artifact, not a table

**Chosen.** `pipeline.py` writes `data/summary.json` (and a copy under `docs/data/`); the page and the API
read it.
**Rejected.** Loading 7,043 rows into Postgres and serving them with SQL.
**Why.** The work is the model and the aggregates, and a static page can carry them with no server at all.
**Cost.** No database backup drill is possible for the dataset, and a data change means re-running the
pipeline and redeploying.

## D-005 — Postgres only for what is written

**Chosen.** Saved scenarios and audit rows go to Postgres through `psycopg` when `DATABASE_URL` is set;
`app/audit.py` checks the scheme before connecting.
**Rejected.** A file on disk, which does not survive a redeploy on a serverless host.
**Why.** Writes need somewhere durable; reads do not need a database at all.
**Cost.** Two storage paths in one project, and the API is only fully functional with the variable set.

## D-006 — Numbers on the status page come from the run

**Chosen.** `status.json` is written from the unit tests, the e2e run and the load test, and rendered by
`app/status_page.py`.
**Rejected.** Numbers typed into the page.
**Why.** The page has to describe the code that is deployed.
**Cost.** CI needs write permission, and the commit carrying the numbers deploys.

## Security, and exactly what is true on the serving build

**Permissions.** The write route (`POST /api/scenarios`) and the audit route are the guarded ones. The audit
route needs `X-Admin-Key`, compared in constant time; with no key configured it stays shut rather than
open. The read routes are public on purpose: this is a published analysis, not a private one.

**Rate limiting.** 20 writes per hour per client, counted in process. The refusal is a 429; the 429 carries Retry-After, X-RateLimit-Limit and X-RateLimit-Remaining.

**Validation.** A write with a missing or out-of-range field is refused before it touches the database,
with the field named in the answer, and a test pins that refusal.

**Audit log.** Every accepted write inserts a row in `audit_log` with the actor, the action, the entity,
the IP and the request id, in the same transaction as the change. The table is append-only by trigger:
an UPDATE or DELETE raises. The full log is readable only with the admin key.

**The public summary.** A redacted view was added so that a stranger can see that writes are recorded
without holding the key. On bc2f179, the public summary at /api/audit/summary answers 500 on that build; the cause is a dict-row read and the fix is committed.

**What is proven, and by what.** The end-to-end suite calls the guarded route without a key and asserts
the 401, writes once and asserts the audit row exists. That is the claim this repository stands behind;
anything a page says beyond it is a claim without a test.

## Limits of the free tier

- No dataset table, so no restore drill (D-004).
- No staging deployment with its own database.
- The load test sends 200 requests; the p95 on the status page is from that run.
