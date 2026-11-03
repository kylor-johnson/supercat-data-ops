# Data ops golden set: result v0.23

**Date:** 2026-11-03. **Results:** `PASS (167/167)` (52 pass, 115 trip); rule output `PASS (41/41)`. v0.22 kept in
`history/`.

## What changed: OW1 v0.3 after Kylor's review of v0.2

**The review:** F15's inventory loads from Oct 14 on had been sized from text cut at 6,000 characters (an earlier
read's `left()`), and every one of those events hit the cut. So "one file since Oct 14" was unproven, and the "62 to
63 warnings a day" was the cut, not a count.

**Read 12** (2026-11-03, SELECT only, F15 only): every inventory load from Sep 20 to Nov 3, with `length(data)` and
counts of ':warning', 'Product not found', ':fatal' and blocks, all server-side with no `left()`. 53 loads, every one
holding only the Inventory block, none fatal.

| Period | Loads | Size (characters) | 'Product not found' |
|---|---|---|---|
| Sep 20 to Oct 12 | two files taking turns, both on 7 days | about 2,500 to 3,300, and about 23,000 to 25,600 | 25 to 34, and 236 to 262 |
| Oct 13 and 14 | the large file alone | 25,074 | 257 |
| Oct 15 to Oct 28 | one new file, every load | about 90,300 | 932 to 936 |
| Oct 29 to Nov 3 | the same file, every load | about 86,700 | 897 |

**The answer for F15: the fix held.** The new combined file (F15's whole inventory, including items outside the
product file, as Kylor described) first loaded on **Oct 15**, not Oct 14. It has been the only file at every load
since, and every collection has inventory on Nov 3. The 897 rows a day outside the product file are sent on purpose.

**What changed in the rule (v0.3):**
- "Took turns until" is the last switch back (Oct 12). "Since" is the first load of the current run of one file (Oct
  15). Oct 13 and 14 (the old large file alone) are neither, so the card doesn't misstate them.
- The live read (LIVE_SQL_LOADS) now measures each load's inventory block on the server over the full text, as read
  12 did; it no longer returns the text.
- New trip, BC-DO-08-cut-sizes: v0.2's held card ("took turns until 2026-10-13; one file since 2026-10-14"), which
  came from the cut sizes.

## Corrected elsewhere

The contract, RULES.md, the POV's F15 row and the handoff now give Oct 15 and the real counts. RESULT_v0.21 and
RESULT_v0.22 stay as written (history); their "Oct 14" and "63" are superseded by this record.
