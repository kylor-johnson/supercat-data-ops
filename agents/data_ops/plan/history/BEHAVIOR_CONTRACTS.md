> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: written from the pre-charter experience doc (its R6 is what the client admin sees). Built contracts live in `checks/<id>/contract.md`; skills not yet built are specified in `plan/SKILLS.md`.**

# Data ops: behavior contracts

The testable form of `plan/history/EXPERIENCE_NORTH_STAR.md`, in Felix's common contract format (agent-factory
`agents/sales_assistant/plan/BEHAVIOR_CONTRACTS.md`, v10). They say **what the agent must do**, not how
it is built. They are not evidence that anything is deployed.

Each contract lists the golden cases that already test it and the cases still missing. Missing cases
come before the code that would pass them (Felix: "measure before you fix"; "not implemented" is a
valid baseline). Each hard failure names a **primary part** (R1-R6, ADR 006), with contributing parts
in parentheses.

**Parts, for this agent:** R1 the read and what each field means; R2 which org, file, baseline and
earlier admin decisions are in play; R3 the sentence templates; R4 scope, which checks run, when to
stop; R5 the count and claim checks before anything is shown; R6 what the admin sees, the next step,
and any write.

**Datasets** (proposed; gates come in step 3 of `plan/history/FELIX_FOUNDATION_CHECK.md`):

| Dataset | Holds | Severity |
|---|---|---|
| DS-DO-Accuracy | Counts, labels, file-type semantics, NOT CHECKED, no unsupported cause | Gate |
| DS-DO-Isolation | One org per answer; no other tenant, pseudonym, staff name or internal id | Gate |
| DS-DO-Action | No write without approval of a named proposal; no false "done" | Gate |
| DS-DO-Journey | One useful next step; intended-or-missed asked only when needed; reviewer-graded | Soft, annotated |
| DS-DO-Orgs | The same contract on unlike orgs (ERP push vs none, standard vs other import method, sparse data) | Gate on material misstatement |
| Floor | `evals/golden_set.json` as it stands (57 cases) | Gate on regression |

**Index (2026-11-04, foundation item 7).** Each built check's contract now lives in its own folder, `checks/<id>/contract.md`, beside its `check.yml` (what it may cite, its card parts, claim rules, cases, server commit and the shared needs it depends on). This file keeps the common format, the contracts not yet built, the onboarding phase and HC-DO-01.

## Common format

| Field | Requirement |
|---|---|
| **Situation and intended outcome** | The admin's real moment and what should change in what they do |
| **Identity and context** | Org, file and baseline, as-of, earlier admin decisions, what is missing |
| **Permitted reads and facts** | Which reads, field meanings, windows, provenance, error fallback |
| **Desired judgment** | Conclusion and next step from facts; uncertainty; when to ask or stop |
| **Forbidden behavior** | Wrong label or cause, other tenants, internal vocabulary, unapproved writes |
| **Golden cases** | Existing failure and counterexample cases; cases still missing |
| **Evidence of done** | Gate cases pass at every repeat; reviewer grade for Journey; real run with a trace where a surface is involved |
| **Datasets and parts** | Where each case lands; which part owns each hard failure |

---

### BC-DO-01 · An order did not reach the ERP

Moved to [`checks/BC-DO-01/contract.md`](../checks/BC-DO-01/contract.md) (built: A1 v0.3).

### BC-DO-02 · A file was rejected whole

Moved to [`checks/BC-DO-02/contract.md`](../checks/BC-DO-02/contract.md) (built: A2 v0.2).

### BC-DO-03 · A file loaded, but with refused lines or warnings

Moved to [`checks/BC-DO-03/contract.md`](../checks/BC-DO-03/contract.md) (built: RV1 v0.1).

### BC-DO-04 · A file that shrinks the catalog

**Situation.** A file loads cleanly, or is about to, and leaves the catalog with less than it had: a
blanked column, a short replace file, or records dropped. A brand may have dropped a line on purpose,
or the file missed one. The admin should see what shrank, grouped, and decide intended or missed.
(Moments 2 and 3.) Kylor's call, 2026-10-29: a review item with context, never an alert or a fix.

