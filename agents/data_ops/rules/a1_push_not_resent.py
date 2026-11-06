"""A1 · Push failed, not resent (case DO-01). Meaning lines: RULES.md, A1."""

from __future__ import annotations

from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, day, day_range, fill, internal_note,
                    parse_ts, plural, template, window_days)

RULE_ID = "A1"
VERSION = "0.3"
CONTRACT = "BC-DO-01-L5"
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
LEFT JOIN orders o ON o.organization_id = :org_id
  AND o.is_submitted AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted, false)
  AND o.submit_date >= now() - interval '{LOOKBACK_DAYS} days'
  AND o.submit_date < now() - interval '{GRACE_HOURS} hours'
WHERE g.id = :org_id
GROUP BY g.export_type, o.order_type
LIMIT 50
"""

# v0.3, card v2 (plan/history/CONNECTOR_HEALTH.md; Kylor 2026-11-03: concrete, who has to do what). One row per order that
# has not reached the ERP, with the error text, so the card can group by what blocked it. Bind :org_id, :from, :to.
# The customer class is the client's to fix (an order cannot be sent without the customer's number: e.g. the X3
# exporter's validate_order; QuickBooks "Customer number is required"); after the customer is set up, the order's
# "Bill to code" must be filled before Resend (no code copies the number onto an existing order). ERP server errors
# and anything else go to support only. An order waiting over a day with no failure recorded is A1's blind spot:
# support note only. The error email goes out only after Order::MAX_EXPORT_ERRORS (3) failed tries.
ROWS_SQL = """
SELECT o.order_number, o.order_type, o.total, o.created_at, o.num_failures, o.export_errors,
       o.bill_to_company_name, o.customer_num, o.rep_first_name, o.rep_last_name
FROM orders o
WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
  AND NOT COALESCE(o.is_marked_deleted, false) AND o.created_at >= :from AND o.created_at < :to
  AND o.to_export AND NOT o.is_exported
