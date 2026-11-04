# The parts of this agent, and where each one lives

Kylor's two Felix tables (R1 to R6 and C1 to C3; and "where it lives": the running app, the factory,
Langfuse), written for data ops. Data ops has no model, so the "analyst" is a data clerk who checks the
books every morning, and the third home is not Langfuse (nothing to trace) but the private run records
and, later, Windmill. Claims about what exists are Verified against this repo on 2026-11-03.

## What each part decides

| Tag | Part | What it decides here | The clerk version | What working on it looks like | State |
|---|---|---|---|---|---|
| R1 | Tools | Which facts exist and what each field means: `isSubmitted` is the iPad's word, the audit log is the server's, `to_export = false` means held only in a push org, a draft's time is its last sync | The reports the clerk can pull, with a legend per column | Adding a meaning line to every field a read returns; the `LIVE_SQL` in each rule; the facts table in `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md` | Built for 6 checks; a single field-meaning contract per read is still spread across files |
| R2 | Context | What the clerk is told about the org before speaking: export method, window, periods already reviewed, patterns marked intended, the map version | The briefing folder on the desk | Deciding what goes in the folder and what wins (an admin's "intended" beats the default flag; a reviewed period beats a re-flag) | Partial: window and map version set by code; reviewed orders and set-aside periods built for OT6 v0.3 (private briefing); intended patterns not built |
| R3 | Instructions | How it says it: one template per outcome, naming its facts; the banned words | The clerk's style guide | Rewording `rules/templates.json` and `rules/banned_claims.json`; the part Kylor can change himself | Built for OT6/OT7; A1 to RV1 still have sentences in code |
| R4 | Orchestration | Which org, which checks, which windows, when to stop; never a value a check picks | The rules of the job: who you work for, what you may touch | Setting scope in code at run start; a scheduler and a service credential (engineering) | Not built: runs are by hand in a Claude session, one org at a time |
| R5 | Verification | Is every claim backed: N of M on every sentence, no missing fact, no banned word, NOT CHECKED never a pass | A manager checking the page before it goes out | `common.fill()` refuses a missing fact; `check_banned()` runs on every sentence; the golden set's trip cases | Built; enforced at run time for OT6/OT7, by tests only for the rest |
| R6 | Actions and presentation | What the admin sees and may do: count first, one next step, read-only | How the clerk presents, and what they may send | The sentence cards; the Admin page and email (not built); the fix loop (parked) | Sentences built; no surface; support is the reader |
| C1 | Observe | One record per run: versions, inputs, N of M, sentence, facts used, gaps | The clerk's log book | `common.run_record()`; `run_order_truth.py` writes them to the private folder | Built (44 records; v2 adds the support note) |
| C2 | Evaluate | Cases and the single runner; pass, fail, incomplete; a wrong sentence becomes a case within a week | The practice exam | `evals/golden_set.json` on the factory runner; `rules/run_rules.py` | Built: 107 cases, 23 rule outputs (v0.15) |
| C3 | Release | What ships together: rules, templates, map, golden set, upstream pins, by hash | The signed-off edition | `releases/build_record.py` regenerates `data-ops-v0.yaml` | Built; no promotion rule or rollback target yet |

## Where each part lives

| Tag | SuperCat server (`supercat_server`, the running app) | This repo, moving to agent-factory (`agents/data_ops/`, the rules and tests) | Third home |
|---|---|---|---|
| R1 Tools | The tables and the code that gives them meaning: `Orders::Create`, `SharedOrderDraft`, the importer, the exporters, `login_events` | `LIVE_SQL` per rule; the facts table; `build_defect_map.json` | Postgres read-only MCP (VPN), BigQuery HelpScout mirror |
| R2 Context | `organizations` settings, `export_type`, the org settings registry, `catalog_api_configuration` status | The input bundle per run (`run_order_truth.py`), later a recipe per job | Private folder: reviewed periods, intended patterns, pseudonym key |
| R3 Instructions | Nothing (no model, no prompt served) | `rules/templates.json`, `rules/banned_claims.json`, `CONTRACT.md` | None. Felix's Langfuse prompt serving does not apply |
| R4 Orchestration | Later: a scheduled job and a read-only credential (engineering) | `run_rules.py` (fixtures), `run_order_truth.py` (live, by hand) | Later: Windmill, like the CEO System |
| R5 Verification | Nothing yet (a run-time guard would live with the job) | `common.fill()`, `common.check_banned()`, the golden set's trip cases | The factory runner `standards/evals/run_golden_set.py` |
| R6 Actions and presentation | Later: the Admin's File import status page and one email; the registry actions and Order Recovery as the write surface | The sentence cards; `plan/history/SPEC_A1_RESEND.md` | Today: the private report (`build_report.py`), read by Kylor; support relays |
| C1 Observe | Nothing (no telemetry from the app; the agent reads, it is not called) | `common.run_record()` | Private `runs/` folder. Later a store with a capture policy |
| C2 Evaluate | Nothing | `evals/golden_set.json`, fixtures, `rules_run/` | The factory runner; results in `evals/RESULT_v*.md` |
| C3 Release | Pinned by commit in the record | `releases/data-ops-v0.yaml`, `build_record.py`, `schemas/` | The upstream pins: supercat_server, agent-factory, supercat-4.0 |
