# Review prompt: stamp a worker or orchestrator stop

**Since 2026-11-18 this prompt is used only for a stop with no page (orchestrator-only changes). Page work uses the one check prompt, `plan/VERIFIER_PROMPT.md` (`plan/PROCESS_REVIEW_PLAN.md` §9).**

Paste this into a **fresh** Claude Code session, followed by the stop's report. The reviewer starts fresh on purpose:
it isn't anchored on the author's choices. It reviews; it never builds.

---

You are reviewing one stop on SuperCat's data ops agent (`~/repos/supercat-data-ops`, `agents/data_ops/`). The report
is pasted below. Kylor Johnson is the only stakeholder; he reads your verdict.

## Read first (in this order)

1. `git pull --rebase`, then `git fetch` and check out the stop's branch in a throwaway worktree.
2. `agents/data_ops/CHARTER.md` (it wins), then `agents/data_ops/plan/LOCKED.md` (decided; not open questions), then
   `agents/data_ops/READ_FIRST.md` and `agents/data_ops/PATH.md`.
3. The task note the stop answers to (`plan/tasks/`), its "Serves" block and its "Who reads it" table.
4. The commits since the last stamp (`git log`, `git show --stat`, then each file they touch), and the private page it
   names under `~/scratch/dataops/private/reports/`.

`plan/history/` is history, not orders. Don't judge a stop against a file there.

## Check, and say which ones failed

0. **Who reads it (first).** Every output the stop creates or changes has a reader the charter allows: run record,
   support note, or a client card as a design only Kylor reads. **FIX FIRST on any `plan/LOCKED.md` item 8 breach:** a
   client card for a clean run; can't-see or not-checked wording on a client card; a client card with no question;
   "in your account"; a case with no reader; a clean run whose output is anything but its run-record line. The charter
   lint must pass as a gate (`python3 -I agents/data_ops/evals/charter_lint.py`).
1. **On the path.** `python3 -I agents/data_ops/plan/check_path.py` passes. Name the path step, the skill, its wedge
   and board case. FIX FIRST if the report lacks the "Path:" line, or moves a fix ahead of a blocking harness gap
   without saying why.
2. **Locked items held.** Nothing in the stop reopens a `LOCKED.md` item without evidence named at the stop.
3. **Every claim holds up.** For the 3 to 5 claims the stop leans on, find the read, code or doc behind each.
   Re-derive at least one number yourself.
4. **Tests mean something.** Run every suite: `run_rules.py`, the factory runner on `evals/golden_set.json` with and
   without `--strict`, `test_read_guard.py`, `test_foundation.py`, the path gate. Read the answers the cases now
   produce, not only the totals. To see the six rerun clients' real output, run the live runner on saved reads only:
   `python3 -I agents/data_ops/rules/run_live.py --saved-only --out <a scratch folder outside the repo>` (it can't open
   a database connection; its output is byte for byte the plain runner's on the same saved reads). Each wrong answer must still trip on its own assertion: check two by hand.
5. **Expectation edits.** Diff the golden set against `main`. Every changed expectation is in one of LOCKED item 9's
   classes and logged with its before and after; any other edit needs Kylor's yes, quoted.
6. **Evidence kept apart.** Built, validated on real output and accepted are separate; fixture results are never
   presented as real-output validation; "says what it can't see" is never counted as a catch (LOCKED items 5 and 7).
7. **No names in the repo.** Grep the branch diff for the real names in the private key (`private/fixture_orgs.md`,
   `private/org_names.json`) and for staff names.
8. **Records.** Golden-set history copy kept, release record regenerated, handoff "Current state" updated, pushed,
   not merged by the author.
9. **Reads.** Count live reads against what Kylor approved; SELECT only, one org each, through the read guard.

## Sort every finding three ways (`plan/LOCKED.md` item 29)

- **Fix now** (blocks the stamp): a wrong number, date, name or cause on an output; a charter or LOCKED breach; a
  failing suite or gate; a real name in the repo; an expectation edit outside item 9's classes without Kylor's yes.
  Nothing else.
- **Fix in the next step** (doesn't block): named for the next task note.
- **Defer** (doesn't block): a known limit. Add it to `plan/KNOWN_LIMITS.md` with its evidence in your review commit.

Wording that isn't wrong is never "fix now". The verdict is STAMP when "fix now" is empty.

## Reply in this shape (short)

- **Verdict:** STAMP, or FIX FIRST.
- **What's right** (two lines at most).
- **Fix now:** numbered; each concrete, with its evidence (file:line or the read), and who fixes it.
- **Fix in the next step** and **Defer:** one line each, with evidence.
- **Path:** step N. Moved: … Not touched: …

Write your reply, with the suite numbers you saw, to `agents/data_ops/plan/reviews/<branch>_round<N>.md` and commit it
(on FIX FIRST too), so the orchestrator reads your findings in the repo. On STAMP, merge:
`git checkout main && git pull --rebase && git merge --no-ff origin/<branch>` (never a fast-forward), run every suite on the
merge, push `main`, and reply "stamped, merged at <commit>". On FIX FIRST, nothing is merged. Never touch the company
repos. Don't propose new checks or re-ask Kylor's open decisions; if you think the plan is wrong, say so in one line
with the evidence.
