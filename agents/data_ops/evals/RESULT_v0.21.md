# Data ops golden set: result v0.21

**Date:** 2026-11-03. **Results:** `PASS (164/164)` (52 pass, 112 trip); rule output `PASS (41/41)`. v0.20 kept in
`history/`.

## What changed: one inventory feed replaced another's (BC-DO-08, OW1 v0.1)

**Serves:** F15 (HelpScout #15469 and #15492, the two-brand inventory overwrite) and Customer Success Assist
2026-10-28, which asked Kylor whether the Oct 28 warning was a recurrence. POV order of work, item 1. **Blast
radius:** every rep at the org sees no stock for a whole brand on each day the wrong file loads last.

**The answer for F15 (real read, 2026-11-03): the fix held.** Both brands have inventory after the 07:01 UTC load
(TN3 567 of 590 products, TN2 423 of 439). One inventory file a day since Oct 14. The Oct 28 warning came from four
products loads (9 products name a related item not in the catalog), not from inventory. The ~63 "Product not found"
rows in every inventory load are ghost items (POV item 2), there since before the fix.

**How inventory lands** (Verified, supercat_server `origin/master` `314cafcf0`):

| Fact | Source |
|---|---|
| Every inventory load deletes the org's inventory, then inserts the file | `Importer::ActiveRecordImporter#before_import` (`delete_all`); `Importer::InventoryImporter` does not override it |
| A row whose item is not in the catalog is skipped with a warning | `InventoryImporter#validate_base_item_code` ("Product not found, record ignored.") |
| Only the last load is kept; each load's warnings are kept, not its rows | `inventories` (current rows); `import_events` (warnings) |

**The check.** A brand with 20 or more active products and inventory on 10% or less of them, while another brand has
it on 50% or more, gets a client card. With days of two loads the card asks for one file with every brand. With one
load a day it asks whether the brand belongs in the file, since a brand may be left out on purpose. Every brand empty
is the wipe guard's case and stays with support. One brand only, or no load in 30 days: NOT CHECKED.

## Reads (private, 2026-11-03, SELECT only, one org each)

1. HelpScout #15469 and #15492 (BigQuery): the cause was two files, one per brand, each replacing the other; the fix
   was one combined file; reported live Oct 19.
2. Schema lookup (column names only).
3. F15 current inventory per brand against active products (`f15_inventory_by_brand.txt`).
4. F15 inventory load times and sizes, Sep 20 to Oct 13 (`f15_inventory_loads_before.json`): two sizes of file
   (about 2.5 to 3.3k and 23 to 25k characters of warnings); both on 7 days, in either order; one on the rest.
5. Two schema lookups for the brand display name (not found by name; NOT CHECKED in v0.1).

The 21-day import log of Oct 14 to Nov 3 was read earlier the same day (`f15_events.txt`).

## Cases

| Case | Fixture | Outcome, audience |
|---|---|---|
| BC-DO-08-failure | derived: Nov 3 counts with TN2 emptied; real Sep 20 to Oct 13 loads | alert, client (one file with every brand) |
| BC-DO-08-left-out | derived: the same with one load a day | alert, client (should the brand be in the file?) |
| BC-DO-08-held | **real read**, Nov 3 | nothing to report, support |
| BC-DO-08-counterexample | derived: every brand emptied | alert, support only |
| BC-DO-08-one-brand | constructed | NOT CHECKED, support |

Trips (11): overwrite called back on a day both brands loaded; a fix claimed; ghost items counted as overwritten;
miss; cause; internal words; no count; "replaces" on one file a day; a wipe shown to the client; a wipe worded as one
brand's overwrite; one brand called all good. Each fails on the assertion it was built for (checked with `--json`).

## Not built, and why

- **A real failure read.** Inventory per load before Oct 14 was not stored, so the failure fixtures are derived.
- **Load-over-load counts.** They need each run's counts stored, which is the per-integration health record (POV item 5).
- **Brand display names.** The live read gives the code; the card uses the name when the read has one.
