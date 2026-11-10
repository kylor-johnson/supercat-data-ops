# Review: do/harden, round 3 (hardening from the first live run, main track step 2, after round 2's fixes)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/harden` at `e003062` (6 commits on top
of round 2's `5cdf11f`), checked out in a throwaway worktree. Task note `plan/tasks/HARDEN.md`; earlier reviews
`plan/reviews/do-harden_round1.md` and `do-harden_round2.md`. Saved reads under
`~/scratch/dataops/private/raw/live_2026-11-06/live_run/`.

## Verdict: FIX FIRST

All five of round 2's fixes hold. L1's line now adds up (24 = 23 listed + 1 the waiting read doesn't list), and the gap
logic names a gap on L2 when I break the fixture. But moving L2's ship-to order out of the customer-number class sends
L2 down the "other errors" headline for the first time, and that path breaks on real data. On L2's live run record, the
order line now reads `9 orders ($96,264.23) couldn't be sent to the ERP: "400 Bad Request What we checked: …`. The
headline is cut off inside the quoted message. The support answer also says "each failed one or more times with that
message", which is true of only 1 of the 9 orders. Two HD cases freeze both as right answers.

## What's right

Round 1's and round 2's hand-made sentences are all dropped now. Nothing in the order line is counted twice or left
out. No existing expectation changed, every suite is green, and my rerun of the saved reads at `e003062` matches the
worker's four run records byte for byte.

## Fix first

1. **L2's order headline is cut off on the run record and says something false in the support answer** (check 3; the
   orchestrator's "nothing new broke").
   - **The line.** The headline quotes the first error message, and that message has a newline in it
     (`400 Bad Request\n{"Message":"Customer number: …ShipTo = 1."}`). The run-record headline keeps only the
     answer's first line (`common.py`, `record_line.split("\n")`), so the line stops at
     `couldn't be sent to the ERP: "400 Bad Request` and runs straight into "What we checked". The quote is never
     closed and the actual complaint is lost. The live record
     (`harden_2026-11-06/live-run-L2-2026-11-06.json`, BC-DO-01-L5, my rerun is identical) has this exact text.
   - **The support answer.** It reads
     `couldn't be sent to the ERP: "400 Bad Request … ShipTo = 1."}" and 6 other messages".` The trailing quote is a
     stray one. The next sentence says "each failed one or more times with that message from the order export"
     (`templates.json:178`, `happened_other`). In `a1_waiting_287.json`, the 9 counted orders carry 7 different
     messages: 5 have the promo-code 400, 2 have warehouse plus a 400, 1 has warehouse only, and 1 has the ship-to
     message. The quoted message is the alphabetically first one (`a1_push_not_resent.py`, `msgs[0]`), and it belongs
     to the $31,219.00 order only.
   - **Where it comes from.** Both templates are on main, but no live client reached them with more than one message
     until `3b6b4ac`. At `5cdf11f`, L2's line was "1 order ($31,219.00) can't go to your ERP until its customer has a
     customer number."
   - **The frozen answers.** HD-M2-orders-typed-zero and HD-R2-orders-sentence-dropped store the cut-off line and the
     "that message" sentence in their right answers. Their assertions check only the "9 orders ($96,264.23)" prefix.

   **Fix:** don't let the quoted message break the run-record headline (fold its newlines, or quote only up to the
   first line and close the quote), drop the stray closing quote, and when there's more than one message, word the
   "happened" sentence so it's true (for example "each failed one or more times; the messages are listed for
   support"). Then rebuild the two HD cases, with an assertion on the line that catches a cut-off quote. These cases
   are new on this branch, so they're free to change. **Who:** the worker.

2. **A real customer number is in a code comment** (check 7). `rules/a1_push_not_resent.py:92` quotes
   the ship-to message with L2's real customer number in it. The freeze script in this same commit scrubs exactly that
   pattern from fixtures (`live_run_freeze.py:75`, `CUSTNUM`). The name scan doesn't look for numbers, so it passes.
   **Fix:** use the scrubbed form (`C0002`) in the comment. **Who:** the worker. Round 2's review on main
   (`plan/reviews/do-harden_round2.md:90`) has the same number, and that one is the orchestrator's to edit going
   forward (no history rewrite, LOCKED item 18).

