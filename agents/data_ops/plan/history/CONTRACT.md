> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: it set the lane as the client alert page and daily email. Replaced by `CHARTER.md` (its Never list) and `rules/banned_claims.json`. Rules it holds that the charter lacks are listed for Kylor at the re-grounding stop; none was carried over without his yes.**

# Data Ops Agent product contract

**Status:** L0 Foundation (brief §4d). Nothing is built. No customer has seen an
alert. Authority: [`OVERVIEW.md`](OVERVIEW.md) for identity and the lock; this
file for lane, never-emit, decline, honest-empty and human steps.

**Sources.** Felix paths are under `agent-factory/agents/sales_assistant/` at
`762c84c` unless stated. "Brief" is
https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR, cited by section and row
because a Claude Doc has no line numbers. Rails paths are `supercat_server` at
`69181e6`.

**Structure.** This file follows Felix's `CONTRACT.md` section order. It adds
one section Felix does not have: lane and instance. Felix's contract has no
`lane`, `operator` or `whose_instance` lines at `762c84c`, although brief §4f
says it does. See open question Q1.

## Lane and instance

```yaml
lane: customer_product
lane_also_declared: internal_ops   # the onboarding harness only
operator: the customer's catalog or ops admin
whose_instance: the customer's
```

- Two lanes with a firewall: brief §4c; `context/09_agent_factory.md:103-108`.
- Field names `lane`, `operator`, `whose_instance`:
  `agents/market_field_kit/HOSTED_EXECUTION_PLAN.md:246`.
- `operator` must be a non-SuperCat persona, and `whose_instance` must be the
  customer's own instance: `agents/ceo_system/prompts/agent_research.md:162-166`.
- **customer_product** is the alert page and daily email, run on Rails, operated
  by the customer's admin (brief §4c, Commercial column).
