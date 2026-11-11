# Evidence record: findings a person can read, and confirm-once (main track step 5, Stop 2)

Builder, 2026-11-10, branch `do/readable-findings` (from main `a1a67ab2b`). Task note `plan/tasks/READABLE_FINDINGS.md`;
`plan/LOCKED.md` items 39 and 40; Stop 1 record `plan/stops/readable-findings_stop1.md`; Kylor's three Stop 1 answers
(the 10% line; codes listed one by one, and the card says only the codes in the lines the log shows can be seen; run
the four reads). Private before/after page: `reports/readable_findings_stop2_2026-11-10.html`. Pushed, not merged; not
reviewed.

```
Skill: 1 to 5 (every finding's output); 2 (the confirm-once mark); 8 (its first cases)
Increment: confirm once for rows outside the catalog (class M); five parts for every finding that fires on the six
rerun clients (class N); EL1 in the live run and the release record (carried from step 4's reviews)
Branch / merge: do/readable-findings; class M 313dc5fd3 (+ b3a312da0, 3389da7b9), class N 0aea25ea9, Stop 2 fixes and
records in the commit carrying this file; not merged

1. What was built
   - rules/confirm_once.py, CO1 v0.1 (check BC-DO-15): sorts each load's turned-away and warned lines by the importer's
     message (IMPORT_BEHAVIOR.md, "Sorting a turned-away row"); no mark: one confirm-once question (status "question",
     tag [Needs a yes]); a mark: a run-record line while what loaded stays at 90% or more of the count at confirmation;
     a fall of 10% or more, or an outside-the-catalog kind the mark doesn't list: a finding in five parts; a customer
     code the mark doesn't list: asked again. A file SuperCat's own job makes is "the <feed> SuperCat loads for you",
     and a change in it goes to support.
   - rules/context_record.py: intent `expected_patterns` marks (what, feed, reasons, codes, loaded, who, who_role,
     when, source); the customer-code reason can't be marked as a whole; six refusal tests (23 in all).
   - rules/loaded_count_reads.py: INVENTORY_LOADED_SQL, SALES_LOADED_SQL; `sales_data` on the guard's table list.
     Four reads run 2026-11-10, through the guard, one org each, saved privately with receipts (L1, L4, L6 inventory;
     L6 sales).
   - RV1 v0.4 and EL1 v0.3 count CO1's lines and no longer raise them (class M); both write their findings in five
     parts (class N).
   - common.card5: the five-part shape. A1 v0.8, CR1 v0.4, OT6 v0.6, FS1 v0.4 write their findings in it. The
     ERP-refused card has no "approve" part (a Resend changes the org: LOCKED 15, assertion on HD-I27-ship-to-card).
   - run_live.py: EL1 and CO1 run live (eleven checks), with the count reads; its text ledger now carries the decoded
     lines (found at Stop 2: CO1 saw nothing on L4's live read; the frozen fixtures carry both, so the golden set
     didn't show it; a live-run test now covers it).
   - releases/build_record.py and data-ops-v0.yaml regenerated (EL1, CO1, the data map reads, the count reads).

2. Hard gates (tests)
   - Suites: rule output 143/143 (27 soft missed, 0 caught, 14 no rule); golden set 362/362 plain and --strict
     (v0.42); claim check 262 outputs, 2310 parts, 0 dropped, 0 cards failed; charter lint PASS, 0 hits; read guard
     28 reads, 57 refusals, 7 opposites; context test 23 refusals; live-run test 11 checks; harden, foundation, check.yml
     and path gate PASS; name scan clean on every commit's files and messages (one hit reached commit 313dc5fd3: two
     two-letter variable names matching a shortname; renamed in b3a312da0; the whole repo scans clean, 596 files).
   - Typed outputs 76 to 70: three RV1 cases became clean run-record lines (no card, no note).
   - Wrong answers: every class N wrong answer fails on exactly the same assertions as before (checked by script over
     all trip cases against v0.40 and main). The one changed is LOAD-sales-as-clean (class M, re-cut on purpose: it
     now fails on the hidden count). Two checked by hand: CO-L6-codes-hidden fails on the customer-code assertion;
     CO-L6-drop-silent fails on outcome and the 10% line.

3. Evidence kind (never mixed)
   - Fixture: 19 CO-* cases: four frozen (CO-L6 and CO-L4 from the saved reads of 2026-11-10 and 2026-11-06 with the
     count reads; CO-MS-S1g and CO-MS-S1a from older frozen reads with no count) and 15 constructed (marks, the 10%
     line both sides, a new code, SuperCat's own job, a clean run, and their wrong answers).
   - Real output: the live runner on the six clients' saved reads (2026-11-06 for L1 to L4; 2026-11-10 import-log
     reads for L5 and L6), with today's four count reads. Before: 12 findings. After: 16 outputs that fire: 4
     confirm-once questions (L1, L2, L4, L6) and 12 findings, every one in five parts. No new read beyond the four.
   - Graded: none. Built and run on saved real reads; not validated (no person has graded it).

4. Judgment and experience
   - Judgment: not asked. Kylor grades at the rerun (step 5).
   - Experience: client card designs (Kylor only): the confirm-once questions and the A1, CR1, OT6 cards; support:
     FS1's SuperCat-run feed, EL1, RV1, a change in a SuperCat-made file; run record: a marked pattern that holds.

5. Exceptions
   - The confirm-once questions on L1 and L2 are about files SuperCat's own jobs make from the client's system; the
     question still goes to the client (it is about their catalog), worded as "the inventory SuperCat loads for you".
     Whether that is right is Kylor's at grading.
   - Kylor's Stop 1 answer 2 (say on the card that only the codes in the lines the log shows can be seen) puts a
     can't-see sentence on a card, which LOCKED item 3 keeps off cards. Written as a fact ("These codes come from the 50
     lines the log names; the log doesn't list the codes of the other 32,540"); the charter lint passes. Kylor's later
     word is followed; noted here so a reviewer sees it.
   - Known limits rows 14 to 18 (two card shapes; the 50-line cap; counts by hand; EL1 and RV1 support-only; the
     MappedBillToCode advice from the KB). Row 5 narrowed.

6. State after this increment
   - Built: yes. Validated on real output: no. Accepted: no.

7. What's next
   - A fresh reviewer; then the graded rerun's reads (step 5) on Kylor's yes.
```

**Path:** step 5. Moved: confirm once (class M) and the five parts (class N) built and run on the six clients' saved reads; the four count reads; the every-load check in the live run and the release record; review round 1's two card fixes (one question per confirm-once card; the customers card's reason only for the customers it covers). Not touched: main, the orchestrator's files, the company repos, any org.
