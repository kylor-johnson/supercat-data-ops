# Task note: the graded rerun on six clients (main track step 5, the reads and the grading)

**Status (2026-11-13): Done: squash-merged `877a96f6f` (LOCKED 50).** History, not orders.

Written 2026-11-11 by the orchestrator. Not started. **No read runs until Kylor says yes to the read list below.**
It follows the follow-ups (merged `f58df36a4`, `plan/reviews/do-readable-followups_round1.md`).

Why: nothing the agent writes has been read by a person on fresh data. Felix's rule is that a skill counts only once
it has run on real output and a person has read it. This step makes that true for Skills 1 to 5 on six clients, and
every "wrong" or "useless" Kylor finds becomes a case or a sorted note.

Branch `do/rerun`, in its own worktree. Read `CHARTER.md`, `plan/LOCKED.md` (items 3, 5, 7, 8, 9, 26 to 43),
`READ_FIRST.md`, `PATH.md` section 3, `plan/GRADING_RUBRIC.md`, `plan/KNOWN_LIMITS.md`, this note,
`plan/tasks/LIVE_RUN.md` (the first live run: how reads were bound, saved and receipted), `rules/run_live.py`,
`rules/read_guard.py`, `rules/loaded_count_reads.py`, `context/L1.json` to `L6.json`, and the review above.

**Serves** (`PATH.md` section 4)
- Path step: LOCKED item 30 step 5 (rerun live on six clients; Kylor grades).
- Skill or job: Skills 1 to 5, every check in `rules/run_live.py` (eleven), on six clients.
- Harness gap: evaluate on real output (Felix's loop step 3: the judgment step, `plan/GRADING_RUBRIC.md`); observe (one run record per client, dated, with its commit).
- Wedge: 06 catalog QA and governance; 05 change propagation; 08 order integrity.
- Board case or account: the six rerun clients (L1 to L6); L1's silent import outage (the Nov 6 board gate case, F32 = L1); KNOWN_LIMITS row 11 (L1's 2 orders).

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| One run record per client, a line per load and per order run | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes for every finding, NOT CHECKED line and confirm-once state | support | "Support doesn't have to dig" (Four results) |
| Client cards (the seven expected, or what the fresh reads give) | a client card as a design only Kylor reads | "Every client card goes through Kylor; none goes to a client" |
| The grading page: each output as its reader sees it, five parts, proof underneath, the rubric under each | private page (Kylor) | "Private page: Kylor and the support lead" |
| Kylor's grades, and the cases and notes made from them | sessions; run record (the `rubric` field) | "a 'no' or 'don't send' ... becomes a trip case" (`plan/GRADING_RUBRIC.md`) |

## 1. First, before any read (from the follow-ups review, round 1)

Each would put a false line on an output Kylor grades, so it goes first. Edit class **N** where a saved answer changes.
1. Support notes and L1's run-record line still say "the client's answer to the question settles it" or "a question
   is still asked" where LOCKED 42(a) removed the question (L1's run-record line; L2's and L4's notes). Done when: no
   output says a question is asked where none is; a wrong answer that keeps the old line trips.
2. The held test-order question is released when the open orders clear, but its note says "once this one is
   answered". Done when: the note says what releases it.
3. The source line for the X5 importer names line 350; the header is written at line 394 (the X5
   importer's file, its name private; `9a42cee9c`). Done when: the source names line 394.

May wait (put in `plan/KNOWN_LIMITS.md` with the review's evidence, not fixed here): the one-question lint misses a
second ask worded "Please send us…", "Write back with…", "We need to know whether…", and two unrelated replies in one
sentence. No card does this today.

## 2. The reads (Kylor's yes needed, once, for this exact list)

Every read: SELECT only, one org, through `rules/read_guard.py`, each check's own `LIVE_SQL` and window ending the day
it runs, saved privately under `$DATAOPS_RAW/live_<date>/rerun/<read>_<org id>.json` with its receipt on top. A read
that fails or times out is NOT CHECKED, said so, and never retried in a wider form. Org ids are known (private key);
no lookup read is needed.

| Read | What it gives | Clients |
|---|---|---|
| `ledger_counts` | every import event in the window, counts per file | all six |
| `ledger_text` | the import log's words per file block (refused lines, warnings) | all six |
| `cr1_count` | customers and how many a load left out | all six |
| `px1_files`, `px1_context` | picture files and the products they belong to | all six |
| `recipients` | how many people receive the order and error emails (a count only) | all six |
| `ot6_sent` | orders the iPad sent that SuperCat didn't save | all six |
| `l4_held` | orders held back from the ERP | all six |
| `a1_orders`, `a1_failed`, `a1_waiting` | orders sent to the ERP, failed, or waiting | L1 to L5 (the clients with an order export; L6 has none, L6-M5) |
| `ow1_collections` | inventory files taking turns | where the data map shows two inventory files (Stop 1 names them) |
| inventory loaded (`INVENTORY_LOADED_SQL`) | active products with stock | L1, L4, L6 (LOCKED 41(c)) |
| sales loaded (`SALES_LOADED_SQL`) | sales lines that loaded, for which customers | L6 (LOCKED 41(c)) |

**Ceiling: 76 reads** (12 kinds on six clients, at most 72, plus 4 counts); Stop 1 lists the exact reads per client,
and any that a client's context record shows doesn't apply comes off the list with the line that says so. Going past
76 needs Kylor's yes again.

## 3. The run and the grading page

- Run `rules/run_live.py` on the fresh reads: one run record per client, its commit, its reads (rows against LIMIT,
  dates covered) and its "N of M checked".
- The grading page, private (`~/scratch/dataops/private/reports/rerun_grading_<date>.html`), real names allowed:
  - **one section per client**, run-record line first, then each client card, then each support note;
  - each client card **as the client would read it**: headline, the five parts (what happened; what it means for
    you; fix it yourself; or approve and we fix it; at the source or on SuperCat's side), its one question and reply;
  - the **proof underneath**, folded: the per-load lines, the counts, the reads with their receipts, what wasn't
    checked;
  - the five rubric questions under every output (`rules/rubric.json`), to fill in;
  - a top table: per client, cards, notes, NOT CHECKED lines, and what changed since the Nov 6 and Nov 10 reads.
- Kylor grades from the page. His grades go into each run record's `rubric` field and a private grades file, in his
  words.

## 4. After the grades

Per `plan/GRADING_RUBRIC.md`: every "no" or "don't send" becomes a trip case; every change named under question 5 is
checked against the read before the card changes; anything wrong under question 3 is a fix-now. A saved answer
changed from a grade is logged with Kylor's words quoted, class **"grading"**. The rest is sorted into the next step
(step 6, the orders skill) or `plan/KNOWN_LIMITS.md`.

## 5. Stops and bounds

- **Stop 1** (no reads yet): section 1 built; the exact read list per client, with any that don't apply and why; the
  grading page built on the saved Nov 6 and Nov 10 reads as a dry run, so Kylor sees the shape before fresh data.
- **Stop 2** (after Kylor's yes and the reads): the reads with receipts, count against the ceiling; the run records;
  the grading page on fresh reads; every suite. Kylor grades; then a fresh reviewer.
- **Done when:** every output on the six is graded by Kylor; every "wrong" or "useless" is a case or a sorted note;
  the evidence record says which skills now have real output a person read (validated on real output, LOCKED 5 and
  7), and none is called accepted; suites pass; a reviewer stamps.
- Read-only; nothing to any client; no alert channel; nothing written to an org; never touch the company repos. Real
  names only on the private page; name scan `--all` (not piped) and every commit message. End every report with
  "Path: step 5. Moved: … Not touched: …".
