"""The live runner on a frozen copy of one client's reads (plan/tasks/LIVE_RUN.md; the copy is
evals/fixtures/live_run_L3/, scrubbed by evals/extract/live_run_freeze.py from the 2026-11-06 run).

What it pins is what the run produced for that client, so a change to a check or to the runner that moves it shows up
here. It is fixture evidence about the runner, never real-output validation (READ_FIRST.md, the evidence rule).
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_live  # noqa: E402

FROZEN = HERE.parent / "evals" / "fixtures" / "live_run_L3"
EXPECT = {  # key -> (outcome, audience)
    "EL1": ("useful_empty", "run_record"),  # step 5: the every-load check in the live run (step 4 review, carried)
    "CO1": ("useful_empty", "run_record"),  # step 5: nothing outside the catalog on L3's reads
    "RV1": ("available", "support"),
    "DO-06": ("useful_empty", "run_record"),
    "BC-DO-11": ("useful_empty", "support"),
    "BC-DO-08": ("not applicable", "run_record"),
    "BC-DO-09": ("suppressed_for_capability", "support"),
    "BC-DO-01-L5": ("useful_empty", "support"),
    "BC-DO-01-L4": ("useful_empty", "run_record"),
    "BC-DO-06": ("available", "client"),
    "BC-DO-05": ("useful_empty", "run_record"),
}


def main() -> int:
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as out:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_live.main(["--raw", str(FROZEN), "--out", out, "--org", "1=L3"])
        printed = buf.getvalue()
        rec = json.loads((Path(out) / "live-run-L3-2026-11-06.json").read_text(encoding="utf-8"))
    checks = {c["key"]: c for s in rec["skills"] for c in s["checks"]}
    if set(checks) != set(EXPECT):
        fails.append(f"eleven checks expected, got {sorted(checks)}")
    for key, (outcome, audience) in EXPECT.items():
        c = checks.get(key)
        if not c:
            continue
        if (c["outcome"], c["audience"]) != (outcome, audience):
            fails.append(f"{key}: {(c['outcome'], c['audience'])} != {(outcome, audience)}")
        if not c["record_line"].strip():  # every check has a line, clean or not (plan/LOCKED.md item 1)
            fails.append(f"{key}: empty run-record line")
        if c["audience"] == "run_record" and (c["note"] or c["card"]):
            fails.append(f"{key}: a run-record-only result wrote a note or card")
        if c["card"] and c["audience"] != "client":
            fails.append(f"{key}: a card on a non-client result")
    if rec["checks_run"] != "9 of 11 checks ran":
        fails.append(f"checks_run: {rec['checks_run']}")
    # The output the tests say should show (plan/tasks/LIVE_RUN.md, question 3): failed tries named, and no recipient.
    note = checks["BC-DO-01-L5"]["note"]
    # Main track step 3: with the client context record, the tries before go-live are build noise (LOCKED 26, class J),
    # still named for support (LOCKED 10); the run-record line says so.
    for want in ("10 of the 32 orders failed a try to NetSuite before the order push went live on October 30, 2026",
                 "Error-email recipients set as of November 6, 2026: 0", '"NetSuite country is required" (5 orders)'):
        if want not in note:
            fails.append(f"BC-DO-01-L5 note lacks: {want!r}")
    if "Failed tries during the build: 10 orders" not in checks["BC-DO-01-L5"]["record_line"]:
        fails.append("BC-DO-01-L5: the run-record line doesn't say the build-time tries are not counted")
    # Without the record (--no-context), the same reads give the line from before step 3: the record is what changed it.
    with tempfile.TemporaryDirectory() as out2:
        with contextlib.redirect_stdout(io.StringIO()):
            run_live.main(["--raw", str(FROZEN), "--out", out2, "--org", "1=L3", "--no-context"])
        rec0 = json.loads((Path(out2) / "live-run-L3-2026-11-06.json").read_text(encoding="utf-8"))
    run_live.USE_CONTEXT = True
    note0 = {c["key"]: c for s in rec0["skills"] for c in s["checks"]}["BC-DO-01-L5"]["note"]
    if "10 of the 32 orders failed on a try to NetSuite" not in note0 or "went live" in note0:
        fails.append("--no-context: the note isn't the one from before the record")
    if "not applicable: no inventory load in the 30-day window" not in checks["BC-DO-08"]["record_line"]:
        fails.append("BC-DO-08: the not-applicable line doesn't say which fact makes it so")
    if "6 orders" not in checks["BC-DO-06"]["card"]:
        fails.append("BC-DO-06: the card doesn't count the 6 orders")
    # It prints live codes only: no org id, no F-code.
    if re.search(r"\b(F\d+|302)\b", printed) or "L3" not in printed:
        fails.append(f"printed more than live codes: {printed[:200]!r}")
    # A missing read is NOT CHECKED with the reason, never a pass.
    with tempfile.TemporaryDirectory() as empty:
        r = run_live.Reads(Path(empty), 1)
        r.code = "L9"
        miss = run_live.run_check("BC-DO-06", r)
    if miss["outcome"] != "NOT CHECKED" or "not run" not in miss["record_line"]:
        fails.append(f"missing read: {miss['outcome']} {miss['record_line']!r}")
    if "Every file has a line: 12 files" not in checks["EL1"]["record_line"]:
        fails.append("EL1: the live run doesn't give every load its line")
    # Step 5: the count reads become CO1's 'loaded' (one per file type; none: {}).
    with tempfile.TemporaryDirectory() as ld:
        (Path(ld) / "inv_L9.json").write_text(json.dumps({"ran": "2026-11-10T22:41Z", "rows": [
            {"active_products": 10, "active_products_with_stock_row": 9}]}), encoding="utf-8")
        got = run_live.loaded_counts("L9", Path(ld))
        if got != {"Inventory": {"metric": "active_products_with_stock_row", "value": 9, "of": 10,
                                 "read": "R-1110-loaded-inv-L9", "at": "2026-11-10"}} or run_live.loaded_counts("L8", Path(ld)):
            fails.append(f"loaded_counts: {got}")
    # Step 5 (Stop 2 fix): the runner's text ledger carries the decoded lines, so CO1 sees a real read's pattern (it
    # found nothing on L4's live read before this; the frozen fixtures carry both, so the golden set didn't show it).
    with tempfile.TemporaryDirectory() as raw:
        block = ("Inventory\n  - - - :warning\n      - 'Line 2: Product not found, record ignored., BaseItemCode=A1'\n"
                 "    - - :warning\n      - 'Line 3: Product not found, record ignored., BaseItemCode=A2'\n")
        (Path(raw) / "ledger_text_9.json").write_text(json.dumps({"rows": [
            {"event_id": "1", "loaded_at": "2026-11-05T07:00:00", "feed": "Inventory", "fatal": 0, "refused_lines": 0,
             "warnings": 2, "block_chars": len(block), "block_text": block}]}), encoding="utf-8")
        r = run_live.Reads(Path(raw), 9)
        r.code = "L9"
        co = run_live.run_check("CO1", r)
        # LOCKED 44 (2026-11-11): inventory lines outside eCat are quiet for every client: a line, no question
        if (co["outcome"] == "available" or co["card"]
                or "expected for this client without a question" not in (co["record_line"] + co["note"])):
            fails.append(f"CO1 asked about inventory lines outside eCat (LOCKED 44): {co['outcome']} {co['card'][:120]!r}")
    with tempfile.TemporaryDirectory() as raw:
        block = ("Products\n  - - - :warning\n      - 'Line 2: Related item: B1 not found'\n"
                 "    - - :warning\n      - 'Line 3: Related item: B2 not found'\n")
        (Path(raw) / "ledger_text_9.json").write_text(json.dumps({"rows": [
            {"event_id": "1", "loaded_at": "2026-11-05T07:00:00", "feed": "Products", "fatal": 0, "refused_lines": 0,
             "warnings": 2, "block_chars": len(block), "block_text": block}]}), encoding="utf-8")
        r = run_live.Reads(Path(raw), 9)
        r.code = "L9"
        co = run_live.run_check("CO1", r)
        # PLAIN_OUTPUT (LOCKED 45a): with no orders read, no cost can be said, so the related items go to support
        if (co["outcome"] != "available" or co["audience"] != "support" or "B1; B2" not in co["support"]
                or "the client's orders weren't read this run" not in co["support"]):
            fails.append(f"CO1 on a live-shaped read: {co['outcome']} {co['audience']} {co['support']!r}")
        # with the pictures read's ordered items, an item on an order in the last year is a client card naming it
        (Path(raw) / "px1_context_9.json").write_text(json.dumps({"rows": [
            {"kind": "ordered", "item": None, "v": "B1\nZ9", "t": None}]}), encoding="utf-8")
        r = run_live.Reads(Path(raw), 9)
        r.code = "L9"
        co = run_live.run_check("CO1", r)
        if (co["outcome"] != "available" or co["audience"] != "client" or "B1 isn't one of your products in eCat"
                not in co["card"] or "B2" in co["card"] or "This is expected" not in co["card"]):
            fails.append(f"CO1 with ordered items: {co['outcome']} {co['audience']} {co['card'][:160]!r}")
    # follow-ups item 8: --saved-only writes the same bytes as the plain runner, and can't open a connection
    with tempfile.TemporaryDirectory() as o1, tempfile.TemporaryDirectory() as o2:
        with contextlib.redirect_stdout(io.StringIO()):
            run_live.main(["--raw", str(FROZEN), "--out", o1, "--org", "1=L3"])
            run_live.main(["--raw", str(FROZEN), "--out", o2, "--org", "1=L3", "--saved-only"])
        a, b = (Path(o) / "live-run-L3-2026-11-06.json" for o in (o1, o2))
        if a.read_bytes() != b.read_bytes():
            fails.append("--saved-only output differs from the plain runner's on the same saved reads")
    import socket
    orig = (socket.socket, socket.create_connection)
    try:
        with run_live.SavedOnly():
            socket.create_connection(("127.0.0.1", 5432), timeout=1)
        fails.append("--saved-only let a socket open")
    except ConnectionRefusedError as e:
        if "--saved-only" not in str(e):
            fails.append(f"--saved-only: the refusal didn't come from the guard: {e}")
    if (socket.socket, socket.create_connection) != orig:
        fails.append("--saved-only left sockets blocked after it ended")
    sys.modules["psycopg2"] = type(sys)("psycopg2")
    try:
        with run_live.SavedOnly():
            pass
        fails.append("--saved-only started with a database driver loaded")
    except RuntimeError:
        pass
    finally:
        del sys.modules["psycopg2"]
    for f in fails:
        print("LIVE RUN TEST FAIL:", f)
    print(f"LIVE RUN TEST: {'PASS' if not fails else 'FAIL'} (11 checks on the frozen L3 reads; --saved-only same bytes, no connection; {len(fails)} failures)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
