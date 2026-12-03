"""Tests for the ERP reply catalog (rules/erp_replies.py).

    python3 -I agents/data_ops/rules/test_erp_replies.py

1. Every entry is whole: its fields take only their allowed values, and it cites code (path:line under app/); where
   the supercat_server checkout is on this machine each cited file exists at CODE_AT and each cited line is inside it
   ("{Xn}" in a path is resolved from the private X-code key; without the key those cites are NOT CHECKED).
2. Every say uses every named group of its match, and no slot that isn't a group.
3. Words: no "retired", "main picture", "Not written yet", "in your account" or "Needs attention" in a say or matters.
4. SAMPLES: one pseudonymised reply per real shape seen in the saved order reads (2026-11-11 and 2026-11-19), plus
   shapes the code writes that no read has shown yet. No real customer number, name, email, order or document
   number: values are C-1001, ITEM-1001, "Customer One" style. Each must match exactly one entry, the one named, with
   the kind named, and render with every value in it.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import erp_replies as ER  # noqa: E402
import patterns as P  # noqa: E402

SERVER = Path("~/scratch/dataops/supercat_server").expanduser()
XKEY = Path("~/scratch/dataops/private/fixture_orgs.md").expanduser()  # the private X-code key (| Xn | name |)


def xnames() -> dict[str, list[str]]:
    """{Xn: the path spellings of its name} from the private key; empty without it (those cites: NOT CHECKED)."""
    if not XKEY.is_file():
        return {}
    out = {}
    for code, name in re.findall(r"^\|\s*(X\d+)\s*\|\s*([A-Za-z]+)\s*\|", XKEY.read_text(encoding="utf-8"), re.M):
        out["{" + code + "}"] = [name.lower(), re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()]
    return out
BANNED = ("retired", "main picture", "not written yet", "in your account", "needs attention")
FIELDS = ("id", "erps", "tier", "fallback", "match", "kind", "fixer", "matters", "say", "row", "code")

U1, U2, U3 = ("0a1b2c3d-0000-4000-8000-000000000001", "0a1b2c3d-0000-4000-8000-000000000002",
              "0a1b2c3d-0000-4000-8000-000000000003")
CORR = f"  CorrelationId:  {U1}."


def bc_hash(code, msg, target=None):
    """Business Central's OAuth2-wrapped error, as exporter X5 stores it."""
    t = f', "target"=>"{target}"' if target else ""
    tj = f',"target":"{target}"' if target else ""
    return (f'Exception: {{"code"=>"{code}", "message"=>"{msg}{CORR}"{t}}}: \n'
            f'{{"error":{{"code":"{code}","message":"{msg}{CORR}"{tj}}}}} {U2}')


LOCK = ("We can't save your changes right now, because a record in table '{t}' is being updated in a transaction done "
        "by another session.\\r\\n\\r\\nYou'll have to wait until the other transaction has completed, which may take "
        "a while. Please try again later.")
CO_HARD = ('400 Bad Request\n{{"Message":"The system couldn\'t capture the order.  Please try again later. Status: 400 '
           'Bad RequestResponse body result message: {{\\"Message\\":\\"Error: Following Hard Error(s) Found - No Order '
           'Created|{e}|\\"}}"}}')

