# Evidence record: the per-client import account (step 5b, Stop 2)

Skill: 1, account for every load, as the frame; Skills 2 to 5 as rows.        Increment: one page per client, one line
per file both ways, from code (LOCKED 49; `plan/tasks/IMPORT_ACCOUNT.md`).        Branch / merge: `do/import-account`,
pushed, not merged.

North star stage: 1.0 Identify. The page is the lead output (LOCKED 49(a)).

## 1. What was built

- `rules/import_account.py` v0.1. It runs in two stages. `collect()` turns the private saved reads of Nov 11 into the
  account's inputs: counts, dates, the import messages stored once each, order rows. `build()` turns inputs plus the
  client context record into the page: a two-sentence headline, a line per file in and out, rows, Known lines, "Not in
  our notes" lines, folded details. Every sentence goes through `Page.say()`. That runs the claim check's eight typed
  rules with quantifiers enforced, then the plain-words gate as a support reader, and a failure raises. The page is
  never written thinner than it was built.
- Status words, fixed: Flowing, Needs a look, Missed, Expected, Not sent, Can't see, Set up, Not set up (the
  orchestrator's Stop 1 ruling 2).
- A table of the import log's messages in plain words (22 kinds). Three are quiet by rule, never raised: inventory
  items that aren't products (LOCKED 44), sales-history codes (LOCKED 47(c)), and columns eCat doesn't use. An unknown
  message is quoted word for word.
- `rules/context_record.py`: a `known` section. Each line names its file, says one plain sentence, says what it
  explains (missed nights, a message kind, an order type, unsaved orders, or a note), and must be Verified. The six
  records gained plain sender labels on every file in and out, and 14 known lines.
  `context/SOURCES.json` gained 7 sources: 4 tickets, Kylor's Nov 13 grades, the L4 text read, and the board's
  Nov 6 edition.
- `scrub()` and the frozen inputs, `evals/fixtures/import_account/L1.json` to `L6.json` (2.2 MB). Item numbers,
  customers, orders and reps are tokens; emails, exporter names and customer codes inside ERP answers are masked.
- `rules/test_import_account.py`, wired into `run_rules.py`. The golden set gains rule key IA and nine cases
  (class 49, logged in `REGROUND_CHANGES.md`).
- `evals/FLEET_LINE_DESIGN.md`: the fleet line and its read list (item 7). No read ran.

## 2. Hard gates (tests)

- Suites: rule output exit 0 (the nine IA cases are the same as their hand answers); golden set 454/454 plain and
  `--strict`; claim check 315 outputs, 0 dropped; charter lint 0; read guard pass; path gate pass; context record
  test pass; import account test: 6 pages, 61 lines, 194 sentences checked, 0 failures.
- What the import account test holds: every file the record names has a line, in and out, plus the iPad line. A
  missed night says its dates. A Known line raises no row, and the opposite holds: L3 without its known line gets the
  row. Every visible sentence passes the plain-words gate. Every status is in the fixed set, and no row sits under a
  Flowing line. Rulings 1, 3 and 4 hold. The frozen inputs hold no email. And with the private reads present,
  `collect()` plus `scrub()` reproduces the frozen copy byte for byte.
- Trips: `say()` refuses a bare number, an internal word ("feed", "loaded") and an unbacked "Every order".
- Name scan `--all`: 0 hits, run before the push.

## 3. Evidence kind

- Fixture: the six frozen inputs, scrubbed from the real Nov 11 reads; the nine golden cases run on them.
- Real output: the six private pages built from the saved Nov 11 reads (`runs/import_account_2026-11-11/`, private
  page `import_account_2026-11-11.html`). No new reads. None of it has been re-derived by a fresh verifier yet.
- Graded: none.

## 4. Judgment and experience

- Judgment: not asked yet. A fresh verifier comes first (LOCKED 45(c)); then Kylor grades readability and send only.
- Experience: Kylor and support read the page (charter, "Who reads what": the import account). Nothing goes to a client.

## 5. The six pages

| Client | Lines | Status count | Rows | Known lines (what each rests on) |
|---|---|---|---|---|
| L1 | 12 | 5 Flowing, 2 Needs a look, 2 Expected, 1 Not sent, 1 Set up, 1 Can't see | 2 | The QuickBooks jobs stopped Nov 2 and 3 (PR 2706 merged Nov 4; the board's Nov 6 edition), on four nightly files; retries still open (PRs 2724, 2725); orders emailed but not in eCat (two tickets) |
| L2 | 12 | 3 Flowing, 6 Can't see, 1 Needs a look, 1 Expected, 1 Set up | 3 | Carts clearing, logged with engineering (one ticket) |
| L3 | 7 | 3 Flowing, 1 Needs a look, 1 Expected, 1 Not set up, 1 Can't see | 1 | Hold for Confirmation orders going in as sales orders, the Quote mapping being built (Oct 30 call transcript; Kylor's Nov 13 grade): **the NetSuite test (ruling 1); the line says Known and raises no row** |
| L4 | 8 | 2 Flowing, 2 Needs a look, 2 Not sent, 1 Expected, 1 Can't see | 3 | One combined inventory file since Oct 15 (ticket, the L4 text read); the Oct 27 product plan and the Nov 4 file (ticket) |
| L5 | 11 | 4 Flowing, 4 Not sent, 1 Needs a look, 1 Set up, 1 Can't see | 1 | The partner's null products files and empty customers files (ticket, Nov 4 read); a Sep 18 order recovered (ticket) |
| L6 | 11 | 6 Flowing, 3 Needs a look, 1 Set up, 1 Can't see | 3 | Two emailed orders still on a rep's iPad (ticket) |

What stays NOT CHECKED, per client:
- Every client: how many rows a file held (not logged), and orders still on an iPad.
- L1: why November 5 (customers), October 21 (inventory) and October 29 (Sales Portal) were missed; who sends the
  inventory and customer updates outside the nightly run; products named without names.
- L2: the import messages (the text read failed on Nov 11), so why 346 product lines, 12 category lines and 593
  customer lines didn't come in; the price list and the picture sync (no import message); stock per product (no count
  read).
- L3: the order type of the 6 unsaved orders (the read is listed for Kylor's yes).
- L4: products named without names; how many products the Oct 28 update removed.
- L5: whether each order sent was saved (the read timed out on Nov 11); stock per product (no count read).
- L6: what the Sales Portal "complete" warning changes; the 3 unsaved orders by order (read listed); products named
  without names.

## 6. Exceptions and calls made in the build (for the orchestrator)

- **"Not in our notes" counts start at the watch date.** Updates before the nightly run began were setup. So L1's
  inventory line says 10 updates outside the nightly run since October 20, where the Stop 1 page said 13 counting
  from October 12.
- **Older stuck orders are a row, not a detail.** L2 has 9 and L5 has 7, written months before the period and never
  sent. Orders that never reached the ERP are among the best finds (north star). Whether they were keyed in another
  way can't be seen, and the row says so.
- **Error emails** say "Needs a look" only for a client with a nightly or daily file (ruling 3: L4). For L3, with no
  scheduled file, the line is "Not set up" with no row; L3-X1 records that as Kylor's open decision.
- **Two message kinds** are details rather than rows, for not knowing their effect: L6's Sales Portal "complete"
  warning (every update) and L5's duplicate inventory lines (gone from the latest update).
- **Customer #2796 (L1):** the Stop 1 page said one customer didn't come in. Server code refuses the second line with
  a code already taken, so the page now says the second copy was skipped and the customer is on the iPads.

## 7. State after this increment

- Built: yes. Validated on real output: no (a person hasn't read the pages; the verifier hasn't run). Accepted: no.

## 8. What's next

- A fresh verifier re-derives every number, date, name and cause on the six pages (`plan/VERIFIER_PROMPT.md`), then
  Kylor grades readability and send.
- Waiting on Kylor's yes: the product-names read (four clients), the unsaved-orders-by-order read (L2, L3, L6), and
  the fleet reads (`evals/FLEET_LINE_DESIGN.md`, 279 counts-only reads, one org each).

Path: step 5b. Moved: six import account pages from code, verified gates, the fleet line designed with its reads.
Not touched: the verifier pass, Kylor's grades, any new read, the fleet line's code, step 6 (schedule).

## Rebuild to the orchestrator's Stop 2 rulings (2026-11-13, late)

- **Three parts on every row** (ruling 1). Each row is now "What's wrong / Why it matters / How to fix it", each part
  checked on its own, built by one helper (`row()`) with a table of why and how per kind of import message. The test
  fails any row without the three. L6's invalid-email row says what it costs (reps can't see or order for that
  customer on the iPad) and the fix (correct the buyer email at the file's source; support reads the email from the
  client's file, since it isn't in the import message).
