# Review: do/harden, round 6 (hardening, main track step 2: round 5's three fixes)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md` (main at `ff47c3c`). Branch `do/harden` at
`db2bad9`, in a throwaway worktree. Baseline: `plan/reviews/do-harden_round5.md`. No database reads. I reran
`rules/run_live.py` on the saved 2026-11-06 reads into a scratch folder (deleted after) and re-derived round 5's
three items from the reads themselves, then ran every suite on a local `--no-ff` merge with main (not pushed).

## Verdict: FIX FIRST

All three of round 5's fixes hold on the outputs, and every suite is green on the merge. One thing blocks: a commit
on the branch names a real client in its subject line, and a `--no-ff` merge would carry that into main's history.

## What's right

L2's card and line now count 3 refused orders ($66,596.00), with the 5 "PO# Already Exists" orders kept support-only
and caveated. L4's line now says the two files took turns until Oct 14. Both re-derive exactly from the saved reads.
The name scan now catches lower-case names and names inside paths, and finds 0 hits over 449 tracked files on the
merge.

## Fix now

1. **A real client name is in a commit message on the branch.** Who: the orchestrator (or the worker on its word).
   - **Where.** `94e3434`, subject line ("HD cases rebuilt for review round 3: the two <name> order cases ..."). The
     name is L2's export type, and the private key lists it (`private/export_types.txt`, `X1`; also
     `fixture_orgs.md`, `org_names.json`). No tracked file has it (`git grep -i` over the merge finds nothing). But
     `name_scan.py` reads files, not commit messages, so rounds 3 to 5 missed it. I found it by running the scan
     on `git log --format='%h %s%n%b' main..origin/do/harden` saved to a scratch file: 1 hit, line 118.
   - **Why it blocks.** LOCKED 29 puts "a real name in the repo" in "fix now". A `--no-ff` merge puts every branch
     commit in main's history, and scrubbing it after that means rewriting main.
   - **Fix.** Reword that one subject to the live code ("the two L2 order cases"). Rewrite only `main..do/harden`.
     A `git filter-branch --msg-filter` with a `sed` on that one word, limited to `main..do/harden`, leaves main's
     commits and every tree unchanged. Then force-push `do/harden`. Check that no other branch message hits (I found
     no other hit). The tree is byte-identical afterwards, so the suites don't need to change, and round 7 only needs
     to confirm the message and rerun the scan.

## Fix in the next step

- **A name in main's history, older than this stop.** `e468d1f`'s body names the iOS app's repo, whose name matches
  an active customer in the scan's list (scan hit: an active customer's name and shortname). It is a code repo's real
  name, not a client reference. Whether main's history gets rewritten for it is Kylor's call. It doesn't block this
  stop.
- **OW1's one-way change of shape (the worker's deviation).** It holds. "The same file each time" now prints only
  when no load went back to an earlier shape. That keeps the two main cases true: MS-S2c-drift is one known file
  whose warnings grew, and BC-DO-08-normal is a feed Kylor named as normal. Saying "a different file" there would
  break the charter's "Flag what may not be a problem". No live output carries the one-way case today (L1 and L2 are
  NOT CHECKED, L3 doesn't apply, and L4 now takes the turns-ended line). The log can't tell a grown file from a new
  one, so whether that case should say so rather than "the same file" is Kylor's call. It isn't a wrong statement
  on any output.
