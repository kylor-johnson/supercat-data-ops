# Knowledge base claims, checked against server code

The ledger behind `agents/data_ops/FUNDAMENTALS.md`. One row per claim from SuperCat's public knowledge base
(`https://supercatsolutions.com/knowledgebase/<slug>`, saved privately as text on 2026-11-10) that matters to the data
ops agent, with its status against **supercat_server `origin/master` `9a42cee9c`** (2026-11-10), read with `git show`
only. Rows marked "(3b499ac27)" lean on a line `IMPORT_BEHAVIOR.md` already proved at that commit; the line was
re-read at `9a42cee9c` where a path and line are given without that mark.

Statuses: **Verified** (code does what the article says; cited), **Stale** (code does something else; what it does is
said), **Not placed** (no code found for it: often a schedule or an iPad behaviour that lives outside this repo).
"Feeds" names the skill (`plan/SKILLS.md` section 2: S1 account for every load, S2 a load that took data away, S3
every feed still arriving, S4 every order reached the ERP, S5 what a load left broken, S6 check a file before it loads,
S7 reconcile with the ERP, S10 map an export) and the client data map line it informs (`plan/LOCKED.md` item 37: DM
type, DM mover, DM schedule, DM replace, DM out).

Path shorthands: `OI` app/models/importer/org_importer.rb · `IMP` app/models/importer.rb · `ORG`
app/models/organization.rb · `TC` app/controllers/tools_controller.rb · `ARI`
app/services/importer/active_record_importer.rb · `IS` app/models/importer/import_strategy.rb · `CI`
app/models/importer/customer_importer.rb · `PIL` app/services/importer/product_importer_lib/ · `OE`
app/services/order_exporting.rb · `EXT` app/controllers/ext_controller.rb · `OC` app/services/orders/create.rb · `FR`
app/models/file_reader.rb · `UT` app/models/utility.rb.

Client-named code (per-client pull integrations under app/services/, custom export types, one import method) is
referred to in general terms only; the mapping stays private.

## Counts

| | Verified | Stale | Not placed | Total |
|---|---|---|---|---|
| A. How data gets in | 12 | 4 | 8 | 24 |
| B. File types | 55 | 17 | 5 | 77 |
| C. Admin Console settings | 9 | 0 | 3 | 12 |
| D. How orders get out | 14 | 2 | 3 | 19 |
| E. Reports | 6 | 0 | 0 | 6 |
| **All** | **96** | **23** | **19** | **138** |

A few rows repeat a claim another article makes (C7, C9, C12, D19 point at the B row that proves it); each is counted
once per article that states it.

## A. How data gets in

