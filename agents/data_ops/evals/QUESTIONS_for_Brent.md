# Questions for Brent: NOT CHECKED fixture cases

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

## Still needed from the Rails owner

1. Read access to S3 access logs or CloudTrail for the FTP bucket, or a source and user column on
   `import_events`, so irregular uploads can be split into customer and SuperCat staff (D6).
2. For the 5 orgs whose repeats reached the ERP twice: does their ERP connector upsert on `uuid`? One
   org holds 66 of the 91.
3. The read-only replica credential for the ingestion harness (or confirm the MCP emit-SQL route is
   acceptable instead).
