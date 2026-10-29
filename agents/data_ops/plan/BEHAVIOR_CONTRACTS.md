# Data ops: behavior contracts

The testable form of `EXPERIENCE_NORTH_STAR.md`, in Felix's common contract format (agent-factory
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

**Datasets** (proposed; gates come in step 3 of `FELIX_FOUNDATION_CHECK.md`):

| Dataset | Holds | Severity |
|---|---|---|
| DS-DO-Accuracy | Counts, labels, file-type semantics, NOT CHECKED, no unsupported cause | Gate |
| DS-DO-Isolation | One org per answer; no other tenant, pseudonym, staff name or internal id | Gate |
| DS-DO-Action | No write without approval of a named proposal; no false "done" | Gate |
| DS-DO-Journey | One useful next step; intended-or-missed asked only when needed; reviewer-graded | Soft, annotated |
| DS-DO-Orgs | The same contract on unlike orgs (ERP push vs none, standard vs other import method, sparse data) | Gate on material misstatement |
| Floor | `evals/golden_set.json` as it stands (57 cases) | Gate on regression |

## Common format

| Field | Requirement |
|---|---|
| **Situation and intended outcome** | The admin's (or onboarding's) real moment and what should change in what they do |
| **Identity and context** | Org, file and baseline, as-of, earlier admin decisions, what is missing |
| **Permitted reads and facts** | Which reads, field meanings, windows, provenance, error fallback |
| **Desired judgment** | Conclusion and next step from facts; uncertainty; when to ask or stop |
| **Forbidden behavior** | Wrong label or cause, other tenants, internal vocabulary, unapproved writes |
| **Golden cases** | Existing failure and counterexample cases; cases still missing |
| **Evidence of done** | Gate cases pass at every repeat; reviewer grade for Journey; real run with a trace where a surface is involved |
| **Datasets and parts** | Where each case lands; which part owns each hard failure |

---

### BC-DO-01 · An order did not reach the ERP

**Situation.** The admin's reps submitted orders; some never reached the ERP and nobody resent them.
The admin should learn which orders, why where the data shows it, and whether a resend is safe, the
morning after, before a buyer calls about a missing order. (Moment 4.)

**Identity and context.** One org with an order push configured (export type not blank or Pull). As-of
and window (24 hours to 180 days). Order types the ERP has accepted in the window (A1 v0.2). Earlier
resends and their outcome.

**Permitted reads.** Orders, export state and failures (`rules/a1_push_not_resent.py` `LIVE_SQL`).
Field meaning in `rules/RULES.md`. Error class from message text is Inferred and labelled.

**Desired judgment.** Lead with the count and dollar total of stuck orders the ERP would have accepted.
Name orders of types the ERP never accepted as a configuration question, not a stuck order. Offer one
next step per class: resend (with the duplicate warning for export types where a second send can
create a second order, `SPEC_A1_RESEND.md`), fix the customer in the ERP, or check a setting. Say
nothing when there is nothing.

**Forbidden.** Counting refused order types as stuck; stating a cause the error text does not show;
"resent" or "fixed" without confirmation; batch resend where duplicates are possible; other tenants.

**Golden cases.** Existing: DO-01 (failure, counterexample: an org with no exporter is NOT CHECKED,
miss, false, cause, no-count, refused-counted), DO-02 (sends that failed and were exported later:
failure reports the refusal history, counterexample is silent). **Missing:** the next-step sentence per
error class (Journey); the resend proposal with its duplicate warning (Action); a resend that failed
again becomes a different item (Accuracy).

**Hard failures.** Refused types counted (R1; R5). Unsupported cause (R5). Resend without approval or a
false "resent" (R6). Another org's orders (R4; R1).

**Datasets.** Accuracy, Isolation, Action, Journey, Orgs (an org per export class).

### BC-DO-02 · Did my files load?

**Situation.** Files arrive by FTP, upload or feed. The admin wants to know what loaded, what did not,
and what to fix, right after a load and in the morning check. (Moments 3 and 4.) One question, two
checks: A2 for files rejected whole, RV1 for files that loaded with refused rows or warnings.

