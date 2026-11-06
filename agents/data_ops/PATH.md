# The path: why this agent exists, how it's built, and where we are

**Every session in this repo loads this file automatically** (`CLAUDE.md` imports it, with `CHARTER.md` and
`READ_FIRST.md`; the fenced decisions are `plan/LOCKED.md`). It is the frame every task
note, stop report, review and "what's next" answer is checked against. Owner: the orchestrator; changes need Kylor's
say. Kylor, 2026-11-04: "this can't keep happening", meaning sessions working on one slice and losing the goal.

## 1. Why: one slice of SuperCat's truth layer

- **The strategy** (truth-layer thesis, `/projects/agentic-commercial-truth-layer-strategy`): SuperCat becomes the
  commercial truth layer for home furnishings. Product truth is the root wedge. "Read first, write later." "The moat
  is not the connector layer; it is the canonical commercial schema, the rule layer, the review loop, and the
  propagation logic." This agent is the read-first half of three root wedges (01 product ingestion and normalization,
  05 change propagation, 06 catalog QA and governance) plus order integrity (08). Its job is to answer the thesis's
  own question: "Can SuperCat deliver a Phase 1 read-and-normalize agent against existing customer data within a
  single design-partner engagement?"
- **The blueprint** (Oct 29, wins on direction): this agent is Operations intelligence (Wave 2). Before Operations is
  committed, the blueprint asks for evidence: admin jobs, data and order failures, product readiness. Producing that
  evidence is our job now.
- **The research board** (newest `agent-research` edition; history in `ceo-system-site/public/ceo-system/`): the Data
  Health Monitor has been a top candidate since June and tied for #1 on Oct 30. In the board's definition it runs on
  the client's own instance and alerts the client's own admin. **Its gate, unbuilt for 14 weeks:** a five-case golden
  set (F22 push failures, F30's order that never reached us, F26's missing order, F28's cart clear, F33's
  active/inactive import break) plus a spec for the client admin's monitor screen and alert channel. Its neighbours:
  Pricing & Availability Truth (tied #1) and Product Ingestion & Normalization (the north star's home).
- **The north star** (Kylor): today, watch and explain every import event, judged for intent. Next, diagnose and
  propose the fix. Later, the agent runs the client's integration itself (read the ERP, map, load), replacing
  hand-built pipelines and third-party integrators. "Not yet", never "never". The onboarding agents' mapper
  (supercat-4.0) is the head start.
- **Parked:** pricing and who pays. Nothing is built yet.

## 2. How: Felix's method, which took months to learn

**Felix is the foundation, not a template:** the same way of building, for a wildly different purpose. Take the method
whole, write our own content, and say where the method flexes. Model parts are "not yet", not "skip": diagnosing and
mapping (next and later) need a model. Reuse Felix's harness pieces where they exist rather than rebuild them.

Source: the Felix skills doc and the Felix v1 execution doc (private copies in `~/scratch/dataops/review/felix/`);
Felix's runtime on supercat_server `felix/local`. What we take is in `plan/FELIX_PARTS_MAP.md`.

- **The loop:** (1) see every output; (2) measure: turn known mistakes into tests and score today's agent, the
  baseline; (3) make it good: one change at a time, rerun everything, keep only what improves; (4) decide: launch
  checks against one tested version; (5) learn: real users, every miss becomes a new test.
- **Skills are the unit of work.** A job matrix lists the jobs, and skills cover them. Each skill has five parts: at a
  glance; the skill; what it needs from the harness (blocking or boost); test lines (must, must not, the opposite
  that must still pass); open questions. A skill is a job; today's checks (`checks/*/check.yml`, in Felix's skill-file shape) are roughly
  skill-sized, and the skills doc regroups them under the jobs.
- **The harness backlog, ranked by how many skills each gap blocks, IS the build order.** Rules every answer follows
  are built once in the harness and every skill inherits them.
- **Six parts plus three controls:** tools, context, instructions, orchestration, verification, presentation; then
  observe, evaluate, release.
