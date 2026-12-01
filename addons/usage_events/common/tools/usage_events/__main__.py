"""Read only stdin, write only synthetic aggregate results or bounded errors."""
import json
import sys

from . import ContractError, MAX_BYTES, summarize


def strict_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ContractError("duplicate JSON key")
        result[key] = value
    return result


def main():
    if sys.argv[1:]:
        print("Usage: python -B -m tools.usage_events < events.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ContractError("input too large")
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
        output = summarize(value)
    except ContractError as exc:
        print(f"usage-events: {exc}", file=sys.stderr)
        return 2
    except (ValueError, RecursionError):
        print("usage-events: invalid JSON", file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
