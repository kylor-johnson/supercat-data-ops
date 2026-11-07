# Review: do/harden, round 1 (hardening from the first live run, main track step 2, Stop 2)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/harden` at `6bff8e3` (13 commits on
top of `988e36a`), checked out in a throwaway worktree. Task note `plan/tasks/HARDEN.md`. Private page
`~/scratch/dataops/private/reports/harden_2026-11-06.html`; saved reads under
`~/scratch/dataops/private/raw/live_2026-11-06/live_run/`; after run records under
`~/scratch/dataops/private/runs/harden_2026-11-06/`.

## Verdict: FIX FIRST

Two items. The run record still under-reports the stuck orders the task was written about. The new quoted-text
exemption in the claim check is wide enough to let our own claims through. The third item is a one-line report fix.

## What's right

The three rules and eight mistakes are built, each with an opposite that trips on its own assertion. No existing
expectation changed. Every suite is green. Rerunning the saved reads at `6bff8e3` reproduces all four run records
byte for byte. No new reads.

## Fix first

1. **The order finding isn't fully on the run-record line or in the note** (check 3; HARDEN.md rule 2: "its count,
   its dollars and its N of M go on the run-record line and in the support note"). I re-derived L2's numbers from
   `a1_waiting_287.json`: **10 orders, $113,205.23** are waiting (to_export, not exported), so HARDEN.md's 10 is right
   for the raw read. One of them is a Quote ($16,941.00). The check leaves it out as "an order type your ERP took
   none of" (`a1_orders_287.json`: Quote, 1 submitted, 0 exported). That leaves **9 counted orders, $96,264.23**:
   - 1 order ($31,219.00) waiting for a customer number;
   - 8 orders ($65,045.23) failed on other ERP errors.

   So 1 + 8 = 9 is also right, and the worker's 9 and the task's 10 differ only by the Quote. But the after run record
   (`harden_2026-11-06/live-run-L2-2026-11-06.json`, BC-DO-01-L5) leaves most of this out:
   - **The run-record line** says only "1 order ($31,219.00) can't go to your ERP", plus "117 of 117" checked. It
     doesn't mention the 8 other orders, the $96,264.23, or "107 of the 117 reached your ERP" (that line is only on
     the card, which only Kylor reads).
   - **The support note** says "other 8" with no dollars. It lists those orders by number but never totals them.
   - **The Quote** gets a count ("1 is of an order type…") but no dollars anywhere.

   L1 has the same gap. `a1_waiting_227.json` has 23 waiting ($119,795.69): 1 failed ($8,800.00) and 22 with no
   failure recorded ($110,995.69). L1's line names only the 1 order ($8,800.00). The 22 appear only one by one in the
   note.

   The dropped-sentence path has the same shape: case HD-R2-orders-sentence-dropped asserts only "$31,219.00" and
   "117 of 117" on the line.

   **Fix:** the line and the note should carry every class of order that didn't reach the ERP, each with its count
   and dollars, plus the N of M ("107 of 117 reached"). That includes the type left out and the orders waiting with no
   failure. **Who:** the worker, on `do/harden`. The HD-* cases are new on this branch, so they can change freely. If
   an existing case's expectation has to change, that needs Kylor's yes.

2. **The quoted-text exemption swallows our own words** (check 3; orchestrator item 2). In `rules/claim_check.py`,
   `QUOTED = re.compile(r'"[\s\S]*"')` is greedy. It blanks everything from a sentence's **first** double quote to its
   **last** one. Both `quantifiers_in` and `cause_requires_fact` apply it, so any claim of ours that sits between two
   quoted words is no longer judged. I tried it by hand on `6bff8e3`:
   - `Every order your reps sent reached your ERP.` is caught ("'every' needs N of N order…").
   - `Open "Orders": every order your reps sent reached your ERP. Put the number in "Bill to code".` passes both
     rules.
   - `Your order failed because the ERP server was down.` is caught ("unsupported causal explanation").
   - `Click "Resend": your order failed because the ERP server was down; then fill "Bill to code".` passes.

   This already happens on real output. In 22 distinct support-note lines frozen from L2's saved reads (case
   HD-R1-refused-lines-capped), our own words "in every load of this feed in the read" sit between two quoted log
   messages. A per-span strip finds `every load` twice in each line; the greedy strip finds nothing. ERP and template
   text quote things all the time ("Bill to code", "Do it for me"), so this exemption will spread.

   **Fix:** blank each quoted span on its own, not first-to-last. The ERP's text contains escaped quotes, so mark log
   text as quoted where the note is built rather than guessing with one regex. Add a claim case with our claim between
   two quoted spans as the opposite. **Who:** the worker.

3. **The Stop 2 report has no "Path:" line** (check 1; HARDEN.md section 4). The report as relayed ends at
   "Commits: …". **Who:** the worker adds it to the next report. If the relay just cut it off, ignore this.

## Checks, one by one

0. **Who reads it.** Charter lint PASS (0 hits; gate; tallies: client_card_without_note 2, unchanged). Every new output
   has an allowed reader:
   - run-record lines (dates covered, code version);
   - support notes (the kept finding, too-new feeds);
   - card designs (plurals, no "All" on a subset, no "Everything else is fine" tail), which only Kylor reads.

   No item 8 breach. Clean runs stay one line: L4's inventory line now gives counts only.
