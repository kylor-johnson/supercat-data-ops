"""The graded rerun's reads (main track step 5; plan/tasks/RERUN.md section 2). Declared at Stop 1, not run.

Every read is one check's own SQL, one org, through rules/read_guard.py, with its window ending the day it runs. The
exact list per client is PLAN; a read a client's context record shows doesn't apply is in OFF with the record's line.
Ceiling 76 (RERUN.md section 2); going past it needs Kylor's yes again.

    python3 -I agents/data_ops/rules/rerun_reads.py --to 2026-11-12 [--bind-dir DIR]

prints the list (read, org, window, LIMIT, receipt) and, with --bind-dir, writes each bound read as
bound_<read>_<org id>.sql (receipt line on top) into that private folder. It runs no read: the reads go through the
Postgres MCP by hand, one at a time, SELECT only, and are saved as <read>_<org id>.json with the receipt on top.

RECIPIENTS_SQL replaces the November 6 recipients read, which returned the error-email addresses: this one returns
counts only (the task note: "how many people receive the order and error emails (a count only)"), plus the export
type and the skip setting the order checks need. The order email recipients are counted from the org's two settings
(order_builder.rb:186-191, as A3 reads them); a user group's own recipient isn't counted here.

LIMITs (the event cap on the import-log reads) are set per client from the November 10 census (private,
every_load_2026-11-10), so the declared window fits under the cap: L2 and L5 write far more import events a day than
the others (L2's pictures; L5's hourly product and inventory pulls and its customers file about 12 times a day). A read
that comes back at its LIMIT says so on the run record with the dates it covers; it is never re-run wider.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import a1_push_not_resent as a1  # noqa: E402
import bc_do_01_l4_held as l4  # noqa: E402
import bc_do_05_pictures as px1  # noqa: E402
import bc_do_06_sent_not_stored as ot6  # noqa: E402
import bc_do_08_inventory_overwrite as ow1  # noqa: E402
import bc_do_11_customers_refused as cr1  # noqa: E402
import load_ledger  # noqa: E402
import loaded_count_reads as lc  # noqa: E402
import read_guard  # noqa: E402

RECIPIENTS_SQL = """
SELECT o.export_type, COALESCE(o.skip_nonconfirmed_orders, false) AS skip_nonconfirmed,
       COALESCE(json_array_length(o.properties -> 'error_email_recipients'), 0) AS error_email_recipient_count,
       cardinality(array_remove(regexp_split_to_array(btrim(COALESCE(o.order_email_recipient, '')), ' *[,;] *'), ''))
         AS order_email_recipient_count,
       cardinality(array_remove(regexp_split_to_array(btrim(COALESCE(o.backup_order_email_recipient, '')), ' *[,;] *'),
         '')) AS backup_order_email_recipient_count