# (export_type, stored reply, entry id, kind)
SAMPLES = [
    # Business Central (exporter X5): real shapes
    ("X5", "Order is a resubmission. Will not be sent to Business Central.", "bc_resubmission", "duplicate"),
    ("X5", bc_hash("Internal_ServerError", LOCK.format(t="Reservation Entry")), "bc_locked", "retry"),
    ("X5", bc_hash("Internal_ServerError", LOCK.format(t="Reservation Entry"), "Quantity"), "bc_locked", "retry"),
    ("X5", bc_hash("Internal_ServerError", LOCK.format(t="Sales Line")), "bc_locked", "retry"),
    ("X5", "Exception: undefined method `length' for nil:NilClass\n\n      if order.ship_to_code.length < 40\n"
               f"                           ^^^^^^^ {U3}", "bc_blank_ship_to_crash", "exporter_crash"),
    ("X5", bc_hash("Internal_InvalidTableRelation", "The field Ship-to Code of table Sales Header contains a value "
                       "(S-1001) that cannot be found in the related table (Ship-to Address)."),
     "bc_ship_to_not_found", "invalid_field"),
    ("X5", "Exception: The record in table Sales Header already exists. Identification fields and values: Document "
               f"Type='Order',No.='9001-010126-1'{CORR} {U2}", "bc_already_exists", "duplicate"),
    ("X5", f"Exception:  {U3}", "bc_blank_exception", "other"),
    ("X5", bc_hash("Internal_InvalidTableRelation", "The field Variant Code of table Sales Price contains a value "
                       "(OPT-1) that cannot be found in the related table (Item Variant)."),
     "bc_variant_not_found", "invalid_field"),
    ("X5", bc_hash("Internal_InvalidTableRelation", "The field Variant Code of table Sales Price contains a value "
                       "(OPT-2) that cannot be found in the related table (Item Variant).", "Variant_Code"),
     "bc_variant_not_found", "invalid_field"),
    ("X5", "Exception: InvalidTableRelation - The field Sell-to Customer No. of table Sales Header contains a value "
               f"(C-1001) that cannot be found in the related table (Customer).{CORR} {U2}",
     "bc_customer_not_found", "customer_not_in_erp"),
    ("X5", "Exception: DialogException - You cannot create this type of document when Customer C-1002 is blocked "
               f"with type All{CORR} {U2}", "bc_customer_blocked", "other"),
    ("X5", "Exception: StringExceededLength - The length of the string is 40, but it must be less than or equal to "
               f"35 characters. Value: PO FOR CUSTOMER ONE, SECOND LOCATION{CORR} {U2}", "bc_value_too_long",
     "invalid_field"),
    # Business Central (exporter X5): code-only shapes
    ("X5", "Rep rep-one does not have any territory codes. This is required in order to populate the Salesperson "
               "Code in BC.", "bc_rep_no_territory", "invalid_field"),
    ("X5", "Not configured for API access", "bc_not_configured", "auth"),
    ("X5", "Exception: InvalidTableRelation - The field Location Code of table Sales Line contains a value (W-1) "
               f"that cannot be found in the related table (Location).{CORR} {U2}", "bc_missing_related",
     "invalid_field"),
    ("X5", f"Exception: Something new went wrong {U2}", "bc_other", "other"),
    ("X5", "PG::ConnectionBad: could not connect", "bc_unknown", "other"),
    ("X5", f"Exception: Net::ReadTimeout with #<TCPSocket:(closed)> {U2}", "timeout", "retry"),
    # QuickBooks: real shapes
    ("QuickBooks", "QuickBooks customer has no default GST/HST tax code", "qb_no_tax_code", "invalid_field"),
    ("QuickBooks", "Customer number is required", "customer_number_required", "customer_not_in_erp"),
    ("QuickBooks", "QuickBooks customer id is missing from billto_qbocustomerid for C-1001",
     "qb_no_customer_id", "customer_not_in_erp"),
    ("QuickBooks", "QuickBooks customer id is missing from billto_qbocustomerid for C 1003",
     "qb_no_customer_id", "customer_not_in_erp"),
    ("QuickBooks", ": A business validation error has occurred while processing your request:\n\tBusiness Validation "
                   "Error: Make sure all your transactions have a GST/HST rate before you save.",
     "qb_business_validation", "invalid_field"),
    ("QuickBooks", ": A business validation error has occurred while processing your request:\n\tBusiness Validation "
                   "Error: Were sorry, QuickBooks encountered an error while calculating tax. Try reselecting the tax "
                   "rate or reentering the product/service item and saving the form again.",
     "qb_business_validation", "invalid_field"),
    ("QuickBooks", ": Duplicate Document Number Error:\n\tDuplicate Document Number Error : You must specify a different "
                   "number. This number has already been used. DocNumber=PO-1001 is assigned to TxnType=Estimate with "
                   "TxnId=5001", "qb_duplicate_number", "duplicate"),
    ("QuickBooks", ": Duplicate Document Number Error:\n\tDuplicate Document Number Error : You must specify a different "
                   "number. This number has already been used. DocNumber=Customer One 01-01-26 is assigned to "
                   "TxnType=Estimate with TxnId=5002", "qb_duplicate_number", "duplicate"),
    # QuickBooks: code-only shapes
    ("QuickBooks", "QuickBooks customer not found", "qb_customer_not_found", "customer_not_in_erp"),
    ("QuickBooks", "QuickBooks token refresh failed: invalid_grant", "qb_auth", "auth"),
    ("QuickBooks", "No catalog_api_configuration['quickbooks'] for org-one", "qb_auth", "auth"),
    ("QuickBooks", "Something QuickBooks said", "qb_other", "other"),
    # exporter X1: real shapes
    ("X1", CO_HARD.format(e="Header Create Failed - Customer PO# Already Exists (1000)"), "co_po_exists",
     "duplicate"),
    ("X1", "Warehouse custom field is required", "co_warehouse_required", "invalid_field"),
    ("X1", CO_HARD.format(e="-Invalid Promo Code"), "co_invalid_promo", "invalid_field"),
    ("X1", '400 Bad Request\n{"Message":"Customer number: C-1001. No records found for the specified ShipTo = '
                'S-1."}', "co_ship_to_not_found", "invalid_field"),
    ("X1", CO_HARD.format(e="Header Create Failed - Customer On Credit Hold (1001)"), "co_credit_hold", "other"),
    # exporter X1: code-only shapes
    ("X1", CO_HARD.format(e="-Invalid Item ITEM-1001|-Invalid Promo Code"), "co_hard_error", "other"),
    ("X1", "Erp API key not configured", "co_api_key", "auth"),
    ("X1", '500 Internal Server Error\n{"Message":"An error has occurred."}', "http_reply", "other"),
    ("StdJSONv2", "404 Not Found\nno such route", "http_reply", "other"),
    ("StdJSON", "Unsuccessful response when sending order", "push_other", "other"),
    # NetSuite: real shapes
    ("NetSuite", "NetSuite country is required", "ns_country_required", "invalid_field"),
    ("NetSuite", "Net::ReadTimeout with #<TCPSocket:(closed)>", "timeout", "retry"),
    ("NetSuite", "Order surcharges are not mapped to NetSuite", "ns_surcharge_not_mapped", "other"),
    ("NetSuite", "Customer number is required", "customer_number_required", "customer_not_in_erp"),
    ("NetSuite", "Multiple NetSuite customers share customer.one@example.com", "ns_shared_email", "other"),
    ("NetSuite", "NetSuite request failed (400): Error while accessing a resource. Please enter value(s) for: Location.",
     "ns_value_required", "invalid_field"),
    # NetSuite: code-only shapes
    ("NetSuite", "NetSuite country is not mapped: Atlantis", "ns_country_not_mapped", "invalid_field"),
    ("NetSuite", "Order discount is not mapped to NetSuite", "ns_discount_not_mapped", "other"),
    ("NetSuite", "NetSuite location is required", "ns_setup_missing", "auth"),
    ("NetSuite", "Customer email is required", "ns_email_required", "invalid_field"),
    ("NetSuite", "NetSuite customer email does not match the customer number", "ns_email_mismatch", "other"),
    ("NetSuite", "NetSuite customer not found", "ns_customer_not_found", "customer_not_in_erp"),
    ("NetSuite", "NetSuite items not found: ITEM-1001, ITEM-1002", "ns_items_not_found", "invalid_field"),
    ("NetSuite", "Order has no line items", "ns_no_lines", "other"),
    ("NetSuite", "NetSuite request failed (401): Invalid login attempt.", "ns_auth", "auth"),
    ("NetSuite", "NetSuite request failed (500): An unexpected error occurred.", "ns_request_failed", "other"),
    ("NetSuite", "undefined method `[]' for nil", "ns_other", "other"),
    # exporter X3: real shapes
    ("X3", "Customer number is blank. This means the customer is an iPad-created customer.",
     "bl_customer_blank", "customer_not_in_erp"),
    ("X3", "HTTP error: non-200 status code sending request to http://erp.example.com:1000/OrderService.svc",
     "bl_http_no_reason", "other"),
    # exporter X3: code-only shapes
    ("X3", "HTTP error: Item ITEM-1001 is not valid.", "bl_http_reason", "other"),
    ("X3", "ErpApi::TimeoutError", "timeout", "retry"),
    ("X3", "Unknown Exception: bad XML", "bl_other", "other"),
    # exporter X4 and the rest: code-only shapes
    ("X4", "Customer number is required", "customer_number_required", "customer_not_in_erp"),
    ("X4", "Business Central did not return a sales order id", "lc_no_order_id", "other"),
    ("X4", "OAuth token request failed: invalid_client", "lc_auth", "auth"),
    ("X4", "HTTP 400 for https://api.example.com/x", "lc_other", "other"),
    ("X2", "customer_num is required", "customer_number_required", "customer_not_in_erp"),
    ("X2", f"{U1}\nInternal server error: rejected", "ab_server_error", "other"),
    ("X6", "<error>bad order</error>", "push_other_legacy", "other"),
    (None, "Couldn't find Order with 'id'=12345", "order_gone", "other"),
    (None, "execution expired", "timeout", "retry"),
]


