# Evidence record: hardening from the first live run (main track step 2)

Task note `plan/tasks/HARDEN.md`; Stop 1 plan on the private page `reports/harden_2026-11-06.html` (Kylor: "go").
Form: `plan/EVIDENCE_TEMPLATE.md`.

```
Skill: 1 to 5 (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every
order reach the ERP?; Catch what a load left broken in the catalog)
Increment: three shared rules (a capped read says so; a failed sentence drops only itself; every run record names
its code version) and the eight mistakes the live run found, each a golden case with its opposite
Branch / merge: do/harden, not merged

1. What was built
   - Rule 1: load_ledger.coverage() and common.cover_line(): a read that hit its LIMIT names the dates it covered on
     the run-record line and in the note ("This read covers October 30 to November 6, 2026, not 30 days ... NOT
     CHECKED"). RV1 says the covered dates instead of "in the last 30 days"; DO-06 and CR1 carry the line; FS1 on a
     capped read is NOT CHECKED with the dates and calls no feed irregular; the pictures check itself refuses a read
     at its LIMIT. The live runner records each read's rows against its LIMIT and the dates covered (record "reads").
   - Rule 2: a dropped required part no longer fails the run (A1, CR1): the card isn't shown, the finding is written
     for support with its counts and N of M, and common.finish() names each dropped sentence and the rule that
     dropped it (claim_check.Outcome.kept_card). The order check's run-record line and note carry every class of
     order not in the ERP, each with count and dollars, and N of the M reached (review round 1); the listed orders are
     checked against submitted minus exported and any gap is named, dollars NOT CHECKED (review round 2). A missing
     customer number is matched by the exporter's own words only, not any "customer number" (round 2). With several
     error messages the headline names how many and the most common by orders, folds a message's line breaks and
     never cuts the run-record line inside a quote (round 3). The claim check no
     longer judges the log's own words as our claims: each quoted span on its own, and log text with quotes of its
     own is blanked by the fact it cites, only inside its quotes or parentheses; an unpaired quote blanks nothing
     (claim_check.unquoted, rounds 1, 2 and 4). Our words between two well-formed quoted spans are judged; two stray
     quotes that pair up can still hide them (section 5). A typed check that doesn't enforce the
     every/only/none rule keeps those sentences and its run record lists them (round 2).
   - Rule 3: common.code_version(): every run record carries the commit and "tree changed" beside the release id; an
     untracked .py counts as a change (review round 1).
   - Mistakes: 2, "took none of" cites the 0 from the order-type read (fx type_counts); 3, no "Everything else is
     fine" while orders wait with no failure or failed on an error the card doesn't show (the count stays); 4,
     plurals on the sent-and-stored card; 5, no "All" before a part of the refused customers; 6, a clean inventory
     line carries counts only (rows stay only when a collection has no stock); 7, FS1 names a feed that began loading
     daily within 28 days and then missed days, as "NOT CHECKED: too new to watch", with its missed days and last
     load; 1 and 8 are rule 1.
   - Review items: RV1 sorts tied file types by count, then name; read_guard.ORG_ID_LOOKUP_SQL writes down the one
     approved lookup shape (shortname, LIMIT 2), still refused by the guard; a correction file sits beside the private
     receipt.
   - LOCKED 27 (2026-11-10): A1 v0.5. An order the client's ERP refused on the client's own data (the ERP's own
     answer on the order's latest try: an HTTP 4xx passed on with the ERP's body, naming a record it doesn't have;
     L2's "No records found for the specified ShipTo = 1.") is a client card design that only Kylor reads (headline,
     one line in the ERP's words, one question, no offer to change an org) plus a support note line; the run-record
     line counts it as its own class. SuperCat's own check before sending ("Warehouse custom field is required", the
     exporter's validate_order, Verified at supercat_server 438ddbbd3) and a 4xx naming no missing record stay
     support-only. A refusal before the push's go-live (org push_live_since, from the context record) is a
     run-record line, no card (item 26); with no go-live date the line and note say it is NOT CHECKED (a new
     declared line, when: refused).
   - LOCKED 28 (2026-11-10): F44's failed-order case, F48 and MS-S4b carry the "Not in your ERP" line in their saved
     run-record line and note; F48's card drops "Everything else is fine". Golden set v0.33
     (evals/extract/locked28_build.py; logged in evals/REGROUND_CHANGES.md; history copy v0.32).
   - Review round 5 (2026-11-10): A1 v0.6. LOCKED 27's match now covers every ERP refusal on the client's own data
     on the order's latest try: a record it doesn't have, the customer on credit hold, a code on the order it doesn't
     accept (promo, discount, coupon). On L2 that is 3 orders, $66,596.00 (ship-to $31,219.00, credit hold $6,985.00,
     invalid promo code $28,392.00), each ERP answer under Details. "Already exists" is its own support-only class:
     the run-record line and note say the ERP may already hold those orders (L2: 5, $29,173.23). OW1 v0.4: "the same
     file each time" only when no load went back to an earlier file shape; L4's line now reads "Two different
     inventory files took turns until 2026-10-14. The same file has loaded every time since 2026-10-15." The name
     scan matches every name case-insensitively and inside paths and identifiers, with its own test
     (evals/extract/test_name_scan.py) and --all for every tracked file. Golden set v0.34: the HD cases rebuilt
     (evals/extract/harden_build.py --rebuild), 40 in all, 6 new; edits logged in evals/REGROUND_CHANGES.md.
   - Tests: rules/test_harden.py (code version, clean and changed tree; lookup shape; tie order under six hash seeds),
     three claim cases, 34 golden cases HD-* (5 of them HD-I27, item 27) (evals/extract/harden_build.py; fixtures frozen by
     live_run_freeze.freeze_fx, which now scrubs rep and customer names, custom export types, customer numbers and
     ERP document ids).

2. Hard gates (tests)
   - Suites before (main at 988e36a): rule output 68/68 (7 soft below threshold; baseline 27 soft missed, 0 caught,
     6 no rule); golden set 219/219 plain and --strict; claim check 138 outputs, 879 parts, 0 dropped, 0 cards
     failed; 57 claim cases; charter lint 0 hits; read guard PASS (21 reads); foundation, live run, outputs, path gate
     PASS.
   - Suites after (with LOCKED 27 and 28, 2026-11-10): rule output 90/90 (same 7 soft, same baseline); golden set
     253/253 plain and --strict; claim check 177 outputs, 1,726 parts, 0 dropped, 0 cards failed; 66 claim cases; charter lint 0 hits; read guard PASS;
     foundation (66 claim cases), live run, harden (6 tests, among them every run-record line whole and the
     record line's own open-quote guard), outputs, path
     gate PASS. The name scan also flags real customer numbers from the saved order and import-log reads (rounds 3 and 4).
   - Suites after review round 5 (2026-11-10): rule output 93/93 (same 7 soft, same baseline 27 / 0 / 6); golden set
     259/259 plain and --strict; claim check 183 outputs, 1,772 parts, 0 dropped, 0 cards failed; 66 claim cases;
     charter lint 0 hits; read guard, foundation, live run, harden (6), path gate PASS; name scan test PASS (14
     cases); name scan over all 442 tracked files: 1 hit, on main, in an orchestrator review file (reported).
   - Lines that turned ok and went back to gate: none (the 27 soft misses are unchanged).
   - Round 5's three new wrong answers trip on their partners' assertions: HD-I27-one-order-card (the 1-order card,
     18f387b), HD-I27-po-exists-card (a matcher that counts "already exists" as the client's data), and
     HD-R5-inventory-same-file ("the same file each time", 18f387b).
   - Wrong answers that still trip: all 134 earlier ones, plus the 12 new ones (HD-I27-ship-to-support-only is what
     the branch wrote before item 27, at 90890a8; it trips on the client reader, the card's text and the 400 text) (each is what the code before the
     hardening wrote on the same fixture). Checked by hand: HD-M3-orders-else-fine trips only on "Everything else is
     fine"; HD-M8-pictures-judged (the old check said "There are no active products here" on the cut read) trips on
     the missing "came back full" and on that sentence.

3. Evidence kind (say which, never mix)
   - Fixture: 17 inputs frozen from the saved 2026-11-06 reads of L1, L2, L3 and L4 (scrubbed, L-codes only); the
     derived ones are marked so in their "frozen" line (round 5 adds L2's order reads with only the PO# Already Exists
     orders, and L4's inventory loads from October 15 only).
   - Real output: the four clients' saved 2026-11-06 reads rerun through rules/run_live.py, no new reads; before and
     after on the private page. No database read, no client contact.
   - Graded: Kylor's F22 feedback (failures before go-live are build noise), carried to step 3 (41e9fbe). Nothing
     here is graded.

4. Judgment and experience
   - Judgment: not asked (the next grade is the rerun after the context record).
   - Experience: run record (Kylor, support): "Every load in the period has a line on the run, explained or NOT
     CHECKED". Support notes (support): "What the data shows, the trail, the ticket, what wasn't checked". Card
     designs (Kylor only): "Every client card goes through Kylor; none goes to a client".

5. Exceptions
   - Found in the round 4 re-derivation from the raw reads, not changed here (the refused-lines check's grouping on
     main): its "Most frequent" pattern splits one importer message by item-code shape. On L2, "materials truncated"
     appears 30,788 times in the 9 Products files; the record's 12,966 is only the digit-only item codes (10,672 more
     have a "-S" code and 7,150 another shape); "Missing upcvalue" is 5,712 in all, 3,357 on the record. Each number
     is true of its shape; the line doesn't say the message has other shapes. For a later item.
   - Two quote escapes remain in the claim check (review rounds 3 and 4), deferred: (1) two stray quotes that pair up
     hide our own words between them (e.g. 'The ERP said "Bad "x" and every order ... ; it also said "Bad "y".'); (2) a
     claim written entirely inside quotes passes, because any quoted span counts as the log's words. Neither occurred
     on real output: 867 typed claims across the four live runs (round 3's count). The proper fix is to mark the log's
     words where each note is built (a typed log-text part), instead of guessing from quote marks; it touches every
     check that quotes a log, so it waits for its own item.
   - Done under LOCKED 28 (Kylor's yes, 2026-11-10): the three cases' hand answers now carry the "Not in your ERP"
     line, and F48's drops "Everything else is fine"; one assertion pins each edit. F44's and MS-S4b's notes still
     differ from the rule's in one older line (order 484-102126-27's tries: the hand answer paraphrases, the rule
     quotes the log), outside item 28, left as it is.
   - Review round 5 widened LOCKED 27's match: the credit hold is the customer's own state in the ERP and the promo
     code is the order's own field (the X1 exporter sends 'PromoCode' => order.get_additional_field('promocode'),
     Verified at 438ddbbd3), so both get the card with the ship-to refusal. "PO# already exists" stays support-only:
     it can follow an order the ERP already holds, so it may not be a problem. Re-derived from the saved read
     (a1_waiting_287): the figures match the review's. The ShipTo the
     ERP refused is the order's own ship_to_code (Verified, the X1 exporter at 438ddbbd3). L2's push took orders from
     May, so its August 7 refusal is after go-live in fact, but no go-live date is recorded yet, so the line says
     NOT CHECKED. The two go-live cases use a made-up date (derived fixtures, said so).
   - BC-DO-08-normal and MS-S2c-drift (clean runs whose collections have no stock) keep their collection rows: an
     existing assertion pins one ('C02: 0 of 230'), and a collection with no stock is worth a line.
   - OW1 v0.4 keeps "the same file each time" when the shape changed once and never went back (MS-S2c-drift,
     BC-DO-08-normal: one file whose warnings grew looks the same in the log). The task asked for "same file" only on
     one shape; those two main cases pin the old line, and changing them needs Kylor's yes, so they are left.
   - Mistake 7 names a feed only until the client context record gives each feed's rhythm (step 3); it says nothing
     about why a feed stopped.
   - Rule 2 on L2 showed the live run's NOT CHECKED order check hid 10 orders not in the ERP ($113,205.23): 9 on
     errors from the ERP or SuperCat's own checks ($96,264.23; 5 different messages, the PO# 400 on 5 of them) and 1 Quote left out by type
     ($16,941.00); 107 of the
     117 reached. None is a missing customer number (the $31,219.00 order's ERP message is a ship-to complaint).
     Since LOCKED 27 and round 5, the 3 refusals on the client's own data ($66,596.00) are L2's client card design;
     the 5 PO# answers ($29,173.23, the ERP may already hold them) and the 1 on SuperCat's own check ($495.00) stay in
     the note. L1: 24 not in the ERP: 23 listed ($119,795.69; 1 for a customer
     number, $8,800.00, a card design; 22 waiting with no failure recorded, $110,995.69) and 1 the waiting read
     doesn't list, dollars NOT CHECKED; 881 of the 905 reached.
   - MS-B1 and L3's "10 of the 32 orders failed" line are untouched (step 3, class J).

6. State after this increment
   - Built: yes   Validated on real output: no (rerun on saved reads; not graded)   Accepted: no

7. What's next
   - Step 3, the client context record (go-live dates, order-type rules, each feed's rhythm); then rerun the four
     clients for Kylor's grade.
```
