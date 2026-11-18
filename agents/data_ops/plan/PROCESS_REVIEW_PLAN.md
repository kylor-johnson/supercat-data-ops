# Process review plan: what data ops takes from Felix so the next round is shorter

Written 2026-11-18 by a process-review session, on branch `do/import-account` at `d7c03ffad` (pulled; up to date
with origin), worktree `~/repos/supercat-data-ops-import-account`. Kylor is the only stakeholder. This is a plan. Nothing
in it has been applied. A later session runs it without the prompt that asked for it.

**Verdict: COMPLETE.** Every required source was opened. Nothing is MISSING.

---

## 1. Read log

**Felix working doc.** The long copy:
`~/.cursor/projects/Users-kylorjohnson-repos-supercat-4-0/attachments/33d9bc20-6973-4df8-b773-dc7c59e383ae/Felix_v1_Execution___Working_Doc_401231dbcd70805dba9cf67abc094317.md`,
10,155 lines (dated Nov 18 09:09). The shorter copies in `~/scratch/dataops/review/felix/` (2,652, 4,173 and 4,317
lines) were not used.

| # | Heading (line) | What it says |
|---|---|---|
| F1 | FELIX IN PLAIN ENGLISH through "Questions to ask, and red flags" (5–300) | Every mistake becomes a test with its opposite, written before the fix; change one thing and measure; "we fixed it in the prompt" for a number mistake is a red flag. |
| F2 | EVALS IN PRACTICE (423–462) | Every case names the one layer that caused the mistake, or a failing score only says "Felix is bad"; don't fix in the wrong layer because it is the part you can touch. |
| F3 | ESTABLISHING EVALS BASELINE (464–544) | Three scoring layers (code, judge, human), every failure paired with its opposite, a baseline that changes nothing, and fixed launch gates kept apart from quality bars set after the baseline. |
| F4 | Felix recalibration point of view (546–662) | Code writes the facts and the model writes the judgment; trust that lives only in prompt text (about 100 "never" lines) is not trust; a fact reference must carry subject and window. |
| F5 | Felix Skills: I think this is a significant breakthrough (663–920) | The five-part skill, blocking versus boost, deterministic authority versus constrained judgment, a fact reference that still needs subject, metric, scope, period and provenance, the harness backlog, and the second skill being cheaper than the first. |
| F6 | Optimal Execution Sequence §1 (1263), §8 (1453), §9 (1475); "One coding-agent session: the handoff" (1538); "smallest reviewable proof" (1552) | Progress is four proofs, not tickets; protect claim verification and the connected journey; the weekly review asks four questions; each PR answers one review question; merge is not promotion. |
| F7 | Felix — SFS-86 / F04 §2 (2178), §5 (2264), §6 (2296) | Start from the job, not the tool payload; every counterexample has an opposite; "a checker that suppresses every useful claim is not a successful checker"; hard factual gates and the judgment rubric are scored apart. |
| F8 | Thursday Execution & Evaluation Ownership §4B, §4D (3577–3658), §6 (3670), §7 (3689) | Three evaluation layers; offline fixtures, deterministic tests, real-model runs and release acceptance are different proofs, never presented as one another; three distinct states of done. |
| F9 | FELIX ANSWER EXPERIENCE §1 (5256), §3 (5310) | Factual structure and editorial structure are different things; what stays deterministic is access, values, claim support and rendering; what to lead with is judgment. |
| F10 | "North Star experiences should become the primary organizing principle" (5983–6400), incl. three-level model (6012), reference versus oracle (6135), "What I would not do" (6377) | Experiences are what gets accepted, skills are how it is built; a North Star is a reference, not an exact template; don't make every North Star a runtime object. |
| F11 | "The adversarial review — where this design could fail" (7964–8040) | Impose a complexity budget; the checker cannot prove judgment, so factual authority is a hard gate and quality is scored separately, neither compensating; don't overfit to one sample. |
| F12 | "Patterns in misses from stop b1 testing" (9627–9722) | Numbers were guarded and words were not; extend the numbers rule to words; "if the right answer never changes, Rails writes it"; screenshots test looks, not behaviour. |
| F13 | "Candidate-based acceptance and correction model" (9869) and "Cross-cutting execution principles" (9904) | Freeze first, score second, fix third; the candidate does not change while scored; one approved, finite fix list; no acceptance by exception. |
| F14 | Excluded, opened only to exclude: GROK LEARNING TRACK (319), PROMPTS TO LANGFUSE (381), CONTROLLED LOCAL TESTING and the Field Kit (2838–3300), WP03-0A Rails instruction (9183), Show/Visit Prep/Prep/Similar/Attention skill drafts (6981–7560), G1–G7 and the Dec 1 calendar (1168, 9888) | Langfuse prompt moves, local Rails setup, commercial selling skills and release cohorts: Felix's runtime and commercialization, not method. Excluded below. |

**Data ops, from the worktree on `do/import-account`.**

