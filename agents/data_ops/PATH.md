# The path: why this agent exists, how it's built, and where we are

**Every session in this repo loads this file automatically** (`CLAUDE.md` imports it, with `CHARTER.md` and
`READ_FIRST.md`; the fenced decisions are `plan/LOCKED.md`). It is the frame every task
note, stop report, review and "what's next" answer is checked against. Owner: the orchestrator; changes need Kylor's
say. Kylor, 2026-11-04: "this can't keep happening", meaning sessions working on one slice and losing the goal.

## 1. Why: one slice of SuperCat's truth layer

- **Kylor's north star leads** (2026-11-13, top of `CHARTER.md`): clients stop depending on integrators; 1.0 accounts for every import both ways, one page per client (LOCKED 49). Below it,
  **the CEO's frame:** the CEO's four stages, as in `CHARTER.md` "The CEO's frame". Every step on this path is
  judged against 1.0 first. Data readiness (Skills 6 and 10) is 3.0 in the north star: after 2.0's two gates
  unless Kylor moves it (`CHARTER.md` "Where this is going").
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
| 1 | Account for every load | today | Built in part: one line per load in the load check's support note (`f870048`), files refused whole; the run-record line on every run (re-grounding fix); every support note and run-record line carries its check's not-checked lines (step 1, `78da933`). Fixture evidence only. Not validated, not accepted | Run record per org with one line per load for every feed (blocking); intent record; schedule (engineering) | The import account (step 5b): its rows on the six pages, then the fleet line; after it, step 6 |
| 2 | Catch a load that took data away | today | Built in part: customers refused (typed), inventory files taking turns (OW1 v0.4 says when two files took turns and since when one has loaded, `818cd04`). The Aug 18 wrong-org wipe guard isn't wired; a header-only customers file is missed. Fixture evidence only | Intent lines in the client context record (loader built `5611595`; no check reads them yet); the upstream wrong-org guard, adopted read-only | The import account (step 5b): its rows on the six pages, then the fleet line; after it, step 6 |
| 3 | Is every feed still arriving? | today | Built for daily feeds only; 15-minute and weekday feeds read as irregular; an empty pull isn't seen. Fixture evidence only | Client context record: each feed's rhythm (built `5611595`; FS1 v0.3 reads it) | The import account (step 5b): its rows on the six pages, then the fleet line; after it, step 6 |
| 4 | Did every order reach the ERP? | today | Built: push failed (on typed facts since step 1, `78da933`, with F22's failed tries named for support; **withdrawn as a catch on 2026-11-06**: all 10 fell during F22's NetSuite build, Oct 17 to 28, before go-live, so they are build noise (`plan/LOCKED.md` item 26)), sent never stored, held back. One live read on Nov 6 found nobody set to receive F22's NetSuite error emails. One real catch on a fixture frozen from a real read (F28's 2 orders). Hardened (`818cd04`): an order the client's ERP refused on the client's own data is a card design (A1 v0.6, LOCKED 27); ran live on four clients Nov 6; none graded | Typed facts for the push check (blocking); ERP read access for "landed correctly" (Kylor's decision) | The import account (step 5b): its rows on the six pages, then the fleet line; after it, step 6 |
| 5 | Catch what a load left broken in the catalog | today | Pictures built; the doubled ".jpg.jpg" is missed; dead filter chips and a deleted price level have no rule. Fixture evidence only | Typed facts | The import account (step 5b): its rows on the six pages, then the fleet line; after it, step 6 |
| 6 | Check a file before it loads | 3.0 | Specified. Upstream checks (wrong org, poorer than live, carry-forward) built and tested in supercat-4.0; not adopted here | A pre-upload entry point (engineering's decision) | 3.0 data readiness, with Skill 10 (after 2.0 unless Kylor moves it; LOCKED 51(b)) |
| 7 | Reconcile eCat with the ERP | next | Specified only | ERP read access (Kylor's decision) | Nothing until his call; not asked |
| 8 | Propose the fix | next / later | Specified. Existing card designs already offer "Do it for me" (left as they are; `plan/LOCKED.md` item 15) | Model parts: skill text, a judge, traces | Write its cases from the support notes we already have |
| 9 | Follow a change to every surface | later | First draft | Evidence (no fresh board case) | None yet |
| 10 | Map a client's export into eCat files | 3.0 | Specified here. The upstream mapper is built and validated on real output there: byte-identical for F15 and F22; blind scores 88.6% and 66.2% of cells | None to adopt it read-only | 3.0 data readiness: adopt the mapper read-only, no ERP access (after 2.0 unless Kylor moves it; LOCKED 51(b)) |
| 11 | Run the client's integration | later | First draft | ERP access; write controls | None yet |

### The main track, in order (one NOW)

Since 2026-11-10 the order is `plan/LOCKED.md` item 30: eight gated steps to the CEO handoff, each with a "done when"
line, judged first against the CEO's 1.0 frame (item 33: name what broke, for whom and why, across all of a client's
data, item 31). Reviews sort findings fix now / next step / defer (item 29; `plan/KNOWN_LIMITS.md`). Nothing is
"validated" until it ran on live data and a person read it. Earlier steps (foundation, support notes, the first live
run) are done: foundation `8568e5a` and before; support notes `78da933`; the live run `40f4223` (four clients, 40 reads).

| Step | What | Serves | Done when | State |
|---|---|---|---|---|
| 1 | **Hardening from the first live run:** its mistakes as tests; three shared rules; LOCKED 27 (ERP-refused orders get a card design) and 28 | Skills 1 to 5 | Stamped and merged | Done: merged `818cd04` after seven review rounds (`plan/reviews/do-harden_round*.md`); golden set 259/259 plain and `--strict`, rule output 93/93; evidence `evals/EVIDENCE_2026-11-06_HARDEN.md` |
| 2 | **HelpScout ticket sweep,** 90 days, pipe tickets only, read-only BigQuery | Charter result 2; the missing list | Every pipe ticket tagged covered / should-have-caught / not covered | Done 2026-11-10 by the orchestrator (private `reports/ticket_sweep/TICKET_SWEEP_2026-11-10.md`; 4 queries; about 45 pipe tickets of 439) |
| 3 | **The client context record** for six clients (L1 to L4, L5 = F51, L6 = F24) and the sweep's cases | Skills 1 to 5; every later skill | On the saved Nov 6 reads it clears the known false alarms and adds none; every line sourced | Done: merged `5611595` after three review rounds (`plan/reviews/do-context-record_round*.md`); six records, 62 lines; golden set 282/282 plain and `--strict`, rule output 103/103; evidence `evals/EVIDENCE_2026-11-10_CONTEXT.md`. Built and checked on saved reads, not validated (no person graded) |
| 4 | **Every load, all data** (item 31): Sales Portal imports and every other load type get a run-record line; Admin settings named as a gap with a plan | Skill 1 | Every load in the period has a line, explained or NOT CHECKED | Done: merged `046a38c79` after two review rounds (`plan/reviews/do-every-load_round*.md`; round 2 was not independent, said in the record); every load on the six saved reads has a line; golden set 343/343 plain and `--strict`, rule output 133/133; evidence `evals/EVIDENCE_2026-11-10_EVERY_LOAD.md` |
| 5 | **Rerun live on six clients; Kylor grades** | Skills 1 to 5 | Every output graded | Done as a step (LOCKED 50(c)): 63 reads (61 saved); plain output and its verifier squash-merged `877a96f6f`; Kylor graded twice, none sendable (Nov 11, Nov 13: "down the rabbit hole of just some very nuanced orders and random customer one off things"). The ticket census merged `7923d1189` |
| 5b | **The per-client import account** (LOCKED 49): one page per client, one plain line per file both ways, cards as rows under it, context from tickets and calls first | Skill 1 as the frame; Skills 2 to 5 as rows | The pattern list exists (LOCKED 54), the six pages are checked once and Kylor has read them once (LOCKED 55). "Reads as is" is judged at the end of 1.0, across the fleet | **NOW** (2026-11-19): `plan/tasks/IMPORT_ACCOUNT.md`. The six are closed (LOCKED 55: pattern list, one check in two rounds, Kylor's read, his Nov 19 notes as pattern lines); the fleet line ran (93 clients). Now: draft pages for Kylor's own eight clients (L7 to L14), two builders, about 1.1M tokens, no check; a situation with no pattern goes to Kylor as one line |
| 6 | **1.0 done: the import account on schedule.** The census's top gap as rows in the account: orders that never left the iPad (verify the read in server code first); the next census-ranked rows; the account run on a schedule with an off switch (engineering ticket drafts) | Skills 1 to 5 inside the account | Every client's page reads "as is" to Kylor, verified; runs on a schedule (charter bar 3 and 5) | After 5b |
| 7 | **The CEO package** in Felix's shape, framed by the north star's stages: per skill its three states, tests, live results and server needs; ticket evidence; missing list; known limits; the engineering ticket drafts | All | A fresh reviewer stamps; Kylor would hand it over as is | After step 6 |
| 2.0 and 3.0 | **Gated, not scheduled:** 2.0a show and reply (the alert channel, built last); 2.0b fix (Kylor's writes decision); 3.0 data readiness, adopting the onboarding mapper and the config audit read-only (after 2.0 unless Kylor moves it) | Skills 6 to 11 | Each stage's gate is Kylor's call | Waiting on its gate |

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
   - 2026-11-10 (orchestrator, step 3 start): newest board edition still Nov 6 (dashboard read); no change.
   - 2026-11-11 (orchestrator, late start): newest board edition still Nov 6 (dashboard read); no change.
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