ORDER BY o.created_at LIMIT 200
"""
MAX_TRIES = 3


def classify(error: str) -> str:
    t = (error or "").lower()
    if "customer number" in t or "customer_num" in t or "ipad-created customer" in t:
        return "customer"
    if "http" in t or "status code" in t or "timeout" in t or "timed out" in t or "connection" in t or " 50" in t:
        return "erp"
    return "other"


def _money(v: float) -> str:
    return f"${v:,.2f}"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def evaluate_rows(fx: dict) -> Result:
    """Card v2 path: the fixture lists the orders that have not reached the ERP."""
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    orders = fx.get("orders") or {}
    submitted = int(orders.get("submitted") or 0)
    facts: dict = {"window": {"from": first, "to": last},
                   "orders": {"submitted": f"{submitted:,}", "exported": f"{int(orders.get('exported') or 0):,}"},
                   "skipped": {"note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    org = fx["org"]
    if not org.get("push"):
        answer = card2("not_checked", F("headline_no_push"), happened=[T("happened_no_push")], checked=F("checked_no_push"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, ["no push exporter"])
    if submitted == 0:
        answer = card2("not_checked", F("headline_no_orders"), happened=[T("happened_no_orders")], checked=F("checked_no_orders"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    taken = set(fx.get("types_taken") or [])
    skip_nc = bool(org.get("skip_nonconfirmed"))
    rows, skipped = [], []
    for r in fx.get("stuck") or []:
        typ = r.get("type")
        if (taken and typ not in taken) or (skip_nc and typ != "Confirmed"):
            skipped.append(r)
        else:
            rows.append({**r, "cls": classify(r.get("error_text", ""))})
    if skipped:
        n = len(skipped)
        facts["skipped"] = {"count": n, "is": plural(n, "is", "are"), "it": plural(n, "it", "they"),
                            "isnt": plural(n, "isn't", "aren't")}
        facts["skipped"]["note"] = " " + F("skipped_note")
    cust = [r for r in rows if r["cls"] == "customer"]
    erp = [r for r in rows if r["cls"] == "erp"]
    other = [r for r in rows if r["cls"] == "other"]
    waiting = fx.get("waiting_no_failure") or []
    checked = F("checked")
    base = [f"submitted {submitted}; reached the ERP {orders.get('exported')}; not reached: no customer number {len(cust)}, "
            f"ERP server error {len(erp)}, other {len(other)}, type not taken {len(skipped)}; waiting with no failure {len(waiting)}"]

    def row_facts(r):
        return {"number": r["number"], "date": day(parse_ts(r["created"]), year=False), "customer": r.get("customer") or "a customer we couldn't read",
                "type": r.get("type") or "no order type", "total": _money(float(r.get("total") or 0)),
                "rep": (r.get("rep_name") or "").strip() or "a rep we couldn't read"}

    audience = "client"
    if cust:
        n = len(cust)
        dates = sorted(r["created"][:10] for r in cust)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        customers = {r.get("customer") for r in cust}
        emailed = sum(1 for r in cust if int(r.get("num_failures") or 0) >= MAX_TRIES)
        nc = len(customers)
        facts["cust"] = {"count": n, "noun": plural(n, "order", "orders"), "total": _money(sum(float(r["total"]) for r in cust)),
                         "their": plural(n, "its", "their"), "customers_have": plural(nc, "customer has", "customers have"),
                         "them": plural(n, "it", "them"), "they": plural(nc, "it", "they"), "have": plural(nc, "has", "have"),
                         "customers_were": plural(nc, "a customer", "customers"),
                         "when": f"on {day(parse_ts(dates[0]))}" if dates[0] == dates[-1] else f"between {f2} and {l2}",
                         "these": plural(n, "this order", "these orders"), "it_them": plural(n, "it", "them"),
                         "orders_word": plural(n, "order", "orders"), "emailed": emailed, "once": n - emailed}
        reps = {(r.get("rep_name") or "").strip() for r in cust}
        facts["cust"]["who_cap"] = next(iter(reps)) if len(reps) == 1 and "" not in reps else "Your reps"
        facts["cust"]["told"] = F("told_some") if emailed else ""
        found = []
        for r in cust:
            facts["row"] = row_facts(r)
            found.append(F("row"))
        tail = []
        if erp:
            facts["erp"] = {"count": len(erp), "noun": plural(len(erp), "order", "orders"),
                            "total": _money(sum(float(r["total"]) for r in erp)), "is": plural(len(erp), "is", "are")}
            tail.append(F("erp_line"))
        tail.append(F("else_fine"))
        # Client card, wireframe layout (Kylor 2026-11-03); how the alert email works stays in the support note.
        facts["cust"].update({"they_orders": plural(n, "it", "the orders"), "the_orders": plural(n, "the order", "the orders"),
                              "about": plural(n, "it", "these"), "some": " If only some, tell us which." if n > 1 else "",
                              "each_number": plural(nc, "the customer's number", "each customer's number"),
                              "number_word": plural(nc, "the customer's number", "each customer's number")})
        if not emailed:
            facts["cust"]["told"] = F("told_none")
        found3 = []
        for r in cust:
            facts["row"] = row_facts(r)
            found3.append(F("v3_row"))
        answer = card3("alert", F("v3_head"), F("v3_line"), F("v3_q"),
                       found_title=T("v3_found_title_one" if n == 1 else "v3_found_title"), found=found3,
                       self_serve=list(T("steps")), we_do=[F("v3_we_do")], tail=tail, checked=checked)
        outcome = ALERT
    elif erp or other:
        audience = "support"
        grp = erp or other
        dates = sorted(r["created"][:10] for r in grp)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        tries = sorted({int(r.get("num_failures") or 0) for r in grp})
        facts["erp"] = {"count": len(grp), "noun": plural(len(grp), "order", "orders"),
                        "total": _money(sum(float(r["total"]) for r in grp)), "first": f2, "last": l2,
                        "when": f"on {day(parse_ts(dates[0]))}" if dates[0] == dates[-1] else f"between {f2} and {l2}",
                        "tries": "once" if tries == [1] else "one or more times"}
        found = []
        for r in grp:
            facts["row"] = row_facts(r)
            found.append(F("row"))
        if erp:
            head, happened = "headline_erp_only", "happened_erp_only"
        else:  # neither a customer number nor the ERP's server: quote the exporter's own message, never a cause
            msgs = sorted({(r.get("error_text") or "").strip(' []"') for r in grp})
            facts["erp"]["error"] = msgs[0] if len(msgs) == 1 else f"{msgs[0]}\" and {len(msgs) - 1} other {plural(len(msgs) - 1, 'message', 'messages')}"
            head, happened = "headline_other", "happened_other"
        answer = card2("alert", F(head), happened=[F(happened)], found=found, checked=checked)
        outcome = ALERT
    else:
        answer = card2("nothing", T("headline_nothing"), happened=[T("happened_nothing")], checked=checked)
        outcome = NOTHING

    lines = []
    if rows or waiting:
        facts["note"] = {"cust": len(cust), "cust_total": _money(sum(float(r["total"]) for r in cust)), "erp": len(erp),
                         "erp_total": _money(sum(float(r["total"]) for r in erp)), "other": len(other),
                         "max": MAX_TRIES, "recipients": int(org.get("error_recipients") or 0),
                         "emailed": sum(1 for r in rows if int(r.get("num_failures") or 0) >= MAX_TRIES)}
        if rows:
            lines.append(F("note_class"))
        if cust:
            lines.append(T("note_no_backfill"))
        if rows and "error_recipients" in org:
            lines.append(F("note_email"))
        if erp and cust:
            facts["note"]["erp_list"] = _and([f"{r['number']} ({_money(float(r['total']))})" for r in erp])
            lines.append(F("note_erp"))
        if other:
            facts["note"]["other_list"] = _and([f"{r['number']} ({(r.get('error_text') or '')[:60]})" for r in other])
            lines.append(F("note_other"))
        if waiting:
            facts["note"]["waiting"] = _and([f"{w['number']} ({w.get('type')}, {_money(float(w['total']))}, since "
                                             f"{day(parse_ts(w['created']), year=False)}"
                                             f"{', no customer number' if w.get('has_customer_number') is False else ''})"
                                             for w in waiting])
            lines.append(F("note_waiting"))
    note = internal_note(CONTRACT, lines) if lines else ""
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, submitted, submitted, answer, base, rows, note, audience)


def conditions(fx: dict) -> set:
    """What holds for this org, for the not_checked lines' `when:` (checks/BC-DO-01/check.yml): orders pushed to an ERP,
    and which exporter."""
    org = fx.get("org") or {}
    push = bool(org.get("push"))
    code = str(org.get("code") or org.get("export_type") or "").lower()
    return ({"push", "erp"} if push else set()) | ({"netsuite"} if push and "netsuite" in code else set())


def evaluate(fx: dict) -> Result:
    res = evaluate_rows(fx) if "stuck" in fx else _evaluate_v02(fx)
    res.conditions = conditions(fx)
    return res


def _evaluate_v02(fx: dict) -> Result:
    # v0.2 path (sentence): the older fixtures carry counts per order type only.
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
