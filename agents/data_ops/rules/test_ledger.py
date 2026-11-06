"""Load ledger tests (foundation item 6): the one SQL shape against its Python mirror on a real read, the LIMIT gap,
the SQL's validator-safe shape, and the views the six checks read."""

from __future__ import annotations

import json
from pathlib import Path

import load_ledger as L

FIX = Path(__file__).resolve().parent.parent / "evals" / "fixtures" / "LEDGER-F51-read.json"
FIXTURES = FIX.parent

# A block as the import log writes it (IMPORT_BEHAVIOR.md, 'Where it is logged'), with a reader skip in the server's
# own wording (file_reader.rb:69-77 at 3b499ac27), a quote doubled by YAML, and a saved row's warning.
SKIP_BLOCK = ("Products\n  - - - :warning\n      - 'Line 7: Illegal quoting, probably in the following text: Ivory\"'\n"
              "    - - :warning\n      - 'Line 9: Related item ''R1'' not found'\n"
              "    - - :error\n      - 'Line 12: error=Validation failed: Name can''t be blank, BaseItemCode=A-1'\n")


def guarded() -> list[str]:
    """Row 12: sql() passes its output through the read guard and returns it unchanged; a bad org id is refused."""
    import hashlib

    import read_guard

    bad = []
    before = {False: "e9d8c3c6f278b7d82ebcf47167826d743b1bb6239bd6b741ac2fa96c4b6e96ff",  # main 664e70c, org 4242
              True: "7eed812d13fb778974463030d64655d1e9f42f764b380d700c15cca2d8566719"}
    for t, sha in before.items():
        if hashlib.sha256(L.sql(4242, "2026-10-06T00:00", "2026-11-05T00:00", with_text=t).encode()).hexdigest() != sha:
            bad.append(f"ledger: sql(with_text={t}) output changed under the guard")
    for org in (0, -3):
        try:
            L.sql(org, "2026-10-06T00:00", "2026-11-05T00:00")
            bad.append(f"ledger: sql() accepted org {org}")
        except read_guard.ReadRefused:
            pass
    if not isinstance(read_guard.ReadRefused(1, "x"), ValueError):
        bad.append("ledger: ReadRefused must stay a ValueError (callers catch ValueError)")
    return bad


def run() -> list[str]:
    bad = guarded()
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
    bad += every_load(fx)
    return bad


def every_load(fx: dict) -> list[str]:
    """Fix queue row 2: decode, mask, reader skips, one line per load (plan/history/tasks/EVERY_LOAD.md)."""
    bad = []
    fatal = next(r for r in fx["rows"] if r["fatal"])
    lines = L.decode_block(fatal["block_text"])
    sev = [s for s, _n, _m in lines]
    if sev.count("fatal") != fatal["fatal"] or sev.count("warning") != fatal["warnings"]:
        bad.append(f"decode_block: severities {sev} don't match the SQL counts of the F51 08:07 block")
    if ("fatal", 1, "BaseItemCode field is missing") not in lines:
        bad.append(f"decode_block: the F51 fatal line lost its text or line number: {lines}")
    if any(L.is_reader_skip(m) for _s, _n, m in lines):
        bad.append("is_reader_skip: the cleancsv and unknown-field warnings are not reader skips")
    issues = {i["pattern"]: i for i in L.issues_from_text(SKIP_BLOCK)}
    q = issues.get("Illegal quoting, probably in the following text: ...")
    if not q or not q["skips_line"] or q["rows"] != 1:
        bad.append(f"issues_from_text: the bad-quoting line must be one reader skip: {issues}")
    if "Related item Q not found" not in issues or issues["Related item Q not found"]["skips_line"]:
        bad.append(f"mask: a quoted code becomes Q and a saved row's warning skips nothing: {list(issues)}")
    err = [i for i in issues.values() if i["severity"] == "error"]
    if len(err) != 1 or err[0]["named"] != 1 or "BaseItemCode=X" not in err[0]["pattern"]:
        bad.append(f"issues_from_text: the refused row names one item, masked to X: {err}")
    row = L.rows_from_event("E1", "2026-11-05T06:00", "---" + L.SEP + SKIP_BLOCK, with_text=True)[0]
    if (row["reader_skipped"], L.outcome(row)) != (1, "rows_refused"):
        bad.append(f"rows_from_event: a reader skip makes the load 'rows_refused': {row['reader_skipped']}, {L.outcome(row)}")
    if L.mask("Line 27: Code=AB-1 and 'x' at 12.5") != "Line N: Code=X and Q at N":
        bad.append(f"mask: not the onboarding agents' order: {L.mask('Line 27: Code=AB-1 and x at 12.5')}")
    if L.reader_skipped({"warnings": 3}) is not None:
        bad.append("reader_skipped: warnings with no decoded lines are NOT CHECKED (None), never 0")
    led = L.build("F51", fx["rows"], max_events=500)
    one = L.per_load(led)
    if len(one) != len(fx["rows"]):
        bad.append(f"per_load: {len(one)} lines for {len(fx['rows'])} loads; every load gets one")
    at = {(x["loaded_at"][11:16], x["feed"]): x["outcome"] for x in one}
    if at.get(("06:24", "Products")) != "clean" or at.get(("08:07", "Products")) != "refused_whole":
        bad.append(f"per_load: F51 06:24 must be clean and 08:07 refused whole: {at}")
    a = L.per_load(L.from_fixture(json.loads((FIXTURES / "MS-S1a.json").read_text(encoding="utf-8"))))
    last, first = a[-1]["patterns"][0], a[0]["patterns"][0]
    if (len(a), last["loads_with"], last["new"], first["before_window"]) != (17, 17, False, True):
        bad.append(f"per_load: F21's item is recurring in 17 of 17 loads, never new: {len(a)}, {last}")
    if any(x["outcome"] != "warnings" for x in a):
        bad.append("per_load: 'Product not found, record ignored.' is a warning that skips nothing (row saved)")
    c = L.per_load(L.from_fixture(json.loads((FIXTURES / "MS-S1c.json").read_text(encoding="utf-8"))))
    if (c[0]["outcome"], c[0]["reader_skipped"], c[0]["warnings"]) != ("rows_refused", 1, 2):
        bad.append(f"per_load: MS-S1c is 1 line skipped apart from 2 warnings: {c[0]}")
    f = L.per_load(L.from_fixture(json.loads((FIXTURES / "MS-S1f.json").read_text(encoding="utf-8"))))
    barcode = [q for x in f for q in x["patterns"] if "Barcode" in q["pattern"]]
    if len(f) != 3 or not barcode or any(q["in_every_load"] for q in barcode):
        bad.append(f"per_load: F54's Barcode header is in 1 of 3 loads, never 'in every load': {barcode}")
    if any(q["in_every_load"] for q in c[0]["patterns"]):
        bad.append("per_load: a one-load read never says 'in every load'")
    if not all(q["in_every_load"] for x in a for q in x["patterns"]):
        bad.append("per_load: F21's item is in every one of the 17 loads")
    return bad
