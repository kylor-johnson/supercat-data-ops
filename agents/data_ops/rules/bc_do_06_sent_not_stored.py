"""BC-DO-06 · Orders the rep sent that SuperCat never stored. Meaning lines: RULES.md."""

from __future__ import annotations

import re

from common import (to_support, ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, card5, check_banned, day, day_range, fill, internal_note, parse_ts,
                    plural, template)

RULE_ID = "OT6"
VERSION = "0.10"
CONTRACT = "BC-DO-06"
QUESTION = "Did every order my reps sent from the iPad get stored?"
WINDOW_DAYS = 30

# The live read, one org per run. Bind :org_id, :from, :to. "Sent" is the server's own record of every
# order submission it received (audit_log_entries, event 'order submission', written before the order is
# created). One row per order (uuid), judged on the rep's LAST send of it in the window:
#   stored: an order with that number exists;
#   later:  an order with the same uuid was created after the last send (the server renumbered it);
#   repeat: not stored, but the last send's total equals the stored copy's total (the server treats a
#           same-content resend as a retry and answers success without a new row, Orders::Create
#           is_order_resubmission?); not counted;
#   open_changed: a revision whose total differs from the stored copy and was never stored;
#   open_nothing: no order with that uuid at all.
# shared_order_drafts says only whether a sent copy still sits on the iPad (its timestamps are the last
# sync) and whether the Admin's Order Recovery page can restore it (numbered, with items, no order).
# The audit table has no index on created_at: keep the window short (30 days) on a large org.
#
# v0.3, the org briefing (R2): fx["briefing"] may hold
#   reviewed: [{"on": date, "source": ticket, "bases": [order numbers without the revision suffix]}]
#             orders SuperCat support went through with the org; an open order whose base is listed is
#             named "already reviewed" and not counted again. Reviewed is not resolved: never say fixed.
#   set_aside: [{"from": date, "to": date, "decided": who and when}] periods left out by a decision;
#             an open order last sent inside one is named as left out, never as reviewed.
# The split needs per-item dates: fx["open_groups"] = [{"day", "class": changed|nothing, "reviewed": bool,
# "n", "with_draft", "restorable"}], from GROUPS_SQL. Without a briefing the rule behaves as v0.2.
#
# v0.5, card v2 (plan/history/CARD_V2.md): each open new order names its rep, customer and order type, read from the
# iPad's own copy (NAMES_SQL); one yes/no question per order; the self-serve steps and what SuperCat does on a
# yes are separate; an order for a customer named as a test is kept off the list and named in one line; a note for
# support carries the class, Order Recovery, customers with no number, the ticket (fx["briefing"]["tickets"]).
LIVE_SQL = """
WITH a AS (
  SELECT a.created_at,
         substring(a.data from '"order_number" *: *"([^"]*)"') AS onum,
         substring(a.data from '"uuid" *: *"([^"]*)"') AS uuid,
         substring(a.data from '"total" *: *"?([0-9.]+)') AS total
  FROM audit_log_entries a
  WHERE a.parent_type = 'OrgUser' AND a.event = 'order submission'
    AND a.parent_id IN (SELECT id FROM org_users WHERE organization_id = :org_id)
    AND a.created_at >= :from AND a.created_at < :to
  ORDER BY a.created_at DESC LIMIT 20000),
last AS (
  SELECT DISTINCT ON (uuid) uuid, onum, created_at AS last_sent, total
  FROM a WHERE uuid IS NOT NULL ORDER BY uuid, created_at DESC),
j AS (
  SELECT l.*,
    EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.order_number = l.onum) AS stored,
    EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.uuid = l.uuid AND o.created_at > l.last_sent) AS later,
    (SELECT o.total::numeric FROM orders o WHERE o.organization_id = :org_id AND o.uuid = l.uuid ORDER BY o.created_at DESC LIMIT 1) AS stored_total,
    EXISTS (SELECT 1 FROM shared_order_drafts d WHERE d.organization_id = :org_id AND d.uuid = l.uuid AND d.latest_draft_id IS NULL
            AND COALESCE((d.content->>'isSubmitted')::boolean, false)) AS draft,
    EXISTS (SELECT 1 FROM shared_order_drafts d WHERE d.organization_id = :org_id AND d.uuid = l.uuid AND d.latest_draft_id IS NULL
            AND COALESCE((d.content->>'isSubmitted')::boolean, false) AND d.content->>'orderNumber' IS NOT NULL
            AND json_array_length(COALESCE(d.content->'orderItems', '[]'::json)) > 0) AS restorable_draft
  FROM last l)
SELECT count(*) AS orders_sent,
  count(*) FILTER (WHERE stored OR later) AS stored,
  count(*) FILTER (WHERE NOT stored AND NOT later AND stored_total IS NOT NULL AND round(total::numeric, 2) = round(stored_total, 2)) AS repeats_same_total,
  count(*) FILTER (WHERE NOT stored AND NOT later AND stored_total IS NOT NULL AND round(total::numeric, 2) <> round(stored_total, 2)) AS open_changed_revisions,
  count(*) FILTER (WHERE NOT stored AND NOT later AND stored_total IS NULL) AS open_nothing_stored,
  count(*) FILTER (WHERE NOT stored AND NOT later AND (stored_total IS NULL OR round(total::numeric, 2) <> round(stored_total, 2)) AND draft) AS open_with_draft,
  count(*) FILTER (WHERE NOT stored AND NOT later AND stored_total IS NULL AND restorable_draft) AS open_restorable_from_admin
FROM j
"""


