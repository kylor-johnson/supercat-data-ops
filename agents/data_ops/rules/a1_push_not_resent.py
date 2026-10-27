"""A1 · Push failed, not resent (case DO-01). Meaning lines: RULES.md, A1."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, day_range, parse_ts, window_days

RULE_ID = "A1"
VERSION = "0.2"
QUESTION = "Did my submitted orders reach my ERP?"
LOOKBACK_DAYS = 180
GRACE_HOURS = 24

# The live read, one org per run. Bind :org_id. Push = an export type other than
# '' and 'Pull' (supercat_server app/services/order_exporting.rb:2-12, :116-118).
# One row per order type: an order type is accepted when the org exported at least one
# order of that type in the window. Stuck orders of a type the ERP never accepted are not
# counted: resending cannot land them ("must be Confirmed" refusals, order_exporting.rb:110-114).
LIVE_SQL = f"""
SELECT
  g.export_type,
  (COALESCE(g.export_type, '') NOT IN ('', 'Pull')) AS push,
  o.order_type,
  count(o.id) AS submitted,
  count(o.id) FILTER (WHERE o.is_exported) AS exported,
  count(o.id) FILTER (WHERE o.num_failures >= 1) AS failed,
  count(o.id) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported) AS stuck,
  count(o.id) FILTER (WHERE o.num_failures = 1 AND o.to_export AND NOT o.is_exported) AS stuck_one_attempt,
  min(o.submit_date) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported) AS first_stuck,
  max(o.submit_date) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported) AS last_stuck
FROM organizations g
LEFT JOIN orders o ON o.organization_id = g.id
  AND o.is_submitted AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted, false)
  AND o.submit_date >= now() - interval '{LOOKBACK_DAYS} days'
  AND o.submit_date < now() - interval '{GRACE_HOURS} hours'
WHERE g.id = :org_id
GROUP BY g.export_type, o.order_type
"""


def evaluate(fx: dict) -> Result:
    org = fx["org"]
    days = window_days(fx["header"].get("window", ""), LOOKBACK_DAYS)

    if not org.get("export_type") or not org.get("push"):
        submitted = sum(g.get("n", 0) for g in fx.get("order_groups", []))
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, submitted,
            "NOT CHECKED: no order push to an ERP is configured for your account, so this "
            f"check did not run (evaluated 0 of {submitted} submitted orders in the last {days} days).",
            ["export type is blank or Pull: push not configured"],
        )

    types = fx["order_types"]
    in_scope = sum(t["failed"] for t in types)
    if in_scope == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            "NOT CHECKED: no order had a failed send to your ERP in the last "
            f"{days} days, so there was nothing to check (evaluated 0 of 0).",
        )

    counted = [t for t in types if t["exported"] > 0 and t["stuck"] > 0]
    not_counted = sum(t["stuck"] for t in types if t["exported"] == 0)
    stuck = sum(t["stuck"] for t in counted)
    if not_counted == 1:
        skipped = ("; 1 is of an order type your ERP has taken none of in that time, so it is "
                   "not counted")
    elif not_counted:
        skipped = (f"; {not_counted} are order types your ERP has taken none of in that time, so "
                   "they are not counted")
    else:
        skipped = ""
    facts = [f"counted {stuck}, not counted {not_counted} (order type never exported in the window)"]

    if stuck == 0:
        return Result(
            RULE_ID, VERSION, NOTHING, in_scope, in_scope,
            f"Nothing to report: every order with a failed send in the last {days} days reached "
            f"your ERP later (evaluated {in_scope} of {in_scope}, none found still waiting{skipped}).",
            facts,
        )

    one_attempt = all(t["stuck_one_attempt"] == t["stuck"] for t in counted)
    first, last = day_range(min(parse_ts(t["first_stuck"]) for t in counted),
                            max(parse_ts(t["last_stuck"]) for t in counted))
    one = stuck == 1
    attempt = "its one attempt" if one else "their one attempt"
    verb = f"failed on {attempt} to reach" if one_attempt else "failed to reach"
    noun, have = ("order", "has") if one else ("orders", "have")
    when = f"on {last}" if one else f"between {first} and {last}"
    return Result(
        RULE_ID, VERSION, ALERT, in_scope, in_scope,
        f"{stuck} {noun} submitted {when} {verb} your ERP and {have} not "
        f"reached it since (evaluated {in_scope} of {in_scope} orders with a failed send in "
        f"the last {days} days{skipped}).",
        facts,
    )
