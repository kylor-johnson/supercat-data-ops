# Task note: readable findings, the follow-ups before the graded rerun (main track step 5)

**Status (2026-11-13): Done: merged `f58df36a4`.** History, not orders.

Written 2026-11-11 by the orchestrator. Not started. It runs after `plan/tasks/READABLE_FINDINGS.md` (merged
`b98cf8a78`) and the mixed-state fix (merged `3f906beb1`), and before the rerun's reads, so that what Kylor grades
holds no false or unkeepable line.

Sources, all in the repo: the "Fix in the next step" lists of `plan/reviews/do-readable-findings_round1.md` to
`_round3.md` and `plan/reviews/do-mixed-state-card_round1.md`; `plan/KNOWN_LIMITS.md` rows 17 and 19; `plan/LOCKED.md`
item 42 (Kylor's two calls, 2026-11-11). Round 3's item 1 is done (`3f906beb1`).

Branch `do/readable-followups`, in its own worktree. Read `CHARTER.md`, `plan/LOCKED.md` (items 3, 8, 9, 29, 34, 37,
39 to 42), `READ_FIRST.md`, `PATH.md` section 3, `IMPORT_BEHAVIOR.md`, this note, the four review files above,
`rules/confirm_once.py`, `rules/rv1_accepted_with_issues.py`, `rules/every_load.py`,
`rules/bc_do_11_customers_refused.py`, `rules/context_record.py`, `rules/run_live.py`, `rules/templates.json`,
`evals/charter_lint.py`, `context/L1.json` to `L6.json`, `plan/REVIEW_PROMPT.md`.

**Serves** (`PATH.md` section 4)
- Path step: LOCKED item 30 step 5 (the graded rerun), its last preparation.
- Skill or job: Skills 1 to 5 (every finding the six clients have); Skill 2's intent marks (confirm-once); Skill 8 gets cleaner "at the source" parts.
- Harness gap: presentation (one question per card, held by the lint for every card), context (the data map decides whose side), and the runner (a saved-reads-only entry point a reviewer can run).
- Wedge: 06 catalog QA and governance; 05 change propagation.
- Board case or account: the six rerun clients; L2's customers card; L5's empty files; L1, L2 and L4's inventory lines outside eCat; L6's confirm-once card.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Confirm-once cards (L6), the L2 customers card, and the new L5 empty-files card, in five parts | a client card as a design only Kylor reads | "Every client card goes through Kylor; none goes to a client" |
| Lines outside eCat on L1, L2 and L4 inventory, now quiet: a count as proof | run record; support note | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| RV1's and CO1's notes on lines one check hands the other; "On SuperCat's side" parts | support note | "Support doesn't have to dig" (Four results) |
| The one-question lint over every card; the list of cards it trips | sessions; Kylor's private page | "headline, one line, one question" (Who reads what) |
| The saved-reads-only runner command | sessions | "Every client card goes through Kylor" (the reviewer re-derives what he grades) |

## 1. Must be fixed before the rerun

Anything here would put a false or unkeepable line on an output Kylor grades. Each item: what, done when, edit class.

1. **Kylor's call (a), LOCKED 42(a): no question about inventory lines outside eCat on L1, L2 and L4.**
   - Those lines become quiet: no question, no card; the count stays on the run record and the support note.
   - A line for a product that is in the client's eCat products file, or any other warning or failure, keeps its
     finding. Sort by the importer's message from code (`IMPORT_BEHAVIOR.md`), not by guess.
   - L2's Product Stories and L4's hand-built Products lines are not inventory: support only, "On SuperCat's side"
     (the data map, L2-M2, L4-M2).
   - L6 is not covered: its question stays.
   - Done when: on the saved reads, L1, L2 and L4 get no confirm-once card; each inventory line count is on the run
     record; a saved pass case and a wrong answer (the old question) per client; Stop 1 lists, per client, where every
     outside-the-catalog line now lands.
   - Edit class: **O** (LOCKED 42(a)).
2. **Kylor's call (b), LOCKED 42(b): L5's empty files become a client card**, and its "at the source" part names the
   sender. Today it says "ask them" to two senders (L5-M1: the client's ERP partner pushes `products.csv`, SuperCat's
   X5 job pulls it; round 1 item 4).
   - Name the sender only from a source (load times against the X5 schedule in L5-M2, a log field, server code);
     where none states it, the card says nothing about the sender and the support note says NOT CHECKED. KNOWN_LIMITS
     row 13 says the log can't say who moved a file: start there.
   - Done when: L5's saved reads give one client card in five parts with one question, the proof underneath, and the
     sender named with its source or NOT CHECKED in the note; KNOWN_LIMITS row 17 struck with the commit.
   - Edit class: **P** for the reader change; **N** for the wording.
3. **RV1 hands lines to CO1 that CO1 never shows** (round 1 item 2; round 3 item 3). RV1's note says these lines "are
   sorted by the rows-outside-the-catalog check", but CO1 keeps a file type only if the pattern is in its latest
   load: L1's Products and L6's Products and Product Stories lines are reported nowhere.
   - Done when: every line RV1 hands off is shown by CO1, or CO1's note says "seen until <day>, not in the latest
     load"; a case for each of the three file types. Check against item 1: the hand-off must still hold once L1's
     inventory is quiet.
   - Edit class: **M**.
4. **RV1's "At the source" ignores the data map** (round 1 item 3; round 3 item 4). It tells the client to correct and
   resend files SuperCat makes: L2's Products and Taxonomies (L2-M1, M3), L3's Products (L3-M1), L5's Inventory
   (L5-M2).
   - Done when: the part is taken from the data map and says "On SuperCat's side" for those four; a saved case for a
     SuperCat-made file and its wrong answer (the client told to resend).
   - Edit class: **N**.
5. **CR1 leaves out a cause it has on L2's customers card** (round 2; round 3 item 6). "Default price code can't be
   blank" isn't in CR1's patterns (`bc_do_11_customers_refused.py:66`); six of the 14 customers fold into "And 6 more";
   the 3 customers with both problems show only the email cause, so fixing the email alone wouldn't load them.
   - Done when: every cause in L2's saved read is named with its count (re-derive 109 / 3 / 14 distinct customers); a
     customer with two causes shows both; "fix it yourself" covers both causes.
   - Edit class: **N**.
6. **One reply confirms two patterns on L6's card** (`do-mixed-state-card_round1.md`, next step 3). When two
   unconfirmed file types share a card, the headline names one, but one "This is expected" would confirm both. L6's
   real card (sales and inventory) is in this state.
   - Done when: the headline or the reply instruction names every pattern the reply confirms; the mark written from
     one reply covers exactly what the card named; a pass case and a wrong answer.
   - Edit class: **M**.
7. **One question per card, for every card** (KNOWN_LIMITS row 19). The test today bans two old phrasings on the
   CO-L6 cases only.
   - Add to `evals/charter_lint.py` as a gate over every client card: one question mark, one reply instruction, and no
     ask worded as a statement ("Let us know whether ...", "Tell us ...").
   - Expect it to trip existing saved cards on its first run. **List every card it trips, with the line, for Kylor at
     Stop 1, before changing any.** No approved class covers removing a second question: stop and ask him.
   - Done when: the lint runs over every card as a gate; Kylor has answered on the list; the tripped cards are fixed
     to his answer; a wrong answer with a second question in other words trips the lint; row 19 struck.
   - Edit class: **none fits; Kylor's yes, quoted, at Stop 1**.

## 2. May wait (do in this branch only if no saved answer changes)

8. **A saved-reads-only entry point for the live runner.** A reviewer's run of `rules/run_live.py` on saved reads was
   blocked by a safety classifier in round 2 (reported in the orchestrator's session; not in the repo). Give it a mode
   that reads only saved files and can't open a database connection (no driver import, no MCP call), and name the
   exact command in `plan/REVIEW_PROMPT.md` check 4. Needed before the rerun's first review, so do it here.
   - Done when: the command reproduces the six clients' saved outputs byte for byte; a test shows it refuses to
     connect. No saved answer changes.
9. **`line_feed_split` has no saved case** (round 2; round 3 item 7). Done when: a pass case and a wrong answer exist.
   New cases only.
10. **The 10% promise on a file with no count** (round 1 item 1; round 3 item 2). After item 1, no confirm-once card
    on the six makes it, but `context_record._check_expected` still accepts a mark with no `loaded`. Done when: the
    loader refuses such a mark (a refusal test), and the card makes no fall promise for a file without a count. If a
    saved answer changes, class **M**.
11. **A finding card hides a held question** (`do-mixed-state-card_round1.md`, next step 2). When a confirmed pattern
    speaks up, a question held for another type is mentioned nowhere. No client has a mark, so the rerun can't reach
    it. Done when: the finding's support note names the held question; a case. Support note only, class **M**.
12. **"Reply 'This is expected' and we stop asking"** while the details still ask about codes (round 3 item 8). Not
    wrong. No change; Kylor judges it at grading.

13. **RV1's first sentence is dropped on L5's and L6's real output** (found at Stop 1): the claim check refuses
    its bare "30" and "2". Added before the rerun (an output missing its headline). Done when: the sentence cites
    its facts and survives on both; a case for each; the claim check still drops a truly uncited number. Edit class
    N if a saved answer changes.

Kylor's answers at Stop 1 are LOCKED 43 (edit class 43).

## 3. Stops and bounds

- **Stop 1** (private page plus a 5-line report): for items 1 to 7, the before and after of every saved answer that
  will change, by case and class; per client, where every outside-the-catalog line lands under item 1; the sender
  evidence for item 2; **the list of cards item 7's lint trips**, with the line; questions for Kylor in one list,
  recommendation first, only what code, saved reads, the KB and tickets can't answer.
- **Stop 2:** built, pushed, not merged; the evidence record (`plan/EVIDENCE_TEMPLATE.md`); a private before/after page
  showing every changed card as the client would read it, five parts, proof underneath; every suite; then a fresh
  reviewer from `plan/REVIEW_PROMPT.md`.
- **Done when:** items 1 to 7 meet their done-when lines; every changed saved answer is logged before and after with
  its class in `evals/REGROUND_CHANGES.md`; golden set plain and `--strict`, rule output, claim check, charter lint
  (with item 7's gate), path gate and the other tests pass; a fresh reviewer stamps.
- No live reads: the saved reads are enough. Read-only; no client contact; no alert channel; nothing written to an
  org; never touch the company repos. Real names private; name scan `--all` (not piped) and every commit message.
  End every report with "Path: step 5. Moved: … Not touched: …".
