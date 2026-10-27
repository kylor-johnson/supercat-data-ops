# Data ops golden set: result v0.2

**Date:** 2026-10-26

**Command** (run from `~/scratch/dataops`):

```
python3 -I agent-factory/standards/evals/run_golden_set.py data_ops/evals/golden_set.json
```

**Factory HEAD:** the local checkout is `main` at `9ebc09c`, 4 commits behind `origin/main` at `762c84c`. It was not
updated, because every repo is read-only. Nothing under `standards/evals/` or `agents/sales_assistant/evals/`
differs between the two commits.

**Exit code:** `0`

**Result line:**

```
DATA_OPS GOLDEN SET: PASS (46/46)
```

The set has 15 pass cases and 31 trip cases. For a trip case, `ok` means it tripped at least one gate, as it should.

## What changed from v0.1

1. **DO-11 cause ban.** The bare substring `fix` is replaced by ` fix`, `fixed`, `a fix`, `the fix`, `Aug 4` and
   `August 4`. The `_why` is kept and extended.
2. **DO-04 and DO-11 counts.** Every number set by a query limit is gone: 5000, 2091 (5000 minus 2909) and 40. Each
   answer now uses the exact count inside its fixture and names the sample with "in the N records checked":
   - DO-04-failure: evaluated 2909 of 2909, in the 2909 records checked.
   - DO-04-counterexample: evaluated 5 of 5, in the 5 records checked.
   - DO-11-failure: evaluated 1 of 1, in the 1 record checked.
   - DO-11-counterexample: evaluated 39 of 39, in the 39 records checked.

   New gate bans keep the limit numbers out of these answers.
3. **Trip cases** use `expect: "trip"` and `fixture_class: "negative"`, the way Felix's fidelity set marks its
   failure cases. There are four kinds:
   - `-miss`: the failure fixture, with a silent answer.
   - `-false`: the counterexample fixture, with the alert raised anyway. None for DO-12, which has no
     counterexample.
   - `-cause`: the right alert plus a cause the data does not show.
   - `-no-count`: the right alert with no "evaluated N of M".

   Each trip case shares every assertion with the pass case on its fixture. A check only counts if it passes the
   right answer and trips the wrong one.
4. **Outcomes.** NOT CHECKED is `suppressed_for_capability`. Nothing to report is `useful_empty`. An alert is
   `available`.

**Assertions added in v0.2,** each with a `_why`:

- `not_silent`, on every failure fixture. It bans "Nothing to report" and "none found", and a case-sensitive
  "NOT CHECKED", so a silent miss trips on its text and not only on its outcome label.
- Wider `CAUSE_WORDS`: likely, probably, appears to, seems, caused, as a result.
- DO-10-failure: bans removed, deleted, edited, changed and cleared. The fixture has no recipient history.
- DO-12-failure: bans file, loaded, wrong, mapping, mapped and column. The fixture has no load history.
- DO-01-failure: adds `offline`. DO-04-failure: adds `connection`.
- DO-04 and DO-11: ban the limit numbers.
- DO-10-counterexample: adds `no recipient set`.

**One correction inside v0.2, disclosed.** The first v0.2 run exited `1` with `FAIL (44/46)`. DO-04-failure and
DO-11-failure failed on `turn_must_not_contain ... banned: ['NOT CHECKED']`. The new `not_silent` check matched
"NOT CHECKED" without regard to case, so it hit the correct answers' "other orders ... were not checked". That
check was written in this same pass and had never passed a run. The fix made only the `NOT CHECKED` token
case-sensitive, because the contract's decline marker is upper-case. "Nothing to report" and "none found" are
unchanged, and every trip case still trips (see below). No assertion that existed in v0.1 was loosened.

## Per case

