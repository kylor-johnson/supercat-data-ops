# Fix queue: the audit's fixes, in the order they run

Owner: the orchestrator. Source: the audit's Stop 2 fix list (branch `do/audit`, 2026-11-04; the private page
`reports/audit_2026-11-04.html` holds the evidence with real names). Kylor's call, 2026-11-04: the importer-docs fix
runs first, then "every load accounted for", and **every other fix still runs after them**. Nothing leaves this queue
unless Kylor says drop it.

**Where this sits:** step 3 of `PATH.md` ("make it good"), after step 2 (measure). Row 1 is done (`2f79aa4`). The rows below are in the order the skills doc's harness backlog sets (2026-11-04).

How it works:
- One fix per worker session, from the top of "Next". The orchestrator writes each task note from its row.
- A fix that touches a check also moves that check onto typed facts. That's not a separate project.
- The load ledger, `facts.py`, `claim_check.py` and the release record are the orchestrator's files. Workers propose
  changes to them; they don't edit them.
- Reads marked "needs Kylor's yes" wait for it. Each is one org, SELECT only, under 30 s, with a LIMIT.
- When a fix is stamped and merged, the orchestrator moves its row to "Done" with the merge commit.

## Next (in order)

**Re-ordered 2026-11-04 under the skills doc's harness backlog** (`plan/SKILLS.md` section 5, merged `d7fe9c3`): a gap that blocks many skills goes ahead of a fix that touches one. Kylor's call holds: "every load accounted for" runs first. **Path step 2 (measure) is done (`d7e7f6d`, 2026-11-05): every row below is scored against `evals/BASELINE_v3.md`; a row counts only when its scored lines turn ok and go back to gate, and no other line gets worse. Row 2 (every load accounted for) is done (`f870048`, 2026-11-05). Next: Order 2, row 12 (one org per read, in code): task note `plan/tasks/ONE_ORG_PER_READ.md`.** Row numbers are ids and don't change; the Order column is the run order.

| Order | # | Fix (audit number) | What | Owner | Size | Waits on | Why here (`plan/SKILLS.md` section 5) |
|---|---|---|---|---|---|---|---|
| 2 | 12 | One org per read, in code (charter bar 4; added by the orchestrator, not on the audit's list) | Every live read is bound to one org by the harness, not by habit; a read without an org binding refuses to run | Orchestrator (harness), worker for the checks | S to M | Fix 2 (it touches the ledger read) | Up from last: blocks 8 skills; touches the ledger read row 2 changes |
| 3 | 6 | Claim-check gaps (fix 7) | A required not-checked part on every card; retire the "All good" status; a quantifier rule ("every", "only", "never"); fixtures from mixed dates marked derived | Orchestrator (`claim_check.py`); worker for templates | S | Nothing | Up: blocks 5 to 7 skills; one session with row 5 over the shared claim check; also adds the agent name and Operations promises to the client banned list (blocks 7) |
| 3 | 5 | Orders that landed wrong (fix 13) | Every order card carries "landed correctly in the ERP: NOT CHECKED" | Worker | S | One read, needs Kylor's yes (F22 error-email recipients). Telling engineering about the order-type mapping is Kylor's call | Up, with row 6 |
| 4 | 4 | Intent, then the products wipe guard (fix 2) | One private intent file (who, when, source; refused if any is missing), read by every check that offers "mark intended". Then the products guard (DO-14), with the Aug 18 wrong-org wipe as its failure case | Worker | M + M | Fix 2 | Same place; the intent record blocks 4 skills |
| 5 | 8 | Retire two checks (fix 12) | Order email moves to the config check; app builds leave the scheduled run (the build map stays as a support reference) | Worker | S | Nothing | Up: small, done before typing so no time goes on two checks that leave |
| 5 | 9 | Names and ids (fix 9) | BC-DO-10, DO-11 and folder DO-10 mean three things; rename the questions file named for a person | Worker | S | Nothing | Up, with row 8 |
| 6 | 11 | Each feed's own rhythm (fix 4) | The feed-stopped check knows only daily feeds; read each feed's rhythm from the health record | Worker | M | One read, needs Kylor's yes (F28 customers and warnings) | Up: the health record blocks 2 skills |
| 7 | 3 | Inventory overwrite false alert (fix 6) | Adopt the onboarding agents' two-files test (coverage, alternation rate, volume) and its known-answer cases; drop loads refused outright; NOT CHECKED when the read limit is hit | Worker | M | Two reads, needs Kylor's yes (F15 inventory Aug 5 to Sep 5; one high-volume drift org, last 30 days) | **Down:** one skill; no card leaves without Kylor's read until the alert channel exists |
| 8 | 10 | Vague fact names (fix 15) | Rename the customers check's one-word facts to subject-and-metric names | Worker | S | Nothing | Rides with each check's move onto typed facts |
| 8 | 13 | Fixed server limits as facts (proposed by the importer-docs worker) | A fact type for constants proved in server code (e.g. the 1,000-error limit), so a note can cite the number instead of saying "more than a thousand" | Orchestrator (`facts.py`) | S | Fix 1 merged | Rides with row 10 |
| 9 | 7 | Pictures (fix 8) | Add the doubled-extension kind; drop the unused `image_exists` column | Worker | S | Nothing | Down: one skill, small |

## Waiting on Kylor or engineering (tracked, not dropped)

| Fix (audit number) | What | Who | Next step |
|---|---|---|---|
| Alert channel (fix 5) | Which channel client alerts go out on; then a one-page spec. Gates anything client-facing (charter bar 6) | Kylor, then a worker | Decided 2026-11-05: built at the very end, once the agent is hardened and tested; support-only until then |
| Schedule and service identity (fix 3) | Blocks all 10 checks (charter bar 5) | Engineering, through Kylor | Kylor's call when to raise it |
| Skills and memory notes (fix 11) | Conflicts 11 to 24: ten in the `ecat-*` skills, two in memory notes, one more in a template | Orchestrator drafts each edit for Kylor's yes (skills are his); the orchestrator corrects the memory notes after re-checking the code | After fix 1, so the reference it cites is already corrected |

## Done

| Fix | Merge commit | Date |
|---|---|---|
| The audit itself (charter, grading, mechanical commits) | `e712d49` | 2026-11-04 |
| Importer docs (fix 10): reference and support notes corrected to server code | `2f79aa4` | 2026-11-04 |
| Every load accounted for (fix 1, row 2): RV1 v0.2 on typed facts, one line per load in the support note (A2's fatal tier read from the same line), reader skips counted apart, items per load not warning lines, recurring vs new; MS-S1a, S1c, S1f, S1g back to gate (baseline 22 soft misses, was 26). An early merge of the pre-review head (`6986b36`) is superseded by `f870048` | `f870048` | 2026-11-05 |
