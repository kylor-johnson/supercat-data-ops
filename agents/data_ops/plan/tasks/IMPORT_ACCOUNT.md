# Task note: the per-client import account (1.0's lead output, LOCKED 49)

**Status (2026-11-18, late): v0.7 on all six pages (`c2d9ef4ff`); Kylor read them ("much better"); his notes and the pattern list (LOCKED 54) are the next builder's round, below ("Pattern round"); then one check. Branch `do/import-account`, not merged. No page is frozen yet.**

Written 2026-11-13 by the orchestrator after Kylor's north star (top of `CHARTER.md`). Not started. **No new reads**:
the rerun's saved reads (`~/scratch/dataops/private/raw/live_2026-11-11/rerun/`) are the data. One read is listed for
Kylor's yes (product names); it runs only on his word.

Branch `do/import-account`, its own worktree `~/repos/supercat-data-ops-import-account`, from `main` at or after the
commit that adds this note. Read `CHARTER.md` (the north star first), `plan/LOCKED.md` items 44, 45, 47, 49 and 50,
`READ_FIRST.md`, `COMMUNICATION.md` (it wins on wording), `IMPORT_BEHAVIOR.md`, the six client context records
(`context/L1.json` to `L6.json`: their `data_in`, `data_out` and `feed` lines are the list of files per client), the
run records the rerun wrote (private `runs/rerun_2026-11-11_plain/`), and Kylor's grades in the private
`reports/rerun_grades_2026-11-13.md`. **The reference (2026-11-18; replaces the Nov 13 dry run as the target):** frozen page: none yet (private path,
sha256, day and Kylor's pass sentence go here when he freezes one; he is asked each time he reads pages, never waited
on). Until then the reference is his written calls in `COMMUNICATION.md` ("Kylor's wording calls") and the L1 section
of the private page `runs/import_account_2026-11-11/import_account_2026-11-11.html`, which he read as "it looks fine".
It is a reference, not a template: aim at what leads, what stays quiet and what the reader does, never its sentences.

**Serves**
- North star stage: 1.0 Identify, its lead output: every client's imports accounted for, both ways, one page each.
- Path step: the per-client import account (LOCKED 49, 50(c)), after step 5 and before step 6 of item 30.
- Skill or job: Skill 1 (account for every load) as the frame; Skills 2 to 5 become rows inside it.
- Harness gap: presentation (one page per client, a line per file) and the run record per org with one line per feed (Skill 1's blocking gap in `PATH.md` section 3).
- Wedge: 01 product ingestion and normalization; 06 catalog QA and governance; 08 order integrity.
- Board case or account: the six rerun clients (L1 to L6); the board's Nov 2 silent outage (L1) is a known line, not a catch.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The per-client import account: one page per client, one line per file both ways | run record | "Every load accounted for" (Four results); LOCKED 49(a) |
| Exception rows under a file's line (today's cards, unchanged in substance) | kylor | "Every client card goes through Kylor; none goes to a client" |
| The context lines ("known: ...") from tickets and calls | support | "Support doesn't have to dig" (Four results) |
| The six pages with real names, for grading | private page | "Private page: Kylor and the support lead" |

## 1. What to build

1. **A file list per client, from the context record.** Every `data_in` line (customers, products, inventory, prices
   and contract prices, pictures, stories, Sales Portal invoices and orders, anything else the record names) and every
   `data_out` line (orders to the ERP, error emails, files we leave for the client). A file the record names that had
   no load in the period still gets its line ("Not sent in this period; usual: …"). A load of a kind the record
   doesn't name gets a line and a note that the record is missing it.
2. **One line per file, in plain words** (`COMMUNICATION.md`): who sends it and how often, then four answers:
   - **On schedule?** For files with a confirmed rhythm: nights arrived of nights expected since the watch date, and
     the missed dates in words. For by-hand and irregular files: how many updates, on which days.
   - **What came in:** the number that matters to the reader (customers on the iPads, products with stock, products
     with a main picture), never file rows.
   - **What didn't, and why:** from the import log and server code only; no guessed cause.
   - **Intended?** Weighed against the client's history and the context lines (item 3). A status word from a fixed
     set: Flowing, Needs action, Missed, Expected, Not sent, Can't see. "Flowing" when nothing needs a reader.
