"""The import account's small read batch (Kylor's yes, 2026-11-13; plan/tasks/IMPORT_ACCOUNT.md, the orchestrator's
rulings at Stop 2, item 3). Eight reads, each one org, through rules/read_guard.py:

- product_names (L1, L4, L5, L6): item number and short and long description for the items a page names, so a row
  says the product by name (LOCKED 49(d)). An item that isn't a product in eCat returns no row: its name would come
  only from the client's own file, and the page says so.
- unsaved_orders (L2, L3, L6): each order sent from an iPad in the period that has no saved order, with the iPad's own
  copy (the latest submitted draft): number, type, customer, customer number, rep, total, items, when it was last sent.
  The CTEs are bc_do_06_sent_not_stored.LIVE_SQL's, word for word, so the orders are exactly the ones OT6 counted.
- ledger_text for L2: the import messages read that failed on 2026-11-11 (Connection closed), re-read with the same
  window end and the same 4,000-event cap (rules/rerun_reads.py).


The v0.6 batch (Kylor's yes to exactly these 7, 2026-11-17; plan/LOCKED.md item 52; plan/tasks/IMPORT_ACCOUNT.md, last
section), `--batch v06`:

- order_fields for L2: the order custom fields (key, label, required, type) and the user groups each is assigned to,
  with each group's iPad logins since the period began (a group whose users log in on an iPad is a rep group).
- follows_products for each of the six: the products added or changed since a follows-products file's last update,
  up to the saved reads' last day, that lack a story, a main picture, a stock row or a price. The products table has
  no "added on" column (db/structure.sql at supercat_server d7ba05930): the read uses last_modified_at, which the
  products import sets on a new or changed product (product_importer_lib/callbacks.rb:58) and the stories import sets
  when a story changes (models/importer.rb:366-368), and an id test that proves a product older than the file's last
  update is not new (a product with a lower id than one last changed before that day existed before it). Each file's
  day comes from its load history in the saved reads (import_account.follow_days()).

    python3 -I agents/data_ops/rules/import_account_reads.py --bind-dir DIR    # writes bound_<read>_<org>.sql
    python3 -I agents/data_ops/rules/import_account_reads.py --bind-dir DIR --batch v06

It runs no read. The bound reads go through the Postgres MCP by hand, one at a time, SELECT only, and are saved as
<read>_<org id>.json with the receipt on top, in the private folder raw/live_2026-11-11/import_account/.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bc_do_06_sent_not_stored as ot6  # noqa: E402
import load_ledger  # noqa: E402
import read_guard  # noqa: E402

AS_OF = "2026-11-11"  # the six's saved reads (history); live reads end at the build day (LOCKED 56(b))
SAVED_WINDOW = ("2026-10-12", "2026-11-12")  # the rerun's ot6_sent window, as the saved reads ran it
PERIOD_DAYS = 30


def window(build_day: str | None = None) -> tuple[str, str]:
    """The read window: the thirty days through the build day (LOCKED 56(b): never a fixed window). The end is the day
    after the build day, exclusive, so the build day's loads are in."""
    from datetime import date as _date, timedelta as _td

    end = _date.fromisoformat(build_day) if build_day else _date.today()
    return str(end - _td(days=PERIOD_DAYS)), str(end + _td(days=1))


WINDOW = window()  # computed at import: the build day is today
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76,
        "L7": 120, "L8": 164, "L9": 121, "L10": 171, "L11": 149, "L12": 152, "L13": 165, "L14": 166}
# Kylor's eight (2026-11-19; plan/tasks/IMPORT_ACCOUNT.md, "The eight new clients, as drafts"; his list is his yes on
# their page reads): one folder, raw/live_2026-11-19/eight/, with the base reads (rules/rerun_reads.py --batch eight).
EIGHT = ("L7", "L8", "L9", "L10", "L11", "L12", "L13", "L14")
AS_OF_EIGHT = "2026-11-19"
WINDOW_EIGHT = ("2026-10-20", "2026-11-20")  # the eight's ot6_sent window
# subscriptions for all eight; unsaved orders where the client's ot6_sent read found an order the iPad sent with
# nothing saved; product names for the items a row would name (from the saved import messages and orders); follows
# products once the context record says which files follow products. Each list is set as the client's reads come in.
PLAN_EIGHT = {"subscriptions": list(EIGHT), "unsaved_orders": ["L7"],
              # Builder B (the rulings on Builder A's stop, 7): the items each draft page names, from its build on the
              # saved reads (a private list per client, raw/live_2026-11-19/eight/items/)
              "product_names": ["L7", "L8", "L9", "L10", "L11", "L12", "L13"],
              "follows_products": ["L7", "L8", "L9", "L10", "L11", "L12", "L13"]}
