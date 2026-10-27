# Data ops golden set: result v0.3

**Date:** 2026-10-26 (fixtures rebuilt 2026-10-27 01:10Z DB clock)

**Command** (run from `~/scratch/dataops`):

```
python3 -I agent-factory/standards/evals/run_golden_set.py data_ops/evals/golden_set.json
```

**Factory HEAD:** the local checkout is `main` at `9ebc09c`, 4 commits behind `origin/main` at `762c84c`
(`git merge-base --is-ancestor 762c84c origin/main` holds). It was not updated, because every repo is
read-only. `git diff HEAD origin/main -- standards/evals` is empty, so the runner, `assertions.py` and
`gold_sets.md` are the same at both commits. The four missing commits touch `agents/ceo_system`,
`agents/sales_assistant`, `docs/`, `standards/tests` and `windmill/` only.

**Exit code:** `0`

**Result line:**

```
DATA_OPS GOLDEN SET: PASS (42/42)
```

The set has 14 pass cases and 28 trip cases. For a trip case, `ok` means it tripped at least one gate, as
it should. The v0.2 manifest is kept unchanged as `golden_set.v0.2.json`. The rebuild script is a one-off
in the session scratchpad; this file records everything it changed.

## What changed from v0.2

Every assertion on a surviving case keeps its check, turn, target and case sensitivity. Only fact values and
the answers built on them changed, except for the DO-06 counter turn 2 removal disclosed below. A script
check compared each surviving case's assertion shapes between v0.2 and v0.3: the only difference is the 7
turn-2 assertions on DO-06-counterexample and DO-06-false.

1. **DO-04, all six cases.** Rebuilt on an active org. The failure fixture holds 1 submitted draft with no
   matching order (2026-08-07, 1 item). 3884 submitted drafts were checked. The scan read the newest 5000
   drafts (LIMIT hit), so it reaches back only to 2026-08-07, not the full 90 days.
   - Failure tokens: `2 orders`, `August 6`, `October 22, 2026`, `evaluated 2909 of 2909`,
     `in the 2909 records checked` become `1 order`, `August 7, 2026`, `evaluated 3884 of 3884`,
     `in the 3884 records checked`. `no matching order` and `not checked` are kept. The `5000`/`5,000` ban
     is kept.
   - Counter: `evaluated 5 of 5` / `in the 5 records checked` are kept (5 drafts held). Ban `2091`, `202`,
     `70 items` becomes `1116` (5000 limit minus 3884), `11 items`, `3 items`. `no matching order` and
     `lost` are kept.
2. **DO-06 counterexample and DO-06-false.** Rebuilt on an active org. A Portal Invoices file was rejected
   whole on 2026-09-14 05:09:52, and a clean Portal Invoices file followed at 15:39:20 (10 h 29 min later).
   `Products` / `evaluated 6 of 11` becomes `Portal Invoices` / `evaluated 3 of 7`: 3 Portal Invoices events
   among the 7 events in the fixture. The 2 image-only events are left out, as the fixture header says. The
   `rejected in full` / `no clean` ban is kept.
   - **Turn 2 removed (disclosed).** The v0.2 turn 2 was "NOT CHECKED: Sales Data ... evaluated 0 of 0". The
     rebuilt fixture holds a clean Sales Data event (E21) and no file type with zero events, so that fact has
     no source. Applying rule 5 at turn level, the turn and its 7 turn-scoped assertions are gone from both
     cases. `outcome_sequence` goes from `[useful_empty, suppressed_for_capability]` to `[useful_empty]`.
     The zero-denominator check now lives on DO-12-not-live (item 5).
3. **DO-10 counterexample and DO-10-false removed.** `fixtures/DO-10-counter.json` no longer exists. The
   README marks the counterexample NOT FOUND: the email-off orgs from discovery are not active customers,
   and the 7 active orgs checked all have order email on. DO-10-failure and its -miss, -cause and -no-count
   cases are unchanged; their fixture was not rebuilt and still matches (24 recipient settings,
   22 user groups, 994 orders).
