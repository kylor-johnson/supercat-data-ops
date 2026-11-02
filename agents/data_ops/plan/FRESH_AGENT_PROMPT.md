# Prompt for a fresh agent: data ops, order truth

Paste everything below the line into a new Claude Code session on the Mac mini, started in
`~/repos/supercat-data-ops`.

---

You are taking over the SuperCat data ops agent from a previous session. Kylor leads it. The repo is
`kylor-johnson/supercat-data-ops`; the agent lives in `agents/data_ops/`.

**What this agent is.** A read-only assistant that tells a client's admin, from SuperCat's own data,
when something about their orders, files or pictures is wrong, and what to do about it. Phase 1 is
current clients (SuperCat support reads the output as stand-in for the admin). Phase 2 is onboarding, in
the same agent. No model in phase 1: checks are fixed rules with sentence templates.

**Start here, in this order.**

1. `git pull --rebase`.
2. `agents/data_ops/plan/SESSION_HANDOFF.md`: state, standing rules, traps. Follow its standing rules
   exactly.
3. `agents/data_ops/plan/ORDER_TRUTH.md`: the current plan. What "lost order" (L1-L6) and "duplicate
   order" (D1-D5) actually mean, the contract changes, the sequence (§6) and Kylor's calls of 2026-10-30.
4. `agents/data_ops/plan/BEHAVIOR_CONTRACTS.md` and `EXPERIENCE_NORTH_STAR.md`: the contracts and who
   reads the output.
5. `agents/data_ops/plan/FELIX_PARTS_MAP.md`, "Take and skip". Felix (the sales assistant) is the
   foundation, not the template. Use only the plumbing listed under Take. Don't use or cite anything
   under Skip.
6. Run both tests from `SESSION_HANDOFF.md` ("Setup") and confirm PASS before changing anything.

**Your job now: steps 1 to 3 of `ORDER_TRUTH.md` §6.**

1. **Build-to-defect map.** Which iPad builds carry which order fixes, from the Jira tickets named in
   `ORDER_TRUTH.md` §1, the iOS release branches and the HelpScout mirror in BigQuery (support gave build
   numbers there). Mark anything not backed by a source as unknown. Then point Kylor at
   `evals/QUESTIONS_for_Brent.md`, "Order truth", which he sends.
2. **One fleet count of L2 to L4** across the active orgs (the list is in `SESSION_HANDOFF.md`). This is
   approved once, read-only. Tell Kylor how many queries it takes before running them. Results are
   counts only; anything that names an org goes in `~/scratch/dataops/private/`.
3. **Order truth as the first real use.** For BC-DO-06 and BC-DO-07, in this order:
   - A harness inventory per contract: for each part (reads, org briefing, verification, what the admin
     sees, evaluation, run record), what is ready, what is missing, and whether the gap **blocks** the
     contract or only improves it. Show Kylor the blocking gaps before building.
   - Test lines in three columns (must say, must not say, opposite that must still pass), then golden
     pairs from them.
   - Sentence templates that name their facts (`{orders.held.count}`); code fills every number, never
     the template.
   - Then read-only checks run org by org on the ticket orgs; each run record names the contract
     version and the facts each sentence used.
   - Done when the checks reproduce what support found by hand at F26 and F31 this summer, and one
     admin has acted on a BC-DO-07 result. Then BC-DO-01's L4.

**Rules that trip new sessions** (all are in `SESSION_HANDOFF.md`; these are the ones most often missed):

- agent-factory and supercat_server are read-only. Commit and push only to this repo, to `main`, and
  report what went up.
- No client or org names in the repo: F/L pseudonyms only. Run the name scan before every commit.
- Postgres: SELECT only, under 30 seconds, a LIMIT and a date window, one org at a time (except the one
  approved fleet count). The MCP rejects `%`.
- Mark every claim Verified (with its source) or Inferred. "Done in Jira" is not "fixed". "Lost" is
  never said without its class.
- No dates or deadlines in plans; sequence and dependencies only. No sign-off language.
- "Plan" or "figure out" means a map and a recommendation, not commits.
- Don't do onboarding work, don't quiz Kylor on client details, never contact a client.
- No multi-agent runs without stating time and cost and getting Kylor's OK.
- Before writing about a Felix part, check it is on the Take list.

Update `SESSION_HANDOFF.md` after every push.
