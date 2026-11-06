"""BC-DO-01, class L4 · Orders stored but held back from the ERP. Meaning lines: RULES.md (OT1-L4)."""

from __future__ import annotations

import re

from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, check_banned, day, day_range, fill, internal_note, parse_ts,
                    plural, template)

RULE_ID = "OT1-L4"
VERSION = "0.4"
CONTRACT = "BC-DO-01-L4"
QUESTION = "Is any order my reps sent stored but held back from my ERP?"

# The live read, one org per run. Bind :org_id, :from (default: 2026-08-13, the day after the last
# guard change) and :to. Only meaningful in a push org (export_type not blank and not Pull): there,
# to_export is set true at creation and set false only by Orders::Create#hold_from_export, so
# NOT to_export AND NOT is_exported is an order the server stored and never sends. In an org with no
# exporter, or with Pull, every order can read false and nothing can be said (plan/history/ORDER_TRUTH.md §3.5).
# The hold reason is written only to Rollbar, never to the order: no sentence names one.
# The order page's Resend (orders_controller#resend_order) does not send a held order:
# OrderExporting.export_order? requires to_export (supercat_server 1ee67b8).
LIVE_SQL = """
SELECT
  (COALESCE(g.export_type, '') NOT IN ('', 'Pull')) AS push,
  COALESCE(g.skip_nonconfirmed_orders, false) AS skip_nonconfirmed,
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
LEFT JOIN orders o ON o.organization_id = :org_id
  AND o.is_submitted AND o.order_state = 'active' AND NOT COALESCE(o.is_marked_deleted, false)
  AND o.submit_date >= :from AND o.submit_date < :to
WHERE g.id = :org_id
GROUP BY g.export_type, g.skip_nonconfirmed_orders
LIMIT 1
"""
# Per held row, a second read (one per order): other orders with the same uuid, and with the same base
# number (the number without its -n suffix), with their type, created_at, to_export and is_exported.
# An earlier copy with is_exported = true means the ERP already holds a version of that order.
#
# v0.3, card v2 (plan/history/CARD_V2.md, Kylor: "if it is marked as do not send to the ERP, why would we call that out?"):
# a hold is SuperCat's server guessing, so only a hold that looks like a real order reaches the client: a non-zero
# total, an order type (one the ERP took in the window, when fx["types"] has the counts), no earlier copy the ERP
# already has, and a customer not named as a test. It is asked as one yes/no question per order, with the rep and
# the customer named (rep_first_name, rep_last_name, bill_to_company_name on the orders row). Any other hold goes
# to the note for support only, and the client's "What we checked" line counts it as not counted.
#
# v0.4 (Kylor 2026-11-03, "many firms don't want quotes going to their ERP"): the org setting
# skip_nonconfirmed_orders is read (OrderExporting.export_order?: with it on, only Confirmed orders are sent; it is
# the only per-org order-type rule, Verified supercat_server e9ef59a; the NetSuite exporter has none). A held order
# of a type the org does not send is not flagged. And every L4 alert is for support only until the held orders are
# explained: the two found (F37, F38) were made by one batch on 14 Aug, not by the submit path, and are the only
# Quotes at their orgs the ERP did not take (749 of 750, 646 of 647). A client sees nothing from this check yet.


TEST = re.compile(r"(?i)\btest")


def money(value: float) -> str:
    return f"${value:,.2f}"


def looks_real(h: dict, types: dict | None, skip_nonconfirmed: bool = False) -> tuple[bool, str]:
    """(flag it?, why not). Kylor 2026-11-03: flag a hold only when it looks like a real order the ERP should get."""
    if skip_nonconfirmed and h.get("type") != "Confirmed":
        return False, "the org sends only Confirmed orders"
    if h.get("earlier_copy_sent"):
        return False, "repeat"
    if not float(h.get("total") or 0):
        return False, "zero"
    if not h.get("type"):
        return False, "no type"
    if TEST.search(str(h.get("customer") or "")):
        return False, "test"
    if types and h["type"] in types and not int(types[h["type"]].get("exported") or 0):
        return False, "type the ERP never took"
    return True, ""


def evaluate(fx: dict) -> Result:
    res = _evaluate(fx)
    if (fx.get("export") or {}).get("push"):  # the held state was read: checks/BC-DO-01/check.yml `when: held`
        res.conditions = {"held", "erp"}
    return res


