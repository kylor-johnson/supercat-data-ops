# Schema questions: the tables and columns the NOT CHECKED cases need, and what code and Postgres answered

(Renamed 2026-11-06 from `QUESTIONS_for_Brent.md`, for what it holds; main track step 1.)

Checked against `supercat_server` master `69181e6`, `db/structure.sql`, 2026-10-26. Each line names the table and column the rule needs, says it does not exist, and says why the rule needs it.

- **DO-03 NOT CHECKED.** Looked for an outbound order-email log: a table with `organization_id`, order `uuid` or `order_number`, and `sent_at`. None exists. `inbound_emails` is inbound only. `email_suppressions` is a bounce and suppression list. Needed to prove a device emailed an order that never reached `orders`.
- **DO-05 NOT CHECKED.** Looked for a cart-clear log: `cart_items.deleted_at`, or a cart event in `audit_log_entries.event`. Neither exists. `cart_items` holds current rows only, and both clear paths call `destroy_all` (`app/models/order_builder.rb:140`, `app/controllers/ecat_order_process_controller.rb:250`). Needed to tell a cart cleared with no action and no order from one cleared because it converted.
- **DO-07 NOT CHECKED.** Looked for a daily inventory snapshot: per-day row counts or quantities by org and feed. None exists. `inventories` holds current state only (`created_at`, `updated_at`, quantities), and `import_events.data` holds messages, not row counts. Needed to see two feeds overwriting each other on alternating days.
- **DO-08 NOT CHECKED in Postgres.** Looked for the item codes in an incoming products file. They are not stored. `onboarding_file_uploads` and `prebuilt_import_files` hold S3 keys and file metadata only. Needed for the under-5% overlap test against `products.item_number`. The brief already places this case in the ingestion harness, file-side.
- **DO-09a NOT CHECKED (importer path: `enable_new_product_importer` = true, read from `organizations.properties -> 'flags'`; 28 orgs per Plan v2, not re-counted here).** Looked for a daily product-count snapshot: active `products` per org per day. None exists. `products.deleted` and `last_modified_at` show current state only. Needed to see one import soft-delete every product the file left out (`app/services/importer/product_importer.rb:102-112`).
- **DO-09b NOT CHECKED (importer path: `enable_new_product_importer` = false, read from `organizations.properties -> 'flags'`; 226 orgs per Plan v2, not re-counted here; dispatch at `app/services/importer/product_importer.rb:81`).** Same missing table and reason as DO-09a. The legacy path deletes untouched products only when the file has no errors at all (`app/models/importer/product_importer_orig.rb:101-102`).

## Answered from code and Postgres (2026-10-27)

Read from `supercat_server` master `69181e6` and production Postgres, read-only, active customers only.

- **DO-11, duplicates: mostly allowed edits.** Since the final suppression change (`0381dcc`, 12 Aug),
  a uuid repeated 30+ days later gets through only when the rep is on iPad build 20260808 or newer
  (treated as a real edit, `app/services/orders/create.rb:177-184, 209-229`), when the order type
  changed (quote to order, `:190-205`), or on web orders, which skip this code. Of 1,435 repeats in 180
  days, 825 predate the fix. After it, 404 same-type repeats at 29 orgs: 297 changed total (edits), 244
  carry the suffixed order number of a revision, 107 kept the same total and customer, and 91 of those
  reached the ERP twice, at 5 orgs (66 in one). The ERP payload carries both `uuid` and `order_number`
  (`app/services/order_exporting/std_json.rb:138, 165`).
  **Still open:** whether each customer's ERP connector treats a second payload with the same uuid as an
  update or a new order. Not visible from our side.
- **D16, "must be Confirmed": not a landing failure.** `export_order?` skips unconfirmed orders only when
  the superadmin setting `skip_nonconfirmed_orders` is on (`app/services/order_exporting.rb:110-114`;
  `app/views/organizations/_superadmin_fields.html.erb:229`). The refused orders are Wish List and Quote
  types in an org whose ERP accepts only Confirmed. Resending cannot fix them; turning that setting on
  can, and only SuperCat staff can. They belong in the internal config check, not alert 1.
  Of the 120 stuck orders in active push orgs: 36 Confirmed (8 orgs, about $154,000), 70 quotes (4 orgs,
  about $689,000), 8 hold-for-confirmation, 5 wish lists, 1 other. Quotes are normal ERP traffic: 11,553
  of 11,759 quotes in push orgs were exported. Alert 1 must count types the org's ERP accepts and
  exclude refused types and hold-for-confirmation.
