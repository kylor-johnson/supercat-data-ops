# Fundamentals: how client data gets in, and how orders get out

**Verdict.** SuperCat's public knowledge base (163 articles) is a sound map of the pipe, and most of it still holds in
code: 138 claims that matter to this agent were checked against supercat_server `origin/master` `9a42cee9c`
(2026-11-10): **96 Verified, 23 Stale, 19 Not placed**. The stale ones cluster in exactly the places this agent judges
loads: "a file with errors doesn't remove records" (false for products, customers, inventory, stories), the Sales
Portal's LastModifiedAt and date-window rules (ignored; the set is replaced), Admin uploads renamed `.ibak`/`.ifailed`
(they go through the same drop as FTP), the import email (warnings trigger it too), the push export's "immediate
retry" (there is none), and "pull sends all unflagged orders" (100 per call). Every schedule the KB states (minutes,
15 minutes, hourly warehouse) lives outside the server repo: none can be proved from code.

Who reads it: sessions building the agent (task notes, step 4's data maps and every-load lines). Charter line: "A
cause needs an import-log line or server code that states it" (Never). The full ledger, one row per claim with its
proof, is `evals/KB_CLAIMS.md`; row ids (A4, B17, D10…) point there. Code paths below are at `9a42cee9c`; shorthands as
in the ledger. KB pages are `https://supercatsolutions.com/knowledgebase/<slug>`. LOCKED 38's binding facts are
confirmed here, with the corrections in "Stale" below.

## 1. How data gets in

### The drop

- **One drop per org, three working folders:** `/data` (data files), `/images`, `/option_images` (A2). The SFTP site
  is a front for an S3 bucket: `<org>/data`, `<org>/images`, `<org>/option_images` (`TC:432-447`). `/reports` has no
  code behind it (A3, Not placed).
- **Fixed names, exact match.** Each type is found by `File.exist?` on one exact path (`OI:668-693`). A misnamed file
  (`Products.csv`, `products_v2.csv`) is never picked up **and leaves no log row** (A5). The KB lists seven names; the
  importer takes 22 (A4):

  | Name in `/data` | Type (log label) |
  |---|---|
  | `products.csv` (+ `products_1..99.csv` and `sentinel.csv` on a multi-file org) | Products |
  | `productsupplement.csv` | Product Supplements |
  | `stories.csv` (or `stories.txt`) | Product Stories |
  | `inventory.csv` | Inventory |
  | `customers.csv` | Customers |
  | `contract_prices.csv` | Contract Prices |
  | `options.csv`, `option_groups.csv` | Options, Option Groups |
  | `matrix_options.csv`, `riser_prices.csv` | Matrix Options, Riser Prices |
  | `kit_items.csv` | Kit Items |
  | `taxonomies.csv` | Taxonomies |
  | `sales_data.csv`, `sales_data_sentinel.csv` | Sales Data |
  | `order_data.csv` (or `order_header_data.csv` + `order_item_data.csv`) | Portal Orders (Headers/Items) |
  | `invoice_data.csv` (or `invoice_header_data.csv` + `invoice_item_data.csv`) | Portal Invoices (Headers/Items) |
  | `invoice_tracking_data.csv` | Portal Invoice Tracking Data |
  | `territories.csv` | Territories |
  | `sales_quotas.csv` | Sales Quotas |
  | `customer_payment_information.csv` | Customer Payment Information |

- **A `.json` file of the same name is converted to that CSV first** (`OI:398-426`, label "Import File Processing").
  A non-UTF-8 `.csv` is converted from Windows-1252, not refused (`UT:156, 164-175`), and `cleancsv` replaces line
  breaks inside fields with spaces before reading (`UT:184-213`; A23).
- **One run loads the types in a fixed order** (`OI:1727-1752`): options, option groups, products, inventory, stories,
  supplements, kits, matrix, risers, taxonomies, customers, contract prices, sales data, payment information, portal
  orders, portal invoices, tracking, territories, sales quotas, then pictures. So a customers file and a sales data
  file in the same drop are judged against the new customers.
- **The switch nobody sees:** `enable_ftp_import` off (default on) stops every data load for the org with no log row
  (`OI:106`; `ORG:914`).

### Renames and emails

- **Success:** `<name>.<timestamp>.bak`; **any error or fatal:** `<name>.<timestamp>.failed`, after the good rows
  loaded (`OI:1417-1418, 1179`; A9, A10). Processed files are copied back to the drop (`OI:1624-1660`).
- **The ten newest `.bak` per type are kept; `.failed` files are never purged** (`app/models/importer/cron.rb:7,
  16-45`; A13). A `.failed` pile is a visible history of refused loads.
- **Admin uploads (Tools > Import Data) go into the same drop** under the type's fixed name, whatever the uploaded file
  was called, so they get `.bak`/`.failed` like FTP (`TC:432-462`; A12, Stale). The only `.ibak` is the original
  `products.csv` when the newer multi-file path concatenates files (`OI:1846-1849`); nothing writes `.ifailed`. **So
  the log cannot tell an Admin upload from an FTP drop.**
- **The import email:** every load with any non-information line, **warnings included**, emails each address in
  Company Settings > Error email recipients (`IMP:279-285`; `app/models/import_event.rb:33-53`; A11, Stale). No
  recipients, no email. The same list gets order export failures (C1).
- **The Admin list depends on settings** (`TC:370-403`; A19): kits, contract prices, sales data, portal files and
  territories, options, taxonomies and payment information appear only when their feature is on. Supplement, risers,
  tracking and the split portal files are FTP only.

### Pictures

- `/images` and `/option_images` take `.jpg .png .gif .tif .tiff` (any case); other files are ignored with no line
  (A17). Pictures are the one additive type (`IMPORT_BEHAVIOR.md`). A picture that fails to process is renamed
  `.failed` (`OI:1712, 1723`). The "every 15 minutes" and "within 30 minutes" timings are Not placed (A14 to A16).
- A product's ImageFileName matches an uploaded file **ignoring case** (B16, Stale: the KB says case-sensitive). Any
  extension in ImageFileName is rewritten to `.jpg` (B15). An option's picture is `<code>.jpg` unless options.csv
  names one (B38). Six pictures per product, twelve with `enable_twelve_product_images` (B13).

### SuperCat's own pull integrations, in general terms

- SuperCat runs pull jobs for some clients (catalog, customers, inventory, sales, and an ERP portal-data pull). **They
  write standard CSVs into the same drop** (`app/services/importer/ftp_dropbox_uploader.rb`;
  `app/models/importer/netsuite/queued_csv_import.rb:7`), so their loads look exactly like a client's FTP drop in
  `import_events`. One client's inventory arrives by email and is written to the drop the same way, with its own
  inbound-email status row (`app/services/inbound_emails/inventory/processor.rb:28-37`; needs
  `inbound_inventory_enabled`).
- **No schedule for any job is in the repo:** not the data job, the picture job, nor any pull integration
  (`app/models/cron_task.rb`; the per-integration `cron.rb` files state none). A feed's rhythm has to come from its own
  load history or the context record, never from code.

## 2. Every file type

Replace = the load deletes the org's set first (or marks it deleted). Refusals: "row" = `:error`, row skipped; "file" =
`:fatal`, nothing changes. Proof is at `9a42cee9c` unless marked (3b499ac27 = proved in `IMPORT_BEHAVIOR.md`).

| File | KB spec | Required (code) | Replace or add | Refuses a row | Refuses the file | Trap | Proof |
|---|---|---|---|---|---|---|---|
| products | import-product-file | BaseItemCode; TradeNameCode, CollectionCodes, CategoryCodes columns under strict validation (default on) | Delta, then products left out are soft-deleted (default path), **even when the load had errors**; on the original path (`enable_new_product_importer` off) only when the load had no error (`product_importer_orig.rb:101-102`; corrected in step 4) | Unknown category/collection/trade name/suite group/discount level; bad UPC check digit | Required column missing; no rows; >1000 errors | Short file shrinks the catalog; Price_ column for an unknown level dropped silently; KB's other "required" fields and lengths are stale (B6, B7) | `app/services/importer/product_importer.rb:15, 102-113`; `PIL/validators.rb:10-25, 81-132, 229-279`; `PIL/builders.rb:19-27` |
| products_N + sentinel | multi-file-product-update | as products | as products | as products | as products | Without a sentinel nothing loads and nothing is logged | `OI:1374-1409`; `ORG:1212, 1278` |
| productsupplement | import-product-supplement | BaseItemCode | Updates the products named | as products | as products | FTP only | `ORG:553-555`; `OI:1734` |
| stories | import-product-stories | BaseItemCode, ProductStory | **Replace**: stories of products not in the file are cleared | Bad line | Missing header; exception | KB's "errors keep old records" is stale (B5) | `IMP:222-255`; `OI:1223-1242` |
| inventory | import-inventory-file | BaseItemCode | **Replace** | Unknown DistributionCenter; field count | Missing BaseItemCode; no rows | "Product not found, record ignored." is a warning and **the row is saved**; QtyAvailable not required | `app/services/importer/inventory_importer.rb:7, 67-78, 112-117`; `ARI:196-198` |
| customers | import-customers | BillToAddress1, City, PostCode, State, BillToCode, DefaultPriceCode, BillToName, ShipToAddress1, ShipToCity (columns) | **Replace** | Unknown DefaultPriceCode; non-adjacent repeat of a code; ISO country when on; a customer left with no ship-to | A required column missing; >1000 errors | All rows refused or header only = zero customers, no fatal; TerritoryCodes not required | `CI:36-42, 65-69, 99-106, 169-178, 295-306` |
| contract_prices | import-contract-prices | BaseItemCode, BillToCode, ContractPrice | **Replace** | Blank item, bill-to or price | Required column missing | Only exceptions are meant to be sent | `app/services/importer/contract_price_importer.rb:12-14` (3b499ac27 for replace) |
| options | product-options | Code, Name | **Replace** | Model validation | Code or Name missing | **Empties every option group's option list** until option_groups.csv loads again | `app/services/importer/option_importer.rb:8-9, 48-51` |
| option_groups | product-options | Code, Name, Options | **Replace** | Unknown option code | Required column missing | Admin-defined groups are wiped | `app/models/importer/option_group_importer.rb:9-13, 30-32` |
| matrix_options | import-matrix-options | BaseItemCode, NetPrice | **Replace** | Field count | Required column missing | Missing combinations, unknown products and groups are warnings only | `app/models/importer/matrix_options_importer.rb:81-83, 143-224`; `IS:54-68` |
| riser_prices | grade-jump-riser-pricing | BaseItemCode | **Replace** | Field count | Required column missing | KB's "OptionGroupCodes1 required" is stale | `app/models/importer/riser_prices_importer.rb:83-84` |
| kit_items | kitting-help | ParentBaseItemCode, BaseItemCode, ItemGroupCode | **Replace** | Required value blank | Required column missing | A component not in products is stored anyway | `app/models/importer/kit_item_importer.rb:15-17, 29` |
| taxonomies | import-tradenames-collections… | Type, Code, Name | **Replace** all trade names, collections, groups, categories | Bad parent | Required column missing | A code left out is deleted; products naming it then fail on the next products load (Inferred from B20) | `app/models/importer/taxonomy_importer.rb:21-41, 96-101, 121-125` |
| sales_data (+ sentinel) | sales-data-setup | BillToCode, BaseItemCode; QuantityInvoiced or QtyOnOrder | **Replace** | Unknown item or customer; neither quantity | Required column missing | Rows for retired items or dropped customers are **errors**, so the file goes `.failed`; sentinel builds the file from the warehouse (24 months default, `months_ago`) | `app/models/importer/sales_data_importer.rb:19-20, 110-112, 185-224`; `app/models/generate_sales_data.rb:175-180` |
| order_data | sales-portal-file-specifications | OrderNumber, OrderDate | **Replace** the org's orders; only the numbers in the file with `enable_portal_delta_imports` | Blank/bad number or date | Column missing; **not sorted by OrderNumber** | LastModifiedAt ignored; header-only wipes on a replace org | `app/models/importer/portal_order_importer.rb:65, 152-166, 192-206`; `IS:54-68` |
| invoice_data | same | InvoiceNumber, InvoiceDate | as orders | as orders | as orders, by InvoiceNumber | as orders | `app/models/importer/portal_invoice_importer.rb:62` (3b499ac27 for the rest) |
| invoice_tracking_data | shipment-tracking-setup | InvoiceNumber, Number | **Replace** | Required value blank | Column missing | A carrier code outside the list shows as text, no link | `app/models/importer/portal_invoice_tracking_record_importer.rb:17-25`; `app/models/tracking.rb:17-45` |
| territories | territory-file | Code, Name | **Replace** | Required value blank | Column missing | Admin upload exists for portal orgs (KB says not) | `app/models/importer/territory_importer.rb:15-21`; `TC:387-390` |
| sales_quotas | sales-quota-setup-2 | TerritoryCode, BeginDate, Amount | **Replace** | Same territory and month twice in the file | Column missing | Territory codes aren't checked | `app/services/importer/sales_quota_importer.rb:6-8`; `ARI:196-198` |
| customer_payment_information | (credit card articles; not read) | BillToCode, last four, expiry month and year | **Replace** | Required value blank | Column missing | Admin list only with credit card support | `app/models/importer/customer_payment_information_importer.rb:42-48`; `IS:54-68` |
| images, option_images | import-product-photo, import-option-photo | — | **Add** | A file that fails: `.failed` | None found | A product whose picture never arrives logs nothing | `OI:1440-1444, 1712, 1723` |

Every replace type shares the trap `IMPORT_BEHAVIOR.md` names for customers: no row-count floor. A file that loads with
every row refused (up to 1000) or with only a header replaces the set with nothing, unless the type checks for "no
rows" (inventory, products, options, contract prices, quotas do: `ARI:73`).

## 3. Admin Console settings that change imports and exports

| Setting | What it changes | Proof |
|---|---|---|
| Error email recipients | Who gets import emails (any warning or worse) and order export failure emails | `ORG:173`; `IMP:279-285`; `OE:124-128` |
| `enable_ftp_import` (SuperCat) | Off: no data file loads, no log row | `OI:106`; `ORG:914` |
| Multi-file (SuperCat) | products.csv waits for `sentinel.csv` | `OI:1374-1392` |
| `enable_new_product_importer` (default on) | On: products left out are soft-deleted even with errors. Off (the original path; four of the six rerun clients, step 4 read): only when the load had no `:error` or `:fatal` | `ORG:962`; `product_importer.rb:98-113`; `product_importer_orig.rb:101-102`; `importer.rb:171-173` |
| `enable_strict_tcgc_import_validation` (default on) | TradeName/Collection/Category columns required | `ORG:961`; `PIL/validators.rb:10-25` |
| Import method Auto-Create | Codes created from names; unused ones deleted after each load | `PIL/validators.rb:27-39`; `PIL/helpers.rb:72-76` |
| `disable_upc_validation` | Off: a blank UPC warns on every row | `PIL/validators.rb:249-255` |
| `enable_twelve_product_images` | 6 or 12 pictures | `ORG:941` |
| Enable country validation (default off) | ISO-3166 required; state/post code only for US | `app/models/customer.rb:58-66, 461-480` |
| Customer trade name filters | Invalid customer trade names warn | `CI:308-327` |
| `enable_portal_delta_imports` (default off) | Portal files replace only the numbers in the file | `ORG:942`; `IS:54-68` |
| Require Photos | Products without a matched picture don't sync to the iPad | `app/services/products/get_for_organization.rb:16-20` |
| Export type | None, Pull, StdJSON, StdJSONv2, or a custom exporter | `OE:2-12, 131-160` |
| Skip non-confirmed orders | Push and Re-send skip non-Confirmed orders; v2 pull filters them | `OE:110-114`; `EXT:99-104` |
| Backup Order Email Recipient | The server emails a copy of each order on receipt | `OC:331-342` |
| User group "send orders to server" | Off: the server refuses "User is not allowed to send orders" | `OC:44-51, 70-72` |
| `require_order_type_on_submission` | A blank order type is refused | `OC:262-266` |
| Inbound inventory email | One kind of inventory arrives by email | `app/services/inbound_emails/inventory/processor.rb:57-60` |

## 4. How orders get out

- **Export types** (`OE:2-12, 92-106`): none (no export; `to_export` false from the start, `app/models/order_builder.rb:25`),
  **Pull**, **StdJSON** and **StdJSONv2** push (v2 "preferred"), and eight custom exporters for particular ERPs or
  clients (named privately). Sandboxes never export (`OE:15-16`).
- **Push** (D2 to D6): on receipt the order is queued (`OC:120-124`) and POSTed to the org's URL; any 2xx marks it
  exported. **A failure is one try** (`OE:30-52`): `num_failures` goes up, the error text is stored, and **nothing
  retries on its own** (D5, Stale). From the third failure on, every failed try emails each error recipient (D6).
  More tries come only from Re-send.
- **Re-send** (D17): sets `is_exported` false and queues the export (`app/controllers/orders_controller.rb:221-236`). On a
  Pull org it only makes the order pullable again. A held order, or a non-Confirmed order under the skip setting, is
  silently not sent (`OE:110-114`).
- **What holds an order:** the replay check (an already-received `uuid`, or a submit date over 90 days old) sets
  `to_export` false (`OC:96-119, 253-260`). Push and Re-send skip it; **pull still sends it** (pull reads `is_exported`
  only, `app/models/order.rb:86`). The server refuses outright: a user not allowed to send orders, a reused PO number
  for the same customer (`app/models/order.rb:1042-1056`), a blank order type when required.
- **Pull = batch transfer** (D9 to D12): `GET /<org>/ext/v2/orders/new_orders` with admin credentials returns
  **at most 100 unexported orders, oldest first** (`app/models/order.rb:47, 86`; D10, Stale), submitted only, Confirmed
  only when the skip setting is on or `confirmed_only=true` (`EXT:93-110`); `export_format=tsv` also exists. The client
  POSTs back the numbers it took; every order with that number is marked exported and an audit log entry
  `mark_orders_sent` is written (`EXT:56-82`). "Marked sent" is the client's say-so, not proof it landed.
- **Order download API = a read-only client pull** (D13): `GET /<org>/orders.json` with `export_format`,
  `submit_from`/`to` (`from_date` works), `receipt_from`/`to`, `single_document`
  (`app/controllers/orders_controller.rb:28-47, 550-561`). It never changes `is_exported`, so a client reading orders
  this way leaves them "not exported" on our side.
- **Order fields** (D14, D15): `order_number` (changes across resubmits), `uuid` (stable), `id`, `total_cents`,
  `additional_fields` (custom header keys), and in v2 `local_customer_code` and item `custom_fields`
  (`app/services/order_exporting/std_json.rb:113-165`; `std_jsonv2.rb:24, 88`).
- **Shipment tracking back in** (D19): `TrackingNumber`/`TrackingCarrier` on invoice_data, per-item fields, or
  `invoice_tracking_data.csv` (a full replace). Carriers outside the code list show as text (B61, B62).
- **"Red" orders** (D16): the colour logic wasn't found; "Exported? Yes/No" and the Re-send button read `is_exported`.

## 5. Reports that already exist, and what each tells the agent

| Report | What it shows | What it tells the agent | Proof |
|---|---|---|---|
| File Import Status (`import_events`) | One row per run, a block per type, fatal/error/warning/information lines; "Files waiting for processing" | The agent's main source. Missing: row counts, who uploaded, files that were never picked up | `OI:1759-1803`; `app/views/import_events/index_v2.html.erb:12-34` |
| Missing Images (all, or primary only) | "product record doesn't specify an image file name"; "missing image: <file>" (case ignored) | The pictures check's ground truth; same matching rule as `image_exists` | `app/models/images.rb:46-64` |
| Orphan Images | Uploaded files no active product references; Purge deletes them | A typo in ImageFileName shows up here as an orphan plus a missing image | `app/models/images.rb:34-44`; `TC:190-204` |
| Usage (detailed, summary, inactive) | Logins per user and device | Not pipe data; a rep who never synced won't see new data | `TC:206-278` |
| Orders CSV download | Submit and receipt times per order | Orders submitted long before they reached the server | `app/controllers/orders_controller.rb:240-258` |

## 6. Stale claims, with what the code says

| KB claim | Slug | What the code does |
|---|---|---|
| A file with errors doesn't remove records left out (products) | import-status-report, import-product-file | Soft-delete runs anyway on the default path; the claim still holds on the original path (`product_importer_orig.rb:101-102`) |
| Same, customers | import-customers | Deleted and reloaded on every non-fatal load |
| Same, inventory | import-inventory-file | Deleted at the start of every non-fatal load |
| Same, stories | import-product-stories | Stories of products not in the file are cleared |
| Admin uploads become `.ibak` / `.ifailed` | ecat-ftp-site | Same drop as FTP: `.bak` / `.failed` |
| `.failed` triggers the import email | ecat-ftp-site, import-status-report | Any warning or worse triggers it, `.bak` loads included |
| Line breaks in fields give an error or a rejected file | import-status-report, import-product-file | `cleancsv` turns them into spaces first |
| Territories have no Admin upload | territory-file | They do, for portal orgs |
| Products: twelve fields required | import-product-file | Only BaseItemCode (plus taxonomy columns under strict) |
| Products: lengths 20/50/25/15 | import-product-file | 40/255/255/255 |
| UPC must be unique | import-product-file | Not checked |
| Picture names are case-sensitive | understanding-image-errors… | Matched ignoring case |
| Customers: TerritoryCodes, ShipTo state and post code required; rows refused | import-customers | Not required; a missing required column refuses the file |
| Inventory: QtyAvailable required | import-inventory-file | Only BaseItemCode |
| Kit components must exist in products | kitting-help | Not checked |
| Riser OptionGroupCodes1 required | grade-jump-riser-pricing | Not required |
| LastModifiedAt limits portal imports to newer records | sales-portal-file-specifications | Ignored |
| Portal records dated before the file's earliest date are deleted | sales-portal-file-specifications | The whole set is replaced (or the file's numbers, in delta mode) |
| Portal headers: Status, Origin, PO, BillTo number and name, TotalAmount, Complete required | sales-portal-file-specifications | Only OrderNumber and OrderDate |
| Quota "already taken": update the existing one | sales-quota-setup-2 | Every file replaces all quotas; it's a duplicate within the file |
| Quota territories must exist | sales-quota-setup-2 | Not checked |
| Push retries immediately | json-order-export-push, why-are-my-orders-red | One try per submit or Re-send |
| Pull sends all unflagged orders | batch-order-transfer-api | 100 per call, oldest first; v2 submitted only |

