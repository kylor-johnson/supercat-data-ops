"""A1 · Push failed, not resent (case DO-01). Meaning lines: RULES.md, A1."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, day_range, parse_ts, window_days

RULE_ID = "A1"
VERSION = "0.1"
QUESTION = "Did my submitted orders reach my ERP?"
LOOKBACK_DAYS = 180
GRACE_HOURS = 24

# The live read, one org per run. Bind :org_id. Push = an export type other than
# '' and 'Pull' (supercat_server app/services/order_exporting.rb:2-12, :116-118).
# Denominator: active submitted orders with at least one failed send in the window.
LIVE_SQL = f"""
SELECT
  g.export_type,
  (COALESCE(g.export_type, '') NOT IN ('', 'Pull')) AS push,
  count(o.id) AS in_scope,
  count(o.id) FILTER (WHERE o.to_export AND NOT o.is_exported) AS stuck,
  bool_and(o.num_failures = 1) FILTER (WHERE o.to_export AND NOT o.is_exported) AS all_one_attempt,
  min(o.submit_date) FILTER (WHERE o.to_export AND NOT o.is_exported) AS first_submit,
  max(o.submit_date) FILTER (WHERE o.to_export AND NOT o.is_exported) AS last_submit,
  (SELECT count(*) FROM orders x WHERE x.organization_id = g.id AND x.is_submitted
     AND x.submit_date >= now() - interval '{LOOKBACK_DAYS} days'
     AND x.submit_date < now() - interval '{GRACE_HOURS} hours') AS submitted
FROM organizations g
LEFT JOIN orders o ON o.organization_id = g.id
  AND o.is_submitted AND o.num_failures >= 1
  AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted, false)
  AND o.submit_date >= now() - interval '{LOOKBACK_DAYS} days'
  AND o.submit_date < now() - interval '{GRACE_HOURS} hours'
WHERE g.id = :org_id
GROUP BY g.id, g.export_type
"""


def evaluate(fx: dict) -> Result:
    org = fx["org"]
    groups = fx.get("order_groups", [])
    days = window_days(fx["header"].get("window", ""), LOOKBACK_DAYS)

    if not org.get("export_type") or not org.get("push"):
        submitted = sum(g.get("n", 0) for g in groups)
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, submitted,
            "NOT CHECKED: no order push to an ERP is configured for your account, so this "
            f"check did not run (evaluated 0 of {submitted} submitted orders in the last {days} days).",
            ["export type is blank or Pull: push not configured"],
        )

    in_scope = sum(g["n"] for g in groups if g["num_failures"] >= 1)
    if in_scope == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            "NOT CHECKED: no order had a failed send to your ERP in the last "
            f"{days} days, so there was nothing to check (evaluated 0 of 0).",
        )

    summary = fx.get("stuck_summary") or {}
    stuck = int(summary.get("stuck", 0))
    if stuck == 0:
        return Result(
            RULE_ID, VERSION, NOTHING, in_scope, in_scope,
            f"Nothing to report: every order with a failed send in the last {days} days reached "
            f"your ERP later (evaluated {in_scope} of {in_scope}, none found still waiting).",
        )

    stuck_groups = [g for g in groups if not g["is_exported"]]
    one_attempt = all(g["num_failures"] == 1 for g in stuck_groups)
    first, last = day_range(parse_ts(summary["first_submit"]), parse_ts(summary["last_submit"]))
    verb = "failed on their one attempt to reach" if one_attempt else "failed to reach"
    return Result(
        RULE_ID, VERSION, ALERT, in_scope, in_scope,
        f"{stuck} orders submitted between {first} and {last} {verb} your ERP and have not "
        f"reached it since (evaluated {in_scope} of {in_scope} orders with a failed send in "
        f"the last {days} days).",
        [f"{stuck} stuck, one attempt each: {one_attempt}"],
    )
