# Next session: take over the data ops agent as the Data Health Monitor

Written 2026-11-03 at the end of a long session that drifted. Read this whole file before doing anything. It replaces
the 2026-10-27 prompt (in git history) and `FRESH_AGENT_PROMPT.md`.

You are the lead on SuperCat's data ops agent, repo `~/repos/supercat-data-ops`, folder `agents/data_ops/`. Kylor
Johnson is the only stakeholder. He judges by output.

## What this agent is (settled; do not re-open)

The **Data Health Monitor**: the health of each client's data pipe in both directions, ERP or FTP into eCat and eCat
orders out into the ERP, read-only. The plan is `plan/DATA_HEALTH_POV.md`. Kylor read it on 2026-11-03. Do not
redesign it; follow its order of work. The client cards (card3, wireframe layout) are the output surface and are done
until Kylor or Kyla flag something.

## Start (in this order, every session)

1. `cd ~/repos/supercat-data-ops && git pull --rebase`. Run both tests from the repo root; both must pass:
   `python3 -I agents/data_ops/rules/run_rules.py` and
   `python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json`.
   Expect the totals the handoff's "Current state" names.
2. Read `CONTEXT.md` (every source, which documents are current, which source wins on a conflict) and `FOUNDATION.md`
   (where this agent sits in the strategy of record and the agent factory; what it shares with Felix), then
   `plan/SESSION_HANDOFF.md` (the "Current state" section only), then `plan/DATA_HEALTH_POV.md`.
3. **Read the latest CEO System pages before planning anything.** Get the list from
   `https://ceosystem.supercatsolutions.com/dashboard` (curl works, no login), then fetch the newest of each:
   `support-reality`, `support-ceo-assist`, `onboarding-reality`, `agent-research`, `productengineering-reality`.
   Turn the HTML into text and read the parts that touch data, imports, integrations, ERP, orders and catalog. Save
   copies to `~/scratch/dataops/review/`. Say in one line what changed since the Oct 28–30 editions the POV used.
4. On the Mac mini, read the private addendum `~/scratch/dataops/private/HANDOFF_ADDENDUM_2026-11-03.md` (real names,
   reads, page paths). If it is missing, you are on another machine: work only from the repo and say so.

## The task

Do the item the handoff's "Current state" names as next. If it names none, do the next item in the POV's order of
work. Build it the way PX1 and OW1 were built:
- real read, then fixtures, then golden cases, then the rule, then the templates and banned phrases;
- support only unless there is a so-what for the client.

**The task note (rewritten 2026-11-04 by the orchestrator): the foundation session. No new check.**

Kylor, 2026-11-04: "yes go" on pausing new checks for one session that puts the shared foundation under every check,
taken from Felix's merged code. This session replaces the usual "build one check" task. The wipe guard's next step
(products) waits until this is stamped.

**Why (Verified):**
- Six checks each write their own read of the import log (`a2`, `bc_do_05`, `bc_do_08`, `bc_do_09`, `bc_do_11`,
  `rv1`). OW1's cut-text error came from exactly that hand-built read.
- CR1's page passed 190/190 and still shipped three slips a typed-fact check catches:
  - loads and customers mixed in one sentence ("259 customers loads", support note);
  - "0 percent of those sent" beside "1 customer";
  - the Oct 26 replay quoting the Nov 3 count ("3,839 customers").
- Felix (the sales agent) merged a typed fact, a claim checker and per-skill files on 2026-11-03. Using the same shapes
  while we have about 10 checks is cheap. Changing later is the unwind risk in `FOUNDATION.md` §5.

**Read before Stop 1 (fetch, `git show` only; never change these trees):**
- supercat_server branch **`felix/local`** (Felix moved here; `spike/ecat-web` is stale since Oct 27), pin the commit
  you read (orchestrator read `bc649401d`):
  - `app/services/rep_assistant/facts/fact.rb`, `registry.rb`;
  - `app/services/rep_assistant/claims/checker.rb`, `slot_policy.rb`, `rules/*.rb` (start with
    `cause_requires_fact.rb`, `no_bare_numbers.rb`);
  - `config/rep_assistant/CHARTER.md`, `BUYER_TYPES.md`, `skills/prep.yml`, `releases/felix-core-v1-draft.yaml`;
  - `docs/FELIX_BRANCH_AND_PR_WORKFLOW.md`.
- agent-factory `origin/main` (orchestrator read `944c7a34`): `agents/sales_assistant/skills/README.md` (typed
  claims, file format, release contract, skill-to-harness map) and `skills/prep/RUBRIC.md`.
- Private, Mac mini: `~/scratch/dataops/review/felix/` (the 2026-11-04 working doc, skills doc, branch convention).
  They name people: read them, never copy text from them into the repo.

