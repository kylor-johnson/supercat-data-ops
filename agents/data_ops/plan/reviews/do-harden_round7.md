# Review: do/harden, round 7 (narrow: the round 6 commit-message fix)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md` (main at `31f6277`). Branch `do/harden` at
`c1738b0` (rewritten from `db2bad9`: one commit subject reworded to the pseudonym L2, with Kylor's yes). Scope is
only that fix; round 6 reviewed the content and found it correct. No database reads.

## Verdict: STAMP

## What's right

The tree is unchanged (`git diff db2bad9 c1738b0` is empty), both ranges hold 53 commits on the same merge base
(`a2e74b1`), and no commit message on `main..origin/do/harden` names a real client.

## Checks

1. **Same tree.** `git diff --quiet db2bad9 c1738b0` exits 0. `main..db2bad9` = 53 commits, `main..origin/do/harden`
   = 53 commits.
2. **No names in commit messages.** Saved `git log --format=%B main..origin/do/harden` (372 lines) to a scratch file
   outside the repo.
   - `evals/extract/name_scan.py` on it: 1 file, 0 hits.
   - Case-insensitive grep against the private key: `org_names.json` full names 0 hits, shortnames (whole word)
     0 hits; `export_types.txt` 0 hits; `fixture_orgs.md` table cells 0 real-name hits. The only matches were 26
     on two column labels in that file's second table header ("Shortname", "Note"), which are not names.
3. **Suites on a throwaway `--no-ff` merge with main** (worktree removed after):
   - `rules/run_rules.py`: rule output 93/93 (7 soft below threshold); baseline 27 soft missed, 0 caught, 6 no
     rule; claim check 183 outputs over 110 pass cases, 1772 parts, 0 dropped, 0 cards failed; live run test PASS
     (9 checks); harden tests PASS (6); exit 0.
   - Factory runner on `evals/golden_set.json`: 259/259 plain, 259/259 `--strict`.
   - `test_read_guard.py`: PASS (21 reads declared, 50 refusals, 5 opposites). `test_foundation.py`: PASS.
     `test_harden.py`: PASS (6 tests).
   - `evals/charter_lint.py`: PASS, 0 hits. `plan/check_path.py`: PASS.
   - `name_scan.py --all`: 450 files, 0 hits (one more file than round 6: the round 6 review itself).

## Fix now

None.

## Fix in the next step

None from this round; round 6's next-step items stand.

## Defer

None.

## Path

Main track step 2 (hardening), unchanged from round 6. Moved: the branch history is clean of client names, so the
merge can carry it. Not touched: branch content.
