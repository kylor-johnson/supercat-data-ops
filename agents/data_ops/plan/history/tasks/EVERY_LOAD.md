> **Done (fix queue row 2, merged `f870048`). History, not orders: replaced by `plan/tasks/REGROUND_FIX.md` and `PATH.md` section 3.**

# Task note: every load accounted for (PATH.md step 3, fix queue row 2)

Written 2026-11-05 by the orchestrator, after the measure step merged (`d7e7f6d`). Start steps, stops, guardrails and
standing rules are the ones in `plan/NEXT_SESSION_PROMPT.md`; use them, except that your task is this file, not that
file's "The task". Branch `do/every-load`, in a worktree:
`git worktree add -b do/every-load ../supercat-data-ops-every-load main`.

**Serves** (`PATH.md` section 4)
- Path step: 3, make it good. The first fix scored against the measure baseline (`evals/BASELINE_v3.md`).
- Skill or job: Account for every load (`plan/SKILLS.md` Skill 1): one line per load, for every feed at every org: what landed, what didn't and why, recurring or new.
- Harness gap: one line per load in the ledger, with reader-skipped lines and first-seen dates (`plan/SKILLS.md` section 5; blocks 3 skills). Kylor's call puts this row first in the fix queue.
- Wedge: 01 product ingestion and normalization; 05 change propagation (every import event, judged for intent).
- Board case or account: Product Ingestion's set on the research board (F15's unmapped items, F54's header warning #15406), F21's recurring unknown item, F51's refused-then-clean load.

## 1. Why

The charter's first result is "every load accounted for: what landed, what didn't and why, and whether a change looks
intended". Today the warnings check (RV1) and the rejected-file check (A2) do half of it. The baseline shows exactly
where they fall short, and this fix is scored against those lines. Felix's step 3: one change at a time, rerun
everything, keep only what improves.

## 2. What to build

1. **One line per load, for every feed in the ledger read:** the time, the feed, and what happened: loaded clean,
   loaded with N rows refused, loaded with warnings that skip nothing, or refused whole (the fatal tier). Every load in
   the window gets a line, explained or NOT CHECKED. This takes in the rejected-file check (A2): its behaviour must
   survive (`MS-S1b` and the `DO-06-*` cases stay caught).
2. **Count what the warning names, not the warning lines.** A recurring unknown item is named once, as recurring, with
   its first-seen date, and counted as items per load, not as the total of warning lines (`MS-S1a`: 49 items per load,
   not 833 warnings; `MS-S1g`: 897 per load, not 20,460).
3. **Recurring or new.** A pattern first seen today is called new; the same pattern every day is not new every day.
   Adopt the onboarding agents' message masking for grouping (supercat-4.0, read with `git show`; pin the commit).
4. **Lines the file reader skipped for bad quoting are counted apart** from warnings, as rows that didn't load
   (`MS-S1c`; `IMPORT_BEHAVIOR.md` and `file_reader.rb` at `3b499ac27`).
5. **An unknown column is named as skipped in every row,** with the column the importer expected (`MS-S1f`), only where
   `IMPORT_BEHAVIOR.md` or the server code names it.
6. **Typed facts.** The check that comes out of this moves onto typed facts (`rules/facts.py`) and the claim check,
   like the customers check (fix queue: "a fix that touches a check also moves that check onto typed facts").
7. **Who sees it.** A recurring unknown item is support-only by default (Skill 1's open question, its
   recommendation). Nothing reaches a client: there is no alert channel yet.

## 3. Scoring (the step 3 rule)

- Today's target lines in the baseline: `MS-S1a`, `MS-S1c`, `MS-S1f`, `MS-S1g` (missed or half caught). A line counts as
  fixed only when its soft assertion passes on the rule's real output **and** goes back to gate (drop `severity`,
  `threshold` and `baseline`) in the same commit.
- Every other line must not get worse: `MS-S1b`, `MS-S2c` and the existing `RV1-*`, `DO-06-*` cases stay caught; the
  26 soft lines that don't belong to this fix stay exactly as they are; both suites and the `--strict` run stay green.
- **Never edit an expectation to make a case pass.** If a case's right answer looks wrong, stop and say so.
- Out of this fix, and why: `MS-S1d` (one alert for a failure at many orgs) needs a fleet pass, which waits on the
  schedule and on Kylor's call for fleet-wide reads; `MS-S1e`/`MS-S2b` (intent cited) is fix queue row 4.
- At Stop 2, update `evals/BASELINE_v3.md`'s lines that changed (new rule version, new result) and the totals.

## 4. Sources and reads

- Read first: `plan/SKILLS.md` Skill 1 (whole) and section 4, `evals/BASELINE_v3.md`, `rules/load_ledger.py`,
  `rules/RULES.md` (A2, RV1), `checks/BC-DO-02/` (A2, a file rejected whole) and `checks/BC-DO-03/` (RV1, a file
  loaded with refused lines or warnings), `IMPORT_BEHAVIOR.md`, and
  the measure fixtures `MS-S1*`.
- Build from what exists first: the frozen fixtures, `~/scratch/dataops/private/raw/` (the 2026-11-05 reads for F21
  and F54, the 2026-11-03 F15 events, the 2026-11-04 F51 ledger read).
- **Live reads:** none without Kylor's yes. If you need one, list it at Stop 1 (org, what, why, window, LIMIT), at
  most 5, one org each, SELECT only, under 30 s, counts server-side. Fleet-wide reads are out.

## 5. Shared files

- **The load ledger (`rules/load_ledger.py`) is the orchestrator's file, and this fix has to change it.** You may
  change it on your branch **in its own commit**, with its tests (`rules/test_ledger.py`); the orchestrator reviews
  that commit line by line at Stop 2. The six checks that read it must give the same results unless the change is
  this fix's target. Show the before and after.
- Don't edit `rules/facts.py`, `rules/claim_check.py`, the release record's SPEC (`releases/build_record.py`; regenerate
  the record, don't edit it), `PATH.md`, `plan/FIX_QUEUE.md`, `plan/SKILLS.md`, `plan/FELIX_PARTS_MAP.md`,
  `plan/NEXT_SESSION_PROMPT.md` or this file. Propose changes in your report.

## 6. Out of bounds

- No other fix queue row. No new check beyond the one this row rebuilds. No client card leaves.
- No pricing, who pays or willingness to pay. Integration work is "not yet", never "this agent is not X".
- Onboarding Reality claims are leads, not facts: check the org's own state for that date before relying on one.

## 7. Stops

- **Stop 1, before code.** On a private page, `~/scratch/dataops/private/reports/every_load_2026-11-05.html`, opened in
  Chrome: the line-per-load shape with three real examples (one clean, one with rows refused, one refused whole); the
  ledger change you propose; how each target baseline line turns ok; any live read, for Kylor's yes. Then a report of
  5 lines or fewer, verdict first, plain words, real client names.
- **Stop 2.** Built on `do/every-load`: the target lines turned to gate, the baseline doc updated, a golden set history
  copy kept, the release record regenerated, both suites and `--strict` green, the path gate and name scan clean,
  pushed, not merged. Page updated. Report in 5 lines or fewer.
- **Every report ends with:** "Path: step 3. Moved: … Not touched: …".
- **Long session:** if your context gets summarized, write what you have to the page, report where you stopped, and
  stop.