3. **Context before any flag (LOCKED 49(c)).** For each client, read its HelpScout tickets from the census's saved
   pull (private `reports/ticket_census/raw/all_window.json`, by the client's email domain) and its recorded calls
   (Fathom, read-only: summaries, and the transcript wherever a line will quote it). Write what explains a line into
   the client context record as a new `known` section (pseudonymous, sourced, dated: "the nightly QuickBooks jobs
   stopped Nov 2 to 3; fixed Nov 4, PR #2706"). A line a known item explains says "Known: …" in one line and isn't raised.
   L4 is the test: its NetSuite orders may be an order type that isn't mapped yet, which the tickets and calls
   already discuss. If so, the line says that, and no card appears.
4. **Exceptions as rows under their file's line (LOCKED 49(b)).** Today's cards and support notes keep their three
   parts and one reply, but sit inside the line they belong to (the stuck order under "Orders to QuickBooks"). The
   page's headline is two sentences about the whole client, never one order.
5. **Products by name (LOCKED 49(d)).** Where a row names a product and the saved reads have no name, the row shows
   the item number and the page lists the one read that adds names (products: name and description for the named
   items, one org) for Kylor's yes. If he says yes, run it through `rules/read_guard.py` for all six orgs in one
   approved batch and save it privately.
6. **The runner and tests.** `rules/import_account.py` builds each client's account from the saved reads plus the
   context record, as data (the run record) and as the private page. Tests: each of the six has every file in its
   record with a line; a file with a missed night says the dates; a "Known" line never raises a row; no internal word
   (the plain-words gate covers the page); every number on the page cites a fact (`rules/claim_check.py`). The golden
   set gains one case per new behaviour (edit class 49, logged before and after).

7. **The fleet line, after the six pass the verifier** (Kylor, 2026-11-13: "are we too narrow in only using a few
   clients"). The six were picked from tickets and the board, so they lean toward messy integrations; 93 clients are
   active (supercat-4.0 `ttfv/active_orgs.csv`). Design one line per active client from counts-only reads across all
   of them (per client, per file kind, per day: loads, refused lines, warnings; orders submitted, sent, stuck), in the
   shape of the Nov 2 fleet count (`evals/FLEET_COUNT_2026-11-02.md`: counts only, no client named in the repo). Each
   line says "all flowing" or how many files need a look, and the same file breaking at many clients on the same day
   is one platform line, not many (charter step 3). It picks which clients get a full page next. **List those reads
   at Stop 2 for Kylor's yes; run none before it.** Pick two plain FTP-only clients from the fleet line for full pages,
   since none of the six is one.

## 2. Stops

- **Stop 1 (before code):** L1's page and L4's page made by hand from the saved reads, in the dry
  run's shape, plus the file list for all six. Private page and a five-line report. Show it to the orchestrator, not
  Kylor; the orchestrator rules on shape and words (LOCKED 46(c)).
- **Stop 2 (built, pushed, not merged):** all six pages from code, the fleet line designed with its read list (item 7). A fresh verifier (`plan/VERIFIER_PROMPT.md`)
  re-derives every number, date, name and cause on all six before Kylor sees them; then Kylor grades only "would the
  reader understand it and know what to do" and "send or not".

## 3. Bounds

Read-only. No new Postgres reads without Kylor's yes (item 5 is the only one listed). Never touch the company repos.
No real names in the repo (pseudonyms; the page with names is private). No subagents or workflows. Name scan `--all`
before every push. Don't build a new check: the census ranks the next ones (LOCKED 50(b)); this task presents what the
existing checks already found, one line per file.

## 4. Evidence record (`plan/EVIDENCE_TEMPLATE.md`)

End with `evals/EVIDENCE_<date>_IMPORT_ACCOUNT.md`: what was built, the six pages' line counts, what each "Known" line
rests on, what stays NOT CHECKED per client, the verifier's result, Kylor's grades. "Path: step (import account).
Moved: … Not touched: …".

## Kylor on the dry run

Superseded 2026-11-18: he never answered on the Nov 13 dry run; the reference is now the one above (process review §2,
claim 4, and §14 A).

## The orchestrator's rulings at Stop 1 (2026-11-13; LOCKED 46(c))

Stop 1 accepted: both pages match the saved reads (spot-checked: L4 inventory 31 of 31 nights, 896 skipped items,
990 products with a stock row). The four corrections to the dry run are right; the dry run was wrong on them.
1. **The NetSuite "Known" test moves to L3.** L4 sends no orders through eCat (no order export in its saved reads).
   Kylor's "do not send" with the order-type context came on L3's card. Item 3's test is L3: if tickets and calls
   explain those orders as an order type not mapped yet (Hold for Confirmation), the line says "Known" and no row is raised.
2. **Two status words are added, for setting lines only:** "Set up" and "Not set up". The fixed set is now Flowing,
   Needs a look, Missed, Expected, Not sent, Can't see, Set up, Not set up. Use "Needs a look", not "Needs action".
3. **L4's import errors reaching no one is a line that needs a look, for support.** Its nightly inventory file is
   automated, so a failed night would be silent, the same shape as L1's Nov 2 outage. The line says it in one plain
   sentence ("If a nightly file fails, no one is told"). The headline stops saying nothing needs a look. It is
   support's to fix and is never a client card.
4. Unscheduled loads that aren't in the context record (L1's 13 extra inventory updates) stay on the page as "Not in
   our notes", one line, never as a row needing a look unless something was lost.
5. The product-names read waits on Kylor. Build with item numbers; the page lists the read.

## The orchestrator's rulings at Stop 2 (2026-11-13)

Stop 2 re-run by the orchestrator on `1b89c3fb5` in a throwaway worktree: rule output exit 0; golden set 454/454 plain
and `--strict`, 9 added, none edited or removed; path gate pass; name scan `--all` 710 files clean; no real customer
code in the branch. The builder's four choices stand: the not-in-notes count starts at the watch date; orders stuck
from before the period are rows; the duplicated customer number is corrected; L6's portal "complete" warning stays in
the details (the verifier settles from server code what it changes).
1. **Every row under a line has the three parts** (LOCKED 45(a)): what's wrong, what it costs the client, how to fix
   it. L6's invalid-email row has only the first: add that reps can't see or order for that customer on the iPad
   while it's left out, and the fix (correct the buyer email for that customer in the client's ERP; the next daily
   file brings it in). The email itself is not in the import message and the customer isn't in eCat, so the row says
   the email has to be read from the client's file. Check every row on all six pages for the same gap.
2. **Name the ERP** where the context record names it; "the client's order system" only where it doesn't.
3. Reads: if Kylor says yes to the small batch (product names for L1, L4, L5, L6; unsaved orders by order for L2, L3,
   L6; L2's import messages re-read, the read that failed on Nov 11), run them through `rules/read_guard.py`, save
   them privately, and rebuild the six pages. The fleet reads wait until Kylor has graded the six.


## The orchestrator's rulings on the first verifier pass (2026-11-17)

The verifier (`evals/VERIFY_2026-11-13.md`, branch `do/import-account-verify` at `a34f87e3f`; private copy
`reports/VERIFY_2026-11-13_private.md`) found 0 of 6 pages right and 19 wrong claims. All 19 stand. The branch is
not merged to main (it sits on unmerged work): the builder fast-forwards `do/import-account` to it, masks the one
customer name it carries (fix 10's line names an L3 customer), and deletes it. Three classes of error, so each fix
is applied on all six pages, not only where the verifier found it:

A. **Who refused the order.** Four refusals were eCat's own checks, written as the ERP's answer (fixes 4, 5, 8, 12).
   For every refusal message on every page, find in server code (`git show` only) whether eCat or the ERP wrote it.
   eCat's own: "eCat didn't send it because …"; the ERP's: "QuickBooks answered …". The fix follows: an eCat check is
   fixed in eCat; a rule that refuses every time (L5's resubmissions) gets no Resend fix.
B. **Counting a schedule.** A nightly file is counted at its nightly hour from the context record; an update at
   another hour is counted once, as an extra, never as the night (fix 2). Every missed night of a daily file says its
   date, including a single one (fix 15). Dates are in the client's time (Eastern unless the context record says
   otherwise); re-check every timestamp after 8 pm Eastern (fix 10).
C. **Unread is not fine.** A file whose warnings couldn't be read is "Can't see", never "Flowing" (fix 6); a stale
   message is a detail, never a row (fix 16); what support thought is never written as found (fixes 18, 19).

Rulings where the fix needed a call:
- L1 known line: the stop covered the nightly runs of Nov 2, 3 and 4 (the Nov 4 afternoon update came before the
  fix); customers came back Nov 6. Say that. L1 inventory's other misses (Oct 21, 29, Nov 11): check tickets and calls
  first; if nothing explains them, they stay as dates on the line (a later file restored stock), not rows.
- L3's Nov 11 order is a row under "Orders to NetSuite": failed once on a timeout, nothing retries; a $5,300.00
  order may or may not be in NetSuite; fix: check NetSuite for it first, Resend only if it isn't there.
- L5's five resubmissions: eCat's rule refuses them every time, and whether each original reached Business Central
  needs a read we don't have. This is a support line ("Needs a look"), not a client row; list the read (the original
  order of each resubmission, one org) for Kylor's yes, do not run it. The 9 older orders include 2 never tried (Aug 7).
- L6's daily files: one miss (Oct 18), the next day's whole file replaced it: status Flowing, the date said.
- L6's unsaved order stays a row: it isn't in eCat's order history (restore through Order Recovery); the client's
  order email normally goes from the iPad either way, so whether they have the order can't be seen: ask them to check.
- L6's headline drops the related item; L2 and L6 headlines say "an order".
- Every page header names both reads of Nov 13; L1, L4, L5, L6 drop "product names, none run".
- The evidence record gets a "Rebuild" section naming the one command that rebuilds the private page.
- Golden set: one case each for A, B and C (edit class 49, logged before and after).

## The orchestrator's rulings on the second verifier pass (2026-11-17)

The second pass (`evals/VERIFY_2026-11-17.md`, branch `do/import-account-verify-2` at `330698d72`; private copy
`reports/VERIFY_2026-11-17_private.md`, the v0.2 pages it checked in `reports/import_account_v02_f16a43ad6/`) checked
L6, found L3 right except two call lines it couldn't read, and found 8 wrong claims on L1, L2, L4 and L5. The builder's
two flags are settled: L1's 9 stands. All 8 fixes stand, with these calls:
- The branch is folded into `do/import-account` like the first, not merged to main. Its line quoting L4's footer
  names the client: mask it to L4 before deleting the branch. The name scan said clean, so the builder greps that
  file by hand too.
- **The private page is stale** (still v0.1). The rebuild writes the private page at the task note's path, and the
  evidence record's "Rebuild" section names that output path. The next verifier checks that file, not a scratch copy.
- **L6, October:** one sentence, no repeat: "Nothing came October 18; October 19's files came in the afternoon instead
  of overnight." Flowing.
- **L5:** 2 older orders not sent, with a Resend fix if they qualify; 7 resubmissions (5 refused, 2 never tried) on the
  support line, no Resend step. Products files lack three columns, named.
- **L2's stuck order:** no admin screen sets the order's Warehouse field, and whether the rep can re-enter it on the
  iPad isn't checked. The row says the order needs a Warehouse value that no Admin Console screen can set, and the
  fix is support's (until that is checked, it is "Needs a look" for support, not a client step).
- **Ranges, not "about":** L1 118 to 126, L4 896 to 936. **L2:** the 18 off-hour updates are counted once, as extras.
- **L5's customers Known line** cites only what explains the customers files; if nothing does, it isn't "Known".
- **L4:** "one file comes every night"; the footer's ticket counts come from the census pull as counted, or go.
- **Calls the verifier can't read:** for every call a page or Known line cites, the builder saves the Fathom summary (and
  any quoted transcript lines) privately in `raw/live_2026-11-11/import_account/calls/`, one file per call with its
  recording id. Fathom is read-only and item 3 already directs these reads; no Postgres read is involved. A line whose call
  can't be saved drops the call.

## The orchestrator's rulings on the third verifier pass (2026-11-17)

The third pass (`evals/VERIFY_2026-11-17b.md`, branch `do/import-account-verify-3` at `03febf7b3`; private copy
`reports/VERIFY_2026-11-17b_private.md`) checked every claim: L1, L4 and L6 right; one wrong claim each on L2, L3 and
L5, and one context note too strong. The private page is confirmed as the build of `2ce9e5562`. All four fixes stand.
The branch is folded into `do/import-account` like the first two (no client names found in it) and deleted, with its
worktree `~/repos/supercat-data-ops-verify3`.

1. **L3's Known line, and the same line in `context/L3.json`:** three statements, dated, nothing more: Oct 29, a Hold for
   Confirmation order had gone in as a sales order and the Quote mapping was agreed; Oct 30, the fix was to go in that
   day; Nov 13 (Kylor), not configured yet and being built.
2. **L2's 9 older orders:** quote each reason the order system gave, with its count (the PO number already exists: 5;
   an invalid promo code: 1; credit hold: 1; and the rest as given). The fix names what changes before a Resend (a new
   PO number for the five). Cite the Jul 31 and Aug 3 tickets that cover them.
