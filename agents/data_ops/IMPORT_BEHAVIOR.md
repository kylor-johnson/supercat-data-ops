# How each feed lands in eCat

The context file around SuperCat that every check reads before judging a load (the role Felix's `BUYER_TYPES.md`
plays for Prep). One row per feed. Every claim was re-checked with `git show` at **supercat_server `origin/master`
`3b499ac27`** (2026-11-04); paths are at that commit. Step 4 (2026-11-10) added every other file type, the
fundamentals and an orders-out section, read at **`9a42cee9c`** (marked so; the older rows' files are unchanged in
name at that commit, their line numbers are as at `3b499ac27`). The knowledge base is cited by slug
(`https://supercatsolutions.com/knowledgebase/<slug>`; `FUNDAMENTALS.md` and `evals/KB_CLAIMS.md` hold the claim
ledger); where the KB and code disagree, code wins and the row says so. A cell the read didn't settle says NOT CHECKED. For company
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

- **Step 4 additions (at `9a42cee9c`; `FUNDAMENTALS.md` section 8 proposals 1, taken).**
  - **The drop.** 22 fixed names in `/data`, matched exactly (`OI:614-693`); a misnamed file (`Products.csv`), a
    multi-file `products.csv` with no `sentinel.csv` (`OI:1374-1409`) and any file while `enable_ftp_import` is off
    (`OI:106`; `organization.rb:914`) leave **no log row**. A `.json` of the same name is converted first and logged
    as "Import File Processing" (`OI:398-426`); `cleancsv` and Windows-1252 conversion run before reading
    (`app/models/utility.rb:152-213`; its failure is logged "Error running cleancsv: ...", line 216-217, and an empty
    file shows as that message ending "EOF", the log's own words).
  - **One run, fixed order:** options, option groups, products, inventory, stories, supplements, kits, matrix, risers,
    taxonomies, customers, contract prices, sales data, payment information, portal orders, portal invoices, tracking,
    territories, quotas, then pictures (`OI:1727-1752`).
  - **Renames.** `<name>.<timestamp>.bak` on success, `.failed` on any error or fatal (`OI:1417-1418`); the ten newest
    `.bak` per type kept, `.failed` never purged (`app/models/importer/cron.rb:7-45`). **Admin uploads (Tools >
    Import Data) and the upload API write the same file into the same drop** (`app/controllers/tools_controller.rb:
    432-462`), and SuperCat's own pull jobs write standard CSVs there too
    (`app/services/importer/ftp_dropbox_uploader.rb`), so **the log can't say who moved a file**; only the client
    data map can. (`app/models/admin_reporting.rb`'s "interactive" jobs are the import job queues, line 15 and
    31-37, not Admin uploads; checked 2026-11-10.) The only `.ibak` is the original `products.csv` after a multi-part
    merge (`OI:1846-1849`).
  - **The import email** goes to the error-email recipients on any load with a warning or worse
    (`app/models/importer.rb:280-286`; `app/models/import_event.rb:33-53`); the same list gets order export failures
    (`app/services/order_exporting.rb:124-128`). No recipients, no email.
  - **Schedules are not in this repo.** The data job runs every minute and the picture job every 3 minutes on the
    import hosts, and each SuperCat pull job has its own cron entry, in the deploy repos (supercat_deploy
    `config-cron.yml`; infrastructure_helm `values-prod.yaml`), read-only in step 4 and cited per client in the
    context record (`DEPLOY-ANSIBLE`, `DEPLOY-HELM`).
  - **Three families** decide most types. ActiveRecordImporter (ARI): deletes the org's rows at the header, a row
    error skips the row, no data row is fatal ("No import rows found", `ARI:73`), a fatal rolls back (`ARI:46-77,
    196-198`). GenericImporter (GI): a missing required column is fatal before anything is deleted, the prelude
    deletes, rows refused with `:error`, **no empty-file check** (`app/models/importer/generic_importer.rb:3-23,
    93-101`). CsvImporter with ImportStrategy (CS): rows refused before the copy, then delete all and insert, **no
    empty-file check** (`app/models/importer/csv_importer.rb:10-26`; `import_strategy.rb:51-75`). A GI or CS type's
    header-only file empties its set and logs nothing.

## One row per feed

| Feed (block label) | Full replace or delta, and any setting | One row refused by (`:error`, row skipped) | Whole file refused by (`:fatal`, nothing changes) | The trap | Proof at `3b499ac27` |
|---|---|---|---|---|---|
| **Customers** (`Customers`) | **Full replace**, no setting: `Customer.where(organization:).delete_all` (cascades to ship-tos), then the rows that survived are copied in. No row-count floor | Field count differs from the header; DefaultPriceCode isn't a price level; any model validation (ISO-3166 country; last name 25, code 20, name 60, post code 20 characters; email; duplicate code); ship-to failures. BillToCode over 15 is a warning, row kept | A required header column missing (BillToAddress1, City, PostCode, State, BillToCode, DefaultPriceCode, BillToName, ShipToAddress1, ShipToCity); an exception; an over-long line; over 1000 errors | A file whose every row is refused (up to 1000) leaves the org with **zero customers and no fatal**. **So does a header-only file**: the customers importer has no empty-file check, so it deletes every customer and copies in nothing. Lines are rows, not customers: a customer's ship-to rows each refuse (CR1, F53: 508 lines = 363 customers) | `app/models/importer/customer_importer.rb:36-43, 77-79, 100-105, 135-141, 169-175, 296-306`; `app/models/customer.rb:7-26, 51-82`; at `9a42cee9c`: a customer whose ship-to rows all fail is dropped with "does not have at least 1 shipping location" (`customer_importer.rb:295-306`), and the customer mapping is rebuilt after each load (`customer_importer.rb:178`); KB import-customers' "TerritoryCodes required" is stale; header-only: `customer_importer.rb:169-175, 277-286`; whole file: `customer_importer.rb:260-265, 338-352`, `FR:30, 92-94` |
| **Products** (`Products`) | **Delta**, two paths chosen by `enable_new_product_importer?`. New: upsert by BaseItemCode, then products not in the file are soft-deleted (`deleted: true`), in one transaction. Original: row-by-row saves; the soft-delete runs only when the load had no `:error` at all. **The new path is the default** (`enable_new_product_importer` defaults to true) | Field count; an invalid category, collection, trade name, suite group or discount level code. Warnings, row kept: duplicate item number ("only last record updated"), text cut to length. Original path: a blank item number is a warning and the row is ignored | BaseItemCode column missing; required category headers missing; no rows or no header; over 1000 errors | New path: an item left out of the file is retired, so a short file shrinks the catalog (DO-14). Original path: one `:error` anywhere keeps every dropped product live. **At `9a42cee9c`:** the new path's soft-delete runs **even when the load logged errors** (`product_importer.rb:112`), so an error is no protection there; the original path still guards on `Importer.errors_exist?` (`product_importer_orig.rb:101-102`; `importer.rb:171-173`), and four of the six rerun clients have `enable_new_product_importer` off (step 4 settings read). Multi-file: `products.csv` waits for `sentinel.csv`, and nothing is logged until it arrives (`OI:1374-1409`). Only BaseItemCode (and the taxonomy columns under strict validation, default on) refuse the file; the KB's other "required" fields and lengths are stale (import-product-file; KB_CLAIMS B6, B7) | `app/services/importer/product_importer.rb:15, 81, 97-113`; `app/services/importer/delta_importer.rb:37-47`; `app/models/importer/product_importer_orig.rb:81-102, 396-458`; `app/models/importer.rb:322-327`; default: `app/models/organization.rb:962` |
| **Inventory** (`Inventory`) | **Full replace**, no setting: `before_import` deletes the org's inventory, in a transaction that rolls back on a fatal. Zero data rows is fatal | Field count; invalid DistributionCenter; invalid option code; model validations | BaseItemCode column missing; no rows; over 1000 errors | Two files a day means only the last one is stocked (OW1, F15). "Product not found, record ignored." is a **warning, so the row is saved** despite the message | `app/services/importer/inventory_importer.rb:7, 77, 112-131`; ARI:49-77, 103-120, 196-198 |
| **Pictures** (`Images`, `Image Timestamps`) | **Additive**, file by file. Nothing deletes an existing picture; a file with the same digest is skipped | A picture file that fails gets an `:error` with the exception and is renamed `.failed`, not retried. Not sRGB: warning. A bad extension is ignored with no line | NOT CHECKED (no whole-batch refusal found) | A product whose ImageFileName matches no uploaded file (names compared ignoring case) just gets `image_exists=false`, with **nothing logged**. `Images` logs one information line naming at most 30 files plus "and N more images", the only count in any block | OI:586-596, 776-821, 907-968, 1042-1053, 1164-1168, 1694-1714; `app/models/updates_product_image_attributes.rb:17-80`. At `9a42cee9c`: ImageFileName extensions are rewritten to `.jpg` (`app/models/images.rb:190-194`); the Missing Images report matches ignoring case like `image_exists` (`images.rb:46-64`) |
| **Prices** (in `Products`; `Contract Prices`) | Price_<code> columns ride the products feed (same delta); each product's prices are rebuilt from the file's Price_ columns. Contract prices: **full replace** (`before_import` delete_all). No separate price-level import in the dispatcher | Contract: blank item, bill-to or price. Invalid BillToCode or DC: warning, row kept | Contract: BaseItemCode, BillToCode or ContractPrice column missing; no rows; over 1000 errors | A Price_<code> header whose code isn't a price level is **dropped with no line**: that level's prices are gone for every product in the file. **Not merged** (new path): a file with any Price_ column replaces each product's prices with the levels in the file, so a level the file leaves out is gone for every product in it. NOT CHECKED: a file with no Price_ column at all; prices on the original path | `app/services/importer/product_importer_lib/builders.rb:19-27`; `app/services/importer/delta_importer.rb:37-48`; `product_importer_orig.rb:244-246`; `app/services/importer/contract_price_importer.rb:12-14, 70-97`; OI:1332-1336, 1740 |
| **Portal orders** (`Portal Orders`) | **Full replace** of the org's orders and items in one transaction, unless `enable_portal_delta_imports` (default false): then only the OrderNumbers in the file are deleted and re-inserted | Blank or unparseable OrderNumber or OrderDate; field count. A value that doesn't parse in any other column logs an `:error` and **the row loads with that field empty** (the `:error` still counts toward the 1000 limit and the `.failed` rename) | OrderNumber or OrderDate column missing; **file not sorted by OrderNumber**; an over-long line; over 1000 errors. A missing Complete, TotalAmount or ItemNumber column is only a warning | A header-only or all-refused file wipes every order on a full-replace org with no fatal; the same file changes nothing in delta mode. **Item lines whose order line was refused are still inserted**: the item check adds no error and runs apart from the order's | `app/models/importer/import_strategy.rb:54-68`; `app/models/organization.rb:942`; `app/models/importer/portal_order_importer.rb:152-166, 192-206`; `hierarchical_csv_importer.rb:22, 41-44`; unparseable values: `app/models/importer/generic_importer.rb:67-77`, `hierarchical_csv_copyable_csvs_creator.rb:48-60, 75-80`, `app/services/importer/line_data_validator.rb:77-118`; item lines: `portal_order_importer.rb:47-55, 147-150`. At `9a42cee9c`: LastModifiedAt is ignored (`portal_order_importer.rb:65`), so the KB's date-window rule (sales-portal-file-specifications) is stale: a full replace either way |
| **Portal invoices** (`Portal Invoices`) | Same as portal orders, keyed by invoice number (tracking records too) | Blank InvoiceNumber or InvoiceDate; RMA quantity rules. A bad carrier is a warning | InvoiceNumber or InvoiceDate column missing; **file not sorted by InvoiceNumber**; over 1000 errors | Same as portal orders | `app/models/importer/portal_invoice_importer.rb:13-18, 137-182, 213-226`; `import_strategy.rb:54-68` |

### Step 4: every other file type (read at `9a42cee9c`, 2026-11-10)

| Feed (block label) | Full replace or not | One row refused by | Whole file refused by | The trap | Proof | KB (slug) |
|---|---|---|---|---|---|---|
| **Product Stories** (`Product Stories`) | **Replace in effect**: the file's stories are set, then every active product not in the file has its story set to null | A bad line; product not found is a warning | Required column missing (`Column baseitemcode is missing and is required`) | The clearing runs even when rows errored, and a header-only file clears every story. KB says obsolete records stay on errors: stale | `app/models/importer.rb:222-256`; `OI:1223-1242` | import-product-stories |
| **Product Supplements** (`Product Supplements`) | **Update only**: products already in the catalog; adds and deletes nothing | As products | As products | A row for an unknown item is skipped; FTP only | `app/services/importer/product_supplement_importer.rb:13-18` | multi-file-product-update |
| **Options** (`Options`) | **Replace** (ARI) | Model validation | Code or Name column missing; no rows | **Also sets every option group's option list to null**: until `option_groups.csv` loads, groups list no options (ticket sweep 15386) | `app/services/importer/option_importer.rb:8-9, 48-51` | product-options |
| **Option Groups** (`Option Groups`) | **Replace** (GI) | Unknown option code; required value blank | Code, Name or Options column missing | Header-only empties every group, no fatal; Admin-defined groups are wiped | `app/models/importer/option_group_importer.rb:9-24, 30-32` | product-options |
| **Kit Items** (`Kit Items`) | **Replace** (GI) | Required value blank | ParentBaseItemCode, BaseItemCode or ItemGroupCode column missing | Header-only empties every kit; a component not in products is stored anyway | `app/models/importer/kit_item_importer.rb:3-29` | kitting-help |
| **Matrix Options** (`Matrix Options`) | **Replace** (CS) | Validator; field count | BaseItemCode or NetPrice column missing | Header-only empties the matrix; missing combinations, unknown products and groups are warnings only | `app/models/importer/matrix_options_importer.rb:21-45, 81-83, 143-224` | import-matrix-options |
| **Riser Prices** (`Riser Prices`) | **Replace** (CS) | Validator; field count | BaseItemCode or RiserAmount column missing | Header-only empties the risers; KB's "OptionGroupCodes1 required" is stale | `app/models/importer/riser_prices_importer.rb:16-33, 83-84, 104` | grade-jump-riser-pricing |
| **Taxonomies** (`Taxonomies`) | **Replace** (CS) of trade names, collections, groups, categories, then a second transactional pass | Validator (bad parent) | Type, Code or Name column missing | The copy commits before the second pass, and a fatal in the copy doesn't stop the second pass; a code left out is deleted | `app/models/importer/taxonomy_importer.rb:21-41, 95-103, 121-125` | import-tradenames-collections-groups-and-categories |
| **Sales Data** (`Sales Data`; old label `Customer Favorites`, `import_event_formatter.rb:26`) | **Replace** | Neither quantity; item not an active product; bill-to unknown | BaseItemCode or BillToCode column missing; an exception | **After 50 refused rows, further refused rows are dropped with no line**, and the summary warning prints the rest as a negative count ("-N more rows with invalid products"; L6 logs 50 lines and about 32,000 dropped every day, step 4 read). Header-only empties the set. `sales_data_sentinel.csv` builds the file from the warehouse | `app/models/importer/sales_data_importer.rb:10, 41-42, 110-131, 185-225`; `app/models/generate_sales_data.rb:175-180` | sales-data-setup, customer-favorites |
| **Customer Payment Information** (`Customer Payment Information`) | **Replace** (CS) | Card field validations | BillToCode, last four, expiry month or year column missing | Header-only empties the set | `app/models/importer/customer_payment_information_importer.rb:18-48` | none found |
| **Portal Order Headers/Items**, **Portal Invoice Headers/Items** | Header and item files joined into `order_data.csv` / `invoice_data.csv`, then loaded as Portal Orders / Invoices | As those | A join error stops the import | FTP only | `OI:1098-1120` | sales-portal-file-specifications |
| **Portal Invoice Tracking Data** (`Portal Invoice Tracking Data`) | **Replace** (GI), or only the invoice numbers in the file with `enable_portal_delta_imports` | Required value blank | InvoiceNumber or Number column missing | Header-only empties the tracking set on a replace org; a carrier code outside the list shows as text | `app/models/importer/portal_invoice_tracking_record_importer.rb:5-25`; `import_strategy.rb:54-68`; `app/models/tracking.rb:17-45` | shipment-tracking-setup |
| **Territories** (`Territories`) | **Replace** (GI) | Required value blank | Code or Name column missing | Header-only empties every territory name, no fatal | `app/models/importer/territory_importer.rb:4-21` | territory-file |
| **Sales Quotas** (`Sales Quotas`) | **Replace** (ARI) | Same territory and month twice in the file | TerritoryCode, BeginDate or Amount column missing; no rows | Territory codes aren't checked; KB's "update the existing one" is stale | `app/services/importer/sales_quota_importer.rb:5-8`; `ARI:73, 196-198` | sales-quota-setup-2 |
| **Option Images** (`Option Images`) | **Additive** (KB) | A failed file: `:error`, renamed `.failed` | Not placed | Uploaded before `options.csv`: skipped (ticket sweep 15218) | `OI:979-1040` (in part) | ecat-ftp-site |
| Not a file type: `Import File Processing`, `Import`, `<Model> Downloads` | Preparation errors, an exception, a CDN picture sync | | | Counted on the run record as "not a file type" | `OI:408, 528`; `app/services/cdn_image_sync.rb:78` | |
| No label at all: inventory emailed to SuperCat | An org with inbound inventory on can have products updated from an emailed file **with no import event** | | | No run-record line can come from the log | `app/services/inbound_emails/inventory/processor.rb:30-95` | |

**The missing list** (which types have a check of their own; `rules/every_load.py` `missing_list()`): own check:
Customers (CR1), Products (A2 and EL1's null file; the products-wipe guard not wired), Inventory (OW1), Options
(EL1, options without groups), Sales Data and Customer Favorites (CO1, rows outside the catalog and unknown customer codes; EL1 counts them on the line), Images and Image
Timestamps (PX1). Line only (EL1's line, "no check of its own yet: NOT CHECKED beyond the log"): Product Stories,
Product Supplements, Option Groups, Kit Items, Matrix Options, Riser Prices, Taxonomies, Contract Prices, Customer
Payment Information, the portal header/item files, Portal Orders, Portal Invoices, Portal Invoice Tracking Data,
Territories, Sales Quotas, Option Images. Every type also has A2 (refused whole) and RV1 (refused lines, warnings).

## Sorting a turned-away row (step 5, LOCKED 39; read at `9a42cee9c`, 2026-11-10)

A row turned away (or warned about) for something **outside the catalog** names an item that isn't an active product
(`deleted is not true`, `app/models/product.rb:118`). If the rest loads, that is a confirm-once question, then quiet
while what loaded holds. A row that **should have matched** names something eCat is set up to have (a customer, a
distribution center, a category, an option): it stays a question for the client. **Anything else** (a blank required
value, a file-shape problem) is judged as today. Sorted by the importer's own message, never by guess. The KB has no
line on rows for items outside the catalog (checked: sales-data-setup, customer-favorites, import-inventory-file,
import-customers), so this table rests on code alone.

| File type | The log's words | Severity, and what happens to the row | Sort | Code at `9a42cee9c` |
|---|---|---|---|---|
| Inventory | `Product not found, record ignored.` | `:warning`; **the row is saved anyway** (a warning doesn't stop the save) but matches no active product, so nothing shows. Counting rows can't tell it from stock that loaded: count active products with a row | outside the catalog | `services/importer/inventory_importer.rb:113-118`; ARI:110-119. One org skips the check by shortname (line 114) |
| Inventory | `Invalid distribution center code` | `:error`, row skipped | should have matched | `inventory_importer.rb:67-81` |
| Inventory | `Invalid option code: '<code>'` | `:error`, row skipped | should have matched | `inventory_importer.rb:120-125` |
| Inventory | `Duplicate Line: This may break inventory display.` | `:warning`, row saved | anything else | `inventory_importer.rb:127-131` |
| Sales Data | `Base item code <code> does not match an active product` | `:error`, row skipped | outside the catalog | `models/importer/sales_data_importer.rb:193-205` |
| Sales Data | `BillToCode (<code>) is invalid.` | `:error`, row skipped | should have matched | `sales_data_importer.rb:207-225` |
| Sales Data | `Either quantity invoiced or quantity on order is required` | `:error`, row skipped | anything else | `sales_data_importer.rb:185-191` |
| Sales Data | `-<N> more rows with invalid products` (one summary line, no line number) | `:warning`; the rows it counts were skipped with no line | **can't be sorted**: one counter (`invalid_row_error_count`) counts both an item that isn't active and a customer code eCat doesn't have, and the message calls them all "invalid products". The item is checked first, so a row with both is counted as the item | `sales_data_importer.rb:10, 78-80, 125-127, 196-199, 216-220` |
| Product Stories | `Product not found, record ignored` | `:warning`, row ignored | outside the catalog | `models/importer.rb:353-361` |
| Product Supplements | `<ItemNumber> <code> not found` (`Item <code> not found` on the original path) | `:error`, row skipped: a supplement only updates a product already there | outside the catalog | `services/importer/product_supplement_importer.rb:17-23`; `product_importer_orig.rb:194-199` |
| Products | `Related item: '<code>' not found` | `:warning`; the product loads, the link is dropped | outside the catalog | `services/importer/product_importer_lib/validators.rb:185`, `transforms.rb:26` |
| Products | `Invalid <category / collection / trade name / suite group / discount level> code` | `:error`, row skipped | should have matched | `validators.rb:94, 124, 132, 233, 245` |
| Customers | every row refusal (validation, a price level that doesn't exist, no ship-to) | `:error`, row skipped | should have matched (the row is the client's own customer) | `models/importer/customer_importer.rb:95-105, 136-141, 295-306` |
| Contract Prices | `Invalid BillToCode code: '<code>'` | `:warning`, **row kept** | should have matched | `services/importer/contract_price_importer.rb:76-85` |
| Contract Prices | (none) | an item that isn't a product is stored with no line: the importer doesn't check it | nothing to sort | `contract_price_importer.rb:12-17, 70-74` |
| Matrix Options | `Option group <code> is undefined` | `:warning`, row kept | should have matched | `models/importer/matrix_options_importer.rb:173-180` |
| Matrix Options | `Product(<code>) does not exist.` | never printed: the product test is on an object that is never empty, so an unknown product is stored with no line | nothing to sort | `matrix_options_importer.rb:216-224` |
| Kit Items | (none) | a component that isn't a product is stored with no line | nothing to sort | `models/importer/kit_item_importer.rb:45-53` |
| Portal Orders, Portal Invoices | `Invalid <carrier>(<code>)` | `:warning`; item numbers aren't checked against products | anything else | `models/importer/portal_invoice_importer.rb:161` |

**Seen on the six rerun clients' saved reads** (re-derived 2026-11-10, private): inventory "Product not found" at L1
(about 10 a load), L4 (896 a load since Oct 29, against 1,033 active products) and L6 (201 a load); sales data at L6
only: the latest load (Nov 10) turned away 32,590 rows and loaded 39,087 for 3,367 of 3,477 customers; of the 50 it
logged, 42 are items that aren't active and 8 are customer codes eCat doesn't have (across 30 loads, 1,320 and 180).
The other 32,540 can't be sorted (the row above).

## Orders out (step 4, at `9a42cee9c`; `FUNDAMENTALS.md` section 4)

- **Export type** decides: none (no export), Pull, StdJSON / StdJSONv2 push, or a custom exporter
  (`app/services/order_exporting.rb:2-12, 131-160`). Sandboxes never export.
- **Push:** queued on receipt and sent once; **one try per submit or Re-send, nothing retries on its own**; from the
  third failure every failed try emails the error recipients (`order_exporting.rb:30-52, 124-128`). The KB's
  "immediate retry" (json-order-export-push) is stale.
- **Held orders** (`to_export` false: a replayed uuid or a submit date over 90 days old; or a non-Confirmed order under
  the skip setting) are skipped by push and Re-send (`order_exporting.rb:110-114`) **but still sent by a pull**, which
  reads `is_exported` only (`app/models/order.rb:86`).
- **Pull:** `GET /<org>/ext/v2/orders/new_orders` returns **at most 100 unexported orders, oldest first**
  (`order.rb:47, 86`; `app/controllers/ext_controller.rb:12-34, 93-110`); the client POSTs back what it took and those
  are marked exported with an audit entry (`ext_controller.rb:56-82`). "Marked sent" is the client's word. The KB's
  "all unflagged orders" (batch-order-transfer-api) is stale.
- **Order download** (`/<org>/orders.json`) is a read-only pull: it never marks an order exported
  (`app/controllers/orders_controller.rb:28-47, 550-561`; order-download-api).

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

Read for step 4 (2026-11-10): the importer, its families and every importer named above at `9a42cee9c` (a read-only
tarball of that commit; `git show` on the shared checkout is blocked inside a worktree), the KB articles named in the
rows, and `FUNDAMENTALS.md` (merged from `do/kb-fundamentals`), whose section 8 proposals 1 to 7 are taken here with
one correction: the products soft-delete runs regardless of errors **only on the new path**.
