# Instructions for an agent or LLM session in this repo

This repo is the working home of SuperCat's **data ops agent**: it tells a customer's admin whether the
data they sent actually landed, and what to do about it. Phase 1 is read-only; fixes are parked. It is built to move into
SuperCat's agent-factory as one folder (`agents/data_ops/`). Read `agents/data_ops/PORTING.md` for that.

## Start every session like this

1. `git pull --rebase` (the work moves between machines).
2. Read, in order:
   0. `agents/data_ops/PATH.md` (loaded automatically): why the agent exists, how it's built, the path and the gate.
   1. `agents/data_ops/plan/history/NEXT_SESSION_PROMPT.md`: how a session starts, stops and ends (follow it).
   2. `agents/data_ops/CHARTER.md`: the principles; every check answers to it.
   3. `agents/data_ops/POSITION.md`: where the agent sits in the strategy of record, the agent factory, and next to Felix.
   4. `agents/data_ops/IMPORT_BEHAVIOR.md`: how each feed lands in eCat, proved in server code.
   5. `agents/data_ops/plan/SESSION_HANDOFF.md` ("Current state" only): what is built, what is waiting.
   6. `agents/data_ops/plan/DATA_HEALTH_POV.md`: the plan and its order of work.
   Then, as reference: `agents/data_ops/CONTEXT.md` (every source and which one wins), `agents/data_ops/README.md`
   (what exists, with test results), `agents/data_ops/rules/RULES.md` (what each rule means and Kylor's decisions),
   and anything the handoff names as the next step.
3. Run both tests from the repo root; they must pass before and after any change:
   ```
   python3 -I agents/data_ops/rules/run_rules.py
   python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
   ```
4. Before you stop: update `agents/data_ops/plan/SESSION_HANDOFF.md`, commit, push, and say what went up.

## Rules that are never relaxed

- **No client names in this repo.** Orgs are pseudonyms (F-codes in fixtures, L-codes in live runs,
  X-codes for custom exporters). Real names, raw rows and client files live only in
  `~/scratch/dataops/private/` on the Mac mini. Scan every changed file for names before each commit.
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
