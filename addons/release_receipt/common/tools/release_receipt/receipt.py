"""Offline reducer for trusted release observations; never talks to a provider."""

import json
import re
import sys

STAGES = ("tested", "cleared", "published", "verified_live")
GIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
ARTIFACT = re.compile(r"sha256:[0-9a-f]{64}")
TOKEN = re.compile(r"[a-z][a-z0-9_-]{0,63}")


def validate_shape(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError("invalid object fields")


def matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def validate_identity(value):
    validate_shape(value, ("commit", "artifact", "target"))
    for field, pattern in (("commit", GIT), ("artifact", ARTIFACT), ("target", TOKEN)):
        if not matches(value[field], pattern):
            raise ValueError("invalid build identity")


def reduce_receipt(document):
    validate_shape(document, ("schema", "build", "observations"))
    if document["schema"] != "release-receipt-1":
        raise ValueError("unknown schema")
    validate_identity(document["build"])
    observations = document["observations"]
    if type(observations) is not list or len(observations) > len(STAGES):
        raise ValueError("invalid observation count")

    reached = "unverified"
    failure = None
    evidence = set()
    for stage, observation in zip(STAGES, observations):
        validate_shape(observation, ("stage", "build", "result", "evidence"))
        validate_identity(observation["build"])
        if observation["stage"] != stage or observation["build"] != document["build"]:
            raise ValueError("observation out of sequence or mismatched build")
        if not matches(observation["evidence"], TOKEN) or observation["evidence"] in evidence:
            raise ValueError("invalid or reused evidence reference")
        evidence.add(observation["evidence"])
        if failure is not None:
            raise ValueError("successor observation after failure")
        if observation["result"] == "pass":
            reached = stage
        elif observation["result"] == "fail":
            failure = stage
        else:
            raise ValueError("invalid observation result")
    return {
        "build": document["build"],
        "reached": reached,
        "failed_stage": failure,
        "verified_live": reached == "verified_live",
        "next_action": (
            "review_recovery" if failure in {"published", "verified_live"}
            else "hold" if failure is not None
            else "complete" if reached == "verified_live"
            else STAGES[len(observations)]
        ),
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def main():
    try:
        raw = sys.stdin.buffer.read(16385)
        if len(raw) > 16384:
            raise ValueError("receipt too large")
        result = reduce_receipt(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, RecursionError) as error:
        # Do not repeat parser messages or echo untrusted input.
        code = "invalid_json" if isinstance(error, (json.JSONDecodeError, UnicodeError)) else "invalid_receipt"
        print(json.dumps({"error": code}), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 1 if result["failed_stage"] is not None else 0


if __name__ == "__main__":
    raise SystemExit(main())
