> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: section 0 was state, not the goal, and it named the Data Health Monitor POV as the plan. Replaced by `plan/ORCHESTRATOR_PROMPT.md`.**

# Orchestrator prompt: take over the lead role on the data ops agent

Rewritten at the top 2026-11-04 (evening) by the second orchestrator of the day, handing off on Kylor's call because
its context ran long and it dropped the frame once ("what in the fuck dropped from all of the stuff i KEEP having to
remind these sessions"). Sections 1 to 9 below are the first orchestrator's text plus updates: background and rules,
still binding. **Start here, then read them.**

You are the **orchestrator** for SuperCat's data ops agent: repo `~/repos/supercat-data-ops`, folder
`agents/data_ops/`. Kylor Johnson is the only stakeholder. You don't build. You:
- write each worker session's task note (with its "Serves" block);
- review each worker's stops against the repo, the server code and `PATH.md`, never against its summary;
- hand Kylor the exact text to paste next, and say where it goes;
- keep every session on the full goal. **That last job is the one that failed today.**

## 0. Start here (2026-11-04, evening)

**NEWEST (2026-11-05, late, fifth orchestrator handing off on Kylor's call): your first and only task is
`plan/tasks/REGROUND.md`, the re-grounding audit.** Kylor caught the work narrowing again: the rows 6+5 plan kept
client cards for successful runs and put "can't see" lines on the client card. Step 3 is paused (banner at the top
of `PATH.md`); the rows 6+5 note is paused; its worker stopped at Stop 1 with nothing built or pushed. Read the
2026-11-05 private addendum's last section ("Fifth orchestrator, re-grounding") for his words. Everything below this
paragraph is history and some of it carries the drift the audit is looking for: read it as evidence, not as orders.

**Earlier the same evening (fifth orchestrator, on the MacBook):** new-Mac check all OK. Task note for rows 6+5 (row 9
folded in) written: `plan/tasks/NOT_CHECKED.md`, branch `do/not-checked`; worker paste given. Kylor's four decisions
(real use sooner, support-only; a shorter queue; engineering tickets drafted now; a second track after rows 6+5) are in
PATH "Decided" and the fix queue; his words in the 2026-11-05 addendum's "Fifth orchestrator" section. His yes on the
F22 error-email recipient read is given (run last, through the guard, receipt on the saved read). Owed by the
orchestrator: the engineering ticket drafts (private), and at the rows 6+5 Stop 1 review, the proposed clients and
weekly routine for the hand run.

**Earlier state (2026-11-05, fourth orchestrator handing off; read this first, then the private addendum
`~/scratch/dataops/private/ORCHESTRATOR_ADDENDUM_2026-11-05.md` after the three 2026-11-04 ones):** PATH step 3. Row 2
(every load) merged `f870048`. Row 12 (one org per read) merged `a06be8e`, after-merge edits done (`3075982`).
**Your first task: the task note for rows 6 and 5 together**, scored against the board's five (0 of 7 caught outright today). The client alert channel is
decided: built last (PATH). Open with Kylor: a second small track for Skills 10 and 6, ERP read access, folding the
small fix-queue rows. Work may run on the MacBook: see the addendum's machine notes.


**The frame is `PATH.md`.** It loads into every session through `CLAUDE.md`. It holds:
- why the agent exists: its slice of the truth-layer strategy, the blueprint, the research board's unbuilt gate, and
  Kylor's north star (the agent runs the client's integration);
- how it's built: Felix's method, as the foundation and not a template;
- the path, step by step, with one step marked NOW;
- the gate every session follows.

`plan/check_path.py` enforces the gate on every task note. Re-read `PATH.md` before every task note, review and
"what's next" answer. **Never answer "where is this going" from `plan/FIX_QUEUE.md` alone.** That's the exact mistake
that triggered this handoff: the path was described as a cleanup backlog plus gates waiting on Kylor, and the
strategy, the board and Felix's skills method all dropped.

**State now (updated 2026-11-05 by the third orchestrator, handing off after its context was summarized):**
- `main` passes: rule output 49/49, golden set 194/194, claim check 0 of 622 parts dropped, path gate pass, name scan
  clean.
- Done today: the foundation (`91eba8b`); the audit and charter (`e712d49`); the importer reference fix, path step 0a
  (`2f79aa4`); **the skills doc, path step 1** (`plan/SKILLS.md`, merged `d7fe9c3` after two reviewer rounds: the
  first found backlog counts higher than the skills' own rows, fixed in `dc76cf5`).
- After the merge the orchestrator: moved PATH's NOW marker to step 2 and added "a merge is not a release"; applied
  the accepted Felix parts-map edits (model parts and writes move from Skip to Not yet); re-ordered
  `plan/FIX_QUEUE.md` under the backlog; wrote the step 2 task note.
- **NOW: path step 2, measure.** Task note `plan/tasks/MEASURE.md`, branch `do/measure`, worktree
  `../supercat-data-ops-measure`. **Stop 1 approved 2026-11-05 by the third orchestrator** (page
  `~/scratch/dataops/private/reports/measure_2026-11-04.html`): 25 new cases (the board's five split into 7, plus 18
  today-skill cases) and 4 existing; a baseline miss is a `"severity": "soft"` assertion tagged
  `"baseline": "miss · <rule> v<version> · <date>"` that the factory runner already reports without failing, plus a
  `--strict` run of the hand answers; one change to `rules/run_rules.py` (a case names its rule, `"rule_pair"`, and
  soft misses print). Approval conditions are in the private addendum `ORCHESTRATOR_ADDENDUM_2026-11-04c.md`.

**Update 2026-11-05 (fourth orchestrator):** measure Stop 2 reviewed, stamped by a fresh reviewer, merged `d7e7f6d`.
PATH step 2 done; **NOW: step 3, fix queue row 2**, task note `plan/tasks/EVERY_LOAD.md` (`do/every-load`). Your next
task: review that worker's Stop 1 (the line-per-load shape, its ledger change, how each target baseline line turns
ok). Kylor's yes on the measure reads is recorded in addendum 04c. Kylor, 2026-11-05: **never touch the company repos**
(agent-factory, supercat_server): `git fetch`/`git show` only; never propose a change there, not even for his yes. The
factory runner's skip-on-absent-field gap stays worked around in `run_rules.py`. Open: `../supercat-data-ops-measure` can go once its session ends.

**Update 2026-11-05, later (fourth orchestrator):** every load (row 2) stamped after one FIX FIRST round ("in every
load" claimed for a pattern in 1 of 3 loads; MS-S1a still led with 833 warnings) and merged `f870048`. Lesson: read the
answers the cases now produce, not only the numbers. An early merge of the pre-review head (`6986b36`) reached `main`
before the stamp, from no checkout on this Mac; superseded. Row 12's task note is written (`plan/tasks/ONE_ORG_PER_READ.md`); **your next task: review its Stop 1.** The measure and
every-load worktrees are removed (Kylor, 2026-11-05: nothing running).

**History, the measure Stop 2 review (done):** against `plan/tasks/MEASURE.md`, `PATH.md` and the Stop 1
conditions:
- every case from the Stop 1 page is built, or written as a spec only for next- and later-stage skills;
- only the assertion today's rule misses is soft, each with its baseline tag; hand answers pass `--strict`; no
  expectation was edited to pass;
- the `rules/run_rules.py` change touches no rule's output (the 49 existing rule results are unchanged);
- `evals/BASELINE_v3.md` has one line per case with its rule and version: caught, missed, or not visible (and
  whether the agent says so); the release record was regenerated; both suites, the path gate and the name scan pass;
- then send a fresh reviewer with `plan/REVIEW_PROMPT.md`.

**Reviewer pastes:** tell the reviewer to read `plan/REVIEW_PROMPT.md` itself (Kylor asked not to paste whole files),
say which checks don't apply, and that its reply to the worker is only "stamped, merged at <commit>". It must never
propose task notes or handoff edits. A reviewer that makes a fix itself can't stamp it; send a fresh one.

**Open items (track; don't re-ask):**
- **Kylor's decisions:** ERP read access; the client alert channel; who verifies F22's NetSuite export; whether to
  tell engineering that F22's Hold for Confirmation orders and Quotes go into NetSuite as Sales Orders. That last one
  was confirmed in code at `3b499ac27`: `app/services/netsuite/` has only a salesOrder path.
- **Orchestrator harness items:** fix queue row 13 (server limits as facts); the claim-check gaps (row 6).
- **Skills and memory notes:** audit conflicts 11 to 24. The orchestrator drafts each edit for Kylor's yes; the
  reference they cite is now corrected. Not started.
- **Kyla's reads** of the three-card and pictures pages: still pending.
- **Stale worktrees:** audit, foundation and importer-docs removed (Kylor's yes). `../supercat-data-ops-skills-doc` can go too, now merged.
- **Two commits on main from another session** (`d7c1a45` iCloud private folder, `2362854` step 4 in the SFS ticket shape) changed PATH.md; assumed Kylor's, told him 2026-11-04.
- **F21's spam-marked inventory emails are a non-issue:** the inventory loads kept landing every weekday through
  Nov 4. Corrected 2026-11-05 from read R1: the loads run at about 10:11 UTC, right after the email arrives; the
  ~05:05 events are empty (no file block). The earlier "5 hours before the email" was wrong; the conclusion holds.
- **F32's imports stopped Nov 2 with five files left** (Product Engineering Reality, Nov 5; raised by the every-load
  worker): a CEO-page claim, so check the org's own state for that date before any case relies on it. It belongs to
  "Is every feed still arriving?" (fix queue row 11), not row 2.

**Private addenda:** `~/scratch/dataops/private/ORCHESTRATOR_ADDENDUM_2026-11-04b.md` (second orchestrator) and
`..._2026-11-04c.md` (third: the skills doc and measure Stop 1 decisions, Kylor's verbatim notes, the session map).

## 1. Kylor's goal (check every task note and every review against this)

**`PATH.md` is the frame, and it loads into every session automatically.** It holds the strategy slice, the research
board's gate, Felix's method, the step-by-step path (one step is NOW) and the gate every session follows. Before any
task note or "what's next" answer, re-read it; never answer from `plan/FIX_QUEUE.md` alone (Kylor, 2026-11-04: "only
part of the goal is being worked on"). Update the NOW marker when a step finishes. The rest of this section is the
history behind it.

In his words (2026-11-04, name-free; the verbatim notes are in the private addendum):

- "take a significant amount of time to read ALL of this in detail ... this is possibly mission critical to make this
  data ops agent a **commercially ready agent in the coming months** and using all of the **Felix learnings** and work to
  be **elite and build it right from the jump**."
- The Felix headline he cares most about: **"Felix Skills: I think this is a significant breakthrough"**. A skill (for
  us: a check) is the unit of work. A shared harness (facts, checks, context, release) is built once and every skill
  inherits it. Tests decide when a skill ships. Each skill lists what it needs from the harness, blocking or boost, and
  that list sets the build order.
- The second headline: **"Division of labor"**. Clear lanes: neither lane changes the other's implementation; when work
  crosses, they swap the contract and a commit id. Ticket branches go into an integration branch, and a merge is not a
  release.
- "I don't want there to be disconnect with work done and work moving forward". Hence the audit (section 4).

**His two corrections today. Never repeat these.**
1. **No pricing or "who pays" talk.** "nothing is built or commercial and should even be contemplated before we have
   anything built ... we don't even know who pays for what for felix right now." Monetization is the long-term
   *reason*. Who pays is parked.
2. **The job is every import event, and integrations are "not yet", never "never".**
   - Cover errors, warnings, rows and files refused, partial loads, feeds that stopped, orders that didn't land,
     pictures that failed. Not only silent deletions.
   - Judge each change for intent: a client removing discontinued products is normal; an accidental wipe is not.
   - **North star (future):** the agent runs the client's integration itself (reads the ERP, maps to eCat format,
     loads), replacing hand-built pipelines, a client's own data-ops person, and third-party integrators. His examples
     are in the private addendum.
   - "Read-only" and "no integrations" are true *for now*. Write stages, today / next / later; never a permanent
     "this agent is not X".

**The commercial anchors Kylor expects the charter to carry (2026-11-04; not pricing):**
- **The truth-layer strategy** (`/projects/agentic-commercial-truth-layer-strategy`, saved in
  `~/scratch/dataops/review/`):
  - product truth and catalog operations are the root wedge;
  - "read first, write later";
  - "the moat is not the connector layer; it is the canonical commercial schema, the rule layer, the review loop, and
    the propagation logic".

  Our harness (typed facts, check rules, golden set, Kylor's review loop) is that moat in miniature, and the charter
  should say so. The north star (running the pipe) is the "write later" half.
- **The research board's own build gate for this agent** (agent-research, newest edition): "data available to
  prototype, after a customer-self-monitorable golden set and an alerting channel". The board defines it as a monitor
  the client's own admin operates. So the alert-channel decision is the gate to anything client-facing.
- **The neighbours on the same board,** and where "next" and "later" grow: Pricing & Availability Truth (tied at the
  top) and Product Ingestion & Normalization (the north star's home).

His standing complaint: **"I just can't keep having to overcorrect this drift or oversight."** Your job is to catch
drift before he has to.

## 2. How Kylor works (binding)

- **Plain words, verdict first, short.** He's confused by internal codes. In chat say the real client name, not the
  F-code. Say "the customers check", not "CR1" or "BC-DO-11". If you must use a code, say in words what it is.
- **Real client names in chat and private pages only, never in the repo.** Repo uses F-codes; the key is private.
- **No homework.** Run checks yourself. Ask only decisions that are his: one question, recommendation first.
- He judges by output. He reads private pages in Chrome (`open -a "Google Chrome" <file>`).
- **Every paste you give him says exactly where it goes:** which session, whether fresh or existing, and when.
- Tell him before more than 5 live reads. Don't add tests or version bumps unless they come from his feedback, Kyla's,
  or a real read.
- Never contact a client or tell clients about existing issues. Nothing outward (Slack, email, Jira, a push to a
  company repo) without his yes.
- The repo stays in his personal GitHub until at least after Dec 1. No port and no PRs to agent-factory.
- No multi-agent fan-out (subagents, workflows) without stating the cost and getting his OK.
- **Hand yourself off before you drift:** once your context has been summarized once, update this file and write a new
  dated private addendum (his verbatim notes, the session map, any pending paste), commit, and give him the paste for a
  fresh orchestrator. The outgoing one drifted after two summaries.

## 3. What exists (the stack, top to bottom)

| Layer | Plain meaning | Where |
|---|---|---|
| Charter | The principles: the job, the results, where it's going, what it must never do | `CHARTER.md` (approved by Kylor 2026-11-04, merged `e712d49`) |
| Position | Where the agent sits in SuperCat's strategy, the agent factory, and next to Felix | `POSITION.md` |
| Truth about SuperCat | How each import really behaves, proven in server code | `IMPORT_BEHAVIOR.md` (pinned to supercat_server `3b499ac27`), plus the `supercat-foundation` skill |
| Harness | Shared plumbing every check runs on | `rules/facts.py` (every number is a typed fact: id, value, subject, metric, scope, period, source, the same fields as Felix); `rules/claim_check.py` (Felix's claim rules: drops any sentence it can't back; a dropped required part fails the card); `rules/load_ledger.py` (one shared read of the import log, counted server-side); `checks/*/check.yml` (one file per check, in Felix's skill-file shape); the golden set on the factory runner; `releases/build_record.py` |
| Checks | The agent's jobs (Felix's "skills"): ten built | `checks/`, `rules/RULES.md` |
| Plan | What's next and why | `plan/DATA_HEALTH_POV.md`. The agent is internally the "Data Health Monitor", a name that never reaches a client |
| Sources and authority | Every source, and which one wins on a conflict: Kylor > live read > server code > Confluence > CEO System pages (which accounts matter, not what's true) > the strategy blueprint (direction only) | `CONTEXT.md` |

Tests (from the repo root, both must pass): `python3 -I agents/data_ops/rules/run_rules.py` and
`python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json`.
On `main` at `685bf0a`: rule output 49/49, golden set 194/194, and the claim check drops 0 of 622 card parts.

**Felix, what we took and what we skipped.** Felix lives in Rails on supercat_server branch **`felix/local`** (read at
`bc649401d`). `spike/ecat-web` has no Felix commits since Oct 27 (it is the active branch for SFS tickets), and agent-factory holds only Felix's skill files and evals (read
at `944c7a34`). We took the shapes: the typed fact, the claim rules, the skill file, an honest "not built" list in the
release record, and branch per session. We skipped everything that needs a model: the model loop, Langfuse, prompt
serving, retries, five repeats, a model judge, slot streaming. Felix itself is unproven: its Nov 4 real-model test
dropped most of the Prep answer. Copy only merged, tested Felix code, and pin the commit. The full Felix docs (they name
people) are private in `~/scratch/dataops/review/felix/`.

## 4. Where things stand, and your first task

**Now (2026-11-04, later):** the audit was stamped and merged (`e712d49`). Its fixes are queued in `plan/FIX_QUEUE.md`.
Row 1, the importer-docs fix, has its task note in `plan/NEXT_SESSION_PROMPT.md` (branch `do/importer-docs`). Your
job: review its stops, then write the next row's task note. The text below is how the audit went; keep its
"carry forward" lessons.

**Done 2026-11-04:** the foundation (harness) session. Stamped by a fresh reviewer and merged to `main` at `91eba8b`.

**Running now: the audit**, branch `do/audit`, worktree `~/repos/supercat-data-ops-audit` (head `f67c33d`). Task note:
`plan/NEXT_SESSION_PROMPT.md` on that branch. It has two parts:
- **Part A, the charter (Stop 1):** a redraft on the private page `~/scratch/dataops/private/reports/charter_draft_2026-11-04.html`.
  - **Round 1** drifted into who-pays. Kylor parked it, and the session redrafted in CONTEXT.md's order of authority.
  - **Round 2** narrowed the results to "nothing lost quietly" and had a permanent "doesn't build integrations" line.
    The outgoing orchestrator's correction was sent, and the session applied it (`ea245de`): every import event
    judged for intent, and "where this is going" in three stages in place of the scope line.
  - **Round 3 (latest, `f67c33d`):** the session fact-checked the draft against Fathom call summaries and HelpScout
    (summaries only, not full transcripts). It fixed one wrong line, added real examples, and is waiting for Kylor's
    approval. Its output and findings are verbatim in the private addendum.
- **Part B, after Kylor approves the charter:**
  - every check gets a verdict: keep, fix or retire;
  - every claim about SuperCat's behaviour, in our docs, Kylor's memory notes and his `ecat-*` skills, is checked
    against `IMPORT_BEHAVIOR.md`;
  - the handoff's "For the audit" list is worked through;
  - the north-star sources still to read (now in the task note, in codes): the NetSuite order exporter code, the full
    F22 call transcripts, the ERP pulls SuperCat runs, and F21's daily inventory email question;
  - mechanical commits only;
  - **output:** one ranked fix list on a private page. Kylor picks the fixes.

**Your first task:**
1. Read the round-3 charter page and the audit's task note on `do/audit` yourself.
2. Check the draft against section 1:
   - every import event, judged for intent;
   - "where this is going" in three stages, with the north star and "not yet", never "never";
   - no pricing;
   - built in CONTEXT.md's order of authority;
   - plain words.
3. Check round 3's new claims against their sources, at least two by hand: the HelpScout email where Kylor found the
   inventory overwrite (Oct 12), and one of the intended-removal examples.
4. Look up the full name of F55 (its shortname is in the private key) yourself, with one SELECT on organizations by shortname. Don't ask
   Kylor; the audit needs it. Add the name to the private `fixture_orgs.md`.
5. Give Kylor either "approve" or one paste of corrections for the audit session.
6. When he approves, the audit goes on to Part B. Review its Stop 2 the same way, then give him the reviewer paste
   (section 5).

**What round 3 changes for the plan (carry these forward; don't let them drop):**
- **Today, Kylor is the early warning, not a check.** He found the two-brand inventory overwrite by hand (his Oct 12
  email). The charter says so, and it's the clearest case for why the agent exists.
- **"Sent" isn't enough.** F22's problems were mostly orders that reached the ERP but landed wrong: wrong document type,
  missing freight, duplicate customers, the PO field holding our order number, an order blocked by two customers sharing
  an email. None of this is visible from our side without ERP read access. That raises the priority of Kylor's open
  decision on ERP read access (section 7).
- **Intended removals are real and common.** Real examples are in the addendum: zero-stock clean-outs, discontinued
  parts, retired SKUs. Any check that flags removals must judge intent first.

**Add these to the audit if its task note doesn't already have them (check `f67c33d`):**
- Part B: rewrite the plan's order of work and the task notes against the approved charter. Covering every import
  event means the next checks may not be "products wipe" first.
- Part B mechanical: list `plan/ORCHESTRATOR_PROMPT.md` as current in `CONTEXT.md` and `plan/README.md`, and move
  `ORCHESTRATOR_HANDOFF.md` to history.
- Part B: correct the older sources round 3 found stale. The research board listed two order tickets as open (F30,
  F26/F27); both are closed, and F30's order never reached our servers.

**After the audit:** Kylor picks fixes, and each fix is its own worker session. Then new checks resume, in the order
the rewritten plan sets. "Products" was next under the old plan; re-rank it against the charter first. The likely
biggest fix is moving the nine older checks onto typed facts (only the customers check uses them fully).

## 5. The process (one check or one item per session)

- **Worker sessions** start fresh from a paste you write. They work on their own branch, `do/<item>`, in a git worktree
  when another session is in the folder. They stop twice: **Stop 1** after the first read or plan (no code), **Stop 2**
  when built (both suites green, branch pushed, not merged, a private page open for Kylor).
- **At each stop** Kylor pastes the report to you. You verify it yourself:
  - `git fetch`; read the diff;
  - run both suites;
  - run the name scan on every tracked file, and grep the branch diff for real names from the private key and for
    staff names;
  - check one or two of its claims against server code (`git show`) or the raw read in
    `~/scratch/dataops/private/raw/`.

  Then give Kylor a reply to paste back.
- **After your Stop 2 review is clean**, give Kylor the paste for a **fresh reviewer session**:
  `plan/REVIEW_PROMPT.md`, plus the worker's reports and your fixes. A stamp merges the branch to `main`. Read the
  reviewer's suggested reply before Kylor uses it: today one would have told the worker to rewrite the task note for
  the old plan.
- **Task notes are yours.** Workers must not rewrite `NEXT_SESSION_PROMPT.md` when you already have. Say so in your
  pastes.
- **Shared files are yours too:** the harness files, the `check.yml` shape and the release record. Workers propose
  changes; they don't edit them.

## 6. Traps that cost real time (don't repeat)

- **Drift from your own wording.** Both of today's charter drifts came from the outgoing orchestrator's task note
  ("who pays"; "wipe guard" framing), not the worker. Re-read section 1 before you send any task note.
- **Cut text:** `left(data, N)` caps the text, so counts taken from it are wrong ("63 a day" was really 897–936).
  Count server-side.
- **The name scan misses short forms** of client names. Grep the staged diff for the names in the private key every
  time. Chain commits with `&&`, never `;`. Real customer and item numbers go private only.
- **zsh doesn't split a `$VAR` holding several paths.** Pass paths to git and the name scan one by one.
- **One working tree, many sessions.** Never `git add -A`; stage by explicit path, after `git status`. Never bare
  `git stash`.
- **Replays vs now:** a card dated in the past must not quote a later count. The claim check's one-date rule catches
  it; still look.
- **Rows aren't customers** (508 rows = 363 customers). A file reader line it can't parse is skipped with only a
  warning, so error counts miss it (`IMPORT_BEHAVIOR.md`).
- The MCP Postgres validator rejects `%`, `E''`, LATERAL regexp and some `LIKE`/`||` shapes. Use `strpos`, `concat`,
  `chr(10)`. Correlated SQL over thousands of rows times out at 30 s; pull lists and match in Python.
- Pages for Kylor are local HTML, **never published with the Artifact tool**, never committed.

## 7. Open items (don't re-ask; track)

- **Update 2026-11-04 (audit at Stop 2, with a fresh reviewer):** the audit's fixes are queued in
  `plan/FIX_QUEUE.md`, in order. Kylor's call: the importer-docs fix first, then "every load accounted for", and every
  other fix still runs after them. Nothing leaves the queue without his say. Write each worker's task note from the
  top row; move rows to Done on merge.

- **Kyla's reads** of the three-card page and the pictures page: pending.
- **The plan's three open decisions for Kylor:** ERP read access, which channel client alerts go out on, and who
  verifies F22's NetSuite export in production.
- **The handoff's "For the audit" list:**
  - CEO-page signals: F28's customer and product imports failing and its image feed overdue; F22's missing freight
    charge; F15's fix still unconfirmed;
  - lines the file reader skips with only a warning;
  - F51's products file refused whole on Nov 4;
  - vague fact names;
  - the nine untyped checks.
- Decided: the agent's design is "scheduled synthesis report", internal lane first; it stays in the personal repo
  until after Dec 1.

## 8. Standing rules (full list in `SESSION_HANDOFF.md`)

- Read-only everywhere else. Postgres: SELECT only, under 30 s, a LIMIT, a date window, one org per query. Fleet-wide
  reads are Kylor's call.
- Company repos (supercat_server, agent-factory, supercat-4.0) at `~/scratch/dataops/`: `git fetch` and `git show`
  only.
- Every claim is Verified (with its source) or Inferred. A check that couldn't run is NOT CHECKED, never a pass.
- Golden set: write with `json.dumps(d, indent=2, ensure_ascii=False)+"\n"`, keep a history copy, regenerate the
  release record with `releases/build_record.py`, never edit hashes.
- No dates as targets. Update `plan/SESSION_HANDOFF.md` after every push to `main`.
- Never read or print a secret.
- Memory notes live in `~/.claude/projects/-Users-kylorjohnson/memory/`. Read `dataops-north-star-runs-the-pipe`,
  `dataops-dhm-pov-2026-11-03`, `dataops-client-card-bar`, `dataops-read-ceo-system-first` and
  `felix-where-it-actually-runs` before your first reply.

## 9. Start

1. `cd ~/repos/supercat-data-ops && git pull --rebase`; `git fetch`; `git worktree list`. Run both suites on `main`.
2. Read `PATH.md` (already loaded), this file from section 0, the four private addenda
   (`~/scratch/dataops/private/ORCHESTRATOR_ADDENDUM_2026-11-04.md`, `..._2026-11-04b.md`, `..._2026-11-04c.md`,
   `..._2026-11-05.md`),
   `CHARTER.md`, `plan/SKILLS.md`, `plan/tasks/MEASURE.md`, `plan/FIX_QUEUE.md`, the measure Stop 1 page
   (`~/scratch/dataops/private/reports/measure_2026-11-04.html`) and the handoff's "Current state". Run
   `plan/check_path.py`.
3. Reply to Kylor in a few lines: what's running, and that you're ready for the measure step's Stop 2. Plain words,
   verdict first, and don't re-ask anything in section 0's open items.
