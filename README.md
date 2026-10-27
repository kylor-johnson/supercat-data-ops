# supercat-data-ops

Working home for SuperCat's data ops agent until it moves into
[agent-factory](https://github.com/SuperCatSolutionsLLC/agent-factory). The agent tells a customer's
admin whether data they sent actually landed. It covers onboarding data, the ERP feed and
post-go-live monitoring. It is not a bug tracker or backlog tool.

`agents/data_ops/` mirrors the factory's `agents/sales_assistant/` layout. Moving the agent into the
factory means copying that one folder, and only after the factory owner says yes in writing.

## Run the test set

From the repo root, with a clone of agent-factory beside it:

```
python3 -I ../agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
```

Exit code 0 = pass, 1 = fail, 2 = incomplete. The last recorded result is in
`agents/data_ops/evals/RESULT_v0.5.md`.

## What is never committed

- Real org names, org ids, raw database rows and ticket details. They live outside this repo in
  `~/scratch/dataops/private/`, which `.gitignore` also blocks.
- Anything that names a client. Fixtures use F-codes (F1, F2 …). Before every commit, check the
  files against the active customer list (supercat-4.0 `ttfv/active_orgs.csv`, plus the recent go-lives listed in `~/scratch/dataops/private/MAL_EXCEPTIONS.md`).

## Sources of truth

- Brief (current state, decisions, evidence): https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR
- Execution plan: https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV
- Active customers: https://github.com/kylor-johnson/supercat-4.0/blob/main/ttfv/active_orgs.csv
