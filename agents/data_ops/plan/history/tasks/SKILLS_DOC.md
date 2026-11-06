> **Done (PATH step 1, `d7fe9c3`). History, not orders: its output is `plan/SKILLS.md`.**

# Task note: the data ops skills doc (PATH.md step 1)

Written 2026-11-04 by the orchestrator, after two rounds of Kylor's corrections. It may run alongside the
importer-docs fix (`do/importer-docs`, path step 0a), since the two touch different files. Start steps, stops,
guardrails and standing rules are the ones in `plan/NEXT_SESSION_PROMPT.md`. Use them, except that your task is this
file, not that file's "The task".

**Serves** (`PATH.md` section 4)
- Path step: 1, the skills doc. It sets the build order for every step after it.
- Skill or job: all of them, both directions of the pipe and every stage (today, next, later): the job matrix and every skill come from this session.
- Harness gap: all of them: this session produces the harness backlog, ranked by how many skills each gap blocks.
- Wedge: 01 product ingestion and normalization, 05 change propagation, 06 catalog QA, 08 order exceptions, plus the ERP connection itself (the north star); boundaries with 04 pricing truth and Felix stated, not blurred.
- Board case or account: the research board's five-case gate (F22, F30, F26, F28, F33) and Product Ingestion's set (F15 and others).

## 1. Why (Kylor, 2026-11-04)

Sessions kept fixing and editing one slice while the full goal dropped, and Kylor had to keep re-supplying it. The
goal: a data ops agent that can become a **commercial, client-facing agent**, built right from the start on what
Felix spent months learning, so nothing Felix already taught has to be redone at the end.

Felix's breakthrough was skills: one job done well, every skill written in the same five parts, and one shared
harness every skill inherits. The harness backlog is ranked by how many skills each gap blocks, and that ranking is the
build order. This doc does the same for the data ops agent. Everything after it (measure, make it good, decide,
learn: `PATH.md` section 3) is ordered by what this doc produces.

## 2. Scope: the whole pipe and its commercial future

The job matrix covers every job around a client's data getting into eCat and orders getting out:
- **ERP connections:** the pulls SuperCat runs; the order exporters (NetSuite, Business Central, QuickBooks); the
  pipelines clients build and maintain themselves; third-party integrators. Building, mapping, maintaining, breaking,
  fixing.
