# Review: do/harden, round 2 (hardening from the first live run, main track step 2, Stop 2 after round 1's fixes)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/harden` at `5cdf11f` (7 commits on top
of round 1's `6bff8e3`), checked out in a throwaway worktree. Task note `plan/tasks/HARDEN.md`; round 1 review
`plan/reviews/do-harden_round1.md`. Saved reads under `~/scratch/dataops/private/raw/live_2026-11-06/live_run/`.

## Verdict: FIX FIRST

The new order line doesn't add up on L1: it says 23 orders aren't in the ERP and 881 of 905 reached it, but
905 − 881 = 24. One order the reads show as not reached is counted nowhere, and case HD-M3 now pins both numbers.
On L2, one of the "8 failed on other errors from your ERP" never reached the ERP. Round 1's quoted-span fix works on
both of round 1's hand sentences. One claim in the report doesn't hold on the live run record: the "every load"
lines are judged and kept, but the record doesn't list them.

## What's right

Round 1's two hand-made false sentences are now caught. No existing expectation changed. Every suite is green. A
wrong answer's empty note is now scored, and an untracked `.py` marks the tree as changed. My `run_live.py` rerun at
`5cdf11f` matches the worker's four run records byte for byte.

## Fix first

1. **L1's "Not in your ERP" line leaves out one order** (check 3; HARDEN.md rule 2, "its count, its dollars and its
   N of M"; orchestrator item 1). I re-derived the numbers from the saved reads:
   - `a1_orders_227.json` (submit date, 180 days, last 24 hours left out) says 905 submitted, 881 exported. So 24 are
     not in the ERP.
   - `a1_waiting_227.json` (created_at from May 10, `to_export AND NOT is_exported`) has **23** rows, $119,795.69:
     1 failed ($8,800.00) and 22 with no failure ($110,995.69). The 23 and their dollars are right.
   - `a1_failed_227.json` shows only one order that failed and isn't exported (the $8,800.00 one). So the 24th order
     has no failure recorded.
   - `l4_held_227.json` counts 0 held only from August 13 (487 submitted, 473 exported). The waiting rows from August
     13 on number 13, so 14 − 13 is the same one order missing there too.

   So the 24th order is either held back (`to_export` false) before August 13, or was created before May 10 and
   submitted later. Neither read lists it, so its dollars aren't in any saved read. Nothing is counted twice. The
   line says "Not in your ERP: 23 orders ($119,795.69) … 881 of the 905 … reached your ERP", and 23 + 881 = 904. The
   note says the same. Case HD-M3-orders-waiting asserts both "Not in your ERP: 23 orders ($119,795.69)" and "881 of
   the 905", which freezes the gap.

   L2 closes: 117 − 107 = 10, and `a1_waiting_287.json` has those 10 rows ($113,205.23 = $31,219.00 + $65,045.23 +
   $16,941.00). It closes there only because the two reads happen to match. `not_reached_lines` in
   `rules/a1_push_not_resent.py` never compares its count with submitted − exported.

   **Fix:** the line and the note account for every order that submitted − exported says isn't in the ERP. Any
   order the waiting read doesn't list gets its own count, and its dollars are NOT CHECKED (the reads' windows
   differ: submit date vs created_at, the last 24 hours, `to_export`). For L1 the line should read 24 not reached:
   the 23 listed with their dollars, plus 1 the waiting read doesn't show, dollars NOT CHECKED. HD-M3 then pins
   numbers that add up. No new reads. **Who:** the worker.

2. **"8 failed on other errors from your ERP" includes one order the ERP never answered** (check 3). Order
   151856-101926-56 ($495.00, October 19) has one message only: "Warehouse custom field is required". That message
   is SuperCat's own exporter check, not the ERP's reply
   (`supercat_server` HEAD `app/services/<L2 exporter>/order_exporter.rb:67`, `errors << 'Warehouse custom field is
   required' if warehouse.blank?`, read with `git grep` only). The other seven each have an ERP "400 Bad Request"
   among their messages. **Fix:** word the class so it's true of all eight (for example "8 failed on other errors,
   from your ERP or from SuperCat's own checks before sending"), or split it. Update HD-R2 and HD-M2's asserted text
   to match. **Who:** the worker.

3. **The "every load" lines are judged and kept, but the live run record doesn't list them** (orchestrator item 2).
   In code: `claim_check.unquoted` now leaves "in every load of this feed in the read" visible, and
   `quantifier_covers_set` fails on each of those lines. On L2's RV1 note (contract BC-DO-03), 18 claims fail with
   "'every' needs N of N load, above 0". BC-DO-03's `check.yml` doesn't list `quantifier_covers_set` in
   `claim_rules`, so the parts are kept and listed in `Outcome.quantifiers` as "not covered: …". That list reaches
   only `run_rules.py`'s tally ("134 sentences on typed cards not covered"). The live run record doesn't use it:
   `common.quantifier_record` returns `{"rule": "run on the typed cards", "sentences": []}` for every typed run
   (`rules/common.py:334-335`). So L2's RV1 record shows an empty list, and `grep "not covered"` finds 0 hits in all
   four live run records. For the live run, "kept and recorded, never passed" is false: the lines are kept, aren't
   recorded, and the record reads as clean.

   This code is from before this branch (main has the same line). It's in scope here because the round 2 report
   leans on that claim. **Fix:** `quantifier_record` carries the claim check's `Outcome.quantifiers` for typed cards,
   so the record lists those 18 lines. If the worker would rather not, the report stops calling them recorded.
   **Who:** the worker.

