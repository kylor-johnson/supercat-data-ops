# Review: do/every-load, round 2 (main track step 4)

Reviewed 2026-11-10 (main at `e4da02330`), branch `do/every-load` at `b379569bb`. **Not an independent review:** the
same session wrote round 1, made the fix (on Kylor's word, "do it here if it's not drifting") and checked it here.
A fresh reviewer has not read the fix. No database reads.

## Verdict: STAMP

"Fix now" is empty.

## Round 1's fix holds

- On the saved L1 read, re-run with the branch's code: 136 of 136 loads have a line. The 23 Customers, Inventory,
  Portal Invoices and Portal Orders loads before 2026-10-20 say "who moved it: NOT CHECKED (before Oct 20, when the
  client data map's mover took over ...)"; the 73 from that day name the job. None of the ten lines round 1 named
  credits the job any more.
- The other five clients' every-load output is identical to round 1's, compared whole.
- The golden set gained two cases and changed none (diffed case by case against `74517b656`): `LOAD-mover-since`
  passes and `LOAD-mover-before-since`, the branch's earlier answer, trips on the pair's own assertion.
- Only `context/L1.json` changed among the records: four lines gained `since` and the saved read that dates it.

## Suites on the branch

Golden set 343/343 plain and `--strict`; rule output 133/133 (27 soft missed, 0 caught, 14 no rule); claim check 249
outputs, 0 dropped; read guard 26 reads, 57 refusals, 7 opposites; context test 17 refusals; foundation, outputs,
harden and live-run tests PASS; path gate PASS; charter lint PASS, 0 hits; name scan clean on the changed files and
both commit messages.

## Fix in the next step (carried from round 1, unchanged)

The every-load check isn't in `run_live.py`; the release record isn't regenerated and its SPEC doesn't list EL1; the
confirm-once mark for expected patterns (needs a LOCKED item first); findings written so a person can read them; the
single-load grammar slip. SWEEP-1's soft-to-gate change is now logged.

## Defer

KNOWN_LIMITS row 13 stands (the mover comes from the map, never from the load). Row 4 leaves the list with this merge.

**Path:** step 4. Moved: the fix reviewed and stamped. Not touched: main until the merge.