# Same CTEs as LIVE_SQL down to j; then one row per (day last sent, class, base on the reviewed list).
# Bind :reviewed_bases (a text[] of base numbers from the briefing; empty when none).
GROUPS_SQL = LIVE_SQL.split("SELECT count(*) AS orders_sent")[0] + """,
op AS (
  SELECT j.*, split_part(onum, '-', 1) || '-' || split_part(onum, '-', 2) || '-' || split_part(onum, '-', 3) AS base
  FROM j WHERE NOT stored AND NOT later AND (stored_total IS NULL OR round(total::numeric, 2) <> round(stored_total, 2)))
SELECT last_sent::date AS day, CASE WHEN stored_total IS NULL THEN 'nothing' ELSE 'changed' END AS class,
       base = ANY(:reviewed_bases) AS reviewed, count(*) AS n,
       count(*) FILTER (WHERE draft) AS with_draft, count(*) FILTER (WHERE restorable_draft AND stored_total IS NULL) AS restorable
FROM op GROUP BY 1, 2, 3 ORDER BY 1 LIMIT 500
"""


# Card v2: who sent each open new order, for which customer, as what type. One org per run; bind :org_id and
# :numbers (the open order numbers from GROUPS_SQL's rows). The latest submitted draft is the iPad's own copy.
NAMES_SQL = """
SELECT d.content->>'orderNumber' AS number, d.content->>'repFirstName' AS rep_first, d.content->>'repLastName' AS rep_last,
       d.content->>'billToAddressCompanyName' AS customer, d.content->>'customerNum' AS customer_num,
       d.content->>'orderType' AS type, json_array_length(COALESCE(d.content->'orderItems', '[]'::json)) AS items
FROM shared_order_drafts d
WHERE d.organization_id = :org_id AND d.latest_draft_id IS NULL AND d.content->>'orderNumber' = ANY(:numbers)
  AND d.created_at >= :from
LIMIT 50
"""


def _days(dates: list[str]) -> str:
    named = [day(parse_ts(d)) for d in sorted(set(dates))]
    return named[0] if len(named) == 1 else ", ".join(named[:-1]) + " and " + named[-1]


