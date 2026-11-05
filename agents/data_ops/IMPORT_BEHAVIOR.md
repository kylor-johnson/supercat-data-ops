# How each feed lands in eCat

The context file around SuperCat that every check reads before judging a load (the role Felix's `BUYER_TYPES.md`
plays for Prep). One row per feed. Every claim was re-checked with `git show` at **supercat_server `origin/master`
`3b499ac27`** (2026-11-04); paths are at that commit. A cell the read didn't settle says NOT CHECKED. For company
background, see the `supercat-foundation` skill; this page is only about what the importer does.

Abbreviations: `OI` = `app/models/importer/org_importer.rb`, `ARI` = `app/services/importer/active_record_importer.rb`,
`FR` = `app/models/file_reader.rb`.

## What is the same for every feed

- **Where it is logged.** Each load writes one `import_events` row. `data` is YAML (`app/models/import_event.rb:13`)
  holding one block per feed, `- - <label>` then its lines as `[severity, "Line N: message"]` (OI:476, 489,
  1729-1751, 1794-1796). Severities: `:information`, `:warning`, `:error`, `:fatal` (`app/models/importer.rb:31-37`).
- **No row count is logged.** Deleted and inserted counts go only to the Rails log (`import_strategy.rb:70, 80`).
  Count lines server-side; never count lines from text cut with `left()` (`rules/load_ledger.py`).