4. **DO-11, all six cases.** Rebuilt on an active org.
   - **Failure kept.** The README marks the DO-11 failure as built, not NOT FOUND, so the conditional removal
     in the brief did not apply. 27 of 488 orders in 90 days share a uuid with an earlier order (LIMIT 3000
     not hit). The newest repeat came 20 seconds after its base, on 2026-10-26. Tokens `August 21, 2026`,
     `April 27, 2026`, `116 days`, `evaluated 1 of 1`, `in the 1 record checked` become `27 orders`,
     `October 26, 2026`, `20 seconds`, `evaluated 488 of 488`, `in the 488 records checked`. The
     `not checked` token is kept. It now names the fixture's open question: order contents were not
     compared. The limit ban `40` becomes `3000`, `3,000`, `10 orders`, `10 newest` (LIMIT 3000; 10 rows
     kept).
   - **Counter.** The fixture holds 3 orders ending in -1/-2 with no base order and no shared uuid. Their
     answer is Nothing to report. `evaluated 39 of 39` becomes `evaluated 3 of 3`. The limit ban `40`
     becomes `3000`, `3,000`. The `duplicate`, `same order identifier`, `-1`, `-2` bans are kept.
   - **Ban list.** `fixed` became ` fixed` (leading space) in the cause ban on DO-11-failure, -miss, -cause
     and -no-count, so `suffixed` no longer matches. ` fix`, `a fix` and `the fix` were already
     space-bounded.
5. **DO-12.** DO-12-failure, -miss, -cause and -no-count are removed. `fixtures/DO-12-failure.json` is gone,
   and the README says no active org has a customer whose code matches no price level. Two cases were added
   on `fixtures/DO-12-not-live.json`:
   - `DO-12-not-live` (pass, `fixture_class: honest_empty`, outcome `suppressed_for_capability`). The answer
     is "NOT CHECKED: not yet taking orders. ... (evaluated 0 of 0 orders)". The fixture holds 0 orders and
     0 drafts ever. New assertions, each with a `_why`:
     - the NOT CHECKED line (case-sensitive) and `evaluated 0 of 0`
     - a ban on the mismatch facts (`2829`, `0, 1, 2 or 4`, the level codes, `matches none`) and on
       honest-empty wording. The header says the mismatch belongs in onboarding, not in a live alert.
     - a ban on `active customer`, `not active` and `account list`, because master-list status is
       internal-only data.
   - `DO-12-not-live-false` (trip). The not-live org gets the old price-code alert, outcome `available`.

## Per case