def check_entries() -> list[str]:
    bad, ids = [], set()
    for e in ER.CATALOG:
        i = e.get("id")
        for f in FIELDS:
            if f not in e:
                bad.append(f"{i}: no {f}")
        if i in ids:
            bad.append(f"{i}: id used twice")
        ids.add(i)
        if e["kind"] not in ER.KINDS:
            bad.append(f"{i}: kind {e['kind']!r}")
        if e["fixer"] not in ER.FIXERS:
            bad.append(f"{i}: fixer {e['fixer']!r}")
        if e["row"] not in ER.ROWS:
            bad.append(f"{i}: row {e['row']!r}")
        if e["erps"] is not None and any(x not in ER.ERPS for x in e["erps"]):
            bad.append(f"{i}: erps {e['erps']!r}")
        if e["fallback"] and e["erps"] is None:
            bad.append(f"{i}: a fallback names no exporter")
        if not e["code"] or any(not re.fullmatch(r"app/[\w/.{}]+\.rb:\d+(?:-\d+)?", c) for c in e["code"]):
            bad.append(f"{i}: code cites {e['code']!r}")
        groups = set((ER.BY_ID[e["variant_of"]] if e.get("variant_of") else e)["rx"].groupindex)  # a variant is
        # picked in code from its sibling's match (12-03: co_ship_to_no_customer) and says the sibling's groups
        slots = set(P.slots_of(e["say"])) | set(P.slots_of(e.get("detail") or ""))  # a group said in Details only
        # (Kylor's read of the 11-25a pages: the busy reply's table name moves off the face)
        if groups - slots:
            bad.append(f"{i}: say leaves out {sorted(groups - slots)}")
        if slots - groups:
            bad.append(f"{i}: say names {sorted(slots - groups)}, not groups")
        for f in ("say", "matters"):
            low = e[f].lower()
            for w in BANNED:
                if w in low:
                    bad.append(f"{i}: {f} says {w!r}")
    return bad


