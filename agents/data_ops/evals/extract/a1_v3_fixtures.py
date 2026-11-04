"""A1 v0.3 fixtures (plan/history/CONNECTOR_HEALTH.md): orders that never reached the ERP, one row each with the error text,
from the reads of 2026-11-03 (private raw/live_2026-11-03/connectors_2026-11-03.json), under neutral names and numbers.

Nothing real is written: reps and customers get stand-ins (the same real name always gets the same stand-in, so
"two orders for one customer" survives), order numbers keep their shape with made-up digits, and error texts are the
exporter's own messages (no client data in them). Totals, types, dates and try counts are the real values.

Run from the repo root: python3 -I agents/data_ops/evals/extract/a1_v3_fixtures.py
"""

import json
import os
import pathlib

FX = pathlib.Path("agents/data_ops/evals/fixtures")
PRIVATE = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
SRC = json.loads((PRIVATE / "live_2026-11-03" / "connectors_2026-11-03.json").read_text(encoding="utf-8"))

REPS = ["Jordan Lee", "Sam Ortiz", "Casey Morgan", "Riley Chen", "Avery Brooks", "Drew Patel", "Morgan Hale",
        "Taylor Quinn", "Jamie Rivera", "Alex Moreno"]
CUSTOMERS = ["Harbor Home Co", "Maple Street Gallery", "Northfield & Co", "Cedar Lane Interiors", "Brightline Supply",
             "Willow Creek Homes", "Stonegate Living", "Bayview Design", "Oakridge Studio", "Fairhaven House",
             "Linden & Rowe", "Pinecrest Interiors", "Silverleaf Design", "Juniper Hall", "Marlow Living",
             "Ashford Rooms", "Kestrel & Co", "Elm Court Design", "Wren Interiors"]
HEADER = {
    "tables_read": {"orders": ["organization_id", "order_number", "order_type", "total", "created_at", "num_failures",
                               "export_errors", "to_export", "is_exported", "is_submitted", "order_state",
                               "bill_to_company_name", "customer_num", "rep_first_name", "rep_last_name"],
                    "organizations": ["id", "export_type (push or not; value not copied)", "skip_nonconfirmed_orders",
                                      "properties -> error_email_recipients (count only)"]},
    "sql": "rules/a1_push_not_resent.py ROWS_SQL v0.3 and a per-org count read (submitted, exported, waiting with and "
           "without a recorded failure, type states), one org per query, 2026-11-03",
    "window": "orders.created_at in [now()-30d, now()]",
    "pseudonyms": "Reps, customers and order numbers are neutral stand-ins (evals/extract/a1_v3_fixtures.py); totals, "
                  "types, dates, try counts and error texts are real.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Private raw/live_2026-11-03/connectors_2026-11-03.json.",
    "as_of": "2026-11-03 (DB clock)",
}


def neutral(rows, prefix):
    reps, custs, out = {}, {}, []
    for i, r in enumerate(rows):
        rep = reps.setdefault(r["rep"], REPS[len(reps)])
        cust = custs.setdefault(r["customer"], CUSTOMERS[len(custs)])
        num = r["number"].split("-")
        num[0] = f"{prefix}{REPS.index(rep) + 1}"
        num[2] = str(10 + i)
        out.append({"number": "-".join(num), "type": r["type"], "total": r["total"], "created": r["created"],
                    "num_failures": r.get("num_failures", 1), "error_text": r.get("error_text") or r.get("error"),
                    "customer": cust, "rep_name": rep,
                    "has_customer_number": (r["customer_num"] is not None) if "customer_num" in r
                    else "customer number" not in str(r.get("error_text") or r.get("error")).lower()})
    return out


def write(name, d):
    (FX / name).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


win = {"from": "2026-10-04", "to": "2026-11-03", "days": 30}
o = SRC["orgs"]

org_x3 = o["120"]
write("BC-DO-01-L5-failure.json", {
    "header": {**HEADER, "case": "BC-DO-01-L5", "part": "failure", "org": "F44",
               "expected": "ALERT (client): 18 orders, $272,712.42, never sent: no customer number (customers set up on "
                           "the iPad), Oct 16 to 21; 1 of them failed 3 times (error email sent), 17 once. 2 more "
                           "($28,301.92) failed on the ERP's server: support note only. 372 of 392 reached the ERP.",
               "evaluated": "392 of 392 orders sent"},
    "org": {"code": "X3", "push": True, "skip_nonconfirmed": False, "error_recipients": 3},
    "window": win, "read_status": "ok", "orders": {"submitted": 392, "exported": 372},
    "types_taken": ["Confirmed", "Container", "HFC", "Hold Future", "Quote", "Quote (rep approval)"],
    "stuck": neutral(org_x3["stuck"], "48"), "waiting_no_failure": []})

org_qb = o["227"]
failed = [r for r in org_qb["stuck"] if r.get("num_failures")]
waiting = [r for r in org_qb["stuck"] if not r.get("num_failures")]
for r in failed:
    r["error_text"] = r.get("error")
fail_rows = neutral(failed, "12")
wait_rows = neutral(waiting, "13")
for w in wait_rows:
    w.pop("error_text", None)
write("BC-DO-01-L5-mixed.json", {
    "header": {**HEADER, "case": "BC-DO-01-L5", "part": "mixed", "org": "F48",
               "expected": "ALERT (client): 1 Confirmed order, $8,800.00, failed once on 'Customer number is required'. "
                           "Support note: 1 more ($284.50, since Oct 8, no customer number) waits with no failure "
                           "recorded. 174 of 176 reached the ERP.",
               "evaluated": "176 of 176 orders sent"},
    "org": {"code": "QuickBooks", "push": True, "skip_nonconfirmed": False, "error_recipients": 1},
    "window": win, "read_status": "ok", "orders": {"submitted": 176, "exported": 174},
    "types_taken": ["Confirmed"], "stuck": fail_rows, "waiting_no_failure": wait_rows})

org_x1 = o["287"]
write("BC-DO-01-L5-other.json", {
    "header": {**HEADER, "case": "BC-DO-01-L5", "part": "other", "org": "F28",
               "expected": "ALERT (support only): 1 Confirmed order, $495.00, failed once on 'Warehouse custom field is "
                           "required'; not an ERP server error and not a customer number. 27 of 28 reached the ERP.",
               "evaluated": "28 of 28 orders sent"},
    "org": {"code": "X1", "push": True, "skip_nonconfirmed": False, "error_recipients": 1},
    "window": win, "read_status": "ok", "orders": {"submitted": 28, "exported": 27},
    "types_taken": ["Confirmed"], "stuck": neutral(org_x1["stuck"], "15"), "waiting_no_failure": []})

write("BC-DO-01-L5-counter.json", {
    "header": {**HEADER, "case": "BC-DO-01-L5", "part": "counterexample", "org": "F22",
               "expected": "SILENT: 31 of 31 orders reached the ERP (Confirmed and Hold for Confirmation).",
               "evaluated": "31 of 31 orders sent"},
    "org": {"code": "NetSuite", "push": True, "skip_nonconfirmed": False},
    "window": win, "read_status": "ok", "orders": {"submitted": 31, "exported": 31},
    "types_taken": ["Confirmed", "Hold for Confirmation"], "stuck": [], "waiting_no_failure": []})
print("A1 v0.3 fixtures written")
