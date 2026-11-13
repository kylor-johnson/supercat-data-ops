# Task note: hardening from the first live run (main track step 2)

**Status (2026-11-13): Done: merged `818cd0446`.** History, not orders.

**Done:** stamped in review round 7 and merged at `818cd04` (2026-11-10). Kept as the record of what this step asked.

Written 2026-11-06 by the orchestrator, on Kylor's yes (`plan/LOCKED.md` items 25 and 26). The first live run
(`plan/tasks/LIVE_RUN.md`, branch `do/live-run`) found eight mistakes in the agent's own output, and Felix's newest
review (private copy `~/scratch/dataops/review/felix/felix_v1_execution_working_doc_2026-11-06b.md`, from line 4174)
found the same three failure kinds in Felix's tracing. This task fixes both, with no new database reads.

Start after `do/live-run` is stamped and merged. Branch `do/harden`, in a worktree:
`git worktree add -b do/harden ../supercat-data-ops-harden main`. Read `CHARTER.md`, `plan/LOCKED.md`,
`READ_FIRST.md`, `PATH.md`, `plan/SKILLS.md` section 4, this note, and the live-run page's "What surprised me" table and
evidence record (`~/scratch/dataops/private/reports/live_run_2026-11-06.html`).

**Serves** (`PATH.md` section 4)
- Path step: main track step 2, hardening from the first live run.
- Skill or job: Skills 1 to 5; through the three shared rules, every skill that reads the database or writes a run record.
- Harness gap: three rules every answer follows (a capped read says so; a failed sentence never erases its finding; every run record names its code version), plus the eight output mistakes the live run found.
- Wedge: 08 order integrity; 01 product ingestion; 06 catalog QA.
- Board case or account: the live run's four clients: L1 (F32), L2 (F28), L3 (F22), L4 (F15).

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Run-record lines: the dates a capped read covered, the finding kept when a sentence is dropped, the code version | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes: the finding kept, with the dropped sentence's reason | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| Client card designs: the "everything else is fine" tail, plurals, "All" on a subset | Kylor only | "Every client card goes through Kylor; none goes to a client" |
| Rule files, `common.py`, `claim_check.py`, the runner, new golden cases | sessions | "Each check is a skill … one shared harness" |
| The private page with before and after | private page (Kylor) | "Private page: Kylor and the support lead" |

## 1. Three shared rules (one commit each, in `rules/common.py` or the claim check, so every check inherits them)

1. **A capped read says so.** Every read records the rows it returned against its LIMIT and the dates it covered. When
   a read hits its LIMIT, the check's run-record line names the dates it actually covered ("covers October 30 to
   November 6, not 30 days"). A check that needs the whole window says NOT CHECKED with those dates. The feed check
   never calls a feed "irregular" on a capped import log, and the pictures check itself, not only the runner, refuses
   a read at its LIMIT. Felix's lesson: a size limit must never silently strip the evidence.
2. **A failed sentence drops only itself.** When the claim check drops a part, the check's finding stays: its count,
   its dollars and its N of M go on the run-record line and in the support note, with the dropped sentence and the
   rule that dropped it. A check is NOT CHECKED only when its read failed, never because one sentence failed. Fix the
   false positive that hid L2's 10 stuck orders ($113,205.23): "took none of" either cites the 0 count from the
   order-type read or is reworded. Felix's lesson: an evaluation that can't finish leaves a durable receipt and loses
   nothing it already knew.
3. **Every run record names its code version:** the commit and whether the tree had changes, beside the release id.
   Felix's lesson: evidence from one commit isn't proof for another.

## 2. The eight mistakes (each a new golden case frozen from the saved live reads, with its opposite)

From the live-run page's table. Freeze each from `~/scratch/dataops/private/raw/live_2026-11-06/live_run/` with
`evals/extract/live_run_freeze.py` (scrubbed, L-codes only), then fix:
1. L2's import checks saw 7 days and said "last 30 days" (rule 1).
2. L2's order report thrown out by the wording rule (rule 2).
3. L1's card says "Everything else is fine" while orders wait with no failure recorded: no such tail when anything
   waits.
4. "1 orders your reps sent isn't": plurals.
5. "All 112 customers: the buyer email isn't valid" when 126 are out: no "All" on a subset.
6. L4's clean inventory line lists 12 collections by code: a clean run-record line carries counts only.
7. L1's nightly feed missed three nights and nothing said so: until the context record (step 3) gives the rhythm, the
   support note names a feed that loaded daily and then stopped, as "NOT CHECKED: too new to watch, last load <date>".
   Never silence.
8. L2's picture read at its LIMIT (rule 1).

Kylor's F22 feedback (failures before go-live are build noise) needs the go-live date, so it belongs to step 3,
not here. Don't touch MS-B1.

New cases only. An existing expectation changes only in an approved class (`plan/LOCKED.md` items 9, 17 to 22), logged
in `evals/HARDEN_CHANGES.md` with a history copy. Then rerun `rules/run_live.py` on the saved reads (no new reads) and
put each client's run record before and after on the private page.

## 3. Stops

- **Stop 1, before code:** a short private page and a report of 5 lines or fewer: for each rule and each mistake, the
  case you'll freeze, its assertion and its opposite.
- **Stop 2, built:** pushed on `do/harden`, not merged; suites before and after (golden set plain and `--strict`); the
  before and after run records on the page; the evidence record (`plan/EVIDENCE_TEMPLATE.md`; Real output: the saved
  2026-11-06 reads, rerun; Graded: Kylor's F22 feedback, carried to step 3). Then a fresh reviewer.

## 4. Bounds

- No database reads; no client contact; no alert channel of any kind.
- Not the context record, not new checks, not the second track. Don't touch MS-B1 (step 3).
- Real names only in `~/scratch/dataops/private/`. Name-scan every commit.
- Never touch the company repos (`git show` and read-only GitHub only). Never edit orchestrator files; propose them.
- Plain words, verdict first, no codes in reports to Kylor; end with "Path: step 2. Moved: … Not touched: …".
