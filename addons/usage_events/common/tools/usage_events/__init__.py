"""Offline synthetic-only contract. No collection, persistence, or telemetry."""
from __future__ import annotations

import re
from collections import Counter

MAX_EVENTS = 10_000
MAX_BYTES = 2_000_000
FIELDS = frozenset({"event", "person", "link", "attempt", "sequence", "kind"})
KINDS = ("started", "resumed", "graded", "completed")
ROLES = {"event": "e", "person": "p", "link": "l", "attempt": "a"}
TRANSITIONS = {
    None: {"started"},
    "started": {"resumed", "graded"},
    "resumed": {"resumed", "graded"},
    "graded": {"completed"},
    "completed": set(),
}


class ContractError(ValueError):
    """Fixed messages deliberately do not contain input values."""


def summarize(document: object) -> dict:
    """Replay a complete ordered-per-attempt synthetic batch; emit aggregate counts."""
    if (
        type(document) is not dict
        or set(document) != {"schema", "events"}
        or type(document["schema"]) is not int
        or document["schema"] != 1
        or type(document["events"]) is not list
    ):
        raise ContractError("invalid envelope")
    if len(document["events"]) > MAX_EVENTS:
        raise ContractError("batch too large")
    seen = {}
    by_attempt = {}
    for row in document["events"]:
        if type(row) is not dict or set(row) != FIELDS:
            raise ContractError("invalid event fields")
        if any(
            type(row[field]) is not str
            or re.fullmatch(r"fx_" + prefix + r"_[0-9a-f]{8}", row[field]) is None
            for field, prefix in ROLES.items()
        ):
            raise ContractError("only role-specific synthetic tokens are accepted")
        if type(row["sequence"]) is not int or not 1 <= row["sequence"] <= MAX_EVENTS:
            raise ContractError("invalid sequence")
        if type(row["kind"]) is not str or row["kind"] not in KINDS:
            raise ContractError("invalid event kind")
        event = row["event"]
        if event in seen:
            if seen[event] != row:
                raise ContractError("event identifier conflict")
            continue
        seen[event] = row
        by_attempt.setdefault(row["attempt"], []).append(row)

    states = Counter()
    persons, links = set(), set()
    for rows in by_attempt.values():
        first = rows[0]
        pair = (first["person"], first["link"])
        persons.add(pair[0])
        links.add(pair[1])
        status = None
        for index, row in enumerate(sorted(rows, key=lambda item: item["sequence"]), 1):
            if (row["person"], row["link"]) != pair:
                raise ContractError("attempt binding conflict")
            if row["sequence"] != index:
                raise ContractError("duplicate sequence or missing event")
            if row["kind"] not in TRANSITIONS[status]:
                raise ContractError("invalid lifecycle transition")
            status = row["kind"]
        states[status] += 1

    events = Counter(row["kind"] for row in seen.values())
    return {
        "schema": 1,
        "people": len(persons),
        "access_links": len(links),
        "attempts": len(by_attempt),
        "distinct_events": len(seen),
        "duplicate_events": len(document["events"]) - len(seen),
        "events_by_kind": {kind: events[kind] for kind in KINDS},
        "attempts_by_latest_kind": {kind: states[kind] for kind in KINDS},
    }
