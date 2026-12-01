"""Unit tests for rules/ftp_files.py (rule 4, the failing value): the file a load read, by stamp; the latest-file rule;
the line and the record's own key; each kind of value; the mechanical fixes; a source file not in the saved set. Each
rule has a seeded wrong case and its opposite. A synthetic saved set, written to a temporary folder: no client data.

    python3 -I agents/data_ops/rules/test_ftp_files.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ftp_files as FF  # noqa: E402

CUSTOMERS = ("TradenameCodes,BillToCode,BillToName,BillToAddress2,BillToState,BuyerEmail,DefaultPriceCode\n"
             "B1,C-1,Name One,,NC,ok@example.com,WHOL\n"
             "B1,C-2,Name Two,Suite 5,,bad@example,WHOL\n"
             "B1,C-3,Name Three,,NC, two@@example.com ,\n")
PRODUCTS = ("BaseItemCode,ShortDesc,Materials,ImageFileName\n"
            "I-1,Chair,Oak;Ash;Elm;Pine;Birch;Maple;Cherry;Walnut,I-1.jpg\n")
ORDERS = ("OrderNumber,OrderDate,CustomerBillToNumber,CustomerBillToName,Description,Qty\n"
          '"100","07/18/2025","C-1","Name One, LLC","A 3"" OD X 48.3"","1"\n'
          '"101","07/19/2025","C-2","Name Two","plain",1\n')


def run() -> list[str]:
    bad = []

    def eq(what, got, want):
        if got != want:
            bad.append(f"{what}: got {got!r}, want {want!r}")

    # the mechanical fixes
    eq("email: a trailing dot", FF.suggest_email("a@b.com."), "a@b.com")
    eq("email: a doubled @", FF.suggest_email("a@@b.com"), "a@b.com")
    eq("email: spaces around", FF.suggest_email(" a@b.com "), "a@b.com")
    eq("email: a missing ending is not mechanical", FF.suggest_email("a@b"), None)
    eq("email: a space between words is not mechanical", FF.suggest_email("a b@c.com"), None)
    eq("email: two addresses are not mechanical", FF.suggest_email("a@b.com, c@d.com"), None)
    eq("email: a valid one needs no fix", FF.suggest_email("a@b.com"), None)
    eq("shorten: a list's last whole entry", FF.shorten("Oak;Ash;Elm;Pine;Birch;Maple;Cherry;Walnut", 30),
       "Oak;Ash;Elm;Pine;Birch;Maple")
    eq("shorten: never longer than the limit", len(FF.shorten("word " * 30, 50)) <= 50, True)
    eq("shorten: a whole word", FF.shorten("alpha beta gamma delta", 13), "alpha beta")
    # the strict line reader
    eq("line: whole", FF.read_line('"a","b",3')[1], None)
    eq("line: text after a closing quote", FF.read_line('"a","b "c"",3')[1] is not None, True)
    eq("line: a quote never closed", FF.read_line('"a","b ""x,3')[1] is not None, True)
    eq("line: fields before the fault", FF.read_line('"1","2","x"y",4')[0], ["1", "2"])

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        d = root / "org" / "data"
        d.mkdir(parents=True)
        (d / "customers.csv.20261118-0800.bak").write_text(CUSTOMERS.replace("bad@example", "old@example"))
        (d / "customers.csv.20261119-0813.failed").write_text(CUSTOMERS)
        (d / "customers.csv.20261120-0813.failed").write_text(CUSTOMERS)
        (d / "products.csv.20261118-1747.bak").write_text(PRODUCTS)
        (d / "order_data.csv.20261119-1106.bak").write_text(ORDERS)
        ss = FF.SavedSet(root, "org")
        # the file a load read: same type, the closest stamp within MATCH_MINUTES
        eq("file by stamp", ss.for_load("Customers", "2026-11-19 08:13:48")["path"].name, "customers.csv.20261119-0813.failed")
        eq("no file near the load", ss.for_load("Customers", "2026-11-19 12:00:00"), None)
        eq("latest-file rule: newest on or before the as-of day", ss.latest("customers.csv", "2026-11-19")["path"].name,
           "customers.csv.20261119-0813.failed")
        eq("latest-file rule: a later file is not used", ss.latest("customers.csv", "2026-11-18")["path"].name,
           "customers.csv.20261118-0800.bak")
        # the value, by the line and the record's own key
        v = FF.value_for(ss, "customer_invalid", "Customers", {"line": "3", "problems": "Buyer email is invalid",
                                                               "customer": "C-2"}, "2026-11-19 08:13:48")
        eq("email value", [f["value"] for f in v["fields"]], ["bad@example"])
        eq("email: no mechanical fix", v.get("suggest"), None)
        v = FF.value_for(ss, "customer_invalid", "Customers", {"line": "2", "problems": "Buyer email is invalid",
                                                               "customer": "C-3"}, "2026-11-19 08:13:48")
        eq("a wrong line found by the record's key", (v["line"], v["how"]), (4, "key"))
        eq("its mechanical fix", v.get("suggest"), "two@example.com")
        v = FF.value_for(ss, "customer_invalid", "Customers", {"line": "3", "problems": "Billing state can't be blank, "
                                                               "Billing address2 is too long", "customer": "C-2"},
                         "2026-11-19 08:13:48")
        eq("each field the message names", sorted(f["field"] for f in v["fields"]), ["billing address2", "billing state"])
        v = FF.value_for(ss, "customer_invalid", "Customers", {"line": "3", "problems": "x", "customer": "C-9"},
                         "2026-11-19 08:13:48")
        eq("a key the file doesn't hold: not found, never guessed", (v["found"], bool(v.get("note"))), (False, True))
        v = FF.value_for(ss, "customer_invalid", "Customers", {"line": "3", "problems": "x", "customer": "C-2"},
                         "2026-11-15 08:13:48")
        eq("a source file not in the saved set: said, never guessed", (v["found"], "isn't in the saved set" in v["note"]),
           (False, True))
        eq("no saved set at all", FF.value_for(None, "customer_invalid", "Customers", {}, "2026-11-19")["found"], False)
        v = FF.value_for(ss, "product_text_cut", "Products", {"line": "2", "field": "materials", "max": "30",
                                                              "item": "I-1"}, "2026-11-18 17:47:24")
        eq("cut text: kept", v["kept"], "Oak;Ash;Elm;Pine;Birch;Maple;C")
        eq("cut text: suggestion fits", v["suggest"], "Oak;Ash;Elm;Pine;Birch;Maple")
        v = FF.value_for(ss, "line_value_after_quote", "Portal Orders", {"line": "2"}, "2026-11-19 11:10:22")
        eq("a line eCat couldn't read: its record", (v["record"].get("order"), v["record"].get("customer"),
                                                     v["record"].get("date")), ("100", "C-1", "07/18/2025"))
        eq("a line eCat couldn't read: the text with the quote marks", v["bad"].endswith('48.3"","1"'), True)
        eq("the line after it is whole (regression case 7)", v["next_whole"], True)
    # a NUL byte (L12's sales file, 2026-12-01): the file still has its rows on every Python, not "empty"
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "org" / "data"
        d.mkdir(parents=True)
        (d / "sales_data.csv.20261119-0717.bak").write_bytes(
            b':PARAMS,"description=Sales",\x00,\x00\nBillToCode,BaseItemCode\n1096,28290-018\n')
        ss = FF.SavedSet(Path(tmp), "org")
        h, rows = ss.records(ss.files[0])
        eq("a NUL byte: the header row is read", h[0], "params")
        eq("a NUL byte: the rows are read, not an empty file", [r for r in rows.values()][-1], ["1096", "28290-018"])
    return bad


def main() -> int:
    bad = run()
    for b in bad:
        print("FAIL " + b)
    print(f"FTP FILES: {'FAIL' if bad else 'PASS'} ({len(bad)} failures)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
