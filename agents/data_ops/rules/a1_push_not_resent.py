"""A1 · Push failed, not resent (case DO-01). Meaning lines: RULES.md, A1."""

from __future__ import annotations

import re
from datetime import timedelta

import checks
import claim_check
from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, card5, check_banned, day, day_range, internal_note,
                    parse_ts, plural, shape, template, window_days)
from facts import latest_read, read_as_of
from typed import Book, join

RULE_ID = "A1"
VERSION = "0.10"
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
# support note only. The generic path emails after Order::MAX_EXPORT_ERRORS (3) failed tries; the NetSuite exporter
# emails on every failed try (NETSUITE_EMAIL_LINES below).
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
# The NetSuite exporter emails the error recipients on every failed try, not only after MAX_TRIES (Verified,
# supercat_server 3b499ac27 app/services/netsuite/order_exporter.rb: a validation error at line 14 and a failed push at
# line 18 both call notify_export_error, lines 80 to 88, which sends each recipient Notifications.order_export_error).
# The generic path's email after MAX_TRIES (order_exporting.rb) comes on top.
NETSUITE_EMAIL_LINES = "app/services/netsuite/order_exporter.rb lines 14, 18 and 80 to 88 at 3b499ac27"
# The exporter, with notify_export_error on every failed try, was first added on master on 2026-10-14 (aeb0d1237, git
# log --diff-filter=A), reverted on 2026-10-15 (fa1d29083) and re-added the same day (6f70c863a): on master since
# 2026-10-15, and every failed try the fixture holds (Oct 17 to 28) falls after it. The Stop 1 page of 2026-11-05
# named 69181e6cb (Oct 23), which is another commit. Master is not production: what ran for a given try (deploy
# dates) is not read.
NETSUITE_SINCE = ("2026-10-15", "6f70c863a")
# Verifier, 2026-11-12 (supercat_server d7ba05930): the QuickBooks exporter also emails every error recipient on every
# failed try, a validation failure included (app/services/quickbooks/order_exporter.rb:18-21 calls notify_export_error,
# 187-191 delivers to each recipient; in since 3d993767b, 2026-08-25). A client's custom exporter that does the same is
# named in its client context record (section error_email, field when, value "every failed try"), never here: its
# name is private. The generic exporters email only from the third failed try (MAX_TRIES).
EACH_TRY = {"NetSuite": NETSUITE_EMAIL_LINES,
            "QuickBooks": "app/services/quickbooks/order_exporter.rb lines 18-21 and 187-191 at d7ba05930"}

# Read R3 (main track step 1): the orders in the window that failed at least once, exported or not, so the support
# note can name the ones that failed and reached the ERP later, by error, in the log's own words. Same filters and
# window as ROWS_SQL, minus "not yet exported", plus "failed at least once". Bind :org_id, :from, :to.
LIVE_SQL_FAILED = """
SELECT o.order_number, o.order_type, o.total, o.created_at, o.num_failures, o.is_exported, o.to_export, o.export_errors
FROM orders o
WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
  AND NOT COALESCE(o.is_marked_deleted, false) AND o.created_at >= :from AND o.created_at < :to
  AND o.num_failures >= 1
ORDER BY o.created_at LIMIT 200
"""


# The exporter's own words for an order whose customer has no customer number. Review round 2: matching any
# "customer number" called an ERP's ship-to complaint ("Customer number: C0002. No records found for the specified
# ShipTo = 1.") a missing customer number; the ERP named a number there.
MISSING_CUSTOMER_NUMBER = re.compile(r"customer number is (?:blank|required|missing)|\bno customer number\b|customer_num|"
                                     r"ipad-created customer")


# LOCKED item 27 (Kylor, 2026-11-10: "if an order was rejected, we should be calling that out to the client"): an order
# the client's ERP refused on the client's own data is something they expected and can act on, so it gets a client card
# design (Kylor only) plus its support note. Only the ERP's own answer counts: an HTTP 4xx the exporter passed on with
# the ERP's body (the X1 exporter rescues RestClient::RequestFailed as "#{e.message}\n#{e.http_body}", supercat_server
# 438ddbbd3 send_order), on the order's latest try, whose message names the client's own data (CLIENT_DATA):
#   - a record the ERP doesn't have (L2: "No records found for the specified ShipTo = 1."; the ShipTo sent is the
#     order's own ship_to_code, same file);
#   - the customer's own state in the ERP (L2: "Header Create Failed - Customer On Credit Hold");
#   - a code the order carries that the ERP doesn't accept (L2: "-Invalid Promo Code"; the exporter sends
#     'PromoCode' => order.get_additional_field('promocode'), the order's own field, next to 'ShipTo').
# Review round 5: the first matcher took only the first kind, so L2's card said 1 refused order where 3 were.
# Not refused on the client's data, so support-only:
#   - "already exists" (L2: "Customer PO# Already Exists"): the ERP may already hold the order (the charter's "flag what
#     may not be a problem"), so it is its own class on the run record and in the note, with that caveat (ALREADY_EXISTS);
#   - SuperCat's own checks before sending (the X1 exporter's validate_order: "Warehouse custom field is required");
#   - a 4xx that names none of the above: from our side we can't tell whether our export or their data is at fault.
# A refusal dated before the order push went live (org "push_live_since", from the client context record) is build
# noise (LOCKED item 26): a run-record line, no card.
ERP_REFUSAL = re.compile(r"^4\d\d [A-Za-z ]+\s*\{")
CLIENT_DATA = re.compile(r"(?i)\bno records? found for the specified\b|\b(?:on|under) credit hold\b|"
                         r"\binvalid (?:promo(?:tion)?|discount|coupon) code\b")
ALREADY_EXISTS = re.compile(r"(?i)\balready exists?\b")
ERP_MESSAGE = re.compile(r'"Message"\s*:\s*"((?:[^"\\]|\\.)*)"')
# The ERP's own list inside a relayed body (L2: "...Hard Error(s) Found - No Order Created|-Invalid Promo Code|"): the
# items between the bars, up to the escaped quote that closes the inner message
ERP_ITEMS = re.compile(r"No Order Created\|([^\\\"]*)")


def _latest_erp_answer(r: dict) -> str:
    """The order's latest try when it is the ERP's own 4xx answer, else ''."""
    tries = _tries(r)
    last = tries[-1].strip() if tries else ""
    return last if ERP_REFUSAL.match(last) else ""


def _erp_words(last: str) -> str:
    """What the ERP said, in its words: the items of its error list when it sent one, else its message."""
    m = ERP_ITEMS.search(last)
    if m:
        items = [x.strip().lstrip("-").strip() for x in m.group(1).split("|")]
        items = [x for x in items if x]
        if items:
            return " | ".join(items)
    m = ERP_MESSAGE.search(last)
    return " ".join((m.group(1) if m else last).split())


def refused_on_client_data(r: dict) -> str:
    """The ERP's own words when its answer to the order's latest try refused it on the client's data, else ''."""
    last = _latest_erp_answer(r)
    if not last or ALREADY_EXISTS.search(last) or not CLIENT_DATA.search(last):
        return ""
    return _erp_words(last)


def already_exists(r: dict) -> bool:
    """The ERP's answer to the order's latest try says it already has the order's PO number (support-only: the ERP may
    already hold the order)."""
    last = _latest_erp_answer(r)
    return bool(last and ALREADY_EXISTS.search(last))


def each_try(fx: dict) -> str:
    """The server code (or the client context record's line) that says this org's exporter emails on every failed try;
    empty when it emails only from the third (MAX_TRIES)."""
    org = fx.get("org") or {}
    code = str(org.get("code") or org.get("export_type") or "")
    for name, where in EACH_TRY.items():
        if name.lower() in code.lower():
            return where
    out = (fx.get("context") or {}).get("orders_out") or {}
    return out.get("each_try") or ""


