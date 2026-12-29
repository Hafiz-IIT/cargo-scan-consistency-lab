import json
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "data" / "real_world_documentary_cases.json"


class RealWorldDocumentaryBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_cases_are_not_misrepresented_as_physical_scans(self):
        self.assertEqual(len(self.data["cases"]), 4)
        for case in self.data["cases"]:
            with self.subTest(case_id=case["case_id"]):
                self.assertIsNone(case["physical_scan_observation"])
                self.assertEqual(case["expected_lab_result"], "NOT_EVALUABLE_NO_PHYSICAL_SCAN")
                self.assertTrue(
                    "not physical cargo observations" in case["reason"]
                    or "do not establish" in case["reason"]
                    or "document/workbook evidence only" in case["reason"]
                )

    def test_document_sources_are_not_claimed_independent(self):
        for case in self.data["cases"]:
            invoice = next(x for x in case["document_observations"] if x["kind"] == "commercial_invoice")
            packing = next(x for x in case["document_observations"] if x["kind"] == "packing_list")
            self.assertEqual(invoice["source_group"], packing["source_group"])


if __name__ == "__main__":
    unittest.main()
