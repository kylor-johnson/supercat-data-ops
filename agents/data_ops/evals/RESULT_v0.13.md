# Data ops golden set: result v0.13

**Date:** 2026-11-03

**Results:** `DATA_OPS GOLDEN SET: PASS (93/93)`, rule output `PASS (23/23)`. v0.12 kept as `history/golden_set.v0.12.json`.

## What changed from v0.12

1. **Direct by-order reads replace the derivation** on the nine orgs whose BC-DO-06 numbers were derived (one
   read each; F24 in two halves after the whole window timed out). Open orders, repeats and restorable counts are
   the same everywhere. Orders sent were overstated at eight of nine (the derivation counted some renumbered orders
   twice): F29 115 not 116, F34 995 not 1,110, F24 437 not 448, F27 499 not 568, F30 1,459 not 1,498, F38 1,630
   not 1,886, F39 949 not 1,520; F28 the same; F33 677 not 676. Three fixtures and four cases updated
   (`evals/extract/direct_ot6_update.py`); run records re-run, the old nine moved to private `runs/superseded/`.
2. Two bans in BC-DO-06-open-new and -partly-restorable were bare substrings ("5 orders", "7 orders") that also
   matched the new denominators; anchored to the phrase they were written to catch.