# off the eight's list, with why: unsaved orders where the client's ot6_sent read found none open (L8 to L14);
# follows products for L14 (no file of its follows products); product names for all eight: not run within Builder A's
# budget (the follows-products read carries the names of the products it lists; a row naming another item says it
# has no name, LOCKED 49(d))
OFF_EIGHT = {"unsaved_orders": {c: "ot6_sent: no order sent from an iPad was left unsaved" for c in EIGHT if c != "L7"},
             "follows_products": {"L14": "no file of L14's follows products (its data_in lines)"},
             "product_names": {"L14": "its draft page names no product"}}

PRODUCT_NAMES_SQL = """
SELECT p.item_number, p.short_description, p.long_description, p.deleted
FROM products p
WHERE p.organization_id = :org_id AND p.item_number = ANY(:items)
LIMIT 200
"""

# 12-03 self-review (rule 8): of the products a pictures row names, the ones that have a picture now or were deleted
# since the build's read; the build drops them (L9's 20 got pictures the day after its Dec 2 read)
PICTURES_NOW_SQL = """
SELECT p.item_number, p.image_exists, p.deleted
FROM products p
WHERE p.organization_id = :org_id AND p.item_number = ANY(:items) AND (p.image_exists IS TRUE OR p.deleted IS TRUE)
LIMIT 5000
"""

UNSAVED_ORDERS_SQL = ot6.LIVE_SQL.split("SELECT count(*) AS orders_sent")[0] + """
SELECT j.onum AS number, j.last_sent, j.total AS sent_total,
       d.content->>'orderType' AS type, d.content->>'billToAddressCompanyName' AS customer,
       d.content->>'customerNum' AS customer_num, d.content->>'repFirstName' AS rep_first,
       d.content->>'repLastName' AS rep_last,
       json_array_length(COALESCE(d.content->'orderItems', '[]'::json)) AS items
FROM j
LEFT JOIN shared_order_drafts d ON d.organization_id = :org_id AND d.uuid = j.uuid AND d.latest_draft_id IS NULL
WHERE NOT j.stored AND NOT j.later AND j.stored_total IS NULL
ORDER BY j.last_sent LIMIT 50
"""

ORDER_FIELDS_SQL = """
SELECT 'field' AS kind, f.id AS id, f.key AS a, f.label AS b, f.required::text AS c, f.field_type AS d
FROM order_custom_fields f
WHERE f.organization_id = :org_id
UNION ALL
SELECT 'group', t.id, t.name, t.allow_ipad_logins::text, count(u.id)::text,
       count(CASE WHEN u.last_ipad_login_at >= :from THEN 1 END)::text
FROM user_types t
LEFT JOIN org_users u ON u.organization_id = :org_id AND u.user_type_id = t.id AND u.disabled IS NOT TRUE
WHERE t.organization_id = :org_id
GROUP BY t.id, t.name, t.allow_ipad_logins
UNION ALL
SELECT 'assigned', j.order_custom_field_id, j.user_type_id::text, NULL, NULL, NULL
FROM order_custom_fields_user_types j
WHERE j.order_custom_field_id IN (SELECT id FROM order_custom_fields WHERE organization_id = :org_id)
LIMIT 2000
"""

# The counts (one row, k), then up to 500 products (12 until 12-03: Details listed 11 of L4's 156), lowest id first, that may be new since a file's last update and lack
# what that file brings, for the files this client has (:show); one row comes back even when there is no such product
# (LEFT JOIN g), and nothing is counted from the cut list. story_day etc. are days (YYYY-MM-DD). L3's read ran on the
# first shape of this read (40 rows, the counts on every row, all four kinds listed); its saved file holds that SQL.
FOLLOWS_PRODUCTS_SQL = """
WITH m AS (
  SELECT count(*) AS active_products,
         max(CASE WHEN a.last_modified_at IS NULL OR a.last_modified_at < :story_day THEN a.id END) AS m_story,
         max(CASE WHEN a.last_modified_at IS NULL OR a.last_modified_at < :picture_day THEN a.id END) AS m_picture,
         max(CASE WHEN a.last_modified_at IS NULL OR a.last_modified_at < :stock_day THEN a.id END) AS m_stock,
         max(CASE WHEN a.last_modified_at IS NULL OR a.last_modified_at < :price_day THEN a.id END) AS m_price
  FROM products a
  WHERE a.organization_id = :org_id AND a.deleted IS NOT TRUE
  LIMIT 1),
s AS (SELECT i.base_item_code FROM inventories i WHERE i.organization_id = :org_id GROUP BY i.base_item_code),
c AS (
  SELECT p.id, p.item_number, p.long_description, p.short_description, p.last_modified_at,
         (coalesce(p.story, '') = '') AS no_story, (p.image_exists IS NOT TRUE) AS no_picture,
         (s.base_item_code IS NULL) AS no_stock,
         (coalesce(p.prices_json, '') IN ('', '{}', 'null')) AS no_price
  FROM products p
  LEFT JOIN s ON s.base_item_code = p.item_number
  WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE
    AND p.last_modified_at >= :from AND p.last_modified_at < :to
  LIMIT 50000),
g AS (
  SELECT c.id, c.item_number, c.long_description, c.short_description, c.last_modified_at,
         (c.no_story AND c.last_modified_at >= :story_day AND c.id > coalesce(m.m_story, 0)) AS story_gap,
         (c.no_picture AND c.last_modified_at >= :picture_day AND c.id > coalesce(m.m_picture, 0)) AS picture_gap,
         (c.no_stock AND c.last_modified_at >= :stock_day AND c.id > coalesce(m.m_stock, 0)) AS stock_gap,
         (c.no_price AND c.last_modified_at >= :price_day AND c.id > coalesce(m.m_price, 0)) AS price_gap
  FROM c CROSS JOIN m),
k AS (
  SELECT count(CASE WHEN g.story_gap THEN 1 END) AS story_gaps,
         count(CASE WHEN g.picture_gap THEN 1 END) AS picture_gaps,
         count(CASE WHEN g.stock_gap THEN 1 END) AS stock_gaps,
         count(CASE WHEN g.price_gap THEN 1 END) AS price_gaps
  FROM g
  LIMIT 1)
SELECT m.active_products, k.story_gaps, k.picture_gaps, k.stock_gaps, k.price_gaps,
       g.item_number, coalesce(nullif(g.long_description, ''), g.short_description) AS name,
       g.last_modified_at::date AS changed_on, g.story_gap, g.picture_gap, g.stock_gap, g.price_gap
FROM m CROSS JOIN k
LEFT JOIN g ON ('story' = ANY(:show) AND g.story_gap) OR ('picture' = ANY(:show) AND g.picture_gap)
            OR ('stock' = ANY(:show) AND g.stock_gap) OR ('price' = ANY(:show) AND g.price_gap)
ORDER BY g.id
LIMIT 500
"""

