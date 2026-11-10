"""What loaded: the counts behind confirm-once (main track step 5; plan/LOCKED.md item 39; plan/tasks/READABLE_FINDINGS.md
section 2). Declared at Stop 1, not run. Each passes rules/read_guard.py and has a line in rules/test_read_guard.py
READS; the results will be saved privately with their receipts, never in this repo.

A turned-away row for something outside the client's catalog isn't a problem on its own (LOCKED 39). The check then
watches what loaded, so it needs one count per file type that has such a pattern. The log can't give it: no row count
is logged (IMPORT_BEHAVIOR.md, "No row count is logged").

- INVENTORY_LOADED_SQL: active products, how many of them have at least one inventory row, and how many inventory rows
  match an active product. "Product not found, record ignored." is only a warning, so that row is saved anyway
  (services/importer/inventory_importer.rb:113-118; active_record_importer.rb:110-119 at supercat_server 9a42cee9c); it
  just matches no active product, so counting rows alone would count it as loaded. Active is `deleted is not true`
  (models/product.rb:118), the same test the importer uses. Products first, so a product with no stock row counts.
- SALES_LOADED_SQL: sales lines that loaded, the customers and items they cover, and the org's customers. Sales data
  is replaced whole on every load (models/importer/sales_data_importer.rb:110-117), so the table holds the latest
  load. Two CTEs, each one org, each one row, no scalar subquery (the MCP validator refused one in step 4's census v1).
"""

from __future__ import annotations

INVENTORY_LOADED_SQL = """
SELECT count(DISTINCT p.id) AS active_products,
       count(DISTINCT CASE WHEN i.id IS NOT NULL THEN p.id END) AS active_products_with_stock_row,
       count(i.id) AS stock_rows_matching_active_product,
       max(i.updated_at) AS latest_stock_row_at
FROM products p
LEFT JOIN inventories i ON i.base_item_code = p.item_number AND i.organization_id = :org_id
WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE
LIMIT 1
"""

SALES_LOADED_SQL = """
WITH s AS (SELECT count(*) AS sales_rows, count(DISTINCT sd.bill_to_code) AS customers_with_sales,
                  count(DISTINCT sd.base_item_code) AS items_with_sales
           FROM sales_data sd WHERE sd.organization_id = :org_id LIMIT 1),
c AS (SELECT count(*) AS customers FROM customers cu WHERE cu.organization_id = :org_id LIMIT 1)
SELECT s.sales_rows, s.customers_with_sales, s.items_with_sales, c.customers
FROM s CROSS JOIN c
LIMIT 1
"""
