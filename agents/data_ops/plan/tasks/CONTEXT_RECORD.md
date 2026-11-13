# Task note: the client context record (main track step 3)

**Status (2026-11-13): Done: merged `561159541`.** History, not orders.

Written 2026-11-06 by the orchestrator, on Kylor's yes (`plan/LOCKED.md` items 25 and 26); revised 2026-11-10 for
items 29 to 33 (six clients, the ticket sweep's cases, the rerun moved to its own step); sources and the private page
tightened 2026-11-10 by the drift check (no database reads, saved sweep excerpts only). Not started. `do/harden` is merged
(`818cd04`), so it can begin. The orchestrator re-checks this note against PATH before the paste.

Why: the first live run counted F22's 10 failed NetSuite tries as a catch, but all 10 fell during the integration's
build, before go-live (Kylor: "any errors flagged before that integration was wrapped up are null"). It listed L1's
orders from June as waiting, but L1's QuickBooks order push went live months later. It missed L1's nightly feed
stopping because it didn't know the feed was nightly. Each is the same gap: the agent doesn't know each client's
integration. Felix's lesson is the same: context built once makes every skill better.

Branch `do/context-record`, in a worktree. Read `CHARTER.md`, `plan/LOCKED.md`, `READ_FIRST.md`, `PATH.md`,
`plan/SKILLS.md` sections 3 and 4, this note, and the orchestrator's private facts
`~/scratch/dataops/private/integration_timelines_2026-11-06.md` (real names; codes only in the repo).

**Serves** (`PATH.md` section 4)
- Path step: LOCKED item 30 step 3, the client context record (replaces the intent record and the health record) and the ticket sweep's cases. The rerun is step 5, after step 4 widens "every load" to all of a client's data (item 31).
- CEO frame (item 33): 1.0, naming what broke, for whom and why. Context is what lets a check say "why" and "intended".
- Skill or job: Skills 1 to 5 now; every later skill reads it (J1, J23, J39; J9 and J44 later).
- Harness gap: context (Felix R2): integration go-live dates and rules, who builds each feed, intent, each feed's rhythm; the board's "intent record" and "health record" rows.
- Wedge: 08 order integrity; 01 product ingestion; 05 change propagation.
- Board case or account: F22 (NetSuite build, Oct 17 to 30); L1 = F32 (QuickBooks, the Nov 2 stop); F28; F15; L5 = F51 (Business Central) and L6 = F24 (item 32), each with tickets in the sweep.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| Run-record lines: "during the build, not counted", excluded order types, a missed nightly feed | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes naming the context line and its source | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| The context record files and their loader | sessions | "Weigh it against the org's own history and settings" (Steps for any finding, 2) |
| A private before/after page: each client's run record on the saved Nov 6 reads, without and with the record | private page (Kylor) | "Private page: Kylor and the support lead" |

## 1. The record (one file per client, codes only, every line sourced and labelled Verified or Inferred)

- **Each feed and the order push:** what it is (file, SuperCat pull, integrator, push to which ERP); its go-live date;
  its status (building or live) and open work; the owner's role; its rhythm (nightly, every 15 minutes, irregular).
- **Order rules:** which order types go to the ERP and which never do (F22: Quotes never; Hold for Confirmation never
  as a sales order); what each order needs (L1: a customer number; F28: a warehouse field).
- **Intent:** changes marked intended: who, when, source. A line missing any of the three is refused.
- **Unknown stays unknown.** A judgment that depends on an unknown line is NOT CHECKED, said so.

Sources, in the charter's order: Kylor (his words in the private timelines file and addendum, and his Stop 1
answers); the saved 2026-11-06 reads (no new live reads); the server's docs and code history (`git show`, read-only
GitHub); call transcripts (Fathom, read-only; transcript, not summary, for anything a check relies on); HelpScout
from the sweep's saved excerpts only (`reports/ticket_sweep/raw_threads_2026-11-10.json`). No BigQuery or Postgres
query in this step; a line that needs one is NOT CHECKED and goes on Stop 1's question list.

## 2. Every check reads it

- A finding dated before its feed's or push's go-live becomes a run-record line, "during the build, not counted",
  with the go-live date and its source. MS-B1 changes to that under class J (`plan/LOCKED.md` item 26), logged.
- Orders of a type the rules never send are never "stuck" or "waiting".
- The feed check takes each feed's rhythm from the record: L1's nightly feed missing three nights is a finding.
- New cases, each with its opposite, frozen from the saved 2026-11-06 reads.

## 3. The ticket sweep's cases (private source: `reports/ticket_sweep/TICKET_SWEEP_2026-11-10.md`)

Each as a fixture-form pair (right answer and the wrong one it catches), pseudonyms only. Where no rule exists yet,
the case is a soft case so the missing list is test-backed; it never fails the suite for a check not built.
- A products file that holds only the text "null" (4 bytes): the load is a finding, never clean.
- One day's portal invoice imports failing on many orgs at once: one platform line for Kylor and engineering, no
  card per client (charter step 3). Soft until the cross-org view exists.
- Two paired files (options and option groups) loaded in separate runs: the link between them broke. Soft.
- Customer numbers losing leading zeros on a load, unlinking users from customers. Soft.
- A rep's order emailed but never reached SuperCat (six tickets): soft here; built in step 6 once the server code
  confirms the read (a gap in a rep's order sequence, or a synced draft never submitted).

## 3b. Carried from the round 5 review ("fix in the next step")
- The order checks say "between May 10 and November 6" but count only orders submitted at least 24 hours before
  the run: say the real window.
- A1's NOT CHECKED line says "configured for your account": reword.
- The private run records and private page name an old commit: regenerate them when the rerun runs.
- From round 6: whether the one-way case (a file's warnings grew once, never went back) should say the log can't
  tell a grown file from a new one. Ask Kylor at Stop 1; no output today falls in that case.
- From round 6: an older commit body on main names a repo whose name matches a client. Left in history; Kylor's call.

## 4. Stops and bounds

- **Stop 1:** the record's shape; the six clients' records drafted with sources (L5 and L6 start from the ticket
  sweep and Kylor's answers); every unknown named as a question for Kylor, in one list; the cases planned.
- **Stop 2:** built and pushed, not merged; the six records applied to the saved 2026-11-06 reads (L5 and L6 have
  none, so their lines are NOT CHECKED until step 5); the evidence record; then a fresh reviewer.
- **Done when:** on the saved reads, the record clears the known false alarms (F22's build-time tries, L1's June
  orders, L1's nightly feed) and adds none; every line has a source; suites pass; the reviewer stamps.
- No database reads in this step (Kylor's yes is needed for any; the rerun's reads are listed at step 5).
- Read-only; no client contact; no alert channel; never touch the company repos; real names private; name-scan
  every commit; never edit orchestrator files. End reports with "Path: step 3. Moved: … Not touched: …".
