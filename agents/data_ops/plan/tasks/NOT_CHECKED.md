# Task note: support notes and run records for Skills 1 to 5 (main track step 1)

Written 2026-11-06 by the re-grounding fix (`plan/tasks/REGROUND_FIX.md`, item 6), from `plan/LOCKED.md` item 10. It
replaces the paused rows 6+5 note (`plan/history/tasks/NOT_CHECKED_v1.md`: history, not orders). The worker's Stop 1
page of 2026-11-05 is input, read for its facts only: `~/scratch/dataops/private/reports/not_checked_2026-11-05.html`
(the failed-try SQL, the quantifier rule, the NetSuite email finding, the banned list, the renames). Its plan for
"[Nothing found]" cards and can't-see lines on client cards is dropped.

Start after the re-grounding fix is stamped and merged. Branch `do/not-checked`, in a worktree:
`git worktree add -b do/not-checked ../supercat-data-ops-not-checked main`. Read `CHARTER.md`, `plan/LOCKED.md`,
`READ_FIRST.md`, `PATH.md`, then `plan/SKILLS.md` section 4 and the Skills 1 to 5 sections, then this note.

**Serves** (`PATH.md` section 4)
- Path step: main track step 1, support notes and run records for Skills 1 to 5 (`PATH.md` section 3).
- Skill or job: Skills 1 to 5 (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every order reach the ERP?; Catch what a load left broken in the catalog); through the claim check, every skill that writes a support note.
- Harness gap: a required not-checked part in every support note and on the run record; the quantifier rule; the agent's name and Operations promises in the client banned list (`plan/SKILLS.md` sections 4 and 5).
- Wedge: 08 order integrity first; through the claim check, 01 product ingestion, 05 change propagation and 06 catalog QA.
- Board case or account: the board's five, scored in three columns (caught, says what it can't see, not built): F22's failed tries (MS-B1), landed correctly (MS-B2), payment token (MS-B3); F30's order that never reached us (MS-B4); F26's order stored after a resend (MS-B5); F28's cleared cart (MS-B6).

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Support notes of Skills 1 to 5, with their not-checked part | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| Run-record lines, with what wasn't checked | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Client cards in the golden set (only the banned-names rule touches them) | Kylor only, as designs | "Every client card goes through Kylor; none goes to a client" |
| Rule files, check files, claim check, banned list, golden set | sessions | "Every check answers to this page" |

## 1. Why

Charter result 3: support answers a data ticket from the note without a new query. Today the notes are good where
they exist but say nothing about what the agent didn't read: the charter lint counts 21 support outputs with no
not-checked line (`evals/BASELINE_v4.md`). On the board's five, today's agent says what it can't see in none. Saying
it is one harness rule built once (Felix: rules every answer follows live in the harness), so every skill inherits it.

## 2. Build (one commit per item, every suite green after each)

1. **The not-checked part.** Each `checks/*/check.yml` gains a `not_checked` block: a list of lines, each with an
   optional `when:` (the org condition), required in every support note. A check with nothing it can't see writes
   `none_because: <reason>`; an empty list without it is refused by `checks.validate()`. Lines go in the support note
   and on the run-record line, **never on a client card** (`plan/LOCKED.md` item 3). Wording: the Stop 1 page's section
   1, every line as a support line (its "client lines" column is dropped as a destination; the words stay).
   The claim check fails a support note whose not-checked part is absent. The charter lint's tally
   `note_without_not_checked` reaches 0 and becomes a gate kind. Watch one thing the re-grounding review raised:
   `rules/common.py` `explains()` keeps a clean run's support note when the note names a ticket, a reason wider than
   `plan/LOCKED.md` item 2's list. Once every note has a not-checked part, every clean run with a note would stay a
   support note: say at Stop 1 how a clean run's not-checked lines reach the run-record line instead, so a clean run
   stays a run-record line (LOCKED item 1).
