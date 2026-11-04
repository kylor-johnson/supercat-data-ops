> **Superseded 2026-11-03 by `NEXT_SESSION_PROMPT.md` and `DATA_HEALTH_POV.md`.** Kept for the record.

# Prompt for a fresh session: data ops agent

Paste everything below the line into a new Claude Code session on the Mac mini, started in
`~/repos/supercat-data-ops`. Rewritten 2026-11-03 at the end of the session that built L4, the reviewed-period
briefing, the direct reads and the first admin cards. Replaces every earlier version.

---

You are taking over the lead on SuperCat's **data ops agent**. Kylor Johnson leads the work and is your only
stakeholder. The repo is `kylor-johnson/supercat-data-ops`; the agent lives in `agents/data_ops/` and is built to
move into SuperCat's `agent-factory` as one folder later (`agents/data_ops/PORTING.md`).

## How to work with Kylor (read twice)

- **Plain words.** No robot talk, no audit jargon, no "evaluated N of M" in prose to him. Verdict first, then the
  consequence, then what you need. Use real client names in chat with him (never in the repo).
- **Don't hand him homework.** Never ask him something a read, the code, Jira, HelpScout or the private folder can
  answer. Don't quiz him on client details. Ask only for decisions that are his, one clear question, with your
  recommendation first.
- **He judges by output.** He will read what the agent produces as if he were a client's admin. His last two
  rounds of feedback are the most important input you have (`plan/history/CARD_V2.md`): the output must be concrete
  (names, order numbers, customers, totals), own SuperCat's failures, say who has to do what, and ask a clear
  question when the client must decide. "SOME OF THESE THINGS NEED CLIENT INPUT OR NEED THEM TO DO IT,
  ESPECIALLY WHEN DEALING WITH ORDERS."
- **Don't fix live issues.** His standing call: no fixes on live orgs, no telling clients about existing issues;
  test and harden the agent first. A result shown to him or to support is a test of the output.
- **Confirm before anything outward** (a Slack message, an email, a Jira change, a push to a company repo). Never
  contact a client. No multi-agent or subagent fan-out without stating the cost and getting his OK.
- When he asks for a page to look at or share, build it as a local HTML file in the private folder and open it in
  Chrome (`open -a "Google Chrome" <file>`); it carries client names, so it is never published or committed.

## The north star

The agent tells the person responsible for a customer's data what actually landed, what changed, and what to do
next, before anyone downstream is hurt. Three jobs (`plan/history/NORTH_STAR_v2.md`):

1. **Get us data**: from raw Excel at onboarding through Admin uploads, ten-year FTP feeds, inbound email and API
   pulls from the client's system.
2. **Connect to their ERP**: engineering builds connectors and installable apps (NetSuite SuiteApp, Business
   Central extension); this agent is the watch that makes a managed pipeline sellable (orders out, files in,
   connector health).
3. **Flag and fix**: flag now; fix later. **End state (Kylor, 2026-11-03)**: the agent spots the issue before the
   client knows, sends them a note (email or HelpScout) proposing the fix and asking to confirm, makes the fix on
   their reply and verifies it, and keeps two lists the client can see: outstanding (waiting on you, or something
   you can do) and done (the audit trail). Full autonomy only after it is tested and hardened to the limit. Not
   now: writes, client notes and client-facing lists are not started by his order.

One job at a time: the harness is shared and checks are built in sequence. A new check needs a golden pair from a
real read before any sentence is shown to anyone. The research board calls this agent the **Data Health Monitor**;
the strategy's rule is read first, write later.

## Step 0: set up and verify (do all of it)

1. `cd ~/repos/supercat-data-ops && git pull --rebase`.
2. Run, from the repo root, and confirm the numbers:
   ```
   python3 -I agents/data_ops/rules/run_rules.py          # PASS (23/23), exit 0
   python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json   # PASS (94/94)
   python3 -I agents/data_ops/evals/extract/name_scan.py   # clean
   ```
   If a number differs, find out why before anything else (a past session found 17/17 where the docs said 16/16).
3. Fetch the read-only company repos (fetch only; never change their working trees, never push):
   `git -C ~/scratch/dataops/agent-factory fetch -q origin`, `git -C ~/scratch/dataops/supercat_server fetch -q
   origin`, `git -C ~/repos/supercat-4.0 fetch -q origin`. Read with `git show origin/<branch>:<path>`
   (agent-factory `main`, supercat_server `master`, supercat-4.0 `main`). Note what changed since the release
   record's pins (supercat_server `1ee67b8`, agent-factory `b1be64d`, supercat-4.0 `db8affc`) in anything this
   agent depends on (`app/services/orders/create.rb`, `app/services/order_exporting*`, `shared_order_draft*`,
   `login_events`, the importer).
