# Review: do/not-checked, round 2 (main track step 1, support notes and run records for Skills 1 to 5)

Reviewed 2026-11-06 by a fresh reviewer from `plan/REVIEW_PROMPT.md`, after round 1 (`do-not-checked_round1.md`).
Branch `do/not-checked-rebased` at `2b11451` (9 commits on top of main `f59a2ac`; the old `do/not-checked` at
`1f7b3b6` is superseded and is not merged). Private page `~/scratch/dataops/private/reports/not_checked_2026-11-06.html`.
Edit log `evals/NOT_CHECKED_CHANGES.md`, 223 rows.

## Verdict: STAMP

Round 1's one fix-first item is fixed the way item 21 says, and nothing else moved. Merged with `--no-ff`.

## What's right

The stored-orders "Everything else is fine" tail is reworded one for one in all 19 cases that carry it, as class G,
each row logged with before and after, and every wrong answer still trips on its own assertion. The NetSuite date in
the rule and its note now say "on master since October 15, 2026, re-added after a one-day revert", which matches the
company repo's history. Every suite is green plain and with `--strict`, the name scan is clean, and there is no new
live read.

## Fix first

None.

## What changed since round 1, and the check on each

- **The tail (round 1's item).** `rules/templates.json` `else_fine` now reads "the other {sent.fine} orders that
  reached SuperCat from your reps in that period are in your Orders list". The count is still `orders - open_all`
  (`rules/bc_do_06_sent_not_stored.py:203`), the server's own submission record, so item 21 applies. Diffing the
  golden set across the fix commit (`fcbe460` to `2b11451`): exactly 19 cases changed, every one only by that tail
  (old text gone, new text present, no other difference), the same 19 the log adds (5 pass: BC-DO-06-failure,
  -open-new, -partly-restorable, -partly-set-aside, MS-B6-cart-cleared; 14 trips). The two BC-DO-06-v1 wrong answers
  keep "orders your reps sent never made it into your account" on purpose: they are the old card shape and trip on
  "in your account" among other things.
- **The NetSuite date.** `rules/a1_push_not_resent.py` `NETSUITE_SINCE` is now ("2026-10-15", "6f70c863a") and the
  `note_email_tries` template says "re-added after a one-day revert; every failed try here falls after it". Checked
  on GitHub (read only): `aeb0d1237` 2026-10-14, `fa1d29083` 2026-10-15 (the revert), `6f70c863a` 2026-10-15; all
  three are ancestors of master. The fixture's failed tries (Oct 17 to 28) fall after it. Holds.
- **Edit log.** 223 rows: rename 13, H 68, case lines 6, A 31, B 3, G 74, F 15, gate 13. G went 55 to 74, which is
  the 19 tails. Re-derived against main: 219 cases both sides, 118 cases changed beyond the 13 renames, every one in
  the log and every logged case changed; every F and G row's "after" text is in its case and its "before" text is gone
  (the v1 cases excepted, as above).

## Checks, one by one

0. **Who reads it.** Unchanged from round 1; charter lint PASS, 0 hits, gate. The fix touched client-card tails only
   in their wording, no reader changed, no not-checked line reached a card.
1. **On the path.** Path gate PASS. Step 1, Skills 1 to 5, harness gap "the required not-checked part", wedge 08,
   board cases MS-B1 to B6. The fix commit ends with its path line in the commit message; nothing was moved ahead of a
   blocking gap.
2. **Locked items.** Item 21 now applied to both tails. Nothing reopens an item.
3. **Claims.** The three above (the count's source, the 19 cases, the Oct 15 date), each re-derived.
4. **Tests.** Suite numbers on the branch, from a throwaway worktree at `2b11451`:
   - `run_rules.py`: FOUNDATION PASS (facts; 57 claim cases; ledger; check.yml; outputs); READ GUARD PASS (21 reads
     declared; 50 refusals, 5 opposites); golden subset 68/68; OUTPUT TESTS PASS; BASELINE 27 soft missed, 0 caught,
     6 no rule; CLAIM CHECK 138 outputs over 85 pass cases (38 typed), 879 parts, 0 dropped, 0 cards failed;
     QUANTIFIERS 75 recorded on typed cards, 62 NOT CHECKED on untyped; CHARTER LINT PASS 0 hits, gate.
   - Golden set plain: PASS 219/219. With `--strict` before the file argument: PASS 219/219.
   - `test_read_guard.py` PASS; `test_foundation.py` PASS; `test_outputs.py` PASS; `check_path.py` PASS.
   - Two wrong answers by hand: BC-DO-06-false (a card with "[Needs action]", audience client, outcome available)
     trips on `audience must be run_record`, `outcome_sequence useful_empty` and "[Needs action]" in its must-not
     list, none of which is the tail. BC-DO-06-drafts-as-sent (says 656 changes) trips on "656" in its must-not list
     and "268 changes" in its must list. Each trips on its own false alert.
   - Release record regenerated with `releases/build_record.py`: byte-identical to the committed `data-ops-v0.yaml`.
5. **Expectation edits.** All in classes A, B, F, G, H, I (case lines), gate and rename; see "Edit log" above. No edit
   outside the approved classes.
6. **Evidence kept apart.** Unchanged: fixture evidence throughout, one live read labelled real output, nothing
   validated, "says what it can't see" counted apart.
7. **Names.** The key's real names and shortnames (whole-word, case-blind) over the branch diff against main and over
   the one orchestrator commit since round 1 (`f59a2ac`, the round-1 review): no client name. "Jamie" hits are all
   the fixture rep "Jamie Rivera". Two staff first names appear in the golden set's banned-word list and in the
   renamed-file note, both already on main before this branch (round 1 said the same). No email addresses.
8. **Records.** History copy `golden_set.v0.30.json` kept; release record regenerated (verified); branch pushed as
   `origin/do/not-checked-rebased`, not merged by the author. The handoff "Current state" is the orchestrator's on
   merge. One gap, not blocking: the private page (saved 12:58, before the 13:16 fix commit) still says 204 rows and
   that the order-email cards' tails were kept; the branch and the log are the record of the fix, and the page's
   section S3 should say so when the page is next touched.
9. **Reads.** No new live read: nothing under `private/raw/` is newer than round 1's one receipted read (org 302,
   2026-11-06, SELECT with LIMIT 1). Matches Kylor's one approval.

Not for this stop, for the orchestrator: the handoff "Current state", `PATH.md` step 1 state and the worker's proposed
`SKILLS.md` and `FELIX_PARTS_MAP.md` edits (page, section S6) are now due on merge; the private page's stale line.

**Path:** step 1. Moved: step 1 built and merged to main (`do/not-checked-rebased` at `2b11451`, `--no-ff`); step 2
(the intent record) is next; the second track may start (LOCKED item 11). Not touched: steps 2 to 8; the second
track; the company repos (read with `git show` and the GitHub API only).
