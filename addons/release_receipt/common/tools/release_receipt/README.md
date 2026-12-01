# Release evidence receipt (offline reference)

This provider-neutral, synthetic-only reference separates a tested build from a
cleared candidate, an observed publish, and an independently observed live
verification. It is not an approval, attestation verifier, deployment tool,
rollback trigger, or evidence store. Do not give it provider tokens, customer
records, URLs, account IDs, or raw logs. Wire observations only through the
actual project's trusted controller, which independently authenticates evidence
and binds it to the exact commit, immutable artifact digest, and target.
Required test inventory, clearance rules and live probes are project policy,
not supplied by this reducer.

From this directory, use the equivalent of `python3 receipt.py < receipt.json`
in the project container. The accepted shape is `{"schema":"release-receipt-1",
"build":{"commit":"<40 or 64 lowercase hex>","artifact":"sha256:<64 lowercase
hex>","target":"<opaque token>"},"observations":[...]}`. Each observation
contains that exact `build`, one next `stage` (`tested`, `cleared`, `published`,
`verified_live`), `result` (`pass` or `fail`), and a distinct opaque `evidence`
reference. Include only the contiguous prefix the controller observed. Exit 0
means valid with no observed failures, **not live**; require `verified_live:
true` for the final milestone. Exit 1 means an observed failure; exit 2 means
invalid input. The tool has no external side effects.

## Synthetic cutover rehearsal and recovery

1. Pin a fictional build and target. Attach a passing local gate observation:
   expect `reached: tested` and `verified_live: false`.
2. Add the separately vouched controller clearance, then the publish
   acknowledgment: expect `reached: published`, still not verified live.
3. Bind an independent live version/critical-path observation to the exact
   artifact and target. A mismatch is invalid and must not be reported as
   verified. A matching failed probe keeps the published milestone and returns
   `review_recovery`; do not guess that anything has already rolled back.
4. Rehearse identifying the immutable last-known-good artifact, checking state
   compatibility, and deciding whether the existing rollback runbook authorizes
   re-promotion or requires repair first. Verify the recovery separately
   against a new receipt for the rollback artifact. Do not silently replace the
   history of the failed attempt.
