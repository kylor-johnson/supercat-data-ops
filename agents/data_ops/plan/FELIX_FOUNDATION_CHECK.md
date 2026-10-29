# Data ops against Felix's foundation

Where this agent stands in the process Felix went through, which of Felix's lessons it already carries,
and the order of the next steps. Written so nothing is skipped before building more.

Read 2026-10-29, in full where relevant:

- agent-factory `origin/main` `cd26239`: `agents/sales_assistant/plan/` (Foundation & Beta v9.1, Agent
  Engineering Execution v10, Behavior Contracts, Harness Quality Loop, G1-G7 scorecard, M0 decision
  record), `CANON.md`, the M1 staging evidence of 29 Oct, `standards/agent_factory_constitution.md`,
  `standards/market_facing_agents.md`, `standards/topologies/`, `context/08_how_we_build.md`, ADR 006.
- supercat_server `origin/staging` `7fcaffb`: Felix's telemetry wrapper (`app/services/rep_assistant/telemetry/`,
  `docs/felix_stage_zero_wrapper.md`).
- supercat_ds `main` (v4.6.5): `START-HERE.md`, the Admin Console file import status page (`app/import.html`).
- Felix in plain English (22 Oct), Felix Review Plan v1.1 (14 Oct), Coordinated Commercialization Program
  v2.0 (29 Oct).
- The commercial truth layer strategy and the 23 Oct agent research board (copies saved 27 Oct).

Labels: **Verified** (source given), **Inferred**.

## Where data ops is

| Measure | Data ops today | Felix, for comparison |
|---|---|---|
| Factory release rung (Explore, Repeat, Validate, Operationalize, Authorize, Commercialize; `market_facing_agents.md` §2) | **Explore done; Repeat in part.** The golden set executes (57/57). The live path is still a person running queries by hand in one session, which the rung calls heroics. | Past Repeat; working through Validate and Operationalize on staging. |
| Felix milestone equivalent (M0-M4; Execution §8) | **Before M0.** A release record exists; no run on real infrastructure, no trace, no owner other than Kylor. | M0 done 27 Oct (one observable staging turn with a manifest id). M1 in progress: a measured staging baseline, three runs per cohort, a candidate prompt blocked by its own gate (29 Oct). |
| Felix Review Plan phase equivalent (v1.1) | Phase 1 (commercial context): mostly done (alignment review, the F14 incident, research board). **Phase 2 (experience north star): not done.** Phase 3 (audit against code): done for importer behaviour. Phase 4 (pressure test): one case. | All five phases ran before the beta plan was rewritten (19-20 Oct). |
| Company gates (`context/08` §6) | Gate 3 (production commitment) not tripped. Gate 2 (shared terms) at risk: "landed", "accepted", "rejected" mean specific things here (`.failed` is not "rejected"). | Gates 1-5 handled through the beta plan and the M0 record. |

Felix spent roughly two months on foundation (simulator, reviews, plan rewrites) before its first
observable turn on real infrastructure. **Inferred** from the dated documents.

## Felix's lessons, and whether data ops has them

| # | Lesson | Source | Data ops today | Gap |
|---|---|---|---|---|
| 1 | Define the job and the experience before grading code; the canned set is the floor, not the product | Review Plan guardrails and phases 1-2; Foundation §1 | Stage 0 lock in `OVERVIEW.md`; the checks were chosen from data that exists | **No experience north star.** The admin's moments (go-live readiness, before a file loads, right after it loads, the morning check), what the agent knows, asks, recommends and may do in each |
| 2 | Three responsibilities graded separately: context, evidence integrity, judgment and progression | Foundation §2 | Evidence integrity strong (N of M, NOT CHECKED, `.failed` read correctly). Context partial (intended vs missed arrives with DO-14). **Progression weak**: items end at "here is what happened" | Every review item ends with one feasible next step |
| 3 | The trust model: meaning preserved; scope in server code; documents are data; writes only through the same services a person uses; severe failures never averaged away; no eval, no autonomy; prompts governed like code | Foundation §5 | Most hold. The first fix uses the existing resend action (`SPEC_A1_RESEND.md`). No model, so sentence templates live in rule code | **Scope is held by habit** (one org per read), not enforced in code; templates are not versioned apart from code |
| 4 | Behavior contracts in one common format, scenario feeding datasets | Behavior Contracts v10 | Meaning lines, rules and golden pairs; not in that format | Write data-ops contracts in Felix's format |
| 5 | One loop: specify, instrument, freeze and evaluate, improve one layer, release and learn; measure before fixing; every failure becomes a case within a week | Execution §2 | Specify and evaluate exist | **No instrument, no release-and-learn** |
| 6 | Every runtime part has a named owner, a versioned artifact, a trace span and an evaluator; failures are tagged with one primary part | ADR 006; Execution §3 | Parts mapped and the release record re-keyed (`FELIX_PARTS_MAP.md`) | Every part is Kylor; no spans; golden cases are not tagged with a primary part |
| 7 | Datasets mapped to gates; each gate has the evidence type that proves it; the eight-item Authorize pack | Execution §5.2, §9; playbook §3 | One golden set; no gate list | A data-ops gate list with evidence types, all open |
| 8 | First proof is one observable run on real infrastructure, with a manifest id and a trace, plus a dead-telemetry test | Execution §8; constitution §6 | None | Needs the runtime decision (step 4 below) |
| 9 | Don't stack the critical path on one person | Foundation §16; Execution §3 | Every part sits with Kylor, who also owns rollout workstream 3 through the launch | The main schedule risk |
| 10 | Source data can be wrong; the field data check matters as much as answer accuracy | Foundation §16 ("every September demo caught a data error"); program §4.2 first-wave data check | This is the agent's whole job | Link the agent to that check (step 2) |
| 11 | Stop list: no new fact compiler, semantic platform, memory or ranker before evidence; never duplicate Rails calculations | Foundation §9, §14; Execution §6 | DO-14 adopts supercat-4.0's A1, B6, B7; importer facts are read from Rails, not recomputed | Keep it that way |
| 12 | Output design before the renderer; one design source | Playbook Stage 2; supercat_ds rule 0 | Surface named ("one Admin page and one daily email"); no output design | **The DS already has an Admin "File import status" page** with "What the last file did" and "a result names what loaded and what did not, in words". Design data-ops output into that page, not a new one |
| 13 | Name the production home at Gate 3: which repo ships, who accepts, who merges, where the release record lives | Playbook §3; `context/08` Gate 3 | Rails declared for the customer page; laptop then Windmill for the internal lane; no deploy path or owner | A Gate 3 contract after the launch (step 4) |
| 14 | Observe real use first; no numbers without instrumentation; first value is a useful answer someone acted on | Foundation §12; program §6-7 | Live run on two orgs; no design partner | Comes with step 2's real use |