- **Division of labor:** our lane writes contracts, rules and tests; engineering owns the runtime. Production facts
  come from one fact path in Rails; our Python reads are the spec we hand over. When work crosses, we swap the
  contract and a commit id. Ticket branches go into an integration branch, and a merge is not a release: only a regenerated release record that
  passes the launch checks is one (adopted from Felix's branch convention, `plan/SKILLS.md` section 8).

## 3. The path, by skill (one step is NOW)

Rewritten 2026-11-06 by the re-grounding fix (`plan/tasks/REGROUND_FIX.md`, built to `plan/LOCKED.md`). The plan runs
by skills, all 11 (`plan/SKILLS.md`); the old fix queue's rows are items inside the skills they serve
(`plan/history/FIX_QUEUE.md` is history). Felix's loop per skill: specify, build, evaluate on real output, improve,
then an evidence record (`plan/EVIDENCE_TEMPLATE.md`). Three states are kept apart: **built**, **validated on real
output**, **accepted**. Today every result is fixture evidence (`evals/BASELINE_v4.md`); no skill is validated or
accepted.

### The skills

| # | Skill | Stage | Felix state, with its evidence | Harness pieces it needs (blocking first) | Next item |
|---|---|---|---|---|---|
| 1 | Account for every load | today | Built in part: one line per load in the load check's support note (`f870048`), files refused whole; the run-record line on every run (re-grounding fix); every support note and run-record line carries its check's not-checked lines (step 1, `78da933`). Fixture evidence only. Not validated, not accepted | Run record per org with one line per load for every feed (blocking); intent record; schedule (engineering) | One run-record line per load for every feed, and the fleet pass |
| 2 | Catch a load that took data away | today | Built in part: customers refused (typed), inventory files taking turns. The Aug 18 wrong-org wipe guard isn't wired; a header-only customers file is missed. Fixture evidence only | Intent record (blocking); the upstream wrong-org guard, adopted read-only | The intent record (old row 4, with old row 8); then the products wipe guard |
| 3 | Is every feed still arriving? | today | Built for daily feeds only; 15-minute and weekday feeds read as irregular; an empty pull isn't seen. Fixture evidence only | Health record: each feed's rhythm (blocking) | The health record (old row 11, with old rows 10 and 13) |
| 4 | Did every order reach the ERP? | today | Built: push failed (on typed facts since step 1, `78da933`, with F22's failed tries named for support; **withdrawn as a catch on 2026-11-06**: all 10 fell during F22's NetSuite build, Oct 17 to 28, before go-live, so they are build noise (`plan/LOCKED.md` item 26)), sent never stored, held back. One live read on Nov 6 found nobody set to receive F22's NetSuite error emails. One real catch on a fixture frozen from a real read (F28's 2 orders). Run records exist from the Nov 2 to 3 hand runs; none graded | Typed facts for the push check (blocking); ERP read access for "landed correctly" (Kylor's decision) | The client context record (go-live dates and order-type rules); "landed correctly" waits on Kylor's ERP read decision |
| 5 | Catch what a load left broken in the catalog | today | Pictures built; the doubled ".jpg.jpg" is missed; dead filter chips and a deleted price level have no rule. Fixture evidence only | Typed facts | The doubled extension (old row 7) and the two missing rules (main track step 4) |
| 6 | Check a file before it loads | next | Specified. Upstream checks (wrong org, poorer than live, carry-forward) built and tested in supercat-4.0; not adopted here | A pre-upload entry point (engineering's decision) | Second track, after Skill 10 |
| 7 | Reconcile eCat with the ERP | next | Specified only | ERP read access (Kylor's decision) | Nothing until his call; not asked |
| 8 | Propose the fix | next / later | Specified. Existing card designs already offer "Do it for me" (left as they are; `plan/LOCKED.md` item 15) | Model parts: skill text, a judge, traces | Write its cases from the support notes we already have |
| 9 | Follow a change to every surface | later | First draft | Evidence (no fresh board case) | None yet |
| 10 | Map a client's export into eCat files | next / later | Specified here. The upstream mapper is built and validated on real output there: byte-identical for F15 and F22; blind scores 88.6% and 66.2% of cells | None to adopt it read-only | Second track, first item: adopt the mapper read-only, no ERP access |
| 11 | Run the client's integration | later | First draft | ERP access; write controls | None yet |

### The main track, in order (one NOW)

Each step ends with an evidence record. Nothing is "validated" until it ran on live data and a person read it.

| Step | What | Serves | State |
|---|---|---|---|
| 0 | Foundation, audit and charter; importer reference; skills doc; measure; every load accounted for; one org per read; the re-grounding fix (loop checks, the run record as the product, golden set v0.30, docs) | All | Done (`91eba8b`, `e712d49`, `2f79aa4`, `d7fe9c3`, `d7e7f6d`, `f870048`, `a06be8e`, the re-grounding fix `8568e5a`, reviewed and merged 2026-11-06) |
| 1 | **Support notes and run records for Skills 1 to 5:** the required not-checked lines in every support note; the quantifier rule; F22's failed tries named for support; the banned names (agent name, Operations promises); the old row 9 renames. Serves charter result 3 (support doesn't dig) | Skills 1 to 5 | Done (`78da933`, stamped in review round 2, `plan/reviews/`). The every/only/none rule blocks on the order-push check only; 75 sentences on other typed checks are recorded, never passed. The "one real catch" it claimed is withdrawn (item 26) |
| 2 | **Hardening, from the first live run** (2026-11-06): the eight mistakes the run found, each a test; three shared rules from Felix (a read that hits its limit says so with the dates it covered; a failed sentence drops only itself, never the finding; every run record names its code version) | Skills 1 to 5 | **NOW**: task note `plan/tasks/HARDEN.md` |
| 3 | **The client context record** (replaces the intent record and the health record, `plan/LOCKED.md` item 25): per client, each feed's and order push's go-live date, its rules (which order types go), who builds it and whether it's still in progress; changes marked intended; each feed's rhythm. Every check reads it: nothing before go-live is counted, excluded order types aren't stuck. Then rerun the four clients and Kylor grades | Skills 1 to 5; every later skill | After step 2: task note `plan/tasks/CONTEXT_RECORD.md` |
| 4 | **The rest of the today skills' misses:** the inventory false alert (old row 3), pictures (old row 7), the wrong-org guard adopted read-only, dead filter chips, the deleted price level | Skills 2, 5 | After step 3 |
| 5 | **Validate on real output:** run Skills 1 to 5 by hand on live data, read-only, one org per read through the read guard; run records and support notes on a private page. Then ask Kylor about his parked weekly run, and offer him grading (`plan/GRADING_RUBRIC.md`, aimed at notes). Every "wrong" or "useless" becomes a test. Only then is a skill "validated on real output" | Skills 1 to 5 | First run done 2026-11-06 (four clients, 40 reads, branch `do/live-run`, review pending); Kylor's feedback is its first grade. The rerun after step 3 is the one graded for the handoff |
| 6 | **Decide:** the charter's bar as launch checks; the Rails read contracts and schedule handed to engineering when Kylor says, in the SFS ticket shape. The client alert channel stays last | All | After step 5 |
| 7 | **Learn:** one design-partner client admin; pilot metrics; every miss a test | All | After step 6 |
| 8 | **Next and later:** diagnose and propose (Skill 8); then map and load (Skills 10, 11), growing into Product Ingestion | Skills 6 to 11 | After step 7 |

**Second track** (after the hardening, the context record and the handoff package, if the week allows; task note to write, `plan/tasks/MAP_EXPORT.md`): Skill 10 (map an export, adopting the onboarding mapper read-only, no ERP access),
The order of this week is `plan/LOCKED.md` items 24 and 25: the live run, hardening, the context record and the rerun,
then the handoff package; the second track if time allows, else first on the package's build list (Kylor's yes).
then Skill 6. It starts after main track step 1 merges, one worker at a time, never alongside a main-track worker
without Kylor's say (`plan/LOCKED.md` item 11).

**Orchestrator, alongside the main track:** the private engineering ticket drafts (schedule, service identity, read
contracts; SFS ticket shape) after the re-grounding fix merges (`plan/LOCKED.md` item 12). Nothing is ever filed.

**The board's gate, stated honestly** (`evals/BASELINE_v4.md`): of the board's five cases (seven lines), today's agent
catches 1 (F28's 2 orders), partly answers 1 (F26), says what it can't see in none, and 5 are not built.

Decided (Kylor, 2026-11-05): **the client alert channel is built at the very end, once the agent is hardened and tested
through and through;** until then every output is a run record or a support note and nothing reaches a client. The
weekly support-only hand run stays parked until Skills 1 to 5 have their support notes, the intent record and the
health record (`plan/LOCKED.md` item 13).

Open decisions that are Kylor's (track, don't re-ask): ERP read access; when the drafted engineering tickets go to
engineering; who verifies F22's NetSuite export in production; whether to tell engineering that F22's Hold for
Confirmation orders and Quotes go into NetSuite as Sales Orders. The path lives in GitHub (this file), not Jira
(Kylor, 2026-11-04).

## 4. The gate: every session follows this

1. **Every task note opens with a "Serves" block:** path step; the skill or job; the harness gap; the strategy wedge;
   the board case or account. **And a "Who reads it" table:** each output the task changes, its reader (run record,
   support, or a client card as a design Kylor reads) and the charter line that allows it. A task note without either
   isn't started. `plan/check_path.py` checks both; the charter lint checks the golden set (`plan/LOCKED.md` item 8).
2. **Every stop report ends with one line:** "Path: step N. Moved: … Not touched: …".
3. **A reviewer fails any stop** that can't name its path step, or that moves a fix ahead of a blocking harness gap
   without saying why.
4. **The orchestrator re-reads this file** before writing any task note or answering "what's next". It answers by skill (section 3), never from a
   list of fixes alone.
5. **Refresh the sources** at each orchestrator start: the strategy page and the newest research board edition. Note
   any change here, dated.
   - 2026-11-04 (third orchestrator): newest board edition still Oct 30; no change.
   - 2026-11-05 (fifth orchestrator, on the MacBook): newest board edition still Oct 30 (dashboard read); no change.
   - 2026-11-06 (seventh orchestrator): **new board edition, Nov 6** (approved rebaseline; Data Health Monitor #1 at 56).
     Its gate is now six cases: F22's Hold for Confirmation order landed as a Sales Order, F22's duplicate-customer block,
     F22's order with no freight (intent unconfirmed), F33's active/inactive import break, F30's order never received,
     and **F32's silent import outage from Nov 2 (a stuck QuickBooks job)**. F26's and F28's cases left the gate (they
     stay in our set). Three of the six are ERP-side (Skill 7, waits on Kylor's ERP read decision); F32 is Skill 3's
     first fresh live case for the health record (step 3). The board still names a client alert channel as its gate;
     Kylor's call (built last) wins. Strategy page text identical to the saved copy. Saved: `review/research/agent-research-2026-11-06.*`.
   - 2026-11-05 (fourth orchestrator): newest board edition still Oct 30; no change. Onboarding Reality claims are leads, not facts: check the org's own state for that date before a case relies on one (Kylor, 2026-11-05; its Nov 4 "36 days overdue" for F28's image feed was an irregular feed, last run Sep 29).

## 5. Sources (what wins: Kylor > live read > server code > Confluence > CEO pages > blueprint > thesis)

| Source | Where |
|---|---|
| Charter (the principles) | `CHARTER.md` |
| Position (strategy, factory, Felix) | `POSITION.md` |
| How imports behave (server code) | `IMPORT_BEHAVIOR.md` |
| Felix parts: take and skip | `plan/FELIX_PARTS_MAP.md` |
| Decided calls | `plan/LOCKED.md` |
| Skills and the harness backlog | `plan/SKILLS.md` |
| Strategy thesis, research board, CEO pages | `https://ceosystem.supercatsolutions.com/dashboard`; saved copies in `~/scratch/dataops/review/` (archive in `review/research/archive/`) |
| Felix docs (they name people: private) | `~/scratch/dataops/review/felix/` |
| Real names, private pages, saved sources, Claude memory | `~/scratch/dataops/private/`, `review/`, `bin/` and the memory folder are symlinks into iCloud Drive `dataops/`, shared by every Mac. New Mac: run `zsh ~/Library/Mobile\ Documents/com~apple~CloudDocs/dataops/setup_this_mac.sh` once. Run sessions on one machine at a time |