2. **The quantifier rule** (`quantifier_covers_set`, the Stop 1 page's section 3, with its eight examples as tests):
   "every", "all", "only" need N of N over the claim's own subject and scope, above 0; "none", "never", "no" need a
   0 count from a source that counts the whole set. On untyped outputs it can't run: the run record lists every
   quantifier sentence it saw, with the rule recorded as NOT CHECKED, never passed.
3. **F22's failed tries named for support.** A1's failed-try read (`LIVE_SQL_FAILED`, the page's section 6) and its
   fixture `MS-B1.json`: the support note names the 10 orders by error, in the log's own words, and the order that
   failed more than once with its tries in order. A1 moves onto typed facts in the same commit. Fix A1's NetSuite note:
   the NetSuite exporter emails the error recipients on every failed try (`app/services/netsuite/order_exporter.rb`
   lines 14, 18, 80 to 88 at `3b499ac27`), not only after 3 tries.
4. **The banned names:** the client banned group of the page's section 5 (the agent's name and Operations promises),
   with its three tests.
5. **One id per meaning** (the page's section 7): the 13 case renames, the order-email check folder, the questions file
   renamed for what it holds; dated records keep the old ids.
6. **Fixtures from reads of different dates** marked derived (the page's section 4), with the one-as-of rule reading
   each fact's own date.
7. **Last, one live read:** F22's error-email recipients (the page's section 8). Kylor's yes is given (private addendum
   of 2026-11-05). The orchestrator's review of the old Stop 1 found the guard refuses the read as the page wrote it:
   write it in a shape the guard passes first (`rules/test_read_guard.py` walks every `LIVE_SQL*`). Through
   `rules/read_guard.py`, receipt on the saved read; addresses stay private; the repo gets a
   role. If the VPN isn't up: NOT CHECKED, said so, nothing else tried.

Golden-set edits: only `plan/LOCKED.md` item 9's classes, logged in `evals/REGROUND_CHANGES.md` style in a new
`evals/NOT_CHECKED_CHANGES.md`, history copy kept. **Ask Kylor at Stop 1, in plain words,** about the page's D1: the
headlines "Every order your reps sent ... reached your ERP" and "... is in your Orders list" count orders that reached
SuperCat, not orders sent, so the quantifier rule would drop them (the old review also found the rule would drop the can't-see lines themselves; write
those lines without a bare quantifier). Rewording them is not in item 9's classes. The
recommendation: reword to "Every order that reached SuperCat from your reps ..." one for one. Until he says yes, those
lines stay scored as missed.

## 3. Scoring

Scored against `evals/BASELINE_v4.md` (40 soft misses over 15 cases, including the two clean runs where the rule already writes not-checked lines the right answer lacks). A fix counts only when its scored line turns ok
and goes back to gate in the same commit, and no other line gets worse. Kept apart, as the baseline does:
- **Caught:** MS-B1's failed tries, named for support, is the one real catch this task can add.
- **Says what it can't see:** MS-B2, B3, B4, B6's cart line and B5's on-the-iPad line. These are never counted as
  catches (`plan/LOCKED.md` item 5).
- **Not built after this task:** B5's ticket order (a ticket-to-order lookup is a new input path), B7 (no rule).
Every result is fixture evidence. Say so on the page.

## 4. Stops

- **Stop 1, before code:** a private page `~/scratch/dataops/private/reports/not_checked_<date>.html` (each check's
  not-checked lines for support; the quantifier examples; the D1 question) and a report of 5 lines or fewer.
- **Stop 2, built:** pushed on `do/not-checked`, not merged; the evidence record (`plan/EVIDENCE_TEMPLATE.md`) on the
  page; suites before and after; every golden-set edit with its class. Then a fresh reviewer from
  `plan/REVIEW_PROMPT.md`.

## 5. Bounds

- Only what section 2 lists: not the intent record, the health record, the retirements, the inventory false alert or
  any new check; no rule for MS-B7.
- No client card is added, and none leaves. No alert channel of any kind.
- Never touch the company repos (`git show` only). Telling engineering that F22's Hold for Confirmation orders and
  Quotes land as Sales Orders is Kylor's open call: don't raise it, don't draft it.
- No pricing. One live read only (item 7). No subagents or workflows without stating the cost and getting Kylor's yes.
- Never edit orchestrator files (`PATH.md`, `READ_FIRST.md`, `plan/LOCKED.md`, `plan/SKILLS.md`, the prompts, the
  handoff); propose edits at the stop.
- Report in plain words, verdict first, no codes, ending with "Path: … Moved: … Not touched: …".
