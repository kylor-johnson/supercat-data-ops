"""The ERP reply catalog: what orders.export_errors says, classified (the same shape as rules/message_catalog.py).

When eCat pushes a submitted order to the client's ERP, OrderExporting.export_order appends whatever the exporter
returned to orders.export_errors (a JSON list of strings; app/services/order_exporting.rb:42-64, app/models/
order.rb:372-383). Each string is either a literal SuperCat's own exporter writes (a validation that stopped the order
before it was sent, or a Ruby error inside the exporter) or the ERP's own answer passed through. Derived from
supercat_server's code (origin/master at CODE_AT, read with git show and git grep only). One entry per reply shape:

    id       a short key, stable across builds
    erps     the exporters that write it (None: any exporter): organizations.export_type as it is for the generic and
             ERP-named ones (QuickBooks, NetSuite, StdJSON, StdJSONv2; app/services/order_exporting.rb:2-12), and the
             X-code for an exporter named after a client or an integrator (X1 to X6; the key is private, as for every
             other import_account erp_code). Pass the same key to classify()
    tier     0 for a specific shape; higher tiers are the per-exporter fallbacks, tried only when no lower tier
             matches. classify() takes the lowest tier with a match; two matches in that tier raise
    fallback True on the per-exporter "anything else" entries: classify(None, text) skips them
    match    a regex over one stored string, with a named group for every value it carries (customer number,
             ship-to, field, value, order or document number, the ERP's full reason as `detail`)
    kind     retry | customer_not_in_erp | duplicate | invalid_field | exporter_crash | auth | other (KINDS)
    fixer    client | supercat | nobody
    matters  one plain sentence for an admin: what the office sees because of it
    say      the row sentence, rendered with rules/patterns.render(): every named group is a slot, an optional one
             written {x??...|...}; the ERP's reason is quoted whole, never cut at the first clause
    row      attention | confirm | support_only
    code     path:line at CODE_AT for the reply and for what it means; "{Xn}" stands for the X-coded exporter's name in
             the path (the test resolves it from the private key; without it those cites are NOT CHECKED)

Read before relying on a row (from the code, not assumed):

  * eCat never retries an order on its own. export_org_orders has no caller; an order goes again only when someone
    presses Resend (app/controllers/orders_controller.rb:221-238), which ignores the three-try limit. "retry" means the
    cause was passing; a Resend is still needed.
  * Business Central through exporter X5 builds an order in steps: create the sales header, then set the ship-to,
    then add the lines one by one (app/services/order_exporting/{X5}.rb:46-75). Anything that fails after the
    header (a lock on Sales Line or Reservation Entry, an unknown ship-to code, a blank ship-to) leaves a header in
    Business Central with no or some lines, and the next Resend is refused with "already exists". Those rows say so.
  * exporter X1 wraps every refusal in "The system couldn't capture the order. Please try again later."; the inner "Hard
    Error" is the reason and is not a passing one (app/services/{X1}/order_exporter.rb:55-56).
  * exporter X3's "non-200 status code" reply keeps no reason: the ERP's answer is held on the exception but only the
    message is stored (app/models/{X3}_api.rb:538-539, 654-662; app/services/order_exporting.rb:57-62).

Words (COMMUNICATION.md "Kylor's wording calls"): plain admin words, the value and where it is; never "retired",
"main picture", "Not written yet". test_erp_replies.py checks the words, every slot, every cite, and a pseudonymised
sample of each real reply shape.

Use:

    import erp_replies as ER
    for text in json.loads(order["export_errors"] or "[]"):
        hit = ER.classify(erp_code, text)               # None: no entry; list it for Kylor, never a row
        hit["kind"], hit["row"], hit["fixer"], hit["say"], hit["groups"], hit["entry"]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import patterns as P  # noqa: E402

CODE_AT = "2989a5e11"  # supercat_server origin/master, read 2026-11-19

KINDS = ("retry", "customer_not_in_erp", "duplicate", "invalid_field", "exporter_crash", "auth", "other")
FIXERS = ("client", "supercat", "nobody")
ROWS = ("attention", "confirm", "support_only")
ERPS = ("QuickBooks", "NetSuite", "StdJSON", "StdJSONv2", "X1", "X2", "X3", "X4", "X5", "X6")

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"

# Business Central through exporter X5: "Exception: <message> <rollbar uuid>" (the {X5} exporter, lines 78-87). The
# message is Business Central's own, in one of three wrappings: bare; "<Description> - <message>" ({X5} api.rb, lines 406-412); or the OAuth2
# error's "{"code"=>..., "message"=>"..."(, "target"=>...)}: \n{json body}" ({X5} api.rb, lines 433-442). Business Central
# ends every message with "  CorrelationId:  <uuid>.".
WS_OPEN = r'^Exception: (?:\{"code"=>"[A-Za-z]+_[A-Za-z]+", "message"=>"|[A-Za-z]+ - )?'
WS_CLOSE = r'\s+CorrelationId:\s+' + UUID + r'\.(?:"(?:, "target"=>"[^"]*")?\}: \n\{.*\}\})? ' + UUID + r'\s*$'

# exporter X1: "<status line>\n<body>" (the {X1} exporter, lines 55-56); a refused order's body wraps the ERP's
# list of hard errors, each ended by "|".
CO_OPEN = (r'^\d{3} [^\n]*\n\{"Message":"The system couldn\'t capture the order\.\s+Please try again later\. Status: '
           r'[^"]*?Response body result message: \{\\"Message\\":\\"Error: Following Hard Error\(s\) Found - No Order '
           r'Created\|')
CO_CLOSE = r'\|?\\"\}"\}\s*$'

ANY = r"^(?P<detail>.*\S)\s*$"

WS = ("X5",)
QB = ("QuickBooks",)
CO = ("X1",)
NS = ("NetSuite",)
BL = ("X3",)
LC = ("X4",)
SJ = ("StdJSON", "StdJSONv2")

PIPE = "app/services/order_exporting.rb:42-64"
RESEND = "app/controllers/orders_controller.rb:221-238"
WS_RESCUE = "app/services/order_exporting/{X5}.rb:78-87"
WS_PHASES = "app/services/order_exporting/{X5}.rb:46-75"

CATALOG: list[dict] = [
    # ------------------------------------------------------------------------------------------------- any exporter
    dict(id="timeout", erps=None, tier=0,
         match=r"^(?:Exception: )?(?:Net::(?:Read|Open|Write)Timeout(?: with #<[^>]*>)?|execution expired|"
               r"Timed out (?:reading data from|connecting to) server|[A-Z][A-Za-z]*Api::TimeoutError|"
               r"Faraday::TimeoutError)(?: " + UUID + r")?\s*$",
         kind="retry", fixer="client",
         matters="The ERP took too long to answer, so eCat stopped waiting and can't tell whether the office has the order in the ERP.",
         say="The ERP took too long to answer and eCat stopped waiting, so it can't tell whether the order went in. "
             "Check the ERP for it first; if it isn't there, Resend it.",
         row="attention",
         code=[PIPE, "app/services/netsuite/api_client.rb:191-197", "app/services/netsuite/order_exporter.rb:48-57",
               "app/services/{X1}/order_exporter.rb:36-60", "app/models/{X3}_api.rb:543-544", RESEND]),
    dict(id="order_gone", erps=None, tier=0,
         match=r"^Couldn't find Order with '?id'?=(?P<order_id>\d+)",
         kind="other", fixer="nobody",
         matters="The order was deleted before eCat got to send it.",
         say="eCat couldn't send order record {order_id}: it was deleted before its turn came.",
         row="support_only",
         code=["app/services/order_exporting.rb:30-34", "app/services/order_exporting.rb:53-56"]),
    dict(id="customer_number_required", erps=QB + LC + NS + ("X2",), tier=0,
         match=r"^(?:Customer number is required|customer_num is required)\s*$",
         kind="customer_not_in_erp", fixer="client",
         matters="The order's customer has no customer number, so eCat didn't send it: the customer was added on the "
                 "iPad and isn't in the ERP yet.",
         say="The order's customer has no customer number (the customer was added on the iPad), so eCat didn't send "
             "it. Add the customer in the ERP, put its number on the customer in eCat, and Resend the order.",
         row="attention",
         # NetSuite wrote it too until supercat_server 2f7d5ef2d (2026-10-27); older failed orders still carry it.
         code=["app/services/quickbooks/order_exporter.rb:34-38", "app/services/{X4}/order_exporter.rb:37-41",
               "app/services/order_exporting/{X2}.rb:130-133", RESEND]),

    # ----------------------------------------------------------------------- Business Central through exporter X5
    dict(id="bc_locked", erps=WS, tier=0,
         match=WS_OPEN + r"We can't save your changes right now, because a record in table '(?P<table>[^']+)' is being "
               r"updated in a transaction done by another session\..*?Please try again later\." + WS_CLOSE,
         kind="retry", fixer="client",
         matters="Business Central was busy with someone else's change and turned the order away, so the office can't ship or invoice it from there until it goes in.",
         say="Business Central was busy with another change when the order arrived and turned it away for now; "
             "sending it again should work.",
         detail="Business Central's message named the records it was saving: {table}.",
         row="attention",
         code=[WS_RESCUE, WS_PHASES, "app/services/{X5}/api.rb:318-343", "app/services/{X5}/api.rb:433-442",
               RESEND]),
    dict(id="bc_customer_not_found", erps=WS, tier=0,
         match=WS_OPEN + r"The field Sell-to Customer No\. of table Sales Header contains a value \((?P<customer>[^)]*)\) "
               r"that cannot be found in the related table \(Customer\)\." + WS_CLOSE,
         kind="customer_not_in_erp", fixer="client",
         matters="The order's customer number isn't a customer in Business Central, so it created nothing.",
         say="Business Central has no customer {customer}, so it refused the order and created nothing. Add the "
             "customer in Business Central (or fix the number on the customer in eCat) and Resend.",
         row="attention",
         code=[WS_RESCUE, "app/services/order_exporting/{X5}.rb:125-129", "app/services/order_exporting/{X5}.rb:453-455",
               "app/services/{X5}/api.rb:392-412"]),
    dict(id="bc_ship_to_not_found", erps=WS, tier=0,
         match=WS_OPEN + r"The field Ship-to Code of table Sales Header contains a value \((?P<ship_to>[^)]*)\) that "
               r"cannot be found in the related table \(Ship-to Address\)\." + WS_CLOSE,
         kind="invalid_field", fixer="client",
         matters="The order's ship-to isn't one of the customer's ship-to addresses in Business Central.",
         say="Business Central has no ship-to address {ship_to} for this customer, so it refused the ship-to after "
             "the order's header was already created, without its lines. Add the ship-to in Business Central, then "
             "finish the order there; a Resend would be refused as already existing.",
         row="attention",
         code=[WS_RESCUE, WS_PHASES, "app/services/order_exporting/{X5}.rb:213-224", "app/services/{X5}/api.rb:433-442"]),
    dict(id="bc_variant_not_found", erps=WS, tier=0,
         match=WS_OPEN + r"The field Variant Code of table (?:Sales Price|Sales Line) contains a value \((?P<variant>[^)]*)\) "
               r"that cannot be found in the related table \(Item Variant\)\." + WS_CLOSE,
         kind="invalid_field", fixer="supercat",
         matters="An item's option choice has no matching variant in Business Central.",
         say="Business Central has no item variant {variant} for an item on the order. eCat builds that variant from "
             "the options picked and creates it first, so it should have been there; the order did not go in.",
         row="attention",
         code=[WS_RESCUE, "app/services/order_exporting/{X5}.rb:344-375", "app/services/order_exporting/{X5}.rb:392-403",
               "app/services/order_exporting/{X5}.rb:425-428", "app/services/order_exporting/{X5}.rb:238-249"]),
    dict(id="bc_already_exists", erps=WS, tier=0,
         match=r"^Exception: (?:[A-Za-z]+ - )?The record in table Sales Header already exists\. Identification fields "
               r"and values: Document Type='[^']*',No\.='(?P<order_number>[^']+)'" + WS_CLOSE,
         kind="duplicate", fixer="client",
         matters="Business Central already has this order number, usually from an earlier try that stopped part way.",
         say="Business Central already has a sales order {order_number}, so it refused to create it again. Check "
             "that order in Business Central and add anything missing there.",
         row="confirm",
         code=[WS_RESCUE, WS_PHASES, "app/services/order_exporting/{X5}.rb:125-128", "app/services/{X5}/api.rb:392-404"]),
    dict(id="bc_customer_blocked", erps=WS, tier=0,
         match=WS_OPEN + r"You cannot create this type of document when Customer (?P<customer>.+?) is blocked with type "
               r"(?P<block>\w+)" + WS_CLOSE,
         kind="other", fixer="client",
         matters="The customer is blocked in Business Central, so it won't take orders for them.",
         say="Customer {customer} is blocked in Business Central (block: {block}), so it refused the order and "
             "created nothing. Unblock the customer there if the order should go in, then Resend.",
         row="attention",
         code=[WS_RESCUE, "app/services/{X5}/api.rb:410-413"]),
    dict(id="bc_value_too_long", erps=WS, tier=0,
         match=WS_OPEN + r"The length of the string is (?P<length>\d+), but it must be less than or equal to "
               r"(?P<limit>\d+) characters\. Value: (?P<value>.*?)" + WS_CLOSE,
         kind="invalid_field", fixer="client",
         matters="A value typed on the order is longer than Business Central allows.",
         say="Business Central refused the order because a value on it is {length} characters long and it allows "
             "{limit}: \"{value}\". Shorten it on the order and Resend.",
         row="attention",
         code=[WS_RESCUE, "app/services/order_exporting/{X5}.rb:125-133", "app/services/{X5}/api.rb:392-412"]),
    dict(id="bc_blank_ship_to_crash", erps=WS, tier=0,
         match=r"^Exception: undefined method [`']length' for nil(?::NilClass)?(?:\s+if order\.ship_to_code\.length "
               r"< 40\s+\^+)? " + UUID + r"\s*$",
         kind="exporter_crash", fixer="supercat",
         matters="eCat's Business Central exporter fails on an order with no ship-to, after the order's header is "
                 "already in Business Central.",
         say="eCat's own exporter failed because the order has no ship-to code, after it had already created the "
             "order's header in Business Central with no lines. Finish the order in Business Central; a Resend would "
             "fail the same way.",
         row="attention",
         code=[WS_RESCUE, "app/services/order_exporting/{X5}.rb:46-62"]),
    dict(id="bc_blank_exception", erps=WS, tier=0,
         match=r"^Exception:  " + UUID + r"\s*$",
         kind="other", fixer="supercat",
         matters="The Business Central export failed without saying why.",
         say="The order didn't go to Business Central and no reason was recorded; support can look it up in the "
             "error log.",
         row="attention",
         code=[WS_RESCUE]),
    dict(id="bc_resubmission", erps=WS, tier=0,
         match=r"^Order is a resubmission\. Will not be sent to Business Central\.\s*$",
         kind="duplicate", fixer="client",
         matters="A resubmitted order is never sent to Business Central; its changes have to be made there by hand.",
         say="This is a resubmission of an order already sent, and eCat never sends resubmissions to Business "
             "Central. Make the changes on the original order in Business Central.",
         row="confirm",
         code=["app/services/order_exporting/{X5}.rb:90-95", "app/services/order_exporting/{X5}.rb:112-117"]),
    dict(id="bc_rep_no_territory", erps=WS, tier=0,
         match=r"^Rep (?P<rep>.+?) does not have any territory codes\. This is required in order to populate the "
               r"Salesperson Code in BC\.\s*$",
         kind="invalid_field", fixer="client",
         matters="A new customer's order needs the rep's territory code to fill the salesperson in Business Central.",
         say="Rep {rep} has no territory codes, and Business Central needs one as the salesperson for an order from "
             "a new customer, so eCat didn't send it. Give the rep a territory code and Resend.",
         row="attention",
         code=["app/services/order_exporting/{X5}.rb:97-99"]),
    dict(id="bc_not_configured", erps=WS, tier=0,
         match=r"^Not configured for API access\s*$",
         kind="auth", fixer="supercat",
         matters="eCat has no Business Central connection set up, so no order is sent.",
         say="eCat has no Business Central connection set up for this company, so the order wasn't sent.",
         row="attention",
         code=["app/services/order_exporting/{X5}.rb:34-35"]),
    dict(id="bc_missing_related", erps=WS, tier=1,
         match=WS_OPEN + r"The field (?P<field>.+?) of table (?P<table>.+?) contains a value \((?P<value>[^)]*)\) that "
               r"cannot be found in the related table \((?P<related>[^)]+)\)\." + WS_CLOSE,
         kind="invalid_field", fixer="client",
         matters="A value on the order isn't set up in Business Central.",
         say="Business Central refused the order: its {field} ({table}) is {value}, and there is no such entry in its "
             "{related} list.",
         row="attention",
         code=[WS_RESCUE, "app/services/{X5}/api.rb:392-412"]),
    dict(id="bc_other", erps=WS, tier=2, fallback=True,
         match=r"^Exception: (?P<detail>.*\S) " + UUID + r"\s*$",
         kind="other", fixer="client",
         matters="Business Central turned the order away; its reason is quoted.",
         say="Business Central refused the order: \"{detail}\".",
         row="attention",
         code=[WS_RESCUE, "app/services/{X5}/api.rb:367-447"]),
    dict(id="bc_unknown", erps=WS, tier=3, fallback=True, match=ANY,
         kind="other", fixer="supercat",
         matters="The Business Central export failed in a way eCat's exporter doesn't word.",
         say="The order didn't go to Business Central: \"{detail}\".",
         row="attention",
         code=[PIPE]),

    # ------------------------------------------------------------------------------------------------- QuickBooks
    dict(id="qb_no_customer_id", erps=QB, tier=0,
         match=r"^QuickBooks customer id is missing from billto_qbocustomerid for (?P<customer>.+?)\s*$",
         kind="customer_not_in_erp", fixer="client",
         matters="The customer in eCat isn't linked to a QuickBooks customer, so eCat can't say whose order it is.",
         say="Customer {customer} has no QuickBooks customer id in eCat, so eCat couldn't tell QuickBooks whose "
             "order it is and sent nothing. That id comes with customers loaded from QuickBooks: add the customer "
             "in QuickBooks (or check its number matches), let the customer load run, then Resend.",
         row="attention",
         code=["app/services/quickbooks/customer_lookup.rb:13-22", "app/services/quickbooks/customer_lookup.rb:31-36",
               "app/services/quickbooks/customer_importer/transform.rb:115", "app/services/quickbooks/order_exporter.rb:67-78"]),
    dict(id="qb_customer_not_found", erps=QB, tier=0,
         match=r"^QuickBooks customer not found\s*$",
         kind="customer_not_in_erp", fixer="client",
         matters="The QuickBooks customer eCat has on file for this customer no longer exists in QuickBooks.",
         say="QuickBooks has no customer with the id eCat holds for this customer, so nothing was sent. Check the "
             "customer in QuickBooks, let the customer load run, then Resend.",
         row="attention",
         code=["app/services/quickbooks/customer_lookup.rb:19-20"]),
    dict(id="qb_no_tax_code", erps=QB, tier=0,
         match=r"^QuickBooks customer has no default GST/HST tax code\s*$",
         kind="invalid_field", fixer="client",
         matters="The customer has no default GST/HST tax code in QuickBooks, so eCat can't tax the estimate.",
         say="The customer has no default GST/HST tax code in QuickBooks, and QuickBooks won't take an estimate "
             "without one, so eCat sent nothing. Set the customer's tax code in QuickBooks, then Resend.",
         row="attention",
         code=["app/services/quickbooks/estimate_tax.rb:4-26", "app/services/quickbooks/order_exporter.rb:80-88"]),
    dict(id="qb_duplicate_number", erps=QB, tier=0,
         match=r"^[^:\n]*: Duplicate Document Number Error:\s*Duplicate Document Number Error ?: You must specify a "
               r"different number\. This number has already been used\. DocNumber=(?P<doc_number>.+?) is assigned to "
               r"TxnType=(?P<txn_type>\w+) with TxnId=(?P<txn_id>\d+)\s*$",
         kind="duplicate", fixer="client",
         matters="QuickBooks already has a document with this order's number.",
         say="QuickBooks already has a document numbered {doc_number} (QuickBooks type {txn_type}, id {txn_id}), so it refused a "
             "second one. Check that it is this order; if it's a different one, the order needs another number.",
         row="confirm",
         code=["app/services/quickbooks/order_exporter.rb:73-74", "app/services/quickbooks/order_exporter.rb:91-93",
               "app/services/quickbooks/order_exporter.rb:154-156"]),
    dict(id="qb_business_validation", erps=QB, tier=0,
         match=r"^[^:\n]*: A business validation error has occurred while processing your request:\s*Business "
               r"Validation Error: (?P<detail>.*\S)\s*$",
         kind="invalid_field", fixer="client",
         matters="QuickBooks checked the estimate and refused it; its reason is quoted.",
         say="QuickBooks refused the estimate: \"{detail}\". Fix that in QuickBooks or on the order, then Resend.",
         row="attention",
         code=["app/services/quickbooks/order_exporter.rb:67-78", "app/services/quickbooks/estimate_tax.rb:4-17"]),
    dict(id="qb_auth", erps=QB, tier=0,
         match=r"^(?:QuickBooks (?:authorization|token refresh) failed: (?P<detail>.*\S)|No catalog_api_configuration"
               r"\['quickbooks'\] for \S+)\s*$",
         kind="auth", fixer="supercat",
         matters="eCat's QuickBooks connection isn't signed in, so no order goes through.",
         say="eCat's connection to QuickBooks isn't working{detail?? (\"{detail}\")|: it isn't set up}, so the order "
             "wasn't sent.",
         row="attention",
         code=["app/services/quickbooks/api_client.rb:33", "app/services/quickbooks/api_client.rb:72",
               "app/services/quickbooks/api_client.rb:159-161", "app/services/quickbooks/api_client.rb:232"]),
    dict(id="qb_other", erps=QB, tier=3, fallback=True, match=ANY,
         kind="other", fixer="client",
         matters="QuickBooks or eCat's exporter turned the order away; the reason is quoted.",
         say="The order didn't go to QuickBooks: \"{detail}\".",
         row="attention",
         code=["app/services/quickbooks/order_exporter.rb:67-78"]),

    # ----------------------------------------------------------------------------------------------------- exporter X1
    dict(id="co_warehouse_required", erps=CO, tier=0,
         match=r"^Warehouse custom field is required\s*$",
         kind="invalid_field", fixer="client",
         matters="The order has no warehouse picked, so eCat doesn't send it.",
         say="The order has no warehouse picked, and the ERP needs one, so eCat didn't send it. Pick the warehouse "
             "on the order and Resend.",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:62-70"]),
    dict(id="co_po_exists", erps=CO, tier=0,
         match=CO_OPEN + r"Header Create Failed - Customer PO# Already Exists(?: \(\d+\))?" + CO_CLOSE,
         kind="duplicate", fixer="client",
         matters="The ERP already has an order with this PO number for the customer.",
         say="The ERP already has an order with this customer PO number, so it created nothing. Check that order in "
             "the ERP; if this one is different, give it a new PO number and Resend.",
         steps=["Look for {n?the order|each order} in {erp} by its customer PO number: if it is the same order, "
                "nothing more is needed.",
                "If {n?it is a different order|one is a different order}, give it a new customer PO number (Admin "
                "Console → Orders → Orders, Edit) and click Resend order at the top of the order."],
         row="confirm",
         code=["app/services/{X1}/order_exporter.rb:55-56", "app/services/{X1}/order_exporter.rb:76-80"]),
    dict(id="co_credit_hold", erps=CO, tier=0,
         match=CO_OPEN + r"Header Create Failed - Customer On Credit Hold(?: \(\d+\))?" + CO_CLOSE,
         kind="other", fixer="client",
         matters="The customer is on credit hold in the ERP, so it won't take the order.",
         say="The customer is on credit hold in the ERP, so it created nothing. Release the hold if the order should "
             "go in, then Resend.",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:55-56"]),
    dict(id="co_invalid_promo", erps=CO, tier=0,
         match=CO_OPEN + r"-?Invalid Promo Code" + CO_CLOSE,
         kind="invalid_field", fixer="client",
         matters="The promo code on the order isn't one the ERP knows.",
         say="The ERP doesn't know the promo code on the order, so it created nothing. Fix or clear the promo code "
             "and Resend.",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:55-56", "app/services/{X1}/order_exporter.rb:81-82"]),
    dict(id="co_ship_to_not_found", erps=CO, tier=0,
         match=r'^\d{3} [^\n]*\n\{"Message":"Customer number: (?P<customer>[^\n"]+?)\. No records found for the '
               r'specified ShipTo = (?P<ship_to>[^\n"]*?)\."\}\s*$',
         kind="invalid_field", fixer="client",
         matters="The order's ship-to isn't one of the customer's ship-tos in the ERP.",
         say="The ERP has no ship-to {ship_to} for customer {customer}, so it created nothing. Add the ship-to in "
             "the ERP (or pick one it has) and Resend.",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:55-56", "app/services/{X1}/order_exporter.rb:129-134"]),
    # 12-03 self-review (rules 1, 9): the same reply on an order with no customer number. The exporter sends a blank
    # number as 0 (customer_num.to_i, order_exporter.rb:79), and the ERP's answer names a customer that isn't the
    # buyer (on L2 it is SuperCat's own account in the client's customer list, read live). Never matched from the
    # text alone: _order_key picks it when the order's customer number is blank.
    dict(id="co_ship_to_no_customer", erps=CO, tier=0, match=r"(?!)", variant_of="co_ship_to_not_found",
         kind="invalid_field", fixer="client",
         matters="The order has no customer number, so the ERP looked for it under another customer.",
         say="the order has no customer number (the rep added the customer on the iPad) and the ERP looked for "
             "ship-to {ship_to} under customer {customer}, which isn't this customer",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:79"]),
    dict(id="co_api_key", erps=CO, tier=0,
         match=r"^\w+ API key not configured\s*$",
         kind="auth", fixer="supercat",
         matters="eCat has no API key for the ERP, so no order is sent.",
         say="eCat has no API key for the ERP set up, so the order wasn't sent.",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:33-34"]),
    dict(id="co_hard_error", erps=CO, tier=1,
         match=CO_OPEN + r"(?P<detail>.*?)" + CO_CLOSE,
         kind="other", fixer="client",
         matters="The ERP refused the order and created nothing; its reason is quoted.",
         say="The ERP refused the order and created nothing: \"{detail}\".",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:55-56"]),

    # ------------------------------------------------------------------------- a pushed JSON reply (exporter X1, StdJSON)
    dict(id="http_reply", erps=CO + SJ, tier=2, fallback=True,
         match=r"^(?P<status>\d{3} [^\n]*?)\s*\n(?P<detail>.*\S)\s*$",
         kind="other", fixer="client",
         matters="The receiving system answered with an error; its reply is quoted.",
         say="The receiving system refused the order ({status}): \"{detail}\".",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:55-56", "app/services/order_exporting/std_json.rb:55-56"]),
    dict(id="push_other", erps=CO + SJ, tier=3, fallback=True, match=ANY,
         kind="other", fixer="supercat",
         matters="Sending the order failed before the receiving system answered.",
         say="The order wasn't sent: \"{detail}\".",
         row="attention",
         code=["app/services/{X1}/order_exporter.rb:57-60", "app/services/order_exporting/std_json.rb:57-60"]),

    # ---------------------------------------------------------------------------------------------------- NetSuite
    dict(id="ns_country_required", erps=NS, tier=0,
         match=r"^NetSuite country is required\s*$",
         kind="invalid_field", fixer="client",
         matters="One of the order's addresses has no country, and NetSuite needs one.",
         say="One of the order's addresses (ship-to or bill-to) has no country, and NetSuite needs one, so eCat sent "
             "nothing. Add the country and Resend.",
         row="attention",
         code=["app/services/netsuite/sales_order_address.rb:38-56"]),
    dict(id="ns_country_not_mapped", erps=NS, tier=0,
         match=r"^NetSuite country is not mapped: (?P<value>.*\S)\s*$",
         kind="invalid_field", fixer="client",
         matters="A country on the order isn't one eCat can turn into a NetSuite country.",
         say="The order's country \"{value}\" isn't one eCat can match to a NetSuite country, so it sent nothing. "
             "Write the country plainly (or as its two-letter code) and Resend.",
         row="attention",
         code=["app/services/netsuite/sales_order_address.rb:44-56"]),
    dict(id="ns_surcharge_not_mapped", erps=NS, tier=0,
         match=r"^Order surcharges are not mapped to NetSuite\s*$",
         kind="other", fixer="supercat",
         matters="The order has a surcharge and eCat's NetSuite setup has no item to send surcharges as.",
         say="The order has a surcharge, and eCat's NetSuite setup has no item to send surcharges as, so it sent "
             "nothing.",
         row="attention",
         code=["app/services/netsuite/order_exporter.rb:32-46"]),
    dict(id="ns_discount_not_mapped", erps=NS, tier=0,
         match=r"^Order discount is not mapped to NetSuite\s*$",
         kind="other", fixer="supercat",
         matters="The order has an order-level discount, which eCat's NetSuite export can't send.",
         say="The order has a discount on the whole order, which eCat's NetSuite export can't send, so it sent "
             "nothing.",
         row="attention",
         code=["app/services/netsuite/order_exporter.rb:32-41"]),
    dict(id="ns_setup_missing", erps=NS, tier=0,
         match=r"^(?:NetSuite credentials are incomplete|NetSuite location is required)\s*$",
         kind="auth", fixer="supercat",
         matters="eCat's NetSuite connection isn't fully set up, so no order is sent.",
         say="eCat's NetSuite connection isn't fully set up (credentials or location), so the order wasn't sent.",
         row="attention",
         code=["app/services/netsuite/order_exporter.rb:22-30"]),
    dict(id="ns_email_required", erps=NS, tier=0,
         match=r"^Customer email is required\s*$",
         kind="invalid_field", fixer="client",
         matters="The order has no customer email, which eCat uses to find the customer in NetSuite.",
         say="The order has no customer email, and eCat finds the NetSuite customer by email, so it sent nothing. "
             "Add the email and Resend.",
         row="attention",
         code=["app/services/netsuite/order_exporter.rb:24", "app/services/netsuite/customer_resolver.rb:28-30"]),
    dict(id="ns_shared_email", erps=NS, tier=0,
         match=r"^Multiple NetSuite customers share (?P<email>\S+)\s*$",
         kind="other", fixer="client",
         matters="Two or more NetSuite customers have the order's email, so eCat can't tell which one it is.",
         say="More than one NetSuite customer has the email {email}, so eCat couldn't tell whose order it is and "
             "sent nothing. Leave the email on one customer in NetSuite, then Resend.",
         row="attention",
         code=["app/services/netsuite/customer_resolver.rb:32-36"]),
    dict(id="ns_email_mismatch", erps=NS, tier=0,
         match=r"^NetSuite customer email does not match the customer number\s*$",
         kind="other", fixer="client",
         matters="The order's email belongs to a different NetSuite customer than its customer number.",
         say="In NetSuite, the order's email belongs to a different customer than the order's customer number, so "
             "eCat sent nothing. Fix the email or the number, then Resend.",
         row="attention",
         code=["app/services/netsuite/customer_resolver.rb:38-48"]),
    dict(id="ns_customer_not_found", erps=NS, tier=0,
         match=r"^NetSuite customer not found\s*$",
         kind="customer_not_in_erp", fixer="client",
         matters="eCat couldn't find or create the order's customer in NetSuite.",
         say="eCat couldn't find or create the order's customer in NetSuite, so it sent nothing.",
         row="attention",
         code=["app/services/netsuite/sales_order_payload.rb:14"]),
    dict(id="ns_items_not_found", erps=NS, tier=0,
         match=r"^NetSuite items not found: (?P<items>.*\S)\s*$",
         kind="invalid_field", fixer="client",
         matters="Some items on the order aren't in NetSuite.",
         say="NetSuite has no item {items}, so eCat sent nothing. Add the item in NetSuite (or fix the item number) "
             "and Resend.",
         row="attention",
         code=["app/services/netsuite/sales_order_payload.rb:15-17"]),
    dict(id="ns_no_lines", erps=NS, tier=0,
         match=r"^Order has no line items\s*$",
         kind="other", fixer="nobody",
         matters="The order has no lines, so there was nothing to send.",
         say="The order has no lines, so eCat didn't send it.",
         row="support_only",
         code=["app/services/netsuite/order_exporter.rb:25"]),
    dict(id="ns_value_required", erps=NS, tier=0,
         match=r"^NetSuite request failed \(400\): (?:Error while accessing a resource\. )?Please enter value\(s\) "
               r"for: (?P<fields>.*?)\.?\s*$",
         kind="invalid_field", fixer="supercat",
         matters="NetSuite wanted a value eCat's export didn't fill in.",
         say="NetSuite refused the order because it needs a value for {fields}, which eCat's export didn't fill in.",
         row="attention",
         code=["app/services/netsuite/api_client.rb:160-181", "app/services/netsuite/order_exporter.rb:48-57"]),
    dict(id="ns_auth", erps=NS, tier=0,
         match=r"^(?:NetSuite request failed \((?:401|403)\)|OAuth token request failed(?: \(\d+\))?): "
               r"(?P<detail>.*\S)\s*$",
         kind="auth", fixer="supercat",
         matters="eCat's NetSuite connection was refused, so no order goes through.",
         say="NetSuite refused eCat's sign-in (\"{detail}\"), so the order wasn't sent.",
         row="attention",
         code=["app/services/netsuite/api_client.rb:160-166", "app/services/netsuite/m2m_session.rb:37-41"]),
    dict(id="ns_request_failed", erps=NS, tier=1,
         match=r"^NetSuite request failed \((?P<status>\d+)\): (?P<detail>.*\S)\s*$",
         kind="other", fixer="client",
         matters="NetSuite refused the order; its reason is quoted.",
         say="NetSuite refused the order (status {status}): \"{detail}\".",
         row="attention",
         code=["app/services/netsuite/api_client.rb:160-181"]),
    dict(id="ns_other", erps=NS, tier=3, fallback=True, match=ANY,
         kind="other", fixer="supercat",
         matters="The NetSuite export failed; the reason is quoted.",
         say="The order didn't go to NetSuite: \"{detail}\".",
         row="attention",
         code=["app/services/netsuite/order_exporter.rb:48-57"]),

    # ---------------------------------------------------------------------------------------------------- exporter X3
    dict(id="bl_customer_blank", erps=BL, tier=0,
         match=r"^Customer number is blank\. This means the customer is an iPad-created customer\.\s*$",
         kind="customer_not_in_erp", fixer="client",
         matters="The order's customer was added on the iPad and has no ERP customer number yet.",
         say="The customer was added on an iPad and has no customer number yet, so eCat held the order.",
         steps=["In {erp}, find the customer or add it, and note its customer number.",
                "Admin Console → Orders → Orders, open the order, click Edit beside Bill to, put that number in Bill to "
                "code and click Save.",
                "Click Resend order at the top of the order. The Export status box then says whether it went."],
         row="attention",
         code=["app/services/order_exporting/{X3}.rb:23-31", RESEND]),
    dict(id="bl_http_no_reason", erps=BL, tier=0,
         match=r"^HTTP error: non-200 status code sending request to \S+\s*$",
         kind="other", fixer="supercat",
         matters="The ERP answered with an error and eCat didn't keep its reason.",
         say="The ERP turned the order down, and eCat didn't keep the ERP's reason.",
         steps=["Look for the order in {erp} by its number: if it is there, nothing more is needed.",
                "If it isn't, open it in Admin Console → Orders → Orders and click Resend order. If {erp} turns it "
                "down again, ask SuperCat support to get {erp}'s reason: eCat doesn't keep it."],
         row="attention",
         code=["app/models/{X3}_api.rb:538-539", "app/models/{X3}_api.rb:654-662", PIPE]),
    dict(id="bl_http_reason", erps=BL, tier=1,
         match=r"^HTTP error: (?P<detail>.*\S)\s*$",
         kind="other", fixer="client",
         matters="The ERP refused the order; its reason is quoted.",
         say="The ERP refused the order: \"{detail}\".",
         row="attention",
         code=["app/models/{X3}_api.rb:545-549", PIPE]),
    dict(id="bl_other", erps=BL, tier=3, fallback=True, match=ANY,
         kind="other", fixer="supercat",
         matters="The ERP export failed; the reason is quoted.",
         say="The order didn't go to the ERP: \"{detail}\".",
         row="attention",
         code=["app/models/{X3}_api.rb:552-560", PIPE]),

    # ------------------------------------------------------------------------- Business Central API v2 (exporter X4)
    dict(id="lc_auth", erps=LC, tier=0,
         match=r"^(?:OAuth token request failed: (?P<detail>.*\S)|Authorization failed \(\d+\) for \S+: "
               r"(?P<body>.*\S)|No catalog_api_configuration\['[a-z_]+'\] for \S+)\s*$",
         kind="auth", fixer="supercat",
         matters="eCat's Business Central connection was refused, so no order goes through.",
         say="Business Central refused eCat's sign-in{detail?? (\"{detail}\")|{body?? (\"{body}\")| (it isn't set "
             "up)}}, so the order wasn't sent.",
         row="attention",
         code=["app/services/{X4}/api_client.rb:54", "app/services/{X4}/api_client.rb:88-89",
               "app/services/{X4}/api_client.rb:451"]),
    dict(id="lc_no_order_id", erps=LC, tier=0,
         match=r"^Business Central did not return a sales order id\s*$",
         kind="other", fixer="supercat",
         matters="Business Central accepted the order header but returned no order id, so no lines were added.",
         say="Business Central answered without an order id, so eCat added no lines; check Business Central for an "
             "empty order before a Resend.",
         row="attention",
         code=["app/services/{X4}/order_exporter.rb:50-58"]),
    dict(id="lc_other", erps=LC, tier=3, fallback=True, match=ANY,
         kind="other", fixer="supercat",
         matters="The Business Central export failed; the reason is quoted.",
         say="The order didn't go to Business Central: \"{detail}\".",
         row="attention",
         code=["app/services/{X4}/order_exporter.rb:50-66", "app/services/{X4}/api_client.rb:451-455"]),

    # ------------------------------------------------------------------------------------------ exporter X2, exporter X6
    dict(id="ab_server_error", erps=("X2",), tier=0,
         match=r"^" + UUID + r"\n(?:Internal server error|Unhandled error): (?P<detail>.*\S)\s*$",
         kind="other", fixer="client",
         matters="The receiving system refused the order; its reply is quoted.",
         say="The receiving system refused the order: \"{detail}\".",
         row="attention",
         code=["app/services/order_exporting/{X2}.rb:46-55"]),
    dict(id="push_other_legacy", erps=("X2", "X6"), tier=3, fallback=True, match=ANY,
         kind="other", fixer="client",
         matters="The receiving system turned the order away; its reply is quoted.",
         say="The order wasn't taken: \"{detail}\".",
         row="attention",
         code=["app/services/order_exporting/{X2}.rb:42-45", "app/services/order_exporting/{X6}.rb:58-60"]),
]

# The fix steps of an ERP reply, by its kind; an entry's own `steps` wins. Slots: {erp} (the ERP as the page names it)
# and {n} (how many orders). Admin words: where to click, and what to check in the ERP first.
KIND_STEPS = {
    "retry": ["Look for {n?the order|each order} in {erp} by its number: if it is there, nothing more is needed.",
              "If it isn't, open it in Admin Console → Orders → Orders and click Resend order once {erp} is free."],
    "customer_not_in_erp": ["Add the customer to {erp}, or give the order a customer number {erp} has (Admin Console → "
                            "Orders → Orders, Edit beside Bill to).",
                            "Click Resend order at the top of the order."],
    "duplicate": ["Look for {n?the order|each order} in {erp} by its number: if it is there, nothing more is needed."],
    "invalid_field": ["Correct the value {erp} names, on the order (Admin Console → Orders → Orders, Edit) or in {erp}.",
                      "Click Resend order at the top of the order."],
    "exporter_crash": ["This is for SuperCat to fix: eCat's own sending stopped before {erp} answered. Nothing to do on "
                       "your side."],
    "auth": ["Check that the login eCat uses for {erp} can create orders.",
             "Click Resend order on {n?the order|each order} in Admin Console → Orders → Orders."],
    "other": ["Look for {n?the order|each order} in {erp} by its number: if it is there, nothing more is needed.",
              "If it isn't, make the change {erp}'s answer names, then click Resend order on it in Admin Console → "
              "Orders → Orders."],
}

# What to do, in one plain line, for the ERP backlog's table (Kylor, 2026-11-20, rule 6: reason | orders | what to do).
# An entry's own `do` wins; else the words its sentence already gives after the reason; else its kind's line. Slots:
# {erp}.
KIND_DO = {
    "retry": "Look for it in {erp}; if it isn't there, resend.",
    "customer_not_in_erp": "Add the customer in {erp}, put its number on the order, then resend.",
    "duplicate": "Look for it in {erp}; if it's there, nothing more is needed.",
    "invalid_field": "Correct the value {erp} names, then resend.",
    "exporter_crash": "SuperCat fixes this; nothing to do on your side.",
    "auth": "SuperCat fixes the connection, then resends it.",
    "other": "Fix what {erp}'s answer names, then resend.",
}
ENTRY_DO = {
    "bl_customer_blank": "Put the customer's {erp} number on the order, then resend.",
    "bl_http_no_reason": "Look for it in {erp}; if it isn't there, resend.",
    # order states (STATES)
    "not_tried": "Look for it in {erp}; if it isn't there, resend.",
    "unsaved_many": "Check it was a real order and isn't in {erp}, then recover it in Admin Console → Orders → Order "
                    "Recovery.",
    "unsaved_count": "Check it was a real order and isn't in {erp}, then recover it in Admin Console → Orders → Order "
                     "Recovery.",
    "unsaved_erp": "Check it was a real order and isn't in {erp}, then recover it in Admin Console → Orders → Order "
                   "Recovery.",
    "unsaved_email": "Check it was a real order and isn't in your ERP, then recover it in Admin Console → Orders → "
                     "Order Recovery.",
    "unsaved_zero": "Check whether it was meant as an order; if so, recover it in Admin Console → Orders → Order "
                    "Recovery.",
    "backlog_mixed": "Make the fix its reason names, then resend.",
}
# The backlog table's "why" cell for a reason whose sentence is long: the same cause in fewer words (rule 6). Slots:
# {erp}. Any other reason's cell is its sentence's cause (rules/import_account.py, _reason_core).
ENTRY_WHY = {
    "bl_customer_blank": "Customer added on an iPad, no customer number yet",
    "bl_http_no_reason": "{erp} turned it down and eCat didn't keep why",
}


def why_line(entry: dict, erp: str) -> str | None:
    """The table's short "why" for an entry, where it has one."""
    t = ENTRY_WHY.get(entry.get("id"))
    return P.render(t, {"erp": erp}) if t else None