- **The private run records and page are still stale** (round 5's next step; not taken on, by design).

## Defer

None new. Round 5's three entries in `KNOWN_LIMITS.md` stand.

## Round 5's three items, re-derived

1. **L2's card (LOCKED 27).** I read `~/scratch/dataops/private/raw/live_2026-11-06/live_run/a1_waiting_287.json`
   (10 rows) and classed each order by the last entry of its `export_errors`:
   - ship-to not found: 2 orders. One is the Quote ($16,941.00), the type the ERP took none of, so it isn't counted.
     The other is $31,219.00 (Aug 7).
   - credit hold: 1 order, $6,985.00 (Jul 26).
   - invalid promo: 1 order, $28,392.00 (Jun 25).
   - "PO# Already Exists": 5 orders, $29,173.23. One of these is here because its first try said promo and its
     latest says PO#.
   - "Warehouse custom field is required" (SuperCat's own check): 1 order, $495.00.

   So the card counts 3 orders, $66,596.00 (Jun 25 to Aug 7), and the 10 sum to $113,205.23. My rerun's card,
   run-record line and note say exactly that ("other 6" = 5 PO# + 1 ours). The card has a headline, one line and
   one question. It shows "117 of 117" only under Details. It has no can't-see wording and no "in your account".
   The pre-go-live question is NOT CHECKED on the run record and note only (item 26). The matcher is
   `CLIENT_DATA` / `ALREADY_EXISTS` in `rules/a1_push_not_resent.py:117-119`, and "already exists" is excluded
   first (`:148`). **Holds.**
2. **L4's inventory line.** I read `ledger_counts_273.json` (same folder): 34 Inventory loads from Oct 7.
   - Block size 3,334 (34 warnings): Oct 7, Oct 8 06:00, Oct 10 06:01, Oct 11, Oct 12 06:00.
   - Block size 25,066 (257 warnings): Oct 8 06:01, Oct 9, Oct 10 06:00, Oct 12 06:01, Oct 13, Oct 14.
   - Block sizes 86,625 to 90,586 (896 to 936 warnings): every load from Oct 15.

   That is 2 returns to an earlier shape (Oct 10 and Oct 12), which is under `RETURNS_MIN` 4. Different files loaded
   on the same mornings (Oct 8, 10, 12), and one shape has loaded since Oct 15. The rerun's line: "Two different
   inventory files took turns until 2026-10-14. The same file has loaded every time since 2026-10-15." Its note gives
   the 2 switches back and the 3 same-day dates. It no longer says "the same file each time". A clean run with an
   earlier problem now over carries a note under LOCKED 16 ("an earlier problem now recovered"). **Holds.**
3. **The name scan.** Every name now matches case-insensitively, and a multi-word or CamelCase name is also caught
   across a separator. `--all` covers every tracked file. Its own test passes (14 cases, made-up names). On the
   merge, the scan finds 0 hits in 449 files, and `git grep -i` for L2's export type over the merge finds nothing.
   The scrubs at `a2e74b1` and `b66fe1d` on main hold. **Holds.** The gap is the commit message above.

## Checks, one by one

0. **Who reads it.** Charter lint PASS (0 hits, gate; client_card_without_note 2). L2's card: headline, one line, one
   question. L4 is a run-record line plus a support note, with no card. No item 8 breach.
1. **On the path.** `check_path.py` PASS. Step 2 (LOCKED 30 step 1, finish hardening); Skills 2 and 4 (OW1, A1);
   wedge 08 order integrity; board cases L2 and L4.
2. **Locked items.** 27 is now met as written (client's own data → card; SuperCat's own check and PO# →
   support-only). 16, 26 and 28 are held.
3. **Claims.** Re-derived above from the two named reads.
4. **Tests, on the local merge with main.**
   - Rule output: PASS 93/93 (7 soft below threshold; 27 soft missed, 0 caught, 6 no rule).
   - Golden set: PASS 259/259 plain and 259/259 `--strict`.
   - Claim check: 183 outputs, 1,772 parts, 0 dropped, 0 cards failed.
   - Read guard PASS (21 reads, 50 refusals, 5 opposites). Foundation PASS (66 claim cases). Harden PASS (6).
     Path gate PASS. Name scan test PASS (14). Name scan `--all`: 449 files, 0 hits.
   - Three wrong answers, by hand, against their pass partners' assertions:
     - HD-I27-one-order-card trips 14 (including "must not contain: Your ERP refused 1 order").
     - HD-R5-inventory-same-file trips 4 (including "must not contain: the same file each time").
     - HD-I27-po-exists-card trips 7 (audience support; no "Your ERP refused").
5. **Expectation edits.**
   - Against main: 0 removed, 40 added (HD-*), 3 changed. The 3 are LOCKED 28's (F44's failed case, F48,
     MS-S4b), unchanged since round 5.
   - Since round 5: 11 HD cases changed and 6 added. All are new on this branch and all are logged in
     `REGROUND_CHANGES.md` with before and after.
   - HD-M6's "round 5 fix 2" (audience run_record → support) touches only a case main has never carried, so no main
     expectation changes. That logging is acceptable.
   - History copy `golden_set.v0.33.json` matches the set at `4394484~1` byte for byte.
6. **Evidence kept apart.** Built yes, validated no, accepted no. The saved-read rerun isn't presented as acceptance.
7. **Names.** Tracked files are clean (scan and grep). One commit message on the branch is not (fix 1). One older
   message on main is not (next step).
8. **Records.** A1 v0.6 and OW1 v0.4 are in `RULES.md:14,22`, `build_record.py:49` and `data-ops-v0.yaml:632`. The
   release record was regenerated. The handoff "Current state" was updated. Pushed, not merged by the author.
9. **Reads.** None new: nothing under `private/raw/` is newer than round 5's review.

## Path

Step 2 (LOCKED 30 step 1: finish hardening). Moved: round 5's three fixes (L2's card under LOCKED 27, L4's
turns-ended line, the name scan). Not touched: the client context record (step 3), the private run records, MS-B1,
the second track, any alert channel.
