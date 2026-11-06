> **Done (fix queue row 12, merged `a06be8e`). History, not orders: replaced by `PATH.md` section 3.**

# Task note: one org per read, in code (PATH.md step 3, fix queue row 12)

Written 2026-11-05 by the orchestrator, after every load accounted for merged (`f870048`). Start steps, stops,
guardrails and standing rules are the ones in `plan/NEXT_SESSION_PROMPT.md`; use them, except that your task is this
file, not that file's "The task". Branch `do/one-org-per-read`, in a worktree:
`git worktree add -b do/one-org-per-read ../supercat-data-ops-one-org main`.

**Serves** (`PATH.md` section 4)
- Path step: 3, make it good. A harness fix: it moves charter bar 4 ("one org per read, enforced in code, not by habit") from "Habit only" to met for every read this repo defines.
- Skill or job: every skill that reads a client's data; the harness row blocks 8 (`plan/SKILLS.md` section 5): Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Check a file before it loads, Reconcile eCat with the ERP, Map an export, Run the integration.
- Harness gap: "One org per read, in code" (`plan/SKILLS.md` section 5, the second row of the build order).
- Wedge: all four this agent serves (01 product ingestion, 05 change propagation, 06 catalog QA, 08 order integrity): the Data Health Monitor runs on one client's own instance, so a read that crosses orgs is wrong by definition.
- Board case or account: the Aug 18 wrong-org wipe (F15's file loaded into F22): crossing orgs is the failure this agent exists to catch, so it must never do it itself.

## 1. Why

Every live read so far was one org because each session was careful, not because anything stopped it. The charter
says no check's cards go out without Kylor's read until a binding holds in code (CHARTER.md, "The bar", condition 4).
This row builds that binding once in the harness so every skill inherits it (Felix: rules every answer follows are
built once). It is small on purpose: the guard, the tests, and every existing read moved onto it. No new check.

## 2. What to build

1. **One guard, `rules/read_guard.py`:** every live SQL string in this repo goes through it before it runs. It takes
   the SQL and one org id (an int) and returns the SQL with the org in place, plus a short receipt (org, the SQL's
   hash, the guard version, the time). It **refuses** (raises, and says why) when:
   - the statement isn't a single SELECT (or `WITH ... SELECT`): no writes, no `;` second statement;
   - any table it reads that carries an org column is not filtered to that one org (`organization_id = :org_id`, or
     `id = :org_id` on `organizations`). Keep a short allowlist of the tables our reads use and their org column;
     a table not on the list is refused until it is added with its column;
   - it names more than one org, or matches orgs by a list, a range, a subquery or no filter (a fleet read);
   - a row read has no LIMIT (an aggregate that returns one row per load or one count is fine; say which ones are);
   - a date window is required by the rule and missing.
2. **Every existing read moves onto it:** every `LIVE_SQL*` constant in `rules/*.py` and `load_ledger.sql()`. The
   ledger's own `sql()` keeps its checks and calls the guard (the ledger is the orchestrator's file: change it in its
   own commit, as row 2 did). A test walks every `LIVE_SQL*` in the repo and fails if one doesn't pass the guard,
   so a new rule can't skip it.
3. **The hand path, too.** Live reads today run through the Postgres MCP by hand. Add a small command
   (`python3 -I agents/data_ops/rules/read_guard.py --org <id> <file.sql>`) that prints the bound SQL and the receipt,
   and refuses the same way. Write the receipt at the top of each saved raw read from now on (`NEXT_SESSION_PROMPT`
   guardrail on live reads: propose the wording; don't edit that file). Say plainly in the docs that the MCP path is
   still guarded by habit plus this command until engineering runs the reads (PATH step 4: the read contract we hand
   over).
4. **Tests that mean something:** the guard refuses a fleet read, two orgs, an `IN (...)` list, a join whose second
   table isn't filtered, an UPDATE, a second statement after `;`, and a row read without a LIMIT; it passes every read
   the repo has today. Opposite that must still pass: the ledger read and CR1's count read, unchanged in output.
5. **The read contract, as text:** a short section in `rules/RULES.md` ("Reads: one org, in code") stating the guard's
   rules in plain words. PATH step 4 hands this to engineering as the Rails read contract; write it so it can be
   lifted as is.

## 3. Scoring (the step 3 rule)

- This row turns no baseline line: the score is charter bar 4. Done means every read in the repo passes the guard,
  every refusal above is a test, and the hand path has its command.
- **Nothing gets worse:** `rules/run_rules.py` output and every candidate in `evals/rules_run/` byte-identical before
  and after (the guard binds the same SQL, it doesn't change it); both suites and `--strict` green; baseline still 22
  missed, 0 now caught, 6 with no rule.
- Fleet reads stay out: the guard has no fleet mode. MS-S1d (one alert for many orgs) waits on Kylor's call on fleet
  reads; note in your report what a fleet mode would need, don't build it.

## 4. Sources and reads

- Read first: `CHARTER.md` (the bar), `plan/SKILLS.md` section 5 (the row and what it blocks), `rules/load_ledger.py`
  (`sql()`: the one guarded read today), every `rules/*.py` with a `LIVE_SQL`, `CONTEXT.md` Traps (the shapes the MCP
  validator rejects), `plan/NEXT_SESSION_PROMPT.md` guardrail 5.
- **Live reads: none.** This row needs no client data. If you think it does, stop and say why.

## 5. Shared files

- `rules/load_ledger.py` is the orchestrator's file: change it only to call the guard, in its own commit, with its
  tests; the orchestrator reviews that commit line by line.
- Don't edit `rules/facts.py`, `rules/claim_check.py`, the release record's SPEC (regenerate the record, don't edit
  it), `PATH.md`, `plan/FIX_QUEUE.md`, `plan/SKILLS.md`, `plan/FELIX_PARTS_MAP.md`, `plan/NEXT_SESSION_PROMPT.md`,
  `CHARTER.md` or this file. Propose changes in your report (for example, the charter's "Today" cell for bar 4).

## 6. Out of bounds

- No other fix queue row, no new check, no rule logic change. No client card leaves.
- Never touch the company repos (agent-factory, supercat_server, supercat-4.0): `git show` only.
- No pricing, who pays or willingness to pay. Integration work is "not yet", never "this agent is not X".

## 7. Stops

- **Stop 1, before code.** On a private page, `~/scratch/dataops/private/reports/one_org_2026-11-05.html`, opened in
  Chrome: the guard's rules; the table allowlist with each org column; every live read in the repo with what the
  proposed guard says about it today (pass, or refused and why); the hand-path command and receipt; the refusal tests.
  Then a report of 5 lines or fewer, verdict first, plain words.
- **Stop 2.** Built on `do/one-org-per-read`: the guard, every read moved onto it, the tests, the RULES.md section,
  the release record regenerated, both suites and `--strict` green, before/after byte-identical, the path gate and
  name scan clean, pushed, **not merged** (nothing merges before a reviewer's stamp). Page updated. Report in 5 lines
  or fewer.
- **Every report ends with:** "Path: step 3. Moved: … Not touched: …".
- **Long session:** if your context gets summarized, write what you have to the page, report where you stopped, and
  stop.
