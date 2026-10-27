# Handoff to a fresh orchestrator: drift review, then lead

Written 27 Oct 2026 by the orchestrator that ran L0. Reader: a fresh Claude Code session that takes
over as lead. Kylor Johnson (onboarding lead, not an engineer) runs the work and approves changes.

## The goal (the test for everything)

Use Felix as the inspiration and backbone to build **one data ops agent for the whole data
lifecycle**: getting a customer's data onto the platform, the ERP feed, and watching landed data
after go-live. It is sold through the Agent Factory, gives SuperCat internal value and hardening too,
and is built layer by layer from a solid foundation.

It is **not** a bug tracker, feature backlog or Jira tool. Tickets are evidence for test cases, never
work items. Pricing logic, variants, territory and quote-to-order are product features, outside this
agent.

## Your job, in order

1. **Review for drift, independently.** Read the sources below and the repo. Then answer, with
   evidence: is the work still pointed at the goal above, or has it narrowed into something else?
   Form your own view **before** you read the section "Concerns the previous orchestrator already
   has" at the bottom.
2. **Report proposed edits to Kylor.** Write a numbered list. For each item: what to change, why
   (with a file and line, or a measured count), and what happens if we don't. Mark each one
   Confirmed, Inferred or Not accessible. Kylor approves or rejects each item. Make no edits before
   that.
3. **Make the approved changes.** Edit the repo and the brief. Rerun the test set after any change
   to `evals/`. Commit to the private repo with a clear message.
4. **Explain where we go from here.** Give the next steps in order, each ending in a file or a
   decision, and write the prompt for each step that needs another session. Then stay on as lead:
   when Kylor pastes results from other sessions, fold them into the brief, say what changed, write
   the next prompt, and flag drift or scope creep.

## Where everything is

| What | Where |
| --- | --- |
| All built work | Private repo github.com/kylor-johnson/supercat-data-ops, folder `agents/data_ops/` (clone at `~/repos/supercat-data-ops`). Start with `agents/data_ops/README.md`. |
| Brief: the current-state document, with history only in Appendix A | https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR |
| Execution plan v2: steps in order, prompts, decisions with defaults | https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV |
| Theme ranking: 25 themes scored with RICE, plus a destination section | https://claude.ai/artifact/AN9YZhCUW1ipnpx4pRRJBa |
| Stage 1 understanding check: 12 claims re-verified, 3 corrected | https://claude.ai/artifact/XJLjA1S1xqK39aiQqpPvWp |
| Status memo for the CEO, and a one-screen concept mockup | https://claude.ai/artifact/XFTtWcGtdRDRW1BhK73AC7 and https://claude.ai/artifact/Ffa37B6Tv3UWcDNc5rBTN9; local copy `plan/ORDER_LANDING_MEMO.md` |
| The original handoff, for history only | `~/Downloads/2026-10-26__data-ops-fresh-orchestrator-handoff.md` |
| Real org names, org ids, raw rows, ticket details | `~/scratch/dataops/private/` (never in the repo; read it only to check a fixture) |
| Active customers (the source for any sample or fixture) | supercat-4.0 `ttfv/active_orgs.csv` on main (93 orgs at `ca5e93e`), plus the recent go-lives in `~/scratch/dataops/private/MAL_EXCEPTIONS.md`, which the list lacks |
| Code references | agent-factory `762c84c` (`agents/sales_assistant/` is the template), supercat_server `69181e6` on `master`. Clone fresh and shallow; the local `~/scratch/dataops/agent-factory` checkout is stale (`9ebc09c`). |

Read the Claude Docs with the Claude Docs read tool, never a web fetch.

## What has been done (L0, the foundation)

| Step | Result | Where |
| --- | --- | --- |
| Job definition and contract | Written, with Felix's contract as the model; 17 open questions inside | `OVERVIEW.md`, `CONTRACT.md` |
| Two production counts (read-only) | 226 of 260 non-sandbox orgs run the legacy product importer; 102 of 106 ordering orgs have more than one visible price level | Plan v2, section "What L0 adds" |
| Fixtures from active customers | 8 cases built (DO-01, 02, 04, 06, 10, 11, 13 as pairs, plus DO-12-not-live); 5 NOT CHECKED, because no table holds the fact (DO-03, 05, 07, 08, 09) | `evals/fixtures/README.md` |
| Test set | v0.5: PASS 45/45, exit 0; 15 pass cases and 30 trip cases (wrong answers that must be caught) | `evals/golden_set.json`, `evals/RESULT_v0.5.md` |
| Baseline | Existing warnings caught 2 of 7 failures before the customer noticed | `evals/BASELINE.md` |
| Release record | `data-ops-v0` validates; pins both repos and 24 files; every runtime layer not_implemented | `releases/` |
| Memo and mockup | Done (see the table above) | `plan/` |

