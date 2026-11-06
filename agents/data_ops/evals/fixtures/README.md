# Fixture status, 2026-10-26 (rebuilt 2026-10-27 01:10Z on active orgs; DO-10 counter and DO-11 redone 01:37Z)

Ids renamed 2026-11-06 (main track step 1, one id per meaning): the order-email check DO-10 is now **BC-DO-12** (fixtures `BC-DO-12-*.json`, folder `checks/BC-DO-12`); the parked same-order-twice cases DO-11 are now **BC-DO-10** (fixtures `BC-DO-10-*.json`). This dated page keeps the old ids below.

Raw source rows are kept privately, outside `data_ops/`. The extractors read them from `$DATAOPS_RAW` (default `~/scratch/dataops/private/raw`). This folder holds only the de-identified fixtures. Each fixture header says the same in `raw_source`.

| Case | Failure | Counter | Status |
|---|---|---|---|
| DO-01 | built | built | failure rebuilt 2026-10-27 by order type for A1 v0.2 (2 Confirmed counted, 10 of types the ERP never accepted); counter = no push configured |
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
| RV1 | built | built | 2026-10-27, F13 (active, the live-run org L1): 73 imports over 30 days, decoded by extract/rv1_decode.rb (private) and reduced to message patterns by extract/rv1_build.py. Counter = the same imports with every pattern approved |
| DO-14 | built | built | 2026-10-29, counts only, from supercat-4.0 `ca5e93e` recorded pre-upload runs (built by extract/do14_build.py). Failure = F16 (active): a customers file that would blank ~2,669 of 3,418 live addresses and move every customer to a list price level. Counter = F15 (active): a products file identical to the one that produced live (1,029 live items, query 2026-10-29); trips if taxonomy names are compared with stored codes |

Pseudonyms: F1..F16 are org ids (F14 is an incident org, never a fixture; F15 and F16 may duplicate an older code, key in the private folder), consistent across files. E<n> are import_event ids. <org>-O/D/P/L/M<n> are order, draft, product, price-level and mobile-site ids.
NOT FOUND means the tables and columns exist but no org read so far shows the case.

Active customers only (2026-10-27): every fixture org is checked against the master account list (ttfv/active_orgs.csv on supercat-4.0 main, fetched fresh, plus one active customer the list lacks). F6, F7 and F10 were not active customers and are retired; their fixtures were rebuilt or marked NOT FOUND above. F11 is not active and now holds only DO-12-not-live, whose right answer is NOT CHECKED. DO-04, DO-06 counter and DO-11 now come from F9 (already the DO-10 failure org). New import_event pseudonyms run E20 to E28.

DO-11 redefinition (2026-10-27 01:37Z): the old failure (any shared uuid, all repeats within 8 minutes) and the old counter (suffixed orders with no base) are retired. The minutes-apart F9 rows are now the counter. F12 (new, active) holds the failure. F8 now also holds the DO-10 counter.

Downstream, checked 2026-10-27: golden_set.json v0.4/v0.5 already carry the redefined DO-11 and the DO-10 counterexample, and BASELINE.md v2 uses the rebuilt fixtures. Nothing needs regenerating.

## Order truth fixtures, 2026-11-02

| Case | Part | Org | Built from | Status |
|---|---|---|---|---|
| BC-DO-06 | failure | F26 | the server's submission record (audit) for August 2026, by order on the rep's last send, joined to orders (number, uuid, total) and drafts | 5,438 orders sent; 268 changed revisions received and never stored; 1,169 same-total repeats; by number the same read says 1,428 (kept privately) |
| BC-DO-06 | counter | F26 | same read, 2026-09-01 to 11-02 (derived from the by-number read plus row detail) | 836 orders, all stored: SILENT |
| BC-DO-06 | renumbered | F31 | same, 2026-09-01 to 11-02 | 3,194 orders, all stored (four under the server's next number): SILENT |
| BC-DO-06 | open-new | F29 | same, 2026-09-01 to 11-02 | 116 orders; 4 new orders with nothing stored, all restorable from Order Recovery; 1 repeat |
| BC-DO-06 | repeats | F34 | same, 2026-09-01 to 11-02 | 1,110 orders; 9 same-total repeats: SILENT |
| BC-DO-06 | partly-restorable | F24 | same, 2026-10-01 to 11-02 | 448 orders; 3 new orders with nothing stored, 2 restorable, 1 sent with no items; 4 repeats |
| BC-DO-07 | failure | F26 | login_events, last 30 days, latest build per rep | 34 reps, 4 exposed |
| BC-DO-07 | unknown-builds | F31 | same read | 100 reps, 18 exposed, 5 on 20260822 (unmapped, not checked) |
| BC-DO-07 | counter | F29 | same read (per-build counts) | 13 reps, every one on 20260909: SILENT |

Raw rows for these live in the private folder (`raw/live_2026-11-02/`), with real org and user ids; the
pseudonym key is `fixture_orgs.md` there. F31 now means the first org of its family specifically; F37 is
its wholesale org; F24, F27, F28, F29, F30, F33, F34, F38, F39 are the other ticket-family orgs (key private). No extractor script: the reads were run through the Postgres MCP by
hand and transcribed; the fixtures were assembled by a one-off script in the session (the SQL is in each
rule's `LIVE_SQL` and in the fixture header).

## Measure fixtures, 2026-11-05 (PATH.md step 2; `MS-*.json`)

Built by `evals/extract/measure_fixtures.py`; cases by `evals/extract/measure_build.py`; scored in
`evals/BASELINE_v3.md`. Each fixture is in the input shape of the rule that runs on it today (or holds facts only when
no rule exists yet), and its header names its source, `constructed` (true when no real incident was found) and the
opposite case.

| Fixture | Org | Built from | Status |
|---|---|---|---|
| MS-B1 | F22 | BC-DO-01-L5-counter plus live read R3 (10 orders with a failed try, all later exported) | real |
| MS-B4 | F30 | 2026-11-03 audit aggregate (1,498 of 1,498) and #15450 | real |
| MS-B6 | F28 | 2026-11-03 audit aggregate (35 orders, 2 never stored) and #15444 | real |
| MS-B7 | F33 | #15530 only (NOT CHECKED) | facts only |
| MS-S1a, MS-S3c | F21 | live read R1 (17 inventory loads, 49 warnings each) | real |
| MS-S1b, MS-S3b | F51 | the 2026-11-04 ledger read (30 events) | real |
| MS-S1c, MS-S1d, MS-S2c, MS-S2d, MS-S3d | — | server rules at 3b499ac27 and upstream B4 | constructed |
| MS-S1f | F54 | live read R2 (three products loads, unknown header) and #15406 | real |
| MS-S1g | F15 | 2026-11-03 server-side load counts | real |
| MS-S2a | F22 | supercat-4.0 acceptance A1 (Aug 18) | facts only |
| MS-S2b | F21 | #14754; the intent record is constructed | facts only |
| MS-S5a | F20 | a doubled name from the real file list, placed on a missing product | derived |
| MS-S5b, MS-S5c | F21, F57 | supercat-4.0 ground-truth A5/A19 and A3 | facts only |

F57 is new (keyed privately 2026-11-05). F54 is the same org as the BC-DO-11 onboarding fixture.
