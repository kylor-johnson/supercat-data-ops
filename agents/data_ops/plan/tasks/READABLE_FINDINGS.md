# Task note: findings a person can read, and confirm-once (main track step 5, before the reads)

**Status (2026-11-13): Done: merged `b98cf8a78`.** History, not orders.

Written 2026-11-10 by the orchestrator, on Kylor's "yes to both" (`plan/LOCKED.md` items 39 and 40). Not started.
It runs before the six-client rerun so that what Kylor grades is already in the shape he asked for.

Why: Kylor read step 4's real output and couldn't use it. The findings are true, but they come out as audit lines.
And two of them (L6's sales rows, L4's inventory warnings) aren't problems at all once you know what loaded.

Branch `do/readable-findings`, in a worktree. Read `CHARTER.md`, `plan/LOCKED.md` (items 8, 15, 26 to 40),
`READ_FIRST.md`, `PATH.md`, `IMPORT_BEHAVIOR.md`, `rules/templates.json`, `rules/common.py` (`card3`, `finish`),
`rules/every_load.py`, `rules/rv1_accepted_with_issues.py`, `rules/context_record.py`, the step 4 review records
(`plan/reviews/do-every-load_round1.md`, `_round2.md`), `plan/KNOWN_LIMITS.md`, and this note. Kylor's private page
(`~/scratch/dataops/private/reports/wireframe_today_2026-11-10.html`) is the picture of the target; its wording
marked "drawn" is the orchestrator's, not a decision.

**Serves** (`PATH.md` section 4)
- Path step: LOCKED item 30 step 5 (the graded rerun), its preparation.
- CEO frame (item 33): 1.0, naming what broke, for whom and why, in words the owner can act on. The "approve and we fix it" part is wording only; 2.0 is not started.
- Skill or job: Skills 1 to 5 (every finding's output); Skill 2's intent marks (the confirm-once mark); Skill 8 (propose the fix) gets its first cases from the "fix it yourself" and "at the source" parts.
- Harness gap: presentation (one output shape every check inherits) and context (a mark a check reads; KNOWN_LIMITS row 5).
- Wedge: 06 catalog QA and governance; 05 change propagation.
- Board case or account: the six rerun clients; L6's sales data and L4's inventory file are the two confirm-once cases; the ticket sweep's cases where support had to dig.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| A finding's card in five parts (what happened; what it means; fix it yourself; or approve and we fix it; at the source or on SuperCat's side) | a client card as a design only Kylor reads | "Every client card goes through Kylor; none goes to a client" |
| A confirm-once question for an expected pattern, in the same shape | a client card as a design only Kylor reads | "whether each change looks intended" (The job) |
| A problem in a SuperCat-run job, in the same shape with no client part | support | "Support doesn't have to dig" (Four results) |
| The proof under each: per-load lines, counts, what wasn't checked | support note; run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| A confirmed mark in the client context record, read by the checks | sessions | "Weigh it against the org's own history and settings" (Steps for any finding, 2) |

## 1. Carried from step 4's reviews, first

- Wire the every-load check into `rules/run_live.py` (a tenth check under Skill 1) with its frozen-read test.
- Regenerate the release record; add EL1 and the client data map to its SPEC.
- The single-load grammar slip in `every_load.summarize`.

## 2. Confirm once (LOCKED 39)

- Sort a load's turned-away rows and warnings by the importer's own message into **outside the catalog** (an item
  that isn't an active product; "Product not found") and **should have matched** (a customer code eCat doesn't have;
  anything else). From server code, per file type, in `IMPORT_BEHAVIOR.md`.
- Count what loaded. This needs one new read per client (the loaded row count for the file type) declared through
  the read guard; state the reads at Stop 1. Where no count can be read, say so: NOT CHECKED, never a guess.
- The mark: a line in the client context record (section intent, LOCKED 34's roles), naming the pattern, who
  confirmed, when and the source. No mark exists today; the six records stay empty until a person confirms.
- Before a mark: one confirm-once question. After: quiet, and a finding only when what loaded drops or a new reason
  appears. The thresholds for "drops" are a Stop 1 question, recommendation first.
- Cases (class M): L6's sales data, L4's inventory warnings, each with its opposite (the same file when the loaded
  count falls; a new reason). LOAD-sales-dropped and its pair change; log them.

## 3. Five parts (LOCKED 40)

- One shape in the harness that every check's finding fills; a part with nothing true to say is left out.
- "Fix it yourself" and "at the source" are written only from what a source states: server code, the KB by slug, the
  client data map (who sends the file). No invented step. Where the map says the job is SuperCat's, there is no
  client part and the reader is support.
- The existing three cards (an order waiting on a customer number, customers left out of a file, an order that
  wasn't saved) are re-cut into the shape first; then the every-load findings (the null and empty files, options
  without groups), the feed check and the refused-lines check. Class N, each logged.
- Item 8's card rules stand: no can't-see or not-checked wording on a card; a card has a question; no card for a
  clean run. The claim check covers every new sentence.

## 4. Stops and bounds

- **Stop 1:** the shape with two real examples filled (one client-side, one SuperCat-side); the sorting table from
  code; the mark's format; the read list; every saved answer that will change, by case; questions for Kylor in one
  list, recommendation first, only what code, saved reads, the KB and tickets can't answer.
- **Stop 2:** built, pushed, not merged; the evidence record; a private before/after page in the five-part shape on
  the saved reads; every suite; then a fresh reviewer.
- **Done when:** on the saved reads every finding the six clients have comes out in the five parts with its proof
  underneath; the two confirm-once cases come out as questions, not findings; the every-load check is in the live
  run; suites pass; a reviewer stamps.
- Read-only; no client contact; no alert channel; nothing written to an org; never touch the company repos; real
  names private; name-scan every file and commit message. End reports with "Path: step 5. Moved: … Not touched: …".
