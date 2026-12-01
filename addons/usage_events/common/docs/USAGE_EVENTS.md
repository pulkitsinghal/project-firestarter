# Synthetic usage events, schema 1

This is a local, offline replay contract for synthetic fixtures, not a
telemetry endpoint. Never pass real person, access-link, or attempt data;
fixture-token syntax is not proof of de-identification. There is no collection,
dashboard, storage, transport, cross-batch deduplication, or deployment.

Each batch contains a complete prefix of each included attempt. The envelope
is exactly `{"schema":1,"events":[...]}`. Each event has exactly these fields:

| Field | Meaning |
|---|---|
| `event` | Stable event token, `fx_e_` followed by eight lowercase hex digits. Identical retry rows deduplicate, conflicting rows reject the batch. |
| `person` | Opaque synthetic person token `fx_p_` plus eight hex digits. A person may use several links or make several attempts. |
| `link` | Opaque synthetic access-link token `fx_l_` plus eight hex digits, not a URL or credential. A link may be shared by multiple people. |
| `attempt` | Opaque synthetic attempt token `fx_a_` plus eight hex digits; one fixed person/link pair and one lifecycle. |
| `sequence` | Contiguous positive integer scoped to an attempt, starting at 1. Transport can deliver rows out of order. |
| `kind` | `started`, `resumed`, `graded`, or `completed`. |

The allowed lifecycle is start, then zero or more resumes, then grade, then
complete. The last two steps are each optional for in-progress prefixes.
A second grade or completion, sequence reuse/gaps, and a changed person/link
binding are rejected. This v1 contract carries no grade values or timestamps.
Output contains deterministic aggregate counts only, including distinct people,
links, attempts, events and per-stage counts. There are no token breakdowns.

From the generated project root, use the repository's existing Python
development container to run `python -B -m tools.usage_events`. For example,
pipe this exact synthetic line on stdin:

```json
{"schema":1,"events":[{"event":"fx_e_00000001","person":"fx_p_00000001","link":"fx_l_00000001","attempt":"fx_a_00000001","sequence":1,"kind":"started"}]}
```

On success it emits one JSON summary, including `people: 1`, `access_links: 1`,
`attempts: 1`, and `events_by_kind.started: 1`. A duplicate event with changed
fields exits 2, emits no summary, and prints only a fixed error. For recovery,
fix the synthetic fixture and rerun; there is no partial write to undo.
