# The star schema, exported from the database

Written by `scripts/export_star.py`, which reads the same Postgres tables the dashboard reads:

    DATABASE_URL=... python scripts/export_star.py            # writes data/star/
    DATABASE_URL=... python scripts/export_star.py /tmp/star  # somewhere else

| file | grain | keys |
| --- | --- | --- |
| `fact_customer.csv` | one customer | `customer_id` → `dim_customer`, `contract` → `dim_contract`, `payment_method` → `dim_payment`, `internet_service` → `dim_internet`; tenure, monthly and total charges, the actual churn flag, the model's probability, its 0.5 call, and lifetime value |
| `fact_model.csv` | one model | `name`, with AUC, accuracy, precision, recall and F1 |
| `fact_confusion.csv` | one actual/predicted cell | `actual`, `predicted`, `n` |
| `dim_customer.csv` | one customer | `customer_id` and the attributes a retention team slices by |
| `dim_contract.csv` / `dim_payment.csv` / `dim_internet.csv` | one value each | `contract`, `payment_method`, `internet_service` |

In Power BI: `fact_customer[contract]` → `dim_contract`, `[payment_method]` → `dim_payment`,
`[internet_service]` → `dim_internet`. Churn rate by contract and payment method, the probability
distribution, and the value at risk are then one pivot against the same slicers.

Counts from the published Telco Customer Churn dataset, not a sample: 7,043 customers, 3 contracts,
4 payment methods, 3 internet services, and the three fitted models with their confusion cells.
