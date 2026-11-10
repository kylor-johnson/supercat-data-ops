# Review: do/context-record, round 1 (main track step 3, the client context record)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md` (main at `5cc9cec`). Branch `do/context-record`
at `7737656` (`b836229` the work, `7737656` the release record), in a throwaway worktree, removed after. No database
reads. Numbers re-derived from the saved 2026-11-06 reads (`private/raw/live_2026-11-06/live_run/`) and the before and
after run records (`private/runs/context_2026-11-10/`). One call transcript read, read-only (the L1 go-live call).

## Verdict: FIX FIRST

## What's right

The record clears all three known false alarms on the saved reads, and every number I re-derived matches. The five
source lines I spot-checked say what their sources say. Every suite is green, and all 21 changed golden cases are
logged in REGROUND_CHANGES.

## Fix now

1. **A clean run's run-record line calls itself a finding. The golden set freezes it as the right answer.** Who: the
   builder.
   - **Where.** Golden case `CR-T1-type-never-sent` (expect pass, outcome `useful_empty`, audience support). Its
     `run_record_line` reads "Orders to the ERP: clean, see the support note. A finding whose card failed the claim
     check: the support note names the sentence dropped." Its note ends "Dropped from the card by the claim check
     (quantifier_covers_set: 'every' needs N of N ... submitted=33 ... exported=32): 'Every order that reached
     SuperCat from your reps in this period reached your ERP'". No other pass case, on main or the branch, carries
     `head_kept`.
   - **Cause.** On a clean run, A1 v0.7 still uses `headline_nothing` (`rules/a1_push_not_resent.py:462`), which cites
     `orders.submitted` against `orders.exported`. Once the record excludes an unsent order of a type the client never
     sends, submitted is one more than exported. The claim check drops the headline, and `_typed_result`
     (`a1_push_not_resent.py:807-809`) falls back to `templates.json:194` `head_kept`. So the case LOCKED 26 calls for
     ("never stuck") comes out labelled a finding whose card failed. The real L3 reads have no unsent HFC, so this
     isn't on any saved-read output today. It will be on L3's first real HFC order.
   - **Fix.** When the only orders not in the ERP are of types the record excludes, the clean headline counts and
     cites the counted set (for example 32 of 32 counted orders, with the excluded order on its own line, as the
     body already does). Then regenerate CR-T1's right answer. CR-T1 is a new case, so no item 9 class applies. Keep
     `CR-T1-type-as-stuck` tripping.

## Fix in the next step

- **L1's 22 orders from before go-live are still in two counts.** In `after/live-run-L1` BC-DO-01-L5, the run-record
  line reads "Not in your ERP: 24 orders ($119,795.69 ...)", and those 24 include the 22 it also calls "not counted".
  The client card still reads "881 of the 905 orders ... reached your ERP". Unchanged from before, so not a
  regression. But the done-when ("clears L1's June orders") holds only for the listing, not the ratio.
- **FS1 lines still say "NOT CHECKED until the health record is built".** See `after/live-run-L1`, L2 and L4,
  BC-DO-09. LOCKED 25 replaced the health record with the context record.
- **L2 dropped "sent before go-live: NOT CHECKED" on an Inferred go-live.** The go-live is L2-P2, "before
  2026-05-10", labelled Inferred. The line should carry the label, as FS1 does for an Inferred rhythm.
- **The run records name commit `267d254` (tree_changed), not the branch.** Already carried to the rerun (task note
  3b).

## Defer

None new. The builder's KNOWN_LIMITS rows 4 (null file stays soft) and 5 (intent marks read by no check) stand.

## Re-derived (from the saved reads)

- **L2's refused Quote.** Order `151790-080726-1`: Quote, $16,941.00, created 2026-08-07. That is after L2-P2's
  "before 2026-05-10". On `a1_failed` (org 287), num_failures 1, is_exported false, to_export true, and its one error
  is the ERP's "No records found for the specified ShipTo", so its latest try was refused on the client's own data
  and it is still unexported. The skip setting is false on `l4_held_287`. $66,596.00 + $16,941.00 = $83,537.00. The
  card lists 4 orders and has no NOT CHECKED or can't-see wording.
- **L1's 22 orders before go-live.** `a1_waiting_227` has 23 rows. 22 have created_at before 2026-10-13, all with 0
  failures, summing to $110,995.69. The 23rd is the $8,800.00 order of Oct 27, which stays on the card. One failed
  try before go-live (Oct 1, exported later) matches "1 order failed a try on October 1".
- **L1's feed misses.** On `ledger_counts_227` (143 rows, under the 500 limit), by UTC day from Oct 20 to Nov 6:
  Customers missed Nov 2, 3 and 5; Inventory missed Oct 21 and Nov 3. 18 days x 2 feeds = 36 scheduled loads, 5
  missed. That matches the run-record line. Both stay in the support note, with no card.
- **L3's build tries.** `a1_failed_302` has 10 orders, created Oct 17 to Oct 28, all exported later. All fall before
  L3-P3's Oct 30.
- **L4's inventory.** `ledger_counts_273` shows Inventory on 91 of 91 days, Aug 8 to Nov 6, mostly at 06:00-06:01
  UTC (L4-D1). L3's only inventory load is 2026-08-12 (L3-D4).

## Sources spot-checked

- **L1-P2, L1-P3** (transcript `T-L1-1013`, read via the transcript tool). The export type was still Pull at the
  start of the call and was switched to the QuickBooks push during it. The first test order had not exported by the
  call's end. Both match.
- **L1-P1.** An Estimate, with manual approval wanted, per the call. Matches.
- **L1-D1, L1-D5.** A nightly sync of customers, inventory and orders, set up as a next step on the call (so
  `watch_from` Oct 20 is defensible). Products load only when the products file and its sentinel file are uploaded.
  Both match.
- **L2-R2.** The skip setting is off on the saved read. Matches.

## Who reads it

Cards in the after runs: L1 BC-DO-01-L5 is unchanged. L2 BC-DO-01-L5 now has 4 orders, and the change is ordered by
LOCKED 34. L2 BC-DO-06 and L3 BC-DO-06 are unchanged. L2 BC-DO-11's "can't see" is unchanged from before and outside
this stop. The new lines ("during the build, not counted", nightly misses, HFC "how it landed: NOT CHECKED") are on
run-record lines and support notes only. The charter lint gives 0 hits.

## Suites (on the branch tip)

- **Rule output:** 102/102. 29 soft misses, 0 caught, 14 cases with no rule.
- **Factory runner:** golden set 281/281 plain, and 281/281 `--strict`.
- **Claim check:** 212 outputs, 1902 parts, 0 dropped, 0 cards failed.
- **Gates:** charter lint PASS (0 hits); read guard PASS; foundation PASS (incl. ledger); outputs PASS; live-run
  PASS; context-record PASS (12 refusals); harden PASS; path gate PASS.
- **Name scan:** `--all` 487 files clean; branch commit messages clean.
- **Golden set against main:** 259 to 281 cases, 21 changed, all 21 logged, 0 removed.

## Records

The history copy `golden_set.v0.34.json` is kept. The release record is regenerated. The branch is pushed, not
merged. `plan/SESSION_HANDOFF.md` "Current state" is the orchestrator's file, so it is not touched here.

## Path

Step 3. Moved: the client context record (L1 to L6, the loader, the 12 refusals), A1 v0.7, FS1 v0.3, OW1 v0.5, and 22
new cases. Not touched: step 4 (portal imports, Admin settings), the step 5 rerun, and reads for L5 and L6.
