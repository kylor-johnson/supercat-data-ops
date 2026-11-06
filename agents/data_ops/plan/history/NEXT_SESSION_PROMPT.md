> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: it framed the agent as the Data Health Monitor and the client cards as the product, which the charter does not. Replaced by `READ_FIRST.md`, `CHARTER.md`, `PATH.md` and `plan/ORCHESTRATOR_PROMPT.md`.**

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
2. `PATH.md` is already loaded (`CLAUDE.md` imports it): the frame for everything below. Run
   `python3 -I agents/data_ops/plan/check_path.py`; if it fails, stop and tell Kylor.
3. Read, in order: `CHARTER.md` (the principles; every check answers to it), `POSITION.md` (where this agent sits in
   the strategy of record, the agent factory and next to Felix), `IMPORT_BEHAVIOR.md` (how each feed lands, proved in
   server code), `plan/SESSION_HANDOFF.md` ("Current state" only), `plan/DATA_HEALTH_POV.md`, then
   `plan/FIX_QUEUE.md` (the fixes in run order). `CONTEXT.md` lists every source and which one wins.
4. **Read the latest CEO System pages before planning anything.** Get the list from
   `https://ceosystem.supercatsolutions.com/dashboard` (curl works, no login), then fetch the newest of each:
   `support-reality`, `support-ceo-assist`, `onboarding-reality`, `agent-research`, `productengineering-reality`.
   Turn the HTML into text and read the parts that touch data, imports, integrations, ERP, orders and catalog. Save
   copies to `~/scratch/dataops/review/`. Say in one line what changed since the Oct 28–30 editions the POV used.
5. Read the private addendum `~/scratch/dataops/private/HANDOFF_ADDENDUM_2026-11-03.md` (real names, reads, page
   paths). The private folder is shared by every Mac through iCloud Drive `dataops/`. If it's missing, this Mac isn't
   set up yet: tell Kylor to run `zsh ~/Library/Mobile\ Documents/com~apple~CloudDocs/dataops/setup_this_mac.sh` once.

## The task

Do the item the handoff's "Current state" names as next. If it names none, do the next item in the POV's order of
work. Build it the way PX1 and OW1 were built:
- real read, then fixtures, then golden cases, then the rule, then the templates and banned phrases;
- support only unless there is a so-what for the client.

**The task note (rewritten 2026-11-04 by the orchestrator, after the audit merge `e712d49`): the importer-docs fix.
No new check, no rule logic.**

**Serves** (`PATH.md` section 4)
- Path step: 0a, the importer reference corrected before the skills doc (step 1), because every skill cites it.
- Skill or job: every check; most directly the inventory overwrite and customers checks, whose card notes change.
- Harness gap: tools and field meanings (Felix R1): the reference that says what each import event means.
- Wedge: 01 product ingestion and normalization; 06 catalog QA and governance.
- Board case or account: F15's two-file inventory overwrite (Product Ingestion's golden set); F21's daily unknown-item warning.


This is row 1 of `plan/FIX_QUEUE.md` (audit fix 10). Kylor's call: it runs first, then "every load accounted for",
then the rest of the queue. The audit's evidence is on the private page `reports/audit_2026-11-04.html`, section 3
(conflicts 1 to 10, with file:line on both sides).

**Why first:** every later fix cites `IMPORT_BEHAVIOR.md`, and one support note states something false today: the
inventory note says rows for unknown items were "skipped", but the server saves them with a warning.

Work on branch `do/importer-docs`, in a worktree (`git worktree add -b do/importer-docs
../supercat-data-ops-importer-docs main`). Server code: `git show` at supercat_server `3b499ac27` only (the commit the
audit and `IMPORT_BEHAVIOR.md` are pinned to). No database reads are needed; don't run any.

