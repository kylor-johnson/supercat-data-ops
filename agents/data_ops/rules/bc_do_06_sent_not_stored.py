"""BC-DO-06 · Orders the rep sent that SuperCat never stored. Meaning lines: RULES.md."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, check_banned, day, day_range, fill, parse_ts, plural, template

RULE_ID = "OT6"
VERSION = "0.3"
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
    """Apply the briefing to the per-day groups. Returns the counted totals and fills the two clauses."""
    brief = fx.get("briefing") or {}
    groups = fx.get("open_groups") or []
    facts["reviewed"] = {"clause": ""}
    facts["set_aside"] = {"clause": ""}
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
        facts["reviewed"].update({"count": reviewed_n, "verb": plural(reviewed_n, "was", "were"), "on": _days(on)})
        facts["reviewed"]["clause"] = fill(template(CONTRACT, "reviewed_clause"), facts)[0]
    if set_aside_n:
        p = hit_periods[0]
        f, t = day_range(parse_ts(p["from"]), parse_ts(p["to"]))
        facts["set_aside"].update({"count": set_aside_n, "verb": plural(set_aside_n, "was", "were"), "from": f, "to": t})
        facts["set_aside"]["clause"] = fill(template(CONTRACT, "set_aside_clause"), facts)[0]
    counted.update({"reviewed": reviewed_n, "set_aside": set_aside_n})
    return counted


def evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    sent = fx.get("sent") or {}
    orders = int(sent.get("orders") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "sent": {"orders": orders}}

    if fx.get("read_status", "ok") != "ok":
        answer, _ = fill(template(CONTRACT, "not_checked_read_failed"), facts)
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, orders, answer, [f"read status: {fx['read_status']}"])
    if orders == 0:
        answer, _ = fill(template(CONTRACT, "not_checked_no_sends"), facts)
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    op = fx["open"]
    changed = int(op.get("changed_revisions") or 0)
    nothing = int(op.get("nothing_stored") or 0)
    open_count = changed + nothing
    with_draft = int(op.get("with_draft") or 0)
    restorable = int(op.get("restorable_from_admin") or 0)
    split = split_by_briefing(fx, facts)
    if split:
        changed, nothing = split["changed"], split["nothing"]
        open_count = changed + nothing
        with_draft, restorable = split["with_draft"], split["restorable"]
    repeats = int(fx.get("repeats_same_total") or 0)
    facts["repeats"] = {"count": repeats, "verb": plural(repeats, "was", "were"),
                        "phrase": plural(repeats, "a repeat send of an order already stored, with the same total,",
                                         "repeat sends of orders already stored, with the same total,")}
    facts["repeats"]["clause"] = fill(template(CONTRACT, "repeats_clause"), facts)[0] if repeats else ""
    facts["open"] = {"count": open_count, "changed": changed, "nothing": nothing, "with_draft": with_draft,
                     "restorable": restorable, "noun": plural(open_count, "order", "orders"),
                     "verb": plural(open_count, "was", "were"), "changed_verb": plural(changed, "was", "were"),
                     "nothing_verb": plural(nothing, "was", "were"),
                     "changed_phrase": plural(changed, "a changed revision of an order already stored",
                                              "changed revisions of orders already stored"),
                     "nothing_phrase": plural(nothing, "a new order with nothing stored", "new orders with nothing stored")}
    base = [f"open {open_count} (changed revisions {changed}, nothing stored {nothing}); with a sent copy on the iPad "
            f"{with_draft}; restorable from Order Recovery {restorable}; repeats with the same total {repeats}; "
            f"stored {fx.get('stored')} of {orders} orders sent"]
    if split:
        base.append(f"briefing: already reviewed {split['reviewed']}, in a set-aside period {split['set_aside']}, counted {open_count}")
    drafts = fx.get("drafts") or {}
    if drafts:
        base.append(f"draft scan (not a sent count): revision drafts not stored {drafts.get('revision_drafts_not_stored')}, "
                    f"stuck by the recovery rule {drafts.get('stuck_recovery_rule')}")

    if open_count == 0:
        answer, used = fill(template(CONTRACT, "nothing"), facts)
        outcome = NOTHING
    else:
        parts = []
        if changed:
            parts.append(fill(template(CONTRACT, "breakdown_changed"), facts)[0])
        if nothing:
            parts.append(fill(template(CONTRACT, "breakdown_nothing"), facts)[0])
        facts["open"]["breakdown"] = "Of these, " + "; ".join(parts) + "."
        if with_draft == 0:
            facts["open"]["draft_sentence"] = template(CONTRACT, "draft_sentence_none")
        elif with_draft == open_count:
            facts["open"]["draft_sentence"] = template(CONTRACT, "draft_sentence_all")
        else:
            facts["open"]["draft_sentence"] = fill(template(CONTRACT, "draft_sentence_some"), facts)[0]
        if restorable == 0:
            facts["open"]["next_step"] = template(CONTRACT, "next_step_resend")
        elif restorable == open_count:
            facts["open"]["next_step"] = template(CONTRACT, "next_step_restorable_all")
        else:
            facts["open"]["next_step"] = fill(template(CONTRACT, "next_step_restorable_some"), facts)[0]
        answer, used = fill(template(CONTRACT, "alert"), facts)
        outcome = ALERT
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} sentence: {hits}")
    return Result(RULE_ID, VERSION, outcome, orders, orders, answer, base + [f"facts used: {sorted(set(used))}"],
                  fx.get("examples") or [])
