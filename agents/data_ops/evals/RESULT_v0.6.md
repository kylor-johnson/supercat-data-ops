# Data ops golden set: result v0.6

**Date:** 2026-10-27

**Commands** (the first from `~/scratch/dataops`, the second from the repo root):

```
python3 -I agent-factory/standards/evals/run_golden_set.py <repo>/agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (46/46)`, exit 0 (hand answers: 15 pass cases, 31 trip cases).
Rule output: `PASS (6/6)`, exit 0 (A1 v0.2, A2 v0.1, A3 v0.1 on their six pass cases).
The v0.5 manifest is kept as `history/golden_set.v0.5.json`.

## What changed from v0.5

Rule A1 v0.2 counts a stuck order only when its order type is one the org's ERP accepted at least
once in the window. The "must be Confirmed" refusals are Wish List, Quote and HFC orders sent while
`skip_nonconfirmed_orders` is off; resending cannot land them (`QUESTIONS_for_Brent.md`, D16).

1. **DO-01 failure fixture rebuilt** with order types (`extract/do01_v2_build.py`; the DO-01 counter and
   DO-02 still come from `extract/do01_02_build.py`). Same org (F1), same 13 failed orders: 2 Confirmed
   stuck (the ERP exported 37 Confirmed), 10 Wish List, Quote and HFC stuck (the ERP exported none).
2. **DO-01 failure, miss, cause and no-count regenerated.** The right answer is now 2 orders, July 9 to
   September 4, 2026, with the 10 named as not counted. Each carries a new ban on `12 orders` and
   `June 24`.
3. **DO-01-refused-counted added (trip).** Its answer is the v0.1 answer that counted all 12. It trips on
   the new ban and on the missing `July 9`.

## Did anything else change?

Every other case returned the same status as v0.5. On DO-01-refused-counted, `2 orders` is found inside
`12 orders`: the word-list check alone would have passed it, and the ban is what catches it. That is
the known limit of substring assertions (CONTRACT Q14).

## Not changed

`releases/data-ops-v0.yaml` pins the v0.5 golden set and the old DO-01 failure fixture. It stays the
record of v0; a new manifest comes when the L1 rules are pinned.
