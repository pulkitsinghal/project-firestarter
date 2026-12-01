import json
import subprocess
import sys
import unittest
from pathlib import Path

from receipt import STAGES, reduce_receipt


def example(count=4):
    build = {"commit": "a" * 40, "artifact": "sha256:" + "b" * 64, "target": "sample-prod"}
    return {"schema": "release-receipt-1", "build": build, "observations": [
        {"stage": stage, "build": build.copy(), "result": "pass", "evidence": f"fixture-{i}"}
        for i, stage in enumerate(STAGES[:count])
    ]}


class ReceiptTests(unittest.TestCase):
    def test_each_independent_milestone(self):
        for count, stage in enumerate(("unverified",) + STAGES):
            with self.subTest(stage=stage):
                out = reduce_receipt(example(count))
                self.assertEqual(out["reached"], stage)
                self.assertEqual(out["verified_live"], count == 4)

    def test_missing_clearance_rejects_publish(self):
        record = example()
        del record["observations"][1]
        with self.assertRaises(ValueError):
            reduce_receipt(record)

    def test_build_and_destination_drift_fail_closed(self):
        for field, value in (
            ("commit", "d" * 40), ("artifact", "sha256:" + "e" * 64), ("target", "other-target"),
        ):
            with self.subTest(field=field):
                record = example()
                record["observations"][-1]["build"][field] = value
                with self.assertRaises(ValueError):
                    reduce_receipt(record)

    def test_verification_failure_recommends_recovery_not_success(self):
        record = example()
        record["observations"][3]["result"] = "fail"
        out = reduce_receipt(record)
        self.assertEqual(out["reached"], "published")
        self.assertFalse(out["verified_live"])
        self.assertEqual(out["next_action"], "review_recovery")

    def test_prepublication_failure_holds(self):
        record = example(2)
        record["observations"][1]["result"] = "fail"
        out = reduce_receipt(record)
        self.assertEqual(out["next_action"], "hold")
        self.assertEqual(out["reached"], "tested")

    def test_cannot_progress_after_failure(self):
        record = example()
        record["observations"][0]["result"] = "fail"
        with self.assertRaises(ValueError):
            reduce_receipt(record)

    def test_evidence_must_be_separate_and_privacy_minimized(self):
        record = example()
        record["observations"][1]["evidence"] = record["observations"][0]["evidence"]
        with self.assertRaises(ValueError):
            reduce_receipt(record)
        record["observations"][1]["evidence"] = "https://invalid.example"
        with self.assertRaises(ValueError):
            reduce_receipt(record)

    def test_cli_complete(self):
        cli = Path(__file__).with_name("receipt.py")
        out = subprocess.run([sys.executable, str(cli)], input=json.dumps(example()), text=True, capture_output=True)
        self.assertEqual(out.returncode, 0)
        self.assertTrue(json.loads(out.stdout)["verified_live"])

    def test_cli_fails_without_echoing_bad_input(self):
        cli = Path(__file__).with_name("receipt.py")
        out = subprocess.run([sys.executable, str(cli)], input='{"secret":1,"secret":2}', text=True, capture_output=True)
        self.assertEqual(out.returncode, 2)
        self.assertFalse(out.stdout)
        self.assertNotIn("secret", out.stderr)


if __name__ == "__main__":
    unittest.main()
