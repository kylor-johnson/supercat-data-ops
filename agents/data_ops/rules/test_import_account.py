"""The per-client import account (plan/tasks/IMPORT_ACCOUNT.md, step 5b) on its six frozen, scrubbed inputs
(evals/fixtures/import_account/, written by rules/import_account.py --freeze). Fixture evidence about the builder,
never real-output validation (READ_FIRST.md, the evidence rule).

What it holds, from the task note's section 1 item 6 and the orchestrator's Stop 1 rulings:
- each client has a line for every file its context record names, in and out, and the iPad line;
- a nightly file with a missed night says the dates; a Known line never raises a row (and its opposite does);
- no internal word on the page (the plain-words gate) and every number cites a fact (the claim check): a sentence that
  fails either is an error, so the trip cases show say() refusing;
- status words come from the fixed set; the rulings on L3, L4 and unscheduled updates hold;
- the rulings on the first verifier pass (Nov 17): A, who refused an order (eCat's own rule or the ERP's answer, from
  server code); B, a nightly file counted at its nightly hour, every missed night dated, in the client's time; C, unread
  is "Can't see", a stale message is a detail, what support thought is never "found";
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
        inputs = json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        out[code] = ia.build(inputs, ia.load_record(code))
    return out


def main() -> int:
    fails: list[str] = []
    accs = _accounts()
    for code, acc in accs.items():
        rec = ia.load_record(code)
        names = {ln["file"] for ln in acc["lines"]}
        for ln in rec["lines"]:
            if ln["section"] == "data_in" and ia.FILE_NAMES.get(ln["field"], ln["field"]) not in names:
                fails.append(f"{code}: no line for incoming file {ln['field']}")
        outs = [ln for ln in rec["lines"] if ln["section"] == "data_out"]
        if sum(1 for ln in acc["lines"] if ln["direction"] == "out") < len(outs) + 1:
            fails.append(f"{code}: fewer outgoing lines than the record names, plus the iPad line")
        for ln in acc["lines"]:
            if ln["status"] not in ia.STATUS:
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} not in the fixed set")
            if ln["status"] in ia.SETTING_STATUS and "email" not in ln["file"].lower():
                fails.append(f"{code} {ln['file']}: a setting status on a file line")
            if not ln["said"]:
                fails.append(f"{code} {ln['file']}: a line with nothing said")
            for r in ln["rows"]:  # Stop 2 ruling 1: every row has the three parts (LOCKED 45(a))
                if r.get("parts") != ["wrong", "why", "fix"] or not all(
                        s in r["text"] for s in ("What's wrong: ", "\nWhy it matters: ", "\nHow to fix it: ")):
                    fails.append(f"{code} {ln['file']}: a row without its three parts: {r['text'][:60]!r}")
            if ln["status"] == "Flowing" and ln["rows"]:
                fails.append(f"{code} {ln['file']}: a row under a Flowing line")
            for s in ln["said"] + ln["rows"] + ln["known"] + ln["details"] + ln["not_in_notes"]:
                hits = ia.plain_words.hits(s["text"], reader="note")
                if hits:
                    fails.append(f"{code} {ln['file']}: plain words {hits}")
        if len(acc["headline"]) != 2:
            fails.append(f"{code}: the headline is two sentences")
        if acc["sentences_checked"] < sum(len(ln["said"]) for ln in acc["lines"]):
            fails.append(f"{code}: fewer sentences checked than said")
    text = {c: ia.page_text(a) for c, a in accs.items()}
    want = [  # (client, must appear) from the task note's tests and the Stop 1 rulings
        # B: a nightly file counted at its nightly hour, every missed night dated, in the client's time (Nov 17)
        ("L1", "Came in 19 of the 23 nights since October 20. Nothing came November 2, 3 and 5;"),
        ("L1", "Came in 18 of the 23 nights since October 20. Nothing came October 21 and November 3;"),
        ("L1", "Known: the nightly QuickBooks jobs stopped on November 2 until the change of November 4 went in"),
        ("L6", "Nothing came October 18; October 19's files came in the afternoon instead of overnight."),
        ("L2", "it also came in 18 times outside the nightly run, on October 13, 15, 16, 17, 18, 19, 21, 22, 23, November 2 and 9"),
        ("L1", "Each full update since November 5 has listed 118 to 126 of them"),
        ("L4", "Each full update since October 15 has listed 896 to 936 of them"),
        ("L5", "(3 of them: baseitemcode, collectioncodes, tradenamecode)"),
        ("L5", "2 orders, written May 20 to June 25, are resubmissions (a copy of an earlier order)."),
        # the third verifier pass and its rulings (Nov 17): the app-bug window is Known, the busy record is checked
        # first, each order-system reason is quoted with what changes before a Resend, the Quote line is three dated statements
        ("L5", "5 resubmitted orders, written August 4 to August 7, fall in that time"),
        ("L5", "Known: from August 4 to 13 support told the client that an iPad app update of July 28"),
        ("L5", "check Business Central for it first (it may be partly there); click Resend only if it isn't there"),
        ("L2", "for 5, the client's order system answered \"The system couldn't capture the order. ... Customer "),
        ("L2", "Invalid Promo Code\""), ("L2", "Credit Hold\""), ("L2", "whose customer is on credit hold"),
        ("L2", "put a new PO number in the order's Customer PO (Admin Console → Orders → Edit)"),
        ("L2", "Known: on July 31 the client asked support to change the promo code"),
        ("L2", "Known: on August 3 support set the Warehouse"),
        ("L5", "2 older orders, written June 5 to October 6, have not been sent to Business Central"),
        ("L4", "one inventory file comes in a night"),
        ("L2", "Came in 31 of the 31 nights since October 12."),
        # A: who refused the order, from server code (Nov 17)
        ("L1", "eCat didn't send it: its own rule stopped it with \"Customer number is required\""),
        ("L2", "eCat didn't send it: its own rule stopped it with \"Warehouse custom field is required\""),
        ("L2", "no Admin Console screen can set an order's Warehouse field"),
        ("L3", "failed once: eCat sent it to NetSuite, and no answer came back in time"),
        ("L3", "How to fix it: check NetSuite for the order first"),
        ("L5", "Resubmitted orders (for support) [Needs a look]: 2 orders"),
        ("L5", "Resend can't clear them"),
        # C: unread is "Can't see", stale is a detail, "thought" not "found" (Nov 17)
        ("L2", "Inventory [Can't see]"),
        ("L2", "Product stories [Can't see]"),
        ("L6", "Products [Flowing]"),
        ("L6", "support thought they were still on the rep's iPad"),
        ("L5", "were empty, so they weren't used"),
        ("L1", "Inventory [Flowing]"),
        ("L1", "not_in_notes: Not in our notes: since October 20 it also came in 10 times outside the nightly run"),
        ("L3", "Known: on the October 29 call, a Hold for Confirmation order had gone into NetSuite as a sales order, and sending them as NetSuite Quotes was agreed; on the October 30 call, the fix was to go in that day; on November 13, SuperCat said the order-type mapping isn't configured yet and is being built."),
        ("L3", "Error emails [Not set up]: They go to no one."),
        ("L4", "Error emails [Needs a look]: They go to no one."),
        ("L4", "If a nightly file fails, no one is told:"),
        ("L4", '"Product ITEM-'),  # products by name (Stop 2 ruling 3): the frozen names are tokens
        ("L4", "Came in 31 of the 31 nights since October 12."),
        ("L2", "Products [Can't see]"),
    ]
    for code, s in want:
        if s not in text[code]:
            fails.append(f"{code}: missing {s!r}")
    unwant = [("L3", "confirmed on October 30"), ("L5", "where Business Central answered, correct what its answer names"),
              ("L2", "answered \"The system couldn't capture the order\" and"), ("L5", "for each of the 7 resubmitted"),
              ("L3", "rows: What's wrong: 2 Hold for Confirmation"), ("L4", "Nothing on this page needs a look"),
              ("L1", "rows: Not in our notes"), ("L3", "If a nightly file fails"),
              ("L1", "QuickBooks answered \"Customer number is required"), ("L3", "No order sent since"),
              ("L5", "answered \"Order is a resubmission"), ("L6", "rows: What's wrong: \"Product"),
              ("L1", "product names: products"), ("L4", "product names: products"), ("L6", "related item that isn't"),
              ("L5", "one not tried yet can be sent with Resend"), ("L5", "Known: the client's Business Central partner sometimes sends a customers"),
              ("L2", "fill in the order's Warehouse field"), ("L1", "has listed about"), ("L4", "has listed about"),
              ("L6", "It missed October")]
    for code in ia.ORGS:  # C: what support thought is never written as found
        for k in ia._known(ia.load_record(code)):
            if re.search(r"\bsupport found\b", k["says"]):
                fails.append(f"{code}: a known line says support found what it only thought: {k['id']}")
    for code, acc_ in accs.items():  # the page header names the reads it is built from; a read used isn't asked again
        if "the two reads of November 13" not in text[code]:
            fails.append(f"{code}: the header doesn't name the reads of November 13")
        text[code] += "\n" + json.dumps(acc_["reads_to_ask"])
    for code, s in unwant:
        if s in text[code]:
            fails.append(f"{code}: should not say {s!r}")
    # A known line never raises a row; without it, the same orders are a row (the opposite).
    rec3 = ia.load_record("L3")
    bare = dict(rec3, lines=[ln for ln in rec3["lines"] if ln["section"] != "known"])
    acc = ia.build(json.loads((ia.FIXTURES / "L3.json").read_text(encoding="utf-8")), bare)
    if "rows: What's wrong: 2 Hold for Confirmation" not in ia.page_text(acc):
        fails.append("L3 without its known line: the order-type row is missing")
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
