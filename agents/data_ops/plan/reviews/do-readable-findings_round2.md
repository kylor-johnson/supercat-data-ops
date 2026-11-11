# Review: do/readable-findings, round 2 (main track step 5, findings a person can read, and confirm-once)

Reviewed 2026-11-11 from `plan/REVIEW_PROMPT.md` in a fresh session (main at `8b0d3e0d8`). Branch
`do/readable-findings` at `0339b3f19`, the builder's one fix commit on top of round 1 (`62ad80010`), in a throwaway
worktree. Round 1's re-derivations (the 16 outputs, the four count reads, the 96 changed saved answers, names in
history) are not redone. L6's card was rebuilt from L6's saved import-log read, unmasked, in a scratch folder outside
the repo. L2's 112 and 14 were re-derived from L2's saved import-log read. No database reads. Company repos not touched.

## Verdict: FIX FIRST

One fix, small. Both round 1 fixes hold.

## What's right

L6's real card now asks one question, and it says once which codes the log names. L2's card says the main reason
only for the 112 customers it covers. Every suite is green. The commit carries nothing beyond the two fixes and their
records.

## Fix now

1. **The follow-up codes card's support note gives the wrong reason for asking.** Who: the builder.
   - **Where.** `rules/confirm_once.py:365`, in `_question`. The note always says "Confirm-once question: no mark in
     the client context record for Sales Data." On the codes card (state `codes`), a mark exists. The same note says
     so two lines earlier: "Sales Data: confirmed expected (L6-I9, Verified) ...". The real reason for asking is that
     the codes in the latest load aren't in the mark. You can see it in the saved answer `CO-L6-new-code`'s
     `internal_note`. I got the same thing when I ran L6's fixture with a "This is expected" mark that has no codes,
     which is the yes the pattern card asks for.
   - **Why it blocks.** This is the wrong cause on an output (LOCKED 1 counts the support note as an output; LOCKED
     29 treats a wrong cause as fix now). The fix commit makes this card the second step for every client whose file
     names unknown customer codes. Support would read "no mark", and could ask the client to confirm the pattern a
     second time. The line was already there in round 1, and round 1 missed it. It blocks now because this commit
     made the card the designed follow-up.
   - **Fix.** Word the note by state. If no mark exists, keep today's line. If a mark exists, say the pattern was
     confirmed (who and when) and that the codes in the latest load aren't in it. `CO-L6-new-code` takes the rule
     output. That case is new on this branch, so no edit class is needed.

## The six places the paste asked about

1. **L6's confirm-once card (real output).**
   - The card has one question mark, and it is "Is this expected?". The sentence about which codes the log names
     appears exactly once, in the details ("the log doesn't list the codes of the other 32,540"). The body's repeat is
     gone. LOCKED 41(b) holds.
   - "The one thing to check: ..." followed by "Once you've answered the question above, we ask about these codes on
     their own" asks for nothing now. It tells the client what to look at and says when we will ask. I'd read it as
     one question.
   - One small tension, which is wording and doesn't block: the card says "Reply 'This is expected' and we stop
     asking", and the details say we will ask again about the codes.
   - The private page has both fixes.
2. **Where the follow-up codes card comes from.**
   - `_judge` (`confirm_once.py:168-175`) gives state `codes` only when a mark exists and the latest load names codes
     the mark doesn't list. The context record refuses an empty codes list (`context_record.py`, `_check_expected`),
     so the yes to "This is expected" gives a mark with no codes. Every code is then new, and the next run asks
     "Are these customers closed accounts?". That is one question.
   - Without a mark, the state is `question`, so the codes card can't come before the pattern is answered.
   - `CO-L6-new-code` (pass) covers the card, and `CO-L6-new-code-quiet` covers its wrong answer. I also ran it with a
     mark that has no codes: one question, and the same wrong note line (Fix now 1).
3. **L2's customers card.**
   - From L2's saved read (the November 3 customers load), 126 distinct customers were refused. 109 have only "Buyer
     email is invalid". 3 have that and "Default price code can't be blank". 14 have only "Default price code can't be
     blank". So 112 and 14 are right.
   - The 14 are **not** each listed with their own cause. Eight are named, and each says "a value eCat couldn't
     accept (SuperCat support will check it with you)". The other six are "And 6 more with the same problem". The log
     names the cause for all 14 (a blank default price code). CR1's patterns only know "must be a valid price level
     code" (`bc_do_11_customers_refused.py:66`).
   - The 3 customers with both problems are listed under the email cause only, so fixing the email alone won't load
     them.
   - None of this is false, and all of it was there in round 1, so it doesn't block. It is under "Fix in the next
     step".
   - **Edit class: N, so no yes from Kylor is needed.** The change fixes the "what happened" line of this card's
     five-part re-cut (LOCKED 40). No assertion changed. `HD-M5-customers-all` fails on the same three assertions as at
     v0.42.
   - **The per-update wording (`line_feed_split`).** No saved case uses it. Every BC-DO-11 feed case still takes the
     plain line. It runs on the same branch of code and puts the same counts (`main_n`, `rest_n`) through the claim
     check, so it's acceptable for this round. It needs a saved case in the next step. I tried to trigger it on a
     scratch copy of a feed fixture. My copy didn't match its ledger, so the claim check stopped the card. That proves
     nothing about the wording.
