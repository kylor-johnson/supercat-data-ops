# Data ops golden set: result v0.11

**Date:** 2026-11-02

**Commands** (from the repo root):

```
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (87/87)`, exit 0 (hand answers: 32 pass cases, 55 trip cases). Rule
output: `PASS (21/21)`, exit 0; the four new sentences are the same as the hand answers. (v0.10's record said
rule output 16/16; the runner printed 17/17 at the start of this session, because BC-DO-07-counterexample
has a rule too.) The v0.10 manifest is kept as `history/golden_set.v0.10.json`.

## What changed from v0.10

1. **BC-DO-01 class L4, rule OT1-L4 v0.1** (`rules/bc_do_01_l4_held.py`, templates under `BC-DO-01-L4` in
   `rules/templates.json` v0.3): an order stored in a push org, not marked for export and not exported. The
   hold reason is never named (it goes to Rollbar only). The next step is "ask SuperCat support to release
   it", with a note that the order page's Resend does not send a held order (Verified, supercat_server
   `1ee67b8`: `orders_controller#resend_order` queues `OrderExporting.export_order`, whose
   `export_order?` requires `to_export`).
2. **Read:** one orders read per active push org (18 orgs; 16 with orders since 2026-08-13; 3 held, the same
   3 as the fleet count), one same-uuid read per held order, and one same-base-number read for the two
   without a uuid copy. Built by `evals/extract/l4_build.py`.
3. **Nine cases.** Pass: `BC-DO-01-L4-failure` (F37: one Quote for $10,029.00, never sent; the ERP took 749 of
   750 Quotes), `-counterexample` (F31: 4,567 of 4,567 exported), `-earlier-copy` (F34: a $0 revision whose
   earlier copy the ERP took in 2018; the next step is a question for the rep, not a release), `-no-push`
   (F26: NOT CHECKED, no push exporter). Trip: `-miss`, `-cause`, `-no-count`, `-resend-advice` (sends the admin
   to a button that does nothing for a held order), `-false` (an org that never pushes, called held).
4. **Run records:** 18 more (every active push org), private; 44 in all.

## Not changed

A1 to A3, RV1, OT6, OT7. A1 still counts only `to_export` orders; L4 is its own rule, not a change to A1.

## Missing cases

A held order of a type the ERP has never taken (it would be a configuration question, as in A1); more than
one held order in one org; a held order the admin has since released (needs a later read).