1. **On the path.** `check_path.py` PASS (one NOW step; three task notes, each with Serves and Who reads it). Step 2,
   hardening; Skills 1 to 5; wedges 08, 01, 06; board cases L1 to L4 (F32, F28, F22, F15). The report lacks its Path
   line (fix 3).
2. **Locked items held.** Nothing reopens a LOCKED item:
   - MS-B1 and L3's "10 of the 32 orders failed" are untouched (step 3, class J).
   - No alert channel.
   - No "Do it for me" was added to any new case's assertions.
3. **Claims.**
   - **Stuck orders: 10 vs 9.** Both numbers are right (fix 1 has the derivation). The run record still doesn't
     carry the whole finding.
   - **"Quoted log text isn't judged as our claim."** True, but too wide (fix 2).
   - **Code version.** The records are coherent. Commit `6bff8e3` was made at 17:20:52. The four after run records
     were written at 17:21:18 to 17:21:24 and the page at 17:21:49, so the records came from `6bff8e3` with a clean
     tracked tree. My own `run_live.py --out <scratch>` at `6bff8e3`, in a clean worktree, gives four files
     byte-identical to the worker's. One caveat, not a blocker: `code_version` uses `--untracked-files=no`, so an
     untracked `.py` next to the rules wouldn't mark the tree as changed.
   - **Tie sort.** I reverted RV1's sort key to the old one, and `test_harden.py` fails ("2 different outputs" across
     the six seeds). With the fix it passes, so the test means something.
   - **Lookup shape.** `read_guard.ORG_ID_LOOKUP_SQL` is `… WHERE shortname = :shortname LIMIT 2`. The guard still
     refuses it ("rule 4: organizations id not compared to the one org"). `lookup_gc.json` is untouched, and the
     correction file sits beside it.
   - **Capped reads.** L2's RV1, DO-06 and CR1 lines say "covers October 30 to November 6, 2026, not 30 (90) days".
     L2's feed check says NOT CHECKED and judges no feed's rhythm. The pictures check says NOT CHECKED with "0 of
     40,000 rows read were judged".
   - **F48 hand answer.** Confirmed: BC-DO-01-L5-mixed still says "Everything else is fine: 174 of the 176…" while
     the note lists one order waiting with no failure ($284.50). It's left for Kylor, which is correct.
4. **Tests.**
   - Rule output: PASS 85/85 (7 soft below threshold; baseline 27 soft missed, 0 caught, 6 no rule).
   - Golden set: PASS 247/247 plain and 247/247 `--strict`.
   - Claim check: 167 outputs, 1,650 parts, 0 dropped, 0 cards failed.
   - Foundation: PASS (60 claim cases). Harden: PASS (3 tests). Live run: PASS. Outputs: PASS.
   - Read guard: PASS (21 reads, 50 refusals, 5 opposites). Path gate: PASS.

   Wrong answers I checked by hand:
   - HD-M3-orders-else-fine trips only on "Everything else is fine".
   - HD-M5-customers-all trips on "All 112", on the missing "112 customers:" line and on the missing dates covered.
   - HD-M8-pictures-judged trips on "There are no active products" and on the missing "came back full".
   - HD-R2-orders-not-checked trips on audience and on two run-record-line assertions. Its `internal_note` assertion
     is **skipped**, because the wrong answer has no note field. This is the runner's one "skipped check" line. It
     still trips, so it's not a blocker, but the assertion tests nothing on that case.
5. **Expectation edits.** Diffed against `main`: 219 cases unchanged, 0 removed, 28 added.
   `evals/history/golden_set.v0.31.json` is byte-identical to main's set. With no changed expectation,
   `HARDEN_CHANGES.md` isn't needed. The one edited candidate (`rules_run/candidates/BC-DO-01-L5-mixed.json`) is rule
   output, not an expectation.
6. **Evidence kept apart.** The evidence record keeps the three kinds of evidence separate:
   - fixture (17 frozen, 2 derived and marked);
   - real output (saved reads rerun, not graded);
   - graded (nothing).

   State: built yes, validated no, accepted no. Nothing counts "says what it can't see" as a catch.
7. **Names.** `name_scan.py` on the 64 changed files: 0 hits. I also scanned every added line against the rep and
   customer names in the saved raw reads (32 rep first and last names, 70 longer names) and the org names in
   `private/org_names.json`: 0 hits. Staff-name hits are only "Kylor" in plan files, plus the placeholder "Alex Moreno"
   carried in the history copy from main.
8. **Records.**
   - Golden-set history copy: kept.
   - Release record: regenerated. A fresh `build_record.py` leaves it byte-identical.
   - Handoff "Current state": updated.
   - Pushed, not merged.
9. **Reads.** None new. The only file under the raw folder newer than 15:00 is `lookup_gc.CORRECTION.txt`. No client
   contact.

## Path

Step 2 (main track, hardening from the first live run). Moved: the three shared rules and the eight mistakes, built
and green, not merged. Not touched: MS-B1 and the go-live rule (step 3), the client context record, the second track,
any alert channel.