| # | Claim (KB) | Slug | Status | Code (at `9a42cee9c` unless marked) | Feeds |
|---|---|---|---|---|---|
| A1 | Files go to an SFTP site (`sftp2.supercatsolutions.com`), per-company login, SFTP only | ecat-ftp-site | Not placed | The SFTP host is infrastructure outside the repo. The drop it feeds is an S3 bucket (`TC:432-447` writes to `ftp_bucket` under `<org>/data`, `<org>/images`, `<org>/option_images`) | DM mover |
| A2 | Three working folders: `/data` (CSV), `/images`, `/option_images` | ecat-ftp-site | Verified | `OI:1454-1460` (local import dirs `data`, `images`, `option_images`); `TC:432-447` | DM mover, S1 |
| A3 | `/reports` is where SuperCat leaves files for a client to fetch | ecat-ftp-site | Not placed | No code reads or writes a `reports` folder in the drop | DM out |
| A4 | Seven data files can go in `/data`: products, stories, options, option_groups, inventory, customers, sales_data `.csv` | ecat-ftp-site | Verified (list incomplete) | The importer looks for 22 names: those seven plus `contract_prices`, `matrix_options`, `kit_items`, `territories`, `order_data`, `invoice_data`, `order_header_data`+`order_item_data`, `invoice_header_data`+`invoice_item_data`, `invoice_tracking_data`, `riser_prices`, `taxonomies`, `customer_payment_information`, `sales_quotas`, `productsupplement`, `sales_data_sentinel`, `sentinel`, `products_1..99` (`OI:614-690`; `ORG:533-615, 1090-1092, 1212-1214, 1278-1280`) | DM type, S1, S3 |
| A5 | Name files exactly (`products.csv`, not `Products.csv` or `products_v2.csv`) | ecat-ftp-site | Verified | Each type is found by `File.exist?` on its exact path (`OI:668-693`). A misnamed file is never picked up and nothing is logged | S3, S6 |
| A6 | Data files should be UTF-8 CSV | ecat-ftp-site | Verified (advice) | A non-UTF-8 `.csv` is converted from Windows-1252 before reading, not refused (`UT:156, 164-175`; per line `FR:32-38`). A `.json` file whose name matches a type is converted to that CSV first (`OI:398-426`; label "Import File Processing") | S1, S6 |
| A7 | Files in `/data` are processed, "usually within a couple minutes" | ecat-ftp-site | Not placed | The data job (`app/models/cron_task.rb:79-147`) states no interval; the cron that calls it is outside the repo | DM schedule, S3 |
| A8 | Status shows under Tools > Admin Reports > File Import Status | ecat-ftp-site, import-status-report | Verified | `TC:337-345` links uploads to the Import Status Report (`import_events`) | S1 |
| A9 | After success the file is renamed `.bak` and kept | ecat-ftp-site | Verified | Renamed `<name>.<timestamp>.bak` (`OI:1417-1418`), uploaded back to the drop (`OI:1624-1660`) | S1, S3 |
| A10 | Import errors rename the file `.failed` | ecat-ftp-site | Verified | Any `:error` or `:fatal` gives `.failed` (`OI:1179, 1241, 1417-1418`; `IMP:171-173`), after the good rows loaded | S1 |
| A11 | On `.failed`, an import status report link is emailed to the Company Settings recipients | ecat-ftp-site, import-status-report | Stale | The email goes to **Error email recipients** whenever the load logged any line that is not information, **warnings included**, so a `.bak` load with warnings also emails (`IMP:279-285`; `app/models/import_event.rb:33-53`; `OI:1800`). No recipients set means no email | S1, S3 |
| A12 | Files uploaded in Admin (Tools > Import Data) are renamed `.ibak` / `.ifailed` | ecat-ftp-site | Stale | An Admin upload is written into the same drop as FTP, under the type's fixed name (`TC:432-462`), and follows the same `.bak`/`.failed` path. Nothing writes `.ifailed`. The only `.ibak` is the original `products.csv` when the newer multi-file path concatenates files (`OI:1846-1849`) | DM mover, S1 |
| A13 | Backup copies of the most recently imported files are kept | ecat-ftp-site | Verified | The ten newest `.bak`/`.ibak` per type are kept, older ones deleted (`app/models/importer/cron.rb:7, 16-45`). `.failed` files are never purged | S3 |
| A14 | New pictures in `/images` are picked up every 15 minutes | ecat-ftp-site | Not placed | The picture job (`app/models/cron_task.rb:156-198`) states no interval | DM schedule |
| A15 | Pictures are usually ready within 30 minutes (30 to 45 for batches); originals removed and backed up | ecat-ftp-site, import-product-photo | Not placed | Timing lives outside the repo. Pictures are additive (`IMPORT_BEHAVIOR.md`, 3b499ac27) | DM schedule |
| A16 | Option pictures are ready within 15 minutes | ecat-ftp-site | Not placed | Same picture job, no interval in code | DM schedule |
| A17 | Picture files may be JPG; also PNG, GIF, TIF, TIFF | understanding-image-errors… | Verified | `OI:1440-1444` (case-insensitive); any other extension is ignored with no line (3b499ac27) | S5 |
| A18 | Files may vanish from the FTP folder while they wait; "Files waiting" lists them | import-status-report | Verified | Waiting files are synced out of the drop into a manifest (`app/models/cron_task.rb:79-133`); the report shows "Files waiting for processing" (`app/views/import_events/index_v2.html.erb:12-34`) | S3 |
| A19 | Files can be uploaded interactively in Admin | many | Verified (conditional) | The Admin list depends on settings: Kit Items if kit items are on; Contract Prices if contract pricing is on; Sales Data if sales data is on; Portal Orders, Portal Invoices and Territories only when the portal is on; Options and Option Groups if the org imports options; Taxonomies if it imports taxonomies; Sales Quotas always (`TC:370-403`). Supplement, riser prices, invoice tracking and the split portal files are FTP only | DM mover |
| A20 | The territory file has no interactive upload | territory-file | Stale | Territories are on the Admin list for portal orgs (`TC:387-390`) | DM mover |
| A21 | Staging takes no FTP upload | using-our-staging-environment | Not placed | Infrastructure | — |
| A22 | A file is checked "for errors before it is used to update eCat" | import-customers, import-inventory-file | Verified (fatal only) | Only a fatal stops a load: header and required-column checks, then rows load one by one (`ARI:49-75`; `CI:150-175`) | S1, S6 |
| A23 | `.csv` line breaks inside a field are "not supported" and get an "Unclosed quoted field" error / the file is rejected | import-status-report, import-product-file | Stale | Before reading, every `.csv` goes through `cleancsv`, which replaces line breaks inside fields with spaces (`UT:184-213`; `tools/src/cleancsv/main.go:113`). A line that still won't parse is skipped with a **warning** only (`FR:58-77`) | S1, S6 |
| A24 | Every file is "thoroughly checked" and logged | import-status-report | Not placed (partly) | Every load writes one `import_events` row (`OI:1759-1803`), but a misnamed file, a products file on a multi-file org without a sentinel, and all files while `enable_ftp_import` is off (`OI:106`; default on, `ORG:914`) leave no row | S3 |

