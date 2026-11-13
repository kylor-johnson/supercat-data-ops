# Task note: every load, every file type (main track step 4)

**Status (2026-11-13): Done: merged `046a38c79`.** History, not orders.

Written 2026-11-10 by the orchestrator, on Kylor's calls (`plan/LOCKED.md` items 31, 35, 36 and 37). Not started: it
begins only after step 3 (`do/context-record`) is stamped and merged. The orchestrator re-checks this note against
PATH before the paste.

Why: the agent reads every file block in the import log, but only customers, products (in part), inventory, pictures
and the order push have their behaviour written down and their own check. The demo org's log alone holds 17 file
types (LOCKED 36). Kylor: "this cannot just be narrowed to erp data ... needs to include all of the files we get." A
load of option groups, stories, kit items, territories or portal invoices that fails today gets no line a reader can
use. 1.0 means naming what broke across all of a client's data (LOCKED 33).

Branch `do/every-load`, in a worktree. Read `CHARTER.md`, `plan/LOCKED.md` (items 26 to 36), `READ_FIRST.md`,
`PATH.md`, `IMPORT_BEHAVIOR.md`, `rules/load_ledger.py`, `plan/SKILLS.md` sections 3 (Skills 1 to 3 and 5) and 4,
`plan/KNOWN_LIMITS.md`, and this note.

**Serves** (`PATH.md` section 4)
- Path step: LOCKED item 30 step 4: first the client data map (item 37), then every load across all of a client's data judged against it (items 31 and 36), plus the null products file (item 35).
- CEO frame (item 33): 1.0, naming what broke, for whom and why, across every file type, not only the iPad pipe or the ERP.
- Skill or job: Skill 1 (account for every load) for every file type; Skill 2 (a load that took data away) for every full-replace type; Skill 5 where a load leaves the catalog broken (paired option files).
- Harness gap: the load ledger's per-type meaning: replace or add, what refuses a row or a whole file, per file type, from server code; one run-record line per load for every type.
- Wedge: 01 product ingestion; 05 change propagation; 06 catalog QA.
- Board case or account: the ticket sweep's import cases (null products file, paired option files loaded apart, leading zeros, one day's portal invoice fatals on many orgs); every client in the step 5 rerun.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The client data map, one per rerun client, in the context record (codes only, every line sourced) | sessions | "Weigh it against the org's own history and settings" (Steps for any finding, 2) |
| One run-record line per load of every file type: landed, refused, replaced or added, N of M | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes for a refused file, a refused-row count, a full replace that shrank the data, a null file | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| `IMPORT_BEHAVIOR.md` rows for every file type, each with its server-code proof | sessions | "A cause needs an import-log line or server code that states it" (Never) |
| The missing list: which types have their own check and which are line-only | sessions | "Each check lists what it needs from the harness ... and that list sets the build order" (How it is built) |
| A private before/after page on the saved Nov 6 reads | private page (Kylor) | "Private page: Kylor and the support lead" |

## 0. The client data map, first (LOCKED 37)

Before any load is judged, map each of the six rerun clients' data both ways, in their context records:
- **In:** every file type SuperCat receives from them (start from each org's import log, then every type in LOCKED
  36): its source system (QuickBooks, NetSuite, Business Central, the client's API, a spreadsheet); who moves it
  (the client's FTP drop; a SuperCat pull job, named from supercat_server: the per-integration folders under `app/services/` (the private key maps
  each to its client), `app/models/importer/`, `CronTask`, and each job's own `cron.rb`; an integrator; or SuperCat by hand
  during onboarding); its schedule (from the job's code or the org's setting; the log's timing only as Inferred);
  replace or add.
- **Out:** the order push (type, ERP, order-type rules, already in the record) and anything else SuperCat sends or a
  client pulls from us.
- **Sources, in order:** Kylor's words; live reads; server code; Fathom transcripts; HelpScout tickets; saved reads.
  Search all of them before calling a line Unknown (LOCKED 34).
- **Reads (Kylor's yes, LOCKED 37):** Postgres SELECT only, one org per read, through `rules/read_guard.py`
  (declare each read there), up to about 30 across the six clients: state the list and count at Stop 1 and run them
  only after the orchestrator checks the list. HelpScout through BigQuery, read-only. Save every read privately with
  its receipt.

## 1. Every file type, from server code (read-only `git show` on supercat_server)

For each of the 17 types in LOCKED 36, plus contract prices and any other importer the code has: replace or add (and
any setting that changes it), what refuses a row, what refuses the whole file, the trap, and the code line. One row
each in `IMPORT_BEHAVIOR.md`. A type whose code you can't place is a row saying so, never a guess.

## 2. Every load gets a line

- The ledger already splits every import event into one block per file type. Every block becomes a run-record line:
  what landed (rows, where the log says), refused rows, a refused file, and whether it replaced or added.
- A full-replace type whose load shrank the data says by how much, judged for intent with the context record.
- A file type with no rule of its own says so on its line ("no check of its own yet: NOT CHECKED beyond the log"),
  and is on the missing list. Clean loads stay one line each: no card, no note.
- Pictures, customers, inventory and the order push keep their checks; this step adds lines, it doesn't rewrite them.

## 3. Cases

- The null products file (LOCKED 35): MS-S1b's saved answer becomes a finding, class L, logged; plus its opposite.
- One pair per file type that has a refusal rule in code (right line and the wrong "clean" it catches), frozen from
  the saved reads where they hold that type, constructed and labelled where they don't.
- The ticket sweep's soft cases stay soft unless this step builds their rule: paired option files loaded apart,
  leading zeros, many orgs failing one day (the cross-org view is not this step).
- Admin settings: name them as a gap with a plan (the config audit is adopted at step 7); no check here.

## 4. Carried from step 3's reviews ("fix in the next step")

Read `plan/reviews/do-context-record_round*.md` and take every "fix in the next step" item still open, by name.

## 5. Stops and bounds

- **Stop 1:** the six clients' data maps drafted from code, calls, tickets and saved reads, with the read list
  (count, SQL, why each) for the gaps; the file-type table from code (every type, its proof or "not placed"); the line format; the cases
  planned; questions for Kylor in one list, recommendation first, only what code, saved reads, calls and tickets
  can't answer (LOCKED 34).
- **Stop 2:** built, pushed, not merged; the evidence record; the private page; every suite; then a fresh reviewer.
- **Done when:** each rerun client has a data map with every file type in its log, each line sourced or NOT CHECKED; on the saved reads, every load of every file type in the window has a line, explained or NOT
  CHECKED; every file type has a behaviour row with its source; the missing list exists; suites pass; a reviewer
  stamps.
- Database reads only as LOCKED 37 allows (listed at Stop 1, run after the orchestrator's check); the step 5 rerun's reads
  still need Kylor's yes. Read-only; no client contact; no alert channel; never
  touch the company repos; real names private; name-scan every file and commit message; never edit orchestrator
  files. End reports with "Path: step 4. Moved: … Not touched: …".