4. **Wrong answers.** I compared with v0.42 by script.
   - `CO-L6-codes-hidden`, `CO-L6-as-finding` and `HD-M5-customers-all` fail on exactly the assertions they failed on
     before.
   - `CO-L6-two-questions` (new) fails only on the new one-question assertion.
   - **That assertion would not catch a second question in other words.** It only bans the two old phrases ("Tell us
     too", "without naming them"). I added "Let us know as well whether the customer codes below are closed accounts."
     to `CO-L6-question`: it passed every assertion. A literal second "Are the customer codes below closed accounts?"
     also passed. The charter lint doesn't look for this. I recorded it as a known limit (row 19) and added no check.
5. **Size.**
   - 41,492 of the 41,847 added lines are `evals/history/golden_set.v0.42.json`. That is the history copy the review
     prompt requires, byte-identical to the golden set at `62ad80010`.
   - The rest is small: the golden set (169 lines), the release record's hashes (70), the rules-run copy (18), three
     candidate files, the 96-line build script, about 30 lines of rule code and templates, the change log rows, the
     Path line, and one line in BC-DO-15's check.yml. Nothing else came along.
   - From v0.42 to v0.43, exactly three passing cases changed output: `CO-L6-question`, `CO-L6-new-code` and
     `HD-M5-customers-subset`. The others that changed are wrong answers (`CO-L6-codes-hidden`, `HD-M5-customers-all`,
     and `CO-L6-as-finding`, whose assertions only). One case was added, none removed. The builder's claim holds.
6. **Records.**
   - The Path line is in the evidence record.
   - `RV1-counterexample`'s null to "" is logged in `evals/REGROUND_CHANGES.md`, and so is every other changed field.
   - Re-running `build_record.py` leaves the worktree clean, so the release record is byte-identical.
   - Pushed, not merged.
   - The handoff's "Current state" still says step 4. It is carried below.

## Fix in the next step

- **Carried from round 1, none fixed in this commit, none in a task note yet.** All five are still true on
  `0339b3f19`, and they live only in `plan/reviews/do-readable-findings_round1.md`. The orchestrator should name them
  in the next task note:
  1. The 10% fall the card promises to watch can't be seen for files with no count (L2, L4), and a mark with no
     `loaded` is accepted.
  2. RV1 hands lines to CO1 that CO1 never shows (L1's Products; L6's Products and Product Stories).
  3. RV1's "At the source" ignores the data map for SuperCat-made files.
  4. L5's empty-files part doesn't say which of the two senders sent the 16 empty files.
  5. The handoff's "Current state".
- **CR1 doesn't name the cause it has for L2's 14 customers** ("Default price code can't be blank" isn't in its
  patterns, `bc_do_11_customers_refused.py:66`). Six of the 14 are folded into "And 6 more". The 3 customers with
  both problems show only the email cause. Evidence: L2's saved read, 109 / 3 / 14 distinct customers.
- **`line_feed_split` has no saved case** (`templates.json`; `bc_do_11_customers_refused.py:459`).

## Defer

- **KNOWN_LIMITS row 19** (added in this commit): one question per card is held by phrase, on the CO-L6 cases only.
  A second question in other words passes.

## Kylor's two calls (not decided here)

- Do the confirm-once questions about files SuperCat makes reach L1, L2 and L4?
- Does L5's empty-files finding become a client card? Today it is support-only (KNOWN_LIMITS row 17).

## Checks and suite numbers

- **Who reads it:** charter lint PASS, 0 hits.
- **Path gate:** PASS.
- **Golden set:** 363/363, plain and `--strict` (factory runner).
- **Rule output:** 143/143 (7 soft below threshold).
- **Claim check:** 262 outputs over 168 pass cases, 2310 parts, 0 dropped, 0 cards failed.
- **Other tests:**
  - read guard: 28 reads, 57 refusals, 7 opposites
  - context record: 23 refusals
  - live run: 11 checks
  - foundation, harden and outputs: PASS
  - `test_ledger.py`: exits 0 when run from `rules/`. Run with `-I` from the repo root it can't import
    `load_ledger`. That is unchanged by this commit.
- **Release record:** regenerates byte-identical.
- **Name scan:**
  - `--all`: 605 files, 0 hits. The builder's 603 was taken before the two new files were tracked; my scan covers
    them.
  - The commit's 14 changed files and its message: 0 hits.
- **Reads:** none in this commit; none by me.

**Path:** step 5. Moved: the readable-findings stop, review round 2. FIX FIRST on one support-note line. Not
touched: main, the company repos, any org.