## B. File types

| # | Claim (KB) | Slug | Status | Code | Feeds |
|---|---|---|---|---|---|
| B1 | Send every product each time; items left out are removed | import-product-file | Verified | New importer (default, `ORG:962`) soft-deletes active products not in the file (`app/services/importer/product_importer.rb:102-113`; `PIL/helpers.rb:62-66`) | S2, DM replace |
| B2 | If the file has errors, records left out are not removed | import-status-report, import-product-file | Stale | On the default path the soft-delete runs whatever the error count (`product_importer.rb:112`); only the original path skips it (3b499ac27) | S2 |
| B3 | Same "errors keep old records" note for customers | import-customers | Stale | Customers are deleted and reloaded whenever there is no fatal (`CI:169-175`) | S2 |
| B4 | Same note for inventory | import-inventory-file | Stale | Inventory is deleted at the start of every load without a fatal (`ARI:196-198`; `app/services/importer/inventory_importer.rb`) | S2 |
| B5 | Same note for stories | import-product-stories | Stale | Stories of every active product not in the file are cleared after the load (`IMP:247-255`) | S2 |
| B6 | Products: LongDesc, ImageFileName, Dimensions, PackedVolume, PackQuantity, MinimumQuantity, TradeNameCode, CollectionCodes, CategoryCodes, NewItem, NetPrice, PromotionPrice are required | import-product-file | Stale | Only the BaseItemCode column refuses the file (`product_importer.rb:15`). TradeNameCode, CollectionCodes and CategoryCodes columns refuse it only under strict validation (on by default, `PIL/validators.rb:10-25`; `ORG:961`); blank codes are warnings. The rest are optional | S6, S10 |
| B7 | Lengths: BaseItemCode 20, LongDesc 50, MediumDesc 25, ShortDesc 15; longer gives a warning | import-product-file | Stale | Cut and warned at 40 / 255 / 255 / 255 (`app/models/product.rb:24-40`; `PIL/transforms.rb:159-163`). Materials, Features, Dimensions at 50 hold | S6 |
| B8 | Price_<code> columns must be defined as price levels first | import-product-file, price-levels | Verified (trap) | An unknown code's column is dropped with no line (`PIL/builders.rb:19-27`) | S1, S2 |
| B9 | Custom fields must be defined in Admin before import | custom-product-fields, custom-inventory-fields, custom-customer-fields | Verified | An unknown header is one warning and the column is skipped (`IMP:128-131`); a defined field missing from the file is a warning (`PIL/validators.rb:41-47`) | S1, S6 |
| B10 | UPC: 11 digits gets a check digit, 12 is validated, must be unique or an import error results | import-product-file | Stale | Bad check digit is an error, other lengths and blanks are warnings (blank warns on every row unless `disable_upc_validation`); **no uniqueness check** (`PIL/validators.rb:249-279`) | S1, S6 |
| B11 | Room shots with an undefined SuiteGroup are rejected | import-product-file | Verified | `:error`, row skipped (`PIL/validators.rb:229-234`) | S1 |
| B12 | RelatedItems codes must be in the product file | import-product-file, related-items | Verified | Code in the file or already active; otherwise a warning and the code is dropped (`PIL/transforms.rb:16-30`) | S5 |
| B13 | Up to six pictures per product, twelve if enabled | import-product-photo, understanding-image-errors… | Verified | `PIL/transforms.rb:111-121`; `ORG:941` | S5 |
| B14 | Invalid picture names are those with `/`, `(`, `)` or only spaces | understanding-image-errors… | Verified | `app/models/product.rb:73`; warning and skipped (`PIL/transforms.rb:90-100`) | S5 |
| B15 | Use a lower-case `.jpg` extension in ImageFileName | import-product-file, import-product-photo | Verified (stricter than code) | Any extension in ImageFileName is rewritten to `.jpg` (`app/models/images.rb:190-194`; `PIL/transforms.rb:102-109`) | S5 |
| B16 | Picture names are case-sensitive ("ABC123.jpg" is not "abc123.jpg") | understanding-image-errors… | Stale | Matching ignores case, both for `image_exists` and the Missing Images report (`app/models/images.rb:49-59`; `app/models/updates_product_image_attributes.rb:27, 40, 47`) | S5 |
| B17 | Multi-file: products.csv plus products_1.csv… and a sentinel.csv; primary holds BaseItemCode and the taxonomy codes | multi-file-product-update, import-product-file | Verified | `products_1` to `products_99` (`ORG:1278-1280`); only files older than `sentinel.csv` count (`OI:1374-1392, 1426-1438`); joined on BaseItemCode (`OI:1395-1409`) | S3, DM type |
| B18 | Multi-file must be enabled by SuperCat | multi-file-product-update | Verified | `organization.is_multifile?` (`OI:1375`). On such an org a products.csv with no sentinel never loads and logs nothing (`OI:1380-1386`) | S3 |
| B19 | Auto-Create makes trade names, collections and categories from names | import-product-file | Verified | Org import method (`PIL/validators.rb:27-39`; `PIL/transforms.rb:41-62`); unused ones are deleted after each load (`PIL/helpers.rb:72-76`) | S2 |
| B20 | Rows with an undefined category sit in error | hideable-products, groups-categories | Verified | `:error` per invalid category or collection code (`PIL/validators.rb:81-95, 111-121`) | S1 |
| B21 | DiscountPriceLevelCode must be a valid price level | discount-market-promo-price-levels | Verified | `:error` (`PIL/validators.rb:127-132`) | S1 |
| B22 | A product supplement file exists ("contact SuperCat") | import-product-supplement | Verified | `productsupplement.csv` in `/data` (`ORG:553-555`), loaded after products (`OI:1734`); not on the Admin list | DM type |
| B23 | Customers: BillToCode, BillToName, addresses, TerritoryCodes, DefaultPriceCode, ShipTo address, city, state, post code are required; rows missing them are not imported | import-customers | Stale | A missing **column** among BillToAddress1, City, PostCode, State, BillToCode, DefaultPriceCode, BillToName, ShipToAddress1, ShipToCity refuses the whole file (`CI:36-42`; `app/models/importer/shipping_location_importer.rb:43-44`). TerritoryCodes, ShipToState and ShipToPostCode are not required | S6, S10 |
| B24 | First row of each customer carries bill-to and ship-to; extra ship-tos follow | import-customers | Verified | A customer left with no ship-to is dropped with "does not have at least 1 shipping location - failed to import" (`CI:295-306`) | S1, S2 |
| B25 | Customers must be sorted by BillToCode, same code together | import-customers | Verified | A repeated code that is not adjacent starts a second customer and fails uniqueness (`CI:65-69`; `app/models/customer.rb:66`) | S6 |
| B26 | DefaultPriceCode must be a valid price level | import-customers | Verified | `:error`, row refused (`CI:99-106`) | S1 |
| B27 | BillToCode up to 15 characters | import-customers | Verified (warning) | Over 15 is a warning, row kept (`CI:367`) | S1 |
| B28 | "Enable country validation" requires ISO-3166 codes; state and post code checked only for US | import-customers, company-settings | Verified | `app/models/customer.rb:58-66, 461-480`; default off (`ORG:948`) | S1 |
| B29 | MappedBillToCode promotes an iPad-created customer to the official one | import-customers, managing-rep-created-customers… | Verified (server half) | A customer mapping is rebuilt after every customers load (`CI:178`); the iPad merge itself is Not placed | S7 |
| B30 | TradenameCodes on a customer must be valid | import-customers | Verified (warning) | Invalid codes are warnings, only when trade name filters are on (`CI:308-327`) | S1 |
| B31 | Inventory BaseItemCode must match products.csv | import-inventory-file | Verified (softer) | Unknown item: "Product not found, record ignored." is a **warning and the row is saved** (`app/services/importer/inventory_importer.rb:112-117`) | S1 |
| B32 | Inventory QtyAvailable is required | import-inventory-file | Stale | Only BaseItemCode is required (`inventory_importer.rb:7`) | S6 |
| B33 | Inventory DistributionCenter: "do not use" | import-inventory-file | Verified (trap) | A value that names no distribution center is an `:error`, row refused (`inventory_importer.rb:67-78`) | S1, S6 |
| B34 | Contract prices: contract_prices.csv with BaseItemCode, BillToCode, ContractPrice | import-contract-prices | Verified | `app/services/importer/contract_price_importer.rb:12-14`; full replace (3b499ac27); Admin upload only with contract pricing on (`TC:382-383`) | DM replace |
| B35 | stories.csv publishes long descriptions | import-product-stories | Verified | Also `stories.txt` (`OI:1223-1242`); required header BaseItemCode, ProductStory (`IMP:229-236`) | DM type |
| B36 | options.csv: only Code and Name required | product-options | Verified | `app/services/importer/option_importer.rb:8-9` | S6 |
| B37 | Options are kept in Admin **or** by file, not both | product-options | Verified (trap) | An options load deletes every option (`ARI:196-198`) and empties every option group's option list (`option_importer.rb:48-51`) until option_groups.csv is loaded again | S2 |
| B38 | Option picture name is the option code + `.jpg` unless ImageName says otherwise | import-option-photo, product-options | Verified | `app/models/option.rb:108-110` | S5 |
| B39 | option_groups.csv: Code, Name, Options required | product-options | Verified | `app/models/importer/option_group_importer.rb:30-32`; deletes all groups first (line 11) | S2, DM replace |
| B40 | matrix_options.csv needs a record per priced combination and an OptionGroup# per OptionSet# | import-matrix-options | Verified (warnings only) | Required columns BaseItemCode, NetPrice (`app/models/importer/matrix_options_importer.rb:81-83`); missing combinations, unknown products and undefined groups are warnings (lines 143-224); full replace (`IS:54-68`) | S1, S2 |
| B41 | kit_items.csv: ParentBaseItemCode, BaseItemCode, ItemGroupCode | kitting-help | Verified | `app/models/importer/kit_item_importer.rb:15-17`; full replace (line 29) | DM replace |
| B42 | A kit's BaseItemCode must exist in the products file | kitting-help | Stale (not enforced) | No check: the row is stored as given (`kit_item_importer.rb:44-56`) | S5 |
| B43 | Riser prices: OptionGroupCodes1 is "currently required" | grade-jump-riser-pricing | Stale | Only BaseItemCode is required (`app/models/importer/riser_prices_importer.rb:83-84`) | S6 |
| B44 | taxonomies.csv: Type, Code, Name; ParentCode for collections and categories | import-tradenames-collections… | Verified | `app/models/importer/taxonomy_importer.rb:121-125`; a full replace of every trade name, collection, group and category, with admin-only flags restored for codes still present (lines 21-41, 96-101) | S2, DM replace |
| B45 | Groups, categories, trade names, collections must be set up before the product file | groups-categories, tradenames-collections | Verified | Unknown codes are row errors (`PIL/validators.rb:81-121`) | S6 |
| B46 | sales_data.csv: BillToCode and BaseItemCode required | sales-data-setup | Verified | Missing column is fatal (`app/models/importer/sales_data_importer.rb:19-20, 37-42`) | S6 |
| B47 | One of QuantityInvoiced or QtyOnOrder per row | sales-data-setup | Verified | `:error` (`sales_data_importer.rb:185-188`) | S1 |
| B48 | Items and customers not in products or customers "should not be included" | sales-data-setup, sales-data-setup-1 | Verified (stronger) | Such rows are **refused with an error** ("does not match an active product", "BillToCode … is invalid"), so the file goes `.failed` (`sales_data_importer.rb:193-224`) | S1 |
| B49 | `:PARAMS,"description=…"` first line sets the title | sales-data-setup | Verified | `sales_data_importer.rb:6-7, 155-175`; `UT:190-201` | — |
| B50 | sales_data_sentinel.csv makes SuperCat build sales_data.csv from portal data; 24 months by default, months settable | sales-data-setup, sales-portal-file-specifications | Verified | `OI:1254-1297`; `app/models/generate_sales_data.rb:175-180` (key `months_ago`) | DM mover, DM type |
| B51 | Sales data is a rolling period | sales-data-setup | Verified | Full replace of the org's sales data (`sales_data_importer.rb:110-112`) | DM replace |
| B52 | Portal files order_data.csv, invoice_data.csv (case sensitive) | sales-portal-file-specifications | Verified | `ORG:573-595`; split header/item files also accepted (`OI:1743-1747`) | DM type |
| B53 | LastModifiedAt limits each import to newer records | sales-portal-file-specifications | Stale | The column maps to nothing and is ignored (`app/models/importer/portal_order_importer.rb:65`; `portal_invoice_importer.rb:62`) | S2 |
| B54 | Records dated before the file's earliest date are deleted | sales-portal-file-specifications | Stale | The org's whole order (or invoice) set is replaced; with `enable_portal_delta_imports` (default off, `ORG:942`) only the numbers in the file (`IS:54-68`) | S2, DM replace |
| B55 | Portal order header fields Status, OrderOrigin, CustomerPONumber, CustomerBillToNumber, CustomerBillToName, TotalAmount, Complete are required | sales-portal-file-specifications | Stale | Only OrderNumber and OrderDate refuse the file; Complete, CustomerBillToNumber, TotalAmount, ItemNumber, UnitPrice, quantities are warnings; Status, OrderOrigin, PO, BillToName information (`portal_order_importer.rb:152-166`) | S6 |
| B56 | An order's rows come together, header on the first | sales-portal-file-specifications | Verified | A file not sorted by OrderNumber is fatal (`portal_order_importer.rb:192-206`) | S6 |
| B57 | territories.csv: Code and Name required | territory-file | Verified | `app/models/importer/territory_importer.rb:15-16`; full replace (line 21) | DM replace |
| B58 | sales_quotas.csv: TerritoryCode, BeginDate, Amount; date set to the 1st; one per territory per month | sales-quota-setup-2 | Verified | `app/services/importer/sales_quota_importer.rb:6-8`; `app/models/sales_quota.rb:9, 15` | S6 |
| B59 | "BeginDate has already been taken": update the existing quota or use another date | sales-quota-setup-2 | Stale | Every sales_quotas.csv deletes all quotas first (`ARI:196-198`); the error means the same territory and month appear twice **in the file** | S2 |
| B60 | Quota territory codes must match existing territories | sales-quota-setup-2 | Stale (not enforced) | No such check (`sales_quota_importer.rb:5-9`) | S6 |
| B61 | invoice_tracking_data.csv: InvoiceNumber and Number required, Carrier optional | shipment-tracking-setup | Verified | `app/models/importer/portal_invoice_tracking_record_importer.rb:17-19`; full replace (lines 23-25) | DM type, DM replace |
| B62 | Supported carrier codes (fdx, ups, usps, aact, abfs, avrt, cnwy, mmtl, exla, odfl, rlca, saia, sefl, yfsy) | shipment-tracking-setup | Verified | `app/models/tracking.rb:17-45` (plus aliases) | — |
| B63 | Portal and territory changes show after the hourly warehouse update | sales-portal-data-verification, territory-file | Not placed | Warehouse timing lives outside the repo | DM schedule |
| B64 | Orders, invoices and sales data warehouse-generated files take ~1.5 hours | sales-data-setup | Not placed | Same | DM schedule |
| B65 | Upload no more than 500 pictures at a time; source under 15 MB | import-product-photo | Not placed | No such limit in the importer; processed pictures are capped at 4 MB (`app/models/images.rb:225`) | S5 |
| B66 | Contract price "displays in blue" and overrides the level | import-contract-prices | Not placed | iPad behaviour | — |
| B67 | Inventory custom field dates take MM/DD/YYYY, YYYY/MM/DD, MM-DD-YYYY, YYYY-MM-DD | custom-inventory-fields | Verified | Date fields parse with `Utility.parse_date` (`IMP:48-51`) | S6 |
| B68 | Customer custom fields hold for the bill-to row only | custom-customer-fields | Verified | Custom values are set only when a new customer starts (`CI:113-121`) | S6 |
| B69 | Boolean fields take T/t/1 and F/f/0/blank | import-product-file, import-customers | Verified (wider) | Y/y and N/n too; anything else is a parse error on that field (`IMP:40-45`) | S6 |
| B70 | Hideable changes don't apply to rows in error | hideable-products | Verified | An `:error` row is skipped (`ARI:103-120`, 3b499ac27) | S1 |
| B71 | The importer accepts an Admin upload whatever its file name | kitting-help | Verified | The Admin upload saves under the chosen type's fixed name (`TC:436-440`) | DM mover |
| B73 | Products appear in file order | import-product-file | Not placed | iPad behaviour | — |
| B74 | Require Photos sends only products with pictures | company-settings | Verified | Products sync only where `image_exists` is true (`app/services/products/get_for_organization.rb:16-20`) | S5 |
| B75 | Image limit message "6 image limit exceeded…" | understanding-image-errors… | Verified | `PIL/transforms.rb:116-117` | S5 |
| B76 | Colour-space warning "not in the sRGB colorspace" | understanding-image-errors… | Verified | `OI:1046-1050` | S5 |
| B77 | A picture that fails to process is renamed `.failed` | understanding-image-errors… | Verified | `OI:1712, 1723` | S5 |
| B78 | Market commitments need a MarketCode column on products | commitments, import-product-file | Verified | Field `marketcode` (`app/services/importer/product_importer.rb:18`) | — |


