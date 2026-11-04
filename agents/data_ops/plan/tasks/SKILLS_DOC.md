# Task note: the data ops skills doc (PATH.md step 1)

Written 2026-11-04 by the orchestrator. It runs in parallel with the importer-docs fix (`do/importer-docs`, path
step 0a); the two touch different files. Start steps, stops, guardrails and standing rules are the ones in
`plan/NEXT_SESSION_PROMPT.md`. Use them, except that your task is this file, not that file's "The task".

**Serves** (`PATH.md` section 4)
- Path step: 1, the skills doc. It sets the build order for every step after it.
- Skill or job: all of them: the job matrix and every skill come from this session.
- Harness gap: all of them: this session produces the harness backlog, ranked by how many skills each gap blocks.
- Wedge: 01 product ingestion, 05 change propagation, 06 catalog QA, 08 order exceptions (the strategy's root wedges this agent reads).
- Board case or account: the research board's five-case gate (F22, F30, F26, F28, F33) and Product Ingestion's set (F15 and others).

## Why (Kylor, 2026-11-04)

Sessions keep fixing and editing one slice while the full goal drops. Felix spent months learning how to build an
agent that can face customers. Its breakthrough was skills: one job done well, every skill in the same five parts, and
a shared harness every skill inherits. The harness backlog is ranked by how many skills each gap blocks, and that
ranking is the build order. This doc does the same for the data ops agent, so that everything after it is built
toward a commercial, client-facing agent and we don't rediscover Felix's lessons at the end.

## Read first (all of it, not summaries)

1. `PATH.md` (loaded automatically), `CHARTER.md`, `POSITION.md`, `plan/FELIX_PARTS_MAP.md`, `IMPORT_BEHAVIOR.md`,
   `plan/FIX_QUEUE.md`, every `checks/*/check.yml` and `contract.md`.
2. **Felix, the model to copy** (private copies; they name people, so the repo uses roles):
   - `~/scratch/dataops/review/felix/felix_skills_2026-11-04.md`, the whole doc. Copy its layout exactly: the five
     parts per skill; the harness inventory table (part, ready today, gap, blocking or boost, owner and where); test
     lines (must, must not, the opposite that must still pass); "Harness backlog across the six skills"; "Roadmap: ten
     skills for 45 jobs"; "Rules every answer follows"; "What the roadmap adds to the harness" (writes: confirm card,
     write log, kill switch, action-limit tests); "Sequencing".
   - `~/scratch/dataops/review/felix/felix_v1_execution_working_doc_2026-11-04.md`: "Felix in plain English" (the
     loop; the six parts and three controls), "Felix Skills: I think this is a significant breakthrough", "Recalibrated
     plan with skills as organizing principle", the division-of-labor sections.
   - Felix's live skill files: supercat_server `origin/felix/local` (read at `88b3371dc`):
     `config/rep_assistant/skills/prep.yml`, `product_answers.yml`, `factory_rules/claim_rules.md`, `never_say.yml`,
     `releases/felix-core-v1-draft.yaml`. `git show` only.
3. **The commercial frame:** the strategy page and the newest research board edition (`~/scratch/dataops/review/`,
   plus `review/research/archive/` for the board's history since June). Read the Data Health Monitor, Product
   Ingestion & Normalization, and Pricing & Availability Truth entries in full: operator, golden set, gap, guardrails.
4. **What already exists:** the audit page `~/scratch/dataops/private/reports/audit_2026-11-04.html` (13 checks
   graded, 24 conflicts, the onboarding-agents verdicts); Kylor's onboarding agents (supercat-4.0 `origin/main`,
   `onboarding-agents/1-ingestion/`: `ground-truth/BUILD_SPEC.md`, `Flags_and_Signals.md`, `acceptance/README.md`);
   the CEO Support Reality and Onboarding Reality pages (Nov 4 copies), for real jobs and their frequency.

