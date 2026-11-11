# Review: do/readable-followups, round 1 (main track step 5, the follow-ups before the graded rerun)

Reviewed 2026-11-11 from `plan/REVIEW_PROMPT.md` in a fresh session. Branch `do/readable-followups` at `eed9dc186`,
one commit on `650d98598`. It answers `plan/tasks/READABLE_FOLLOWUPS.md` items 1 to 13, under `plan/LOCKED.md` items 42
and 43; item 43 is on main (`a6d3fdcbc`) and was read from there. Real output came from the saved-reads-only runner
(no database reads). The company repos were read with `git show` only. The deploy schedule (`supercat_deploy`
`6dff73b`) was read with one GitHub API GET (read-only) into my scratch folder.

## Verdict: STAMP

## What's right

LOCKED 42 and 43 hold on the six clients' real output. L1, L2 and L4 ask no inventory question. L2's 5 should-have-matched
lines stay a support finding, "On SuperCat's side". L5's empty files are one client card that names the partner, with a
source for each reason. Every one of the seven real client cards has one question and one reply instruction from the
fixed set. Every changed saved answer is logged in an approved class.

## Fix now

None.

## The eight checks asked for

1. **LOCKED 42(a), L1, L2 and L4.** I ran `run_live.py --saved-only`. CO1 gives a run-record line on L1 and a support
   output on L2 and L4. None of the three has a client card, and L6's confirm-once card still asks its question.
   - I re-derived L2 from `ledger_text_287` (Nov 6 04:04 load):
     - the inventory block has 16 "Product not found" lines;
     - the products block in the same load has exactly 5 `:error` lines ("Invalid collectioncodes code"), for
       109859, 110412, 182159, 920065 and 920233;
     - all 5 are among the 16 inventory codes, so 5 of 16 should have matched and 11 are expected, as the output says.
   - L1 (118 distinct codes on 119 lines) and L4 (896): no products load in the window refused any of their inventory
     codes. On L1, the 14 item codes on the products files' refused "Related item" lines don't overlap either.
   - L2's Product Stories and L4's hand-built Products go to support, "On SuperCat's side" (L2-M2, L4-M2).
2. **LOCKED 42(b), L5.** The card names "your Business Central partner". The note keeps "uploaded by hand under the same
   name ... NOT CHECKED" and the sources for each reason.
   - **Server code** (`9a42cee9c`): the X5 importer's `build_product_file_helper` writes `PRODUCT_FIELD_MAPPING.keys` as
     the first row before any record, into a tempfile it then copies. The product-and-inventory update
     (`run_product_and_inventory_update` from `cron_task.rb`) always rebuilds the file. So the job can't send a file
     whose only field is "null". The header write is at line 394; line 350 is the mapping constant (next step 4).
   - **The deploy schedule** (`config-cron.yml` lines 36-51): the X5 update runs at minute 0 of hours 0-16, 19-21 and
     23, and the full process (17, 22) is commented out.
     - Of the 16 null files, those at Nov 7 17:08 and Nov 10 18:40 fall outside those hours.
     - The log and the cron clock agree: none of L5's X5 inventory loads lands in hours 17, 18 or 22.
   - **The saved HelpScout reply** (15294, Sep 17): support's reply says the products.csv "pushed to SFTP" held only
     "null" (4 bytes), and that the issue is on the export/ERP side.
   - Customers: L5-M3 names the partner only; the full process (customers) is commented out.
   - Counts re-derived from `18_ledger_text_L5.json`: 16 products files "Field name null is unknown", Nov 7 05:37 to
     Nov 10 19:14; 5 customers files with "cleancsv ... EOF", Nov 7 20:32 to Nov 9 14:33.