## 7. What this changes for the agent

| Skill | New check or line | Source |
|---|---|---|
| 1 Account for every load | One line for each of the 22 file names, with replace/add from section 2 (all but pictures and supplement replace) | A4; section 2 |
| 1 | Say "an import email went to the error recipients" only when the load had a warning or worse **and** recipients are set; delivery stays NOT CHECKED | A11; `IMP:279-285` |
| 1 | A `.json` drop shows as an "Import File Processing" block; a conversion failure is an error there, not under the type | `OI:398-426` |
| 1 | Who moved a file (FTP, Admin, a SuperCat pull job, email) is **not in the log**: the line says NOT CHECKED unless the context record names the mover | A12; `ftp_dropbox_uploader.rb` |
| 2 Took data away | Full-replace lines for options (and the emptied option groups), option groups, matrix, risers, kits, taxonomies, territories, quotas, tracking, sales data and stories, besides customers, inventory, contract prices and portal files | Section 2 |
| 2 | Products left out are soft-deleted **even when the load had errors** on the new importer: the wipe guard must not treat an error as protection there; on the original importer an error does keep them (read the org's setting) | B2; `product_importer_orig.rb:101-102` |
| 2 | A taxonomies load that drops codes: name the trade names, collections, groups, categories gone | B44 |
| 3 Every feed arriving | `enable_ftp_import` off, a multi-file products.csv without a sentinel, and a misnamed file all mean "no load and no log row": a stopped feed whose cause is invisible in the log; the support note names these three as candidates, NOT CHECKED | A5, A24, B18 |
| 3 | No job's schedule is in code: rhythms come only from load history and the context record | A7, A14 |
| 3 | `.failed` files are never purged: a count of them in the drop is a history the log may not hold (needs a drop listing; not a read we have) | A13 |
| 4 Every order reached the ERP | Push: one try per submit; "failed 3+ times" is when the client was emailed; nothing retries | D5, D6 |
| 4 | Held orders (`to_export` false) are skipped by push and Re-send but sent by pull: "held" means different things by export type | `OC:253-260`; `app/models/order.rb:86` |
| 4 | Pull orgs: more than 100 unexported orders means a backlog the client's next pull can't clear in one call | D10 |
| 4 | An org reading orders through `orders.json` never marks them exported: "not exported" there is not a failure | D13 |
| 4 | Server refusals before an order exists (user not allowed, reused PO, blank order type) leave no order row: an order the rep "sent" that never reached SuperCat may be one of these | `OC:44-51, 262-266`; `app/models/order.rb:1042-1056` |
| 5 Left broken | Picture matching ignores case; ImageFileName extensions become `.jpg`; Require Photos hides products whose picture never matched | B15, B16, B74 |
| 5 | Kits naming products not in the catalog, quotas naming unknown territories, and matrix gaps are stored without an error: candidates for "left broken" | B40, B42, B60 |
| 6 Check before load | Per type, the required columns and the file-level refusals in section 2; portal files sorted by number; customers adjacent by BillToCode; Price_ and DefaultPriceCode levels exist; sales data items and customers exist | Section 2 |
| 10 Map an export | Section 2's required columns, not the KB's "Req? Y" lists, are what the importer enforces | B6, B23, B55 |

### For step 4 (the data maps and every-load lines)

- **DM type:** use the 22 names in section 1, not the KB's seven or LOCKED 36's seventeen labels; the log labels map one
  to one (the split portal files log as "Portal Order Headers/Items" and "Portal Invoice Headers/Items").
- **DM mover:** the log can't say. Sources in order: the context record, the org's export type and integration
  settings, then the KB's rule that FTP is the default. A SuperCat pull job and a client's FTP drop look the same.
- **DM schedule:** never from code (none is there); from load history, stated as observed.
- **DM replace:** section 2's column. Only pictures add; products are a delta with soft-delete; supplement updates.
- **DM out:** export type; for push, the URL is set and failures email the error recipients; for pull, the client's
  cadence is visible only through `mark_orders_sent` audit entries; `orders.json` reads leave no mark.

## 8. Proposed changes to `IMPORT_BEHAVIOR.md` (taken in step 4, 2026-11-10)

Step 4 checked two things before relying on this page: `admin_reporting.rb`'s "interactive" jobs are the import job
queues (`IMPORT_QUEUES`, line 15; lines 31-37), not Admin uploads, and `tools_controller.rb:432-462` writes an
upload to the drop with no record of who sent it, so "the log can't say who moved a file" stands. The one correction
is the products row above: the original importer still guards on errors.

Proposals for step 4 to take into `IMPORT_BEHAVIOR.md`, re-proved at the commit it cites:

1. **"What is the same for every feed", add:** the 22 names and the fixed load order (`OI:614-693, 1727-1752`); `.json`
   conversion (`OI:398-426`); `cleancsv` and Windows-1252 conversion before reading (`UT:152-213`); renames carry a
   timestamp (`OI:1417-1418`); ten `.bak` kept per type, `.failed` never purged (`app/models/importer/cron.rb:7-45`);
   Admin uploads use the same drop (`TC:432-462`); the import email fires on any warning or worse when recipients are
   set (`IMP:279-285`); `enable_ftp_import` off means no load and no row (`OI:106`).
2. **Products row, change:** "an item left out is retired" add "**even when the load logged errors**" (new path,
   `product_importer.rb:112`); add the multi-file sentinel rule (`OI:1374-1409`) and that only BaseItemCode (and the
   taxonomy columns under strict validation) refuse the file.
3. **Customers row, add:** a customer whose ship-to rows all fail is dropped with "does not have at least 1 shipping
   location" (`CI:295-306`); the customer mapping rebuild after each load (`CI:178`).
4. **New rows**, one each, from section 2 of this page: Stories, Product Supplements, Options (with the emptied option
   groups), Option Groups, Matrix Options, Riser Prices, Kit Items, Taxonomies, Sales Data (refused rows for unknown
   items or customers; the sentinel), Portal Invoice Tracking Data, Territories, Sales Quotas, Customer Payment
   Information, and the split portal header/item files.
5. **Portal orders row, add:** LastModifiedAt is ignored (`portal_order_importer.rb:65`), so a client relying on the
   KB's date-window rule gets a full replace instead.
6. **Pictures row, add:** ImageFileName extensions are rewritten to `.jpg` (`app/models/images.rb:190-194`) and the
   Missing Images report matches ignoring case like `image_exists` (`app/models/images.rb:46-64`).
7. **A new "Orders out" section** (the file is about feeds in; orders out has no home yet): push one try, email from
   the third failure, Re-send rules, holds vs pull, the 100-order pull cap, `orders.json` read-only (section 4 here).
