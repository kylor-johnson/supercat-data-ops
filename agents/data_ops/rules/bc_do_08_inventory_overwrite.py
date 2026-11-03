"""BC-DO-08 · One inventory feed replaced another's (rule OW1). Plan: plan/BEHAVIOR_CONTRACTS.md, BC-DO-08.

Serves F15 (HelpScout #15469 and #15492, the two-brand inventory overwrite; Customer Success Assist 2026-10-28, which
asked whether the Oct 28 warning was a recurrence). POV order of work, item 1 (wipe and overwrite guards).
Blast radius: every rep at the org sees no stock for a whole brand, every day the wrong file loads last; any org that
sells more than one brand and gets more than one inventory file can hit it.

How an inventory load lands (Verified, supercat_server origin/master 314cafcf0):
- Every inventory load deletes the org's whole inventory and inserts the file (Importer::ActiveRecordImporter
  #before_import: model.where(organization:).delete_all; Importer::InventoryImporter does not override it). Two files
  on one day leave only the second; a brand that is only in the first has no inventory until the next load.
- A row whose item is not in the catalog is skipped with the warning "Product not found, record ignored."
  (InventoryImporter#validate_base_item_code). That is a ghost item (POV item 2), not an overwrite.
- inventories keeps only the current load; import_events keeps the warnings of each load, not its rows. So the
  per-load count per brand before the first run is not readable; each run's counts are what the health record keeps.

What OW1 v0.1 flags:
- overwrite: a brand with MIN_PRODUCTS or more active products has inventory on at most GONE_MAX of them while another
  brand has it on OK_MIN or more. Client card: whole-brand stock is what reps look at, so it always has a "so what".
  With days that had two inventory loads, the card says each file replaces the one before; with none, it asks whether
  the brand should be in the file (a brand may have been left out on purpose).
- empty: every brand at GONE_MAX or less. Not one feed replacing another; support only (the wipe guard's case).
- nothing: every brand above GONE_MAX. Support only.
- NOT CHECKED: fewer than two brands with MIN_PRODUCTS products, or no inventory load in the window.
Brand = products.trade_name_code. The brand's display name is used when the read gives one; v0.1's read does not
(the trade-name table was not found by name on 2026-11-03), so a live card shows the code: named in the support note.
"""

from __future__ import annotations

from collections import Counter

from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, fill, internal_note, plural, template

RULE_ID = "OW1"
VERSION = "0.1"
CONTRACT = "BC-DO-08"
QUESTION = "Does every brand we sell have its inventory loaded?"
MIN_PRODUCTS = 20
GONE_MAX = 0.10
OK_MIN = 0.50
WINDOW_DAYS = 30

# One org per read; bind :org_id. (1) the current inventory per brand, joined to active products (the 2026-11-03 read
# at F15, kept as run in private raw/live_2026-11-03/erp/f15_inventory_by_brand.txt); (2) inventory load times and
# sizes in the window (f15_events.txt and f15_inventory_loads_before.json).
LIVE_SQL_BRANDS = """
WITH p AS (SELECT item_number, COALESCE(trade_name_code, '(blank)') AS brand FROM products
           WHERE organization_id = :org_id AND NOT COALESCE(deleted, false)),
i AS (SELECT base_item_code, qty_on_hand, qty_available, created_at FROM inventories WHERE organization_id = :org_id)
SELECT p.brand, count(DISTINCT p.item_number) AS products, count(i.base_item_code) AS inv_rows,
       count(*) FILTER (WHERE i.qty_on_hand > 0 OR i.qty_available > 0) AS rows_with_qty,
       min(i.created_at) AS first_written, max(i.created_at) AS last_written
FROM p LEFT JOIN i ON i.base_item_code = p.item_number GROUP BY p.brand ORDER BY products DESC LIMIT 30
"""
LIVE_SQL_LOADS = f"""
SELECT created_at, length(data) AS len FROM import_events
WHERE organization_id = :org_id AND created_at > now() - interval '{WINDOW_DAYS} days'
  AND strpos(left(data, 40), 'Inventory') > 0
ORDER BY created_at LIMIT 200
"""


def _name(b: dict) -> str:
    return b.get("name") or b["code"]


