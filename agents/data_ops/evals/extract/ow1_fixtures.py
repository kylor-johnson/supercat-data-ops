"""OW1 fixtures (BC-DO-08, one inventory feed replaced another's) from the F15 reads of 2026-11-03 (private
raw/live_2026-11-03/erp: f15_inventory_by_brand.txt = current inventory per brand; f15_events.txt = import warnings
Oct 14 to Nov 3; f15_inventory_loads_before.json = inventory load times and sizes Sep 20 to Oct 13).

Nothing names the org: brand codes are the catalog's generic trade-name codes; display names, where a fixture has them,
are pseudonyms (the live read gives codes only). Counts and times are real; derived fixtures say what was changed.

Run from the repo root: python3 -I agents/data_ops/evals/extract/ow1_fixtures.py
"""

from __future__ import annotations

import ast
import json
import os
import pathlib

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-03" / "erp"

# Read 3 of 2026-11-03 (f15_inventory_by_brand.txt), as returned.
BRANDS_NOV3 = [
    {"code": "TN3", "products": 590, "inv_rows": 567, "rows_with_qty": 528,
     "first_written": "2026-11-03 07:01:10", "last_written": "2026-11-03 07:01:17"},
    {"code": "TN2", "products": 439, "inv_rows": 423, "rows_with_qty": 375,
     "first_written": "2026-11-03 07:01:10", "last_written": "2026-11-03 07:01:17"},
]
AS_OF = "2026-11-03 07:01"
WINDOW_FROM = "2026-10-04"  # 30 days before the read


def loads_after() -> tuple[list[str], int]:
    rows = ast.literal_eval((RAW / "f15_events.txt").read_text())
    inv = sorted((r for r in rows if "- - Inventory" in r["data"]), key=lambda r: r["at"])
    return [r["at"][:19] for r in inv], inv[-1]["data"].count(":warning")


def loads_before() -> list[str]:
    return [ts for ts, _len, _kind in json.loads((RAW / "f15_inventory_loads_before.json").read_text())]


HEADER = {
    "tables_read": {"products": ["item_number", "trade_name_code", "deleted"],
                    "inventories": ["base_item_code", "qty_on_hand", "qty_available", "created_at"],
                    "import_events": ["created_at", "length(data)", "data (Inventory blocks; warnings counted)"]},
    "sql": "rules/bc_do_08_inventory_overwrite.py LIVE_SQL_BRANDS and LIVE_SQL_LOADS, one org per read, 2026-11-03",
    "window": "current inventory; inventory loads in the 30 days before the read",
    "pseudonyms": "Brand codes are generic trade-name codes; display names (where present) are pseudonyms; counts and times are real.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Private raw/live_2026-11-03/erp/.",
    "as_of": AS_OF + " (DB clock)",
}
CASE = "F15, HelpScout #15469 and #15492 (two-brand inventory overwrite); Customer Success Assist 2026-10-28"


def write(name: str, d: dict) -> None:
    (FX / name).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


after, ghosts = loads_after()
before = loads_before()
window = sorted([t for t in before if t >= WINDOW_FROM] + after)

write("BC-DO-08-held.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F15",
               "expected": "NOTHING (support only): both brands have inventory after the Nov 3 load (567 of 590, 423 of "
                           "439). The window still holds three before-fix days with two loads (Oct 8, 10, 12); every "
                           "brand has inventory after the last load. The 63 'Product not found' rows are ghost items, "
                           "named in the note only."},
    "case": CASE, "brands": BRANDS_NOV3, "loads": window, "last_load_ghosts": ghosts})

# Before the fix: two files a day on some days, each replacing the other (HelpScout #15469, Kylor 2026-10-12: "only
# one brand shows inventory at a time"). Derived: the real Nov 3 counts with one brand's inventory set to none, and the
# real loads of Sep 20 to Oct 13 (inventory per load was not stored, so which brand was empty on a given day is not known).
gone = [dict(b) for b in BRANDS_NOV3]
gone[1].update(inv_rows=0, rows_with_qty=0, first_written=None, last_written=None)
named = [{**gone[0], "name": "Brand A"}, {**gone[1], "name": "Brand B"}]
write("BC-DO-08-overwrite.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "failure", "org": "F15",
               "derived": "BC-DO-08-held.json's brand counts with TN2's inventory set to none, as on a before-fix day; "
                          "loads are the real Sep 20 to Oct 13 inventory loads (6 days with two). Display names are pseudonyms.",
               "expected": "ALERT (client): Brand B has no inventory for 439 products while Brand A has 567 of 590; days "
                           "with two inventory files, each replacing the last; asks for one file with every brand."},
    "case": CASE, "brands": named, "loads": before})

# The same, with every day's second load taken away: one brand empty and one file a day. Not an overwrite: the file
# left the brand out. The card asks whether it should be in the file.
one_a_day = sorted({t[:10]: t for t in reversed(before)}.values())
write("BC-DO-08-left-out.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "failure", "org": "F15",
               "derived": "BC-DO-08-overwrite.json with only the first load of each day kept (one a day).",
               "expected": "ALERT (client): Brand B has no inventory; one file a day, so the card asks whether Brand B "
                           "should be in the file, and never says one file replaced another."},
    "case": CASE, "brands": named, "loads": one_a_day})

empty = [dict(b, inv_rows=0, rows_with_qty=0, first_written=None, last_written=None) for b in BRANDS_NOV3]
write("BC-DO-08-empty.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "F15",
               "derived": "BC-DO-08-held.json with every brand's inventory set to none.",
               "expected": "ALERT (support only): every brand empty is not one file replacing another (the wipe guard's "
                           "case); nothing reaches the client from this check."},
    "case": CASE, "brands": empty, "loads": window, "last_load_ghosts": ghosts})

write("BC-DO-08-one-brand.json", {
    "header": {**HEADER, "case": "BC-DO-08", "part": "counterexample", "org": "constructed",
               "constructed": "One brand with 812 products and full inventory, plus one brand with 6 products; real "
                              "F15 load times. No read.",
               "expected": "NOT CHECKED (support only): one brand with 20 or more products, so no file can replace "
                           "another brand's inventory."},
    "case": "none named", "brands": [
        {"code": "TN1", "products": 812, "inv_rows": 790, "rows_with_qty": 701,
         "first_written": "2026-11-03 07:01:10", "last_written": "2026-11-03 07:01:17"},
        {"code": "TN9", "products": 6, "inv_rows": 0, "rows_with_qty": 0, "first_written": None, "last_written": None}],
    "loads": after})
print("OW1 fixtures written: held loads", len(window), "ghosts", ghosts, "| before loads", len(before),
      "| one a day", len(one_a_day))
