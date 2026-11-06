# Context index: every source this agent depends on, where it is, and which one wins

One page so no session has to guess what exists. It **points** to sources and does not copy them: copies go stale,
and some sources are private. Read this at the start of every session, after the handoff's "Current state".

**Read order:** `CHARTER.md` (the principles), `POSITION.md` (where the agent sits), `IMPORT_BEHAVIOR.md` (how feeds
land), `plan/SESSION_HANDOFF.md` ("Current state"), `plan/DATA_HEALTH_POV.md` (the plan). This page is the reference
beside them.

## Which documents are current (plan from these; everything else in `plan/` is history)

| File | What it is |
|---|---|
| `plan/history/NEXT_SESSION_PROMPT.md` | How a session starts, the stop points, the guardrails, how it ends |
| `plan/SESSION_HANDOFF.md` ("Current state" section only) | What is built, what is waiting, open decisions. The log below it is history |
| `plan/DATA_HEALTH_POV.md` | **The plan**: what the agent is (the Data Health Monitor), the order of work, Kylor's open decisions |
| `plan/ORCHESTRATOR_PROMPT.md` | How the orchestrator runs the sessions (task notes, stop reviews, Kylor's goal); replaces `plan/history/ORCHESTRATOR_HANDOFF.md` |
| `plan/REVIEW_PROMPT.md` | How a fresh reviewer session stamps a worker session's output |
| `CHARTER.md` | The one page every check answers to: the job, the two results, who reads what, three steps, never, how it sounds |
| `IMPORT_BEHAVIOR.md` | How each feed lands in eCat (replace or delta, row vs whole-file refusals, logging, the trap), proved at supercat_server `3b499ac27` |
| `checks/<id>/` | One folder per built check: `contract.md` and `check.yml` (facts it may cite, card parts, claim rules, cases, server commit, shared needs) |
| `plan/BEHAVIOR_CONTRACTS.md` | The index of contracts, the common format, and the contracts not yet built (built ones moved to `checks/`) |
| `POSITION.md` | Where this agent sits in the strategy of record (Operations, Wave 2) and the agent factory (layer, lane, topology, ADR 006 harness); what it shares with Felix and where it diverges; unwind risks |
| `rules/RULES.md`, `CONTRACT.md`, `OVERVIEW.md`, `README.md` | What each rule means; what the agent may and may never say; what exists with test results |

History (in `plan/history/`), read only when a task points at it: `plan/history/ORDER_TRUTH.md`, `plan/history/CARD_V2.md`, `plan/history/CONNECTOR_HEALTH.md`,
`plan/history/NORTH_STAR_v2.md`, `plan/history/NORTH_STAR_CHECK_2026-11-03.md`, `plan/history/EXPERIENCE_NORTH_STAR.md`, `plan/history/RESEARCH_BOARD_REVIEW.md`,
`plan/history/ALIGNMENT_REVIEW*.md`, `plan/history/ORDER_LANDING_MEMO.md`, `plan/history/ORCHESTRATOR_HANDOFF.md`, `plan/history/FRESH_AGENT_PROMPT.md`,
`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, `plan/history/BUILD_DEFECT_MAP.md`, `plan/history/SPEC_*.md`, `plan/history/BIWEEKLY_RUN.md`, `plan/history/TEAM_UPDATE.md`,
`plan/history/PARTS_AND_HOMES.md`, `plan/history/FELIX_FOUNDATION_CHECK.md`. `FELIX_PARTS_MAP.md` stays live (see Harness: Felix below).

## Who decides, and which source wins on a conflict

1. **Kylor's word** (he is the only stakeholder). His binding calls are quoted in the handoff and the POV.
2. **A live read** (Postgres, SELECT only) over any document, including ours.
3. **Server code** at `supercat_server` `origin/master`, read with `git show`.
4. **Engineering's Confluence pages** (integration docs and runbooks).
5. **The CEO System pages**: signals and named accounts. They set *what matters*, not *what is true*. Check every
   claim against 2 to 4. For their known blind spots (ranking by ticket heat, tone), see `plan/history/RESEARCH_BOARD_REVIEW.md`.
6. **The platform transformation blueprint** (agent-factory `context/platform_transformation_ref/`, dated Oct 29):
   strategy of record, wins on direction. Then the April strategy thesis, as background. Neither is fact about a client.
   The **agent factory constitution** and ADRs set how agents are built (see `POSITION.md`).
7. Older plan docs.

## Sources

| Source | Where | Use it for | Freshness |
|---|---|---|---|
| **CEO System index** | `https://ceosystem.supercatsolutions.com/dashboard` (curl, no login) | Lists every page below | Live |
| Support Reality | `/ceo-system/support-reality-YYYY-MM-DD` | Weekly support themes, at-risk tickets, who owns what | Weekly: read the newest every session |
| Customer Success Assist | `/ceo-system/support-ceo-assist-YYYY-MM-DD` | The CEO's top accounts and the decisions they need | Weekly: newest every session |
| Onboarding Reality | `/ceo-system/onboarding-reality-YYYY-MM-DD` | Go-lives, integration builds (e.g. F22's NetSuite) | Weekly: newest every session |
| Agent Research | `/ceo-system/agent-research-YYYY-MM-DD` | The board: Data Health Monitor's definition, rank and build gate | Weekly: newest every session |
| Product Engineering Reality | `/ceo-system/productengineering-reality-YYYY-MM-DD` | What engineering merged (integration PRs, tools like the F21 preview) | Weekly: newest every session |
| **Strategy thesis** | `/projects/agentic-commercial-truth-layer-strategy` | Product truth is the root wedge; read first, write later; "the connector is necessary, it is not the thesis" | Apr 10, unchanged as of Nov 3 |
| Saved copies of the above | `~/scratch/dataops/review/` (private; `research/` has every board page Jul 17 to Oct 30) | Diffing what changed; offline reading | Save the newest each session |
| **Engineering integration docs** (Confluence, space EOL) | ERP Integrations (page 196673537), Diagnosing integration issues (1867710466), the F21 runbook (1867743233), CronJob & ETL Operations Runbook (1723039745), Building an ERP integration (1867579394) | How every integration and feed works; real job schedules; what breaks | Rewritten Oct 19; check the version each session |
| **Server code** | `~/scratch/dataops/supercat_server`; `git fetch`, then `git show origin/master:<path>` | Verifying any claim about behavior | Pin the commit you cite |
| Postgres (live data) | MCP `supercat-postgres-vpn` (needs the VPN) | Reads, one org per query | Live |
| HelpScout tickets | BigQuery `helpscout.conversations`, by `number` | The design case behind a check | Live |
| Jira and Confluence search | `mcp__atlassian__*` | Has engineering fixed or tracked it | Live |
| **Strategy of record** | agent-factory `context/platform_transformation_ref/` (blueprint v2.4, Oct 29) and its synthesis `context/05_strategic_direction.md` | Where this agent belongs: Operations, Wave 2, "import and ERP integrity"; no external agent name | Re-check each session |
| **Agent factory constitution and ADRs** | agent-factory `standards/agent_factory_constitution.md`, `standards/adr/` (005, 006), `standards/topologies/`, `standards/skill-standard/` | Layers, lanes, topologies, the runtime harness every agent inherits | Re-check each session |
| **Felix, plan and status** | Execution guide v14: https://claude.ai/code/artifact/9a9d2023-bd16-47e5-94a3-808aa3a69e73 (read it with the Artifact tool); "Felix in plain English" (Oct 22), "Felix skills" (Oct 30 and Nov 4), the Nov 4 working doc and branch convention: saved in `~/scratch/dataops/review/felix/` (they name people: read, never copy into the repo); L10 SuperCat for Sales notes (Nov 2, Notion): https://app.notion.com/p/svcapital/L10-Supercat-for-Sales-Discussion-40c231dbcd7080879b34c1f1ac336bd7 | Felix's harness principles, status and freeze dates (so asks to engineering don't collide with Dec 1) | Guide versions move weekly |
| **Harness: Felix** | Code: supercat_server branch **`felix/local`** (pinned `bc649401d`; `spike/ecat-web` is stale since Oct 27): `app/services/rep_assistant/facts/`, `claims/`, `config/rep_assistant/`. Factory: `~/scratch/dataops/agent-factory` (`SuperCatSolutionsLLC/agent-factory`, pinned `944c7a34`), `agents/sales_assistant/`; ADRs 005, 006; `standards/evals/run_golden_set.py`. Take vs skip: `POSITION.md` §7 | The harness this agent inherits: contracts, golden sets on the factory runner, release records. **A harness, not a template**: take only what `plan/FELIX_PARTS_MAP.md` lists under Take | Pull `origin/main` before relying on the runner |
| Onboarding agents (file-landing checks) | `~/repos/supercat-4.0` `onboarding-agents/1-ingestion/` (never `~/supercat-4.0` or iCloud) | Upstream checks A1, B6, B7 (pinned in `releases/data-ops-v0.yaml`) | Pinned |
| **Private folder** | `~/scratch/dataops/private/` (Mac mini only) | `fixture_orgs.md` (pseudonym key), `px1_key.json`, `raw/` reads, `runs/`, `reports/` (pages for Kylor), the newest `HANDOFF_ADDENDUM_*.md` | Never commit |
| Kylor's memory notes | `~/.claude/projects/-Users-kylorjohnson/memory/` (`dataops-*` files) | How Kylor wants to work; corrections | Loaded automatically |

## How things are named

- Orgs are F-codes everywhere in the repo (key private). Contracts are BC-DO-01 to BC-DO-09 (built or written),
  BC-DO-10 is parked (same order in the ERP twice); BC-DO-11 is the customers check (CR1, 2026-11-03); the next free id is **BC-DO-12**. Check
  `plan/BEHAVIOR_CONTRACTS.md` **and** `plan/history/ORDER_TRUTH.md` before you take one.
- Rules have short ids with versions (A1, OT6, FS1, PX1, OW1), listed in `rules/RULES.md`.
- Golden set releases are `data-ops-v0.NN`, with a `RESULT_v0.NN.md` for each.

## Traps that cost a session (full list in the handoff)

- `left(data, N)` caps the text, so any count taken from the capped text is a count of what fit (2026-11-03: "63
  warnings a day" was the 6,000-character cap). Count server-side, e.g. occurrences of `':warning'` in `data`.
- The name scan matches full org names and shortnames from `active_orgs.csv`, so a short form slips through (2026-11-03:
  a short form of F15's name passed because the listed name is longer). Grep the staged diff for the real names in the private key
  every time. That grep is the real guard.
- The name scan only checks the files you pass it. Pass the staged files, and every tracked file before a release.
- The MCP validator rejects `%`, `E''`, `LATERAL regexp_matches` and some `LIKE`/`||` shapes. Use `strpos`,
  `concat_ws`, `chr(10)`.
- Correlated SQL over thousands of rows times out at 30 s: pull the lists and match in Python.