No database reads. This is a design doc: no code, no rule changes.

## What to produce

`plan/SKILLS.md` in the repo (codes only; roles, not staff names), and a private page
`~/scratch/dataops/private/reports/skills_doc_2026-11-04.html` with real names, opened in Chrome. In Felix's layout:

1. **Job matrix.** The people around a client's data pipe: the client's admin; the client's data-ops person, IT or
   third-party integrator; SuperCat support; SuperCat onboarding; SuperCat engineering (platform breaks); and, at the
   north star, the agent itself running the pipe. List every job each one does around import events and orders
   landing. Score each the way Felix's matrix does (how often, how painful, evidence: ticket, CEO page, call or read).
   Mark which stage it belongs to: today (watch and explain), next (diagnose and propose), later (map and load).
2. **Skills that cover the jobs.** Expect roughly 8 to 12. Say which jobs each covers and which built check
   (`checks/*`) it absorbs, using the audit's keep, fix or retire verdicts. Jobs no skill covers are listed, not dropped.
3. **Each skill in Felix's five parts:**
   - At a glance: the moment, today's state, which real cases it owns.
   - The skill: what it's for; what great sounds like; judgment by situation, including whether a change looks
     intended; what it writes for the client card and the support note; never.
   - Harness inventory across Felix's six parts and three controls: tools (reads and field meanings), context,
     instructions, orchestration (scope, one org), verification (claim rules), presentation (card, note, alert
     channel), observe, evaluate (golden cases), release. Each row says ready today, gap, blocking or boost, and
     owner: our lane, engineering's lane (Rails reads, schedule, service identity) or Kylor.
   - Test lines: must, must not, the opposite that must still pass. Point at the golden cases that exist and name the
     ones missing.
   - Open questions for Kylor (one or two each, a recommendation first).
4. **Rules every answer follows**, built once in the harness: N of M; NOT CHECKED never a pass; intent judged before
   calling a problem; one org per read; every number a fact with its date; no cause without a log line or code; card
   vs support note; no agent name or Operations promise. Say which exist (`claim_check.py`, `banned_claims.json`,
   `facts.py`) and which don't.
5. **Harness backlog across all skills**, ranked by how many skills each gap blocks. This is the build order. Put the
   fix queue's rows into it, and show where the order changes and why.
6. **Roadmap and sequencing by stage.** Today, next and later skills, with each stage's gate. For anything
   client-facing: the charter's seven-condition bar and the board's gate (five-case golden set, monitor screen, alert
   channel). For any write (the north star): Felix's confirm card, write log, kill switch and action-limit tests, named
   now so they're designed in, not bolted on.
7. **Commercial-readiness ledger.** Felix's launch gates and controls (the release record, launch checks, observe,
   evaluate, per-skill flags and kill switches, one fact path in Rails, typed scoped reads, the tenant firewall),
   mapped to this agent: built, spec'd, or not yet, and at which path step it lands. Kylor's concern is getting to the
   end and having to redo what Felix already taught; this table is where that gets prevented.

Every line cites its source. Mark anything inferred as Inferred. Felix's sales-only content (selling craft, buyer
types, the model loop) is a pattern to copy, never a requirement to import (`plan/FELIX_PARTS_MAP.md`, Skip).

## Stops

- **Stop 1 (before writing the five parts):** the job matrix and the skill list, with which checks each absorbs, on
  the private page. 5 lines for Kylor. He approves the skill list before the full doc is written.
- **Stop 2:** the full doc; `plan/SKILLS.md` committed on branch `do/skills-doc` (worktree), name scan clean, both
  suites green, pushed, not merged; the page in Chrome; a 5-line report.
- **Every report ends with:** "Path: step 1. Moved: … Not touched: …".

Don't edit `PATH.md`, `plan/FIX_QUEUE.md`, `plan/NEXT_SESSION_PROMPT.md` or the harness files. Propose changes to them
in your report.