3. **L5's locked-record order:** Business Central was busy, so there is nothing to correct. Treat it like L3's timeout:
   check Business Central first (the order may be partly there), and Resend only if it isn't.
4. **`context/L2.json`:** "every day of the period", not "every day".

Two calls on the context the pages miss (LOCKED 49(c): tickets and calls read before anything is flagged):
5. **The ticket read covers the whole census pull for every client.** L2, L3, L5 and L6 read only from mid-September.
   Read each one's tickets back to the pull's start; anything that explains a line becomes a sourced Known line, and
   the footer says the window read. Where nothing changes, say so in the evidence record.
6. **L5's resubmissions:** the August tickets put the duplicates down to the July 28 iPad app bug and say they weren't
   sent to the client's ERP. The resubmissions inside that window become one Known line citing the tickets, not a support
   line. Those outside it stay on the support line, and the listed read (the earlier order of each) shrinks to them. If
   none are left outside, the read goes.

## The orchestrator's rulings on the fourth verifier pass (2026-11-17)

The fourth pass (`evals/VERIFY_2026-11-17c.md`, branch `do/import-account-verify-4` at `35374ce8a`; private copy
`reports/VERIFY_2026-11-17c_private.md`) found L1, L2, L3, L4 and L6 right and two wrong claims on L5. Both fixes
stand. The branch is folded into `do/import-account` like the others and deleted, with any worktree it left.

1. **L5's order with no ship-to code** (the Sep 18 order): the fix is the client's to make: fill in the order's Ship to
   code (Admin Console, Orders, Edit), check Business Central for a partial order first (eCat creates the header
   before the step that failed), then Resend only if it isn't there. The Known line says support found it and what it
   needs; it never says recovered or done, since the order hasn't reached Business Central.
2. **L5's five August resubmissions:** "eCat's own rule stopped 3; 2 haven't been tried, and the same rule would stop
   them."

Three calls on what the verifier left to me:
3. **L5's Known line on the July 28 copies** says what is true on both sides: support told the client they were copies
   that won't be sent, and they still sit in eCat as waiting to send. A detail for support (clearing them is a write),
   never a client row.
4. **L2's "PO number already exists" order shaped like a resubmitted copy:** for that one order the fix is to check the
   client's system first, because the earlier order may already be there and a new PO number would send it twice.
   The other four keep the new-PO fix.
5. **L6's Aug 13 ticket** (a safeguard blocked orders from reps on older app versions; same rep account) goes in the
   unsaved order's details as a lead, worded as not shown by any saved read. It never becomes the row's cause.

## Kylor on the six pages (2026-11-17), and v0.6

The fifth pass (`evals/VERIFY_2026-11-17d.md`, branch `do/import-account-verify-5` at `b22a448df`) found all six
right. Kylor read them and the pages are not sendable yet: LOCKED 52 sets the rules. Per client:
- **L1:** the orders line leads with the one stuck order in the client's words: an $8,800.00 order from Oct 27
  didn't reach QuickBooks because the order has no customer number (settled by the orchestrator from `a1_waiting`
  227: `customer_num` is empty, which is how an order for a customer a rep added on the iPad looks; such customers need
  a QuickBooks number before Resend). Fix: set the customer up in QuickBooks, put its number in the order's Bill to
  code, Resend. There is no setting that prevents it today; the row says new customers added on an iPad always need
  this step. "122 sent, all saved" is the Up to date summary; the retry change, the pre-go-live orders, the reports
  folder and "orders that never left an iPad" go to the support section.
- **L2:** inventory and stories are Up to date (31 of 31 landed); the unread warnings go to "What we couldn't check".
  The Warehouse row gets the missing second fix (settled in server code, `git show` only): the exporter reads the
  order custom field keyed `warehouse` (exporter X1), an order custom field has a "Required" box in
  Admin Console (Order Custom Fields), and the iPad receives that flag, but only for the user groups the field is
  assigned to (`organizations/build_organization_hash.rb`, `order_custom_fields_attrs`). So the stop-it fix is: make
  sure Warehouse is required and assigned to every rep user group. Whether it already is needs read (1) below; until
  then the row says both settings and that they weren't checked.
