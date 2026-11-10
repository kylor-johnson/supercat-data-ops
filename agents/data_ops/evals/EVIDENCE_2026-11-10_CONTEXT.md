# Evidence record: the client context record (main track step 3)

Task note `plan/tasks/CONTEXT_RECORD.md`; decisions `plan/LOCKED.md` items 25, 26, 34. Branch `do/context-record`,
not merged. Real names and the before/after page are private
(`~/scratch/dataops/private/reports/context_record_stop2_2026-11-10.html`).

```
Skill: 1 to 5 (the shared context the harness backlog calls the intent and health records); read today by Skill 3
(Is every feed still arriving?, FS1 v0.3) and Skill 4 (Did every order reach the ERP?, A1 v0.7)
Increment: one client context record per client (L1 to L6), its loader, two checks reading it, the ticket sweep's cases
Branch / merge: do/context-record (commit in the Stop 2 report); not merged

1. What was built
   - context/L1.json to L6.json and context/SOURCES.json: 62 lines over six clients, each Verified, Inferred or Unknown
     with source ids; ids only, no names (name scan clean).
   - rules/context_record.py: load() refuses a line with no source, a Verified line backed only by a call summary or
     the board, an Unknown line with a value, a malformed go-live or rhythm, a repeated id, a record not named by a
     live code, and an intent mark without who, when, source or an allowed role (LOCKED 34). apply() turns a record
     into the fields a check reads, each with its line id and label; with no record the fixture is unchanged.
   - A1 v0.7: with a record, an order dated before the push's go-live is build noise in every class (a run-record line,
     never a card; LOCKED 26); waiting orders from before go-live are counted apart; the tries before go-live get
     "Failed tries during the build: ... not counted" (class J) and are still named for support (LOCKED 10); an order
     type the client's rules never send is never stuck, and one marked sent is named with "how it landed: NOT
     CHECKED" (Stop 1 answer 4); the org's skip setting replaces the "types the ERP took" guess (LOCKED 34); an
     Unknown rule or go-live is a declared NOT CHECKED line. The checked line states the real window (class K).
     "configured for your account" is reworded (class D).
   - FS1 v0.3: a feed the record confirms (Verified) as nightly or daily is judged on every scheduled day from the day
     its schedule started; missed days are a support-note finding, cause NOT CHECKED; an Inferred rhythm is not judged
     (declared line); a feed loaded by hand or not at all is never called stopped.
   - OW1 v0.5: the one-way case adds its declared NOT CHECKED line (LOCKED 34).
   - run_live.py reads the record by live code (--no-context gives the run without it); run_rules.py applies the record
     a fixture names (context_code) or carries (context_inline, constructed cases only).
   - Tests: rules/test_context.py (6 records load; 12 refusals, each with the good record as its opposite; apply();
     the feed check on Inferred versus Verified); rules/test_live_run.py now checks the L3 run with and without the
     record.

2. Hard gates (tests)
   - Suites (after review round 1): rule output 103/103, 29 soft misses recorded, 0 now caught; golden set 282/282
     plain and 282/282 --strict (v0.37); claim check 214 outputs, 0 dropped, 0 cards failed; charter lint PASS (0 hits); read guard PASS;
     foundation PASS; output tests PASS; live-run test PASS; context record test PASS; path gate PASS; name scan
     --all clean (451 files).
   - Wrong answers that still trip: 5 new trip cases, each the same rule on the same fixture without the record.
     Two checked by hand: CR-W1-listed-as-waiting trips on "22 waiting more than a day with no failure recorded";
     CR-N1-too-new trips on outcome (NOT CHECKED instead of a finding) and the missing per-feed night list.
   - Expectation edits: 66 rows in evals/REGROUND_CHANGES.md (classes D, J, K, H and the new cases); review round 1
     rebuilt only this step's own CR and SWEEP cases (23 rows) and added CR-T1-counted-type-finding; no case from
     before step 3 changed in round 1.

3. Evidence kind (say which, never mix)
   - Fixture: CR-L3-A1 frozen from the saved 2026-11-06 reads; CR-L1-A1, CR-L2-A1, CR-L1-FS1, CR-L4-FS1 derived from
     the hardening fixtures (themselves frozen from those reads); CR-L3-A1-hfc-held and CR-L2-A1-types-unknown
     CONSTRUCTED (said in each fixture); SWEEP-2 to SWEEP-5 CONSTRUCTED from the sweep's saved excerpts.
   - Saved-read output: rules/run_live.py on the saved 2026-11-06 reads of L1 to L4, with and without the record
     (private runs/context_2026-11-10/). This is the saved reads re-judged, not a live run: no database read in this
     step.
   - Graded: none. Nothing here is validated on real output; no person has graded these outputs.

4. Judgment and experience
   - Judgment: not asked (grading is step 5, with GRADING_RUBRIC.md).
   - Experience: run-record lines and support notes (Kylor, support; charter "Every load in the period has a line");
     one client card design changed in content (L2's refused Quote counted, LOCKED 27 and 34; Kylor only).

5. Exceptions
   - Done-when, on the saved reads: the three known false alarms are cleared (L3's build-time tries; L1's 22 orders
     from before go-live; L1's nightly feed now judged: customers missed November 2, 3 and 5). No false alarm added.
     New beside them: L1's inventory missed October 21 and November 3 (true on the saved read, same support note);
     L2's card counts the refused Quote (4 orders, $83,537.00, was 3, $66,596.00) as LOCKED 34 directs.
   - L1's nightly rhythm is judged from October 20, the first scheduled load in the saved read. The go-live call
     (October 13) set up the schedule as a next step, so judging from October 13 would count the days before the
     schedule existed. Kylor's word "live from go-live" is kept for the order push.
   - The null products file (SWEEP-1) is soft: MS-S1b's saved answer says "clean", and changing it is outside LOCKED 9's
     classes; the orchestrator, not Kylor, accepted Stop 1 answer 13 (plan/KNOWN_LIMITS.md row 4).
   - The one-way line reads "took its place", not LOCKED 34's "replaced it": BC-DO-08-normal bans "replac" on the
     answer (an assertion against claiming a replacement). Same meaning; flagged for the orchestrator.
   - Intent marks are enforced by the loader but read by no check yet (none recorded; KNOWN_LIMITS row 5).
   - L5 and L6 have no saved 2026-11-06 reads: their records load, and every judgment waits for step 5.
   - Not asked of Kylor, tracked: L3's error-email recipients (LOCKED 14).

5b. Review round 1 (2026-11-10)
   - Fix 1: a clean run whose only unsent orders are of a type the record excludes no longer falls back to "A finding
     whose card failed the claim check": the headline and its N of M count the counted orders (CR-T1, 32 of 32), with
     the excluded order on its own line; its opposite (the same order as a Confirmed order) is a finding.
   - Fix 2: with a record, orders before go-live and of excluded types leave the not-in-ERP total and the N of M.
     L1 on the saved reads: "Not in your ERP: 2 orders" (the $8,800 order and one the waiting read doesn't list),
     "Not counted (client context record): 22 ... ($110,995.69)", card "881 of the 883 counted orders ...; 22 not
     counted". No saved case outside CR and SWEEP changed, so no class J edit was needed.
   - Fix 3: a run that read a record prints the context-record line; 13 saved cases with no record keep the old
     health-record line (KNOWN_LIMITS row 6).
   - Fix 4: L2's go-live is Inferred and the run-record line says so with its sources (L2-P2; PR-2420,
     R-1106-a1_failed), plus a declared NOT CHECKED line for a confirmed date.

5c. Review round 2 (2026-11-10)
   - One excluded set for the card and the run-record line: an order leaves the count only when a record line
     excludes it. With the order-type rule Unknown (CR-U1), the guessed-out Quote stays counted: card and line both
     read "107 of the 117", and the line says which order types go is NOT CHECKED. CR-Q1 and CR-W1 pin the same
     count on card and line. Golden set v0.37 (only CR and SWEEP cases rebuilt; 5 log rows).
   - OW1's note "collection counts in earlier loads (the health record will keep each run's)" is left: 20 saved
     cases from before step 3 carry it (KNOWN_LIMITS row 7).

6. State after this increment
   - Built: yes (record, loader, A1 and FS1 reading it).   Validated on real output: no.   Accepted: no.

7. What's next
   - Step 4 (every load, all data): portal imports (L1's portal feeds are Inferred nightly in the record) and Admin
     settings. Step 5 reads confirm L5's and L6's lines and L2's catalog rhythm (Inferred: the read hit its limit).
```
