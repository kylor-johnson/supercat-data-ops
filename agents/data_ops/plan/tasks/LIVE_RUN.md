# Task note: the live run of Skills 1 to 5 on four clients (main track step 5, pulled forward)

Written 2026-11-06 by the orchestrator, on Kylor's yes (`plan/LOCKED.md` item 24). Goal of the week: hand this agent
to the CEO ready the way a Felix skill is ready, and Felix's rule is that a skill counts only once it has run on real
output and a person has read it. Today no skill has. This task fixes that for Skills 1 to 5.

Branch `do/live-run`, in a worktree: `git worktree add -b do/live-run ../supercat-data-ops-live-run main`. Read
`CHARTER.md`, `plan/LOCKED.md`, `READ_FIRST.md`, `PATH.md`, `plan/SKILLS.md` section 3 (Skills 1 to 5) and section 4,
`plan/GRADING_RUBRIC.md`, `plan/EVIDENCE_TEMPLATE.md`, then this note. `rules/run_live.py` is the starting point.

**Serves** (`PATH.md` section 4)
- Path step: main track step 5, validate on real output (pulled forward, `plan/LOCKED.md` item 24).
- Skill or job: Skills 1 to 5 (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every order reach the ERP?; Catch what a load left broken in the catalog); jobs J4, J6, J20 to J24, J31.
- Harness gap: the evaluate-on-real-output step of Felix's loop, and the judgment layer (Kylor grading real support notes); the live runner covers 3 of the 9 checks today.
- Wedge: 08 order integrity; 01 product ingestion; 06 catalog QA.
- Board case or account: F22 (failed NetSuite tries, error emails reach nobody); F32 (the Nov 2 stuck QuickBooks job, new on the Nov 6 board); F15 (two inventory files, the Oct 19 fix still client-unconfirmed on the board); F28 (live code L2).

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| One run record per client per run, one line per load and per order run, clean or not, with N of M and what wasn't checked | run record (Kylor, support) | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| Support notes, only where the run record has something to explain | support | "What the data shows, the trail, the ticket, what wasn't checked" |
| Client cards, only where a finding meets the card bar, shown as designs | Kylor only | "Every client card goes through Kylor; none goes to a client" |
| The private page with all of the above, real names, the rubric under every output | private page (Kylor) | "Private page: Kylor and the support lead … never published or committed" |
| `rules/run_live.py` and its tests | sessions | "Each check is a skill … one shared harness" |

## 1. The run

**Clients and checks.** Four clients, the nine checks of Skills 1 to 5:
- Skill 1: loaded with refused lines (BC-DO-03), file refused whole (BC-DO-02);
- Skill 2: customers refused (BC-DO-11), inventory files taking turns (BC-DO-08);
- Skill 3: feed stopped (BC-DO-09);
- Skill 4: push failed (BC-DO-01), held back (BC-DO-01 held), sent never stored (BC-DO-06);
- Skill 5: pictures (BC-DO-05).

The app-build check (BC-DO-07) and the order-email check (BC-DO-12) are retired from the run (`plan/SKILLS.md`
section 2): skip them. Org ids: F22 302, F28 287; find F15's and F32's in the private files
(`~/scratch/dataops/private/fixture_orgs.md`, `briefing/`, earlier raw reads). If they're not there, list one lookup
read per client at Stop 1. Live codes: keep F28 as L2 and give the other three new L-codes, keyed only in the
private file.

**Reads.**
- Each check's own `LIVE_SQL`, its own window ending 2026-11-06 (or the day you run), one org per read, through
  `rules/read_guard.py` (`--org`, `--from`, `--to`, `--window` as the check declares).
- Run the bound SQL with the Postgres MCP (`supercat-postgres-vpn`): SELECT only, under 30 s, with a LIMIT.
- Save the rows privately under `~/scratch/dataops/private/raw/live_<date>/live_run/`, receipt line on top.
- A check that doesn't apply to a client (say, no push export) is written "not applicable: <the setting that says
  so>", never skipped silently. A read that fails or times out is NOT CHECKED, said so; never retried in a wider form.
- **Budget: at most 40 reads in all**, including lookups. List the exact reads at Stop 1. More needs Kylor's yes.
- If the VPN is down: stop and say so. Nothing else tried.

**Runner.** Extend `rules/run_live.py` to all nine checks: it maps each raw read to the check's fixture shape, runs
`evaluate()`, and writes, through `common.finish()`:
- one run record per client to `~/scratch/dataops/private/runs/`;
- the support notes and any card designs.

It prints only L-codes. Add a test that runs it on a frozen copy of one client's reads. Every suite stays green.

## 2. The page and the grading

Private page `~/scratch/dataops/private/reports/live_run_<date>.html` (opened in Chrome, never committed), one section
per client, real names on the page (codes here):
- **The run record first:** its lines as written, clean or not.
- **Then each support note,** and any card design labelled "design, Kylor only".
- **The rubric under every note** (`common.rubric_html()`). Kylor grades as many as he chooses: he's asked to grade
  a handful, not all of them.
- **Four questions answered from the output itself:**
  - Does F32's Nov 2 stop show? If not, say why: the feed check knows daily feeds only.
  - Is F15's two-file fix holding?
  - Do F22's failed tries and empty error-email list show as the tests say they should?
  - Anything on F28?
- **Ticket timing, if time allows** (charter result 2, measured on paper): for each finding, the first HelpScout
  ticket about it (BigQuery `helpscout`, by org), and whether the agent's finding would have come first. These reads
  don't count against the Postgres budget; list them.
- **What surprised you:** an output that's wrong, useless, too long to scan, or missing something support would ask.
  Each becomes a proposed test: name the case and the assertion, and don't write it yet.

## 3. Stops

- **Stop 1, before any read:** the read list (check × client, each with its guard receipt, text only, no database),
  the count against the 40 budget, the org ids found, and the runner change planned. Report in 5 lines or fewer.
- **Stop 2, run and built:**
  - the page;
  - the run records written;
  - `run_live.py` extended and pushed on `do/live-run`, not merged;
  - suites before and after;
  - the evidence record (`plan/EVIDENCE_TEMPLATE.md`) with **Real output: this run** filled in, and **Graded: none
    yet**.

  Kylor reads the page and grades.
- **Stop 3, after his grades:**
  - every "wrong" or "useless" frozen from the saved reads into a new golden case, with its opposite;
  - new cases only: no existing expectation changes beyond `plan/LOCKED.md` items 9 and 17 to 22 without his yes;
  - the evidence record updated with his grades;
  - then a fresh reviewer from `plan/REVIEW_PROMPT.md`.

  A skill is "validated on real output" only for the outputs he read.

## 4. Bounds

- Read-only. No org changes, no client contact, nothing sent anywhere, no alert channel of any kind. Findings are
  Kylor's to act on: don't raise them with anyone.
- Real names, rows and addresses only in `~/scratch/dataops/private/`; the repo gets L-codes. Name-scan every commit.
- Never touch the company repos (`git show` only). Never read or print a stored password or key.
- Not in this task: the intent record, the health record, new checks, the second track, the handoff package. Don't
  fix a check here even when the run shows it's wrong: propose the test.
- Never edit orchestrator files; propose at your stop. Plain words, verdict first, no codes. End every report with
  "Path: step 5. Moved: … Not touched: …".