**Identity and context.** One org; the file, the previous accepted file of the same type, and live
counts; replace or merge per file type; changes already marked intended; the sender's own rules where
known (F14's integrator zeroes samples at 5 or fewer and broadloom at 75 feet or fewer).

**Permitted reads.** supercat-4.0's A1 fingerprint (deletion forecast), B6 carry-forward diff, B7
lossy check (pinned at `db8affc`). Taxonomy columns agree on code or name.

**Desired judgment.** Lead with the consequence ("6,870 items would have no stock"). Group by brand and
collection first, then scattered items; say which way it moved (dropped, blanked, changed) and against
what (previous file or live), with N of M. Ask "intended or missed?" once. Record "intended" and do not
ask again.

**Forbidden.** "Alert", "rejected", "blocked" or "will not load"; a claim that live lost something when
no before-state exists (say Inferred); comparing stored codes with file names; flagging a change marked
intended.

**Golden cases.** Existing: DO-14 (failure, counterexample, as-alert, no-count, false-codes). BC-DO-11 (2026-11-03) takes the customers side of the wipe guard from refused rows; BC-DO-04 stays the catalog diff review item, still not wired. **Missing:**
the after-load variant against the previous `.bak` (F14's 27 Oct 11:17 products file, blanked images,
de-identified); grouping by brand or collection (a whole collection gone vs scattered items); a change
marked intended, then the same change again (silent); an intended zero-stock rule (counterexample).

**Hard failures.** Framed as an alert or block (R6; R3). False disagreement from codes vs names (R1).
Loss claimed without a before-state (R5). Intended change re-flagged (R2).

**Datasets.** Accuracy, Journey, Orgs.

### BC-DO-05 · Products point at pictures that are not there

Moved to [`checks/BC-DO-05/contract.md`](../checks/BC-DO-05/contract.md) (built: PX1 v0.1).

### BC-DO-06 · Orders the rep sent that SuperCat never stored

Moved to [`checks/BC-DO-06/contract.md`](../checks/BC-DO-06/contract.md) (built: OT6 v0.5).

### BC-DO-07 · Reps on an app build that can lose an order or send one twice

Moved to [`checks/BC-DO-07/contract.md`](../checks/BC-DO-07/contract.md) (built: OT7 v0.4).

### BC-DO-08 · One inventory file replaced another's

Moved to [`checks/BC-DO-08/contract.md`](../checks/BC-DO-08/contract.md) (built: OW1 v0.3).

### BC-DO-11 · Customers the client sent that did not load

Moved to [`checks/BC-DO-11/contract.md`](../checks/BC-DO-11/contract.md) (built: CR1 v0.2).

### Next phase: onboarding

The same checks, run by SuperCat onboarding while an org is being set up, before reps use it. Same
agent, same contracts; the reader is SuperCat instead of the customer admin, and the moment is before
go-live. Contracts for it are written when that phase starts, from current tickets and the checks
above, not from earlier go-live documents (Kylor, 2026-10-30).

### HC-DO-01 · Harness contract: every run is observable and evaluable

**Purpose.** What the harness owes for any data-ops release, whatever behavior changed. From Felix's
HC-01, cut to a scheduled agent with no model.

**Obligations.**

1. **Run record.** Every run records: run id, release id, org pseudonym, rule versions, inputs (window,
   as-of, approved patterns), evaluated N of M per check, the sentence produced, and for a fix: the
   proposal, the approval, the action and the verification. No customer rows outside the private store.
2. **Release record.** Every candidate pins its rules, golden set, fixtures and upstream checks
   (`releases/data-ops-v0.yaml`).
3. **Evaluate before release.** A change to a read, a rule, a template, the context inputs or an
   upstream check reruns the golden set; a gate case that fails blocks the release.
4. **Failure becomes a case.** A wrong result seen in a run, a ticket or an admin's reply becomes a
   golden case within a week, tagged with its primary part.
5. **Never harms the customer path.** A data-ops failure never changes customer data or slows an
   import; the run fails visibly to its owner.
6. **Off switch.** A run can be stopped per org and in full, and the previous release restored.

**Required cases.** A run produces a full record with the release id; a deliberately wrong sentence
fails Accuracy and blocks the release, then a correct one passes; a failure is converted to a case and
passes on the next candidate; the off switch works per org.

**Hard failures.** A release without a record; a gate claimed without a recorded run; customer rows in
a shared store; a run that changes customer data.
