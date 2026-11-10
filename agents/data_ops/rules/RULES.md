# Detection rules: what each one means

Written by the lead from the code and fixtures. Kylor set the meaning lines for A1, A2 and A3 on
2026-10-27 (decision 4) and RV1 and the BC-DO-10 line below (decisions 1 and 2). Each rule is read against
the server code and Postgres; the Rails owner is asked only what those cannot answer. Each rule is a module in this folder with a version, a live read
(`LIVE_SQL`, one org per run) and `evaluate()`, which turns the read into one fixed sentence.

Run: `python3 -I agents/data_ops/rules/run_rules.py` from the repo root. It scores the rule output
with the factory runner on the frozen fixtures. Result on 2026-11-02: PASS 13/13, exit 0 (A1 v0.2, A2 v0.2,
A3 v0.1, RV1 v0.1, OT6 v0.2, OT7 v0.1); later the same day PASS 17/17; with OT1-L4 v0.1, PASS 21/21; 2026-11-03 with OT6 v0.3, PASS 23/23; admin cards (OT6 v0.4, OT7 v0.2, OT1-L4 v0.2), PASS 23/23; card v2 (OT6 v0.5, OT7 v0.3, OT1-L4 v0.3), PASS 23/23.

| Rule | Case | Question asked | Fires when | Silent when | NOT CHECKED when | Evaluated N of M |
| --- | --- | --- | --- | --- | --- | --- |
| A1 v0.7 | DO-01, BC-DO-01-L5 | Did my submitted orders reach my ERP? | An active submitted order in a push org had a failed send, is still unexported, was submitted 24 hours to 180 days ago, and is of an order type the org's ERP accepted at least once in that window. v0.5 (LOCKED 27): an order the ERP refused on the client's own data on its latest try is a client card design (Kylor only); v0.6 (review round 5): that covers a record the ERP doesn't have, a credit hold, and a code on the order it doesn't accept (promo, discount, coupon); "already exists" is its own support-only class (the ERP may already hold the order), and SuperCat's own checks stay support-only; v0.7 (main track step 3): with a client context record, every order dated before the push's go-live is build noise (a run-record line), a type the client's rules never send is never stuck (one marked sent is named for support, how it landed NOT CHECKED), the org's skip setting replaces the 'types the ERP took' guess, and the checked line states the read's one-day cutoff (LOCKED 26, 34) | Every counted order with a failed send was exported later; stuck orders of types the ERP never accepted are named as not counted | Export type is blank or Pull (no push); no failed send in the window | Orders with at least one failed send in the window |
| A2 v0.2 | DO-06 | Did the data files I sent load? | A file type was rejected whole (fatal) and no clean file of that type arrived within 24 hours | Every whole-file rejection was followed by a clean file within 24 hours; nothing rejected whole | No import in the last 30 days | Imports of that file type, out of all imports in the window |
| A3 v0.1 | BC-DO-12 | Is anyone receiving my order emails? | Order email is on (device setting, or the web flag) and no recipient is set at the account, backup or any user group, with orders submitted in 180 days | A recipient is set; order email is off; no orders in 180 days | Never: every input is a stored setting | Recipient settings: account, backup, one per user group |
| RV1 v0.2 | RV1 | Which accepted files need a review? | A file was accepted (not rejected whole) with refused rows or warnings, and the issue's pattern has not been approved. Not an alert: a review item. Patterns in 2 or more files are marked repeating. v0.2 (2026-11-05, fix queue row 2): a pattern in every load of a feed is counted per load (items each load names); lines the file reader skipped are counted apart, as rows that didn't load; an unknown header is named as a column skipped in every row; one line per load, every feed, in the support note; on typed facts and the claim check; support only | No accepted file has an unapproved issue; approved patterns are counted and named as approved | No import in the last 30 days | Imports in the last 30 days |
| OT6 v0.4 | BC-DO-06 | Did every order my reps sent from the iPad get stored? | Per order (uuid), the rep's last send in the window is not stored, no later version is stored, and it is not a same-total repeat: a changed revision never stored, or a new order with nothing stored. Repeats (same total as the stored copy) are named and not counted. Next step: Order Recovery where it can show the order, else the rep resends. v0.3, with the org briefing: an open order whose base number support reviewed with the org is named "already reviewed" and not counted again; one last sent inside a period set aside by decision is named as left out, never as reviewed | Every order sent is stored, renumbered or a repeat | The audit record could not be read; no order sent in the window | Orders (uuids) sent in the window |
| OT1-L4 v0.2 | BC-DO-01 (class L4) | Is any order my reps sent stored but held back from my ERP? | In a push org, a submitted, active order in the window is not marked for export and not exported (the server stored it and holds it). Orders whose earlier copy (same uuid) the ERP took are named in their own sentence with a question for the rep, not a release. The hold reason is never named. Next step: ask SuperCat support to release it; the order page's Resend does not send a held order | Every order submitted in the window is marked for export (exported or not: A1 covers failed sends) | Export type is blank or Pull (every order reads not-for-export); no order submitted in the window; the read failed | Orders submitted in the window |
| OT7 v0.2 | BC-DO-07 | Are my reps on an app build that can lose an order or send one twice? | A rep's latest login in 30 days is on a build the map marks exposed or conflicting, or on a build older than the first fix | Every rep seen is on a build with every listed fix; unmapped builds are named as not checked, never safe | No rep seen in 30 days; every build unmapped | Reps seen in 30 days, minus those on unmapped builds |
| FS1 v0.3 | BC-DO-09 | Are the files that load every day still arriving? | A file type that loaded on 24 of the 28 days before its last run has missed 2 days in a row (a day counts once its usual first-run time plus 3 hours passes). v0.3: a feed the client context record confirms as nightly or daily is judged on every scheduled day from the day its schedule started, so a missed night is named even when the feed loaded again; an Inferred rhythm is not judged; a feed the record says loads by hand or not at all is never called stopped. Support only | Every daily type loaded on its usual day; one missed day is named as a day late | No file type loads daily | Daily file types, out of all file types seen in 90 days |
| OW1 v0.5 | BC-DO-08 | Is one of our inventory files replacing another? | Two inventory files take turns: loads grouped by the size of their warning block (new group when it more than doubles), 2+ groups on 3+ days each, 4+ returns to an earlier group, the last within 3 days. Client card naming collections (product file) with no stock right now. Every collection empty: support only | One file shape loading (collections with no inventory are normal: the file covers stocked items); took turns and stopped is named with the dates; v0.4: so is any return to an earlier shape too few to call alternating, so "the same file each time" is said only when no load went back to an earlier shape; v0.5 (LOCKED 34): a one-way change of shape adds the not-checked line that the log can't tell a grown file from a different one | No inventory load in 30 days; no load with warnings (the log can't tell files apart) | Inventory loads with warnings, out of all inventory loads |
| CR1 v0.3 | BC-DO-11 | Did every customer we sent load? | The latest customers load that was not refused whole refused rows (each a customer off the iPad until a file loads it): client card at once when refused customers are half or more of those sent (the list is close to empty: the wipe guard), else once the same refusals have held a day. Customers are counted as customers when the lines name them, else as rows (v0.3: also the 'sent' total, the share and an earlier run's count). v0.3 states only typed facts, claim-checked (rules/claim_check.py); a count read after the card's as-of is never quoted Plain words for each refusal (price code, 2-letter country, name length, email, duplicate number) | The latest accepted load refused no row (earlier refusal runs and files refused whole go in the support note); a file refused whole changes nothing | No customers load in 90 days; refusals under 24 hours old (support only) | Accepted customers loads, out of all customers loads in 90 days |
| PX1 v0.1 | BC-DO-05 | Are the pictures we sent showing on our products? | An import failed a picture: it was uploaded under a name a little off from the one the products file asks for (dash for underscore, .png or .tif for .jpg, hidden character or space; only a file no other active product uses), or the import refused the name (/ ( ) in it). Client card only when one of those products sold in 365 days or is new; otherwise support only. Require Photos on with products lacking a main picture: always a client card (they are not on the iPad) | No refused name and no near-named upload; products whose pictures were never uploaded are counted in the support note, never flagged (Kylor 2026-11-03) | No active products | Active products |

## Sources

- CR1: **Verified 2026-11-03** (supercat_server `314cafcf0`, `Importer::CustomerImporter`): a row that fails a check is logged ':error' with its line and skipped (`import_customer` returns nil; the price-code check and model validations); a ':fatal' stops the load before anything changes: a required header column missing, more than 1,000 errors, an over-long line, or any exception (re-read at `3b499ac27`: `customer_importer.rb:169, 260-265, 338-352`; `file_reader.rb:30, 86, 92-94`); otherwise `Customer.where(organization:).delete_all` (cascading to ship-tos) and the surviving rows are copied in, with no floor. So a file whose every row is refused loads zero customers. Reads 2026-11-03: F51 (a load every 2 hours) refused one customer on 33 loads, Oct 23 22:33 to Oct 26 16:34, and 12 files whole (address columns missing); F53 (Apr 18) and F54 (Apr 27) loaded files whose every row was refused (country 'USA'; price code 'net'); F22 refused 4 rows on Sep 16 and loaded them 2 minutes later; F21's two loads were clean. F53's 508 refused rows are 363 customers (ship-to rows). Kylor 2026-11-03: a refused row is the signal; a customer left out of a file can be on purpose, so a diff never is.
- OW1: **Verified 2026-11-03** (supercat_server `314cafcf0`). v0.2 after Kylor's read: collections, not brands; on F52 and F33 (normal feeds) most collections have no inventory and the file loads several times a day, so coverage cannot be the trigger: every inventory load deletes the org's inventory and inserts the file (`Importer::ActiveRecordImporter#before_import` `delete_all`; `Importer::InventoryImporter` does not override it); a row whose item is not in the catalog is saved with the warning "Product not found, record ignored." (`InventoryImporter#validate_base_item_code`; re-read at `3b499ac27`: a warning doesn't stop the save, `inventory_importer.rb:113-118`, `active_record_importer.rb:116-118`). `inventories` keeps only the last load; `import_events` keeps each load's warnings, not its rows. F15 reads 2026-11-03 (sizes and warnings counted server-side, read 12): two files took turns until Oct 12 (about 3,300 and 25,000 characters of warnings; both on 7 days); the old large file alone Oct 13 and 14; one new file of about 90,000 characters (897 to 936 items outside the product file) every load since Oct 15; every collection has inventory on Nov 3. An earlier read cut each event at 6,000 characters, which made every load since Oct 14 look the same size and the warnings look like 62 to 63 a day.
- PX1: **Verified 2026-11-03** (supercat_server `314cafcf0`): a product shows its main picture when the first name in its picture list matches an uploaded file ignoring case (`UpdatesProductImageAttributes`); names with / ( ) are refused with a warning at every products load (`Product::VALID_IMAGE_REGEX`); every products-file name is read as .jpg (`Images.force_jpg_extension`) while an upload keeps its own extension; Require Photos (`organizations.product_synch_requires_photo`) keeps products with no main picture off the iPad (`Products::QueryForApi`). Matching is strict on purpose: a looser key paired another item's photo in the 2026-11-03 read.
- A1 and OT1-L4: push = an export type other than `''` and `Pull`. **Verified 2026-11-03** (supercat_server `e9ef59a`):
  `OrderExporting.org_exporter` maps eleven export types; `push?` is false only for `Pull` and true for the other ten
  (the generic StdJSON and StdJSONv2, QuickBooks, NetSuite, and six custom exporters whose names are client names:
  X-codes, key in the private folder); any other
  `export_type` value gets no exporter, so nothing is sent. 18 of 93 active orgs push (all on listed types).
- A2, RV1: `import_events.data` is serialized; decoding as in `evals/extract/do06_extract.rb` and
  `evals/extract/rv1_decode.rb`. Severities from `app/models/importer.rb`. RV1 patterns are the message with
  codes and line numbers taken out (`rv1_accepted_with_issues.pattern()`). v0.2 groups by the onboarding agents'
  mask (`load_ledger.mask()`, supercat-4.0 `65571d8`) and decodes live text in Python (`load_ledger.decode_block()`).
- A3: recipients per `app/models/order_builder.rb:186-191`; web flag fallback per
  `app/models/mobile_site.rb:171-179`.
- OT6: `audit_log_entries` event `order submission` is written before the order is created
  (`app/services/orders/create.rb`, `create_audit_log_entry`); renumbering per `Order.valid_incoming_order_number?`;
  drafts' timestamps are the last sync (`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, facts).
- OT1-L4: `to_export` is set true at creation for any org with an exporter and false only by
  `Orders::Create#hold_from_export`, which logs the reason to Rollbar and not to the order
  (`app/services/orders/create.rb`, supercat_server `1ee67b8`). The Admin's Resend
  (`orders_controller#resend_order`) queues `OrderExporting.export_order`, whose `export_order?` requires
  `to_export`, so it sends nothing for a held order and still says "Order queued successfully". Release today
  is engineering's `replay` rake task (`lib/tasks/replay.rake`, `update_all(to_export: true)`).
- OT6 v0.3 briefing (R2): reviewed orders come from the support tickets (SERV-2459 comments, by base number);
  the set-aside period is a decision (Kylor, 2026-11-02), not a review. The real briefing is private
  (`briefing/reviewed.json`, real org ids); fixtures carry a pseudonymised copy. `GROUPS_SQL` gives the per-day
  split. Reviewed is never "fixed": the reviewed orders are still not stored.
- OT7: `rules/build_defect_map.json` (from `plan/history/BUILD_DEFECT_MAP.md`); the server reads the same
  table for its guard (`app/models/user.rb:48`, `ecat_login_events`).

**Admin cards (2026-11-03, Kylor's read of the v0.3 output).** OT6, OT7 and OT1-L4 answer with a card
(`common.card()`): a status tag and plain headline; what happened; how to fix it as numbered steps (Order Recovery
steps Verified in code: Orders → Order Recovery, admins only, "Restore as", "Restore selected"); the orders when the
read listed every one; everything else; one "What we checked: N of M" line. `card()` refuses any unfilled fact.

**Card v2 (2026-11-03, `plan/history/CARD_V2.md`, `../evals/RESULT_v0.15.md`).** The cards name the rep, customer, order number
and type; say SuperCat received and did not save (or held) the order; split What we need from you (one yes/no question
per order), What you can do now and What we'll do once you say yes (`common.card2()` refuses a promise with no
question); keep orders for customers named as a test, and holds that do not look like real orders (zero total, no
type, an earlier copy the ERP has, a type the ERP never took), off the client's list; and carry a note for support
(`common.internal_note()`, guarded by the banned-claims groups marked `internal`; a guess must say Inferred).

**Templates and banned claims (2026-11-02).** OT6, OT7 and OT1-L4 do not hold sentences in code: `templates.json`
names each fact (`{open.count}`), `common.fill()` fills it from the read and refuses a missing fact, and
`common.check_banned()` runs `banned_claims.json` on every sentence before it is returned. Reword in the
JSON, not in the rule. A1 to RV1 still hold their sentences in code; moving them is a later step.

## Reads: one org, in code

Fix queue row 12 (2026-11-05): charter bar 4. Every live read this repo defines passes `rules/read_guard.py`
(v0.2) before it runs; `rules/test_read_guard.py` walks every module-level constant in `rules/*.py` whose name starts
with `LIVE_SQL` or ends in `_SQL` and fails if one is undeclared or refused. This section is the read contract as it
stands; PATH step 4 hands it to engineering for the Rails read path as it is.

A read is allowed only when all seven hold:

1. **One SELECT.** It starts with SELECT or WITH. No write or session keyword (INSERT, UPDATE, DELETE, MERGE,
   TRUNCATE, DROP, ALTER, CREATE, GRANT, COPY, CALL, DO, SET, INTO, LOCK, ...). No `pg_` functions. Nothing after a `;`.
2. **Known tables only.** Each table it reads is on the list, with its org column. That includes every table in a
   comma-separated FROM list, because a comma join is a join. A table not on the list is refused until it is added
   with that column.
3. **Every org table is filtered to the one org by its own alias:** `x.organization_id = <org>`, or
   `organizations.id = <org>`. A table joined through another table's org column (`o.organization_id = g.id`) doesn't
   count. The filter counts only as a plain top-level AND condition of its WHERE or ON clause. It doesn't count
   under NOT, CASE or a function, compared again (`= false`), with an OR at its level, or in parentheses that hold
   anything but AND. Two tables have no org column and have one path each: `audit_log_entries` through
   `parent_type = 'OrgUser'` and `parent_id IN (SELECT id FROM org_users WHERE organization_id = <org>)`; `users`
   through `EXISTS (SELECT 1 FROM org_users ou WHERE ou.user_id = u.id AND ou.organization_id = <org>)`. Each path
   clause must be a plain AND condition too.
4. **One org, named once.** The org id is one positive integer, put in place by the guard. An org column compared
   any other way is refused: another number, IN, ANY, BETWEEN, a range, a subquery, or an OR beside the filter.
   There is no fleet mode; a read across orgs needs Kylor's yes.
5. **Bounded rows.** Every LIMIT is a number no larger than 50,000. The largest in the repo is 40,000, PX1's file
   list; a read that needs more is split or raised with Kylor. At least one of these holds: a top-level LIMIT; a one-row aggregate (no GROUP BY); one
   organizations row by id; or every org table inside a scope that has its own LIMIT (the load ledger: at most 500
   events).
6. **A date window where the read needs one.** A read over an event table declares its date column (import_events,
   orders, login_events, audit_log_entries, shared_order_drafts) and must have a lower bound on it. A lookup keyed
   on an outer row needs no window. A read of current state needs none.
7. **Typed binds, all filled.** `:from`/`:to` are ISO timestamps. A list is ints or plain strings, quoted by the
   guard. An unfilled `:name` or `{placeholder}` is refused.

Each bound read gets a receipt: the guard version, the org, the first 12 characters of the bound SQL's sha256, and the
time (UTC).

**The hand path.** Live reads still run through the Postgres MCP by hand. Until engineering runs them (PATH step 4),
they are guarded by habit plus this command, never by the MCP itself:

    python3 -I agents/data_ops/rules/read_guard.py --org <id> [--from ISO --to ISO] [--window table.col] \
        [--bind name=a,b] [--bind-int name=1,2] <file.sql>

It prints the receipt line, then the SQL to paste. On a refusal it exits 2 and prints no SQL. Put the receipt line
at the top of each saved raw read.

**Limits.** This is a text guard, not a SQL parser. It refuses every shape in its tests and passes every read in
the repo; it can't stop someone deliberately getting around it. The binding that can is a read path holding one
org's connection, which is engineering's. The October fleet extracts (`evals/extract/do01_02_build.py`,
`do01_v2_build.py`) are dated records the guard refuses.

## Kylor's decisions, 2026-10-27

1. **Only a fatal import is an alert.** Files that went through with refused rows or warnings are flagged
   for review, then approved if they are fine. Repeating issues matter most: they often mean a field
   configured in the Admin Console that the file does not carry, or a customer field such as an address
   that is not filled. Built as RV1; A2 is unchanged except its window (30 days, was 8).
2. **A resubmitted order matters only when its order number changed.** A1 is unchanged: an order sent
   again under the same order number is the same order. A new rule (BC-DO-10, below) flags an order that came
   in again under a new order number, so the admin knows to check the ERP for copies when reconciling.
3. **A1 keeps 180 days.** No age cap.
4. **The meaning lines above stand.**
5. **Drift review edits.** Yes to edit 3 (run A2 and RV1, and DO-13 once built, on every onboarding build in
   the internal lane; `CONTRACT.md`, Lane and instance). Yes to edit 2 when the DO-13 rule is written (below).
   Edits 4 (L4 start condition) and 6 (daily priced-share count) are held until after L2.

## Open, per rule

- A1: D16 answered: "must be Confirmed" refusals are order types the ERP takes none of, sent because
  `skip_nonconfirmed_orders` is off; they go to the internal config check. An order type is "accepted" by
  data, not by name (11,553 of 11,759 quotes in active push orgs were exported). Open: a type the ERP
  accepts but sends rarely, with none in the window, is not counted. Live run (L2): 3 of 9 counted orders
  had more than one failed attempt; the sentence drops "on their one attempt" then.
- A2: D6, who sends the files. Until it is answered, A2 and RV1 run in the internal lane only.
- RV1: approvals are an input list today (`approved` in the fixture). Where approvals are stored is the intent record's
  job (who marked it intended, when, the source; `PATH.md` section 3); no client approves anything today. Not yet run against a second org.
- A3: an org with no account recipient but a recipient on some user groups is silent today. Reps in the
  other groups send email to nobody. Not yet a case; needs a fixture before the rule changes.

## Not yet a rule

- **BC-DO-10, same order sent again under a new order number** (decision 2). Flag for review when an order's
  uuid appears again on a later order whose order number differs (the server adds a suffix,
  `app/models/order.rb:797-816`) and the earlier copy was exported, so both may sit in the ERP. Silent when
  the order number is unchanged, or the earlier copy never reached the ERP. Post-fix data (after 12 Aug):
  244 of 404 same-type repeats had a suffixed number; 91 repeats were exported twice, at 5 orgs. Lane:
  review item, internal first; customer-facing once the per-export-type duplicate table (`plan/history/SPEC_A1_RESEND.md`) is checked against the receiving system. BC-DO-10 is parked.
- **DO-13, imported prices did not land** (drift edit 2): fire only on a visible imported level that at
  least one customer defaults to and that is priced on fewer than half of active products; a level priced
  through contract prices, and a mostly unpriced level no customer uses, stay silent.
- **DO-14, a file that shrinks the catalog** (Kylor's call, 2026-10-29): an admin review item with
  context, never an alert or a fix. Says what would be dropped, blanked or changed, grouped by brand and
  collection (or, for customers, by field and price level), against the previous file or live, with N of M,
  and asks "intended or missed?"; "intended" is recorded and not flagged again. File-landing lane, before
  load. Built on supercat-4.0's A1, B6 and B7 once adopted (pinned at `db8affc`; B7 compares taxonomy columns on code or name). Cases in `../evals/golden_set.json` (v0.8);
  background `../evals/incidents/F14_DECISION1_TEST.md`.
- DO-04 has fixtures but no rule. DO-03, DO-05, DO-07, DO-08 and DO-09 are NOT CHECKED
  (`../evals/QUESTIONS_for_Brent.md`).

Live run 2026-10-27 on two active orgs (L1, L2): `../evals/LIVE_RUN_2026-10-27.md`.
