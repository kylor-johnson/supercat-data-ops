# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-01, evening: 33 of 51 rows pass on 12-01b; the writer tracked like a Felix part; 18 rows wait on Kylor's yes)

1. **Date and title.** 2026-12-01, Mac mini. The cold reader now sees what the page shows (face plus Details) and must
   pass every gold row before a page is written (21 of 21). The 22-row run on Kylor's "do it all" (12-01a, cap 160k)
   lifted L1 to L9 to 32 of 35 and ran out at L10. Page 12-01b assembles the newest words per row: 33 of 51 pass.
   The writer now has a product record (field 9).
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged; on `do/sender-wording`,
   on main `d225d55`. Gates: rule output, golden set 533/533 plain and --strict, path gate, charter lint 0, client voice
   tests 18/18, FTP files, read guard, foundation, import account 0 failures.
3. **The frozen page.** None. Gold reference: private `gold_rows_src/rows_v2.py` (two edits 12-01; copy before at
   `rows_v2.before-2026-12-01.py`); its shape and hash in `evals/voice/reference_manifest.json`.
   **The page to read:** private `runs/import_account_2026-12-01b/import_account_2026-12-01b.html`.
4. **What he last said (2026-12-01).** "do it all, then produce a handoff for a fresh agent to take over. i want to
   also ensure this is all being tracked in a way that can be a legit product like felix down the road"; "keep
   downloaded is on" (iCloud dataops). Earlier: "what the fuck is going on here ... why has this taken 2+ hours" (the
   Mac mini's iCloud and Python problems took most of the session; keep machine fixes short and say so early).
5. **Next action (one).** Kylor reads 12-01b. Then, on his yes and at the cap he names (about 150k to 200k): one run
   for the 18 failing rows, `--voice-keep <runs>/import_account_2026-12-01b`, then `python3 -I
   rules/voice_scorecard.py <run folder> --note "..."`, then read the page before him. The 18: 3 picture rows from
   12-01a (L4's and L5's now fixed in `actions`; L2's Details contradict its face, a build fix in `voice_details`'
   input, not yet made), and 15 on L10 to L14 never rerun under the fixed reader. His marks on rows become gold-row
   edits and, from now on, the judge's calibration set (Felix WP03).
6. **LOCKED items it touched.** 57 (built to 57(c) and (e)); none new.
7. **The round's one review question.** Could each admin say what's wrong, where it comes from, what to do and who
   does it, the ten-year admin from the face, the technical admin with Details?
8. **Reads he allowed and run.** None against client orgs (saved 11-19 reads only). Company repos: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: 11-30v 518k, 11-30w 297k, the gold gate about 108k,
   12-01a 172k (cap 160k: the cap now stops a call that could cross it), 12-01b 0. Every run has a scorecard line in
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
11. **His open decisions.** The 18-row run and its cap; merge `do/sender-wording` (fold in is fine); L14's portal; freeze
    a page.