# The answer drawn under an order row (rule 3), by kind: "check" draws "it's already in <ERP>: stop flagging" (the
# "look for it in the ERP" step as a box); "we" what SuperCat does on a yes; "value" what the "fix it for me" box asks
# for ("" for no box); "self" the client's own fix.
KIND_REPLY = {
    "retry": dict(check=True, we="reply.resend", value="", self="reply.self_resend"),
    "customer_not_in_erp": dict(check=False, we="", value="customer number {erp} has for it", self="reply.self_order"),
    "duplicate": dict(check=True, we="", value="", self="reply.self_order"),
    "invalid_field": dict(check=False, we="", value="corrected value", self="reply.self_order"),
    "exporter_crash": dict(check=False, we="reply.support_order", value="", self=""),
    "auth": dict(check=False, we="reply.support_order", value="", self=""),
    "other": dict(check=True, we="reply.resend", value="", self="reply.self_order"),
}
ENTRY_REPLY = {
    "not_tried": dict(check=True, we="reply.resend", value="", self="reply.self_resend"),
    "unsaved_erp": dict(check=True, we="reply.recover", value="", self="", real=True),
    "unsaved_email": dict(check=True, we="reply.recover", value="", self="", real=True),
    "unsaved_many": dict(check=True, we="reply.recover", value="", self="", real=True),
    "unsaved_count": dict(check=True, we="reply.recover", value="", self="", real=True),
    "unsaved_zero": dict(check=True, we="reply.recover", value="", self=""),
    "unsaved_zero_samples": dict(check=False, we="reply.recover", value="", self=""),
    "backlog_mixed": dict(check=True, we="", value="", self="reply.self_orders"),
    "co_po_exists": dict(check=True, we="", value="new customer PO number", self="reply.self_order"),
    "co_warehouse_required": dict(check=False, we="", value="warehouse", self="reply.self_order"),
    "co_invalid_promo": dict(check=False, we="", value="promo code (blank to clear it)", self="reply.self_order"),
    "customer_number_required": dict(check=False, we="", value="customer number {erp} has for it",
                                     self="reply.self_order"),
    "co_ship_to_no_customer": dict(check=False, we="", value="customer number {erp} has for it",
                                   self="reply.self_order"),
}


