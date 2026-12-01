"""Pure reducer. Every grade is checked against the same pinned rubric."""

import hashlib
import json
import re

TOKEN = re.compile(r"synthetic-[a-z0-9-]{1,63}")
VERSION = re.compile(r"[1-9][0-9]{0,5}\.[0-9]{1,6}\.[0-9]{1,6}")


def _object(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError("unexpected object fields")


def _token(value):
    if type(value) is not str or not TOKEN.fullmatch(value):
        raise ValueError("expected synthetic token")
    return value


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _scores(value, criteria):
    _object(value, criteria)
    for score in value.values():
        if type(score) is not int or not 0 <= score <= 2:
            raise ValueError("score outside rubric scale")
    return value


def compare(rubric, batch):
    """Compare supplied shadow grades; do not produce authoritative results."""
    _object(rubric, ("schema", "rubric_id", "version", "criteria", "anchors"))
    if rubric["schema"] != "practical-rubric-1":
        raise ValueError("unsupported rubric schema")
    _token(rubric["rubric_id"])
    if type(rubric["version"]) is not str or not VERSION.fullmatch(rubric["version"]):
        raise ValueError("invalid rubric version")
    criteria = rubric["criteria"]
    if type(criteria) is not list or not 1 <= len(criteria) <= 16:
        raise ValueError("invalid criterion count")
    if len(set(map(_token, criteria))) != len(criteria):
        raise ValueError("duplicate criterion")
    anchors = rubric["anchors"]
    if type(anchors) is not dict or not 2 <= len(anchors) <= 100:
        raise ValueError("invalid anchor count")
    for case_id, expected in anchors.items():
        _token(case_id)
        _scores(expected, criteria)

    rubric_digest = _digest(rubric)
    _object(batch, ("schema", "rubric_digest", "graders"))
    if batch["schema"] != "practical-shadow-batch-1" or batch["rubric_digest"] != rubric_digest:
        raise ValueError("batch does not bind to this rubric")
    graders = batch["graders"]
    if type(graders) is not dict or len(graders) != 2:
        raise ValueError("require exactly two distinct grader tokens")
    for grader, rows in graders.items():
        _token(grader)
        _object(rows, anchors)
        for row in rows.values():
            _scores(row, criteria)

    grader_a, grader_b = sorted(graders)
    both_exact = grader_agree = 0
    grader_matches = dict.fromkeys((grader_a, grader_b), 0)
    review = []
    for case_id, expected in sorted(anchors.items()):
        for criterion in sorted(criteria):
            a = graders[grader_a][case_id][criterion]
            b = graders[grader_b][case_id][criterion]
            e = expected[criterion]
            both_exact += a == b == e
            grader_agree += a == b
            grader_matches[grader_a] += a == e
            grader_matches[grader_b] += b == e
            if a != b or a != e:
                reason = "grader-disagreement" if a != b else "shared-anchor-miss"
                review.append({
                    "case_id": case_id, "criterion": criterion, "reason": reason,
                    "scores": {grader_a: a, grader_b: b}, "anchor": e,
                })
    return {
        "schema": "practical-shadow-report-1",
        "mode": "synthetic-advisory-only",
        "rubric_id": rubric["rubric_id"],
        "rubric_version": rubric["version"],
        "rubric_digest": rubric_digest,
        "cells": len(anchors) * len(criteria),
        "grader_agreements": grader_agree,
        "both_match_anchor": both_exact,
        "anchor_matches_by_grader": grader_matches,
        "review": review,
    }
