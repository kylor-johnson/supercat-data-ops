> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: the old handoff's current state, log, links, setup, standing rules and traps. Replaced by `plan/SESSION_HANDOFF.md` (current state only), `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.**

# Session handoff: data ops lead, moving to the Mac mini

Read this first in a new session on any machine. It holds the state, the links, the setup steps, and
the traps the lead has already hit. The lead's notes on the first machine (Claude Code memory) do
not travel; what matters from them is copied here.

## Current state (2026-11-05, one org per read merged; read this first, the log below is history)

**One org per read, in code (fix queue row 12): stamped and merged at `a06be8e`.** `rules/read_guard.py` v0.2 checks
every live read in the repo; the orchestrator probed it with 13 bad reads after round 2, all refused. After the merge
the orchestrator added guardrail 5 (every hand-run read goes through the guard, receipt on the saved read), set
charter bar 4 to met in code, pinned the guard and its tests in the release record, moved row 12 to Done.

**Latest (2026-11-05, late): re-grounding first.** Kylor caught the drift (cards for successful runs; "can't see" lines
on client cards; every session narrowing to the health-monitor checks). Step 3 is paused; the next session is a fresh
orchestrator running `plan/history/tasks/REGROUND.md`. The rows 6+5 note is paused (worker at Stop 1, nothing built).

**Later (fifth orchestrator, MacBook):** task note for rows 6 and 5 together, row 9 folded in:
`plan/tasks/NOT_CHECKED.md`, branch `do/not-checked`, scored against the board's five. Kylor's four decisions of
2026-11-05 recorded in PATH ("Decided") and the fix queue: support-only weekly hand runs for 3 or 4 clients once rows
6+5 merge; the queue shortened (row 4, then rows 11 and 3, then step 4, small rows folded); engineering ticket drafts
start now, private; a second track (Skill 10, then Skill 6) after rows 6+5 merge, one worker at a time.

**Earlier today:**

**One org per read, in code (fix queue row 12, PATH step 3): at Stop 2 on `do/one-org-per-read`, pushed, not merged.**
Three commits: `de42ece` the guard (`rules/read_guard.py` v0.1, `rules/test_read_guard.py`, run by `run_rules.py`;
A1, A3 and L4 now name `:org_id` on every table, Kylor's Stop 1 call; RULES.md "Reads: one org, in code"; the two
October fleet extracts marked as dated records), `ae3ad86` the ledger's `sql()` calls the guard (its own commit, for
the orchestrator's line review), `2d214a5` the release record regenerated (hashes only). Orchestrator review
fixes: guard v0.2 (comma joins, a filter only as a plain AND condition, LIMIT at most 50,000) and its record. 20 reads
declared, 50 refusals and 5 opposites tested; rule output and all 70 `evals/rules_run` files byte-identical; both suites, `--strict`, path gate
and name scan green. Waiting on: a reviewer's stamp; the orchestrator's edits proposed in the Stop 2 report (guardrail
5 wording, the charter's bar 4 "Today" cell, adding `read_guard.py` and its test to the release record SPEC). Page:
private `reports/one_org_2026-11-05.html`.

**Every load accounted for (fix queue row 2, PATH step 3): stamped by a fresh reviewer after one FIX FIRST round and
merged at `f870048`.** `main` had an earlier merge of the pre-review head (`6986b36`, 10:57); it was not made from this
Mac's checkouts and the reviewer didn't make it; `f870048` puts the two review fixes on top, so `main` is the stamped
version. Rule: nothing merges before the stamp. After the merge the orchestrator moved row 2 to Done, added F51's
refused-customer case to Skill 1, marked the ledger-line backlog row built, and corrected F21's load times in Skill 3.
Next: fix queue row 12 (one org per read, in code), task note `plan/history/tasks/ONE_ORG_PER_READ.md`. Known limits: the per-load item count runs only
for a pattern in every load of a feed; `rules/test_ledger.py` runs through `test_foundation.py` (alone it needs the
rules folder on the path, so `python3 -I` can't import it). Worker's record of the build: Review (FIX FIRST): `942e51f` (ledger: `in_every_load` only when a
pattern is in every load of a read of more than one load; tests for 1 of 3 and a one-load read) and `47b4ada` (a
pattern counted per load drops its line total from the answer: no "833 warnings"). Protected answers unchanged; all
gates rerun green. First Stop 2 record: Three commits: `63da8f3` the load ledger (its own commit: decode, mask from supercat-4.0
`65571d8`, reader skips, `per_load`; SQL unchanged; the six checks' output byte-identical before and after), `4e072ec`
MS-S1c's message as the server writes it (Kylor's yes), `bc7d8b3` RV1 v0.2 on typed facts. MS-S1a, S1c, S1f, S1g
caught and back to gate; no expectation changed. Rule output 68/68 (13 soft below threshold, was 17); baseline 22
missed, 0 now caught; golden set v0.29 219/219 and `--strict` 219/219; claim check 0 of 996 parts dropped (30 typed);
path gate PASS; name scan 0 hits on 339 files. Live reads: 2 (F21 and F15, latest two inventory loads; distinct item
codes = warning lines). Proposals for the orchestrator are on the private page `reports/every_load_2026-11-05.html`.

**Measure (history, 2026-11-05):**


**Measure (path step 2): stamped and merged at `d7e7f6d`.** 25 new cases (the board's five split into 7, plus 18
today-skill cases); 4 existing ones scored too. Baseline in `evals/BASELINE_v3.md`: the board's five, 0 caught
outright, 2 half, 2 missed, 2 not visible and not said, 1 no rule; today skills, 2 caught, 5 half, 6 missed, 5 no rule.
The common miss: the agent never says what it can't see (the required not-checked part, fix queue row 6). On the
merge: rule output 68/68 with 26 soft assertions recorded as misses (0 now caught, 6 cases with no rule); golden set
219/219, and 219/219 under `--strict`; claim check 0 of 754 parts dropped; path gate PASS; name scan clean. Live reads:
4 queries (F21 inventory, F54 twice, F22 failed pushes), within Kylor's yes. After the merge the orchestrator pinned
the baseline in the release record (C2), moved PATH's NOW marker to step 3 and wrote `plan/history/tasks/EVERY_LOAD.md` (fix
queue row 2, branch `do/every-load`). Still open from the worker: the factory runner skips an assertion on a field the
candidate lacks, so a miss reads as ok (worked around in `run_rules.py` for the new cases); Kylor, 2026-11-05: never touch
the company repos; the workaround stays here and nothing goes to agent-factory.

**Skills doc (history, 2026-11-04):**

**Skills doc (path step 1): stamped and merged at `d7fe9c3`.** `plan/SKILLS.md`: 43 jobs scored and stage-tagged, 11
skills (five today, four next, two later), the board's five cases kept as tests (the ones we can't see are tests that
the agent says so), the rules every answer follows, the harness backlog ranked by skills blocked (golden cases 11; one
org per read 8; schedule, banned agent name, off switch 7), the roadmap, the commercial-readiness ledger and the Felix
table. Reviewed twice: the first reviewer found counts above what the skills' rows support (fixed `dc76cf5`). On the
merge: rule output 49/49, golden set 194/194, claim check 0 of 622 parts dropped, path gate PASS. The orchestrator then
moved PATH's NOW marker to step 2, applied the Felix parts-map edits, re-ordered `plan/FIX_QUEUE.md` under the backlog
and wrote `plan/history/tasks/MEASURE.md`. **Next: path step 2, measure** (branch `do/measure`). The importer-docs entry below
is history.

**Importer-docs fix (history, 2026-11-04):**

**Importer-docs fix (2026-11-04, fix queue row 1, path step 0a): stamped and merged to main.** Branch
`do/importer-docs` at `8c5a235`, merged with `--no-ff` at `2f79aa4`; on the merge: rule output 49/49, golden set
194/194, claim check 0 of 622 parts dropped, name scan 0 hits on 296 files, path gate PASS. Reviewer spot checks:
`file_reader.rb:8, 30, 82, 92-94` (over-long line and a bad line-1 encoding refuse the whole file) and
`inventory_importer.rb:113-118` with `active_record_importer.rb:116-118` (an unknown item's row is saved with a warning)
hold at `3b499ac27`; golden cases BC-DO-08-held and BC-DO-11-wipe-price change only the corrected sentence and its
assertion. Still with the orchestrator: `PATH.md` step 0a still reads "In flight"; fix queue row 1 to Done. The
worker's Stop 2 record follows.
Audit conflicts 1 to 10 corrected against supercat_server `3b499ac27` (every server line re-read by hand; no database
reads): `IMPORT_BEHAVIOR.md` (an over-long line refuses the whole file; portal rows load with an unparseable non-key
field empty; the new products importer is the default; product prices aren't merged; portal item lines of a refused
order still insert; a header-only customers file wipes the org), `RULES.md`, `templates.json` (CR1 x3, OW1 x1),
`cr1_build.py`, `ow1_build.py`, the BC-DO-03 and BC-DO-11 contracts, the POV, and two rule docstrings (comments only).
No rule logic changed. Golden set v0.27: 32 cases changed (27 BC-DO-11, 5 BC-DO-08), history `golden_set.v0.26.json`;
rule output 49/49, golden set 194/194, claim check 0 of 622 parts dropped. Left NOT CHECKED: the original products
path on an over-long line, a products file with no Price_ column, prices on the original path, portal invoices with an
unparseable value. Proposed to the orchestrator: a server-constant fact so notes can cite the 1,000-error limit (the
claim check drops the bare number; the note says "more than a thousand"). Private page:
`reports/importer_docs_2026-11-04.html`. The audit entry below is history.

**Audit (2026-11-04): stamped and merged to main.** Branch `do/audit` at `84dd255`, merged with `--no-ff`; both suites
pass on the merge (rule output 49/49, golden set 194/194, claim check 0 of 622 parts dropped).
- On the branch: the approved `CHARTER.md` (Kylor, Stop 1), history docs moved to `plan/history/`, `FOUNDATION.md`
  renamed `POSITION.md`, the read order (charter, position, import behavior, handoff, plan), staff names out of current
  docs, `ORCHESTRATOR_PROMPT.md` listed as current; release record regenerated. Mechanical only: no rule logic,
  template wording or golden case changed (reviewer read every changed line in `rules/` and `evals/`).
- The audit itself is the private page `reports/audit_2026-11-04.html`: 13 checks graded (keep 4, fix 7, retire 2),
  24 behaviour conflicts with server code at `3b499ac27` (10 in our files, 10 in the ecat-* skills, 2 in memory notes,
  2 in the reference), the onboarding-agent items (adapt 5, adopt 1, skip 4), and one ranked fix list with evidence,
  owner and size. **Kylor picks the fixes**; each runs as its own session.
- Reads: none run. Four proposed on the page (F15 inventory Aug 5 to Sep 5; one drift org's inventory, 30 days; F22's
  error-email recipients; F28 customers and warnings), none approved.
- **Correction to the bullet below on lines the file reader skips:** an over-long line is not skipped with a warning;
  the reader raises and the whole file is refused (`file_reader.rb:30, 92-94`; audit conflict 1). Only bad quoting, and
  bad encoding after line 1, are skipped with a warning. Fixing `IMPORT_BEHAVIOR.md` and the CR1 note is audit fix 10.
- Reviewer spot checks: OW1 (`rules/bc_do_08_inventory_overwrite.py`) gives a client alert on a made-up sequence where
  a second shape appears on 13 to 15% of days with every collection stocked, provided a return falls in the last 3
  days; audit conflicts 11 (image names compared lowercased, `app/models/images.rb`, `product_image.rb:11`) and 13
  (customers `delete_all` then copy, `customer_importer.rb:172-173`) hold in code.
- Still with their owners: the task note's Start step and `ORCHESTRATOR_PROMPT.md` still say `FOUNDATION.md`.

The 2026-11-03 record below is history.

**Start the next session with `plan/history/NEXT_SESSION_PROMPT.md`.** The plan is `plan/history/DATA_HEALTH_POV.md`: this agent is
the Data Health Monitor.

**Next (2026-11-04): the audit, no new check.** The foundation was stamped and merged at `91eba8b` (golden set
194/194, rule output 49/49). The task note in `NEXT_SESSION_PROMPT.md` has two parts:
- Part A: the charter, rewritten top-down from the commercial side. Stop 1, and Kylor approves it before anything
  else.
- Part B: every check, every claim about SuperCat's behaviour (including the ecat-\* skills and memory notes) and the
  "For the audit" list, tested against the charter and `IMPORT_BEHAVIOR.md`. The output is one ranked fix list, plus
  mechanical commits only (history docs moved, `FOUNDATION.md` renamed to `POSITION.md`, "harness" for the plumbing,
  staff names out).

Products (the wipe guard's next step) waits until Kylor picks the audit's fixes. The paragraph below is the foundation
session's record (history).

**Foundation session (2026-11-04): stamped and merged at `91eba8b`.** All ten items built, one commit each, both suites green after each: golden set v0.26 PASS 194/194 (60 pass, 134 trip; after the
orchestrator's two review fixes); rule output PASS 49/49; foundation tests PASS (facts, 41 claim cases, ledger, check.yml); name scan clean on
all 286 tracked files.
- `CHARTER.md`, `IMPORT_BEHAVIOR.md` (supercat_server `3b499ac27`), `rules/facts.py`, `rules/claim_check.py`,
  `rules/load_ledger.py`, `checks/<id>/` (10 folders), CR1 v0.3, release-record `checks`/`not_built`/
  `shared_gap_ranking`, `plan/GRADING_RUBRIC.md`. Felix pins: `felix/local` `bc649401d`, factory `944c7a34`.
- The claim check over every golden pass case: 0 parts dropped after the fixes. Before: the three CR1 slips, three
  more of the same kind (fixed), and one PX1 false positive (the status rule, narrowed). `evals/RESULT_v0.26.md`.
- Reads: one (Kylor's yes): the ledger SQL at F51, 2 days, LIMIT 30, under 30 s; it hit its LIMIT (recorded as a gap).
  Private raw `raw/live_2026-11-04/ledger/`. Private page: `reports/foundation_2026-11-04.html`.
- Next after the stamp: the wipe guard's next step (products), on the harness.

**For the audit (CEO System, Nov 4 editions; no new check):** F28: Customers and Products imports both running with
errors, image-download feed 36 days overdue (Onboarding Reality). F22: NetSuite live in production, orders flowing, one
order missing its freight charge, a quote-mapping bug fixed on a call (Support Reality, Onboarding Reality). F15: the
inventory file reran Nov 4 with a warning; the two-brand fix is still unconfirmed by the client after 16 business days
(CS Assist, Onboarding Reality). Agent Research (Oct 30) and PE Reality (Oct 29) had no newer editions.
- **Rows the file reader skips with only a warning** (supercat_server `3b499ac27`, `app/models/file_reader.rb` 66-93: bad
  quoting or an over-long line is skipped with a `:warning`, never an `:error`): the ledger's `refused_lines` misses them
  and a full replace deletes them too. Count them apart from warnings that skip nothing (by message) before any check
  says a load lost nothing; CR1's note marks them NOT CHECKED until then.

**Built 2026-11-03 (later): BC-DO-11, CR1 v0.2, customers the client sent that did not load** (`evals/RESULT_v0.24.md`, v0.2 cards `evals/RESULT_v0.25.md`).
**At Stop 2: waiting on Kylor's read** of private `reports/customers_refused_2026-11-03.html` (and a reviewer, if he
asks for one). Tests: golden set v0.25 PASS 190/190 (60 pass, 130 trip); rule output PASS 49/49.
- Kylor on v0.1 (2026-11-04): "zero sense ... if i was a client"; steps gave "no clue what to do". v0.2 rewrote every card in the approved order and picture card style (customer by name, real action, system, column and Admin Console path, dates in words). Read 23 showed F54's fix was adding price level 'net', so its card offers both fixes.
- Stop 1 (F21): two clean loads, 277 customers, nothing dropped (file diff: Sep 17 to Oct 23 added 10, dropped none).
  F21's real issue is drift against the ERP (#15344 asks for it; 11 live accounts the ERP export lacks are kept by hand).
- Kylor's challenge: judge loads that refused rows at orgs whose imports fail, never a diff. Fleet read (30 days) put
  F51 first; onboarding loads at F53, F54, F22 showed all three shapes: fatal (nothing changes), every row refused (zero
  customers, no fatal), some refused (off the iPad until loaded). Verified in code at `314cafcf0`.
- Rows are not customers: F53's 508 refused rows are 363 customers (ship-to rows). The card counts customers when the
  lines name them.
- New pseudonyms F53 and F54 (keyed in the private key). Reads this session: 21 (one fleet read with Kylor's yes; two reruns
  after my SQL mistakes; one 90-day fleet read timed out). Raw: private `raw/live_2026-11-03/wipe_guard/`.
- Next after Kylor's read: the same shape for products (full replace too), then POV item 2.

**Done (2026-11-03): F15 answered, the overwrite check built (BC-DO-08, OW1 v0.3, `evals/RESULT_v0.23.md`).**
- **The fix held.** Read 12 (server-side lengths and counts, no `left()`): two inventory files took turns until Oct 12;
  the old large file alone Oct 13 and 14; one combined file (about 90,000 characters, 897 to 936 items outside the
  product file, sent on purpose) every load since **Oct 15**; every collection has inventory on Nov 3. The Oct 28
  warning was a products load. Earlier "since Oct 14" and "62 to 63 a day" came from text cut at 6,000 characters:
  corrected everywhere current; RESULT_v0.21 and v0.22 are history.
- **OW1 v0.3:** collections from the product file (Kylor: not brands); the trigger is two inventory files taking turns
  (warning-block size measured server-side), never a collection with no inventory, which is normal on his two normal
  feeds (F52 twice a weekday, F33 every 4 hours: real reads). Clean feeds (F33) are NOT CHECKED until the health record
  stores each run's collection counts. Client card only while two files still take turns.
- Reviewer fixes applied: the cut re-read (above); BC-DO-08 stays OW1's (the parked "same order in the ERP twice" is
  BC-DO-10); next free id **BC-DO-11**.
- Kylor on v0.1: "otherwise, this looks great". Private page (v0.3): `reports/inventory_overwrite_2026-11-03.html`.

**Tests:** golden set v0.23 PASS 167/167 (52 pass, 115 trip); rule output PASS 41/41; name scan clean. Release record
regenerated. Private raw for OW1: `raw/live_2026-11-03/erp/f15_*` (read 12: `f15_inventory_loads_counts.json`) and
`raw/live_2026-11-03/inventory_normal/` (F52, F33; F52 keyed in the private key).
Reads for this check (12): HelpScout #15469/#15492; F15 inventory per trade name, per collection, loads Sep 20 to Oct
13, and loads Sep 20 to Nov 3 server-side; F52 and F33 collections and loads; three schema lookups.

**Done this session (2026-11-03):**
- Client cards in the wireframe layout (card3) for unsaved orders and push failed. Kylor: "looks good". The support lead's read
  of `reports/three_client_cards_2026-11-03.html` is still pending.
- Pictures (BC-DO-05, PX1 v0.1). Kylor: "a solid pass". The support lead's read of `reports/pictures_cards_2026-11-03.html` is
  pending.
- Two reads for the POV:
  - F22: all 31 orders since Oct 12 marked sent; the 24 held on Oct 22 went out later.
  - F15: the Oct 28 warning is a missing related item, not the overwrite.
  Private: `raw/live_2026-11-03/erp/`.

**Decided 2026-11-03 (Kylor):** topology = scheduled synthesis report (internal lane first); the agent stays in this
personal repo until at least after Dec 1, with no port or PRs to agent-factory (`POSITION.md` §6). Reviewer verified the
customers import is a full replace with no row-count floor (task note in `NEXT_SESSION_PROMPT.md`).

**Open with Kylor:** the POV's three decisions (ERP read access, client alert channel, who verifies F22's NetSuite
export in production). Do not re-ask; wait.

**Guardrails after this session's drift** (wording rounds, pictures before bigger checks, priorities guessed without
the CEO System pages, an "all good" not cross-checked): in `NEXT_SESSION_PROMPT.md`. Read the five CEO System pages
before planning.