- **Two ways a row is skipped.** A row the model or a validation rejects is skipped with an `:error` (ARI:103-120: a
  row with only a `:warning` from validation is saved). A line with bad quoting, or with bad encoding after line 1,
  is skipped with **only a `:warning`** and never handed to the importer (`FR:66-83`; bad encoding is rare: a line
  that isn't UTF-8 is read as Windows-1252 first, `FR:32-38`). `Importer.error_count` counts `:error` and `:fatal`
  only (`importer.rb:143-145`), so those lines count toward neither the 1000-error limit nor any refused-line count.
- **An over-long line refuses the whole file.** A line of 32,768 characters or more without a line end raises outside
  the per-line rescue and is logged `:fatal` (`FR:8, 24, 30, 92-94`); so does bad encoding on line 1 (`FR:82`).
  Nothing changes for customers (`customer_importer.rb:169`), the inventory, products, contract-price and options
  importers (rolled back, ARI:52-53, 81-94) or portal files (`hierarchical_csv_importer.rb:22`). NOT CHECKED: the
  original products path (it saves row by row, so rows before the bad line may stay; `product_importer_orig.rb:81-102`).
- **More than 1000 errors refuses the whole file** ("Too many errors" becomes `:fatal`; `FR:5, 86-93`). So 1000 or
  fewer refused rows still load, and a full-replace feed still replaces. `MAX_ERROR_RATE = 0.5` (`importer.rb:25`)
  is defined; NOT CHECKED whether anything uses it (the read found no use).
- **So an error-only scan misses rows lost to the file reader.** The ledger's `refused_lines` counts `:error` lines
  only; a line skipped with a reader warning is in `warnings`. Since 2026-11-05 (fix queue row 2) the ledger counts
  them apart from the decoded text (`load_ledger.is_reader_skip()`, `reader_skipped`): "Illegal quoting, probably in
  the following text: ..." (`FR:69-72`), any other CSV parse error with Ruby's message, which ends "in line 1." because
  each line is parsed alone (`FR:67, 74`; the wording of those is Ruby's, Inferred), and "Invalid character encoding"
  after line 1 (`FR:48, 80-83`). Without the text (a counts-only read) it is NOT CHECKED.
- **An unknown header skips that column in every row, with one warning.** `Importer.create_header` logs "Line 1: Field
  name X is unknown." as a `:warning` and keeps the name (`importer.rb:128-131`); the row builder sets nothing for a
  name that is not a field, custom field or many-field (`app/services/importer/transformer.rb:262-270`). The products
  importer's UPC field is `upc_value` (`app/services/importer/product_importer.rb:50`; labelled "UPC Value",
  `app/models/custom_field.rb:78`).
- **A file renamed `.failed` doesn't mean nothing changed:** any `:error` renames it, after the good rows loaded
  (OI:1179, 1417-1418).

## One row per feed

| Feed (block label) | Full replace or delta, and any setting | One row refused by (`:error`, row skipped) | Whole file refused by (`:fatal`, nothing changes) | The trap | Proof at `3b499ac27` |
|---|---|---|---|---|---|
| **Customers** (`Customers`) | **Full replace**, no setting: `Customer.where(organization:).delete_all` (cascades to ship-tos), then the rows that survived are copied in. No row-count floor | Field count differs from the header; DefaultPriceCode isn't a price level; any model validation (ISO-3166 country; last name 25, code 20, name 60, post code 20 characters; email; duplicate code); ship-to failures. BillToCode over 15 is a warning, row kept | A required header column missing (BillToAddress1, City, PostCode, State, BillToCode, DefaultPriceCode, BillToName, ShipToAddress1, ShipToCity); an exception; an over-long line; over 1000 errors | A file whose every row is refused (up to 1000) leaves the org with **zero customers and no fatal**. **So does a header-only file**: the customers importer has no empty-file check, so it deletes every customer and copies in nothing. Lines are rows, not customers: a customer's ship-to rows each refuse (CR1, F53: 508 lines = 363 customers) | `app/models/importer/customer_importer.rb:36-43, 77-79, 100-105, 135-141, 169-175, 296-306`; `app/models/customer.rb:7-26, 51-82`; header-only: `customer_importer.rb:169-175, 277-286`; whole file: `customer_importer.rb:260-265, 338-352`, `FR:30, 92-94` |
| **Products** (`Products`) | **Delta**, two paths chosen by `enable_new_product_importer?`. New: upsert by BaseItemCode, then products not in the file are soft-deleted (`deleted: true`), in one transaction. Original: row-by-row saves; the soft-delete runs only when the load had no `:error` at all. **The new path is the default** (`enable_new_product_importer` defaults to true) | Field count; an invalid category, collection, trade name, suite group or discount level code. Warnings, row kept: duplicate item number ("only last record updated"), text cut to length. Original path: a blank item number is a warning and the row is ignored | BaseItemCode column missing; required category headers missing; no rows or no header; over 1000 errors | New path: an item left out of the file is retired, so a short file shrinks the catalog (DO-14). Original path: one `:error` anywhere keeps every dropped product live | `app/services/importer/product_importer.rb:15, 81, 97-113`; `app/services/importer/delta_importer.rb:37-47`; `app/models/importer/product_importer_orig.rb:81-102, 396-458`; `app/models/importer.rb:322-327`; default: `app/models/organization.rb:962` |
| **Inventory** (`Inventory`) | **Full replace**, no setting: `before_import` deletes the org's inventory, in a transaction that rolls back on a fatal. Zero data rows is fatal | Field count; invalid DistributionCenter; invalid option code; model validations | BaseItemCode column missing; no rows; over 1000 errors | Two files a day means only the last one is stocked (OW1, F15). "Product not found, record ignored." is a **warning, so the row is saved** despite the message | `app/services/importer/inventory_importer.rb:7, 77, 112-131`; ARI:49-77, 103-120, 196-198 |
| **Pictures** (`Images`, `Image Timestamps`) | **Additive**, file by file. Nothing deletes an existing picture; a file with the same digest is skipped | A picture file that fails gets an `:error` with the exception and is renamed `.failed`, not retried. Not sRGB: warning. A bad extension is ignored with no line | NOT CHECKED (no whole-batch refusal found) | A product whose ImageFileName matches no uploaded file (names compared ignoring case) just gets `image_exists=false`, with **nothing logged**. `Images` logs one information line naming at most 30 files plus "and N more images", the only count in any block | OI:586-596, 776-821, 907-968, 1042-1053, 1164-1168, 1694-1714; `app/models/updates_product_image_attributes.rb:17-80` |
| **Prices** (in `Products`; `Contract Prices`) | Price_<code> columns ride the products feed (same delta); each product's prices are rebuilt from the file's Price_ columns. Contract prices: **full replace** (`before_import` delete_all). No separate price-level import in the dispatcher | Contract: blank item, bill-to or price. Invalid BillToCode or DC: warning, row kept | Contract: BaseItemCode, BillToCode or ContractPrice column missing; no rows; over 1000 errors | A Price_<code> header whose code isn't a price level is **dropped with no line**: that level's prices are gone for every product in the file. **Not merged** (new path): a file with any Price_ column replaces each product's prices with the levels in the file, so a level the file leaves out is gone for every product in it. NOT CHECKED: a file with no Price_ column at all; prices on the original path | `app/services/importer/product_importer_lib/builders.rb:19-27`; `app/services/importer/delta_importer.rb:37-48`; `product_importer_orig.rb:244-246`; `app/services/importer/contract_price_importer.rb:12-14, 70-97`; OI:1332-1336, 1740 |
| **Portal orders** (`Portal Orders`) | **Full replace** of the org's orders and items in one transaction, unless `enable_portal_delta_imports` (default false): then only the OrderNumbers in the file are deleted and re-inserted | Blank or unparseable OrderNumber or OrderDate; field count. A value that doesn't parse in any other column logs an `:error` and **the row loads with that field empty** (the `:error` still counts toward the 1000 limit and the `.failed` rename) | OrderNumber or OrderDate column missing; **file not sorted by OrderNumber**; an over-long line; over 1000 errors. A missing Complete, TotalAmount or ItemNumber column is only a warning | A header-only or all-refused file wipes every order on a full-replace org with no fatal; the same file changes nothing in delta mode. **Item lines whose order line was refused are still inserted**: the item check adds no error and runs apart from the order's | `app/models/importer/import_strategy.rb:54-68`; `app/models/organization.rb:942`; `app/models/importer/portal_order_importer.rb:152-166, 192-206`; `hierarchical_csv_importer.rb:22, 41-44`; unparseable values: `app/models/importer/generic_importer.rb:67-77`, `hierarchical_csv_copyable_csvs_creator.rb:48-60, 75-80`, `app/services/importer/line_data_validator.rb:77-118`; item lines: `portal_order_importer.rb:47-55, 147-150` |
| **Portal invoices** (`Portal Invoices`) | Same as portal orders, keyed by invoice number (tracking records too) | Blank InvoiceNumber or InvoiceDate; RMA quantity rules. A bad carrier is a warning | InvoiceNumber or InvoiceDate column missing; **file not sorted by InvoiceNumber**; over 1000 errors | Same as portal orders | `app/models/importer/portal_invoice_importer.rb:13-18, 137-182, 213-226`; `import_strategy.rb:54-68` |

## Against the memory notes

- `inventory-load-is-full-replace`: holds. Adds that the "record ignored" row is actually saved.
- `portal-imports-full-replace`: holds, with a qualifier: delta mode replaces only the numbers in the file. It is not
  "no wipe".
- `dataops-pictures-import-failures-only`: holds (names match ignoring case). Adds that a product with no matching
  file logs nothing, so only a failed file is visible in the log.

Read for this page: one research pass over the importer at `3b499ac27`, with three lines re-checked by hand
(`customer_importer.rb:173`, `file_reader.rb:5, 86`, `import_strategy.rb:55`, and `inventory_importer.rb:117` with
ARI:103-120). No live reads. Corrected 2026-11-04 (fix queue row 1, audit conflicts 1 to 10): every changed line
re-read by hand at `3b499ac27`.
