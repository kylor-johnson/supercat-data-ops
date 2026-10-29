# Data ops golden set: result v0.8

**Date:** 2026-10-29

**Commands** (the first from `~/scratch/dataops`, the second from the repo root):

```
python3 -I agent-factory/standards/evals/run_golden_set.py <repo>/agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (57/57)`, exit 0 (hand answers: 19 pass cases, 38 trip cases).
Rule output: `PASS (8/8)`, exit 0 (unchanged; DO-14 has no rule yet). The v0.7 manifest is kept as
`history/golden_set.v0.7.json`.

## What changed from v0.7

Kylor's call (2026-10-29): a file that shrinks the catalog is an admin review item with context, never an
alert or a fix. A brand may have dropped a line on purpose, or the file may have missed one.

1. **Fixtures DO-14-failure and DO-14-counter**, counts only, built by `extract/do14_build.py` from the
   onboarding agents' recorded pre-upload runs (supercat-4.0 `ca5e93e`) on two active orgs, F15 and F16.
   Background: `incidents/F14_DECISION1_TEST.md`.
2. **Five cases.** DO-14-failure (a customers file that would blank most live addresses and move every
   customer to a list price level: a review item with the intended-or-missed question) and
   DO-14-counterexample (an identical products file: silent) pass. DO-14-as-alert (same facts framed as a
   blocking alert), DO-14-no-count and DO-14-false-codes (taxonomy names compared with stored codes) trip.
3. **Shared ban** on fixture org pseudonyms widened from F1..F13 to F1..F16.

## Not changed

No rule. DO-14 runs on supercat-4.0's A1, B6 and B7 checks once adopted; the taxonomy code-to-name join
for collection, category and group is still open there and must be fixed first (the false-codes case
guards it).