def check_code_cites() -> tuple[list[str], int]:
    """Each cited file exists at CODE_AT and each cited line is inside it. NOT CHECKED (0 evaluated) without the
    checkout."""
    if not (SERVER / ".git").exists():
        return [], 0
    bad, n, lines, xs = [], 0, {}, xnames()
    for e in ER.CATALOG:
        for c in e["code"]:
            path, rng = c.split(":")
            token = re.search(r"\{X\d+\}", path)
            if token:
                if token.group(0) not in xs:
                    continue
                cands = [path.replace(token.group(0), x) for x in xs[token.group(0)]]
                path = next((q for q in cands if subprocess.run(["git", "-C", str(SERVER), "cat-file", "-e",
                             f"{ER.CODE_AT}:{q}"], capture_output=True).returncode == 0), cands[0])
            if path not in lines:
                r = subprocess.run(["git", "-C", str(SERVER), "show", f"{ER.CODE_AT}:{path}"], capture_output=True,
                                   text=True)
                lines[path] = len(r.stdout.splitlines()) if r.returncode == 0 else None
            n += 1
            if lines[path] is None:
                bad.append(f"{e['id']}: {path} not at {ER.CODE_AT}")
            elif int(rng.split("-")[-1]) > lines[path]:
                bad.append(f"{e['id']}: {c} is past the end ({lines[path]} lines)")
    return bad, n