# v0.7 (Kylor's yes, 2026-11-18; L1 for the sample, then L2 to L6): the client's subscriptions by plan name, so the page lists
# no file for a product the client doesn't have. No prices and no payment ids are read.
SUBSCRIPTIONS_SQL = """
SELECT s.status, s.start_date, s.end_date, p.name AS plan, p.description AS plan_description, p.active AS plan_active
FROM subscriptions s
JOIN subscription_plans p ON p.id = s.subscription_plan_id
WHERE s.organization_id = :org_id
  AND p.id IN (SELECT subscription_plan_id FROM subscriptions WHERE organization_id = :org_id)
ORDER BY s.start_date
LIMIT 50
"""

# ------------------------------------------------------------------ live at build time (LOCKED 56(b); PLUMBING.md, B)
# Four small reads per org, each one org, SELECT, LIMIT, the window ending at the build day; results go to the private
# folder raw/live_<build day>/plumbing_b/ only. They carry what decides whether a row is open today; the saved reads
# stay the history (the support file).
#
# live_days: every feed's loads per day since the saved reads end: how many, each load's time, the times of the loads
#   eCat didn't use at all, and the lines refused and warnings. The rhythm through the build day.
LIVE_DAYS_SQL = """
WITH e AS (SELECT id, created_at, data FROM import_events
           WHERE organization_id = :org_id AND created_at >= :from AND created_at < :to
           ORDER BY created_at DESC LIMIT 6000),
b AS (SELECT e.created_at AS loaded_at, x.n AS block_no, split_part(x.blk, chr(10), 1) AS feed,
             (length(x.blk) - length(replace(x.blk, ':fatal', ''))) / 6 AS fatal,
             (length(x.blk) - length(replace(x.blk, ':error', ''))) / 6 AS refused_lines,
             (length(x.blk) - length(replace(x.blk, ':warning', ''))) / 8 AS warnings
      FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n))
SELECT feed, count(*) AS loads, array_agg(to_char(loaded_at, 'YYYY-MM-DD HH24:MI:SS') ORDER BY loaded_at) AS times,
       array_agg(fatal ORDER BY loaded_at) AS fatal, array_agg(refused_lines ORDER BY loaded_at) AS refused_lines,
       array_agg(warnings ORDER BY loaded_at) AS warnings
FROM b WHERE block_no > 1
GROUP BY feed ORDER BY feed
LIMIT 100
"""

# live_latest: the latest load of each file in the window, with its messages (the first 3,000 characters of its block;
# block_chars says when that is not all of it). A message-driven row is open only if this load still carries it.
LIVE_LATEST_SQL = """
WITH e AS (SELECT id, created_at, data FROM import_events
           WHERE organization_id = :org_id AND created_at >= :from AND created_at < :to
           ORDER BY created_at DESC LIMIT 6000),
b AS (SELECT e.id AS event_id, e.created_at AS loaded_at, x.n AS block_no, x.blk
      FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n)),
c AS (SELECT event_id, loaded_at, block_no, split_part(blk, chr(10), 1) AS feed, blk,
             row_number() OVER (PARTITION BY split_part(blk, chr(10), 1) ORDER BY loaded_at DESC, block_no DESC) AS rk
      FROM b WHERE block_no > 1)
SELECT event_id, loaded_at, block_no, feed,
       (length(blk) - length(replace(blk, ':fatal', ''))) / 6 AS fatal,
       (length(blk) - length(replace(blk, ':error', ''))) / 6 AS refused_lines,
       (length(blk) - length(replace(blk, ':warning', ''))) / 8 AS warnings,
       length(blk) AS block_chars, left(blk, 3000) AS block_text
FROM c WHERE rk = 1
ORDER BY feed
LIMIT 100
"""

