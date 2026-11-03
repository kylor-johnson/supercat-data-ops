# Data ops golden set: result v0.22

**Date:** 2026-11-03. **Results:** `PASS (166/166)` (52 pass, 114 trip); rule output `PASS (41/41)`. v0.21 kept in
`history/`.

## What changed: OW1 v0.2 after Kylor's read of v0.1

Kylor, 2026-11-03, on the v0.1 page: call it a collection, not a brand, and compare against the product file; F15 sends
a daily email that drops its inventory on the FTP; it used to send one file per collection group, and the last one
loaded was the only one kept; now it sends its whole inventory, including items outside its product file. "Probably
worth looking at another client for more of a normal use case": he named two (F52, F33).

**What the normal feeds showed** (real reads 2026-11-03, SELECT only, one org each):

| Org | Inventory loads | Warnings | Collections with no inventory |
|---|---|---|---|
| F52 | twice a weekday, the same file both times | 0 to 8 "Product not found" per load; no fatals | 27 of 40 (the file covers stocked items) |
| F33 | every 4 hours | none in any load; no fatals | 2 of 13 at 10% or less |

**v0.1 would have sent both a false client card**: a collection with no inventory and two or more loads a day is
exactly how a normal feed looks. So v0.2 changes the trigger:

- **Signal:** two different files taking turns. Loads are grouped by the size of their warning block (a new group when
  it more than doubles: an Inferred proxy, since two files naming different items warn on very different sets). A load
  that goes back to a group seen before another is a return. Two groups on 3+ days each, 4+ returns, the last within 3
  days of the last load: client card. F15 before Oct 14: 17 returns in 32 loads. F52: 0.
- **Collections** (from the product file) are context on the card, never the trigger.
- **Took turns and stopped** is reported as such: F15 "two different inventory files took turns until 2026-10-13; one
  file since 2026-10-14".
- **Clean feeds** (no warning in any load, F33) can't be told apart from the log: NOT CHECKED until the health record
  stores each run's collection counts.
- **"Product not found" rows** are items in the inventory file that aren't in the product file; F15 sends them on
  purpose. Note only, never "ghost items" or "overwritten".

## Reads this round

F52 collections and loads (2), F33 collections and loads (2), F15 collections (1). F33's load read hit its LIMIT of 100
(Oct 5 to Oct 21 shown). F15's load sizes from Oct 14 are a floor (the earlier read cut each event at 6,000 characters).

## Cases

| Case | Fixture | Outcome, audience |
|---|---|---|
| BC-DO-08-failure | derived: F15's real Sep 20 to Oct 13 loads; Nov 3 collections with one trade name's 8 emptied | alert, client |
| BC-DO-08-held | **real**, F15 | nothing to report, support (took turns until Oct 13) |
| BC-DO-08-normal | **real**, F52 | nothing to report, support |
| BC-DO-08-clean | **real**, F33 | NOT CHECKED, support |
| BC-DO-08-counterexample | derived: every F15 collection emptied | alert, support only |

Trips (13): v0.1's false alarm on F52, a twice-daily schedule as two files, a clean feed called all good, "brand",
overwrite called back, a fix claimed, product-file gaps counted as overwritten, miss, cause, internal words, no count,
a wipe shown to the client, a wipe worded as an overwrite. Each fails on the assertion it was built for.
