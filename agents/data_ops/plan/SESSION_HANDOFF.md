# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-01: the reader's view fixed and gated; 21 of 21 gold rows pass; waiting on Kylor's read)

1. **Date and title.** 2026-12-01, on the Mac mini. The orchestrator read all 51 rows of 11-30w, found most of the 22
   failures came from the cold reader's view (face only, while Details holds the item list and exact folder by
   design), gave the reader the page's Details and conventions, and added a gate: the reader must pass every gold row
   before any page is written. Two gold rows fixed. 21 of 21 gold rows pass. No page run.
2. **Where.** Branch `do/client-voice` (this commit), on `do/sender-wording`, on main `d225d55`. Gates: rule output,
   golden set 533/533, path gate, charter lint, client voice tests 16/16, FTP files test (one new case), import account
   test (L12 failed on this Mac: NUL bytes in its sales file broke Python 3.9's csv reader and read as an empty file;
   fixed in `ftp_files.py` for every Python).
3. **The frozen page.** None. Gold reference: private `gold_rows_src/rows_v2.py` (two edits today; copy before at
   `rows_v2.before-2026-12-01.py`). Current pages: private `runs/import_account_2026-11-30w/` (unchanged).
4. **What he last said.** Nov 30: "do it" to the rerun of failed rows; then the move to the Mac mini. He has not read
   11-30w yet.
5. **Next action (one).** Kylor reads `runs/import_account_2026-11-30w/import_account_2026-11-30w.html`. His marks
   become gold-row edits and writer rules, generator-wide. Then, on his yes: one `--voice` run with
   `--voice-keep runs/import_account_2026-11-30w` and `DATAOPS_VOICE_CAP` at the figure he approves (about 150k), for
   the 22 rows. If his marks edit gold rows, `--calibrate` runs again first (about 35k a run).
6. **LOCKED items it touched.** 57 (built to 57(e): the technical admin reads Details); none new.
7. **The round's one review question.** Unchanged: could each admin say what's wrong, where it comes from, what to do
   and who does it, from each row (the ten-year admin from the face, the technical admin with Details)?
8. **Reads he allowed and run.** None against client orgs. supercat_server and agent-factory: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: first run 518k, rerun 297k, today's gold-row reader gate
   about 108k in three runs (`runs/voice_calibration_log.jsonl`).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; our Felix
    copies predate the rebuild. **Machine:** the disk is 97% full and Optimize Mac Storage is on, so iCloud evicts
    files from `dataops/` (about 2,400 placeholders after two forced downloads); `check_this_mac.sh` now counts
    dataless files (the `.icloud` test found none). Fix:
    "Keep Downloaded" on the iCloud `dataops` folder (1.2 GB), or free disk. Faults on passing rows for his read:
    `plan/tasks/CLIENT_VOICE.md`, "The reader's view fixed".
11. **His open decisions.** The 22-row run above; "Keep Downloaded" on dataops; merge `do/sender-wording` (fold in is
    fine); L14's portal; freeze a page.