# setup: the org settings a check's setups are judged on (LOCKED 56(d)): where orders go (export type blank = no
# export: orders by email only), whether the iPad emails each order, Sales Portal on any site, options used, and the
# order item number script (a JavaScript the org keeps; read to say which option groups it maps). No credentials:
# export_username/password and the secure properties are never read.
SETUP_SQL = """
SELECT o.export_type, o.send_order_email_on_submit, o.imports_options, COALESCE(o.skip_nonconfirmed_orders, false)
         AS skip_nonconfirmed,
       (o.properties ->> 'configured_item_number_builder') AS item_number_script,
       (SELECT bool_or(m.enable_sales_portal) FROM mobile_sites m WHERE m.organization_id = :org_id) AS sales_portal,
       (SELECT count(*) FROM options op WHERE op.organization_id = :org_id) AS options,
       (SELECT count(*) FROM option_groups og WHERE og.organization_id = :org_id) AS option_groups
FROM organizations o
WHERE o.id = :org_id
LIMIT 1
"""

# orders_now: every order the saved reads showed waiting or refused, as it stands at the build day: exported since,
# resent, or still waiting. An order exported, resent or recovered since is closed (PLUMBING.md, B).
ORDERS_NOW_SQL = """
SELECT o.order_number, o.order_type, o.created_at, o.num_failures, o.is_exported, o.to_export, o.export_errors,
       o.updated_at
FROM orders o
WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
  AND NOT COALESCE(o.is_marked_deleted, false) AND o.created_at >= :from AND o.created_at < :to
  AND o.num_failures >= 1
ORDER BY o.created_at LIMIT 300
"""
ORDERS_WAITING_NOW_SQL = """
SELECT o.order_number, o.order_type, o.total, o.created_at, o.num_failures, o.export_errors,
       o.bill_to_company_name, o.customer_num, o.rep_first_name, o.rep_last_name
FROM orders o
WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
  AND NOT COALESCE(o.is_marked_deleted, false) AND o.created_at >= :from AND o.created_at < :to
  AND o.to_export AND NOT o.is_exported
ORDER BY o.created_at LIMIT 200
"""
# customer_match (2026-12-02 self-review): for each waiting order with no customer number, a customer the org already
# has at the same postal code whose street number or phone matches the order's bill-to. A rep who adds an existing
# customer again on the iPad leaves the order without a number while the customer is already in the ERP (a $8,800
# order's bill-to was an existing customer's address and phone; the page said the ERP didn't have the customer).
CUSTOMER_MATCH_SQL = r"""
SELECT o.order_number, c.code, c.name, c.billing_address1 AS address, c.billing_city AS city,
       (regexp_replace(COALESCE(o.customer_phone_number, ''), '\D', '', 'g') <> ''
        AND left(regexp_replace(COALESCE(c.buyer_phone, ''), '\D', '', 'g'), 10)
            = left(regexp_replace(o.customer_phone_number, '\D', '', 'g'), 10)) AS phone_same,
       (substring(o.bill_to_line1 from '^\s*(\d+)') = substring(c.billing_address1 from '^\s*(\d+)')) AS number_same
FROM orders o
JOIN customers c ON c.organization_id = :org_id
 AND upper(regexp_replace(COALESCE(c.billing_post_code, ''), '\s', '', 'g'))
     = upper(regexp_replace(COALESCE(o.bill_to_zip, ''), '\s', '', 'g'))
 AND COALESCE(o.bill_to_zip, '') <> ''
WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
  AND NOT COALESCE(o.is_marked_deleted, false) AND o.created_at >= :from AND o.created_at < :to
  AND o.to_export AND NOT o.is_exported AND COALESCE(o.customer_num, '') = ''
  AND (substring(o.bill_to_line1 from '^\s*(\d+)') = substring(c.billing_address1 from '^\s*(\d+)')
       OR (regexp_replace(COALESCE(o.customer_phone_number, ''), '\D', '', 'g') <> ''
           AND left(regexp_replace(COALESCE(c.buyer_phone, ''), '\D', '', 'g'), 10)
               = left(regexp_replace(o.customer_phone_number, '\D', '', 'g'), 10)))
ORDER BY o.order_number LIMIT 200
"""
# empty_groups (PLUMBING, cause 5): each option group with no choices, its line in the option groups file (eCat
# numbers the header line 1, groups load in file order) and the option sets (OptionSet<n>) the products put it in,
# so a row can answer whether the order item number script uses that group.
EMPTY_GROUPS_SQL = """
SELECT x.code, x.rn, x.options
FROM (SELECT og.code, og.options, row_number() OVER (ORDER BY og.id) AS rn
      FROM option_groups og WHERE og.organization_id = :org_id) x
WHERE COALESCE(x.options, '') IN ('', '[]', '--- []')
LIMIT 20
"""
# group_sets: for one empty group's code (from empty_groups), the option sets the products put it in
# The code is matched as a whole YAML list item ("- CODE" then a line end), never as a prefix: A-RUF used to count
# every product that names A-RUF2 too (2026-12-02 self-review: 26 counted, 9 real).
GROUP_SETS_SQL = r"""
SELECT (regexp_match(left(p.options, strpos(concat(p.options, chr(10)), concat('- ', :code, chr(10))) - 1),
                     '.*(OptionSet[0-9]+):'))[1] AS option_set,
       count(*) AS products
FROM products p WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE
  AND strpos(concat(p.options, chr(10)), concat('- ', :code, chr(10))) > 0
GROUP BY 1 LIMIT 20
"""
# pictures_named (PLUMBING, cause 5): of the products without a picture on the iPad, how many the products file names
# no picture for (products.images empty) and how many name one that isn't there, with up to three items of each.
PICTURES_NAMED_SQL = """
SELECT count(*) FILTER (WHERE COALESCE(p.images, '') IN ('', '[]', '--- []')) AS unnamed,
       count(*) FILTER (WHERE COALESCE(p.images, '') NOT IN ('', '[]', '--- []')) AS named_missing,
       (array_agg(p.item_number ORDER BY p.item_number) FILTER (WHERE COALESCE(p.images, '') IN ('', '[]', '--- []')))[1:3]
         AS unnamed_items,
       (array_agg(p.item_number ORDER BY p.item_number) FILTER (WHERE COALESCE(p.images, '') NOT IN ('', '[]', '--- []')))[1:3]
         AS named_items
FROM products p
WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE AND p.image_exists IS NOT TRUE
LIMIT 1
"""
# picture_digests (round 2, rule 7a; the orchestrator's read of 2026-11-20): the pictures eCat already has, by the name
# they were uploaded under. The FTP pictures folder empties once eCat picks pictures up (every 15 minutes), so "is the
# picture there under another name" is judged against these plus the FTP leftovers. eCat writes one row per picture it
# processed (app/models/importer/org_importer.rb:789-811, ImageDigest.create_or_update_image_digest,
# app/models/image_digest.rb:20-31; unique by org, type and name, image_digest.rb:15). Names, type and day only, never
# the digest.
PICTURE_DIGESTS_COUNT_SQL = """
SELECT count(*) AS digests FROM image_digests d WHERE d.organization_id = :org_id
"""
# The candidates for each product without a picture on the iPad: the uploaded pictures whose name, lower case with
# spaces and underscores read as dashes, starts with the product's item code read the same way (the part before a
# "/", which a picture name can't hold, product.rb:73). A superset only: rules/picture_match.match_picture decides
# which, if any, is the product's picture under another name. The item codes come from the org's own products (the
# ones image_exists says have no picture), so no list of codes is written into the read; one row per code with a
# candidate, its count and its 30 shortest names. A row per code, so no page is needed whatever the digest count.
PICTURE_CANDIDATES_SQL = """
WITH w AS (SELECT DISTINCT lower(translate(split_part(p.item_number, '/', 1), ' _', '--')) AS code
           FROM products p WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE AND p.image_exists IS NOT TRUE),
     k AS (SELECT DISTINCT length(w.code) AS n FROM w),
     h AS (SELECT d.file_name, k.n, lower(left(translate(d.file_name, ' _', '--'), k.n)) AS head
           FROM image_digests d CROSS JOIN k WHERE d.organization_id = :org_id AND d.file_type = 'image')
SELECT w.code, count(h.file_name) AS n,
       (array_agg(h.file_name ORDER BY length(h.file_name), h.file_name))[1:30] AS names
FROM w JOIN h ON h.n = length(w.code) AND h.head = w.code
GROUP BY w.code ORDER BY w.code LIMIT 50000
"""
# The same candidates for an org with more than CANDIDATES_ROWS_CAP of them, kept small enough to read back whole: per
# code only its shortest candidate, and of that only the part after the code (the head is the code itself, read
# without case, which is how eCat compares picture names, product_image.rb:9-12), one line per code in one text.
CANDIDATES_ROWS_CAP = 1000
PICTURE_CANDIDATE_TAILS_SQL = """
WITH w AS (SELECT DISTINCT lower(translate(split_part(p.item_number, '/', 1), ' _', '--')) AS code
           FROM products p WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE AND p.image_exists IS NOT TRUE),
     k AS (SELECT DISTINCT length(w.code) AS n FROM w),
     h AS (SELECT d.file_name, k.n, lower(left(translate(d.file_name, ' _', '--'), k.n)) AS head
           FROM image_digests d CROSS JOIN k WHERE d.organization_id = :org_id AND d.file_type = 'image'),
     b AS (SELECT w.code, count(h.file_name) AS c,
                  (array_agg(substr(h.file_name, h.n + 1) ORDER BY length(h.file_name), h.file_name))[1] AS tail
           FROM w JOIN h ON h.n = length(w.code) AND h.head = w.code GROUP BY w.code)
SELECT count(*) AS codes, string_agg(b.code || ' ' || b.c || ' ' || b.tail, chr(10) ORDER BY b.code) AS tails
FROM b
"""
# How many products without a picture the candidates read looked at, and how many have a candidate: the read's
# "N of M" line for the support file.
PICTURE_CANDIDATES_COUNT_SQL = """
WITH w AS (SELECT DISTINCT lower(translate(split_part(p.item_number, '/', 1), ' _', '--')) AS code
           FROM products p WHERE p.organization_id = :org_id AND p.deleted IS NOT TRUE AND p.image_exists IS NOT TRUE),
     k AS (SELECT DISTINCT length(w.code) AS n FROM w),
     h AS (SELECT d.file_name, k.n, lower(left(translate(d.file_name, ' _', '--'), k.n)) AS head
           FROM image_digests d CROSS JOIN k WHERE d.organization_id = :org_id AND d.file_type = 'image')
SELECT count(DISTINCT w.code) AS codes_without, count(DISTINCT w.code) FILTER (WHERE h.file_name IS NOT NULL) AS codes_with,
       count(h.file_name) AS candidate_rows
FROM w LEFT JOIN h ON h.n = length(w.code) AND h.head = w.code
"""
# The items on orders sent from an iPad, not saved in eCat, with no amount (round 2, Kylor's read of the 11-25a pages,
# note 10: check a $0 order against the client's products file before flagging it). The items are in the order's
# shared draft (shared_order_drafts.content -> orderItems); the build compares them with the latest products file.
UNSAVED_ITEMS_SQL = """
WITH a AS (
  SELECT a.created_at,
         substring(a.data from '"order_number" *: *"([^"]*)"') AS onum,
         substring(a.data from '"uuid" *: *"([^"]*)"') AS uuid,
         substring(a.data from '"total" *: *"?([0-9.]+)') AS total
  FROM audit_log_entries a
  WHERE a.parent_type = 'OrgUser' AND a.event = 'order submission'
    AND a.parent_id IN (SELECT id FROM org_users WHERE organization_id = :org_id)
    AND a.created_at >= :from AND a.created_at < :to
  ORDER BY a.created_at DESC LIMIT 20000),
last AS (
  SELECT DISTINCT ON (uuid) uuid, onum, created_at AS last_sent, total
  FROM a WHERE uuid IS NOT NULL ORDER BY uuid, created_at DESC)
SELECT l.onum AS number, l.total AS sent_total, (d.content->'orderItems')::text AS items
FROM last l
JOIN shared_order_drafts d ON d.organization_id = :org_id AND d.uuid = l.uuid AND d.latest_draft_id IS NULL
WHERE l.total::numeric = 0
  AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.order_number = l.onum)
ORDER BY l.last_sent LIMIT 20
"""
# day_events (12-03 self-review, rule 7): every import on one day, with the files each import carried, so a stopped
# file's row can say which other files came in the same run (L9: invoices came with customers and order history in
# one daily import until Sep 30) instead of asking who sent it. Feed names only: no rows, no messages.
DAY_EVENTS_SQL = r"""
SELECT e.created_at,
       ARRAY(SELECT (regexp_matches(e.data::text, '- - ([A-Za-z][A-Za-z ]+)\n', 'g'))[1]) AS feeds
FROM import_events e
WHERE e.organization_id = :org_id AND e.created_at >= :from AND e.created_at < :to
ORDER BY e.created_at LIMIT 50
"""
LIVE_READS = ("live_days", "live_latest", "setup", "orders_now", "orders_waiting_now", "unsaved_now", "empty_groups",
              "customer_match", "pictures_named", "picture_digests_count", "picture_candidates_count",
              "picture_candidates", "picture_candidate_tails")
