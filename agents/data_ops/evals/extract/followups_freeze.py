"""Frozen fixtures for the readable follow-ups (plan/tasks/READABLE_FOLLOWUPS.md), from the saved private reads.

Each fixture keeps the import log's own lines with every item code, customer code and file name swapped for a stand-in
(the same code always gets the same stand-in, so a products refusal still matches the inventory line naming the same
item). A Products block keeps only its refused (error) lines and the lines CO1 sorts: the rest of a block runs to a million characters and no
check here reads it; the row's counts are kept as read. Raw reads stay private (raw/live_2026-11-06, raw/every_load_
2026-11-10); a reader can rebuild a fixture with this script on the Mac mini.

    python3 -I agents/data_ops/evals/extract/followups_freeze.py      # from the repo root
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules"))
import confirm_once  # noqa: E402
import load_ledger  # noqa: E402

PRIVATE = Path("~/scratch/dataops/private/raw").expanduser()
FIX = D / "evals" / "fixtures"
SAVED = {"L1": PRIVATE / "live_2026-11-06/live_run/ledger_text_227.json",
         "L2": PRIVATE / "live_2026-11-06/live_run/ledger_text_287.json",
         "L5": PRIVATE / "every_load_2026-11-10/results/18_ledger_text_L5.json",
         "L6": PRIVATE / "every_load_2026-11-10/results/19_ledger_text_L6.json"}
_SUBS = [re.compile(r"(?i)(baseitemcode\s*=\s*)([^\s,:']+)"), re.compile(r"(Item not found: )(\S+)"),
         re.compile(r"(BillToCode \()([^)]*)(\))"), re.compile(r"(Customer #\s*=\s*)(\S+)"),
         re.compile(r"(File: )(\S+)"), re.compile(r"(Related item: ')([^']*)(')")]


class Stand:
    def __init__(self, prefix: str):
        self.prefix, self.map = prefix, {}

    def __call__(self, code: str) -> str:
        return self.map.setdefault(code, f"{self.prefix}{len(self.map) + 1:04d}")


def _swap(msg: str, items: Stand, custs: Stand, files: Stand) -> str:
    for rx in _SUBS:
        def sub(m):
            g = m.groups()
            who = custs if "BillTo" in rx.pattern or "Customer" in rx.pattern else files if "File" in rx.pattern else items
            return g[0] + who(g[1].rstrip(".")) + ("." if g[1].endswith(".") and who is items else "") + (g[2] if len(g) > 2 else "")
        msg = rx.sub(sub, msg)
    return msg


def encode(feed: str, entries: list[tuple]) -> str:
    """A block in the import log's own format (load_ledger.decode_block reads it back)."""
    if not entries:
        return f"{feed}\n  - []\n"
    out = [feed]
    for i, (sev, ln, msg) in enumerate(entries):
        text = (f"Line {ln}: " if ln is not None else "") + msg
        out.append(("  - - - :" if i == 0 else "    - - :") + sev)
        out.append("      - '" + text.replace("'", "''") + "'")
    return "\n".join(out) + "\n"


def freeze(code: str, keep, *, products_errors_only: bool = True) -> list[dict]:
    d = json.loads(SAVED[code].read_text(encoding="utf-8"))
    rows = d["rows"] if isinstance(d, dict) else d
    items, custs, files = Stand("P"), Stand("C"), Stand("F")
    out = []
    for r in sorted(rows, key=lambda r: (str(r["loaded_at"]), int(r.get("block_no") or 0))):
        if not keep(r):
            continue
        entries = load_ledger.decode_block(r["block_text"])
        if r["feed"] == "Products" and products_errors_only:
            entries = [e for e in entries if e[0] in ("error", "fatal") or confirm_once.owns("Products", e[2])]
        entries = [(s, ln, _swap(m, items, custs, files)) for s, ln, m in entries]
        text = encode(r["feed"], entries)
        assert [(s, ln) for s, ln, _m in load_ledger.decode_block(text)] == [(s, ln) for s, ln, _m in entries]
        row = {"event_id": f"{code}-{r['event_id']}", "loaded_at": str(r["loaded_at"]).replace("T", " ")[:19],
               "feed": r["feed"], "fatal": int(r["fatal"] or 0), "refused_lines": int(r["refused_lines"] or 0),
               "warnings": int(r["warnings"] or 0), "block_chars": int(r["block_chars"] or 0), "block_text": text,
               "block_no": int(r.get("block_no") or 0)}
        row["issues"] = load_ledger.issues_from_text(text)
        out.append(row)
    return out


