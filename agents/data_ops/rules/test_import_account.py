"""The per-client import account (plan/tasks/IMPORT_ACCOUNT.md, step 5b) on its six frozen, scrubbed inputs
(evals/fixtures/import_account/, written by rules/import_account.py --freeze). Fixture evidence about the builder,
never real-output validation (READ_FIRST.md, the evidence rule).

What it holds (plan/LOCKED.md item 52; plan/tasks/IMPORT_ACCOUNT.md, "Kylor on the six pages, and v0.6"):
- each client has a line for every file its context record names, in a fixed order by kind, each with a rhythm;
- the status words are Up to date, Needs attention, Confirm, Set at setup, Not set up, and the old set (Flowing, Needs
  a look, Missed, Expected, Not sent, Can't see, Set up) fails as a status;
- an automated file needs attention only when its latest expected update is missing or wasn't used, or more than one
  of its last seven was missed; a by-hand file is never missed; a follows-products file needs a row only when products
  added or changed since its last update lack what it brings; a set-at-setup file says its month;
- rows lead the page, each saying coming in or going out; a row has its three parts (and the setting, where one would
  stop it happening again), or the four parts of a Confirm; a row passes the client card's word list too;
- what is for support and what couldn't be checked sit in their own sections, never as a status; "this period", "since
  at least" and "as far back as we read" are nowhere on a page; the window is said once, in the footer;
- the earlier rulings that still stand: who refused an order (eCat's own rule or the ERP's answer, from server code); a
  nightly file counted at its nightly hour, every missed night dated, in the client's time; a stale message is a
  detail; what support thought is never "found"; a Known line never raises a row (and its opposite does);
- no internal word on the page (the plain-words gate) and every number cites a fact (the claim check): a sentence that
  fails either is an error, so the trip cases show say() refusing;
- the frozen inputs carry no email, no exporter name and no unmasked customer code; with the private reads present,
  collect() + scrub() still gives the frozen copy byte for byte.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import import_account as ia  # noqa: E402


def _accounts() -> dict:
    out = {}
    for code in ia.ORGS:
        out[code] = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
    return out


def _fx(code: str) -> dict:
    return json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"))


def _line_of(acc: dict, name: str) -> dict:
    return next(ln for ln in acc["lines"] if ln["file"] == name)


def _rhythm_cases(fails: list[str]) -> None:
    """LOCKED 52(a) on L6's frozen inputs, changed one thing at a time: the rule and its opposite."""
    rec = ia.load_record("L6")

    def built(change=None, rec_=rec):
        fx = _fx("L6")
        if change:
            change(fx)
        return ia.build(fx, rec_)

    def drop(feed, days):
        def f(fx):
            fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == feed and str(ia._d(ld["at"])) in days)]
        return f

    def last_fatal(fx):
        mine = [ld for ld in fx["loads"] if ld["feed"] == "Customers"]
        max(mine, key=lambda ld: ld["at"])["fatal"] = 1

    def no_products(fx):
        fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == "Products" and ld["at"] >= "2026-10-12")]

    def gaps(fx):
        fx["products_changed_from"] = None  # as if the read's id test could prove some products old
        fx["follows"]["gaps"].update(story=3, picture=2)
        fx["follows"]["rows"] = [{"item": "ITEM-1", "name": "", "lacks": ["story", "picture"]}]

    def unread(fx):
        fx["follows"] = None

    cases = [  # (what, change, file, status, must say, must not say)
        ("the latest night missing", drop("Customers", {"2026-11-11"}), "Customers", "Needs attention",
         "The nightly customers file didn't come in on November 11.", None),
        ("one missed night of the last seven, then a good whole file", drop("Inventory", {"2026-11-07"}), "Inventory",
         "Up to date", "it came in on 6 of the last 7 days (nothing came November 7).", "\n  attention: "),
        ("two missed nights of the last seven", drop("Inventory", {"2026-11-07", "2026-11-09"}), "Inventory",
         "Needs attention", "The nightly inventory file didn't come in on November 7 and 9.", None),
        ("a missed night outside the last seven", None, "Inventory", "Up to date", "it came in on 7 of the last 7 days.",
         "\n  attention: "),
        ("the latest file not used", last_fatal, "Customers", "Needs attention", "wasn't used.", None),
        ("a by-hand file with no update in the window", no_products, "Products", "Up to date", "Sent by hand; last update",
         "didn't come in"),
        ("products since the last stories update without a story", gaps, "Product stories", "Confirm",
         "3 products added or changed since the last product stories update (November 2) are without a story", None),
        ("products since the last pictures update without a picture", gaps, "Pictures", "Needs attention",
         "2 products added or changed since the last pictures update", None),
        ("the follows-products read missing", unread, "Pictures", "Up to date", "Follows products; last update", "\n  attention: "),
    ]
    for what, change, name, status, must, must_not in cases:
        acc = built(change)
        ln = _line_of(acc, name)
        text = ia.page_text(dict(acc, lines=[ln]))
        if ln["status"] != status or must not in text or (must_not and must_not in text):
            fails.append(f"rhythm, {what}: {name} is {ln['status']!r}: {text[:300]!r}")
    acc = built(unread)
    if not any("wasn't read" in s["text"] for s in acc["unchecked"]):
        fails.append("rhythm: a missing follows-products read isn't in What we couldn't check")
    # a weekly file: met every week is up to date; nothing in its latest week needs attention
    weekly = json.loads(json.dumps(rec))
    for ln in weekly["lines"]:
        if ln["section"] == "data_in" and ln["field"] == "Products":
            ln["value"]["rhythm"] = {"kind": "automated", "every": "week", "rests_on": "a test"}
    ok = _line_of(built(None, weekly), "Products")
    late = _line_of(built(drop("Products", {f"2026-11-{d:02d}" for d in range(5, 12)}), weekly), "Products")
    if ok["status"] != "Up to date" or "Automated, weekly" not in ok["said"][0]["text"]:
        fails.append(f"rhythm, weekly and met: {ok['status']} {ok['said'][0]['text']!r}")
    if late["status"] != "Needs attention":
        fails.append(f"rhythm, weekly with its latest week missing: {late['status']}")
    # the context record refuses a rhythm it can't judge
    import context_record as cr

    srcs = cr.load_sources()
    base = next(ln for ln in rec["lines"] if ln["section"] == "data_in" and ln["field"] == "Customers")
    for bad in ({"kind": "nightly", "rests_on": "x"}, {"kind": "automated", "rests_on": "x"},
                {"kind": "by_hand", "every": "day", "rests_on": "x"}, {"kind": "set_at_setup", "rests_on": "x"},
                {"kind": "by_hand"}):
        try:
            cr.validate({"org": "L9", "lines": [dict(base, id="L9-M1", value=dict(base["value"], rhythm=bad))]}, srcs)
            fails.append(f"rhythm line let through: {bad}")
        except cr.RecordError:
            pass
    for word in ia.OLD_STATUS:  # the old words fail as statuses
        try:
            ia._line("in", "x", "", word)
            fails.append(f"old status {word!r} accepted")
        except AssertionError:
            pass


