# Plan

Read `SESSION_HANDOFF.md` first. It is the only file kept current every session.

## Current

| File | What it is |
|---|---|
| `SESSION_HANDOFF.md` | State, what is waiting, standing rules, traps. Updated after every push. |
| `../CONTEXT.md` | **Every source** (CEO System pages, strategy, Confluence, server code, Felix, private folder), which documents are current, which source wins on a conflict. |
| `ORCHESTRATOR_PROMPT.md` | How the orchestrator runs the sessions: writes task notes, reviews stops, keeps every session on Kylor's goal (2026-11-04). Replaces `plan/history/ORCHESTRATOR_HANDOFF.md`. |
| `REVIEW_PROMPT.md` | Paste into a fresh session to stamp a worker session's stop. |
| `NEXT_SESSION_PROMPT.md` | **Start here in a fresh session** (task note owned by Kylor): what the agent is, the first task, the guardrails. |
| `DATA_HEALTH_POV.md` | **The plan** (2026-11-03): the agent is the Data Health Monitor; sources, what it watches, named accounts, order of work, Kylor's open decisions. |
| `BEHAVIOR_CONTRACTS.md` | BC-DO-01 to 07 and HC-DO-01 in Felix's format, with existing and missing cases. Next per `SESSION_HANDOFF.md`. |
| `FELIX_PARTS_MAP.md` | What to take from Felix and what to skip (2026-10-30); data ops mapped onto R1-R6, C1-C3. |

Incidents and decision tests live with the evidence, in `../evals/incidents/`.

## History (`plan/history/`, kept for the record, not for the next step)

| File | Why it is kept |
|---|---|
| `plan/history/FRESH_AGENT_PROMPT.md` | Superseded 2026-11-03 by the two above. |
| `plan/history/CARD_V2.md` | Kylor's two rounds of feedback on the agent's output and the card v2 design; **built** 2026-11-03 (golden set v0.15). |
| `plan/history/EXPERIENCE_NORTH_STAR.md` | The promise, who it serves (phase 1 current clients, phase 2 onboarding), three responsibilities, five moments, principles (step 1, revised 2026-10-30). |
| `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md` | Per contract (BC-DO-06, BC-DO-07) and part: ready, missing, blocks or improves; the three-column test lines; what the checks found at the ticket orgs (2026-11-02). |
| `plan/history/NORTH_STAR_v2.md` | The three jobs at full width, the ERP map, where this agent fits, one job at a time, proposed BC-DO-09 (2026-11-03). **Read with plan/history/ORDER_TRUTH.md.** |
| `plan/history/CONNECTOR_HEALTH.md` | Connector health (BC-DO-09) from code and first reads: the feed stopped, orders out by error class; next build A1 v0.3 (2026-11-03). |
| `plan/history/PARTS_AND_HOMES.md` | The R1-R6 and C1-C3 parts for data ops and where each lives: server, this repo, private records (2026-11-03). |
| `plan/history/NORTH_STAR_CHECK_2026-11-03.md` | The work checked against the research run, the strategy and the onboarding agents; what this stage is, what is left, what comes after (2026-11-03). |
| `plan/history/BIWEEKLY_RUN.md` | The loop Kylor runs himself every two weeks; `rules/build_report.py` builds the page (2026-11-03). |
| `plan/history/ORDER_TRUTH.md` | What "lost" and "duplicate" orders actually mean (six and five classes, from Jira, HelpScout, code, iOS branches), the plan on Felix's parts, the sequence and Kylor's calls. **Current plan forward** (2026-10-30). |
| `plan/history/RESEARCH_BOARD_REVIEW.md` | All 16 agent research POV pages read for this agent: what to take, push back, updates to make (not applied), plan forward (2026-10-30). |
| `plan/history/FELIX_FOUNDATION_CHECK.md` | Where data ops stands in Felix's process (2026-10-29). Its sequence is superseded by `plan/history/ORDER_TRUTH.md`. |
| `plan/history/SPEC_FILE_LANDING.md` | The file-landing job (profile a file, predict its effect, draft the ask). DO-14 is its first check. |
| `plan/history/SPEC_A1_RESEND.md` | The resend fixer. Parked: phase 1 is read-only (2026-10-30). |
| `plan/history/ALIGNMENT_REVIEW.md` | Independent review, 2026-10-27: partly aligned, drifting at the destination. Its lane advice was taken. |
| `plan/history/ALIGNMENT_REVIEW_PROMPT.md` | The prompt that produced the review. |
| `plan/history/ORCHESTRATOR_HANDOFF.md` | Earlier orchestrator handoff; replaced 2026-11-04 by `ORCHESTRATOR_PROMPT.md`. |
| `plan/history/ORDER_LANDING_MEMO.md`, `plan/history/TEAM_UPDATE.md` | Exec update drafts, 2026-10-27. |

## Shared docs (Claude Docs)

- Brief: https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR
- Execution plan: https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV
- CEO memo: https://claude.ai/artifact/XFTtWcGtdRDRW1BhK73AC7
