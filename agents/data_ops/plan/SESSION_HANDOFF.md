# Session handoff: current state only

The old handoff (its log, links, setup, standing rules and traps) is `plan/history/SESSION_HANDOFF_LOG.md`: history,
not orders. Standing rules are in `AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-11-06)

**The re-grounding fix is merged** (`8568e5a`, stamped by a fresh reviewer in round 2; task note `plan/tasks/REGROUND_FIX.md`,
built to `plan/LOCKED.md`). What it did:
- **Loop checks:** `plan/check_path.py` refuses a task note without a "Who reads it" table; the charter lint
  (`evals/charter_lint.py`) runs in `rules/run_rules.py` and in the Mac check: 201 hits on the old set, 0 now, a gate.
- **The run record is the product:** `rules/common.py` `finish()` gives every run its line, clean or not, and writes
  only that line for a clean run; all three runners call it; the golden set asserts it on every right answer.
- **Golden set v0.30:** reclassified under LOCKED item 9's classes only, every edit in `evals/REGROUND_CHANGES.md`;
  every wrong answer still trips on its own assertions. Re-scored in `evals/BASELINE_v4.md` (board's five: 1 caught,
  1 partly, 0 can't-see lines built, 5 not built; all fixture evidence).
- **Docs:** `READ_FIRST.md` new; `CLAUDE.md` loads the charter, the path and it; the pre-charter docs moved to
  `plan/history/` with a line each; `PATH.md` section 3 rewritten by skill with one NOW.

**Next:** the main track's next worker: `plan/tasks/NOT_CHECKED.md` (not started). The Mac check expects the numbers
below. The private engineering ticket drafts are written (`plan/LOCKED.md` item 12); when they go is Kylor's call.

**Suites on `main`:** rule output PASS 68/68 with 40 soft misses over 15 cases, 0 now caught, 6 cases with no
rule; golden set 219/219 and 219/219 under `--strict`; claim check 124 outputs, 0 dropped; charter lint 0 hits; read
guard, foundation and output tests, path gate PASS.

**Kylor's open decisions (tracked; never asked):** ERP read access; when the engineering drafts go; who verifies
F22's NetSuite export; whether to tell engineering that Hold for Confirmation orders and Quotes land in NetSuite
as Sales Orders.