ORDERS_FROM = "2026-05-15"  # the a1 reads' start, kept so an old waiting order is still seen


def saved_end(code: str) -> str:
    """Where a client's saved import-log reads end: the live_days read starts there."""
    return SAVED_WINDOW[1] if code not in EIGHT else WINDOW_EIGHT[1]


def bound_live(read: str, code: str, build_day: str) -> tuple[str, dict]:
    org = ORGS[code]
    frm, to = window(build_day)
    ev = ("import_events", "created_at")
    if read == "live_days":
        start = min(saved_end(code), to)
        if code in EIGHT:  # the eight's saved reads end on their own day (AS_OF_EIGHT): the loads from then on; the
            start = AS_OF_EIGHT  # build drops any load already in the saved reads (at <= saved_to)
        return read_guard.bind(LIVE_DAYS_SQL, org, window=ev, binds={"from": start, "to": to})
    if read == "live_latest":
        return read_guard.bind(LIVE_LATEST_SQL, org, window=ev, binds={"from": frm, "to": to})
    if read == "setup":
        return read_guard.bind(SETUP_SQL, org)
    if read == "orders_now":
        return read_guard.bind(ORDERS_NOW_SQL, org, window=("orders", "created_at"), binds={"from": ORDERS_FROM, "to": to})
    if read == "orders_waiting_now":
        return read_guard.bind(ORDERS_WAITING_NOW_SQL, org, window=("orders", "created_at"),
                               binds={"from": ORDERS_FROM, "to": to})
    if read == "unsaved_now":
        return read_guard.bind(UNSAVED_ORDERS_SQL, org, window=("audit_log_entries", "created_at"),
                               binds={"from": frm, "to": to})
    if read == "unsaved_items":
        return read_guard.bind(UNSAVED_ITEMS_SQL, org, window=("audit_log_entries", "created_at"),
                               binds={"from": frm, "to": to})
    if read == "empty_groups":
        return read_guard.bind(EMPTY_GROUPS_SQL, org)
    if read == "customer_match":
        return read_guard.bind(CUSTOMER_MATCH_SQL, org, window=("orders", "created_at"),
                               binds={"from": ORDERS_FROM, "to": to})
    if read.startswith("day_events:"):  # day_events:YYYY-MM-DD
        day = read.split(":", 1)[1]
        from datetime import date as _d8, timedelta as _t8
        nxt = str(_d8.fromisoformat(day) + _t8(days=1))
        return read_guard.bind(DAY_EVENTS_SQL, org, window=ev, binds={"from": day, "to": nxt})
    if read.startswith("group_sets:"):
        code = read.split(":", 1)[1]
        return read_guard.bind(GROUP_SETS_SQL, org, binds={"code": code})
    if read == "pictures_named":
        return read_guard.bind(PICTURES_NAMED_SQL, org)
    if read == "picture_digests_count":
        return read_guard.bind(PICTURE_DIGESTS_COUNT_SQL, org)
    if read == "picture_candidates_count":
        return read_guard.bind(PICTURE_CANDIDATES_COUNT_SQL, org)
    if read == "picture_candidates":
        return read_guard.bind(PICTURE_CANDIDATES_SQL, org)
    if read == "picture_candidate_tails":
        return read_guard.bind(PICTURE_CANDIDATE_TAILS_SQL, org)
    raise ValueError(f"{read} is not a live read")


