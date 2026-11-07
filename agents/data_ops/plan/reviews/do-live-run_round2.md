# Review: do/live-run, round 2 (release record fix only)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/live-run` at `cfe2e42` (two commits
on top of `4414c8f`: `3c4383e` the run, `cfe2e42` the release record). Scope as round 1 set it: the yaml only, plus the
suites. LOCKED 25 and 26 are not held against this branch (round 1 said so). Checked in a throwaway worktree.

## Verdict: STAMP

## What's right

Round 1's one fix is done: `cfe2e42` touches only `agents/data_ops/releases/data-ops-v0.yaml` (+22/-16), with new
hashes for `rules/run_live.py`, `rules/run_rules.py` and the `CHARTER.md` line, and `evals/extract/live_run_freeze.py`
added as a source. A fresh `python3 -I agents/data_ops/releases/build_record.py` on `cfe2e42` leaves the yaml
byte-identical (`git status` clean after it and after every suite). Every suite is green.

## Fix first

None.

## Checks

- **Round 1 fix (check 8).** `git show --stat cfe2e42`: one file, `agents/data_ops/releases/data-ops-v0.yaml`. Rebuilt
  record identical to the committed one.
- **Suites on `cfe2e42`:**
  - `run_rules.py` exit 0: FOUNDATION PASS (facts; 57 claim cases; ledger; check.yml; outputs); READ GUARD PASS (21
    reads declared; 50 refusals, 5 opposites); LIVE RUN TEST PASS (9 checks on the frozen L3 reads; 0 failures);
    golden subset 68/68 (7 soft below threshold); BASELINE 27 soft missed, 0 caught, 6 no rule; CLAIM CHECK 138
    outputs over 85 pass cases (38 typed), 879 parts, 0 dropped, 0 cards failed; QUANTIFIERS 75 typed, 62 untyped NOT
    CHECKED; CHARTER LINT PASS 0 hits.
  - Factory runner on `evals/golden_set.json`: PASS 219/219 plain; PASS 219/219 `--strict`.
  - `test_read_guard.py` PASS; `test_foundation.py` PASS; `test_live_run.py` PASS; `test_outputs.py` PASS;
    `check_path.py` PASS (one NOW step); `charter_lint.py` PASS (0 hits; gate).
- Everything else stands as round 1 found it (`plan/reviews/do-live-run_round1.md`); not redone.

**Path:** step 5. Moved: the live run of Skills 1 to 5 is merged with its release record current. Not touched: the
golden set, LOCKED 25 and 26's hardening and the context record (next tasks), the second track, the company repos.