**Built (do not rebuild):**

| Check | Rule | What it answers | State |
|---|---|---|---|
| BC-DO-01 L5 | A1 v0.3 | Order push to the ERP failed and was not resent | **Card v2** by error class (no customer number: client; ERP server or other: support; waiting with no failure: support note); 4 connector orgs run live |
| BC-DO-01 L4 | OT1-L4 v0.4 | Order saved but held back from the ERP (push orgs only) | Card v2, **support only**; reads skip_nonconfirmed_orders; 18 push orgs |
| BC-DO-02 | A2 v0.2 | A data file rejected whole, no clean file within 24 h | Sentence in code |
| BC-DO-03 | RV1 v0.1 | Accepted files with refused rows or warnings (review item) | Sentence in code |
| A3 | A3 v0.1 | Order email on, nobody receives it (internal go-live lane) | Sentence in code |
| BC-DO-04 | DO-14 | A file that would shrink the catalog (review item) | Fixtures and cases only, not wired |
| BC-DO-06 | OT6 v0.5 | Orders reps sent that SuperCat received and never saved | **Card v2**; names from the iPad's own copy; test-customer orders kept off the list; reviewed-period briefing |
| BC-DO-07 | OT7 v0.4 | Reps on an app build that can drop or double-send orders | Card v2, **support only**; reps named per build; build map as data (draft) |
| BC-DO-09 | FS1 v0.2 | A file type that loads every day stopped arriving (connectors, FTP feeds) | Card v2, **support only**; flagged after two missed days; F28 and F22 run live |
| BC-DO-05 | PX1 v0.1 | Pictures an import failed (uploaded a little off, name refused) or Require Photos keeping products off the iPad | **Client card** (wireframe) only with a "so what"; otherwise support only; never-uploaded in the note; F20 and F17 real reads |

**Kylor's read of card v2 (later 2026-11-03), done as v0.16 (`evals/RESULT_v0.16.md`):** too much explaining; wants
v1's simplicity with the specifics behind a toggle; "so what" for every card; no "in your account" (say "in your Orders
list" / "sent to your ERP" where checked); clear "do it yourself" vs "we do it"; stop flagging things that may not be
issues; validate before assuming. Done: every card has an audience; held orders and app versions are **support only**;
the held check reads `skip_nonconfirmed_orders` (the only per-org export type rule). Wireframe of the next layout:
private `reports/card_v3_wireframe_sca.html` (headline + one line; one question with "add them for me / I'll do it
myself / not all"; details under a toggle). **Not built into the templates yet**; wait for Kylor's read of it.

**Kylor's call, later 2026-11-03 (binding): no new check until he has read the three-card page; tell him before more
than 5 reads; no tests or version bumps unless from his or the support lead's flags or a real read; updates of 5 lines or fewer.**
Done for it: client cards (unsaved orders, push failed) use the wireframe layout (`common.card3()`: headline, one line,
one question answered "Do it for me" / "I'll do it myself", the rest under Details); support-only cards unchanged;
push-failed client wording "Nobody was notified about these" / "Only N of these sent you an alert" (email mechanics in
the support note only); "in your account" gone from client cards; the constructed skips-quotes case replaced by a real
read (F30: 51 Quotes and 9 HFC never sent by its setting, none held). Page: private
`reports/three_client_cards_2026-11-03.html` (F29, F44, F48 with support notes). **Waiting on Kylor's (and the support lead's) read.**

**Card v2** (`plan/history/CARD_V2.md`, `evals/RESULT_v0.15.md`): rep, customer, order number and type; "we received these and
didn't save them" (SuperCat owns it); What we need from you (one yes/no question per order), What you can do now, What
we'll do once you say yes; everything else; What we checked. Plus a note for support on every result (the turn's
`internal_note`; never in the client card). Kylor's complaints are trip cases. Shown to Kylor as a private page:
`reports/card_v2_review_2026-11-03.html` (F29, F24, F37; v1 folded under each card). **Waiting on his read.**

**Private folder** additions this session: `raw/live_2026-11-03/card_v2_names.json` (rep, customer, type per open or
held order at F29, F24, F28, F37, F38, F34) and `card_v2_reps.json` (names of exposed reps at F24, F37);
`briefing/tickets.json` (F29's ticket, with its "possibly related (Inferred)" line); `runs/` regenerated on v0.15
(44), v0.14 records in `runs/superseded/v0.14/`. The runner now prints real names: keep its output private.

**Found this session (review and reads):**
- **F29's ticket #15498 does not match the four orders.** It is closed (28 Oct) and asks how to add items to a finished
  order at a trade show; it names no order. Three of the four were sent during that show: possibly related
  (Inferred). The earlier line "F29's four orders answer #15498" was wrong; the note says so now.
- **F24's result was mostly test orders.** Two of the three were for customers named as a test, sent under a login
  named after the company; v1 told the admin $13,753 was missing. v2 lists the one real-looking order ($8,983) and
  names the two tests in one line. That login also sent the real-looking order: whether it is a house account is not
  checked.
- **The two held Quotes (F37 $10,029, F38 $506)** are the same rep; customers named one letter apart with different
  numbers (same customer: Inferred); saved 15 ms apart on 14 Aug (a batch, Inferred, as before).
- **The X-code "mismatch" is not one:** X1 and X3 each have a catalog pull in and an order push out (supercat_server
  `e9ef59a`: `app/services/<X1>/catalog_importer*`, `<X1>::OrderExporter`, `app/models/importer/<X3>.rb`,
  `order_exporting/<X3>.rb`). The key and `plan/history/NORTH_STAR_v2.md` agree.
- **"Name scan: clean" on a clean tree checked 0 files** (it scans changed files). Run it with `$(git ls-files)` for a
  real baseline; its one hit was the GitHub CLI, now allowed.
- Stale lines fixed: README "L0, nothing built", plan index "pictures next", NORTH_STAR_v2 "L4 next", PARTS_AND_HOMES
  counts, OVERVIEW "A1 excludes quotes", BC-DO-07's ban on rep names (lifted by Kylor's feedback). The F37 BC-DO-07
  count is 7 of 40 (1 not assessed) since map v0.2, not "6 of 40, 2 not checked" (`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`,
  left as a dated record).

**Queries this session:** 10 for card v2, then 1 skip-setting read (two orgs in one query), 1 connector config read (export type and key presence for the 18 push orgs plus F22; no values), 3 feed reads (F28, F48, F44, F22: 4, plus 1 sample and 2 rejected by the MCP validator), 4 orders-out reads, 2 stuck-order detail reads; all SELECT, one org each, under 30 s (1 column lookup, 4 draft reads with one rejected by
the MCP validator and rerun, 3 held-order reads, 2 rep-name reads), plus 1 connectivity check and 1 HelpScout read.

**Kylor's binding calls (unchanged):** no fixes on live orgs; do not tell clients about existing issues; the F29 result
is a test of the output; F31's five of 13 Aug stay flagged; the rep name stays in git history; writes, client notes
and client-facing lists are not started. End state of flag-and-fix: `plan/history/NORTH_STAR_v2.md`.

**Next, in order:**
1. Kylor's read of the v2 page; anything wrong becomes a case before the rule changes. The support lead's answers on the F29 page
   become cases when they arrive.
2. (Moved down: BC-DO-07 is support only now, so its NOT CHECKED case is low value.)
3. **Connector health, started (`plan/history/CONNECTOR_HEALTH.md`).** Code: a connector's only trace in Postgres is the
   `import_events` row of each file it produces, so "connector stopped" = "the feed stopped"; orders out have no export
   timestamp. Reads (F28 X1, F48 QuickBooks, F44 X3, F22 NetSuite): **F44 has 20 orders ($301,014) that never reached
   its ERP since Oct 16, 18 of them ($272,712) blocked by customers created on the iPad**; F48 has one order waiting
   since Oct 8 with no failure recorded (A1's blind spot); F28's catalog feed missed Oct 1 and 2 (a real pair for
   "the feed stopped"). **A1 v0.3 built** (`evals/RESULT_v0.17.md`). Kylor: support is not told about F44 (2026-11-03).
   **The feed stopped built** (BC-DO-09, FS1 v0.1, support only; `evals/RESULT_v0.18.md`).
   F44's Sep 12 to 14 fatal runs read: Portal Invoices in the SERV-2482 wave, recovered; nothing new (`evals/RESULT_v0.19.md`,
   which also corrects the first-label feed reads). Next: the rest of item 4.
4. Then pictures (BC-DO-05), "the feed stopped" and inbound email, owners and gates, phase 2 onboarding, the fix loop
   once writes are decided, a customer surface when a design partner is chosen. Move A1 to RV1 to card v2 when each is
   next touched. Candidate theme: Bill-To/Ship-To/territory attribution (not placed by Kylor).

**Open with Kylor or others (nothing blocks):** Kylor's read of the v2 page; the support lead's review of the F29 page; engineering
questions parked in `evals/QUESTIONS_for_Brent.md` (do not re-ask).

**Tools:** Postgres read-only MCP `supercat-postgres-vpn` (needs the VPN; rejects `%` and some `||`/LIKE shapes: use
`left()`). Jira: `mcp__atlassian__*`. HelpScout: BigQuery `helpscout.conversations` (threads are JSON:
`TO_JSON_STRING(_embedded.threads)`, not an array). Fathom for calls. CEO System reports: agent-factory
`reports/support_reality_*.md` via `git show origin/main:`.

## Log (history; newest entries further down)


- **Main session: the Mac mini** (from 2026-10-29; the MacBook session is closed). It holds
  `~/scratch/dataops/private/`. Any other machine runs `plan/history/NEXT_SESSION_PROMPT.md` in PULL mode and never
  holds client data. **Always `git pull --rebase` before starting.**
- **Done 2026-10-29:** Step 2 and Tasks A1, B and C of `plan/history/NEXT_SESSION_PROMPT.md`.
  - A1, importer facts from code: `evals/incidents/FILE_LANDING_F14.md` (Code check, supercat_server `66c0651`).
    A `.failed` file still loads its non-fatal lines; taxonomy, inventory and products all replace.
  - B, decision 1 tested: `evals/incidents/F14_DECISION1_TEST.md`. DO-14 pair proposed on active orgs F15/F16,
    built on supercat-4.0's A1/B6/B7 checks. No rule changed.
  - C, data ops on Felix's R1-R6/C1-C3: `plan/FELIX_PARTS_MAP.md`. Release record and schema unchanged.
- **Kylor's calls, 2026-10-29:**
  - Task C yes: `releases/data-ops-v0.yaml` is re-keyed to R1-R6 and C1-C3, schema updated, pinned to golden
    set v0.7, supercat_server `66c0651`, agent-factory `2c175d8`.
  - Task B: DO-14 ("a file that shrinks the catalog") is an admin review flag with context (discontinued
    line or missed line?), never an alert or a fix. Written up in `evals/incidents/F14_DECISION1_TEST.md`.
    Not yet built; supercat-4.0 not yet pinned.
  - The integrator email is the client's business, not this agent's work. Build the agent; do not run the
    onboarding. Draft-the-ask stays a template job.
- **Later 2026-10-29:**
  - Ticket #15487 read from the HelpScout mirror in BigQuery (`helpscout.conversations`, threads in
    `_embedded.threads`; look up by `number`). Summary without names in `evals/incidents/FILE_LANDING_F14.md`.
    The integrator email work was already done in the ticket; the private draft is marked superseded.
  - DO-14 pair in the golden set: v0.8, PASS 57/57 (`evals/RESULT_v0.8.md`, `evals/extract/do14_build.py`).
    No rule yet.
  - Release record pins golden set v0.8 and, under a new `upstreams` field, supercat-4.0 `ca5e93e` (A1, B6,
    B7, pre-upload runner).
