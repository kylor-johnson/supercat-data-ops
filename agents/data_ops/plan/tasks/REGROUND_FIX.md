# Task note: fix the drift, then set the path toward the charter (re-grounding Part B)

Written 2026-11-05 (late) by the fifth orchestrator after Kylor read the re-grounding Stop 1 page and said "figure it
out". Part A (the audit) is done. Its evidence is on the private page
`~/scratch/dataops/private/reports/reground_2026-11-06.html`. The decisions are fenced in `plan/LOCKED.md`: build to
them, don't reopen them. This note replaces `REGROUND.md` section 5. The rest of `REGROUND.md` is background.

**Serves** (`PATH.md` section 4)
- Path step: the whole path (0 to 6); it rewrites step 3 around skills and unpauses it.
- Skill or job: all 11 skills in `plan/SKILLS.md`; first the outputs of Skills 1 to 5 (run record, support note).
- Harness gap: the run record as a tested output; Felix's loop per skill (evidence record, three states, judgment and experience evaluation); the two loop checks.
- Wedge: all four (01, 05, 06, 08) and the north star.
- Board case or account: the board's five, scored honestly (1 caught, 1 partly, 0 can't-see lines built), and every account in the golden set.

**Who reads it** (the new block, `plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Golden-set expectations, run-record lines | run record (Kylor, support) | "Every load in the period has a line" |
| Support notes in the golden set | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| Client cards in the golden set | Kylor only, as designs | "Every client card goes through Kylor; none goes to a client" |
| Docs, path, prompts | sessions | "Every check answers to this page" |

## 0. Audit first (an hour, not a project)

Re-verify the Stop 1 page in the repo before building. Don't trust the summary. Check:
- the case counts: 14 clean-run client cards, 7 wrong-answer partners, 48 "All good", 6 can't-see on cards,
  24 with no reader;
- that `run_record()` is called only by `rules/run_order_truth.py`;
- the doc quotes.

If a number is off, use the right one and say so at the stop. If something on the page is wrong enough to change a
locked decision, stop and tell Kylor in plain words. Otherwise build.

## 1. Build (branch `do/reground`, one commit per item, suites green after each)

1. **Loop checks first, so they guard the rest.**
   - `plan/check_path.py` also requires the "Who reads it" block (every task note, this one included).
   - Add the charter lint (`evals/charter_lint.py` or inside `rules/run_rules.py`, whichever the suites already call)
     with `plan/LOCKED.md` item 8's five failures. It starts by recording each hit as a miss (soft) and listing them,
     then becomes a gate once the hits reach zero in item 3 below.
   - Add both to `~/scratch/dataops/bin/check_this_mac.sh` with their expected numbers.
2. **The run record becomes the product.**
   - Every runner writes it (`run_live.py` too).
   - It has one line per load and per order run, clean or not, built on the load ledger's per-load line.
   - The golden set can assert a case's run-record line (a new turn field, say `run_record_line`).
   - A clean run's expected output is that line and nothing else.
   - The support note becomes a required part whenever there is something to explain, with a required not-checked
     part inside it. Card `note: required` changes in `checks/*/check.yml`.
   - Keep `facts.py`, `claim_check.py` and the release record consistent; regenerate the release record.
3. **Reclassify the golden set** under `LOCKED.md` item 9's classes only. Log every edit in
   `evals/REGROUND_CHANGES.md` (case, class, before, after). Copy the old set to `evals/history/` first. Every wrong
   answer must still trip.
   - Re-score `evals/BASELINE_v3.md` (or write v4) with three columns: caught, says what it can't see, not built.
   - Label every result as fixture or real output.
   - The charter lint must reach zero and turn into a gate.
4. **Docs, per section 1 of the Stop 1 page.**
   - Move to `plan/history/`, each with one line saying what replaced it: `OVERVIEW.md`, `CONTRACT.md` (carry any rule
     the charter lacks into `CHARTER.md`'s Never list only with Kylor's yes; otherwise list it at the stop),
     `plan/DATA_HEALTH_POV.md`, `plan/NEXT_SESSION_PROMPT.md`, `plan/BEHAVIOR_CONTRACTS.md`, `plan/FIX_QUEUE.md`,
     the done task notes.
   - Rewrite: `AGENTS.md` (repo rules plus pointers only), `README.md`, `CONTEXT.md`'s read order, `plan/README.md`,
     `plan/REVIEW_PROMPT.md` (charter and `LOCKED.md` first; fail a stop on any `LOCKED.md` item 8 breach), and
     `plan/ORCHESTRATOR_PROMPT.md` (under 120 lines, goal before state).
   - Cut `plan/SESSION_HANDOFF.md` to "Current state" and move the rest to history.
   - Make three edits to `plan/SKILLS.md`:
     - section 4: not-checked lines go in the support note;
     - every skill's "Card and note": a clean run is a run-record line;
     - section 5: the alert channel is "built last, after hardening".
   - One line each in `POSITION.md` (evidence Kylor reads, not "cards admins act on") and `rules/RULES.md`:150.
   - **New `READ_FIRST.md`** (a page or less): who reads what, the two NOWs, the bounds, the evidence rule, "history is
     not orders".
   - `CLAUDE.md` loads `CHARTER.md`, `PATH.md` and `READ_FIRST.md`. `plan/LOCKED.md` is linked from `READ_FIRST.md`.
5. **Rewrite `PATH.md` section 3 around skills.**
   - One row per skill: stage; Felix state (built, validated on real output, accepted) with its evidence; the
     harness pieces it needs; its next item.
   - Fix queue rows go into their skills.
   - One **NOW** for the main track; the second track is named as next, not NOW (the gate allows one NOW).
   - Remove the STOP banner.
   - Add the evidence-record template (`plan/EVIDENCE_TEMPLATE.md`: what was built, which tests, fixture vs real
     output vs graded, exceptions, what's next). It follows Felix's Friday package, cut to our parts.
6. **Re-write the rows 6+5 task note** (`plan/tasks/NOT_CHECKED.md`) from `LOCKED.md` item 10 as the main track's
   next worker task. Use the worker's page `reports/not_checked_2026-11-05.html` as input (the failed-try SQL, the
   quantifier rule, the NetSuite email finding, the banned list). Don't start the worker.

## 2. The path after this merges (what `PATH.md` section 3 should say; adjust only with evidence)

Main track, in order. Each step ends with an evidence record, and nothing is "validated" until it ran on live data.
1. **Support notes and run records for Skills 1 to 5** (the re-planned rows 6+5 plus row 9):
   - the required not-checked lines;
   - the quantifier rule;
   - Tempaper's failed tries;
   - the banned names.

   This serves charter result 3 (support doesn't dig).
2. **The intent record** (row 4, with row 8): who marked a change intended, when, and the source. It serves Skills 1
   and 2 and the charter's "whether each change looks intended".
3. **The health record** (row 11, with rows 10 and 13): each feed's rhythm. It serves Skill 3.
4. **The rest of the today skills' misses:** the inventory false alert (row 3), pictures (row 7), the wrong-org
   guard (adopted read-only), dead filter chips, the deleted price level.
5. **Validate on real output.**
   - Run Skills 1 to 5 by hand on live data, read-only, one org per read, through the read guard.
   - Run records and support notes go on a private page.
   - This is when to ask Kylor about his parked weekly run, and to offer him grading (`plan/GRADING_RUBRIC.md`, aimed at
     notes).
   - Every "wrong" or "useless" becomes a test.
   - Only then is a skill "validated on real output".
6. **Path step 4:** the charter's bar as launch checks; the engineering drafts handed over when Kylor says. The
   client alert channel stays last.

Second track, after step 1 merges: Skill 10, then Skill 6, one worker at a time (`LOCKED.md` item 11).

Orchestrator, alongside the main track: the private engineering ticket drafts (`LOCKED.md` item 12), at
`~/scratch/dataops/private/reports/eng_tickets_draft_<date>.md`.

## 3. Stop (one, at the end)

- Built and pushed on `do/reground`, **not merged**.
- A private page `~/scratch/dataops/private/reports/reground_fix_<date>.html` (opened in Chrome) showing:
  - what moved and the suite numbers before and after;
  - every golden-set edit by class, with the log;
  - the lint going from N hits to 0;
  - the new path table;
  - anything from section 0 that differed from the Stop 1 page.
- A report of 5 lines or fewer, verdict first, plain words, no codes. Then a fresh reviewer session from the
  rewritten `plan/REVIEW_PROMPT.md`.
- After its stamp, the orchestrator merges, removes the worktree and updates the Mac check's expected numbers. It
  also writes the next task note's paste. The note itself is already written in item 6.

## 4. Bounds

- No live reads needed; read-only everywhere else.
- Never touch the company repos (`git show` only).
- No client contact; no pricing.
- No subagents or workflows without stating the cost and getting Kylor's yes.
- Talk to Kylor in plain words, verdict first, with names inline and no internal codes. End every report with "Path: …
  Moved: … Not touched: …".
