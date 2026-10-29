# Decision 1 tested against the F14 incident

Decision 1 (`rules/RULES.md`, 2026-10-27): only a fatal import is an alert; files that went through with
refused rows or warnings are review items (RV1). This note tests it against `FILE_LANDING_F14.md`.
Recommendation only. No rule is changed.

Labels: **Verified** (source given), **Inferred**. Code: supercat_server `origin/master` `66c0651`.

## Verdict

**Decision 1 is right about what is noise and blind to what did the damage.** On F14, A2 would have said
nothing and RV1 would have listed five issue patterns, none of them the harm. The harm came from files
that loaded with no message at all. Keep decision 1 for the monitor; the missing check is about a file's
effect on the catalog, it can only be seen file-side, and it belongs to the file-landing (onboarding) lane.

## What A2 and RV1 would have reported (run as of 27 Oct, 30-day window)

| Rule | Would report | Why |
|---|---|---|
| A2 v0.2 | **Nothing to report.** One whole-file rejection: inventory 15 Oct 15:04 (required column missing). A clean inventory file followed 29 minutes later. | Missing required column is `:fatal` (`app/services/importer/line_data_validator.rb:7`), so `rejected_whole`; recovery within 24 hours keeps A2 silent (`rules/a2_rejected_no_recovery.py`). **Inferred** that the decoded sections match the import log as the demo read it; A2 was not run on F14 (F14 is not an active org). |
| RV1 v0.1 | **A review list of 5 patterns**, none tied to the damage: products "invalid collection code" (3 files, repeating); products "listed more than once" (1 file, 2,774 warnings); taxonomy "code already used in an earlier line" (2 files, repeating, 5 lines each); taxonomy "could not find a Parent" (1 file, 15 lines). | RV1 counts any file not rejected whole as accepted (`rules/rv1_accepted_with_issues.py:3-4`), which matches the code: `:error` lines are skipped and the rest loads (`app/services/importer/active_record_importer.rb:100-120`; `app/models/importer/csv_importer.rb:15`). Messages: [demo, import log]. **Inferred**: RV1 was not run on F14. |
| Both | **Silent on the three files that did the damage**: products 27 Oct 11:17, inventory 27 Oct 11:18, and the taxonomy file at 11:06 except for its 5 duplicate-code lines. | The 11:17 and 11:18 files had no messages. **Verified** [demo, import log]. |

Two corrections to the premise "the rejected files did no harm, the accepted files did":

- A `.failed` label is not a rejection. Only `:fatal` stops a load; `.failed` means at least one `:error`
  (`app/models/importer/org_importer.rb:1171-1179`, `app/models/importer.rb:171-177`). Of F14's six `.failed`
  files, only the 15 Oct 15:04 inventory file was fatal. The rest loaded every line except the error lines
  (the taxonomy at 11:06 is the one Verified against live). Decision 1 already treats them that way: RV1's
  "accepted" is "not fatal".
- The "partial inventory" two hours were caused by the products file growing, not the inventory file
  shrinking. Before 11:17 live had 423 inventory rows; 11:17 made 10,079 items live; 11:18 raised inventory to
  3,209; 13:17 to 10,079. **Verified** row counts [files]; the order of loads [demo, import log].

## The pattern

**An accepted file that leaves the catalog with less than it had, or with less than the rest of the catalog
needs.** No fatal, often no message. Three shapes on F14:

1. **Blanked field.** A products file blanks a field the previous accepted file filled: image names on 1,305
   items (26 Oct 23:19) to 0 of 10,079 (27 Oct 11:17). Effect on live **Inferred** (no snapshot).
2. **Short replace file.** A replace-type file covers fewer items than are live: inventory 3,209 of 10,079
   live items (27 Oct 11:18). **Verified** [files].
3. **Replace drops records.** A taxonomy file replaces every collection, so records not in it are gone
   (`app/models/importer/import_strategy.rb:51-75`); a products file soft-deletes every item not in it
   (`app/services/importer/product_importer_lib/helpers.rb:62-65`). On F14 the earlier collection set is
   unknown. **Verified** in code; loss on F14 unknown.

Why only file-side: an import keeps no "before". Inventory and taxonomy rows are deleted and re-inserted;
the products soft-delete uses `update_all`, which sets no timestamp (Inferred from Rails behavior);
`import_events` stores message counts and byte sizes, not row counts (decoded fixtures, `evals/fixtures/DO-06-*.json`).
The before-state lives only in the previous `.bak` file, and on F14's FTP those go back to early 2025
(`QUESTIONS_for_Brent.md`, leftover 3).

## Proposed golden pair: DO-14, "accepted file that shrinks the catalog"

| Role | Built on | Input | Expected |
|---|---|---|---|
| Failure | F14, products 27 Oct 11:17 against the previous accepted products file (26 Oct 23:19), and inventory 27 Oct 11:18 against the live item count | The two files' column profiles (rows, distinct items, filled share per column), not their rows | **Review item, before load where a hold exists:** "This products file clears image names on 1,305 items that had them (0 of 10,079 rows filled; the last file filled 1,305 of 1,387)." And: "This inventory file covers 3,209 of 10,079 live items; every inventory file replaces all stock, so 6,870 items would have no inventory." Evaluated N of M = columns compared / columns in both files. |
| Counterexample | F14, inventory 27 Oct 13:17 | Covers 10,079 of 10,079 live items, 5,673 at 0 | **Silent:** a complete file with zeros is the right shape. |

Second counterexample (to rule out "any big change fires"): a first products file into an empty catalog.
F14 cannot supply it (the 16 Sep file already existed). NOT FOUND.

Fixtures would be column profiles only: counts and shares, no item codes, brand codes or names.

## Search in active customers: NOT FOUND

- **Postgres: NOT FOUND, and not findable there.** The pattern needs the catalog's state before the file,
  which the database does not keep (above). No query was run; one would only find today's gaps (items
  with no image or no inventory row), not the file that caused them.
- **File-side: NOT CHECKED.** Finding it in an active customer needs the previous `.bak` files, which
  are on the FTP host and S3 dropbox, not in Postgres. That is the same FTP access Task A2 is waiting
  on, or the S3 read access already listed in `QUESTIONS_for_Brent.md` (leftover 2).
- **Lane: onboarding (file landing).** The check compares an incoming file to the previous file and to
  live counts, before or right after load. That is `plan/SPEC_FILE_LANDING.md`'s "profile the file, predict
  its effect", not the post-live monitor. F14 stays an incident org, so the pair is a design pair until an
  active customer's files show the pattern, or until the onboarding lane accepts incident orgs as fixtures.

## Recommendation

1. Keep decision 1 as it is for the monitor. A2 and RV1 behave as intended on F14.
2. Add DO-14 to the file-landing lane, not to the monitor, as the first "predict its effect" check, with
   the pair above.
3. Add one sentence to the RV1 meaning line, not a rule change: "`.failed` files with only non-fatal errors
   did load." It explains to an admin why a "failed" file still changed their catalog.
4. Next evidence: with FTP or S3 read access, profile consecutive `.bak` files for a few active customers
   that send inventory or taxonomy files. That turns NOT FOUND into a count.