**Scope: conflicts 1 to 10 (our own files), plus the "settled by the code" lines.** For each, the corrected sentence
cites the server file and line.
1. An over-long line refuses the whole file (`app/models/file_reader.rb:30, 92-94`). Only bad quoting, and bad encoding
   after line 1, are skipped with a warning. Fix `IMPORT_BEHAVIOR.md:18-22`, the customers note in `templates.json`
   (about :431) and its source in `evals/extract/cr1_build.py`.
2. Portal orders: a row loads with an unparseable field left empty; only a blank or unparseable order number or date
   refuses it (`generic_importer.rb:67-77`). Fix `IMPORT_BEHAVIOR.md:41`.
3. Products upsert, then soft-delete what the file left out; not a full replace (`product_importer.rb:81, 112`). Fix
   `checks/BC-DO-11/contract.md:38` and `plan/DATA_HEALTH_POV.md:38, 76`.
4. "Nothing in the importer refuses a short or empty file" is wrong: an empty file is refused for inventory, contract
   prices, options and products, and a header-only customers file deletes every customer. Fix the quote at
   `plan/DATA_HEALTH_POV.md:30` (mark it as Confluence's claim, corrected by code).
5. An unknown item's inventory row is saved with a warning (`inventory_importer.rb:113-118`;
   `active_record_importer.rb:116`; `importer.rb:144` counts only error and fatal). Fix `rules/RULES.md:29` and the
   inventory note in `templates.json` (about :294).
6. A customers file is refused whole on a missing required column, more than 1,000 errors, an over-long line or any
   exception. Fix `rules/RULES.md:28`, `templates.json` (about :386, :389) and the customers contract.
7. No row count is logged, so in "N of M lines" M is NOT CHECKED. Fix `checks/BC-DO-03/contract.md:15`.
8. Add to `IMPORT_BEHAVIOR.md` the lines the audit settled in code: the new products importer is the default; any
   Price_ column replaces every level the file leaves out; portal item lines whose order line was refused are still
   inserted; a header-only customers file wipes the org with no fatal.

Re-read each server line yourself before changing ours. If the code doesn't settle a line, leave ours, mark it NOT
CHECKED on the page, and say so.

**Wording changes reach the cards.** Items 1, 5 and 6 change template text. Run both suites. If a golden case asserted
the old (wrong) text, update the case, keep a history copy, and say which case and why. Regenerate the release record
with `releases/build_record.py`. Change no rule logic.

**Out of scope (later rows of `plan/FIX_QUEUE.md`; don't start them):** the ecat-* skills and memory notes (conflicts
11 to 24; the orchestrator drafts those for Kylor), the inventory overwrite check's logic, the load ledger, typed
facts, new checks. Dated records (`evals/RESULT_*.md`, `plan/history/`) stay as they were.

**Stop 1 (no edits):** a table on the private page `reports/importer_docs_2026-11-04.html`: every line you'll change,
the sentence today, the sentence after, and the server file:line behind it, plus any line the code doesn't settle.
5 lines for Kylor.

**Stop 2:** edits on `do/importer-docs`, both suites green, name scan clean on every tracked file, pushed, not merged;
the page shows before and after, and which golden cases changed. A 5-line report.

**Every stop report ends with:** "Path: step 0a. Moved: … Not touched: …" (`PATH.md` section 4).

**End:** update the handoff's "Current state". **Don't rewrite this task note or `plan/FIX_QUEUE.md`**: they're the
orchestrator's.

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
4. **One question at a time** to Kylor, recommendation first, and only for decisions that are his. Two are open
   (ERP read access, who verifies F22's NetSuite export); the alert channel is decided: built last (PATH). Don't re-ask them; wait for his answer.
5. **Reads:** SELECT only, under 30 s, a LIMIT, a date window, one org per query. Tell Kylor before running more than
   5. A correlated query over thousands of rows times out: pull the lists and match in Python.
   **Run every live SQL through `python3 -I agents/data_ops/rules/read_guard.py --org <id> <file.sql>` and paste what
   it prints. Put its receipt line at the top of the saved raw read. If it refuses, fix the SQL; never work around it**
   (fix queue row 12).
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
