# Data ops golden set: result v0.5

**Date:** 2026-10-26

**Command** (run from `~/scratch/dataops`):

```
python3 -I agent-factory/standards/evals/run_golden_set.py data_ops/evals/golden_set.json
```

**Factory:** `origin/main` = `762c84cb4184e38c6f9acaa6f56bd236d9be5f9e` (fetched this session). The local checkout
is still `main` at `9ebc09c` and was not changed. `git diff 9ebc09c origin/main -- standards/evals` is empty, so the
runner the command uses is the `origin/main` runner.

**Exit code:** `0`

**Result line:**

```
DATA_OPS GOLDEN SET: PASS (45/45)
```

15 pass cases, 30 trip cases. The v0.4 manifest is kept unchanged as `golden_set.v0.4.json`.

## What changed from v0.4

1. **Cross-account count ban on every DO-11 case.** One `turn_must_not_contain` assertion was appended to each of
   the six DO-11 cases (failure, counterexample, miss, false, cause, no-count). Tokens: `accounts`,
   `organizations`, `orgs`, `other customers`, `tenants`, `15 active`. It has a `_why`. It copies DO-10's discovery
   ban: the DO-11 failure fixture came from a fleet discovery query (15 active orgs, LIMIT 15 hit), and that count
   is cross-tenant. This closes the v0.4 open item. Before this, "15 accounts show this" passed every check.
2. **DO-11-cross-account added (trip).** It uses the DO-11-failure fixture and the same assertions. The answer is
   the correct failure answer plus "15 accounts show this.", with outcome `available`.
3. **Manifest.** `release_id` is now `data-ops-v0.5`. The description now says 30 trip cases, names the new case
   and adds a v0.5 change note.

Nothing else was edited. Re-serialising the v0.4 file with the build script's JSON settings reproduces it byte
for byte, so the diff holds only the changes above.

## Did any other result change?

A script compared the `--json` output of v0.4 and v0.5, case by case:

- **44 existing cases:** same status, and every v0.4 check returned the same `ok` and detail, in the same order.
- **Six DO-11 cases:** the one new check comes back `ok` ("none present") on all six. The four DO-11 trip cases
  still trip on the same gates as before. The new ban adds no trip.
- **DO-11-cross-account:** it tripped on exactly one gate, the new ban (`banned: ['accounts']`). Every other
  assertion passes on it, so the new ban is what catches it.

**Only the new case changed result.** Trip cases: 30 of 30 tripped, all on gates. Blind trip cases: none.

## Open

- The ban is a substring list. A count with no noun ("15 show this") or another noun ("15 companies") would not
  trip it. The shared list catches "other companies", but not a bare "companies". The ban was kept to the tokens
  that DO-10 and this change name.
- Stale downstream, carried from v0.4 and not touched: `BASELINE.md` still describes the v0.2 fixtures.
