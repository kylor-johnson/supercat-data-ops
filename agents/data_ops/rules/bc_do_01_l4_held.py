"""BC-DO-01, class L4 · Orders stored but held back from the ERP. Meaning lines: RULES.md (OT1-L4)."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, card, check_banned, day, day_range, fill, parse_ts, plural, template

RULE_ID = "OT1-L4"
VERSION = "0.2"
CONTRACT = "BC-DO-01-L4"
QUESTION = "Is any order my reps sent stored but held back from my ERP?"

# The live read, one org per run. Bind :org_id, :from (default: 2026-08-13, the day after the last
# guard change) and :to. Only meaningful in a push org (export_type not blank and not Pull): there,
# to_export is set true at creation and set false only by Orders::Create#hold_from_export, so
# NOT to_export AND NOT is_exported is an order the server stored and never sends. In an org with no
# exporter, or with Pull, every order can read false and nothing can be said (ORDER_TRUTH.md §3.5).
# The hold reason is written only to Rollbar, never to the order: no sentence names one.
# The order page's Resend (orders_controller#resend_order) does not send a held order:
# OrderExporting.export_order? requires to_export (supercat_server 1ee67b8).
LIVE_SQL = """
SELECT
  (COALESCE(g.export_type, '') NOT IN ('', 'Pull')) AS push,
  count(o.id) AS submitted,
  count(o.id) FILTER (WHERE o.is_exported) AS exported,
  count(o.id) FILTER (WHERE NOT o.to_export AND NOT o.is_exported) AS held,
  (SELECT json_agg(json_build_object('n', h.order_number, 'uuid', h.uuid, 'submit', h.submit_date,
                                     'created', h.created_at, 'total', h.total, 'type', h.order_type))
     FROM (SELECT * FROM orders x
            WHERE x.organization_id = :org_id AND x.is_submitted AND x.order_state = 'active'
              AND NOT COALESCE(x.is_marked_deleted, false)
              AND x.submit_date >= :from AND x.submit_date < :to
              AND NOT x.to_export AND NOT x.is_exported
            ORDER BY x.submit_date LIMIT 20) h) AS held_rows
FROM organizations g
LEFT JOIN orders o ON o.organization_id = g.id
  AND o.is_submitted AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted, false)
  AND o.submit_date >= :from AND o.submit_date < :to
WHERE g.id = :org_id
GROUP BY g.export_type
LIMIT 1
"""
# Per held row, a second read (one per order): other orders with the same uuid, and with the same base
# number (the number without its -n suffix), with their type, created_at, to_export and is_exported.
# An earlier copy with is_exported = true means the ERP already holds a version of that order.


def money(value: float) -> str:
    return f"${value:,.2f}"


def evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    orders = fx.get("orders") or {}
    submitted = int(orders.get("submitted") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "orders": {"submitted": f"{submitted:,}"}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if fx.get("read_status", "ok") != "ok":
        answer = card("not_checked", F("headline_read_failed"), [T("body_read_failed")], checked=F("checked_read_failed"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, [f"read status: {fx['read_status']}"])
    if not (fx.get("export") or {}).get("push"):
        answer = card("not_checked", F("headline_no_push"), [T("body_no_push")], checked=F("checked_no_push"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, ["no push exporter: held state not readable"])
    if submitted == 0:
        answer = card("not_checked", F("headline_no_orders"), [T("body_no_orders")], checked=F("checked_no_orders"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    held = fx.get("held") or []
    base = [f"submitted {submitted}; exported {orders.get('exported')}; held and not sent {len(held)}"]
    if not held:
        answer = card("nothing", T("headline_nothing"), [T("body_nothing")], checked=F("checked"))
        outcome = NOTHING
    else:
        n = len(held)
        facts["held"] = {"count": n, "noun": plural(n, "order", "orders"), "was": plural(n, "was", "were"),
                         "cap": plural(n, "It was", "They were")}
        rows, unsent, earlier = [], 0, 0
        for h in held:
            facts["row"] = {"date": day(parse_ts(h["submitted"])), "total": money(float(h.get("total") or 0)),
                            "type": f"{h['type']} order" if h.get("type") else "order with no order type"}
            if h.get("earlier_copy_sent"):
                facts["row"]["earlier"] = day(parse_ts(h["earlier_copy_sent"]))
                rows.append(F("row_earlier"))
                earlier += 1
            else:
                rows.append(F("row"))
                unsent += 1
        facts["release"] = {"ref": plural(unsent, "it", "each one")}
        steps = [fill(x, facts)[0] for x in T("steps_release")] if unsent else []
        if earlier:
            steps += [fill(x, facts)[0] for x in T("steps_earlier")]
        answer = card("alert", F("headline_alert"), [F("body_alert")], steps, rows,
                      T("rows_title_one" if n == 1 else "rows_title"), checked=F("checked"))
        outcome = ALERT
        base.append(f"held with an earlier copy sent to the ERP {earlier}; held with no copy sent {unsent}")
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, submitted, submitted, answer, base, fx.get("held") or [])
