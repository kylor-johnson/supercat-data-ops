# Review: do/readable-findings, round 3 (main track step 5, findings a person can read, and confirm-once)

Reviewed 2026-11-11 from `plan/REVIEW_PROMPT.md` in a fresh session (main at `8b0d3e0d8`). Branch
`do/readable-findings` at `56348a39b`, the builder's one fix commit on top of round 2 (`b8bb413d0`). Narrow round: only
what changed since `b8bb413d0`. Rounds 1 and 2 re-derived the outputs, the count reads, the earlier changed saved
answers and the names; not redone. No database reads. Company repos not touched.

## Verdict: STAMP

## What's right

The codes card's support note now gives the right reason for asking in every state. Only support notes changed. The
client text is the same in every state I ran. Every changed saved answer is logged. Every suite is green.

## Fix now

None.

## The five checks

1. **`rules/confirm_once.py` `_question`, the note by state.** I ran a scratch copy of `CO-L6-first-yes`'s fixture
   through `run_rules.with_context` and CO1 in five states. Script in my scratch folder, outside the repo.
   - **Nothing confirmed:** "Confirm-once question ... no mark ... for Sales Data, Inventory." Right.
   - **Sales Data unconfirmed, Inventory confirmed:** the no-mark line names Sales Data only. Right.
   - **Confirmed with codes listed** (mark lists OLD1, OLD2): "the pattern is already confirmed (L6-I9 ...; by
     L6-admin-1, client_admin, on 2026-11-11); this card asks only about ... CODE (the mark lists OLD1, OLD2). Don't
     ask the client to confirm the pattern again." There is no no-mark line. Right.
   - **Confirmed with no codes listed** (the client's first yes): the same line, ending "(the mark lists no codes)".
     Right.
   - **One card covering a confirmed type and an unconfirmed one** (Sales Data confirmed, Inventory not): two lines.
     The no-mark line names Inventory only, and the already-confirmed line names Sales Data. Right.
   - `ask` only ever holds the states `question` and `codes` (`confirm_once.py:310`), so the two branches cover every
     file type on the card.
   - The same five states run with the code at `b8bb413d0`: only the note lines differ.
   - The mixed-state card's client text is wrong. That isn't this commit's doing; see "Fix in the next step", first
     item.
2. **The wrong answers.** I compared the factory runner's `--json` results for v0.44 with v0.43, case by case, on
   every assertion.
   - `CO-L6-first-yes` passes on six assertions:
     - the codes question is asked;
     - "Is this expected?" is absent;
     - the note contains "the pattern is already confirmed" and "(the mark lists no codes)";
     - the note doesn't contain "no mark in the client context record for Sales Data".
   - The saved right answer is the rule's output exactly (`rules_run/candidates/CO-L6-first-yes.json`).
   - `CO-L6-first-yes-no-mark` uses the same fixture and the same assertions. Its turn differs from the right answer in
     `internal_note` only: one line, the old no-mark line. It fails on exactly two assertions, both on the note.
   - Every other CO case fails, or passes, on the same assertions as at v0.43. That covers `CO-L6-codes-hidden`,
     `-as-finding`, `-two-questions`, `-new-code-quiet`, `-quiet-asks-again`, `-drop-silent` and
     `-small-drop-flagged`, plus `CO-L1-ours-to-client`, `CO-L4-every-run` and `CO-clean-asked`.
3. **Only support notes changed.**
   - From v0.43 to v0.44, one passing case's output changed: `CO-L6-new-code`, in `internal_note` only. Its rule output
     changed by that one line too.
   - `CO-L6-question` gained one assertion. Its output didn't change.
   - Two cases were added and none removed. No `answer` field changed in any case.
   - No client context record in `context/` has an expected-patterns mark yet, so no real output can reach the
     changed branch. The six clients' real cards are as round 2 left them.
4. **Records.**
   - `evals/REGROUND_CHANGES.md` logs five rows. I parsed each one against the golden set at `b8bb413d0` and at
     `56348a39b`, and every before and after matches. Those are `CO-L6-question` assertions, `CO-L6-new-code`
     internal_note and assertions, and the two new cases.
   - `evals/history/golden_set.v0.43.json` is byte-identical to the golden set at `b8bb413d0`, and at `0339b3f19`,
     which round 2 reviewed.
   - Re-running `releases/build_record.py` leaves the worktree clean: byte-identical.
   - The handoff's "Current state" is true: round 3, not merged, 365/365, and it lists what's carried.
5. **Suites and names.** Numbers are below.
   - The builder's claims hold, except the name scan's file count. The builder said 606 files, which is the count at
     `b8bb413d0`, before the commit's four new files were tracked. I scanned 610, which covers them.
   - The commit message, scanned on its own: 0 hits.
   - I also grepped the commit's added lines and message against the private key: no names. Its only person is
     `L6-admin-1`, a pseudonym.

## Fix in the next step (complete, so the next task note can be written from this file alone)

1. **New this round: on a card that covers a confirmed type and an unconfirmed one, the client text asks again
   about the confirmed pattern.**
   - **What happens.** `_question` (`confirm_once.py:333-339`) picks the headline from `ask[0]`, the file type with
     the most lines turned away. `only_codes` is false as soon as any type on the card is unconfirmed.
   - **Example.** Sales Data is confirmed with a new code, and Inventory has no mark. The card's headline says "About
     45% of your daily sales file is left out. It looks expected. Confirm once and we stop asking". Its one question
     is "Is this expected?". Its codes line says "Once you've answered the question above, we ask about these codes
     on their own", but that pattern was answered already. The note on the same card says "Don't ask the client to
     confirm the pattern again".
   - **Why it's wrong.** It goes against LOCKED 39 ("stays quiet on that pattern") in that state.
   - **Why it doesn't block.**
     - No saved case or real read reaches this state. No client has a mark yet.
     - The client text was the same at `b8bb413d0`. This commit didn't cause it.
     - No client card goes out before the alert channel, which is built last.
   - **Fix.** The headline and question should come from the unconfirmed types. The confirmed type's codes should be
     asked on their own card. A saved pass case and a wrong answer should cover this mixed state.
2. **The card promises to watch for a 10% fall it can't see.**
   - L2 (Inventory, Product Stories) and L4 (Products) have no count read.
   - `context_record._check_expected` accepts a mark with no `loaded`, so after a yes a fall would never be checked.
   - Either refuse such a mark, or don't make the promise for a file with no count.
   - From round 1.
3. **RV1 hands lines to CO1 that CO1 never shows.**
   - L1's Products lines, and L6's Products and Product Stories lines, are reported nowhere. CO1 keeps a file type
     only if the pattern is in its latest load (`confirm_once.sort_feeds`).
   - RV1 should name only the types CO1 reports, or CO1 should say "seen until <day>, not in the latest load".
   - From round 1.
4. **RV1's "At the source" ignores the data map.**
   - It always says the file "where it is made" is corrected and sent again.
   - For SuperCat-made files it should say "On SuperCat's side". That covers L2's Products and Taxonomies (L2-M1, M3),
     L3's Products (L3-M1) and L5's Inventory (L5-M2). LOCKED 40 sets this.
   - From round 1.
5. **L5's empty-files part says "ask them" to two senders.**
   - L5-M1 names the client's ERP partner and SuperCat's X5 job.
   - The output should name which one sent the 16 empty files, or say that is NOT CHECKED.
   - From round 1.
6. **CR1 doesn't name the cause it has for L2's 14 customers.**
   - The cause is "Default price code can't be blank", which isn't in CR1's patterns
     (`bc_do_11_customers_refused.py:66`).
   - Six of the 14 are folded into "And 6 more".
   - The 3 customers with both problems show only the email cause.
   - Evidence: L2's saved read, 109, 3 and 14 distinct customers.
   - From round 2.
7. **`line_feed_split` has no saved case** (`templates.json`; `bc_do_11_customers_refused.py:459`). From round 2.
8. **The "we stop asking" wording.** L6's pattern card says "Reply 'This is expected' and we stop asking", and the
   details say we will ask about the codes. The wording isn't wrong. From round 2.

Round 1's record items are now done: the Path line was added at `0339b3f19`, `RV1-counterexample` is logged, and this
commit updates the handoff.

## Defer

- **KNOWN_LIMITS row 19** stands: one question per card is held by phrase, on the CO-L6 cases only. Nothing new to
  add.
- Round 1 noted that row 18 can narrow:
  - The saved KB article `managing-rep-created-customers-local-customers` exists.
  - At `9a42cee9c`, `customer_importer.rb:29` maps `mappedbilltocode` to `mapped_code`.

## Kylor's two calls (not decided here)

- Do the confirm-once questions about files SuperCat makes reach L1, L2 and L4?
- Does L5's empty-files finding become a client card? Today it is support-only (KNOWN_LIMITS row 17).

## Suite numbers (on `56348a39b`)

- Charter lint: PASS, 0 hits.
- Path gate: PASS.
- Golden set: 365/365, plain and `--strict` (factory runner).
- Rule output: 144/144 (7 soft below threshold).
- Claim check: 264 outputs over 169 pass cases, 2330 parts, 0 dropped, 0 cards failed.
- Other tests:
  - read guard: 28 reads, 57 refusals, 7 opposites
  - context record: 23 refusals
  - live run: 11 checks
  - foundation, harden and outputs: PASS
  - `test_ledger.py`: exits 0 from `rules/`
- Release record: regenerates byte-identical.
- Name scan `--all` (not piped): 610 files, 0 hits. The commit message: 0 hits.
- Reads: none in this commit, none by me.

**Path:** step 5. Moved: the readable-findings stop is stamped after review round 3 and merged. Not touched: the
company repos, any org.
