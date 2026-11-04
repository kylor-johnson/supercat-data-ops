# The bi-weekly run (Kylor's own test loop, before anyone else sees results)

Kylor's ask, 2 Nov 2026: something like the CEO System he can run every two weeks to test the agent's
output before sharing with the team. This is that loop, as it works today. No scheduler, no service
credential: the reads need a Claude Code session with the `supercat-postgres-vpn` MCP on the Mac mini.

## The loop

1. `cd ~/repos/supercat-data-ops && git pull --rebase`; run both tests (`SESSION_HANDOFF.md`, Setup).
2. **Reads**, one org per query, for each org in the list below. Paste each rule's `LIVE_SQL` into the
   MCP with `:org_id`, `:from`, `:to` filled in (BC-DO-06: the last 30 days; BC-DO-07: as written).
   Save each result as JSON under `~/scratch/dataops/private/raw/live_<date>/` in the shape
   `rules/run_order_truth.py` reads (`login_<org>.json`, and the BC-DO-06 counts). About 24 queries
   for twelve orgs, each under 30 s.
3. `python3 -I agents/data_ops/rules/run_order_truth.py` (set `RUN` to the new date): writes one run
   record per org and contract to `~/scratch/dataops/private/runs/`.
4. `python3 -I agents/data_ops/rules/build_report.py`: writes
   `~/scratch/dataops/private/reports/data-ops-report-<date>.html`. Open it in a browser.
5. Read it like an admin would. Anything wrong becomes a golden case before the rule changes
   (HC-DO-01 obligation 4). Record what you thought of it in `SESSION_HANDOFF.md`.
6. Commit nothing that names an org; the report and records stay private.

## The org list for now

The twelve ticket-family orgs read on 2 and 3 Nov (key in the private `fixture_orgs.md`). Widening to all
active orgs is a decision (the standing rule is one org at a time; a scheduled fleet run would need a
service credential and Kylor's call).

## What it is not yet

- Not scheduled. The CEO System runs on Windmill with a service account; this agent has neither. That
  is step 5 of `plan/history/ORDER_TRUTH.md` §6 (owners and gates, first observable run).
- Not a customer surface. The report names orgs and is for Kylor and, later, support.
- Not a fix loop. Every sentence ends in a next step a person takes.
