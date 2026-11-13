# Task note: plain output in three parts (main track step 5, before Kylor grades again)

**Status (2026-11-13): Done: squash-merged `877a96f6f` (LOCKED 50).** History, not orders.

Written 2026-11-11 by the orchestrator. Not started. It follows Kylor's grades on the rerun page (LOCKED 45): 16 of 23
graded, all 16 "don't send" because only he and the agent could read them. **No new reads**: the rerun's saved reads
(`raw/live_2026-11-11/rerun/`, 61 saved, 2 NOT CHECKED) are the data.

Branch `do/rerun` (continue on it, in its worktree `~/repos/supercat-data-ops-rerun`; rebase onto main first). Read
`CHARTER.md` ("Who reads what, and how it sounds"), `plan/LOCKED.md` items 8, 39 to 45 (45 wins over 40 on cards),
`READ_FIRST.md`, `COMMUNICATION.md` (the word list and shape; it wins on wording), this note, `plan/tasks/RERUN.md`, `plan/GRADING_RUBRIC.md`, `evals/EVIDENCE_2026-11-11_RERUN.md`,
`rules/templates.json`, `rules/grading_page.py`, `evals/charter_lint.py`, `rules/rubric.json`, and Kylor's grades in
the private file `~/scratch/dataops/private/reports/rerun_grades_2026-11-11.md` (his words; item 1 is the full one).

**Serves**
- Path step: LOCKED 30 step 5 (the graded rerun): Kylor can't grade what he can't read.
- Skill or job: Skills 1 to 5, every client card and support note they write.
- Harness gap: presentation (the three parts, the plain-words gate) and evaluation (correctness verified before the
  judgment step, so Kylor judges only whether it reads and whether to send).
- Wedge: 06 catalog QA and governance; 05 change propagation; 08 order integrity.
- Board case or account: the six rerun clients.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Client cards in three parts | a client card as a design only Kylor reads | "Every client card goes through Kylor; none goes to a client" |
| Support notes in three parts, plus what couldn't be checked | support | "Support doesn't have to dig" (Four results) |
| The plain-words gate over cards and notes | sessions | "Verdict first, in plain words" (Who reads what, and how it sounds) |
| Kylor's grading page: three questions, a checked mark per output | private page (Kylor) | "Private page: Kylor and the support lead" |

## 1. What to build

1. **Client cards in three parts (LOCKED 45(a)):** what is wrong; why it matters (said for this finding: what the
   client loses, e.g. "your reps can't see this customer on the iPad, so they can't write orders for it"); how to fix
   it (their steps, or the one reply from LOCKED 43 and what we then do). The headline says what is wrong and what it
   costs, in one line. No "What we checked" on the card; it goes in the support note and the proof. A card that can't
   say why it matters becomes support only (say which, at Stop 1).
2. **Support notes in the same three parts, written for support (45(b)),** then one plain line on what couldn't be
   checked. No internal vocabulary; sources, ids, receipts and counts go in the fold.
3. **The plain-words gate:** extend `evals/charter_lint.py` over every card **and** every support note: no check
   names or ids, no context-record ids (`L1-D1` and the like), no "Verified" or "Inferred", no "evaluated N of M", no
   "finding", "for review", "sorted by the ... check", no column or field names a client admin wouldn't know unless
   the step tells them where to find it. Each of Kylor's 16 "don't send" outputs, as it read on his page, is a wrong
   answer that trips the gate (LOCKED 45(d)).
4. **Kylor's page asks three questions** (45(c)): would the reader understand it and know what to do; send or don't
   send; what would you change. Update `rules/rubric.json` and the page. Each output shows a "checked" mark that the
   verifier sets, never the builder.
5. **Kylor's item 1 idea, not built here:** for a line that names an item eCat doesn't have, did that item used to be
   a product (an earlier products file, or a removed product)? It needs a read, so it goes to the next step's list
   with the read named. Until then, L1's related-item line is support only unless a why-it-matters can be said from
   what is already read.

## 2. Stops

- **Stop 1 (no grading by Kylor):** three outputs rewritten, before and after as the reader sees them: L1's
  related-item card (or why it is now support only), L5's empty-files card, and L1's missed-loads support note. Plus
  the list of every card that becomes support only. Report in 5 lines; the orchestrator judges them against
  `COMMUNICATION.md` (LOCKED 46(c)); Kylor isn't asked.
- **Stop 2:** every card and note rewritten on the rerun's saved reads; the gate passes; every suite; the page rebuilt
  to three questions. Then a **fresh verifier session** re-derives every number, name, date, cause and step from the
  saved reads and server code and sets the checked marks. Only then does Kylor grade.
- Edit class **45** for every changed saved answer, logged before and after. Read-only; no reads; nothing to any
  client or org; never touch the company repos. Real names only on private pages; name scan `--all` (not piped) and
  every commit message. End every report with "Path: step 5. Moved: … Not touched: …".
