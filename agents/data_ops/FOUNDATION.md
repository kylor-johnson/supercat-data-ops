# Foundation: where this agent sits in SuperCat's strategy and agent factory, and what it shares with Felix

Kylor, 2026-11-03: Felix is "way way way ahead"; build this agent on the same foundation, as far as it makes sense,
"before we get too far down the line and it's hard to unwind." This page says what that foundation is, how far this
agent is on it, and where it diverges. It points to sources and does not copy them. Read it with `CONTEXT.md`.

Read 2026-11-03 from agent-factory `origin/main` `cb28c93b`. Re-check these files each session (`git fetch`, then
`git log` on the paths) and note any change in the handoff:
- `standards/agent_factory_constitution.md`
- `standards/adr/005-*`, `standards/adr/006-runtime-harness.md`
- `standards/topologies/`, `standards/skill-standard/`
- `agents/sales_assistant/{OVERVIEW,HARNESS,ARCHITECTURE}.md`, `skills/README.md`, `plan/FOUNDATION_AND_BETA.md`
- `context/platform_transformation_ref/`

## 1. Strategy of record: where this agent belongs

**Source:** `context/platform_transformation_ref/SuperCat_Platform_Transformation_Commercialization_Blueprint_v2_4.md`
(dated 2026-10-29; "wins on direction"). It supersedes the April strategy thesis on direction; the thesis stays
background.

- Three experiences on one platform: **Sales** (Felix, Dec 1), **Operations** (Wave 2, Q1 2027), **Buyers** (Wave 3).
- **This agent is Operations intelligence.** Wave 2's starting jobs are "catalog operations; customer and pricing data;
  **import and ERP integrity**; exception management". "Data-health monitoring" is named as a promising direction,
  "not committed releases".
- **What the blueprint asks for first, before committing Operations:** "Admin jobs, data and order failures,
  willingness to pay, product readiness." So in Wave 2 terms this agent's job now is to **produce that evidence**:
  real failures, at named accounts, with counts, and cards admins act on.
- **External posture:** "SuperCat for Operations: next", season level only: "no feature list, standalone page, agent
  name or promised date". **"Data Health Monitor" is an internal name.** No client card, page or message may name the
  agent or promise Operations features.
- Consequential actions use "deterministic validation, human approval and permission boundaries". That matches our
  read-only phase and the parked fix loop.

## 2. The agent factory constitution: what every agent inherits

**Source:** `standards/agent_factory_constitution.md` ("do not re-open the decided debates").