MESSAGES_ONLY = ("FROM b WHERE block_no > 1 AND (b.blk LIKE '%:error%' OR b.blk LIKE '%:fatal%' "
                 "OR b.blk LIKE '%:warning%')")
PLAN = {"product_names": ["L1", "L4", "L5", "L6"], "unsaved_orders": ["L2", "L3", "L6"], "ledger_text": ["L2"]}
PLAN_V07 = {"subscriptions": ["L2", "L3", "L4", "L5", "L6"]}  # v0.7 to L2 to L6 (Kylor's yes, 2026-11-18; L1 ran for the sample)
PLAN_V06 = {"order_fields": ["L2"], "follows_products": ["L1", "L2", "L3", "L4", "L5", "L6"]}  # Kylor's 7
ITEM_OK = read_guard.SAFE_STR


def items_named(code: str, runs: Path) -> list[str]:
    """The item numbers a client's page names (its private run record), the ones the guard can quote."""
    acc = json.loads((runs / f"{code}.json").read_text(encoding="utf-8"))
    names = sorted({it for ln in acc["lines"] for it in ln.get("items_named", [])})
    return [x for x in names if ITEM_OK.match(x)]


def picture_row_items(code: str, run: Path) -> list[str]:
    """The products a built run's pictures rows name (its private record), the ones the guard can quote."""
    acc = json.loads((run / f"{code}.json").read_text(encoding="utf-8"))
    its = {x for ln in acc["lines"] if ln.get("file") == "Pictures" for r in ln["rows"]
           for x in (r.get("records") or {}).get("all") or []}
    return sorted(x for x in its if ITEM_OK.match(x))


