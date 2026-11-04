"""Move the six import-log checks' frozen fixtures onto the load ledger (foundation item 6, 2026-11-04).

Each fixture held its own check's read of import_events. This rewrites that part as ledger rows
(rules/load_ledger.py columns), keeping every value the read produced and inventing none: a column the old read did
not produce is null, and the header says so. Run after any of the per-check builders (cr1_fixtures.py,
ow1_fixtures.py, fs1_fixtures.py, rv1_build.py, do01_02_build.py, px1_fixtures.py), which still write the old shape.

    python3 -I agents/data_ops/evals/extract/to_ledger.py      # from the repo root; idempotent
"""

from __future__ import annotations

import json
from pathlib import Path

FIX = Path(__file__).resolve().parents[1] / "fixtures"
NOTE = ("Foundation item 6 (2026-11-04): this check's import-log read is now load-ledger rows "
        "(rules/load_ledger.py), converted by evals/extract/to_ledger.py from the read above. Columns the old read "
        "did not produce are null: {missing}.")


def row(event_id, at, feed, fatal=None, refused=None, warnings=None, chars=None, **extra) -> dict:
    return {"event_id": event_id, "loaded_at": at, "feed": feed, "fatal": fatal, "refused_lines": refused,
            "warnings": warnings, "block_chars": chars, **extra}


def convert(path: Path, d: dict) -> bool:
    name = path.name
    if "ledger" in d or "ledger_summary" in d:
        return False
    if name.startswith("BC-DO-11"):
        d["ledger"] = [row(f"L{i}", at, "Customers", f, e, w) for i, (at, f, e, w) in enumerate(d.pop("loads"), 1)]
        missing = "block_chars"
    elif name.startswith("BC-DO-08"):
        d["ledger"] = [row(f"L{i}", at, "Inventory", chars=c) for i, (at, c) in enumerate(d.pop("loads"), 1)]
        missing = "fatal, refused_lines, warnings (the read measured the inventory block's length only)"
    elif name.startswith("BC-DO-09"):
        ids: dict[str, str] = {}
        rows = []
        for feed, firsts in d.pop("firsts").items():
            for at in firsts:
                rows.append(row(ids.setdefault(at, f"L{len(ids) + 1}"), at, feed, 0))
        d["ledger"] = sorted(rows, key=lambda r: (r["loaded_at"], r["feed"]))
        missing = ("refused_lines, warnings, block_chars; only each day's first load with no fatal line was kept, "
                   "which is all FS1 reads")
    elif name.startswith(("DO-06", "RV1")):
        rows = []
        for e in d.pop("events"):
            ev = {k: e[k] for k in ("source_bytes", "input_bytes", "input_complete") if k in e}
            for s in e.get("sections", []):
                extra = {k: s[k] for k in ("information", "issues", "fatal_messages") if k in s}
                rows.append(row(e["event"], e["created_at"], s["file_type"], s["fatal"], s["error"], s["warning"],
                                **extra, **({"event": ev} if ev else {})))
        d["ledger"] = rows
        missing = "block_chars; 'issues' and 'fatal_messages' are the decoded lines of the block text (rv1_decode.rb)"
    elif name.startswith("BC-DO-05"):
        loads = d.pop("loads") or {}
        d["ledger_summary"] = {"feed": "Products", "loads": loads.get("products", 0), "days": loads.get("days", 0)}
        missing = "every row (PX1 keeps only the count of products loads in its window: load_ledger.summary().loads)"
    else:
        return False
    d.setdefault("header", {})["ledger"] = NOTE.format(missing=missing)
    return True


def main() -> int:
    n = 0
    for path in sorted(FIX.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        if convert(path, d):
            path.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            n += 1
            print(f"converted {path.name}")
    print(f"{n} fixtures moved onto the ledger")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
