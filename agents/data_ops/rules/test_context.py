"""Tests for the client context record's loader (rules/context_record.py; main track step 3). Each refusal is a test,
and each has its opposite: the six real records load. Run by rules/run_rules.py before the golden set.

    python3 -I agents/data_ops/rules/test_context.py
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bc_do_09_feed_stopped as fs1  # noqa: E402
import context_record as cr  # noqa: E402

GOOD = {"org": "L9", "lines": [
    {"id": "L9-P1", "section": "order_push", "field": "live_since", "value": "2026-10-13", "label": "Verified",
     "source": ["S-READ"]},
    {"id": "L9-R1", "section": "order_rule", "field": "types", "value": {"never_sent": ["Quote"]}, "label": "Verified",
     "source": ["S-KYLOR"]},
    {"id": "L9-F1", "section": "feed", "field": "Customers", "value": {"rhythm": "nightly", "watch_from": "2026-10-20"},
     "label": "Verified", "source": ["S-READ"]},
    {"id": "L9-I1", "section": "intent", "field": "marked_intended", "label": "Verified", "source": ["S-KYLOR"],
     "value": [{"what": "two discontinued items removed", "who": "the client's admin", "who_role": "client_admin",
                "when": "2026-09-21", "source": "S-KYLOR"}]},
    {"id": "L9-M1", "section": "data_in", "field": "Inventory", "label": "Verified", "source": ["S-READ"],
     "value": {"source": "the client's ERP", "mover": "a SuperCat pull job", "schedule": "daily 07:00 UTC",
               "effect": "replace"}},
    {"id": "L9-T1", "section": "data_out", "field": "orders", "label": "Verified", "source": ["S-READ"],
     "value": {"what": "each order", "how": "pushed on submit"}},
    # step 5 (LOCKED 39): a confirm-once mark
    {"id": "L9-I2", "section": "intent", "field": "expected_patterns", "label": "Verified", "source": ["S-READ"],
     "value": [{"what": "inventory lines for items not in the catalog", "feed": "Sales Data",
                "reasons": ["not_active_product"], "codes": {"bill_to_unknown": ["C1"]},
                "loaded": {"metric": "sales_rows", "value": 39087, "read": "S-READ", "at": "2026-11-10"},
                "who": "L9-admin-1", "who_role": "client_admin", "when": "2026-11-11", "source": "S-KYLOR"}]},
    # follow-ups (LOCKED 42 and 43): the quiet inventory rule, who sent empty files, a test-order mark
    {"id": "L9-K1", "section": "known_pattern", "field": "outside_catalog", "label": "Verified", "source": ["S-KYLOR"],
     "value": {"quiet_feeds": ["Inventory"], "ours_to_support": True}},
    {"id": "L9-K2", "section": "known_pattern", "field": "empty_file_sender", "label": "Verified", "source": ["S-READ"],
     "value": {"feeds": ["Products"], "sender": "your partner", "side": "client", "not_checked": "an upload by hand"}},
    {"id": "L9-T2", "section": "intent", "field": "test_customers", "label": "Verified", "source": ["S-KYLOR"],
     "value": [{"what": "orders for these customers are tests", "customers": ["Test Store A"], "who": "L9-admin-1",
                "who_role": "client_admin", "when": "2026-11-11", "source": "S-KYLOR"}]},
]}
SOURCES = {"sources": {"S-READ": {"kind": "read", "what": "a saved read"}, "S-KYLOR": {"kind": "kylor", "what": "Kylor"},
                       "S-BOARD": {"kind": "board", "what": "the board"}}}


def _folder(rec: dict) -> Path:
    d = Path(tempfile.mkdtemp())
    (d / "SOURCES.json").write_text(json.dumps(SOURCES), encoding="utf-8")
    (d / f"{rec['org']}.json").write_text(json.dumps(rec), encoding="utf-8")
    return d


def _refused(mutate, why: str, fails: list) -> None:
    rec = copy.deepcopy(GOOD)
    mutate(rec)
    d = _folder(rec)
    try:
        cr.load(rec["org"], d)
        fails.append(f"not refused: {why}")
    except cr.RecordError:
        pass
    finally:
        shutil.rmtree(d)


def main() -> int:
    fails: list[str] = []
    # the opposite of every refusal: the six real records, the eight drafts (2026-11-19) and the good test record load
    real = cr.load_all()
    if sorted(real, key=lambda c: int(c[1:])) != [f"L{n}" for n in range(1, 15)]:
        fails.append(f"fourteen records expected (the six and the eight drafts), got {sorted(real)}")
    d = _folder(GOOD)
    if cr.load("L9", d) is None:
        fails.append("the good record didn't load")
    lines = GOOD["lines"]
    _refused(lambda r: r["lines"][0].pop("source"), "a Verified line with no source", fails)
    _refused(lambda r: r["lines"][0].__setitem__("source", ["S-BOARD"]), "Verified on the board alone", fails)
    _refused(lambda r: r["lines"][0].__setitem__("source", ["S-NOPE"]), "a source not in SOURCES.json", fails)
    _refused(lambda r: r["lines"][0].__setitem__("label", "Unknown"), "an Unknown line with a value", fails)
    _refused(lambda r: r["lines"][0].__setitem__("value", "October 13"), "a go-live that isn't a date", fails)
    _refused(lambda r: r["lines"][0].__setitem__("value", "before 2026-05-10"), "'before' a date labelled Verified",
             fails)
    _refused(lambda r: r["lines"][2]["value"].__setitem__("rhythm", "weekly-ish"), "a rhythm not in the list", fails)
    _refused(lambda r: r["lines"][3]["value"][0].pop("who"), "an intent mark with no who (LOCKED 34)", fails)
    _refused(lambda r: r["lines"][3]["value"][0].__setitem__("who_role", "anyone"), "an intent mark by an unknown role",
             fails)
    _refused(lambda r: r["lines"][3]["value"][0].pop("source"), "an intent mark with no source", fails)
    _refused(lambda r: r.__setitem__("org", "Acme"), "a record named by anything but a live code", fails)
    _refused(lambda r: r["lines"].append(dict(lines[0])), "a repeated line id", fails)
    # the client data map (step 4): a data_in line names source, mover, schedule and a known effect; data_out names
    # what goes out and how
    _refused(lambda r: r["lines"][4]["value"].pop("mover"), "a data_in line with no mover", fails)
    _refused(lambda r: r["lines"][4]["value"].__setitem__("effect", "overwrites"), "a data_in effect not in the list",
             fails)
    _refused(lambda r: r["lines"][4].__setitem__("value", "nightly"), "a data_in value that isn't an object", fails)
    _refused(lambda r: r["lines"][5]["value"].pop("how"), "a data_out line with no how", fails)
    _refused(lambda r: r["lines"][4]["value"].__setitem__("since", "October 20"), "a data_in since that isn't a date",
             fails)
    # step 5: confirm-once marks (LOCKED 34 and 39; Kylor, Stop 1 answer 2)
    mk = lambda f: (lambda r: f(r["lines"][6]["value"][0]))  # noqa: E731
    _refused(mk(lambda m: m.__setitem__("reasons", ["bill_to_unknown"])),
             "a mark naming the customer-code reason as a whole (codes are listed one by one)", fails)
    _refused(mk(lambda m: m.pop("who")), "a confirm-once mark with no who", fails)
    _refused(mk(lambda m: m.__setitem__("who_role", "anyone")), "a confirm-once mark by an unknown role", fails)
    _refused(mk(lambda m: m.__setitem__("codes", {"bill_to_unknown": []})), "a codes entry with no codes", fails)
    _refused(mk(lambda m: m["loaded"].__setitem__("value", "39087")), "a count at confirmation that isn't a number",
             fails)
    _refused(mk(lambda m: m.__setitem__("when", "Nov 11")), "a confirm-once mark whose when isn't a date", fails)
    # follow-ups item 10: a mark with no count at confirmation can never be watched for the 10% fall
    _refused(mk(lambda m: m.pop("loaded")), "a confirm-once mark with no count at confirmation (item 10)", fails)
    # LOCKED 42(a): only inventory can be quiet without a mark, and only on Kylor's Verified line
    _refused(lambda r: r["lines"][7]["value"].__setitem__("quiet_feeds", ["Sales Data"]),
             "a quiet file type other than Inventory (LOCKED 42a)", fails)
    _refused(lambda r: r["lines"][7].__setitem__("label", "Inferred"), "an Inferred quiet-inventory line", fails)
    _refused(lambda r: r["lines"][7]["value"].pop("ours_to_support"), "a quiet-inventory line that doesn't say whose "
             "side a SuperCat-made file is on", fails)
    # LOCKED 42(b): a sender names its side and what wasn't checked
    _refused(lambda r: r["lines"][8]["value"].pop("not_checked"), "a sender with no not-checked line", fails)
    _refused(lambda r: r["lines"][8]["value"].__setitem__("side", "someone"), "a sender on neither side", fails)
    # LOCKED 43(b): a test-order mark names its customers one by one, with LOCKED 34's who, role, when and source
    _refused(lambda r: r["lines"][9]["value"][0].__setitem__("customers", "all test stores"),
             "a test-order mark that doesn't list its customers", fails)
    _refused(lambda r: r["lines"][9]["value"][0].pop("who"), "a test-order mark with no who", fails)
    _refused(lambda r: r["lines"][9]["value"][0].__setitem__("when", "today"), "a test-order mark whose when isn't a "
             "date", fails)
    # LOCKED 47(a): a line that names items is marked by its item numbers, never as a whole kind of line
    _refused(mk(lambda m: m.__setitem__("reasons", ["related_item"])), "a related-item mark with no item numbers "
             "(LOCKED 47a)", fails)
    _refused(mk(lambda m: m.update(reasons=["related_item"], items={"related_item": []})),
             "a related-item mark with an empty item list (LOCKED 47a)", fails)
    _refused(mk(lambda m: m.update(reasons=["related_item"], items={"bill_to_unknown": ["C9"]})),
             "items listed under a kind of line that doesn't name items (LOCKED 47a)", fails)
    ok47 = copy.deepcopy(GOOD)
    ok47["lines"][6]["value"][0].update(feed="Products", reasons=["related_item"], items={"related_item": ["R1"]})
    try:
        cr.load("L9", _folder(ok47))
    except cr.RecordError as e:
        fails.append(f"an item mark that lists its items was refused (LOCKED 47a): {e}")
    ctx6 = cr.apply({"examples": []}, "BC-DO-06", "L9", d).get("context", {})
    if [m["customers"] for m in ctx6.get("tests", [])] != [["Test Store A"]]:
        fails.append(f"apply() for OT6 gave no test-order marks: {ctx6}")
    if cr.intended(cr.load("L9", d)) != GOOD["lines"][3]["value"]:
        fails.append("intended() reads confirm-once or test-order marks as removals marked intended")
    co = cr.apply({"ledger": []}, "CO1", "L9", d).get("context", {})
    if (co.get("outside") or {}).get("line") != "L9-K1, Verified":
        fails.append(f"apply() for CO1 gave no quiet-inventory line: {co.get('outside')}")
    if (cr.apply({"ledger": []}, "EL1", "L9", d).get("context", {}).get("sender") or {}).get("side") != "client":
        fails.append("apply() for EL1 gave no sender")
    if [m.get("line") for m in co.get("expected", [])] != ["L9-I2, Verified"] or "Inventory" not in co.get("data_in", {}):
        fails.append(f"apply() for CO1 gave no marks or no data map: {co}")
    dm = cr.data_map_context(cr.load("L9", d))
    if dm["data_in"].get("Inventory", {}).get("line") != "L9-M1, Verified" or \
            dm["data_in"]["Inventory"]["effect"] != "replace":
        fails.append(f"data_map_context() for the every-load check: {dm}")
    if cr.apply(fx := {"ledger": []}, "EL1", "L9", d).get("context", {}).get("data_in") is None:
        fails.append("apply() for EL1 gave no data map")
    for code, rec in real.items():
        if not [x for x in rec["lines"] if x["section"] == "data_in"]:
            fails.append(f"{code} has no data map (step 4: every rerun client is mapped)")
    # apply(): no record leaves the fixture unchanged; a record adds the go-live with its line
    fx = {"org": {"push": True}, "stuck": []}
    if cr.apply(fx, "BC-DO-01-L5", "L0", d) != fx:
        fails.append("apply() changed a fixture for a client with no record")
    got = cr.apply(fx, "BC-DO-01-L5", "L9", d)
    if got["org"].get("push_live_since") != "2026-10-13" or got["context"].get("live_line") != \
            "client context record L9-P1, Verified" or got["context"]["types"].get("never_sent") != ["Quote"]:
        fails.append(f"apply() for the order check: {got.get('context')}")
    if "push_live_since" in fx["org"]:
        fails.append("apply() changed the caller's fixture in place")
    # an Inferred go-live is never used as a date; an Inferred 'before' only answers what precedes it
    l2 = cr.order_context(real["L2"])
    if "live_since" in l2 or l2.get("live_before") != "2026-05-10":
        fails.append(f"L2's Inferred go-live used as a date: {l2}")
    # the feed check: an Inferred nightly rhythm is not judged; a Verified one is, day by day
    ctx = {"Customers": {"rhythm": "nightly", "watch_from": "2026-11-01", "label": "Inferred", "line": "x"}}
    feeds = {"Customers": ["2026-11-01T06:10", "2026-11-03T06:10"]}
    if fs1.with_context(ctx, feeds, datetime(2026, 11, 4, 23)) is not None:
        fails.append("an Inferred nightly rhythm was judged")
    ctx["Customers"]["label"] = "Verified"
    res = fs1.with_context(ctx, feeds, datetime(2026, 11, 4, 23))
    if res is None or res.outcome != fs1.ALERT or "November 2 and 4" not in res.answer:
        fails.append(f"a Verified nightly feed's missed days weren't named: {res and res.answer}")
    shutil.rmtree(d)
    # rerun section 1 item 3: the X5 header write is at line 394 of the importer (line 350 is the mapping constant;
    # supercat_server 9a42cee9c, read with git show)
    x5 = json.loads((HERE.parent / "context" / "SOURCES.json").read_text(encoding="utf-8"))["sources"]["CODE-X5-BUILD"]["what"]
    if "(line 394;" not in x5 or "PRODUCT_FIELD_MAPPING.keys (line 350)" in x5:
        fails.append(f"CODE-X5-BUILD doesn't name the header write at line 394: {x5[:160]}")
    for f in fails:
        print("CONTEXT RECORD TEST FAIL:", f)
    print(f"CONTEXT RECORD TEST: {'PASS' if not fails else 'FAIL'} ({len(real)} records loaded, the six and the eight drafts; 35 refusals; apply, the feed "
          f"check and the data map; {len(fails)} failures)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