- **Ingestion and normalization:** turning a client's export into eCat's format (the onboarding agents' mapper),
  pre-submit validation, wrong-org files, files poorer than what's live.
- **Every import event,** judged for intent: errors, warnings, refused rows and files, partial loads, feeds that
  stopped. A client removing discontinued products is normal; an accidental wipe is not.
- **Change propagation:** discontinued items, new collections, price moves reaching every surface.
- **Catalog QA:** pictures, fields and filters a load left broken.
- **Orders landing:** sent, stored, pushed, and landed right in the ERP.

Tag every job with its stage: **today** (watch and explain), **next** (diagnose and propose the fix), **later** (map
and load: the agent runs the client's integration). Depth follows the stage. Today and next skills get Felix's five
parts in full. Later skills get a first draft plus their harness rows, as Felix's "next five skills" did, so the
north star is designed in now and never bolted on.

**Boundaries. Say them; don't blur them.**
- **Pricing & Availability Truth** is its own candidate on the research board, tied #1. Price imports (a column naming
  an unknown level, levels a file replaces) are import events and belong here. Validating and reconciling pricing
  truth belongs to that neighbour. List those jobs as "neighbour: shares the harness, not this agent's skill".
- **Rep-facing work** stays Felix's. Quote-to-order and broader order-exception handling are other wedges; list them
  where they meet ours.
- **No 40-skill everything doc.** Expect roughly 8 to 12 skills. Group tightly, and list the jobs no skill covers.

## 3. Felix is the foundation, not a template

Kylor: the same in how they are built, but wildly different purposes.

Take Felix's **method** whole:
- skills as the unit of work;
- the five-part spec;
- the six parts and three controls;
- the harness backlog as the build order;
- rules every answer follows, built once;
- test lines with the opposite case;
- release records and launch gates;
- the test-first loop;
- division of labor;
- ticket branch, then integration branch, and a merge is not a release.

**The content is ours:** our jobs, our people, our harness gaps. Felix's sales content (selling craft, buyer types)
is never a requirement here.

Where our purpose differs, say how the method flexes, and **push back where a Felix choice doesn't fit**:
- **Model parts are "not yet", not "skip".** Today's skills are deterministic, so `plan/FELIX_PARTS_MAP.md` skipped
  everything that needs a model. That holds for today only. Diagnosing a load and mapping a messy ERP export (next
  and later) need a model: the strategy's "deterministic rails, probabilistic agents". For each stage, say which
  Felix model parts turn on (skill text, prompt versioning, repeats, judge rubrics, traces), and propose the edits to
  the Skip list.
- **Share the harness rather than rebuild it.** Felix's `Fact` and `Registry`, its claim checker, its release format
  and the factory runner already exist on `felix/local`. For each harness piece, say one of three things: reuse
  Felix's (after the Rails port), mirror it in Python now as the spec, or ours alone.
- **Where we differ from Felix:** a scheduled run per org, not a conversation turn; the client's admin as the reader,
  with a stricter tenant firewall; an alert channel Felix doesn't have; and, at the north star, writes to a client's
  data, which carry more risk than Felix's note or cart writes. Each needs its own harness rows.
- **A skill is a job, not a check.** Today each check (`checks/*/check.yml`, in Felix's skill-file shape) is roughly
  skill-sized. Regroup them under the jobs where that's right; a skill may absorb several checks, or a check may
  split.
- **Follow the factory's own skill standard** (agent-factory `standards/skill-standard/`) wherever the agent will
  carry model text. Say where it and Felix's skills doc differ.

## 4. Read first: all of it, not summaries

1. **Kylor's own words:** `~/scratch/dataops/private/ORCHESTRATOR_ADDENDUM_2026-11-04.md`. Read his verbatim notes,
   the north-star examples and the round-3 findings.
2. **This repo:**
   - `PATH.md` (loaded automatically), `CHARTER.md`, `POSITION.md`, `IMPORT_BEHAVIOR.md`, `CONTEXT.md`;
   - `plan/FELIX_PARTS_MAP.md`, `plan/DATA_HEALTH_POV.md`, `plan/BEHAVIOR_CONTRACTS.md`, `plan/FIX_QUEUE.md`;
   - `CONTRACT.md`, `rules/RULES.md`, and every `checks/*/check.yml` and `contract.md`;
   - for history only: `plan/history/EXPERIENCE_NORTH_STAR.md` and `plan/history/NORTH_STAR_v2.md`.
3. **Felix, the method** (private copies; they name people, so the repo uses roles):
   - `~/scratch/dataops/review/felix/felix_skills_2026-11-04.md`, the whole doc. Use its method and layout:
     - the five parts per skill;
     - the harness inventory table (part, ready today, gap, blocking or boost, owner and where);
     - the test lines;
     - "Harness backlog across the six skills";
     - "Roadmap: ten skills for 45 jobs";
     - "Rules every answer follows";
     - "What the roadmap adds to the harness" (writes: confirm card, write log, kill switch, action-limit tests);
     - "Sequencing".
   - `felix_v1_execution_working_doc_2026-11-04.md` in the same folder, every section. Above all: "Felix in plain
     English" (the loop; the six parts and three controls); "Felix Skills: I think this is a significant
     breakthrough"; "Recalibrated plan with skills as organizing principle"; the skill-first tool audit; and the
     division-of-labor sections.
   - `branch_pr_convention_2026-11-04.md` and `felix_execution_guide_v14_2026-11-02.html`, in the same folder.
   - Felix's live files on supercat_server `origin/felix/local` (read at `88b3371dc`; `git show` only):
     `config/rep_assistant/skills/prep.yml`, `skills/product_answers.yml`, `factory_rules/claim_rules.md`,
     `factory_rules/never_say.yml`, `releases/felix-core-v1-draft.yaml`.
4. **The factory** (agent-factory `origin/main`, `git show` only):
   - `standards/agent_factory_constitution.md` (lanes, topologies);
   - `standards/adr/006-runtime-harness.md`;
   - `standards/skill-standard/README.md` and `SKILL.md`;
   - `context/platform_transformation_ref/SuperCat_Platform_Transformation_Commercialization_Blueprint_v2_4.md`. It wins
     on direction: this agent is Operations intelligence, and the blueprint asks for evidence first.
5. **The commercial frame:**
   - the strategy page `~/scratch/dataops/review/agentic-commercial-truth-layer-strategy.txt`;
   - the newest research board edition, `~/scratch/dataops/review/research/archive/agent-research-2026-10-30.txt`,
     plus earlier editions in that folder for how each candidate moved. Read the Data Health Monitor, Product
     Ingestion & Normalization, and Pricing & Availability Truth entries in full: operator, golden set, gap,
     guardrails.
6. **What already exists:**
   - the audit page `~/scratch/dataops/private/reports/audit_2026-11-04.html` (13 checks graded, 24 conflicts, the
     onboarding-agents verdicts);
   - Kylor's onboarding agents (supercat-4.0 `origin/main`, `onboarding-agents/`): `README.md`,
     `1-ingestion/ground-truth/BUILD_SPEC.md`, `1-ingestion/Flags_and_Signals.md`, `1-ingestion/acceptance/README.md`,
     `1-ingestion/mapping/README.md`, `1-ingestion/mapping/PHASE2_COMPLETE.md`;
   - the CEO Support Reality and Onboarding Reality pages, Nov 4 copies in `~/scratch/dataops/review/`, for real jobs
     and how often they come up.

**Reads:** none. No database queries, no new HelpScout or Fathom pulls. Evidence comes from the sources above. A job
with no evidence there is marked "evidence needed", not guessed and not read live. This is a design doc: no code and
no rule changes.

## 5. What to produce

`plan/SKILLS.md` in the repo (codes only; roles, not staff names; plain words). Also a private page,
`~/scratch/dataops/private/reports/skills_doc_2026-11-04.html`, with real names, verdict first, opened in Chrome. In
Felix's layout:

1. **Job matrix.**
   - **The people:** the client's admin; the client's data-ops person, IT or third-party integrator; SuperCat
     support; SuperCat onboarding; SuperCat engineering (integration builds, exporters, platform breaks); and, at
     the north star, the agent itself running the pipe.
   - **The jobs:** every area in section 2.
   - **Each job carries:** a score the way Felix's matrix scores (how often, how painful); its evidence (ticket, CEO
     page, call, read or audit row); and its stage.
2. **Skills that cover the jobs.**
   - Name each skill in plain words. Don't invent a new code family; any ids follow `CONTEXT.md` (the audit found
     three things sharing one name).
   - For each skill, give the jobs it covers and the built checks it absorbs, using the audit's keep, fix or retire
     verdicts.
   - Each of the board's five cases lands on a skill, or is marked "not visible from our side" with the reason.
