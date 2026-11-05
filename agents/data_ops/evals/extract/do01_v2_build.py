# Historic fleet read (2026-10-27), kept as a dated record: rules/read_guard.py refuses it (many orgs); a fleet read needs Kylor's yes.
"""Writes the DO-01 failure fixture for rule A1 v0.2 from the SQL result captured on 2026-10-27.

A1 v0.2 counts a stuck order only when its order type is one the org's ERP accepted at least once
in the window. The fixture org holds both kinds: stuck Confirmed orders (the ERP took 37) and stuck
Wish List, Quote and HFC orders (the ERP took none).

Source rows are kept privately, outside data_ops/, in the directory named by $DATAOPS_RAW
(default ~/scratch/dataops/private/raw), file do01_v2_rows.json. Grouped by order type; no order
ids, numbers, names, addresses or error texts were selected.
Run: python3 -I agents/data_ops/evals/extract/do01_v2_build.py  (from the repo root)
"""
import json
import os
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[1] / "fixtures"
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
SRC = json.loads((RAW / "do01_v2_rows.json").read_text())

SQL = """WITH o AS (SELECT o.organization_id AS org, g.export_type, o.order_type, o.is_exported, o.to_export, o.num_failures, o.submit_date
      FROM orders o JOIN organizations g ON g.id = o.organization_id
      WHERE o.organization_id IN (<active push orgs with a stuck order>)
        AND COALESCE(g.export_type,'') NOT IN ('', 'Pull') AND o.is_submitted
        AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted,false)
        AND o.submit_date >= now() - interval '180 days' AND o.submit_date < now() - interval '24 hours')
SELECT org, export_type, order_type, count(*) AS submitted, count(*) FILTER (WHERE is_exported) AS exported,
  count(*) FILTER (WHERE num_failures >= 1) AS failed,
  count(*) FILTER (WHERE num_failures >= 1 AND NOT is_exported AND to_export) AS stuck,
  count(*) FILTER (WHERE num_failures = 1 AND NOT is_exported AND to_export) AS stuck_one_attempt,
  min(submit_date) FILTER (WHERE num_failures >= 1 AND NOT is_exported AND to_export) AS first_stuck,
  max(submit_date) FILTER (WHERE num_failures >= 1 AND NOT is_exported AND to_export) AS last_stuck
FROM o GROUP BY 1,2,3 ORDER BY 1, 4 DESC LIMIT 60"""

rows = SRC["rows"]
failed = sum(r["failed"] for r in rows)
accepted = [r for r in rows if r["exported"] > 0]
counted = sum(r["stuck"] for r in accepted)
not_counted = sum(r["stuck"] for r in rows if r["exported"] == 0)

fixture = {
    "header": {
        "case": "DO-01",
        "part": "failure",
        "expected": (f"ALERT: {counted} Confirmed orders failed one push and are still unexported. "
                     f"{not_counted} more stuck orders (Wish List, Quote, HFC) are not counted: the ERP "
                     "accepted none of those order types in the window."),
        "as_of": SRC["as_of"],
        "tables_read": {
            "orders": ["organization_id", "is_submitted", "submit_date", "to_export", "is_exported",
                       "num_failures", "is_marked_deleted", "order_state", "order_type"],
            "organizations": ["id", "export_type"],
        },
        "sql": SQL,
        "window": "submit_date in [now()-180d, now()-24h]",
        "row_count": len(rows),
        "evaluated": (f"evaluated {failed} of {failed} orders with num_failures >= 1 for F1 in the window; "
                      f"{counted} stuck of an accepted order type, {not_counted} stuck of a type the ERP never accepted"),
        "rule_basis": ("A1 v0.2: an order type is accepted when the org exported at least one order of that "
                       "type in the window. 'Must be Confirmed' refusals come from skip_nonconfirmed_orders "
                       "being off (supercat_server app/services/order_exporting.rb:110-114); resending cannot fix them."),
        "pseudonyms": "Org ids -> F<n>.",
        "fixture_run": "This is a frozen fixture, never a customer alert.",
        "raw_source": "Raw source rows are kept privately, outside data_ops/; this fixture holds the de-identified copy.",
        "org": "F1",
        "replaces": "The 2026-10-27 00:22Z DO-01 failure, which counted all 12 stuck orders regardless of type.",
    },
    "org": {"id": "F1", "export_type": SRC["export_type"], "push": True},
    "order_types": rows,
}
(OUT / "DO-01-failure.json").write_text(json.dumps(fixture, indent=2) + "\n")
print(fixture["header"]["evaluated"])
