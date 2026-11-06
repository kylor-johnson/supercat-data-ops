<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-01 · An order did not reach the ERP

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
create a second order, `plan/history/SPEC_A1_RESEND.md`), fix the customer in the ERP, or check a setting. Say
nothing when there is nothing.

**Forbidden.** Counting refused order types as stuck; stating a cause the error text does not show;
"resent" or "fixed" without confirmation; batch resend where duplicates are possible; other tenants.

**Golden cases.** Existing: DO-01 (failure, counterexample: an org with no exporter is NOT CHECKED,
miss, false, cause, no-count, refused-counted), DO-02 (sends that failed and were exported later:
failure reports the refusal history, counterexample is silent). Class L4 (orders stored but held back from the
ERP, rule OT1-L4, golden set v0.11): `BC-DO-01-L4` failure (F37), counterexample (F31), earlier-copy (F34),
no-push (F26, NOT CHECKED); trips miss, cause, no-count, resend-advice, false. **Missing:** the next-step sentence per
error class (Journey); the resend proposal with its duplicate warning (Action); a resend that failed
again becomes a different item (Accuracy).

**Hard failures.** Refused types counted (R1; R5). Unsupported cause (R5). Resend without approval or a
false "resent" (R6). Another org's orders (R4; R1).

**Datasets.** Accuracy, Isolation, Action, Journey, Orgs (an org per export class).
