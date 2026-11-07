# Review: do/live-run, round 1 (the live run of Skills 1 to 5 on four clients, main track step 5, Stop 2)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/live-run` at `3c4383e` (one commit
on top of `4414c8f`; main has since moved to `41e9fbe`, orchestrator files only). Task note `plan/tasks/LIVE_RUN.md`,
ending at Stop 2 (its Stop 3 is folded into later tasks by `41e9fbe`). Private page
`~/scratch/dataops/private/reports/live_run_2026-11-06.html`; reads under
`~/scratch/dataops/private/raw/live_2026-11-06/live_run/`; run records `~/scratch/dataops/private/runs/live-run-L*-2026-11-06.json`.

## Verdict: FIX FIRST

One item: the release record wasn't regenerated. Everything else holds, and it's a one-command fix.

## What's right

The runner covers all nine checks and reproduces the stored run records from the saved reads. The 40 reads match
Kylor's approval exactly, counted from the worker's own session log. A check that failed its own claim check (L2's
order-push card) is NOT CHECKED, not passed. Every suite is green.

## Fix first

1. **The release record is stale for this branch's own files** (check 8). Running `python3 -I
   agents/data_ops/releases/build_record.py` on `3c4383e` changes `releases/data-ops-v0.yaml` in 22 lines: new hashes
   for `rules/run_live.py` and `rules/run_rules.py`, and `evals/extract/live_run_freeze.py` added as a source. The
   commit touches nothing under `releases/`. Main's own stale line (`CHARTER.md`, from the orchestrator's `4414c8f`)
   also gets fixed by the same run. **Who:** the worker reruns it on `do/live-run`, runs the suites, commits and pushes.
   Then any reviewer can stamp it without another full round: the only thing to check is that the yaml is
   byte-identical after a fresh run.

## Checks, one by one

0. **Who reads it.** Charter lint PASS (0 hits; gate). Outputs in the four run records:
   - Every clean result is its run-record line.
   - A support note appears only where there's something to explain: customers recovered earlier (L1, L3), F22's
     failed tries (L3), and a check that couldn't run (the feed check at L1 to L3, sent-and-stored at L4).
   - The four client cards (L1 push, L2 customers, L2 and L3 sent-not-stored) are designs on the private page. Each
     has a question.
   - No card says "in your account". No card carries can't-see or not-checked wording. The one "can't see" hit is
     "reps can't see them", which is about the client's reps, not about what we checked.

   No item 8 breach.
1. **On the path.** Path gate PASS. The work is step 5, pulled forward (LOCKED 24): Skills 1 to 5, the
   evaluate-on-real-output gap, wedges 08/01/06, board cases F22, F32, F15 and F28. The commit's stop report sits in
   the handoff and the evidence record.
2. **Locked items held.** Nothing is reopened. The F22 failed tries are named for support, per item 10 as it stood
   at the branch's base. LOCKED 25 and 26 came later (`41e9fbe`). As told, they aren't held against this branch. The
   live-run test pins "10 of the 32 orders failed on a try to NetSuite" in L3's note, so the hardening task will have
   to change that line under class J.
3. **Claims.** Re-derived from the raw rows:
   - L3 sent-not-stored: 39 sent, 33 stored, 6 open with nothing stored. That matches "6 orders", and "39 of 39".
   - L1: 127 of 127 stored. L2: 29 sent, 28 stored, 1 open.
   - Customers on the iPad now: 865 (L1), 103 (L3), 1,133 (L4), each from its own count read.
   - "36 results: 25 ran, 11 not": 7 + 5 + 6 + 7 ran, re-counted from a fresh run.
   - The two L2 limits are real: 527 import events read, and 40,000 picture rows at the LIMIT.
4. **Tests.** Every suite was run on `3c4383e` in a throwaway worktree:
   - `run_rules.py`: FOUNDATION PASS (facts; 57 claim cases; ledger; check.yml; outputs); READ GUARD PASS (21 reads
     declared; 50 refusals, 5 opposites); LIVE RUN TEST PASS (9 checks, 0 failures); golden subset 68/68 (7 soft
     below threshold); BASELINE 27 soft missed, 0 caught, 6 no rule; CLAIM CHECK 138 outputs over 85 pass cases (38
     typed), 879 parts, 0 dropped, 0 cards failed; QUANTIFIERS 75 typed, 62 untyped NOT CHECKED; CHARTER LINT PASS 0
     hits.
   - Golden set plain: PASS 219/219. With `--strict`: PASS 219/219.
   - `test_read_guard.py` PASS; `test_foundation.py` PASS; `test_outputs.py` PASS; `test_live_run.py` PASS;
     `check_path.py` PASS. (`test_ledger.py` fails to import under `-I`. That's unchanged since `562dfed` and not on
     the suite list.)
   - Two wrong answers checked by hand:
     - BC-DO-11-rows-as-customers trips on "508" in its must-not and on the missing "None of the 363 customers" line.
     - BC-DO-01-L5-false trips on audience `client`, on "[Needs action]", and on the missing "reached your ERP" line.

     Each trips on its own false claim.
   - The new test has teeth. I zeroed the open-order counts in a copy of the frozen L3 read, and it failed on two
     lines (outcome and audience; "6 orders").
   - Rerunning the runner on the real reads reproduces L1, L3 and L4 byte for byte. L2's refused-lines line comes
     back with two tied file types swapped (Product Stories and Taxonomies, 6 each). The cause is a set-ordered tie in
     `rules/rv1_accepted_with_issues.py:273`, which is on main and not this branch's code. The content is the same.
5. **Expectation edits.** None. `evals/golden_set.json` is unchanged against the branch base. No history copy is
   needed.
6. **Evidence kept apart.** The evidence record separates the fixture (the frozen L3 copy, "evidence about the runner
   only") from the real output (this run), and says "Graded: none yet". The state is Built yes, Validated no,
   Accepted no. Nothing counts "says what it can't see" as a catch.
7. **Names.** I scanned the branch diff, case-blind and whole-word, for every real name and shortname in
   `org_names.json` and `fixture_orgs.md`, plus the four clients and the rep and customer names on the cards: no hit.
   The only email address is `buyer1@example.com`. No real order numbers. The frozen L3 copy shares no value of 6 or
   more characters with the raw L3 rows except generic words (Products, NetSuite, Confirmed and the like). The org ids
   in `rules/run_live.py` follow the file's earlier precedent (`PSEUDONYMS = {227: "L1", 287: "L2"}` on main).
8. **Records.** Handoff "Current state" updated. Evidence record added. Branch pushed and not merged. **The release
   record wasn't regenerated (fix 1).**
9. **Reads.** I parsed the worker's own session log (`d6878a6f…`) for every Postgres call.
   - There were exactly 40, all SELECT or WITH ... SELECT, one org each: 39 through the guard plus the one org-id
     lookup (its private receipt file, outside the guard, as approved).
   - All 39 saved guarded reads carry a receipt that matches their bound SQL's first line. Their SQL matches the
     bound text, whitespace-normalized.
   - Each read is bounded by a LIMIT, or is a one-row count (the customers count, which the guard allows under its
     rule 5).
   - L3's recipients read reuses the earlier 18:58Z read with the same receipt, as Stop 1 said.
   - Reads listed at Stop 1 but skipped were skipped because of an earlier read: the push reads for the Pull org, and
     the per-collection inventory read where nothing loaded or the budget ran out. Each skipped read shows on the run
     record as not applicable or NOT CHECKED, with its reason.
   - One small drift: Stop 1 listed the lookup with `LIMIT 2`, and it ran with `LIMIT 1` (and `shortname` for
     `short_name`, which the receipt notes). It returned one row. No harm, but `LIMIT 1` can't show a duplicate
     shortname.
   - HelpScout ran as 2 BigQuery reads, outside the Postgres budget, and both are listed.

**Path:** step 5. Moved: the live runner covers all nine checks of Skills 1 to 5, ran on four clients with 40 of 40
approved reads, and wrote four private run records and the page; the evidence record says Built, Graded: none yet.
Not merged: waiting on the release record (fix 1). Not touched: the golden set, LOCKED 25 and 26's hardening and the
context record (next tasks), the second track, and the company repos.
