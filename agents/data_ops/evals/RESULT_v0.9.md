# Data ops golden set: result v0.9

**Date:** 2026-11-02

**Commands** (from the repo root):

```
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (72/72)`, exit 0 (hand answers: 24 pass cases, 48 trip cases).
Rule output: `PASS (13/13)`, exit 0 (A1, A2, A3, RV1 as before; OT6 and OT7 new, every sentence the same as
the hand answer). The v0.8 manifest is kept as `history/golden_set.v0.8.json`.

## What changed from v0.8

Order truth, step 3 of `../plan/ORDER_TRUTH.md` §6 (harness inventory, test lines and findings in
`../plan/HARNESS_INVENTORY_ORDER_TRUTH.md`).

1. **Two rules on templates.** `rules/bc_do_06_sent_not_stored.py` (OT6 v0.1) and
   `rules/bc_do_07_exposed_builds.py` (OT7 v0.1). Sentences come from `rules/templates.json` (v0.1), which
   names its facts; `common.fill()` refuses a template whose fact the read did not produce; `common.check_banned()`
   runs `rules/banned_claims.json` on every sentence before it is returned. The build-to-defect map is data
   (`rules/build_defect_map.json`, v0.1-draft).
2. **Five fixtures** from reads of 2026-11-02 on three active orgs (F26, F31, and F37 for run records only):
   BC-DO-06 failure (F26, August: 1,428 revisions received and never stored), counterexample (F26, Sep to
   Nov: silent), renumbered (F31: four revisions the server stored under its own next number, silent);
   BC-DO-07 failure (F26: 4 of 34 reps exposed), unknown builds (F31: 5 of 100 on an unmapped build, not
   checked).
3. **Fifteen cases.** Five pass; ten trip: miss, false, renumbered-as-lost, cause, no-count and drafts-as-sent
   for BC-DO-06; miss, unknown-as-safe, cause and no-count for BC-DO-07.
4. **Run records.** `rules/run_order_truth.py` writes one record per run (contract and template version, rule
   version, inputs, N of M, sentence, facts used, banned hits, gaps) to the private folder: 7 records.

## Not changed

A1 to A3 and RV1. DO-04 keeps its fixtures and no rule: its read (drafts) is now known to carry sync times,
not submissions, so BC-DO-06 supersedes it as the "sent, not stored" check.
