import unittest

from benchmark import classification_metrics, run_sensitivity, wilson_interval


class BenchmarkMetricsTests(unittest.TestCase):
    def test_wilson_interval_covers_boundary_cases(self):
        zero = wilson_interval(0, 10)
        full = wilson_interval(10, 10)
        self.assertEqual(zero[0], 0.0)
        self.assertEqual(full[1], 1.0)
        self.assertLess(zero[1], full[0])
        self.assertIsNone(wilson_interval(0, 0))

    def test_metrics_include_specificity_false_alarm_and_balanced_accuracy(self):
        result = classification_metrics(8, 2, 7, 3)
        self.assertAlmostEqual(result["recall"], 8 / 11)
        self.assertAlmostEqual(result["specificity"], 7 / 9)
        self.assertAlmostEqual(result["false_positive_rate"], 2 / 9)
        self.assertIsNotNone(result["recall_wilson_95"])
        self.assertIsNotNone(result["specificity_wilson_95"])

    def test_empty_positive_or_negative_class_is_explicit(self):
        result = classification_metrics(0, 0, 4, 0)
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["recall_wilson_95"])
        self.assertIsNotNone(result["specificity_wilson_95"])

    def test_invalid_confusion_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            classification_metrics(True, 0, 1, 0)
        with self.assertRaises(ValueError):
            wilson_interval(4, 3)

    def test_sensitivity_output_contains_uncertainty_and_per_seed_rows(self):
        result = run_sensitivity(
            seeds=range(2), n_per_seed=30,
            weight_tolerances=(0.05,), dimension_tolerances=(0.1,),
        )
        row = result["rows"][0]
        self.assertEqual(len(row["per_seed"]), 2)
        self.assertIn("recall_wilson_95", row)
        self.assertIn("specificity_wilson_95", row)


if __name__ == "__main__":
    unittest.main()
