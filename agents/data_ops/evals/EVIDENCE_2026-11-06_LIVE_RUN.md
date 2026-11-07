# Evidence record: the live run of Skills 1 to 5 (main track step 5, 2026-11-06)

Task note `plan/tasks/LIVE_RUN.md`. Live codes only; the key and every real row are private
(`~/scratch/dataops/private/`). The private page with the run records, notes, card designs and the rubric under each
is `reports/live_run_2026-11-06.html` (never committed).

```
Skill: 1 to 5 (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every
order reach the ERP?; Catch what a load left broken in the catalog)
Increment: the live runner covers all nine checks; first run on real output, four clients
Branch / merge: do/live-run, not merged

1. What was built
   - rules/run_live.py: one builder per check maps the saved reads to its fixture shape, runs evaluate() and
     finish(), writes one run record per client per run (every check's line, clean or not, N of M; the support note
     where there is something to explain; a card only as a design for Kylor). A missing read is NOT CHECKED with its
     reason; a check that doesn't apply names the setting (export type Pull; no inventory load in the window). A
     check whose output fails its own claim check is NOT CHECKED with the failure, never passed.
   - rules/test_live_run.py, run in rules/run_rules.py: the runner on a frozen, scrubbed copy of one client's reads
     (evals/fixtures/live_run_L3/, made by evals/extract/live_run_freeze.py).

2. Hard gates (tests)
   - Suites before: rule output 68/68 (27 soft misses); golden set 219/219; claim check 138 outputs, 0 dropped;
     charter lint 0 hits; read guard PASS (21 reads); path gate PASS.
   - Suites after: the same, plus the live-run test PASS (9 checks, 0 failures); golden set 219/219 plain and --strict.
   - No existing expectation changed.

3. Evidence kind (say which, never mix)
   - Fixture: the live-run test's frozen copy of L3's reads (scrubbed: item numbers, picture names, emails, order
     prefixes, org id). It is evidence about the runner only.
   - Real output: live run 2026-11-06 on L1, L2, L3, L4; 40 of 40 database reads (39 through rules/read_guard.py
     with receipts, 1 org-id lookup outside it, approved); one earlier read of the day reused (L3's error-email
     setting, same receipt). 36 check results: 25 ran, 11 not applicable or NOT CHECKED, each with its reason.
     HelpScout ticket timing: 2 BigQuery reads (24 tickets since Sep 15), outside the Postgres budget.
   - Graded: none yet.

4. Judgment and experience
   - Judgment: not asked yet (Kylor grades on the private page).
   - Experience: run record (Kylor, support): "Every load in the period has a line on the run, explained or NOT
     CHECKED". Support notes (support): "What the data shows, the trail, the ticket, what wasn't checked". Card
     designs (Kylor only): "Every client card goes through Kylor; none goes to a client".

5. Exceptions
   - Not checked for budget: inventory per collection at L1 and L2 (their inventory check says so); per-order names
     on the sent-not-stored check (the cards name no one).
   - Partial reads: L2's import-log reads hit the 500-event limit (7 days, not 30 or 90); L2's picture read hit its
     40,000-row limit (pictures NOT CHECKED there).
   - The order-push check's card failed its own claim check on L2's data (NOT CHECKED there; proposed test below).
   - Two of nine checks (RV1, DO-06) have no templates.json contract: the runner writes "no template (sentence
     check)" as the record's contract version instead of raising (in run_live.py only; common.py unchanged).
   - Proposed tests from what surprised (written as golden cases HD-* in the hardening, do/harden):
     a. FS1 on a ledger whose LIMIT was hit says NOT CHECKED with the dates read; RV1 and DO-06 state the dates
        covered, not "last 30 days" (opposite: a full read is judged).
     b. A1 with a stuck order of a type the ERP took none of: the card renders and "none" cites a zero count
        (opposite: BC-DO-01-L5-other unchanged).
     c. A1 with orders waiting and no failure recorded: no "Everything else is fine" tail on the card (opposite: none
        waiting keeps it).
     d. OT6 with one open order: "1 order ... isn't" (opposite: six stays plural).
     e. CR1 where one reason covers part of the refused customers: no "All" before the count (opposite: all keeps it).
     f. OW1 clean: the run-record line carries counts, no per-collection rows (opposite: a finding keeps its rows).
     g. FS1 with a feed daily for 14 days then 3 missed: the note names it as too new to watch, never silence
        (opposite: an irregular weekly feed isn't named).
     h. PX1 on a read at its LIMIT: NOT CHECKED (opposite: under the limit is judged).

6. State after this increment
   - Built: yes (runner on all nine checks)   Validated on real output: no (not until Kylor grades; only the outputs he
     reads count)   Accepted: no

7. What's next
   - Superseded by 41e9fbe (2026-11-06): there is no Stop 3 and no grading of this page. Kylor's F22 feedback (failures
     before go-live are build noise) is the grade, carried to main track step 3 (the client context record). The
     proposed tests above became golden cases HD-* in the hardening (plan/tasks/HARDEN.md, branch do/harden,
     evals/EVIDENCE_2026-11-06_HARDEN.md). The board's L1 stop is named for support there (too new to watch); its
     rhythm waits on the context record.
```