def main() -> int:
    fails: list[str] = []
    accs = _accounts()
    for code, acc in accs.items():
        rec = ia.load_record(code)
        names = {ln["file"] for ln in acc["lines"]}
        for ln in rec["lines"]:
            if ln["section"] == "data_in" and ia.FILE_NAMES.get(ln["field"], ln["field"]) not in names:
                fails.append(f"{code}: no line for incoming file {ln['field']}")
            if ln["section"] == "data_in" and (ln["value"].get("rhythm") or {}).get("kind") not in ia.RHYTHMS:
                fails.append(f"{code}: incoming file {ln['field']} has no rhythm in its record line")
        outs = [ln for ln in rec["lines"] if ln["section"] == "data_out" and ln["value"].get("account") != "support"]
        if sum(1 for ln in acc["lines"] if ln["direction"] == "out") < len(outs):
            fails.append(f"{code}: fewer outgoing lines than the record names")
        order = [ia.ORDER_IN.index(f) for f in (
            next(k for k, v in ia.FILE_NAMES.items() if v == ln["file"]) for ln in acc["lines"] if ln["direction"] == "in")]
        if order != sorted(order):
            fails.append(f"{code}: incoming files out of their fixed order")
        for ln in acc["lines"]:
            if ln["status"] not in ia.STATUS or ln["status"] in ia.OLD_STATUS:
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} not in the fixed set")
            if not ln["said"] and not (code in ia.V07_PAGES and ln["rows"]):  # v0.7: a row leads its line
                fails.append(f"{code} {ln['file']}: a line with nothing said")
            if ln["direction"] == "in" and ln["rhythm"] not in ia.RHYTHMS:
                fails.append(f"{code} {ln['file']}: no rhythm")
            if bool(ln["rows"]) != (ln["status"] in ("Needs attention", "Confirm")):
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} with {len(ln['rows'])} rows")
            if ln["rows"] and ln["status"] != ("Needs attention" if any(r["kind"] == "attention" for r in ln["rows"]) else "Confirm"):
                fails.append(f"{code} {ln['file']}: status doesn't follow its rows")
            for r in ln["rows"]:  # every row has its parts (LOCKED 45(a), 52(b) and (d)); v0.7 rows have their own
                if r.get("v07"):
                    first = r["text"].split("\n")[0]
                    need = ["issue", "why", "steps"] if r["kind"] == "attention" else ["issue", "why", "yes", "no", "notes"]
                    if r["parts"][:len(need)] != need or r["parts"][-1] != "record" or "\nOn record: " not in r["text"]:
                        fails.append(f"{code} {ln['file']}: a v0.7 row without its parts: {first[:60]!r}")
                    if first.startswith(("What's wrong", "What we see", "Reps sent", "Follows", "Sent by hand")):
                        fails.append(f"{code} {ln['file']}: a v0.7 row that doesn't open with the issue: {first[:60]!r}")
                    if r["kind"] == "confirm" and not all(v in r["text"] for v in (
                            "\n[ ] Yes, this is right as it is. ", "\n[ ] No, fix it:\n1. ", "\nNotes: ")):
                        fails.append(f"{code} {ln['file']}: a Confirm row without its drawn reply choices")
                    if r["kind"] == "attention" and "\nWhat to do:\n1. " not in r["text"]:
                        fails.append(f"{code} {ln['file']}: a row whose fix isn't numbered steps")
                    for hit in ia.plain_words.hits(r["text"], reader="card"):
                        if "field name" not in hit:  # a field's name is allowed inside a numbered step with its path
                            fails.append(f"{code} {ln['file']}: a row a client's admin couldn't read: {hit}")
                    continue
                labels = (("What's wrong: ", "\nWhy it matters: ", "\nHow to fix it: ") if r["kind"] == "attention" else
                          ("What we see: ", "\nConfirm: ", "\nIf yes: ", "\nIf no: "))
                parts = ["wrong", "why", "fix"] if r["kind"] == "attention" else ["see", "ask", "yes", "no"]
                if r["parts"][:len(parts)] != parts or not all(x in r["text"] for x in labels) or (
                        "again" in r["parts"]) != ("\nTo stop it happening again: " in r["text"]):
                    fails.append(f"{code} {ln['file']}: a row without its parts: {r['text'][:60]!r}")
                hits = ia.plain_words.hits(r["text"], reader="card")
                if hits:
                    fails.append(f"{code} {ln['file']}: a row a client's admin couldn't read: {hits}")
            for s in ln["said"] + ln["rows"] + ln["details"] + ln["support"] + ln["unchecked"] + [
                    d for r in ln["rows"] for d in r["details"]]:
                hits = ia.plain_words.hits(s["text"], reader="note")
                if hits:
                    fails.append(f"{code} {ln['file']}: plain words {hits}")
        if len(acc["headline"]) != 2:
            fails.append(f"{code}: the headline is two sentences")
        if acc["sentences_checked"] < sum(len(ln["said"]) for ln in acc["lines"]):
            fails.append(f"{code}: fewer sentences checked than said")
        if "verified" not in acc or acc["verified"] is not None:
            fails.append(f"{code}: the run record's verified mark is the verifier's to set")
    text = {c: ia.page_text(a) for c, a in accs.items()}
    for code, t in text.items():  # the layout (LOCKED 52(c)) and the words that left the page (52(a), (b))
        heads = [t.find(h) for h in ("EVERYTHING ELSE", "FOR SUPERCAT SUPPORT", "WHAT WE COULDN'T CHECK", "This page covers")]
        if -1 in heads or heads != sorted(heads):
            fails.append(f"{code}: the page's sections are missing or out of order")
        lead, rest = t.split("EVERYTHING ELSE")[0], t.split("EVERYTHING ELSE")[1].split("FOR SUPERCAT SUPPORT")[0]
        if "attention: " in rest or "confirm: " in rest or (accs[code]["lines"] and any(ln["rows"] for ln in accs[code]["lines"])
                                                             and "NEEDS ATTENTION OR A YES OR NO" not in lead):
            fails.append(f"{code}: a row below the lines that need nothing, or no lead section")
        for ln in t.split("\n"):
            if re.match(r"^(?!Coming in: |Going out: )[A-Z][^:\n]* \[", ln):
                fails.append(f"{code}: a line that doesn't say coming in or going out: {ln[:60]!r}")
        if "EVERYTHING ELSE (" not in t:
            fails.append(f"{code}: the list below the rows doesn't count its lines by status word")
        for gone in ("this period", "since at least", "as far back as we read", "Can't see", "can't be fully seen",
                     "need nothing", "needs nothing") + tuple(
                f"[{w}]" for w in ia.OLD_STATUS):
            if gone in t:
                fails.append(f"{code}: {gone!r} is still on the page")
        if code in ia.V07_PAGES:  # v0.7: these words mean nothing to a client, anywhere on the page or under a file name
            seen = (t + "\n" + "\n".join(ln["sender"] for ln in accs[code]["lines"])).lower()
            for gone in ("by hand", "set at setup", "sent by hand", "follows products"):
                if gone in seen:
                    fails.append(f"{code}: {gone!r} is on a v0.7 page")
            lead_ = [ln for ln in t.split("EVERYTHING ELSE")[0].split("\n") if ln.startswith(("Coming in: ", "Going out: "))]
            kinds = ["[Needs attention]" in ln for ln in lead_]
            if kinds != sorted(kinds, reverse=True):
                fails.append(f"{code}: a Confirm line sits above a Needs attention line")
            if not re.search(r"Up to date: \d+ of the \d+ files\.\n", t):
                fails.append(f"{code}: the headline doesn't end with the plain count of files up to date")
        if t.count("This page covers") != 1:
            fails.append(f"{code}: the window is said once, in the footer")
    want = [  # (client, must appear)
        # the nightly hour, every missed night dated, in the client's time (ruling B); now a detail under the file
        ("L1", "Coming in: Customers [Up to date]: Automated, nightly; it came in on 6 of the last 7 days (nothing came November 5)."),
        ("L1", "it came in at its nightly hour on 19 of 23 nights. Nothing came November 2, 3 and 5;"),
        ("L1", "it came in at its nightly hour on 18 of 23 nights. Nothing came October 21 and November 3;"),
        # round 2 (the sixth verifier), 14: a Known line names the nights that file itself missed
        ("L1", "Known: the nightly QuickBooks jobs stopped until the change of November 4 went in (an update earlier that day came before it); this file's nightly run didn't come at its hour on November 2, 3 and 4 and came back on November 6."),
        ("L1", "this file's nightly run didn't come at its hour on November 3 and 4 and came back on November 5."),
        ("L1", "Coming in: Inventory [Up to date]"),
        ("L1", "support: Inventory: Not in our notes: since October 20 it also came in 9 times outside the nightly run"),
        ("L1", "support: Customers: Not in our notes: since October 20 it also came in 10 times outside the nightly run"),
        # L1 per Kylor: the stuck order leads, in the client's words; the rest is the summary or for support
        # round 3 (the seventh verifier), 1: the two QuickBooks fields the steps depend on, before the wait
        # v0.7 sample (L1; Kylor's read of 2026-11-18): the issue first, numbered steps, Confirm with drawn choices
        ("L1", "Going out: Orders to QuickBooks [Needs attention]\n  attention: The $8,800.00 order for NAME-"),
        ("L1", "from October 27 is not in QuickBooks.\nThe order has no customer number, so eCat couldn't send it.\nThis can happen when a rep adds a new customer on the iPad.\nWhether the customer is in QuickBooks yet isn't something we can see.\nWhy it matters: "),
        ("L1", "To confirm: whether a retired related item should come back and whether the products without a main picture are right as they are. Up to date: 6 of the 9 files.\nNEEDS ATTENTION OR A YES OR NO\nGoing out: Orders to QuickBooks [Needs attention]\n"),
        ("L1", "support: The plans are named by tier, not by product"),
        ("L1", "\nWhat to do:\n1. In QuickBooks, find the customer, or create it. It has to be an active customer and not a sub-customer.\n2. On that customer in QuickBooks, check that these are filled in: the Customer # field (20 characters or fewer, and not a number another customer has); the name; the billing street, city, province or state and postal code; a default sales tax code (GST/HST); and, if it has an email, that the email is a valid address.\n3. Wait for the next nightly customers update, then look for the customer in Admin Console → Customers → Customers."),
        ("L1", "4. Open the order: Admin Console → Orders → Orders, search for the order number, open it, and click Edit beside Bill to. Put the Customer # in Bill to code and click Save.\n5. Click Resend order at the top of the order."),
        ("L1", "On record: nothing with the client about this order in tickets or emails (read November 18); a SuperCat note of November 13"),
        ("L1", "  details: Reps sent 122 orders from their iPads, and all 122 are saved in eCat."),
        ("L1", "Coming in: Pictures [Confirm]\n  confirm: 4 of the 5,778 products are without a main picture on the iPad: "),
        ("L1", "[ ] Yes, this is right as it is. These products won't be flagged again.\n[ ] No, fix it:\n1. Upload their pictures to the FTP pictures folder"),
        ("L1", "Coming in: Products [Confirm]\n  confirm: A product still links to a related item that was retired from eCat.\nThe product, still in eCat: "),
        ("L1", "\nThe related item it links to, retired from eCat: ITEM-"),
        ("L1", "is retired on purpose, and this link won't be flagged again.\n[ ] No, fix it:\n1. Put ITEM-"),
        ("L1", "On record: nothing on record in tickets or emails (read November 18)."),
        ("L1", "  details: Manual import; last updated November 11."),
        ("L1", "Coming in: Product stories [Up to date]: Last updated July 9."),
        ("L1", "details: This file covers more products than are in eCat; stock comes in for the ones that are in eCat."),
        ("L1", "support: Subscriptions, read November 18: 2 active plans"),
        ("L1", "and the reads of November 18 (subscriptions and tickets and emails)"),
        # round 3, 3 and 4: a plain count where a second read gives one; only what is seen where none does
        ("L5", "Coming in: Pictures [Needs attention]: Follows products; last update October 15.\n  attention: What's wrong: 17 of the 2,145 products are without a main picture: "),
        ("L6", "Coming in: Product stories [Up to date]: Follows products; last update November 2.\n"),
        ("L1", "not checked: Whether there are products without a story couldn't be checked. The one read that counts them (run November 17) looks only at products last changed by November 11"),
        ("L6", "not checked: Whether there are products without a story couldn't be checked."),
        ("L6", "Coming in: Pictures [Up to date]: Follows products; last update November 4. No product added since then lacks a main picture."),
        ("L3", "Coming in: Pictures [Up to date]: Follows products; last update October 12. No product added since then lacks a main picture."),
        ("L2", "Coming in: Pictures [Up to date]: Follows products; last update November 11. No product added since then lacks a main picture."),
        ("L1", "support: Inventory: The nightly run of November 11 didn't come at its hour; 2 updates came later that morning, so the day counts as in."),
        ("L3", "after that file's last update, so whether the products without a stock number are new since then can't be told."),
        ("L4", "after those files' last updates, so whether the products without a story or a main picture are new since then can't be told."),
        ("L4", "To confirm: whether a related item that isn't in eCat is sold in the US and"),
        ("L1", "To stop it happening again: there is no setting for this today."),
        ("L1", "row details: Order NAME-"),
        ("L1", "eCat didn't send it: its own rule stopped it with \"Customer number is required\""),
        ("L1", "support: Orders to QuickBooks: Known: as of November 10, the day these notes were read, nothing retried a failed order on its own"),
        ("L1", "before QuickBooks went live, have not been sent to QuickBooks"),
        ("L1", "support: Reports folder:"),
        # L2 per Kylor: files that came in are up to date; the unread messages are what we couldn't check; two fixes
        ("L2", "Coming in: Products [Up to date]"), ("L2", "Coming in: Inventory [Up to date]"),
        ("L2", "Coming in: Product stories [Up to date]"), ("L2", "Coming in: Categories [Up to date]"),
        ("L2", "it came in at its nightly hour on 31 of 31 nights."),
        ("L2", "not checked: Products: 346 lines didn't come in and eCat gave 346,145 warnings. Why isn't known: the import messages couldn't be read."),
        ("L2", "not checked: Inventory: eCat gave 522 warnings. What they say isn't known"),
        ("L2", "not checked: Customers: 593 lines didn't come in."),
        ("L2", "didn't reach the client's order system: the order has no Warehouse."),
        ("L2", "ask SuperCat support to set the Warehouse on this order and send it again; no Admin Console screen can set it."),
        ("L2", "To stop it happening again: Warehouse is already a required order field, and it is assigned to 12 of the 14 user groups: assign it to the other 2 groups"),
        ("L2", "in Admin Console → Orders → Custom Fields → Warehouse"),
        ("L2", "Why it matters: eCat sent each one and the client's order system didn't accept it, so it isn't there unless someone entered it another way, which can't be seen from eCat."),
        ("L2", "3 users in them have logged in on an iPad since October 12."),
        ("L2", "its own rule stopped it with \"Warehouse custom field is required\""),
        ("L2", "it also came in 18 times outside the nightly run, on October 13, 15, 16, 17, 18, 19, 21, 22, 23, November 2 and 9"),
        # the orchestrator's ruling on v0.6 (1): one plain sentence; each order's own answer and fix in the details
        ("L2", "What's wrong: 8 orders and 1 quote written June 3 to August 7, $112,710.23 together, haven't got into the client's order system.\n"),
        ("L2", "How to fix it: decide which are still wanted; why each order didn't go and what to do for it is in the details."),
        ("L2", ". The client's order system answered \"The system couldn't capture the order. ... Customer "),
        ("L2", "Invalid Promo Code\". To fix it: ask SuperCat support to correct the code"),
        ("L2", "Credit Hold\". To fix it: release the hold in the client's order system, then click Resend."),
        ("L2", "To fix it: put a new PO number in the order's Customer PO (Admin Console → Orders → Edit), then click Resend."),
        ("L2", "To fix it: this order is shaped like a copy of an earlier order, so check the client's order system for the earlier order first: a new PO number would send it twice."),
        ("L2", "Known: on July 31 the client asked support to change the promo code"),
        ("L2", "Known: on August 3 support set the Warehouse"),
        ("L2", "Coming in: Price list [Up to date]: Follows products; last update November 2. No product added since then lacks a price."),
        ("L2", "Coming in: Customers [Up to date]: Sent by hand; last update November 9."),
        ("L2", "Going out: Portal history [Not set up]"),
        # L3: the same treatment
        ("L3", "may not have reached NetSuite: eCat sent it once, no answer came back in time, and nothing tries it again on its own."),
        ("L3", "How to fix it: look for the order in NetSuite first"),
        ("L3", "2 orders with no amount ($0.00) were sent from an iPad and aren't saved in eCat"),
        ("L3", "\nConfirm: Were these meant to be real orders?"),
        ("L3", "Coming in: Inventory [Set at setup]: Set at setup in August 2026; nothing has changed it since."),
        ("L3", "Going out: Error emails [Not set up]: They go to no one, so no one is told when an order doesn't reach NetSuite."),
        ("L3", "EVERYTHING ELSE (3 up to date, 1 set at setup, 1 not set up)"),
        ("L3", "Up to date or set at setup: 4 of the 4 files coming in and 0 of the 2 going out. Not set up: error emails."),
        ("L3", "support: Orders to NetSuite: Known: on the October 29 call, a Hold for Confirmation order had gone into NetSuite as a sales order, and sending them as NetSuite Quotes was agreed; on the October 30 call, the fix was to go in that day; on November 13, SuperCat said the order-type mapping isn't configured yet and is being built."),
        # L4 per Kylor: the related item is a Confirm with what the build notes hold; the follows-products files
        ("L4", "Coming in: Products [Confirm]"),
        ("L4", "sold in the US?"), ("L4", "If yes: send its US price; SuperCat builds this file and puts ITEM-"),
        ("L4", "Coming in: Pictures [Needs attention]: Follows products; last update November 5."),
        ("L4", "What's wrong: 7 of the 1,033 products are without a main picture: "),
        ("L4", "Coming in: Product stories [Confirm]: Follows products; last update September 24."),
        ("L4", "What we see: 156 of the 1,033 products are without a story on the iPad: "),
        ("L4", "support: Products: A follow-up asking the client for a US price list that includes the related item is drafted in SuperCat's build notes (July 27); whether it was sent isn't in what we read."),
        ("L3", "details: 58 of the 154 products have no stock number."),
        ("L3", "were sent before NetSuite went live on October 30 and aren't saved."),
        ("L6", 'the latest, on November 11, said "-32545 more rows with invalid products"'),
        ("L2", "It ran on November 17, so a product that lacked something on November 11 and got it by then reads as fine."),
        ("L4", "Going out: Error emails [Not set up]: They go to no one, so no one is told if a nightly file fails."),
        ("L4", "support: Error emails: If a nightly file fails, the inventory on the iPads would stop updating, and nobody would know. Support adds a recipient the client names."),
        ("L4", "so the iPad doesn't show the link.\nConfirm: Is ITEM-"),
        ("L4", "row details: SuperCat's build notes from July record it as a new item"),
        ("L4", "Going out: Orders [Not set up]"),
        ("L4", "one inventory file comes in a night"),
        ("L4", "Each full update since October 15 has listed 896 to 936 of them"),
        ("L4", '"Product ITEM-'),  # products by name: the frozen names are tokens
        ("L4", "it came in at its nightly hour on 31 of 31 nights."),
        # L5 per Kylor: the option files are set at setup; orders by customer, amount and date
        ("L5", "Coming in: Options [Set at setup]: Set at setup in June 2026; nothing has changed it since."),
        ("L5", "Coming in: Option groups [Set at setup]: Set at setup in June 2026"),
        ("L5", "Coming in: Matrix options [Set at setup]: Set at setup in June 2026"),
        ("L5", "Coming in: Option pictures [Set at setup]: Set at setup in May 2026"),
        ("L5", "Coming in: Products [Up to date]: Automated, through the day; it came in on 7 of the last 7 days, the last on November 11."),
        ("L5", "(3 of them: baseitemcode, collectioncodes, tradenamecode)"),
        ("L5", "were empty, so they weren't used"),
        ("L5", "hasn't got into Business Central: Business Central answered \"We can't save your changes right now\"."),
        ("L5", "How to fix it: check Business Central for it first: if it isn't there, click Resend (Admin Console → Orders); if part of it is there, remove the partial order in Business Central first, then click Resend, or Business Central answers that the order already exists."),
        ("L5", "Why it matters: eCat sent it and Business Central answered with that error; part of it may be in Business Central"),
        ("L5", "Why it matters: eCat started creating it in Business Central and the step failed on the blank ship-to code, so part of it may be there, but the order isn't complete."),
        ("L5", "from September 18 hasn't got into Business Central: the order has no ship-to code."),
        ("L5", "row details: It reached eCat on October 6."),
        ("L5", "fill in the order's Ship to code (Admin Console → Orders → Edit) with a code Business Central has for that customer (Business Central answers that it can't find a code it doesn't have), then check Business Central first"),
        ("L5", "if part of the order is there, remove the partial order in Business Central; then click Resend."),
        ("L5", "support: Orders to Business Central: 2 orders, written May 20 to June 25, are resubmissions (a copy of an earlier order)."),
        ("L5", "Resend can't clear them"),
        ("L5", "5 resubmitted orders, written August 4 to August 7, fall in that time"),
        ("L5", "still sit in eCat as waiting to send: eCat's own rule stopped 3; 2 haven't been tried, and the same rule would stop them"),
        ("L5", "Known: from August 4 to 13 support told the client that an iPad app update of July 28"),
        ("L5", "support tracked it down in October; it is in eCat now but needs a ship-to code"),
        ("L5", "not checked: Orders to Business Central: Whether each order sent from an iPad was saved in eCat couldn't be read"),
        # L6 per Kylor: customers and the daily bundle are judged by the last seven days; October 18 and 19 are details
        ("L6", "Coming in: Customers [Needs attention]: Automated, nightly; it came in on 7 of the last 7 days."),
        ("L6", "Coming in: Inventory [Up to date]: Automated, nightly; it came in on 7 of the last 7 days."),
        ("L6", "details: From October 12 to November 11 it came in at its nightly hour on 29 of 31 nights. Nothing came October 18; October 19's files came in the afternoon instead of overnight."),
        ("L6", "isn't on the iPads: its buyer email in the customers file isn't a valid address."),
        ("L6", "Coming in: Products [Up to date]"),
        ("L6", "support thought they were still on the rep's iPad"),
        ("L6", "A lead, not shown by any saved read: on August 13 support told the client"),
        ("L6", "check that the order email for it arrived"),
    ]
    for code, s in want:
        if s not in text[code]:
            fails.append(f"{code}: missing {s!r}")
    unwant = [("L3", "confirmed on October 30"), ("L5", "where Business Central answered, correct what its answer names"),
              ("L2", "answered \"The system couldn't capture the order\" and"), ("L5", "for each of the 7 resubmitted"),
              ("L3", "attention: What's wrong: 2 Hold for Confirmation"), ("L1", "attention: What's wrong: Not in our notes"),
              ("L3", "If a nightly file fails"), ("L4", "attention: What's wrong: Import error emails"),
              ("L1", "QuickBooks answered \"Customer number is required"),
              ("L5", "answered \"Order is a resubmission"), ("L6", "confirm: What we see: \"Product"),
              ("L1", "product names: products"), ("L4", "product names: products"),
              ("L5", "one not tried yet can be sent with Resend"), ("L5", "Known: the client's Business Central partner sometimes sends a customers"),
              ("L2", "fill in the order's Warehouse field"), ("L1", "has listed about"), ("L4", "has listed about"),
              ("L6", "It missed October"), ("L6", "attention: What's wrong: The nightly"),
              ("L2", "wasn't checked.\n    row details"), ("L1", "[Up to date]: Known:"), ("L2", "the client releases"),
              ("L5", "Resubmitted orders (for support) ["), ("L1", "Orders that never left an iPad ["),
              ("L1", "Reports folder ["), ("L1", "Orders from before QuickBooks went live ["),
              ("L2", "for 5, the client's order system answered"), ("L2", "for the 4 orders whose PO number"),
              ("L5", "from October 6 hasn't got into"), ("L4", "doesn't show the link. SuperCat's build notes"),
              ("L3", "[Not set up]: They go to no one."),
              # the sixth verifier's eight wrong claims and its can't-check, each as it read on ffa7304d3
              ("L1", "(Admin Console → Orders → Edit), then click Resend.\nTo stop it happening again: there is no setting"),
              ("L1", "118 to 126"), ("L2", "eCat hasn't sent them"), ("L2", "Admin Console → Order Custom Fields"),
              ("L3", "during the NetSuite build"), ("L5", "eCat hasn't sent it"),
              ("L5", "click Resend only if it isn't there"), ("L6", "-31747"),
              ("L4", "follow-up asked the client"), ("L1", "jobs stopped on November 2"),
              ("L4", "added or changed since the last"), ("L3", "added or changed since the setup file"),
              # the seventh verifier (round 3): rulings 1, 3, 4, 7, 9, 10 and 11, each as it read before
              ("L1", "(or find it there); wait for the next nightly customers update"),
              ("L1", "Pictures [Up to date]"), ("L5", "Pictures [Up to date]"),
              ("L1", "lacks a main picture"), ("L5", "lacks a main picture"),
              ("L1", "lacks a story"), ("L6", "lacks a story"),
              ("L1", "That is how an order looks"), ("L4", "is still sold"), ("L2", "9 orders written"),
              ("L5", "(Admin Console → Orders → Edit), then check Business Central first"),
              ("L3", "a story, a main picture or a stock number"), ("L4", "a story, a main picture or a stock number"),
              # v0.7 sample (L1): each of Kylor's calls of 2026-11-18 that applies to L1, as the page read before
              ("L1", "Sent by hand"), ("L1", "Follows products"), ("L1", "Set at setup"),
              ("L1", "[Needs attention]: Reps sent"), ("L1", "What's wrong:"), ("L1", "How to fix it:"),
              ("L1", "Pictures [Needs attention]"), ("L1", "skipped ("), ("L1", "aren't products in eCat"),
              ("L1", "lines are skipped"), ("L1", "What we see:"), ("L1", "lists ITEM-"),
              ("L1", "check two things on it in QuickBooks"), ("L1", "So the gap is on the order"),
              ("L1", "eCat didn't send it, since the order itself"), ("L1", "or set at setup"),
              ("L1", "not checked: The plans are named by tier")]
    for code in ia.ORGS:  # C: what support thought is never written as found
        for k in ia._known(ia.load_record(code)):
            if re.search(r"\bsupport found\b", k["says"]):
                fails.append(f"{code}: a known line says support found what it only thought: {k['id']}")
    for code, acc_ in accs.items():  # the footer names the reads the page is built from; a read used isn't asked again
        if "the reads of November 17" not in text[code] or "saved reads of November 11" not in text[code]:
            fails.append(f"{code}: the footer doesn't name the reads it is built from")
        text[code] += "\n" + json.dumps(acc_["reads_to_ask"])
    for code, s in unwant:
        if s in text[code]:
            fails.append(f"{code}: should not say {s!r}")
    # A known line never raises a row; without it, the same orders are a row (the opposite).
    rec3 = ia.load_record("L3")
    bare = dict(rec3, lines=[ln for ln in rec3["lines"] if ln["section"] != "known"])
    acc = ia.build(_fx("L3"), bare)
    if "attention: What's wrong: 2 Hold for Confirmation" not in ia.page_text(acc):
        fails.append("L3 without its known line: the order-type row is missing")
    rec4 = ia.load_record("L4")  # and L4's related item without the build notes asks the plain question
    bare = dict(rec4, lines=[ln for ln in rec4["lines"] if ln["id"] != "L4-N3"])
    if "still sold?" not in ia.page_text(ia.build(_fx("L4"), bare)):
        fails.append("L4 without its build-notes line: the related item should ask whether it is still sold")
    _rhythm_cases(fails)
    # A, on every refusal the six clients' orders carry: an eCat rule is never written as the ERP's answer.
    for code in ia.ORGS:
        inputs = json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        for w in (inputs["orders"]["waiting"] or []) + (inputs["orders"]["failed"] or []):
            m = ia._erp_message(w)
            who, _always = ia.refusal(m)
            if who != "erp" and re.search(r'answered "' + re.escape(ia._norm(m)[:30]), text[code]):
                fails.append(f"{code}: eCat's own message written as the ERP's answer: {ia._norm(m)[:50]!r}")
    # Trip cases: say() refuses a bare number, an internal word and an unbacked "every".
    pg = ia.Page("L9", "2026-11-11")
    for bad in ("5 orders didn't go.", "The feed loaded fine.", "Every order went to NetSuite."):
        try:
            pg.say(bad)
            fails.append(f"say() let through {bad!r}")
        except ValueError:
            pass
    # The context record's known section refuses an unsourced clearing and an unknown kind of explanation.
    import context_record as cr

    srcs = cr.load_sources()
    base = {"id": "L9-N1", "section": "known", "field": "Customers", "label": "Verified", "source": ["HS-15492"],
            "value": {"file": "Customers", "says": "a sentence.", "explains": {"missed": ["2026-11-02"]}}}
    bad = [dict(base, label="Inferred", source=["BOARD-1106"]),
           dict(base, value=dict(base["value"], explains={"guess": True})),
           dict(base, value=dict(base["value"], explains={"missed": ["Nov 2"]}))]
    for ln in bad:
        try:
            cr.validate({"org": "L9", "lines": [ln]}, srcs)
            fails.append(f"known line let through: {ln['label']} {ln['value']['explains']}")
        except cr.RecordError:
            pass
    cr.validate({"org": "L9", "lines": [base]}, srcs)  # the opposite: a sourced, Verified line loads
    # The frozen inputs: nothing that names a client or a customer.
    for code in ia.ORGS:
        raw = (ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")
        if re.search(r"[\w.+-]+@[\w.-]+\.\w+", raw):
            fails.append(f"{code}: an email in the frozen inputs")
        if not json.loads(raw).get("scrubbed"):
            fails.append(f"{code}: frozen inputs not marked scrubbed")
    # Freshness: with the private reads present, the frozen copies are what the reads give today.
    raw_dir = ia.PRIVATE / "live_2026-11-11" / "rerun"
    if raw_dir.is_dir():
        for code in ia.ORGS:
            fresh = ia.compact(ia.scrub(ia.collect(raw_dir, code, "2026-11-11")))
            if fresh != (ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"):
                fails.append(f"{code}: frozen inputs differ from the saved reads (run --freeze)")
    for f in fails:
        print(f"IMPORT ACCOUNT FAIL: {f}")
    print(f"IMPORT ACCOUNT: {len(accs)} pages, {sum(len(a['lines']) for a in accs.values())} lines, "
          f"{sum(a['sentences_checked'] for a in accs.values())} sentences checked; {len(fails)} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