- **The ERP by name** (ruling 2): QuickBooks, NetSuite and Business Central throughout. L2's context record names no
  ERP (the client's own order API), so its line stays "the client's order system".
- **The small read batch** (ruling 3, Kylor's yes), `rules/import_account_reads.py`, each through the guard, saved
  privately in `raw/live_2026-11-11/import_account/`, 7 of 8 run:
  - product names L1, L4, L5, L6: 16, 18, 3 and 11 rows. Items show as "name" (number). Two related items the pages
    called "not a product" come back retired (deleted), and the page now says so. One (L6) was already a product on
    November 11. The related-item message came from an earlier file, and the link works now. **The Stop 2 page had it
    as a row; it is now a folded detail.**
  - unsaved orders by order L2, L3, L6: 1, 6 and 3 orders. L3's six are not Hold for Confirmation: four were sent
    during the NetSuite build (before October 30) and are a detail. The two left are $0.00 orders from November 3, and
    they stay a row. L6's three are two test orders and one real order ($8,983.00, October 16), which is the row. L6's
    read timed out once and ran on the same SQL the second time.
  - **L2's import messages: NOT CHECKED again.** The re-read (narrowed to the period and to updates with a message)
    failed with "Connection closed", as on November 11, and the Postgres server then dropped from the session. Bound in
    two halves, `bound_ledger_text_287a.sql` and `b.sql`, not run. L2's five lines stay "Can't see".
- Gates after the rebuild: rule output exit 0 (31 reads declared); golden set 454/454 plain and `--strict` (the nine IA
  answers regenerated, class 49); claim check 0 dropped; lint 0; path pass; import account test 216 sentences, 0
  failures; name scan `--all` clean.

## Rebuild

The private page and its six run records are rebuilt by one command, from the repo root, on the machine that holds the
private folder:

```
python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11
```

It reads only saved files (`~/scratch/dataops/private/raw/live_2026-11-11/rerun/` and `.../import_account/`, the saved
six-month census in `raw/every_load_2026-11-10/results/`, plus the context records) and writes
`~/scratch/dataops/private/runs/import_account_2026-11-11/` (`L1.json` to `L6.json` and
`import_account_2026-11-11.html`). No database connection. `--freeze` refreshes the scrubbed fixtures in
`evals/fixtures/import_account/`; `--from-fixtures` builds from them (no real names).

**Where each output's verified mark lives (since v0.6):** each run record (`L1.json` to `L6.json`) has a top-level
`"verified"` field. The builder writes `null`; the verifier sets `{"by": ..., "on": ..., "record": "evals/VERIFY_<date>.md"}`
for a page it checked right (LOCKED 45(c)). The private page prints "Not yet verified." or the mark under each client's
name. A rebuild resets every mark to `null`, so a mark always belongs to the build it sits on. The v0.5 page the fifth
pass verified is kept privately in `reports/import_account_v05_723856d66/`.

## The first verifier pass, fixed (2026-11-17; `evals/VERIFY_2026-11-13.md`, the orchestrator's rulings)

`rules/import_account.py` v0.2. All 19 fixes, each class applied on all six pages:

- **A, who refused the order** (fixes 4, 5, 8, 12). A table of every refusal message the six clients' orders carry, each
  found in supercat_server (`git show origin/master`, `d7ba05930`): eCat's own rules (customer number, warehouse field,
  resubmission, the QuickBooks tax code and customer id, NetSuite country, NetSuite shared email), eCat's own export step
  failing (a blank ship-to code), no answer in time (a timeout), and the ERP's own answers (everything else). The page
  says "eCat didn't send it: its own rule stopped it with ..." or "QuickBooks answered ...", and the fix follows: the
  warehouse field is filled in eCat; a timeout says check NetSuite first, Resend only if it isn't there (L3's Nov 11
  order is now a row); resubmissions are a support line, "Needs a look", with no Resend fix, and their read (the earlier
  order of each, one org) is listed for Kylor's yes, not run. Orders that failed and then went through are split into
  eCat's rules and the ERP's answers, every kind shown, each order counted once by its last answer. Older orders count
  the ones never tried (L5: 9 = 4 in the row, 5 resubmissions).
- **B, counting a schedule** (fixes 2, 10, 15). A nightly file counts only the update at its nightly hour (the record's
  usual time, or the data_in line's "daily, about 07:10 UTC" when no feed line exists); others are extras, said once.
  Every missed night is dated, and a missed night with a later update that day says so. Dates are in the client's time
  (Eastern); a nightly run is named by the morning it ends (a run from 8 pm counts for the next day), so L2's 04:04 UTC
  job stays 31 of 31 across the clock change.
- **C, unread is not fine** (fixes 6, 16, 18, 19). Warnings that couldn't be read make a line "Can't see" (L2 inventory,
  product stories). A related item the latest update didn't repeat is a folded detail (L6). Known lines say "support
  thought", never "found" (L1-N6, L6-N1); L6's unsaved order says the client may have its order email and asks them.
- **The rest:** both reads of Nov 13 named on every page header, the product-names ask dropped where it ran (fix 1);
  140 items (a code the log wraps as "( 21304 )" is the same item; fix 3); the log's unquoted messages are read, so
  L5's three empty inventory files are on the page (fix 13); all nine missing columns (fix 14); the picture sync counts
  its own updates (fix 7); 42 custom fields (fix 17); "an order" (fix 9); Hold for Confirmation "in the last six
  months", the read's window.

Calls made, for the verifier:
- L6's daily files miss October 18 **and 19** under ruling B: the Oct 19 bundle came at 16:27 UTC, not about 07:10.
  The page says the later update; the status stays Flowing, as the ruling says.
- Client time moves a few counts: L5's 2,970 products updates are 2,954 in Eastern days (the 30-day window starts at
  Eastern midnight); L5's empty files fall on November 3 and 10 Eastern (November 4 00:06 and November 11 00:05 UTC are the evening before in Eastern).
- Fix 19's "most likely" isn't on the page: the claim check bans "likely". "support thought" carries it.
- L1's inventory misses of October 21, 29 and November 11: no ticket or call explains them (the census pull's five L1
  threads, the Oct 13 and Nov 10 calls); they stay dates on the line, each with the later update said.

Gates: rule output exit 0 (the import account test 237 sentences, 0 failures; golden subset 177/177; claim check 0
dropped; charter lint 0); golden set 457/457 plain and `--strict`; path gate pass; name scan `--all` clean (run before
the push). Built and checked on saved reads; not re-verified, not graded.

## Second verifier pass: the 8 fixes, v0.3 (2026-11-17)

`evals/VERIFY_2026-11-17.md` (L6 checked; L3 right except two call lines; 8 wrong claims on L1, L2, L4, L5). Fixed under the
orchestrator's rulings, all in `rules/import_account.py` v0.3, the context records and the private context file:
- **L5:** 2 older orders not sent (one Business Central answer, one eCat export step); 7 resubmissions (2 never tried) on the
  support line, no Resend step (`is_resubmission`: eCat's rule counts the parts of the order number, kept as `order_parts` in
  the scrubbed inputs). Products files lack three named columns (`BaseItemCode` now parsed). L5's customers "Known" line
  removed: nothing but the import log explains it.
- **L2:** the Warehouse row says no Admin Console screen sets the field and the fix is support's. L2's nightly hour is
  Verified (04:04 UTC), so its 18 off-hour updates are counted once as extras (they were not before).
- **L1, L4:** ranges ("118 to 126", "896 to 936"), not "about". L4's Known line: "one inventory file comes in a night";
  its footer counts are from the census pull as counted (20 tickets, 13 subjects, 2 mailboxes).
- **L6 and every nightly file:** a missed night with exactly one update at another hour that day says "<day>'s files came in
  the <part of day> instead of overnight", is not also an extra, and a night with nothing says "Nothing came <day>".
  L6 reads: "Nothing came October 18; October 19's files came in the afternoon instead of overnight." L1's Nov 4 inventory
  and portal files read the same way (one update, 11:08 Eastern), so their extras fell from 10 to 9 and from 1 to 0.
- **Calls:** every Fathom call a page or Known line cites is saved privately in `raw/live_2026-11-11/import_account/calls/`
  (7 files, one per recording id). The L3 Known line now says agreed on the Oct 29 call and confirmed on Oct 30 (the Oct 30
  summary says engineering would deploy the fix that day, not that it is built; "being built" rests on Kylor's Nov 13 grade). The
  L4 call supports only that a client colleague maintains the product and inventory files, so the footer says that.
- Gates after the rebuild: see the commit's report (rule output exit 0; golden set plain and `--strict`; path gate; name scan
  `--all`; name grep of the diff).


## Third verifier pass: the 4 fixes and the full ticket window, v0.4 (2026-11-17)

`evals/VERIFY_2026-11-17b.md` (L1, L4, L6 right; one wrong claim each on L2, L3, L5; one context note too strong), fixed under
the orchestrator's rulings on the third pass. `rules/import_account.py` v0.4, the context records, `rules/context_record.py`.
- **L3 (ruling 1):** the Known line and L3-N1 are three dated statements: the Oct 29 call (a Hold for Confirmation order had
  gone in as a sales order; Quotes agreed), the Oct 30 call (the fix was to go in that day), Nov 13 (not configured yet,
  being built).
- **L2 (ruling 2):** the client's order system names its reason past where the answer used to be cut; the row now quotes it
  with its count: PO number already exists 5, no ship-to record 2, invalid promo code 1, credit hold 1. The fix says what
  changes before a Resend: a new PO number in the order's Customer PO (Admin Console → Orders → Edit; the field exporter X1
  sends as the PO, line 80), support corrects the promo code (an order custom field, read-only in the Admin Console), the
  client releases the credit hold. Two Known lines cite the Jul 31 and Aug 3 tickets (L2-N2, L2-N3).
- **L5 (ruling 3):** Business Central's "can't save your changes right now" order: check Business Central first, Resend only
  if it isn't there. The generic "correct what its answer names" no longer appears on L5.
- **L2 context (ruling 4):** "every day of the period" in L2-D1 to D4 and L2-M1.

