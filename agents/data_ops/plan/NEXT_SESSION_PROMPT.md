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
2. Read `CHARTER.md` (the principles; every check answers to it), `CONTEXT.md` (every source, which documents are current, which source wins on a conflict) and `FOUNDATION.md`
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

**The task note (rewritten 2026-11-04 by the orchestrator, after the foundation merge `91eba8b`): the audit. No new
check.**

Kylor, 2026-11-04: before new checks resume, audit everything built so far against the new top layers, so there is no
disconnect between the work done and the work ahead. "Foundation" has meant three things. From now on:
- **charter** = the principles (`CHARTER.md`);
- **position** = where the agent sits in SuperCat's strategy, the agent factory and Felix (today's `FOUNDATION.md`);
- **harness** = the shared plumbing (`rules/facts.py`, `claim_check.py`, `load_ledger.py`, `checks/*/check.yml`, the
  golden set, the release record).

Products (the wipe guard's next step) waits until the audit's fixes are chosen.

Work on branch `do/audit`, in a worktree if another session is in the folder. The reviewer merges after the stamp.

**Part A, the charter (Stop 1 is here):** today's `CHARTER.md` was written bottom-up from our own docs, so it
inherits their blind spots. Redraft it in CONTEXT.md's order of authority:
- Kylor's calls first (quoted in the handoff and the POV);
- then what live reads and server code proved (`IMPORT_BEHAVIOR.md`, the reads in the handoff);
- then engineering's Confluence pages;
- the CEO System pages only for which accounts matter, never for what is true;
- the blueprint only for direction (the internal name; no agent name or Operations promise to clients).

The draft must answer, in plain words, on one page:
- the job: every import event in both directions (errors, warnings, refused rows and files, partial loads, feeds that
  stopped, orders that didn't land, pictures that failed), each change judged for intent (a client removing
  discontinued products is normal; an accidental wipe is not);
- the results (every load accounted for: what landed, what didn't and why, and whether a change looks intended; the
  client hears before reps notice; support doesn't dig), each with one simple sign it is working;
- where this is going, in three stages: today, watch and explain every load (read-only); next, diagnose and propose
  the fix; later (Kylor's north star), the agent runs the client's integration itself (read the ERP, map to eCat
  format, load), replacing hand-built pipelines and third-party integrators. "Not yet": fixing orgs, building
  integrations, onboarding projects. Rep advice stays Felix's;
- what must be true before any output goes out without Kylor reading it (until then every client card goes
  through Kylor);
- the voice rules and the Never list.

Parked (Kylor, Stop 1, 2026-11-04): who pays for this agent, pricing, and whether the client-admin monitor is something to sell.
Nothing is built or sold yet; do not frame the charter commercially.

Every principle cites its source. Mark anything you inferred as Inferred.

**Stop 1:** put the draft in a private page (`reports/charter_draft_2026-11-04.html`) beside today's charter, with
the differences marked. Write 5 lines for Kylor. **Nothing else starts until he approves the charter.**

**Part B, after the charter is approved (all read-only except the mechanical commits named):**
1. **Every built check against the charter** (`checks/*/`): for each, give
   - which result it serves;
   - whether the read is real and current;
   - the so-what;
   - whether the client can act;
   - whether it is still worth having.
   Verdict per check: keep, fix (say what), or retire. Include the parked DO-10 and BC-DO-10.
2. **Every claim about how SuperCat behaves, against `IMPORT_BEHAVIOR.md`:** check the contracts, `templates.json`,
   `RULES.md`, the POV, `CONTRACT.md`/`OVERVIEW.md`, Kylor's memory notes
   (`~/.claude/projects/-Users-kylorjohnson/memory/`, `dataops-*` and the import notes), and **the ecat-\* Claude Code
   skills** (`~/.claude/skills/ecat-*`, especially `ecat-images-ftp`, `ecat-customers-build`, `ecat-core-files`,
   `ecat-postgres-audit`, `ecat-pricing-levels`). List every conflict with the side the server code supports. Do not
   edit the skills or the memory notes; list the fixes for Kylor.
3. **The handoff's "For the audit" list**, each with a recommendation:
   - the CEO-page signals for F28, F22 and F15;
   - the lines the file reader skips with only a warning;
   - F51's products load refused whole on Nov 4 (reviewer, ledger read);
   - vague fact names ("now", "case", "value", "n");
   - moving the nine untyped checks onto typed facts, sized per check.
4. **Sources to verify the north star.** Read at Stop 1 (2026-11-04, Kylor's ask): the Fathom summaries for F22's
   integration calls (Sep 22 to Oct 30), F14's integrator call (Oct 15), F32's go-live (Oct 13), F21's check-in
   (Sep 21) and F56's data check-in (Sep 18), and the HelpScout tickets for those orgs since Aug 1. Still to read:
   - supercat_server: the NetSuite exporter engineering built for F22 (what it reads, maps and pushes; how a failure
     shows);
   - Fathom transcripts, not only summaries, for F22's calls of Oct 22, 26, 29 and 30;
   - supercat_server and the CronJob runbook: the ERP pulls SuperCat runs for F21, F32, F55 and F56 (F55 has no call or
     ticket under its shortname yet);
   - F21: whether the daily inventory email in the support inbox is part of the feed (marked spam since Oct 30);
   - import history: which clients send files from pipelines they built and maintain themselves.
5. **Loose ends:**
   - Kyla's pending reads (three-card and pictures pages);
   - the POV's three open decisions (list them; don't re-ask);
   - the order of work after the gap ranking (scheduling blocks 10 checks, the alert channel 7), tested against the
     new charter.
6. **Mechanical commits (allowed, one each):**
   - move the history docs `CONTEXT.md` lists into `plan/history/` and fix the links;
   - rename `FOUNDATION.md` to `POSITION.md`, and say "harness" for the plumbing in every current doc;
   - put the read order in `AGENTS.md`, `CONTEXT.md` and this file's Start step 2 as charter, position, import
     behavior, handoff, POV;
   - remove staff names from current docs (`FOUNDATION.md` §4 and the POV's decisions table use one; the golden set's
     must-not-contain list is a guard and stays);
   - regenerate `reports/foundation_2026-11-04.html` so it shows CR1's reader NOT CHECKED line.
7. **Process:** propose, don't build, a `dataops-session` Claude Code skill that holds the start, stops, branch,
   review and end steps, so sessions stop depending on long pastes. One page: what it holds and where it lives.

**Stop 2:**
- a private page `reports/audit_2026-11-04.html`: one ranked fix list (blast radius first), each fix with its
  evidence, its owner (worker session, Kylor, or engineering) and its size; the per-check verdicts; the conflicts
  table;
- the mechanical commits pushed on `do/audit`, both suites green, the name scan clean;
- a report of 5 lines or fewer.

Kylor picks what gets fixed. The fixes run as their own sessions.

**Reads:** none needed for Part A. For Part B, ask Kylor before any live read. Server code: `git show` at one current
`origin/master` commit, pinned.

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
