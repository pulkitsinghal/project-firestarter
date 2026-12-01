# Modular engineering pipeline

These independent, default-off add-ons stamp the same way across all stacks.
They perform local analysis only. None grants runtime access, runs a model,
deploys anything, writes application records, or issues credentials.

| Opt-in flag | Evidence produced |
|---|---|
| `include_release_receipt=yes` | Separate tested, cleared, published and live-verified states for an exact build. Consumes already-observed evidence; it is not a promotion gate or authority. |
| `include_vendor_events=yes` | Offline replay of synthetic deliveries and dry-run reconciliation. Duplicate events are deduplicated and ambiguous changes are quarantined. |
| `include_practical_calibration=yes` | Versioned synthetic rubric and comparison of shadow grader scores with anchors. Disagreement and shared anchor misses stay visible. |
| `include_usage_events=yes` | Usage replay and aggregate counts keeping people, access links, and attempts distinct. Unknown or legacy identities must not be guessed. |

Enable individually with `--set include_<module>=yes` when generating a
project. The generated `tools/` directory contains each module's entry point
and tests; refer to its README or the usage events guide in generated `docs/`.

**Public/private boundary:** public templates carry examples, contracts and
synthetic fixtures only. Put real provider wiring, authorization, production
data mappings and operator workflows in a separately reviewed private overlay.
Do not send production records through the synthetic tools. Use the owning
project's approved release controls, retention rules and read-only indicators
before attaching an integration.