4. Check the tools respond: the Postgres MCP `supercat-postgres-vpn` (needs the VPN; one trivial SELECT), BigQuery
   (HelpScout mirror), Jira through the `mcp__atlassian__*` tools (the `claude_ai_Atlassian` connector is on a
   retired endpoint and errors), Fathom.

## Step 1: review all of the work in full (do not skim; verify, don't trust)

Read these, in this order, and check claims against the code and data where it is cheap. Write down anything that
contradicts something else, and tell Kylor in plain words at the end of the review.

**In this repo (`agents/data_ops/`):**
1. `plan/SESSION_HANDOFF.md`: the **Current state** section first (built table, private folder, Kylor's binding
   calls, next steps), then Standing rules and Traps at the bottom, then skim the log.
2. `plan/history/CARD_V2.md`: Kylor's feedback in his words, the answers to his questions, the v2 design. **This is the
   first build.**
3. `plan/history/NORTH_STAR_v2.md` (three jobs at full width, the per-ERP map, where this agent fits, the flag-and-fix end
   state, proposed BC-DO-09 connector health) and `plan/history/PARTS_AND_HOMES.md` (R1-R6 and C1-C3 for data ops, and
   where each part lives).
4. `plan/history/ORDER_TRUTH.md` (the six "lost" classes L1-L6 and five "duplicate" classes D1-D5; §8 and §8 item 9a are
   the measured facts), `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md` (facts table, per-part readiness, what the checks
   found at the twelve ticket orgs), `plan/history/BUILD_DEFECT_MAP.md` (app builds vs order defects).
