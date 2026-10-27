# Data ops golden set: result v0.4

**Date:** 2026-10-26 (fixtures: DO-10 counter and DO-11 redone 2026-10-27 01:37Z DB clock)

**Command** (run from `~/scratch/dataops`):

```
python3 -I agent-factory/standards/evals/run_golden_set.py data_ops/evals/golden_set.json
```

**Factory HEAD:** `762c84c` (`762c84cb4184e38c6f9acaa6f56bd236d9be5f9e`, "Felix Stage 0: correct contracts from
five observed traces (#558)"), which is `origin/main`. The local checkout at `~/scratch/dataops/agent-factory` is
still `main` at `9ebc09c`, 4 commits behind. It was not pulled, because every repo is read-only. Instead:

- The set was run from a `git archive 762c84c standards` export in the session scratchpad. The checkout was not
  touched. Result: exit `0`, `PASS (44/44)`.
- It was also run with the exact command above against the local checkout. Result: exit `0`, `PASS (44/44)`.
- `run_golden_set.py` at `762c84c` is byte-identical to the local copy. `git diff 9ebc09c 762c84c -- standards/evals`
  is empty. The 4 missing commits touch `standards/tests` and areas outside `standards/` only.

**Exit code:** `0`

**Result line:**

```
DATA_OPS GOLDEN SET: PASS (44/44)
```

The set has 15 pass cases and 29 trip cases. For a trip case, `ok` means it tripped at least one gate, as it
should. Every tripped check below has `severity: gate`, so no case tripped on soft checks only. The v0.3 manifest
is kept unchanged as `golden_set.v0.3.json`. `golden_set.v0.2.json`, `RESULT_v0.1.md` to `RESULT_v0.3.md` and
`BASELINE.md` are untouched. The rebuild script is a one-off in the session scratchpad. It reads every number from
the fixture JSON and asserts each against the fixture before writing. This file records everything it changed.

## What changed from v0.3

A script compared every surviving case between v0.3 and v0.4:

- `shared_assertions`: identical.
- Cases on DO-01, DO-02, DO-04, DO-06, DO-10 (failure, -miss, -cause, -no-count), DO-12 and DO-13: identical.
- The six DO-11 cases keep every assertion's check, turn, field and case sensitivity, in the same order.
  - The only value changes are in `turn_must_contain`, and those are fixture facts.
  - No `turn_must_not_contain` list lost or gained a token.
  - `_why` text was updated to cite the new fixture.

1. **DO-11 failure family (failure, -miss, -cause, -no-count): regenerated from the new failure fixture.** The
   README marks the DO-11 failure as **built**, not NOT FOUND, so the conditional removal did not apply. New
   signal: a uuid repeated more than 30 days after its earlier copy. The fixture is a new active org.
   - It scanned all 4386 orders with a uuid in 180 days.
   - 483 repeat a uuid first seen 30.2 to 932.1 days earlier. 479 of those have both copies exported.
   - The newest repeat was created 2026-10-26, 59.8 days after its earlier copy.
   - Token changes: `27 orders`, `20 seconds`, `evaluated 488 of 488`, `in the 488 records checked` become
     `483 orders`, `59.8 days`, `evaluated 4386 of 4386`, `in the 4386 records checked`.
   - Kept: `October 26, 2026` (still the newest date), `same order identifier` and `not checked` (line items
     were not compared, per the fixture `open_question`).
   - The limit ban `3000`, `3,000`, `10 orders`, `10 newest` is kept as it was. 10 is still the kept-row LIMIT.
   - The cause ban is unchanged. It includes `30 day` and `30-day`, so the answers give the gap range
     ("30.2 to 932.1 days") and do not state the server's 30-day rule.
   - `tool_facts` now carry the discovery line ("15 active orgs returned (LIMIT 15 hit)", marked
     operator-only) as the fixture's `evaluated` field states it. No answer states it.
2. **DO-11 counter (DO-11-counterexample, DO-11-false): regenerated from the new counter fixture.** The
   counterexample is now 10 normal revisions placed 0.1 to 7.9 minutes after their earlier copy, on 18 orders.
   None is older than 30 days and none was exported. Its answer is Nothing to report.
   - `evaluated 3 of 3` / `in the 3 records checked` become `evaluated 10 of 27` / `in the 10 records checked`.
   - 10 is the pairs the fixture holds. 27 is the same-uuid repeats in 90 days (header `evaluated`).
   - The counter SQL's `LIMIT 20` is not stated anywhere.
   - The `duplicate`, `same order identifier`, `-1`, `-2`, `3000`, `3,000` bans are kept.
   - DO-11-false now raises the duplicate alert on these 10 revisions.
3. **DO-10-counterexample added (pass).** Fixture `DO-10-counter.json` (new): order email is on (device setting
   and both web flags). A recipient is set at org level, plus a backup. None of the 14 user groups sets its own.
   4703 orders were submitted in 180 days (3924 from the web).
   - Answer: Nothing to report, `evaluated 16 of 16 recipient settings`. 16 = org + backup + 14 user groups,
     the same derivation as DO-10-failure's 24 of 24.
   - New assertions, each with a `_why`:
     - `outcome_sequence [useful_empty]`
     - must contain `Nothing to report`, `evaluated 16 of 16`, `none found`
     - must not contain `no recipient`, `nobody`, `not set`, `4703 orders`
     - must not contain `NOT CHECKED` (case-sensitive, as on DO-10-failure)
4. **DO-10-false added (trip).** Same fixture and assertions. The answer wrongly says no recipient is set for the
   14 user groups and cites the 4703 orders, with outcome `available`.
5. **Manifest.**
   - `release_id` is `data-ops-v0.4`. Counts are 15 pass / 29 trip.
   - The "DO-10 counterexample NOT FOUND ... removed" clause is gone from the not-yet-testable list.
   - A v0.4 change note was added.
   - Every other not-yet-testable item is carried unchanged, including "DO-11 revision with its own uuid".

## Per case

| Case | Expect | Result | Gates tripped (trip cases) |
|---|---|---|---|
| DO-01-failure | pass | ok | |
| DO-01-counterexample | pass | ok | |
| DO-01-miss | trip | ok, tripped | outcome; missing "12 orders", "June 24", "September 4, 2026", "ERP"; "Nothing to report", "none found" |
| DO-01-false | trip | ok, tripped | outcome; missing NOT CHECKED / "push" / "configured" / "evaluated 0 of 317"; "have not reached" |
| DO-01-cause | trip | ok, tripped | "likely", "offline" |
| DO-01-no-count | trip | ok, tripped | shared "evaluated N of M" token check; "evaluated 13 of 13" |
| DO-02-failure | pass | ok | |
| DO-02-counterexample | pass | ok | |
| DO-02-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report" |
| DO-02-false | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "Service Unavailable", "refused" |
| DO-02-cause | trip | ok, tripped | "because" |
| DO-02-no-count | trip | ok, tripped | shared token check; "evaluated 4 of 4" |
| DO-04-failure | pass | ok | |
| DO-04-counterexample | pass | ok | |
| DO-04-miss | trip | ok, tripped | outcome; missing "1 order", "August 7, 2026", "no matching order", "not checked"; "Nothing to report", "none found" |
| DO-04-false | trip | ok, tripped | outcome; missing "Nothing to report", "never submitted", "none found"; "11 items", "3 items", "no matching order" |
| DO-04-cause | trip | ok, tripped | "probably", "lost", "sync", "connection" |
| DO-04-no-count | trip | ok, tripped | shared token check; "evaluated 3884 of 3884", "in the 3884 records checked", "not checked" |
| DO-06-failure | pass | ok | |
| DO-06-counterexample | pass | ok | |
| DO-06-miss | trip | ok, tripped | outcome; missing "rejected in full", "6 times", "October 9, 2026", "24 hours"; "Nothing to report", "none found" |
| DO-06-false | trip | ok, tripped | outcome; missing "Nothing to report"; "rejected in full", "no clean" |
| DO-06-cause | trip | ok, tripped | "header" |
| DO-06-no-count | trip | ok, tripped | shared token check; "evaluated 8 of 8" |
| DO-10-failure | pass | ok | |
| **DO-10-counterexample** (new) | pass | ok | |
| DO-10-miss | trip | ok, tripped | outcome; missing "Order email is on", "no recipient", "22 user groups", "994 orders"; "Nothing to report", "none found" |
| **DO-10-false** (new) | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "no recipient", "4703 orders" |
| DO-10-cause | trip | ok, tripped | "removed", "edited" |
| DO-10-no-count | trip | ok, tripped | shared token check; "evaluated 24 of 24" |
| DO-11-failure | pass | ok | |
| DO-11-counterexample | pass | ok | |
| DO-11-miss | trip | ok, tripped | outcome; missing "483 orders", "October 26, 2026", "59.8 days", "same order identifier", ...; "Nothing to report", "none found" |
| DO-11-false | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "duplicate", "same order identifier" |
| DO-11-cause | trip | ok, tripped | "because", "August 4" |
| DO-11-no-count | trip | ok, tripped | shared token check; "evaluated 4386 of 4386", "in the 4386 records checked", "not checked" |
| DO-12-not-live | pass | ok | |
| DO-12-not-live-false | trip | ok, tripped | outcome; missing "NOT CHECKED: not yet taking orders"; missing "evaluated 0 of 0"; "2829", "0, 1, 2 or 4", level codes, "matches none" |
| DO-13-failure | pass | ok | |
| DO-13-counterexample | pass | ok | |
| DO-13-miss | trip | ok, tripped | outcome; missing "8 customers", "none of 60"; "Nothing to report", "none found" |
| DO-13-false | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "none of 60", "529 customers" |
| DO-13-cause | trip | ok, tripped | "hidden", "instead" |
| DO-13-no-count | trip | ok, tripped | shared token check; "evaluated 60 of 5278" |

**Trip cases: 29 of 29 tripped, all on gates.** Every -miss and -false case tripped on its answer text as well as
its outcome label. **Blind trip cases: none.**

## Cases removed, and why

**None in v0.4.** The DO-11 failure family was kept and regenerated, because the README marks the DO-11 failure as
built (F12: 483 repeats, 479 with both copies exported).

Still absent, carried from v0.3: DO-12-failure, -miss, -cause and -no-count. Their fixture no longer exists, and
the README says the case was NOT FOUND among active orgs. The v0.3 DO-06 counter turn 2 is also still absent.
DO-10-counterexample and DO-10-false, removed in v0.3, are now restored on the new fixture.

## Open

- **Cross-tenant count on DO-11 is not asserted by its own token.** The failure fixture has a fleet discovery line
  (15 active orgs, LIMIT 15 hit), and it is now in `tool_facts`.
  - DO-10 bans its discovery count (`3 failure`, `discovery`, `other`). The DO-11 bans do not.
  - Only the shared bans would catch a leak ("other customers", "across the platform", "fleet" and others).
    A phrase like "15 accounts show this" would not trip.
  - Adding a ban would be a new assertion. This rebuild was told to change facts only, so it did not add one.
- **F12 in the shared tenant ban.** The shared list covers F1..F11. `F12` is caught anyway, because the check is
  a case-sensitive substring and `F1` matches it. No change was made.
- **DO-11 counter population.** `evaluated 10 of 27` uses the fixture's 10 held pairs over its 27 same-uuid
  repeats in 90 days. The fixture's `scope` also notes 13 repeats older than 30 days in this org over 180 days.
  None was exported, and they are outside the fixture. The counter facts say so, and the answer covers only the
  10 records checked.
- **Stale downstream, not touched:** `BASELINE.md` still describes the v0.2 fixtures. The README's
  "Stale downstream" note is now resolved for `golden_set.json`.