def do_line(entry: dict, erp: str, said: str | None = None) -> str:
    """The backlog table's "what to do" for one reason: one plain line (said: the reason's sentence as rendered)."""
    if entry.get("id") in ENTRY_DO:
        return P.render(ENTRY_DO[entry["id"]], {"erp": erp})
    if entry.get("fixer") == "supercat":
        return "SuperCat finds why and resends it; nothing to do on your side."
    if entry.get("fixer") == "nobody":
        return "Nothing to do."
    rest = re.split(r"(?<=[a-z0-9)\"])\. (?=[A-Z])", (said or entry["say"]).strip(), maxsplit=1)
    if len(rest) == 2 and "{" not in rest[1]:
        return re.sub(r"\b[Tt]he ERP\b", erp, rest[1]).rstrip(".") + "."
    return P.render(KIND_DO[entry["kind"]], {"erp": erp})


def reply_for(entry: dict) -> dict:
    """The order row's answer, by entry then kind (KIND_REPLY)."""
    return ENTRY_REPLY.get(entry.get("id"), KIND_REPLY[entry["kind"]])


# Orders that aren't an ERP reply, in the same shape (PLUMBING, cause 1): sent from an iPad but not saved in eCat, and
# orders eCat hasn't tried. Slots: {head} (the order said by amount, customer and day), {erp}, {n}, {bits}.
STATES: list[dict] = [
    dict(id="unsaved_erp", kind="other", fixer="client", row="attention",
         say="{head} was sent from an iPad but isn't saved in eCat, so it didn't reach {erp}.",
         matters="{erp} has no copy from eCat, so the office ships it only if someone entered it in {erp} directly.",
         steps=["Confirm with the rep who sent it that it's a real order.",
                "Check whether it was entered directly in {erp}, outside eCat. If it was, there's nothing more to do.",
                "If it wasn't, recover it: Admin Console → Orders → Order Recovery, find it by its number and restore "
                "it (it then goes to {erp} like any new order). If it isn't there, the rep opens eCat on Wi-Fi, finds "
                "the order in the order list and submits it again (it can come in with -1 added to its number)."],
         code=["app/services/orders/create.rb", "app/controllers/shared_order_draft_recoveries_controller.rb"]),
    dict(id="unsaved_email", kind="other", fixer="client", row="attention",
         say="{head} was sent from an iPad but isn't saved in eCat, so it isn't in Admin Console → Orders.",
         matters="The office gets orders as order emails; if this one's email didn't arrive, no one has the order.",
         steps=["Confirm with the rep who sent it that it's a real order.",
                "Check whether it was entered directly in your ERP, outside eCat. If it was, there's nothing more to "
                "do.",
                "If it wasn't, recover it: Admin Console → Orders → Order Recovery, find it by its number and restore "
                "it. If it isn't there, the rep opens eCat on Wi-Fi, finds the order in the order list and submits it "
                "again (it can come in with -1 added to its number)."],
         code=["app/services/orders/create.rb", "app/controllers/shared_order_draft_recoveries_controller.rb"]),
    dict(id="unsaved_many", kind="other", fixer="client", row="attention",
         say="{n?It was|They were} sent from an iPad and {n?isn't|aren't} saved in eCat, so {erp} doesn't have "
             "{n?it|them}",
         matters="{erp} has no copy from eCat, so the office ships {n?it|them} only if someone entered {n?it|them} "
                 "in {erp} directly.",
         steps=["Confirm with the reps who sent them which are real orders.",
                "Check whether each was entered directly in {erp}, outside eCat. If it was, there's nothing more to do.",
                "If it wasn't, recover it: Admin Console → Orders → Order Recovery, find it by its number and restore "
                "it. If it isn't there, the rep opens eCat on Wi-Fi and submits it again from the order list."],
         code=["app/services/orders/create.rb", "app/controllers/shared_order_draft_recoveries_controller.rb"]),
    dict(id="unsaved_zero", kind="other", fixer="client", row="confirm",
         say="{n:n:order} with no amount ($0.00) {n?was|were} sent from an iPad and {n?isn|aren}'t saved in eCat: "
             "{bits:list}.",
         matters="The office has no copy of {n?it|them}; with no amount, {n?it|they} can be a test rather than an order.",
         yes="Yes, {n?it wasn|they weren}'t meant as {n?an order|orders}; {n?it stays|they stay} unflagged.",
         steps=["Check whether {n?it was|they were} entered directly in {erp}, outside eCat. If so, there's nothing "
                "more to do.",
                "If not, and it is a real order, recover {n?it|each one}: Admin Console → Orders → Order Recovery, find "
                "{n?it|each one} by its number and restore it; a restored order goes on to {erp} as it is, at $0.00. If "
                "it isn't there, the rep opens eCat on Wi-Fi, finds the order in the order list and submits it again."],
         code=["app/controllers/shared_order_draft_recoveries_controller.rb"]),
    # round 2 (Kylor's read of the 11-25a pages, note 10): a $0 order whose every item the products file marks a
    # sample, on an order that came to $0.00, is a sample order, said as such (checked against the live file first)
    dict(id="unsaved_zero_samples", kind="other", fixer="client", row="confirm",
         say="{n:n:order} with no amount ($0.00) {n?was|were} sent from an iPad and {n?isn|aren}'t saved in eCat: "
             "{bits:list}. {n?It's an order|They're orders} for samples.",
         matters="The items on {n?it|them} ({items:list}) are marked samples in your products file and {n?it|they} "
                 "came to $0.00, so {erp} has nothing to invoice; the office has no copy of {n?it|them} to send the "
                 "samples from.",
         yes="Yes, sample orders don't need to reach {erp}; {n?it stays|they stay} unflagged.",
         steps=["If the samples were sent some other way, there's nothing more to do.",
                "If not, recover {n?it|each one}: Admin Console → Orders → Order Recovery, find {n?it|each one} by its "
                "number and restore it; it goes on to {erp} at $0.00, like any order."],
         code=["app/controllers/shared_order_draft_recoveries_controller.rb"]),
    dict(id="not_tried", kind="other", fixer="client", row="attention",
         say="eCat hasn't tried to send {n?it|them} to {erp}.",
         matters="{erp} doesn't have {n?it|them}, so the office can't ship or invoice {n?it|them} from there until sent.",
         steps=["Look for {n?the order|each order} in {erp} by its number: if it is there, nothing more is needed.",
                "If it isn't, open it in Admin Console → Orders → Orders and click Resend order."],
         code=[RESEND]),
]
STATES.append(dict(STATES[[e["id"] for e in STATES].index("unsaved_many")], id="unsaved_count",
                   say="{n:n:order} {n?was|were} sent from an iPad and {n?isn't|aren't} saved in eCat, so {erp} doesn't "
                       "have {n?it|them}."))