def write(name: str, header: dict, ledger: list[dict], **extra) -> None:
    fx = {"header": {"fixture_run": "This is a frozen fixture, never a customer alert.",
                     "measure": "main track step 5 (plan/tasks/READABLE_FOLLOWUPS.md); built by "
                                "evals/extract/followups_freeze.py", "case": name, "constructed": False,
                     "raw_source": "Raw source rows are kept privately, outside data_ops/; this fixture holds the "
                                   "de-identified lines (codes swapped for stand-ins).", **header},
          **extra, "ledger": ledger}
    (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(name, len(ledger), "rows")


def main() -> int:
    # L1: the 30-day window of the November 6 read: Inventory (quiet under L1-K1) and Products (the pattern stopped
    # on October 7), so the run-record line carries both (items 1 and 3)
    l1 = freeze("L1", lambda r: str(r["loaded_at"])[:10] >= "2026-10-07" and r["feed"] in ("Inventory", "Products"))
    write("CO-L1", {"org": "L1", "as_of": "2026-11-06", "window_days": 30,
                    "source": "live read 2026-11-06 (ledger_text, L1), loads of 2026-10-07 to 2026-11-06, Inventory "
                              "and Products"}, l1, context_code="L1")
    # L2: the import events of November 5 and 6 (Products, Inventory, Product Stories, Taxonomies, one job): five
    # inventory lines name products the same run's products file refused (item 1, "should have matched")
    l2 = freeze("L2", lambda r: str(r["loaded_at"])[:10] in ("2026-11-05", "2026-11-06")
                and r["feed"] in ("Products", "Inventory", "Product Stories"))
    write("CO-L2", {"org": "L2", "as_of": "2026-11-06", "window_days": 30,
                    "source": "live read 2026-11-06 (ledger_text, L2), the import events of 2026-11-05 and 2026-11-06"},
          l2, context_code="L2")
    # L6: every Products and Product Stories load in the window, with the latest sales and inventory load (item 3)
    rows = json.loads(SAVED["L6"].read_text(encoding="utf-8"))
    last = {f: max(str(r["loaded_at"]) for r in rows if r["feed"] == f) for f in ("Sales Data", "Inventory")}
    l6 = freeze("L6", lambda r: r["feed"] in ("Products", "Product Stories")
                or (r["feed"] in last and str(r["loaded_at"]) == last[r["feed"]]))
    write("CO-L6-window", {"org": "L6", "as_of": "2026-11-10", "window_days": 30,
                           "source": "live read 2026-11-10 (ledger_text, L6): every Products and Product Stories load, "
                                     "and the latest Sales Data and Inventory load"}, l6, context_code="L6")
    # L5 and L6 for RV1 (item 13): L5's capped read (500 events, November 7 to 10), L6's 30 days of Customers loads
    # (the unknown field Territory2)
    l5 = freeze("L5", lambda r: True)
    write("RV1-L5", {"org": "L5", "as_of": "2026-11-10", "window_days": 30, "limit_events": 500,
                     "source": "live read 2026-11-10 (ledger_text, L5): 500 events, the read's limit"}, l5,
          context_code="L5")
    l6c = freeze("L6", lambda r: r["feed"] == "Customers")
    write("RV1-L6", {"org": "L6", "as_of": "2026-11-10", "window_days": 30,
                     "source": "live read 2026-11-10 (ledger_text, L6): the Customers loads"}, l6c, context_code="L6")
    return 0


if __name__ == "__main__":
    sys.exit(main())
