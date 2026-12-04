import json, math, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pipeline
S = json.load(open("data/summary.json"))
DF, LOG = pipeline.load()

class Data(unittest.TestCase):
    def test_row_count_and_ids(self): self.assertEqual(len(DF), 7043); self.assertEqual(LOG["duplicate_customer_ids"], 0)
    def test_blank_total_charges_are_new_customers(self):
        self.assertEqual(LOG["blank_total_charges"], 11); self.assertTrue((DF[DF.TotalCharges == 0].tenure == 0).all())
    def test_churn_rate(self): self.assertEqual(int(DF.y.sum()), 1869); self.assertAlmostEqual(S["churn_rate"], 1869 / 7043, places=4)

class Eda(unittest.TestCase):
    def test_every_breakdown_adds_up(self):
        for k, rows in S["eda"].items():
            self.assertEqual(sum(r["n"] for r in rows), 7043, k)
            self.assertAlmostEqual(sum(r["rate"] * r["n"] for r in rows) / 7043, S["churn_rate"], delta=0.002, msg=k)
    def test_contract_effect_has_expected_sign(self):
        c = {r["k"]: r["rate"] for r in S["eda"]["Contract"]}; self.assertGreater(c["Month-to-month"], c["One year"]); self.assertGreater(c["One year"], c["Two year"])

class Model(unittest.TestCase):
    def test_beats_baselines(self):
        m = S["models"]["Logistic regression"]; self.assertGreater(m["auc"], 0.80); self.assertGreater(m["accuracy"], S["baseline_accuracy"])
    def test_confusion_matrix_sums_to_test_size(self): self.assertEqual(sum(map(sum, S["confusion_05"])), S["test_size"]); self.assertEqual(len(S["test"]), S["test_size"])
    def test_exported_weights_reproduce_sklearn_probabilities(self):
        """The dashboard scores customers with these raw-feature weights in JavaScript; prove they match sklearn."""
        M = S["model"]; worst = 0
        probs = {c[0]: c[4] for c in S["customers"]}
        for _, r in DF.head(500).iterrows():
            z = M["intercept"]
            for f in M["features"]:
                x = float(r[f["col"]]) if f["level"] is None else float(r[f["col"]] == f["level"])
                z += f["w"] * x
            worst = max(worst, abs(1 / (1 + math.exp(-z)) - probs[r.customerID]))
        self.assertLess(worst, 1e-3)
    def test_pipeline_is_deterministic(self):
        pipeline.main(); S2 = json.load(open("data/summary.json")); self.assertEqual(S2["models"]["Logistic regression"], S["models"]["Logistic regression"])

if __name__ == "__main__": unittest.main(verbosity=2)