STATES.append(dict(id="backlog_mixed", kind="other", fixer="client", row="attention",
                   say="{erp} didn't take them, for {k} different reasons",
                   matters="{erp} doesn't have them, so the office can't ship or invoice them from there until each is sent "
                           "again.",
                   steps=["Open the list under Details: each order with its reason.",
                          "For each one still wanted, make the fix its reason names, then click Resend order on it in "
                          "Admin Console → Orders → Orders."],
                   code=[PIPE, RESEND]))
STATE = {e["id"]: e for e in STATES}


def steps(entry: dict, erp: str, n: int = 1) -> list[str]:
    """The fix steps of a catalog entry (an ERP reply or an order state), filled."""
    return [P.render(t, {"erp": erp, "n": n}) for t in entry.get("steps") or KIND_STEPS[entry["kind"]]]


def state(sid: str, **slots) -> dict:
    """An order state's parts, filled: say, matters, yes, steps."""
    e = STATE[sid]
    return {"say": P.render(e["say"], slots), "matters": P.render(e["matters"], slots),
            "yes": P.render(e["yes"], slots) if e.get("yes") else "", "row": e["row"],
            "steps": [P.render(t, slots) for t in e["steps"]], "entry": e}


import message_catalog as _MC  # noqa: E402

_MC.page_words(CATALOG)  # the page's plain words, the same table as the message catalog's
_MC.page_words(STATES)
BY_ID = {e["id"]: e for e in CATALOG}
for _e in CATALOG:
    _e.setdefault("fallback", False)
    _e["rx"] = re.compile(_e["match"], re.S)


