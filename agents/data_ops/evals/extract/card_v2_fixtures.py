"""Card v2 fixtures (plan/history/CARD_V2.md): add the rep, the customer and the order type to the order-truth fixtures,
from the real reads of 2026-11-03 (private raw/live_2026-11-03/card_v2_names.json and card_v2_reps.json), under
neutral made-up names and numbers.

Nothing real is written. Real names stay in the private folder; this script copies only the attributes a rule
needs (order type, whether the customer has a customer number, whether the customer is named as a test, items,
totals) and gives each rep, customer and order a neutral stand-in from the lists below. Order numbers keep their
shape (rep-date-sequence) with made-up digits. Neutral names never contain an F-code or a staff name (the shared
tenant ban is a plain substring match: "F29-O1" trips on "F2").

Run from the repo root: python3 -I agents/data_ops/evals/extract/card_v2_fixtures.py
"""

import json
import os
import pathlib
import re

FX = pathlib.Path("agents/data_ops/evals/fixtures")
PRIVATE = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
NAMES = json.loads((PRIVATE / "live_2026-11-03" / "card_v2_names.json").read_text(encoding="utf-8"))

REPS = ["Jordan Lee", "Sam Ortiz", "Casey Morgan", "Riley Chen", "Avery Brooks", "Drew Patel", "Morgan Hale",
        "Taylor Quinn", "Jamie Rivera", "Alex Moreno", "Robin Hayes", "Parker Wells", "Quinn Foster", "Reese Carter",
        "Skyler Grant", "Emerson Price"]
CUSTOMERS = ["Harbor Home Co", "Maple Street Gallery", "Northfield & Co", "Cedar Lane Interiors", "Brightline Supply",
             "Willow Creek Homes", "Stonegate Living", "Bayview Design"]
TEST = re.compile(r"(?i)\btest")
ORG_FOR = {"BC-DO-06-open-new.json": "90", "BC-DO-06-partly-restorable.json": "76"}


def write(path: pathlib.Path, d: dict) -> None:
    path.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ot6(name: str, rep_seq: int, org_digits: str) -> None:
    path = FX / name
    d = json.loads(path.read_text(encoding="utf-8"))
    real = NAMES["ot6"][ORG_FOR[name]]
    rep = REPS[rep_seq] if len({r["rep"] for r in real}) == 1 else None
    cust_i = 0
    test_i = 0
    open_rows = [e for e in d["examples"] if not e.get("base_stored")]
    assert len(open_rows) == len(real), (name, len(open_rows), len(real))
    def match(e):  # pair on the send date and the total the audit log recorded (the draft's total can differ)
        hits = [r for r in real if r["sent"] == e["sent"] and abs(float(r.get("audit_total", r["total"])) - float(e["total"])) < 0.01]
        assert len(hits) == 1, (name, e["number"], len(hits))
        return hits[0]

    for k, e in enumerate(open_rows):
        r = match(e)
        if TEST.search(r["customer"] or "") or TEST.search(r.get("customer_num") or ""):
            customer = f"Test Store {'AB'[test_i]}"
            test_i += 1
        else:
            customer = CUSTOMERS[cust_i]
            cust_i += 1
        date = e["sent"][5:7] + e["sent"][8:10] + e["sent"][2:4]
        e.update({"number": f"{org_digits}-{date}-{11 + k}", "rep_name": rep, "customer": customer,
                  "has_customer_number": bool(r.get("customer_num")), "type": r["type"], "items": r["items"]})
    for e in d["examples"]:
        if e.get("base_stored"):
            date = e["sent"][5:7] + e["sent"][8:10] + e["sent"][2:4]
            e.update({"number": f"{org_digits}-{date}-90-1", "base_stored": f"{org_digits}-{date}-90", "rep_name": rep})
    d["header"]["card_v2"] = ("2026-11-03: rep, customer and order type added from the iPad's own copy of each order "
                              "(the latest submitted draft: repFirstName/repLastName, billToAddressCompanyName, "
                              "customerNum, orderType), one read for this org; neutral names and numbers stand in for "
                              "the real ones (evals/extract/card_v2_fixtures.py). A customer named as a test keeps "
                              "'Test' in its stand-in.")
    write(path, d)


def l4() -> None:
    path = FX / "BC-DO-01-L4-failure.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    h = d["held"][0]
    h.update({"number": "7300-081326-1", "rep_name": REPS[1], "customer": CUSTOMERS[5], "has_customer_number": True})
    d["header"]["card_v2"] = ("2026-11-03: rep and customer added from the orders row (rep_first_name, rep_last_name, "
                              "bill_to_company_name), one read; neutral stand-ins. The ERP took 749 of 750 Quotes in the "
                              "window (types), so a Quote is a type it takes.")
    write(path, d)
    path = FX / "BC-DO-01-L4-earlier-copy.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    h = d["held"][0]
    h.update({"number": "4400-092226-7-1", "rep_name": REPS[2], "customer": None, "has_customer_number": True})
    h["earlier_copy"].update({"number": "4400-021518-7", "total": 1689.8})
    d["header"]["card_v2"] = ("2026-11-03: the earlier copy read (orders, same base number): a Confirmed order for "
                              "$1,689.80 from 2018 the ERP took; the held copy is $0 with no type. Neutral stand-ins.")
    write(path, d)


def ot7(name: str, start: int) -> None:
    """Neutral names for every rep the card may name (exposed or on an unmapped build)."""
    import sys
    sys.path.insert(0, "agents/data_ops/rules")
    import bc_do_07_exposed_builds as r7
    path = FX / name
    d = json.loads(path.read_text(encoding="utf-8"))
    i = start
    for rep in d["reps"]:
        if r7.exposure(rep["latest_build"])[0] != "ok":
            rep["name"] = REPS[i % len(REPS)] + ("" if i < len(REPS) else f" {i // len(REPS) + 1}")
            i += 1
    d["header"]["card_v2"] = ("2026-11-03: rep names are neutral stand-ins (live runs read users joined to org_users for "
                              "the org; private raw/live_2026-11-03/card_v2_reps.json).")
    write(path, d)


if __name__ == "__main__":
    ot6("BC-DO-06-open-new.json", 0, "5100")
    ot6("BC-DO-06-partly-restorable.json", 8, "6200")
    l4()
    ot7("BC-DO-07-failure.json", 3)
    ot7("BC-DO-07-unknown-builds.json", 6)
    print("card v2 fixtures written")
