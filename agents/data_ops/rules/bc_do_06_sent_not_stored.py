"""BC-DO-06 · Orders the rep sent that SuperCat never stored. Meaning lines: RULES.md."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, card, check_banned, day, day_range, fill, parse_ts, plural, template

RULE_ID = "OT6"
VERSION = "0.4"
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


def _money(v) -> str:
    return f"${float(v):,.2f}"


def _rows(fx: dict, open_count: int) -> tuple[list[dict], bool]:
    """The open orders, when the read listed every one with its total; else none (never a partial list)."""
    ex = [e for e in (fx.get("examples") or []) if e.get("total") is not None and not e.get("stored_as")]
    complete = open_count > 0 and len(ex) == open_count
    return (ex if complete else []), complete


def evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    sent = fx.get("sent") or {}
    orders = int(sent.get("orders") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "sent": {"orders": f"{orders:,}"}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if fx.get("read_status", "ok") != "ok":
        answer = card("not_checked", F("headline_read_failed"), [T("body_read_failed")], checked=F("checked_read_failed"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, orders, answer, [f"read status: {fx['read_status']}"])
    if orders == 0:
        answer = card("not_checked", F("headline_no_sends"), [T("body_no_sends")], checked=F("checked_no_sends"))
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
    open_count = changed + nothing
    repeats = int(fx.get("repeats_same_total") or 0)
    facts["repeats"] = {"count": f"{repeats:,}", "was": plural(repeats, "was", "were"), "note": ""}
    if repeats:
        facts["repeats"]["note"] = " " + F("repeats_note")
    facts["sent"]["fine"] = f"{orders - open_all:,}"
    base = [f"open {open_count} (changed revisions {changed}, nothing stored {nothing}); with a sent copy on the iPad "
            f"{with_draft}; restorable from Order Recovery {restorable}; repeats with the same total {repeats}; "
            f"stored {fx.get('stored')} of {orders} orders sent"]
    if split:
        base.append(f"briefing: already reviewed {split['reviewed']}, in a set-aside period {split['set_aside']}, counted {open_count}")
    checked = F("checked")

    if open_count == 0:
        excluded = bool(split and (split["reviewed"] or split["set_aside"]))
        answer = card("nothing", T("headline_nothing_excluded" if excluded else "headline_nothing"), [T("body_nothing")],
                      checked=checked)
        outcome = NOTHING
    else:
        rows, complete = _rows(fx, open_count)
        one_rep = complete and len({r.get("rep") for r in rows}) == 1
        facts["open"] = {"count": open_count, "changed": changed, "nothing": nothing, "with_draft": with_draft,
                         "noun": plural(open_count, "order", "orders"), "change_noun": plural(open_count, "change", "changes"),
                         "nothing_was": plural(nothing, "was a", "were"), "nothing_noun": plural(nothing, "order", "orders"),
                         "nothing_obj": plural(nothing, "it", "them"), "nothing_subj": plural(nothing, "it is", "they are"),
                         "changed_was": plural(changed, "was a", "were"), "changed_noun": plural(changed, "change", "changes"),
                         "changed_obj": plural(changed, "an order", "orders"), "changed_short": plural(changed, "change", "changes"),
                         "changed_it": plural(changed, "it", "them"),
                         "changed_cap": plural(changed, "It was a change", "They were changes"),
                         "ipad": "the rep's iPad" if one_rep else "your reps' iPads",
                         "they": plural(open_count, "it", "they"), "show": plural(open_count, "shows", "show")}
        head = T("headline_new") if not changed else T("headline_changed") if not nothing else T("headline_mixed")
        body = []
        if nothing and changed:
            body += [F("body_new"), F("body_changed")]
        elif nothing:
            body.append(F("body_new_only"))
        else:
            body.append(F("body_changed_only"))
        if complete:
            dates = sorted(r["sent"][:10] for r in rows)
            f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
            if dates[0] == dates[-1]:
                f2 = day(parse_ts(dates[0]))
            facts["open"].update({"first": f2, "last": l2, "total": _money(sum(float(r["total"]) for r in rows))})
            body.append(F("body_total_one_day") if dates[0] == dates[-1] else F("body_total"))
            if len({r.get("rep") for r in rows}) == 1 and open_count > 1:
                body.append(T("body_one_rep"))
        body.append(F("draft_all") if with_draft == open_count else F("draft_none") if with_draft == 0 else F("draft_some"))

        resend = open_count - restorable
        facts["fix"] = {"restorable": restorable, "restorable_ref": "order" if restorable == 1 else f"{restorable} orders",
                        "restorable_cap": plural(restorable, "It", "They"), "show": plural(restorable, "shows", "show"),
                        "restorable_pron": plural(restorable, "it", "they"), "resend": resend,
                        "who": "the rep" if one_rep else "your reps", "who_each": "the rep" if one_rep else "each rep",
                        "resend_ref": plural(resend, "the order", "each order") if one_rep or resend == 1 else "their orders",
                        "resend_what": "the change is" if changed and not nothing else "it is"}
        steps = []
        if restorable:
            steps = [fill(x, facts)[0] for x in T("steps_recovery")]
            if resend:
                steps[-1:] = [steps[-1], F("steps_resend_after_recovery")]
        else:
            steps = [fill(x, facts)[0] for x in T("steps_resend")]
        tail = [T("note_changed_not_in_recovery")] if changed and not restorable else []
        row_text = []
        for r in rows:
            n_items = int(r.get("items") or 0)
            facts["row"] = {"date": day(parse_ts(r["sent"]), year=False), "total": _money(r["total"]),
                            "items": "no items" if n_items == 0 else f"{n_items} {plural(n_items, 'item', 'items')}"}
            row_text.append(F("row") + ("" if r.get("restorable", True) or not restorable else " (send again from the iPad)"))
        tail.append(F("else_fine"))
        answer = card("alert", fill(head, facts)[0], body, steps, row_text,
                      T("rows_title_one" if len(row_text) == 1 else "rows_title"), tail, checked)
        outcome = ALERT
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, orders, orders, answer, base, fx.get("examples") or [])