- **L4:** settled by the orchestrator from SuperCat's own build notes for this client (private): the retired related
  item (the White 65W USB Outlet) is not discontinued. It is a new item priced in Canada but not yet in the US, left
  out of the products file until a US price comes; the nine other colours list it. The row is a Confirm for the client:
  send its US price (already asked in SuperCat's follow-up) and it goes in, or say it isn't sold in the US and it comes
  out of the related items. SuperCat builds this file, so the fix is ours either way.
- **L5:** the option files (options, option groups, matrix options, option pictures) are Set at setup (June, May for
  option pictures). The whole page is reworked under 52: no "Not sent", no read-window words.
- **L6:** customers and the daily bundle are Up to date; Oct 18 and 19 move to the details.
- All six: Up to date replaces Flowing; Needs attention replaces Needs a look; follows-products files judged per 52(a).

Reads for Kylor's yes (one org each, through `rules/read_guard.py`, saved privately): (1) L2's order custom fields
(key, label, required) and the user groups each is assigned to; (2) for each of the six, the products added since each
follows-products file's last update that lack a story, a main picture, a stock row or a price. If he says no, the
follows-products lines say what the saved reads show and the gap goes to "What we couldn't check".

The fifth verifier branch is folded into `do/import-account` and deleted, like the others.

**Kylor, 2026-11-17: yes to all 7 reads above.** Run them through `rules/read_guard.py`, one org per read, with a
LIMIT and date window, saved privately in `raw/live_2026-11-11/import_account/`.

## The orchestrator's rulings on v0.6, round 1 (2026-11-17, before the sixth verifier)

v0.6 built on `do/import-account` (`8770a4590` the reads, `921cc6900` the pages). Re-run by the orchestrator in a
throwaway worktree on `921cc6900`: rule output exit 0; golden set 472/472 plain and `--strict`; path gate pass; charter
lint 0 hits; read guard pass (33 reads declared); foundation and import account tests pass (6 pages, 53 lines);
name scan `--all` 740 files clean (pipefail, last line read); hand grep of the diff and both commit messages against
the private page, the saved reads and the private keys: nothing new. All 7 approved reads ran once, through the
guard, one org each; none is NOT CHECKED. The guard gained two tables (order custom fields and their user groups),
with five refusals as tests. The builder used about 630k tokens with the fixes, above the 150k to 350k stated to Kylor.

**What read (1) settled.** L2's Warehouse order field is already required, and it is assigned to 12 of the 14 user
groups. The two without it are rep groups (3 users, all on an iPad since October 12). So the stop-it-again fix is to
assign it to those two groups. Which group the stuck order's rep is in was not read; it stays under "What we couldn't
check" and the row does not say why that order had no Warehouse.

**The builder's calls that stand** (each asked "would the client care, and what would they do?"):
1. Rows are written with no "you" (today's readers are Kylor and support; the note gate refuses second person).
2. A related item taken out of eCat is a Confirm on L1 as on L4: only the client knows whether it is still sold.
3. Unsaved orders with a $0.00 total are a Confirm (L3): they may not be real orders.
4. L4's 156 products without a story are a Confirm; its 7 without a main picture are Needs attention.
5. Up to 3 older stuck orders get a row each; more than that is one row with the total (L2's nine).
6. A by-hand file with nothing new is Up to date with its last update, never "missed".
7. L5's files come through the day, which 52(a)'s four speeds don't name. They are judged by day over the last seven
   days and by whether the latest file was used. This is within 52(a) ("from its load history"); Kylor can overrule.
8. "Added since" can't be read exactly (eCat keeps the day a product last changed, not the day it was added), so rows
   say "added or changed" and the limit is said once under "What we couldn't check".
9. Orders that never left an iPad, the reports folder, orders from before go-live and resubmitted orders are support
   notes, not lines.

**Four fixes ruled before the verifier:**
1. L2's nine older orders: one plain sentence in the row (how many, the dates, the total); each order's answer from
   the order system and its own fix go in the details (52(d)).
2. Error emails that go to no one (L3, L4) stay "Not set up" and stay support's (Stop 1 ruling 3; whether the client
   is told is Kylor's open decision, not re-asked). But the collapsed list no longer says its files "need nothing":
   it is "Everything else" with counts by status word, the headline counts only Up to date and Set at setup lines as
   needing nothing, and the Error emails line says the consequence in one sentence where a file is automated or
   orders go to an ERP.
3. L5's $3,204.00 order is dated by the day the rep wrote it (September 18, the ticket of October 5), not the day it
   reached eCat (October 6), which goes in the details.
4. L4's related-item row: the build-notes background moves to the details; the row keeps what we see, the question,
   and what happens on yes and on no.

**Left open on purpose** (nothing saved or in code settles it; each is said on the page under "What we couldn't
check", none is asked of Kylor): why L4's October 28 products file left the related item out (the July notes say new,
Canada-priced, US price list requested; none says "left out until a US price comes", so the page doesn't); whether a
rep can enter Warehouse again on the iPad for an order already sent; whether L3's 58 products without stock were
added after August.

**After the fixes** (`ffa7304d3`, re-run by the orchestrator: the same gates pass; golden set 472/472 twice; import
account test 325 sentences, 0 failures). Two things differ from the wording ruled, and both stand:
- L2's fix line says "why each order didn't go and what to do for it is in the details": "reason" is on the banned
  list and the claim check dropped it. The list is not changed.
- L5's September 18 rests on the October 5 ticket (the rep's September 18 order for the same amount), matched to the
  order by amount; the order number's date part agrees but is not the source. Inferred, said so in the evidence
  record. If the verifier finds it too thin, the fallback is "reached eCat on October 6".


## The orchestrator's rulings on the sixth verifier pass (2026-11-17, v0.6 round 2)

The sixth pass (`evals/VERIFY_2026-11-17e.md`, `2e8778ca5`, folded in) marked 0 of 6: 8 wrong claims, 1 it couldn't
check, 6 notes. Everything new in v0.6 that it re-derived held (every rhythm, every last-seven-days count, the setup
months, the Warehouse facts, every headline count). Round 2 is `abc732c65`; re-run by the orchestrator in a throwaway
worktree: the same gates pass, golden set 472/472 twice, import account test 327 sentences, name scan clean.

**The eight wrong claims, all fixed as the verifier's sources say:**
1. L1's stuck order: Resend fails until the nightly customers update has brought the new customer into eCat with its
   QuickBooks id. The fix now gives the steps in the order that works.
2. L1 inventory: 118 to 125 items (126 was lines).
3. L2's nine older orders were sent and not accepted; "eCat hasn't sent them" is gone.
4. L2 Warehouse: the path is Admin Console → Orders → Custom Fields.
5. L3: four unsaved orders were sent before NetSuite went live on October 30; "during the build" is gone.
6. L5, both orders: each was tried once; the row says what happened to each.
7. L5, both orders: the fix says to remove a partial order in Business Central before Resend.
8. L6 sales history: the count of more rows is quoted from the latest update with its date, not as one number for 30.

**Rulings on what it couldn't check and on its notes:**
9. L4: nothing saved shows SuperCat's July follow-up about a US price was sent. The clause leaves the row; the support
   section says it is drafted in the build notes and that whether it was sent isn't in what we read.
10. L5's order dated September 18 stands: amount, ticket, the blank ship-to code, the rep's number prefix and the
    day eCat got it all agree, and no other order of that amount is in the reads.
11. Where every product was last changed after a file's last update (L3, L4), "added or changed since" says nothing
    and reads as if the products were new. Those rows say the plain fact ("7 of the 1,033 products are without a main
    picture"). L4 pictures stays Needs attention, L4 stories stays Confirm, L3's 58 stay a detail under Set at setup.
    "Are without" rather than "have no": the claim check refuses "have no" without a zero count, and the gate wins.
12. L4's 7 picture names and the count come from one read (November 11). The story count is from the November 17
    read, the only one that counts stories.
13. The zeros ("No product added since then lacks …") stay; the page says once that the read ran on November 17.
14. A Known line under a nightly file names the nights that file itself missed (L1's inventory came in on November 2;
    its customers file did not).
15. L2's stop-it-again step stays as built: right per code, and the page already says it isn't known whether it
    would have stopped this order.


## The orchestrator's rulings on the seventh verifier pass (2026-11-18, v0.6 round 3, the last)

The seventh pass (`evals/VERIFY_2026-11-17f.md`, `68f3a1c2d`, folded in) marked 3 of 6 (L2, L3, L4). Every sentence
the sixth pass found wrong now holds. Left: 1 wrong claim (L1), one kind of sentence it couldn't check on four lines
(L1 twice, L5, L6), 7 notes. No new live read is allowed, so every fix below is made from the saved reads and code.

**The wrong claim:**
1. L1's stuck order, "How to fix it": the nightly customers update brings a QuickBooks customer only when its
   "Customer #" field is filled in QuickBooks, and Resend also stops when the customer is without a default sales tax
   code there. The step says both, before "wait for the next nightly customers update": fill in Customer #, set the
   default tax code. The client would otherwise wait for an update that never brings the customer.

**The sentence it couldn't check ("No product added since then lacks a main picture / a story"):**
2. Ruling 13 of the sixth pass is withdrawn. For L1, L4, L5 and L6 every products update re-stamps every product, so
   the November 17 read's zero is forced by its window and says nothing. The sentence comes off every line where the
   read can't be shown to have looked at products. It stays only where it can (L2, as the verifier found).
3. Where a second saved read gives the count, the row says the plain count, as ruling 11 did for L3 and L4, and the
   status follows the same rule L4's pictures line follows: L1 Pictures (4 without a main picture, November 11 read),
   L5 Pictures (17 without, same read). The status line and the details must agree. The zero test in `_follow()` must
   not return before the "every product changed" test.
4. Where no second read exists (L1 Product stories, L6 Product stories), the line keeps only what is seen (the file's
   own last update and rhythm) and its status rests on that alone; "whether every product has a story" goes once
   under "What we couldn't check", with the plain reason: the check looks only at products not updated since
   November 11, and every product has been. Never a status of its own (52).
5. L6 Pictures and L3 Pictures hold from the November 11 picture read alone and stay.

**The notes:**
6. L1 Inventory "7 of the last 7 days" stays Up to date: stock was updated that day, which is what the client cares
   about. That the November 11 nightly run did not come at its hour and two updates came later that morning goes in
   the support section.
7. L1 "That is how an order looks when a rep adds a new customer on the iPad" is not shown for this order. It becomes
   "This can happen when a rep adds a new customer on the iPad."
8. L3 and L4, the last "What we couldn't check" line names only the files it is true of (L3: the stock number; L4:
   stories and pictures, not inventory).
9. L4's headline asks what the row asks ("sold in the US?"); "still sold" is gone.
10. L2: one of the nine is a quote. The row says "8 orders and 1 quote" wherever it says 9 orders; the total stands.
11. L5's ship-to fix says the code must be one Business Central has (three other orders were refused for a code it
    did not find).
12. L1's footer PR states stay in the support section with the date of the read they come from.

Each of 1, 3, 4, 7, 9, 10 and 11 becomes a test that refuses the old wording. This is the third round: if the next
verifier does not mark all six, the orchestrator stops and tells Kylor what keeps failing.

**After the fixes** (`bc965aa79`, re-run by the orchestrator in a throwaway worktree: the same gates pass; golden set
472/472 twice; import account test 331 sentences, 0 failures; name scan clean). Two wordings differ from the ruling
and both stand:
- Ruling 4's reason doesn't say "every product has been" updated since November 11: no saved read shows a products
  update between November 12 and 17. The page says what holds: the read looks only at products last changed by
  November 11, a products update re-dates the whole set, and no saved read shows how many products it looked at.
- "Whether every product has a story" reads "Whether there are products without a story couldn't be checked": the
  claim check refuses "every" without a count, and the gate wins.


## Stopped after three rounds (2026-11-18): four of six, not six of six

The eighth pass (`evals/VERIFY_2026-11-18a.md`, `1c96db250`, folded in) marked L3, L4, L5 and L6. L1 and L2 each
have one wrong claim, and nine notes wait for a ruling. Per the orchestrator's rule, no fourth round was started;
Kylor decides what happens next. Nothing below is ruled.

- **L1, the stuck order's fix, wrong three passes running, each time one step further on.** Pass six: the nightly
  customers update must come before Resend. Pass seven: the customer needs Customer # and a default tax code. Pass
  eight: the customers import also refuses a customer without a billing address line, city, state or postal code,
  so Resend still fails. The fix is written one condition at a time from what the last verifier found; nobody has
  listed every condition from the code in one go.
- **L2, Picture sync is called "run by hand".** The products import queues it itself after an update whose file
  names pictures by web link. The rhythm, and so the status rule applied, rest on nothing; the same gap is in the
  context record. It last ran September 29 and why it stopped is not shown.
- **The nine notes**, of which three could move a mark: inventory lines the page calls "skipped" are saved by the
  code (L4, L5, L6 were marked on eCat's own message); L2's Portal history is listed as going out where L1 and L6
  list the same files as coming in; L2 Pictures is Up to date with 41 products without a main picture while L1, L4
  and L5 are Needs attention for 4, 7 and 17.


## v0.7: Kylor's read of 2026-11-18 (his words win over LOCKED 52's status words where they differ)

Kylor read the pages after the eighth pass: the facts mostly hold, the pages still lose a client. His calls, then the
build. **One page first (L1), which Kylor reads before the other five are touched.**

**His calls:**
1. An inventory file that lists items eCat doesn't have is normal (a client sends its whole ERP inventory; only some
   collections are in eCat). Never flagged, never called skipped. At most one neutral line in the details: the file
   covers more products than are in eCat, and stock loads only for the ones in eCat.
2. Products without a main picture or a story are **Confirm**, never Needs attention, on every page. The row offers
   "these are right as they are"; once confirmed, those products are not flagged again.
3. L2 has no Sales Portal. The line comes off. Before any file is listed, the build checks the client's
   subscriptions; a product the client doesn't have never gets a line.
4. "Sent by hand" becomes "Manual import; last updated <day>" (clients edit products themselves, or send data that
   SuperCat loads). "Set at setup" becomes "Live", with when it was loaded and, where known, what a regular feed is
   waiting on. "Follows products" is dropped; the line says when it last updated.
5. Every row opens with the issue in one plain sentence. Then why it matters. Then the fix as numbered steps, each
   saying where to click. A count of orders sent, or any line that names no issue, is never the opener: it goes in
   the details.
6. Needs attention is kept for what costs the client an order or data. Anything else that needs a yes or no is
   Confirm.
7. An open ticket on the same issue is named on the row, with its date and where it stands.
8. The page is a wireframe of the later stage: each Confirm row draws its reply choices (a box for "yes, this is
   right, stop flagging it", a box for "no, fix it", a notes box). Drawn only: nothing is wired and nothing is sent.
9. Context is read before anything is flagged: HelpScout tickets and HubSpot activity (clients often write to Kylor
   directly, and those are logged in HubSpot only sometimes). Where neither has anything the page says "nothing on
   record", never that nobody asked.

**Still owed from the eighth pass:** L1's stuck-order fix lists every condition Resend needs, from the server code in
one pass (not one more condition per round); L2's picture sync is started by the products import, not by hand.

**Reads Kylor allowed on 2026-11-18** (read-only, one client at a time, saved privately under
`raw/live_2026-11-18/import_account/`): HelpScout tickets and HubSpot activity for the six clients, and each
client's subscriptions. For the L1 sample only L1's are run.

**Verification adds one test:** from a row's first sentence alone, can the issue be named?


## Next round (2026-11-18, evening; `plan/PROCESS_REVIEW_PLAN.md` §12 step 2 as amended by §14 A to E)

One fresh builder (not a resumed session) on `do/import-account`, in its worktree. Estimate 600k to 700k tokens; say at
Stop 2 what was spent. Read first: this note's "Serves", "Stopped after three rounds", "v0.7" and this section;
`COMMUNICATION.md` whole (it wins on wording; "Kylor's wording calls" are his); LOCKED 29, 44, 45, 49, 52, 53;
`IMPORT_BEHAVIOR.md`; the L1 section of the private page (the reference); `evals/VERIFY_2026-11-18a.md`;
`plan/PROCESS_REVIEW_PLAN.md` §11 and §14.

**Build, in this order:**
1. **The allowed reads for L2 to L6** (Kylor's yes of 2026-11-18): HelpScout tickets (BigQuery, dataset `helpscout`),
   HubSpot activity, and subscriptions, one client at a time, read-only, Postgres reads through `rules/read_guard.py`
   with a LIMIT, saved with receipts under private `raw/live_2026-11-18/import_account/`, the same way L1's were.
   About 15 reads; no other read. Never read or print a secret.
2. **Subscriptions decide which files get a line.** Settle the tier-to-product table from server code (plans are named
   by tier); a product the client doesn't have never gets a line. L2 has no Sales Portal: its Portal lines come off
   (this also settles the eighth pass's note on L2's Portal history going out).
3. **The wording table** (§14 B): every status word, rhythm label, sender label, section heading and row opener on a
   v0.7 page comes from one table in code, one line each, each citing its `COMMUNICATION.md` line. After this, a change
   to that table alone is a wording change (rebuild, claim check, banned-words gate, import account test; no check).
4. **Status words cite their fact** (§11, lesson 4): each status on a v0.7 line goes through `say()` citing the fact
   its rule rests on (the rhythm fact with its source, `server_code` or a context line with a code line, or the row's
   fact). A status with no cite fails the build. Seeded wrong cases and their passing opposites, each naming its page
   and layer. Binding figures to metric and period (§11) only if you are under the estimate after the six pages;
   otherwise say so at Stop 2 and add it to KNOWN_LIMITS row 21 as the next session's first item.
5. **Every fix step from the full list of conditions in code,** each with a file and line, in one pass, before any
   check. L1's stuck-order fix is built (`f826612ed`, `4b7b26629`): add the file and line to each of its conditions if
   any is missing; do every L2 to L6 fix step the same way.
6. **L2's picture sync** is started by the products import (an update whose file names pictures by web link), not by
   hand: in the page and in `context/L2.json`, with the code line. L2's 41 products without a main picture are Confirm
   (53(b)).
7. **"Live"** built: when the file was loaded and, where known, what a regular feed is waiting on (53(a)).
8. **Inventory extras** never flagged and never "skipped" (53(d), L4 to L6): at most one neutral line in the details.
9. **`V07_PAGES` set to all six;** build L2 to L6 to the reference's shape: each row opens with the issue, then why it
   matters, then numbered steps saying where to click; Needs attention only for what costs an order or data, Confirm
   for any other yes or no, with the reply boxes drawn; an open ticket on its row, else "nothing on record".
10. **Every gate:** the suites in `AGENTS.md`, `--strict`, the read guard and foundation tests, the import account
    test, the claim check, the banned-words gate, the charter lint, the path gate; golden-set edits under class 49,
    logged with a history copy; the release record regenerated; the name scan `--all` with `set -o pipefail` (read its
    last line), then a hand grep of the diff and commit messages against the private keys. Rebuild the private page.

**Stop 2:** built, pushed, not merged; update the handoff block's fields 2, 8, 9 and 10 only. Report in plain words:
what each page now leads with, the conditions list per fix step, what was not built and why, tokens spent. End with
"Path: step 5b. Moved: … Not touched: …".

**Bounds:** no reads beyond item 1; nothing to a client or org; never touch agent-factory, supercat_server or
supercat-4.0 (`git show` only); no subagents; don't touch Notion; never merge.

## Kylor's read of the six v0.7 pages (2026-11-18, late), one numbered list

Pseudonyms here; his words and screenshots are in the private `reports/kylor_read_2026-11-18_late.md`. Each item says
whether it is wording (a pattern's words) or a fact (a read, a status or a fix step).

1. **Overall:** "much better". The look of the page "could use a TON of work", saved for later (52(e) stands).
2. **Orders sent from an iPad that never reached Admin** (fact and pattern). From support's tickets (summary in the
   private file): the rep submits, the office gets the order email, and the order never reaches Admin. The email and the
   server send are separate; a failed send is not retried on the next sync; the order stays on that iPad until the rep
   submits it again, and the new number ends in -1. Support's fix is operational: resubmit on Wi-Fi, or re-enter it if
   it is gone from the device; one was recovered into Admin by hand. Tickets he named for our six: L6 #15595, L1
   #15606, L5 #15431 (shape: email arrived, order didn't); and to ignore as different shapes: L1 #15629 (QuickBooks PO
   too long), L3 #15633 (NetSuite permission), L2 #15444 (cart cleared). Every "sent from an iPad and isn't saved" row
   (L2, L3, L6) is checked against this: the fix steps say what the rep and the admin do in that order (Order Recovery
   where a synced draft exists, else resubmit on Wi-Fi, and how to tell a -1 resubmit already happened), each from
   server code; the ticket is named on its row where it is the same order.
3. **L1, the stuck order** (wording): the fix is right ("either the order doesnt have a customer number ... or it
   doesnt correspond to a customer in quickbooks (which is likely bc they dont exisit in quickbooks)"), "maybe a tad
   confusingly worded still". The customers file is the client's daily QuickBooks import.
4. **L1, "Sales Portal orders" and "Sales Portal invoices"** (fact, then wording): he believes L1 has eCat iPad and eCat
   Online, not the Sales Portal, and the sales data is there so reps see sales history on the iPad. Settle from the
   org's settings and server code which surface reads these files; name the files by what they do for the client.
5. **L2, the order sent but not saved** (wording and fact): "makes ZERO sense": the row doesn't say why the order went
   no further than eCat; "didn't go to the client's order system" should read "didn't reach your order system", and
   "order system" is "worded weird": name L2's ERP. Check it against item 2 and the HelpScout tickets; support met the
   client this week: read Fathom for that meeting.
6. **L2, the order with no Warehouse** (fact): "equally as confusing": same checks as item 5.
7. **L2, the 8 orders and 1 quote of June 3 to August 7** (fact and wording): "confusing as hell". Settle whether they
   fall before L2's order integration went live (LOCKED 26: failures before go-live are build noise, not a row).
8. **L3, the $5,300 order** (fact): he logged support's emailed answer to HubSpot; re-read L3's HubSpot activity and
   make the row pointed (if it shows the order is in NetSuite, the row isn't Needs attention).
9. **L4** (fact): he logged internal emails to HubSpot, including the client's list of products that can be removed (a
   sheet with the client's comments, "Remove" on several items). Re-read L4's HubSpot activity; a product or link the
   client asked to remove is intended, not a Confirm.
10. **L6, customer AJ55** (fact, then wording): settle from the context record whether the customers file comes
    automated from the client's ERP or is updated by hand; the fix says where to correct it accordingly ("if so, then
    the fix is they need to update that on their end").
11. **L6, the $8,983 order** (fact): check against item 2 and ticket #15595.

**Reads these need** (Kylor's words count as his yes; one client at a time, read-only, saved with receipts under
private `raw/live_2026-11-18/import_account/`): HubSpot activity again for L3 and L4; the HelpScout threads named in item
2 for the six; Fathom for support's meeting with L2 this week. Nothing else.

## Pattern round (2026-11-18, late; LOCKED 54 with the list above)

One fresh builder on `do/import-account`. Estimate 350k to 500k tokens. Read first: this list, LOCKED 53 and 54,
`COMMUNICATION.md`, the private page, the builder's last stop (`c2d9ef4ff`, handoff fields 8 to 10).

1. **The reads above,** then the facts in items 2, 4 and 6 to 11, settled from reads, server code, the context record
   and the client build notes. Never ask Kylor what those settle.
2. **The pattern table** (LOCKED 54): one entry per situation, each with its parts (opener; why it matters; numbered
   steps saying where to click; on record) and named slots; slot formatting handles one and many, lists, money and
   dates. Status words and rhythm labels join it. Situations are shared across clients: two that read the same are
   one. Write the patterns to Kylor's calls in `COMMUNICATION.md` and this list (items 3, 5, the ERP by name, "your" for
   the client's own systems, nothing that reads "can't be seen" or "isn't something we can see" on a row's face).
3. **Every v0.7 sentence rendered from the table;** a free sentence on a v0.7 page fails the build; a situation with no
   pattern fails the build and is listed at Stop 2 with the facts it would use.
4. **`COMMUNICATION.md`'s pattern section generated from the table,** with a test that fails if they differ; remove
   "When a model writes or rewords".
5. **A facts-unchanged test:** each v0.7 line cites the same facts before and after, except lines this list changed;
   print the changed ones.
6. Every gate, as in "Next round" item 10; golden set under class 49, logged, history copy; the private page rebuilt;
   the name scan and the hand grep.

**Stop 2:** pushed, not merged; handoff fields 2, 8, 9, 10. Report: per numbered item above, what changed and its
source; the number of patterns and situations; any situation without a pattern; tokens spent. "Path: step 5b. Moved:
... Not touched: ...".


## Length pass and the fleet line (2026-11-18, night; one builder, about 450k tokens)

**Length (Kylor: the pages are "still so ungodly long"; then: the client page is client-facing only).** Built: the client
page keeps the issue, what it means and what to do; every support line, what couldn't be checked, each fix step's full
conditions with file and line, the line details and the still-open list go to a private support file beside it
(`import_account_<day>_support.html`; dated line under LOCKED 49). A fix step prints only the conditions that fail or
aren't known for its order (`COND_STATES`; `FIX_CONDITIONS` stays the source). "More on this file" only for lines the
client acts on, at most 3 (`patterns.MORE_ON_FILE`; none today). The face budget (`patterns.FACE_WORDS` = 250,
`rules/test_face_budget.py`) **fails on all six**: headline plus visible rows run 254 to 775 words; the test names the
pattern lines over it, and cutting them is Kylor's call (LOCKED 54(d), 55(b)), never wording trimmed to pass. Whole
pages fell from 10,853 words to 5,146. Golden set v0.59 (class 49). Evidence: `evals/EVIDENCE_2026-11-13_IMPORT_ACCOUNT.md`,
"The length pass".

**The fleet line** (`rules/fleet_line.py`, `evals/FLEET_LINE_2026-11-18.md`): 93 reads, one per active client; 31 all
flowing, 32 need a look, 30 with nothing in 90 days; one platform event (portal invoices refused whole September 11 to
13 at 34 clients) and one small one (products, September 10, 3 clients). About eight unlike clients proposed privately
(`reports/fleet_line_2026-11-18.md`), three FTP-only (Inferred). Their page reads wait on Kylor's yes.

**Next:** Kylor's one read (handoff field 5). Not started: the eight pages, any check on this pass.

## Plain-words pass (2026-11-19; Kylor's read: "overall so much better"; one builder, about 250k tokens, no check)

Each of his five notes is a line in the pattern list (COMMUNICATION.md "Plain words"; LOCKED 54(b), 55(b)), so it holds
for every client; nothing was fixed page by page.

1. **Plain words.** `part.conds` is "This only works if ..."; a condition the client can't act on or check is state
   `support` in `COND_STATES` (support file only, with its file and line): Order Recovery's copy holding an item and an
   active rep, the iPad still taking the order as complete, what stopped eCat saving it. Only the 90-day hold can still
   print (none does today). **"On record"** goes to the support file ("On record, per row") and the run record ("for
   support:"), and stays on the row only when the context record's line carries `client_acts: true` (none does today).
2. **L1's estimate-number condition** (`cond.qbo_estimate`) is support-only.
3. **L1's order with no customer number.** "To stop it happening again" is gone; the row says "From now on: reps will
   keep adding new customers on the iPad, so this will come up again; this page flags each new one", plus the real
   setting where it exists. Deep dive (supercat_server `origin/master` `77d65e340`, `git show` only; full write-up
   private, `reports/gc_ipad_customer_notify_2026-11-19.md`): **an existing notification does exist for QuickBooks**:
   the exporter checks for a customer number before sending and on "Customer number is required" emails every Error
   email recipient at once (`app/services/quickbooks/order_exporter.rb:15-21, 35-38, 187-191`; every new order of a
   push org is queued, `app/services/order_exporting.rb:14-21`). The email says only "Order <number> failed to export
   properly" with a link, not why (`app/views/notifications/order_export_error.text.erb`). It is set on the org
   settings' Administrative tab (`app/views/organizations/_administrative_preferences.html.erb:1-6`, tab
   `_form.html.erb:107-111`). L1 has 1 recipient (saved count); **who it is wasn't read** (on L1's still-open list).
   The Orders list marks an unsent order's number in bold red (`app/views/orders/index_v2.html.erb:111-120`,
   `app/controllers/orders_controller.rb:452-455`) but has no filter for it. MappedBillToCode
   (`app/models/importer/customer_importer.rb:29`, `app/services/customer_mapping/build_customer_mapping.rb:53-65`)
   links the iPad customer for next time; it doesn't fix an order already sent and notifies no one. Nearest ticket:
   SERV-2489 (no Admin Console list of iPad-created customers; from notes, Jira not re-read). The email clause prints
   only for QuickBooks with recipients; other ERPs email only after 3 tries, so their line stops at "flags each new one".
4. **Related items** ask one question ("was <item> taken out of your products file on purpose?"), no "Why it
   matters"; yes = take it out of the linking products' related items so future imports stay right. **Future agent
   action (2.0b, after Kylor's writes decision):** the agent does that cleanup for the client on their yes.
5. **A lost or unsaved order** (`row.unsaved`, `row.unsaved_zero`, `row.unsaved_count`): 1) confirm with the rep that
   it's a real order; 2) check whether it's already in the ERP by name (Infor, NetSuite; without a push, whether
   someone entered it from the order email); if so, nothing to do; 3) if not, recover it (Order Recovery, else resubmit
   on Wi-Fi). On the $0.00 Confirm row, the yes box is step 1.

Visible words (headline plus rows, saved reads), before → after: L1 606 → 508, L2 775 → 614, L3 254 → 178, L4 514 →
433, L5 498 → 426, L6 367 → 248. Face budget on the fixtures: L3 and L6 within 250; L1, L2, L4, L5 still over (cuts are
Kylor's call). Golden set: 2 expectations and 20 right answers changed (`evals/REGROUND_CHANGES.md`, class 49).

**Next:** Kylor's one read of the six pages beside their support files. Open: who L1's one error email recipient is.

## The orchestrator's audit of Nov 18 to 19 (2026-11-19, new orchestrator)

Checked in the repo, not from summaries. Fixed in one commit:
1. **The golden set changed without a version.** The plain-words pass changed 2 expectations and 20 right answers (logged,
   class 49) but left the set at v0.59 with no history copy and a stale release record (5 source hashes off). Recorded
   as v0.60 with `evals/history/golden_set.v0.59.json` (`evals/extract/import_account_plainwords_record.py`); release
   record regenerated; golden set 472/472 plain and `--strict`, rule output and path gate pass.
2. **Attribution under LOCKED 49 and 53(c).** The dated line under 49 credited the 250-word limit and the conditions rule
   to Kylor; his words were "isnt this meant to be client facing" and "still so ungodly long", the number is ours. Now
   says so. 53(c): his Nov 19 note named an "On record" line as confusing to clients; the exception (it stays when the
   record changes what the client does) is the builder's, now marked as such. Neither changes a rule.
3. **The fleet line's 93 reads** (designed as 279): one statement per client with the design's three parts, through
   `read_guard.bind`, one org, LIMIT and window; disclosed in `evals/FLEET_LINE_2026-11-18.md`. Holds bar condition 4.
   `rules/fleet_line.py`'s docstring still said "three reads": corrected.
4. **Names:** name scan `--all` clean (769 files); the eight new shortnames appear nowhere in the branch diff or messages.

## The eight new clients, as drafts (2026-11-19; Kylor's own eight, private `reports/eight_clients_2026-11-19.md`)

Kylor: "we HAVE to move on to other clients"; he named eight (his list is his yes on their page reads). This is not a
round on the six (LOCKED 55(d)): the six stay closed. Pseudonyms L7 to L14, in his order, added to the private key
(`fixture_orgs.md`) by the first builder; codes only in the repo.

**Serves** (the block above holds): 1.0 Identify; step 5b's widening; Skill 1 as the frame, 2 to 5 as rows. **Who reads
it:** the eight draft pages and their support file are private pages (Kylor); the run records and context records are
run record and support, as above. Nothing reaches a client.

**Budget (LOCKED 55(c)): two builders, one after the other, about 1.1M tokens in all; no check.**
- **Builder A, reads and records (about 500k).** For each of the eight, one at a time: the org id (read #0), then the
  rerun's base reads and the import account's reads (`rules/rerun_reads.py` PLAN shape, `rules/import_account_reads.py`
  subscriptions, product names, unsaved orders, follows products), each through `rules/read_guard.py`, one org,
  SELECT only, LIMIT and window, saved with receipts under private `raw/live_2026-11-19/eight/`. About 15 Postgres reads
  a client, about 120 in all; HelpScout tickets by the client's domain (BigQuery `helpscout`), HubSpot activity, and
  Fathom summaries where a call exists. Then a context record per client (`context/L7.json` to `L14.json`, the six's
  shape: data in, data out, rhythm, known lines, each sourced) and a frozen fixture per client. Off-list reads go in
  `OFF` with the record line that says why. A client whose events exceed the guard's cap is read in windows, never cut
  silently. **One client is multi-currency** (private list): no currency column; no dollar figure for it is one number
  (derive per currency or leave amounts out, say which).
- **Builder B, pages (about 600k).** `V07_PAGES` gains L7 to L14 marked `draft`: each page and its support section print
  "Draft, facts not checked" at the top. Every sentence from the pattern list; **a situation with no pattern fails the
  build and is listed for Kylor as one line per situation with the facts it would use** (LOCKED 54(b)); none is
  written free. Face budget runs and its result is reported, never trimmed to pass. Golden set: one case per new
  behaviour only (class 49, logged, history copy, version bump, release record regenerated).

**Gates, both builders:** every suite in `AGENTS.md`, `--strict`, read guard and foundation tests, the import account
test, the claim check, banned words, charter lint, path gate; name scan `--all` with `set -o pipefail` and a hand grep of
the diff and commit messages for the eight shortnames and names. Push, never merge. **Stop (each builder):** what was
read (count per client) and saved; per client, its files and their status words; situations with no pattern; face
budget per page; tokens spent. "Path: step 5b. Moved: ... Not touched: ...".

**The review question for Kylor's read** (handoff field 7): can the client's admin act on every visible line without
an admin term, within 250 words, with every support-only line in the support file?

### The orchestrator's rulings on Builder A's stop (`86150f2ce`, about 475k of 500k)

Checked in the repo: name scan `--all` clean (787 files), eight shortnames absent from the diff and message, rule output
exit 0, golden set 472/472 `--strict`, 14 context records. Rulings for Builder B (LOCKED 46(c)):
1. **A file that loads always gets a line** (49(a): every import accounted for). 53(f) keeps off the page only files
   for a product the client doesn't have *and* that don't load. L9's portal files load: they get lines, named by what
   they do for the client; the plan mismatch is a support-file line, not a client row.
2. **L12's mover:** Kylor's Nov 4 words win over a staff note (source order): the record says SuperCat's ERP pull,
   Inferred, with the staff note as the conflicting source in the support file.
3. **Weekday feeds:** a status rule, not wording. A file with `weekdays_only` never counts a weekend as a miss; build it
   with a seeded wrong case. Its rhythm label is a new pattern line, shown to Kylor on the no-pattern list.
4. **Many-times-a-day feeds** are judged per day (any good load that day = arrived); not a new status.
5. **Follows-products on a client whose products file refreshes daily** (L7, L9, L12): the "changed since last update"
   count is off; use the current catalog's products without a main picture or story as one Confirm count (53(b)).
6. **No pattern on a draft page:** the draft build prints a placeholder row "Not written yet: <situation>" (no free
   sentence) and lists it for Kylor, one line each with its facts; a non-draft page still fails the build (54(b)).
7. **Product names:** run the product-names read for the eight (one org each, through the guard; covered by Kylor's
   yes on their page reads), so rows name products (49(d)).
8. **Fixture scrub:** move Builder A's private extra scrub into `scrub()` with a test, so nothing depends on a private
   script.
9. **L7's 61 quotes and 8 orders waiting since June:** before any row, settle from the record and code whether they fall
   before L7's go-live (LOCKED 26: build noise) and whether quotes are meant to go to its ERP at all; then one row.
10. **Platform event Sept 11 to 14** (portal invoices, eight of the eight's peers): one platform line in the support
    file, never a client row, and outside the window anyway.
