# Task note: the client context record, then the graded rerun (main track step 3)

Written 2026-11-06 by the orchestrator, on Kylor's yes (`plan/LOCKED.md` items 25 and 26). Not started: it begins
after `do/harden` is stamped and merged. The orchestrator re-checks this note against PATH before the paste.

Why: the first live run counted F22's 10 failed NetSuite tries as a catch, but all 10 fell during the integration's
build, before go-live (Kylor: "any errors flagged before that integration was wrapped up are null"). It listed L1's
orders from June as waiting, but L1's QuickBooks order push went live months later. It missed L1's nightly feed
stopping because it didn't know the feed was nightly. Each is the same gap: the agent doesn't know each client's
integration. Felix's lesson is the same: context built once makes every skill better.

Branch `do/context-record`, in a worktree. Read `CHARTER.md`, `plan/LOCKED.md`, `READ_FIRST.md`, `PATH.md`,
`plan/SKILLS.md` sections 3 and 4, this note, and the orchestrator's private facts
`~/scratch/dataops/private/integration_timelines_2026-11-06.md` (real names; codes only in the repo).

**Serves** (`PATH.md` section 4)
- Path step: main track step 3, the client context record (replaces the intent record and the health record), then the graded rerun.
- Skill or job: Skills 1 to 5 now; every later skill reads it (J1, J23, J39; J9 and J44 later).
- Harness gap: context (Felix R2): integration go-live dates and rules, who builds each feed, intent, each feed's rhythm; the board's "intent record" and "health record" rows.
- Wedge: 08 order integrity; 01 product ingestion; 05 change propagation.
- Board case or account: F22 (NetSuite build, Oct 17 to 30); L1 = F32 (QuickBooks, the Nov 2 stop); F28; F15.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Run-record lines: "during the build, not counted", excluded order types, a missed nightly feed | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes naming the context line and its source | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| The context record files and their loader | sessions | "Weigh it against the org's own history and settings" (Steps for any finding, 2) |
| The rerun's private page with the rubric, for grading | private page (Kylor) | "Private page: Kylor and the support lead" |

## 1. The record (one file per client, codes only, every line sourced and labelled Verified or Inferred)

- **Each feed and the order push:** what it is (file, SuperCat pull, integrator, push to which ERP); its go-live date;
  its status (building or live) and open work; the owner's role; its rhythm (nightly, every 15 minutes, irregular).
- **Order rules:** which order types go to the ERP and which never do (F22: Quotes never; Hold for Confirmation never
  as a sales order); what each order needs (L1: a customer number; F28: a warehouse field).
- **Intent:** changes marked intended: who, when, source. A line missing any of the three is refused.
- **Unknown stays unknown.** A judgment that depends on an unknown line is NOT CHECKED, said so.

Sources, in the charter's order: Kylor; live reads; the server's docs and code history (`git show`, read-only
GitHub); call transcripts (Fathom; transcript, not summary, for anything a check relies on); HelpScout via BigQuery.

## 2. Every check reads it

- A finding dated before its feed's or push's go-live becomes a run-record line, "during the build, not counted",
  with the go-live date and its source. MS-B1 changes to that under class J (`plan/LOCKED.md` item 26), logged.
- Orders of a type the rules never send are never "stuck" or "waiting".
- The feed check takes each feed's rhythm from the record: L1's nightly feed missing three nights is a finding.
- New cases, each with its opposite, frozen from the saved 2026-11-06 reads.

## 3. The rerun, for grading

Rerun the four clients on fresh reads after it's built. List the reads at Stop 1 of this step; Kylor approves that
budget there. Show the private page with the rubric under every note. Kylor grades a handful: this is the run the
handoff package cites as real output.

## 4. Stops and bounds

- **Stop 1:** the record's shape, the four clients' records drafted with sources, the cases planned and the rerun's
  read list.
- **Stop 2:** built and pushed, not merged; the rerun page; the evidence record; then a fresh reviewer.
- Read-only; no client contact; no alert channel; never touch the company repos; real names private; name-scan
  every commit; never edit orchestrator files. End reports with "Path: step 3. Moved: … Not touched: …".
