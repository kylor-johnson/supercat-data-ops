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
    # the opposite of every refusal: the six real records and the good test record load
    real = cr.load_all()
    if sorted(real) != ["L1", "L2", "L3", "L4", "L5", "L6"]:
        fails.append(f"six records expected, got {sorted(real)}")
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
    for f in fails:
        print("CONTEXT RECORD TEST FAIL:", f)
    print(f"CONTEXT RECORD TEST: {'PASS' if not fails else 'FAIL'} (6 records loaded; 12 refusals; apply and the feed "
          f"check; {len(fails)} failures)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
