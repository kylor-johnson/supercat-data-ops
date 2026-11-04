# Decision 1 tested against the F14 incident

Decision 1 (`rules/RULES.md`, 2026-10-27): only a fatal import is an alert; files that went through with
refused rows or warnings are review items (RV1). This note tests it against `FILE_LANDING_F14.md`.
Recommendation only. No rule is changed.

Revised 2026-10-29 after reading supercat-4.0 `origin/main` `ca5e93e`: the pattern is already
checked file-side there (A1, B6, B7), and two active orgs show it. Sections below the pattern are rewritten.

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

## The checks already exist, file-side (supercat-4.0, onboarding agents)

Read from `kylor-johnson/supercat-4.0` `origin/main` `ca5e93e` with `git show`. Paths under
`onboarding-agents/1-ingestion/`.

| Check | Question | Shape it covers | Status there | Source |
|---|---|---|---|---|
| A1 org fingerprint | Is this the right org, and how many live records would the import delete? | 3 (replace drops records) | Shipped; four cases measured live, including a right-org, wrong-file case that would hard-delete 2,997 of 3,418 live customers | `acceptance/README.md` (A1 section), `acceptance/a1_fingerprint.py` |
| B6 carry-forward diff | What differs from the file that produced live state? Blanked columns are counted first. | 1 (blanked field), 3 | Done; reports NOT CHECKED when the key column is missing | `ecatlib/carryforward.py:105` (`diff_against_previous`), `mapping/preupload_check.py` |
| B7 lossy regeneration | Is the file poorer than the live rows it replaces? Per-column fill rate against live, then a 50-key value spot-check. | 1, plus wrong values at full fill | Shipped; "evaluated N of M columns"; NOT CHECKED named per column | `acceptance/b7_lossy.py` |

They read Postgres through emitted SQL and the same read-only MCP, and they follow the same law as data
ops: evaluated N of M, NOT CHECKED never a pass. **Verified**, the files above. They run before upload,
by hand, in the implementation lane; they are not scheduled and not in a golden set (only
`acceptance/test_dbexec_wiring.py` is a test file). **Verified** by file listing.

## Proposed golden pair: DO-14, "accepted file that shrinks the catalog"

Built on two active orgs, F15 and F16 (on `active_orgs.csv`; key in the private folder; checked against
the F1-F13 key when that key is back on this machine). F14 stays an incident org and a third instance.

| Role | Built on | Input | Expected |
|---|---|---|---|
| Failure | F16, a customers file regenerated from the export on hand, against live (found 2026-09-05 and 2026-09-09) | Column profile of the file and live (fill counts per column) plus the 50-key spot-check result; no rows | **Review item for the admin, not an alert:** the file fills the bill-to address on 749 of 3,517 rows where live fills 3,418 of 3,418; customers hard-delete and reload, so about 2,669 live addresses would be blanked; the default price code differs on 49 of 49 sampled customers (every customer moves from a discount level to a list level). Evaluated N of M columns. |
| Counterexample | F15, a products file byte-identical to the one that produced live state | Column profile of the file and live, taxonomy codes resolved to names | **Silent.** Trips if the check compares the file's taxonomy names with stored codes: B7 once reported 100% disagreement on this file for that reason. Fixed for brand codes; still open for collection, category and group codes. |

Sources (supercat-4.0 `ca5e93e`): `ground-truth/OPEN_ITEMS.md` items A26 and A26a (failure; the 749,
3,517, 3,418 and 49-of-49 figures are from `acceptance/b7_lossy.py`'s header and A26a); `ground-truth/SESSION_HANDOFF.md:420-434`
(counterexample). **Verified** as recorded there; not re-run here. The failure was caught before upload,
so nothing was lost: it tests the prediction, which is the job.

A third case, with real damage and no figures beyond the count: F15 lost live images on 19 products when
a regenerated products file blanked the image column (`ecatlib/carryforward.py` header). **Verified** as
recorded; no date or file kept, so not a fixture.

The F14 pair (products 27 Oct 11:17 against 26 Oct 23:19; inventory 27 Oct 13:17 as the counter) stays as
a design pair, the integrator-sent instance.

## Search in active customers: FOUND, file-side

- **Postgres: not findable there.** The before-state is not kept (above). No query was run.
- **File-side: FOUND** in two active orgs, from the onboarding agents' recorded runs (above). Not a
  fleet count: these are the orgs the implementation work touched.
- **Lane: onboarding (file landing).** DO-14 runs before upload and needs the file, the previous file
  and live counts. That is `plan/history/SPEC_FILE_LANDING.md`'s "profile the file, predict its effect".

## Kylor's call, 2026-10-29: a review flag with context, not an alert or a fix

A shrinking catalog is not wrong by itself. A brand may have dropped a product line on purpose, or the
file may simply have missed one. So DO-14 is a review item for the admin, the same tier as RV1: it never
fires as an alert and never blocks or reverses anything on its own. Its job is to give enough context for
the admin to say "intended" or "missed" quickly:

- **What shrank, grouped the way an admin thinks:** by brand and collection first, then the count of
  scattered items. "All 46 items in one collection are gone" reads as a discontinued line; "212 items
  across 9 collections" reads as a missed or partial file.
- **Which way it moved:** records dropped (replace or soft-delete), or a column blanked or changed on
  records that stay (images, prices, default price code).
- **Against what:** the previous accepted file (B6) or live (B7), and how many columns or records were
  evaluated, N of M.
- **What happens if nothing is done:** for a file already loaded, that is the current state; for a file
  held before load, what loading it will remove.

The admin's answer works like RV1's approve step: "intended" is recorded and the same change is not
flagged again; "missed" is the admin's to fix by sending a corrected file. The fixer path (agent sends the
fix) does not apply here.

## Recommendation

1. Keep decision 1 as it is for the monitor. A2 and RV1 behave as intended on F14.
2. Make DO-14 a review item in the file-landing lane, with the context above, built on supercat-4.0's A1,
   B6 and B7 rather than new code. The pair above tests it; the expected output for the failure case is a
   review item with context, and for the counterexample, silence.
3. Fix the open taxonomy-code join (collection, category, group) before DO-14 runs on any org; the
   counterexample above exists to catch it.
4. Add one sentence to the RV1 meaning line, not a rule change: "`.failed` files with only non-fatal errors
   did load."
