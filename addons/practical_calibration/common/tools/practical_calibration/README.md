# Practical calibration (synthetic reference)

An offline, opt-in companion to the deterministic agent eval harness. A separate
grader or evaluator provides ordinal criterion scores for each fixed synthetic
anchor; this module compares the two complete scorecards to each other and to
the pinned rubric anchors. It does not run submissions, call a model, score real
learners, set a pass threshold, assert grader independence, or grant credentials.

Scale: 0 = absent, 1 = partial, 2 = meets the anchor. The two sorting examples
are deliberately artificial. The first produces a shared anchor miss despite
grader agreement; the second produces a grader disagreement. Neither is evidence
of real-world validity or psychometric calibration.

From the generator repository, with a preloaded Python 3.12 image:

```sh
TOOLS=addons/practical_calibration/common/tools
docker run --rm --pull=never --network=none -v "$PWD/$TOOLS:/tools:ro" -w /tools \
  python:3.12-slim python -B -m practical_calibration \
  practical_calibration/fixtures/rubric.json practical_calibration/fixtures/shadow-batch.json
docker run --rm --pull=never --network=none -v "$PWD/$TOOLS:/tools:ro" -w /tools \
  python:3.12-slim python -B -m unittest discover -s practical_calibration/tests -v
```

Acceptance: 4 evidence/criterion cells, 3 grader agreements, 2 cells in which
both graders match the anchor. The report names the two review cells without
passing or failing anyone. A missing score or a stale rubric digest yields exit
2 and no report. Reports are deterministic, and the canonical rubric digest
binds schema, ID, version, criteria, and all anchors (UTF-8 compact sorted-key
JSON, no trailing newline). When criteria or anchors change, bump the rubric
version, regenerate its digest, and collect a fresh batch. The digest is an
integrity check, not an authentication signature; pin the approved rubric
outside any untrusted grader input.

Enable with `--set include_practical_calibration=yes` at generation time.
From the generated root, the equivalent module directory is `tools/practical_calibration`.
For a private pilot, keep approved tasks, educator labels, and submission data
outside this public template. Use a separate privacy-reviewed adapter and
validate real population performance and independent rater procedures before
allowing any operational use. Synthetic tokens are not a privacy scanner; never
put real identifiers or records in the reference. Uninstall by omitting the
add-on; there is no database, migration, service, or stored state to roll back.
