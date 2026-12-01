import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from replay import VERSION, reconcile, retry_outcome


def event(event_id="1", revision=1, state="pending", subject="a", provider="p"):
    return dict(version=VERSION, provider=f"fixture-{provider}", subject=f"fixture-{subject}",
                event_id=f"fixture-{event_id}", revision=revision, state=state)


def delivery(row, *attempts):
    return {"event": row, "attempts": list(attempts or ["accepted"])}


class ReplayTests(unittest.TestCase):
    def test_every_order_same_and_duplicates_are_not_counted_as_changes(self):
        old = delivery(event())
        new = delivery(event("2", 2, "active"), "temporary", "accepted")
        expected = [new["event"]]
        runs = [reconcile(list(batch), expected) for batch in itertools.permutations([old, new, new])]
        self.assertTrue(all(result == runs[0] for result in runs))
        self.assertEqual(runs[0]["duplicate_deliveries"], 1)
        self.assertEqual(runs[0]["findings"][0]["observed"], [2, "active"])
        self.assertEqual(runs[0]["findings"][0]["result"], "match")

    def test_conflicting_event_id_quarantines_all_affected_subjects(self):
        one = delivery(event())
        two = delivery(event(subject="b"))
        latest = delivery(event("2", 2, "active"))
        out = reconcile([latest, one, two], [latest["event"], two["event"]])
        self.assertEqual([row["result"] for row in out["findings"]], ["conflict", "conflict"])
        self.assertTrue(all(row["observed"] is None for row in out["findings"]))

    def test_equal_revision_disagreement_is_not_last_writer_wins(self):
        out = reconcile([delivery(event()), delivery(event("2", state="active"))], [])
        self.assertEqual(out["findings"][0]["result"], "conflict")

    def test_provider_namespaces_do_not_collide(self):
        out = reconcile([delivery(event()), delivery(event(provider="q", state="active"))], [])
        self.assertEqual([row["result"] for row in out["findings"]], ["unexpected", "unexpected"])

    def test_reconciliation_reports_ahead_behind_divergent_missing(self):
        out = reconcile([delivery(event(revision=2)), delivery(event("2", subject="b")),
                         delivery(event("3", state="active", subject="c"))],
                        [event(), event("2", 2, subject="b"), event("3", subject="c"),
                         event("4", subject="d")])
        self.assertEqual([row["result"] for row in out["findings"]],
                         ["ahead", "behind", "divergent", "missing"])

    def test_retries_have_no_side_effect(self):
        self.assertEqual(retry_outcome(["temporary"]), "pending_retry")
        self.assertEqual(retry_outcome(["temporary"] * 3), "exhausted")
        self.assertEqual(retry_outcome(["permanent"]), "permanent")
        for bad in (["temporary"] * 4, ["accepted", "temporary"], [None]):
            with self.assertRaises(ValueError):
                retry_outcome(bad)
        out = reconcile([delivery(event(), "temporary", "permanent")], [event()])
        self.assertEqual(out["findings"][0]["result"], "missing")

    def test_closed_version_and_fields(self):
        for row in (dict(event(), version="future"), dict(event(), payload="not allowed"),
                    dict(event(), revision=True), dict(event(), subject="unversioned"),
                    dict(event(), state={})):
            with self.assertRaises(ValueError):
                reconcile([delivery(row)], [])
        with self.assertRaises(ValueError):
            reconcile([], [event(), event("2")])

    def test_cli(self):
        directory = Path(__file__).resolve().parent
        out = subprocess.check_output([sys.executable, directory / "replay.py",
                                       directory / "example.synthetic.json"])
        result = json.loads(out)
        self.assertEqual(result["mode"], "dry_run")
        self.assertEqual(result["duplicate_deliveries"], 1)


if __name__ == "__main__":
    unittest.main()
