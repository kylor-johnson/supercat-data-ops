# North-star check, 2026-11-03: are we building the right thing?

Kylor asked (2 Nov) to check the work against three references before going further, and to say
plainly what is built, what is left in this stage, and what comes after. References read: the agent
research run of 2026-10-30 (ceosystem.io), the commercial truth-layer strategy (April 2026), the four
onboarding agents in supercat-4.0 `onboarding-agents/`, and Felix (`agent-factory/agents/sales_assistant`,
foundation not template). Claims are Verified from those pages or Inferred.

## What the references say this agent is

| Reference | What it calls for | Where our work lands |
|---|---|---|
| Agent research 2026-10-30 | **Data Health Monitor** (priority 52.3, "ready to build and eval"): "continuously validates post-live integration data flows between customer ERPs and eCat, detecting ghost orders, stuck order-recovery drafts, duplicate/replay resubmissions, Bill-To/Ship-To identity mismatches, and buyer-facing data corruption before customers notice." Owner: the customer's catalog or operations admin | **This is BC-DO-06, BC-DO-07 and BC-DO-01**: built, tested on twelve orgs, run records exist. Ghost orders = our "received and never stored"; stuck recovery drafts = L2 (we count them fleet-wide); replay resubmissions = our "repeat" class and build map. Bill-To/Ship-To identity is not started (it belongs with customer-file checks) |
| Agent research 2026-10-30 | **Product Ingestion and Normalization** ranked #1 (42.0): "import file schema validation, customer-file normalization, order-field/ERP-mapping rules, multi-brand inventory feed merge, cross-brand customer identity" | **Phase 2 in our plan** (onboarding, same agent). The supercat-4.0 ingestion pipeline (profiler, ecatlib, mapping, acceptance) is the start; BC-DO-02 to 04 (files rejected, loaded with issues, shrinking) are the live-client half and are built or paired |
| Strategy (April 2026) | Tier I "product truth" first; **"read first, write later"**; Catalog QA and Governance: "scan for stale prices, missing attributes, broken compatibility logic, orphaned assets; prevent silent data rot" | Phase 1 read-only is the strategy's own rule. Pictures (BC-DO-05) is "orphaned assets". DO-13 (prices not landing) is "stale prices", parked |
| supercat-4.0 onboarding agents | Four agents: ingestion (Python), config check (skill), HelpScout triage (drafts), meeting prep | Agent 1's acceptance checks A1/B6/B7 are adopted (DO-14). Agent 2 (config check) is the internal go-live lane (A3 order email). Agents 3 and 4 are not this agent (CONTRACT no-gos) |
| Felix | The harness parts R1-R6 and C1-C3; behavior contracts; golden sets on the factory runner; release record; run records | Taken where they fit a no-model read-only agent (`FELIX_PARTS_MAP.md`). Felix's model loop, prompts, Langfuse and chat are skipped by Kylor's call |

**Verdict: on track.** The order-truth work is the research board's top-scoring "ready to build" candidate
for this owner, built the way the strategy says (read first). The one thing the board ranks higher, ingestion
and normalization, is phase 2 of the same agent, and the code for its first half already exists in
supercat-4.0. Nothing built this month is outside the north star; the risk is the opposite, that the stage
keeps widening (more orgs, more classes) instead of closing.

## Kylor's three sentences, mapped

"This will change how our clients can get us data, how we can connect to their ERP, how we can flag and fix errors."

| | Means | State |
|---|---|---|
| **Get us data** | A client sends files; the agent says what landed, what did not, what shrank, before reps sell from it | Checks A2, RV1, DO-14 built and paired (files rejected, loaded with issues, shrinking). The pre-upload hold point does not exist (engineering). Phase 2 adds ingestion and normalization |
| **Connect to their ERP** | Orders go out to the ERP and nothing is lost on the way | A1 (push failed, not resent) built; BC-DO-06 and BC-DO-07 built and run; L4 (held) next; the per-exporter duplicate table parked |
| **Flag and fix** | The agent flags, the admin approves, the agent acts and verifies | Flag: built (every check is a sentence with N of M and a next step). Fix: specified (`plan/history/SPEC_A1_RESEND.md`), parked by Kylor's call until a decision on writes; the strategy says the same |

## What "this stage" is, and what is left in it

This stage is **order truth as the first real use** (`plan/history/ORDER_TRUTH.md` §6 step 3). Done: the harness
inventory; the three-column test lines; two rules on named-fact templates with the banned-claims
guard; six fixtures from real reads; golden set 78/78; 26 run records across twelve orgs; the fleet
count; the build map answered from code and data. Left in it:

1. **One result acted on by a person.** The Slack note for Kyla about F29's four orders is drafted
   (private folder). When she restores them, this stage's last "ends when" is met.
2. **A report Kylor can run himself** before anyone else sees results: `rules/build_report.py` builds
   one HTML page from the run records (private folder); `plan/history/BIWEEKLY_RUN.md` is the loop. The reads
   themselves still need a Claude session with the Postgres MCP (no service credential exists).
3. **BC-DO-01's L4** (held orders in push orgs), small.
4. **The reviewed-period input**, so August is never re-flagged.

Not in this stage, by Kylor's calls: fixing existing issues, telling clients about the August leftover,
scheduling anything, the Admin page, writes.

## What comes after, in order (no dates)

Pictures (BC-DO-05) → owners and gates and the first observable run (the bi-weekly report is that run,
internal lane) → phase 2 onboarding (ingestion and normalization on supercat-4.0's pipeline, same
contracts, SuperCat reads) → the fix loop once writes are decided → a customer surface (the Admin's
File import status page) when a design partner is chosen on data.

## Where to slow down

- A new check needs a golden pair from a real read before any sentence is shown to anyone.
- Any read wider than one org, or longer than 30 days on the audit log, is a decision, not a habit.
- Any sentence that names a cause, a client, or "lost" without its class fails the banned-claims
  check and must not be hand-edited around.
- Writes stay parked until Kylor decides; the strategy agrees.
