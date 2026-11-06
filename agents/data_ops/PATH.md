# The path: why this agent exists, how it's built, and where we are

> **STOP, 2026-11-05 (Kylor): re-grounding first.** Sessions kept narrowing to the health-monitor checks and building
> outputs the charter doesn't allow (cards for successful runs, "can't see" lines on client cards). The audit is done
> (private page `reports/reground_2026-11-06.html`). **Before anything else, run `plan/tasks/REGROUND_FIX.md`, built to
> `plan/LOCKED.md`** (decided; not open questions). Step 3 is paused until it merges. Today everything the agent writes
> is a run record or a support note for Kylor and support; a client card is a design only Kylor reads; nothing goes to
> any client and there is no alert channel of any kind until the very end (`CHARTER.md`).

**Every session in this repo loads this file automatically** (`CLAUDE.md` imports it). It is the frame every task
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

## 3. The path (one step is NOW)

| Step | What | State |
|---|---|---|
| 0 | Foundation: the harness (typed facts, claim check, ledger, check files, release record); then the audit and charter | Done (`91eba8b`, `e712d49`) |
| 0a | Importer reference corrected (fix queue row 1), because every skill cites it | Done (`2f79aa4`) |
| 1 | **Skills doc:** the job matrix for the whole data pipe and its commercial future (ERP connections, ingestion and mapping, every import event, change propagation, catalog QA, orders landing; client admin, client data-ops person or integrator, SuperCat support, onboarding, engineering), stage-tagged; each job as a skill in the five parts, tied to its wedge and board case; the harness backlog ranked by how many skills each gap blocks, which becomes the build order | Done (`d7fe9c3`): `plan/SKILLS.md`, 11 skills over 43 jobs; its harness backlog is the build order |
| 2 | **Measure:** build the board's five-case golden set, plus our cases; score today's agent: caught, missed, or not visible from our side | Done (`d7e7f6d`): 25 new cases; baseline in `evals/BASELINE_v3.md` (board's five: 0 caught outright, 2 half, 2 missed, 2 not visible and not said, 1 no rule; today skills: 2 caught, 5 half, 6 missed, 5 no rule). The common miss: the agent never says what it can't see |
| 3 | **Make it good:** `plan/FIX_QUEUE.md`, re-ordered under the step 1 backlog (done 2026-11-04); one change at a time against the baseline: a fix counts only when its scored lines turn ok and go back to gate, and no other line gets worse | **NOW**: row 2, every load accounted for, done (`f870048`, 2026-11-05): MS-S1a, S1c, S1f, S1g back to gate; baseline 22 soft misses, was 26. Row 12, one org per read in code, done (`a06be8e`). Running: rows 6 and 5 together, with row 9 folded in (the required NOT CHECKED part; orders landed correctly), scored against the board's five: task note `plan/tasks/NOT_CHECKED.md`. Then row 4 (intent), rows 11 and 3, then step 4; the small rows ride in those sessions (Kylor, 2026-11-05) |
| 4 | **Decide:** the charter's seven-condition bar as launch checks; the board's monitor-screen spec (the client alert channel itself is built last, see below); the Rails read contracts and schedule handed to engineering, each written in the SFS ticket shape (Why, Scope, Out of scope, Acceptance criteria, Examples, Starting point, Definition of done) so it enters the CTO's SFS Ticket-to-QA Harness (Confluence wiki/x/AgACc) directly | After 3 |
| 5 | **Learn:** one design-partner client admin (the strategy's research program); pilot metrics; every miss becomes a test | After 4 |
| 6 | **Next and later:** diagnose and propose; then map and load (the north star), growing into Product Ingestion | After 5 |

Decided (Kylor, 2026-11-05): **the client alert channel is built at the very end, once the agent is hardened and tested
through and through;** until then every output is support-only and nothing reaches a client.

Decided (Kylor, 2026-11-05, later):
1. **Real use sooner, support-only.** Once rows 6+5 merge, the today checks run by hand once a week for 3 or 4 live
   clients, and the support notes go to Kylor on a private page. He reads every note first and decides what goes to
   the account owner; nothing reaches a client. Every "wrong" or "useless" becomes a test. This is step 5's evidence
   gathered early; no alert channel is needed. The orchestrator proposes the clients and the weekly routine.
2. **A shorter queue.** After rows 6+5, row 4 (intent); then rows 11 and 3; then step 4. The small rows (8, 9, 10,
   13, 7) ride in the sessions that touch the same files (`plan/FIX_QUEUE.md` says which), not one session each.
3. **Engineering tickets start now, alongside the fixes.** The schedule, service identity and read-contract tickets
   are drafted privately in the SFS ticket shape (step 4's hand-over). Kylor decides when they go to engineering;
   the orchestrator never files anything.
4. **A second track, after rows 6+5 merge:** Map a client's export into eCat files (Skill 10, adopting the
   onboarding agents' mapper read-only, no ERP access), then Check a file before it loads (Skill 6). One worker at
   a time on it, and never at the same time as a main-track worker without Kylor's say. It is step 6's head start,
   taken early. ERP read access stays his open decision.

Open decisions that are Kylor's (track, don't re-ask): ERP read access; when the drafted engineering tickets go to
engineering; who verifies F22's
NetSuite export in production; whether to tell engineering that F22's Hold for Confirmation orders and Quotes go
into NetSuite as Sales Orders. The path lives in GitHub (this file), not Jira (Kylor, 2026-11-04).

## 4. The gate: every session follows this

1. **Every task note opens with a "Serves" block:** path step; the skill or job; the harness gap; the strategy wedge;
   the board case or account. A task note without it isn't started. `plan/check_path.py` checks it.
2. **Every stop report ends with one line:** "Path: step N. Moved: … Not touched: …".
3. **A reviewer fails any stop** that can't name its path step, or that moves a fix ahead of a blocking harness gap
   without saying why.
4. **The orchestrator re-reads this file** before writing any task note or answering "what's next". It never answers
   from the fix queue alone.
5. **Refresh the sources** at each orchestrator start: the strategy page and the newest research board edition. Note
   any change here, dated.
   - 2026-11-04 (third orchestrator): newest board edition still Oct 30; no change.
   - 2026-11-05 (fifth orchestrator, on the MacBook): newest board edition still Oct 30 (dashboard read); no change.
   - 2026-11-05 (fourth orchestrator): newest board edition still Oct 30; no change. Onboarding Reality claims are leads, not facts: check the org's own state for that date before a case relies on one (Kylor, 2026-11-05; its Nov 4 "36 days overdue" for F28's image feed was an irregular feed, last run Sep 29).

## 5. Sources (what wins: Kylor > live read > server code > Confluence > CEO pages > blueprint > thesis)

| Source | Where |
|---|---|
| Charter (the principles) | `CHARTER.md` |
| Position (strategy, factory, Felix) | `POSITION.md` |
| How imports behave (server code) | `IMPORT_BEHAVIOR.md` |
| Felix parts: take and skip | `plan/FELIX_PARTS_MAP.md` |
| Fix queue | `plan/FIX_QUEUE.md` |
| Strategy thesis, research board, CEO pages | `https://ceosystem.supercatsolutions.com/dashboard`; saved copies in `~/scratch/dataops/review/` (archive in `review/research/archive/`) |
| Felix docs (they name people: private) | `~/scratch/dataops/review/felix/` |
| Real names, private pages, saved sources, Claude memory | `~/scratch/dataops/private/`, `review/`, `bin/` and the memory folder are symlinks into iCloud Drive `dataops/`, shared by every Mac. New Mac: run `zsh ~/Library/Mobile\ Documents/com~apple~CloudDocs/dataops/setup_this_mac.sh` once. Run sessions on one machine at a time |
