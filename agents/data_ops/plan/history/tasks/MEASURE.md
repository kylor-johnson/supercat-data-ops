> **Done (PATH step 2, `d7e7f6d`). History, not orders: re-scored in `evals/BASELINE_v4.md`; replaced by `PATH.md` section 3.**

# Task note: measure today's agent (PATH.md step 2)

Written 2026-11-04 by the orchestrator, after the skills doc merged (`d7fe9c3`). Start steps, stops, guardrails and
standing rules are the ones in `plan/NEXT_SESSION_PROMPT.md`; use them, except that your task is this file, not that
file's "The task". Branch `do/measure`, in a worktree:
`git worktree add -b do/measure ../supercat-data-ops-measure main`.

**Serves** (`PATH.md` section 4)
- Path step: 2, measure. Felix's loop step 2: turn known mistakes into tests and score today's agent, the baseline.
- Skill or job: the five today skills in `plan/SKILLS.md` (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every order reach the ERP?; Catch what a load left broken in the catalog), plus the board's cases that land on Reconcile eCat with the ERP.
- Harness gap: golden cases per situation, each beside its opposite; the gap that blocks all 11 skills (`plan/SKILLS.md` section 5, row 1).
- Wedge: 08 order integrity (the board's five cases), 01 ingestion and 06 catalog QA (the today skills' missing cases).
- Board case or account: the research board's five-case gate (F22, F30, F26, F28, F33), unbuilt for 14 weeks; Product Ingestion's set (F15's two-brand overwrite and the others `plan/SKILLS.md` section 2 lands).

## 1. Why

The research board's gate for this agent is a five-case golden set plus a monitor-screen and alert-channel spec. It
has gone unbuilt for 14 weeks. Felix's method says measure before you make it good: no fix in `plan/FIX_QUEUE.md`
runs until we know, case by case, what today's agent catches, misses, or can't see. The baseline you produce is what
every fix in step 3 is scored against ("keep only what improves").

## 2. What to build

1. **The board's five cases, as tests,** exactly as `plan/SKILLS.md` lands them:
   - F22's NetSuite push failures, split three ways: failed pushes (Did every order reach the ERP?, today); orders
     that landed wrong (Reconcile eCat with the ERP, next: the agent must say "landed correctly: NOT CHECKED"); the
     payment token (the agent says it can't see it).
   - F30's order that never reached our servers: the agent says it can't see an order that never reached us.
   - F26's missing order: found (`BC-DO-06-failure` exists; confirm it answers the ticket itself).
   - F28's cart cleared before Submit: the agent says it can't see a cart that was never sent.
   - F33's active/inactive accounts: Reconcile eCat with the ERP, next; today's correct answer is NOT CHECKED with the
     reason.

   A case we can't see stays in the set. Its test is that the agent *says* so. Never drop it, never pass it silently.
2. **The missing cases each today skill's test lines name** (`plan/SKILLS.md` section 3, "Test lines": "Missing: …"),
   each beside its opposite. Product Ingestion's set lands here too (F15's two-brand overwrite, the unmapped
   inventory items, the CSV-header warning).
3. **Next- and later-stage skills:** write their cases as specs only (scenario, must, must not, opposite) in the
   results doc. Don't build fixtures for them; they have no rules to run yet.
4. **Score today's agent on every case:** caught, missed, or not visible from our side (and does it *say* so?). One
   line per case, with the rule and version that ran. That table is the baseline.

**Keep the suite honest.** Both suites must stay green, and a miss must still show as a miss. If the factory runner
can't record "expected miss, today's baseline" without bending a case's expectation, stop at Stop 1 and propose how
(the runner is agent-factory's: read it with `git show`, don't change it). Never edit an expectation to make a case
pass.

## 3. Sources and reads

- Read first: `plan/SKILLS.md` (whole), `evals/golden_set.json` and `evals/BASELINE.md`, the fixtures folder and its
  README, `rules/RULES.md`, `CONTRACT.md`, the research board's Oct 30 entry for the Data Health Monitor
  (`~/scratch/dataops/review/research/archive/agent-research-2026-10-30.txt`), and the private addenda
  (`~/scratch/dataops/private/ORCHESTRATOR_ADDENDUM_2026-11-04.md` and `..._2026-11-04b.md`) for the real cases.
- Build from what already exists first: frozen fixtures, `~/scratch/dataops/private/raw/`, and the tickets the board
  names (HelpScout in BigQuery, by number: read-only).
- **Live database reads:** none without Kylor's yes. If a case needs one, list it at Stop 1 (org, what, why, window,
  LIMIT), at most 5, each one org, SELECT only, under 30 s.

## 4. Out of bounds

- No rule changes and no fixes: that's step 3. A case that today's agent misses stays missed in the baseline.
- No new check, no card wording.
- No pricing, who pays or willingness to pay. No "this agent is not X" for integration work: "not yet".
- Don't edit `PATH.md`, `plan/FIX_QUEUE.md`, `plan/FELIX_PARTS_MAP.md`, `plan/SKILLS.md`, `plan/NEXT_SESSION_PROMPT.md`
  or the harness files (`rules/facts.py`, `rules/claim_check.py`, `rules/load_ledger.py`, the release record). Propose
  changes in your report.

## 5. Stops

- **Stop 1, before building any case.** On a private page,
  `~/scratch/dataops/private/reports/measure_2026-11-04.html`, opened in Chrome:
  - the case list: each of the board's five (split where `plan/SKILLS.md` splits it), each today skill's missing
    cases, Product Ingestion's set, each with its opposite and its source;
  - which already exist in the golden set and which are new;
  - how a baseline miss is recorded while the suite stays green;
  - any live read you need, for Kylor's yes.

  Then a report of 5 lines or fewer, verdict first, plain words, real client names.
- **Stop 2.** Cases built, the baseline table in `evals/BASELINE_v3.md` (codes only), golden set history copy kept,
  release record regenerated with `releases/build_record.py`, both suites green, the path gate passing, the name scan
  clean, pushed to `do/measure`, not merged. Page updated with the baseline in real names. Report in 5 lines or fewer.
- **Every report ends with:** "Path: step 2. Moved: … Not touched: …".
- **Long session:** if your context gets summarized, write what you have to the page, report where you stopped, and
  stop.
