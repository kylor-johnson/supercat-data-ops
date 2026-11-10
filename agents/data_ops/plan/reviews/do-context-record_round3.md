# Review: do/context-record, round 3 (main track step 3, the client context record)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md`. Branch `do/context-record` at `ad2c82a`
(`c3907ff`, `636140c`, `dd2a1e7`, `ad2c82a` on main `790a90f`), checked in a throwaway worktree and merged with
--no-ff onto current main `47c14a9`. Rounds 1 and 2 were read first, and their findings aren't reopened. No database
reads. The scope was tight: the CR-U1 fix, probes, the golden diff, and the suites.

## Verdict: STAMP

## What's right

The order card and its run-record line now count from one excluded set (`out_rows`). All 9 probes I ran give the same
denominator on both, and only a line the record states gets credited to the record. The round's golden diff touches
only 3 CR cases.

## Fix now

None.

## Fix in the next step

- **CR-U1's guessed-out Quote is called both "counted" and "isn't counted" on one run-record line.** The `skipped_note`
  in `templates.json:164` reads "so it isn't counted" on both the card and the line's "What we checked" part. The new
  not-in-ERP part says ", counted: which order types go is NOT CHECKED", and the 117 includes the Quote. The card
  sentence is the same on main's 13 HD cases with 107 of the 117, so this is wording, not a wrong number. One reading
  is "isn't listed as stuck". It should say that.
- **REGROUND_CHANGES rows for CR-U1's `run_record_line` and `internal_note` show the same before and after text.** The
  log keeps only the tail of each string, so it doesn't show the change. Log the part that changed.

## Defer

None new.

## The CR-U1 fix, checked

- **Code.** `rules/a1_push_not_resent.py`:
  - `evaluate_rows` passes `excluded=out_rows` to `not_reached_lines` (line 485).
  - `_apart_lines` builds `excluded_ids` from that set alone (line 552).
  - `out_rows` (lines 292-295) excludes a skipped type only when `rule is not None`. It excludes early, built and
    waiting-built orders only when the record states `live_since`.
  - The classes don't overlap: built is removed from `rows`, and `waiting` drops `skipped`. So `len(out_rows)` equals
    `_apart_lines`' `n_out`.
- **Produced answers.** These are the regenerated candidates.

| Case | Card | Run-record line | Credits the record |
|---|---|---|---|
| CR-U1 | 107 of the 117 | 107 of the 117 counted | No, and it adds ", counted: which order types go is NOT CHECKED" |
| CR-Q1 | 107 of the 117 | 107 of the 117 counted | No |
| CR-W1 | 881 of the 883 | 881 of the 883 counted | Yes, 22 waiting from before the October 13 go-live, which the record states (L1-P2, Verified) |
| CR-T1 | "Every counted order" | 32 of the 32 counted | Yes, 1 Quote, which the record states (L3-R1) |

## Probes (my own fixture variants through `run_rules.with_context` and the A1 rule)

| Variant | Card | Line | What the record is credited with |
|---|---|---|---|
| U1 as is (order types Unknown) | 117 | 117 | Nothing |
| U1 plus a stated rule (Quote never sent) | 116 | 116 | The Quote |
| U1 plus a stated go-live of July 1 (types still Unknown) | 115 | 115 | The go-live exclusions only. The Quote stays counted. |
| W1 as is | 883 | 883 | 22 waiting |
| W1 with the go-live removed | 905 | 905 | Nothing |
| W1 with order types Unknown | 883 | 883 | 22 waiting |
| T1 as is | "Every counted" | 32 of 32 | The Quote |
| T1 with order types Unknown | 33 | 33 | Nothing |
| Q1 as is | 117 | 117 | Nothing |

In every variant the card and the line agree, and nothing is credited to the record unless one of its lines states it.

## Wrong answers still trip, checked by hand

- **Round 2's wrong CR-U1 line.** I put it back into CR-U1's candidate ("Not counted (client context record): 1 of an
  order type ...", "107 of the 116"). It fails on both new assertions: the missing "107 of the 117 counted orders" /
  "counted: which order types go is NOT CHECKED", and the banned "Not counted (client context record)".
- **CR-Q1-quote-guessed-out**, scored as pass. It fails 4 assertions, including the new "107 of the 117 counted
  orders".

## Expectation edits

- **v0.36 to v0.37 (this round):**
  - Changed: 3 cases (CR-Q1-quote-follows-setting, CR-Q1-quote-guessed-out, CR-U1-types-unknown).
  - Added or removed: none.
  - `history/golden_set.v0.36.json` is byte-identical to `dd2a1e7`'s golden set.
  - CR-W1 needed no change. "881 of the 883 counted orders" was already pinned on both fields.
- **Against main `790a90f` (v0.34 to v0.37):**
  - 23 cases added, all CR or SWEEP.
  - 21 changed, the same D, H, J and K list round 2 logged (DO-01 2, BC-DO-08-normal, MS-S2c-drift, MS-B1, and HD 16).
  - Nothing removed.

## Suites, on the --no-ff merge onto current main

- **Same tree.** The trial merge and the real merge have the same tree, `da149ec`.
- **Rule output:** 103/103 (8 soft below threshold). 29 soft misses, 0 caught, 14 cases with no rule.
- **Factory runner:** golden set 282/282 plain, and 282/282 `--strict`.
- **Claim check:** 214 outputs over 128 pass cases, 1924 parts, 0 dropped, 0 cards failed.
- **Gates:**
  - Charter lint: PASS, 0 hits.
  - Read guard: PASS (21 reads, 50 refusals).
  - Foundation: PASS.
  - Outputs: PASS.
  - Live run: PASS (9 checks).
  - Harden: PASS (6 tests).
  - Context record: PASS (6 records, 12 refusals).
  - Path gate: PASS.
- **Regenerated outputs:** the run left the tree unchanged.
- **Name scan:**
  - `--all`: 494 files clean.
  - The branch's 4 commit messages: clean.
  - The private-key names, over the branch diff and its messages: 0 hits.
  - This review file: clean.

## Path

Step 3. Moved: round 2's fix (one excluded set for the card and its line), with CR-U1, CR-Q1 and CR-W1 pinned. Not
touched: step 4 (LOCKED 35 and 36), the step 5 rerun, and the reads for L5 and L6.