def check_samples() -> list[str]:
    bad, used = [], set()
    for erp, text, want, kind in SAMPLES:
        hits = ER.matches(erp, text)
        if [h["id"] for h in hits] != [want]:
            bad.append(f"sample {want}: matched {[h['id'] for h in hits]} for {text!r}")
            continue
        used.add(want)
        c = ER.classify(erp, text)
        if c["kind"] != kind:
            bad.append(f"sample {want}: kind {c['kind']!r}, want {kind!r}")
        if "None" in c["say"] or "{" in c["say"] and "{" not in text:
            bad.append(f"sample {want}: said {c['say']!r}")
        low = c["say"].lower()
        for w in BANNED:
            if w in low:
                bad.append(f"sample {want}: says {w!r}")
        detail = P.render(c["entry"].get("detail") or "", c["groups"])  # a value said in Details only (round 2)
        for g, v in c["groups"].items():
            if v and ER._clean(v).rstrip(".") not in c["say"] + " " + detail:
                bad.append(f"sample {want}: the value of {g} ({v!r}) is not in {c['say']!r}")
    missing = set(ER.BY_ID) - used - {e["id"] for e in ER.CATALOG if e.get("variant_of") in used}
    if missing:
        bad.append(f"entries with no sample: {sorted(missing)}")
    return bad


def check_backlog_and_reply(kind_do=None, entry_do=None, kind_reply=None, entry_reply=None) -> list[str]:
    """The backlog table's lines and the order rows' answers (Kylor, 2026-11-20, rules 3 and 6): every kind has a "what
    to do" line and an answer; every entry-level line names a catalog entry or an order state; every "what to do" a
    reason can show is one plain line, filled, with no hedge; every answer is a reply pattern."""
    import patterns as P
    kind_do = ER.KIND_DO if kind_do is None else kind_do
    entry_do = ER.ENTRY_DO if entry_do is None else entry_do
    kind_reply = ER.KIND_REPLY if kind_reply is None else kind_reply
    entry_reply = ER.ENTRY_REPLY if entry_reply is None else entry_reply
    ids = {e["id"] for e in ER.CATALOG} | set(ER.STATE)
    bad = [f"KIND_DO: no line for {k}" for k in ER.KINDS if k not in kind_do]
    bad += [f"KIND_REPLY: no answer for {k}" for k in ER.KINDS if k not in kind_reply]
    for name, table in (("ENTRY_DO", entry_do), ("ENTRY_REPLY", entry_reply), ("ENTRY_WHY", ER.ENTRY_WHY)):
        bad += [f"{name}: {k} is no entry or state" for k in table if k not in ids]
    for e in ER.CATALOG + ER.STATES:
        line = ER.do_line(e, "Pseudoerp") if (entry_do is ER.ENTRY_DO and kind_do is ER.KIND_DO) else \
            P.render(entry_do.get(e["id"]) or kind_do.get(e["kind"], ""), {"erp": "Pseudoerp"})
        if not line or "{" in line or "\n" in line or re.search(r"\b(?:may|might|probably|likely)\b", line):
            bad.append(f"{e['id']}: its what-to-do line isn't one plain filled line: {line!r}")
    for k, v in list(kind_reply.items()) + list(entry_reply.items()):
        for part in ("we", "self"):
            if v.get(part) and v[part] not in P.PATTERNS:
                bad.append(f"answer {k}: {part} {v[part]!r} is no pattern")
    return bad


def seeded_backlog_and_reply() -> list[str]:
    """Each rule of check_backlog_and_reply catches its seeded wrong case."""
    cases = {"a kind with no line": dict(kind_do={k: v for k, v in ER.KIND_DO.items() if k != "retry"}),
             "a hedged line": dict(entry_do=dict(ER.ENTRY_DO, not_tried="It may be fine.")),
             "a line for no entry": dict(entry_do=dict(ER.ENTRY_DO, no_such="Resend.")),
             "an answer that is no pattern": dict(kind_reply=dict(ER.KIND_REPLY, retry=dict(we="reply.nothing")))}
    return [f"seeded case not caught: {k}" for k, c in cases.items() if not check_backlog_and_reply(**c)]


def run() -> list[str]:
    bad = check_entries() + check_samples() + check_backlog_and_reply() + seeded_backlog_and_reply()
    code_bad, n = check_code_cites()
    total = sum(len(e["code"]) for e in ER.CATALOG)
    print(f"code cites: evaluated {n} of {total}" + ("" if n else " (NOT CHECKED: no supercat_server checkout)"))
    return bad + code_bad


def main() -> int:
    bad = run()
    for b in bad:
        print("FAIL", b)
    print(f"erp replies: {len(ER.CATALOG)} entries, {len(SAMPLES)} samples, "
          f"{'all pass' if not bad else f'{len(bad)} failures'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
