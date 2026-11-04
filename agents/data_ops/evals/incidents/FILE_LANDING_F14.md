# Incident: file landing, onboarding org F14

The design case for file landing (`plan/history/SPEC_FILE_LANDING.md`). One onboarding org, its files sent by a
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

1. **The accepted files did the damage, and "rejected" does not mean "not applied".** The accepted
   27 Oct 11:17 products file and the 11:18 inventory file left the catalog without images and most items
   without stock. **Verified** for what each file held and its `.bak` or `.failed` label [files, import log].
   A `.failed` label means the file had at least one `:error` line; only a `:fatal` error stops the load (see
   Code check). So the 15 Oct `.failed` products files with one bad line most likely loaded every other row:
   **Inferred**, because the next accepted file held the same items, so live cannot tell them apart. The
   inventory file with the misspelled header was a `:fatal` (required column missing) and did not load:
   **Verified** in code (`active_record_importer.rb:49-50`).
2. **Images.** Every products file has blank image names except 26 Oct 23:19 (1,305 items named). Live has
   no images. That the 27 Oct 11:17 file blanked them: **Inferred** (no snapshot of live before 11:17). The
   FTP `images` folder was empty at the time of the run. **Verified** [demo, listing].
3. **Prices.** NetPrice is zero in every products file, including the 16 Sep file, and no file has price-level
   columns. Live has no price on any product. **Verified** [files, query].
4. **Taxonomy.** A `.failed` taxonomy file still applied: live matches the 11:06 file exactly and was written
   at the import minute. **Verified** [demo, query] and **Verified** in code: every `:error` line is skipped,
   the rest replaces the whole taxonomy (Code check, questions 1 and 2).
5. **Hand-built collections.** The org had 170 collections built by hand before the taxonomy files.
   Whether they are among the 373: **unknown**. The database keeps no history, and no taxonomy file from
   before 27 Oct was in the download. The FTP `data/` folder holds three earlier taxonomy files, all accepted
   (`.bak`): 15 Nov 2024 (1,040 bytes), 8 Oct 2025 (1,063 bytes) and 3 Dec 2025 (1,074 bytes, after a
   `.failed` copy of the same size). **Verified** [FTP listing 2026-10-29, read-only, nothing downloaded].
   At about 1 KB each they hold a short list, a few dozen lines at most (**Inferred** from the size; the
   27 Oct files run about 30 bytes a line). So the 170 hand-built collections did not come from a taxonomy
   file; if the 27 Oct file replaced them, no file on the FTP holds them.
6. **Inventory is a full replace.** A partial file (only items in stock) left most items with no inventory
   row for about 2 hours until a full file arrived. **Verified** [files, import log]; full replace
   **Verified** in code (`app/services/importer/active_record_importer.rb:196-197`, `66c0651`).
7. **Duplicate rows.** The importer warned and kept the last copy of each repeated item; duplicates alone
   did not cause a rejection. **Verified** [demo, import log messages].

## Since the demo (FTP listing 2026-10-29)

Three more accepted files arrived after the demo run: inventory 27 Oct 20:59 (277,763 bytes), products
28 Oct 14:56 (1,531,362 bytes, about 27% larger than the 27 Oct 11:17 file) and inventory 28 Oct 14:57
(277,763 bytes). **Verified** [FTP listing, names and sizes only]. Their contents were not read, so
whether they carry images or prices is not known here.

## What the ticket shows (HelpScout mirror in BigQuery, read 2026-10-29)

37 threads, 14 Oct to 28 Oct. People by role only: the integrator (the client's ERP software vendor), the
client's catalog lead, the client's owner, SuperCat onboarding. **Verified** [ticket threads].

- **The rules were told in prose and broken the same morning.** On 27 Oct at 00:00 SuperCat wrote that the
  import replaces photos with what is in the file, so a blank removes them, and that a taxonomy file
  replaces the whole brand and collection list, with the current list attached to build from. The 11:06
  taxonomy and 11:17 products files arrived about 11 hours later; the products file had no image names.
  A prose warning did not prevent it; a check on the file before load would have.
- **Images: Finding 2 is now Verified.** The same 27 Oct 00:00 message says the photos were attached in
  eCat; after the 11:17 file live had 0 with an image [demo, query]. On 27 Oct at 16:47 SuperCat sent the
  integrator an image cross-reference (8,447 of 10,079 items have photos). The 28 Oct 14:56 file carried
  it: live now has 8,447 of 10,079 products with an image. **Verified** [query 2026-10-29].
- **The multi-brand collections were already answered.** On 27 Oct at 16:47 SuperCat told the integrator
  that three collection codes sit under more than one brand and to use one code per brand. Live still has
  373 collections [query 2026-10-29], so that file has not arrived.
- **Some shrinkage is intended.** The integrator treats samples with 5 or fewer and broadloom with 75 feet or
  fewer as zero stock, and the catalog lead plans a list of products to hide. A file that zeroes or hides
  those is correct. This is the context a DO-14 review item has to carry (`F14_DECISION1_TEST.md`).
- **Timing confirmed from the sender's side:** "the new inventory just hit eCat about 30 seconds ago."
- **Prices:** still 0 on every live product [query 2026-10-29]. The open question is the client's (which
  customers keep exception pricing), being worked in the ticket.