def _list(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def classify(fx: dict) -> dict:
    brands = [dict(b) for b in fx.get("brands") or []]
    for b in brands:
        b["cover"] = (int(b["inv_rows"]) / int(b["products"])) if int(b["products"]) else 0.0
    judged = [b for b in brands if int(b["products"]) >= MIN_PRODUCTS]
    small = [b for b in brands if int(b["products"]) < MIN_PRODUCTS]
    gone = [b for b in judged if b["cover"] <= GONE_MAX]
    kept = [b for b in judged if b["cover"] >= OK_MIN]
    loads = sorted(fx.get("loads") or [])
    per_day = Counter(ts[:10] for ts in loads)
    multi = sorted(d for d, n in per_day.items() if n > 1)
    return {"judged": judged, "small": small, "gone": gone, "kept": kept, "loads": loads, "multi": multi,
            "days": len(per_day)}


def evaluate(fx: dict) -> Result:
    c = classify(fx)
    judged, small, gone, kept, loads, multi = c["judged"], c["small"], c["gone"], c["kept"], c["loads"], c["multi"]
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    products = sum(int(b["products"]) for b in judged)
    facts: dict = {"min": MIN_PRODUCTS, "window": WINDOW_DAYS, "n": len(judged), "total": len(judged) + len(small),
                   "products": f"{products:,}",
                   "first": loads[0][:10] if loads else "", "last": loads[-1][:16] if loads else "",
                   "loads": len(loads), "multi": len(multi), "multi_days": (", ".join(multi[-10:]) + (f" and {len(multi) - 10} earlier" if len(multi) > 10 else "")) or "none",
                   "days": c["days"], "ghosts": fx.get("last_load_ghosts", 0), "case": fx.get("case", "none named")}
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    base = [f"brands judged {len(judged)} (of {len(judged) + len(small)}); inventory loads {len(loads)} on {c['days']} "
            f"days; days with 2+ loads {len(multi)}; gone {len(gone)}; kept {len(kept)}"]
    base += [f"{b['code']}: {b['inv_rows']} of {b['products']} products with inventory, {b['rows_with_qty']} with stock"
             for b in judged]

    def note(extra: list[str]) -> str:
        facts["brands"] = {"list": "; ".join(f"{b['code']} {b['inv_rows']} of {b['products']} ({b['rows_with_qty']} with stock)"
                                             for b in judged) or "none"}
        facts["small"] = {"list": ", ".join(f"{b['code']} ({b['products']})" for b in small)}
        lines = [T("note_mechanism"), F("note_loads"), F("note_brands")]
        if small:
            lines.append(F("note_small"))
        if facts["ghosts"]:
            lines.append(F("note_ghosts"))
        if not any(b.get("name") for b in judged):
            lines.append(T("note_codes"))
        lines += extra + [F("note_case"), T("note_not_checked")]
        return internal_note(CONTRACT, lines)

    if not loads:
        answer = card2("not_checked", F("headline_no_loads"), happened=[F("happened_no_loads")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, len(judged), answer, base, [], note([]), "support")
    if len(judged) < 2:
        facts["one"] = {"count": len(judged), "names": _list([_name(b) for b in judged]) if judged else "none",
                        "is": plural(len(judged), "brand has", "brands have")}
        answer = card2("not_checked", T("headline_one_brand"), happened=[F("happened_one_brand")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, len(judged), answer, base, [], note([]), "support")

    checked = F("checked")
    rows = []
    for b in judged:
        facts["row"] = {"name": _name(b), "rows": f"{int(b['inv_rows']):,}", "products": f"{int(b['products']):,}",
                        "qty": f"{int(b['rows_with_qty']):,}"}
        rows.append(F("row"))

    if gone and kept:
        g_products = sum(int(b["products"]) for b in gone)
        facts["gone"] = {"names": _list([_name(b) for b in gone]), "products": f"{g_products:,}",
                         "noun": plural(g_products, "product", "products"),
                         "has": plural(len(gone), "has", "have")}
        facts["kept"] = {"names": _list([_name(b) for b in kept])}
        if multi:
            line, q, steps = F("v3_line_two_files"), F("v3_q_two_files"), list(T("steps_two_files"))
        else:
            line, q, steps = F("v3_line_one_file"), F("v3_q_one_file"), list(T("steps_one_file"))
        answer = card3("alert", F("v3_head"), line, q, found_title=T("found_title"), found=rows, self_serve=steps,
                       checked=checked)
        outcome, audience = ALERT, "client"
        extra = [F("note_overwrite") if multi else F("note_left_out")]
    elif gone and not kept and len(gone) == len(judged):
        answer = card2("alert", T("headline_empty"), happened=[F("happened_empty")], found=rows, checked=checked)
        outcome, audience, extra = ALERT, "support", [T("note_empty")]
    else:
        facts["all"] = {"names": _list([_name(b) for b in judged])}
        happened = [F("happened_nothing"), F("happened_nothing_multi") if multi else F("happened_nothing_one")]
        answer = card2("nothing", T("headline_nothing"), happened=happened, found=rows, checked=checked)
        outcome, audience, extra = NOTHING, "support", []

    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, len(judged), len(judged), answer, base, [], note(extra), audience)
