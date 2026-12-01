import json
import subprocess
import sys
import unittest

from . import ContractError, MAX_BYTES, MAX_EVENTS, summarize


def event(n=1, person=1, link=1, attempt=1, sequence=1, kind="started"):
    return dict(
        event=f"fx_e_{n:08x}", person=f"fx_p_{person:08x}", link=f"fx_l_{link:08x}",
        attempt=f"fx_a_{attempt:08x}", sequence=sequence, kind=kind,
    )


def envelope(*events):
    return {"schema": 1, "events": list(events)}


class UsageEventContract(unittest.TestCase):
    def test_roles_are_independent_and_retries_deduplicate_after_reordering(self):
        started = event()
        completed = event(5, sequence=5, kind="completed")
        rows = [
            completed, event(6, link=2, attempt=2), started,
            event(7, person=2, attempt=3), event(3, sequence=3, kind="resumed"),
            completed.copy(), event(4, sequence=4, kind="graded"),
            event(2, sequence=2, kind="resumed"),
        ]
        expected = {
            "schema": 1, "people": 2, "access_links": 2, "attempts": 3,
            "distinct_events": 7, "duplicate_events": 1,
            "events_by_kind": {"started": 3, "resumed": 2, "graded": 1, "completed": 1},
            "attempts_by_latest_kind": {"started": 2, "resumed": 0, "graded": 0, "completed": 1},
        }
        self.assertEqual(summarize(envelope(*rows)), expected)
        self.assertEqual(summarize(envelope(*reversed(rows))), expected)

    def test_in_progress_prefixes_and_empty_batch(self):
        self.assertEqual(summarize(envelope())["attempts"], 0)
        report = summarize(envelope(event(), event(2, sequence=2, kind="resumed")))
        self.assertEqual(report["attempts_by_latest_kind"]["resumed"], 1)
        report = summarize(envelope(event(), event(2, sequence=2, kind="graded")))
        self.assertEqual(report["attempts_by_latest_kind"]["graded"], 1)

    def test_id_conflict_gap_duplicate_sequence_and_attempt_rebind_fail_closed(self):
        for rows, message in [
            ([event(), event(kind="resumed")], "identifier conflict"),
            ([event(), event(2, sequence=3, kind="graded")], "duplicate sequence or missing"),
            ([event(), event(2)], "duplicate sequence or missing"),
            ([event(), event(2, person=2, sequence=2, kind="graded")], "binding conflict"),
            ([event(), event(2, link=2, sequence=2, kind="graded")], "binding conflict"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ContractError, message):
                summarize(envelope(*rows))

    def test_out_of_state_grade_and_completion_are_rejected(self):
        for rows in [
            [event(kind="resumed")],
            [event(), event(2, sequence=2, kind="completed")],
            [event(), event(2, sequence=2, kind="graded"), event(3, sequence=3, kind="graded")],
            [event(), event(2, sequence=2, kind="graded"), event(3, sequence=3, kind="completed"),
             event(4, sequence=4, kind="resumed")],
        ]:
            with self.subTest(rows=rows), self.assertRaisesRegex(ContractError, "lifecycle"):
                summarize(envelope(*rows))

    def test_strict_bounds_and_role_specific_fixture_tokens(self):
        for value in [
            {"schema": True, "events": []}, {"schema": 1, "events": [], "metadata": {}},
            envelope({**event(), "email": "fixture@example.invalid"}),
            envelope({**event(), "link": "https://example.invalid/link"}),
            envelope({**event(), "link": "fx_p_00000001"}),
            envelope({**event(), "sequence": True}),
            envelope({**event(), "kind": []}),
            envelope(*[event()] * (MAX_EVENTS + 1)),
        ]:
            with self.subTest(case=type(value).__name__), self.assertRaises(ContractError):
                summarize(value)

    def cli(self, raw):
        return subprocess.run(
            [sys.executable, "-B", "-m", "tools.usage_events"], input=raw, capture_output=True,
            check=False,
        )

    def test_real_entrypoint_accepts_reordered_batch_without_echoing_tokens(self):
        payload = envelope(event(2, sequence=2, kind="graded"), event())
        response = self.cli(json.dumps(payload).encode())
        self.assertEqual(response.returncode, 0)
        self.assertEqual(response.stderr, b"")
        self.assertNotIn(b"fx_", response.stdout)
        self.assertEqual(json.loads(response.stdout), summarize(payload))

    def test_real_entrypoint_rejects_bad_or_oversized_input_without_echo(self):
        for payload in [
            b'{"schema":1,"schema":1,"events":[]}', b'<input-marker>', b'\xff',
            b' ' * (MAX_BYTES + 1),
            json.dumps(envelope({**event(), "person": "do-not-echo-example-marker"})).encode(),
        ]:
            response = self.cli(payload)
            self.assertEqual(response.returncode, 2)
            self.assertEqual(response.stdout, b"")
            self.assertTrue(response.stderr.startswith(b"usage-events: "))
            self.assertNotIn(b"marker", response.stderr)