## Draft reply to the integrator

A draft asks for five things: image names and the image files; prices plus the contract price file; no
duplicate taxonomy lines; always the complete inventory file; an email before files go on the FTP. It is superseded: the ticket shows SuperCat had already sent the integrator the images, taxonomy and
replace-rule points on 27 Oct. The draft stays in the private folder, marked superseded. Nothing was sent.

## Not known

- What the hand-built collections were, and whether the 373 include them.
- Who sent the 27 Oct files: no sender is recorded, and every file is owned by the FTP user.
- Whether live had images or prices before 15 Oct: no history in the database. The 16 Sep file had neither.

## Code check (Task A1)

Read from supercat_server `origin/master` `66c0651` (read-only, `git show`). Paths are under `app/`.

| Question | Answer | Source |
|---|---|---|
| Does a `.failed` taxonomy file still apply? | **Yes, unless the error is fatal.** The file is renamed `.failed` when any `:error` or `:fatal` exists, but the CSV load stops only on `:fatal`. A line with an `:error` is left out of the load; every other line is loaded. A duplicate code is an `:error` on the later line, so the first copy wins. A collection whose parent brand is missing is still saved, with no parent. | `models/importer/org_importer.rb:1171-1179` (rename on `errors_exist?`); `models/importer.rb:171-177` (`:error` vs `:fatal`); `models/importer/csv_importer.rb:15` (stops only on fatal); `models/importer/csv_copyable_csvs_creator.rb:30-33` (error lines skipped); `models/importer/taxonomy_importer/validator.rb:46-51` (duplicate = `:error`); `models/importer/taxonomy_importer/transactional_importer.rb:64-76` (missing parent: `:error`, record kept with no parent); `models/importer/taxonomy_importer.rb:28-38` (second pass runs regardless) |
| Is `taxonomies.csv` a full replace? | **Yes.** Every taxonomy row for the org is deleted, then the file's rows are inserted, in one transaction. The delta path applies only to models with a `delta_column`, and only portal order and invoice models have one. Restrict-to-admin and user-type settings carry over only for codes that are in the new file. | `models/importer/import_strategy.rb:51-75`; `models/importer/csv_importer.rb:24-26`; `delta_column` defined only in `models/portal_*.rb`; `models/importer/taxonomy_importer.rb:23-25,44-73` |
| How are duplicate rows in `products.csv` handled? | **A warning, not an error; the last copy wins.** Each copy is saved in file order onto the same product (found by item number), so the last row's values stay. The file is not marked `.failed` for duplicates alone. | `services/importer/product_importer_lib/validators.rb:135-139` (`:warning`); `services/importer/delta_importer.rb:37-47` (`find_or_initialize_by` then save); `models/importer/product_importer_orig.rb:454` (same warning in the old importer) |
| Products: what else does an accepted file do? | **Items not in the file are soft-deleted.** The "delta" importer updates rows in place, then marks every active product whose item number is not in the file as deleted. Item numbers are read from the whole file, including lines that errored. Unused brands and collections are removed only for orgs on the X6 import method; F14's import method is blank (query), so not here. | `services/importer/product_importer.rb:97-113`; `services/importer/product_importer_lib/helpers.rb:11-14,62-76,107-109`; `services/importer/active_record_importer.rb:74-77,100-120` (error rows skipped, the rest commits) |
| How soon does an FTP file get imported? | **Within about a minute, with no hold.** The code has no per-org hold or preview step. The only delay is a global switch that defers all import jobs 30 minutes (off = 0). The repo's pipeline doc says the FTP sync runs every 10 seconds and the import poll every ~60 seconds; those schedules live in deploy config outside the repo. The F14 import log matched the FTP file times to the minute. | `models/cron_task.rb:51-66` (poll, queue with deferral); `controllers/admin_reporting_controller.rb:60-67` (global 30-min switch); `docs/IMPORT_PIPELINE_INFRASTRUCTURE.md:39-64` (10 s / ~60 s, doc, not code); [demo, import log] |

Not settled by code: whether F14 has the new product importer on (`enable_new_product_importer`, default
on, `models/organization.rb:963`; stored in a property not read here). Both importers give the same
duplicate warning; the `.failed`-still-loads path above is for the new one.
