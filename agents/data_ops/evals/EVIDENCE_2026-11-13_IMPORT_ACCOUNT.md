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

It reads only saved files (`~/scratch/dataops/private/raw/live_2026-11-11/rerun/` and `.../import_account/`, plus the
context records) and writes `~/scratch/dataops/private/runs/import_account_2026-11-11/` (`L1.json` to `L6.json` and
`import_account_2026-11-11.html`). No database connection. `--freeze` refreshes the scrubbed fixtures in
`evals/fixtures/import_account/`; `--from-fixtures` builds from them (no real names).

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
