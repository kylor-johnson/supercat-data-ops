# Incident: file landing, onboarding org F14

The design case for file landing (`plan/SPEC_FILE_LANDING.md`). One onboarding org, its files sent by a
third-party integrator over SFTP. Demo run 2026-10-27, read-only: the org's SFTP `data/` folder (files and
their `.bak` / `.failed` renames) was downloaded and read against the import log and live Postgres. Nothing
was sent, and nothing was written to the FTP, the database or any repo.

F14 is an onboarding org, not an active customer, so it is an incident org, not a fixture org: no rows from
it go into `evals/fixtures/`. Brands are B1 to B5, repeated collection codes C1 to C3. The real names are in
the private folder only.

Labels: **Verified** (read in a file, the import log or a query; source given), **Inferred**.
Sources: [demo] = the private demo notes from the 2026-10-27 run; [files] = the downloaded files, re-counted
2026-10-29.

## Where it stands (as of 2026-10-27, afternoon)

- 10,079 live products, all 5 brands, 373 collections. **Verified** [demo, query].
- 0 products with an image (`image_exists`, `images_json`, `images`) and 0 with a price (`net_price`,
  `prices_json`, `prices`). **Verified** [demo, query].
- Live inventory: 10,079 rows, 4,406 above 0. **Verified** [demo, query; files, 13:17 inventory].

## What each file did

Times are the FTP file times; import-log events match to the minute. **Verified** [demo, import log].
Row and item counts are **Verified** [files], except brand and collection splits, which are [demo].

| Time | File | What was in it | What happened |
|---|---|---|---|
| 16 Sep 12:33 | products, 1,386 rows | 1,386 items; image names blank on every row; NetPrice and PromotionPrice zero on every row; upper-case headers | `.bak` (accepted). Not covered by the demo notes; found in the download. |
| 15 Oct 14:16 | products, 4,161 rows | 1,387 items, each 3 times (2,774 repeat rows); 3 of 5 brands (B1 4,020 rows, B2 138, B3 3); 27 collections; no image names; NetPrice zero | **Rejected** (`.failed`). 2,774 warnings "listed more than once, only last record updated" (not a rejection cause), and 1 error on 3 lines: one item's collection code was not in the catalog. |
| 15 Oct 14:22 | products, 1,387 rows | the same items once each | **Rejected**: the same one error. |
| 15 Oct 14:25 | products, 1,386 rows | without that item; 2 of 5 brands (B1 1,340, B2 46); 26 collections; no images; prices zero | **Accepted, no messages.** 1,386 items from 2 brands. |
| 15 Oct 15:04 | products 1,387; inventory 423 | the item back; inventory header misspelled | **Both rejected**: the collection error again; inventory "Column baseitemcode is missing and is required". |
| 15 Oct 15:33 | products 1,386; inventory 423 | header fixed, item dropped | **Both accepted.** Inventory is a full replace, so only these 423 items (all with stock) had an inventory row. |
| 26 Oct 23:19 | products, 1,387 rows | 1,305 items with image filenames (3,300 names, comma-separated); prices zero | **Accepted, no messages** (the missing collection now existed). |
| 27 Oct 10:59 | taxonomies, 385 rows | TradeName 4, Collection 378 (373 codes; C1, C2, C3 repeated, 5 repeat lines), Group 1, Category 2 | `.failed`: 5 duplicate-code errors, plus 15 lines whose parent brand was missing from the file. |
| 27 Oct 11:06 | taxonomies, 386 rows | the missing brand added; the same 5 repeat lines | `.failed` with only the 5 duplicate-code errors. Live taxonomy was last written at 11:06:15 and matches this file exactly (5 brands, 373 collections, 2 categories, 1 group). |
| 27 Oct 11:17 | products, 10,079 rows | 10,079 items; all 5 brands (B4 3,941, B3 2,823, B2 1,658, B1 1,642, B5 15); 231 collections, all in the live taxonomy; image names blank on every row; NetPrice zero on every row | **Accepted, no messages.** |
| 27 Oct 11:18 | inventory, 3,209 rows | only items with stock, all above 0 | **Accepted.** Replaced the inventory: for about 2 hours only 3,209 items had a row. |
| 27 Oct 13:17 | inventory, 10,079 rows | 4,406 with stock, 5,673 with 0 | **Accepted.** Restored a row for every item. |

## Findings

1. **Rejected files did no harm; accepted files did the damage.** The six rejected files each left the
   catalog as it was. The accepted 27 Oct 11:17 products file and the 11:18 inventory file are the ones that
   left the catalog without images and most items without stock. **Verified** for what each file held and
   whether it was accepted [files, import log]; the effect on live is Finding 2.
2. **Images.** Every products file has blank image names except 26 Oct 23:19 (1,305 items named). Live has
   no images. That the 27 Oct 11:17 file blanked them: **Inferred** (no snapshot of live before 11:17). The
   FTP `images` folder was empty at the time of the run. **Verified** [demo, listing].
3. **Prices.** NetPrice is zero in every products file, including the 16 Sep file, and no file has price-level
   columns. Live has no price on any product. **Verified** [files, query].
4. **Taxonomy.** A `.failed` taxonomy file still applied: live matches the 11:06 file exactly and was written
   at the import minute. **Verified** [demo, query]. That only the erroring lines are skipped:
   **Inferred** from the match (to be checked against the importer code, Task A1).
5. **Hand-built collections.** The org had 170 collections built by hand before the taxonomy files.
   Whether they are among the 373: **unknown**. The database keeps no history, and no taxonomy file from
   before 27 Oct was in the download. **Verified** that no earlier taxonomy file was downloaded [files];
   whether one exists on the FTP is open.
6. **Inventory is a full replace.** A partial file (only items in stock) left most items with no inventory
   row for about 2 hours until a full file arrived. **Verified** [files, import log]; full replace
   **Verified** in code by the alignment review (`active_record_importer.rb:195-198`).
7. **Duplicate rows.** The importer warned and kept the last copy of each repeated item; duplicates alone
   did not cause a rejection. **Verified** [demo, import log messages].

## Draft reply to the integrator

A draft asks for five things: image names and the image files; prices plus the contract price file; no
duplicate taxonomy lines; always the complete inventory file; an email before files go on the FTP. It has
date placeholders and two Inferred claims (Findings 2 and 4) and a timing claim ("about a minute") that
Task A checks. The draft stays in the private folder. Nothing was sent.

## Not known

- What the hand-built collections were, and whether the 373 include them.
- Who sent the 27 Oct files: no sender is recorded, and every file is owned by the FTP user.
- Whether live had images or prices before 15 Oct: no history in the database. The 16 Sep file had neither.