def bound_pictures_now(code: str, run: Path) -> tuple[str, dict] | None:
    its = picture_row_items(code, run)
    return read_guard.bind(PICTURES_NOW_SQL, ORGS[code], binds={"items": its}) if its else None


def bound(read: str, code: str, runs: Path, items: list[str] | None = None) -> tuple[str, dict]:
    org = ORGS[code]
    if code in EIGHT:
        return bound_eight(read, code, items)
    if read == "product_names":
        return read_guard.bind(PRODUCT_NAMES_SQL, org, binds={"items": items_named(code, runs)})
    if read == "subscriptions":
        return read_guard.bind(SUBSCRIPTIONS_SQL, org)
    if read == "order_fields":  # a rep group: one whose users logged in on an iPad since the period began
        return read_guard.bind(ORDER_FIELDS_SQL, org, window=("org_users", "last_ipad_login_at"),
                               binds={"from": SAVED_WINDOW[0]})
    if read == "follows_products":
        import import_account as ia

        days = ia.follow_days(ia.collect(ia.PRIVATE / f"live_{AS_OF}" / "rerun", code, AS_OF))
        show = ia.follow_files(ia.load_record(code))
        return read_guard.bind(FOLLOWS_PRODUCTS_SQL, org, window=("products", "last_modified_at"),
                               binds={"from": min(days.values()), "to": SAVED_WINDOW[1], "show": show,
                                      **{f"{k}_day": v for k, v in days.items()}})
    if read == "unsaved_orders":
        return read_guard.bind(UNSAVED_ORDERS_SQL, org, window=("audit_log_entries", "created_at"),
                               binds={"from": SAVED_WINDOW[0], "to": SAVED_WINDOW[1]})
    # The read that failed on Nov 11, narrowed to the period and to updates that carry a message: an update with
    # no message needs no text (import_account._messages reads only counts for it), and L2's 2,492 picture updates a
    # month carry none. Same event cap as the rerun.
    sql = load_ledger.sql(org, SAVED_WINDOW[0], SAVED_WINDOW[1], max_events=4000, with_text=True)
    sql = sql.replace("FROM b WHERE block_no > 1", MESSAGES_ONLY)
    read_guard.check(sql, org, window=("import_events", "created_at"))
    return sql, read_guard.receipt(sql, org)


