> **Done (re-grounding Part A, the audit; private page `reports/reground_2026-11-06.html`). History, not orders: replaced by `plan/LOCKED.md` and `plan/tasks/REGROUND_FIX.md`.**

# Task note: re-ground the whole agent on its charter, then re-plan (orchestrator, before any other work)

Written 2026-11-05 (late) by the fifth orchestrator, on Kylor's call, after he caught the drift below. **This runs
before any fix queue row, any second-track work and any other task note.** The rows 6+5 note (`plan/tasks/NOT_CHECKED.md`)
is paused: its worker stopped at Stop 1 and builds nothing until this audit re-plans it.

**Serves** (`PATH.md` section 4)
- Path step: the whole path (0 to 6). PATH step 3 is paused until this audit's Stop 2; the audit decides how the path itself is written.
- Skill or job: all 11 skills in `plan/SKILLS.md` (43 jobs), not only the five "today" skills the work has narrowed to.
- Harness gap: the missing one is the method itself: Felix's full loop per skill (specify, build, evaluate on real output, improve, evidence), its three kinds of evaluation, and its separate states (built, validated on real output, accepted). We took Felix's shapes, not its loop.
- Wedge: all four (01 product ingestion, 05 change propagation, 06 catalog QA, 08 order integrity) and the north star (the agent runs the client's integration).
- Board case or account: the research board's five-case gate, re-scored honestly (real catches apart from "says what it can't see"), and the accounts behind every skill, not only the order cases.

## 1. What Kylor said (name-free; verbatim in the private addendum, "Fifth orchestrator, re-grounding")

- On the rows 6+5 plan: "why are we flagging things that are successful?"
- "no shit we're not sending anything to the client."
- "this keeps happening in every single session. it narrows in on the data health monitor work, says it's ready for
  internal slack alerts or something, and completely misses all of the other work."
- "we are so offline this charter we created and i cannot understand why it keeps happening in every single session."
- He pointed at the Felix v1 Execution & Working Doc (newest copy, private:
  `~/scratch/dataops/review/felix/felix_v1_execution_working_doc_2026-11-06.md`, read the sections after line 2653 in
  full: they are new since the Nov 4 copy) and the CEO's Nov 5 execution note in it ("Felix Agent Factory — Thursday
  Execution & Evaluation Ownership", from line 3495).

## 2. The goal, in plain words (from `CHARTER.md` and `PATH.md` section 1; re-read both, they win over this)

The data ops agent is the read-first half of SuperCat's truth layer for a client's **whole data pipe**: ERP
connections, mapping an export into eCat files, checking a file before it loads, every import event after it loads,
orders into the ERP, reconciling eCat with the ERP, following a change to every surface, and later running the
client's integration itself. The Data Health Monitor is one slice of that (Skills 1 to 5). Today it is read-only and
**everything it writes is for Kylor and support**: a run record with one line per load and order run, and a support
note when there is something to explain. Nothing goes to any client, and there is no alert channel of any kind (not
email, not Slack, not internal) until the very end, once the agent is hardened (Kylor, 2026-11-05). A client card is a
design artifact Kylor reads, shaped by the charter's bar: it exists only when something the client expected didn't
happen and there is a thing they can do. A clean run produces no card.

## 3. The drift found on 2026-11-05 (verified in the repo; check each yourself)

1. **Success produces client cards.** The charter says a clean run is a run-record line and no card. The golden set
   has 21 client-audience "nothing found" turns (outcome `useful_empty`, audience `client`), 48 cases require the
   tag `[All good]`, and the rows 6+5 note (written by the orchestrator) would have renamed the tag to
   `[Nothing found]` and kept the cards.
2. **"We can't see X" was put on the client card.** The measure step's board cases MS-B2 to MS-B6 assert the
   can't-see lines in the client `answer`. They belong in the support note and run record: they are what lets support
   answer "where is my order?" without digging (the charter's third result). The rows 6+5 note built on those tests
   without checking them against the charter.
3. **A flattering scoreboard.** "5 of 7 board cases caught or said" is mostly "said". Real catches among the board's
   five: F22's 10 orders that failed before they went through (MS-B1) and F28's 2 orders sent but never saved (MS-B6).
   Felix's rule: never present one kind of evidence as proof of another (authored fixtures are not real-output
   validation; "says it can't see" is not a catch).
4. **Old docs still claim the product is a client alert.** Pre-charter docs sit above the charter in every reading
   order:
   - `AGENTS.md`, the first file every session reads: "it tells a customer's admin whether the data they sent
     actually landed";
   - `OVERVIEW.md`: "tells a customer's admin, each morning", and "Authority: this file governs identity";
   - `CONTRACT.md`: the "customer_product" alert page and daily email, "three first alerts", an exit of "one partner
     admin got a true alert";
   - `plan/DATA_HEALTH_POV.md`: "The data ops agent is the Data Health Monitor";
   - `README.md`, `CONTEXT.md` and `PORTING.md` point to them.
5. **The fix queue became the only engine.** Since step 2 every NOW has been a fix queue row inside Skills 1 to 4.
   Skills 6 to 11 (check a file before it loads, reconcile, propose the fix, follow a change, map an export, run the
   integration) have no work and no NOW, so every session narrows to the monitor.
6. **Too much to read, so sessions grab the most concrete thing.** About 4,000 lines of plan (`plan/SKILLS.md` 1,080,
   `plan/SESSION_HANDOFF.md` 639, `plan/ORCHESTRATOR_PROMPT.md` 360, four private addenda). Sessions act on a queue
   row or a failing test and lose the frame.
7. **Felix's shapes, not Felix's loop.** We took typed facts, the claim check, the skill file and the release record.
   We did not take what makes Felix work:
   - the unit of progress is **a skill taken through the whole loop**, ending in an evidence record;
   - **three kinds of evaluation:** hard truth gates (we have these), judgment on the skill's job (none: nobody grades
     whether a note is useful), and experience (none: no test asks whether an output should exist at all, and for whom);
   - **separate states:** built; validated on real output; accepted for release;
   - **human validation on real output,** with each finding sorted as a fact defect, a judgment defect, an experience
     defect, an infrastructure defect or a future opportunity;
   - **"don't let the current code define the product":** our checks' October client cards defined the tests, and the
     tests defined the work.

