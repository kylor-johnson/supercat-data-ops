"""BC-DO-06 · Orders the rep sent that SuperCat never stored. Meaning lines: RULES.md."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, check_banned, day_range, fill, parse_ts, plural, template

RULE_ID = "OT6"
VERSION = "0.2"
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
