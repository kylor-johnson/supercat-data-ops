"""Tests for the read guard (fix queue row 12): every read the repo defines passes it; every shape it must refuse is
refused, by the rule that should refuse it. run_rules.py runs these after the foundation tests; a failure fails the suite.

    python3 -I agents/data_ops/rules/test_read_guard.py

The walk: every module-level constant in rules/*.py whose name starts with LIVE_SQL or ends in _SQL and holds a
string is a read. Each needs a line in READS (its window and binds), so a new read can't slip past by its name or by
being left out of this file.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import load_ledger as L  # noqa: E402
import read_guard as G  # noqa: E402

ORG = 4242
FROM, TO = "2026-10-06T00:00", "2026-11-05T00:00"
LEDGER = "ledger"  # the read is load_ledger.sql()'s output, not the raw constant
# module.NAME -> (window, binds beyond :org_id). LEDGER: rendered by load_ledger.sql(), with and without text.
READS: dict[str, object] = {
    "load_ledger.LEDGER_SQL": LEDGER,
    "a1_push_not_resent.LIVE_SQL": (("orders", "submit_date"), {}),
    "a1_push_not_resent.ROWS_SQL": (("orders", "created_at"), {"from": FROM, "to": TO}),
    "a1_push_not_resent.LIVE_SQL_FAILED": (("orders", "created_at"), {"from": FROM, "to": TO}),  # read R3, step 1
    "a2_rejected_no_recovery.LIVE_SQL": LEDGER,
    "a3_order_email_no_recipient.LIVE_SQL": (("orders", "submit_date"), {}),
    "bc_do_01_l4_held.LIVE_SQL": (("orders", "submit_date"), {"from": FROM, "to": TO}),
    "bc_do_05_pictures.LIVE_SQL_FILES": (None, {}),
    "bc_do_05_pictures.LIVE_SQL_CONTEXT": (("orders", "created_at"), {}),
    "bc_do_06_sent_not_stored.LIVE_SQL": (("audit_log_entries", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.PRODUCT_NAMES_SQL": (None, {"items": ["A-1", "B-2"]}),  # the import account's names read
    "import_account_reads.UNSAVED_ORDERS_SQL": (("audit_log_entries", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.UNSAVED_ITEMS_SQL": (("audit_log_entries", "created_at"), {"from": FROM, "to": TO}),
    # the import account v0.6 (LOCKED 52): Kylor's 7 reads
    "fleet_line.FLEET_ALL_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO, "last2": "2026-10-06", "from10": "2026-10-06",
                                                                  "from30": "2026-10-06", "day_ago": "2026-10-06"}),  # the fleet line
    "fleet_line.FLEET_LOADS_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO, "last2": "2026-10-06"}),
    "fleet_line.FLEET_ORDERS_SQL": (("orders", "submit_date"), {"from": FROM, "to": TO, "day_ago": "2026-10-06"}),
    "fleet_line.FLEET_UNSAVED_SQL": (("audit_log_entries", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.SUBSCRIPTIONS_SQL": (None, {}),
    # PLUMBING B (LOCKED 56(b), (d)): the reads made at build time, the window ending at the build day
    "import_account_reads.LIVE_DAYS_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.LIVE_LATEST_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.SETUP_SQL": (None, {}),
    "import_account_reads.EMPTY_GROUPS_SQL": (None, {}),
    "import_account_reads.CUSTOMER_MATCH_SQL": (("orders", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.DAY_EVENTS_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.GROUP_SETS_SQL": (None, {"code": "CODE-1"}),
    "import_account_reads.PICTURES_NAMED_SQL": (None, {}),
    "import_account_reads.PICTURES_NOW_SQL": (None, {"items": ["A-1", "B-2"]}),  # 12-03: fixed since the read
    "import_account_reads.PICTURE_DIGESTS_COUNT_SQL": (None, {}),  # round 2, rule 7a
    "import_account_reads.PICTURE_CANDIDATES_SQL": (None, {}),
    "import_account_reads.PICTURE_CANDIDATES_COUNT_SQL": (None, {}),
    "import_account_reads.PICTURE_CANDIDATE_TAILS_SQL": (None, {}),
    "import_account_reads.ORDERS_NOW_SQL": (("orders", "created_at"), {"from": FROM, "to": TO}),
    "import_account_reads.ORDERS_WAITING_NOW_SQL": (("orders", "created_at"), {"from": FROM, "to": TO}),  # v0.7: the client's subscriptions by plan name
    "import_account_reads.ORDER_FIELDS_SQL": (("org_users", "last_ipad_login_at"), {"from": FROM}),
    "import_account_reads.FOLLOWS_PRODUCTS_SQL": (("products", "last_modified_at"),
                                                  {"from": FROM, "to": TO, "show": ["story", "picture"], "story_day": "2026-07-09",
                                                   "picture_day": "2026-11-05", "stock_day": "2026-10-12",
                                                   "price_day": "2026-10-12"}),
    "bc_do_06_sent_not_stored.GROUPS_SQL": (("audit_log_entries", "created_at"),
                                            {"from": FROM, "to": TO, "reviewed_bases": ["A-1-2", "B-3-4"]}),
    "bc_do_06_sent_not_stored.NAMES_SQL": (("shared_order_drafts", "created_at"),
                                           {"from": FROM, "numbers": ["A-1-2-1", "B-3-4-2"]}),
    "bc_do_07_exposed_builds.LIVE_SQL": (("login_events", "created_at"), {}),
    "bc_do_07_exposed_builds.NAMES_SQL": (None, {"user_ids": [11, 12]}),
    "bc_do_08_inventory_overwrite.LIVE_SQL_COLLECTIONS": (None, {}),
    "bc_do_08_inventory_overwrite.LIVE_SQL_LOADS": LEDGER,
    "bc_do_09_feed_stopped.LIVE_SQL": LEDGER,
    "bc_do_11_customers_refused.LIVE_SQL_LOADS": LEDGER,
    "bc_do_11_customers_refused.LIVE_SQL_LATEST": LEDGER,
    "bc_do_11_customers_refused.LIVE_SQL_COUNT": (None, {}),
    "rv1_accepted_with_issues.LIVE_SQL": LEDGER,
    "every_load.LIVE_SQL": LEDGER,
    "message_catalog.MESSAGE_SHAPES_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO}),  # LOCKED 56(a)
    # step 4, the client data map (LOCKED 37)
    "data_map_reads.SETTINGS_SQL": (None, {}),
    "data_map_reads.CENSUS_SQL": (("import_events", "created_at"), {"from": FROM, "to": TO}),
    "data_map_reads.INT_SETTINGS_SQL": (None, {"keys": ["key_a", "key_b"]}),
    "data_map_reads.INBOUND_SQL": (("inbound_emails", "created_at"), {"from": FROM}),
    # step 5, what loaded (LOCKED 39): declared at Stop 1, not run
    "loaded_count_reads.INVENTORY_LOADED_SQL": (None, {}),
    "loaded_count_reads.SALES_LOADED_SQL": (None, {}),
    # step 5, the graded rerun (plan/tasks/RERUN.md): the recipients read as counts only, declared at Stop 1
    "rerun_reads.RECIPIENTS_SQL": (None, {}),
    "rerun_reads.ORG0_SQL": (None, {}),  # read #0 for the eight (organizations by id)
}
# load_ledger.sql(ORG, FROM, TO) as it was before the guard (main 664e70c); the guard must not change a byte.
LEDGER_SHA = {False: "e9d8c3c6f278b7d82ebcf47167826d743b1bb6239bd6b741ac2fa96c4b6e96ff",
              True: "7eed812d13fb778974463030d64655d1e9f42f764b380d700c15cca2d8566719"}

O = "organization_id = :org_id"
REFUSE: list[tuple[str, int, str, dict, tuple | None]] = [
    ("fleet read, no org filter", 3, "SELECT id FROM orders WHERE submit_date >= now() - interval '7 days' LIMIT 10", {}, None),
    ("two orgs by OR", 4, f"SELECT id FROM orders WHERE {O} OR organization_id = 77 LIMIT 10", {}, None),
    ("a second org id", 4, f"SELECT o.id FROM orders o JOIN customers c ON c.organization_id = 77 WHERE o.{O} LIMIT 10", {}, None),
    ("an IN list", 4, "SELECT id FROM orders WHERE organization_id IN (1, 2) LIMIT 10", {}, None),
    ("ANY of a list", 4, "SELECT id FROM orders WHERE organization_id = ANY(ARRAY[1, 2]) LIMIT 10", {}, None),
    ("a range", 4, "SELECT id FROM orders WHERE organization_id BETWEEN 1 AND 9 LIMIT 10", {}, None),
    ("greater than", 4, "SELECT id FROM orders WHERE organization_id >= 1 LIMIT 10", {}, None),
    ("a subquery on the org column", 4,
     "SELECT id FROM orders WHERE organization_id IN (SELECT id FROM organizations WHERE id = :org_id) LIMIT 10", {}, None),
    ("an OR beside the filter", 4, f"SELECT id FROM orders WHERE ({O} OR true) LIMIT 10", {}, None),
    ("a join whose second table isn't filtered", 3,
     f"SELECT o.id FROM orders o JOIN customers c ON c.customer_num = o.customer_num WHERE o.{O} LIMIT 10", {}, None),
    ("a join through organizations' id (the old A1 shape)", 4,
     "SELECT count(o.id) FROM organizations g LEFT JOIN orders o ON o.organization_id = g.id WHERE g.id = :org_id", {}, None),
    ("UPDATE", 1, f"UPDATE orders SET to_export = true WHERE {O}", {}, None),
    ("DELETE", 1, f"DELETE FROM orders WHERE {O}", {}, None),
    ("INSERT", 1, "INSERT INTO orders (organization_id) VALUES (:org_id)", {}, None),
    ("SELECT INTO", 1, f"SELECT * INTO tmp_x FROM orders WHERE {O} LIMIT 1", {}, None),
    ("a write inside a CTE", 1, f"WITH x AS (DELETE FROM orders WHERE {O} RETURNING id) SELECT id FROM x LIMIT 1", {}, None),
    ("a second statement", 1, f"SELECT count(*) FROM customers WHERE {O}; SELECT count(*) FROM customers WHERE {O}", {}, None),
    ("a row read without a LIMIT", 5, f"SELECT * FROM products WHERE {O}", {}, None),
    ("a GROUP BY without a LIMIT", 5, f"SELECT item_number, count(*) FROM products WHERE {O} GROUP BY 1", {}, None),
    ("a declared window missing", 6, f"SELECT id FROM import_events WHERE {O} LIMIT 10", {}, ("import_events", "created_at")),
    ("a table not on the list", 2, f"SELECT * FROM invoices WHERE {O} LIMIT 10", {}, None),
    ("a CTE named like a table", 2,
     f"WITH orders AS (SELECT 1 AS id) SELECT id FROM orders LIMIT 1", {}, None),
    ("a function not on the list", 2, f"SELECT * FROM dblink_fetch('x') LIMIT 1", {}, None),
    ("the filter only in a comment", 3, "SELECT id FROM orders -- WHERE organization_id = :org_id\nLIMIT 10", {}, None),
    ("the filter only in a string", 3, "SELECT 'organization_id = :org_id' AS x FROM orders LIMIT 10", {}, None),
    ("audit log reached another way", 3,
     "SELECT a.id FROM audit_log_entries a WHERE a.parent_id = 5 AND a.created_at >= now() - interval '1 day' LIMIT 5", {}, None),
    ("users reached without org_users", 3, "SELECT u.id FROM users u WHERE u.id = ANY(:ids) LIMIT 5", {"ids": [1]}, None),
    # orchestrator review of Stop 2 (2026-11-05): comma joins, wrapped filters, any LIMIT
    ("a comma join, second table unfiltered", 3,
     "SELECT count(*) FROM orders o, customers c WHERE o.organization_id = :org_id", {}, None),
    ("a comma join, no aliases", 3, f"SELECT count(*) FROM orders, customers WHERE {O}", {}, None),
    ("a comma join after a function", 3,
     "SELECT count(*) FROM orders o, json_array_elements(o.order_items::json) e, customers c WHERE o.organization_id = :org_id", {}, None),
    ("a negated filter", 3, "SELECT count(*) FROM orders o WHERE NOT (o.organization_id = :org_id)", {}, None),
    ("NOT without parentheses", 3, "SELECT count(*) FROM orders o WHERE NOT o.organization_id = :org_id", {}, None),
    ("a filter under CASE", 3,
     "SELECT count(*) FROM orders o WHERE CASE WHEN o.organization_id = :org_id THEN true ELSE true END", {}, None),
    ("a filter inside a function", 3,
     "SELECT count(*) FROM orders o WHERE COALESCE(o.organization_id = :org_id, true)", {}, None),
    ("a filter compared again", 3, "SELECT count(*) FROM orders o WHERE o.organization_id = :org_id = false", {}, None),
    ("a filter in parentheses with an OR", 4,
     "SELECT count(*) FROM orders o WHERE (o.organization_id = :org_id OR o.total > 0)", {}, None),
    ("a filter in parentheses with an OR further on", 3,
     "SELECT count(*) FROM orders o WHERE (o.organization_id = :org_id AND o.is_submitted OR o.total > 0)", {}, None),
    ("the audit path under NOT", 3,
     "SELECT a.id FROM audit_log_entries a WHERE a.parent_type = 'OrgUser' AND NOT (a.parent_id IN (SELECT id FROM "
     "org_users WHERE organization_id = :org_id)) AND a.created_at >= now() - interval '1 day' LIMIT 5", {}, None),
    ("a LIMIT above 50,000", 5, f"SELECT * FROM products WHERE {O} LIMIT 100000000", {}, None),
    ("LIMIT ALL", 5, f"SELECT * FROM products WHERE {O} LIMIT ALL", {}, None),
    ("an unfilled :from", 7, f"SELECT id FROM orders WHERE {O} AND created_at >= :from LIMIT 10", {}, None),
    ("a bad :from", 7, f"SELECT id FROM orders WHERE {O} AND created_at >= :from LIMIT 10", {"from": "now()"}, None),
    ("a quote in a list bind", 7, f"SELECT id FROM orders WHERE {O} AND order_number = ANY(:n) LIMIT 10", {"n": ["a'b"]}, None),
    # step 4 (data map reads): the three tables added to TABLES are held to the same rules
    ("setting values, no org filter", 3, "SELECT v.raw_value FROM org_setting_values v WHERE v.id = 5 LIMIT 10", {}, None),
    ("setting definitions joined unfiltered", 3,
     "SELECT d.key FROM org_setting_values v JOIN org_setting_definitions d ON d.id = v.org_setting_definition_id "
     "WHERE v.organization_id = :org_id LIMIT 10", {}, None),
    ("setting values of another org", 4,
     "SELECT d.key FROM org_setting_values v JOIN org_setting_definitions d ON d.id = v.org_setting_definition_id "
     "WHERE v.organization_id = :org_id AND d.organization_id = 77 LIMIT 10", {}, None),
    ("inbound emails, fleet read", 3, "SELECT status, count(*) FROM inbound_emails GROUP BY status LIMIT 20", {}, None),
    ("inbound emails, two orgs", 4,
     "SELECT status FROM inbound_emails WHERE organization_id = :org_id OR organization_id = 77 LIMIT 20", {}, None),
    ("inbound emails, no LIMIT", 5, "SELECT i.status FROM inbound_emails i WHERE i.organization_id = :org_id", {}, None),
    # the import account v0.6: the two order-custom-field tables added to TABLES are held to the same rules
    ("order custom fields, no org filter", 3, "SELECT f.key FROM order_custom_fields f WHERE f.id = 5 LIMIT 10", {}, None),
    ("order custom fields of another org", 4,
     "SELECT f.key FROM order_custom_fields f WHERE f.organization_id = 77 LIMIT 10", {}, None),
    ("field assignments reached without the org's fields", 3,
     "SELECT j.user_type_id FROM order_custom_fields_user_types j WHERE j.user_type_id = 5 LIMIT 10", {}, None),
    ("field assignments through another org's fields", 4,
     "SELECT j.user_type_id FROM order_custom_fields_user_types j WHERE j.order_custom_field_id IN (SELECT id FROM "
     "order_custom_fields WHERE organization_id = 77) LIMIT 10", {}, None),
    ("field assignments with the path under OR", 4,
     "SELECT j.user_type_id FROM order_custom_fields_user_types j WHERE (j.order_custom_field_id IN (SELECT id FROM "
     "order_custom_fields WHERE organization_id = :org_id) OR j.user_type_id = 5) LIMIT 10", {}, None),
    # the import account v0.7: subscriptions and their plans
    ("subscriptions, no org filter", 3, "SELECT s.status FROM subscriptions s WHERE s.id = 5 LIMIT 10", {}, None),
    ("subscriptions of another org", 4, "SELECT s.status FROM subscriptions s WHERE s.organization_id = 77 LIMIT 10", {}, None),
    ("plans read on their own (every client's plan list)", 3, "SELECT p.name FROM subscription_plans p LIMIT 50", {}, None),
    ("plans through another org's subscriptions", 4,
     "SELECT p.name FROM subscription_plans p WHERE p.id IN (SELECT subscription_plan_id FROM subscriptions WHERE "
     "organization_id = 77) LIMIT 10", {}, None),
    # round 2, rule 7a: the picture digests held to the same rules
    ("picture digests, every org's", 3, "SELECT d.file_name FROM image_digests d WHERE d.id > 0 ORDER BY d.id LIMIT 50000", {}, None),
    ("picture digests of two orgs", 4,
     "SELECT d.file_name FROM image_digests d WHERE d.organization_id = :org_id OR d.organization_id = 77 LIMIT 50000", {}, None),
    ("picture digests, no LIMIT", 5, "SELECT d.file_name FROM image_digests d WHERE d.organization_id = :org_id", {}, None),
    ("picture digests, a page over 50,000", 5,
     "SELECT d.file_name FROM image_digests d WHERE d.organization_id = :org_id ORDER BY d.id LIMIT 60000", {}, None),
    ("picture candidates, digests unfiltered in the join", 3,
     "WITH w AS (SELECT p.item_number AS code FROM products p WHERE p.organization_id = :org_id) SELECT w.code, "
     "d.file_name FROM w JOIN image_digests d ON lower(d.file_name) LIKE w.code || '%' LIMIT 50000", {}, None),
    ("inbound emails, declared window missing", 6,
     "SELECT i.status FROM inbound_emails i WHERE i.organization_id = :org_id LIMIT 20", {}, ("inbound_emails", "created_at")),
]


def _walk() -> dict[str, str]:
    found: dict[str, str] = {}
    for f in sorted(HERE.glob("*.py")):
        if f.name.startswith("test_") or f.name == "read_guard.py":
            continue
        tree = ast.parse(f.read_text(encoding="utf-8"))
        names = [t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))
                 for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)
                 and (t.id.startswith("LIVE_SQL") or t.id.endswith("_SQL"))]
        if not names:
            continue
        mod = importlib.import_module(f.stem)
        for name in names:
            v = getattr(mod, name)
            if isinstance(v, str):
                found[f"{f.stem}.{name}"] = v
    return found


def run() -> list[str]:
    bad: list[str] = []
    reads = _walk()
    for key in sorted(set(reads) - set(READS)):
        bad.append(f"read_guard: {key} is a read with no line in READS (declare its window and binds)")
    for key in sorted(set(READS) - set(reads)):
        bad.append(f"read_guard: READS names {key}, which isn't a read any more")
    for key, decl in sorted(READS.items()):
        if key not in reads:
            continue
        try:
            if decl == LEDGER:
                if reads[key] is not L.LEDGER_SQL:
                    bad.append(f"read_guard: {key} is declared the ledger but isn't load_ledger.LEDGER_SQL")
                    continue
                for t in (False, True):
                    G.check(L.sql(ORG, FROM, TO, with_text=t), ORG, window=("import_events", "created_at"))
            else:
                window, binds = decl
                G.bind(reads[key], ORG, window=window, binds=binds)
        except G.ReadRefused as e:
            bad.append(f"read_guard: {key} refused: {e}")
    # the raw ledger constant, placeholders unfilled, is refused
    try:
        G.check(L.LEDGER_SQL.replace(":org_id", str(ORG)).replace(":from", f"'{FROM}'").replace(":to", f"'{TO}'"), ORG)
        bad.append("read_guard: raw LEDGER_SQL with {max_events} unfilled passed")
    except G.ReadRefused as e:
        if e.rule != 7:
            bad.append(f"read_guard: raw LEDGER_SQL refused by rule {e.rule}, expected 7")
    # opposites: the ledger read and CR1's count read pass with their output unchanged
    for t in (False, True):
        s = L.sql(4242, FROM, TO, with_text=t)
        if hashlib.sha256(s.encode()).hexdigest() != LEDGER_SHA[t]:
            bad.append(f"read_guard: load_ledger.sql(with_text={t}) output changed")
    import bc_do_11_customers_refused as cr1
    out, r = G.bind(cr1.LIVE_SQL_COUNT, ORG, now=datetime(2026, 11, 5, 18, 2, tzinfo=timezone.utc))
    if out != "SELECT count(*) AS customers_now FROM customers WHERE organization_id = 4242":
        bad.append(f"read_guard: CR1 count read bound differently: {out!r}")
    if G.receipt_line(r) != f"-- read_guard {G.VERSION} | org 4242 | sha256 {hashlib.sha256(out.encode()).hexdigest()[:12]} | 2026-11-05T18:02Z":
        bad.append(f"read_guard: receipt line wrong: {G.receipt_line(r)}")
    # org id must be an int
    for v in ("12 OR 1=1", "12", True, 0, None):
        try:
            G.bind(cr1.LIVE_SQL_COUNT, v)  # type: ignore[arg-type]
            bad.append(f"read_guard: org_id {v!r} accepted")
        except G.ReadRefused as e:
            if e.rule != 4:
                bad.append(f"read_guard: org_id {v!r} refused by rule {e.rule}, expected 4")
    # every refusal, by the rule that should refuse it
    for name, rule, sql, binds, window in REFUSE:
        try:
            G.bind(sql, ORG, window=window, binds=binds)
            bad.append(f"read_guard: passed what it must refuse: {name}")
        except G.ReadRefused as e:
            if e.rule != rule:
                bad.append(f"read_guard: '{name}' refused by rule {e.rule} ({e}), expected rule {rule}")
    # the ledger with a LIMIT above the cap is refused
    try:
        L.sql(ORG, FROM, TO, max_events=50_001)
        bad.append("read_guard: ledger sql() with max_events 50,001 passed")
    except G.ReadRefused as e:
        if e.rule != 5:
            bad.append(f"read_guard: ledger max_events 50,001 refused by rule {e.rule}, expected 5")
    # opposites of the review cases: these still pass
    for name, sql in (
        ("a comma join, both tables filtered",
         f"SELECT count(*) FROM orders o, customers c WHERE o.{O} AND c.{O} AND c.customer_num = o.customer_num"),
        ("a filter in AND-only parentheses", f"SELECT count(*) FROM orders o WHERE (o.{O} AND o.is_submitted)"),
        ("NOT on another condition", f"SELECT count(*) FROM orders o WHERE NOT o.is_exported AND o.{O}"),
        ("a LIMIT of exactly 50,000", f"SELECT id FROM products WHERE {O} LIMIT 50000"),
        ("setting values with both tables filtered",
         "SELECT d.key FROM org_setting_values v JOIN org_setting_definitions d ON d.id = v.org_setting_definition_id "
         f"WHERE v.{O} AND d.{O} LIMIT 10"),
        ("inbound emails, one org, counted", f"SELECT i.status, count(*) FROM inbound_emails i WHERE i.{O} GROUP BY 1 LIMIT 20"),
    ):
        try:
            G.bind(sql, ORG)
        except G.ReadRefused as e:
            bad.append(f"read_guard: refused what must pass ({name}): {e}")
    # one trailing semicolon is fine
    try:
        G.bind(cr1.LIVE_SQL_COUNT + ";", ORG)
    except G.ReadRefused as e:
        bad.append(f"read_guard: a single trailing ';' refused: {e}")
    bad += rerun_plan()
    return bad


def rerun_plan() -> list[str]:
    """The graded rerun's read list (plan/tasks/RERUN.md section 2): under the ceiling; every read binds through the
    guard for its client; every read off a list names a context record line that exists (or LOCKED 41(c))."""
    import json
    import re
    import rerun_reads as R

    bad = []
    if R.plan_count() > R.CEILING:
        bad.append(f"rerun: {R.plan_count()} reads is over the ceiling of {R.CEILING}")
    if R.plan_count(R.EIGHT) > R.CEILING_EIGHT:
        bad.append(f"rerun: the eight's {R.plan_count(R.EIGHT)} reads are over their ceiling of {R.CEILING_EIGHT}")
    kinds = set(R.READS) - {"org0"}  # read #0 (the org id's shortname) is the eight's only; never off a list
    for code, reads in R.PLAN.items():
        if (set(reads) - {"org0"}) | set(R.OFF.get(code, {})) != kinds:
            bad.append(f"rerun: {code}'s reads and off-list reads don't cover the {len(kinds)} kinds exactly")
        if set(reads) & set(R.OFF.get(code, {})):
            bad.append(f"rerun: {code} has a read both on and off its list")
        rec = json.loads((HERE.parent / "context" / f"{code}.json").read_text(encoding="utf-8"))
        ids = {x["id"] for x in rec["lines"]}
        for read, why in R.OFF.get(code, {}).items():
            named = re.findall(r"\bL\d+-[A-Z]\d+\b", why)
            if not named and "LOCKED 41(c)" not in why:
                bad.append(f"rerun: {code} {read} is off with no context line or LOCKED item named")
            for line_id in named:
                if line_id not in ids:
                    bad.append(f"rerun: {code} {read} names {line_id}, which isn't in context/{code}.json")
        for read in reads:
            try:
                R.bound(code, read, "2026-11-12")
            except G.ReadRefused as e:
                bad.append(f"rerun: {code} {read} refused by the guard: {e}")
    rows = R.RECIPIENTS_SQL.lower()
    if "error_email_recipients' as" in rows or "-> 'error_email_recipients' as" in rows or "order_email_recipient as" in rows:
        bad.append("rerun: the recipients read returns addresses, not counts")
    return bad


def main() -> int:
    bad = run()
    for b in bad:
        print("FAIL", b)
    n = len(READS)
    print(f"READ GUARD: {'FAIL' if bad else 'PASS'} ({n} reads declared; {len(REFUSE) + 7} refusals, 7 opposites; ledger and CR1 unchanged)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
