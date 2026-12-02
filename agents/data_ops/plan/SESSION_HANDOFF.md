# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-02, night: Candidate 2 not finished; 482k of the 500k cap spent; reached L1 to L6)

1. **Date and title.** 2026-12-02, Mac mini. Kylor: "run a" (take the marks gate with its 5 disagreeing rows, build
   Candidate 2 under 500k). His yes is in private `marks/gate_accepted.json` (those 5 ids only).
2. **Where.** Branch `do/client-voice`, pushed, not merged. Tests: client voice 24/24, fixed wording 7/7, page gates
   PASS. Name scan: the same 6 ordinary-word hits as before this session.
3. **What happened.** Build tries 1 to 5 (214k) each stopped at the gold gate on a different row: the reader's new
   "say where" rule found real gaps (gold Details naming no column, a quotes step for 2 rows, the picture field), and
   every try re-read all 21 gold rows in one call, so rows that passed before failed on a fresh read. Fixed in code:
   gold rows keep a pass until their words change (`CACHE/gold_passed.json`); the judge takes 2 of 3 reads on a failing
   row. Try 6: gold passed, rows written for L1 to L6 (268k), cap reached before L7. 7 rows failed; fixed in code since
   (no model spend): a fixed row's Details no longer carry the build's old steps (they contradicted the face on 4 rows),
   plus one line saying what SuperCat does; the new-customer row says how to stop it; error emails say which files.
   Not fixed: L2's PO-number row (Details have no PO numbers: not in the saved reads); L4 descriptions (model-written).
   Pages of try 6: private `runs/import_account_2026-12-02c2/` (incomplete; not frozen; not for Kylor).
4. **Cost lesson.** Rows cost about 32k a client (cold reader 3 reads + judge), so 14 clients is about 450k alone;
   my estimate was low and the gold loop ate 214k. The changed Details touch every client, so nothing is cached.
5. **Full run (487k of 500k), then Kylor's "yes" to fixing in code and freezing for his marks.** Code fixes, every
   client, no model spend: picture rows never say "named by item code" against Details' names; picture Details say what
   each product needs ("needs X", "SuperCat renames X to Y", "no picture yet") once; Details put the short lines (folder,
   who does what, how to stop it recurring) before the lists, so a clipped read keeps them; Business Central "that
   should work" replaced. `rules/refresh_fixed.py` re-worded 12 fixed rows in the run and filled 2 unreached ones, each
   marked as words the checks haven't read; page gates pass. **Candidate 2 frozen:** private
   `reports/candidate2_2026-12-02c3/`; sheet `mark_candidate2_2026-12-02c3.html` (`--only-new`): 45 rows, 25 changed
   since he marked them, 20 not read; 27 carry a red line saying the checks failed them or haven't read them. 6 rows
   (L13 x4, L14 x2) have no words: model kinds the run didn't reach.
   **Next action:** Kylor marks the sheet and saves the file; `mark_sheet.py --import <file>`; his marks then
   calibrate the checks again (reader stricter than him? the red-line rows tell) before any more model spend.
6-7. Unchanged (LOCKED 57 note; the round's question: would Kylor send it on one read).
8. **Reads.** None.
9. **Tokens today.** Marks gate 221k (of 300k); Candidate 2 482k (of 500k).
10-11. Unchanged, plus field 5.
