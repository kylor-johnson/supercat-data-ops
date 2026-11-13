"""A3 · Order email with no recipient (case BC-DO-12). Meaning lines: RULES.md, A3."""

from __future__ import annotations

from common import sentence_shape, ALERT, NOTHING, Result, day, parse_ts

RULE_ID = "A3"
VERSION = "0.1"
QUESTION = "Is anyone receiving my order emails?"
LOOKBACK_DAYS = 180

# The live read, one org per run. Bind :org_id. Recipients are read as present or
# blank only; no address is selected. Web flag falls back as in
# supercat_server app/models/mobile_site.rb:171-179; recipients per order_builder.rb:186-191.
LIVE_SQL = f"""
SELECT
  COALESCE(g.send_order_email_on_submit, false) AS device_on,
  EXISTS (SELECT 1 FROM mobile_sites ms WHERE ms.organization_id = :org_id
    AND COALESCE((ms.properties->'flags'->>'send_confirmation_email_to_order_email_recipient')::boolean,
                 (ms.properties->'flags'->>'send_order_confirmation_emails')::boolean, false)) AS web_on,
  (COALESCE(btrim(g.order_email_recipient), '') <> '') AS org_recipient_set,
  (COALESCE(btrim(g.backup_order_email_recipient), '') <> '') AS backup_recipient_set,
  (SELECT count(*) FROM user_types u WHERE u.organization_id = :org_id) AS user_groups,
  (SELECT count(*) FROM user_types u WHERE u.organization_id = :org_id
     AND COALESCE(btrim(u.order_email_recipient), '') <> '') AS user_groups_with_recipient,
  (SELECT count(*) FROM orders o WHERE o.organization_id = :org_id AND o.is_submitted
     AND o.submit_date >= now() - interval '{LOOKBACK_DAYS} days') AS orders_180d,
  (SELECT max(o.submit_date) FROM orders o WHERE o.organization_id = :org_id AND o.is_submitted
     AND o.submit_date >= now() - interval '{LOOKBACK_DAYS} days') AS last_submit
FROM organizations g
WHERE g.id = :org_id
"""


def _web_on(sites: list[dict]) -> bool:
    for s in sites:
        flag = s.get("flag_order_recipient")
        if flag is None:
            flag = s.get("flag_send_conf")
        if flag:
            return True
    return False


def evaluate(fx: dict) -> Result:
    res = _evaluate(fx)
    kind = {ALERT: "alert", NOTHING: "nothing"}.get(res.outcome, "not_checked")
    res.answer = sentence_shape(  # PLAIN_OUTPUT (LOCKED 45b)
        kind, res.answer,
        "No one at the client gets the order email for those orders, so an order can come in without anyone being "
        "told." if res.outcome == ALERT else "",
        "Ask the client who should get order emails, then set that recipient on the account or on a user group in "
        "the Admin Console." if res.outcome == ALERT else "",
        head="Order emails go to no one" if res.outcome == ALERT else "")
    return res


def _evaluate(fx: dict) -> Result:
    org = fx["org"]
    device_on = bool(org.get("send_order_email_on_submit"))
    web_on = _web_on(fx.get("mobile_sites", []))
    groups = int(org.get("user_groups", 0))
    settings = 2 + groups
    set_count = (
        int(bool(org.get("org_recipient_set")))
        + int(bool(org.get("backup_recipient_set")))
        + int(org.get("user_groups_with_recipient", 0))
    )

    if not (device_on or web_on):
        return Result(
            RULE_ID, VERSION, NOTHING, 1, 1,
            "Nothing to report: order email is off for your account, so no recipient is "
            "needed (evaluated 1 of 1 order email settings, none found missing).",
        )

    channel = " and ".join(c for c, on in (("iPad orders", device_on), ("web orders", web_on)) if on)

    if set_count == 0:
        orders = int(org.get("orders_180d", 0))
        if orders == 0:
            return Result(
                RULE_ID, VERSION, NOTHING, settings, settings,
                f"Nothing to report yet: order email is on for {channel} with no recipient, but no "
                f"orders were submitted in the last {LOOKBACK_DAYS} days (evaluated {settings} of "
                f"{settings} recipient settings).",
            )
        return Result(
            RULE_ID, VERSION, ALERT, settings, settings,
            f"Order email is on for {channel}, but no recipient is set on your account, its "
            f"backup, or any of your {groups} user groups, and {orders} orders were submitted in "
            f"the last {LOOKBACK_DAYS} days, the latest on {day(parse_ts(org['last_submit']))} "
            f"(evaluated {settings} of {settings} recipient settings).",
        )

    if org.get("org_recipient_set"):
        backup = ", with a backup recipient" if org.get("backup_recipient_set") else ""
        own = int(org.get("user_groups_with_recipient", 0))
        if own == 0:
            groups_text = (f"; none of your {groups} user groups sets its own, so every order goes "
                           "to the account recipient")
        else:
            groups_text = f"; {own} of your {groups} user groups set their own"
        detail = f"a recipient is set on your account{backup}{groups_text}"
    else:
        detail = "at least one of your user groups has a recipient"
    return Result(
        RULE_ID, VERSION, NOTHING, settings, settings,
        f"Nothing to report: order email is on and {detail} (evaluated {settings} of {settings} "
        "recipient settings, none found missing).",
    )