Not blocking, for the worker's next pass:
- **The log-words path can still let our words through in two ways** (orchestrator item 3). I tested both on
  `5cdf11f`:
  - The cited log text is blanked anywhere in the sentence, not only inside quotes (`unquoted`, `text.replace(v, "
    ")`). A claim that cites an `export_error` fact whose value is "every order your reps sent reached your ERP"
    passes with `Then every order your reps sent reached your ERP.` Both rules skip it. The value would have to come
    from the ERP word for word, so it's unlikely, but blanking only `"<value>"` closes it.
  - A quoted span with one stray quote that isn't a cited log fact shifts the pairing.
    `The ERP said "Bad "x" and every order your reps sent reached your ERP; see "Orders".` passes; the same
    sentence with `"Bad x"` is caught. The same shape with an unsupported cause also passes `cause_requires_fact`.

  Real output: across all 883 typed claims in the four live runs, no line has an odd number of quotes once the cited
  log words are blanked. So nothing escapes today.
- **For Kylor, a wording question on the card design, not this branch.** L2's $31,219.00 order is classed "waiting
  for a customer number" because its ERP message contains "customer number" (`a1_push_not_resent.py:91`). The
  message is "Customer number: C0002. No records found for the specified ShipTo = 1." The order's own
  customer_num is blank, but the ERP names a number and complains about the ship-to.

## Checks, one by one

0. **Who reads it.** Charter lint PASS (0 hits; gate; tallies: client_card_without_note 2, unchanged). The new
   "Not in your ERP" line goes on the run-record line and in the support note. The card (Kylor only) is unchanged.
   No item 8 breach.
1. **On the path.** `check_path.py` PASS. Step 2, hardening; Skills 1 to 5; wedges 08, 01, 06; board cases L1 to L4.
   The report as relayed has no "Path:" line. If the relay just cut it off, ignore this.
2. **Locked items held.** Nothing reopens a LOCKED item. MS-B1 is untouched and there's no alert channel. F48's hand
   answer still says "Everything else is fine", and three existing cases' rule output gained the new line while
   their hand answers didn't. Both are left for Kylor, which is correct: neither is an approved class of edit.
3. **Claims.**
   - L2: 10 orders, $113,205.23 = 1 ($31,219.00) + 8 ($65,045.23) + 1 Quote ($16,941.00); 107 of 117. Re-derived;
     right (but see fix 2 on the label).
   - L1: 23 orders, $119,795.69 = 1 ($8,800.00) + 22 ($110,995.69) is right for the waiting read, but 881 of 905
     leaves 24 (fix 1).
   - Round 1's two sentences, by hand on `5cdf11f`. All four are now dropped:
     - `Every order your reps sent reached your ERP.` is dropped by quantifier_covers_set, and so is the version
       between "Orders" and "Bill to code".
     - `Your order failed because the ERP server was down.` is dropped by cause_requires_fact, and so is the version
       between "Resend" and "Bill to code".
   - Code version: an untracked `.py` marks the tree as changed and an untracked note doesn't (`test_harden.py`).
     The run records name `5cdf11f`, tree changed: no. My rerun of the saved reads is byte-identical to
     `~/scratch/dataops/private/runs/harden_2026-11-06/`.
4. **Tests.**
   - Rule output: PASS 85/85 (7 soft below threshold; baseline 27 soft missed, 0 caught, 6 no rule).
   - Golden set: PASS 247/247 plain and 247/247 `--strict`, with no skipped checks.
   - Claim check: 167 outputs, 1,650 parts, 0 dropped, 0 cards failed.
   - Foundation: PASS (63 claim cases). Read guard: PASS (21 reads, 50 refusals, 5 opposites). Harden: PASS (3
     tests). Live run, outputs and path gate: PASS.

   Wrong answers checked by hand:
   - HD-R2-orders-not-checked trips on audience, the line and **the note** (its `internal_note` is now `""` and
     scored, no longer skipped).
   - HD-M3-orders-else-fine trips on "Everything else is fine" and on the missing "Not in your ERP" line and note.
5. **Expectation edits.** I diffed the golden set against main: 219 unchanged, 0 removed, 28 added (all HD-*).
   `history/golden_set.v0.31.json` is byte-identical to main's set. Against round 1, 8 HD cases changed: new
   assertions on the order line and note, and an empty `internal_note` on wrong answers. They're new on this branch,
   so they're free to change.
6. **Evidence kept apart.** The evidence record still separates fixture, real output (rerun, not graded) and
   graded (none). Built yes, validated no, accepted no.
7. **Names.** `name_scan.py` on the 17 changed files: 0 hits. Added lines checked against `private/org_names.json`
   and the rep and customer names in the saved order reads: 0 hits.
8. **Records.** History copy kept. A fresh `build_record.py` leaves the release record byte-identical. Handoff
   "Current state" updated. The private page names `5cdf11f`. Pushed, not merged.
9. **Reads.** None new. No file under `private/raw/` is newer than round 1's correction note. No client contact.

## Path

Step 2 (main track, hardening from the first live run). Moved: round 1's fixes. The order line and note now carry
every class, and the quoted-span check judges our own words. The untracked-code rule and the scored empty note are
in. Not touched: MS-B1 and the go-live rule (step 3), the client context record, the second track, any alert channel.