- **D6, who sends rejected files: partly answered.** An Admin upload writes to the same S3 folder as FTP
  (`app/controllers/tools_controller.rb:432-455`), and no table records the sender. By timing: 122
  whole-file rejections at 9 orgs came from feeds that arrive at the same hour on most days (the
  customer's own systems); 278 at 23 orgs came from irregular uploads, sender unknown.
  **Still open:** S3 or FTP access logs (who put each file) for the irregular ones.

## Answered from supercat_server code (`origin/master` 69181e6), 2026-10-27

- **Does a resend duplicate in the ERP? By export type.** NetSuite: no. It sends `externalId`
  `sc-order-<id>` and checks `sales_order_exists?` first (`app/services/netsuite/sales_order_payload.rb:29`,
  `api_client.rb:32-34`). QuickBooks, X4, X1: no existence check or idempotency key anywhere in the
  exporter (keyword search), so a second send can create a second document (Inferred; depends on the ERP's
  own uniqueness setting). StdJSON and the custom exporters POST a payload to the customer's endpoint
  (StdJSON carries `uuid`, `std_json.rb:165`); what the receiver does with a second post is on the
  customer's side and not visible to us. A resend sets `is_exported` false and re-queues the same export
  (`orders_controller.rb:221-236`); it does not look at `num_failures`.
- **No-row inventory display.** The server reads inventory as `products LEFT JOIN inventories` with
  `SUM(...)` (`app/services/products/with_inventories.rb`), so an item with no row has NULL quantities, not
  0. `availability_string` is blank for both NULL and 0 (`app/models/product.rb:565-572`). Inventory import
  is a full replace: `InventoryImporter` inherits `before_import` from `ActiveRecordImporter`, which runs
  `delete_all` for the org (`active_record_importer.rb:195-198`). Taxonomy import also cleans and rebuilds
  (`taxonomy_importer.rb`, "before cleaning the database"); it saves only the restrict-to-admin and user-type
  maps and re-applies them. Products are a delta importer with their own `before_import`
  (`product_importer.rb:97`).
- **Do FTP files import on arrival? Yes, automatically, with no hold.** (`supercat_server` `docs/IMPORT_PIPELINE_INFRASTRUCTURE.md`; the org's `ftp-e2e-harness` README describes the same hops.) A customer's FTP upload is synced to the S3 dropbox bucket every 10 seconds; files are staged once the file count is identical in two consecutive catalog snapshots; `CronTask.run_data_import2` runs about every 60 seconds, checks `data_to_import?` for every org and queues the import (`cron_task.rb`). Each file is renamed `.bak` on success and `.failed` on failure. No per-org hold flag gates this (`ftp_import_enabled` is only reported by the MCP builder). Hosting: `infrastructure`, `infrastructure_helm` and `ftp-dropbox-infrastructure` (ProFTPD/SFTP image).
- **Dry run or hold for incoming files: none.** A keyword search found `dry_run` only in Stripe invoicing and
  an internal migration, not in any importer. A data file is written to one S3 key per file type
  (`<shortname>/data/<file_type>`), overwriting the previous one (`tools_controller.rb:432-455`).
- **Who sent a file: not recorded.** `import_events` has four columns: id, created_at, organization_id,
  data (`db/structure.sql`). The Admin upload (`tools_controller#upload_file`) and the API upload
  (`api/v1/files_controller.rb`) write no audit entry; FTP and an inbound-email inventory path
  (`inbound_emails/inventory/processor.rb`) also land files. The importer host keeps up to 10 `.bak`/`.ibak`
  copies per file type (`importer/cron.rb`), which may be the only history of prior files.

## Leftovers: access items and facts the code cannot answer

1. **Access: a read-only database credential** for the ingestion harness, or a decision to keep the MCP
   emit-SQL route.
2. **Access: S3 access logs, CloudTrail or versioning status** for the FTP bucket (infrastructure, not in
   the repo). Needed to say who sent each file and to know whether a prior file can be recovered.
3. **Fact: how long are the `.bak` and `.failed` copies kept?** On one customer's FTP, renamed copies sit in `data/` going back to early 2025, so a prior file can be recovered from there (seen 2026-10-27). Still open: whether that holds for every org.
4. **Fact: iPad display of an item with no inventory row.** The iPad client is not in supercat_server; only
   the server path is answered above.
5. **Access: a deploy path** for the scheduled Rails job and the Admin page.

## Seen on a customer's FTP, 2026-10-27

- A taxonomy file marked `.failed` (5 duplicate-code errors) was still applied: live taxonomy matched that file exactly and was written at the import minute. Only the erroring lines are skipped.
- The FTP `images` folder was empty after images had been referenced, so FTP folder contents do not show which images are live.
- SFTP is on port 22 (legacy `ssh-rsa` host key); port 2222 accepts public keys only.

X1 to X6 are custom order exporters; their names can identify a client, so the key is in the private folder only.

## Order truth: parked (Kylor, 2026-11-02); what code and data answered on 2026-11-03

Engineering is not asked anything now. Each item below was first worked from the code and the data; the
answers are in `plan/history/BUILD_DEFECT_MAP.md`, "Answers from code and data". What is left here is what the
repos and the database cannot show, with the facts attached so the ask is small if it is ever made.

**Answered (no longer questions):** 1b (20260805 is 2.5 plus the two 4-5 Aug re-queue commits), 1c (20260808
was cut from master, which never had the July failure notice), 1d (no re-queue after 20260805; from 20260818
the iPad marks an unconfirmed order with a status text after an hour), 1e and 1h (20260822 is 2.9, inferred
from dates and the branch), 1f (the forced update is a per-org property, feature-flagged to nine orgs, empty
everywhere since the storm cleanup), 6 (the revision counter mismatch is by design and resolves on the resend).

**Parked, with the facts attached:**

- 1a. Which commit 20260828 was built from is not in the repo (the branch plist says 20260818). Dates say it
  carries the notes-crash fix and not the second crash fix; the map keeps it exposed until 20260909 either way.
- 1g. The replay guard compares builds as strings; a seven-digit build sorts above "20260808". Harmless today.
  A suggestion, not a question.
- 1i. The bypass list says one org is "verified safe (all reps updated)"; on 2026-11-03 it has 3 reps on
  20260808 and 2 on 20260828. Whether the list stays is engineering's call.
- 2. Lifting the guard fleet-wide: 66 of 1,949 reps seen in the last 30 days are on builds below 20260808
  (44 below 20260609). A decision, not a fact we can read.
- 3. A hold reason on the order: since 13 Aug, 3 held orders in 3 of 16 push orgs. The reason lives only in
  Rollbar, which this agent cannot read. A product decision. Facts added 2026-11-02 (rule OT1-L4): two of the
  three are Quotes created 15 ms apart in two orgs on 14 Aug, a day after they were sent, with no older copy by
  uuid or base number, so the submit path's hold rule does not explain them (a batch did, Inferred); and the
  order page's Resend does nothing for a held order while saying "Order queued successfully" (`export_order?`
  requires `to_export`). Release today is the `replay` rake task. Whether Resend should release a held order, or
  say it cannot, is a product decision.
- 4. `audit_log_entries` has no `created_at` index. Three reads timed out at 30 s on 2026-11-02 (one org from
  June, one org from September, one from the fleet). It is the only record of what the server received. An
  index on `(parent_type, event, created_at)` or a server-side count would make the fleet-wide L3 measure
  possible; until then it is NOT CHECKED.
- 5. Order Recovery cannot show a revision (it matches by number or uuid). On 2026-11-03 three of the
  revisions support named at F26 on 10 Aug, one rep's `-1` to `-5` at F31 and one at F39 are still not
  stored, each with a sent copy still on the iPad that the page hides. SERV-2459 is still To Do. A product
  decision: match on number only when the draft carries a revision suffix, or route these to a restore path.

## Order truth, 2026-10-30 (the original list, kept for the record)


From `plan/history/ORDER_TRUTH.md`. Code read on supercat_server master `66c0651`.

1. **Build-to-defect map.** A draft is in `plan/history/BUILD_DEFECT_MAP.md`, built from the release branches,
   Jira and HelpScout. Is it right? Specifically:
   - a. **20260828** (App Store 2026.2.10, per a client admin): `release/2026.2.10` carries the crash fix
     `4ca06962`, but reps on 20260828 still crashed after Submit (SERV-2467 9 Sep comment; #15233; #15397).
     What commit was 20260828 built from? Does `4ca06962` alone fix the crash, or was `f2e9877b` also needed?
   - b. **20260805** ("2025.2.6"): no branch or plist carries it. What commit was it built from? Does it have
     the failure notice and the identity guard?
   - c. **20260808** (2026.2.7) was cut from `master` and lacks the July failure notice (`48a0a81c`). Was
     that intended? SERV-2466 is an order on this build that never reached the server.
   - d. **Stuck-order re-queue** (`StuckOrderRecovery`, `291ba85c`, `c3be3b1e`) is only on 2026.2.5 and was
     pulled with the rollback. Does any current build re-send or flag an order the server never confirmed?
     If not, an order whose background send never completes is still invisible on every build.
   - e. **2026.2.9** (live 23 Aug): which build number? The branch is the same commit as 2.8 (20260818).
   - f. **Forced update**: what minimum build does it enforce today?
   - g. **The replay guard compares builds as strings** (`suppression_bypassed?`, `>= "20260808"`). The
     2026.2.3 plist says `2026522` (seven digits), which sorts above "20260808". Harmless now; worth an
     integer compare?
2. **Replay guard.** `uuid_already_received?` returns success without storing an order when the uuid is
   older than 30 days and the build is older than 20260808 (`app/services/orders/create.rb`). Can it now
   be lifted for every org, as it already is for one (`REPLAY_SUPPRESSION_BYPASS`)? While it stays, a
   resent old order disappears without a trace (class L3).
3. **Hold reason.** `hold_from_export` sets `to_export = false`, and the reason goes only to error logs.
   Can the reason be stored on the order? Without it the agent cannot tell a held order (L4) from an org
   that never pushes.

### Added 2026-11-02 (from the reads in `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`)

- 1h. **Build 20260822** is on the iPads of 6 reps at two ticket orgs and is in no plist or ticket. Is it
  2026.2.9? Which fixes does it carry?
- 1i. **The replay-guard bypass list** (`REPLAY_SUPPRESSION_BYPASS`) names one org as "verified safe (all
  reps updated)". On 2026-11-02 that org still had 3 reps on 20260808 and 2 on 20260828 in the last 30
  days. Is the list still right, and is it meant to be permanent?
4. **`audit_log_entries` has no index on `created_at`.** It is the only record of what the server received
  (written before the order is created), so it is the honest source for "sent and not stored". A read over
  one large org for more than about two months, or any read across orgs, exceeds 30 s. Could an index on
  `(parent_type, event, created_at)` be added, or a server-side count of submissions without a stored order
  be exposed? Until then the fleet-wide L3 measure is NOT CHECKED.
5. **Order Recovery cannot show a revision.** It matches a draft to an order by number or uuid, so a
  revision (`-1`, `-2`) whose base order exists never appears, whatever happened to it. 14,711 such
  submitted-looking drafts across 52 active orgs remain from August; SERV-2459 (still To Do) is this
  pattern. Should the page match on number only when the draft's number carries a revision suffix, or
  should support's restore path cover them?
6. **The iPad and the server disagree on the revision counter.** Every "received, not stored" submission
  at three orgs since September was a revision the iPad numbered `-2` or `-3` (once `-12`) that the server
  stored a second later as `-1` (or `-9`) after answering with its suggested number. Harmless as far as the
  data shows (the order is stored), but the rep's iPad and the admin's console show different numbers for
  the same order. Known?
