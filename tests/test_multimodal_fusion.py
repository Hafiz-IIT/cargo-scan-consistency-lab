import unittest

from multimodal_fusion import (
    SensorObservation,
    declaration_consistent,
    fuse_category_observations,
)
from synthetic_scenarios import generate_scenarios


class MultimodalFusionTests(unittest.TestCase):
    def test_independent_agreement_can_clear_review(self):
        result = fuse_category_observations([
            SensorObservation("weight-profile", "textiles", 0.95, "physical"),
            SensorObservation("visual", "textiles", 0.90, "vision"),
        ])
        self.assertEqual(result.predicted_category, "textiles")
        self.assertFalse(result.requires_review)
        self.assertTrue(declaration_consistent("Textiles", result))

    def test_correlated_channels_count_once(self):
        result = fuse_category_observations([
            SensorObservation("camera-a", "electronics", 0.95, "vision"),
            SensorObservation("camera-b", "electronics", 0.90, "vision"),
        ])
        self.assertEqual(result.independent_groups, 1)
        self.assertTrue(result.requires_review)

    def test_conflict_requires_review(self):
        result = fuse_category_observations([
            SensorObservation("physical", "textiles", 0.80, "physical"),
            SensorObservation("visual", "machinery", 0.80, "vision"),
        ])
        self.assertTrue(result.requires_review)
        self.assertEqual(set(result.conflicting_categories), {"machinery", "textiles"})

    def test_within_group_disagreement_is_not_hidden(self):
        result = fuse_category_observations([
            SensorObservation("camera-a", "electronics", 0.99, "vision"),
            SensorObservation("camera-b", "textiles", 0.70, "vision"),
            SensorObservation("scale", "electronics", 0.95, "physical"),
        ])
        self.assertTrue(result.requires_review)
        self.assertEqual(result.independent_groups, 2)
        self.assertEqual(result.within_group_conflicts, ("vision:electronics,textiles",))
        self.assertEqual(set(result.conflicting_categories), {"electronics", "textiles"})

    def test_invalid_sensor_values_are_rejected(self):
        with self.assertRaises(ValueError):
            SensorObservation("", "textiles", 0.8, "vision")
        with self.assertRaises(ValueError):
            SensorObservation("camera", "textiles", float("nan"), "vision")
        with self.assertRaises(ValueError):
            SensorObservation("camera", "textiles", 1.2, "vision")
        with self.assertRaises(ValueError):
            SensorObservation("camera", " ", 0.8, "vision")

    def test_invalid_fusion_thresholds_are_rejected(self):
        observations = [SensorObservation("camera", "textiles", 0.9, "vision")]
        with self.assertRaises(ValueError):
            fuse_category_observations(observations, min_independent_groups=0)
        with self.assertRaises(ValueError):
            fuse_category_observations(observations, min_support=float("nan"))

    def test_synthetic_scenarios_reproducible(self):
        a = generate_scenarios(10, seed=42)
        b = generate_scenarios(10, seed=42)
        self.assertEqual(a, b)

    def test_scenario_generator_rejects_invalid_parameters(self):
        for kwargs in ({"n": True}, {"n": 0}, {"seed": 1.5}, {"anomaly_rate": float("nan")}, {"anomaly_rate": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                generate_scenarios(**({"n": 3} | kwargs))


if __name__ == "__main__":
    unittest.main()
