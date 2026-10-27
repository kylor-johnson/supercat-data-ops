# Fixture status, 2026-10-26 (rebuilt 2026-10-27 01:10Z on active orgs; DO-10 counter and DO-11 redone 01:37Z)

Raw source rows are kept privately, outside `data_ops/`. The extractors read them from `$DATAOPS_RAW` (default `~/scratch/dataops/private/raw`). This folder holds only the de-identified fixtures. Each fixture header says the same in `raw_source`.

| Case | Failure | Counter | Status |
|---|---|---|---|
| DO-01 | built | built | grouped rows; counter = no push configured |
| DO-02 | built | built | failure orders were exported later |
| DO-03 | - | - | NOT CHECKED (QUESTIONS_for_Brent.md) |
| DO-04 | built | built | rebuilt on an active org; newest 5000 drafts read (ORDER BY created_at DESC, LIMIT hit), covering 2026-08-07 to 2026-10-27 |
| DO-05 | - | - | NOT CHECKED |
| DO-06 | built | built | decoded by extract/do06_extract.rb; counter rebuilt on an active org (Portal Invoices rejected, clean file 10 h 29 min later) |
| DO-07 | - | - | NOT CHECKED |
| DO-08 | - | - | NOT CHECKED in Postgres (file-side) |
| DO-09 | - | - | NOT CHECKED, split 09a / 09b by importer flag |
| DO-10 | built | built | failure is the device setting with no recipient anywhere. Counter (2026-10-27 01:37Z) = an active org with order email on and an org recipient (plus backup) set, 4703 orders in 180 days; expected SILENT |
| DO-11 | built | built | redefined 2026-10-27 01:37Z: the signal is a uuid repeated more than 30 days after its earlier copy. Counter = the 10 minutes-apart F9 pairs (normal revisions, neither copy exported); expected SILENT. Failure = F12, 483 repeats over 30 days in 180 days, 479 with both copies exported; discovery found 15 active orgs (LIMIT hit). Each header records is_exported for both copies. Built by extract/do10_11_extract.rb |
| DO-12 | NOT FOUND | - | DO-12 failure: not found in any active org. Discovery over all active orgs returned 0 customers whose default_price_code matches no price level. Counter (customer on a hidden level) still not built |
| DO-12-not-live | - | - | NOT CHECKED: the org has never taken an order and is not an active customer; kept from the earlier DO-12 failure rows |
| DO-13 | built | built | decoded by extract/l0_extract.rb; sample 60 of 5278 |

Pseudonyms: F1..F12 are org ids, consistent across files. E<n> are import_event ids. <org>-O/D/P/L/M<n> are order, draft, product, price-level and mobile-site ids.
NOT FOUND means the tables and columns exist but no org read so far shows the case.

Active customers only (2026-10-27): every fixture org is checked against the master account list (ttfv/active_orgs.csv on supercat-4.0 main, fetched fresh, plus one active customer the list lacks). F6, F7 and F10 were not active customers and are retired; their fixtures were rebuilt or marked NOT FOUND above. F11 is not active and now holds only DO-12-not-live, whose right answer is NOT CHECKED. DO-04, DO-06 counter and DO-11 now come from F9 (already the DO-10 failure org). New import_event pseudonyms run E20 to E28.

DO-11 redefinition (2026-10-27 01:37Z): the old failure (any shared uuid, all repeats within 8 minutes) and the old counter (suffixed orders with no base) are retired. The minutes-apart F9 rows are now the counter. F12 (new, active) holds the failure. F8 now also holds the DO-10 counter.

Stale downstream: golden_set.json and the RESULT/BASELINE files were written from the earlier DO-04, DO-06 counter, DO-10 counter, DO-11 and DO-12 fixtures. DO-11 has since been redefined (its old failure is now the counter, so the expected answer flips), and DO-10 now has a counter. Their inline answers no longer match these files and need regenerating before the next run.