FROM organizations o
WHERE o.id = :org_id
LIMIT 1
"""

CEILING = 76
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76}  # org ids: known (private key)

# read -> (what it gives, window days back from the run day or a fixed start, the SQL's source)
READS = {
    "ledger_counts": ("every import event, counts per file block", 90, "load_ledger.LEDGER_SQL"),
    "ledger_text": ("the import log's words per file block", 45, "load_ledger.LEDGER_SQL, with text"),
    "cr1_count": ("customers now", None, "bc_do_11_customers_refused.LIVE_SQL_COUNT"),
    "px1_files": ("picture files and each active product's picture names", None, "bc_do_05_pictures.LIVE_SQL_FILES"),
    "px1_context": ("the require-photos setting, items ordered, products' new/date", f"{px1.SOLD_DAYS} in the SQL",
                    "bc_do_05_pictures.LIVE_SQL_CONTEXT"),
    "recipients": ("how many receive the order and error emails (counts only); export type; skip setting", None,
                   "rerun_reads.RECIPIENTS_SQL"),
    "ot6_sent": ("orders the iPad sent that SuperCat didn't save", ot6.WINDOW_DAYS, "bc_do_06_sent_not_stored.LIVE_SQL"),
    "l4_held": ("orders held back from the ERP", "2026-08-13", "bc_do_01_l4_held.LIVE_SQL"),
    "a1_orders": ("orders sent to the ERP, by type", f"{a1.LOOKBACK_DAYS} in the SQL", "a1_push_not_resent.LIVE_SQL"),
    "a1_failed": ("orders with a failed try", a1.LOOKBACK_DAYS, "a1_push_not_resent.LIVE_SQL_FAILED"),
    "a1_waiting": ("orders still waiting for the ERP", a1.LOOKBACK_DAYS, "a1_push_not_resent.ROWS_SQL"),
    "ow1_collections": ("inventory per collection (files taking turns)", None,
                        "bc_do_08_inventory_overwrite.LIVE_SQL_COLLECTIONS"),
    "inv": ("active products with stock (what loaded)", None, "loaded_count_reads.INVENTORY_LOADED_SQL"),
    "sales": ("sales lines that loaded, for which customers", None, "loaded_count_reads.SALES_LOADED_SQL"),
}
SQL = {"cr1_count": cr1.LIVE_SQL_COUNT, "px1_files": px1.LIVE_SQL_FILES, "px1_context": px1.LIVE_SQL_CONTEXT,
       "recipients": RECIPIENTS_SQL, "ot6_sent": ot6.LIVE_SQL, "l4_held": l4.LIVE_SQL, "a1_orders": a1.LIVE_SQL,
       "a1_failed": a1.LIVE_SQL_FAILED, "a1_waiting": a1.ROWS_SQL, "ow1_collections": ow1.LIVE_SQL_COLLECTIONS,
       "inv": lc.INVENTORY_LOADED_SQL, "sales": lc.SALES_LOADED_SQL}
BASE = ["ledger_counts", "ledger_text", "cr1_count", "px1_files", "px1_context", "recipients", "ot6_sent"]
ORDERS = ["l4_held", "a1_orders", "a1_failed", "a1_waiting"]
PLAN = {
    "L1": BASE + ORDERS + ["inv"],
    "L2": BASE + ORDERS,
    "L3": BASE + ORDERS,
    "L4": BASE + ["ow1_collections", "inv"],
    "L5": BASE + ORDERS,
    "L6": BASE + ["inv", "sales"],
}
# read off the list -> the context record line that says it doesn't apply (and the code where it says so)
_ONE_INV = "one inventory file in the client data map"
OFF = {
    "L1": {"ow1_collections": f"{_ONE_INV}: L1-M2 (SuperCat's job builds one inventory.csv from QuickBooks, daily)",
           "sales": "LOCKED 41(c) declares the sales count for L6 only"},
    "L2": {"ow1_collections": f"{_ONE_INV}: L2-M4 (the X1 catalog pull, daily)",
           "inv": "LOCKED 41(c) declares the inventory count for L1, L4 and L6 only",
           "sales": "LOCKED 41(c): L6 only"},
    "L3": {"ow1_collections": "no live inventory feed: L3-M4 and L3-D4 (one onboarding import on 2026-08-12)",
           "inv": "LOCKED 41(c): L1, L4 and L6 only", "sales": "LOCKED 41(c): L6 only"},
    "L4": {"l4_held": "export type Pull: L4-P1; the held read means something only in a push org "
                      "(bc_do_01_l4_held.py, the read's comment)",
           "a1_orders": "export type Pull, no order is pushed to an ERP: L4-P1", "a1_failed": "the same: L4-P1",
           "a1_waiting": "the same: L4-P1", "sales": "LOCKED 41(c): L6 only"},
    "L5": {"ow1_collections": f"{_ONE_INV}: L5-M2 (SuperCat's X5 job; whether the partner also sends one is NOT "
                              "CHECKED in the record)",
           "inv": "LOCKED 41(c): L1, L4 and L6 only", "sales": "LOCKED 41(c): L6 only"},
    "L6": {"l4_held": "no order export of any kind (export type blank): L6-T1; the held read means something only "
                      "in a push org", "a1_orders": "no order export: L6-T1", "a1_failed": "no order export: L6-T1",
           "a1_waiting": "no order export: L6-T1",
           "ow1_collections": f"{_ONE_INV}: L6-M2 (the client's daily bundle)"},
}
# the import-log event cap per client (from the November 10 census: blocks a day over six months, and the recent rate
# the November 6 and 10 reads showed); the guard allows up to read_guard.MAX_LIMIT
EVENTS = {"L1": {"ledger_counts": 500, "ledger_text": 500}, "L2": {"ledger_counts": 8000, "ledger_text": 4000},
          "L3": {"ledger_counts": 500, "ledger_text": 500}, "L4": {"ledger_counts": 500, "ledger_text": 500},
          "L5": {"ledger_counts": 15000, "ledger_text": 7000}, "L6": {"ledger_counts": 500, "ledger_text": 500}}


def window(read: str, to: str) -> tuple[str | None, str]:
    w = READS[read][1]
    end = (datetime.fromisoformat(to) + timedelta(days=1)).strftime("%Y-%m-%d")  # through the run day
    if isinstance(w, int):
        return (datetime.fromisoformat(to) - timedelta(days=w)).strftime("%Y-%m-%d"), end
    if isinstance(w, str) and w[:4].isdigit():
        return w, end
    return None, end


def bound(code: str, read: str, to: str, now: datetime | None = None) -> tuple[str, dict]:
    org = ORGS[code]
    frm, end = window(read, to)
    if read.startswith("ledger_"):
        sql = load_ledger.sql(org, frm, end, max_events=EVENTS[code][read], with_text=read == "ledger_text")
        return sql, read_guard.receipt(sql, org, now=now)
    binds = {"from": frm, "to": end} if ":from" in SQL[read] else {}
    win = {"a1_failed": ("orders", "created_at"), "a1_waiting": ("orders", "created_at"),
           "l4_held": ("orders", "submit_date"), "ot6_sent": ("audit_log_entries", "created_at")}.get(read)
    return read_guard.bind(SQL[read], org, window=win, binds=binds, now=now)


def plan_count() -> int:
    return sum(len(v) for v in PLAN.values())


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--to", required=True, help="the run day (ISO date); every window ends on it")
    p.add_argument("--bind-dir", type=Path, help="a private folder for bound_<read>_<org>.sql (never this repo)")
    a = p.parse_args(argv)
    if plan_count() > CEILING:
        print(f"refused: {plan_count()} reads is over the ceiling of {CEILING}")
        return 2
    if a.bind_dir:
        if HERE.parent.parent.parent in a.bind_dir.resolve().parents:
            print("refused: bound reads go to the private folder, never the repo")
            return 2
        a.bind_dir.mkdir(parents=True, exist_ok=True)
    for code, reads in PLAN.items():
        print(f"== {code} (org id: private key): {len(reads)} reads")
        for read in reads:
            sql, rc = bound(code, read, a.to)
            frm, end = window(read, a.to)
            lim = EVENTS[code].get(read)
            print(f"  {read:16} {READS[read][0][:60]:60} window {frm or READS[read][1] or 'now'} to {a.to}"
                  + (f"; LIMIT {lim} events" if lim else "") + f"  sha256 {rc['sha256']}")
            if a.bind_dir:
                (a.bind_dir / f"bound_{read}_{ORGS[code]}.sql").write_text(
                    read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n", encoding="utf-8")
        for read, why in OFF.get(code, {}).items():
            print(f"  off: {read:11} {why}")
    print(f"TOTAL {plan_count()} of {CEILING}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