Findings made along the way (the detail is in the brief):
- Failed ERP pushes are never retried. An export that throws an exception never sends an error
  email.
- An import error email already exists for every import with errors. Alert 2's added value is the
  24-hour "no recovery" follow-up.
- **Possible duplicate orders.** At least 15 active orgs have orders that repeat an earlier order's
  id more than 30 days later. In one org, 479 of 483 had both copies sent to the ERP. Unconfirmed.
- One fixture org has a visible price level with no prices, which 8 customers default to.
- One fixture org has no ERP and order email with no recipient, with 994 orders in 180 days.
- One active org carries five fixtures, so the rules must be checked on a second, unlike org.

## Changed since the brief was written: Kylor's standing instructions

- **No permission framing.** Do not write asks, approvals or sign-off steps for Kjael, Kevin or Brent.
  They get short, strong updates and give feedback. We ask only for access we cannot get ourselves
  or a fact the code and Postgres cannot answer. Company repos are read-only; nothing is pushed to them.
- **No timelines.** No dates, deadlines or "by Friday" targets. Give order and dependencies only.
- **Light process.** No sign-off ceremonies or extra documents beyond what the work needs to ship.
- **Fixtures come only from active customers** (the list above). An org not on the list can only be
  a NOT CHECKED or decline example.
- **No client names** in anything committed or shared. Fixtures use F-codes.
- **Full prompts.** When Kylor needs to run something, give the complete prompt and say exactly
  where it goes ("open a new Claude Code session and paste this"). Never send a partial edit to a
  prompt.
- **Plain words, verdict first.** Label claims Confirmed, Inferred or Not accessible, with a file and
  line or a URL.

## Hard rules

- Read-only on company repos (agent-factory, supercat_server). Write and commit only to the private
  repo `supercat-data-ops`. Never push to agent-factory or supercat_server.
- Database: only `mcp__supercat-postgres-vpn__execute_sql`, SELECT only, each query under 30
  seconds, with a LIMIT and a date window. No org names in output you write. If the MCP hangs, use
  `MCP_PROTOCOL_NEGOTIATION=legacy` and do not retry blind. Tell Kylor before running more than a
  handful of queries.
- State the time and cost, and get Kylor's OK, before running more than one subagent.
- Never commit `~/scratch/dataops/private/`. Before every commit, check the files against the
  active-customer names and shortnames.

## Concerns the previous orchestrator already has (read these only after your own pass)

1. **The third alert may be the weakest choice.** Order email with no recipient reaches the most
   orgs and is measured (17 of 106), but it is a setting check. Once fixed, it never fires again,
   and it sits closer to a go-live config check than to "did the data land". Kylor flagged the same
   worry. A candidate replacement is "imported prices did not land" (DO-13): it is data landing, it
   builds on the onboarding work, and the price-level reach is wide (102 of 106). It is measured in
   only one org, though. Weigh it on evidence. Keeping order email as a go-live check inside the
   internal lane is an option.
2. **The first wedge leans towards order plumbing**, because the research board asked about order
   landing. "Getting a customer's data onto the platform" (catalog, prices, the onboarding work) has
   no customer-facing alert yet. Check whether the layered path still reaches it, or whether it has
   quietly dropped out.
3. **The tests check alert wording with word lists.** A wrong answer phrased differently would pass.
   The plan relies on L1 turning alerts into fixed sentence templates; confirm that L1 says so.
4. **Several engineering questions block alert accuracy:** "must be Confirmed" refusals (D16), why
   226 orgs run the legacy importer, the possible duplicates, and who owns the Rails work (Brent or
   Kevin). Try the code and Postgres first; ask the Rails owner only what they cannot answer.
5. **The memo and the mockup have no next use defined.** Decide whether the mockup becomes the L2
   spec's reference screen. If neither serves the work, say so.
