# Fresh reads, then the orchestrator marks every row before Kylor does

Kylor, 2026-12-02 night: "i need to get out of these endless, timely loops." Three rounds of row marks (Candidates 1 to
3) each found real faults, but he was the one finding them, on pages built from November 19 reads (two of his notes
were rows the client had already fixed). This step ends that loop: the data is fresh, the orchestrator applies every
rule he has given and checks every row against live data first, and Kylor reads whole client pages, not rows.

**Serves**
- North star stage: 1.0 Identify, its lead output: one page per client that reads "as is" to a client admin.
- Path step: 5b, the per-client import account (LOCKED 49); its "done when": Kylor has read the pages (LOCKED 55).
- Skill or job: Skill 1 (account for every load) as the frame; Skills 2 to 5 as rows.
- Harness gap: a reviewer that applies Kylor's rules before he reads (today he is the only one who catches faults).
- Wedge: 06 catalog QA and governance; 08 order integrity.
- Board case or account: the fourteen clients L1 to L14.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The per-client import account pages, rebuilt on fresh reads | kylor | "Every client card goes through Kylor; none goes to a client" |
| The self-review sheet with real names (each row, each rule, pass or fail) | private page | "Private page: Kylor and the support lead" |
| The live reads saved privately | support | "Support doesn't have to dig" (Four results) |

## The steps, in order (each has a done-when; don't skip one)

1. **Fresh reads.** `rules/import_account_reads.py --bind-dir <private dir> --batch live` binds the reads; run each
   through the Postgres MCP by hand, one org at a time, SELECT only, with a LIMIT; save them privately under
   `~/scratch/dataops/private/raw/live_<today>/`. No model tokens. Done when every client's reads are saved, or each
   missing one is named NOT CHECKED.
2. **Rebuild as Candidate 5** with `rules/import_account.py --live <that folder> ... --voice-offline --voice-keep <c4 run>`
   then `rules/refresh_fixed.py`. Fixed-wording rows (43 of them) cost nothing. If any row would need the model, state
   the token count and get Kylor's yes first; never set a cap above the number he gives.
3. **Self-review every row** against the rules below and against live data (one live read per doubtful claim, as on
   12-02: warehouse groups, quotes taken, option groups in use). Every failure is fixed in code for every client
   (`fixed_wording.py`, `patterns.FACE_BANNED`, a test in `test_fixed_wording.py`), never one row by hand. Write the
   private self-review sheet: row, rule, pass or fail, what was fixed. Done when every row passes or is named with why
   it can't yet.
4. **Kylor reads whole pages,** one per client, and answers one question per page: "would I send this page as it is?"
   His notes go through step 3's loop. Rows he passes become gold rows (private `gold_rows_src/make_v3.py`).
5. **After a run of pages he'd send as they are,** step 6 on `PATH.md`: the page on a schedule with an off switch.

## Kylor's rules for a row (every note from Candidates 1 to 3; check each row against each)

1. **The head says what is broken and why,** in one sentence: "Infor turned down the $X order for Y (date) because
   customer Z has no ship-to 1 in Infor." Never bury the cause in line two (12-02, Candidate 3).
2. **The second line is only the so-what** (no record in the ERP; reps can't find or order it; the iPad shows nothing).
3. **The fix says who acts (your team or SuperCat) and exactly where to click**, with the Admin Console path.
4. **The fix follows where the file comes from:** from their system, fix it there; by hand, correct the file and upload
   again (a re-sent old file brings the old value back); on a schedule, say when the change arrives.
5. **No word an admin would ask about:** no "product list" (say products file), "options list" (say option group),
   "catalog system", "your ERP", "story" (say long description), "didn't go in", internal names. The full list is
   `patterns.FACE_BANNED` and `client_voice.NEVER`.
6. **Show the real value** (the bad email, the address over 60 characters, what reps see and miss) and, when customers
   differ, what each one is missing.
7. **Answer the question the data can answer** instead of asking the client (quotes: count what the ERP already took;
   order type: say confirmed or quote).
8. **Check every claim against live data before it reaches him.** He looked at the wrong screen once (Distribution
   Center, not the order field); when he pushes back, verify, then push back with the evidence if the row is right.
9. **Never guess a cause.** If eCat doesn't record why, say so plainly and give the fix (a new picture, a resend).
10. **Short and plain.** The choices are short; "No change" ends "Stop flagging it/them."

## Where everything is

- Code: `rules/fixed_wording.py` (every fixed row), `rules/client_voice.py`, `rules/patterns.py`, `rules/refresh_fixed.py`,
  `rules/mark_sheet.py` (sheets and `--import` of his marks), `rules/import_account.py` (the build).
- Private (iCloud, never in the repo): his marks `marks/candidate{1,2,3}_*.json`; Candidate 4
  `reports/candidate4_2026-12-02c5/`; runs `runs/import_account_2026-12-02c5/`; gold rows `gold_rows_src/`.
- History of the three rounds: `tasks/CLIENT_VOICE.md`, last three sections; `plan/SESSION_HANDOFF.md`.