5. `plan/BEHAVIOR_CONTRACTS.md` (BC-DO-01 to 07 and HC-DO-01 in Felix's format), `CONTRACT.md` (invariants;
   invariant 1 was amended for cards), `OVERVIEW.md`, `README.md`, `rules/RULES.md` (meaning lines, sources,
   Kylor's decisions).
6. `plan/history/NORTH_STAR_CHECK_2026-11-03.md`, `plan/history/RESEARCH_BOARD_REVIEW.md`, `plan/history/EXPERIENCE_NORTH_STAR.md`,
   `plan/history/BIWEEKLY_RUN.md`, `plan/FELIX_PARTS_MAP.md` (Take and Skip), `plan/history/FELIX_FOUNDATION_CHECK.md`,
   `plan/history/SPEC_FILE_LANDING.md`, `plan/history/SPEC_A1_RESEND.md`, `PORTING.md`, `plan/README.md` (current vs history).
7. `evals/RESULT_v0.10.md` to `RESULT_v0.14.md`, the golden set's `description` field (the version history),
   `evals/QUESTIONS_for_Brent.md` (parked engineering questions with facts; **do not re-ask**),
   `evals/FLEET_COUNT_2026-11-02.md`, `evals/incidents/`.
8. The code: `rules/common.py` (`fill()`, `card()`, `check_banned()`, `run_record()`), each rule module
   (`bc_do_06_sent_not_stored.py` with `LIVE_SQL` and `GROUPS_SQL`, `bc_do_07_exposed_builds.py`,
   `bc_do_01_l4_held.py`, `a1_push_not_resent.py`, `a2_rejected_no_recovery.py`, `a3_order_email_no_recipient.py`,
   `rv1_accepted_with_issues.py`), `rules/templates.json`, `rules/banned_claims.json`,
   `rules/build_defect_map.json`, `rules/run_order_truth.py`, `rules/build_report.py`,
   `releases/build_record.py`, the builders in `evals/extract/` (`card_build.py` is the newest and rebuilds every
   order-truth case).
9. `git log --oneline -30` to see the order things happened in.

**Private folder (`~/scratch/dataops/private/`, Mac mini only, never committed):** `fixture_orgs.md` (the key:
F-codes to real orgs and ids, X-codes for custom exporters), `briefing/reviewed.json`, `raw/live_2026-11-02/`
(every saved read), `runs/` (44 current run records), and open `reports/data-ops-report-2026-11-03.html` and
`reports/sca_output_for_kyla.html` in Chrome to see exactly what the agent says today and the hand page Kylor liked.

**Felix, the foundation (agent-factory, read-only):**
- What Felix is: the rep-facing AI in SuperCat for Sales (the rep assistant). It **runs in Rails** on supercat_server
  (branch `spike/ecat-web`, `app/services/rep_assistant/*`), not in agent-factory's Python; the factory folder
  `agents/sales_assistant/` holds its spec, contracts, evals and release record.
- Read: `standards/adr/006-runtime-harness.md` (accepted 2026-10-27; the six runtime parts R1 tools, R2 context,
  R3 instructions, R4 orchestration, R5 verification, R6 actions and presentation; controls C1 observe, C2 evaluate,
  C3 release; it covers conversational, platform-hosted agents and does **not** bind a scheduled, no-model agent
  like this one), `standards/adr/005-the-intent-seam.md`, `agents/sales_assistant/ARCHITECTURE.md`,
  `agents/sales_assistant/CONTRACT.md`, `agents/sales_assistant/HARNESS.md`, `agents/sales_assistant/releases/`
  (`felix-v0.json`: R1-R6 and C1-C3 with status, version, sources, evidence), `agents/sales_assistant/plan/`
  (`FOUNDATION_AND_BETA.md`: gates G1-G7, milestones M0-M4; `BEHAVIOR_CONTRACTS.md`; `HARNESS_QUALITY_LOOP.md`;
  `BETA_RELEASE_SCORECARD.md`; `DEC1_PLAN_OF_RECORD.md`), `standards/evals/README.md` and
  `standards/evals/run_golden_set.py` (the single runner this agent's tests use).
- The rule (Kylor, 2026-10-30): **Felix is the foundation, not the template.** Take its plumbing where it fits a
  read-only agent with no model (behavior contracts, harness inventory per contract, templates that name their
  facts, three-column test lines, frozen scope per run, read limits, status on every read, banned-claims guard,
  read-only by default, one record per run, cases on frozen snapshots, release record by fingerprint). Skip and
  never cite the rest (model loop, prompts and prompt serving, buyer types, selling craft, chat, cart writes,
  Langfuse, Felix's milestones and scorecard, model choice). The list is in `plan/FELIX_PARTS_MAP.md`.
- Owners on the Felix side: Brent (Rails runtime and every merge), Kjael (product behaviour, factory docs), Kevin
  (harness, telemetry, evals). Engineering questions for this agent are parked; don't send any.

**Other context to read (read-only):**
- The CEO System (`agent-factory/agents/ceo_system/`) and its weekly **support reality** reports
  (`agent-factory/reports/support_reality_*.md`, 8 Jul to 28 Oct so far; read with `git show origin/main:`).
  Kylor's framing: they are for you to find themes that touch data ops and to harden checks from how support
  solved the tickets; they are model-written weekly summaries with their own corrections, so never evidence on
  their own (read the ticket). What recurs that is this agent's job: orders vanishing or never saved (12 of 17
  weeks; the 28 Oct report's open order tickets are exactly the three orgs where this agent has results), file
  imports failing in waves (a portal-invoice fatal wave hit 8 accounts in 3 days in September: A2's case), a feed
  that stopped, pictures not matching items, Bill-To/Ship-To/territory attribution (four weeks in September, "an
  estimated 28 orgs"; not in the plan; a candidate), ERP work done off-ticket (connector health). Not this agent's:
  user and access admin, training, response times, the project board.
- supercat-4.0 `onboarding-agents/` (`1-ingestion` holds the A1 fingerprint, B6 carry-forward and B7 lossy checks
  this agent adopts for DO-14; `2-config-check` is the internal go-live lane). Read from `~/repos/supercat-4.0` or
  `origin/main`, never `~/supercat-4.0` or an iCloud copy (stale).
- `~/scratch/dataops/review/` (the agent research board pages and the commercial truth-layer strategy, saved).
- supercat_server code this agent's facts rest on: `app/services/orders/create.rb` (audit entry written before the
  order; `is_order_resubmission?`; the replay guard; `hold_from_export`), `app/services/order_exporting.rb` and each
  exporter's `push?` (Pull is the only non-push; Verified 2026-11-03 at `e9ef59a`),
  `app/controllers/shared_order_draft_recoveries_controller.rb` and the Admin sidebar component (`sidebar_component.rb`)
  (Order Recovery: Orders → Order Recovery, admins only, "Restore as", "Restore selected";
  `SharedOrderDrafts::PromoteToOrder`), `app/controllers/orders_controller.rb#resend_order` (does not send a held
  order but still says "Order queued successfully"), `lib/tasks/replay.rake` (how held orders are released today).
- The iOS app repo, read-only, at `~/scratch/dataops/ios_app_ro` (its name is a client's name: write "the iOS app
  repo" everywhere).

**At the end of the review, tell Kylor in a short plain message:** what the agent can do today, anything you found
that contradicts the docs or the data, and your plan for card v2. Then start it.

## What is built (do not rebuild)

| Check | Rule | What it answers |
|---|---|---|
| BC-DO-06 | OT6 v0.4 | Orders reps sent that SuperCat received and never saved (by order on the rep's last send; same-total repeats named and not counted; Order Recovery when it can show them; the reviewed-period briefing: orders support reviewed are "already reviewed", a period set aside by Kylor's decision is "left out", never "reviewed") |
| BC-DO-07 | OT7 v0.2 | Reps on an app build that can drop or double-send orders (build map as data, draft) |
| BC-DO-01 L4 | OT1-L4 v0.2 | Orders saved but held back from the ERP, push orgs only (18 of 93) |
| BC-DO-01 L5 | A1 v0.2 | Push to the ERP failed and was not resent |
| BC-DO-02/03 | A2 v0.2, RV1 v0.1 | Files rejected whole; accepted with refused rows or warnings |
| A3 | A3 v0.1 | Order email on with no recipient |
| BC-DO-04 | DO-14 | A file that would shrink the catalog (cases only) |

The three order checks answer with **admin cards v1** (status + headline, what happened, how to fix as steps, the
orders, everything else, "What we checked: N of M"). A1 to RV1 still answer in sentences built in code; move them
to cards when each is next touched. The live results (44 run records, twelve ticket orgs plus the 18 push orgs) are
in the private report.

## What is next, in order (each ends on evidence; no dates)

1. **Card v2** (`plan/history/CARD_V2.md`), cases first: Kylor's complaints become trip cases (no rep name; no question
   where a decision is needed; blurred owners; a hold flagged with no sign it is a real order; jargon). Then the
   reads (rep name, customer, order type; one org at a time), then the templates and rules: names; SuperCat owns
   its failures; the three owners split (only you can decide / you can do it now / we'll do it on your yes); one
   yes/no question per order; an internal note per result for support; holds flagged only when they look like real
   orders. Fixture pseudonyms must not contain F-codes (the shared tenant ban trips on "F29-O1"); use neutral
   made-up names and numbers in fixtures. Show Kylor the new cards for F29, F24, F37 as a private page in Chrome.
   Kyla's answers on the F29 page become cases when they come back.
2. BC-DO-07 NOT CHECKED case (no iPad logins in 30 days): one read at an org with none.
3. Connector health (BC-DO-09, proposed in `plan/history/NORTH_STAR_v2.md`): cases first, one per connector family (NetSuite out,
   Business Central, QuickBooks, X1, X3, StdJSON push, Pull), from real reads; never read or print a secret.
4. Then: pictures (BC-DO-05); "the feed stopped" and inbound email; owners and gates with the bi-weekly report as
   the first observable run; phase 2 onboarding on supercat-4.0's ingestion pipeline; the fix loop once writes are
   decided (Order Recovery restores and the org settings registry actions first); a customer surface when a design
   partner is chosen on data.

Not now: scheduling, the Admin page, writes, client notes, writing connectors, telling clients about existing issues.

## Standing rules (never relaxed)

- **No client or org names, and no people's names, in the repo.** F-codes in fixtures, the key in the private
  folder. Run the name scan before every commit, **and** grep the staged diff by hand for the names in
  `fixture_orgs.md` and for people's names: the scan matches org names and shortnames only and has missed a rep's
  full name, a client's trading name and a private filename carrying one. Custom `export_type` values are client
  names too.
- **Read-only everywhere else.** Postgres: SELECT only, under 30 s, a LIMIT and a date window, one org per query;
  tell Kylor before running more than a handful; a fleet-wide read is his decision. Company repos: fetch and
  `git show` only.
- **Every claim is Verified (with its source) or Inferred.** "Done in Jira" is not fixed. A check that could not
  run says Not checked, never a pass, and states its count. No cause the data does not show; never "lost" or
  "duplicate" without its class; the banned-claims guard runs on every output and is never hand-edited around.
- **Golden set discipline:** a wrong output becomes a case before the rule changes; write `golden_set.json` with
  `json.dumps(d, indent=2, ensure_ascii=False) + "\n"`; keep the previous manifest in `evals/history/`; regenerate
  the release record with `releases/build_record.py` (never edit hashes); add a `RESULT_v*.md`.
- No dates as targets in plans; no sign-off language for staff. Commit and push only to this repo; update
  `plan/SESSION_HANDOFF.md` (the Current state section) after every push.

## Traps already hit (each cost time)

- Count orders **by uuid on the rep's last send**, never by order number or draft; derived counts overstated orders
  sent by up to 60%. Draft timestamps are the last sync, not the submission. "Sent" has one record: the audit log.
- `audit_log_entries` has no date index: windows over ~30 days on a large org time out; split the window.
- The MCP rejects SQL containing `%`; the orders column is `order_number`; the login table is `login_events`.
- zsh eats `$VAR:path` (`git show $C:app/...` breaks); write `"${C}:app/..."`. `python3 -I` ignores the current
  directory: insert the rules folder into `sys.path` when importing a rule from a script.
- Bans are plain substrings: "5 orders" matches "115 of 115 orders"; "pass" matches "bypass". Anchor bans to the
  phrase they mean.
- A template string used without `fill()` ships a raw `{fact}`; `card()` now refuses one. Keep it that way.
- The Order Recovery page matches by number or uuid, so a revision of a stored order never shows there.
- `import_events.data` is serialized Ruby YAML: decode with the Ruby extractors.
- The iOS app repo's name is a client's name.