def classify(error: str) -> str:
    t = (error or "").lower()
    if MISSING_CUSTOMER_NUMBER.search(t):
        return "customer"
    if "http" in t or "status code" in t or "timeout" in t or "timed out" in t or "connection" in t or " 50" in t:
        return "erp"
    return "other"


def _money(v: float) -> str:
    return f"${v:,.2f}"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _as_of(fx: dict) -> str:
    """The read's date (the fixture header's DB clock), else the window's end."""
    head = str((fx.get("header") or {}).get("as_of") or "")
    return head.split(" ")[0][:10] or fx["window"]["to"][:10]


def _erp_name(org: dict) -> str:
    code = str(org.get("code") or "")
    return code if code and not any(c.isdigit() for c in code) and code.lower() not in ("push", "pull") else "the ERP"


def evaluate_rows(fx: dict) -> Result:
    """Card v2 path, on typed facts (main track step 1): the fixture lists the orders that have not reached the ERP,
    and (read R3) the orders that failed a try and reached it later. Every number a sentence shows is a fact in the
    run's registry (rules/facts.py) and the claim check runs over the card and the note before they are shown."""
    win = fx["window"]
    first, last = day_range(parse_ts(win["from"]), parse_ts(win["to"]))
    orders = fx.get("orders") or {}
    submitted = int(orders.get("submitted") or 0)
    exported = int(orders.get("exported") or 0)
    org = fx["org"]
    as_of = latest_read(fx, _as_of(fx))  # a derived fixture's card speaks as of its latest read (item 6)
    b = Book(as_of, str((fx.get("header") or {}).get("org") or "org"))
    b.card_as_of = as_of
    b.as_of = read_as_of(fx, "orders", as_of)  # each section's facts carry their own read's date
    W = dict(source="live_table", frm=win["from"][:10])
    b.put("window.from", first, raw=win["from"][:10], kind="org", metric="date", scope="window", source="live_table")
    grace = int(win.get("grace_hours") or 0)  # LOCKED 34, class K: the read counts orders submitted a day or more ago
    if grace:
        cut = parse_ts(win["to"]) - timedelta(hours=grace)
        last = day_range(parse_ts(win["from"]), cut)[1]
        b.put("window.to", last, raw=cut.date().isoformat(), kind="org", metric="date", scope="window", source="live_table")
        b.word("window.cut", " (submitted at least a day before this run)")
    else:
        b.put("window.to", last, raw=win["to"][:10], kind="org", metric="date", scope="window", source="live_table")
        b.word("window.cut", "")
    b.put("orders.submitted", f"{submitted:,}", raw=submitted, kind="order", metric="total", scope="received", **W)
    b.put("orders.exported", f"{exported:,}", raw=exported, kind="order", metric="count", scope="received", **W)
    b.word("skipped.note", "")
    # PLAIN_OUTPUT (COMMUNICATION.md): the ERP by name when the client context record says it ("NetSuite"), else "your
    # ERP"; the date the read speaks for, so a card can say an order is still not there "as of" it
    erp_name = ((fx.get("context") or {}).get("orders_out") or {}).get("erp")
    b.word("dest.erp", erp_name or "your ERP")
    b.word("dest.erp_cap", erp_name or "Your ERP")
    b.word("dest.the", erp_name or "the ERP")
    b.word("dest.the_cap", erp_name or "The ERP")
    b.word("dest.erps", f"{erp_name}'s" if erp_name else "your ERP's")
    b.put("dest.as_of", day(parse_ts(b.card_as_of[:10])), raw=b.card_as_of[:10], kind="org", metric="date",
          scope="read", source="live_table")
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name, extra=(): b.say(T(name), extra)  # noqa: E731
    if not org.get("push"):
        answer = card2("not_checked", F("headline_no_push"), happened=[T("happened_no_push")], checked=F("checked_no_push"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, submitted, answer, ["no push exporter"])
    if submitted == 0:
        answer = card2("not_checked", F("headline_no_orders"), happened=[T("happened_no_orders")], checked=F("checked_no_orders"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer)

    taken = set(fx.get("types_taken") or [])
    skip_nc = bool(org.get("skip_nonconfirmed"))
    ctx = fx.get("context") or {}
    rule = ctx.get("types")  # the client context record's order-type rule (Verified only), else today's guess
    never = set(rule.get("never_sent") or []) | set(rule.get("never_as_sales_order") or []) if rule else set()
    rows, skipped = [], []
    b.as_of = read_as_of(fx, "stuck", as_of)
    for r in fx.get("stuck") or []:
        typ = r.get("type")
        if rule is not None:
            out = typ in never or (skip_nc and typ != "Confirmed")
        else:
            out = (taken and typ not in taken) or (skip_nc and typ != "Confirmed")
        if out:
            skipped.append(r)
        else:
            cls = classify(r.get("error_text", ""))
            said = refused_on_client_data(r) if cls in ("other", "erp") else ""
            rows.append({**r, "cls": "refused" if said else cls, "erp_said": said})
    if rule is not None:  # waiting orders of a type the client's rules never send are never waiting either
        skipped += [w for w in fx.get("waiting_no_failure") or []
                    if w.get("type") in never or (skip_nc and w.get("type") != "Confirmed")]
    if skipped and rule is not None:  # the client's own rules say these types never go to the ERP
        n = len(skipped)
        b.put("skipped.count", n, kind="order", metric="count", scope="type_not_sent", **W)
        for k, v in (("is", plural(n, "is", "are")), ("it", plural(n, "it", "they")), ("isnt", plural(n, "isn't", "aren't"))):
            b.word(f"skipped.{k}", v)
        b.word("skipped.note", join([" ", F("skipped_rule_note")]))
    elif skipped:
        n = len(skipped)
        b.put("skipped.count", n, kind="order", metric="count", scope="type_not_taken", **W)
        for k, v in (("is", plural(n, "is", "are")), ("it", plural(n, "it", "they")), ("isnt", plural(n, "isn't", "aren't"))):
            b.word(f"skipped.{k}", v)
        # mistake 2 (hardening): "took none of" cites the 0 the order-type read counted for each skipped type. With no
        # per-type count in the read, the sentence has nothing behind it, and the claim check drops it (rule 2).
        counts = {t.get("type"): t for t in fx.get("type_counts") or []}
        zeros = []
        for i, typ in enumerate(sorted({str(r.get("type")) for r in skipped})):
            tc = counts.get(typ)
            if tc is not None and int(tc.get("exported") or 0) == 0:
                b.put(f"types.t{i}.exported", 0, fid=f"type.{typ}.exported", kind="order", metric="count",
                      scope="type_exported", **W)
                zeros.append(f"type.{typ}.exported")
        b.word("skipped.note", join([" ", F("skipped_note", tuple(zeros))]))
    # verifier 2026-11-12 (item 6): an order under GRACE_HOURS old when the read ran is outside the window the counts
    # use; it isn't judged yet (said on the run-record line and in the proof, never as a finding)
    too_new = []
    if fx.get("read_at") and grace:
        cut = parse_ts(fx["read_at"]) - timedelta(hours=grace)
        too_new = [r for r in rows if r.get("created_at") and parse_ts(r["created_at"].replace(" ", "T")) > cut]
        rows = [r for r in rows if r not in too_new]
    cust = [r for r in rows if r["cls"] == "customer"]
    erp = [r for r in rows if r["cls"] == "erp"]
    other = [r for r in rows if r["cls"] == "other"]
    live_since = str(org.get("push_live_since") or "")[:10]
    refused = [r for r in rows if r["cls"] == "refused" and not (live_since and r["created"][:10] < live_since)]
    early = [r for r in rows if r["cls"] == "refused" and r not in refused]
    # With a client context record, an order dated before the push went live is build noise in every class, not only
    # a refusal (LOCKED 26; judged by the order's date, the only date the reads keep: Stop 1 answer 5). Without one,
    # only refusals are (the hardening rule, unchanged).
    built = []
    if ctx.get("live_since") and live_since:
        built = [r for r in rows if r["cls"] != "refused" and r["created"][:10] < live_since]
        rows = [r for r in rows if r not in built]
        cust = [r for r in cust if r not in built]
        erp = [r for r in erp if r not in built]
        other = [r for r in other if r not in built]
    dup = [r for r in other if already_exists(r)]  # review round 5: support-only, the ERP may already hold them
    waiting = [w for w in fx.get("waiting_no_failure") or [] if w not in skipped]
    waiting_built = []
    if ctx.get("live_since") and live_since:
        waiting_built = [w for w in waiting if w["created"][:10] < live_since]
        waiting = [w for w in waiting if w not in waiting_built]
    out_rows = []
    if ctx:
        out_rows = (list(skipped) if rule is not None else []) + \
            (list(early) + built + waiting_built if ctx.get("live_since") else [])
    counted = submitted - len(out_rows)
    if out_rows:
        b.put("orders.counted", f"{counted:,}", raw=counted, kind="order", metric="total", scope="received", **W)
        b.put("orders.out", len(out_rows), kind="order", metric="count", scope="not_counted", **W)
    ELSE_COUNT = "else_count_ctx" if out_rows else "else_count"
    ELSE_FINE = "else_fine_ctx" if out_rows else "else_fine"
    checked = F("checked")
    base = [f"submitted {submitted}; reached the ERP {orders.get('exported')}; not reached: no customer number {len(cust)}, "
            f"refused on the client's data {len(refused)} (before go-live {len(early)}), "
            f"ERP server error {len(erp)}, other {len(other)}, type not taken {len(skipped)}; waiting with no failure {len(waiting)}"]

    def row_facts(r, i: str):
        b.put("row.number", r["number"], fid=f"o{i}.number", kind="order", metric="code", scope="order", source="live_table")
        b.put("row.date", day(parse_ts(r["created"]), year=False), raw=r["created"][:10], fid=f"o{i}.created",
              kind="order", metric="date", scope="order", source="live_table")
        b.put("row.customer", r.get("customer") or "a customer we couldn't read", fid=f"o{i}.customer", kind="order",
              metric="name", scope="order", source="live_table")
        b.put("row.total", _money(float(r.get("total") or 0)), fid=f"o{i}.total", kind="order", metric="money",
              scope="order", source="live_table")
        b.put("row.rep", (r.get("rep_name") or "").strip() or "a rep we couldn't read", fid=f"o{i}.rep", kind="order",
              metric="name", scope="order", source="live_table")
        b.word("row.type", r.get("type") or "no order type")

    def money_fact(path: str, rs: list, scope: str):
        b.put(path, _money(sum(float(r.get("total") or 0) for r in rs)), fid=f"{path}", kind="order", metric="money",
              scope=scope, **W)

    def refused_facts():
        n = len(refused)
        b.put("rej.count", n, kind="order", metric="count", scope="refused", **W)
        money_fact("rej.total", refused, "refused")
        for k, v in (("noun", plural(n, "order", "orders")), ("was", plural(n, "was", "were")),
                     ("is", plural(n, "is", "are")), ("it_them", plural(n, "it", "each")),
                     ("answer", plural(n, "its answer", "each answer")),
                     ("the_orders_cap", plural(n, "The order", "These orders")), ("each", plural(n, "it", "each one")),
                     ("none", plural(n, "it", "none of them")), ("has", plural(n, "hasn't", "has")),
                     ("date_word", plural(len({r["created"][:10] for r in refused}), "date", "dates")),
                     ("them", plural(n, "it", "them")),
                     ("they", plural(n, "it", "they")), ("they_are", plural(n, "it's", "they're")),
                     ("isnt", plural(n, "isn't", "aren't")), ("it_each", plural(n, "it", "each one")),
                     ("each_tried", (plural(n, "it was tried once and not sent again",
                                            "each was tried once and not sent again")
                                     if all(int(r.get("num_failures") or 0) == 1 for r in refused) else
                                     plural(n, "no try went through", "no try went through for any of them")))):
            b.word(f"rej.{k}", v)

    parts: dict = {}
    audience = "client"
    if cust:
        n = len(cust)
        dates = sorted(r["created"][:10] for r in cust)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        customers = {r.get("customer") for r in cust}
        emailed = sum(1 for r in cust if int(r.get("num_failures") or 0) >= MAX_TRIES)
        nc = len(customers)
        b.put("cust.count", n, kind="order", metric="count", scope="customer", **W)
        b.put("cust.emailed", emailed, kind="order", metric="count", scope="emailed", **W)
        money_fact("cust.total", cust, "customer")
        b.put("cust.first", f2, raw=dates[0], kind="order", metric="date", scope="customer", source="live_table")
        b.put("cust.last", l2, raw=dates[-1], kind="order", metric="date", scope="customer", source="live_table")
        b.put("cust.only", day(parse_ts(dates[0])), raw=dates[0], fid="cust.only_day", kind="order", metric="date",
              scope="customer", source="live_table")
        when = (b.say("on {cust.only}") if dates[0] == dates[-1] else b.say("between {cust.first} and {cust.last}"))
        for k, v in (("noun", plural(n, "order", "orders")), ("their", plural(n, "its", "their")),
                     ("customers_have", plural(nc, "customer has", "customers have")), ("them", plural(n, "it", "them")),
                     ("they", plural(nc, "it", "they")), ("have", plural(nc, "has", "have")),
                     ("customers_were", plural(nc, "a customer", "customers")),
                     ("these", plural(n, "this order", "these orders")), ("it_them", plural(n, "it", "them")),
                     ("orders_word", plural(n, "order", "orders")),
                     ("they_orders", plural(n, "it", "the orders")), ("the_orders", plural(n, "the order", "the orders")),
                     ("about", plural(n, "it", "these")), ("some", " (name the ones you want, if only some)" if n > 1 else ""),
                     ("each_number", plural(nc, "the customer's number", "each customer's number")),
                     ("the_orders_cap", plural(n, "The order", "These orders")), ("is_are", plural(n, "is", "are")),
                     ("number_word", plural(nc, "the customer's number", "each customer's number"))):
            b.word(f"cust.{k}", v)
        b.word("cust.when", when)
        reps = {(r.get("rep_name") or "").strip() for r in cust}
        b.word("cust.who_cap", next(iter(reps)) if len(reps) == 1 and "" not in reps else "Your reps")
        b.word("cust.told", "")  # verifier 2026-11-12: who was emailed isn't ours to say on a card (EACH_TRY)
        found3 = []
        for i, r in enumerate(cust):
            row_facts(r, f"c{i}")
            found3.append(F("v3_row"))
        tail = []
        if erp:
            b.put("erp.count", len(erp), kind="order", metric="count", scope="erp", **W)
            money_fact("erp.total", erp, "erp")
            b.word("erp.noun", plural(len(erp), "order", "orders"))
            b.word("erp.is", plural(len(erp), "is", "are"))
            tail.append(F("erp_line"))
        if refused:  # LOCKED item 27: the customer-number card leads; the refused orders are counted, not listed
            refused_facts()
            tail.append(F("refused_line"))
        # mistake 3 (hardening): no "Everything else is fine" while other orders wait with no failure recorded or
        # failed on an error the card doesn't show; the count stays, without calling the rest fine
        tail.append(F(ELSE_COUNT) if waiting or other or refused or early or built or waiting_built
                    else F(ELSE_FINE))
        # v0.8 (step 5, LOCKED 40): five parts; the count of the rest says what it means, the source part is the KB's
        means = [F("means_cust")]  # LOCKED 48: the count of the rest is how we checked: it stays in the proof (tail)
        parts = {"headline": F("v3_head"), "happened": F("v3_line"), "ask": F("v3_q"), "found": found3,
                 "means": means, "self_serve": [b.say(x) for x in T("steps")], "we_do": [F("v3_we_do")],
                 "source": [F("source_cust")], "tail": tail, "checked": checked,
                 "found_title": T("v3_found_title_one" if n == 1 else "v3_found_title")}
        outcome, layout = ALERT, "card5"
    elif refused:  # LOCKED item 27: refused by the client's ERP on the client's own data: a card design, Kylor only
        refused_facts()
        n = len(refused)
        dates = sorted(r["created"][:10] for r in refused)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        b.put("rej.first", f2, raw=dates[0], kind="order", metric="date", scope="refused", source="live_table")
        b.put("rej.last", l2, raw=dates[-1], kind="order", metric="date", scope="refused", source="live_table")
        b.put("rej.only", day(parse_ts(dates[0])), raw=dates[0], fid="rej.only_day", kind="order", metric="date",
              scope="refused", source="live_table")
        b.word("rej.when", b.say("on {rej.only}") if dates[0] == dates[-1] else b.say("between {rej.first} and {rej.last}"))
        reps = {(r.get("rep_name") or "").strip() for r in refused}
        b.word("rej.who_cap", next(iter(reps)) if len(reps) == 1 and "" not in reps else "Your reps")
        found = []
        for i, r in enumerate(refused):
            row_facts(r, f"r{i}")
            b.put("row.said", r["erp_said"], fid=f"r{i}.said", kind="order", metric="export_error", scope="order",
                  source="live_table")
            found.append(F("v3_row" if n == 1 else "rej_row"))
        if n == 1:
            b.word("rej.said", b.say("{row.said}"))
        b.word("rej.listed", b.say("the order" if n == 1 else "the {rej.count} orders listed"))
        tail = []
        if erp:
            b.put("erp.count", len(erp), kind="order", metric="count", scope="erp", **W)
            money_fact("erp.total", erp, "erp")
            b.word("erp.noun", plural(len(erp), "order", "orders"))
            b.word("erp.is", plural(len(erp), "is", "are"))
            tail = [F("erp_line")]
        means = [F("means_rej")]  # LOCKED 48: the count of the rest goes to the proof
        tail = tail + [F(ELSE_COUNT) if waiting or other or early or built or waiting_built else F(ELSE_FINE)]
        parts = {"headline": F("rej_head"), "happened": F("rej_line_one" if n == 1 else "rej_line_many"),
                 # no "approve and we fix it": a Resend changes the org, and no new card offers that (LOCKED 15)
                 "ask": F("rej_q"), "found": found, "means": means, "self_serve": [b.say(x) for x in T("rej_steps")],
                 "source": [F("source_rej")], "tail": tail, "checked": checked,
                 "found_title": T("v3_found_title_one" if n == 1 else "v3_found_title")}
        outcome, layout = ALERT, "card5"
    elif erp or other:
        audience = "support"
        grp = erp or other
        dates = sorted(r["created"][:10] for r in grp)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        tries = sorted({int(r.get("num_failures") or 0) for r in grp})
        b.put("erp.count", len(grp), kind="order", metric="count", scope="erp", **W)
        money_fact("erp.total", grp, "erp")
        b.put("erp.first", f2, raw=dates[0], kind="order", metric="date", scope="erp", source="live_table")
        b.put("erp.last", l2, raw=dates[-1], kind="order", metric="date", scope="erp", source="live_table")
        b.put("erp.only", day(parse_ts(dates[0])), raw=dates[0], fid="erp.only_day", kind="order", metric="date",
              scope="erp", source="live_table")
        b.word("erp.noun", plural(len(grp), "order", "orders"))
        b.word("erp.when", b.say("on {erp.only}") if dates[0] == dates[-1] else b.say("between {erp.first} and {erp.last}"))
        b.word("erp.tries", "once" if tries == [1] else "one or more times")
        found = []
        for i, r in enumerate(grp):
            row_facts(r, f"e{i}")
            found.append(F("row"))
        if erp:
            head, happened = "headline_erp_only", "happened_erp_only"
        else:  # neither a customer number nor the ERP's server: quote the exporter's own message, never a cause
            # review rounds 3 and 4: single messages, not an order's joined try history; an order counts once per
            # distinct message it got. A message's line breaks are folded, so a quote closes on its line. With several
            # messages the top one is named with the number of orders it was returned for; a tie at the top says so.
            by_msg: dict[str, int] = {}
            for r in grp:
                for m in dict.fromkeys(" ".join(t.strip(' []"').split()) for t in (_tries(r) or [""])):
                    by_msg[m] = by_msg.get(m, 0) + 1
            msgs = sorted(by_msg, key=lambda m: (-by_msg[m], m))
            b.put("erp.first_error", msgs[0], kind="order", metric="export_error", scope="other", source="live_table")
            if len(msgs) == 1:
                b.word("erp.error", b.say("{erp.first_error}"))
                head, happened = "headline_other", "happened_other"
            else:
                top = by_msg[msgs[0]]
                tied = sum(1 for m in msgs if by_msg[m] == top)
                b.put("erp.messages", len(msgs), kind="order", metric="count", scope="other_messages", **W)
                b.put("erp.top", top, kind="order", metric="count", scope="top_message", **W)
                b.word("erp.top_noun", plural(top, "order", "orders"))
                if tied > 1:
                    b.put("erp.tied", tied, kind="order", metric="count", scope="tied_messages", **W)
                    head = "headline_other_tied"
                else:
                    head = "headline_other_many"
                happened = "happened_other_many"
        b.word("erp.it_them", plural(len(grp), "it", "them"))
        b.word("erp.isnt", plural(len(grp), "isn't", "aren't"))
        b.word("erp.they", plural(len(grp), "it", "they"))
        parts = {"headline": F(head), "happened": F(happened), "found": found, "checked": checked,
                 "means": [F("means_erp_only" if erp else "means_other")],
                 "self_serve": [F("fix_erp_only" if erp else "fix_other")]}
        outcome, layout = ALERT, "card2"
    elif early:  # LOCKED item 26: refusals only from before the push went live: build noise, a run-record line
        b.put("early.count", len(early), kind="order", metric="count", scope="refused_before_live", **W)
        money_fact("early.total", early, "refused_before_live")
        b.put("early.live", day(parse_ts(live_since)), raw=live_since, kind="org", metric="date", scope="push_live_since",
              source="context_record")
        b.word("early.noun", plural(len(early), "order", "orders"))
        parts = {"headline": F("headline_early"), "happened": F("happened_early"), "checked": checked}
        outcome, layout = NOTHING, "card2"
    else:
        parts = {"headline": F("headline_nothing_ctx", ("orders.counted", "orders.exported")) if out_rows
                 else F("headline_nothing", ("orders.submitted", "orders.exported")),
                 "happened": T("happened_nothing"), "checked": checked}
        outcome, layout = NOTHING, "card2"

    notes = _note_lines(b, F, T, org, rows, cust, erp, other, waiting, fx, submitted, refused, early, live_since, dup)
    notes += _context_lines(b, F, fx, org, ctx, built, waiting_built, live_since, W)
    b.as_of = b.card_as_of
    res = _typed_result(b, parts, layout, outcome, audience, notes, submitted, base, rows,
                        received_head=not early or bool(out_rows))
    res.record_extra = not_reached_lines(cust, erp, other, skipped, waiting, submitted, exported, refused, early,
                                         live_since, dup, built, waiting_built, rule is not None, apart=bool(ctx),
                                         excluded=out_rows)
    res.record_extra += build_tries_line(fx, live_since if ctx.get("live_since") else "")
    res.conditions_extra = {"refused"} if (refused or early) and not live_since else set()
    before = str(ctx.get("live_before") or "")  # review round 1, item 4: an Inferred go-live is used, and says so
    if before and refused and all(r["created"][:10] >= before for r in refused):
        res.conditions_extra.discard("refused")
        res.conditions_extra.add("refused_live_inferred")
        res.record_extra.append(f"Order push go-live: before {day(parse_ts(before))} ({ctx.get('live_line', '')}; "
                                f"sources {ctx.get('live_sources', '')}); every refused order is dated after it.")
    res.conditions_extra |= set(ctx.get("unknown") or [])
    if too_new:
        res.record_extra.append(f"{len(too_new)} {plural(len(too_new), 'order', 'orders')} under {grace} hours old when "
                                "the read ran: not judged yet (outside the counts' window).")
    if refused:
        res.conditions_extra.add("sent_back")
    if cust:
        res.conditions_extra.add("no_customer_number")
    if any("the waiting-orders read doesn't list" in x for x in res.record_extra):
        res.conditions_extra.add("unlisted")  # verifier (item 2): a not-sent order no read identifies
    if built or waiting_built or early:
        res.conditions_extra.add("built_by_created")  # verifier (item 2): go-live exclusions by creation date
    return res


def not_reached_lines(cust, erp, other, skipped, waiting, submitted: int, exported: int, refused=(), early=(),
                      live_since: str = "", dup=(), built=(), waiting_built=(), by_rule: bool = False,
                      apart: bool = False, excluded=()) -> list[str]:
    """Hardening rule 2 (review rounds 1 and 2): the run-record line and the support note account for every order that
    hasn't reached the ERP, each class with its count and dollars, and how many of the orders reached it. The listed
    orders are checked against submitted minus exported from the order-type read: any the waiting read doesn't list
    (its window and filters differ) get their own count, dollars NOT CHECKED, so the line never closes on luck.
    Written when more than one class is in play, an order is left out by type, one waits with no failure, or the two
    reads disagree (a single class that closes is already its headline, with its count and dollars). Review round 5:
    an order the ERP refused as a PO number it already has is its own class, saying the ERP may already hold it."""
    went_live = day(parse_ts(live_since)) if live_since else ""
    classes = [(cust, "waiting for a customer number", ""), (refused, "refused by your ERP on your own data", ""),
               (early, f"refused by your ERP before the order push went live on {went_live}", ", during the build, not counted"),
               (erp, "failed on an error from your ERP's server", ""),
               (dup, "refused by your ERP as a PO number it already has",
                f", so your ERP may already hold {plural(len(dup), 'it', 'them')}"),
               ([r for r in other if r not in dup],
                "failed on other errors, from your ERP or from SuperCat's own checks before sending", ""),
               (built, f"failed before the order push went live on {went_live}", ", during the build, not counted"),
               (skipped, "of an order type the client's rules don't send to the ERP" if by_rule
                else "of an order type your ERP took none of in this period",
                ", counted: which order types go is NOT CHECKED" if apart and not by_rule else ", not counted"),
               (waiting, "waiting more than a day with no failure recorded", ""),
               (waiting_built, f"waiting with no try since before the order push went live on {went_live}",
                ", before go-live, not counted")]
    live = [(rs, what, tail) for rs, what, tail in classes if rs]
    listed = sum(len(rs) for rs, _w, _t in live)
    gap = (submitted - exported) - listed
    if apart:  # with a client context record: what it excludes leaves the totals, counted on its own
        return _apart_lines(live, excluded, submitted, exported, gap)
    if not live and not gap:
        return []
    if not gap and len(live) == 1 and not skipped and not waiting and not early and not built and not waiting_built:
        return []
    total = lambda rs: sum(float(r.get("total") or 0) for r in rs)  # noqa: E731
    money = _money(sum(total(rs) for rs, _w, _t in live))
    each = [f"{len(rs)} {what} ({_money(total(rs))}{tail})" for rs, what, tail in live]
    if gap > 0:
        n = submitted - exported
        head = f"{n} {plural(n, 'order', 'orders')} ({money} for the {listed} listed)"
        each.append(f"{gap} more the waiting-orders read doesn't list (dollars NOT CHECKED: the reads' windows differ)")
    elif gap < 0:
        head = f"{listed} {plural(listed, 'order', 'orders')} ({money})"
        each.append(f"the waiting-orders read lists {-gap} more than the order counts show not reached (NOT CHECKED "
                    "which: the reads' windows differ)")
    else:
        head = f"{listed} {plural(listed, 'order', 'orders')} ({money})"
    return [f"Not in your ERP: {head}: {'; '.join(each)}. {exported:,} of the {submitted:,} orders that reached SuperCat "
            "from your reps in this period reached your ERP."]


def _apart_lines(live, excluded, submitted, exported, gap) -> list[str]:
    """Review round 1, items 1 and 2: with a client context record, orders before go-live and orders of a type the
    client's rules never send are never in the not-in-ERP total or the N of M; they are named on their own line."""
    # review round 2: one excluded set, the one the card counts with: an order leaves the count only when a record
    # line excludes it (a stated order-type rule, or a stated go-live); a type guessed out stays counted
    excluded_ids = {id(r) for r in excluded}
    out = [(rs, w, t) for rs, w, t in live if rs and all(id(r) in excluded_ids for r in rs)]
    kept = [(rs, w, t) for rs, w, t in live if (rs, w, t) not in out]
    n_out = sum(len(rs) for rs, _w, _t in out)
    counted = submitted - n_out
    total = lambda rs: sum(float(r.get("total") or 0) for r in rs)  # noqa: E731
    lines = []
    n_not = len([r for rs, _w, _t in kept for r in rs]) + max(gap, 0)
    if kept or gap:
        each = [f"{len(rs)} {w} ({_money(total(rs))}{t})" for rs, w, t in kept]
        money = _money(sum(total(rs) for rs, _w, _t in kept))
        listed_kept = sum(len(rs) for rs, _w, _t in kept)
        if gap > 0:
            head = f"{n_not} {plural(n_not, 'order', 'orders')} ({money} for the {listed_kept} listed)"
            each.append(f"{gap} more the waiting-orders read doesn't list (dollars NOT CHECKED: the reads' windows "
                        "differ)")
        elif gap < 0:
            head = f"{listed_kept} {plural(listed_kept, 'order', 'orders')} ({money})"
            each.append(f"the waiting-orders read lists {-gap} more than the order counts show not reached (NOT "
                        "CHECKED which: the reads' windows differ)")
        else:
            head = f"{listed_kept} {plural(listed_kept, 'order', 'orders')} ({money})"
        lines.append(f"Not in your ERP: {head}: {'; '.join(each)}.")
    if out:
        lines.append("Not counted (client context record): " +
                     "; ".join(f"{len(rs)} {w} ({_money(total(rs))})" for rs, w, _t in out) + ".")
    if lines:
        # verifier re-check 2026-11-12: state the counts as the read gives them, never a counted total the proof says
        # can't be checked
        lines.append(f"{exported:,} of the {submitted:,} orders submitted in the window were sent to your ERP" +
                     (f"; the {n_out} above are left out." if n_out else "."))
    return [" ".join(lines)] if lines else []


def build_tries_line(fx: dict, live_since: str) -> list[str]:
    """LOCKED 26, class J (MS-B1): orders that failed a try before the push went live and reached the ERP later are
    build noise: one run-record line saying so, never counted as a catch."""
    if not live_since:
        return []
    later = [r for r in fx.get("failed_then_exported") or [] if r["created"][:10] < live_since]
    if not later:
        return []
    dates = sorted(r["created"][:10] for r in later)
    first, last = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
    when = f"on {day(parse_ts(dates[0]))}" if dates[0] == dates[-1] else f"between {first} and {last}"
    n = len(later)
    return [f"Failed tries during the build: {n} {plural(n, 'order', 'orders')} failed a try {when}, before the order "
            f"push went live on {day(parse_ts(live_since))}, and reached the ERP later: not counted."]


def _context_lines(b, F, fx: dict, org: dict, ctx: dict, built, waiting_built, live_since: str, W: dict) -> list:
    """The support note's lines that read the client context record: go-live and its line, the orders before it, and
    order types the client's rules never send that were marked sent (Stop 1 answer 4: how they landed is NOT
    CHECKED; never stuck, never a card)."""
    lines: list = []
    if not ctx:
        return lines
    if ctx.get("live_since") and (built or waiting_built):
        b.put("ctx.live", day(parse_ts(ctx["live_since"])), raw=ctx["live_since"], kind="org", metric="date",
              scope="push_live_since_ctx", source="context_record")
        b.put("ctx.line", ctx.get("live_line", "client context record"), kind="org", metric="code", scope="context_line", source="context_record")
        groups = (("built", built, "nbb", "note_built"), ("wbuilt", waiting_built, "nwb", "note_waiting_built"))
        for key, group, fid, name in groups:
            if not group:
                continue
            b.put(f"{key}.count", len(group), kind="order", metric="count", scope=f"{key}_before_live", **W)
            b.put(f"{key}.total", _money(sum(float(r.get("total") or 0) for r in group)), kind="order", metric="money",
                  scope=f"{key}_before_live", **W)
            dates = sorted(r["created"][:10] for r in group)
            f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
            b.put(f"{key}.first", f2, raw=dates[0], kind="order", metric="date", scope=f"{key}_before_live",
                  source="live_table")
            b.put(f"{key}.last", l2, raw=dates[-1], kind="order", metric="date", scope=f"{key}_before_live",
                  source="live_table")
            b.word(f"{key}.noun", plural(len(group), "order", "orders"))
            items = []
            for i, r in enumerate(group):
                b.put("li.number", r["number"], fid=f"{fid}{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                items.append(b.say("{li.number}"))
            b.word(f"{key}.list", _and_said(items))
            lines.append((name, F(name)))
    later = [r for r in fx.get("failed_then_exported") or []
             if ctx.get("live_since") and live_since and r["created"][:10] < live_since]
    if later:
        if "ctx.live" not in b.reg:
            b.put("ctx.live", day(parse_ts(ctx["live_since"])), raw=ctx["live_since"], kind="org", metric="date",
                  scope="push_live_since_ctx", source="context_record")
            b.put("ctx.line", ctx.get("live_line", "client context record"), kind="org", metric="code", scope="context_line", source="context_record")
        b.word("ftb.erp", _erp_name(org))
        b.put("ftb.count", len(later), kind="order", metric="count", scope="failed_before_live", **W)
        lines.append(("note_failed_build", F("note_failed_build")))
    rule = ctx.get("types")
    if rule:
        never = list(rule.get("never_sent") or []) + list(rule.get("never_as_sales_order") or [])
        counts = {t.get("type"): t for t in fx.get("type_counts") or []}
        taken = set(fx.get("types_taken") or [])
        b.word("ns.erp", _erp_name(org))
        b.put("ns.line", ctx.get("types_line", "client context record"), kind="org", metric="code", scope="context_types_line", source="context_record")
        for i, typ in enumerate(never):
            tc = counts.get(typ)
            if tc is not None and int(tc.get("exported") or 0) > 0:
                n = int(tc["exported"])
                b.put("ns.count", n, fid=f"ns{i}.count", kind="order", metric="count", scope=f"marked_sent_{i}", **W)
                b.word("ns.type", typ)
                b.word("ns.noun", plural(n, "order", "orders"))
                b.word("ns.it", plural(n, "it", "they"))
                lines.append((f"note_never_sent{i}", F("note_never_sent_count")))
            elif tc is None and typ in taken:
                b.word("ns.type", typ)
                lines.append((f"note_never_sent{i}", F("note_never_sent")))
    return lines


def _tries(r: dict) -> list[str]:
    errs = r.get("errors")
    if errs:
        return [str(e) for e in errs]
    return [x.strip() for x in str(r.get("error_text") or "").split(" | ") if x.strip()]


def _note_lines(b, F, T, org, rows, cust, erp, other, waiting, fx, submitted, refused=(), early=(), live_since="",
                dup=()) -> list:
    """The support note's lines, each a Said with its cites (named, so a dropped one is counted by name)."""
    lines: list[tuple[str, object]] = []
    erp_name = _erp_name(org)
    b.put("code.class", "L5", fid="code.class", kind="order", metric="code", scope="class", source="server_code")
    b.put("code.a1", "A1", fid="code.a1", kind="order", metric="code", scope="check", source="server_code")
    W = dict(source="live_table", frm=fx["window"]["from"][:10])
    if rows or waiting:
        b.put("note.cust", len(cust), kind="order", metric="count", scope="customer", **W)
        b.put("note.erp", len(erp), kind="order", metric="count", scope="erp", **W)
        b.put("note.other", len(other), kind="order", metric="count", scope="other", **W)
        b.put("note.cust_total", _money(sum(float(r["total"]) for r in cust)), kind="order", metric="money",
              scope="customer", **W)
        b.put("note.erp_total", _money(sum(float(r["total"]) for r in erp)), kind="order", metric="money", scope="erp", **W)
        if refused or early:  # LOCKED item 27: the refused class is counted only when it is in play (older notes unchanged)
            b.put("note.refused", len(refused), kind="order", metric="count", scope="refused", **W)
            b.put("note.refused_total", _money(sum(float(r["total"]) for r in refused)), kind="order", metric="money",
                  scope="refused", **W)
            lines.append(("note_class", F("note_class_refused", ("code.class",))))
        elif rows:
            lines.append(("note_class", F("note_class", ("code.class",))))
        if cust:
            lines.append(("note_backfill", T("note_no_backfill")))
        if rows and "error_recipients" in org:
            b.put("note.recipients", int(org.get("error_recipients") or 0), kind="org", metric="count",
                  scope="error_recipients", source="live_table")
            b.put("note.emailed", sum(1 for r in rows if int(r.get("num_failures") or 0) >= MAX_TRIES), kind="order",
                  metric="count", scope="emailed", **W)
            each = each_try(fx)
            if erp_name == "NetSuite":
                b.put("code.netsuite", NETSUITE_EMAIL_LINES, kind="org", metric="code", scope="netsuite_email",
                      source="server_code")
                lines.append(("note_email", F("note_email_netsuite")))
            elif each:
                b.put("code.each_try", each, kind="org", metric="code", scope="each_try_email", source="server_code")
                lines.append(("note_email", F("note_email_each")))
            else:
                b.put("note.max", MAX_TRIES, kind="order", metric="max_tries", scope="error_email", source="server_code")
                lines.append(("note_email", F("note_email")))
        if erp and cust:
            items = []
            for i, r in enumerate(erp):
                b.put("li.number", r["number"], fid=f"ne{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                b.put("li.total", _money(float(r["total"])), fid=f"ne{i}.total", kind="order", metric="money",
                      scope="order", source="live_table")
                items.append(b.say("{li.number} ({li.total})"))
            b.word("note.erp_list", _and_said(items))
            lines.append(("note_erp", F("note_erp")))
        for key, group, fid in (("refused", refused, "nr"), ("early", early, "nb"), ("dup", dup, "nd")):
            if not group:
                continue
            items = []
            for i, r in enumerate(group):
                b.put("li.number", r["number"], fid=f"{fid}{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                said = r["erp_said"] or _erp_words(_latest_erp_answer(r))
                b.put("li.error", said, fid=f"{fid}{i}.said", kind="order", metric="export_error", scope="order",
                      source="live_table")
                items.append(b.say("{li.number} (\"{li.error}\")"))
            b.word(f"note.{key}_list", _and_said(items))
            if key == "early":
                b.put("note.live_since", day(parse_ts(live_since)), raw=live_since, kind="org", metric="date",
                      scope="push_live_since", source="context_record")
            lines.append((f"note_{key}", F(f"note_{key}")))
        rest = [r for r in other if r not in dup]
        if rest:
            items = []
            for i, r in enumerate(rest):
                b.put("li.number", r["number"], fid=f"no{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                # review round 4: each order's full reason, folded to one line (the 60-character cut lost it)
                b.put("li.error", " ".join((r.get("error_text") or "").split()), fid=f"no{i}.error", kind="order",
                      metric="export_error", scope="order", source="live_table")
                items.append(b.say("{li.number} ({li.error})"))
            b.word("note.other_list", _and_said(items))
            lines.append(("note_other", F("note_other")))
        for i, r in enumerate(x for x in rows if int(x.get("num_failures") or 0) > 1):
            lines.append((f"note_again{i}", _tries_line(b, r, f"ra{i}", "note_failed_again")))
        if waiting:
            items = []
            b.as_of = read_as_of(fx, "waiting_no_failure", b.card_as_of)
            for i, w in enumerate(waiting):
                b.put("li.number", w["number"], fid=f"nw{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                b.put("li.total", _money(float(w["total"])), fid=f"nw{i}.total", kind="order", metric="money",
                      scope="order", source="live_table")
                b.put("li.date", day(parse_ts(w["created"]), year=False), raw=w["created"][:10], fid=f"nw{i}.created",
                      kind="order", metric="date", scope="order", source="live_table")
                b.word("li.type", w.get("type") or "no order type")
                b.word("li.nocust", ", no customer number" if w.get("has_customer_number") is False else "")
                items.append(b.say("{li.number} ({li.type}, {li.total}, since {li.date}{li.nocust})"))
            b.word("note.waiting", _and_said(items))
            lines.append(("note_waiting", F("note_waiting", ("code.a1",))))
    later = fx.get("failed_then_exported") or []
    ctx_live = str(((fx.get("context") or {}).get("live_since")) or "")[:10]
    # LOCKED 26, class J: with a recorded go-live, the tries before it get their own line (_context_lines); this line
    # counts only the ones after it. Every try is still named below for support (LOCKED 10).
    post = [r for r in later if r["created"][:10] >= ctx_live] if ctx_live else later
    b.as_of = read_as_of(fx, "failed_then_exported", b.card_as_of)
    if later:
        b.word("ft.erp", erp_name)
    if post:  # read R3: orders that failed a try and reached the ERP on a later one, named for support (MS-B1)
        b.put("ft.count", len(post), kind="order", metric="count", scope="failed_then_exported", **W)
        dates = sorted(r["created"][:10] for r in post)
        f2, l2 = day_range(parse_ts(dates[0]), parse_ts(dates[-1]))
        b.put("ft.first", f2, raw=dates[0], kind="order", metric="date", scope="failed_then_exported", source="live_table")
        b.put("ft.last", l2, raw=dates[-1], kind="order", metric="date", scope="failed_then_exported", source="live_table")
        lines.append(("note_failed_then", F("note_failed_then", ("orders.submitted",))))
    if later:
        if erp_name == "NetSuite":
            if "code.netsuite" not in b.reg:
                b.put("code.netsuite", NETSUITE_EMAIL_LINES, kind="org", metric="code", scope="netsuite_email",
                      source="server_code")
            b.put("code.netsuite_since", "October 15, 2026", raw=NETSUITE_SINCE[0], kind="org", metric="date",
                  scope="netsuite_email", source="server_code")
            b.put("code.netsuite_first", NETSUITE_SINCE[1], kind="org", metric="code", scope="netsuite_email",
                  source="server_code")
            lines.append(("note_email_tries", F("note_email_tries")))
            if "error_recipients" in org:  # read R4 (item 7): who is set today, as a count; addresses stay private
                b.as_of = read_as_of(fx, "org", b.card_as_of)
                n_rec = int(org.get("error_recipients") or 0)
                if "note.recipients" not in b.reg:
                    b.put("note.recipients", n_rec, kind="org", metric="count", scope="error_recipients",
                          source="live_table")
                b.put("note.recipients_on", day(parse_ts(b.as_of)), raw=b.as_of, kind="org", metric="date",
                      scope="error_recipients", source="live_table")
                lines.append(("note_recipients", F("note_recipients_now" if n_rec == 0 else "note_recipients_some")))
        groups: dict[str, list] = {}
        for i, r in enumerate(later):
            if len(_tries(r)) <= 1 and int(r.get("num_failures") or 0) <= 1:
                groups.setdefault((_tries(r) or ["no message logged"])[0], []).append((i, r))
        for j, (msg, members) in enumerate(sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))):
            b.put("fg.error", msg, fid=f"fg{j}.error", kind="order", metric="export_error", scope="order",
                  source="live_table")
            b.put("fg.count", len(members), fid=f"fg{j}.count", kind="order", metric="count", scope="error_group", **W)
            nums = []
            for i, r in members:
                b.put("li.number", r["number"], fid=f"ft{i}.number", kind="order", metric="code", scope="order",
                      source="live_table")
                nums.append(b.say("{li.number}"))
            b.word("fg.orders", _and_said(nums))
            b.word("fg.noun", plural(len(members), "order", "orders"))
            lines.append((f"note_error{j}", F("note_error_group")))
        for i, r in enumerate(x for x in later if len(_tries(x)) > 1 or int(x.get("num_failures") or 0) > 1):
            lines.append((f"note_tries{i}", _tries_line(b, r, f"fm{i}", "note_failed_more", erp_name)))
    return lines


def _tries_line(b, r: dict, fid: str, name: str, erp_name: str = "the ERP"):
    """An order that failed more than once, with its tries in order, in the log's own words."""
    b.put("tr.number", r["number"], fid=f"{fid}.number", kind="order", metric="code", scope="order", source="live_table")
    b.put("tr.date", day(parse_ts(r["created"]), year=False), raw=r["created"][:10], fid=f"{fid}.created", kind="order",
          metric="date", scope="order", source="live_table")
    b.put("tr.total", _money(float(r.get("total") or 0)), fid=f"{fid}.total", kind="order", metric="money",
          scope="order", source="live_table")
    b.put("tr.times", int(r.get("num_failures") or len(_tries(r))), fid=f"{fid}.times", kind="order",
          metric="failed_tries", scope="order", source="live_table")
    msgs = []
    for k, m in enumerate(_tries(r)):
        b.put("tr.msg", m, fid=f"{fid}.msg{k}", kind="order", metric="export_error", scope="order", source="live_table")
        msgs.append(b.say("\"{tr.msg}\""))
    b.word("tr.msgs", join(msgs[:1] + [join([", then ", m]) for m in msgs[1:]]) if msgs else "no message logged")
    b.word("tr.erp", erp_name)
    return b.say(template(CONTRACT, name))


def _and_said(items: list):
    if len(items) == 1:
        return items[0]
    return join([join(items[:-1], ", "), " and ", items[-1]])


def _typed_result(b, parts: dict, layout: str, outcome: str, audience: str, notes: list, submitted: int, base, rows,
                  received_head: bool = True):
    """The claim check over the card and the note (enforced: BC-DO-01 lists quantifier_covers_set); a dropped part is
    left out of what is shown and counted. A dropped required part no longer fails the run (hardening rule 2): the card
    isn't shown, the finding is written for support with its counts, and common.finish names the dropped sentence."""
    req = checks.required_parts(checks.load(checks.CHECKS / "BC-DO-01" / "check.yml"), audience)
    order = ["headline", "happened", "found", "ask", "means", "self_serve", "we_do", "source", "tail", "checked"]
    # the clean headline speaks for every order that reached SuperCat (scope received: LOCKED item 17); a finding's
    # headline counts its own orders; so does a clean run's headline about refusals before go-live (LOCKED item 26)
    about = {"kind": "order", "scope": "received"} if outcome == NOTHING and received_head else {"kind": "order"}
    cparts = []
    for name in order:
        if name not in parts:
            continue
        xs = parts[name] if isinstance(parts[name], list) else [parts[name]]
        cparts.append(claim_check.Part(name, [claim_check.Claim(str(x), about if name == "headline" else {"kind": "order"},
                                                                list(getattr(x, "cites", ()))) for x in xs if x],
                                       name in req))
    card = claim_check.Card(CONTRACT, "client" if audience == "client" else "internal", b.as_of, cparts)
    out = claim_check.check(card, b.reg)
    gone = {d["part"] for d in out.dropped}
    keep = {k: v for k, v in parts.items() if k not in gone}
    if out.failed:  # hardening rule 2: a failed sentence drops only itself; the finding goes to support, never lost
        audience = "support"
        head = keep.get("headline") or template(CONTRACT, "head_kept")
        happened = [keep["happened"]] if keep.get("happened") else [template(CONTRACT, "happened_kept")]
        answer = card2("alert" if outcome == ALERT else "nothing", head, happened=happened, found=keep.get("found"),
                       tail=keep.get("tail"), checked=keep.get("checked") or f"{submitted:,} of {submitted:,} orders.")
        card = out.kept_card(card)
    elif layout == "card5":
        answer = card5("alert", keep["headline"], keep["happened"], keep["ask"], happened=keep.get("found"),
                       means=keep.get("means"), self_serve=keep.get("self_serve"), we_do=keep.get("we_do"),
                       source=keep.get("source"), tail=keep.get("tail"), checked=keep["checked"])
    else:
        answer = card2("alert" if outcome == ALERT else "nothing", keep["headline"], happened=[keep["happened"]],
                       found=keep.get("found"), means=keep.get("means"), self_serve=keep.get("self_serve"),
                       checked=keep["checked"])
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    res = Result(RULE_ID, VERSION, outcome, submitted, submitted, answer, base, rows, "", audience)
    res.cards = {"card": (card, b.reg)}
    res.claims = {"card": out.record()}
    if notes:
        ncard = claim_check.Card(CONTRACT, "internal", b.as_of,
                                 [claim_check.Part(n, [claim_check.Claim(str(x), {"kind": "order"},
                                                                         list(getattr(x, "cites", ())))]) for n, x in notes])
        nout = claim_check.check(ncard, b.reg)
        res.note = internal_note(CONTRACT, [c.text for p in nout.kept for c in p.claims])
        res.cards["note"] = (ncard, b.reg)
        res.claims["note"] = nout.record()
    return res


def conditions(fx: dict) -> set:
    """What holds for this org, for the not_checked lines' `when:` (checks/BC-DO-01/check.yml): orders pushed to an ERP,
    and which exporter."""
    org = fx.get("org") or {}
    push = bool(org.get("push"))
    code = str(org.get("code") or org.get("export_type") or "").lower()
    return ({"push", "erp"} if push else set()) | ({"netsuite"} if push and "netsuite" in code else set())


def evaluate(fx: dict) -> Result:
    res = evaluate_rows(fx) if "stuck" in fx else _evaluate_v02(fx)
    res.conditions = conditions(fx) | getattr(res, "conditions_extra", set())
    return res


def _evaluate_v02(fx: dict) -> Result:
    # v0.2 path (sentence): the older fixtures carry counts per order type only.
    org = fx["org"]
    days = window_days(fx["header"].get("window", ""), LOOKBACK_DAYS)

    if not org.get("export_type") or not org.get("push"):
        submitted = sum(g.get("n", 0) for g in fx.get("order_groups", []))
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, submitted,
            shape("not_checked", "This account doesn't send orders to an ERP on submit, so there was nothing to look at",
                  proof=[f"What we checked: 0 of {submitted} submitted orders in the last {days} days"]),
            ["export type is blank or Pull: push not configured"],
        )

    types = fx["order_types"]
    in_scope = sum(t["failed"] for t in types)
    if in_scope == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            shape("not_checked", f"No order failed to go to your ERP in the last {days} days, so there was nothing to "
                  "look at", proof=["What we checked: 0 of 0"]),
        )

    counted = [t for t in types if t["exported"] > 0 and t["stuck"] > 0]
    not_counted = sum(t["stuck"] for t in types if t["exported"] == 0)
    stuck = sum(t["stuck"] for t in counted)
    if not_counted == 1:
        skipped = "1 is of an order type your ERP has taken none of in that time, so it is not counted"
    elif not_counted:
        skipped = f"{not_counted} are order types your ERP has taken none of in that time, so they are not counted"
    else:
        skipped = ""
    facts = [f"counted {stuck}, not counted {not_counted} (order type never exported in the window)"]
    checked = f"What we checked: {in_scope} of {in_scope} orders with a failed send in the last {days} days"

    if stuck == 0:
        return Result(
            RULE_ID, VERSION, NOTHING, in_scope, in_scope,
            shape("nothing", f"Every order that failed to go to your ERP in the last {days} days went through later",
                  wrong=[skipped[:1].upper() + skipped[1:] + "." if skipped else ""], proof=[checked]),
            facts,
        )

    one_attempt = all(t["stuck_one_attempt"] == t["stuck"] for t in counted)
    first, last = day_range(min(parse_ts(t["first_stuck"]) for t in counted),
                            max(parse_ts(t["last_stuck"]) for t in counted))
    one = stuck == 1
    noun, have = ("order", "hasn't") if one else ("orders", "haven't")
    when = f"on {last}" if one else f"between {first} and {last}"
    tried = (" Each was tried once and not sent again." if not one else " It was tried once and not sent again."
             ) if one_attempt else ""
    return Result(
        RULE_ID, VERSION, ALERT, in_scope, in_scope,
        shape("alert", f"{stuck} {noun} submitted {when} {have} gone to your ERP",
              wrong=[f"{'It' if one else 'They'} failed to go to your ERP and {have} gone since.{tried}"
                     + (f" {skipped[:1].upper() + skipped[1:]}." if skipped else "")],
              matters=[f"{'It isn' if one else 'They aren'}'t in your ERP, so {'it' if one else 'they'} won't ship "
                       "until sent again."],
              steps=["Read the error on each order in the Admin Console, correct what it names, and click Resend."],
              proof=[checked]),
        facts,
    )
