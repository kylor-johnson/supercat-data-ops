"""OW1 v0.2 fixtures (BC-DO-08, one inventory file replaced another's) from the reads of 2026-11-03 (private
raw/live_2026-11-03/: erp/f15_* for F15, inventory_normal/f52_inventory.json and f33_inventory.json for the two normal
feeds Kylor named).

Collection codes are replaced by C01, C02, ... per org (some codes are names); counts and times are real. Load sizes are
the characters of each load's inventory warning block (F15 before Oct 14: event length minus 4, Inventory-only events,
Inferred from the heads; F15 from Oct 14: the read cut each event at 6,000 characters, so those sizes are a floor; F52:
event length minus the empty blocks shown with it). Derived fixtures say what was changed.

Run from the repo root: python3 -I agents/data_ops/evals/extract/ow1_fixtures.py
"""

from __future__ import annotations

import json
import os
import pathlib

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-03"


def pseudo(rows):
    """[(code, products, with_inv)] -> collections with codes C01.. in order of size (largest first)."""
    rows = sorted(rows, key=lambda r: -r[1])
    return [{"code": f"C{i:02d}", "products": p, "with_inv": w} for i, (_c, p, w) in enumerate(rows, 1)]


f15 = json.loads((RAW / "erp/f15_inventory_by_collection.json").read_text())
f15_rows = [(c, p, w) for c, _tn, p, w in f15["collections"]]
f15_tn2 = {c for c, tn, _p, _w in f15["collections"] if tn == "TN2"}
before = [[t, n - 4] for t, n, _k in json.loads((RAW / "erp/f15_inventory_loads_before.json").read_text())]
after = [[t, 6000 - 4] for t, _fp in json.loads((RAW / "erp/f15_loads_after_fp.json").read_text())]
window = sorted([x for x in before if x[0] >= "2026-10-04"] + after)
f52 = json.loads((RAW / "inventory_normal/f52_inventory.json").read_text())
f33 = json.loads((RAW / "inventory_normal/f33_inventory.json").read_text())

HEADER = {
    "tables_read": {"products": ["item_number", "collection_code", "deleted"],
                    "inventories": ["base_item_code", "qty_on_hand", "qty_available", "created_at"],
                    "import_events": ["created_at", "data (size of the Inventory block)"]},
    "sql": "rules/bc_do_08_inventory_overwrite.py LIVE_SQL_COLLECTIONS and LIVE_SQL_LOADS, one org per read, 2026-11-03",
    "window": "current inventory and product file; inventory loads in the 30 days before the read",
    "pseudonyms": "Collection codes replaced by C01.. per org; counts and times are real.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Private raw/live_2026-11-03/.",
    "as_of": "2026-11-03 (DB clock)",
}
CASE = "F15, HelpScout #15469 and #15492 (two collection files replacing each other); Customer Success Assist 2026-10-28"


def write(name: str, d: dict) -> None:
    (FX / name).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


for old in ("BC-DO-08-left-out.json", "BC-DO-08-one-brand.json"):  # v0.1 cases, replaced by real normal feeds
    (FX / old).unlink(missing_ok=True)

write("BC-DO-08-held.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F15",
               "expected": "NOTHING (support only): two files took turns until Oct 13, one file since Oct 14; 16 "
                           "collections, 990 of 1,029 products with inventory after the Nov 3 load.",
               "sizes": "Oct 14 on: floor (the read cut each event at 6,000 characters)."},
    "case": CASE, "collections": pseudo(f15_rows), "inv_rows_total": f15["inv_rows_total"], "loads": window,
    "last_load_not_found": "at least 63"})

# Before the fix (derived): the real Sep 20 to Oct 13 loads; the real Nov 3 collection counts with the TN2 collections
# emptied, as after a load of the other file (which file carried which collections per day was not stored).
emptied = [(c, p, 0 if c in f15_tn2 else w) for c, p, w in f15_rows]
write("BC-DO-08-overwrite.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "failure", "org": "F15",
               "derived": "Real Sep 20 to Oct 13 inventory loads (two file shapes, 7 days with both); the Nov 3 collection "
                          "counts with the 8 collections of one trade name set to no inventory.",
               "expected": "ALERT (client): two different inventory files replacing each other; 7 collections of 5+ "
                           "products with no stock right now; asks for one file with all items."},
    "case": CASE, "collections": pseudo(emptied), "inv_rows_total": sum(w for _c, _p, w in emptied), "loads": before})

write("BC-DO-08-normal.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F52",
               "expected": "NOTHING (support only): inventory twice a weekday, the same file each time; most collections "
                           "have no inventory because the file covers stocked items only; not flagged.",
               "note": f52["note"]},
    "case": "Kylor 2026-11-03: a normal inventory feed", "collections": pseudo(f52["collections"]),
    "inv_rows_total": f52["inv_rows_total"], "loads": f52["loads"]})

write("BC-DO-08-clean.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F33",
               "expected": "NOT CHECKED (support only): every inventory load is clean (no warnings), so the log cannot "
                           "tell one file from another; collections shown for context.",
               "note": f33["note"]},
    "case": "Kylor 2026-11-03: a normal inventory feed", "collections": pseudo(f33["collections"]),
    "inv_rows_total": f33["inv_rows_total"], "loads": f33["loads"]})

write("BC-DO-08-empty.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F15",
               "derived": "BC-DO-08-held.json's collections with every count set to no inventory; loads from Oct 14 only.",
               "expected": "ALERT (support only): every collection empty is the wipe guard's case, not one file replacing "
                           "another; nothing reaches the client from this check."},
    "case": CASE, "collections": pseudo([(c, p, 0) for c, p, _w in f15_rows]), "inv_rows_total": 0, "loads": after})
print("OW1 v0.2 fixtures written: held", len(window), "before", len(before), "F52", len(f52["loads"]), "F33", len(f33["loads"]))