**Take the shapes, not the machinery.** No model loop, Langfuse, prompt serving, five repeats, model judge or slot
streaming: this agent has no model step. Copy only merged, tested code, and pin its commit.

**Build, in this order (one commit per item, each one passing both suites):**
1. **Branch per session** (do this first, on the branch itself): work on `do/foundation`, in a git worktree
   if another session is in the folder. The reviewer merges to `main` after the stamp. Write the rule into this file's
   guardrail 7 and into `REVIEW_PROMPT.md`. The shared files in items 4–6 and the release record belong to the
   orchestrator: later workers propose changes to them, they don't edit them.
2. **`CHARTER.md`** (one page, Felix's charter shape):
   - the job: tell a client's admin whether the data they sent landed, and what to do;
   - the two results: the client fixes a problem before reps notice; support finds it without digging;
   - who reads what: client card, support note, private page;
   - three steps for any finding: do we have the read; is there a so-what for the client; can the client act, or is
     it support only;
   - Never: guess a cause, "in your account", name the agent, promise Operations features;
   - how it sounds: verdict first, plain words.
   Build it from `CONTRACT.md`, `OVERVIEW.md`, the POV and Kylor's quoted calls. Point to them; don't restate them.
3. **`IMPORT_BEHAVIOR.md`** (the "context file around SuperCat", Felix's `BUYER_TYPES.md` role). Cover one feed per row:
   customers, products, inventory, pictures, prices, portal orders and invoices. For each, give:
   - full replace or delta, and any setting that changes it;
   - what refuses one row and what refuses the whole file;
   - where it is logged;
   - the trap;
   - the server file and commit that prove it.
   Sources: the contracts, the handoff, Kylor's memory notes (`portal-imports-full-replace`,
   `inventory-load-is-full-replace`, `dataops-pictures-import-failures-only`), each re-checked with `git show` at
   one current `origin/master` commit. A row you couldn't verify says NOT CHECKED. For SuperCat background, point to the
   `supercat-foundation` skill; don't copy it.
4. **`rules/facts.py`**: Felix's `Fact` fields exactly (id, value, subject_kind, subject_name, metric, scope, period,
   source).
   - Our own allowed values:
     - subjects: org, feed, load, customer, item, order;
     - sources: import_log, live_table, audit_log, server_code, ticket.
   - `period` always carries the as-of.
   - A registry that refuses a duplicate id and an unknown subject or source.
   - Same field names as Felix, so a later Rails port is a mapping, not a rewrite.
5. **`rules/claim_check.py`**: deterministic rules over every card and support note. Port these from Felix's
   `claims/rules/`:
   - fact ids resolve;
   - the sentence's subject matches its cited facts;
   - no bare numbers (every digit comes from a fact; years and cited codes excepted);
   - one as-of per card;
   - a cause needs a fact;
   - status words from a fixed list.
   - A failing card part is dropped and counted in the run record. A card that drops its headline is a failure,
     never a pass (Felix's Nov 4 smoke dropped most of Prep and still "passed" its narrow check).
   - `banned_claims.json` stays; it becomes one rule among these.
6. **`rules/load_ledger.py`**: one shared read of the import log.
   - One row per org, feed and load: when, kind, rows refused, fatal, warnings, block length.
   - Counted server-side, never from `left()` text.
   - Under the usual limits (SELECT only, one org, a date window, a LIMIT, under 30 s), with "LIMIT hit" recorded
     as a gap.
   - Move the six checks onto it one at a time, outputs unchanged (golden set diff empty), except CR1 (item 8).
   - This is the start of POV item 5, the per-integration health record.
7. **One folder per check**, `checks/BC-DO-xx/`: `contract.md` (moved from `BEHAVIOR_CONTRACTS.md`, which becomes an
   index) and `check.yml` in the shape of Felix's `skills/prep.yml`. The `check.yml` lists:
   - rule id and version;
   - the facts it may cite;
   - the card parts;
   - the claim rules it runs;
   - the cases it owns;
   - the server commit it depends on;
   - what it needs from the shared foundation, each marked blocking or boost.
   Move all built checks. Templates stay in `templates.json` unless moving them is trivial.
8. **CR1 on the foundation**, with its three slips fixed (above). Mixed units are fixed on the v0.2 client card but
   remain in the support note. Each slip gets a trip case beside its opposite (a correct sentence that must still pass).
9. **Records:**
   - `releases/build_record.py` pins each check's server commit and lists what is not built (schedule, alert
     channel, anything left from items 4–8);
   - `FOUNDATION.md` and `CONTEXT.md`: Felix is on `felix/local`; a "take vs skip" table; the drop-is-a-failure
     lesson;
   - the POV's order of work ranked by how many checks each shared gap blocks (from the `check.yml` files).
10. **The grading rubric**: five lines for Kylor and Kyla, printed on each private page and recorded with the run, scored
   apart from the tests. The five: would the client act; is the so-what right; is anything wrong; would you send it;
   what would you change.

