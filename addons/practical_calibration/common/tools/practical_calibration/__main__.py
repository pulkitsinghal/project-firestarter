"""Print a synthetic calibration report to stdout, or fail without a report."""

import argparse
import json
from pathlib import Path

from .calibration import compare


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _load(path):
    with Path(path).open("rb") as source:
        raw = source.read(262145)
    if len(raw) > 262144:
        raise ValueError("input too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rubric")
    parser.add_argument("shadow_batch")
    args = parser.parse_args()
    try:
        report = compare(_load(args.rubric), _load(args.shadow_batch))
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "Calibration input rejected; no report emitted.\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