**The wider ticket read (ruling 5):** every client's threads in the census pull (`reports/ticket_census/raw/all_window.json`,
May 15 to Nov 11), read back to its start; each footer now states the window. The pull keeps 900 characters of the first
customer message and of the longest staff reply per thread, so a reply longer than that is read in part.
- L2, 7 threads (Jul 31 to Nov 6). Changed: two Known lines on the orders line (above). Not changed: the Aug 6 thread (the
  July 28 app update's duplicates) explains no line on the page.
- L3, 9 threads (Aug 10 to Oct 13). Nothing changed: all onboarding (the first product and inventory files, catalog
  changes, admin access, the market inventory one-off). The Aug 10 thread agrees with L3-D4 (one setup inventory file).
- L5, 26 threads (May 21 to Oct 12). Changed: three Known lines on the orders line. L5-N4 (Aug 4, 6 and 13 notices: the July
  28 app update resent old orders; the copies weren't sent to Business Central and support removed them) explains the
  resubmissions written inside Jul 28 to Aug 13 (ruling 6, a new known kind `resubmissions` with a dated window): 5 orders,
  Aug 4 to 7, are now a detail under that Known line. The 2 outside it (May 20, Jun 25) stay on the support line, and the
  listed read shrinks to those 2. L5-N5 (Aug 19: the locked-record answer; the order may already be partly in Business
  Central) backs the new fix; L5-N6 (Aug 27: "Sales Header already exists" follows a partial order) explains one of the 2
  orders that failed and then went through. Not changed: the TIFF picture threads (Excel export and display, not a missing
  main picture), the UPC and pack-quantity threads (outside the period's lines), login and setup threads.
- L6, 21 threads (May 29 to Nov 10). Nothing changed: the Aug 5 and 13 duplicate-order threads and the Aug 13 safeguard
  thread are about orders in August; no line on the page is about them. The footer lists them.

Gates after the rebuild: see the commit's report.


## Fourth verifier pass: the 2 fixes and three calls, v0.5 (2026-11-17)

`evals/VERIFY_2026-11-17c.md` (L1, L2, L3, L4, L6 right; two wrong claims on L5), fixed under the orchestrator's rulings on
the fourth pass. `rules/import_account.py` v0.5, `rules/context_record.py`, the L5 and L6 records, `context/SOURCES.json`.
- **L5, the order with no ship-to code (ruling 1):** the fix is the client's: fill in the Ship to code (Admin Console →
  Orders → Edit), look in Business Central for a partial order first (eCat creates the order there before the step that
  failed), Resend only if it isn't there. L5-N3 says support tracked it down in October and it needs a ship-to code before
  it can go; never recovered or done. The ruling's word is "found"; the import account test refuses "support found" in a
  Known line (ruling C, first pass), so the line says "tracked it down" and the test is unchanged.
- **L5, the five August copies (rulings 2 and 3):** "eCat's own rule stopped 3; 2 haven't been tried, and the same rule
  would stop them"; the detail says they still sit in eCat as waiting to send and clearing them is for support, under the
  Known line that says what support told the client (they won't be sent; support removed them). A detail, never a row.
- **L2, the "PO number already exists" order shaped like a copy (ruling 4):** check the client's order system for the
  earlier order first; the other 4 keep the new-PO fix.
- **L6, the Aug 13 ticket (ruling 5):** a new known kind `lead` (`context_record.py`: a lead explains nothing else; it goes
  in the details, never as Known, never removes a row). L6-L1 sits under the unsaved order: "A lead, not shown by any saved
  read: ...". Worded around two banned phrases ("safeguard" holds "safe"; "duplicate order"): "a server block meant for
  repeated orders was stopping new orders from reps on older app versions".
- Page text against v0.4: only those lines and the page footer changed.

Gates after the rebuild: see the commit's report.


## v0.6: each file against its own rhythm, what needs the reader first (2026-11-17; LOCKED 52)

Kylor read the six verified v0.5 pages and they were not sendable (`plan/LOCKED.md` item 52; `plan/tasks/IMPORT_ACCOUNT.md`,
"Kylor on the six pages (2026-11-17), and v0.6"). Built to that section. `rules/import_account.py` v0.6,
`rules/import_account_reads.py`, `rules/read_guard.py`, `rules/context_record.py`, the six context records, `context/SOURCES.json`.
Built and checked on saved reads and the 7 reads below; **not re-verified, not graded.**

### What changed

- **Rhythm (52(a)).** Every incoming file's record line carries a `rhythm`: automated (with how often), by hand, set at
  setup (with its month) or follows products, and what that rests on. An automated file needs a row only when its latest
  expected update is missing or wasn't used, or more than one of its last seven was missed; the older misses, each still
  dated at the nightly hour, are the file's details. A by-hand file says its last update and is never missed. A
  set-at-setup file says its month. A follows-products file says its last update and needs a row only when products added
  or changed since then lack what it brings.
- **Status words (52(b)).** Up to date, Needs attention, Confirm, Set at setup, Not set up. The old seven fail as
  statuses (`_line()` asserts; the test tries each). Unread import messages no longer change a status: the file is
  judged by what came in and the unread part is said under "What we couldn't check".
- **Layout (52(c)).** The lines with a row lead, each saying coming in or going out; everything else is one list, in a
  fixed order by kind (`ORDER_IN`); then "For SuperCat support" and "What we couldn't check"; the window is said once, in
  the footer. "This period", "since at least" and "as far back as we read" are nowhere on a page (tested).
- **Rows (52(d)).** One plain sentence with the customer, the amount and the date; the order number, the rep and the
  import message sit in the row's details. A row passes the client card's word list as well as support's (no second
  person, no "because", no import-log words), so it reads the same to a client's admin and to support. Where a setting
  would stop it happening again the row has a fourth part, "To stop it happening again". A Confirm row has four parts:
  what we see, the question, what happens on yes, what happens on no. Known lines no longer lead: they sit in a file's
  details or in the support section.
- **What moved to the support section:** updates outside the nightly run ("Not in our notes"), the quiet-lines calls, the
  retry change still open (L1), orders from before go-live (L1), the reports folder (L1), resubmitted orders and the
  read listed for them (L5), orders that failed and then went through, build-time and test orders, Hold for Confirmation
  with its Known line (L3), no one getting error emails where a file is automated (L4; Stop 1 ruling 3 keeps it off the
  client's rows), and what tickets say about orders. "Orders that never left an iPad" is no longer a line.

### Each file's rhythm per client, and what it rests on

The words after each file are the record line's `rests_on`; counts are from the saved six-month census (May 10 to
November 10) and the saved import history (August to November 11).

| Client | Automated | By hand | Follows products | Set at setup |
|---|---|---|---|---|
| L1 | Customers, Inventory, Sales Portal orders and invoices: nightly, SuperCat's jobs from QuickBooks (deploy schedule; the nightly hour is the feed line's) | Products (the client by FTP when they choose: 35 updates on 18 days in six months) | Pictures (43 updates on 16 days); Product stories (one update in six months, July 9) | none |
| L2 | Products, Categories, Product stories, Inventory: nightly, one SuperCat job (deploy schedule; 230 updates on 183 days) | Customers (18 updates on 14 days); Picture sync (SuperCat runs it now and then; last September 29) | Pictures (the FTP folder); Price list (a setting merged into each day's products file; last upload November 2, the saved settings read) | none |
| L3 | none | Products (21 updates on 13 days since August 12); Customers (6 on 4 days) | Pictures | Inventory (one setup file, August 12; Kylor, November 10) |
| L4 | Inventory: nightly (99 days of six months; 31 of 31 nights to November 11) | Products (SuperCat builds it: 26 updates on 12 days); Customers (3 updates, last August 28) | Product stories (8 updates on 5 days, last September 24); Pictures | none |
| L5 | Products, Inventory, Customers: through the day (7,467, 4,004 and 2,233 updates in six months), judged by day | none | Pictures (77 updates on 21 days, last October 15) | Options, Option groups, Matrix options (May 26 to June 4): June; Option pictures (May 29): May |
| L6 | Customers, Inventory, Sales history, Sales Portal orders and invoices: nightly, the client's daily bundle (184 of 184 days) | Products (225 updates on 88 days) | Product stories (18 updates on 8 days, last November 2); Pictures (49 on 25 days, last November 4 Eastern) | none |

Weekly, monthly and twice-daily files are built and tested (`_slots()`, the weekly case in the test) but none of the six
has one. "Through the day" (L5) is not one of 52(a)'s four named speeds; it is judged by day (see calls below).

### The 7 reads (Kylor's yes, 2026-11-17)

Each bound by `rules/read_guard.py` (`import_account_reads.py --batch v06`), one org, SELECT only, a LIMIT and a date
window, run once through the Postgres MCP, saved with its receipt and the SQL that ran in the private folder
`raw/live_2026-11-11/import_account/` (`order_fields_<org>.json`, `follows_products_<org>.json`; a private note there
says how each was saved). All 7 returned. None failed, none was retried, none is NOT CHECKED.

| # | Read | Org | Rows | What it showed |
|---|---|---|---|---|
| 1 | order fields and the user groups each is assigned to | L2 | 39 | 2 order fields: Warehouse (key `warehouse`, Required: yes) and a promo code field (not required). 14 user groups. Warehouse is assigned to 12 of the 14; the 2 without it hold 3 users, each of whom logged in on an iPad since October 12 |
| 2 | products added or changed since each file's last update that lack a story, picture, stock row or price | L1 | 1 | none lacks a story (since July 9) or a main picture (since November 11) |
| 3 | the same | L2 | 1 | none lacks a main picture (since November 11) or a price (since November 2); 4 lack a story since October 12 (stories are automated for L2, so not on the page) |
| 4 | the same | L3 | 40 | none lacks a main picture; 58 lack a stock row since the August 12 setup file; all 154 lack a story (L3 has no stories file, so not on the page) |
| 5 | the same | L4 | 12 | 7 lack a main picture since November 5; 156 lack a story since September 24; 43 lack a stock row (the nightly file's own count; not a follows-products file) |
| 6 | the same | L5 | 1 | none lacks a main picture (since October 15) |
| 7 | the same | L6 | 1 | none lacks a story (since November 2) or a main picture (since November 5 UTC) |

- **The guard gained two tables**, declared the way the others are: `order_custom_fields` (by its org column) and
  `order_custom_fields_user_types` (no org column; reached only through the org's own fields, `PATHS`). Five refusals
  added to `test_read_guard.py` (no org filter, another org, the join table without the path, through another org's
  fields, the path under OR). No SQL the guard refused was run.
- **"Added since" is not a column.** `products` has no created date (`db/structure.sql`, supercat_server `d7ba05930`).
  The read uses `last_modified_at`, which the products import sets on a new or changed product
  (`product_importer_lib/callbacks.rb:58`; `product_importer_orig.rb:928`) and the stories import when a story changes
  (`models/importer.rb:366-368`), with an id test: a product whose id is lower than one last changed before the file's
  day existed before that day, so it is not new. What comes back is "may be new since": the page says "added or
  changed", and a count of zero is "no product added since then lacks it".
- **The read's days** are the UTC day of each file's last update (from the saved history), and the period's first day
  for a kind the client has no follows-products file for. Its upper bound is the saved reads' last day (November 11), so
  a product changed after that isn't in it.
- **Read 4 ran on the read's first shape** (the counts on every row, 40 rows, all four kinds listed). The other five ran
  on a narrower shape of the same read (the counts once, up to 12 products of the kinds the client's files bring),
  changed before any of them ran, to keep the reply small. `FOLLOWS_PRODUCTS_SQL` is the narrower shape; L3's saved
  file holds the SQL it ran.

### What read 1 settled for L2's Warehouse row

Required: yes. Assigned to every rep user group: no, 12 of 14. So the second fix is concrete: assign Warehouse to the
other two groups (Admin Console, Order Custom Fields, Warehouse; the field's edit form lists the user groups,
`order_custom_fields/_form_assign_user_types.html.erb:14`), since the iPad gets the field only for the groups it is
assigned to (`organizations/build_organization_hash.rb:338-348`). Not settled: which group the rep who sent the stuck
order is in (not in the read), so the row does not say why that order came without a Warehouse; that is in "What we
couldn't check".

### The six pages

| Client | Lines | Needs attention / Confirm rows | Up to date | Set at setup | Not set up |
|---|---|---|---|---|---|
| L1 | 9 | Orders to QuickBooks: one order with no customer number (attention, with the setting line: none today). Products: a retired related item, still sold? (confirm) | 7 | 0 | 0 |
| L2 | 11 | Orders: one unsaved order; one order with no Warehouse (this fix and the setting); 9 older orders, their total, each reason (attention) | 9 | 0 | 1 (Portal history) |
| L3 | 6 | Orders to NetSuite: one order with no answer back (attention); 2 orders with no amount, meant as real orders? (confirm) | 3 | 1 (Inventory, August) | 1 (Error emails) |
| L4 | 7 | Pictures: 7 products without a main picture (attention). Products: the related item SuperCat's notes hold as new and priced only in Canada, sold in the US? (confirm). Product stories: 156 products without a story, should they have one? (confirm) | 2 | 0 | 2 (Orders, Error emails) |
| L5 | 10 | Orders to Business Central: two older orders, a row each (attention) | 5 | 4 (three option files June, option pictures May) | 0 |
| L6 | 10 | Customers: one customer left out, an email that isn't valid (attention). Orders: one unsaved order (attention) | 8 | 0 | 0 |

L4's related item: the Known line `L4-N3` rests on a new source, `NOTES-L4-PRICE` (SuperCat's build notes for the
client, private: the pricing review of July 16 and the client follow-up of July 27 record a new item priced in Canada
and not yet on the US list, and ask for a US price list; the products file built October 28 leaves it out). The line
says only that; it does not say why the October 28 file left it out, which no note states.

### What stays in "What we couldn't check", per client

- Every client: orders still on an iPad; how many rows a file held; that eCat keeps the day a product last changed and
  not the day it was added, that a product taken out and brought back counts as old, and that products changed after
  November 11 weren't in the read.
- L1: why the nightly runs of November 5 (customers), October 21, 29 and November 11 (inventory) and October 29 (Sales
  Portal) were missed.
- L2: the import messages (the read failed twice), so why 346 product lines, 12 category lines and 593 customer lines
  didn't come in and what 346,145, 8 and 522 warnings say; which user group the stuck order's rep is in; whether a rep
  can enter the Warehouse again on the iPad for an order already sent.
- L3: whether the 58 products with no stock row were added after the August setup file or were there before and
  changed since (the October 12 products update changed every product, so the id test proves none old).
- L4: nothing beyond the three common lines.
- L5: whether each order sent from an iPad was saved in eCat (the saved read failed on November 11).
- L6: why the nightly bundle of October 18 and 19 was missed; what the Sales Portal "complete" warning changes.

### Calls made in the build (for the orchestrator and the verifier)

- **Voice.** A row is written with no person at all ("set the customer up in QuickBooks ..."), held to both word lists,
  so it would read the same on a client card; the support section stays in the third person. Not second person: the
  page's readers today are Kylor and support, and the note gate refuses "your".
- **A related item that isn't in eCat is a Confirm** on L1 too, not only L4: "is it still sold?" is a yes or no.
- **Orders with no amount that aren't saved are a Confirm** (L3's two $0.00 orders): the charter says never flag what
  may not be a problem, and whether a $0.00 order was meant as one is the client's to say.
- **Stories without a row for 156 products is a Confirm** (L4), pictures an attention row: the read can't tell added
  from changed, and no saved read says whether this client's older products all have stories.
- **Up to three older orders get a row each** (L5); more are one row with the total and every order in its details (L2).
- **No one getting error emails is "Not set up"**, with the risk as a support note where a file is automated (L4):
  Stop 1 ruling 3 stands (never a client row), and 52(d) sends internal facts to support.
- **A by-hand file with nothing new in the window is "Up to date"** with its last update (L4 customers, August 28): 52(a)
  says it is never missed, and the five words have no other place for it.
- **"Through the day" (L5)** is judged by day over the last seven days, and by whether its latest file was used.
- **An order's date is the day eCat got it.** L5's order that support tracked down in October shows October 6; its
  order number, in the row's details, carries September 18.
- **`OLDER_EACH`, `LAST_EXPECTED`** are constants in the module (3 and 7).

### Gates

- Rule output (`run_rules.py`): exit 0; read guard pass (33 reads declared, 62 refusals); the import account test 6
  pages, 53 lines, 322 sentences checked, 0 failures; golden subset 185/185; claim check 326 outputs, 0 dropped;
  charter lint 0.
- Golden set v0.50: 472/472 plain and `--strict` (458 at v0.49; 14 new: seven pass cases and their wrong answers).
  Class 49, logged before and after in `REGROUND_CHANGES.md`; history copy `evals/history/golden_set.v0.49.json`;
  written by `evals/extract/import_account_v06_build.py`; release record regenerated by `releases/build_record.py`.
- Path gate pass. Name scan `--all` run with `set -o pipefail` before each commit, and the staged diff and message
  grepped by hand for every client, customer, rep, staff and exporter name in the private page and the reads used.

### Evidence kind and state

Fixture: the six frozen inputs (now with the census, the order fields and the follows-products read, scrubbed: user
group names and product names are tokens) and the IA golden cases on them (20 right answers, 7 wrong ones). Real output: the six private pages,
rebuilt at the path above. Built: yes. Validated on real output: no (no verifier has re-derived v0.6; no person has
read it). Accepted: no.

Path: step 5b (import account). Moved: six import account pages rebuilt to LOCKED 52 (each file against its own rhythm,
the five status words, rows first and in the client's words, the support and couldn't-check sections), the 7 reads run
and saved, the guard's two new tables, golden set v0.50, the private page rebuilt. Not touched: the verifier pass on
v0.6, Kylor's grades, the fleet line, any new check, the finer coming-in/going-out layout (parked, 52(e)), main, any
company repo, any client org.


## v0.6, the orchestrator's four rulings on `921cc6900` (2026-11-17)

Gates re-run by the orchestrator and passing; the build's calls stand; four fixes before the verifier. No new read.

1. **A row for several older orders is one plain sentence** (L2's nine): how many, when, how much; the fix is "decide
   which are still wanted; why each order didn't go and what to do for it is in the details". Each order's line in the
   details has its own answer from the order system and its own fix (`_order_reason()`, shared with the one-order
   row). The per-reason counts (5, 2, 1, 1) left the row; every order still shows its answer. The ruling's own words, "each
   order's reason", trip the claim check's banned word "reason" (a cause the data doesn't show), so the fix reads "why
   each order didn't go".
2. **Error emails that go to no one.** Still "Not set up", still support's, never a row. (a) The list below the rows is
   headed by its counts per status word ("Everything else: 3 up to date, 1 set at setup, 1 not set up"); "need nothing"
   is nowhere on a page (tested). (b) The headline counts only Up to date and Set at setup lines and names what isn't set
   up. (c) The line says what it costs: L4 "no one is told if a nightly file fails" (an automated file, the record's
   rhythm line), L3 "no one is told when an order doesn't reach NetSuite" (orders go to NetSuite, the record's orders
   line; error emails carry order errors, the record's error-emails line). Both keep a support note.
3. **L5's $3,204.00 order is "from September 18".** The saved read has no order-date field (its columns: order number,
   type, total, created, failures, answers, customer, rep), so the date is the ticket fact behind the Known line
   `L5-N3` (HelpScout 15431, October 5: the rep's September 18 order, $3,204.00), now on that line as
   `order_written: {total, date}`; the row is matched by its amount and by eCat's date being later. "It reached eCat on
   October 6." is in the row's details. The order number's own date part agrees but is not what the row rests on. The
   match between the ticket's order and this one is by amount (the ticket gives no order number), as the fifth verifier
   noted.
4. **L4's related item:** the sentence on SuperCat's build notes and the October 28 file is in the row's details.

Golden set v0.51 (class 49; history copy `evals/history/golden_set.v0.50.json`; `evals/extract/import_account_v06b_build.py`):
20 IA answers regenerated, 7 cases' assertion values changed, each logged; no case added or removed; 472/472.
The private page is rebuilt at its path. Built and checked on saved reads; not re-verified, not graded.

Path: step 5b (import account). Moved: the four rulings on v0.6, golden set v0.51, the private page rebuilt. Not
touched: the verifier pass, Kylor's grades, any read, the fleet line, main, any company repo, any client org.


## v0.6, round 2: the sixth verifier (2026-11-17; `evals/VERIFY_2026-11-17e.md`, 0 of 6 marked)

8 wrong claims, 1 can't-check and 6 notes, fixed under the orchestrator's rulings. No new read. The verifier's branch is
merged in. Each wrong claim is now a test (`test_import_account.py`, the `unwant` list) and a golden value the answer
must not contain.

| # | Page | What it says now | What it rests on |
|---|---|---|---|
| 1 | L1, the order with no customer number, the fix | set the customer up in QuickBooks; wait for the next nightly customers update, which brings that customer into eCat with its QuickBooks id (until then Resend fails); then the Bill to code and Resend | `quickbooks/order_exporter.rb:69`; `quickbooks/customer_lookup.rb:13-17, 31-36` (Resend looks the Bill to code up in eCat's customers and needs the QuickBooks id there); `quickbooks/customer_importer/transform.rb:115` (the customers file from QuickBooks carries that id); L1's customers file is nightly |
| 2 | L1 inventory | "118 to 125 of them": different items, not lines | counted in `collect()` on the real item numbers (`outside_items` on each update), since the scrubbed tokens can collide; L4's 896 to 936 is unchanged by the same count |
| 3 | L2, the nine older orders, why it matters | eCat sent each one and the order system didn't accept it, so it isn't there unless someone entered it another way | every one of the nine has a failed try and the order system's answer (`a1_waiting`); the sentence is only written when that holds for all |
| 4 | L2 Warehouse | Admin Console → Orders → Custom Fields → Warehouse | the sidebar component, `sidebar_component.rb:57`. The other paths on the six pages (Orders; Orders → Edit; Orders → Order Recovery) are the ones the verifier checked against the same menu (lines 54 to 56 and the edit screen) |
| 5 | L3 support | the four unsaved orders "were sent before NetSuite went live on October 30" | their dates (October 14, 15) and the record's go-live; "during the build" is gone |
| 6 | L5, both rows, why it matters | June: eCat sent it and Business Central answered with that error; part of it may be there. September 18: eCat started creating it in Business Central and the step failed on the blank ship-to code, so part of it may be there, but the order isn't complete | one try each (`a1_waiting`); exporter X5 creates the order (line 49) before the step that failed (58); L5-N5 |
| 7 | L5, both rows, the fix | check Business Central first; if part of the order is there, remove the partial order there, then Resend; otherwise Business Central answers that the order already exists | the August 27 ticket behind L5-N6 |
| 8 | L6 sales history | the latest update's own message, dated: on November 11 it said "-32545 more rows ..." | the last update's text in `ledger_text` (each update has its own number) |
| 9 | L4 related item (can't check) | the clause about the follow-up left the row and its details; the support section says a follow-up asking for a US price list is drafted in the build notes (July 27) and whether it was sent isn't in what we read | the build notes hold it as text to send |

Rulings on the notes:
- **11, 12.** When the earliest "last changed" among a client's products (the November 11 picture read) is later than
  a file's last update, every product changed since and the read's id test proves none old, so the row says the plain
  fact: L4 "7 of the 1,033 products are without a main picture" (names and count both from the November 11 picture
  read; the November 17 read is not cited there), L4 "156 of the 1,033 products are without a story" (the November 17
  read's count and its product count), L3 "58 of the 154 products have no stock number". One line under "What we
  couldn't check" says whether they are new since the last update can't be told. Where the id test can prove products
  old, "added or changed since" stays (the test's changed-fixture cases). The ruling's words "have no story / main
  picture" trip the claim check's quantifier rule on "no" (it wants a zero count), so the rows say "are without".
- **13.** The line under "What we couldn't check" now says the read ran on November 17, so a gap filled between November
  11 and 17 reads as fine.
- **14.** A Known line on missed nights is built from that file's own missed nights and the night it came back (the
  record lines L1-N1 to N4 gained `cause`): customers November 2, 3 and 4, back November 6; inventory and the two Sales
  Portal files November 3 and 4, back November 5.
- **10, 15.** No change.

Also fixed: a block of `import_account.py` that had been duplicated by an earlier edit (same text twice; no behaviour
changed). Golden set v0.52 (class 49; history copy `evals/history/golden_set.v0.51.json`;
`evals/extract/import_account_v06c_build.py`): 20 IA answers regenerated, 9 cases' assertion values changed, each
logged; no case added or removed. The private page is rebuilt at its path. Not re-verified, not graded.

Path: step 5b (import account). Moved: round 2 on v0.6 (the sixth verifier's 8 wrong claims and 1 can't-check fixed, 5
rulings on its notes applied), golden set v0.52, the private page rebuilt. Not touched: the next verifier pass, Kylor's
grades, any read, the fleet line, main, any company repo, any client org.


## v0.6, round 3 (the last): the seventh verifier (2026-11-18; `evals/VERIFY_2026-11-17f.md`, 3 of 6 marked)

L2, L3 and L4 were marked; 1 wrong claim (L1), one kind of sentence it couldn't check on four lines, 7 notes. Built to
the orchestrator's twelve rulings (`plan/tasks/IMPORT_ACCOUNT.md`, its last section). **No live read:** saved reads and
`git show` of server code only.

| Ruling | Page | What it says now | What it rests on |
|---|---|---|---|
| 1 | L1, the stuck order's fix | check two things on the customer in QuickBooks, its Customer # field and a default sales tax code, before waiting for the nightly customers update; then that Customer # goes in Bill to code | `quickbooks/customer_importer/transform.rb:54-59` (a customer with no Customer # is skipped) and `:115`; `quickbooks/estimate_tax.rb:19-25`; `customer_lookup.rb:13-17, 31-36` |
| 2, 3 | L1 Pictures, L5 Pictures | Needs attention, a row with the plain count: 4 of the 5,778 and 17 of the 2,145 products are without a main picture | the November 11 picture read (names and count); `_follow()` tests "every product changed since" before the zero |
| 2, 4 | L1 and L6 Product stories | the line keeps the file's rhythm and last update; one line under "What we couldn't check" says whether products are without a story couldn't be checked, and why | no second saved read counts stories |
| 5 | L6 and L3 Pictures | unchanged ("No product added since then lacks a main picture"), now cited to the November 11 picture read alone | 996 of 996 and 154 of 154 show one |
| 2 | L2 Pictures and Price list | unchanged | the November 17 read returned rows for L2, so it looked at L2's products |
| 6 | L1 Inventory | still Up to date; a support note says the November 11 nightly run didn't come at its hour and 2 updates came later that morning | `ledger_counts` |
| 7 | L1 | "This can happen when a rep adds a new customer on the iPad." | not shown for this order, so not stated of it |
| 8 | L3, L4 | the last "What we couldn't check" line names only the files it is true of: L3 a stock number; L4 a story or a main picture | which lines carry a plain count |
| 9 | L4 headline | "whether a related item that isn't in eCat is sold in the US" | the row's own question (the record line's `short`) |
| 10 | L2 | "8 orders and 1 quote written June 3 to August 7"; the quote's line in the details says quote | the saved read's order type |
| 11 | L5 | the Ship to code is filled in "with a code Business Central has for that customer" | three other orders answered that a ship-to code couldn't be found (`a1_failed`) |
| 12 | L1 | the retry line in the support section says "as of November 10, the day these notes were read"; the private page's context footer dates its PR states the same way | the context record's date |

The rule for the zero sentence, applied to every line on all six pages that used it: it stays where every product
shows a main picture in the November 11 picture read (L3, L6 Pictures), or where the November 17 read returned rows for
that client and the client's products are not all re-dated after the file's last update (L2 Pictures, L2 Price list).
Everywhere else it is gone (L1 Pictures and stories, L5 Pictures, L6 stories). The line about that read's limits
("eCat keeps the day a product last changed ...") is now only on the pages that rest something on it (L2, L3, L4).

Two wordings differ from the ruling's own words, and why:
- Ruling 4's reason was "the check looks only at products not updated since November 11, and every product has been".
  No saved read shows a products update between November 12 and 17 (the verifier's own point), so the page says what
  holds: the read looks only at products last changed by November 11, a products update re-dates the whole set, and no
  saved read shows how many products that read looked at.
- "Whether every product has a story": the claim check's quantifier rule refuses "every" without a count, so the line
  reads "Whether there are products without a story couldn't be checked."

L2, L3 and L4 differ from the build the seventh pass marked only in what rulings 8, 9 and 10 name (diffed line by
line against that build's text): L2 the count and the quote's line; L3 and L4 the last couldn't-check line; L4 the
headline. A rebuild resets every `verified` mark to `null`, as it always does.

Each of rulings 1, 3, 4, 7, 9, 10 and 11 is a test (`test_import_account.py`, the `unwant` list) and a golden value the
answer must not contain. Golden set v0.53 (class 49; history copy `evals/history/golden_set.v0.52.json`;
`evals/extract/import_account_v06d_build.py`): 20 IA answers regenerated, 5 cases' assertion values changed, each
logged; no case added or removed.

Rebuild (from the repo root, on the machine that holds the private folder; no database connection):

```
python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11
```

It writes `~/scratch/dataops/private/runs/import_account_2026-11-11/` (`L1.json` to `L6.json`, each with its
`verified` field, and `import_account_2026-11-11.html`). Not re-verified, not graded.

Path: step 5b (import account). Moved: round 3 on v0.6 (the twelve rulings on the seventh verifier pass), golden set
v0.53, the private page rebuilt. Not touched: the next verifier pass, Kylor's grades, any read, the fleet line, main,
any company repo, any client org.


## v0.7 sample (L1) (2026-11-18; Kylor's read of the pages; LOCKED 53)

One page only, L1, for Kylor to read before the other five are touched (`plan/tasks/IMPORT_ACCOUNT.md`, "v0.7: Kylor's
read of 2026-11-18"). `rules/import_account.py` builds the clients in `V07_PAGES` (L1) to v0.7; **the other five pages'
text is the same as the build before** (compared whole, page text against the committed golden answers). How it is
fenced: every v0.7 branch sits behind `pg.v07` (the client is in `V07_PAGES`); the shared functions keep their v0.6
path; the three reads below exist only for L1.

### What changed on L1

- **A row opens with the issue itself** (no "What's wrong:" label), then "Why it matters:", then "What to do:" as
  numbered steps that say where to click, then "On record:". A count that names no issue (orders sent and saved; the
  file's last update) is the line's detail, not its opener.
- **The stuck order** says which it is in its first sentence: eCat didn't send the order since the order itself has no
  customer number; eCat stopped before it looked the customer up, so nothing says the customer is missing from
  QuickBooks or from the customers file (`a1_waiting`: the order's customer number is empty, one failure, "Customer
  number is required"; `quickbooks/order_exporter.rb:36` is checked before the lookup at `:69`).
- **The related item** is three short sentences: a product still links to a retired related item; the product; the
  item it links to (and, on the private page, that the two have the same name and different item numbers); then the
  two choices.
- **Pictures** (4 of 5,778 without a main picture) is a Confirm, with "these products won't be flagged again".
- **Inventory items eCat doesn't have:** one neutral detail ("This file covers more products than are in eCat; stock
  comes in for the ones that are in eCat."); the counts of such items and the support note about them are gone from L1.
- **Rhythm words:** "Manual import; last updated <day>" and "Last updated <day>". L1 has no file that was set at
  setup, so "Live" is not on this page; it is not built yet for the pages that have one.
- **Confirm rows draw their reply choices:** a box "Yes, this is right as it is ...", a box "No, fix it:" with its
  steps, and a notes box. On the page they are disabled controls in no form; no script, no action, nothing sent.

### Every condition a Resend to QuickBooks needs for this order (supercat_server `d7ba05930`, read in one pass)

| # | Condition | Where in code | In the row's steps |
|---|---|---|---|
| 1 | The order has a customer number (its Bill to code) | `quickbooks/order_exporter.rb:36` | step 4 |
| 2 | eCat has a customer whose code is that number, carrying its QuickBooks id | `quickbooks/customer_lookup.rb:13-17, 31-36`; called at `order_exporter.rb:69` | steps 3 and 4 |
| 3 | That customer comes into eCat only through the nightly customers job from QuickBooks, which fetches active customers and leaves out sub-customers ("Job") | `quickbooks/customer_importer/download.rb:11-12` | step 1 |
| 4 | The job leaves out a QuickBooks customer whose "Customer #" field is blank | `quickbooks/customer_importer/transform.rb:54-59` (the field's name is the client profile's) | step 2 |
| 5 | The Customer # becomes the customer's code in eCat: 20 characters at most, and not the same as another customer's (the second line with a number already taken is not brought in) | `transform.rb:54, 68`; `app/models/customer.rb:20` (length), `:66` (one per number) | step 2 |
| 6 | The customer needs a name and billing address line 1 and city; the job copies QuickBooks' billing cells as they are and fills nothing in | `app/models/customer.rb:55-57`; `transform.rb:67-80` | step 2 |
| 7 | It needs a billing state or province and a postal code (unless the country is outside the US and the client checks countries) | `app/models/customer.rb:58-59, 460-468` | step 2 |
| 8 | Its email, if it has one, must be a valid address | `app/models/customer.rb:51-52` | step 2 |
| 9 | The file carries the QuickBooks id as its last column, which is what condition 2 reads | `transform.rb:82, 115` | (the job's own; nothing for the client) |
| 10 | The price level every customer in the file gets must be one of the client's price levels | `app/models/customer.rb:60, 73-80`; `transform.rb:78`; the client's setting (saved settings read, November 10) | (set once for the client; every nightly file in the window came in with it) |
| 11 | When the order is sent, QuickBooks must still have the customer by that id | `quickbooks/customer_lookup.rb:19-20` | step 1 |
| 12 | The QuickBooks customer needs a default sales tax code | `quickbooks/estimate_tax.rb:19-25` | step 2 |
| 13 | QuickBooks must accept the estimate. Its number was the order's Customer PO until November 13: QuickBooks didn't accept one longer than 21 characters or one already used | QuickBooks' own answers (the November 13 ticket; 4 orders in `a1_failed`); the setting was changed to the eCat order number on November 13 (email) | not a step: said in the support section, with the date |

Not conditions for this order: the order must be one eCat sends at all (it is in the saved read of orders waiting to
be sent); a ship-to is always written by the job from the billing address or as "-" (`transform.rb:87-109`).
What the code doesn't settle and the row doesn't claim: whether this customer is in QuickBooks or in eCat today (no
saved read lists customers by name).

### The three reads of November 18 (L1 only; saved privately in `raw/live_2026-11-18/import_account/`)

| Read | How | What it found |
|---|---|---|
| Subscriptions | Postgres through `rules/read_guard.py`, one org, LIMIT 50, plan names and states only (`import_account_reads.SUBSCRIPTIONS_SQL`, `--batch v07`). The guard gained `subscriptions` (by its org column) and `subscription_plans` (reached only through the org's own subscriptions), with four refusals in `test_read_guard.py` | 6 rows: 4 plans ended June 30, 2 active since (a tier plan and managed integration hosting). No line was taken off L1: the plans are named by tier, not by product, so the list doesn't say whether the Sales Portal is part of them; its two files stay, and the page says so under "What we couldn't check" |
| HelpScout tickets | BigQuery, dataset `helpscout`, SELECT with LIMIT 50: tickets from the client's email domain created since August 20, or open; then the threads of one ticket (LIMIT 6) | 4 tickets, none open. None is about the October 27 order. An internal note of November 13 on a ticket about another order lists the October 27 order as still not sent. That ticket also gives the order screen's own words (Orders, Orders; Edit; Save; Resend order; Export status) and QuickBooks' 21-character limit on the estimate number |
| HubSpot activity | the HubSpot connector, read-only tools only (search and get; no write): the company record, then notes, emails and calls on it since August 20 | 0 notes, 1 call (August 20, not read), 173 emails. The 25 newest (October 20 to November 13) were listed by subject and 6 bodies read; the 148 older ones were not read. Nothing on the October 27 order, the related item or pictures. One thread bears on orders: on November 4 the client asked for the eCat order number as the QuickBooks estimate number, and on November 13 SuperCat wrote that the setting was now that. Two of the bodies read were about billing, not imports; nothing from them is used |

The ticket and email text is private. In the repo: two known lines on `context/L1.json` (L1-N7, what is on record for
the stuck order; L1-N8, the estimate-number change) and four sources in `context/SOURCES.json`.

### Wording the gates changed

- The issue sentence can't name the field: "(its Bill to code is blank)" trips the plain-words gate outside a numbered
  step, so the sentence says "the order itself has no customer number on it" and the field is named in step 4.
- The last step can't quote the screen's "Exported?: Yes" (the gate's word list has "exported"); it says "The Export
  status box on the order then says whether it went."
- "have no main picture" trips the claim check's rule on "no", as before: "are without a main picture".
- "HubSpot" reads as a field name to the gate: the row says "tickets or emails".

### Tests, golden set, rebuild

`test_import_account.py`: a v0.7 row has its parts (issue, why, steps or drawn choices, "On record"), never opens with a
label or a count, and each of Kylor's calls that applies to L1 is refused in its old wording ("Sent by hand", "Follows
products", "[Needs attention]: Reps sent", "What's wrong:", "How to fix it:", "Pictures [Needs attention]", the
skipped-items lines, the old fix). Golden set v0.54 (class 49; history copy `evals/history/golden_set.v0.53.json`;
`evals/extract/import_account_v07_l1_build.py`): 4 IA answers regenerated (the four cases on L1's inputs), 2 cases'
assertion values changed, each logged; no case added or removed.

Rebuild (from the repo root, on the machine that holds the private folder; no database connection, no connector):

```
python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11
```

It reads the saved reads of November 11, 13, 17 and 18 and writes
`~/scratch/dataops/private/runs/import_account_2026-11-11/` (`L1.json` to `L6.json`, each with its `verified` field, and
`import_account_2026-11-11.html`). Not verified, not graded.

Path: step 5b (import account). Moved: the v0.7 sample for L1 (the page pattern, every Resend condition in one pass,
three reads for L1, golden set v0.54, the private page rebuilt). Not touched: the other five pages' text, "Live" for
set-at-setup files, L2's picture sync and Sales Portal line, any verifier pass, Kylor's grades, main, any company repo,
any client org.


## v0.7 sample (L1): six fixes from the orchestrator's read as the client's admin (2026-11-18)

L1 only; the other five pages' text is unchanged (compared whole against the committed answers).
1. At the top of a v0.7 page Needs attention comes before Confirm; the files' order only breaks ties (`_lead()`).
2. The headline ends "Up to date: 6 of the 9 files." (the page's own lines; no "or set at setup").
3. The order row opens: the order is not in QuickBooks; it has no customer number, so eCat couldn't send it; this can
   happen when a rep adds a new customer on the iPad; whether the customer is in QuickBooks yet isn't something we can
   see. That eCat stopped before it looked the customer up is in the row's details.
4. The words under a file's name: "manual import: the client sends it by FTP when they choose" (Products) and "manual
   import, rarely" (Product stories), from a `plain_v07` on the two record lines, so no other check's text moves.
5. The line about plans being named by tier is in the support section.
6. "by hand", "set at setup", "sent by hand" and "follows products" are refused anywhere on a v0.7 page or under its
   file names (tested, any case); the one left ("keyed into QuickBooks by hand") reads "manually" on a v0.7 page.

Tests for 1 to 4 and 6 in `test_import_account.py`. Golden set v0.55 (class 49; history copy
`evals/history/golden_set.v0.54.json`; `evals/extract/import_account_v07_l1b_build.py`): 4 IA answers regenerated, 1
case's assertion values changed, logged. Rebuild: `python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11`.

Path: step 5b (import account). Moved: six fixes to the L1 v0.7 sample, golden set v0.55, the private page rebuilt.
Not touched: the other five pages, any verifier pass, Kylor's grades, main.


## v0.7 on all six pages (2026-11-18, evening; the task note's "Next round")

Built by one fresh builder on `do/import-account`. Built and checked on saved reads; not verified, not graded.

**Reads (Kylor's yes of 2026-11-18; read-only; saved privately under `raw/live_2026-11-18/import_account/` with their
SQL or tool calls).** Subscriptions for L2 to L6 through `rules/read_guard.py` (one org, `LIMIT 50`; bound files
`bound_subscriptions_<org>.sql`): L2 two active plans, both named for products (iPad, extra users), no Sales Portal;
L3 and L4 no plan on record; L5 one active plan named by tier; L6 six active plans, the Sales Portal among them.
HelpScout tickets (BigQuery, dataset `helpscout`, `LIMIT 50`, from 2026-08-20 or open): one query each for L2, L5 and
L6; **one query covered L3 and L4 together** (a slip against one client at a time; rows split by domain into each
client's file, no other client in it); three threads read (L2 two, L3 one). HubSpot (read-only connector): one company
lookup by domain for the five; then per client the emails list (L2 to L6), notes and calls (L2 to L4), and three email
bodies (L3 two, L4 one). Nothing written anywhere.

**Subscriptions decide which files get a line.** Server code ties no plan to a product: a plan is a name, a description
and prices (`app/models/subscription_plan.rb:4-35`, `app/models/subscription.rb:36-43` at `d7ba05930`). So the table
(`PLAN_PRODUCTS`, `has_product()`) goes by the plan's own name: named for a product, that product; an add-on, none;
named by tier, can't tell, and every file keeps its line. L2: no Sales Portal, its Portal line comes off (a support line
says so, with the November 6 request as a Known line). L3, L4: no plan on record (under What we couldn't check).

**Every fix step's full list of conditions in server code** (`FIX_CONDITIONS`; every v0.7 row names its list and the
build refuses one without, or a condition without a file and line):
- `qbo_resend`: the order has a customer number (its Bill to code) (quickbooks/order_exporter.rb:36); eCat has a customer with that number, carrying its QuickBooks id (quickbooks/customer_lookup.rb:13-17, 31-36); the QuickBooks customer is active and not a sub-customer, or the nightly job doesn't fetch it (quickbooks/customer_importer/download.rb:11-12); its Customer # field is filled in, or the nightly job leaves it out (quickbooks/customer_importer/transform.rb:54-59); the Customer # is 20 characters or fewer and not another customer's (app/models/customer.rb:20, 66); it has a name, billing address line 1 and city (app/models/customer.rb:55-57); it has a billing state or province and a postal code (app/models/customer.rb:58-59); its email, if it has one, is a valid address (app/models/customer.rb:51-52); if eCat checks countries for this client, its billing country is a two-letter country code, and a state and postal code are needed only for a US address (app/models/customer.rb:62-64, 82, 460-462, 473-478); the default price code the nightly job writes on every row (quickbooks/customer_importer/transform.rb:76; app/models/customer.rb:60); the nightly file carries the QuickBooks id as its last column (quickbooks/customer_importer/transform.rb:82, 115); QuickBooks still has the customer when the order is sent (quickbooks/customer_lookup.rb:19-20); the QuickBooks customer has a default sales tax code (quickbooks/estimate_tax.rb:19-25).
- `resend`: the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `recovery`: an org admin opens Admin Console → Orders → Order Recovery (the sidebar component, sidebar_component.rb:56); the order is listed there: sent from an iPad on or after January 1, with no order in eCat of that number (app/models/shared_order_draft.rb:2, 38-44); restoring it saves it as an order in eCat (app/services/shared_order_drafts/promote_to_order.rb:62); a restored order goes on to the client's order system like any new order, where eCat sends orders on (app/services/shared_order_drafts/promote_to_order.rb:67, 120-123).
- `warehouse`: the order has a Warehouse, or eCat's own rule stops it before it is sent (exporter X1's order exporter, line 67); support sets the Warehouse on the order (an order custom field) (exporter X1's order exporter, line 65); the iPad asks for an order field only in the user groups it is assigned to (app/services/organizations/build_organization_hash.rb:338-348); the field's settings are under Admin Console → Orders → Custom Fields (the sidebar component, sidebar_component.rb:57); the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `older`: the order system takes the order's Customer PO as its PO number (exporter X1's order exporter, line 80); the Customer PO is on the order's edit screen (app/views/orders/_form_order_info1_v2.html.erb:48-49); the promo code goes as an order custom field (exporter X1's order exporter, line 82); the ship-to goes as the order's ship-to code (exporter X1's order exporter, line 83); the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `no_answer`: eCat sent the order once and had no answer, so it isn't marked sent (app/services/order_exporting.rb:43-47); the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `locked`: eCat creates the order in Business Central, then adds to it, so a failed send can leave part of it there (exporter X5's order exporting file, lines 49 and 58); the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `ship_to`: the order has a ship-to code: eCat's own step fails on a blank one (exporter X5's order exporting file, line 58); eCat creates the order in Business Central before that step, so part of it may be there (exporter X5's order exporting file, line 49); the client's eCat sends orders on, so the order shows a Resend order button (app/views/orders/edit_v2.html.erb:12-14); Resend marks the order not sent and queues it to send again; nothing else retries it (app/controllers/orders_controller.rb:221-236).
- `pictures`: a picture file whose name matches the products file's picture name, ignoring capitals (app/models/images.rb:46-58); in the FTP pictures folder, which the picture import reads after the other files (app/models/importer/org_importer.rb:1727-1752).
- `pictures_link`: a products file that names pictures by web link starts a picture sync after it comes in (app/services/importer/concerns/cdn_images.rb:16-30); a picture file whose name matches the products file's picture name, ignoring capitals (app/models/images.rb:46-58).
- `related`: the related item is a product in eCat when the products file comes in, or the link is dropped with a warning (app/services/importer/product_importer_lib/transforms.rb:26; app/models/importer/product_importer_orig.rb:470).
- `stories`: the stories file names the product by its item number (app/models/importer.rb:222); the stories file comes in with the other files (app/models/importer/org_importer.rb:1223-1240, 1733).
- `customer_email`: a customer's buyer email, if there is one, is a valid address, or the customer doesn't come in (app/models/customer.rb:51-52); each customers file replaces the whole set, so the next good file brings it in (app/models/importer/customer_importer.rb:169-173).
- `customer_state`: a US customer has a billing state and postal code (app/models/customer.rb:58-59, 460-468); each customers file replaces the whole set, so the next good file brings it in (app/models/importer/customer_importer.rb:169-173).
- `customer_name`: a buyer last name is 25 characters or fewer (app/models/customer.rb:18); each customers file replaces the whole set, so the next good file brings it in (app/models/importer/customer_importer.rb:169-173).
- `customer_code`: each customer number is used once (app/models/customer.rb:66).
- `file_again`: the next good file of the same kind comes in on the next run (app/models/importer/org_importer.rb:1727-1752).

**Status words cite their fact** (`status_cite()`): Needs attention and Confirm cite their rows' facts; a file coming in
that is Up to date or Live cites its rhythm fact (the record's rhythm line with its source, `server_code` for L2's
picture sync) and what came in against it; a line going out cites a fact it states. A status with no cite raises
`StatusUncited`. Seeded wrong cases and passing opposites, each naming page and layer, in `test_import_account.py`
(`_v07_cases`). Binding figures to metric and period was not built (`plan/KNOWN_LIMITS.md` row 21: the next session's
first item).

**The wording table** (`WORDING`, `W()`): status words, rhythm labels, the sender label, section headings, row openers,
the "nothing on record" line, the reply boxes and the inventory line, each citing its line of `COMMUNICATION.md`
"Kylor's wording calls" (tested).

**L2's picture sync** (`context/L2.json` L2-M8): started by the products import after an update whose file names
pictures by web link (`app/services/importer/concerns/cdn_images.rb:16-30`); the page says "Last updated September 29"
and, under What we couldn't check, why it hasn't run since isn't shown. L2's 41 products without a main picture are a
Confirm row.

Golden set v0.56 (class 49; history copy `evals/history/golden_set.v0.55.json`;
`evals/extract/import_account_v07_all_build.py`): 20 IA answers regenerated, 13 cases' assertion values changed, logged
in `evals/REGROUND_CHANGES.md`. Rebuild: `python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11`.

Path: step 5b (import account). Moved: v0.7 on L2 to L6, the wording table, status cites, fix-step conditions,
subscriptions, L2's picture sync, "Live". Not touched: binding to metric and period, any verifier pass, Kylor's grades,
main, any company repo, any client org.

## The pattern round (2026-11-18, late; the task note's "Pattern round", LOCKED 54)

Built by one fresh builder on `do/import-account`. Built and checked on saved reads and the fixtures; not verified, not
graded.

**Reads (Kylor's yes in his notes of 2026-11-18 late; read-only; saved privately under
`raw/live_2026-11-18/import_account/late/`).** HelpScout, one ticket per query (BigQuery, dataset `helpscout`, `LIMIT 1`):
15595 (L6), 15606 (L1), 15431 (L5), 15444 (L2), 15633 (L3). HubSpot again for L3 (emails since November 13, 8 of 8) and
L4 (emails since October 1, the newest 15 of 57; four bodies Kylor logged that day). Fathom: the meeting list since
November 13, then the summary and transcript of support's November 16 call with L2. Nothing else; nothing written.

**The pattern table** (`rules/patterns.py`): 258 patterns, 21 row situations (opener, more, why it matters, numbered
steps, yes, on record, the setting, the headline's words), 96 sentence situations and 141 words, headings and phrases
that fill other patterns' slots; 87 are rendered as sentences on the six pages. Slots are named and formatted in the
table (one and many, lists, money, dates in the client's time). `Page.say()` refuses a sentence on a v0.7 page that no
pattern rendered (`FreeSentence`); a situation with no pattern raises `NoPattern` with the facts it would use. Record
text from the client context record and ERP messages quoted word for word are slots like any other (their words are the
record's or the message's). `COMMUNICATION.md` "The pattern list" is generated (`rules/patterns.py --write`), and
`test_import_account.py` fails when it differs; "When a model writes or rewords" is out. A row's face may now say
"your" for the client's own systems (Kylor's naming call); every other second-person word still fails.

**Facts unchanged** (`evals/fixtures/import_account/facts_before_patterns.json`, written from the fixtures at
`3f4df5a5a`): every line cites the same facts before and after, except seven lines his notes changed, which the test
prints (L1 page notes; L2 orders; L3 orders; L4 pictures and page notes; L5 orders; L6 orders).

**What the reads settled** (each in the context record with its source):
- Lost orders (note 2): support's answer on 15606 states the shape (the order email goes through the iPad's Mail
  outbox; a failed send is not retried on the next sync; a resubmit ends in -1). Server code: eCat writes the
  submission to its audit log before it saves the order and returns the save's errors to the iPad only
  (`app/services/orders/create.rb:44-62, 74-76` at `d7ba05930`); a resubmission of the same order gets the next number
  (`app/models/order.rb:197-212`). 15595 (L6) and 15606 (L1) are orders the server never received, not the page's rows;
  15431 (L5) is the September 18 order on L5's page, which the client finished in Business Central on October 7: that
  row is now a Confirm. The unsaved rows (L2, L6; L3's $0.00 Confirm) name Order Recovery, then a resubmit on Wi-Fi and
  how to tell a -1 resubmit; L2's order is itself a -1.
- L1's portal files (note 4): the iPad's sales history is the sales history file only (`app/models/sales_data.rb:31-40`,
  `api/v1/sales_data_controller.rb`); the portal order and invoice files are read by eCat Online's Sales Portal pages,
  behind the site's Sales Portal setting (`app/helpers/ecat_permissions_helper.rb:20-28`). No plan names the Sales
  Portal, so the two lines are "Order history" and "Invoice history"; whether the site has it on wasn't read.
- L2's ERP (note 5): Infor, hosted by the client (the November 16 call); the orders go through the client's API.
- L2's June to August orders (note 7): after go-live: the client's system answered each one, and 98 orders went to it in
  the six-month read; LOCKED 26 doesn't apply.
- L3's $5,300.00 order (note 8): ticket 15633 is this order; in NetSuite since November 16 by the client's word: a
  detail, not Needs attention.
- L4 (note 9): the client's November 5 sheet marks six items Remove; none is among the 1,033 products of November 11, so
  no row rested on them; a support line says so. SuperCat's October 27 email on the 44 new products' pictures is the
  Pictures row's On record.
- L6's customers file (note 10): nightly from the client's ERP (context record L6-M1), so the fix is in the ERP.

Golden set v0.57 (class 49; history copy `evals/history/golden_set.v0.56.json`;
`evals/extract/import_account_patterns_build.py`): 20 IA answers regenerated, 6 cases' assertion values changed, logged
in `evals/REGROUND_CHANGES.md`.

Path: step 5b (import account). Moved: the pattern table, Kylor's eleven notes. Not touched: binding to metric and
period, any verifier pass, Kylor's grades, main, any company repo, any client org.

## The length pass (2026-11-18, night; Kylor: the pages are "still so ungodly long")

Built by one fresh builder on `do/import-account`, on the saved reads (no new read for Part 1). No check and no review
round on the six (LOCKED 55). Built on saved reads and fixtures; not verified, not graded.

- **The client page carries no support section** (Kylor, 2026-11-18; dated line under LOCKED 49). `page_html()` keeps
  the headline, the lead rows with their folded order details, the "Everything else" list and the footer's window.
  "For SuperCat support", "What we couldn't check", the reads to ask, what was read first, the verified mark and the
  footer's reads line moved to `support_html()`, written beside the page as `import_account_<day>_support.html`, one
  section per client, which also carries each fix row's full list of conditions with file and line and its state, the
  line details, and the still-open list (`STILL_OPEN`, `CARRIED`, through the `open.*` patterns). The still-open list
  is in the support file, not above the rows: the client page is client-facing only.
- **A fix step prints only the conditions that fail or aren't known for its order.** `COND_STATES` gives each
  condition of `FIX_CONDITIONS` (still the source) a state: how eCat works, said in the steps, holds (re-derived for
  these orders by `evals/VERIFY_2026-11-18c.md`), not known (printed through a `cond.*` pattern), or the 90-day hold
  (holds or fails by the row's order days). The row's "Before this works: ..." line prints the not-known and failing
  ones; nothing else of a row changed (its lead sentence and steps stay). Resend gained its "when it sends" condition
  (`app/services/order_exporting.rb:14-21, 110-118`), state holds. Shown now: L1's QuickBooks estimate number; on the
  lost-order rows (L2, L3, L6) the Order Recovery copy's item and rep, the iPad's own completeness checks, and whatever
  stopped the first save.
- **"More on this file"** shows on the client page only lines in `MORE_ON_FILE_ACTS` (none today), at most
  `MORE_ON_FILE` (3); every line detail is in the support file.
- **The face budget** (`FACE_WORDS` 250, `face_words()`, `rules/test_face_budget.py`): **fails on all six pages**, by
  design reporting the pattern lines over it rather than trimming wording. On the real pages, headline plus visible
  rows, before and after: L1 587 to 606, L2 729 to 775, L3 208 to 254, L4 514 to 514, L5 498 to 498, L6 321 to 367 (the
  "Before this works" lines add words; the support blocks leave). The whole page went from 10,853 words to 5,146; the
  support file holds 9,894 (every condition with its file and line).
- Golden set v0.59 (class 49; `evals/extract/import_account_length_build.py`, history copy
  `evals/history/golden_set.v0.58.json`): 15 IA answers regenerated, no assertion value changed; the fix pass's
  unlogged edit of `IA-52-two-fixes-wrong` logged late in `evals/REGROUND_CHANGES.md`.

Rebuild: `python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11` writes the client page
`import_account_2026-11-11.html` and the support file `import_account_2026-11-11_support.html` in
`~/scratch/dataops/private/runs/import_account_2026-11-11/`.

Path: step 5b (import account). Moved: the client page split from the support file, conditions by state, the face
budget. Not touched: the six pages' facts, any check round, Kylor's grades, main, any company repo, any client org.