**Stop 1 (no code yet):** in 10 lines or fewer, say:
- what you read and the commits;
- the fact schema (fields and allowed values);
- the rule list, with which Felix rule each comes from;
- the `check.yml` fields;
- the ledger's columns and its one SQL shape;
- what you will not take, and why.
No reads past schema lookups before Stop 1. Ask Kylor before any live read.

**Stop 2:**
- both suites pass, with the new claim check running over every golden case;
- the count of card parts it drops on today's cases (expect the three CR1 slips; anything else is a finding to show,
  not to silence);
- the name scan is clean, and the branch is pushed, not merged;
- a private page `reports/foundation_2026-11-04.html` with:
  - before and after for CR1;
  - the shared-gap ranking;
  - the rubric.
Then a fresh reviewer runs `REVIEW_PROMPT.md` and merges if it stamps.

**Guardrails for this session:** no new check, no wording rounds on cards, no test or version bump that doesn't come
from items 1–10. If a Felix shape doesn't fit a no-model agent, say so in one line and skip it.

## Stops (where you stop and wait for Kylor)

1. **Stop 1, after the first read.** Answer in plain words what the read shows, before building anything. 5 lines at
   most.
2. **Stop 2, the check is built.** You have:
   - the private page for Kylor, open in Chrome;
   - both suites passing, the name scan clean, pushed;
   - a 5-line report: what it flags, the real cases and the counterexample, reads used, tests, the commit, the page path.

   Then wait. Kylor may have a fresh reviewer session check your work with `plan/REVIEW_PROMPT.md`. Apply what comes
   back from either of them.
3. **End of session** (after the stamp, or when Kylor says stop):
   - update the handoff's "Current state";
   - rewrite this file's "The task" note for the next item;
   - commit, push, and say so.

   A session builds one check. Start the next check in a fresh session, so no session runs long enough to drift.

## Guardrails (from this session's drift)

1. **No guessing on priorities.** Every new check names the account and ticket (or CEO page) it serves and its blast
   radius. If you can't name them, don't build it.
2. **No wording rounds** on the cards without a new signal from Kylor or Kyla.
3. **Cross-check every "all good"** against the CEO pages before calling a case silent. (F22 was called silent while
   Onboarding Reality said 24 orders were held; they had been released, but nobody checked.)
4. **One question at a time** to Kylor, recommendation first, and only for decisions that are his. Three are open in
   the POV (ERP read access, alert channel, who verifies F22's NetSuite export). Don't re-ask them; wait for his answer.
5. **Reads:** SELECT only, under 30 s, a LIMIT, a date window, one org per query. Tell Kylor before running more than
   5. A correlated query over thousands of rows times out: pull the lists and match in Python.
6. **No new check until the last one is shown to Kylor** on a private page and he has read it.
7. **One branch per session; one working tree, more than one session.** Every session works on its own branch
   (`do/<item>`, e.g. `do/foundation`), never on `main`. If another session or a reviewer is in the repo folder, use a
   git worktree beside it (`git worktree add -b do/<item> ../supercat-data-ops-<item> main`). Push the branch; the
   reviewer merges it to `main` only after a STAMP. Before committing, run `git status`. Stage files by explicit path,
   never `git add -A`. Commit only your own changes. The shared foundation files (`rules/facts.py`,
   `rules/claim_check.py`, `rules/load_ledger.py`) and the release record belong to the orchestrator: a worker
   building a check proposes changes to them in its report and doesn't edit them.
8. **Updates to Kylor:** verdict first, plain words, 5 lines or fewer plus the page when he asks for brevity. Real
   client names in chat and private pages only.

## Standing rules (unchanged; the full list is in SESSION_HANDOFF.md)

- No client, org or people's names in the repo: pseudonyms (F-codes; key private). Run
  `python3 -I agents/data_ops/evals/extract/name_scan.py $(git diff --cached --name-only)` and grep the staged diff by
  hand before every commit. Item numbers in fixtures go through the private-key substitution (`px1_fixtures.py`).
- Read-only everywhere else. Company repos: fetch and `git show` only.
- No fixes on live orgs, no client contact, nothing outward (Slack, email, Jira) without Kylor's yes.
- Golden set: write it with `json.dumps(d, indent=2, ensure_ascii=False)+"\n"`. Keep a history copy. Regenerate the
  release record with `releases/build_record.py`, never by hand.
- Pages for Kylor: local HTML under `~/scratch/dataops/private/reports/`, opened with `open -a "Google Chrome"`.
  **Never published** with the Artifact tool, never committed.
- Commit and push only to this repo; update `plan/SESSION_HANDOFF.md` after every push.
- Never read or print a secret. ERP diagnostics that use stored credentials are engineering's to run, not ours.
