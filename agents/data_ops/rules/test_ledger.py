"""Load ledger tests (foundation item 6): the one SQL shape against its Python mirror on a real read, the LIMIT gap,
the SQL's validator-safe shape, and the views the six checks read."""

from __future__ import annotations

import json
from pathlib import Path

import load_ledger as L

FIX = Path(__file__).resolve().parent.parent / "evals" / "fixtures" / "LEDGER-F51-read.json"


def run() -> list[str]:
    bad = []
    fx = json.loads(FIX.read_text(encoding="utf-8"))
    rows = fx["rows"]
    by_event: dict[str, list] = {}
    for r in rows:
        by_event.setdefault(r["event_id"], []).append(r)
    for eid, rs in by_event.items():  # rebuild each event's text from its blocks; Python must count what SQL counted
        data = "---" + "".join(L.SEP + r["block_text"] for r in sorted(rs, key=lambda r: r["block_no"]))
        mine = L.rows_from_event(eid, rs[0]["loaded_at"], data)
        for a, b in zip(mine, sorted(rs, key=lambda r: r["block_no"])):
            for col in ("feed", "fatal", "refused_lines", "warnings", "block_chars"):
                if a[col] != b[col]:
                    bad.append(f"ledger {eid} {col}: python {a[col]} vs sql {b[col]}")
    led = L.build("F51", rows, max_events=fx["max_events"])
    if not led.limit_hit or not led.gaps:
        bad.append("ledger: 30 events at a limit of 30 must record 'LIMIT hit' as a gap")
    if L.build("F51", rows, max_events=500).gaps:
        bad.append("ledger: a read under its limit recorded a gap")
    s = L.summary(led, "Products")
    if (s["loads"], s["refused_whole"], s["accepted"]) != (23, 1, 22):
        bad.append(f"ledger summary for Products wrong: {s}")
    q = L.sql(1, "2026-11-02T12:00", "2026-11-04T12:00", with_text=False)
    for banned in ("||", "%", "regexp", "LATERAL", "left("):
        if banned in q:
            bad.append(f"ledger SQL uses {banned!r}, which the MCP validator or the cut-text lesson forbids")
    if "block_text" in q or "block_text" not in L.sql(1, "2026-11-02", "2026-11-04", with_text=True):
        bad.append("ledger SQL returns block text only when asked")
    for args in (("1", "2026-11-02", "2026-11-04"), (1, "2026-11-02'; --", "2026-11-04")):
        try:
            L.sql(*args)
            bad.append(f"ledger sql() accepted {args}")
        except ValueError:
            pass
    events = L.as_events(led)
    two = [e for e in events if len(e["sections"]) == 2]
    if len(events) != 30 or len(two) != 1 or [x["file_type"] for x in two[0]["sections"]] != ["Products", "Inventory"]:
        bad.append("ledger as_events: one event with two feed blocks must stay one event")
    if not any(x["rejected_whole"] for e in events for x in e["sections"]):
        bad.append("ledger as_events: the fatal Products block must read as refused whole")
    firsts = L.first_ok_per_day(led)
    if firsts.get("Products", [None])[0] != "2026-11-04T06:24" or "Customers" not in firsts:
        bad.append(f"ledger first_ok_per_day wrong: {firsts}")
    return bad