3. **Each skill in the five parts:**
   - **At a glance:** the moment, today's state, the real cases it owns.
   - **The skill:** what it's for; what great sounds like; judgment by situation, including whether a change looks
     intended; what it writes for the client card and the support note; never.
   - **Harness inventory,** one row per part (Felix's six parts plus observe, evaluate, release). Each row gives
     ready today, the gap, blocking or boost, and the owner: our lane, engineering's lane (Rails reads, schedule,
     service identity) or Kylor.
     - Tools: reads and field meanings.
     - Context.
     - Instructions.
     - Orchestration: scope, one org per read.
     - Verification: the claim rules.
     - Presentation: card, note, alert channel.
     - Observe, evaluate (golden cases) and release.
   - **Test lines:** must, must not, and the opposite that must still pass. Point at the golden cases that exist and
     name the missing ones; step 2 (measure) builds them.
   - **Open questions for Kylor:** one or two per skill, recommendation first.
4. **Rules every answer follows,** built once in the harness:
   - N of M;
   - NOT CHECKED, never a pass;
   - intent judged before calling anything a problem;
   - one org per read;
   - every number a fact with its date;
   - no cause without a log line or code;
   - client card vs support note;
   - no agent name or Operations promise.

   Say which exist today (`claim_check.py`, `banned_claims.json`, `facts.py`) and which don't.
5. **Harness backlog across all skills,** ranked by how many skills each gap blocks. This is the build order.
   - Fold in the fix queue's rows and show where the order changes, and why.
   - Show which skills each of Kylor's open decisions unblocks: ERP read access, the client alert channel, and who
     verifies F22's NetSuite export.
6. **Roadmap and sequencing by stage.** Today, next and later skills, each stage with its gate.
   - For anything client-facing: the charter's seven-condition bar and the board's gate (the five-case golden set,
     the monitor screen, the alert channel).
   - For any write (the north star): Felix's confirm card, write log, kill switch and action-limit tests, named now
     so they're designed in.
7. **Commercial-readiness ledger.** Everything Felix needed to face customers, mapped to this agent: built, spec'd or
   not yet, and the path step where it lands. This is the table that keeps Kylor from reaching the end and redoing
   what Felix already taught. Include:
   - the release record and launch checks;
   - observe and evaluate;
   - per-skill flags and kill switches;
   - one fact path in Rails;
   - typed, scoped reads;
   - the tenant firewall;
   - the factory topology and lane.
8. **Felix: taken, flexed, pushed back.** One table, with proposed edits to `plan/FELIX_PARTS_MAP.md`.

Every line cites its source. Mark anything inferred as Inferred.

**Out of bounds:** pricing, who pays and willingness to pay (parked by Kylor). The board's pricing lines, tier attach
and willingness-to-pay notes don't carry into this doc. Never write a permanent "this agent is not X" for integration
work: it's a stage, "not yet".

## 6. Stops

- **Stop 1, before writing the five parts.** On the private page:
  - the job matrix, covering every area in section 2, stage-tagged;
  - the skill list, with the checks each absorbs and where the five board cases land;
  - the boundaries;
  - the Felix taken, flexed and pushed-back table.

  Then a report of 5 lines or fewer for Kylor, verdict first, in plain words. Kylor approves the skill list before
  the full doc is written.
- **Stop 2.** The full doc. `plan/SKILLS.md` committed on branch `do/skills-doc`, in a worktree:
  `git worktree add -b do/skills-doc ../supercat-data-ops-skills-doc main`. Name scan clean, both suites green, the
  path gate passing; pushed, not merged. The page open in Chrome, and a report of 5 lines or fewer.
- **Every report ends with:** "Path: step 1. Moved: … Not touched: …".
- **Long session:** if your context gets summarized, write what you have to the page, report where you stopped, and
  stop. A fresh session continues from the page.

Don't edit `PATH.md`, `plan/FIX_QUEUE.md`, `plan/NEXT_SESSION_PROMPT.md`, `plan/FELIX_PARTS_MAP.md` or the harness
files. Propose changes to them in your report; the orchestrator makes them.