def _evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    orders = fx.get("orders") or {}
    submitted = int(orders.get("submitted") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "orders": {"submitted": f"{submitted:,}"},
                   "repeat": {"note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if fx.get("read_status", "ok") != "ok":
        answer = card2("not_checked", F("headline_read_failed"), happened=[T("happened_read_failed")],
                       checked=F("checked_read_failed"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, [f"read status: {fx['read_status']}"])
    if not (fx.get("export") or {}).get("push"):
        answer = card2("not_checked", F("headline_no_push"), happened=[T("happened_no_push")], checked=F("checked_no_push"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, ["no push exporter: held state not readable"])
    if submitted == 0:
        answer = card2("not_checked", F("headline_no_orders"), happened=[T("happened_no_orders")],
                       checked=F("checked_no_orders"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    held = fx.get("held") or []
    types = fx.get("types")
    real, kept = [], []
    for h in held:
        ok, why = looks_real(h, types, bool((fx.get("export") or {}).get("skip_nonconfirmed")))
        (real if ok else kept).append((h, why))
    base = [f"submitted {submitted}; exported {orders.get('exported')}; held and not sent {len(held)}; "
            f"flagged to the client {len(real)}; kept to the support note {len(kept)}"]

    def row_facts(h: dict) -> dict:
        typ = h.get("type")
        return {"number": h["number"], "date": day(parse_ts(h["submitted"])), "total": money(float(h.get("total") or 0)),
                "type": typ or "order", "type_lower": (typ or "order").lower(), "type_or_none": f"type {typ}" if typ else "no order type",
                "customer": h.get("customer") or "a customer we couldn't read",
                "rep_name": (h.get("rep_name") or "").strip() or "the rep",
                "stored": day(parse_ts(h["stored"])) if h.get("stored") else "a date we couldn't read"}

    repeats = [h for h, why in kept if why == "repeat"]
    if repeats:
        n = len(repeats)
        facts["repeat"] = {"count": n, "copy": plural(n, "copy", "copies"), "orders": plural(n, "an order", "orders"),
                           "is": plural(n, "is", "are")}
        facts["repeat"]["note"] = " " + F("repeat_note")
    checked = F("checked")

    note_lines: list[str] = []
    if not real:
        answer = card2("nothing", T("headline_nothing_kept" if kept else "headline_nothing"), happened=[T("happened_nothing")],
                       checked=checked)
        outcome = NOTHING
    else:
        n = len(real)
        facts["held"] = {"count": n, "it_them": plural(n, "it", "them")}
        found, ask, self_serve = [], [], []
        for h, _ in real:
            facts["row"] = row_facts(h)
            found.append(F("row"))
            ask.append(F("ask"))
        reps = {row_facts(h)["rep_name"] for h, _ in real}
        if len(reps) == 1 and "the rep" not in reps:
            facts["row"] = row_facts(real[0][0])
            self_serve.append(F("step_check"))
        facts["row"] = row_facts(real[0][0])
        head, happened = ("headline_one", "happened_one") if n == 1 else ("headline_many", "happened_many")
        answer = card2("alert", F(head), happened=[F(happened)], found=found, ask=ask, self_serve=self_serve,
                       we_do=[F("we_do")], checked=checked)
        outcome = ALERT
    if held:
        facts["note"] = {"real": len(real), "kept": len(kept)}
        note_lines.append(fill(T("note_class"), facts)[0])
        for h, _ in real:
            facts["row"] = row_facts(h)
            note_lines.append(F("note_rule"))
            t = (types or {}).get(h["type"])
            if t:
                facts["row"].update({"type_exported": f"{int(t['exported']):,}", "type_submitted": f"{int(t['submitted']):,}"})
                note_lines.append(F("note_type"))
            else:
                note_lines.append(f"Whether the ERP takes {h['type']} orders was not checked in this run.")
        for h, why in kept:
            facts["row"] = row_facts(h)
            if why == "repeat":
                ec = h.get("earlier_copy") or {}
                facts["row"].update({"earlier_number": ec.get("number") or "an earlier copy",
                                     "earlier": day(parse_ts(h["earlier_copy_sent"]))})
                note_lines.append(F("note_kept_repeat"))
            else:
                note_lines.append(f"{h['number']}: held, kept off the client card ({why}).")
        if "skip_nonconfirmed" not in (fx.get("export") or {}):
            note_lines.append("The org's Skip Non-Confirmed Orders setting was not read in this run.")
        if real:
            note_lines.append(T("note_release"))
        note_lines.append(T("note_why"))
    note = internal_note(CONTRACT, note_lines) if note_lines else ""
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, submitted, submitted, answer, base, held, note,
                  "support" if outcome == ALERT else "client")
