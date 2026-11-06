# Review: do/not-checked, round 1 (main track step 1, support notes and run records for Skills 1 to 5)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/not-checked` at `1f7b3b6` (8 commits
on top of main `bb5a638`; main has one later orchestrator commit, `01c5b4c`, LOCKED item 22). Private page
`~/scratch/dataops/private/reports/not_checked_2026-11-06.html`. Edit log `evals/NOT_CHECKED_CHANGES.md`, 204 rows.

## Verdict: FIX FIRST

One item. Everything else holds. Nothing is merged.

## What's right

Every suite is green on the branch, every golden-set edit reconciles to the log and to an approved class, the name
scan is clean on the branch and on the four orchestrator commits, and the one live read is the only one and has its
receipt. The board's failed-pushes case is caught for real, on a fixture frozen from real reads, and the page says so
without calling it validated.

## Fix first

1. **The "Everything else is fine" tails on the orders-sent-and-stored cards still say "orders your reps sent", and
   LOCKED item 21 covers them.** Item 21 rewords a tail "only where the count is of orders that reached SuperCat;
   where 'sent' comes from the iPad's own record, it stays." The worker kept these tails as "the iPad's own record"
   (page, section S3, fix-first round). The code says otherwise: the count is `orders - open_all`
   (`rules/bc_do_06_sent_not_stored.py:203`), where `orders` is the server's own submission record
   (`checks/BC-DO-06/contract.md:14`, `audit_log_entries`, event "order submission"). That is the same count the
   card's own "What we checked" line already calls "orders that reached SuperCat from your reps' iPads" (edit class G,
   log rows for BC-DO-06). So one card now says both. The template is `rules/templates.json:43` ("the other
   {sent.fine} orders your reps sent in that period are in your Orders list"); it appears in 19 cases (5 pass:
   BC-DO-06-failure, -open-new, -partly-restorable, -partly-set-aside, MS-B6-cart-cleared; 14 trips). Reword one for
   one under item 21, class G, logged with before and after; the trips must still trip on their own assertion.
   Who: the worker. No decision from Kylor is needed; item 21 already gives the rule.

## Checks, one by one

0. **Who reads it.** Every output the stop changes has a reader the charter allows. Charter lint: PASS, 0 gate hits,
   `note_without_not_checked` now 0 and a gate kind (`evals/charter_lint.py:17`, `:40`). The six "case lines" (DO-02,
   DO-13, DO-14 failures; MS-S1d, S2b, S5c) are on support notes and run-record lines only, each with a reader; LOCKED
   item 22 covers them. No not-checked line reached a client card (lint would catch it).
1. **On the path.** Path gate: PASS. Step 1, Skills 1 to 5, harness gap "the required not-checked part", wedge 08,
   board cases MS-B1 to B6. The page ends with its evidence record and the path line. Nothing was moved ahead of a
   blocking gap.
2. **Locked items.** Items 16, 17, 19, 20, 22 are built to. Item 21 is applied to the push-failure tails (9 rows) but
   not to the stored-orders tails: the one fix-first item above. Nothing reopens an item.