| # | Source | What it says |
|---|---|---|
| D1 | `CHARTER.md`, north star, "Where this is going", "The loop to avoid" | 1.0 is read-only and its lead output is one page per client accounting for every import both ways; mapping a client's export is 3.0; work that improves a card without moving a client's import account is the loop to avoid. |
| D2 | `PATH.md` §3, both tables | The main track has one NOW (5b, the import account), but its state text still says "v0.2; not yet re-verified"; the skill table sends Skill 10 (mapping) as "next / later" and "Second track, first item", disagreeing with the charter's 3.0, and Skills 1–5 still point at "step 4", which is done. Stale since 2026-11-13. |
| D3 | `plan/SESSION_HANDOFF.md` | Titled "current state only" but holds 6 blocks titled "Current state" (Nov 18, Nov 17, Nov 13 twice, Nov 12, Nov 11 late) and 13 "Earlier state" blocks. NOWs or next actions per current-state block: Nov 18 "process review, then Kylor freezes, then a fresh orchestrator"; Nov 17 "builder on v0.6, verifier until six of six"; Nov 13 eod "nothing in progress, waiting on the dry run"; Nov 13 "NOW: IMPORT_ACCOUNT.md, waiting on the L1 dry run"; Nov 12 "builder fix then verifier" (no NOW word); Nov 11 late "NOW: PLAIN_OUTPUT and TICKET_CENSUS in parallel". Earlier blocks carry eight more NOWs. |
| D4 | `plan/ORCHESTRATOR_PROMPT.md` §2, §4, §4b, §5 | §2's start reading is about 15 files plus the Nov 6 Felix extract "after line 2653"; §4 runs four session kinds (orchestrator, worker, verifier, reviewer); §4b's question 0 asks which import-account line moves; §5 repeats dated history and still says "step 3 is NOW". Line 55 states 150k to 350k tokens a round. |
| D5 | `plan/REVIEW_PROMPT.md` | A fresh reviewer runs suites, diffs the golden set against main, scans names, sorts findings three ways (LOCKED 29) and merges only on its own stamp. |
| D6 | `plan/VERIFIER_PROMPT.md` | A fresh verifier re-derives every number, name, date, cause and step from saved reads and server code, marks each page, runs the suites and name scan, and never rewrites wording. |
| D7 | `plan/LOCKED.md` items 29, 45, 49, 51, 52, 53 | 29: wording that isn't wrong is never fix-now; 45: three parts and correctness verified before Kylor reads; 49: the per-client import account leads; 51: the stages run the plan; 52: rhythm per file, five status words, attention first; 53: his Nov 18 words win over 52 (Manual import, Live, pictures and stories are Confirm, issue-first rows, open ticket on the row, drawn reply boxes, subscriptions and HubSpot read first), "added by the builder on the orchestrator's instruction". |
| D8 | `plan/FELIX_PARTS_MAP.md` take/skip list and the map | The take list (typed facts, test lines with opposites, release record, read limits) still holds; line 83 already says the "has today" column is historical. |
| D9 | `releases/data-ops-v0.yaml` and `releases/data-ops-v0.notes.md` | yaml: R1 implemented, R2 implemented, R3 draft, R4 not implemented, R5 implemented, R6 not implemented; C1 draft, C2 implemented, C3 draft (regenerated at `4b7b26629`). Notes (last changed Nov 4, `064d24567`): R2 "recipe draft", golden set 78/78, six rules. They do not match. The yaml's own evaluation block also says 194/194 and RESULT_v0.26, hard-coded in `build_record.py:217–219`, while the golden set has 472 cases. |
| D10 | `plan/GRADING_RUBRIC.md` | The rubric is scored apart from the tests: "a passing suite never fills a score, and a good score never excuses a failing test"; since LOCKED 45 Kylor answers only understand / send / change. |
| D11 | `COMMUNICATION.md` through "Words we don't use" | The client's admin is the reader; what's wrong, why it matters, how to fix it; a table of banned internal words. Changed only through a LOCKED item. |
| D12 | `plan/KNOWN_LIMITS.md` row 21 | `no_bare_numbers` passes any digit equal to any cited fact's value, so an uncited number that matches a cited one survives. |
| D13 | `rules/facts.py`, `rules/claim_check.py` (and `Page.say()` in `rules/import_account.py:507–531`) | A fact carries subject, metric, scope and period, but a claim's `about` binds only subject kind, subject name and scope; metric and the sentence's period are never compared; a matching digit passes. On the import account, `say()` builds `about` from the sentence's own cites, so the subject test can't fail there. |
| D14 | `plan/SKILLS.md` to the job matrix intro; search for an experience layer | Five-part skills, blocking versus boost, F·P·O·H scores; no experience layer above skills in current files; the only one is `plan/history/EXPERIENCE_NORTH_STAR.md`, which is history. |
| D15 | `plan/EVIDENCE_TEMPLATE.md` | One record per increment from Felix's Friday package; built, validated on real output and accepted kept apart; judgment and experience a separate section. |
| D16 | `checks/BC-DO-09/check.yml` | The feed-stopped check is still untyped (claim check runs only status words and banned words on it), frames feeds as daily, and lists its harness needs as blocking or boost. |
| D17 | `plan/tasks/IMPORT_ACCOUNT.md` through "Stops"; the three v0.6 rulings sections (round 1, sixth pass, seventh pass); "Stopped after three rounds"; "v0.7" | Lines 14–16 call the Nov 13 L1 dry run "the target"; "Kylor on the dry run" (line 101) is still empty; the rulings fixed facts one pass at a time; the stop records L1's fix wrong three passes running; v0.7 holds his nine calls and the reads he allowed. The status line at the top is still dated Nov 13. |
| D18 | `evals/VERIFY_2026-11-17e.md`, `VERIFY_2026-11-17f.md`, `VERIFY_2026-11-18a.md` | Results 0, 3, 4 of 6; sorted below. |
| D19 | `~/scratch/dataops/private/runs/import_account_2026-11-11/import_account_2026-11-11.html` (Nov 18 10:43) | The v0.7 L1 sample sits inside the six-page file that every rebuild overwrites (evidence record's Rebuild section). It is not saved anywhere else. |

**What the three passes found, sorted.**

| Pass | Wrong fact | Fix step that could not work or stopped short | Wording or layout |
|---|---|---|---|
| Sixth (0 of 6) | 5: L1 item count 126 vs 125; L2 "hasn't sent" (it was sent and refused); L3 "during the build"; L5 "hasn't sent"; L6 one number for 30 updates | 3: L1 Resend fails until the nightly customers update; L5 no step for a partial order already in Business Central; L2 menu path | 6 notes, mostly rulings on "added or changed" and the zero sentence |
| Seventh (3 of 6) | 0 (plus 4 can't-check sentences: a zero the read window forced) | 1: L1 needs Customer # filled (and a default tax code) | 7 notes: one fact (a quote counted as an order), one fix-step clause (ship-to code must exist in Business Central), five wording |
| Eighth (4 of 6) | 1: L2 picture sync called "by hand" when the products import starts it, so its status rule rested on nothing | 1: L1 needs a full billing address too | 9 notes: one fix-step clause (customer active, not a sub-customer), two now settled by his Nov 18 calls (inventory "skipped", pictures status), six wording |

What a reader would have acted on: the fix steps (L1 three times, L5's partial order, L5's ship-to code) and the two
"hasn't sent" sentences, which tell support the opposite of what to do. That is about 8 items across three passes.
The counts (126, -31747), the build date and every wording note would not have changed what a client or support did.
None of the passes would have caught "too in the weeds"; one reading by Kylor did.

**Other repos** (fetched first; read with `git show` only).

| # | Source | What it says |
|---|---|---|
| R1 | agent-factory `origin/main` `8d13fb48` | `agents/sales_assistant/skills/` exists (prep, show, similar, attention, product_answers, visit_prep, my_book, cannot_answer, and the standard docs); no `experiences/` tree anywhere; `standards/adr/006-runtime-harness.md` exists (accepted, ratified Oct 27); Felix release records live in `agents/sales_assistant/releases/` (21 files, e.g. `felix-local-wp03-parity-candidate.yaml`, `felix-ecat-web-sfs96.yaml`). |
| R2 | agent-factory `agents/sales_assistant/CANON.md`, "Authority order" | OVERVIEW, then compiled doctrine, CONTRACT, the job pipelines, SKILL.md, evidence, topology, simulator, Brent's spec, the production plan, the handoffs; "a passing test cannot overrule a higher authority". |
| R3 | agent-factory `standards/adr/005-the-intent-seam.md`, Decision | "A frontier model never selects the job"; unmapped is a first-class outcome; no quiet fallback to free-form answering. |
| R4 | supercat_server (clone `~/scratch/dataops/supercat_server`, fetched) | `origin/master` `77d65e340` has no `app/services/rep_assistant/claims/`; `origin/felix/local` `629acd4f1` has it (68 files). `docs/FELIX_LOCAL.md` §1 on felix/local: the local Felix runs the real app in Docker on a pinned saved snapshot, with Langfuse and Anthropic online. Not ported. |
| R5 | `~/repos/supercat_ds` (origin `fc8b4329`, GitHub `SuperCatSolutionsLLC/supercat_ds`) | Design system 4.9.0: tokens, components and app pages for every SuperCat screen; products consume a release and never copy its CSS. Data ops has no screen a client sees, so it needs none of it now. |

---

## 2. Verdicts

**The six process claims.**

1. **One current-state block in the handoff; older blocks to history the same day; orchestrator section 5 becomes a
   pointer. ACCEPT, amended.** The handoff holds 6 current-state blocks and 13 earlier ones under a title that says
   "current state only", and orchestrator §5 still says "step 3 is NOW" (D3, D4). Amendment: the frozen page's field
   is a copy outside `runs/`, with its sha256, because every rebuild overwrites the file the sample lives in (D19).
2. **The fresh orchestrator's reading list. ACCEPT, amended.** §2 today asks for about 15 files and a stale Felix
   extract (D4). Add two items: `COMMUNICATION.md` through "Words we don't use" (LOCKED 46(c) makes the orchestrator
   judge wording, and this round's question is about wording) and the frozen page itself. Read the task note's "Serves",
   its newest section and v0.7, not all eleven rulings sections. Drop the Felix doc from the start list: what applies
   is in this plan and in `FELIX_PARTS_MAP.md`.
3. **The suites stay; one fresh check replaces the verifier and the reviewer; the first fact pass stays; at most two
   rounds; then he sees the page with what's unchecked listed; leftovers to known limits. ACCEPT, amended.** The
   verifier already runs the suites and name scan (D6); the reviewer adds the golden-set diff, the LOCKED 29 sort and
   the merge (D5); one session can do both. The first pass found 19 wrong claims on six pages (`VERIFY_2026-11-13.md`),
   so it stays. Amendments: the second round re-checks only what changed and every fix row, not whole pages (Felix's
   "rerun failed and affected cases", F13); and only leftovers that don't change what a reader does go to known
   limits. A wrong fact in a lead row or a fix step stays on the page's open list where Kylor sees it.
4. **He freezes the reference page before that check, from pages he already has. ACCEPT.** The task note's only
   target is the Nov 13 dry run, which he never answered (D17, line 101 empty). "Looks fine" on the v0.7 sample is not
   a freeze. The frozen page replaces the dry-run pointer; it is not added beside it.
5. **No new LOCKED wording class; this round builds to LOCKED 52 as amended by 53; the fleet line waits for his pass
   sentence. ACCEPT.** Edit class 49 already covers golden-set changes for 53 (D7). **Item 53 stands as its own item.**
   LOCKED is dated and append-only; 52 records his Nov 17 words and 53 his Nov 18 words, and folding would rewrite a
   locked item. Two small edits: a pointer line under 52 ("amended by 53"), and 53's "the other five keep 52's words
   until Kylor has read the sample" is retired the day he freezes, by a dated line under 53.
6. **PATH's skill table must agree with the main-track table; mapping a client's export sits at 3.0. ACCEPT.** Skill
   10 says "next / later" and "Second track, first item"; Skill 6 says "after Skill 10"; the charter and LOCKED 51(b)
   say 3.0 (D1, D2). Also refresh 5b's state (it says v0.2) and Skills 1–5's "next item" (they point at step 4).

**The fix-step rule. ACCEPT.** A fix step a client will follow is written from the server code's full list of
conditions in one pass, before any check. L1's step was wrong three passes running, one condition further each time
(D17, D18). It belongs in two places: one sentence in orchestrator §4 (the builder's rule), and one line in the check
prompt (the check first asks whether the list of conditions is complete, with a file and line for each). **It deletes
a round.** On the Nov 17–18 record, L1's fix was the only reason L1 failed the seventh pass and one of two wrong claims
in the eighth; written whole up front, the seventh pass would have had nothing wrong on L1. It would not have caught
L2's picture-sync label, which is the status-word rule's job (Felix lesson 4).

**Where the frozen page sits in the round:** Kylor freezes one page before the builder starts; the builder aims at its
shape; the check judges the six pages against it and against the reads; he then reads the six against it.

**What already points at a target:** `plan/tasks/IMPORT_ACCOUNT.md` lines 14–16 name the private
`reports/import_account_dryrun_L1_2026-11-13.html` as "the target", and the Nov 13 handoff blocks wait on "his word on
the L1 dry run". He never gave it ("Kylor on the dry run" is empty). The v0.7 L1 sample (Nov 18) got "it looks fine"
and "too in the weeds". **He has never frozen a page as "I would send this." That is the gap.** No second reference is
created: the frozen page replaces the dry-run pointer.

**Kylor's pass sentence** (his words, written when he freezes the page; nobody else fills this in):

Pass sentence: ________________________________________________

---

## 3. Felix lessons

| # | Lesson | Disposition | Evidence | Smallest edit |
|---|---|---|---|---|
| 1 | What he accepts is the frozen page, not a skill score; skills stay how checks are built; no experiences/ tree | Adopt in this change | F10 (reference versus oracle; "what I would not do"); agent-factory has no experiences/ tree (R1); data ops' only experience page is in history (D14) | Task note: replace the dry-run target lines with the frozen page's path, sha256 and date; add: "a reference, not a template: the builder aims at what leads, what stays quiet and what the reader does, never its sentences" |
| 2 | Two scores; neither repairs the other | Already present | `plan/GRADING_RUBRIC.md` ("scored apart from the tests"); LOCKED 45(c); F7 §6, F11 | No edit. The handoff block names the second score: his send on the frozen page's shape |
| 3 | New import-account lines bind a figure to subject, measure and period | Adopt in this change (the one harness change, §9) | KNOWN_LIMITS row 21; `claim_check.py` `subject_matches` compares kind, name and scope only; `Page.say()` derives `about` from its own cites (D13); F4 finding 2, F5 fact-reference safeguard | `say()` on a v0.7 line takes `about` from the caller (subject kind, metric, and the period the sentence states); `subject_matches` compares metric and period when `about` carries them. Old cards carry neither, so nothing old changes and the golden set is not retagged |
| 4 | Status words trace to a named fact or a server-code line | Adopt in this change, inside the same harness change | LOCKED 52(b) and 53; eighth pass wrong claim 2 (L2 picture sync "by hand", resting on a context line that cites no code); F12 pattern 1; `COMMUNICATION.md` already bans internal words | A v0.7 line's status word (Up to date, Needs attention, Confirm, Manual import, Live, Not set up) is said through `say()` citing the fact its rule rests on: the rhythm fact with its source (`server_code` or `context_record` with a code line), or the row's fact. A status with no cite fails the build |
| 5 | One review question per session | Adopt in this change | F6 ("keep each PR scoped to one review question"); the check prompt today asks everything | The handoff block carries the round's question; the check prompt reads it. This round: does each row lead with the issue, is each file judged by its own rhythm, and does each page lead with what the frozen page leads with? |
| 6 | Freeze, then score, then a short fix list; nothing changes while he scores | Adopt in this change | F13 (Candidate 1 freeze; "no implementation changes on the frozen candidate") | Orchestrator §4: while Kylor reads, no builder runs on the branch; his notes become one numbered fix list in the task note; one bounded fix round |
| 7 | The next check is cheaper because it inherits the harness; anything added names what it deletes | Write as one sentence of doctrine; do not build | F5 §4, F6 §9 ("are we reusing the harness") | Orchestrator §4, one sentence. This plan's own additions: the merged check deletes the reviewer session; the conditions rule deletes a round; the binding rule deletes a class of finding. It adds no role, no prompt and no LOCKED class |
| 8 | "Where do things stand" is four answers, suite totals underneath | Adopt in this change | F6 §9 | Orchestrator §5 (the pointer) holds the four questions: what the agent can do now that it couldn't last time; whether a pinned case got better and nothing else dropped; whether this check reused the harness; the single constraint |
| 9 | New golden cases name the page they serve and the layer they test | Adopt for new cases only | The newest cases put the client code in `primary_layers` (`IA-52-confirm-wrong`: `['L1']`); F2 ("every case should name its layer") | New cases: `primary_layers` holds the harness part (R1, R5, R6); `scenario` opens with the page ("L1 frozen page: ..."). Existing 472 cases untouched |
| 10 | Mark a page historical where it disagrees with the yaml | Adopt in this change for the notes; already present for the parts map | `FELIX_PARTS_MAP.md` line 83 already says so; `data-ops-v0.notes.md` disagrees with the yaml (D9) | One line at the top of the notes: "Historical (2026-11-04). The yaml is current; where they differ, the yaml wins." The yaml's own stale 194/194 line goes to KNOWN_LIMITS, not fixed here |
| 11 | The six rerun clients stay the sample; the fleet comes after his pass sentence holds on the frozen page | Adopt in this change | Nov 17 handoff: fleet line "after v0.6 passes a verifier and he has re-graded"; F11 (overfitting) | Handoff block: the fleet line's gate becomes "his pass sentence holds on the six pages" |
| 12 | A sentence whose right answer never changes stays in code; whether a file needs a person is LOCKED 52 as amended by 53 | Already present | No model writes any page; every sentence is a template in `rules/import_account.py`; F12 pattern 3 | No edit |
| 13 | What leads and what collapses comes from the frozen page; no composer | Adopt in this change (same edit as lesson 1) | LOCKED 52(c) sets the layout; F11's complexity budget; F9 §3 | No composer. The builder reads the frozen page's order of rows; covered by the lesson 1 pointer |

---

## 4. Exclusions (one line each)

- **Langfuse, prompt promotion, an LLM judge, streaming, traces as a product:** there is no model; the run record that
  cites its fact ids is the trace this agent can afford.
- **The Rails assistant on master or felix/local, its fact registry, its claim checker, Docker, the Field Kit:** the
  claims folder exists only on felix/local (R4); our `facts.py` and `claim_check.py` are already ports of its shape.
- **supercat_ds components, CSS or lint:** the output contract is what leads, what is a fact and what is a judgment;
  the visual system waits for a client surface. Adopting it later is not harder: there is no client surface to
  migrate, and Felix itself stalled when its component system outgrew the experience (F11 objection 6).
- **Chat, a front door, multi-turn memory, writes, working confirm cards, cohorts, billing, G1–G7:** charter 1.0 is
  read-only and nothing reaches a client. The reply boxes on the Nov 18 sample stay a drawing (LOCKED 53(e)).
- **Reopening Skill 10 or the eleven-skill roadmap as current work:** mapping is 3.0 (charter, LOCKED 51(b)).
- **A second reader, and sending the three engineering drafts:** his next human steps after the pass sentence holds;
  this plan builds neither.
- **Felix's commercial skill drafts, cohorts and the Dec 1 calendar:** selling content, not method (FELIX_PARTS_MAP
  "Skip").

---

## 5. Files this change will edit (no diffs)

1. `plan/SESSION_HANDOFF.md`. Before: 19 blocks, six called current. After: one block with the fields in §10.
2. `plan/history/SESSION_HANDOFF_LOG.md`. Before: the log up to Nov 6. After: the 18 older blocks appended under a
   dated heading, word for word.
3. `plan/ORCHESTRATOR_PROMPT.md`. Before: §2 lists about 15 reads and a stale Felix extract; §4 runs a verifier and a
   reviewer; §5 is dated history; line 55 says 150k to 350k a round. After: §2 is the list in §8 below; §4 has the
   check loop (§9), the fix-step rule, the freeze rule and the "name what it deletes" sentence; §5 points at the
   handoff block and holds the four questions; line 55 states the cost in §9.
4. `plan/VERIFIER_PROMPT.md`. Before: facts only, the reviewer separate. After: the one check prompt: the round's
   question from the handoff, the fix-step conditions question first, REVIEW_PROMPT's checks 4, 5, 7 and 8 and its
   three-way sort, targeted re-check in round 2, and "a fix row cleared by deleting its steps is wrong".
5. `plan/REVIEW_PROMPT.md`. Before: reviews every stop. After: one header line: used only for a stop with no page
   (orchestrator-only changes); page work uses the check prompt.
6. `plan/tasks/IMPORT_ACCOUNT.md`. Before: status dated Nov 13; dry run as the target; empty "Kylor on the dry run".
   After: status dated; the frozen page's path, sha256 and his pass sentence where the dry-run lines were; "Kylor on
   the dry run" marked superseded in one line; a "Next round" section (§11 below).
7. `plan/LOCKED.md`. Before: 52 and 53 unlinked. After: one pointer line under 52; one dated line under 53 retiring
   "the other five keep 52's words" on the day he freezes. No new item.
8. `PATH.md` §3. Before: 5b says v0.2; Skill 10 is "next / later"; Skills 1–6 point at done or wrong steps. After:
   5b's state as of the freeze; Skill 10 and Skill 6 at 3.0; Skills 1–5's next item is the import account.
9. `releases/data-ops-v0.notes.md`. One historical line at the top.
10. `plan/KNOWN_LIMITS.md`. Two rows: the yaml's hard-coded 194/194 evaluation line (`build_record.py:217–219`); and,
    after the binding rule merges, row 21 gains "new import-account lines bound since <commit>; older cards still
    value-match" (the row stays: it leaves only when a commit fixes it for all).
11. `rules/claim_check.py`, `rules/import_account.py`, their tests, `evals/golden_set.json` (edit class 49, logged,
    history copy kept), and the regenerated release record. The one harness change (§12).

`FELIX_PARTS_MAP.md` is not edited: it already marks its "has today" column historical.

---

## 6. What this change will not do

- Build, verify or rewrite any page before Kylor freezes one.
- Add a LOCKED item, a wording class, a role or a prompt file.
- Retag or rewrite the existing 472 golden cases, or rebuild the claim checker.
- Run any read other than the ones Kylor allowed on Nov 18.
- Start the fleet line, a second reader, or send the engineering drafts.
- Touch main, agent-factory, supercat_server or supercat_ds.
- Copy the frozen page's sentences into the golden set.

---

## 7. Questions for Kylor

None. Everything above was decided from the files. The only things that need him are acts, not answers: freeze one
page and, if he wants, write the pass sentence.

---

## 8. The orchestrator's reading list (exact paths, in order)

1. `zsh ~/scratch/dataops/bin/check_this_mac.sh` (tell Kylor any FIX line first).
2. `~/repos/supercat-data-ops-import-account/agents/data_ops/CHARTER.md`: the north star through "The loop to avoid".
3. `.../agents/data_ops/PATH.md` §3, "The main track, in order (one NOW)".
4. `.../agents/data_ops/plan/SESSION_HANDOFF.md`: the one block.
5. `.../agents/data_ops/plan/tasks/IMPORT_ACCOUNT.md`: "Serves", "Next round", "v0.7: Kylor's read of 2026-11-18".
6. `.../agents/data_ops/plan/LOCKED.md`: the items the task note cites (today 29, 45, 49, 52, 53).
7. `.../agents/data_ops/COMMUNICATION.md` through "Words we don't use".
8. The frozen page at the private path the handoff names; confirm its sha256 matches.
9. `.../agents/data_ops/plan/PROCESS_REVIEW_PLAN.md` (this file), until its edits are applied; then it moves to
   `plan/history/`.

---

## 9. The check loop

**Who checks.** One fresh check session per round, started by the orchestrator from `plan/VERIFIER_PROMPT.md` as
amended (§5, file 4). It re-derives facts, answers the round's one question, runs the suites, the charter lint, the
claim check, the path gate and the name scan, diffs the golden set against main, and sorts what it finds three ways
(LOCKED 29). It never rewrites the builder's wording.

**The round cap, in sentences a later session can follow.**
- Round 1 is a full fact pass on all six pages, against the frozen page's shape and the saved reads. It always runs.
- Before round 1, every numbered fix step on a page carries its full list of conditions from server code, each with a
  file and line. The check asks first whether that list is complete. A missing condition is one wrong claim, and the
  builder adds every missing one from code in one go, not the one the check named.
- The builder then fixes every wrong fact and every fix step in one pass. Wording that isn't wrong is not fixed
  (LOCKED 29).
- Round 2 re-checks only the sentences that changed and every fix row, plus every gate. It is the last round.
- The loop stops after round 1 if nothing is wrong on the frozen page's shape (its lead rows and its fix steps), or
  after round 2, whichever is first. No round 3.
- A check that makes a page pass by deleting a fix step, a lead row or the sentence that tells the reader what to do
  has failed, not passed (Felix: a checker that drops every useful sentence is a failure). The builder restores the
  sentence and the open item stays open.
- When the loop stops, Kylor sees the six pages. Each page prints its mark, and above its rows a short "still open"
  list: every wrong or unchecked item in a lead row or a fix step, in plain words. Those never go to known limits.
- Leftovers that don't change what a client or support does (a count in the details, a footer date, wording) go to
  `plan/KNOWN_LIMITS.md` with their evidence, or are dropped if not wrong.

**Expected cost, stated honestly from the Nov 18 figures.** The Nov 17 statement of 150k to 350k a round was wrong.
On Nov 17–18 the builder used about 900k in all (about 630k for the v0.6 build and its first fixes, so about 135k for
each later fix round; derived, Inferred), and each verifier 370k to 480k. The next round: a builder for five pages to
v0.7, the allowed reads and the one harness change, about 600k to 700k; round 1 check about 400k to 500k; one fix pass
about 150k; round 2's targeted re-check about 150k to 250k (not yet measured; Inferred). **About 1.3M to 1.6M tokens
in all.** The orchestrator tells Kylor this before the builder starts, and stops at the cap rather than spend past it.

**When he sees the page.** Once, after the loop stops: the six pages, marks, and the still-open lists. He answers
only: would the reader understand it and know what to do; send or not; what he'd change. Nothing changes on the branch
while he reads.

---

## 10. The handoff block's fields

1. Date and one-line title.
2. Branch, commit, worktree; main's commit.
3. The frozen page: private path, sha256, the day frozen, his pass sentence word for word (or "none written").
4. What he last rejected, his words, dated.
5. The next action: one.
6. The LOCKED items that action may touch.
7. The round's one review question.
8. Reads he allowed and not yet run.
9. Rounds used out of two, and tokens spent against the estimate.
10. What is still open on the pages (one line each) and where it lives.
11. His open decisions: a pointer to PATH §3's list, not a copy.

---

## 11. The one harness change, and why now

**The change:** on the import account's v0.7 lines, `Page.say()` takes its `about` from the caller (subject kind,
metric, and the period the sentence states) instead of building it from its own cites, and `claim_check.subject_matches`
compares metric and period when `about` carries them. Each status word on a v0.7 line goes through `say()` and cites
the fact its rule rests on. A status with no cite, or a figure whose fact measures something else or covers another
window, fails the build. Old cards carry no metric or period in `about`, so they behave exactly as today; the golden
set gains seeded wrong cases (a count of products without a story cited for "without a main picture"; a seven-day
count cited for "last 30 days"; a status word with no rhythm fact) and their passing opposites, each naming its page
and layer (lesson 9).

**What it deletes:** the class of finding the eighth pass's L2 picture-sync claim belongs to, and the "matching digit"
gap (row 21) for every new line.

**Why it is cheaper now:** only L1's lines are v0.7 today. The other five pages and then the fleet line will add
hundreds of sentences. Binding them as they are written costs one change and a few cases; binding them after costs a
re-check of every sentence on every page, which is the most expensive thing on the Nov 17–18 record.

---

## 12. How the L1 pattern reaches the other five in the fewest sessions

0. **Kylor (not a session):** copies the L1 section of
   `~/scratch/dataops/private/runs/import_account_2026-11-11/import_account_2026-11-11.html` to
   `~/scratch/dataops/private/reports/import_account_frozen_L1_<day>.html`, edits it until he would send it, and,
   if he wants, writes the pass sentence. Until that file exists, nothing below starts.
1. **One orchestrator session:** applies files 1–10 of §5 (documents only), records the frozen page's sha256 in the
   handoff, writes the task note's "Next round" section, states the cost, and starts the builder.
2. **One builder session** on `do/import-account`:
   - runs the reads Kylor allowed on Nov 18 that haven't run: HelpScout tickets, HubSpot activity and subscriptions
     for L2 to L6 (about 15 reads, one client at a time, read-only, Postgres ones through `rules/read_guard.py`, saved
     under `raw/live_2026-11-18/import_account/`);
   - settles the tier-to-product table for subscriptions from server code, and takes L2's Sales Portal line off;
   - makes the one harness change (§11);
   - writes L1's stuck-order fix from the full list of conditions in code (Customer # filled, default tax code, full
     billing address and valid email, active and not a sub-customer, number unique and 20 characters or fewer), and
     every other fix step the same way;
   - makes L2's picture sync follow the products import, in the page and in `context/L2.json`;
   - sets `V07_PAGES` to all six and builds them to the frozen page's shape;
   - runs every gate. Stop 2 is built, pushed, not merged.
3. **One check session** (round 1), then **one builder fix pass**, then, only if needed, **one targeted re-check**
   (round 2).
4. **Kylor reads the six** against the frozen page and his pass sentence.

That is one orchestrator, one builder, one or two checks and at most one fix pass. If he says send on the six, the
check that stamped merges, and the fleet line is next; the second reader and the engineering drafts are his steps
after that.

---

## 13. Risks, and the gate that catches each

| Risk | Gate |
|---|---|
| The builder copies the frozen page's sentences, so pages and golden cases fit one client | The check's round question asks about the shape (what leads, what stays quiet), and every sentence must still cite a read or code line; golden cases assert facts and order, never the frozen text |
| A rebuild overwrites the sample before he freezes it, or the frozen copy changes | The frozen file lives in `reports/`, outside `runs/`; the orchestrator checks its sha256 against the handoff at every start |
| A fix step still grows one condition per round | The conditions list with file and line is written before round 1; the check asks first whether it is complete |
| The two-round cap hides a wrong fact a reader would act on | Wrong or unchecked items in lead rows and fix steps print on the page's still-open list; only leftovers that change nothing go to known limits |
| The check passes a page by deleting the useful sentence | Deleting a fix step or lead row to pass counts as wrong (check prompt) |
| Cost runs past what Kylor was told again | The estimate is stated before the builder starts; the handoff tracks spend against it; the cap stops the loop |
| The binding rule changes old cards' results | It applies only where `about` carries metric and period; the golden set must stay 472 of 472 before the new cases are added |
| PATH and the handoff drift stale again | One handoff block; PATH 5b updated at every stop, not only after a merge (orchestrator §4) |
| A client name reaches the repo | Name scan `--all` with pipefail, plus a hand grep of the diff and commit messages against the private keys |
| Item 53's "other five keep 52's words" outlives the freeze | The dated retiring line under 53 is part of the orchestrator's first session |

---

## 14. Review by the orchestrator of 2026-11-17/18, and Kylor's words after the plan (these win over §1 to §13)

**What holds, from the rounds as they ran:** the verdicts on claims 1, 2, 3 and 6; the fix-step rule; the two-round
cap; the still-open list on the page; the cost figures; the exclusions. Two slips: §5 and lesson 3 point at "§9" and
"§12" for the harness change, which is §11; and §12 step 2 asks for L1's stuck-order fix from the full list of
conditions, which is already built (`f826612ed`, `4b7b26629`).

**Kylor after the plan (2026-11-18, his words):** "im still not satisfied with any of the outputs to freeze
anything"; he "kept going in circles" with the client reviews, "nothing was really getting fixed and TAKING FOREVER to
re-run each one"; his edits "are more around wording and small things"; "overall the data is right but still being
surface[d] in a bit of a weird way"; he asked whether the communications standard "needs to be updated or
referenced"; and whether to keep "grinding away" at the same clients or "run it on another subset of clients to make
wholesale feedback edits".

**Amendments (the orchestrator's; Kylor can overrule any):**

A. **The freeze is asked for, never waited on.** §12 step 0 and "until that file exists, nothing below starts" are
   withdrawn. Nobody asks him to edit a page file. Each time he reads pages, the report ends with one question:
   "Freeze any of these as the reference? (name the page, or no)". On a yes the orchestrator copies that page to
   `reports/` with its sha256 and the handoff field fills. Until then the reference is his written calls (C below),
   and the handoff field says "none yet". Claim 4 becomes: the check is against his written calls and the reads.

B. **Wording is a fast path, not a round.** The plan leans on LOCKED 29 (wording that isn't wrong is never fix-now).
   That is the wrong lever here: his feedback is wording, and it took a full build, golden-set regeneration, every
   gate, a name scan and often a verifier to change a label. From now on:
   - Every status word, rhythm label, sender label, section heading and row opener on a v0.7 page comes from one
     wording table in code (one place, one line each). The builder makes that table as part of rolling v0.7 out.
   - A change to that table alone is a wording change: rebuild the private page, run the claim check, the
     banned-words gate and the import account test, show him. No verifier, no fact re-check, no new golden case
     beyond regenerating answers. Target: minutes, not a round.
   - His wording notes are collected across every page he read and applied once, as one numbered list, not page by
     page.
   - A change to what a row claims (a number, a date, a cause, a fix step, a status that rests on a fact) is not
     wording and takes the check loop of §9.

C. **`COMMUNICATION.md` becomes the one home of his wording calls.** It was last changed 2026-11-12 and holds none of
   the Nov 17 or Nov 18 calls; they sit in LOCKED 52, LOCKED 53 and the task note. LOCKED 53 authorises the edit (the
   file changes only through a LOCKED item). Add, in his words: the issue leads each row; numbered fix steps with
   where to click; Needs attention only for what costs the client an order or data, Confirm for anything else that
   needs a yes or no; "Manual import" and "Live"; never "sent by hand", "set at setup", "follows products",
   "skipped" for inventory; an open ticket named on its row; "nothing on record". The builder and the check read this
   file, not the rulings sections. The wording table in B cites it.

D. **Breadth before more depth.** The six were picked from tickets and the board and lean toward messy integrations
   (`evals/FLEET_LINE_DESIGN.md`). His feedback is about the pattern, and a pattern is better judged across unlike
   clients than re-read on the same six. So, in order:
   1. Roll the L1 pattern to the other five once (§12 step 2, with A to C), one capped check (§9), and he is not
      asked to re-read all six line by line: he gets the still-open lists and one page of his choosing.
   2. Run the fleet line (the 279 count-only reads he approved on 2026-11-17, gated then on a re-grade). **This moves
      his gate and needs his yes.**
   3. Build full pages for about eight clients the fleet line picks, unlike the six (two plain FTP-only, different
      order systems, one with no orders going out). These are drafts for pattern feedback: built from reads, gates
      run, **no verifier**, marked "draft, facts not checked" on the page. He reads them for what is flagged that
      shouldn't be, what is missing, and what reads oddly, and answers once. The page reads for those clients need his
      yes when the fleet line has named them.
   4. His answers go into `COMMUNICATION.md`, the wording table and the status rules once, and every page (the six
      and the new ones) is rebuilt from them. Only then does a fact check run on pages he would consider sending.
   The charter's result still stands: nothing is "validated" until a person read it; drafts are labelled drafts.

E. **The harness change (§11) is kept but does not block.** Status words citing their fact is built with the rollout
   (it would have caught L2's picture sync). Binding metric and period is built in the same session only if the
   builder is under its estimate after the six pages; otherwise it is the next session's first item and KNOWN_LIMITS
   row 21 says so.

F. **Cost, restated for D:** step 1 about 1.0M to 1.3M (builder 600k to 700k, one check 400k to 500k, one fix pass
   about 150k; no second full check unless a lead row or fix step is wrong). The fleet line and the eight drafts are
   not estimated here: the fresh orchestrator states a figure to Kylor before each starts, and a fresh builder (not
   the Nov 17 one, which carries about 900k of history) does the work.

---

Plan only. Not executed.
