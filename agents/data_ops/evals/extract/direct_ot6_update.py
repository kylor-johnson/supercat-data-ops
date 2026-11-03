"""Replace the derived BC-DO-06 denominators with direct by-order reads (2026-11-03).

The v0.10 fixtures for F29, F34 and F24 were derived from by-number reads plus row detail. The direct
OT6 LIVE_SQL read, one org per query, gave the same open orders, repeats and restorable counts, and
fewer orders sent (the derivation counted some renumbered orders twice). F24's window was read in two
halves (Oct 1-17, Oct 17-Nov 3) after the whole window timed out; an order sent in both halves would be
counted once in each (Inferred: none or very few). Findings unchanged; only "evaluated N of M" moves.

Run from the repo root: python3 -I agents/data_ops/evals/extract/direct_ot6_update.py
"""

import json
import pathlib

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"

DIRECT = {  # fixture: (orders sent, stored, read note)
    "BC-DO-06-open-new.json": (115, 110, "direct by-order read, 2026-11-03, window [2026-09-01, 2026-11-03)"),
    "BC-DO-06-repeats.json": (995, 986, "direct by-order read, 2026-11-03, window [2026-09-01, 2026-11-03)"),
    "BC-DO-06-partly-restorable.json": (437, 430, "direct by-order read in two halves, 2026-11-03: Oct 1-17 179 sent, "
                                                  "Oct 17-Nov 3 258 sent; the whole window timed out"),
}
SWAPS = {  # case id: [(old, new)]
    "BC-DO-06-open-new": [("116 of 116", "115 of 115"), ("116 orders; 111 stored", "115 orders; 110 stored")],
    "BC-DO-06-repeats": [("1110 of 1110", "995 of 995"), ("1110 orders; 1101 stored", "995 orders; 986 stored")],
    "BC-DO-06-repeats-as-lost": [("1110 of 1110", "995 of 995"), ("1110 orders; 1101 stored", "995 orders; 986 stored")],
    "BC-DO-06-partly-restorable": [("448 of 448", "437 of 437"), ("448 orders; 441 stored", "437 orders; 430 stored")],
}

for name, (sent, stored, note) in DIRECT.items():
    p = FX / name
    d = json.loads(p.read_text())
    d["sent"] = {"orders": sent}
    d["stored"] = stored
    h = d["header"]
    h["derivation"] = f"Replaced 2026-11-03 by a {note}. Open, repeat and restorable counts unchanged."
    h["evaluated"] = f"evaluated {sent} of {sent} orders sent"
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def swap(node, pairs):
    if isinstance(node, str):
        for a, b in pairs:
            node = node.replace(a, b)
        return node
    if isinstance(node, list):
        return [swap(x, pairs) for x in node]
    if isinstance(node, dict):
        return {k: swap(v, pairs) for k, v in node.items()}
    return node


g = json.loads(GS.read_text())
g["cases"] = [swap(c, SWAPS[c["id"]]) if c["id"] in SWAPS else c for c in g["cases"]]
# The open-count bans were bare substrings ("5 orders", "7 orders") and now also match the new denominators
# ("115 of 115 orders", "437 of 437 orders"). Anchor them to the phrase they were written to catch.
ANCHOR = {"BC-DO-06-open-new": {"5 orders": "5 orders your reps sent"},
          "BC-DO-06-partly-restorable": {"7 orders": "7 orders your reps sent"}}
for c in g["cases"]:
    for a in c.get("assertions", []):
        if a.get("check") == "turn_must_not_contain" and c["id"] in ANCHOR:
            a["value"] = [ANCHOR[c["id"]].get(v, v) for v in a["value"]]
g["release_id"] = "data-ops-v0.13"
note = (" v0.13 (2026-11-03): BC-DO-06-open-new, -repeats, -repeats-as-lost and -partly-restorable take their "
        "denominators from direct by-order reads (115, 995, 437) instead of the v0.10 derivation (116, 1110, 448). "
        "Findings unchanged. No new cases.")
if "v0.13 (2026-11-03)" not in g["description"]:
    g["description"] += note
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print("updated", len(DIRECT), "fixtures and", len(SWAPS), "cases")
