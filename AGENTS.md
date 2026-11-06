# Instructions for an agent or LLM session in this repo

This repo is the working home of SuperCat's **data ops agent**. Its job (from `agents/data_ops/CHARTER.md`): account
for every import event in each client's data pipe, both ways, and say what landed, what didn't and why, and whether
each change looks intended. Today it is read-only and reports to Kylor and support only: its outputs are run records
and support notes; a client card is a design only Kylor reads, and nothing goes to any client. It is built to move into
SuperCat's agent-factory as one folder (`agents/data_ops/`; `agents/data_ops/PORTING.md`).

This file holds the repo rules and pointers only. The goal is in the charter, not here.

## Start every session like this

1. `git pull --rebase` (the work moves between machines).
2. `CLAUDE.md` loads `agents/data_ops/CHARTER.md`, `agents/data_ops/PATH.md` and `agents/data_ops/READ_FIRST.md`.
   Read your task note next (`agents/data_ops/plan/tasks/`), then only the `plan/SKILLS.md` section it names.
   `plan/LOCKED.md` is decided: build to it. `plan/history/` is history, not orders.
3. Run the suites from the repo root; they must pass before and after any change:
   ```
   python3 -I agents/data_ops/rules/run_rules.py
   python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
   python3 -I agents/data_ops/plan/check_path.py
   ```
4. Before you stop: update the "Current state" of `agents/data_ops/plan/SESSION_HANDOFF.md`, commit, push, and say
   what went up.

## Rules that are never relaxed

- **No client names in this repo.** Orgs are pseudonyms (F-codes in fixtures, L-codes in live runs,
  X-codes for custom exporters). Real names, raw rows and client files live only in
  `~/scratch/dataops/private/` on the Mac mini. Scan every changed file for names before each commit.
- **Never touch the company repos.** agent-factory and supercat_server are `git show` only: no PR, issue or
  push, and never offer one (Kylor, 2026-11-05).
- **Read-only everywhere else.** agent-factory and supercat_server are read with `git show
  origin/<branch>:<path>`; never change their working trees, never push to them. Postgres is SELECT only,
  one org at a time, with a LIMIT. Never change a client org; never send anything to a client.
- **Every claim is labelled** Verified (with its source) or Inferred. A check that could not run says
  NOT CHECKED, never a pass. Every check states "evaluated N of M".
- **Build the agent, not the onboarding.** A client ticket is a design case. Read it (HelpScout is in
  BigQuery, dataset `helpscout`, by ticket `number`) before deciding what is open; client decisions
  belong to the client.
- No dates as targets in plans; no sign-off or approval language for staff (they give feedback or access).

## Where related work lives

| What | Where |
|---|---|
| This agent (definition, checks, tests, release record) | this repo, `agents/data_ops/` |
| File-landing checks it adopts (A1 org fingerprint, B6 carry-forward diff, B7 lossy check) | `kylor-johnson/supercat-4.0`, `onboarding-agents/1-ingestion/` (pinned in `agents/data_ops/releases/data-ops-v0.yaml`, `upstreams`) |
| Felix, whose harness it builds on (only what `agents/data_ops/plan/FELIX_PARTS_MAP.md` lists under Take) | `SuperCatSolutionsLLC/agent-factory`, `agents/sales_assistant/`, ADR 005 and 006 |
| The running app | `SuperCatSolutionsLLC/supercat_server` |
| Private files (every Mac, through iCloud) | `~/scratch/dataops/private/` (pseudonym keys in `fixture_orgs.md`): a symlink into iCloud Drive `dataops/`; on a new Mac run `dataops/setup_this_mac.sh` once |

Read supercat-4.0 from `~/repos/supercat-4.0` or GitHub `origin/main`, never from `~/supercat-4.0` or an
iCloud copy (stale).