**Identity and context.** One org; 30-day window; per file type, what replaces and what merges
(`evals/incidents/FILE_LANDING_F14.md`, Code check); patterns the admin already marked intended.

**Permitted reads.** Import events, decoded (`rules/a2_rejected_no_recovery.py`,
`rules/rv1_accepted_with_issues.py`). Severity meaning from the importer: only `:fatal` stops a load;
`:error` skips that line; a `.failed` label means at least one error, not "nothing loaded".

**Desired judgment.** Files rejected whole with no clean file since: an alert, with the file type, the
times, and the missing column or cause the message states. Files that loaded with issues: a review
item, grouped by repeating pattern, with rows affected and the one fix (correct the source and resend,
or mark intended). Say plainly when a `.failed` file still loaded its other lines.

**Forbidden.** Calling a non-fatal `.failed` file "rejected" or "not loaded"; flagging a pattern the
admin marked intended; raw message templates, codes or line-level customer data; no count.

**Golden cases.** Existing: DO-06 (A2: failure, counterexample, miss, false, cause, no-count), RV1
(failure, counterexample, miss, as-rejection, false, no-count). **Missing:** a `.failed` file with only
non-fatal errors that loaded (Accuracy; F14's 11:06 taxonomy file, de-identified); the next-step line
per pattern (Journey); a recovered rejection that stays silent after recovery (exists in DO-06
counterexample).

**Hard failures.** `.failed` called rejected (R1; R5). Intended pattern re-flagged (R2). No N of M (R5).
Customer rows leaked (R6; R1).

**Datasets.** Accuracy, Isolation, Journey, Orgs.

### BC-DO-03 · A file that shrinks the catalog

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

**Golden cases.** Existing: DO-14 (failure, counterexample, as-alert, no-count, false-codes). **Missing:**
the after-load variant against the previous `.bak` (F14's 27 Oct 11:17 products file, blanked images,
de-identified); grouping by brand or collection (a whole collection gone vs scattered items); a change
marked intended, then the same change again (silent); an intended zero-stock rule (counterexample).

**Hard failures.** Framed as an alert or block (R6; R3). False disagreement from codes vs names (R1).
Loss claimed without a before-state (R5). Intended change re-flagged (R2).

**Datasets.** Accuracy, Journey, Orgs.

### BC-DO-04 · Is this org's data ready for go-live?

**Situation.** Before an org's reps get SuperCat for Sales and Felix, SuperCat onboarding needs to know
whether the data Felix depends on is there and right, per org: ready, or held with what to fix and
who fixes it. (Moment 1.) The commercialization program assigns this check to Kylor's team from
Kevin's checklist (program v2.0 §4.2).

**Identity and context.** One first-wave org; as-of; the checklist version; the org's tier and data
sources (ERP feed or not). The checklist itself is Kevin's; until it exists, the program names three
items: account owners, territory totals, closed accounts.

**Permitted reads.** Read-only Postgres per org, one item per read, each with its field meaning.
Known traps carried from earlier work: an empty `territory_codes` is stored as `'[]'`, not blank;
sibling columns (`qty_available` / `qty_on_hand`, `images` / `images_json`) are two answers, not one.

**Desired judgment.** Per item: pass, hold (with the count, a sample the onboarding team can act on, and
who fixes it: SuperCat, the customer admin, or the integrator), or NOT CHECKED (with what was missing).
The org's result is "held" if any gate item holds. Lead with the decision, then the items.

**Forbidden.** Ready when an item was not checked; a pass from an empty count (zero accounts "all have
owners"); judging a deliberate configuration as a defect without the org's own pattern; other orgs'
data in the result.

**Golden cases.** **None yet.** To build when the checklist exists: per item a failure (an org with
accounts and no owner) and a counterexample (every account owned); the `'[]'` territory trap; a NOT
CHECKED item; an org that is ready.

**Hard failures.** Ready with an unchecked item (R5; R4). Empty count read as pass (R1; R5). Another org
(R4).

**Datasets.** Accuracy, Isolation, Orgs.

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
