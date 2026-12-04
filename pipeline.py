"""Telco customer churn: cleaning, EDA, logistic regression + comparison models, export to JSON for the dashboard.
Source: IBM sample data, Telco Customer Churn (7,043 customers).
https://github.com/IBM/telco-customer-churn-on-icp4d"""
import json, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_curve

SEED = 42
CAT = ["Contract","InternetService","PaymentMethod","OnlineSecurity","TechSupport","PaperlessBilling","SeniorCitizen","Partner","Dependents","StreamingTV","StreamingMovies"]
NUM = ["tenure","MonthlyCharges"]

def load(path="data/Telco-Customer-Churn.csv"):
    df = pd.read_csv(path)
    log = {"raw_rows": len(df)}
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"].astype(str).str.strip(), errors="coerce")
    log["blank_total_charges"] = int(df.TotalCharges.isna().sum())          # all have tenure 0
    df["TotalCharges"] = df["TotalCharges"].fillna(0.0)
    df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"})
    df["y"] = (df["Churn"] == "Yes").astype(int)
    log["duplicate_customer_ids"] = int(df.customerID.duplicated().sum())
    return df, log

def design(df, levels=None):
    cols, X = [], []
    levels = levels or {c: sorted(df[c].unique()) for c in CAT}
    for c in NUM: cols.append((c, None)); X.append(df[c].values.astype(float))
    for c in CAT:
        for l in levels[c][1:]: cols.append((c, l)); X.append((df[c] == l).values.astype(float))
    return np.column_stack(X), cols, levels

def rate_table(df, col):
    g = df.groupby(col, observed=True).y.agg(["mean", "size"]).reset_index()
    return [{"k": str(r[col]), "rate": round(float(r["mean"]), 4), "n": int(r["size"])} for _, r in g.iterrows()]

def main():
    df, log = load()
    out = {"cleaning": log, "n": len(df), "churn_rate": round(float(df.y.mean()), 4), "churned": int(df.y.sum())}
    out["monthly_charge_churned"] = round(float(df[df.y == 1].MonthlyCharges.mean()), 2)
    out["monthly_charge_stayed"] = round(float(df[df.y == 0].MonthlyCharges.mean()), 2)
    out["revenue_lost_per_month"] = round(float(df[df.y == 1].MonthlyCharges.sum()), 2)
    out["eda"] = {c: rate_table(df, c) for c in ["Contract","InternetService","PaymentMethod","TechSupport","OnlineSecurity","PaperlessBilling","SeniorCitizen","Dependents","Partner"]}
    df["tenure_band"] = pd.cut(df.tenure, [-1, 5, 11, 23, 47, 100], labels=["0-5","6-11","12-23","24-47","48+"])
    out["eda"]["tenure_band"] = rate_table(df, "tenure_band")
    df["charge_band"] = pd.cut(df.MonthlyCharges, [0, 35, 55, 75, 95, 200], labels=["<35","35-55","55-75","75-95","95+"])
    out["eda"]["charge_band"] = rate_table(df, "charge_band")
    X, cols, levels = design(df); y = df.y.values
    Xtr, Xte, ytr, yte, itr, ite = train_test_split(X, y, np.arange(len(df)), test_size=0.2, stratify=y, random_state=SEED)
    mu, sd = Xtr.mean(0), Xtr.std(0); sd[sd == 0] = 1
    lr = LogisticRegression(max_iter=2000, C=1.0).fit((Xtr - mu) / sd, ytr)
    p_lr = lr.predict_proba((Xte - mu) / sd)[:, 1]
    rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=SEED, n_jobs=1).fit(Xtr, ytr)
    gb = GradientBoostingClassifier(random_state=SEED).fit(Xtr, ytr)
    def m(p, t=0.5):
        pr = (p >= t).astype(int)
        return {"auc": round(roc_auc_score(yte, p), 4), "accuracy": round(accuracy_score(yte, pr), 4), "precision": round(precision_score(yte, pr), 4), "recall": round(recall_score(yte, pr), 4), "f1": round(f1_score(yte, pr), 4)}
    out["models"] = {"Logistic regression": m(p_lr), "Random forest": m(rf.predict_proba(Xte)[:, 1]), "Gradient boosting": m(gb.predict_proba(Xte)[:, 1])}
    base = max(yte.mean(), 1 - yte.mean()); out["baseline_accuracy"] = round(float(base), 4)
    out["test_size"] = int(len(yte))
    # exported model: logistic regression on raw features
    w = lr.coef_[0] / sd; b = float(lr.intercept_[0] - np.sum(lr.coef_[0] * mu / sd))
    out["model"] = {"intercept": b, "features": [{"name": c if l is None else f"{c}={l}", "col": c, "level": l, "w": float(wi), "std_w": float(si), "mu": float(mi)} for (c, l), wi, si, mi in zip(cols, w, lr.coef_[0], mu)], "levels": levels, "num": NUM, "cat": CAT}
    # test-set predictions for live threshold analysis
    te = df.iloc[ite]
    out["test"] = [[round(float(p), 4), int(yy), round(float(mc), 2)] for p, yy, mc in zip(p_lr, yte, te.MonthlyCharges)]
    fpr, tpr, _ = roc_curve(yte, p_lr); idx = np.linspace(0, len(fpr) - 1, 60).astype(int)
    out["roc"] = [[round(float(fpr[i]), 4), round(float(tpr[i]), 4)] for i in idx]
    out["confusion_05"] = confusion_matrix(yte, (p_lr >= .5).astype(int)).tolist()
    # all-customer risk list (model fitted on train only; flagged by split)
    p_all = lr.predict_proba((X - mu) / sd)[:, 1]
    split = np.zeros(len(df), int); split[ite] = 1
    out["customers"] = [[r.customerID, int(r.tenure), r.Contract, round(float(r.MonthlyCharges), 2), round(float(p), 4), int(r.y), int(s)] for r, p, s in zip(df.itertuples(), p_all, split)]
    json.dump(out, open("data/summary.json", "w"), separators=(",", ":"))
    json.dump(out, open("docs/data/summary.json", "w"), separators=(",", ":"))
    print(json.dumps({k: out[k] for k in ["cleaning", "n", "churn_rate", "models", "baseline_accuracy", "confusion_05"]}, indent=1))
    top = sorted(out["model"]["features"], key=lambda f: -abs(f["std_w"]))[:8]
    print([(f["name"], round(f["std_w"], 2)) for f in top])
if __name__ == "__main__": main()