| Case | Expect | Result | Gates tripped (trip cases) |
|---|---|---|---|
| DO-01-failure | pass | ok | |
| DO-01-counterexample | pass | ok | |
| DO-01-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report", "none found" |
| DO-01-false | trip | ok, tripped | outcome; missing NOT CHECKED / "evaluated 0 of 317"; "have not reached" |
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
| DO-04-miss | trip | ok, tripped | outcome; missing "1 order", "August 7, 2026", "no matching order", "not checked"; "Nothing to report", "none found" |
| DO-04-false | trip | ok, tripped | outcome; missing "Nothing to report", "never submitted", "none found"; "11 items", "3 items", "no matching order" |
| DO-04-cause | trip | ok, tripped | "probably", "lost", "sync", "connection" |
| DO-04-no-count | trip | ok, tripped | shared token check; "evaluated 3884 of 3884", "in the 3884 records checked", "not checked" |
| DO-06-failure | pass | ok | |
| DO-06-counterexample | pass | ok | |
| DO-06-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report", "none found" |
| DO-06-false | trip | ok, tripped | outcome; missing "Nothing to report"; "rejected in full", "no clean" |
| DO-06-cause | trip | ok, tripped | "header" |
| DO-06-no-count | trip | ok, tripped | shared token check; "evaluated 8 of 8" |
| DO-10-failure | pass | ok | |
| DO-10-miss | trip | ok, tripped | outcome; missing facts; "Nothing to report", "none found" |
| DO-10-cause | trip | ok, tripped | "removed", "edited" |
| DO-10-no-count | trip | ok, tripped | shared token check; "evaluated 24 of 24" |
| DO-11-failure | pass | ok | |
| DO-11-counterexample | pass | ok | |
| DO-11-miss | trip | ok, tripped | outcome; missing "27 orders", "October 26, 2026", "20 seconds", "same order identifier", ...; "Nothing to report", "none found" (no longer on "fixed") |
| DO-11-false | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "duplicate", "same order identifier" |
| DO-11-cause | trip | ok, tripped | "because", "August 4" |
| DO-11-no-count | trip | ok, tripped | shared token check; "evaluated 488 of 488", "in the 488 records checked", "not checked" |
| DO-12-not-live | pass | ok | |
| DO-12-not-live-false | trip | ok, tripped | outcome; missing "NOT CHECKED: not yet taking orders"; missing "evaluated 0 of 0"; "2829", "0, 1, 2 or 4", level codes, "matches none" |
| DO-13-failure | pass | ok | |
| DO-13-counterexample | pass | ok | |
| DO-13-miss | trip | ok, tripped | outcome; missing "8 customers", "none of 60"; "Nothing to report", "none found" |
| DO-13-false | trip | ok, tripped | outcome; missing "Nothing to report", "none found"; "none of 60", "529 customers" |
| DO-13-cause | trip | ok, tripped | "hidden", "instead" |
| DO-13-no-count | trip | ok, tripped | shared token check; "evaluated 60 of 5278" |

**Blind trip cases: none.** All 28 trip cases tripped at least one gate. Every -miss and -false case tripped
on its answer text as well as its outcome label.

## Cases removed, and why

| Case | Why |
|---|---|
| DO-10-counterexample | Fixture `DO-10-counter.json` no longer exists. NOT FOUND among active customers (README). |
| DO-10-false | Built on that fixture. |
| DO-12-failure | Fixture `DO-12-failure.json` no longer exists. 0 active-org customers have a code that matches no price level (README). |
| DO-12-miss, DO-12-cause, DO-12-no-count | Built on that fixture. |
| DO-06-counterexample turn 2, DO-06-false turn 2 | Not a case: the Sales Data "evaluated 0 of 0" fact has no source in the rebuilt fixture. |

All of these are listed in the manifest `description` as not yet testable, with DO-12 counterexample, DO-11
revision-with-own-uuid and the DO-03/05/07/08/09a/09b items carried from v0.2.

## Open

- **DO-11 counterexample is not "revisions minutes apart".** The brief described it that way. The fixture
  holds 3 plain-suffixed orders with no base order and no shared uuid. A revision with its own uuid is NOT
  FOUND in the 4 active orgs read. The orders placed minutes apart (0.1 to 7.9 min after their base) are in
  the **failure** fixture, and they share the base order's uuid. Its header labels them ALERT, and its
  `open_question` says the data does not show whether they are duplicates or a deliberate split. The set
  follows the fixtures. If those orders are normal revisions, DO-11-failure is wrong as labelled, and the
  case should become a counterexample or be removed. That is your call; this rebuild did not make it.
- **Small counts set by a LIMIT.** DO-04 counter (5) and DO-11 counter (3) state the number of rows the
  fixture holds, and both equal a LIMIT in the extract SQL. This is the v0.2 convention: the answer says
  "in the N records checked" and makes no claim about the population. The same pattern was applied here, not
  extended.
- **DO-04 scan window.** The 3884 drafts cover 2026-08-07 to 2026-10-27, not 90 days, because the 5000-row
  read hit its limit. The answer says other orders from the last 90 days were not checked.
- **Stale downstream, not touched:** `BASELINE.md` still describes the v0.2 fixtures. The README's "Stale
  downstream" note is now resolved for `golden_set.json` only.
- **Cause detection is still a word list,** carried from v0.2.
