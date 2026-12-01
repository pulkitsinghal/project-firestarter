# Synthetic vendor event replay (offline)

This public reference module has no network, storage writes, live vendor
integration, webhook endpoint, or repair action. Fixtures must use synthetic
tokens; a token prefix is a format check, not privacy detection. Do not put
customer identifiers, vendor payloads, secrets or production evidence here.

Contract v1 models full-state snapshots, not deltas. Revisions are comparable
only within a provider/subject. Exact successful redeliveries are deduplicated
by provider/event ID. Conflicting bodies for that ID quarantine affected
subjects; disagreeing successful snapshots at the same revision also
quarantine the subject. The highest non-conflicting revision wins regardless
of arrival order. For retries, a synthetic transcript can report temporary,
accepted or permanent outcomes, with three attempts maximum; nothing retries
on a clock or crosses a service boundary.

The dry-run compares observed snapshots against explicit expected snapshots;
it reports match, missing, unexpected, behind, ahead, divergent, or conflict.
No output is a command to repair anything. A future private adapter owns
provider authentication, real payload validation, durable deduplication,
provider chronology guarantees, retention, and any separate repair approval.

From this directory, using the repository's Python container:
```sh
docker run --rm -v "$PWD:/app:ro" -w /app python:3.12-slim \
  python -B -m unittest -v
docker run --rm -v "$PWD:/app:ro" -w /app python:3.12-slim \
  python -B replay.py example.synthetic.json
```

The example verifies duplicate/out-of-order handling and reports the missing
synthetic subject without applying a repair. An invalid fixture exits 2 without
printing fixture content. A valid report exits 0, even when it finds drift.
