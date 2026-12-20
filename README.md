# Telco customer churn: who leaves, why, and what a retention campaign earns

**Live dashboard:** https://telco-churn-prediction-gules.vercel.app (Arabic / English, works on a phone) — served by the API over PostgreSQL.

**Static copy (fallback only):** https://moamen-altanahy.github.io/telco-churn-prediction/ reads the published summary file, so it can drift from the database.

Real data: IBM's public Telco Customer Churn dataset, **7,043 customers, 1,869 churned (26.5%)**. A logistic regression is trained in Python and exported, so the dashboard scores any customer you build, live in the browser.

| Result | Value |
|---|---|
| Churn rate | 26.54% |
| Month-to-month vs two-year contract churn | about 42.7% vs 2.8% |
| Model (logistic regression), held-out test set of 1,409 | AUC 0.838, accuracy 79.4% (majority guess 73.5%), recall 52.9%, precision 63.5% |
| Random forest / gradient boosting, same split | AUC 0.842 / 0.844 |
| Strongest drivers | short tenure, month-to-month contract, fibre optic |

The simple model is within 0.006 AUC of the two heavier ones, so the dashboard ships logistic regression: you can read every coefficient.

## What the dashboard does
- **Drivers:** churn rate by contract, internet, payment, tenure band, charge band and more (red = above average).
- **Model:** metrics for 3 models on the same split, ROC curve, strongest drivers.
- **Predict:** build a customer with sliders and dropdowns, see the churn probability and which fields move it. Save scenarios (stored on the device) and export them as CSV.
- **Campaign:** pick a threshold, offer cost, success rate and months kept (these three are your assumptions, labelled as such). It computes contacted customers, real churners reached, revenue kept and net benefit on the real held-out customers, and marks the best threshold.
- **Customers:** searchable risk list, sortable, CSV export. Default view shows only customers the model never saw.

## Run it
```bash
pip install -r requirements-pipeline.txt
python pipeline.py                         # trains, writes data/summary.json and docs/data/summary.json
python -m unittest tests.test_churn -v     # 9 tests
cd docs && python -m http.server           # http://localhost:8000
```

## Tests
Row count, no duplicate IDs, the 11 blank `TotalCharges` are all new customers (tenure 0), churn count 1,869, every EDA breakdown adds up to 7,043 and to the overall rate, contract effect has the expected order, the model beats the majority baseline, the confusion matrix sums to the test size, **the exported raw-feature weights reproduce scikit-learn's probabilities within 0.001** (this is what the JavaScript uses), and the pipeline is deterministic.

## Data
IBM, Telco Customer Churn dataset: https://github.com/IBM/telco-customer-churn-on-icp4d (`data/Telco-Customer-Churn.csv` is a copy). 80/20 stratified split, random seed 42.

---

# بالعربي
مشروع توقع انسحاب العملاء على بيانات IBM الحقيقية (7,043 عميل). النموذج بيتدرب في Python ويتصدّر للمتصفح، فاللوحة الحية بتحسب احتمال انسحاب أي عميل تبنيه بنفسك، وبتحسب ربح حملة احتفاظ على 1,409 عميل اختبار نتيجتهم الفعلية معروفة. الافتراضات (تكلفة العرض ونسبة النجاح) مكتوبة إنها افتراضات.

## Live API
The live app (FastAPI on Vercel, `requirements.txt`) serves the exported model: `/api/predict`, `/api/campaign`, CSV downloads under `/api/*.csv`, docs at `/docs`.
