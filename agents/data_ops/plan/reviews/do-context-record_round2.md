# Review: do/context-record, round 2 (main track step 3, the client context record)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/context-record` at `a4aa355`
(`0427b2f`, `e4d6a5e`, `a4aa355` on main `f12229f`), in a throwaway worktree, removed after. Round 1
(`do-context-record_round1.md`) read first; its settled findings are not reopened. No database reads. Numbers
re-derived from the saved 2026-11-06 reads (`private/raw/live_2026-11-06/live_run/`) and the regenerated run records
(`private/runs/context_2026-11-10/`).

## Verdict: FIX FIRST

## What's right

All four round 1 fixes hold in the code and on the saved-read outputs. L1's "2 orders" and "881 of the 883" re-derive
exactly, CR-T1 is clean with its excluded order on its own line, and the golden diff against v0.35 touches only CR cases.

## Fix now

1. **A run-record line credits the client context record with an exclusion the record didn't make, and gives a
   different N of M from its own card.** Who: the builder.
   - **Where.** Golden case `CR-U1-types-unknown` (expect pass; the record's order-type line is Unknown). Its card
     reads "107 of the 117 orders that reached SuperCat from your reps in this period reached your ERP". Its
     run-record line reads "Not counted (client context record): 1 of an order type your ERP took none of in this
     period ($16,941.00). 107 of the 116 counted orders ...; 1 not counted". The record didn't exclude that Quote.
     Today's guess did (the scenario says so), so the source is wrong. And one run now gives two denominators, 116
     and 117.
   - **Cause.** `rules/a1_push_not_resent.py` `_apart_lines` (from line 549) always treats `skipped` as excluded once
     a record exists. But `out_rows` (line 293), which sets the card's `orders.counted`, leaves `skipped` out when
     `rule is None`. The two disagree whenever the record's type line is Unknown and a type is guessed out.
   - **Fix.** Give `_apart_lines` the same exclusion set as `out_rows`. A guessed-out type stays in the not-in-ERP
     list, as before, when the record doesn't name the rule. Then regenerate CR-U1's right answer. It's a new case,
     so no item 9 class is needed. Pin "107 of the 117" on its run-record line, and assert the line doesn't credit
     the record. No saved-read output has this today (no "took none of" in `after/`), but L5 or L6 at the rerun
     could.

## Fix in the next step

- **The L1 client card says "the client's rules".** The card reads "22 not counted (from before the order push went
  live, or of an order type the client's rules don't send)" (`templates.json` `else_count_ctx`). That's third person
  on a client card, and it gives an either/or reason where the record knows which one applies. This is wording, not
  wrong.
- **OW1's support note still says "collection counts in earlier loads (the health record will keep each run's)".**
  See `after/live-run-L4`. LOCKED 25 replaced the health record. It's in a support note only, and round 1's fix 3
  covered FS1 only.
- **L1's "2 orders" include one that neither the stuck read nor the waiting read lists.** Its date is unknown, so it
  could also be from before go-live. `a1_orders_227`: 905 submitted, 881 exported. `a1_waiting_227` (23 rows) plus
  `a1_failed_227` (1 unexported) list 23 orders. Name it at the step 5 rerun.

## Defer

None new.

## Re-derived (from the saved reads)

- **L1, 2 orders not in the ERP, and 881 of the 883.**
  - `a1_orders_227` shows 905 submitted and 881 exported, so 24 orders are not in the ERP.
  - `a1_waiting_227` has 23 rows. 22 have created_at before 2026-10-13, all with 0 failures, summing to
    $110,995.69. The 23rd is an order (number masked) ($8,800.00, Oct 27, 1 failure), which is also the only unexported
    row in `a1_failed_227` (25 rows, 24 exported).
  - Not counted: 22. Counted: 905 − 22 = 883. Not in the ERP: 883 − 881 = 2, which is the $8,800.00 order plus one
    order that neither read lists.
  - The run-record line, the card and the note all match.
- **L2's go-live line** (fix 4). The line reads "Order push go-live: before May 10, 2026 (client context record
  L2-P2, Inferred; sources PR-2420, R-1106-a1_failed); every refused order is dated after it."
  - `a1_failed_287` has 10 unexported orders, created 2026-06-03 to 2026-10-19, totalling $113,205.23.
  - `a1_orders_287`: 117 submitted, 107 exported.
  - Matches "Not in your ERP: 10 orders ($113,205.23)" and "107 of the 117 counted".

