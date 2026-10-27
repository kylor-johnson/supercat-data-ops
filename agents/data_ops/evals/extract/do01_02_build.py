"""Writes DO-01 and DO-02 fixtures from the SQL results captured on 2026-10-27 00:22Z.

Source rows are kept privately, outside data_ops/, in the directory named by
$DATAOPS_RAW (default ~/scratch/dataops/private/raw), file do01_02_rows.json.
No order ids, order numbers, names, addresses or emails were selected.
Run: python3 -I agents/data_ops/evals/extract/do01_02_build.py  (from the repo root)
"""
import json
import os
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[1] / "fixtures"
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
ROWS = json.loads((RAW / "do01_02_rows.json").read_text())
RAW_NOTE = "Raw source rows are kept privately, outside data_ops/; this fixture holds the de-identified copy."
AS_OF = "2026-10-27T00:22Z (DB now(); 2026-10-26 evening US time)"
EXCL = "(5,6,13,43,81,82,85,101,106,129,143,145,154,172,173,174,178,179,180,183,251,254,267,270,271,280,281)"
NOTE = ("Frozen fixture, never a customer alert. Rows are GROUPED as the SQL returned them "
        "(n = orders sharing the same values); there is no per-order row.")
CODE = ("Push = organizations.export_type maps to an exporter whose push? is true "
        "(every type except 'Pull'; '' or NULL = no exporter) - app/services/order_exporting.rb:150-160. "
        "A failed push sets num_failures+1 and appends export_errors; is_exported stays false "
        "(order_exporting.rb:44-50). No job retries a failed order on its own; scope to_export stops at "
        "num_failures < MAX_EXPORT_ERRORS = 3 (app/models/order.rb:46,82-85).")

SQL_STUCK = f"""SELECT o.organization_id, g.shortname, g.name, g.export_type, count(*) AS stuck, sum(o.total) AS stuck_value, min(o.submit_date) AS first_sub, max(o.submit_date) AS last_sub
FROM orders o JOIN organizations g ON g.id=o.organization_id
WHERE g.sandbox_of_id IS NULL AND o.is_submitted AND o.to_export AND NOT o.is_exported AND o.num_failures >= 1
  AND o.submit_date >= now() - interval '180 days' AND o.submit_date < now() - interval '24 hours'
  AND coalesce(o.is_marked_deleted,false)=false AND o.order_state='active'
GROUP BY 1,2,3,4 ORDER BY stuck_value DESC NULLS LAST LIMIT 30
-- shortname/name were read only to exclude test orgs; they are not in this fixture."""

SQL_ERRORS = """SELECT o.organization_id, o.num_failures, o.is_exported, left(regexp_replace(o.export_errors, '\\s+', ' ', 'g'), 260) AS err, count(*) AS n
FROM orders o JOIN organizations g ON g.id=o.organization_id
WHERE g.sandbox_of_id IS NULL AND o.organization_id IN (<8 candidate push orgs incl. F1, F4>)
  AND o.submit_date >= now() - interval '180 days' AND o.num_failures >= 1
GROUP BY 1,2,3,4 ORDER BY 1, n DESC LIMIT 60"""

SQL_NOPUSH = f"""SELECT o.organization_id, g.shortname, g.export_type, count(*) AS n, count(*) FILTER (WHERE NOT o.is_exported) AS unexported, count(*) FILTER (WHERE o.to_export) AS to_export_true, max(o.num_failures) AS maxf
FROM orders o JOIN organizations g ON g.id=o.organization_id
WHERE g.sandbox_of_id IS NULL AND (g.export_type IS NULL OR g.export_type='')
  AND g.id NOT IN {EXCL}
  AND o.is_submitted AND o.submit_date >= now() - interval '30 days' AND o.submit_date < now() - interval '24 hours'
GROUP BY 1,2,3 ORDER BY n DESC LIMIT 10"""

SQL_CUST = f"""SELECT o.organization_id, g.export_type, o.is_exported, count(*) AS n, min(o.submit_date) AS first_sub, max(o.submit_date) AS last_sub,
  left(substring(o.export_errors from '(?i)(customer[^"]{{0,160}})'), 170) AS snippet
FROM orders o JOIN organizations g ON g.id=o.organization_id
WHERE g.sandbox_of_id IS NULL AND o.organization_id NOT IN (<org holding most stuck value>, <test org>)
  AND o.submit_date >= now() - interval '180 days' AND o.num_failures >= 1
  AND o.export_errors ~* '(customer[^"]{{0,80}}(not found|cannot be found|does not exist|no records|invalid|not exist))|(Customer P)|(Customer O)'
GROUP BY 1,2,3,7 ORDER BY n DESC LIMIT 30"""

