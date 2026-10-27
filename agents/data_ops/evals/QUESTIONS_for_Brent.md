# Questions for Brent: NOT CHECKED fixture cases

Checked against `supercat_server` master `69181e6`, `db/structure.sql`, 2026-10-26. Each line names the table and column the rule needs, says it does not exist, and says why the rule needs it.

- **DO-03 NOT CHECKED.** Looked for an outbound order-email log: a table with `organization_id`, order `uuid` or `order_number`, and `sent_at`. None exists. `inbound_emails` is inbound only. `email_suppressions` is a bounce and suppression list. Needed to prove a device emailed an order that never reached `orders`.
- **DO-05 NOT CHECKED.** Looked for a cart-clear log: `cart_items.deleted_at`, or a cart event in `audit_log_entries.event`. Neither exists. `cart_items` holds current rows only, and both clear paths call `destroy_all` (`app/models/order_builder.rb:140`, `app/controllers/ecat_order_process_controller.rb:250`). Needed to tell a cart cleared with no action and no order from one cleared because it converted.
- **DO-07 NOT CHECKED.** Looked for a daily inventory snapshot: per-day row counts or quantities by org and feed. None exists. `inventories` holds current state only (`created_at`, `updated_at`, quantities), and `import_events.data` holds messages, not row counts. Needed to see two feeds overwriting each other on alternating days.
- **DO-08 NOT CHECKED in Postgres.** Looked for the item codes in an incoming products file. They are not stored. `onboarding_file_uploads` and `prebuilt_import_files` hold S3 keys and file metadata only. Needed for the under-5% overlap test against `products.item_number`. The brief already places this case in the ingestion harness, file-side.
- **DO-09a NOT CHECKED (importer path: `enable_new_product_importer` = true, read from `organizations.properties -> 'flags'`; 28 orgs per Plan v2, not re-counted here).** Looked for a daily product-count snapshot: active `products` per org per day. None exists. `products.deleted` and `last_modified_at` show current state only. Needed to see one import soft-delete every product the file left out (`app/services/importer/product_importer.rb:102-112`).
- **DO-09b NOT CHECKED (importer path: `enable_new_product_importer` = false, read from `organizations.properties -> 'flags'`; 226 orgs per Plan v2, not re-counted here; dispatch at `app/services/importer/product_importer.rb:81`).** Same missing table and reason as DO-09a. The legacy path deletes untouched products only when the file has no errors at all (`app/models/importer/product_importer_orig.rb:101-102`).

## For the Rails owner: are DO-11 repeats real duplicates? (added 2026-10-27)

This one answer decides alert 3. Counted on the 94 active customers, read-only, 2026-10-27: 42 orgs
have a submitted order in the last 180 days whose `uuid` matches an earlier order of the same org
created more than 30 days before. 1,435 such orders; in 21 orgs both copies have `is_exported` true
(1,185 orders); one org holds 485 of them.

- The server's suppression (`app/services/orders/create.rb:89-104`) only blocks a repeated uuid when
  the earlier copy is more than 30 days old, yet these rows exist. Which path lets them through:
  the order-type change, the newer-iPad-build exception or the bypass org (`:20-25`, `:193-229`)?
- Is a re-order under the same uuid ever intended? If yes, which field tells it apart from a replayed
  draft (line items, order type, total)?
- If they are real duplicates, does the ERP receive both and create two orders?

Real duplicates: they become alert 3, and order email moves to the go-live config check.
Allowed re-orders: order email stays as alert 3.
