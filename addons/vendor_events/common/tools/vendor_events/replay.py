"""Offline Firestarter reference implementation for synthetic provider events."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

VERSION = "synthetic-vendor-event/1"
TOKEN = re.compile(r"fixture-[a-z0-9-]{1,40}")
STATES = frozenset(("pending", "active", "inactive"))
OUTCOMES = frozenset(("temporary", "accepted", "permanent"))
MAX_DELIVERIES = 1000
MAX_ATTEMPTS = 3
KEYS = {"version", "provider", "subject", "event_id", "revision", "state"}


def _token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def _event(row):
    if type(row) is not dict or row.keys() != KEYS or row["version"] != VERSION:
        raise ValueError("unsupported event envelope")
    for field in ("provider", "subject", "event_id"):
        if not _token(row[field]):
            raise ValueError("fixture tokens required")
    if type(row["revision"]) is not int or not 1 <= row["revision"] <= 10**9:
        raise ValueError("invalid revision")
    if not isinstance(row["state"], str) or row["state"] not in STATES:
        raise ValueError("invalid state")
    return tuple(row[field] for field in ("provider", "subject", "event_id", "revision", "state"))


def retry_outcome(attempts):
    """Classify a fixed synthetic transcript, never invoking an external service."""
    if type(attempts) is not list or not 1 <= len(attempts) <= MAX_ATTEMPTS:
        raise ValueError("invalid retry transcript")
    if any(not isinstance(x, str) or x not in OUTCOMES for x in attempts):
        raise ValueError("invalid retry outcome")
    if any(x != "temporary" for x in attempts[:-1]):
        raise ValueError("attempt after terminal result")
    tail = attempts[-1]
    if tail != "temporary":
        return tail
    return "exhausted" if len(attempts) == MAX_ATTEMPTS else "pending_retry"


def reconcile(deliveries, expected):
    """Pure replay; expected is a synthetic authoritative snapshot, not a repair queue."""
    for rows in (deliveries, expected):
        if type(rows) is not list or len(rows) > MAX_DELIVERIES:
            raise ValueError("invalid batch")
    expected_state = {}
    for row in expected:
        provider, subject, _, revision, state = _event(row)
        key = provider, subject
        if key in expected_state:
            raise ValueError("duplicate authoritative subject")
        expected_state[key] = revision, state

    accepted = defaultdict(set)
    accepted_count = 0
    retry_counts = defaultdict(int)
    for delivery in deliveries:
        if type(delivery) is not dict or delivery.keys() != {"event", "attempts"}:
            raise ValueError("invalid delivery")
        provider, subject, event_id, revision, state = _event(delivery["event"])
        outcome = retry_outcome(delivery["attempts"])
        retry_counts[outcome] += 1
        if outcome == "accepted":
            accepted_count += 1
            accepted[provider, event_id].add((subject, revision, state))

    collisions = set()
    history = defaultdict(lambda: defaultdict(set))
    for (provider, _), bodies in accepted.items():
        if len(bodies) != 1:
            collisions.update((provider, subject) for subject, _, _ in bodies)
            continue
        subject, revision, state = next(iter(bodies))
        history[provider, subject][revision].add(state)

    findings = []
    for provider, subject in sorted(expected_state.keys() | history.keys() | collisions):
        key = provider, subject
        revisions = history.get(key, {})
        if key in collisions or any(len(states) != 1 for states in revisions.values()):
            result = "conflict"
            observed = None
        else:
            latest = max(revisions) if revisions else None
            observed = [latest, next(iter(revisions[latest]))] if latest is not None else None
            wanted = expected_state.get(key)
            if wanted is None:
                result = "unexpected"
            elif observed is None:
                result = "missing"
            elif tuple(observed) == wanted:
                result = "match"
            elif latest < wanted[0]:
                result = "behind"
            elif latest > wanted[0]:
                result = "ahead"
            else:
                result = "divergent"
        findings.append({"provider": provider, "subject": subject, "result": result,
                         "observed": observed, "expected": expected_state.get(key)})
    return {"mode": "dry_run", "duplicate_deliveries": accepted_count - sum(
        len(bodies) for bodies in accepted.values()), "retry_outcomes": dict(sorted(retry_counts.items())),
        "findings": findings}


def main(argv):
    if len(argv) != 1:
        print("usage: replay.py SYNTHETIC-FIXTURE.json", file=sys.stderr)
        return 2
    try:
        with Path(argv[0]).open("rb") as handle:
            data = handle.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("fixture too large")
        fixture = json.loads(data)
        if type(fixture) is not dict or fixture.keys() != {"deliveries", "expected"}:
            raise ValueError("invalid fixture")
        print(json.dumps(reconcile(**fixture), sort_keys=True, indent=2))
    except (OSError, RecursionError, ValueError):
        print("invalid synthetic fixture", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