**Why it keeps happening (the working hypothesis; test it):** handoffs carry state, not the goal. Each session's
first task is a narrow row, its done-test is a set of string assertions written under the old framing, and the step 3
rule ("a fix counts only when its scored lines turn ok") makes those assertions the target. Old docs that say "client
alert" sit above the charter. Nothing in the loop asks "does this output match the charter's who-reads-what?"

## 4. Part A: audit everything done so far against the charter (Stop 1)

Read first: `CHARTER.md` (all of it), `PATH.md`, `POSITION.md`, `plan/SKILLS.md` sections 1 to 5 and 8,
`plan/FELIX_PARTS_MAP.md`, the Felix doc's skills section and everything after line 2653, then the files each item
below names.

1. **Docs.** For every doc in `agents/data_ops/` and `AGENTS.md`: keep, rewrite or move to `plan/history/`. Quote
   every sentence that says the product is a client alert, a morning email, Slack or any alert, "ready", or that the
   agent *is* the Data Health Monitor. Propose one reading order with the charter on top and as few files as possible.
2. **Tests.** Every golden-set case, sorted by who would read its output under the charter: run record, support
   note, client card (a design artifact for Kylor), or nothing. List each case whose expected output contradicts the
   charter (success cards, can't-see lines on client cards, a card with no so-what), with the change it needs.
   Expectation changes need Kylor's yes; list them, don't make them.
3. **Checks.** For each built check (`checks/*/check.yml`, `rules/*.py`): what it writes for the run record and the
   support note today, and whether support could answer a ticket from it (the charter's third result). Is the run
   record treated as the main product, or as an afterthought behind client cards?
4. **The scoreboard.** Re-score `evals/BASELINE_v3.md`, keeping three columns apart: caught (a real problem named);
   says what it can't see (support note); not built. Say which evidence is authored fixtures and which is real output.
5. **All 11 skills.** For each: its stage (today, next, later); where it is in Felix's loop (specified, built,
   evaluated on real output, accepted) with the evidence; which of the three kinds of evaluation exist; what it needs
   from the harness; what could move now without Kylor. Include the second track Kylor approved (Skill 10, then
   Skill 6, after rows 6+5, one worker at a time), the engineering ticket drafts he asked for (schedule, service
   identity, read contracts, in the SFS ticket shape, private, never filed), and ERP read access (his open decision;
   don't ask it).
6. **The loop itself.** How the orchestrator, worker and reviewer loop let this through. (Kylor called the loop elite;
   keep it, and add the missing check.) Propose the one or two checks that would have caught items 1 and 2 at Stop 1:
   for example, every task note and stop answers "who reads each output, and does the charter allow it?", and a
   golden-set test that a clean run produces no client card.

**Stop 1:** a private page, `~/scratch/dataops/private/reports/reground_2026-11-06.html` (real names allowed), opened in
Chrome, plus a report of 5 lines or fewer, verdict first, plain words, no codes. **No repo edits before Kylor reads it.**

## 5. Part B: the plan forward (Stop 2, after Kylor's read)

**Superseded 2026-11-05 (late):** Part A is done (private page `reports/reground_2026-11-06.html`). Kylor read it and
said "figure it out"; Part B is now `plan/tasks/REGROUND_FIX.md`, built to `plan/LOCKED.md`. The list below is kept as
background.

- **Rewrite `PATH.md` section 3 around skills, not the fix queue:** all 11 skills, stage-tagged; the harness as
  shared plumbing each skill needs; a NOW for the main track and one for the second track; the board's gate stated
  honestly. Fix queue rows become items inside the skills they serve.
- **One short "read this first"** (a page or less) that every session loads with `PATH.md`, and a shorter
  `plan/ORCHESTRATOR_PROMPT.md`. Move superseded docs to `plan/history/` with a line saying what replaced them.
- **Add Felix's missing loop pieces in our terms:** an evidence record per skill increment (what was built, which
  tests, offline vs real output, exceptions); a judgment step, with Kylor grading real support notes when he chooses
  (his weekly-run decision of 2026-11-05 is parked by the orchestrator until the fixes ahead of it are done; ask him
  then, not now); and output-existence tests from the charter's who-reads-what.
- **Re-plan rows 6+5** from the corrected frame. The good parts stay: name F22's failed pushes for support; block
  "every", "only" or "never" unless the whole set was counted; keep the agent's name off client cards; the row 9
  renames. The worker's Stop 1 page (`reports/not_checked_2026-11-05.html`) and its worktree
  (`../supercat-data-ops-not-checked`, branch `do/not-checked`, nothing pushed) are inputs, not approvals.
- Edits go on branch `do/reground` and through a fresh reviewer, like every other change.

## 6. Bounds

- Read-only everywhere else; no live reads are needed. Never touch the company repos (`git show` only). No client
  contact; no pricing or who pays. No subagents or workflows without stating the cost and getting Kylor's yes.
- Kylor's open decisions (track; don't re-ask): ERP read access; when the engineering ticket drafts go to
  engineering; who verifies F22's NetSuite export; whether to tell engineering that F22's Hold for Confirmation
  orders and Quotes go into NetSuite as Sales Orders.
- Plain words to Kylor, verdict first, no internal codes ("D1", "row 6", "MS-B4") without saying in words what they
  are. End every report with "Path: … Moved: … Not touched: …".