def matches(erp: str | None, text: str) -> list[dict]:
    """The entries of the lowest tier with any match (the test wants exactly one). erp None: every specific entry,
    no per-exporter fallback."""
    hits: dict[int, list[dict]] = {}
    for e in CATALOG:
        if e["erps"] is not None and erp is not None and erp not in e["erps"]:
            continue
        if erp is None and e["fallback"]:
            continue
        if e["rx"].search(text or ""):
            hits.setdefault(e["tier"], []).append(e)
    return hits[min(hits)] if hits else []


def classify(erp: str | None, text: str) -> dict | None:
    """One stored export_errors string, classified: {"entry", "groups", "row", "kind", "fixer", "say"}. None when no
    entry matches (list it for Kylor, never a row). Two matches in one tier raise: the catalog is wrong."""
    hits = matches(erp, text)
    if not hits:
        return None
    if len(hits) > 1:
        raise ValueError(f"reply matches {len(hits)} entries: {[h['id'] for h in hits]}")
    e = hits[0]
    groups = e["rx"].search(text).groupdict()
    return {"entry": e, "groups": groups, "row": e["row"], "kind": e["kind"], "fixer": e["fixer"],
            "say": say(e, groups)}


def _clean(v: str | None) -> str | None:
    """A value as said: the ERP's escaped line breaks and runs of white space folded to one space."""
    if v is None:
        return None
    v = v.replace("\\r", " ").replace("\\n", " ").replace("\\t", " ")
    return re.sub(r"\s+", " ", v).strip()


QUOTED = ("detail", "body", "value")  # groups said inside quotes, before the sentence's own full stop


def say(entry: dict, groups: dict) -> str:
    slots = {k: _clean(v) for k, v in groups.items()}
    for k in QUOTED:
        if slots.get(k):
            slots[k] = slots[k].rstrip(".")
    return P.render(entry["say"], slots)


if __name__ == "__main__":
    import json
    erp, text = sys.argv[1], sys.argv[2]
    hit = classify(erp, text)
    print(json.dumps(None if hit is None else {k: v for k, v in hit.items() if k != "entry"} | {"id": hit["entry"]["id"]},
                     indent=1))
