# Evidence record: every load, every file type (main track step 4)

Task note `plan/tasks/EVERY_LOAD.md`; decisions `plan/LOCKED.md` items 31, 35 to 38. Branch `do/every-load` (with
`do/kb-fundamentals` merged in, on the orchestrator's word), not merged. Real names, the reads and the before/after page
are private (`~/scratch/dataops/private/reports/every_load_stop2_2026-11-10.html`).

```
Skill: 1 (account for every load), for every file type; 2 (a load that took data away: the full-replace semantics on
every line); 3 (candidate causes for a quiet feed); 5 (options left without option groups)
Increment: the client data map for six clients; one run-record line per load of every file type; three findings from
server code; the null products file (class L); IMPORT_BEHAVIOR.md for every type; the missing list
Branch / merge: do/every-load (commits in the Stop 2 report); not merged

1. What was built
   - The client data map (LOCKED 37): context/L1..L6.json gain data_in lines (every file type in the org's import
     log, plus an org-setting price file: source, who moves it, schedule, what a load does) and data_out lines (orders,
     error emails, the reports folder); 54 lines, each Verified or Inferred with source ids. New sources: server code at
     9a42cee9c, the deploy repos' cron entries (supercat_deploy 6dff73b config-cron.yml; infrastructure_helm 9ef88cf
     values-prod.yaml), the KB by slug, 22 tickets, one transcript, four new reads. rules/context_record.py validates
     the two new sections (a data_in line needs source, mover, schedule and a known effect) and gives EL1 its map.
     Built by evals/extract/data_map_build.py.
   - EL1 v0.1 (rules/every_load.py; checks/BC-DO-13): one run-record line per load of every file type (FILE_TYPES: 25
     labels from the dispatcher, OI:1727-1752, plus the non-feed labels): landed / with warnings / with refused lines /
     refused whole with the server's message; what the load did (replaced the whole set; products updated and the
     left-out ones marked deleted, or, on the original importer with refused lines, not); counts; who moved it from
     the data map, else NOT CHECKED (the log can't say: tools_controller.rb:432-462); the type's own check or "no check
     of its own yet: NOT CHECKED beyond the log". A clean run is its run-record lines and nothing else
     (common.PER_LOAD_ALWAYS). Findings, support only: the null or empty file; options without option groups in the
     same run; sales data rows dropped with no line after 50.
   - A2 v0.3: a file whose only field was 'null' is a finding even when a good file followed (LOCKED 35, class L).
   - FS1: on a missed feed, a declared NOT CHECKED line names the causes that leave no log row (misnamed file, no
     sentinel, file loading off) as candidates, never findings.
   - The data map's reads (rules/data_map_reads.py) and three tables added to the read guard (org_setting_values,
     org_setting_definitions, inbound_emails) with 7 refusals and 2 opposites in rules/test_read_guard.py.
   - IMPORT_BEHAVIOR.md: the fundamentals (FUNDAMENTALS.md section 8, all seven proposals), a row for every other file
     type, the missing list, an orders-out section, KB-vs-code notes. FUNDAMENTALS.md corrected: products' soft-delete
     ignores errors only on the new importer (product_importer_orig.rb:101-102 still guards on errors).

2. Reads (LOCKED 37, approved list of 20; 26 used of the 30 cap; every receipt private)
   #0 org id (orchestrator); settings x6; census v1 x6 refused by the MCP validator before running (mode() WITHIN
   GROUP and a scalar subquery), counted; census v2 x6; integration settings x2 (key whitelist, bound from the
   private list); inbound emails x3, each "permission denied for table inbound_emails" (NOT CHECKED); ledger text
   L5 and L6. HelpScout: 2 BigQuery queries plus 1 schema lookup. Fathom: 1 search, 1 transcript. Deploy repos and
   supercat_server: read-only tarballs at fixed commits in the scratchpad.

3. Evaluated on real output (built, not validated: no person has graded it)
   EL1 on every saved read: L1 136 of 136 loads with a line (Nov 6 read), L2 527 of 527, L3 20 of 20, L4 67 of 67,
   L5 503 of 503 (Nov 7 to 10, the 500-event limit: named on the line), L6 195 of 195; every line judged against the
   client's data map. Findings on real reads: L5, 16 products files refused whole whose only field was 'null' and 5
   empty customers files in four days; L6, every daily sales data load refuses about 32,000 rows and logs 50. The rest
   clean.

4. Tests
   Golden set 341/341 plain and --strict (was 282); rule output 132/132 (was 103); 59 new cases (LOAD-*: one pair
   per file type with a refusal rule, 19; header-only pair; sales data; options; null and empty file, frozen from L5;
   every load clean, frozen from L4; MS-S1b's opposite and its old answer as a trip). SWEEP-1's two soft assertions
   are caught and back to gate. Claim check 248 outputs, 0 dropped; charter lint pass; path gate pass; read guard
   26 reads, 57 refusals, 7 opposites; context test 16 refusals.
   Expectation edits: MS-S1b class L only (LOCKED 35), logged in evals/REGROUND_CHANGES.md.

5. Not done, and why (plan/KNOWN_LIMITS.md rows 8 to 12)
   Step 3's "fix in the next step" items that change saved answers outside LOCKED 9's classes (L1 card wording,
   CR-U1's "isn't counted") and the two that need the rerun's reads; loads with no import event; the shrink of a
   full-replace load (no row count is logged); the leading-zeros and many-orgs soft cases (unchanged); the paired
   option files' soft case SWEEP-3 stays soft (its fixture has no ledger) while LOAD-options-apart is the rule's case.
```

## Review round 1 fix (2026-11-10, by the orchestrator in session, on Kylor's word "do it here")

```
Finding fixed: ten of L1's per-load lines credited SuperCat's pull job, as Verified, for loads before that job ran
(plan/reviews/do-every-load_round1.md, fix now 1).
Change: a data_in line may carry since, the day its mover took over (rules/context_record.py validates it and passes
it to EL1); EL1 v0.2 (rules/every_load.py load_line) names the map's mover only for loads on or after that day and
says "who moved it: NOT CHECKED (before <day>, when the client data map's mover took over, <line>; the log can't
say)" for earlier ones. L1-M1 to M4 carry since 2026-10-20, the first scheduled load in the saved read (the feed
lines' watch_from), with that read added as a source (evals/extract/data_map_build.py; only L1.json changed).
On the saved L1 read: 136 of 136 loads still have a line; the 23 Customers, Inventory, Portal Invoices and Portal
Orders loads before October 20 now say NOT CHECKED for the mover; the 73 from October 20 name the job. The other five
clients' output is byte-identical to before.
Cases: LOAD-mover-since (pass) and LOAD-mover-before-since (trip, the branch's earlier answer); golden set v0.39,
history copy v0.38; no other case changed. One loader refusal added (a since that isn't a date).
Builder fault found and fixed: every_load_build.py was not safe to run twice (a rebuild copied MS-S1b's new answer
into its wrong-answer case); it now keeps the saved trip.
Suites: golden set 343/343 plain and --strict; rule output 133/133 (27 soft missed, 0 caught, 14 no rule); claim
check 249 outputs, 0 dropped; context test 17 refusals; read guard, foundation, outputs, harden, live-run tests, path
gate and charter lint pass.
Not done here: the release record (its SPEC doesn't list EL1 yet) and the round 1 "next step" items.
```
