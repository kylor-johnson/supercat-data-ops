# Data ops golden set: result v0.19

**Date:** 2026-11-03. **Results:** `PASS (133/133)` (43 pass, 90 trip); rule output `PASS (32/32)`. v0.18 kept in `history/`.

## Correction: one import row holds several files

Checking F44's fatal runs for A2 showed that one `import_events` row carries several files, one `- - <Label>` block
each (F44's 05:46 run: eight), and that a `:fatal` line belongs to its own block: the importer stops that file only.
The feed reads behind FS1 v0.1 and `plan/CONNECTOR_HEALTH.md` took the **first** label of each row and treated a fatal
anywhere as the row's. Effects, re-read 2026-11-03 with every block:

- F28 has **five** daily files (Images, Inventory, Product Stories, Products, Taxonomies), all missing Oct 1 and 2
  (the gap holds: the two Oct 1 rows hold Customers only; nothing on Oct 2). Customers loaded on 8 days, not 4.
- F44 has eight daily files through one 05:46 run. Its Sep 12, 13 and 14 fatal lines were in **Portal Invoices**
  ("Unhandled error importing data"), not Products; Products loaded in all three runs. That is the September
  portal-invoice wave (SERV-2482), recovered Sep 15: A2's shape, already known, nothing new to flag. Aug 17 not re-read.
- F22 unchanged (irregular uploads).

FS1 v0.2 (`rules/bc_do_09_feed_stopped.py`) reads every block and fails only the fatal block's file; fixtures rebuilt;
the cases now expect five files and "5 of 7". The first-label tables in `plan/CONNECTOR_HEALTH.md` are marked as
undercounts. Two reads (F28 and F22, every block, Aug 5 to the read) and three F44 reads (Sep 11 to 15 rows; block
labels; fatal blocks).