- **internal_ops** is the ingestion harness, config check and Data Assessment
  instrument, run on a laptop and later internal Windmill schedules, operated by
  Kylor and SuperCat staff (brief §4c, Internal column). From L1 it also runs A2
  and RV1 (and DO-13 once built) on every onboarding build, so staff see a failed
  or partial landing before go-live (drift review edit 3, Kylor's call 2026-10-27). HelpScout drafting and
  meeting prep sit in that column too, but are no-gos as jobs of this agent
  (brief §4a, No-gos). See Q2.
- Shared by both lanes: the contract and lock, the golden-set runner and cases,
  the rule definitions, traces and the release record (brief §4c, "Built once
  and shared").
- Internal work earns its place by feeding that shared harness. It is never
  sold as the product (brief §4c, last line).
- Outbound firewall: internal-only data and cross-tenant data never reach a
  customer output (`context/09_agent_factory.md:108`).

## Point of view

The agent tells one admin whether data they sent landed. It names the fact and
the count. It does not say why. "3 orders submitted since Monday have not
reached your ERP." It never says why (brief §4b, alert 1).

It is not a bug tracker, a feature backlog or a Jira triage tool (brief §4a,
Scope boundary). It writes nothing until the person whose data it is approves a specific
proposed fix; then it acts through an existing server action and verifies
(`plan/history/SPEC_A1_RESEND.md`). It never resends, voids or imports on its own.

## Recipient and trust boundary

- Primary user: the customer's catalog or ops admin, on their own instance, in
  the Admin Console (brief §4a, Recipient).
- The buyer is the manufacturer's operations, catalog or systems lead (brief §4a,
  Buyer).
- Each result carries a note for SuperCat support (card v2, 2026-11-03: the class, the trail, the ticket, what was
  not checked). It is never part of the admin's card; the golden set fails a card that contains it.
- Internal users may inspect rules, fixtures and traces. Admins do not receive
  them. Pattern copied from `CONTRACT.md:17`.
- A fixture run is never a customer alert and must say so. Adapted from
  `CONTRACT.md:18` ("A simulation is never a customer communication").
- A platform-wide failure is an internal alert, never a customer alert (brief
  §4a, Scope boundary).

## Atomic elements / first grammar

The three first alerts. This is the minimum, not a closed list. Later layers
(Profile, Gate, Map, Accept) belong to the same agent (brief §4a, Two
objectives). Pattern copied from `CONTRACT.md:22`.

| Alert | Minimum useful answer |
|---|---|
| A1 · Push failed once, not resent | How many orders, since when, have not reached the ERP, with "evaluated N of M". No cause. Rule: brief §4b, alert 1. |
| A2 · Rejected file, no recovery | Which file type was rejected whole, when, and that no clean file of that type followed in 24 hours, with "evaluated N of M". Rule: brief §4b, alert 2. |
| A3 · Order email with no recipient | Order email is on and nobody receives it, with "evaluated N of M". Rule: brief §4b, alert 3; `app/models/order_builder.rb:38`, `:186-191`. |

## Truth and safety invariants

1. **Evaluated N of M.** (Amended 2026-11-03: an admin card states it on its "What we checked: N of M"
   line; older sentences say "evaluated N of M".) Every alert states how many rows it checked out of how
   many were in scope (brief §4b, first line; brief §4i, "the 'evaluated N of M'
   law"). This is one of four primitives Felix does not have (brief §4i).
2. **NOT CHECKED, never pass.** A check that did not run says NOT CHECKED. It
   never says pass, and never says fail (brief §4b, first line; brief §4a, Never
   emit, "a pass from a check that did not run"; brief §4g).
3. **Fact, not cause.** An alert names what the data shows. It never states a
   cause the data does not show (brief §4a, Never emit; brief §4b, alert 1).
4. **Org binding.** A file or order is bound to one org before anything is said
   about it (brief §4f, Adapt, from `ACCOUNT_OWNERSHIP.md`). Adapted from Felix's
   ownership gate (`CONTRACT.md:36`).
5. **Provenance.** Every alert fact traces to a row and a window (brief §6,
   launch check D1). Adapted from `CONTRACT.md:35`.
6. **Read-only.** No write path, proven by the database role (brief §6, launch
   check D3; brief §4b, "All read-only on existing columns").
7. **Never fabricate.** Unknown push state, import state or configuration is
   never filled in. Adapted from `CONTRACT.md:39`.
8. **Honest empty.** An empty result keeps the unavailable claim visible.
   Adapted from `CONTRACT.md:40`. Felix's second half, "supply the best safe next
   action", is not adopted here. See Q3.
9. **One run per org and window.** A scheduled job never runs twice on one org
   and window (brief §4i, "a job lock"). Felix does not have this.
10. **Declared intent.** The admin's stated configuration outranks fleet habit,
    kept per org and durable (brief §4i). Felix does not have this.

## Never emit to the admin

From brief §4a, Never emit:

- SuperCat staff names.
- Other tenants.
- Rule or query ids.
- A pass from a check that did not run.
- A cause the data does not show.

Also never emitted, from the outbound firewall
(`context/09_agent_factory.md:108`): internal-only data, internal financials
and cross-tenant data. The brief keeps the never-say list as data (brief §4f,
Adapt). Its file location is open (Q4).

## Decline

From brief §4a, Decline. When any of these holds, the agent says what was not
checked and stops:

| Condition | What the admin sees |
|---|---|
| Live state not queried | NOT CHECKED for every alert that needed it. |
| Zero denominator | NOT CHECKED, "evaluated 0 of 0". No pass. |
| Push not configured | A1 is NOT CHECKED for this org. |
| Two competing feeds, neither declared | The affected alert is NOT CHECKED until the admin declares one (invariant 10). |

The exact wording of each line is open (Q5).

## Honest empty, slot by slot

What the agent does when a slot of the lock is empty or unmet. Where the brief
or Felix gives no rule, the line is an open question.

| Slot | When empty or unmet | Source |
|---|---|---|
| Buyer | No buyer, no instance. The agent does not run for that org. | Open: Q6 (whether it runs on orgs that have not bought it). |
| Recipient | No admin on the instance to receive it. | Open: Q7 (what happens to the page and email when no admin is named). |
| Moment | The job did not run in the window. The next report says NOT CHECKED for that window. It never carries forward a past pass. | Invariant 2; brief §4i, job lock. |
| Input authority | Live state not queried. NOT CHECKED and stop. | Brief §4a, Decline. |
| Never emit | If a sentence cannot be said without a never-emit item, the agent says the fact without it, or says nothing. | Brief §4a, Never emit. How a blocked sentence is reported internally: Q8. |
| Decline | Says what was not checked and stops. | Brief §4a, Decline. |
| Surface | No alerts found: "evaluated N of M, none found", only when the check ran. If the daily email cannot send, the page still shows the result. | First half: invariants 1-2. Second half: open, Q9. |
| No-gos | Never relaxed when empty. An empty or missing alert never triggers a write; every write needs the data owner's approval of a named proposal. | OVERVIEW No-gos. |

## HITL budget

If a step has no retirement condition, it is false HITL
(`standards/market_facing_agents.md:422`; copied from `CONTRACT.md:51`).
Legitimate and false HITL are defined at
`standards/market_facing_agents.md:67-77`. A human step with no retirement
condition is cut (brief §6, L0 contract row).

Owners are not facts. Where a step names a role, the person is open.

```yaml
hitl:
  - step: human runs the job and records the result during L0 and L1
    who: Kylor (brief §6, "Agent runs; Kylor records")
    purpose: produce fixture and trace evidence before any hosted job exists
    retirement: >-
      a scheduled read-only Rails job runs the three alerts
      (brief §6, L2 Rails spec row; brief §4d, L2)
    never: relaying an alert to a customer by hand; resending, voiding or
      importing without the data owner's approval (OVERVIEW No-gos)

  - step: human labels each scar pair Y or N and names the ticket behind it
    who: Kylor (brief §6, "Kylor writes three fields per case")
    purpose: give each rule a failure case and a counterexample
    retirement: >-
      the case is in the golden set and the factory runner reproduces the
      label on frozen fixtures (brief §4d, L0 exit;
      standards/market_facing_agents.md:462)
    never: typing a live case by hand (standards/market_facing_agents.md:457)

  - step: human writes the meaning line of each detection rule
    who: Kylor writes; each rule is read against the server code and Postgres
      first, and the Rails owner is asked only what those cannot answer
      (brief §6, L1 rules row)
    purpose: the rule's denominator is the honesty (brief §6, L1 note)
    retirement: open, Q10
    never: a rule that reads a column the importer does not maintain; that
      rule is NOT CHECKED until it does (brief §6, L1 rules row)

  - step: review of alert wording before the first partner admin sees it
    who: Kylor reviews wording; the Rails page needs deploy access
      (an access item; brief §6, L1 Rails spec row)
    purpose: catch a never-emit item or a stated cause before a customer does
    retirement: >-
      L2 exit is met: one partner admin got a true alert on their own org,
      at most 1 false alert in 14 days, every alert traced (brief §4d, L2).
      Adapted from Felix's send-time glance (CONTRACT.md:61-64) and
      standards/market_facing_agents.md:428
    never: editing an alert after the job produced it

  - step: human turns a false alert into a new case
    who: open (Q11)
    purpose: the quality loop runs and a false alert becomes a new case
      (brief §6, launch check D6)
    retirement: open, Q11. Candidate from the standard: the admin's own
      confirm/correct in the product records it, which is product UX, not an
      operator (standards/market_facing_agents.md:72-73)
    never: fixing the data for the customer

  - step: admin declares which of two competing feeds is the source
    who: the customer's admin
    purpose: decline condition 4 cannot be resolved without the admin's word
      (brief §4a, Decline; brief §4i, declared intent)
    retirement: >-
      retain; recipient authority is the product requirement
      (standards/market_facing_agents.md:430-434)
    never: guessing the feed from fleet habit (brief §4i)

  - step: the person whose data it is approves each proposed fix
    who: the customer's admin; Kylor stands in until the Admin page exists
    purpose: the agent proposes, the data owner decides, then it acts and
      verifies (`plan/history/SPEC_A1_RESEND.md`)
    retirement: retain; recipient authority is the product requirement
      (standards/market_facing_agents.md:430-434)
    never: acting on a proposal that was not approved, or approving for a
      customer who did not see it

  - step: SuperCat staff handle a platform-wide failure
    who: open (Q13)
    purpose: a platform-wide failure is an internal alert, never a customer
      alert (brief §4a, Scope boundary)
    retirement: none (incident path, Authorize pack item 7,
      standards/market_facing_agents.md:407)
```

**Not a human step of this agent.** SuperCat staff patching a customer's data
by hand. The customer's admin approving a proposed fix is the product's approve
button, listed above. Copied in spirit from the
GTM line at `CONTRACT.md:70`: staff work must not become the pipeline.

## Lifecycle exit criteria

From brief §4d. Layers, not Felix's rungs.

### L0 Foundation → L1 Rules and traces

- The cases run through the factory's runner on frozen fixtures and the honest
  result is recorded. The baseline is a number. The update for the exec team is
  written (brief §4d, L0 exit).

### L1 → L2 Hosted page

- Every detectable case alerts and every counterexample stays silent on
  fixtures. One run is traced end to end. The two credential-blocked ingestion
  clients move from exit 10 to 0 or 7 (brief §4d, L1 exit).
- Entry to L2 needs a Rails spec and a design partner chosen on data (brief
  §4d, L2 entry). Access items: a read-only database credential and a deploy
  path. Open fact: where the job is hosted (brief §8, D10).

### L2 → L3 Authorize

- One partner admin gets a true alert on their own org. At most 1 false alert
  in 14 days. Every alert traced. The partner says in their words it saved a
  check (brief §4d, L2 exit).
- Launch checks D1 to D7; D1 to D4 and D6 cannot be waived (brief §6, launch
  checks). The eight-item Authorize pack is required before anyone writes "in
  production" (`standards/market_facing_agents.md:398-408`).

## Open questions

- **Q1.** Felix's `CONTRACT.md` at `762c84c` has no `lane`, `operator` or
  `whose_instance` field. Brief §4f says it does. Should Felix's contract gain
  them, or should this contract cite the MFK harness declaration
  (`agents/market_field_kit/HOSTED_EXECUTION_PLAN.md:246`) as the template?
- **Q2.** Brief §4c lists HelpScout drafting and meeting prep under this agent's
  internal lane. Brief §4a lists them as no-gos. Are they in internal_ops for
  this agent, or out entirely?
- **Q3.** Felix's honest empty also supplies "the best safe next action"
  (`CONTRACT.md:40`). The brief says the alert never says why (§4b). Is a next
  action allowed, such as "check your ERP connection", or does it read as a
  cause?
- **Q4.** Where does the never-say list live as data? Brief §4f says "kept as
  data" but names no file.
- **Q5.** Exact admin-facing wording for each decline line.
- **Q6.** Does the agent run on an org that has not bought the alerts (T2 or T3
  open, brief §8, D3)?
- **Q7.** If no admin is named to receive the page or email, what happens?
- **Q8.** When a sentence is blocked by never-emit, where is that recorded
  internally, and who sees it?
- **Q9.** If the daily email fails to send, is that recorded, and does the
  next email say so?
- **Q10.** When does the human meaning-line step retire? No source gives a
  condition. If none is found, brief §6 says cut it.
- **Q11.** Who turns a false alert into a case, and when does that step retire?
- **Q12.** Retired. There is no sign-off gate. First customer exposure is a
  design partner who agrees to see alerts.
- **Q13.** Who at SuperCat receives the internal platform-wide alert?
- **Q14.** Does a model write any alert text, or are all sentences fixed
  templates? Felix splits determinism from model language
  (`OVERVIEW.md:54-56`). The brief gives fixed sentences only (§4b).
- **Q15.** Where does the scheduled job run, and with what credential? Access
  items: a read-only database credential and a deploy path. Brief §8, D10.
  Felix's M0 record gives the acting CTO Felix's technical path
  (`plan/M0_DECISION_SESSION_DRAFT.md:17-18`); nothing there covers this agent.
- **Q16.** Should alert A3 cover web orders through the mobile site flag as
  well as the device setting? Brief §8, D13.
- **Q17.** Is 24 hours right for A1 and A2? Brief §8, D7.
