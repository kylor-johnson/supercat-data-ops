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