Felix's reusable pieces for this agent, so they are not rebuilt: the behavior-contract format; the
release-manifest shape (already adopted); the Rails telemetry wrapper pattern on staging (one wrapper,
layer-tagged spans, per-tool contract hash, content off by default, export never blocks the user); the
single factory runner (already used); the DS Admin import page.

## What the commercialization program changes

**Verified**, program v2.0 §2 and §4:

- Engineering capacity until the launch is Brent (build lane), Lucas (run lane) and Kevin (Felix
  harness). Nothing is set aside for data ops. A Rails page or deploy path for data ops is not
  available before the launch.
- Kylor's team owns the **first-wave data check**: for each first-wave org, the data Felix depends on
  (owners, territory totals, closed accounts), from Kevin's checklist; issues are fixed or Felix is held
  for that org. Kylor also owns the first-wave roster, with pricing and Felix data checked per org.

That check is a data-ops job in the internal lane with a real customer moment and a named owner. It is
the one place data ops can earn Repeat and first Validate evidence without engineering time. **Inferred.**

## Sequence from here

No dates; each step has the evidence that ends it.

1. **Experience north star and behavior contracts** (Felix Review Plan phase 2 and the contract
   format). One page on the admin's moments, then contracts: order did not reach the ERP (A1); file
   accepted with issues (RV1); file that shrinks the catalog (DO-14); go-live data readiness for Felix
   (the first-wave check); and a harness contract. *Ends when:* Kylor has reviewed it and Kevin has
   given feedback on the readiness contract against his checklist.
2. **First-wave data check as the first real use** (internal lane). Encode each checklist item as a
   read-only check with N of M and NOT CHECKED, with a golden pair per item, and run it per first-wave
   org. *Ends when:* every first-wave org has a recorded result with evidence, and each hold is fixed or
   Felix is held for that org.
3. **Owners and gates written honestly.** Who can actually hold each part after the launch; a gate list
   with evidence types; every golden case tagged with a primary part. *Ends when:* a scorecard like
   Felix's exists with every gate open.
4. **Gate 3 contract, after the launch.** Production home for the internal lane and the customer page;
   reuse of Felix's telemetry wrapper pattern and the DS import page; accept, merge, release record.
   *Ends when:* the roundup has decided.
5. **First observable run** on real infrastructure with a manifest id and a trace. *Ends when:* the
   trace opens and a dead-telemetry test passes.

Then, each through the loop: DO-14 wired on the vendored checks, the admin review item, the A1 resend
fixer.

**Not now:** wiring DO-14, the Admin page, the resend fixer, new rules, a new repo.

## Open, for feedback or access

- Does Kevin want the first-wave checklist run through data-ops checks, or kept as a manual list?
- The internal lane's runtime: Windmill (the factory default for scheduled agents) or a Rails job, and
  whether Felix's telemetry wrapper pattern carries over.
- One agent or two. File landing differs from the Stage 0 lock on moment (before load, not the morning
  after) and input authority (files, not Postgres); the playbook says that makes a new folder. Kylor
  chose one agent with two jobs on 27 Oct. Recorded here so the tension is visible, not reopened.