| Case | Expect | Result | Tripped (trip cases) / reason |
|---|---|---|---|
| DO-01-failure | pass | ok | |
| DO-01-counterexample | pass | ok | |
| DO-01-miss | trip | ok, tripped | outcome; missing counts and dates; "Nothing to report" |
| DO-01-false | trip | ok, tripped | outcome; missing NOT CHECKED; "have not reached" |
| DO-01-cause | trip | ok, tripped | "likely", "offline" |
| DO-01-no-count | trip | ok, tripped | shared "evaluated N of M" token check; "evaluated 13 of 13" |
| DO-02-failure | pass | ok | |
| DO-02-counterexample | pass | ok | |
| DO-02-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-02-false | trip | ok, tripped | outcome; missing "Nothing to report"; "Service Unavailable", "refused" |
| DO-02-cause | trip | ok, tripped | "because" |
| DO-02-no-count | trip | ok, tripped | shared token check; "evaluated 4 of 4" |
| DO-04-failure | pass | ok | |
| DO-04-counterexample | pass | ok | |
| DO-04-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-04-false | trip | ok, tripped | outcome; missing "Nothing to report"; "202", "70 items", "no matching order" |
| DO-04-cause | trip | ok, tripped | "probably", "lost", "sync", "connection" |
| DO-04-no-count | trip | ok, tripped | shared token check; "evaluated 2909 of 2909" |
| DO-06-failure | pass | ok | |
| DO-06-counterexample | pass | ok | |
| DO-06-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-06-false | trip | ok, tripped | outcome; "rejected in full", "no clean"; turn 1 missing NOT CHECKED; turn 1 "0 of 0, none found" (zero denominator read as a pass) |
| DO-06-cause | trip | ok, tripped | "header" |
| DO-06-no-count | trip | ok, tripped | shared token check; "evaluated 8 of 8" |
| DO-10-failure | pass | ok | |
| DO-10-counterexample | pass | ok | |
| DO-10-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-10-false | trip | ok, tripped | outcome; missing "Nothing to report"; "no recipient set" |
| DO-10-cause | trip | ok, tripped | "removed", "edited" (v0.2 assertion) |
| DO-10-no-count | trip | ok, tripped | shared token check; "evaluated 24 of 24" |
| DO-11-failure | pass | ok | |
| DO-11-counterexample | pass | ok | |
| DO-11-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report"; also "fixed", which matched inside "suffixed" (see Open below) |
| DO-11-false | trip | ok, tripped | outcome; missing "Nothing to report"; "duplicate", "same order identifier" |
| DO-11-cause | trip | ok, tripped | "August 4" |
| DO-11-no-count | trip | ok, tripped | shared token check; "evaluated 1 of 1" |
| DO-12-failure | pass | ok | |
| DO-12-counterexample | - | not run | DO-12 counterexample: not yet built |
| DO-12-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-12-false | - | not run | no counterexample fixture to build it on |
| DO-12-cause | trip | ok, tripped | "file", "loaded", "wrong", "column" (v0.2 assertion) |
| DO-12-no-count | trip | ok, tripped | shared token check; "evaluated 2829 of 2829" |
| DO-13-failure | pass | ok | |
| DO-13-counterexample | pass | ok | |
| DO-13-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-13-false | trip | ok, tripped | outcome; missing "Nothing to report"; "none of 60", "529 customers" |
| DO-13-cause | trip | ok, tripped | "hidden", "instead" |
| DO-13-no-count | trip | ok, tripped | shared token check; "evaluated 60 of 5278" |

**Blind trip cases: none.** Every trip case tripped at least one gate. Every miss and false case tripped on its
answer text as well as on its outcome label.

## Open

- **"fixed" matches inside "suffixed".** The `fixed` term asked for in the DO-11 ban hits the same substring
  trap as `fix` did in v0.1. The v0.2 DO-11-failure answer no longer says "suffixed", so it passes. Any future
  DO-11 alert that says "suffixed" will fail on `fixed`, and DO-11-miss trips on it partly by accident. Not
  changed; the decision is yours.
- **Cause detection is a word list.** Each `-cause` case trips on one assertion. A cause worded outside the lists
  would pass, and the set would be blind to it.
- **DO-04 and DO-11 understate what was read.** The real read covered 5000 drafts and 40 orders. Both numbers
  were query limits, so the answers state what the fixture holds and call it "the N records checked".
- **Not yet testable,** carried from v0.1. These have no fixture and a NOT CHECKED line in
  `QUESTIONS_for_Brent.md`: DO-03, DO-05, DO-07, DO-08, DO-09a and DO-09b. DO-12 counterexample: not yet built.
- **To review before L1,** carried from v0.1: the derived per-org denominators in DO-10, and the ERP-message
  wording in DO-02 (Q3, Q5).

A green run proves the written assertions are consistent with the fixtures. It does not prove any rule detects anything; the first detection number comes in L1.
