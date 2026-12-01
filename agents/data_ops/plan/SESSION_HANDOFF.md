# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-11-30, night: the writer built; two runs; 29 of 51 rows pass; at Kylor's extra budget)

1. **Date and title.** 2026-11-30, night. A fresh orchestrator reviewed the gold rows and the Felix read (fixes in
   `plan/tasks/CLIENT_VOICE.md`, "Review of the gold rows"), then built the writer, the code checks, the two-admin
   cold reader and the six measures (`rules/client_voice.py`, `--voice`), and ran all 14 pages once.
2. **Where.** Branch `do/client-voice`, on `do/sender-wording`, on main `d225d55`. Gates: rule output and charter
   lint pass, golden set 533/533, path gate pass, client voice tests 14/14, import account test pass.
3. **The frozen page.** None. Reference: private `runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html` (source
   `private/gold_rows_src/rows_v2.py`, six fixes today). Pages: private `runs/import_account_2026-11-30w/` (current; 11-30v is the first run).
4. **What he last said (2026-11-30/12-01).** "do it" to the rerun of failed rows (about 200k to 250k); then the move
   to the Mac mini. He has not read 11-30w yet.
5. **Next action (one).** Kylor reads `runs/import_account_2026-11-30w/import_account_2026-11-30w.html` (29 of 51
   rows pass; red rows failed a check; L10 to L14 are first-run words). His marks become gold-row edits and writer
   rules. Then, on his yes: one run for the 22 rows left (L10 to L14 and the 6 failures), about 150k.
   **Before that run (orchestrator review, 12-01):** the 22 rows are not random. 9 are "Products without a picture",
   2 are empty choice lists, 1 is the warehouse field: the same kinds whose gold rows the cold reader fails (18 of 21
   gold rows pass; the 3 that don't are pictures, empty choice lists and warehouse groups). Rerunning without fixing
   those three gold rows (or the reader's view of them) will likely spend the 150k and fail the same rows. So: his
   read, then fix those three gold rows, then rerun.
6. **LOCKED items it touched.** 57 (built to it); none new.
7. **The round's one review question.** Unchanged: could each admin say what's wrong, where it comes from, what to do
   and who does it, from each row's face?
8. **Reads he allowed and run.** None against client orgs. supercat_server and agent-factory: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: first run 518k (incl. one calibration call), rerun 297k
   (Kylor's yes to about 200k to 250k; it reached the cap). The orchestrator's own context is outside these.
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads;
    `check_this_mac.sh` takes over two minutes (it finished, all OK, on 11-30); our Felix copies predate the rebuild.
    **Machine (2026-12-01):** work moves to the Mac mini. Steps: private iCloud `dataops/MAC_MINI_HANDOFF.md`;
    `check_this_mac.sh` now expects this branch at 9fa0cbe or later.
11. **His open decisions.** The rerun above; merge `do/sender-wording` (fold in is fine); L14's portal; the old red-team
    rerun (the cold reader covers it).
