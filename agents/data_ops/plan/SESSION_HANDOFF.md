# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-01, late night: Candidate 1 frozen (12-01c); Kylor marks it once on a sheet; the Felix doc read whole)

1. **Date and title.** 2026-12-01, Mac mini. The cold reader now sees what the page shows (face plus Details) and must
   pass every gold row before a page is written (21 of 21). The 22-row run on Kylor's "do it all" (12-01a, cap 160k)
   lifted L1 to L9 to 32 of 35 and ran out at L10. Page 12-01b assembled the newest words per row (33 of 51). On his
   "yes run the 18 rows, cap 200k", 12-01c: 191k, 35 of 51, L11 to L14 not reached.
   The writer now has a product record (field 9).
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged; on `do/sender-wording`,
   on main `d225d55`. Gates: rule output, golden set 533/533 plain and --strict, path gate, charter lint 0, client voice
   tests 18/18, FTP files, read guard, foundation, import account 0 failures.
3. **The frozen page.** Candidate 1 = run 12-01c, frozen 2026-12-01 to private `reports/candidate1_2026-12-01c/`
   (`SHA256SUMS` beside it; page sha256 starts `765cb1dcc2f4bbfd`). It predates commit af3a0106a (picture rows lead with
   sending SuperCat the pictures; L2's link Details), which belongs to Candidate 2. **The marking sheet:**
   `mark_candidate1_2026-12-01c.html` in that folder (51 rows, built by `rules/mark_sheet.py`). Gold reference: private
   `gold_rows_src/rows_v2.py` (G11 rewritten and G12 avoid line, 12-01, on Kylor's FTP call; copy before
   `rows_v2.before-ftp-2026-12-01.py`).
4. **What he last said (2026-12-01).** "yes freeze 12-01c and build the marking page"; picture rows: "Lead with send" (FTP site only in the upload-yourself choice and Details); on the Felix doc: "i need to move this forward, as it has kind of stood at the same round of edits for at least a week"; earlier "do it all, then produce a handoff for a fresh agent to take over. i want to
   also ensure this is all being tracked in a way that can be a legit product like felix down the road"; "keep
   downloaded is on" (iCloud dataops); "yes run the 18 rows, cap 200k"; "give me the handoff paste when it's done". Earlier: "what the fuck is going on here ... why has this taken 2+ hours" (the
   Mac mini's iCloud and Python problems took most of the session; keep machine fixes short and say so early).
5. **Next action (one).** Kylor marks Candidate 1 once on the sheet: per row Right / Clear / Right fix / Would send,
   pass or fail, a tag and one line on a fail; "Save marks file" downloads `marks_candidate1_2026-12-01c.json`. Then
   `python3 -I agents/data_ops/rules/mark_sheet.py --import ~/Downloads/marks_candidate1_2026-12-01c.json` (private
   `marks/`). Then, no model cost: score the cold reader and the judge against his marks (how many of his fails each
   catches), add a known-bad twin per gold row that the gate must fail, group his fails by tag into one bounded fix
   list = Candidate 2 (with af3a0106a). Retest only rows that failed or that the fixes touch; a row kind that fails
   twice falls back to code wording. Then fresh reads of two or three clients he hasn't seen, marked on the same sheet.
   The 16-row writer run is dropped (Kylor's yes, 12-01): no rewrite before his marks.
6. **LOCKED items it touched.** 57 (built to 57(c) and (e)); none new.
7. **The round's one review question.** Could each admin say what's wrong, where it comes from, what to do and who
   does it, the ten-year admin from the face, the technical admin with Details?
8. **Reads he allowed and run.** None against client orgs (saved 11-19 reads only). Company repos: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: 11-30v 518k, 11-30w 297k, the gold gate about 108k,
   12-01a 172k (cap 160k: the cap now stops a call that could cross it), 12-01b 0, 12-01c 191k (cap 200k). Every run has a scorecard line in
   `evals/voice/runs.jsonl`. Product record: `evals/EVIDENCE_2026-12-01_CLIENT_VOICE.md`, `plan/FELIX_PARTS_MAP.md`
   "Since 2026-11-30" (gaps in order: Kylor's row marks as the judge's calibration set; the scorecard into the release
   record; a stable read).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; our Felix
    copies predate the rebuild; on passing rows: quote rows offer two "leave it" choices, a single-order row says
    "Details lists each", L6 guesses an email ending on the face, L7's category row is judged against the "more
    pictures" gold row (`gold_kind`), L7's pictures row (passed) still offers the rename as its own choice.
    **Machine:** iCloud dataops is set to Keep Downloaded (Kylor, 12-01); the disk is 97% full. `check_this_mac.sh`
    counts dataless files and expects 12-01b and client voice 18/18. This Mac's python3 is 3.9.6 (NUL bytes fixed in
    code; watch for other 3.9 differences).
11. **His open decisions.** His marks on Candidate 1 (the sheet); merge `do/sender-wording` (fold in is fine); L14's portal.
    Decided 12-01: picture rows lead with send; freeze 12-01c; no 16-row run.
