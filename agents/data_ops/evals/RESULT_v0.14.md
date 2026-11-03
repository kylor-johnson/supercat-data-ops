# Data ops golden set: result v0.14

**Date:** 2026-11-03. **Results:** `PASS (94/94)` (34 pass, 60 trip); rule output `PASS (23/23)`. v0.13 kept in `history/`.

## What changed

Kylor read the agent's own F29 output: "if I was an admin who got this update, I would be so confused ...
I thought this was meant to provide a solve." The three order checks (OT6 v0.4, OT7 v0.2, OT1-L4 v0.2) now answer with
an **admin card** (`rules/common.py` `card()`, templates v0.5): a status tag ("Needs action", "All good", "Not
checked") and a plain headline; what happened in one or two sentences; **how to fix it, as numbered steps**; the
orders with date, items and total when the read listed every one; "everything else is fine" with the count; and one
"What we checked: N of M" line. `card()` refuses a leftover `{fact}` (it caught one while building).

All 15 order-truth pass cases and 21 trip cases were rebuilt on cards (`evals/extract/card_build.py`); each trip is a
wrong card on the same fixture. New trip `BC-DO-06-jargon`: the v0.3 sentence (right facts, no status, no steps). The
shared "evaluated N of M" token check moved into each case: "evaluated " for the older checks' sentences, "What we
checked: " for cards (CONTRACT invariant 1, amended). Live run records (44) regenerated; the live order list comes
from the private open-order rows.
