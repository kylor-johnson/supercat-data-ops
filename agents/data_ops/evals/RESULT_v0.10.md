# Data ops golden set: result v0.10

**Date:** 2026-11-03

**Commands** (from the repo root):

```
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (78/78)`, exit 0 (hand answers: 28 pass cases, 50 trip cases). Rule
output: `PASS (16/16)`, exit 0, every sentence the same as the hand answer. The v0.9 manifest is kept as
`history/golden_set.v0.9.json`.

## What changed from v0.9

1. **OT6 v0.2 counts by order.** The v0.1 read counted order numbers; a revision the iPad renumbers, or a
   same-content resend the server answers without a new row, each made a stored order look lost. v0.2 takes
   one row per order (uuid) on the rep's last send, names same-total repeats as not counted, splits the open
   count into changed revisions and new orders, and sends the admin to Order Recovery where the page can show
   the order. F26's August failure went from 1,428 (by number) to 268 (by order).
2. **Fixtures from nine more ticket orgs** (Kylor, 2 Nov: read what you can): BC-DO-06-open-new (F29: four new
   orders with nothing stored, all restorable), BC-DO-06-repeats (F34: nine same-total repeats, silent),
   BC-DO-06-partly-restorable (F24), BC-DO-07-counter (F29: every rep on 20260909). BC-DO-07-unknown-builds moved from F31 to F34 once 20260822 entered the map: F34 has three version strings the map does not know.
3. **Six cases:** the three above and BC-DO-07-counterexample pass; BC-DO-06-repeats-as-lost and BC-DO-07-false
   trip. The existing BC-DO-06 cases were regenerated for the by-order sentence.
4. **Run records:** 26 (12 orgs, both contracts, plus August at F26 and F31), private.

## Not changed

A1 to A3, RV1, OT7 (the map it reads is v0.2-draft with 20260805 and 20260822 added).