## C. Admin Console settings that change imports or exports

| # | Claim (KB) | Slug | Status | Code | Feeds |
|---|---|---|---|---|---|
| C1 | Error email recipients get error emails, for example failed imports | company-settings | Verified | Org property (`ORG:173`); used for imports (`IMP:279-285`) **and** order export failures (`OE:124-128`) | S1, S4 |
| C2 | Order Email Recipient is copied on the iPad's draft email | company-settings, order-email-template | Not placed | Built on the iPad | S4 |
| C3 | Backup Order Email Recipient gets a copy as soon as the server receives the order | company-settings, order-email-template | Verified | `OC:48, 331-342` | S4 |
| C4 | Required order header fields are enforced at submit in eCat and eCat Online | required-order-header-fields | Not placed (server checks order type only) | The server refuses a blank order type only when `require_order_type_on_submission` is on (`OC:262-266`) | S4 |
| C5 | A custom order header field's Key is what the export carries | custom-order-header-fields | Verified | `additional_fields` in the JSON (`app/services/order_exporting/std_json.rb:113, 169`) | S4 |
| C6 | User group "send/don't send user's orders to server" | user-groups | Verified | The server refuses with "User is not allowed to send orders" (`OC:44-51, 70-72`) | S4 |
| C7 | Enable country validation | company-settings | Verified | See B28 | S1 |
| C8 | Twelve pictures per product for a fee | import-product-photo | Verified | `enable_twelve_product_images` (`ORG:941`) | S5 |
| C9 | Multi-file product import is a SuperCat switch | multi-file-product-update | Verified | See B18 | S3 |
| C10 | Market code set in Company Settings | commitments | Not placed | Setting location not traced | — |
| C11 | Price level type, code, factor; codes referenced by the customer file | price-levels | Verified | DefaultPriceCode must be a level (`app/models/customer.rb:73-80`) | S1 |
| C12 | Require Photos | company-settings | Verified | See B74 | S5 |

