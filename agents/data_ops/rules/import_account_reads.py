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

AS_OF = "2026-11-11"
WINDOW = ("2026-10-12", "2026-11-12")  # the rerun's ot6_sent window: the period, through the run day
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

# The counts (one row, k), then up to 12 products, lowest id first, that may be new since a file's last update and lack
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
LIMIT 12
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
                               binds={"from": WINDOW[0]})
    if read == "follows_products":
        import import_account as ia

        days = ia.follow_days(ia.collect(ia.PRIVATE / f"live_{AS_OF}" / "rerun", code, AS_OF))
        show = ia.follow_files(ia.load_record(code))
        return read_guard.bind(FOLLOWS_PRODUCTS_SQL, org, window=("products", "last_modified_at"),
                               binds={"from": min(days.values()), "to": WINDOW[1], "show": show,
                                      **{f"{k}_day": v for k, v in days.items()}})
    if read == "unsaved_orders":
        return read_guard.bind(UNSAVED_ORDERS_SQL, org, window=("audit_log_entries", "created_at"),
                               binds={"from": WINDOW[0], "to": WINDOW[1]})
    # The read that failed on Nov 11, narrowed to the period and to updates that carry a message: an update with
    # no message needs no text (import_account._messages reads only counts for it), and L2's 2,492 picture updates a
    # month carry none. Same event cap as the rerun.
    sql = load_ledger.sql(org, WINDOW[0], WINDOW[1], max_events=4000, with_text=True)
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
    p.add_argument("--batch", default="v05", choices=("v05", "v06", "v07", "eight"))
    p.add_argument("--code", help="the eight: one client")
    p.add_argument("--read", help="the eight: one read")
    p.add_argument("--items", type=Path, help="the eight's product_names: a private JSON list of item numbers")
    a = p.parse_args(argv)
    if HERE.parent.parent.parent in a.bind_dir.resolve().parents:
        print("refused: bound reads go to the private folder, never the repo")
        return 2
    a.bind_dir.mkdir(parents=True, exist_ok=True)
    n = 0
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
