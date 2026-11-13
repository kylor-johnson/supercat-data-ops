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

    python3 -I agents/data_ops/rules/import_account_reads.py --bind-dir DIR    # writes bound_<read>_<org>.sql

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
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76}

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

MESSAGES_ONLY = ("FROM b WHERE block_no > 1 AND (b.blk LIKE '%:error%' OR b.blk LIKE '%:fatal%' "
                 "OR b.blk LIKE '%:warning%')")
PLAN = {"product_names": ["L1", "L4", "L5", "L6"], "unsaved_orders": ["L2", "L3", "L6"], "ledger_text": ["L2"]}
ITEM_OK = read_guard.SAFE_STR


def items_named(code: str, runs: Path) -> list[str]:
    """The item numbers a client's page names (its private run record), the ones the guard can quote."""
    acc = json.loads((runs / f"{code}.json").read_text(encoding="utf-8"))
    names = sorted({it for ln in acc["lines"] for it in ln.get("items_named", [])})
    return [x for x in names if ITEM_OK.match(x)]


def bound(read: str, code: str, runs: Path) -> tuple[str, dict]:
    org = ORGS[code]
    if read == "product_names":
        return read_guard.bind(PRODUCT_NAMES_SQL, org, binds={"items": items_named(code, runs)})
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


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--bind-dir", type=Path, required=True)
    p.add_argument("--runs", type=Path, default=Path("~/scratch/dataops/private/runs/import_account_2026-11-11"))
    a = p.parse_args(argv)
    if HERE.parent.parent.parent in a.bind_dir.resolve().parents:
        print("refused: bound reads go to the private folder, never the repo")
        return 2
    a.bind_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for read, codes in PLAN.items():
        for code in codes:
            sql, rc = bound(read, code, a.runs.expanduser())
            (a.bind_dir / f"bound_{read}_{ORGS[code]}.sql").write_text(
                read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n", encoding="utf-8")
            print(f"{read:15} {code}  sha256 {rc['sha256']}")
            n += 1
    print(f"TOTAL {n} reads (Kylor's yes: the small batch)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
