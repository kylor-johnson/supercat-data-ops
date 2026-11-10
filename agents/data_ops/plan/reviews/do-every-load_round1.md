# Review: do/every-load, round 1 (main track step 4, every load of every file type)

Reviewed 2026-11-10 from `plan/REVIEW_PROMPT.md` (main at `e4da02330`). Branch `do/every-load` at `be80b12b1`
(`do/kb-fundamentals` merged in at `9de810d78`), in a throwaway worktree. The review ran in the orchestrator's
session, on Kylor's word ("start the review"), not in a fresh one: it had built a private wireframe from the same
saved reads first, so it is less independent than a fresh reviewer. Numbers re-derived from the saved reads
(`private/raw/live_2026-11-06/live_run/`, `private/raw/every_load_2026-11-10/results/`). Server code read at
`9a42cee9c` in the local clone, read-only. Two live reads, both asked for by Kylor today for a question outside this
stop (section "Reads").

## Verdict: FIX FIRST

One fix. Everything else holds.

## What's right

Every load on the six saved reads has a line (136, 527, 20, 67, 503, 195: all re-derived), and the two real findings
are what the logs say: L5's 16 products files whose header was the word null and 5 empty customers files; L6's 30
sales data loads that each turned away between 31,793 and 32,616 rows with 50 logged. The three server-code claims I
checked say what the code says. Every suite and gate is green and the two changed expectations are accounted for.

## Fix now

1. **Ten of L1's per-load lines name SuperCat's pull job as the mover of files that arrived before that job
   existed, and cite the line as Verified.** Who: the builder.
   - **Where.** EL1 on the saved L1 read (`ledger_text_227`): the Customers lines of Sep 22 14:30, Sep 28 18:31 and
     18:36, Oct 7 19:15, Oct 8 14:41 and 14:55; the Inventory lines of Oct 9 11:54 and 17:53; the Portal Invoices and
     Portal Orders lines of Oct 8 18:44. Each reads "map: SuperCat pull job (...) (L1-M1, Verified)" (or L1-M2 to M4).
   - **Why it's wrong.** The record itself says otherwise: L1-M1's note is "before October 2026 the client uploaded
     this file by FTP"; L1-P2 puts go-live at 2026-10-13; L1-D1 to D4 start watching at 2026-10-20, "the first
     scheduled load in the saved read". The September lines are contradicted outright; the Oct 7 to 9 lines are
     off-schedule loads during the build that no source ties to the job.
   - **Cause.** A `data_in` line has no start date, and `every_load.load_line` (`rules/every_load.py`, the `who =`
     line) applies the map's mover to every load of that label whatever its date. `context_record.data_map_context`
     passes mover, effect and schedule only.
   - **Fix.** Give a `data_in` line the day its mover took over (the feed lines already carry `watch_from`), and for
     a load before it write the NOT CHECKED form the line already has for an unmapped label. One pair of cases: a
     load before the day and one after. A wrong name on an output is LOCKED 29's "fix now".

## Fix in the next step

- **The every-load check isn't in the live run.** `rules/run_live.py` still lists nine checks; EL1 runs only through
  `run_rules.py` and by hand on a saved read. Wire it in before the step 5 rerun, or the rerun's run records won't
  carry the per-load lines this step built.
- **The release record wasn't regenerated.** The golden set is `data-ops-v0.38`; `releases/` is unchanged on the
  branch (last regenerated at `636140cf0` for v0.35). Check 8.
- **"Turned away" isn't always a problem (Kylor, 2026-11-10).** L6's sales data: 39,087 lines are loaded for 3,367 of
  3,477 customers, so about 55% of each file loads; in the 50 logged lines per file, 88% are items that aren't active
  products and 12% are customer codes eCat doesn't have. L4's daily inventory warnings (about 896 a file against 1,033
  products) are the same pattern. Both want a confirm-once mark and a check on what loaded, not a finding on every
  run. This changes `LOAD-sales-dropped` and `LOAD-sales-as-clean`, so it needs Kylor's yes recorded as a LOCKED item
  first. KNOWN_LIMITS row 5 (no check reads intent marks) is the same gap.
- **Outputs a person can read (Kylor, 2026-11-10).** He read the run-record lines and support notes as unreadable.
  He wants each finding as: what happened, what it means, how to fix it yourself, or approve and we fix it, and what
  to change at the source or on our side. The data map now holds what the last two need. Task-note material.
- **SWEEP-1-null-file's two assertions went from soft to gate** with no row in `evals/REGROUND_CHANGES.md` (the
  evidence record says it). Same values, tighter; log it.
- **Grammar on a single load:** "1 Sales Data load November 10, 2026 at 08:16 UTC each refused more than 50 rows"
  (`every_load.summarize`, the n == 1 branch for dropped rows).

## Defer

- **The mover on a per-load line comes from the map, never from the load.** The log can't say who moved a file, so a
  by-hand upload on a scheduled feed is still credited to the map's mover after the fix above. Added to
  `plan/KNOWN_LIMITS.md` as row 13.

## What I checked

- **Who reads it (0):** EL1's findings are support-only; a clean run is its run-record lines and nothing else; no
  client card is created or changed. Charter lint PASS, 0 hits.
- **Path (1):** path gate PASS. Step 4, Skill 1 (and 2, 3, 5 in part), wedges 01, 05, 06.
- **Locked items (2):** none reopened. LOCKED 38's correction from code (`8933e4f95`) is evidence-led.
- **Claims (3):** `product_importer_orig.rb:101-102` deletes left-out products only when the load has no error;
  `product_importer.rb:112` deletes them regardless; `option_importer.rb:48-51` sets every option group's option list
  to null before an options load. L5 re-derived: 370 Products loads, 16 refused whole, each with "Field name null is
  unknown"; 46 Customers loads, 5 refused whole on the cleaner's end-of-file. L6 re-derived: 30 Sales Data loads,
  50 logged each, the summary count giving 31,793 to 32,616 turned away; the latest 32,590.
- **Tests (4):** rule output 132/132 (27 soft missed, 0 caught, 14 no rule); golden set 341/341 plain and
  `--strict`; claim check 248 outputs, 0 dropped; read guard 26 reads, 57 refusals, 7 opposites; foundation, context
  (16 refusals), outputs, harden (6) and live-run tests PASS. Three wrong answers checked by hand against their own
  assertions and each trips: `LOAD-null-as-clean`, `LOAD-sales-as-clean`, `LOAD-load-missing`.
- **Expectation edits (5):** 59 cases added, none removed, two changed. `MS-S1b-refused-then-clean` is class L
  (LOCKED 35), logged before and after. `SWEEP-1-null-file` is the soft-to-gate change above.
- **Evidence (6):** the evidence record says "built, not validated: no person has graded it".
- **Names (7):** name scan clean on all 563 files and on the commit messages; a second grep of the diff and the
  messages for the six clients, the two integrators and staff names found only the golden set's own staff-name ban
  list, which is on main already.
- **Records (8):** golden-set history copy `v0.37` kept; handoff updated on main by the orchestrator; release record
  not regenerated (above).
- **Reads (9):** 26 of the 30 approved, as the evidence record counts them.

## Reads

Not this stop's. Kylor asked today whether L6's turned-away sales rows and L4's inventory warnings matter. Two
SELECTs, one org each, by the orchestrator: sales data rows and customers for L6; product count for L4. They ran
outside `read_guard.py` (the sales data table isn't on its list); two earlier tries failed on a wrong column name and
returned nothing. Saved privately with step 4's reads.

**Path:** step 4. Moved: nothing (review only). Not touched: the branch's code, the golden set, main.