def bound_eight(read: str, code: str, items: list[str] | None = None) -> tuple[str, dict]:
    """The eight's import account reads: the same SQL as the six's, with the eight's as-of day and window."""
    org = ORGS[code]
    if read == "subscriptions":
        return read_guard.bind(SUBSCRIPTIONS_SQL, org)
    if read == "unsaved_orders":
        return read_guard.bind(UNSAVED_ORDERS_SQL, org, window=("audit_log_entries", "created_at"),
                               binds={"from": WINDOW_EIGHT[0], "to": WINDOW_EIGHT[1]})
    if read == "product_names":
        its = [x for x in items or [] if ITEM_OK.match(x)]
        return read_guard.bind(PRODUCT_NAMES_SQL, org, binds={"items": its})
    if read == "follows_products":
        import import_account as ia

        inputs = ia.collect(ia.PRIVATE / f"live_{AS_OF_EIGHT}" / ia.EIGHT_DIR, code, AS_OF_EIGHT)
        rec = ia.load_record(code)
        days = ia.follow_days(inputs, rec)
        show = ia.follow_files(rec)
        return read_guard.bind(FOLLOWS_PRODUCTS_SQL, org, window=("products", "last_modified_at"),
                               binds={"from": min(days.values()), "to": WINDOW_EIGHT[1], "show": show,
                                      **{f"{k}_day": v for k, v in days.items()}})
    raise ValueError(f"{read} is not one of the eight's reads")


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--bind-dir", type=Path, required=True)
    p.add_argument("--runs", type=Path, default=Path("~/scratch/dataops/private/runs/import_account_2026-11-11"))
    p.add_argument("--batch", default="v05", choices=("v05", "v06", "v07", "eight", "live"))
    p.add_argument("--build-day", help="live: the build day (default today)")
    p.add_argument("--code", help="the eight: one client")
    p.add_argument("--read", help="the eight: one read")
    p.add_argument("--items", type=Path, help="the eight's product_names: a private JSON list of item numbers")
    a = p.parse_args(argv)
    if HERE.parent.parent.parent in a.bind_dir.resolve().parents:
        print("refused: bound reads go to the private folder, never the repo")
        return 2
    a.bind_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    if a.batch == "live":  # one read for one client: the bound SQL, printed and kept beside its results
        day = a.build_day or window()[1]
        if not a.build_day:
            from datetime import date as _date
            day = str(_date.today())
        sql, rc = bound_live(a.read, a.code, day)
        # the file is named as the build reads it (import_account._read): group_sets:<code> -> group_sets_<code>; the
        # colon form made the 2026-12-02 build miss a saved read (it had been renamed by hand on Nov 19)
        (a.bind_dir / f"bound_{a.read.replace(':', '_', 1)}_{ORGS[a.code]}.sql").write_text(
            read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n", encoding="utf-8")
        print(sql.strip())
        return 0
    if a.batch == "eight":
        items = json.loads(a.items.expanduser().read_text(encoding="utf-8")) if a.items else None
        sql, rc = bound_eight(a.read, a.code, items)
        (a.bind_dir / f"bound_{a.read}_{ORGS[a.code]}.sql").write_text(
            read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n", encoding="utf-8")
        print(sql.strip())
        return 0
    for read, codes in {"v05": PLAN, "v06": PLAN_V06, "v07": PLAN_V07}[a.batch].items():
        for code in codes:
            sql, rc = bound(read, code, a.runs.expanduser())
            (a.bind_dir / f"bound_{read}_{ORGS[code]}.sql").write_text(
                read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n", encoding="utf-8")
            print(f"{read:15} {code}  sha256 {rc['sha256']}")
            n += 1
    print(f"TOTAL {n} reads (Kylor's yes: { {'v05': 'the small batch', 'v06': 'the 7 reads of v0.6', 'v07': 'the v0.7 sample'}[a.batch] })")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
