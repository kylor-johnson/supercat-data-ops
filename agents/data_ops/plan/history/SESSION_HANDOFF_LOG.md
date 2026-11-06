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