3. **LOCKED 43.**
   - **The lint (bad cards of my own on L5's real card).** It catches:
     - a second "?";
     - "Let us know whether ...";
     - a reply outside the set ("Yes");
     - two reply sentences;
     - no reply;
     - a reply whose next step isn't in the note.
   - **What it misses** (next step 1):
     - a second ask with no question mark: "Also check whether ...", "We need to know whether ...", "Please send
       us ...", "Write back with ...", "Could you also send ... ." and "We'd like you to ...";
     - a second reply after "Or answer ...";
     - two unrelated replies in one sentence (`Reply "Done" or "Do it for me"`) once `finish()` has written both next
       steps.
   - No real or golden card does any of these today.
   - The `"Do it for me", or "I'll do it myself"` pair in one instruction is the shape Kylor approved at Stop 1 (fold
     into the one reply instruction). Four real cards carry it.
   - **The test-order question.** I ran six states on copies of `BC-DO-06-tests-other.json` through `with_context`,
     OT6 and `finish`:
     - a real order open and no mark: the card is about the real order only; the note says the test question is held;
     - no real order and no mark: its own card, "These are tests", one "?";
     - customer A marked: asked about B only; A goes in the note as "kept off under the mark";
     - A and B marked: a run-record line only;
     - real order open with A marked, and with A and B marked: the held line and the marked line are right in each.
   - The hold lasts while orders are open, not until a reply (next step 3).
4. **L2's customers card.** I re-derived the counts from the Nov 3 customers block (568 lines, joined across wraps):
   - 126 distinct customers;
   - 112 "Buyer email is invalid";
   - 17 "Default price code can't be blank";
   - 3 with both, the same three customer numbers the card names.
   - Both causes are shown, and "fix it yourself" has a step for each.
5. **Items 3, 4 and 13 on real output.**
   - **Item 3.** Every file type RV1 hands off is named by CO1 on the same client:
     - L1: Inventory, Products;
     - L2: Inventory, Product Stories;
     - L4: Inventory, Products;
     - L5: Inventory;
     - L6: Inventory, Product Stories, Products, Sales Data.
     The types not in the latest load say "seen until <day>".
   - **Item 4.** These five SuperCat-made files say "On SuperCat's side":
     - L1 Customers (L1-M1);
     - L2 Products (M1) and Taxonomies (M3);
     - L3 Products (M1);
     - L5 Inventory (M2).
     Client-made files keep "At the source".
   - **Item 13.** RV1's first sentence is on L5's and L6's output, and nothing is dropped on either. I appended
     ", across 4913 servers" to that sentence: the claim check dropped it on both and wrote its "Dropped from the card"
     line. A "7" survived, because a cited date carries 7 (Defer, row 21).
6. **The saved-reads-only runner.** `--saved-only` and the plain runner wrote byte-identical files for all six clients
   (`diff -r`). I probed the guard myself:
   - `socket.socket` and `create_connection` are refused, as is `socket` imported inside the guard;
   - urllib fails too, as a side effect;
   - a driver module added mid-run raises, but only at exit;
   - the C-level `_socket`, a `socket.socket` reference taken before the guard, and a subprocess network tool are not
     refused (Defer, row 20).
   - The runner itself has no such path: no driver imports under `python3 -I`, and its only subprocess is git.
7. **The 41 changed saved answers.** I diffed the golden set against main's: 367 to 394 cases, none removed, 27 new,
   41 changed. All 41 are logged in `evals/REGROUND_CHANGES.md` with these classes:
   - 43: 31;
   - M and 43: 4;
   - N and 43: 2;
   - P and N: 2;
   - O: 2.
   - Five checked by hand, before against after:
     - `BC-DO-06-partly-restorable` (43b: the test line leaves the card; the held line goes in the note);
     - `CO-L4-question` (O: client to support, On SuperCat's side);
     - `LOAD-null-empty` (P and N: support to a client card naming the partner);
     - `CO-L6-question` (M: the reply names both files; the note says exactly which marks to write);
     - `HD-M5-customers-subset` (N: both causes, a step per cause).
   - The factory runner's `--json` shows every new wrong answer failing only on its case assertions; the shared ones
     pass. Two checked by hand:
     - `CO-L2-should-quiet` fails 1 of 10, on the missing "5 inventory lines name products the products file turned
       away";
     - `RV1-L5-resend` fails 2 of 8, on the missing "On SuperCat's side ... L5-M2" and the banned "the file is sent
       again".
8. **Names.** The name scan `--all`, not piped: 641 files, 0 hits. The one commit message, scanned as a file: 0 hits.
   - I also grepped the added lines and the message against the private keys, the importer and vendor names from my
     server reads, and the staff and contact names in the real cards. The only hits were two staff first names inside
     `evals/history/golden_set.v0.45.json`, which is byte-identical to main's golden set (already on main).

## REVIEW_PROMPT.md checks 0 to 9

- **0. Who reads it.** Charter lint PASS, 0 hits, with the one_question gate. I also ran the card checks over the
  seven real client cards. None has can't-see wording, "in your account" or "because", none has a banned hit, and
  each passes one_question.
- **1. On the path.** Path gate PASS. Step 5 (LOCKED 30), the last preparation before the graded rerun.
  - It serves Skills 1 to 5, Skill 2's marks and Skill 8's next steps.
  - Wedges 06 and 05; the six rerun clients.
  - The commit and the evidence record end with the "Path:" line.
- **2. Locked items held.** 42 and 43 are built as written. The test-order line uses a colon instead of "because"
  (banned on cards), as 43(b) itself says. Nothing reopened.
- **3. Claims.** Re-derived 5 of 16 (check 1), 16 and 5 (check 2), 112 / 17 / 3 / 126 (check 4), and the 7 real
  client cards (9 before).
- **4. Tests mean something.** Numbers below. Wrong answers in check 7.
- **5. Expectation edits.** All in classes O, P, N, M or 43, logged before and after (check 7).
- **6. Evidence kept apart.** The evidence record splits fixture from real output. It says built, not validated, not
  graded.
- **7. Names.** None (check 8).
- **8. Records.**
  - `evals/history/golden_set.v0.45.json` is kept, byte-identical to main's.
  - `releases/build_record.py` leaves the tree clean.
  - The handoff's "Current state" is true.
  - Pushed, not merged by the author.
  - A trial `merge --no-ff` onto main (`a6d3fdcbc`) is clean; `SESSION_HANDOFF.md` merges automatically.
- **9. Reads.** None in the commit, none by me.

## Fix in the next step

1. **The one-question lint misses a second ask that has no question mark** (check 3's list). It also misses two
   unrelated replies in one sentence. KNOWN_LIMITS row 19's "fixed" holds only for a second question that ends in
   "?". Widen `_STATEMENT_ASK` to imperative asks, and allow two replies in one instruction only as the
   "Do it for me" / "I'll do it myself" pair. Add a wrong answer for each.
2. **CO1's not-checked lines name a question that isn't asked** where LOCKED 42(a) made the output quiet or support:
   - L1's run-record line, and L2's and L4's notes, say "the client's answer to the question settles it";
   - L2's and L4's notes say "a question is still asked".
   Reword where no question is asked.
3. **The held test-order question is released when the open orders clear, not on the main card's reply.** OT6 asks it
   only when `open_count == 0`, and the note says "once this one is answered". A client who replies "I'll do it
   myself" and never restores keeps it held. Match the note to the code, or key it on the reply once replies are read.
4. **`context/SOURCES.json` CODE-X5-BUILD cites line 350 for the header write.** At `9a42cee9c`, line 350 is the
   `PRODUCT_FIELD_MAPPING` constant; the write (`csv << PRODUCT_FIELD_MAPPING.keys`) is at line 394.

## Defer

Added to `plan/KNOWN_LIMITS.md` in this commit:
- row 20: the saved-only guard's reach (check 6);
- row 21: the claim check passes a number equal to any cited value (check 5).

I also removed the duplicated description cell the branch left in row 19, so that row has five columns again; its
text is unchanged.

## Suite numbers (on `eed9dc186`)

- Charter lint: PASS, 0 hits (gate, one_question included); client_card_without_note 0.
- Path gate: PASS.
- Golden set: 394/394 plain and `--strict` (factory runner).
- Rule output: 155/155 (7 soft below threshold; baseline 27 soft missed, 0 now caught, 14 no rule).
- Claim check: 286 outputs over 180 pass cases, 3044 parts, 0 dropped, 0 cards failed.
- Other tests:
  - read guard: 28 reads, 57 refusals, 7 opposites
  - context record: 32 refusals
  - live run: 11 checks, `--saved-only` same bytes, no connection
  - foundation (70 claim cases), harden, outputs and name-scan test: PASS
  - `test_ledger.py`: exits 0 from `rules/`
- Release record: regenerates with no change.
- Name scan `--all`: 641 files, 0 hits. The commit message: 0 hits.
- Reads: none.

**Path:** step 5. Moved: the follow-ups are reviewed and stamped. Not touched: the company repos (read only), any org,
any client.
