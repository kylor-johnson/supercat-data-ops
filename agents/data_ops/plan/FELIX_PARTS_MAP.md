# Data ops on Felix's parts (R1-R6, C1-C3)

A map and a recommendation. Nothing in `releases/` is changed until Kylor agrees to the mapping.

Read from agent-factory `origin/main` `2c175d8` (`git show`, working tree untouched):
`standards/adr/006-runtime-harness.md`, `standards/adr/005-the-intent-seam.md`,
`agents/sales_assistant/ARCHITECTURE.md`, `agents/sales_assistant/releases/felix-v0.json`.
Also read: `kylor-johnson/supercat-4.0` `origin/main` `ca5e93e`, `onboarding-agents/1-ingestion/` (the
onboarding agents' acceptance checks). Revised 2026-10-29 to add them.
Labels: **Verified** (source given), **Inferred**.

The parts written out for this agent, with where each lives: `plan/history/PARTS_AND_HOMES.md` (2026-11-03).

## Take and skip (Kylor, 2026-10-30)

Felix is a sales assistant; this is a data ops assistant. Felix is the harness we build on because much of the
plumbing is built. Take what fits a read-only data agent with no model; skip what is about a sales
assistant, and do not cite it in this agent's plans.

**Take**

- The behavior-contract format: situation, must, must not, cases with a counterexample.
- Per contract, a harness inventory before building (from "Felix skills", 30 Oct): for each part, what
  is ready, what is missing, and whether the gap blocks the contract or only improves it.
- Sentences never contain a typed number: a template names its facts (`{orders.held.count}`) and code
  fills the value from the read that produced it, with its N of M.
- Test lines in three columns: must say, must not say, and the opposite case that must still pass.
  Banned words live in "must not say".
- Scope set by code when a run starts, frozen, passed to every read; never a value a check chooses
  (Felix R4). Here the scope is one org.
- Reads limited to allowed tables, with a time limit, written to an audit log (Felix R1's SQL check).
- A status on every read result, and field meanings that travel with the result rather than living in
  a document (Felix R1's lesson). Here: NOT CHECKED, never a quiet pass.
- A banned-claims list checked on every output before it is shown (Felix R5).
- Read-only unless a write is decided explicitly (Felix R6).
- One record per run, with missing pieces marked on purpose and identities fingerprinted (Felix C1).
  It names the contract version and the facts each sentence used, so a bad sentence points to one read.
- Case files run against frozen snapshots, never today's data; pass, fail or incomplete, and incomplete
  is not a pass; a severe failure fails the run outright (Felix C2). The factory's single runner.
- A release record that pins the commit, each file by fingerprint and the checks, verified before use,
  with older records kept for rollback (Felix C3).

**Not yet** (updated 2026-11-04 from `plan/SKILLS.md` section 8, accepted by Kylor at its Stop 1). These were on the
Skip list. They are model parts, and model parts are "not yet", never "skip": today's skills are deterministic, but
diagnosing and mapping need a model.

- The model loop and tool rounds; prompts, prompt serving and pinning (in GitHub, not Langfuse, until a model part
  ships); repeat runs and judge rubrics; Langfuse traces and dataset runs. They turn on at the next-stage skills
  (Check a file before it loads, Reconcile eCat with the ERP, Propose the fix) and stay on for the later ones (Map a
  client's export, Run the client's integration).
- Bounded choices among options code supplies (Felix's `choice_in_options`); one retry, then drop; the answer frame;
  model choice (which model writes the cause and owner). All turn on at Propose the fix. Until then, a dropped
  required part fails the card.

**Not yet: writes.** Felix's note, PDF and cart writes are replaced by ours: restore, resend, rerun an import action,
and later a load. Each carries Felix's four write controls as harness rows: a confirm card showing the exact change, a
write log, a kill switch per skill and org, and action-limit and false-completion tests reviewed independently. A load
into a client's data also needs a dry run with the deletion forecast and a restore point.

**Take, added 2026-11-04:** a merge is not a release (only a regenerated release record that passes the launch checks
is); an integration branch at the Rails port (Felix's branch convention).

**Skip**

Buyer types, job briefs and starter buttons; selling craft and experiment cards; chat streaming and product cards;
the conversation folder and token trimming; Felix's milestones and scorecard.

Source: the Felix Runtime Reference (staging release `felix-m1-frozen-staging-df7c82f9`, read 2026-10-30).

## Two facts that frame it

- **ADR 006 is accepted** (CTO ratified 2026-10-27; Verified, ADR 006 header). The alignment review saw it
  as an open PR. It covers "conversational, Platform-hosted agents" and says it does not make Rails or
  Kubernetes the factory standard "for scheduled agents" (Verified, ADR 006 Decision and Consequences).
  Data ops is scheduled and has no model, so ADR 006 does not bind it. Using its R/C parts is still the
  cheapest way to be read the same way as Felix (Inferred).
- **Felix's release record keeps runtime layers and controls apart:** `runtime_layers` R1-R6 and
  `controls` C1-C3, each with status, version, sources and evidence (Verified, `felix-v0.json`).
  `ARCHITECTURE.md` on main does not use the R/C tags (Verified).

## The map

**Historical (late October, 52 cases).** The take-and-skip list above still holds; the "has today" column below does not.
Where each part stands today is `PATH.md` section 3 and `plan/SESSION_HANDOFF.md` "Current state" (noted 2026-11-10).

| Part | Applies? | Data ops has today | Missing |
|---|---|---|---|
| **R1 Tools** (facts and field meaning) | **Yes, fully.** | One read per rule, one org per run (`LIVE_SQL` in `rules/a1_push_not_resent.py`, `a2_rejected_no_recovery.py`, `a3_order_email_no_recipient.py`, `rv1_accepted_with_issues.py`); meaning lines and sources in `rules/RULES.md`; server facts in `evals/QUESTIONS_for_Brent.md`; replace-or-merge by file type in `evals/incidents/FILE_LANDING_F14.md` (Code check). | A contract per read: each field and status with its meaning (`num_failures`, `is_exported`, `:error` vs `:fatal`, `.bak` vs `.failed`), in one place. File-side readers exist in supercat-4.0 (`acceptance/a1_fingerprint.py`, `acceptance/b7_lossy.py`, `ecatlib/carryforward.py`: file against org, previous file and live); not yet adopted here. A service credential (today every live read runs in Kylor's session). |
| **R2 Context** (what goes in, in what order, what wins) | **Partly.** No model turn, but each run has an input bundle. | Implicit per rule: org id, window (24 h to 180 days, or 30 days), `as_of`, the RV1 approved-pattern list (fixture input), the active-org list. | A written recipe per job: the inputs, their order and what wins (an admin-approved pattern beats the default flag; for file landing, the previous accepted file and live counts against the incoming file). |
| **R3 Instructions and skills** | **Only as wording templates.** No model (CONTRACT Q14 open). | Fixed sentences inside each rule's `evaluate()` (`rules/README.md`); voice and limits in `CONTRACT.md` (Never emit, Decline, Honest empty); draft-the-ask emails to an integrator (private folder only). | Templates kept apart from rule code, versioned, so Kylor can reword without a code change. Draft-the-ask templates for A2, RV1 and DO-14 in the repo, de-identified. |
| **R4 Orchestration** (who asks, which org, which tools, when to stop) | **Yes.** | `rules/run_rules.py` (fixtures), `rules/run_live.py` (one org, by hand); lanes in `CONTRACT.md` (internal lane; A2 and RV1 on every onboarding build); the approve-then-act loop on paper in `plan/history/SPEC_A1_RESEND.md`. | A scheduler and a service identity (deploy path, `QUESTIONS_for_Brent.md` leftover 5); a pre-upload entry point for file landing (supercat-4.0 has one, `mapping/preupload_check.py`, run by hand: B6, then B7, then A1); org scope enforced in code, not by habit; per-action permission and one-try limits for the fixer. |
| **R5 Verification** (is every claim backed) | **Yes, mostly by construction.** | Every sentence carries "evaluated N of M" and the rule version; NOT CHECKED, never a pass; truth and safety invariants and Never emit in `CONTRACT.md`; golden cases that fail a sentence with no count (`RV1-no-count` in `evals/golden_set.json`). | File-landing checks exist in supercat-4.0 (A1 deletion forecast, B6 blanked-column diff, B7 fill rate and value spot-check; all print N of M and NOT CHECKED); one known defect, the taxonomy code-to-name join for collection, category and group. A guard at run time, not only in the test set: refuse to emit a sentence without N of M and a rule version. For fixes: the verify step (re-run the rule after the act, `plan/history/SPEC_A1_RESEND.md` step 6). |
| **R6 Actions and presentation** | **Yes; this is where "flag and fix" lives.** | Recipient and trust boundary, Honest empty slots in `CONTRACT.md`; the approve-then-act spec in `plan/history/SPEC_A1_RESEND.md`; drafts only to integrators. | The Admin page, the daily email. None built (`releases/data-ops-v0.notes.md`). Phase 1 is read-only: the approve-then-act fixer is parked (Kylor, 2026-10-30). |
| **C1 Observe** | **Yes, simpler than Felix.** No model steps to trace. | Provenance per fixture (header with SQL, window, rows, evaluated) and the extractors in `evals/extract/`; `evals/LIVE_RUN_2026-10-27.md`. | A record per run: run id, org pseudonym, rule versions, inputs, N of M, sentence, and for a fix the proposal, approval and result. A file per run, in the private folder (Kylor, 2026-10-30). |
| **C2 Evaluate** | **Yes; the strongest part.** | `evals/golden_set.json` (52 cases, failure and counterexample pairs) on the factory's single runner: PASS 52/52; rule output PASS 8/8 (`rules/run_rules.py`); `evals/RESULT_v0.7.md`. | The release record still cites v0.5 (45/45). The supercat-4.0 checks have live-measured cases but no golden set; DO-14 (`evals/incidents/F14_DECISION1_TEST.md`) is the first pair for them. Rules are deterministic, so 3 and 5 repeats add nothing. |
| **C3 Release** | **Yes.** | `releases/data-ops-v0.yaml`, `data-ops-v0.notes.md`, `schemas/release_manifest.schema.yaml`; pins supercat_server `69181e6` and agent-factory `762c84c`. | Re-keyed parts (below); rule modules pinned by version and hash; the current golden set; a rollback target. |

## Re-keying `runtime_layers`

Today's five keys map onto the parts like this:

| Today | Becomes |
|---|---|
| `rules` | R1 (the reads), R3 (the sentence templates), R5 (N of M, NOT CHECKED) |
| `scheduled_job` | R4 |
| `admin_page` | R6 |
| `daily_email` | R6 |
| `tracing` | C1 |
| (none) | R2 (run inputs), C2 (golden set and runner), C3 (this record) |

File-landing checks adopted from supercat-4.0 would be pinned under R1 (the reads) and R5 (the
verdicts), with supercat-4.0's commit recorded beside supercat_server and agent-factory.

Proposed shape, matching `felix-v0.json`:

```yaml
runtime_layers:   # R1-R6, each {status, sources, evidence}
  R1: ...         # implemented: the four rule reads
  R2: ...         # draft: inputs implicit per rule, no written recipe
  R3: ...         # draft: templates inside rule code; no model
  R4: ...         # not_implemented: no scheduler or service identity
  R5: ...         # implemented: N of M and NOT CHECKED in every sentence; no run-time guard
  R6: ...         # not_implemented: no Admin page, email or action
controls:         # C1-C3
  C1: ...         # not_implemented: fixture provenance only
  C2: ...         # implemented: golden set + factory runner
  C3: ...         # draft: this record
```

**Does the schema have to change? Yes, for C1-C3; no, for R1-R6.**
- `runtime_layers` is an open map (`additionalProperties: {$ref: layer}`), so R1-R6 keys pass today.
  Verified, `schemas/release_manifest.schema.yaml:44-47`.
- There is no `controls` property and the top level is `additionalProperties: false`, so C1-C3 need
  either a schema change or to be stuffed into `runtime_layers`. Verified, same file, lines 18-19.
- Recommendation: add `controls` (C1-C3, same `layer` shape) and require R1-R6 and C1-C3 by name, as
  Felix's `release_record.schema.json` does. Keep the extra `evaluation` block. Add an optional `version`
  per layer to match Felix. Three small edits to one file.

## After agreement, in this order

1. Edit the schema (controls; required R1-R6, C1-C3; optional `version`).
2. Re-key `releases/data-ops-v0.yaml` with the statuses above.
3. Bring it up to the current files: golden set v0.7 (52/52, `RESULT_v0.7.md`), the rule modules, the
   RV1 fixtures, supercat_server `66c0651`, agent-factory `2c175d8`, and (if DO-14 is adopted)
   supercat-4.0 `ca5e93e`. Recompute every `git_blob_sha` and
   `sha256`.
4. Run both test commands and a schema check; commit.

## Since 2026-11-30: the writer takes Felix's model parts (LOCKED 57)

The "no model" lines above describe the checks, which stay deterministic. The client's words on each import account
row are now written by a model (Kylor, 2026-11-30), so the writer takes the model parts Felix rebuilt on Nov 12 to 17,
one for one. Kept product-grade: every piece below is versioned in the repo, or hashed there when it holds real names.

| Felix part | Felix has | The writer has | Where |
|---|---|---|---|
| R3 instructions, prompts pinned in GitHub | `compose_prompt.rb`, slot repair prompt | Writer, cold reader and judge prompts in code; each run's scorecard records a hash of each | `rules/client_voice.py`; `evals/voice/runs.jsonl` |
| Reference answers (R01 to R11 with `avoid`) | `design/reference/` | 21 gold rows, one per kind of problem, marked up by Kylor; the rows are private (real names), the repo keeps the kinds, avoid lists, voice rules, fix by source and the file's hash | private `gold_rows_src/rows_v2.py`; `evals/voice/reference_manifest.json` |
| ADR 007: the model never types a figure | claim check, one repair, then drop | Cites fact ids, the build fills them; code checks refuse a typed digit, value or name; one rewrite, then the row fails by name | `client_voice.check_written`, `fill` |
| "Turn the phone" (§14 pass 3) | an outsider reads it | Cold reader as two admins (ten years on eCat; technical), majority of three, shown what the page shows (face plus Details) | `client_voice._cold_votes` |
| Six communication measures (§15) | people score them; `communication_v1` judge profile | A model judge scores the face against the gold row of the same kind; average 0.8, no zeros | `client_voice.JUDGE`, `measures_pass` |
| Judge calibrated against people | WP03 human scores | The reader must pass every gold row before any page is written (21 of 21 on 2026-12-01); not yet calibrated against Kylor's own pass/fail marks on page rows | `client_voice.calibrate`; scorecard "gold calibration" lines |
| C1 observe (Langfuse traces) | Langfuse | Every model call's tokens and cost per run (`voice_log.jsonl`, private); the run's scorecard (no names) in the repo | private `runs/<run>/`; `evals/voice/runs.jsonl` |
| C3 release | release manifest, pinned versions | The scorecard pins commit, model, prompt hashes and gold hash per run; not yet in `releases/data-ops-v0.yaml` | `rules/voice_scorecard.py` |

Not taken: Felix's runtime, Langfuse, the slots schema (company repos). Gaps to close before the writer is a product
part, in order: (1) Kylor's pass/fail on page rows becomes the judge's calibration set (Felix's WP03); (2) the
scorecard joins the release record; (3) a stable read: the same face judged the same across runs (today the reader
still flips one row in three runs out of 21).
