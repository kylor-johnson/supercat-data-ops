# Review: do/harden, round 4 (hardening from the first live run, main track step 2, after round 3's fixes)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/harden` at `2d285f5` (round 3 was at
`e003062`), checked out in a throwaway worktree. Task note `plan/tasks/HARDEN.md`; earlier reviews
`plan/reviews/do-harden_round1.md` to `_round3.md`. Saved reads under
`~/scratch/dataops/private/raw/live_2026-11-06/live_run/`.

## Verdict: FIX FIRST

Round 3's line fix holds: L2's run-record line is whole, every quote closes, and "that message" is gone. But the new
headline's numbers aren't true of the saved reads. It says "7 different messages; the most common, on 2 orders, is
"…PO# Already Exists…"". The 9 orders carry 5 different messages, and that message is on 5 of them. The new sentence
"Each order's own message is in the support note" is false for 4 orders. And the quote-check escape round 3 deferred
isn't written down anywhere the next session reads.

## What's right

The run-record line is whole, the stray quote is gone, and the real customer number is out of the code comment. The
name scan is clean over the branch and main, every suite is green, and my rerun of the saved reads matches the
worker's four run records byte for byte.

## Fix first

1. **L2's other-errors headline counts error histories, not messages, and the support sentence points at text the
   note doesn't have** (check 3). **Who:** the worker.
   - **Re-derived from `a1_waiting_287.json`.** 10 waiting rows; 9 not Quote, $96,264.23 (that matches). Split into
     single messages, the 9 orders carry 5 different messages:
     - the "Customer PO# Already Exists" 400: 5 orders (2 with only that message, 2 after "Warehouse custom field is
       required", 1 after the promo-code 400). It's also the latest message on all 5.
     - "Warehouse custom field is required": 3 orders.
     - the promo-code 400: 2 orders.
     - the credit-hold 400: 1 order.
     - the ship-to 400: 1 order.
   - **Where 7 and 2 come from.** `run_live._errors` joins an order's tries with " | " (`run_live.py:133`). A1 then
     counts each whole joined string as one message (`a1_push_not_resent.py:283`). That gives 7 distinct histories,
     and the "PO# only" history is on 2 orders. So the line quotes one message and says it's "on 2 orders" when it
     was returned for 5.
   - **The tie.** Under the current keying, two histories tie at 2 orders: "PO# only", and "warehouse, then PO#".
     The sort is stable (count, then text, never set order), so the alphabet picks one. The headline still says
     "the most common" as if there were only one.
   - **"Each order's own message is in the support note"** (`templates.json:198`, new in `851b9d8`). The note's
     "Other errors" list cuts each message at 60 characters (`a1_push_not_resent.py:395`). For the 4 orders with one
     try on the "couldn't capture" 400 (promo code, PO#, PO#, credit hold), all the note shows is
     `400 Bad Request {"Message":"The system couldn't capture the `. The reason is cut off. The full text appears
     only for orders that failed 2 or more times. My rerun at `2d285f5` shows this in the private L2 record.
   - **Frozen.** HD-M2-orders-typed-zero and HD-R2-orders-sentence-dropped pin "with 7 different messages; the most
     common, on 2 orders, is" as the right answer.
   - **Fix:**
     - Count single messages (split the tries, as `a1.errors_of` does), and name the top one with the number of
       orders it was returned for.
     - When the top count ties, say so instead of "the most common".
     - Either put each order's full reason in the note, or drop the sentence that says it's there.
     - Rebuild the two HD cases. They're new on this branch, so they're free to change.

2. **The deferred quote escape isn't written down** (orchestrator's check 3; round 3's "Not blocking").
   - **Where I looked:** `evals/EVIDENCE_2026-11-06_HARDEN.md`, `plan/SESSION_HANDOFF.md`, `plan/tasks/HARDEN.md` and
     the private page `reports/harden_2026-11-06.html`. None of them mentions it.
   - **What the record says instead:** `EVIDENCE_2026-11-06_HARDEN.md:29` says "our words between two quoted spans
     are still judged". Round 3 showed that isn't so when two stray quotes pair up.
   - **Fix:** add both escapes to the evidence record's limits (section 5) and the handoff's "Current state":
     - two stray quotes that pair up hide our own words between them;
     - a claim written entirely inside quotes passes, because any quoted span counts as the log's words.

     Say that none happened on real output (round 3: 867 typed claims). Name the proper fix: mark the log's words
     where the notes are built. Correct line 29 to match. **Who:** the worker.

Not blocking:
- **The every-line-whole test catches round 3's defect.** In a second worktree, I reverted `851b9d8`'s changes to
  `a1_push_not_resent.py`, `common.py` and `templates.json`, and kept the test. `test_harden.py` then FAILs on both
  HD cases, with "unbalanced quotes: … couldn't be sent to the ERP: "400 Bad Request What we checked". If I revert
  only `common.record_line`'s open-quote guard, every suite stays green: A1 now folds line breaks first, so no case
  reaches the guard. It's a backstop with no test of its own.
- **The name scan's reach.** It reads customer numbers from `a1_*` and `l4_*` only, as claimed. The saved reads hold
  37 real customer numbers of 5 or more characters. 22 of them sit only in `ledger_text_*` (customer-import errors,
  "Customer # = …", which the freeze script already scrubs) and aren't in the scan's list. My own `git grep -w` of
  all 56 numbers, 4-character ones included, over every tracked file on the branch and on main finds no real
  customer number. The three 4-character hits are coincidences: a CSV line number in HD-L2-CR1's scrubbed message, a
  product code in an F fixture from main, and a SQL `left(data, 6000)`.

## Orchestrator's checks

1. **"7 different messages", "most common, on 2 orders".** Re-derived above. They're 7 histories and 2 orders per
   history; per message it's 5 messages and 5 orders. The tie rule is stable (`key=(-count, text)`), not set order.
   But the current data has a tie at the top, and the wording hides it. Fix 1.
2. **Name scan.**
   - `name_scan.py` over the branch diff against main: 67 files, 0 hits.
   - Over every tracked file on the branch: 428 files, 0 hits. On main: 389 files, 0 hits.
   - Grep of every customer number in the saved reads: none in the repo (above).
3. **Deferred quote escape written down:** no. Fix 2.
4. **Would the test catch round 3's defect:** yes, with the rule change reverted (above).

## Checks, one by one

0. **Who reads it.** Charter lint PASS as a gate (0 hits; client_card_without_note 2, unchanged). L2's order finding
   is still support-only. No LOCKED item 8 breach.
1. **On the path.** `check_path.py` PASS. Step 2; Skills 1 to 5; board cases L1 to L4.
2. **Locked items held.** Nothing reopens a LOCKED item. F48's "Everything else is fine", the "Not in your ERP" line
   missing from F44, F48 and MS-S4b's saved answers, and whether a ship-to rejection deserves a client card are all
   left for Kylor, which is right.
3. **Claims.** L2's order counts are wrong (fix 1). $96,264.23 and $113,205.23 re-derived and right.
4. **Tests.**
   - Rule output: PASS 85/85 (7 soft below threshold; baseline 27 soft missed, 0 caught, 6 no rule).
   - Golden set: PASS 247/247 plain and 247/247 `--strict`.
   - Claim check: 167 outputs, 1,640 parts, 0 dropped, 0 cards failed.
   - Foundation: PASS (66 claim cases). Read guard: PASS (21 reads, 50 refusals, 5 opposites). Harden: PASS
     (5 tests). Live run (9 checks), outputs, path gate: PASS.

   Wrong answers checked by hand:
   - I put `e003062`'s frozen answers into HD-M2-orders-typed-zero and HD-R2-orders-sentence-dropped. Both FAIL:
     the missing whole headline, `"400 Bad Request What we checked`, "with that message", and the stray
     `other messages"`.
   - HD-M2-orders-not-checked and HD-R2-orders-not-checked still trip.
5. **Expectation edits.** Against main: 219 unchanged, 0 removed, 28 added (HD-*).
   `history/golden_set.v0.31.json` is byte-identical to main's set.
6. **Evidence kept apart.** Built yes, validated no, accepted no. Fixture results and the rerun on saved reads are
   kept apart. The one false sentence about the quote check is fix 2.
7. **Names.** Clean (check 2 above). No staff or client names in the added lines.
8. **Records.** A fresh `build_record.py` leaves the release record byte-identical. Handoff "Current state" updated.
   My rerun names `2d285f5`, tree changed: no, and matches `runs/harden_2026-11-06/` byte for byte. Pushed, not
   merged.
9. **Reads.** None new: nothing under `private/raw/` is newer than round 3's review. No client contact.

## Path

Step 2 (main track, hardening from the first live run). Moved: round 3's fixes. The order line is whole, the stray
quote is gone, the customer number is out of the code, and the name scan reads customer numbers. Not touched: MS-B1
and the go-live rule (step 3), the client context record, the second track, any alert channel.
