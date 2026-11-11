# Evidence record: the readable follow-ups (main track step 5, the last preparation for the graded rerun)

Builder, 2026-11-11, branch `do/readable-followups` (from main `650d98598`). Task note `plan/tasks/READABLE_FOLLOWUPS.md`;
`plan/LOCKED.md` items 42 (Kylor's two calls) and 43 (his answers at Stop 1, relayed by the orchestrator; on main when
this branch is rebased). Stop 1: private `reports/readable_followups_stop1_2026-11-11.html`. Stop 2 before/after page:
private `reports/readable_followups_stop2_2026-11-11.html`. Pushed, not merged; not reviewed.

```
Skill: 1 to 5 (every client card and every finding on the six rerun clients); 2 (the confirm-once and test-order
marks); 8 (the next step behind each reply)
Increment: LOCKED 42 (no question about L1, L2, L4 inventory lines outside eCat; L5's empty files a client card naming
the sender); LOCKED 43 (one question and one reply from a fixed set on every client card; test orders their own held
question); items 3 to 13 of the task note
Branch / merge: do/readable-followups; not merged

1. What was built
   - CO1 v0.2 (rules/confirm_once.py): reads the context record's outside_catalog line (L1-K1, L2-K1, L4-K1, Kylor's
     LOCKED 42a): inventory lines outside the catalog are counted and quiet; a line naming a product that the latest
     products load refused (same run or the latest before) keeps a finding ("should have matched"); a SuperCat-made
     file's lines go to support, On SuperCat's side. A pattern no longer in the latest load is named "seen until <day>,
     not in the latest load" (item 3). The reply names every file it confirms, and the note says exactly which marks
     to write (item 6). No 10% promise for a file with no count (item 10). A finding's note names the question it holds
     (item 11). The codes card's reply is "This is expected" (LOCKED 43d).
   - EL1 v0.4 (rules/every_load.py): the null and empty files are a client card design when the context record names
     their sender with sources and that sender is on the client's side (L5-K2: server code, the deploy schedule,
     HelpScout 15294, the data map). An upload by hand under the same name: NOT CHECKED, note only (item 2).
   - RV1 v0.5: "At the source" from the data map; a SuperCat-made file says "On SuperCat's side" (item 4). The window
     and unknown field names cite their facts, so the first sentence survives the claim check on L5 and L6 (item 13).
   - CR1 v0.5: "Default price code can't be blank" is a known cause; every cause with its count; customers with two
     causes named with both; a fix-it-yourself step per cause; the reply asks which price level (item 5). The feed
     card's step 3 no longer repeats Reply "Done" (43c).
   - OT6 v0.7: the partial yes folded into the reply (43a); test orders are their own confirm-once question, held while
     another card is open, quiet for customers a test-order mark names, still asked for any other customer (43b).
     A1 v0.9 and OW1 v0.6: the "Can you ...?" cards gain Reply "Done" (43d); A1's partial yes folded in (43a).
   - common.finish: every client card's note names the next step for each reply it offers (REPLIES, the fixed set).
   - evals/charter_lint.py: one_question, a gate over every client card (one question outside quoted labels, one reply
     instruction, replies from the fixed set, each with its next step in the note, no ask worded as a statement)
     (item 7; KNOWN_LIMITS row 19 struck).
   - rules/context_record.py: known_pattern outside_catalog and empty_file_sender, intent test_customers; a confirm-once
     mark without a count is refused (item 10). context/L1, L2, L4 (K1), L5 (K2); SOURCES: LOCKED-42, CODE-X5-BUILD.
   - rules/run_live.py: the six clients by default (L5, L6 from their Nov 10 reads); --saved-only refuses to start with
     a database driver or MCP client loaded and blocks every socket; same bytes as the plain runner (item 8). The
     command is in plan/REVIEW_PROMPT.md check 4.
   - evals/extract/followups_freeze.py (five frozen fixtures from the saved reads, codes swapped for stand-ins),
     followups_build.py (the golden set, rerun-safe from the v0.45 history copy).

2. Hard gates (tests)
   - Suites: rule output 155/155 (27 soft missed, 0 now caught, 14 no rule); golden set 394/394 plain and --strict
     (v0.46); claim check 286 outputs, 3044 parts, 0 dropped, 0 cards failed; charter lint PASS, 0 hits, with the
     one_question gate (client_card_without_note 0, was 2); read guard 28 reads, 57 refusals, 7 opposites; context
     test 32 refusals (was 23); live-run test 11 checks plus --saved-only same bytes and no connection; foundation 70
     claim cases (was 66); harden, outputs, ledger and path gate PASS.
   - Name scan --all: 640 files, 0 hits (one run first hit two two-letter variable names equal to a shortname; renamed
     before any commit). Every commit message scanned.
   - Wrong answers: 195 of the 197 on main fail on exactly the assertions they failed on at v0.45 (script over the
     factory runner's --json). Two changed on purpose with their pass case's assertions: LOAD-null-as-clean (class P,
     N) and CO-L4-every-run (class O); both still trip. Each of the 15 new wrong answers fails only on its own
     assertion. Two checked by hand: CO-L2-should-quiet fails only on the missing "5 inventory lines name products the
     products file turned away"; BC-DO-06-tests-asks-again fails on outcome and the banned "These are tests".
   - Saved answers changed: 41 cases, each logged before and after in evals/REGROUND_CHANGES.md ("Readable follow-ups,
     2026-11-11"): class O 2, P and N 2, M and 43 4, N and 43 2, 43 31. New cases: 27.

3. Evidence kind (never mixed)
   - Fixture: CO-L1, CO-L2, CO-L6-window, RV1-L5, RV1-L6 frozen from the saved reads of 2026-11-06 and 2026-11-10
     (codes swapped); BC-DO-11-feed-split, BC-DO-06-tests(-quiet, -other) and CO-L6-drop-held constructed.
   - Real output: the live runner on the six clients' saved reads (no new read). Before: 9 client cards (CO1 on L1, L2,
     L4 and L6; A1 on L1 and L2; CR1 on L2; OT6 on L2 and L3). After: 7 (CO1 on L6; A1 on L1 and L2; CR1 on L2; OT6 on
     L2 and L3; EL1 on L5), each passing the one-question rule. L2's and L4's CO1 output is support "On SuperCat's
     side"; L1's is a run-record line. RV1 keeps its first sentence on L5 and L6.
   - Graded: none. Built and run on saved real reads; not validated (no person has graded it).

4. Judgment and experience
   - Judgment: not asked. Kylor grades at the rerun (step 5).
   - Experience: client card designs only Kylor reads (the seven above); support notes (CO1 on L2 and L4, RV1, EL1's
     proof); run-record lines (CO1 on L1, L3, L5).

5. Exceptions
   - The test-order card reads "We left 2 orders for Test Store A and Test Store B off your Orders list: they look like
     test orders." Kylor's wording had "because"; "because" is a banned cause word on client cards
     (rules/banned_claims.json), so the colon carries it.
   - L1's and L5's "seen until" lines are on the run-record line, not a support note: a clean run gets no note (LOCKED
     2 and 16), and the run-record line is the output both readers see.
   - The sender of L5's products files is named by elimination from server code plus a ticket and the data map; an
     upload by hand can't be ruled out from the log (KNOWN_LIMITS row 13), and the note says so.
   - Two hand-made client cards (MS-S2a, MS-S5b) had no support note; each now has one, with its next-step line and a
     not-checked line ("no rule writes it yet").

6. State after this increment
   - Built: yes. Validated on real output: no. Accepted: no.

7. What's next
   - A fresh reviewer (plan/REVIEW_PROMPT.md); then the graded rerun's reads (step 5) on Kylor's yes.
```

Path: step 5. Moved: the follow-ups built (LOCKED 42 and 43, items 3 to 13). Not touched: main, the company repos,
any org, any client.