| Dimension | The rule | This agent | State |
|---|---|---|---|
| Layer | L0 substrate, L1 context, L2 standards, L3 agent, L4 outputs. "If a second agent would reuse it, it belongs in L0–L2" | All of it is L3 today (`agents/data_ops/`). Candidates for L2 if a second agent reuses them: NOT CHECKED with N of M, the banned-claims list, card3 | Aligned; L2 promotion later |
| Lane | Internal-Ops, Customer-Product or Shared, with an inbound firewall (the operator test) and an outbound one (no cross-tenant or internal data in customer output) | Both lanes: support notes and fleet reads are Internal-Ops; client cards are Customer-Product. Firewall: the support note never reaches the card; banned claims; audience field | Aligned in practice; **not declared** in the factory's tag format |
| Topology | Pick one of four committed templates and inherit its harness bundle: scheduled report, operator skill, outbound automation, tenant conversation. No fifth without a template first | **None picked.** Closest: **scheduled synthesis report** (the CEO System's: Windmill schedule, freshness gate, content-floor and placeholder sensors). A deterministic monitor that alerts per org fits none exactly | **Open decision** (below) |
| One system, one job | GitHub is truth; Windmill schedules; Langfuse traces AI steps; secrets never in GitHub | GitHub ✓; schedule none yet (by hand); no AI steps to trace; no secrets | Aligned for now |
| Ship rule | Nothing ships without a trip-family fixture on a golden set the factory runner executes | Every check has trips; the golden set runs on the factory runner | Aligned |

## 3. The runtime harness (ADR 006) and Felix's parts

**Sources:** `standards/adr/006-runtime-harness.md`; the Felix execution guide v14 (2026-11-02, link in
`CONTEXT.md`). This agent's mapping already exists: `plan/FELIX_PARTS_MAP.md` (Take/Skip, Kylor 2026-10-30) and
`plan/PARTS_AND_HOMES.md` (where each part lives). Status, and what changed since those were written:

| Felix principle (guide v14) | This agent | Gap |
|---|---|---|
| **Code holds authority**: code decides scope, facts and allowed actions; the model only chooses among options code supplies | No model: rules decide, templates fill named facts | None |
| **Typed claims**: each fact carries subject, metric, scope, period and source; a checker rejects mismatches | Named facts (`{cust.total}`) filled by code; banned-claims guard; "What we checked: N of M" | Facts don't carry scope, period and source as typed fields. Add them to run records when the trace contract is adopted |
| **One live fact path**: Rails `Sales::*` services, "never a second fact compiler" | Facts come from our Python over raw SQL (`LIVE_SQL` in each rule) | **The biggest unwind risk.** Our SQL is the prototype and the specification. In production the facts should come from Rails typed reads (an Operations service), and the rules should consume them. Don't let the Python SQL become a production fact path |
| **Typed, scoped reads; scope enforced server-side** | One org per read by habit and by query; MCP is read-only | Org scope isn't enforced in code; needs a service identity and typed reads (engineering, later) |
| **Trace contract**: release id, versions, claim pass/fail per answer | `run_record()`: release id, rule and template versions, N of M, banned hits, audience | Field names not aligned to the factory's trace contract. Align when C1 is built |
| **One runner, shared frozen fixtures** | Factory runner; frozen fixtures from real reads | Aligned |
| **Skills: one per job, a release contract, five repeats** | Per check: a contract plus templates (no model text); repeats aren't needed (deterministic) | The behavior contract is our "skill". Any future model text (Operations intelligence) follows `standards/skill-standard/` |
| **Seams**: "order integrity and exceptions belong to other agents or services, reached through typed tools" | That's this agent's territory; Felix would consume it | A future typed tool for Felix ("did this account's orders land?") is a seam to design, not now |
| **Notes are data, not instructions** | Ticket text and CEO pages are read as data | Aligned |

**Not taken from Felix** (Kylor, 2026-10-30): the model loop, Langfuse prompt serving, skill text and selling craft,
Felix's milestones, scorecard and model choice.

## 4. Felix right now, and what that means for asks to engineering

- **Felix's status** (guide v14, Nov 2): Stage 0, nothing proven with reps, no launch check passed, tracing wired in
  staging, evaluators not built.
- **Freeze dates** (L10 notes, Nov 2): platform soft freeze Fri Nov 6; Felix hard freeze and platform hard close Fri
  Nov 13. Guide v14 says feature cutoff Fri Nov 20; the two sources disagree, so check before relying on either.
  Public opt-in opens Dec 1.
- Brent is the critical path for Felix (the guide flags it as a risk).

**So:** until Dec 1, an ask to Brent or engineering from this agent (scheduled ERP diagnostics, a NetSuite
verification owner, typed reads, a service identity) goes through Kylor and should be clearly non-blocking for Felix.
Our work stays read-only and self-contained.

## 5. Unwind risks, ranked, and what keeps each one cheap

| Risk | Why it's hard to unwind later | What we do now |
|---|---|---|
| Python SQL becomes the production fact path | Felix's rule is one fact path in Rails; two fact paths drift | Keep `LIVE_SQL` as specification. Every check states its read so an engineer can port it to a Rails typed read |
| No topology chosen | Scheduling, sensors and alerting get invented ad hoc | Decide before the alert channel spec (POV item 3) |
| Repo outside the factory (`supercat-data-ops`) | Paths, runner and release record diverge | `PORTING.md` keeps it one folder; same runner; port when Kylor says |
| Run records vs the trace contract | Two observability shapes | Align field names when C1 is built; until then keep the record per run |
| Naming the agent externally | The blueprint forbids it before Operations is committed | At the next rule change, add the agent name and Operations promises to the client banned-claims list (not there yet). Until then, none of the templates names the agent |

## 6. Decisions

**Decided by Kylor, 2026-11-03:** (1) topology: **scheduled synthesis report**, internal lane first; (2) this agent
**stays in Kylor's personal repo (`kylor-johnson/supercat-data-ops`) until at least after Dec 1**. It has a long way
to go before it moves to the company repo. Don't port it or open PRs to agent-factory. The rest of this section
keeps the original recommendations for the record.

### As proposed

1. **Topology:** adopt "scheduled synthesis report" (closest; its sensors fit) or write a new monitor template first
   (the constitution requires the template before the row). **Recommendation: scheduled synthesis report for the
   internal lane now.** Revisit when the client alert channel is built.
2. **When to port into agent-factory** (`agents/data_ops/`). Recommendation: after Dec 1, when Felix's freeze is
   over.
3. **The production fact path:** Rails typed reads for Operations (engineering, after Dec 1). Recommendation: ask once
   the per-integration health record shows which reads matter.