def split_by_briefing(fx: dict, facts: dict) -> dict:
    """Apply the briefing to the per-day groups. Returns the counted totals and fills the two notes."""
    brief = fx.get("briefing") or {}
    groups = fx.get("open_groups") or []
    facts["reviewed"] = {"note": ""}
    facts["set_aside"] = {"note": ""}
    if not brief or not groups:
        return {}
    periods = brief.get("set_aside") or []
    reviewed_n = set_aside_n = 0
    counted = {"changed": 0, "nothing": 0, "with_draft": 0, "restorable": 0}
    hit_periods = []
    for g in groups:
        n = int(g["n"])
        if g.get("reviewed"):
            reviewed_n += n
            continue
        p = next((p for p in periods if p["from"] <= g["day"][:10] <= p["to"]), None)
        if p:
            set_aside_n += n
            hit_periods.append(p)
            continue
        counted[g["class"]] += n
        counted["with_draft"] += int(g.get("with_draft") or 0)
        counted["restorable"] += int(g.get("restorable") or 0)
    if reviewed_n:
        on = [r["on"] for r in brief.get("reviewed") or []]
        facts["reviewed"].update({"count": reviewed_n, "was": plural(reviewed_n, "was", "were"),
                                  "is": plural(reviewed_n, "is", "are"), "on": _days(on)})
        facts["reviewed"]["note"] = " " + fill(template(CONTRACT, "reviewed_note"), facts)[0]
    if set_aside_n:
        p = hit_periods[0]
        f, t = day_range(parse_ts(p["from"]), parse_ts(p["to"]))
        facts["set_aside"].update({"count": set_aside_n, "is": plural(set_aside_n, "is", "are"), "from": f, "to": t})
        facts["set_aside"]["note"] = " " + fill(template(CONTRACT, "set_aside_note"), facts)[0]
    counted.update({"reviewed": reviewed_n, "set_aside": set_aside_n})
    return counted


TEST = re.compile(r"(?i)\btest")


def _money(v) -> str:
    return f"${float(v):,.2f}"


def _rows(fx: dict, open_count: int) -> tuple[list[dict], bool]:
    """The open new orders, when the read listed every one with its total; else none (never a partial list)."""
    ex = [e for e in (fx.get("examples") or []) if e.get("total") is not None and not e.get("stored_as")
          and not e.get("base_stored")]
    complete = open_count > 0 and len(ex) == open_count
    return (ex if complete else []), complete


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _is_test(row: dict) -> bool:
    return bool(TEST.search(str(row.get("customer") or "")))


def evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    sent = fx.get("sent") or {}
    orders = int(sent.get("orders") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "sent": {"orders": f"{orders:,}"}}
    # PLAIN_OUTPUT (LOCKED 45a): what an unsaved order costs depends on where the client's orders go (data_out)
    out = (fx.get("context") or {}).get("orders_out") or {}
    erp = out.get("erp") or "your ERP"
    facts["erp"] = {"name": erp, "how": out.get("how") or "unknown"}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if fx.get("read_status", "ok") != "ok":
        answer = card2("not_checked", F("headline_read_failed"), happened=[T("happened_read_failed")],
                       checked=F("checked_read_failed"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, orders, answer, [f"read status: {fx['read_status']}"])
    if orders == 0:
        answer = card2("not_checked", F("headline_no_sends"), happened=[T("happened_no_sends")], checked=F("checked_no_sends"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    op = fx["open"]
    changed = int(op.get("changed_revisions") or 0)
    nothing = int(op.get("nothing_stored") or 0)
    open_all = changed + nothing
    with_draft = int(op.get("with_draft") or 0)
    restorable = int(op.get("restorable_from_admin") or 0)
    split = split_by_briefing(fx, facts)
    if split:
        changed, nothing = split["changed"], split["nothing"]
        with_draft, restorable = split["with_draft"], split["restorable"]
    repeats = int(fx.get("repeats_same_total") or 0)
    facts["repeats"] = {"count": f"{repeats:,}", "was": plural(repeats, "was", "were"), "note": ""}
    if repeats:
        facts["repeats"]["note"] = " " + F("repeats_note")
    facts["sent"]["fine"] = f"{orders - open_all:,}"
    checked = F("checked")

    rows, complete = _rows(fx, nothing)
    tests = [r for r in rows if _is_test(r)]
    real = [r for r in rows if not _is_test(r)]
    if complete:  # restorable and on-iPad counts follow the real rows; tests are named once and kept off the list
        nothing = len(real)
        restorable = sum(1 for r in real if r.get("restorable", True))
    open_count = changed + nothing
    base = [f"open {open_count} (changed revisions {changed}, nothing stored {nothing}); with a sent copy on the iPad "
            f"{with_draft}; restorable from Order Recovery {restorable}; repeats with the same total {repeats}; "
            f"stored {fx.get('stored')} of {orders} orders sent; test orders kept off the list {len(tests)}"]
    if split:
        base.append(f"briefing: already reviewed {split['reviewed']}, in a set-aside period {split['set_aside']}, counted {open_count}")

    tail: list[str] = []
    # LOCKED 43(b): orders that look like tests are their own confirm-once question, never a second question on the
    # main card. A client's yes ("These are tests") is a mark in the client context record naming those customers;
    # orders for a marked customer aren't mentioned again, an order for any other customer still is.
    marks = (fx.get("context") or {}).get("tests") or []
    marked = {c: m for m in marks for c in m.get("customers") or []}
    tests_marked = [r for r in tests if str(r.get("customer")) in marked]
    tests_open = [r for r in tests if str(r.get("customer")) not in marked]
    test_note: list[str] = []
    if tests_open:
        k = len(tests_open)
        custs = list(dict.fromkeys(str(r["customer"]) for r in tests_open))
        facts["test"] = {"count": k, "noun": plural(k, "order", "orders"), "customers": _and(custs),
                         "these": plural(len(custs), "this customer", "these customers"),
                         "they": plural(k, "it looks like a test order", "they look like test orders")}
    if tests_marked:
        lines = "; ".join(f"order {r['number']} ({r['customer']}): {marked[str(r['customer'])].get('line', 'mark')}"
                          for r in tests_marked)
        test_note.append(f"Kept off the list under the client's test-order mark, not mentioned to the client: {lines}.")

    note_lines: list[str] = []
    if open_count == 0 and tests_open:
        # the test-order question on its own card (LOCKED 43b)
        rows_t = []
        for r in tests_open:
            rows_t.append(f"{r['number']}, {day(parse_ts(r['sent']), year=False)}: {r['customer']}"
                          + (f", {r['type']}" if r.get("type") else "") + f", {_money(r['total'])}")
        answer = card5("question", F("test_head"), "", F("test_q"), happened=rows_t, checked=checked,
                       means=[F("test_means")], self_serve=[T("test_fix")])
        outcome = ALERT
        note_lines.append(F("test_note_ask"))
    elif open_count == 0:
        excluded = bool(split and (split["reviewed"] or split["set_aside"]))
        head = "headline_nothing_excluded" if excluded else "headline_nothing"
        answer = card2("nothing", T(head), happened=[T("happened_nothing")], tail=tail, checked=checked)
        outcome = NOTHING
    else:
        reps = {(r.get("rep_name") or "").strip() for r in real}
        named = complete and "" not in reps and all(r.get("customer") for r in real)
        one_rep = complete and len({r.get("rep") for r in real}) == 1
        rep_name = next(iter(reps)) if named and len(reps) == 1 else None
        facts["rep"] = {"name": rep_name or "your reps", "who": rep_name or ("the rep" if one_rep else "your reps")}
        facts["rep"]["who_cap"] = facts["rep"]["who"][0].upper() + facts["rep"]["who"][1:]
        facts["open"] = {"count": open_count, "changed": changed, "nothing": nothing, "with_draft": with_draft,
                         "noun": plural(open_count, "order", "orders"), "change_noun": plural(open_count, "change", "changes"),
                         "them": plural(open_count, "it", "them"), "they_are": plural(open_count, "it is", "they are"),
                         "as_orders": plural(open_count, "an order", "orders"),
                         "changed_noun": plural(changed, "change", "changes"),
                         "changed_obj": plural(changed, "an order", "orders"),
                         "ipad": f"{rep_name}'s iPad" if rep_name else "the rep's iPad" if one_rep else "your reps' iPads",
                         "they": plural(open_count, "it", "they"), "show": plural(open_count, "shows", "show")}
        if real:
            dates = sorted(r["sent"][:10] for r in real)
            f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
            facts["open"]["when"] = (f"on {day(parse_ts(dates[0]))}" if dates[0] == dates[-1]
                                     else f"between {f2} and {l2}")
        else:
            facts["open"]["when"] = f"between {first} and {last}"
        if nothing and changed:
            head = "headline_mixed"
        elif nothing:
            head = "headline_one_rep" if rep_name else "headline_reps"
        else:
            head = "headline_changed"
        happened = []
        if nothing:
            happened.append(F("happened_new"))
        if changed:
            happened.append(F("happened_changed"))
        happened.append(F("draft_all") if with_draft >= open_count else F("draft_none") if with_draft == 0 else F("draft_some"))

        found, ask, self_serve, we_do = [], [], [], []
        resend_rows = []
        for r in real:
            n_items = int(r.get("items") or 0)
            facts["row"] = {"number": r["number"], "date": day(parse_ts(r["sent"]), year=False),
                            "customer": r.get("customer") or "a customer we couldn't read",
                            "type": f"{r['type']} order" if r.get("type") else "no order type",
                            "items": "no items" if n_items == 0 else f"{n_items} {plural(n_items, 'item', 'items')}",
                            "total": _money(r["total"]), "rep_name": (r.get("rep_name") or "").strip(), "rep": ""}
            if not rep_name and facts["row"]["rep_name"]:
                facts["row"]["rep"] = F("row_rep")
            restorable_row = bool(r.get("restorable", True)) and n_items > 0
            line = F("row") + ("" if restorable_row else T("row_no_items"))
            found.append(line)
            ask.append(F("ask_restore") if restorable_row else F("ask_real"))
            if not restorable_row:
                resend_rows.append(dict(facts["row"]))
        if not complete and nothing:
            stuck = nothing - restorable
            found.append(f"{nothing} new {plural(nothing, 'order', 'orders')} with nothing saved; "
                         + ("the list is on your Order Recovery page." if not (restorable and stuck > 0) else
                            f"{restorable} of them can be restored from your Order Recovery page."))
            copy = changed == 0 and with_draft == nothing  # the read shows a sent copy of every new one
            if restorable and stuck > 0 and not copy:
                found.append(f"{stuck} of the {nothing} can't be restored there, so "
                             f"{plural(stuck, 'it has', 'they have')} to be sent again from the iPad.")
                note_lines.append(f"Not restorable from Order Recovery: {stuck} of {nothing}. Why, and which "
                                  f"{plural(stuck, 'order', 'orders')}: NOT CHECKED (the by-order read wasn't on this "
                                  "run's read list).")
            elif restorable and stuck > 0:
                # rerun (L6, class N): the read shows a sent copy of every one, but only `restorable` of them have an
                # order number and items, which Order Recovery needs; the card asks only about those
                found.append(f"{stuck} of the {nothing} can't be restored there: SuperCat has {plural(stuck, 'its', 'their')} "
                             f"sent {plural(stuck, 'copy', 'copies')}, but {plural(stuck, 'it', 'they')} came through "
                             "with no order number or no items, so "
                             f"{plural(stuck, 'it has', 'they have')} to be sent again from the iPad.")
                note_lines.append(f"Not restorable from Order Recovery: {stuck} of {nothing} (the read's draft for "
                                  f"{plural(stuck, 'it', 'each')} has no order number or no items). Which "
                                  f"{plural(stuck, 'order', 'orders')}, and which of the two is missing: NOT CHECKED "
                                  "(the by-order read wasn't on this run's read list).")
        if changed:
            found.append(F("found_changed"))
            ask.append(F("ask_changed"))

        if restorable:
            restore_rows = [r for r in real if r.get("restorable", True) and int(r.get("items") or 0) > 0]
            types = {}
            for r in restore_rows:
                types.setdefault(r.get("type") or "no type", []).append(r["number"])
            if restore_rows:
                nums = [r["number"] for r in restore_rows]
                refs = (f"order {nums[0]}" if len(nums) == 1 else f"orders {_and(nums)}" if len(nums) <= 4
                        else f"the {len(nums)} orders listed above")
                type_txt = (next(iter(types)) if len(types) == 1
                            else "; ".join(f"{k} for {_and(v)}" for k, v in types.items()))
            else:
                # verifier 2026-11-12: the page lists every stuck order since January 1, not only this run's
                refs = (f"the {restorable} {plural(restorable, 'order', 'orders')} sent between {first} and {last} "
                        "(the page can list older ones too)")
                type_txt = "as sent"
            n = restorable
            facts["fix"] = {"refs": refs, "types": type_txt, "each_keeps": plural(n, "it keeps", "each keeps"),
                            "they_cap": plural(n, "It", "They"), "they": plural(n, "it", "they"), "show": plural(n, "shows", "show"),
                            "it_them": plural(n, "it", "them"), "they_are": plural(n, "it is", "they are"),
                            "each_as": plural(n, "as", "each as")}
            self_serve += [fill(x, facts)[0] for x in T("steps_recovery")]
            if not restore_rows:
                facts["fix"].update({"restorable": restorable, "order_noun": plural(n, "order", "orders")})
                ask.append(F("ask_restore_unlisted"))
            we_do.append(F("we_do_restore"))
        for row in resend_rows:
            facts["row"] = row
            self_serve.append(F("step_resend"))
        if changed:
            self_serve.append(T("step_changed"))
            we_do.append(T("we_do_changed"))
        tail.append(F("else_fine"))
        # Client card, wireframe layout (Kylor 2026-11-03): headline, one line, one question, the rest under Details.
        n_ipads = 1 if (rep_name or one_rep) else 2
        facts["open"].update({"count_word": str(open_count), "arent": plural(open_count, "isn't", "aren't"),
                              "orders_word": plural(open_count, "order", "orders"),  # mistake 4 (hardening): plurals
                              "they_cap": plural(open_count, "It", "They"),
                              "it_them": plural(open_count, "it", "them"), "it_they": plural(open_count, "it", "they"),
                              "wasnt": plural(open_count, "wasn't", "weren't"),
                              "shows": "shows" if n_ipads == 1 else "show"})
        facts["rep"]["ipad_cap"] = (f"{rep_name}'s iPad" if rep_name else "The rep's iPad" if one_rep else "Your reps' iPads")
        if real:
            dates = sorted(r["sent"][:10] for r in real)
            f3, l3 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
            facts["open"].update({"span": day(parse_ts(dates[0])) if dates[0] == dates[-1] else f"{f3} to {l3}",
                                  "total": _money(sum(float(r["total"]) for r in real))})
        how = facts["erp"]["how"]
        facts["erp"]["head"] = (f" and haven't gone to {erp}" if how == "push" and open_count > 1 else
                                f" and hasn't gone to {erp}" if how == "push" else "")
        facts["erp"]["cost"] = (f", so {plural(open_count, 'it', 'they')} haven't gone to {erp} and won't ship until "
                                "then" if how == "push" else
                                f", so {plural(open_count, 'it', 'they')} aren't there for your system to fetch"
                                if how == "pull" else
                                ", and they haven't gone anywhere orders go from there" if how == "unknown" else "")
        facts["erp"]["cost"] = facts["erp"]["cost"].replace("it haven't", "it hasn't").replace("it aren't", "it isn't")
        if nothing and changed:
            head3 = "v3_head_mixed"
        elif nothing:
            head3 = "v3_head_one_rep" if rep_name else "v3_head_reps"
        else:
            head3 = "v3_head_changed"
        line3 = (F("v3_line_new") if nothing and real else F("v3_line_new_nototal") if nothing else F("v3_line_changed"))
        nr = len(resend_rows)
        facts.setdefault("fix", {}).update({
            "all_it": (f"the {restorable} that can be restored" if (not complete and restorable < nothing)
                       else f"all {restorable}" if restorable > 1 else "it"), "these": plural(nr, "this order", "these orders"),
            "some": " (name the ones you want, if only some)" if restorable > 1 else "", "each_as": plural(restorable, "as", "each as"),
            "done": plural(nr, "it's sent", "they're sent"), "not_real": plural(nr, "if it wasn't", "which weren't"),
            "it_them": plural(restorable or nr, "it", "them"), "they_are": plural(restorable or nr, "it is", "they are")})
        question = (F("v3_q_restore") if restorable else
                    fill(T("v3_q_resend"), {**facts, "fix": {**facts["fix"], "it_them": plural(nr, "it", "them")}})[0] if nr
                    else F("v3_q_changed") if changed else F("v3_q_send_again"))
        if not restorable and not nr and not changed:  # PLAIN_OUTPUT: none can be restored; they're sent again
            self_serve.append(F("step_send_again"))
        found3 = []
        for r in real:
            n_items = int(r.get("items") or 0)
            facts["row"] = {"number": r["number"], "date": day(parse_ts(r["sent"]), year=False),
                            "customer": r.get("customer") or "a customer we couldn't read",
                            "type": r.get("type") or "no order type",
                            "items": "no items" if n_items == 0 else f"{n_items} {plural(n_items, 'item', 'items')}",
                            "total": _money(r["total"]), "rep": ""}
            if not rep_name and (r.get("rep_name") or "").strip():
                facts["row"]["rep"] = f", from {r['rep_name'].strip()}"
            restorable_row = bool(r.get("restorable", True)) and n_items > 0
            found3.append(F("v3_row") + ("" if restorable_row else T("row_no_items")))
        found3 += [x for x in found if not x.startswith("Order ")]
        we_do3 = ([F("v3_we_do_restore")] if restorable else []) + ([T("v3_we_do_changed")] if changed else [])
        # v0.6 (step 5, LOCKED 40): five parts; the count of the rest says what it means; the failure is SuperCat's
        # verifier re-check 2026-11-12: say what we can see (not saved, not sent from eCat) and the condition (someone
        # may have entered it another way); no read covers the org's Email Orders setting, so no "the iPad emailed it"
        means = [F("means_v5_changed" if head3 == "v3_head_changed" else
                   "means_v5_push" if facts["erp"]["how"] == "push" else "means_v5")]
        rest = list(tail)  # LOCKED 48: "the other N orders" is how we checked: proof only
        answer = card5("alert", F(head3), line3, question, happened=found3, means=means, self_serve=self_serve,
                       we_do=we_do3, tail=rest, checked=checked)  # verifier: no cause, no "on us" (create.rb:46-47, 106-130)
        outcome = ALERT

        facts["note"] = {"nothing": nothing, "changed": f"{changed:,}", "repeats": f"{repeats:,}", "restorable": restorable}
        note_lines.append(fill(T("note_class"), facts)[0])
        if nothing:
            note_lines.append(fill(T("note_recovery"), facts)[0])
        no_num = [r["number"] for r in real if r.get("has_customer_number") is False]
        if no_num:
            facts["note"].update({"no_num": len(no_num), "no_num_list": _and(no_num)})
            note_lines.append(fill(T("note_no_customer_number"), facts)[0])
        if nothing and not named:
            note_lines.append(T("note_names_missing"))
        if changed:
            note_lines.append(T("note_changed"))
        note_lines.append(T("note_why"))
    if tests_open:
        facts.setdefault("note", {})["tests"] = _and([f"order {r['number']} ({r['customer']})" for r in tests_open])
        note_lines.append(fill(T("note_tests"), facts)[0])
        if open_count:  # the held state: asked on its own card on the first run with no real order open (one question per card)
            note_lines.append(F("test_note_held"))
    note_lines += test_note
    for tk in ((fx.get("briefing") or {}).get("tickets") or []):
        facts["ticket"] = tk
        note_lines.append(F("note_ticket"))
    note = internal_note(CONTRACT, note_lines) if note_lines else ""
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    res = Result(RULE_ID, VERSION, outcome, orders, orders, answer, base, fx.get("examples") or [], note)
    if outcome == ALERT and facts["erp"]["how"] == "none":
        # LOCKED 45(a), PLAIN_OUTPUT Stop 1 (accepted): orders reach this client only as order emails, which the iPad
        # sends itself, so what a missing Admin Console entry costs can't be said: support only
        res.audience = "support"
        res.answer = to_support(answer, "Orders reach this client only as order emails, which the iPad sends itself, so "
                                        "what a missing Admin Console entry costs them can't be said: nobody is asked. "
                                        "If the client asks about these orders, the steps below restore them.")
    return res