3. **Claims.**
   - "10 of the 31 orders failed on a try; F22-O6 failed 3 times": re-derived from `evals/fixtures/MS-B1.json`:
     `failed_then_exported` has 10 rows, 9 with one failure and 1 (F22-O6) with three; errors count 5 "NetSuite
     country is required", 2 "Customer number is required", 2 surcharges, 1 timeout, 1 shared email, 1 Location. The
     note matches.
   - "The NetSuite exporter emails the error recipients on every failed try, lines 14, 18, 80 to 88 at 3b499ac27":
     read with `git show` on supercat_server; `export_web_order` calls `notify_export_error` on validation errors
     (via `report_errors`) and on a failed push, and `notify_export_error` loops `error_email_recipients` with
     `deliver_later`. Holds.
   - "On master since October 14 (aeb0d1237)": the local supercat_server clone is shallow and does not reach
     Oct 14, so I read GitHub's history of the file on master. `aeb0d1237` is dated 2026-10-14 and adds the exporter
     with the per-try email; it is an ancestor of master. But it was reverted on 2026-10-15 (`fa1d29083`) and re-added
     the same day (`6f70c863a`). The conclusion holds (all ten failures, Oct 17 to 28, fall after it): the phrase
     "on master since October 14" in `rules/a1_push_not_resent.py:363` is a day short of the truth. Not blocking: no
     golden expectation carries the date; correct the rule text when next touched (say "since October 15, re-added
     after a one-day revert" or drop the date, since which code ran per try is already NOT CHECKED).
   - "F22's error-email recipients: 0 set": the saved read holds one row, export type NetSuite, an empty list. The
     repo holds the count only (`fixtures/MS-B1.json` line 34 names the receipt). Holds.
   - "Baseline soft misses 40 to 27": run_rules reports 27 missed, 0 caught, 6 no-rule cases; `BASELINE_v4.md` said
     40. Holds.
4. **Tests.** Suite numbers on the branch, run from the worktree:
   - `run_rules.py`: FOUNDATION PASS (facts; 57 claim cases; ledger; check.yml; outputs); READ GUARD PASS (21 reads
     declared; 50 refusals, 5 opposites); OUTPUT TESTS PASS; BASELINE 27 soft missed, 0 caught, 6 no rule; CLAIM
     CHECK 138 outputs over 85 pass cases (38 typed), 879 parts, 0 dropped, 0 cards failed; QUANTIFIERS 75 recorded
     on typed cards, 62 NOT CHECKED on untyped; CHARTER LINT PASS 0 hits, gate.
   - Golden set plain: PASS 219/219. With `--strict` before the file argument: PASS 219/219.
   - `test_read_guard.py` PASS; `test_foundation.py` PASS; `test_outputs.py` PASS; `check_path.py` PASS.
   - Two wrong answers by hand: BC-DO-01-L5-false trips on `outcome_sequence useful_empty` (its turn is `available`)
     and on `[Needs action]` in a must-not list, not on the reworded headline alone; BC-DO-06-false the same way.
     Each trips on its own false alert.
   - I also regenerated the release record with `releases/build_record.py`: byte-identical to the committed
     `data-ops-v0.yaml`.
5. **Expectation edits.** Diffed `evals/history/golden_set.v0.30.json` against the branch's `golden_set.json`: 219
   cases both sides; 13 ids renamed (DO-10 to BC-DO-12, DO-11 to BC-DO-10) with their fixture paths and scenario
   text; 120 cases changed beyond the rename, every one of them in the log, and every logged case changed. Classes: A
   31, B 3, F 15, G 55, H 68, case lines 6, gate 13, rename 13 = 204. Every H line is in its check's declared
   `not_checked` list (checked with `rules/checks.py` `load` and `CHECK_OF_KEY`: 68 rows, 0 undeclared). F, G, H and
   I (the case lines) are Kylor's yes of 2026-11-06 (LOCKED 17, 19 to 22). No edit outside those classes.
6. **Evidence kept apart.** The page labels every result fixture evidence, the one live read real output, nothing
   validated, nothing graded; the board table counts "says what it can't see" apart from "caught".
7. **Names.** The private key's names, grepped case-blind over the branch diff and over `ec848d9`, `f54cbd9`,
   `bb5a638`, `01c5b4c`: no hits. No email addresses in the repo. One staff first name is added in a doc line (the
   note that `SCHEMA_QUESTIONS.md` was renamed from the old file name); the same name was already in the file name on
   main. Not a client name; not blocking.
8. **Records.** History copy `golden_set.v0.30.json` kept (commit `eddae53`); release record regenerated (verified
   above); pushed, not merged. The handoff's "Current state" is not updated: the task note forbids the worker editing
   it and asks for proposals at the stop (page, section S6), which the worker gave. The orchestrator updates it on
   merge.
9. **Reads.** One live read, through the read guard (receipt sha256 e296b96f0d2f, org 302, 2026-11-06T18:58Z, SELECT
   with LIMIT 1, one org), saved under `private/raw/live_2026-11-06/not_checked/`. No other file under `raw/` is
   newer than the branch. Matches Kylor's one approval.

Not for this stop, for the orchestrator: the Oct 14 date nuance (check 3); the worker's proposed edits to `PATH.md`,
`SKILLS.md` and `FELIX_PARTS_MAP.md` (page, section S6) are sound and are the orchestrator's; the finding headline
"N orders your reps sent aren't in your Orders list" stays outside items 17 and 19, as the worker said.

**Path:** step 1. Moved: nothing merged; step 1 stays built, in review, one fix-first item (the stored-orders tails
under LOCKED 21). Not touched: steps 2 to 8; the second track; the company repos (read with `git show` and the GitHub
API only).