## The four fixes, checked

1. **CR-T1.** The answer and the run-record line read "Every counted order ... reached your ERP" and "32 of the 32
   counted orders ...; 1 not counted", with "Not counted (client context record): 1 of an order type the client's
   rules don't send to the ERP ($1,250.00)". There's no `head_kept` fallback.
   - **Quantifier.** The headline cites `orders.counted` = `orders.exported` = 32 (`headline_nothing_ctx`), so the
     whole counted set was counted (LOCKED 10).
   - **The opposite.** `CR-T1-counted-type-finding` is a card naming `100001-110326-1`.
   - **The wrong answer.** `CR-T1-type-as-stuck` still trips by hand ("[Needs action]" and the order number are on
     its answer).
2. **Excluded orders leave the totals.** See L1 above. `CR-W1-listed-as-waiting` trips by hand on 6 of its 8
   assertions ("881 of the 905" present, "22 waiting more than a day" present, "881 of the 883" absent).
3. **Feed line.** No "health record is built" line is left in `after/` L1 to L4 (it's in every `before/`). Each
   after run prints "Feeds the client context record doesn't confirm as nightly or daily aren't watched for misses:
   NOT CHECKED" (`check.yml` `when: context`). The 13 no-record cases are unchanged (KNOWN_LIMITS row 6).
4. **L2's Inferred go-live.** The line is on the run-record line and in the note, with the declared not-checked line
   `refused_live_inferred`.

## Who reads it

- **Client cards in `after/`:** L1 BC-DO-01-L5, L2 BC-DO-01-L5, L2 BC-DO-06, L3 BC-DO-06 and L2 BC-DO-11.
- **NOT CHECKED or can't-see wording on a client card:** none. L2 BC-DO-11's "reps can't see them" is unchanged from
  `before/` and describes the reps' iPads.
- **The new lines:** "Not counted", "Order push go-live" and the feed line are on run-record lines and support notes
  only.
- **Charter lint:** 0 hits.

## Expectation edits

- **Golden v0.35 to v0.36 (this round):**
  - **Added:** 1 case, CR-T1-counted-type-finding.
  - **Changed:** 10 cases, all CR-N1, CR-Q1, CR-T1, CR-U1 or CR-W1.
  - **Removed:** none.
  - **History copy:** `golden_set.v0.35.json` is identical to `e4d6a5e`'s golden set.
- **Against main (259 to 282 cases):** 23 cases added, and 21 pre-step-3 cases changed, each logged in
  `REGROUND_CHANGES.md`:
  - D: DO-01-counterexample and DO-01-false.
  - H: BC-DO-08-normal and MS-S2c-drift.
  - J: MS-B1-failed-pushes.
  - K: 16 cases (HD-R2 2, HD-M2 3, HD-I27 8, HD-M3 3).

## Suites (on the branch tip)

- **Rule output:** 103/103 (8 soft below threshold). 29 soft misses, 0 caught, 14 cases with no rule.
- **Factory runner:** golden set 282/282 plain, and 282/282 `--strict`.
- **Claim check:** 214 outputs over 128 pass cases, 1924 parts, 0 dropped, 0 cards failed.
- **Gates:**
  - Charter lint: PASS, 0 hits.
  - Read guard: PASS (21 reads, 50 refusals).
  - Foundation: PASS. `test_ledger` passes when run from `rules/`, but not under `-I`.
  - Outputs, live-run and harden: PASS.
  - Context record: PASS (6 records, 12 refusals).
  - Path gate: PASS.
- **Name scan:** `--all` 491 files clean. Branch commit messages clean.

## Records

- **Release record:** regenerated, and names golden set v0.36.
- **The run records:** they name `e4d6a5e` with tree_changed (carried to the rerun, as in round 1).
- **The branch:** pushed, not merged.

## Path

Step 3. Moved: round 1's four fixes (counted headline, exclusions out of totals, context-record feed line, Inferred
go-live line), one new case. Not touched: step 4 (all load types, LOCKED 35 and 36 now on main), the step 5 rerun,
and reads for L5 and L6.
