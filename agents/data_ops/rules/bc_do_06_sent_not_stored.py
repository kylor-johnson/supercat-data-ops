"""BC-DO-06 · Orders the rep sent that SuperCat never stored. Meaning lines: RULES.md."""

from __future__ import annotations

from common import ALERT, NOT_CHECKED, NOTHING, Result, check_banned, day_range, fill, parse_ts, plural, template

RULE_ID = "OT6"
VERSION = "0.1"
CONTRACT = "BC-DO-06"
QUESTION = "Did every order my reps sent from the iPad get stored?"
WINDOW_DAYS = 30

# The live read, one org per run. Bind :org_id, :from, :to. "Sent" is the server's own record of
# every order submission it received (audit_log_entries, event 'order submission', written before
# the order is created). Per order number sent: stored (an order with that number exists);
# renumbered_later (an order with the same uuid was created after the send: the server answered
# with its own next revision number and the iPad resent); copy_of_stored_order (a non-revision
# number whose uuid already had an order before the send: a repeat send); revision_not_stored and
# nothing_stored (open). shared_order_drafts says only whether a sent copy still sits on the iPad:
# its created_at and submitDate are the last sync, not the submission. The audit table has no index
# on created_at: keep the window short (30 days) or the read times out at 30 s on a large org.
LIVE_SQL = """
WITH a AS (
  SELECT a.parent_id AS org_user_id, a.created_at,
         substring(a.data from '"order_number" *: *"([^"]*)"') AS onum,
         substring(a.data from '"uuid" *: *"([^"]*)"') AS uuid
  FROM audit_log_entries a
  WHERE a.parent_type = 'OrgUser' AND a.event = 'order submission'
    AND a.parent_id IN (SELECT id FROM org_users WHERE organization_id = :org_id)
    AND a.created_at >= :from AND a.created_at < :to
  ORDER BY a.created_at DESC LIMIT 20000),
n AS (
  SELECT onum, uuid, min(created_at) AS first_sent, max(created_at) AS last_sent, count(*) AS sends,
    (onum ~ '-[0-9]+$' AND array_length(string_to_array(onum, '-'), 1) >= 4) AS is_revision
  FROM a GROUP BY onum, uuid),
j AS (
  SELECT n.*,
    EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.order_number = n.onum) AS stored,
    EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.uuid = n.uuid AND o.created_at > n.last_sent) AS later_version_stored,
    EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id AND o.uuid = n.uuid AND o.created_at < n.first_sent) AS earlier_copy_stored,
    EXISTS (SELECT 1 FROM shared_order_drafts d WHERE d.organization_id = :org_id AND d.uuid = n.uuid
            AND d.latest_draft_id IS NULL AND COALESCE((d.content->>'isSubmitted')::boolean, false)) AS draft_submitted
  FROM n)
SELECT count(*) AS numbers_sent, sum(sends) AS sends,
  count(*) FILTER (WHERE stored) AS stored,
  count(*) FILTER (WHERE NOT stored) AS not_stored,
  count(*) FILTER (WHERE NOT stored AND later_version_stored) AS renumbered_later,
  count(*) FILTER (WHERE NOT stored AND NOT later_version_stored AND earlier_copy_stored AND NOT is_revision) AS copy_of_stored_order,
  count(*) FILTER (WHERE NOT stored AND NOT later_version_stored AND earlier_copy_stored AND is_revision) AS revision_not_stored,
  count(*) FILTER (WHERE NOT stored AND NOT later_version_stored AND NOT earlier_copy_stored) AS nothing_stored,
  count(*) FILTER (WHERE NOT stored AND NOT later_version_stored AND earlier_copy_stored AND is_revision AND draft_submitted) AS revision_not_stored_with_draft,
  count(*) FILTER (WHERE NOT stored AND NOT later_version_stored AND NOT earlier_copy_stored AND draft_submitted) AS nothing_stored_with_draft
FROM j
"""


def evaluate(fx: dict) -> Result:
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    sent = fx.get("sent") or {}
    numbers = int(sent.get("numbers") or 0)
    facts: dict = {"window": {"from": first, "to": last}, "sent": {"numbers": numbers}}

    if fx.get("read_status", "ok") != "ok":
        answer, _ = fill(template(CONTRACT, "not_checked_read_failed"), facts)
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, numbers, answer, [f"read status: {fx['read_status']}"])
    if numbers == 0:
        answer, _ = fill(template(CONTRACT, "not_checked_no_sends"), facts)
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    ns = fx["not_stored"]
    open_count = int(ns["revision_not_stored"]) + int(ns["nothing_stored"])
    with_draft = int(ns["revision_not_stored_with_draft"]) + int(ns["nothing_stored_with_draft"])
    renumbered = int(ns["renumbered_later"])
    copies = int(ns["copy_of_stored_order"])
    facts["renumbered"] = {"count": renumbered, "verb": plural(renumbered, "was", "were")}
    facts["copies"] = {"count": copies, "verb": plural(copies, "was", "were")}
    facts["renumbered"]["clause"] = fill(template(CONTRACT, "renumbered_clause"), facts)[0] if renumbered else ""
    facts["copies"]["clause"] = fill(template(CONTRACT, "copies_clause"), facts)[0] if copies else ""
    facts["open"] = {"count": open_count, "with_draft": with_draft,
                     "noun": plural(open_count, "order", "orders"), "verb": plural(open_count, "was", "were")}
    base = [f"open {open_count} (revisions {ns['revision_not_stored']}, nothing stored {ns['nothing_stored']}), "
            f"with a sent copy on the iPad {with_draft}; renumbered {renumbered}; repeat sends {copies}; "
            f"stored {fx.get('stored')} of {numbers} numbers sent"]
    drafts = fx.get("drafts") or {}
    if drafts:
        base.append(f"draft scan (not a sent count): revision drafts not stored {drafts.get('revision_drafts_not_stored')}, "
                    f"stuck by the recovery rule {drafts.get('stuck_recovery_rule')}")

    if open_count == 0:
        answer, used = fill(template(CONTRACT, "nothing"), facts)
        outcome = NOTHING
    else:
        if with_draft == 0:
            facts["open"]["draft_sentence"] = template(CONTRACT, "draft_sentence_none")
        elif with_draft == open_count:
            facts["open"]["draft_sentence"] = template(CONTRACT, "draft_sentence_all")
        else:
            facts["open"]["draft_sentence"] = fill(template(CONTRACT, "draft_sentence_some"), facts)[0]
        answer, used = fill(template(CONTRACT, "alert"), facts)
        outcome = ALERT
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} sentence: {hits}")
    return Result(RULE_ID, VERSION, outcome, numbers, numbers, answer, base + [f"facts used: {sorted(set(used))}"],
                  fx.get("examples") or [])