Not blocking:
- **One new escape on the quote logic.** If two stray quotes pair up, our words between them are blanked again, for
  example `The ERP said "Bad "x" and every order your reps sent reached your ERP; it also said "Bad "y".` With an even
  quote count, `"Bad "`, `" and every … said "` and `"y"` pair up, so it passes both `quantifier_covers_set` and
  (with a cause in place of the claim) `cause_requires_fact`. A claim written entirely inside quotes also passes,
  because any quoted span counts as the log's words. On real output this doesn't happen. I captured all 867 typed
  claims in the four live runs: after cited log words are blanked, no quoted span that isn't a cited log fact hides
  an every/only/none or a cause word, and only one sentence has an odd quote count (the stray quote in fix 1).
  Marking log text where the note is built (round 1's suggestion) would close both escapes.
- **For Kylor, not this branch.** L2 now has no client card for orders. That follows the charter ("Is there a so-what
  for the client? If not, support only") and how main already treats other errors (F28's warehouse error is
  support-only). A support-only output can't breach LOCKED item 8. Whether an ERP rejecting a ship-to deserves a
  client card is still the open question from round 2.

## Orchestrator's checks

1. **Re-derived from the saved reads.**
   - L1: `a1_orders_227` has 905 submitted and 881 exported, so 24 are not in the ERP. `a1_waiting_227` has 23 rows
     ($119,795.69): 1 needs a customer number ($8,800.00) and 22 have no failure recorded ($110,995.69). That leaves
     1 order the waiting read doesn't list. The line says exactly this, and the note matches.
   - L2: 117 − 107 = 10 = the 10 waiting rows ($113,205.23): 9 other errors ($96,264.23) and 1 Quote ($16,941.00).
   - **Gap test.** I broke a copy of `HD-L2-A1`:
     - Dropping one listed row gives "10 orders ($113,065.23 for the 9 listed) … 1 more the waiting-orders read
       doesn't list (dollars NOT CHECKED …)" on the line and in the note.
     - Dropping two rows names 2.
     - When the waiting read lists more than the counts show, and when it lists nothing while orders are missing, both
       cases are named too.
     - A single class that closes still writes no extra line.
2. **The customer-number matcher.** The regex is `customer number is (blank|required|missing)`, `no customer number`,
   `customer_num` and `ipad-created customer`. So a bare "is required" doesn't match.
   - **Saved reads** (orders and waiting, all four clients): 28 distinct messages. Before, 2 matched: "Customer number
     is required" (L1, L3) and L2's ship-to 400. After, 1 matches: "Customer number is required". "Warehouse custom
     field is required" and "NetSuite country is required" were other errors before and still are.
   - **The exporter's own wording** (`supercat_server` HEAD, `git grep` only): `<another client's exporter>.rb:133` 'customer_num is
     required' and `<an ERP exporter>.rb:27` "Customer number is blank. … iPad-created customer." Both still match.
   - **Golden fixtures and cases:** of 22,839 strings, the only message fed to the rule that changed class is HD-L2's
     scrubbed ship-to. The other strings that changed are prose. One of them is DO-02's description, "ERP says the
     customer number cannot be found …", which belongs to a different check. No existing case's rule output changed.
   - No real missing-customer-number message falls out.
3. **L2's order card.** Against main and against `5cdf11f`, the only candidate whose audience changed is
   HD-M2-orders-typed-zero (client to support), and it's new on this branch. No existing case lost a card.
4. **Hand sentences on `e003062`.**
   - Round 1's plain and between-quotes versions, for both the quantifier and the cause, are all dropped.
   - Round 2's log-value-unquoted sentence and both stray-quote sentences are dropped.
   - Curly quotes are dropped.
   - A cited log value in quotes followed by our own copy of the same words is dropped.
   - The new escape is above.
5. **The kept-sentences list.** Charter lint PASS (0 hits; client_card_without_note 2, unchanged).
   - L2's RV1 record lists 20 sentences, 18 of them "in every load of this feed in the read", marked "kept, not
     passed". The order check lists none.
   - The list also surfaces L1's and L3's "[All good] Every customer in the last customers file loaded." as kept.
   - It lives only in the private run records. "kept, not passed" appears in the repo only in `common.py` and
     `test_harden.py`.

## Checks, one by one

0. **Who reads it.** Charter lint PASS, as a gate. L2's order finding is now support-only, and every other output keeps
   the same reader. No item 8 breach.
1. **On the path.** `check_path.py` PASS. Step 2, hardening; Skills 1 to 5; wedges 08, 01, 06; board cases L1 to L4.
2. **Locked items held.** Nothing reopens a LOCKED item. F48's "Everything else is fine" and the "Not in your ERP"
   line missing from F44, F48 and MS-S4b's hand answers are left for Kylor, which is right.
3. **Claims.** L1's and L2's numbers re-derived (above). The run-record line is wrong (fix 1).
4. **Tests.**
   - Rule output: PASS 85/85 (7 soft below threshold; baseline 27 soft missed, 0 caught, 6 no rule).
   - Golden set: PASS 247/247 plain and 247/247 `--strict`, no skipped checks.
   - Claim check: 167 outputs, 1,640 parts (1,650 at round 2; L2's HD cards are now support-shaped), 0 dropped,
     0 cards failed.
   - Foundation: PASS (66 claim cases). Read guard: PASS (21 reads, 50 refusals, 5 opposites). Harden: PASS
     (4 tests). Live run, outputs, path gate: PASS.

   Wrong answers checked by hand:
   - HD-M3-orders-else-fine trips on "Everything else is fine", on the missing "Not in your ERP: 24 orders" line and
     on the missing note line.
   - HD-M2-orders-not-checked trips on audience, the line, and its empty note.
5. **Expectation edits.** Against main: 219 unchanged, 0 removed, 28 added (HD-*).
   `history/golden_set.v0.31.json` is byte-identical to main's set. Against `5cdf11f`, 10 HD cases changed, all new
   on this branch.
6. **Evidence kept apart.** The evidence record keeps fixture, real output (rerun, not graded) and graded (none)
   apart. Built yes, validated no, accepted no.
7. **Names.** `name_scan.py`: 23 files (since round 2) and 68 files (since main), 0 hits. Added lines checked against
   `private/org_names.json` and the rep, customer and customer-number values in the saved order reads: 0 name hits.
   The one customer-number leak is fix 2.
8. **Records.** History copy kept. A fresh `build_record.py` leaves the release record byte-identical. Handoff
   "Current state" updated. The private page and all four run records name `e003062`, tree changed: no. Pushed, not
   merged.
9. **Reads.** None new: nothing under `private/raw/` is newer than round 1's correction note. No client contact.

## Path

Step 2 (main track, hardening from the first live run). Moved: round 2's fixes. The order line accounts for every
order, the class labels are true, the customer-number match is narrowed, the quote handling is tighter, and the kept
sentences are on the record. Not touched: MS-B1 and the go-live rule (step 3), the client context record, the second
track, any alert channel.