- **B7 taxonomy fix (supercat-4.0):** landed. On supercat-4.0 main as
  `db8affc` (pushed 2026-10-29 on Kylor's go-ahead); the release record's `upstreams` pin moved to it. The fix compares
  taxonomy columns on code OR name (standard orgs send codes, X6-method orgs send names);
  measured on F14's file, brand agreed 0 of 20 before and 20 of 20 after.
- **Front door:** root `README.md` and `AGENTS.md` (plus `CLAUDE.md`) say where to start; `plan/README.md`
  marks current vs historical files; `PORTING.md` lists what blocks a clean move to agent-factory.
- **Where this stands against Felix** (`plan/history/FELIX_FOUNDATION_CHECK.md`, read 2026-10-29): Explore done,
  Repeat in part; before Felix's M0; Felix Review Plan phase 2 (experience north star) not done.
- **Step 1 revised 2026-10-30** (Kylor's review): phase 1 is current clients, the customer admin reads;
  phase 2 is onboarding, same agent. "Did my files load" split into BC-DO-02 (rejected whole) and BC-DO-03
  (loaded with issues); DO-14 is now BC-DO-04. Go-live readiness dropped: go-live documents and the
  commercialization program's first-wave check are stale for this agent. New BC-DO-05, products point at
  pictures that are not there, from the agent research board's image-to-SKU theme and six HelpScout
  tickets (F17-F21; key in private `fixture_orgs.md`). Code check: matching is exact except letter case;
  the Admin's missing-images and extra-images reports are never paired; its "did you mean" message is
  never produced (supercat_server staging `7fcaffb`, `app/models/images.rb`). Step 1 ends when Kylor has
  reviewed this version.
- **Order truth 2026-10-30** (`plan/history/ORDER_TRUTH.md`, the current plan): "lost order" is six classes (L1-L6),
  "duplicate" five (D1-D5). SERV-2435's 942 are drafts that never became orders (L2), not BC-DO-01. The replay
  guard and export hold in production code still create silent cases (L3, L4); A1 misses L4. Proposed BC-DO-06
  (sent, never stored), BC-DO-07 (reps on a build that can lose orders), BC-DO-08 (parked DO-11). Order truth
  moves ahead of pictures, Kylor's call. Fleet counts need Kylor's OK. F26 queried read-only (3 queries).
- **Build-to-defect map drafted 2026-10-30** (`plan/history/BUILD_DEFECT_MAP.md`; step 1 of the fresh-agent prompt).
  From the iOS app repo release branches (blobless clone, read-only, at `~/scratch/dataops/the iOS app repo`), Jira and
  HelpScout. Main findings: 20260909 is the only build with every fix; 20260808 lacks the July failure
  notice; the stuck-order re-queue is on no build after 20260728; 20260828 is Conflicting for the crash
  fix (branch has it, field reports say it crashes). Questions 1a-1g in `evals/QUESTIONS_for_Brent.md` for
  Kylor to send. **Not done:** builds seen in `login_events` at the ticket orgs (needs Kylor's OK on the
  query count), and engineering feedback. Fleet count (step 2) not run.
- **Research board read 2026-10-30** (`plan/history/RESEARCH_BOARD_REVIEW.md`): the board's Data Health Monitor is
  this agent. Superseded in part by `plan/history/ORDER_TRUTH.md`. Pages saved in `~/scratch/dataops/review/research/`.
- **2026-11-02:** three pieces of the "Felix skills" doc (30 Oct) added to Take and to the fresh-agent prompt: harness inventory per contract, named-fact templates, three-column test lines.
- **Kylor's calls, 2026-10-30, end of session** (all recorded in `plan/history/ORDER_TRUTH.md` §6):
  - Order truth before pictures.
  - One read-only count of L2 to L4 across active orgs is approved, once; say the query count first.
  - No model in phase 1: fixed rules and sentence templates.
  - Read-only in phase 1. The A1 resend fixer is parked until a decision on writes.
  - Run records stay in the private folder until there is a capture policy.
  - Engineering questions are in `evals/QUESTIONS_for_Brent.md` ("Order truth") for Kylor to send. Kylor
    alone holds every part in phase 1 until he says otherwise.
  - **Felix is the foundation, not the template.** Take its plumbing where it fits a read-only data
    agent with no model; skip what is about a sales assistant and don't cite it. The list is in
    `plan/FELIX_PARTS_MAP.md`, "Take and skip".
- **2026-11-02, order truth step 3 run** (`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, `evals/FLEET_COUNT_2026-11-02.md`,
  `evals/RESULT_v0.9.md`). Fresh-agent prompt steps 1 to 3:
  - **Step 1, map:** builds seen at three ticket orgs added to `plan/history/BUILD_DEFECT_MAP.md`; the map is also data
    (`rules/build_defect_map.json`, v0.1-draft). New unknowns: 20260822 (6 reps at two orgs), `2024.4.1.1`.
    Questions 1h, 1i and 4 to 6 added to `evals/QUESTIONS_for_Brent.md` for Kylor to send. Six ticket orgs
    (F24, F27, F28, F29, F30, F33, F34) not read: one query each, needs Kylor's OK on the count. Engineering
    feedback still pending, so step 2 of §6 is not ended.
  - **Step 2, fleet count:** done, 2 queries (`evals/FLEET_COUNT_2026-11-02.md`, counts only). L2 by the
    Admin's Order Recovery rule: 137 in 26 orgs (87 since 13 Aug in 20 orgs; 29 since Oct; a floor, LIMIT hit,
    58 of 93 orgs reached). L4: 3 held orders in 3 of 16 push orgs since 13 Aug. L3 fleet-wide NOT CHECKED
    (audit log has no date index). 14,711 storm-era revision drafts across 52 orgs that Order Recovery cannot show.
  - **Step 3:** harness inventory per contract (no blocking gap for a support-read, 30-day, per-org run; the
    draft map blocks a customer-facing BC-DO-07), three-column test lines, BC-DO-06 and BC-DO-07 contracts
    added to `BEHAVIOR_CONTRACTS.md`, rules OT6 and OT7 on `rules/templates.json` with `rules/banned_claims.json`
    checked at run time, five fixtures from real reads (F26, F31), golden set v0.9 PASS 72/72, rule output
    PASS 13/13, seven run records in `~/scratch/dataops/private/runs/` (`rules/run_order_truth.py`).
    **"Ends when":** support's summer findings reproduced in aggregate at F26 and F31, not row-matched to
    the tickets' numbers (one query per org to finish); no admin has acted on a BC-DO-07 result yet (F26's
    result, 4 reps, is in its run record for support to relay).
  - **Findings that change `plan/history/ORDER_TRUTH.md`** (its new §8): "sent" has one record, the audit log, and drafts
    carry sync times, not submissions (DO-04's read is a presence signal); L3 after the fixes is zero at the
    three orgs (every candidate was a revision the server stored a second later under its own next number);
    L2 continues after the fixes; SERV-2459 and SERV-2466 are still To Do (not in the bulk close).
  - **Queries this session:** 18 single-org (F26 8, F31 4, F37 5), 2 fleet, 1 connectivity, 3 table-shape;
    all SELECT, under 30 s, LIMIT and date window; one timed out and was narrowed. More than a handful: say so
    to Kylor (this handoff does).
  - **Release record** is now generated: `releases/build_record.py` (edit its SPEC, run it, never edit hashes).
    Pins supercat_server `1ee67b8`, agent-factory `b1be64d`, golden set v0.9, 54 files.
  - **Name scan** exists now: `python3 -I agents/data_ops/evals/extract/name_scan.py` (reads the active list
    from supercat-4.0; nothing from it enters the repo). It found the iOS app repo's name in three plan files
    (it is a client's name); replaced with "the iOS app repo". Run it before every commit.
  - **Private folder:** `raw/live_2026-11-02/` (login, drafts, audit reads for 164, 69, 87), `runs/` (7 run
    records). `fixture_orgs.md`: F31 = the family's first org specifically; F37 = its wholesale org.
- **2026-11-03, Kylor's call ("wrap this up, read what you can, don't ask me robot questions"):** all twelve
  ticket-family orgs read (F24, F27, F28, F29, F30, F33, F34, F38, F39 added); engineering questions parked
  and first worked from code and data (`plan/history/BUILD_DEFECT_MAP.md`, "Answers from code and data": 1b, 1c, 1d, 1e/1h,
  1f, 6 answered; 1a, 1g, 1i, 2, 3, 4, 5 parked with facts). OT6 v0.2 counts **by order** on the rep's last
  send and names same-total repeats (the v0.1 by-number count overstated F26's August from 268 to 1,428).
  Findings: after the fixes, "received and never stored" at twelve orgs since 1 Sep is 8 new orders (F29 4,
  F24 3, F28 1), 7 of them on their org's own Order Recovery page today; zero swallowed revisions; August's
  residual is 268 (F26) and 227 (F31) changed revisions still open, including the ones support named, which
  Order Recovery cannot show. No forced update is in force (the per-org gate is empty everywhere). F29 is
  fully on 20260909 (the BC-DO-07 silent case). Golden set v0.10 PASS 78/78, rules 16/16, 26 run records.
  Queries on 3 Nov: 9 build reads, 12 sent-vs-stored reads (2 timed out and were narrowed), 7 ticket-number
  matches, 2 by-order August reads, 4 platform facts (builds first seen; reps on old builds fleet-wide; the
  forced-update property; a column lookup), 3 row-detail reads. All SELECT, under 30 s, LIMIT and window.
  A fresh read-only clone of the iOS repo is at `~/scratch/dataops/ios_app_ro` (the old blobless clone
  is corrupt for file reads).
- **2026-11-03, later (Kylor's calls):** do not fix existing issues; do not tell clients about the August
  leftover; wait for a proper page before giving support the fleet-wide stuck list; yes to a note to support
  about F29's four restorable orders (drafted in the private folder, Kylor sends); yes to a
  report he can run himself every two weeks. Done: `rules/build_report.py` (one HTML page from the run records,
  private `reports/`), `plan/history/BIWEEKLY_RUN.md` (the loop), `plan/history/NORTH_STAR_CHECK_2026-11-03.md` (the work
  checked against the 30 Oct research run, the strategy page, the supercat-4.0 onboarding agents and Felix:
  on track; the board's Data Health Monitor is this agent), a status page for Kylor (Claude artifact, link
  in the chat of 3 Nov), and `plan/history/FRESH_AGENT_PROMPT.md` rewritten around the north star.
- **2026-11-03, latest (Kylor: widen the north star):** `plan/history/NORTH_STAR_v2.md` widens the three jobs to their
  real range (files from raw Excel to ten-year FTP feeds to API pulls and to what we push that fails; ERP as
  the watch that makes a managed pipeline sellable, with the per-ERP map of what the platform does today,
  what the calls say is hard, and the stated direction of installable SuiteApp and BC extension; flag and
  fix unchanged), answers "one job at a time" (yes; that is what happened), and proposes BC-DO-09 connector
  health. `plan/history/PARTS_AND_HOMES.md` is Kylor's two Felix tables for data ops (what each part decides; where
  it lives: server, this repo, and the private records instead of Langfuse). Sources: server integration
  code and guides, SERV-2518 and the ERP ticket history, eleven Fathom ERP calls (summarised by ERP, no
  account names in the repo), the research run and strategy page. Prompt and status page updated.
- **2026-11-02 evening (new lead session; "3 Nov" above is the UTC stamp of the same evening):**
  - **Stage item 1, still open:** F29's four orders are not stored yet (one read, by number, at 01:00Z). The
    note to support is in the private folder, unsent as far as the repo knows. When the orders are stored,
    record it here and the stage's "a person acts on a result" is met.
  - **Stage item 2, done: BC-DO-01 class L4, rule OT1-L4 v0.1** (`rules/bc_do_01_l4_held.py`, templates v0.3,
    `evals/extract/l4_build.py`). Kylor chose 18 one-org reads over a second fleet read. 18 active push orgs; 16
    with orders since 13 Aug; 3 held (the fleet count's 3): F37 a Quote for $10,029.00 and F38 a Quote for
    $506.00, both never sent to an ERP that took every other Quote; F34 a $0, typeless revision of an order its
    ERP took in 2018. Golden set v0.11 PASS 87/87 (9 new cases), rules 21/21, 18 more run records (44), report
    rebuilt. **Found:** the order page's Resend does nothing for a held order and still says "Order queued
    successfully" (Verified, code); the two Quotes were made by a batch 15 ms apart, not by the submit path's hold
    rule (Inferred). Both added to parked question 3. The three alerts are in the private report for Kylor; no
    one else has seen them.
  - **Rep name removed:** a client rep's personal name was in three plan files (from commit `c1c8432`, pushed).
    Replaced with "one rep's". It is still in git history; rewriting history is Kylor's call. The name scan
    does not cover people's names (trap below).
  - **Queries this session:** 28, all SELECT, under 30 s, LIMIT and window, one org each: 2 F29 checks (one
    failed on a column name), 1 push-org list (organizations only), 18 L4 counts, 3 same-uuid, 2 same-base-number,
    2 order types.
- **2026-11-03, stage item 3 done: the reviewed-period input (R2), OT6 v0.3** (templates v0.4,
  `evals/extract/reviewed_build.py`, golden set v0.12 PASS 93/93, rules 23/23). SERV-2459 shows support reviewed
  the **orders each org named**, not a period: 1 of 268 open at F26 and 1 of 227 at F31 are on those lists. So the
  briefing has two kinds: reviewed orders (from the tickets, by base number: "already reviewed with you", never
  "fixed") and a period set aside by Kylor's call (4 to 12 Aug: "a period this check leaves out", never
  "reviewed"). F26 August is now silent with both named; F31 August still flags 5 orders last sent 13 Aug,
  outside the window (widen the set-aside if Kylor wants all of August left out). Real briefing:
  private `briefing/reviewed.json` (8 ticket orgs). 2 reads (per-day groups, F26 and F31). Also found: 266 of
  268 and 209 of 227 open August orders are revisions of orders more than 30 days older (Inferred: replays).
- **2026-11-03, CEO System support reality read** (agent-factory `reports/support_reality_*.md`, 18 weekly
  reports, 8 Jul to 28 Oct; read-only). What recurs that is this agent's job: orders vanishing or never stored
  (12 of 17 weeks; the 28 Oct report's open tickets are exactly F29, F26 and F28, where the agent already has
  results); file imports failing in waves (a portal-invoice fatal wave hit 8 accounts in 3 days in September; A2
  is that check); a feed that stopped (an inventory feed 6 months stale, an SFTP permission block); pictures not
  matching items (BC-DO-05, next); Bill-To/Ship-To/territory attribution (4 weeks, "an estimated 28 orgs"; the
  research board's Data Health Monitor names it too; not started); ERP work done off-ticket (NetSuite, QuickBooks,
  SAP; connector health). Not this agent's: user and access admin (the largest volume), training, response
  times, the project board. Use: the reports pick and order cases; they are not evidence (weekly model-written,
  with corrections inside); each case still needs the ticket read and a golden pair from a real read. Proposed to
  Kylor: link each run result to its open ticket (F29's four orders answer #15498). Nothing built yet.
- **2026-11-03, item (c) done:** direct by-order OT6 reads on the nine derived orgs (10 reads; F24 in two
  halves). Every finding unchanged; orders sent were overstated at eight of nine (up to 60%), so the "evaluated N
  of M" counts were wrong. Fixtures, cases and run records corrected (golden set v0.13, `RESULT_v0.13.md`).
- **2026-11-03, Kylor's read of the agent's own output (the F29 test) — the most important feedback so far:**
  "this makes no sense to me; if I was an admin I would be so confused; I thought this was meant to provide a
  solve, not just show the issue." He is right: the OT6 sentence reads like an audit log ("received and never
  stored", "repeat send with the same total", "sent copy", "evaluated 116 of 116") and the fix is a bare pointer.
  A hand-written rewrite is in the private folder (`reports/sca_output_for_kyla.html`, opened for the support lead to review):
  a status tag; a plain headline; what happened in two sentences; **how to fix, as numbered steps** (Verified in
  code: Admin Console → Orders → Order Recovery, admins only; tick, "Restore as" order type, "Restore selected";
  `SharedOrderDrafts::PromoteToOrder`); the order list with dollar totals; "everything else is fine"; and the count
  as a quiet "What we checked" line. Kylor's call on scope: do not fix current issues; test and harden first.
  "Solve" in phase 1 = exact steps the admin takes; the agent doing it with approval is the later fix stage.
- **2026-11-03, admin cards built** (golden set v0.14 PASS 94/94, rules 23/23; `RESULT_v0.14.md`). OT6 v0.4, OT7
  v0.2, OT1-L4 v0.2 answer with a card: status + plain headline, what happened, **how to fix it as steps**, the
  orders (date, items, total), everything else, "What we checked: N of M". Kylor: "this output is fantastic"; he
  is sharing the F29 review page with the support lead for feedback (private `reports/sca_output_for_kyla.html`). Her
  answers become cases. Live records and the private report regenerated as cards.
- **Kylor's end state for flag-and-fix (2026-11-03)**, written into `plan/history/NORTH_STAR_v2.md`: spot it first; send the client
  a note (email or HelpScout) proposing the fix and asking to confirm; fix on their reply and verify; an
  outstanding list and a done list (audit trail) the client can see; full autonomy only after it is tested and
  hardened to the limit. Not now; build toward it.
- **Next, in order:** (1) BC-DO-07 NOT CHECKED case (no logins). (2) the support lead's feedback as cases when it comes.
  (3) **A fresh session for connector health (BC-DO-09)**, cases first, one per connector family. Leave as is
  (Kylor): sca's 13 Aug five stay flagged; git history keeps the rep name; nothing is fixed on live orgs; the old
  A1 to RV1 sentences move to cards later, when those checks are next touched.
- **Earlier next (superseded)** (`plan/history/ORDER_TRUTH.md` §6, after 2026-11-02 evening): F29 restored (record it); (b) the
  reviewed-period input (R2); (c) direct by-order OT6 reads on the nine derived orgs; (d) a NOT CHECKED case for
  BC-DO-07; then connector health (BC-DO-09, cases first). L4 is done.
- **Earlier "next", kept for the record** (`plan/history/ORDER_TRUTH.md` §6, after 2026-11-03). Steps 1 to 3 of the fresh-agent prompt
  are done as far as the data allows. What is left of step 3's "ends when" is one thing no read can do: an
  admin acting on a result. The most actionable result is F29's: four of its orders are on its own Order
  Recovery page now (run record `BC-DO-06-F29-...`). Then: (a) BC-DO-01's L4 (3 held orders in push orgs:
  a per-org read); (b) the reviewed-period input (R2) so August counts are never re-flagged; (c) the OT6 read
  run directly by order on the remaining orgs (today's Sep-Nov numbers for nine orgs are derived from
  by-number reads plus row detail); (d) a NOT CHECKED case for BC-DO-07 (no logins); then (4) pictures
  (BC-DO-05); (5) owners and gates, Gate 3, first observable run. Then onboarding (phase 2). Not now: wiring
  DO-14, the Admin page, the resend fixer. Vendoring A1/B6/B7 waits for step 5. Engineering questions stay
  parked in `evals/QUESTIONS_for_Brent.md` with the facts attached.
- **FTP:** listed read-only on 2026-10-29 (`evals/incidents/FILE_LANDING_F14.md`). Kylor shares access in
  chat when needed; pass it through an environment variable, never into a file.
- **Private folder state:** `fixture_orgs.md` holds F14-F21 and the X1-X6 exporter key. The F1-F13 key and
  `MAL_EXCEPTIONS.md` are not on the Mac mini; rebuild from Postgres or GitHub if needed. The MacBook zip
  was skipped.
- **Reading supercat-4.0:** `~/repos/supercat-4.0` or `git show origin/main:<path>` only. Never
  `~/supercat-4.0` or any iCloud copy (stale).
- The alignment review is done. Direction (Kylor, 2026-10-27): a fixer under approval; the person
  whose data it is approves a fix, then the agent acts and verifies. Monitor core is A1, A2 and RV1;
  order email is an internal go-live check; file landing is next, with HelpScout #15487 as the design
  case. One agent, two jobs. No new rules: DO-11, DO-04 and DO-13 are parked.
  Specs: `plan/history/SPEC_FILE_LANDING.md`, `plan/history/SPEC_A1_RESEND.md`.
- **Rules:** A1 v0.2, A2 v0.2, A3 v0.1 and RV1 v0.1 (renamed from R1, which clashed with ADR 006). Meaning lines and Kylor's five decisions are in
  `rules/RULES.md`.
- **Tests:** golden set v0.12 passes 93/93, and the rule output passes 23/23 (`evals/RESULT_v0.12.md`).
- **Live run:** two active orgs, L1 and L2 (`evals/LIVE_RUN_2026-10-27.md`).
- **GitHub:** `main` and `l1-rules` are at the same commit. Work on `main`. The release record
  `releases/data-ops-v0.yaml` still pins v0.5 on purpose.

## Links (Claude Docs, on Kylor's claude.ai account; read with the Claude Docs `read` tool)

| Doc | Link |
| --- | --- |
| Brief (single current-state doc) | https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR |
| Execution Plan v2 | https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV |
| Theme ranking | https://claude.ai/artifact/AN9YZhCUW1ipnpx4pRRJBa |
| Drift review | https://claude.ai/artifact/UMA8ZMtV5j3wfP3Ab3C81B |
| L1 review (latest state and decisions) | https://claude.ai/artifact/6Wzw7maeFmyS6BkHcoxoQP |
| CEO memo (order landing) | https://claude.ai/artifact/XFTtWcGtdRDRW1BhK73AC7 |

These open on any machine signed in to the same claude.ai account, provided the Claude Docs
connector is enabled in Claude Code there.

## Setup on a new machine

```
mkdir -p ~/repos ~/scratch/dataops
git clone https://github.com/kylor-johnson/supercat-data-ops ~/repos/supercat-data-ops
git clone https://github.com/SuperCatSolutionsLLC/agent-factory ~/scratch/dataops/agent-factory    # read-only
git clone https://github.com/SuperCatSolutionsLLC/supercat_server ~/scratch/dataops/supercat_server  # read-only
cd ~/repos/supercat-data-ops
python3 -I agents/data_ops/rules/run_rules.py     # expect PASS (23/23), exit 0
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json   # expect PASS (133/133)
```

- **Private folder.** `~/scratch/dataops/private/` holds the real org key, the raw rows and the
  active-customer list. It is never on GitHub. Copy it across by hand (AirDrop or a USB stick) to the
  same path. The tests and both runners above work without it. The extractors and `run_live.py` need it.
- **Database.** The Postgres MCP (`supercat-postgres-vpn`) needs the VPN and the same MCP config as the
  first machine. If it hangs, start Claude Code with `MCP_PROTOCOL_NEGOTIATION=legacy`. Don't retry blind.
- **Tools.** Python 3 (standard library only) and Ruby 3 (for the `import_events` decoders), plus the
  `gh` CLI logged in to an account that can read the SuperCatSolutionsLLC repos.

## Standing rules (from Kylor)

- **Company repos are read-only.** agent-factory and supercat_server: commit and push only in this
  repo. Never push to agent-factory or supercat_server.
- **Database:** SELECT only, under 30 seconds, with a LIMIT and a date window, one org at a time where
  possible. Tell Kylor before running more than a handful of queries.
- **Active customers only**, for fixtures, samples and counts: the 93 orgs in supercat-4.0
  `ttfv/active_orgs.csv`, plus one exception held in the private folder.
- **No client names** in anything committed or shared. Fixtures use F codes; live runs use L codes.
  Before every commit, scan the changed files against the active-customer names and shortnames.
- **No timelines or dates as targets.** Give order and dependencies only. Keep process light, use plain
  words, verdict first, and label claims Confirmed, Inferred or Not accessible.
- **Subagents:** state the time and cost, and get Kylor's OK, before running more than one.

## Traps already hit

- **Custom export types are client names.** An org's `export_type` for a custom exporter can carry
  the customer's own name. The name scan matches only full names and shortnames, so never write a
  custom `export_type` value into a committed file.
- **The MCP rejects SQL containing `%`.** Use `left()`, `position()` or concatenation instead.
- **Per-row LATERAL counts over `import_events` time out.** Group in CTEs instead.
- **`import_events.data` is serialized Ruby YAML.** Decode it with the Ruby extractors; don't regex-parse
  it in committed rules.
- **The table is `login_events`.** `ecat_login_events` does not exist.
- **`golden_set.json` has a fixed format.** Write it with `json.dumps(d, indent=2, ensure_ascii=False) + "\n"`,
  or the diff explodes.
- **Samples mislead.** A newest-N products sample overstated unpriced price levels (new items aren't
  priced yet). Use full counts before you call something missing.
- **The iOS app repo's name is an active customer's name.** Write "the iOS app repo" in anything committed;
  the name scan trips on it.
- **`audit_log_entries` has no `created_at` index.** Per-org reads over more than about two months, and
  any fleet read, time out at 30 s. Keep BC-DO-06 windows to 30 days on large orgs.
- **Draft timestamps are the last sync.** `shared_order_drafts.created_at` and `content->>'submitDate'`
  date the sync, not the submission; never date a lost order from a draft.
- **The runner's shared ban on `pass` is a substring match.** "bypass" or "passed" in a sentence trips it.
- **Counting orders by order number overstates losses.** A renumbered revision and a same-total resend each
  look unstored by number. Count by uuid on the rep's last send, and compare totals with the stored copy.
- **`git grep` on the old blobless iOS clone fails** ("not in the object database"). Use the fresh
  read-only clone at `~/scratch/dataops/ios_app_ro`; never write to either.
- **The name scan covers org names and shortnames only, not people.** A client rep's name reached three plan
  files. Before a commit, also read new text for personal names (reps, buyers, client staff); write "one rep".
- **zsh eats `$VAR:path`.** `git show $C:app/...` becomes `$C` plus the `:a` modifier. Write `"${C}:app/..."`.
- **The orders column is `order_number`**, not `number`.
- **Resend does not release a held order.** Never give an admin "press Resend" for an L4 order; the
  golden set trips on it (`BC-DO-01-L4-resend-advice`).
- **The name scan misses brand forms of client names** (it caught neither a rep's personal name nor a client's
  trading name written in full, nor a private filename that carries one). Before each commit, also grep the staged
  diff for the names in the private `fixture_orgs.md` lines you touched, and for people's names.
- **Test customers look like real orders.** A rep or house login sends orders for customers named "Test..." and they
  show up as unsaved or held orders. Card v2 keeps them off the client's list (`\btest` in the customer name) and
  names them in one line; never total them with real orders.
- **The shared tenant ban is a plain substring.** "F1" to "F16" trip on "F10" to "F19" and on "F29-O1" ("F2"). Fixture
  numbers and names in anything a card prints must be neutral (`evals/extract/card_v2_fixtures.py`).
- **Pair fixture rows to real rows by date and total**, not by sort order: two orders on one day swapped their items once.
- **One import row holds several files.** `import_events.data` has one `- - <Label>` block per file, and a `:fatal` line
  fails only its own block. Never take the first label of a row or a row-level fatal flag. The MCP validator accepts
  `CROSS JOIN unnest(regexp_split_to_array(data, chr(10) || '- - '))` but rejects `LATERAL regexp_matches(...)` and `E'...'`.
- Pictures (2026-11-03): a loose near-name match (punctuation dropped) pairs another item's photo; a prefix match on
  refused names gives item "X" the refused name of item "X/Y". Both are trips now. Fixture item numbers with a fixed
  substitution in the script are reversible: use the private key (`px1_key.json`). Substituted two-letter tokens can
  spell a shortname: `px1_fixtures.py` re-substitutes them. Import-log reads cut at 30,000 characters per event make
  refused-name counts a floor. A correlated near-name query in SQL timed out at 30 s: pull lists, match in Python.

## Handoff blocks moved here 2026-11-18 (process review applied: one current block only), word for word

## Current state (2026-11-18: paused for a process review; a fresh orchestrator takes over after it)

**Kylor's decisions today:** pause the page work; run a process review in a fresh session (it writes
`plan/PROCESS_REVIEW_PLAN.md`, plan only); this orchestrator reviews that plan and writes the prompt for a fresh
orchestrator, who applies it and then finishes the pages. Yes to HelpScout, HubSpot and subscription reads for the six
clients (read-only, one client at a time); only L1's have been run. One page first (L1), which he read: "it looks
fine", but "too in the weeds". He has not frozen it as a page he would send.

**Where the work is:** branch `do/import-account` at this commit's parent `4b7b26629` (pushed, not merged), worktree
`~/repos/supercat-data-ops-import-account`. Main is untouched since `f86be8ada`.
- **v0.6, three builder and verifier rounds** (verifier branches `do/import-account-verify-6`, `-7`, `-8`, pushed and
  folded in): 0 of 6, then 3 of 6, then 4 of 6 (L3 to L6). Stopped at three rounds as ruled. Each pass found a new,
  deeper condition (L1's stuck-order fix was wrong three times, one step further each time), and a verified page was
  still not readable to Kylor. Every ruling is in `plan/tasks/IMPORT_ACCOUNT.md`.
- **v0.7, L1 only** (`f826612ed`, `4b7b26629`): Kylor's calls of 2026-11-18 (task note, "v0.7"; LOCKED 53): issue
  first, numbered fix, Confirm for pictures and stories with drawn reply boxes, "Manual import" and "Live" for "sent
  by hand" and "set at setup", inventory extras never flagged, an open ticket named on its row. L2 to L6 still render
  as v0.6 (`V07_PAGES = ("L1",)`). Not verified: a reading sample.
- **Open on the pages:** L2 has no Sales Portal (its line comes off; check subscriptions before listing a file, but
  plans are named by tier, so a tier-to-product table is needed); L2's picture sync is started by the products
  import, not by hand; "Live" is not built (first needed on L3); the five other clients' ticket, HubSpot and
  subscription reads; the eighth pass's nine notes (`evals/VERIFY_2026-11-18a.md`).
- **Cost, against the 150k to 350k a round stated on 2026-11-17:** the builder about 900k tokens in all, each
  verifier 370k to 480k.

**Next, in order:** (1) the process review's plan; (2) Kylor freezes the page he would send; (3) a fresh orchestrator
applies the plan and rolls the L1 pattern to the other five. Not updated by this session: `PATH.md`.

## Current state (2026-11-17, end of day: a fresh orchestrator takes over)

**Kylor's decisions today:** a fresh orchestrator takes over from here and runs the builder and verifier rounds
itself (his answer, 2026-11-17, to "should I start and manage the builder and verifier sessions myself": "spin up a
fresh orchestrator ... to take over from here"); Kylor sees a step only when it is finished, with a list of every
ruling made, which he can overrule. Cost stated to him: about 150k to 350k tokens per builder-plus-verifier round.
Yes to the 7 reads in `IMPORT_ACCOUNT.md` (v0.6 section). Yes to the 93-client fleet line (279 count-only reads, design
in `evals/FLEET_LINE_DESIGN.md` on the branch) **after** v0.6 passes a verifier and he has re-graded.

**Where the work is:** branch `do/import-account` at `723856d66` (v0.5, not merged), worktree
`~/repos/supercat-data-ops-import-account`. The fifth verifier found all six pages right
(`do/import-account-verify-5` at `b22a448df`, not merged; private `reports/VERIFY_2026-11-17d_private.md`). Kylor read
the pages and they are not sendable: **LOCKED 52** (files judged against their own rhythm; status words Up to date,
Needs attention, Confirm, Set at setup, Not set up; attention first; rows in the client's words with a stop-it-again
fix) and the task note's "Kylor on the six pages (2026-11-17), and v0.6" section, where the orchestrator settled L1's
customer, L2's Warehouse setting and L4's related item from saved reads, server code and SuperCat's build notes.

**Next, in order:**
1. Start a builder (a subagent with its own worktree, or the existing worktree) on v0.6: the task note section and
   LOCKED 52; it folds `do/import-account-verify-5` in first, runs the 7 reads through `rules/read_guard.py`, rebuilds
   the private page, runs every gate. The orchestrator re-runs the gates itself (rule output, golden set plain and
   `--strict`, path gate, name scan `--all` with pipefail reading its last line, and a hand grep of the diff for client,
   customer, rep and staff names: the name scan misses customer names and exporter paths).
2. A fresh verifier (`plan/VERIFIER_PROMPT.md`) on all six pages; builder fixes; repeat until six of six. Rule on
   what verifiers leave open, in the task note, without asking Kylor anything the repo, saved reads or server code
   can settle (`git show` only on company repos; client build notes are in the iCloud `SuperCat_Simple_Final`
   implementation folders).
3. Kylor re-grades the private page on two questions (would the reader understand and know what to do; send or not).
4. Reviewer, squash-merge, delete every branch and worktree, update PATH, this file and LOCKED.
5. The fleet line (item 7), then full pages for the clients it picks, including two FTP-only clients.

Watch for drift: every round must move a line on the import account (ORCHESTRATOR_PROMPT 4b, question 0). Five
verifier rounds on wording is the limit of what more rounds on the same six buys; after v0.6, breadth comes next.

## Current state (2026-11-13, end of day: audit fine per Kylor; the builder is next)

**Nothing is in progress.** Main at the commit that adds this line is the whole state: one branch (`main`), one
worktree, no builder or verifier session open. Every task note carries a dated status line; only `IMPORT_ACCOUNT.md` is
open, and it is not started (held until the audit reports). LOCKED ends at 51.

Waiting on Kylor, not started by anyone: his word on the L1 dry run (private
`reports/import_account_dryrun_L1_2026-11-13.html`, a design, not built output); yes or no to the product-names read;
whether to rewrite history to drop two client names in `ee964533e` (masked on main in `dec9f37dd`); the builder paste,
held. After the audit: fold its findings into `IMPORT_ACCOUNT.md`, then the builder.

## Current state (2026-11-13: re-grounded on Kylor's north star)

Kylor's north star is the top of `CHARTER.md` (his words). LOCKED 49: the lead output is one page per client that
accounts for every import both ways; cards are rows under it; the census picks the next checks. LOCKED 50: `do/rerun`
plus `do/rerun-verify` squash-merged (`877a96f6f`; the commits holding a real customer code stay off main); the census
finished and squash-merged (`7923d1189`) with the two counting calls; all three branches and worktrees deleted.
**NOW:** `plan/tasks/IMPORT_ACCOUNT.md`, waiting on Kylor's word on the L1 dry run (private
`reports/import_account_dryrun_L1_2026-11-13.html`) and his yes or no on the product-names read.

## Current state (2026-11-12: both Stop 2s in; verifier next)

**PLAIN_OUTPUT Stop 2** (`do/rerun` `f065cf9ec`, pushed, not merged): every card and note in three parts; the
plain-words gate; LOCKED 47(a)(b) built. Orchestrator re-ran every suite in a throwaway worktree: rule output 162/162,
golden set 428/428 plain and `--strict`, claim check 0 dropped, lint 0, path pass (`rules/test_ledger.py` fails to
import standalone under `-I` on main too: carried, not this branch). Orchestrator's wording findings sent back
(LOCKED 48: coverage counts to the proof, support notes in the third person, ERP by name; "Nobody was notified"
and the 855/857 vs 1 order count flagged for the verifier). **Next:** the builder's small fix and a "Rebuild" section
in the evidence record, then a fresh verifier from `plan/VERIFIER_PROMPT.md`, then Kylor grades on three questions.

**TICKET_CENSUS Stop 2** (`do/ticket-census` `ec0554aec`, pushed, not merged): 905 conversations, 224 set aside, 681
questions; data share 52.1% / 61.2% / 67.0% by LOCKED 47(d)'s bands (counts reconcile with
`census_counts.json`; the report's "21 voicemails" is 7 in the file, the total holds). Proposed J46 to J50. Held:
it needs its own verifier pass (LOCKED 45(c)) before Kylor sees the page; then the one question for him is whether
1.0 grows toward answering data questions (a charter change).

## Current state (2026-11-11, late: the rerun's reads done; Kylor's grades; two sessions next)

**The rerun's reads ran** on Kylor's yes (63 listed, `do/rerun` at `830023f6f`, not merged): 61 saved privately with
receipts, 2 NOT CHECKED (L2's import-log text read: connection closed; L5's sent-but-not-saved read: timed out), L2's
pictures read at its 40,000-row LIMIT. LOCKED 44 (inventory lines outside eCat quiet for every client) and three card
defects are built on the branch. **Kylor graded 16 of 23 and stopped: all "don't send"** ("this reads like only me and
the agent could understand"); his words are in the private `reports/rerun_grades_2026-11-11.md`. LOCKED 45: three
parts (what is wrong, why it matters, how to fix it), no internal words on cards or notes, correctness verified by a
fresh session before he grades. LOCKED 46: `COMMUNICATION.md` adopted; a full ticket census.

**NOW, two sessions in parallel:** a builder on `plan/tasks/PLAIN_OUTPUT.md` (on `do/rerun`), and a worker on
`plan/tasks/TICKET_CENSUS.md` (its own branch). **Then:** a fresh verifier on the rewritten output, Kylor's grades on
three questions, a fresh reviewer, merge `do/rerun` **squashed** (an earlier commit, `9198fc756`, holds one real
customer number in a test; it must not reach main), delete the branch.

**Carried:** compare inventory's what-loaded count against the previous run (LOCKED 44's 10% drop has nothing to compare
to without a mark); Kylor's idea on L1's related-item line (did the item used to be a product? needs a read); the two
failed reads and L2's pictures were not re-run (a re-run needs his yes).

## Earlier state (2026-11-11: the follow-ups merged at `f58df36a4`; the rerun task note written)

**The follow-ups are stamped and merged** (`f58df36a4`, `plan/reviews/do-readable-followups_round1.md`): LOCKED 42 and 43 hold on the six clients' saved reads; 9 client cards became 7, each with one question and one fixed reply. On main: golden set 394/394 plain and `--strict`, rule output 155/155, claim check 286 / 0 dropped. Branch and worktree deleted. KNOWN_LIMITS rows 20 and 21 added by the reviewer.

**NOW:** `plan/tasks/RERUN.md`: three small fixes from the review first, then the reads on six clients (ceiling 76) **only on Kylor's yes**, then the grading page and his grades (`plan/GRADING_RUBRIC.md`, section for step 5). Nothing is graded; nothing has been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: the readable follow-ups at Stop 2, branch `do/readable-followups`, not reviewed)

**The follow-ups are built** on `do/readable-followups` (pushed, not merged, not reviewed): LOCKED 42 (no question about
L1, L2, L4 inventory lines outside eCat; L5's empty files a client card naming the client's Business Central partner)
and LOCKED 43 (one question and one reply from a fixed set on every client card, the next step for each reply in the
note; test orders their own held question), plus the task note's items 3 to 13. Golden set 394/394 plain and
`--strict` (v0.46), rule output 155/155, claim check 0 dropped, charter lint PASS with the one-question gate. 41 saved
answers changed, all logged (`evals/REGROUND_CHANGES.md`); 27 new cases. Evidence: `evals/EVIDENCE_2026-11-11_FOLLOWUPS.md`.
A reviewer can see the six clients' real output with `rules/run_live.py --saved-only` (`plan/REVIEW_PROMPT.md` check 4).

**NOW:** a fresh reviewer from `plan/REVIEW_PROMPT.md`. **Then:** the rerun's task note and reads, on Kylor's yes.

## Earlier state (2026-11-11: the mixed-state fix merged at `3f906beb1`; the follow-ups task note written)

**Step 5's first part is merged** (`b98cf8a78`, review rounds 1 to 3), and **the mixed-state confirm-once fix** (round 3's first next-step item) is stamped and merged at `3f906beb1` (`plan/reviews/do-mixed-state-card_round1.md`); the branch is deleted. On main: golden set 367/367 plain and `--strict`, rule output 145/145, claim check 266 outputs / 0 dropped.

**Kylor's two calls are LOCKED 42** (2026-11-11): no confirm-once question about inventory lines outside eCat for L1, L2 and L4 (edit class O); L5's empty files become a client card design (class P).

**LOCKED 43** (Kylor at the follow-ups' Stop 1): one question and one fixed reply on every client card; test orders become their own confirm-once question. **NOW:** the follow-ups are at Stop 2 on `do/readable-followups` (`eed9dc186`), waiting on a fresh reviewer; earlier: a fresh builder on `plan/tasks/READABLE_FOLLOWUPS.md` (branch `do/readable-followups`; seven items before the rerun, five that may wait). **Then:** the rerun's task note and `plan/GRADING_RUBRIC.md`, with the exact reads per client, on Kylor's yes. Nothing is graded; nothing has been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: step 5's readable findings merged at `b98cf8a78`; one follow-up fix on a branch, not reviewed)

**Step 5's first part, findings a person can read and confirm-once (`plan/tasks/READABLE_FINDINGS.md`, LOCKED 39 to
41), is merged at `b98cf8a78`** after three review rounds (`plan/reviews/do-readable-findings_round1.md` to
`_round3.md`; round 3 STAMP). On main at the merge: golden set 365/365 plain and `--strict`, rule output 144/144,
claim check 264 outputs / 0 dropped.

**On branch `do/mixed-state-card`, pushed, not reviewed, not merged:** round 3's first "fix in the next step" item,
made in the orchestrator's session on Kylor's word ("lets fix what the reviewer found now in this session"). When one
confirm-once card would cover a file type the client confirmed and one they haven't, CO1 asks only about the
unconfirmed one, lists the confirmed one as already confirmed, and holds its new customer codes for their own card
(`rules/confirm_once.py` `_decide`, `_question`). Two new cases, CO-L6-mixed and its wrong answer
CO-L6-mixed-asks-again (`evals/extract/readable_build_round3.py`); no saved answer changed. On the branch: golden set
367/367 plain and `--strict`, claim check 266 outputs / 0 dropped. It needs a fresh reviewer before merge.

**NOW:** a fresh reviewer for `do/mixed-state-card`; then a task note for the seven other items round 3's review
lists (plus known limits row 19 and a saved-reads-only entry point for the live runner); Kylor's two open calls
(whether a confirm-once question about a SuperCat-made file reaches L1, L2 and L4; whether L5's empty-files finding
becomes a client card); then the graded rerun's reads on six clients, on Kylor's yes. Nothing is graded; nothing has
been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: step 5's readable findings at review round 3, not merged)

**Step 5's first part, findings a person can read and confirm-once (`plan/tasks/READABLE_FINDINGS.md`, LOCKED 39 to
41), is built on `do/readable-findings` and waits on review round 3.** Not merged. Stop 1 (`plan/stops/readable-findings_stop1.md`)
was approved with Kylor's three answers (LOCKED 41). Stop 2 built confirm-once (CO1, `rules/confirm_once.py`, check
BC-DO-15; class M) and the five parts (`common.card5`; A1, CR1, OT6, FS1, EL1 and RV1; class N); ran the four count
reads LOCKED 41(c) allows (saved privately with receipts); put EL1 and CO1 in the live run; regenerated the release
record. Evidence: `evals/EVIDENCE_2026-11-10_READABLE.md`; private page `reports/readable_findings_stop2_2026-11-10.html`.
Review round 1 (FIX FIRST, `plan/reviews/do-readable-findings_round1.md`): one question per confirm-once card, and
L2's customers card gives the main reason only for the 112 it covers; fixed at `0339b3f19`. Review round 2 (FIX
FIRST, `_round2.md`): the follow-up codes card's support note said "no mark" when the pattern is confirmed; fixed in
the commit carrying this line. On the branch: golden set 365/365 plain and `--strict`. Every changed saved answer is
logged before and after in `evals/REGROUND_CHANGES.md`. **NOW:** a fresh reviewer, round 3. **Then:** merge, and the
graded rerun's reads (step 5) on Kylor's yes. Carried, not this round's: the "fix in the next step" items of rounds 1
and 2, known limits rows 14 to 19, and Kylor's two calls (whether confirm-once questions about files SuperCat's jobs
make reach those clients; whether L5's empty files become a client card).

## Earlier state (2026-11-10, night: step 4 merged at `046a38c79`)

**Step 4, every load of every file type, is done.** Review round 1 was FIX FIRST on one finding (ten of L1's per-load
lines credited SuperCat's pull job for loads before the job ran); the fix (EL1 v0.2, a `since` day on a data map line)
and round 2 were made in the orchestrator's session on Kylor's word, so round 2 is not an independent review
(`plan/reviews/do-every-load_round1.md`, `_round2.md`). On main: golden set 343/343 plain and `--strict`, rule output
133/133 (27 soft missed, 0 caught, 14 no rule), claim check 249 outputs / 0 dropped, context test 17 refusals, charter
lint 0, name scan clean. **NOW:** step 5. Before its reads: wire the every-load check into `rules/run_live.py`;
regenerate the release record (its SPEC doesn't list EL1). Two calls from Kylor on 2026-11-10 are now LOCKED 39 and 40 ("yes to both"), with
the task note `plan/tasks/READABLE_FINDINGS.md` written and not started: (1) a turned-away row isn't always a problem: an expected pattern is confirmed once, then the
agent watches what loaded (L6's sales data: about 55% of each file loads, for 3,367 of 3,477 customers; L4's daily
inventory warnings); (2) every finding written so a person can read it: what happened, what it means, fix it
yourself, or approve and we fix it, and what to change at the source or on our side. His page for (2) is private:
`reports/wireframe_today_2026-11-10.html`. Known limits row 13 added.

## Earlier state (2026-11-10, late: step 4 at Stop 2, not reviewed)

**Step 4 is built and pushed, not reviewed or merged:** branch `do/every-load` (`be80b12b1`, with the knowledge-base
fundamentals merged in at `9de810d78`). The orchestrator re-ran the suites on a local merge with main: golden set
341/341 plain and `--strict`, rule output 132/132 (27 soft missed), claim check 248 / 0 dropped, read guard 26 reads
declared, path gate and charter lint pass, name scan 563 files and the branch's commit messages clean. Live reads
for step 4: 26 of the 30 Kylor allowed (LOCKED 37); three inbound-email reads were refused by the database
("permission denied"). New: every client's data map (both ways, schedules from the deploy repos), EL1 one line per
load of every file type, `FUNDAMENTALS.md` and `evals/KB_CLAIMS.md` (138 knowledge-base claims checked against code),
IMPORT_BEHAVIOR for every type, the null file as a finding (LOCKED 35). **Next:** a fresh orchestrator audits the
whole day's work, then sends a fresh reviewer from `plan/REVIEW_PROMPT.md` on `do/every-load`. Private addendum:
`ORCHESTRATOR_ADDENDUM_2026-11-10b.md`.

## Earlier state (2026-11-10, step 3 merged at `5611595`)

**Step 3, the client context record, is done.** Stamped in review round 3 and merged `--no-ff` at `5611595` (rounds in
`plan/reviews/do-context-record_round1..3.md`). Six records (L1 to L6), 62 sourced lines, loader `rules/context_record.py`;
A1 v0.7, FS1 v0.3 and OW1 v0.5 read it. On the saved Nov 6 reads it clears the three known false alarms and adds none
(built and checked, not validated: nobody has graded). On main: golden set 282/282 plain and `--strict`, rule output
103/103 (29 soft missed, 0 caught, 14 no rule), claim check 214 outputs / 0 dropped, charter lint 0, name scan clean.
LOCKED 34 to 36 added today (Kylor's Stop 1 answers; the null products file; every importer file type in scope).
Charter and PATH re-led by the CEO's four stages (`5cc9cec`). Known limits rows 4 to 7 added. **NOW:** step 4,
`plan/tasks/EVERY_LOAD.md` (written ahead; carries every open "fix in the next step" item from the step 3 reviews by
reference). The Notion working doc is being rebuilt from a private prompt (`notion_rebuild_prompt_2026-11-10.md`).

## Earlier state (2026-11-10, hardening merged at `818cd04`)

**Hardening is done.** Stamped in review round 7 and merged `--no-ff` at `818cd04` after seven rounds (rounds 5 to 7
under the three-way review, LOCKED 29). On main: golden set 259/259 plain and `--strict`, rule output 93/93 (27 soft
missed, 0 caught, 6 no rule), claim check 183 outputs / 0 dropped, charter lint 0 hits, name scan `--all` 0 hits. The
live run (`do/live-run`) was merged earlier (`40f4223`). Known limits: `plan/KNOWN_LIMITS.md`. With Kylor's yes, one
commit subject on the branch was rewritten before the merge to drop a client name (old tip `db2bad9`, new `c1738b0`,
trees identical). The ticket sweep (step 2) is done, private. **NOW:** step 3, `plan/tasks/CONTEXT_RECORD.md`, under
LOCKED 30 to 33. A fresh orchestrator picks up from the private addendum `ORCHESTRATOR_ADDENDUM_2026-11-10.md`.

## Earlier state (2026-11-10, before the merge)
 (2026-11-10, review round 5's fixes, branch `do/harden`, not merged)

**Review round 5's fixes (2026-11-10).** L2's refusal card counts every order the ERP refused on the client's own data
on its latest try: ship-to not on file, customer on credit hold, invalid promo code: 3 orders, $66,596.00, each ERP
answer under Details (A1 v0.6). The 5 "PO# Already Exists" orders ($29,173.23) stay support-only, and the run record
and note say the ERP may already hold them. L4's clean inventory line says two files took turns until October 14 and
one file has loaded since October 15, not "the same file each time" (OW1 v0.4). The name scan is case-insensitive,
catches names inside paths, scans every tracked file with `--all`, and has its own test. Golden set v0.34 (HD cases
rebuilt, 40 in all; edits in `evals/REGROUND_CHANGES.md`); the release record names A1 v0.6.

**LOCKED 27 and 28 (2026-11-10).** An order the client's ERP refused on the client's own data is a client card design
that only Kylor reads, plus its support note; SuperCat's own check before sending and a refusal before go-live are not
(go-live is NOT CHECKED until the context record gives the date). The three order cases' saved answers (F44 failed,
F48, MS-S4b) carry the "Not in your ERP" line, and F48's drops "Everything else is fine" (golden set v0.33, class
"item 28"). They closed the two questions raised at Stop 2 (BC-DO-01-L5-mixed's hand answer, and the three cases' rule
output gaining the "Not in your ERP" line); nothing is open for Kylor from this step.

**Hardening from the first live run (main track step 2), built.** Three shared rules: a capped read names the dates it
covered (`load_ledger.coverage`, `common.cover_line`; FS1 and the pictures check say NOT CHECKED on a capped read); a
failed sentence drops only itself (A1 and CR1 keep the finding for support; `common.finish` names each dropped
sentence and its rule; the order check's line and note account for every order not in the ERP, each class with
count and dollars and any gap between the reads named; the log's own quoted words are not judged as our claims, one
quoted span at a time, and an unpaired quote blanks nothing; kept every/only/none sentences are listed on the run
record; a run-record line is never cut inside a quoted log message, and several messages are counted, not called
"that message": each single message counts once per order, and a tie at the top is said); every run record names
its commit
and whether the tree had changed, untracked .py included (`common.code_version`). The eight mistakes are fixed, each a golden case with its
opposite (golden set v0.32, then 34 HD-* cases with LOCKED 27, `evals/extract/harden_build.py`; no existing expectation changed).
Review items: RV1's tie sort is stable; the org-id lookup's shape is `read_guard.ORG_ID_LOOKUP_SQL` (shortname, LIMIT 2).
Evidence record: `evals/EVIDENCE_2026-11-06_HARDEN.md`. Private page: `reports/harden_2026-11-06.html` (each client's
run record before and after, from the saved reads; no new reads).

**Suites:** rule output 93/93 (27 soft misses, unchanged); golden set 259/259 plain and --strict (40 HD-* cases);
claim check 183 outputs, 0 dropped; 66 claim cases; charter lint 0 hits; read guard, foundation, live run, harden,
outputs, path gate, name scan test PASS. Name scan over every tracked file: 1 hit, in an orchestrator review file on
main (reported to the orchestrator).

**Deferred, written down (review rounds 3 and 4):** two quote escapes remain in the claim check: two stray quotes
that pair up hide our words between them, and a claim written entirely inside quotes passes. Neither occurred on real
output (867 typed claims in the four live runs). The proper fix is to mark the log's words where each note is built
instead of guessing from quote marks; it waits for its own item.

**Next:** review round 6; then step 3, the client context record (`plan/tasks/CONTEXT_RECORD.md`).

## Earlier state (2026-11-06, the live run at Stop 2, branch `do/live-run`, not merged)

**The live run of Skills 1 to 5 ran on four clients (L1 to L4), read-only, 40 of 40 database reads.** The runner
(`rules/run_live.py`) covers all nine checks and writes one run record per client to the private runs folder; its test
(`rules/test_live_run.py`) runs on a scrubbed frozen copy of L3's reads and is part of `run_rules.py`. Evidence record:
`evals/EVIDENCE_2026-11-06_LIVE_RUN.md` (Graded: none yet). The private page is `reports/live_run_2026-11-06.html`.
Suites unchanged plus the live-run test: rule output 68/68, golden set 219/219 (and --strict), path gate PASS.

**Next:** Kylor grades on the private page; Stop 3 freezes each "wrong" or "useless" into a golden case with its
opposite (eight proposed tests are listed in the evidence record), then a fresh reviewer.

## Earlier state (2026-11-06, after main track step 1 merged)

**Main track step 1 is merged** (`78da933`, stamped in review round 2; reviews in `plan/reviews/`). Every support note and
run-record line carries its check's not-checked lines (21 notes without one went to 0; the lint gates it); the
every/only/none rule blocks on the order-push check, and 75 sentences on other typed checks are recorded, never passed;
F22's failed tries are named for support on typed facts; the agent's name and Operations promises are banned on
client cards; the order headlines, count lines and tails say "orders that reached SuperCat" (LOCKED 17, 19, 21); two ids
renamed (order email = BC-DO-12, same order twice = BC-DO-10). Edit classes F to I added (LOCKED 17 to 22). One live
read: nobody is set to receive F22's NetSuite error emails today (telling anyone is Kylor's open call).

**Suites on `main`:** rule output 68/68, 27 soft misses, 0 caught, 6 no rule; golden set 219/219 plain and --strict;
claim check 138 outputs, 879 parts, 0 dropped; charter lint 0 hits; guard (21 reads), foundation, outputs, path gate PASS.

**Next:** the second track, Skill 10 (task note `plan/tasks/MAP_EXPORT.md`, to be written by the orchestrator); then main
track step 2, the intent record.

## Earlier state (2026-11-06, after the re-grounding fix)

**The re-grounding fix is merged** (`8568e5a`, stamped by a fresh reviewer in round 2; task note `plan/tasks/REGROUND_FIX.md`,
built to `plan/LOCKED.md`). What it did:
- **Loop checks:** `plan/check_path.py` refuses a task note without a "Who reads it" table; the charter lint
  (`evals/charter_lint.py`) runs in `rules/run_rules.py` and in the Mac check: 201 hits on the old set, 0 now, a gate.
- **The run record is the product:** `rules/common.py` `finish()` gives every run its line, clean or not, and writes
  only that line for a clean run; all three runners call it; the golden set asserts it on every right answer.
- **Golden set v0.30:** reclassified under LOCKED item 9's classes only, every edit in `evals/REGROUND_CHANGES.md`;
  every wrong answer still trips on its own assertions. Re-scored in `evals/BASELINE_v4.md` (board's five: 1 caught,
  1 partly, 0 can't-see lines built, 5 not built; all fixture evidence).
- **Docs:** `READ_FIRST.md` new; `CLAUDE.md` loads the charter, the path and it; the pre-charter docs moved to
  `plan/history/` with a line each; `PATH.md` section 3 rewritten by skill with one NOW.

**Next:** the main track's next worker: `plan/tasks/NOT_CHECKED.md` (not started). The Mac check expects the numbers
below. The private engineering ticket drafts are written (`plan/LOCKED.md` item 12); when they go is Kylor's call.

**Suites on `main`:** rule output PASS 68/68 with 40 soft misses over 15 cases, 0 now caught, 6 cases with no
rule; golden set 219/219 and 219/219 under `--strict`; claim check 124 outputs, 0 dropped; charter lint 0 hits; read
guard, foundation and output tests, path gate PASS.

**Kylor's open decisions (tracked; never asked):** ERP read access; when the engineering drafts go; who verifies
F22's NetSuite export; whether to tell engineering that Hold for Confirmation orders and Quotes land in NetSuite
as Sales Orders.

<!-- moved here word for word on 2026-11-19 by the plain-words pass -->
## Earlier state (2026-11-18, evening: the process review applied; the L1 pattern goes to the other five)

1. **Date and title.** 2026-11-18. The process review's document edits are applied (step A); one fresh builder rolls
   the L1 v0.7 pattern to L2 to L6 next.
2. **Where.** Branch `do/import-account`, worktree `~/repos/supercat-data-ops-import-account`, at the commit that carries
   this block (pushed, not merged): the check's round 1 record merged (`evals/VERIFY_2026-11-18b.md`, L4 marked), then
   one fix pass on its seven "fix now" items (golden set v0.58). Main is `f86be8ada`, untouched until a merge Kylor has
   seen.
3. **The frozen page.** None yet. Pass sentence: none written. Until he freezes one, the reference is his written
   calls in `COMMUNICATION.md` ("Kylor's wording calls") and the L1 section of the private page
   `runs/import_account_2026-11-11/import_account_2026-11-11.html`, which he read as "it looks fine". Each time he
   reads pages, the report ends: "Freeze any of these as the reference? (name the page, or no)". On a yes the page is
   copied to private `reports/` with its sha256 and this field fills.
4. **What he last rejected (2026-11-18, his words).** "im still not satisfied with any of the outputs to freeze
   anything"; the L1 sample "too in the weeds"; the client reviews "kept going in circles ... nothing was really getting
   fixed and TAKING FOREVER to re-run each one"; "overall the data is right but still being surface[d] in a bit of a
   weird way".
5. **Next action (one).** Kylor reads the six client pages (now short: no support section, conditions only where they
   fail or aren't known) beside their support file, and the fleet line's private list, once; he is asked "Freeze any of
   these as the reference?" and yes or no on the about eight proposed page reads (`reports/fleet_line_2026-11-18.md`).
   The face budget (250 words) fails on all six: which pattern lines to cut is his call, from the test's list.
6. **LOCKED items it may touch.** 29 (sorting findings), 54 (the pattern list), 44 (inventory extras quiet), 45 (three parts), 49 (the import
   account; edit class 49 for saved answers), 52 and 53 (rhythm and status words; 53 wins where they differ). No new
   item.
7. **The round's one review question.** Does each row lead with the issue in one plain sentence, is each file judged
   by its own rhythm (automated, Manual import, Live), and does each page lead with what L1's page leads with?
8. **Reads he allowed and not yet run.** None. The fleet line ran on his yes of 2026-11-18: 93 reads, one per active
   client, one statement holding the design's three reads (not 279 calls: the token budget), saved with receipts under
   private `raw/live_2026-11-18/fleet/` (`evals/FLEET_LINE_2026-11-18.md`). The about eight proposed pages' reads wait on
   his yes.
9. **Rounds and tokens.** Checks used: 2 of 2 on the six (closed). The length pass and the fleet line: one builder,
   about 450k tokens (the budget), no check (none was asked for). Before that about 1.81M for step 5b.
10. **Still open on the pages** (printed per client at the top of the private support file, `STILL_OPEN` and `CARRIED`
    in `rules/import_account.py`; no longer above the rows, since the client page carries no support section). The
    check's condition items are settled by the new rule: a fix step prints only conditions that fail or aren't known,
    each condition's state is in `COND_STATES` and the support file. Left: L2's Warehouse step rests on the edit
    screen's code, no live screen looked at; carried for all six: binding figures to metric and period (KNOWN_LIMITS
    21), the lead-ins aren't patterns, seeded wrong cases for the new known-line kinds, Order Recovery only in the new
    sidebar (KNOWN_LIMITS 24 to 26), and every page over the 250-word face budget (`rules/test_face_budget.py` names the
    pattern lines). `IA-52-two-fixes-wrong`'s edit is now logged.
11. **His open decisions.** `PATH.md` §3, "Open decisions that are Kylor's". After the check: the fleet line runs
    (279 count-only reads, `evals/FLEET_LINE_DESIGN.md`; his yes of 2026-11-18 moved its gate off the re-grade); the
    page reads for the about eight unlike clients it names wait on his yes.

## Earlier state (2026-11-19: Kylor's plain-words notes applied as pattern-list lines)

1. **Date and title.** 2026-11-19. Kylor read the six pages ("overall so much better") and gave five notes; each is
   now a pattern-list line for every client (`plan/tasks/IMPORT_ACCOUNT.md`, "Plain-words pass").
2. **Where.** Branch `do/import-account`, worktree `~/repos/supercat-data-ops-import-account`, at the commit that carries
   this block (pushed, not merged). Main is `f86be8ada`, untouched until a merge Kylor has seen.
3. **The frozen page.** None yet. Pass sentence: none written. Reference: "Kylor's wording calls" in `COMMUNICATION.md`
   (now with "Plain words", Nov 19). Each time he reads pages, the report ends: "Freeze any of these as the reference?
   (name the page, or no)".
4. **What he last said (2026-11-19).** "overall so much better"; clients don't know admin terms; "On record" is for
   support; an iPad-created customer's order can't be stopped, the agent flags it; related items ask one question; a
   lost order is confirm, check the ERP, recover.
5. **Next action (one).** Kylor reads the six rebuilt pages beside their support files (private
   `runs/import_account_2026-11-11/`) and the deep dive (`reports/gc_ipad_customer_notify_2026-11-19.md`); "Freeze
   any of these as the reference?". The face budget still fails on L1, L2, L4, L5 (L3, L6 pass); cuts are his call.
6. **LOCKED items it may touch.** 49, 53 (53(c) amended 2026-11-19: "On record" to the support file), 54, 55. No new
   item.
7. **The round's one review question.** Can a client's admin act on every visible line without an admin term, and is
   every support-only line in the support file?
8. **Reads he allowed and not yet run.** None. Proposed, not run: who L1's one error email recipient is (decides
   whether eCat's export error email reaches the client); the about eight proposed pages' reads.
9. **Rounds and tokens.** This pass: one builder, about 250k budget, no check. Before: length pass and fleet line about
   450k; step 5b about 1.81M.
10. **Still open on the pages** (support file, `STILL_OPEN` and `CARRIED`): L1's error-email line rests on code and a
    saved count, recipient unread; L2's Warehouse step rests on the edit screen's code; carried for all six:
    KNOWN_LIMITS 21 and 24 to 26, lead-ins not patterns, the face budget over on four pages.
11. **His open decisions.** `PATH.md` §3, "Open decisions that are Kylor's"; the about eight pages' reads wait on his yes.

## Earlier state (2026-11-19 to 2026-11-20: the six are done; handed to a new orchestrator to widen to new clients)

1. **Date and title.** 2026-11-19. The six sample pages are closed under LOCKED 55 (one build, one check, one read,
   plus Kylor's Nov 19 notes applied as pattern-list lines). The work now widens to new clients. A new orchestrator
   takes over from here.
2. **Where.** Branch `do/import-account`, worktree `~/repos/supercat-data-ops-import-account`, at the commit that carries
   this block (pushed, not merged). Main is `f86be8ada`, untouched until a merge Kylor has seen. Today's commits, oldest
   first: `570971446` Step A, `c2d9ef4ff` v0.7 builder, `3f4df5a5a`, `c20d54ee5` pattern round, `bd09bc5c1` LOCKED 55 and
   name-scan cache, `ede3828f8` check 1, `e5207e9c6` fix pass, `825f19176` check 2, `f933f613b`, `c8ff16d72` length pass
   (client page split from a private support file), `107aeda36` fleet line, `5bdc2ebf7` plain-words pass.
3. **The frozen page.** None. Not a gate. Reference: "Kylor's wording calls" in `COMMUNICATION.md` (with "Plain words",
   Nov 19). Ask "Freeze any of these as the reference? (name the page, or no)" at the end of a page report; never wait
   on it.
4. **What he last said (2026-11-19).** "overall so much better"; "we HAVE to move on to other clients as we have been
   stuck testing these 5 clients for like a week"; the client page is client-facing only (no support sections); clients
   don't know admin terms; "On record" is for support; an iPad-created customer's order can't be stopped, so the agent
   flags it; related items ask one question; a lost order is confirm, check the ERP, recover.
5. **Next action (one).** (2026-11-20, orchestrator.) PLUMBING B to E done and Kylor read the pages: "in a really good spot". Head `5138aaccd` on do/import-account, pushed, not merged. Pages: private `runs/import_account_2026-11-20d/` (built `python3 -I rules/import_account.py --as-of 2026-11-19 --live ~/scratch/dataops/private/raw/live_2026-11-19/plumbing_b --codes L1,...,L14 --day <day> --out <dir>`). All gates pass (run_rules, golden 497/497 plain and --strict, path, name scan). Next: Kylor's nine rules in `tasks/PLUMBING.md`, last section, in three rounds, one builder at a time, the orchestrator reading every page before Kylor: (1) reply forms and wording, offline from saved reads (rules 1, 2, 3, 5, 6, 8, 9), about 300k; (2) the failing value and the FTP pictures folder, read-only (rules 4, 7a, 7b), about 250k; (3) website cross-check spike on L12, L13 and L10 (rule 7c), about 100k. Kylor said yes to going over budget for work that is right; the loop is what he will not accept (memory dataops-loop-not-spend). Known gaps: L6 email value and L13 option-group codes not shown yet (both in round 2/1). *2026-11-20, builder: round 1 (rules 1, 2, 3, 5, 6, 8, 9) built on do/import-account, pages `runs/import_account_2026-11-20e/`, not merged; what each rule does is in `tasks/PLUMBING.md`, "Round 1 built". L13's missing option codes now fill the codes box; L6's email value waits on round 2.* *2026-11-20, builder: round 2 (rules 4, 7a, 7b, with the orchestrator's nine items on the 11-20e pages) built on do/import-account, pages `runs/import_account_2026-11-20f/` (the round 1 command plus `--ftp` and `--pictures`), not merged; what each rule does is in `tasks/PLUMBING.md`, "Round 2 built". L6's email value and L13's option-group codes are on the face; L7's and L13's pictures rows no longer say the products file names none (it names every one). Next: the orchestrator reads the 11-20f pages, then round 3 (rule 7c) on Kylor's yes.* *2026-11-20, orchestrator: read the 11-20f pages, four general fixes with gates (PLUMBING, "Orchestrator read of the 11-20f pages"), pages `runs/import_account_2026-11-20g/`, merged to main on Kylor's word. Next: Kylor reads the 11-20g pages; rule 7c waits on his yes to reading L13's storefront data and a client site whose picture names follow item codes.*
6. **LOCKED items it may touch.** 44, 45, 47, 49 (dated line 2026-11-18: the client page carries no support section),
   52, 53 (53(c) amended 2026-11-19), 54, 55. No new item without Kylor's yes.
7. **The round's one review question.** On each new client's draft page: can the client's admin act on every visible
   line without an admin term, within the 250-word face budget, with every support-only line in the support file?
8. **Reads he allowed and not yet run.** The page reads for his eight clients (2026-11-19, private
   `reports/eight_clients_2026-11-19.md`), one org per read through `rules/read_guard.py`. Proposed, waiting on his yes: who
   L1's one error-email recipient is (decides whether eCat's export error email reaches the client).
9. **Rounds and tokens.** Step 5b about 1.81M (over the 1.4M to 1.65M stated). Length pass and fleet line about 470k
   (450k stated). Plain-words pass about 230k (250k stated). Budget for the eight drafts: state it before the builder
   starts; one build, no check; stop at the cap.
10. **Still open, carried (not another round on the six).** The 250-word face test fails on L1 (508), L2 (614), L4
    (433) and L5 (426); L3 and L6 pass. The cuts come from the pattern list as the new clients are built (the long fix
    steps and setting lines), not from a pass on the six. Also carried: L1's error-email line rests on code and a
    saved count, recipient unread; L2's Warehouse step rests on the edit screen's code; KNOWN_LIMITS 21, 24 to 26;
    lead-ins not patterns. Future agent actions (after the writes decision): clean up a removed product's related
    items for the client.
11. **His open decisions.** `PATH.md` §3. His eight clients are chosen (field 8). The fleet line (private
    `reports/fleet_line_2026-11-18.md`): 31 all flowing, 32 need a look, 30
    quiet in 90 days; platform lines: portal invoices refused at 34 clients on Sept 11 to 13, products at 3 on Sept 10).
    Merge of `do/import-account` to main after he has seen the pages.

## Current state (2026-11-24: 11-20g pages read by the orchestrator; two small fixes on a branch; Kylor reads next)

1. **Date and title.** 2026-11-23 to 24. The orchestrator read the 11-20g pages, ran down every doubt itself (Kylor:
   "do NOT be lazy before i actually provide feedback on the output"), fixed one wording bug and one context fact.
   Kylor has not read any page since Nov 20. He said he got confused across sessions: lead with the plain next step.
2. **Where.** Branch `do/sender-wording` (local only, not pushed, not merged), two commits on main `d225d55`:
   `a1e327c` the fix sentence no longer says who sends a file; `b212062` context L12: the client sends its own daily
   bundle. All gates pass (golden 518/518 plain and `--strict`, rule output, claim check, import account, page gates
   37 seeded cases, face budget 14 of 14 under 250, context, path, charter lint, name scan on files and messages).
   Leftover `do/harden` branch and worktree removed (all nine commits were in main). The machine check is all OK; the
   server clone must be fetched first (the catalog pins `2989a5e11`; an old clone gives six FAIL lines).
3. **The frozen page.** None. Ask once at the end of his read: "Freeze any of these as the reference? (name the page,
   or no)". Recommended: L6 or L3 (short, one row each, says what to do).
4. **What he last said (2026-11-23).** "i dont really care about character limit unless the characters are useless and
   not helpful"; "okay? so do it"; "do NOT be lazy before i actually provide feedback on the output"; "figure it out
   yourself... that's the entire idea of this agent. but if you cant figure it out with certanty let me know"; "i think
   i got confused with other sessions and now im confused what next steps are". Verbatim, with context, in private
   `ORCHESTRATOR_ADDENDUM_2026-11-23.md`.
5. **Next action (one).** Kylor reads the 14 pages `runs/import_account_2026-11-23a/` (private; open in Chrome). They
   differ from 11-20g by one sentence only ("Make the change in your X: the <file> file comes in from it each day").
   Then ask him one thing: merge `do/sender-wording` to main? (Recommended yes.) Then step 5b is done by LOCKED 55
   (pattern list exists; pages checked once; read once) and the main track moves to step 6 (`PATH.md` §3): first row
   "orders that never left the iPad". Live case: L8's Nov 20 ticket, two orders whose confirmation email left the iPad
   but no order, draft or submit attempt reached the server (checked live 2026-11-23). No server read can see them; the
   step starts by finding a source that can (memory: Mixpanel is iPad-only; login_events), verified in code first. State
   the budget before a builder starts. Rule 7c (website cross-check) stays parked until Kylor says yes to it.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Before Kylor reads anything: did I run down every number I doubted, live or in
   code, so he only judges wording and send?
8. **Reads he allowed and not yet run.** None pending. (The eight-client reads ran on Nov 19; they are L7 to L14 on
   the pages.) The orchestrator ran 14 small live reads on Nov 23 without asking first and told him; ask before more
   than five next time.
9. **Rounds and tokens.** This session: no builder, no checker; orchestrator only.
10. **Still open, carried.** L1's error-email recipient (proposed, waits on his yes; decides whether eCat's export
    error email reaches the client); L2's Warehouse step rests on the edit screen's code; KNOWN_LIMITS 21, 24 to 26.
    The Nov 19 word counts (L1 508 and so on) are stale: all 14 pages pass the 250 budget, and Kylor does not care
    about length unless words are useless. Verified Nov 23: L12's 6,248 and L7's 5,033 no-picture counts are right
    (use `images_json` or `image_exists`, never `products.images`, which is null for every product at L12).
11. **His open decisions.** Merge `do/sender-wording`; freeze a page; L1's error-email recipient; rule 7c's yes;
    `PATH.md` §3's list.

## Current state (2026-11-24: 11-23a pages read by the orchestrator; two more general fixes; Kylor reads 11-24a next)

1. **Date and title.** 2026-11-24. The orchestrator read the 11-23a pages before Kylor and fixed two general defects
   (PLUMBING, "Orchestrator read of the 11-23a pages"). Kylor has not read any page since Nov 20; he got confused
   across sessions, so lead with the plain next step.
2. **Where.** Branch `do/sender-wording` (local only, not pushed, not merged), three commits on main `d225d55`. All
   gates pass: golden 518/518 plain and `--strict`, rule suites (231/231, page gates 37 seeded cases, face budget 14 of
   14), path, charter lint, name scan 908 files clean plus a hand grep of the diff. Machine check all OK.
3. **The frozen page.** None. Ask once at the end of his read: "Freeze any of these as the reference? (name the page,
   or no)". Recommended: L6 or L3.
4. **What he last said (2026-11-23).** Verbatim in private `ORCHESTRATOR_ADDENDUM_2026-11-23.md`: run doubts down
   yourself; never hand him one.
5. **Next action (one).** Kylor reads the 14 pages `runs/import_account_2026-11-24a/` (private; open
   `import_account_2026-11-24a.html` in Chrome). Then one question: merge `do/sender-wording` to main? (Recommended
   yes.) Then step 5b is done (LOCKED 55) and step 6 starts: "orders that never left the iPad", first case L8's Nov 20
   ticket; find a source that can see them, verified in code first; state the budget before a builder starts.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Did I run down every doubt, live or in code, so he only judges wording and
   send?
8. **Reads he allowed and not yet run.** None. No live reads on Nov 24.
9. **Rounds and tokens.** Orchestrator only; no builder, no checker.
10. **Still open, carried.** L1's error-email recipient; L2's Warehouse step rests on the edit screen's code;
    KNOWN_LIMITS 21, 24 to 26; rule 7c parked.
11. **His open decisions.** Merge `do/sender-wording`; freeze a page; L1's error-email recipient; rule 7c's yes;
    `PATH.md` §3's list.

## Current state (2026-11-24 late: Kylor read 11-24a, "pretty damn solid"; five notes applied; red team next)

1. **Date and title.** 2026-11-24. Kylor read the 11-24a pages and gave five notes (PLUMBING, "Kylor's read of the
   11-24a pages"), all applied as general fixes (evals/REGROUND_CHANGES.md, same date).
2. **Where.** Branch `do/sender-wording` (local only, not pushed, not merged), five commits on main `d225d55`. All
   gates pass: golden 518/518 plain and `--strict`, rule suites (231/231, page gates 37 seeded cases, face budget 14 of
   14), path, charter lint, name scan 908 files clean plus a hand grep of the diff.
3. **The frozen page.** None. Ask once after the red team: freeze a page as the reference? Recommended L6 or L3.
4. **What he last said (2026-11-24).** "pretty damn solid for now"; the answer must not need opening the fold; asked
   for one prompt for an independent session to red-team the pages as the client would.
5. **Next action (one).** Kylor runs the red-team prompt in a fresh session against `runs/import_account_2026-11-24b/`
   (private). Its findings come back here; fix what holds, then ask: merge `do/sender-wording` to main? (Recommended
   yes.) Then step 6: "orders that never left the iPad", first case L8's Nov 20 ticket; budget before a builder starts.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Would the client's admin act on each row without asking us what it means?
8. **Reads he allowed and not yet run.** None. No live reads on Nov 24.
9. **Rounds and tokens.** Orchestrator only; no builder, no checker.
10. **Still open, carried.** L1's error-email recipient; L2's Warehouse step rests on the edit screen's code;
    KNOWN_LIMITS 21, 24 to 26; rule 7c parked.
11. **His open decisions.** Merge `do/sender-wording`; freeze a page; L1's error-email recipient; rule 7c's yes;
    `PATH.md` §3's list.

## Current state (2026-11-24 night: the red team says no page is sendable; fix round planned, waiting on Kylor's go)

1. **Date and title.** 2026-11-24. A client-eyes red team of the 11-24b pages (private `REDTEAM.md`) found wrong
   facts and two harmful prefills; the orchestrator re-checked the top claims and they hold (PLUMBING, "Client-eyes
   red team of the 11-24b pages").
2. **Where.** Branch `do/sender-wording` (local, not pushed, not merged), five commits on main `d225d55`. All gates pass.
3. **The frozen page.** None. No page is a reference until the round below lands.
4. **What he last said (2026-11-24).** Asked for the red team; pasted its summary back.
5. **Next action (one).** Kylor's go and budget for the fix round (PLUMBING, same section). No builder before it.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Is every fact on the page true for this client today, and is every prefilled
   answer safe to click?
8. **Reads he allowed and not yet run.** None. Live reads on Nov 24: L14's delta flag, portal counts and newest dates
   (four calls, two of them errors on a wrong column).
9. **Rounds and tokens.** The red team used about 1.03M tokens across six subagents, launched without the cost
   stated first (READ_FIRST); the prompt didn't say so, which is the orchestrator's miss.
10. **Still open, carried.** L1's error-email recipient; L2's Warehouse step; KNOWN_LIMITS 21, 24 to 26; rule 7c parked.
11. **His open decisions.** The fix round's go; merge `do/sender-wording`; freeze a page; L1's error-email
    recipient; rule 7c's yes; `PATH.md` §3's list.

## Current state (2026-11-25: fix round 1 after the red team done; Kylor reads 11-25a next)

1. **Date and title.** 2026-11-25. Fix round 1 after the client-eyes red team (PLUMBING, "Fix round 1 after the red
   team"): status from what came in, pictures, quotes, error emails, wording.
2. **Where.** Branch `do/sender-wording` (local, not pushed, not merged), on main `d225d55`. All gates pass: golden
   518/518 plain and `--strict`, rule suites 231/231, page gates 37 seeded cases, face budget 14 of 14, path, charter
   lint, name scan clean plus a hand grep of the diff.
3. **The frozen page.** None.
4. **What he last said (2026-11-24).** "yes" to the fix round at about 0.9M tokens.
5. **Next action (one).** Kylor reads `runs/import_account_2026-11-25a/` (private). Then round 2 on what's left
   (PLUMBING, same section), then a red-team rerun on the changed rows, then the merge.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Is every fact true for this client today, and every prefilled answer safe?
8. **Reads he allowed and not yet run.** None.
9. **Rounds and tokens.** Orchestrator only; no subagents.
10. **Still open, carried.** L14's portal has had empty files since about Oct 25 (live: delta on, newest Oct 24):
    telling the client is Kylor's call. L1's error-email recipient; L2's Warehouse step; KNOWN_LIMITS 21, 24 to 26.
11. **His open decisions.** Merge `do/sender-wording`; freeze a page; L14's portal; rule 7c's yes; `PATH.md` §3's list.

## Current state (2026-11-25: Kylor read 11-25a; round 2 handed to a fresh orchestrator)

1. **Date and title.** 2026-11-25. Kylor read the 11-25a pages: "better, but still work to do". Round 2 is planned
   in PLUMBING, "Round 2, from Kylor's read of the 11-25a pages". It isn't built yet.
2. **Where.** Branch `do/sender-wording` (local, not pushed, not merged), on main `d225d55`. The last code commit is
   941352d; every gate passed there. The commit that adds this block changes only plan files.
3. **The frozen page.** None.
4. **What he last said (2026-11-25).** Every fix must apply to the whole agent, all clients and later runs, with no
   per-client patches. Where one note could help elsewhere (a link, for example), apply it everywhere. He chose a
   fresh orchestrator for round 2 because the last session had already run out of context once.
5. **Next action (one).** The new orchestrator reads the private handoff
   `~/scratch/dataops/private/HANDOFF_ROUND2_2026-11-25.md`. It explains each of his screenshots, since a new session
   can't see them, and lists what was already checked. It then restates the plan and the budget to Kylor (about
   1.5M tokens, 5 to 6 hours, orchestrator only, about 3 live reads) and builds after his yes.
6. **LOCKED items it may touch.** 44, 45, 49, 52 to 56. No new item without Kylor's yes.
7. **The round's one review question.** Does every choice say who acts, does every row carry a fix, and was every
   flag checked against the client's live files?
8. **Reads he allowed and not yet run.** None yet; round 2 asks for about 3 in its budget.
9. **Rounds and tokens.** Orchestrator only; no subagents.
10. **Still open, carried.**
    - L14's portal has had empty files since about Oct 25; telling the client is Kylor's call.
    - L1's error-email recipient.
    - Round 1's deferred items, now folded into round 2's plan where they fit: fixes aimed at files SuperCat builds,
      scheduled files called manual, one box for many values, line numbers as the place, the page date, and the
      client's own open issues.
    - KNOWN_LIMITS 21, 24 to 26.
11. **His open decisions.** Round 2's go; merge `do/sender-wording`; freeze a page; L14's portal; rule 7c's yes;
    `PATH.md` §3's list.


## Current state (2026-11-25: round 2 built; pages for Kylor's read)

1. **Date and title.** 2026-11-25. Round 2 of the import account pages, from Kylor's read of 11-25a, is built
   generator-wide (PLUMBING, "Round 2, built"). Every note has a rule, a gate with a seeded wrong case, and a golden
   case.
2. **Where.** Branch `do/sender-wording` (local, not pushed, not merged), on main `d225d55`. Gates on the round 2
   commit: rule output 246/246, golden set 533/533 plain and `--strict` (v0.67), path gate, page gates (51 seeded
   cases), face budget (per row).
3. **The frozen page.** None.
4. **What he last said (2026-11-25).** "Go", with six changes: L2's quotes (the setting sends them; offer
   confirmed orders only); picture names fixed at the source or the spreadsheet; no date promised by SuperCat; no list
   mixing checkboxes and round buttons; the Admin Console address from server code; round 1's deferred list built or
   listed.
5. **Next action (one).** Kylor reads `~/scratch/dataops/private/runs/import_account_2026-11-25b/import_account_2026-11-25b.html`.
   Then offer the red-team rerun on the changed rows (about 0.5M), then ask about merging `do/sender-wording`.
6. **LOCKED items it touched.** 46(c) (his notes as golden edits), 49 (the face budget's measure is per row now; the
   250 was the orchestrator's number; say so to him, no new LOCKED item without his yes), 54 to 56.
7. **The round's one review question.** Does every choice say who acts, does every row carry a fix, and was every
   flag checked against the client's live files?
8. **Reads he allowed and run.** 1 of about 3: `unsaved_items` for L3 (org 302), saved private
   `raw/live_2026-11-25/round2/`. Picture checks needed no new read (the saved reads held eCat's pictures and the
   folder).
9. **Rounds and tokens.** Orchestrator only; no subagents; within the 1.5M budget.
10. **Still open, carried.**
    - The client's own open issues (round 1's P11): L3's Hold for Confirmation, L12's prices, L5's unused .jpeg
      pictures, L1's emailed orders, L4's stories age.
    - The send-a-file intake is designed (PLUMBING), not built.
    - No knowledge base article is linked yet (none checked against code this round).
    - Fixture pages keep a scrub artifact: L2's ERP replies with "PO" scrubbed to "CODE" fall to the fallback entry.
    - L14's portal empty since about Oct 25 (telling the client is Kylor's call); L1's error-email recipient;
      KNOWN_LIMITS 21, 24 to 26.
11. **His open decisions.** Merge `do/sender-wording`; freeze a page; the red-team rerun; L14's portal; rule 7c's yes;
    `PATH.md` §3's list.


## Current state (2026-11-30: client voice, gold rows for Kylor's read)

1. **Date and title.** 2026-11-30. Kylor read the 11-25b pages: the wording is still an insider's ("taking into
   account they understand all of this terminology when i am still confused myself"). He said yes to a model writing
   each row from facts, with a cold reader that fails the build, checked against Felix first (LOCKED 57,
   `plan/tasks/CLIENT_VOICE.md`).
2. **Where.** Branch `do/client-voice`, on `do/sender-wording` (pushed, not merged; main `d225d55`). Gates unchanged:
   rule output and charter lint pass, golden set 533/533, path gate pass.
3. **The frozen page.** None.
4. **What he last said (2026-11-30).** "do it", to: gold rows first (Felix's reference answers), then the writer, the
   cold reader and the six measures, about 0.6M tokens.
5. **Next action (one).** Kylor marks up the gold rows:
   `~/scratch/dataops/private/runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html` (v2 after his second read: where each file comes from, two admins; 21 rows, one per kind, beside
   today's wording). His marks become the reference; then build step 2 of CLIENT_VOICE.
6. **LOCKED items it touched.** 57 (new, his yes); amends 54(c).
7. **The round's one review question.** Could a client admin with no eCat background say what's wrong, what to do and
   who does it from each row's face?
8. **Reads he allowed and run.** None new. Felix read on every branch of agent-factory and supercat_server (git show
   only; all branches fetched into `refs/remotes/all/*` in the scratch clones, config untouched).
9. **Rounds and tokens.** Orchestrator only; no subagents.
10. **Still open, carried.** Everything in the 11-25 block (history log), plus: the promo code value isn't in the
    saved reads; the 11-25b page's promo and warehouse rows offer a "your team" choice the Admin Console can't do;
    `check_this_mac.sh` hung past two minutes on 11-30 (stopped, not diagnosed).
11. **His open decisions.** The gold rows; merge `do/sender-wording` (or fold it into this branch); L14's portal; the
    red-team rerun (superseded by the cold reader unless he wants it).


## Current state (2026-11-30, late: gold rows v2 accepted; next, review this work, then build the writer)

1. **Date and title.** 2026-11-30. Kylor read the 11-25b pages ("still too confusing and nuanced"); the orchestrator
   compared Felix on every branch, he said yes to a model writing rows with a cold reader (LOCKED 57), gold rows were
   written, he read them ("so much better") with one gap (where the file comes from decides the fix) and one audit
   (two admins), v2 was built, and he said "cool". Treat v2 as the reference; any later marks of his update it.
2. **Where.** Branch `do/client-voice` (pushed), on `do/sender-wording` (pushed, unmerged), on main `d225d55`. Gates:
   rule output and charter lint pass, golden set 533/533, path gate pass. No generator code changed this session.
3. **The frozen page.** None. Reference: private `runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html`, source
   `private/gold_rows_src/rows_v2.py` (21 rows, one per kind of problem, with "Today" beside it and an avoid list;
   `build_gold_rows.py` renders it: run with plain `python3`, not `-I`, it imports rows_v2).
4. **What he last said (2026-11-30).** "cool", after v2; then: a fresh orchestrator reviews this work and continues.
5. **Next action (one).** Review, then build step 2 of `plan/tasks/CLIENT_VOICE.md`:
   a. **Review first** (you, not a subagent): re-check every fact on the 21 gold rows against the 11-25b data
      (`runs/import_account_2026-11-25b/L*.json` and its support file): amounts, dates, counts, each row's source line
      (the `sender` and `rhythm` fields), and every Admin Console claim against supercat_server (git show only).
      Re-read the Felix comparison in CLIENT_VOICE against agent-factory main and the server's Felix branches (all
      branches are fetched into `refs/remotes/all/*` in `~/scratch/dataops/agent-factory` and
      `~/scratch/dataops/supercat_server`; `git fetch origin '+refs/heads/*:refs/remotes/all/*'` refreshes them,
      config untouched). Fix what's wrong in rows_v2.py and say so in one line each.
   b. **Then the writer, generator-wide:** the build already makes each row's facts, values, links and choice actions;
      add a model pass that writes the face (head, source line, steps, choices) from those facts in the gold rows'
      voice, citing fact keys only (no typed figure, name or code), each choice keeping its action key. Checks in
      order: facts; never-say list; cold reader as both admins; Felix's six measures against the gold row of the same
      kind (average 0.8 or more, no zeros); one rewrite, then the build fails and names the row.
   c. **Open design call, decide it yourself and say why:** where the model runs. The repo has no model calls today.
      Options: an API script (needs a key; never in a file) or subagents in the session as writer and cold reader.
      Subagents need the cost stated to Kylor first (READ_FIRST "Bounds"); his budget for the whole build is about 0.6M.
   d. Rebuild the 14 pages, read them yourself as both admins, then give Kylor the path.
6. **LOCKED items it touched.** 57 (a) to (e), new with his yes; amends 54(c).
7. **The round's one review question.** Could a ten-year admin who never touched the setup, and a technical admin with
   their own feed, each say what's wrong, where it comes from, what to do and who does it, from each row's face?
8. **Reads he allowed and run.** None new against client orgs. Felix read on every branch (git show only).
9. **Rounds and tokens.** Orchestrator only; no subagents.
10. **Still open, carried.** The 11-25 block's list (history log). Plus: the promo code value isn't in the saved reads
    (a read to add); the 11-25b promo and warehouse rows offer a "your team" choice the Admin Console can't do (the
    writer's choices must come from what each actor can actually do); `check_this_mac.sh` hung past two minutes on
    11-30 (stopped, not diagnosed); our Felix copies in `review/felix/` predate Felix's Nov 12 to 17 rebuild (read
    from the repos, not those copies).
11. **His open decisions.** Merge `do/sender-wording` (fold into `do/client-voice` is fine); L14's portal; whether the
    old red-team rerun is still wanted (the cold reader covers it).

## Moved 2026-12-01: state (2026-11-30, night: the writer built; two runs; 29 of 51 rows pass; at Kylor's extra budget)

1. **Date and title.** 2026-11-30, night. A fresh orchestrator reviewed the gold rows and the Felix read (fixes in
   `plan/tasks/CLIENT_VOICE.md`, "Review of the gold rows"), then built the writer, the code checks, the two-admin
   cold reader and the six measures (`rules/client_voice.py`, `--voice`), and ran all 14 pages once.
2. **Where.** Branch `do/client-voice`, on `do/sender-wording`, on main `d225d55`. Gates: rule output and charter
   lint pass, golden set 533/533, path gate pass, client voice tests 14/14, import account test pass.
3. **The frozen page.** None. Reference: private `runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html` (source
   `private/gold_rows_src/rows_v2.py`, six fixes today). Pages: private `runs/import_account_2026-11-30w/` (current; 11-30v is the first run).
4. **What he last said (2026-11-30/12-01).** "do it" to the rerun of failed rows (about 200k to 250k); then the move
   to the Mac mini. He has not read 11-30w yet.
5. **Next action (one).** Kylor reads `runs/import_account_2026-11-30w/import_account_2026-11-30w.html` (29 of 51
   rows pass; red rows failed a check; L10 to L14 are first-run words). His marks become gold-row edits and writer
   rules. Then, on his yes: one run for the 22 rows left (L10 to L14 and the 6 failures), about 150k.
   **Before that run (orchestrator review, 12-01):** the 22 rows are not random. 9 are "Products without a picture",
   2 are empty choice lists, 1 is the warehouse field: the same kinds whose gold rows the cold reader fails (18 of 21
   gold rows pass; the 3 that don't are pictures, empty choice lists and warehouse groups). Rerunning without fixing
   those three gold rows (or the reader's view of them) will likely spend the 150k and fail the same rows. So: his
   read, then fix those three gold rows, then rerun.
6. **LOCKED items it touched.** 57 (built to it); none new.
7. **The round's one review question.** Unchanged: could each admin say what's wrong, where it comes from, what to do
   and who does it, from each row's face?
8. **Reads he allowed and run.** None against client orgs. supercat_server and agent-factory: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: first run 518k (incl. one calibration call), rerun 297k
   (Kylor's yes to about 200k to 250k; it reached the cap). The orchestrator's own context is outside these.
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads;
    `check_this_mac.sh` takes over two minutes (it finished, all OK, on 11-30); our Felix copies predate the rebuild.
    **Machine (2026-12-01):** work moves to the Mac mini. Steps: private iCloud `dataops/MAC_MINI_HANDOFF.md`;
    `check_this_mac.sh` now expects this branch at 9fa0cbe or later.
11. **His open decisions.** The rerun above; merge `do/sender-wording` (fold in is fine); L14's portal; the old red-team
    rerun (the cold reader covers it).

## Moved 2026-12-01 (later): state (2026-12-01: the reader's view fixed and gated; 21 of 21 gold rows pass; waiting on Kylor's read)

1. **Date and title.** 2026-12-01, on the Mac mini. The orchestrator read all 51 rows of 11-30w, found most of the 22
   failures came from the cold reader's view (face only, while Details holds the item list and exact folder by
   design), gave the reader the page's Details and conventions, and added a gate: the reader must pass every gold row
   before any page is written. Two gold rows fixed. 21 of 21 gold rows pass. No page run.
2. **Where.** Branch `do/client-voice` (this commit), on `do/sender-wording`, on main `d225d55`. Gates: rule output,
   golden set 533/533, path gate, charter lint, client voice tests 16/16, FTP files test (one new case), import account
   test (L12 failed on this Mac: NUL bytes in its sales file broke Python 3.9's csv reader and read as an empty file;
   fixed in `ftp_files.py` for every Python).
3. **The frozen page.** None. Gold reference: private `gold_rows_src/rows_v2.py` (two edits today; copy before at
   `rows_v2.before-2026-12-01.py`). Current pages: private `runs/import_account_2026-11-30w/` (unchanged).
4. **What he last said.** Nov 30: "do it" to the rerun of failed rows; then the move to the Mac mini. He has not read
   11-30w yet.
5. **Next action (one).** Kylor reads `runs/import_account_2026-11-30w/import_account_2026-11-30w.html`. His marks
   become gold-row edits and writer rules, generator-wide. Then, on his yes: one `--voice` run with
   `--voice-keep runs/import_account_2026-11-30w` and `DATAOPS_VOICE_CAP` at the figure he approves (about 150k), for
   the 22 rows. If his marks edit gold rows, `--calibrate` runs again first (about 35k a run).
6. **LOCKED items it touched.** 57 (built to 57(e): the technical admin reads Details); none new.
7. **The round's one review question.** Unchanged: could each admin say what's wrong, where it comes from, what to do
   and who does it, from each row (the ten-year admin from the face, the technical admin with Details)?
8. **Reads he allowed and run.** None against client orgs. supercat_server and agent-factory: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: first run 518k, rerun 297k, today's gold-row reader gate
   about 108k in three runs (`runs/voice_calibration_log.jsonl`).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; our Felix
    copies predate the rebuild. **Machine:** the disk is 97% full and Optimize Mac Storage is on, so iCloud evicts
    files from `dataops/` (about 2,400 placeholders after two forced downloads); `check_this_mac.sh` now counts
    dataless files (the `.icloud` test found none). Fix:
    "Keep Downloaded" on the iCloud `dataops` folder (1.2 GB), or free disk. Faults on passing rows for his read:
    `plan/tasks/CLIENT_VOICE.md`, "The reader's view fixed".
11. **His open decisions.** The 22-row run above; "Keep Downloaded" on dataops; merge `do/sender-wording` (fold in is
    fine); L14's portal; freeze a page.

## Current state (2026-12-01, late night: Candidate 1 frozen (12-01c); Kylor marks it once on a sheet; the Felix doc read whole)

1. **Date and title.** 2026-12-01, Mac mini. The cold reader now sees what the page shows (face plus Details) and must
   pass every gold row before a page is written (21 of 21). The 22-row run on Kylor's "do it all" (12-01a, cap 160k)
   lifted L1 to L9 to 32 of 35 and ran out at L10. Page 12-01b assembled the newest words per row (33 of 51). On his
   "yes run the 18 rows, cap 200k", 12-01c: 191k, 35 of 51, L11 to L14 not reached.
   The writer now has a product record (field 9).
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged; on `do/sender-wording`,
   on main `d225d55`. Gates: rule output, golden set 533/533 plain and --strict, path gate, charter lint 0, client voice
   tests 18/18, FTP files, read guard, foundation, import account 0 failures.
3. **The frozen page.** Candidate 1 = run 12-01c, frozen 2026-12-01 to private `reports/candidate1_2026-12-01c/`
   (`SHA256SUMS` beside it; page sha256 starts `765cb1dcc2f4bbfd`). It predates commit af3a0106a (picture rows lead with
   sending SuperCat the pictures; L2's link Details), which belongs to Candidate 2. **The marking sheet:**
   `mark_candidate1_2026-12-01c.html` in that folder (51 rows, built by `rules/mark_sheet.py`). Gold reference: private
   `gold_rows_src/rows_v2.py` (G11 rewritten and G12 avoid line, 12-01, on Kylor's FTP call; copy before
   `rows_v2.before-ftp-2026-12-01.py`).
4. **What he last said (2026-12-01).** "yes freeze 12-01c and build the marking page"; picture rows: "Lead with send" (FTP site only in the upload-yourself choice and Details); on the Felix doc: "i need to move this forward, as it has kind of stood at the same round of edits for at least a week"; earlier "do it all, then produce a handoff for a fresh agent to take over. i want to
   also ensure this is all being tracked in a way that can be a legit product like felix down the road"; "keep
   downloaded is on" (iCloud dataops); "yes run the 18 rows, cap 200k"; "give me the handoff paste when it's done". Earlier: "what the fuck is going on here ... why has this taken 2+ hours" (the
   Mac mini's iCloud and Python problems took most of the session; keep machine fixes short and say so early).
5. **Next action (one).** Kylor marks Candidate 1 once on the sheet: per row Right / Clear / Right fix / Would send,
   pass or fail, a tag and one line on a fail; "Save marks file" downloads `marks_candidate1_2026-12-01c.json`. Then
   `python3 -I agents/data_ops/rules/mark_sheet.py --import ~/Downloads/marks_candidate1_2026-12-01c.json` (private
   `marks/`). Then, no model cost: score the cold reader and the judge against his marks (how many of his fails each
   catches), add a known-bad twin per gold row that the gate must fail, group his fails by tag into one bounded fix
   list = Candidate 2 (with af3a0106a). Retest only rows that failed or that the fixes touch; a row kind that fails
   twice falls back to code wording. Then fresh reads of two or three clients he hasn't seen, marked on the same sheet.
   The 16-row writer run is dropped (Kylor's yes, 12-01): no rewrite before his marks.
6. **LOCKED items it touched.** 57 (built to 57(c) and (e)); none new.
7. **The round's one review question.** Could each admin say what's wrong, where it comes from, what to do and who
   does it, the ten-year admin from the face, the technical admin with Details?
8. **Reads he allowed and run.** None against client orgs (saved 11-19 reads only). Company repos: git show only.
9. **Rounds and tokens.** Model calls through `claude -p`: 11-30v 518k, 11-30w 297k, the gold gate about 108k,
   12-01a 172k (cap 160k: the cap now stops a call that could cross it), 12-01b 0, 12-01c 191k (cap 200k). Every run has a scorecard line in
   `evals/voice/runs.jsonl`. Product record: `evals/EVIDENCE_2026-12-01_CLIENT_VOICE.md`, `plan/FELIX_PARTS_MAP.md`
   "Since 2026-11-30" (gaps in order: Kylor's row marks as the judge's calibration set; the scorecard into the release
   record; a stable read).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; our Felix
    copies predate the rebuild; on passing rows: quote rows offer two "leave it" choices, a single-order row says
    "Details lists each", L6 guesses an email ending on the face, L7's category row is judged against the "more
    pictures" gold row (`gold_kind`), L7's pictures row (passed) still offers the rename as its own choice.
    **Machine:** iCloud dataops is set to Keep Downloaded (Kylor, 12-01); the disk is 97% full. `check_this_mac.sh`
    counts dataless files and expects 12-01b and client voice 18/18. This Mac's python3 is 3.9.6 (NUL bytes fixed in
    code; watch for other 3.9 differences).
11. **His open decisions.** His marks on Candidate 1 (the sheet); merge `do/sender-wording` (fold in is fine); L14's portal.
    Decided 12-01: picture rows lead with send; freeze 12-01c; no 16-row run.

## Moved 2026-12-02: state (2026-12-02: Kylor's first marks; the fix wave is in code, not in rows)

1. **Date and title.** 2026-12-02, Mac mini. Kylor marked 25 of Candidate 1's 51 rows and stopped on my call: 20 have
   "Would send"; he would not send 13, every one "Unclear word". The cold reader passed all 13, the judge 12; the 7 he
   would send all passed. The checks were not his standard, which is why the same round of edits kept coming back: the
   gold rows (`rows_v2.py`) held the very phrases he rejected, and `--voice-keep` carried passed rows' words forward.
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged. Gates: client voice
   22/22, fixed wording 7/7 (sweeps the frozen candidate when private files are present), page gates PASS, patterns in
   sync; rule output, golden set, import account and the rest as listed in the commit.
3. **The root fix (Kylor, 12-02: "make sure these fixes arent just one-off fixes").**
   (a) `rules/fixed_wording.py`: one set of sentences per row kind, in code, from the build's own values: pictures,
   customers refused, product with no category, picture names with brackets, every order kind, error emails. 37 of the
   51 rows. Shape for every row: head = what's wrong + the so-what; why = one plain line; one "Fix:" line saying who.
   The model writes only the other kinds (quotes, text cut, broken lines, option groups, picture limit, empty/stopped
   files, descriptions), now held to the same shape (one "Fix:" step) and the same banned phrases. A fixed row that fails
   is fixed in that file, for every client, never by a rewrite.
   (b) `patterns.FACE_BANNED`: the phrases his marks rejected fail every row's face, coded or written. Each new mark's
   note adds here.
   (c) Gold rows v3 (private `gold_rows_src/rows_v3.py`, made by `make_v3.py`): the fixed kinds are fixed_wording's own
   output; the rest rewritten by hand to the three parts; his notes added to "avoid".
   (d) The marks gate (`client_voice.calibrate_marks`, run before any page with the gold gate): on every row he marked,
   the cold reader and judge must agree with him. Their prompts now carry his bar (one read; so-what in the head; who
   fixes it; one-off or not) as hard zeros.
   (e) Kept rows: only from the current writer version (`VERSION` v2), never a row he marked failing.
   (f) Details say a repeated reason once ("The 17 customers, each with ...").
4. **What he last said (2026-12-02).** "yes go, stop marking and start the fixes"; "make sure these fixes arent just
   one-off fixes and the fixes are at the actual root of the agent and wont come up over and over again as they have
   been". His marks: private `marks/candidate1_2026-12-01c_2026-12-01.json`; his notes with each row's face:
   private `marks/c1_noted_rows.txt`.
5. **Next action (one).** Budget set 2026-12-02 (Kylor: "you tell me... this needs to be right"): **300k cap** for this
   gate step, then **500k cap** for Candidate 2; never above either. Run: `python3 -I agents/data_ops/rules/client_voice.py --calibrate --marks
   --cap <his number>` (estimate about 220k: the gold gate reruns because the reader prompt changed, about 108k as on
   11-30; his 20 rows about the same).
   If the checks agree with all 20 of his marks, build Candidate 2 (the 14 model-written rows cost the writer; the 37
   fixed rows cost only the reader and judge), freeze it, and give him a sheet with only the rows that changed plus the
   26 he hasn't read. If they disagree, the prompts change until they agree; no page is written before that.
6. **LOCKED items it touched.** 57: the model writes the face is now "the model writes the kinds code can't word the
   same every time" (Felix's fallback rule, on his marks). Say so to Kylor if he asks; not re-asked.
7. **The round's one review question.** Would Kylor send it: what's wrong, why it matters, who fixes it, on one read?
8. **Reads he allowed and run.** None. L3's samples check (did either order reach eCat later under another
   number) and L4's inventory question (his note on its error-emails row: their daily inventory carries the
   whole catalog, not just two brands) are NOT CHECKED: the Postgres MCP returned "Could not find session" (VPN).
   L4's 156 descriptions are not checked against their website (website check parked).
9. **Rounds and tokens.** No model call this session after the marks. Earlier runs: field 9 of the 12-01 block
   (history log).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; disk 99% full
    and 2,979 private iCloud files dataless (needs about 10 to 15 GB free; nothing deleted without his yes).
11. **His open decisions.** Merge `do/sender-wording`; L14's portal.
    Decided 12-02: stop marking at 25; fixes go in the generator, not per row.

## Moved 2026-12-02: state (2026-12-02, later: marks gate run twice, 221k of 300k; 5 of 20 still disagree; stopped at the cap)

1. **Date and title.** 2026-12-02, Mac mini. Field 5 of the last block run as written: the marks gate at a 300k cap.
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged. Tests: client voice 23/23,
   fixed wording 7/7, page gates, import account, foundation, outputs PASS. Name scan: 6 hits, the same 6 as before
   this session (ordinary words matching a short shortname), not from this work.
3. **What ran.** Try 1 (127k): 7 of 20 disagree; the reader failed 8 of 21 gold rows (fixed wording still said "your
   ERP", "product feed", "picture link", "never reached eCat" with no cause). Fixed at the root (be8468d5d): the gate
   shows the reader the Details Kylor saw (frozen sheet), not today's; reader prompt (his business words and SuperCat's
   own actions aren't fails; a fix must name what to change; Details that repeat or name one of many fail); fixed
   wording for every client; FACE_BANNED +5; `--marks` stops before gold when they disagree. Try 2 (94k): 5 disagree.
   Then, at no cost: the gate counts the code's phrase checks too, as the build does (re-scored from cache, still 5).
   Logs: private `runs/voice_logs/marks_gate_2026-12-02{a,b}.*`.
4. **The 5 left.** Four rows he'd send that the checks fail, each on a real point: the promo-code and quote rows'
   Details don't name the promo code or the quote; the ship-to row's head has no so-what (his own note says so); the
   samples row says "never arrived", which he rejected on another order row. One row he wouldn't send that the checks
   pass: no category (Candidate 2's fixed wording now names the category field; the reader can't see "make the wording
   the same" across rows, which code now guarantees). The judge also moves run to run: the busy-order row went 0.58 to
   0.92 with only its reference row changed.
5. **Next action (one).** Kylor's call, asked in plain words: (a) accept the gate as it stands (every row he rejected
   fails, or its kind is now worded in code; the checks are stricter than him on four rows) and build Candidate 2
   under 500k (gold gate ~45k first, then the rows); or (b) give another gate try (~95k each). Recommendation: (a).
   No page is written before his answer.
6-7. Unchanged from the moved block (LOCKED 57 note; the round's review question).
8. **Reads.** None this session.
9. **Tokens.** 220,959 of the 300k gate cap. No Candidate 2 spend.
10-11. Unchanged from the moved block, plus the decision in field 5.

## Moved 2026-12-02 (late): state (2026-12-02, night: Candidate 2 not finished; 482k of the 500k cap spent; reached L1 to L6)

1. **Date and title.** 2026-12-02, Mac mini. Kylor: "run a" (take the marks gate with its 5 disagreeing rows, build
   Candidate 2 under 500k). His yes is in private `marks/gate_accepted.json` (those 5 ids only).
2. **Where.** Branch `do/client-voice`, pushed, not merged. Tests: client voice 24/24, fixed wording 7/7, page gates
   PASS. Name scan: the same 6 ordinary-word hits as before this session.
3. **What happened.** Build tries 1 to 5 (214k) each stopped at the gold gate on a different row: the reader's new
   "say where" rule found real gaps (gold Details naming no column, a quotes step for 2 rows, the picture field), and
   every try re-read all 21 gold rows in one call, so rows that passed before failed on a fresh read. Fixed in code:
   gold rows keep a pass until their words change (`CACHE/gold_passed.json`); the judge takes 2 of 3 reads on a failing
   row. Try 6: gold passed, rows written for L1 to L6 (268k), cap reached before L7. 7 rows failed; fixed in code since
   (no model spend): a fixed row's Details no longer carry the build's old steps (they contradicted the face on 4 rows),
   plus one line saying what SuperCat does; the new-customer row says how to stop it; error emails say which files.
   Not fixed: L2's PO-number row (Details have no PO numbers: not in the saved reads); L4 descriptions (model-written).
   Pages of try 6: private `runs/import_account_2026-12-02c2/` (incomplete; not frozen; not for Kylor).
4. **Cost lesson.** Rows cost about 32k a client (cold reader 3 reads + judge), so 14 clients is about 450k alone;
   my estimate was low and the gold loop ate 214k. The changed Details touch every client, so nothing is cached.
5. **Full run (487k of 500k), then Kylor's "yes" to fixing in code and freezing for his marks.** Code fixes, every
   client, no model spend: picture rows never say "named by item code" against Details' names; picture Details say what
   each product needs ("needs X", "SuperCat renames X to Y", "no picture yet") once; Details put the short lines (folder,
   who does what, how to stop it recurring) before the lists, so a clipped read keeps them; Business Central "that
   should work" replaced. `rules/refresh_fixed.py` re-worded 12 fixed rows in the run and filled 2 unreached ones, each
   marked as words the checks haven't read; page gates pass. **Candidate 2 frozen:** private
   `reports/candidate2_2026-12-02c3/`; sheet `mark_candidate2_2026-12-02c3.html` (`--only-new`): 45 rows, 25 changed
   since he marked them, 20 not read; 27 carry a red line saying the checks failed them or haven't read them. 6 rows
   (L13 x4, L14 x2) have no words: model kinds the run didn't reach.
   **Next action:** Kylor marks the sheet and saves the file; `mark_sheet.py --import <file>`; his marks then
   calibrate the checks again (reader stricter than him? the red-line rows tell) before any more model spend.
6-7. Unchanged (LOCKED 57 note; the round's question: would Kylor send it on one read).
8. **Reads.** None.
9. **Tokens today.** Marks gate 221k (of 300k); Candidate 2 482k (of 500k).
10-11. Unchanged, plus field 5.

## Current state (2026-12-02, late: Kylor's Candidate 2 marks applied in code; Candidate 3 frozen; no model spend)

1. **Date and title.** 2026-12-02, Mac mini. Kylor marked Candidate 2 (32 rows, 25 notes; private
   `marks/candidate2_2026-12-02c3_2026-12-02.json`) and said: push back where needed; every fix wholesale, never one row.
2. **Where.** Branch `do/client-voice`, pushed, not merged. Tests: client voice 24/24, fixed wording 11/11; suites
   below. Name scan of the diff: no client names (one real item code in a docstring replaced).
3. **Orders: drafts or real? Verified live (read-only, 5 orders, 3 orgs).** Every "not saved" order was submitted: the
   server logged the Submit, the iPad's copy says submitted, no order exists in eCat under its number, its internal id or
   as a re-entered order for the customer. Renumbered edits (001 to 001-1) are followed by the internal id already
   (BC-DO-06). The warehouse order is saved, so submitted; Warehouse is required but assigned to 12 of 14 rep groups, and
   the rep's group is one of the 2 without it. Order Recovery is open to client admins (server `SharedOrderDraftRecoveries
   Controller`, `require_admin`; sidebar permission `org_admin`).
4. **Fixed in code for every client** (`fixed_wording.py`, `client_voice.actions`, `patterns.FACE_BANNED`): order heads
   say who stopped the order (the ERP turned it down / eCat held it back); not-saved orders name Order Recovery and the
   order number, no guessed cause; warehouse names the groups the iPad doesn't ask; quotes reworded (fixed now); the
   customer rows say eCat's rule (price list, full address, email, 60 characters); a hand file's fix warns that a
   re-sent file brings the old value back; "change it there, not in eCat" replaces "would be undone by it"; pictures say
   the images folder and what "already has" means, with an example; the unreadable picture drops "damaged"; refused
   picture names say renaming needs the pictures too; text cut short shows what reps see and miss; empty option lists
   and missing long descriptions (no "story", no "choices file"); a stopped Sales Portal file says Sales Portal, not the
   iPad (invoice_data.csv is "Portal Invoices"); "SuperCat finds out what sends this file" only for a file that stopped.
   Gold rows regenerated (private `make_v3.py`: 19 fixed, 2 by hand). The marking sheet shows each page's data date.
5. **Candidate 3 frozen** (no model): private `reports/candidate3_2026-12-02c4/`, sheet
   `mark_candidate3_2026-12-02c4.html` (`--only-new`): 42 rows, 32 changed since he marked them, 10 not read; 41
   re-worded in code since the checks ran (flagged). **Stale data:** every page is built from the November 19 reads.
   Two of his rows are already fixed by the client (L7's customer came in from November 25; L9's 3 customers on
   November 24). **Next action:** Kylor's call on fresh live reads before the next build (by hand through the Postgres
   MCP, about 12 reads a client, no model tokens), then the checks recalibrated on his marks before any model spend.
6-7. Unchanged (LOCKED 57 note; the round's question: would Kylor send it on one read).
8. **Reads.** 14 read-only Postgres reads (orgs 287, 302, 120, 76, 121: orders, drafts, customers, image names, order
   fields, import events); supercat_server read with `git show origin/master` only.
9. **Tokens today.** Marks gate 221k (of 300k); Candidate 2 969k (482k + 487k, each under its 500k cap); this wave 0.
10-11. Unchanged, plus field 5.