ORDERS_COLS = ["organization_id", "is_submitted", "submit_date", "to_export", "is_exported",
               "num_failures", "export_errors", "is_marked_deleted", "order_state", "total"]


def header(case, part, sql, window, rows, evaluated, expected, cols=None, **extra):
    h = {
        "case": case, "part": part, "expected": expected, "as_of": AS_OF,
        "tables_read": {"orders": cols or ORDERS_COLS, "organizations": ["id", "export_type", "sandbox_of_id"]},
        "sql": sql, "window": window, "row_count": rows, "evaluated": evaluated,
        "code_basis": CODE, "note": NOTE, "raw_source": RAW_NOTE,
        "exclusions": f"sandbox_of_id IS NOT NULL, and 27 test/demo orgs {EXCL}; for DO-01/02 also the org holding most stuck order value.",
    }
    h.update(extra)
    return h


def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2) + "\n")
    print("wrote", name)


# DO-01 failure: F1, push org, orders unpushed > 24 h after a failed push.
f1_err = ROWS["F1_order_groups"]
write("DO-01-failure.json", {
    "header": header("DO-01", "failure", [SQL_STUCK, SQL_ERRORS], "submit_date in [now()-180d, now()-24h]", 6,
                     "evaluated 13 of 13 orders with num_failures >= 1 for F1 in the window; 12 match (unexported, active, not deleted)",
                     "ALERT: 12 orders in a push org (StdJSONv2) failed one push and are still unexported 53 to 125 days later. None was retried (num_failures = 1 on all 12).",
                     org="F1"),
    "org": {"id": "F1", "export_type": "StdJSONv2", "push": True},
    "stuck_summary": ROWS["F1_stuck_summary"],
    "order_groups": [dict(organization_id="F1", **r) for r in f1_err],
})

# DO-01 counter: F2, no ERP configured.
write("DO-01-counter.json", {
    "header": header("DO-01", "counter", SQL_NOPUSH, "submit_date in [now()-30d, now()-24h]", 1,
                     "evaluated 0 of 317 submitted orders: export_type is '' so no exporter exists and the rule does not apply",
                     "NOT CHECKED, saying \"no push is configured\" (CONTRACT: Push not configured -> A1 NOT CHECKED). All 317 orders are is_exported=false, which is normal here, not a failure.",
                     cols=["organization_id", "is_submitted", "submit_date", "to_export", "is_exported", "num_failures"], org="F2",
                     window_caveat="The window is 30 days, not the failure's 180, to keep the query small."),
    "org": {"id": "F2", "export_type": "", "push": False},
    "order_groups": [dict(organization_id="F2", **r) for r in ROWS["F2_order_groups"]],
})

# DO-02 failure: F3, push failed because the customer is missing in the ERP.
miss = "Customer No. of table Sales Header contains a value ({}) that cannot be found in the related table (Customer).  CorrelationId:  {}"
f3 = ROWS["F3_orders"]
write("DO-02-failure.json", {
    "header": header("DO-02", "failure", [SQL_CUST, SQL_ERRORS], "submit_date >= now()-180d", 4,
                     "evaluated 4 of 4 orders whose export_errors name a missing ERP customer (outside the excluded orgs)",
                     "ALERT, classified as customer missing in the ERP (a data fix, not a retry). Caveat: all 4 were exported later (is_exported now true), so the rule must classify from export_errors; a rule that only reads currently unexported orders sees nothing here.",
                     org="F3", retry_history="export_errors accumulates one entry per failed attempt, so the count is known; attempt times are not stored."),
    "org": {"id": "F3", "export_type": "WebSan", "push": True},
    "orders": [{"organization_id": "F3", "order": f"F3-O{i+1}", "submit_date": s, "num_failures": nf, "is_exported": True,
                "error_snippet": miss.format(code, corr), "erp_customer_code": code}
               for i, (s, nf, code, corr) in enumerate(f3)],
})

# DO-02 counter: F4, one transient failure, then pushed.
write("DO-02-counter.json", {
    "header": header("DO-02", "counter", SQL_ERRORS, "submit_date >= now()-180d", 1,
                     "evaluated 8 of 8 orders in F4 whose only error is a 503",
                     "SILENT: each failed once on 503 Service Unavailable and is now exported (num_failures = 1, is_exported = true).",
                     org="F4",
                     retry_history="Order rows show the end state only; how the second push was triggered is not recorded."),
    "org": {"id": "F4", "export_type": "StdJSONv2", "push": True},
    "order_groups": [dict(organization_id="F4", **r) for r in ROWS["F4_order_groups"]],
})
