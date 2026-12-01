import copy
import json
import unittest
from pathlib import Path

from practical_calibration.__main__ import _unique_pairs
from practical_calibration.calibration import compare

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.rubric = json.loads((FIXTURES / "rubric.json").read_text())
        self.batch = json.loads((FIXTURES / "shadow-batch.json").read_text())

    def test_agreement_is_not_accuracy(self):
        report = compare(self.rubric, self.batch)
        self.assertEqual(report["mode"], "synthetic-advisory-only")
        self.assertEqual(
            (report["cells"], report["grader_agreements"], report["both_match_anchor"]),
            (4, 3, 2),
        )
        self.assertEqual(
            report["anchor_matches_by_grader"],
            {"synthetic-grader-a": 3, "synthetic-grader-b": 2},
        )
        self.assertEqual(
            [finding["reason"] for finding in report["review"]],
            ["shared-anchor-miss", "grader-disagreement"],
        )
        self.assertTrue({"pass", "verdict", "credential"}.isdisjoint(report))

    def test_order_does_not_influence_report(self):
        original = compare(self.rubric, self.batch)
        reordered = dict(reversed(list(self.batch["graders"].items())))
        self.batch["graders"] = reordered
        self.assertEqual(compare(self.rubric, self.batch), original)

    def test_changed_rubric_and_anchors_reject_stale_grades(self):
        changed = copy.deepcopy(self.rubric)
        changed["version"] = "1.0.1"
        with self.assertRaisesRegex(ValueError, "does not bind"):
            compare(changed, self.batch)
        self.rubric["anchors"]["synthetic-partial-sort"]["synthetic-correct-order"] = 0
        with self.assertRaisesRegex(ValueError, "does not bind"):
            compare(self.rubric, self.batch)

    def test_missing_and_malformed_scores_are_not_silently_dropped(self):
        row = self.batch["graders"]["synthetic-grader-a"]["synthetic-stable-sort"]
        for malformed in (True, 3, -1, 2.0, "2", None):
            with self.subTest(malformed=malformed):
                row["synthetic-correct-order"] = malformed
                with self.assertRaisesRegex(ValueError, "scale"):
                    compare(self.rubric, self.batch)
        del row["synthetic-correct-order"]
        with self.assertRaisesRegex(ValueError, "unexpected object fields"):
            compare(self.rubric, self.batch)

    def test_metadata_and_real_id_shape_rejected(self):
        self.batch["student_name"] = "placeholder"
        with self.assertRaisesRegex(ValueError, "unexpected object fields"):
            compare(self.rubric, self.batch)
        del self.batch["student_name"]
        self.batch["graders"]["person@example.invalid"] = self.batch["graders"].pop(
            "synthetic-grader-a"
        )
        with self.assertRaisesRegex(ValueError, "expected synthetic token"):
            compare(self.rubric, self.batch)

    def test_cli_json_rejects_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            json.loads('{"value":1,"value":2}', object_pairs_hook=_unique_pairs)


if __name__ == "__main__":
    unittest.main()
