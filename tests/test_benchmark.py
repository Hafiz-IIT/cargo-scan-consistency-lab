import unittest

from benchmark import run_sensitivity


class SyntheticSensitivityTests(unittest.TestCase):
    def test_sensitivity_grid_is_reproducible_and_marked_synthetic(self):
        a = run_sensitivity(seeds=range(3), n_per_seed=50, weight_tolerances=(0.05,), dimension_tolerances=(0.10,))
        b = run_sensitivity(seeds=range(3), n_per_seed=50, weight_tolerances=(0.05,), dimension_tolerances=(0.10,))
        self.assertEqual(a, b)
        self.assertTrue(a["synthetic_only"])
        self.assertEqual(a["rows"][0]["total_cases"], 150)
        self.assertLessEqual(a["rows"][0]["tp"] + a["rows"][0]["fn"], 150)
        self.assertEqual(sum(a["rows"][0][k] for k in ("tp", "fp", "tn", "fn")), 150)

    def test_threshold_grid_has_expected_cartesian_size(self):
        result = run_sensitivity(seeds=range(2), n_per_seed=20,
                                 weight_tolerances=(0.03, 0.05), dimension_tolerances=(0.05, 0.10, 0.20))
        self.assertEqual(len(result["rows"]), 6)
        self.assertTrue(all(row["total_cases"] == 40 for row in result["rows"]))


if __name__ == "__main__":
    unittest.main()
