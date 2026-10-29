# supercat-data-ops

Working home for SuperCat's **data ops agent** until it moves into
[agent-factory](https://github.com/SuperCatSolutionsLLC/agent-factory). The agent tells a customer's
admin whether the data they sent actually landed (orders reaching the ERP, files that loaded or did
not, files that would shrink the catalog), and proposes fixes the admin approves.

**Start here:** [`agents/data_ops/plan/SESSION_HANDOFF.md`](agents/data_ops/plan/SESSION_HANDOFF.md)
(current state and next step), then [`agents/data_ops/README.md`](agents/data_ops/README.md) (what
exists and where). An agent or LLM session reads [`AGENTS.md`](AGENTS.md) first.

`agents/data_ops/` mirrors agent-factory's `agents/sales_assistant/` layout, so moving the agent means
copying that one folder: [`agents/data_ops/PORTING.md`](agents/data_ops/PORTING.md).

## Run the tests

From the repo root, with agent-factory cloned at `~/scratch/dataops/agent-factory`:

```
python3 -I agents/data_ops/rules/run_rules.py
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
```

Exit 0 = pass, 1 = fail, 2 = incomplete. Latest result: `agents/data_ops/evals/RESULT_v0.8.md`.

## What is never committed

- Real org names, org ids, raw database rows, client files and ticket details. They live in
  `~/scratch/dataops/private/` on the Mac mini, which `.gitignore` also blocks.
- Anything that names a client. Before every commit, scan the changed files against the active customer
  list (supercat-4.0 `ttfv/active_orgs.csv`) and the private pseudonym key.