## D. How orders get out

| # | Claim (KB) | Slug | Status | Code | Feeds |
|---|---|---|---|---|---|
| D1 | The export method is set in Company Settings: Default (none), Push or Pull | why-are-my-orders-red | Verified | Types: Pull, StdJSONv2 (labelled "preferred"), StdJSON, and eight custom exporters for particular ERPs or clients (`OE:2-12, 92-106`). No type means nothing is exported (`OE:131-133`; `app/models/order_builder.rb:25`) | DM out, S4 |
| D2 | Push: the server POSTs the order to the configured endpoint when it is submitted | json-order-export-push | Verified | Queued on receipt (`OC:120-124`; `OE:14-22`) | S4 |
| D3 | Push uses HTTP Basic if a user and password are set | json-order-export-push | Not placed | The POST goes to `stdjson_export_url` with no separate credentials (`std_json.rb:41-56`) | — |
| D4 | A 200 OK marks the order exported | json-order-export-push | Verified | Any 2xx (`std_json.rb:52-54`; `OE:44-49`) | S4 |
| D5 | On a failure "the server will immediately retry" | json-order-export-push, why-are-my-orders-red | Stale | One try per submit or per Re-send. A failure adds one to `num_failures` and stores the error (`OE:30-52`); nothing retries on its own (`OE:67-86` has no caller) | S4 |
| D6 | After 3 failed attempts the error recipients are emailed with the order number and a link | json-order-export-push, why-are-my-orders-red | Verified | From the third failure on, every failed try emails each error recipient (`OE:50, 124-128`; `app/models/order.rb:46`) | S4 |
| D7 | A resubmitted order gets `-1`, `-2`; same `uuid`, higher `id` | json-order-export-push, batch-order-transfer-api | Not placed (numbering) | The number is made on the iPad. The server suppresses or holds replays of an already-received `uuid` (`OC:96-119, 253-260`) | S4 |
| D8 | One order's JSON: `/<org>/ext/v2/orders/<id>.json` | json-order-export-push, batch-order-transfer-api | Verified | `config/routes.rb:786`; `EXT:34-48` | — |
| D9 | Pull: GET with admin credentials returns orders not yet marked received | batch-order-transfer-api | Verified | `config/routes.rb:784-785`; `EXT:1-31, 93-110` (admin required, line 6) | S4, DM out |
| D10 | Pull sends ALL orders not flagged received | batch-order-transfer-api | Stale | At most **100 per call, oldest first** (`app/models/order.rb:47, 86`); v2 sends only submitted orders, and only Confirmed ones when the org's skip setting is on or `confirmed_only=true` (`EXT:93-110`) | S4 |
| D11 | POST the order numbers to mark them received; one result per number | batch-order-transfer-api | Verified | Marks every order with that number exported and writes an audit log entry `mark_orders_sent` (`EXT:56-82`) | S4 |
| D12 | Every response has status, error, data | batch-order-transfer-api | Verified | `EXT:28-31, 107-110` | — |
| D13 | Order Download API: `/<org>/orders.json`, export_format, submit_from/to, receipt_from/to, single_document | order-download-api | Verified | `app/controllers/orders_controller.rb:28-47, 540, 550-561`; `from_date` is accepted for `submit_from`; only active (not cart) orders; it never marks an order exported | S4, DM out |
| D14 | StdJSONv2 adds `custom_fields` per item and `local_customer_code` | order-download-api, json-order-fields | Verified | `app/services/order_exporting/std_jsonv2.rb:24, 88` | S7 |
| D15 | JSON fields include order_number, uuid, total_cents, customer_number, additional_fields | json-order-fields | Verified | `std_json.rb:113, 126, 138, 163, 165` | S7 |
| D16 | Red means not yet exported; orgs with Default export never show red | why-are-my-orders-red | Not placed (colour) | "Exported? Yes/No" and the Re-send button read `is_exported`/`allow_export?` (`app/views/orders/edit.html.erb:13, 54`; `app/models/order.rb:356-358`) | S4 |
| D17 | "Re-send Order" re-exports through the API | why-are-my-orders-red | Verified (trap) | Sets `is_exported` false and queues the export (`app/controllers/orders_controller.rb:221-236`). On a Pull org it only makes the order pullable again (`app/services/order_exporting/pull.rb:3-13`); a held order or a non-Confirmed order under the skip setting is silently not sent (`OE:110-114`) | S4 |
| D18 | Pulled orders turn blue once marked received | why-are-my-orders-red | Verified | `EXT:73` | S4 |
| D19 | Shipment tracking comes back in invoice_data.csv or invoice_tracking_data.csv | shipment-tracking-setup | Verified | See B61, B62 | DM type |

## E. Reports that already exist

| # | Claim (KB) | Slug | Status | Code | Feeds |
|---|---|---|---|---|---|
| E1 | Import Status Report lists every load; fatal, error, warning tiers | import-status-report | Verified | `import_events`; severities `IMP:31-37` | S1 |
| E2 | Fatal: file rejected, nothing updated | import-status-report | Verified | Rolled back (`ARI:74-77`; `CI:169-170`) | S1 |
| E3 | Missing Images: "product record doesn't specify an image file name" and "missing image: <file>"; primary-only version | missing-images-report, understanding-image-errors… | Verified | `app/models/images.rb:46-64` | S5 |
| E4 | Orphan Images: uploaded files no active product references; Purge deletes them | orphan-images-report | Verified | `app/models/images.rb:34-44`; `TC:190-204` | S5 |
| E5 | Order list download as CSV, with submit and receipt times | about-order-page | Verified | `app/controllers/orders_controller.rb:240-258` | S4 |
| E6 | Usage reports list logins per user and device | detailed-usage-report, summary-usage-report, inactive-users-report | Verified | `TC:206-278` (user usage, summary, inactive) | — |

## Code facts the knowledge base doesn't state

These are not KB claims, so they are not counted above; each is cited at `9a42cee9c`.

| Fact | Code | Feeds |
|---|---|---|
| Within one run the types load in a fixed order: options, option groups, products, inventory, stories, supplements, kit items, matrix, risers, taxonomies, customers, contract prices, sales data, payment information, portal orders, portal invoices, invoice tracking, territories, sales quotas, pictures, option pictures | `OI:1727-1752` | S1, S6 |
| `enable_ftp_import` off stops every data load for the org, with no log row | `OI:106`; `ORG:914` | S3 |
| SuperCat's own pull jobs (per-client catalog, customer, inventory and sales importers) write standard CSVs into the same drop, so their loads look exactly like a client's FTP drop in the log | `app/services/importer/ftp_dropbox_uploader.rb:1-12, 37-50` | DM mover |
| One kind of inventory arrives by email: the attachment is written to the drop as a standard file, with its own inbound-email status row; it needs `inbound_inventory_enabled` | `app/services/inbound_emails/inventory/processor.rb:28-37, 57-60` | DM mover, S3 |
| The ERP portal-data pull writes `order_data.csv`, `invoice_data.csv`, `invoice_tracking_data.csv` into the drop | `app/models/importer/netsuite/queued_csv_import.rb:7, 15-18` | DM mover |
| No schedule for any of these jobs is in the repo | `app/models/cron_task.rb`; per-integration `cron.rb` files state none | DM schedule |
| An Admin upload or API upload is copied to the org's sandbox twin when one is set up | `TC:458-461` | — |
| An order that fails the replay check is held (`to_export` false): push and Re-send skip it, **pull still sends it** (pull reads `is_exported` only) | `OC:119, 253-260`; `app/models/order.rb:86` | S4 |
| The server refuses an order whose PO number was already used for that customer, in orders, portal orders or portal invoices | `app/models/order.rb:1042-1056`; `OC:324-326` | S4 |
| A row with a single field is skipped silently in the active-record importers | `ARI:65` | S1 |
