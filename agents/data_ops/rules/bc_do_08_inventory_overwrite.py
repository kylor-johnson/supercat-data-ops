"""BC-DO-08 · One inventory file replaced another's (rule OW1). Plan: plan/history/BEHAVIOR_CONTRACTS.md, BC-DO-08.

Serves F15 (HelpScout #15469 and #15492: two collection files, each replacing the other; Customer Success Assist
2026-10-28, which asked whether the Oct 28 warning was a recurrence). POV order of work, item 1. Blast radius: every
rep at the org sees no stock for whole collections on each day the wrong file loads last.

How an inventory load lands (Verified, supercat_server origin/master 314cafcf0):
- Every inventory load deletes the org's whole inventory and inserts the file (Importer::ActiveRecordImporter
  #before_import: delete_all; Importer::InventoryImporter does not override it).
- A row whose item is not in the product file is saved with the warning "Product not found, record ignored."
  (InventoryImporter#validate_base_item_code; a warning doesn't stop the save, re-read at 3b499ac27). Some orgs send their whole inventory on purpose (F15 since Oct 15,
  Kylor 2026-11-03), so these rows are not a problem in themselves.
- inventories keeps only the last load; import_events keeps each load's warnings, not its rows.

v0.2 (Kylor 2026-11-03, after v0.1): the group is the collection (from the current product file), not the brand; and
the normal feeds he named (F52 twice a weekday, F33 every 4 hours) have collections with no inventory at all, because
an inventory file covers stocked items only. Coverage alone is not the signal. The signal is two different files
taking turns: each load's warning block has a size; loads within a factor of SIZE_RATIO of each other share a file
shape (Inferred proxy: two files naming different items have warning blocks of very different size); a load that goes
back to a shape seen before a different one is a "return". Two shapes, each on SHAPE_DAYS or more days, with
RETURNS_MIN returns, the last within RECENT_DAYS of the last load: client card. Two files that took turns and then
stopped: nothing to report, with the dates (until = the last switch back; since = the first load of the
current unbroken run of one shape). v0.3 (Kylor's review): sizes are measured on the full event text server-side;
a read that cuts the text makes every load the same size and hides a change of file. Loads with no warnings cannot be told apart: NOT CHECKED. Collection
coverage is context on the card, never the trigger. Every collection empty is the wipe guard's case (support).
v0.4 (review round 5): "the same file each time" only when no load went back to an earlier shape. L4's 34 loads had
two files taking turns October 7 to 14 (2 returns, under RETURNS_MIN) and one shape since October 15; the line said
"the same file each time". Any return before the current run, too few to call it alternating, now says when the turns
ended (happened_stopped, with the current run's start). A one-way change of shape with no return stays "the same file":
one file whose warnings grew looks the same (MS-S2c-drift, BC-DO-08-normal), and the log can't tell them apart.
"""

from __future__ import annotations

from datetime import date

import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, fill, internal_note, plural, template

RULE_ID = "OW1"
VERSION = "0.6"
CONTRACT = "BC-DO-08"
QUESTION = "Is one of our inventory files replacing another?"
SIZE_RATIO = 2.0
SHAPE_DAYS = 3
RETURNS_MIN = 4
RECENT_DAYS = 3
EMPTY_MAX = 0.10
MIN_PRODUCTS = 5
SHOW_ROWS = 12
WINDOW_DAYS = 30
EMPTY_BLOCK = 40  # an inventory block with no warnings is "- - Inventory\n  - []\n" (21 characters)

# One org per read; bind :org_id. (1) current inventory per collection against active products; (2) inventory loads in
# the window with the event text, from which the rule measures the inventory warning block. The 2026-11-03 reads at
# F15, F52 and F33 are kept as run in the private raw/live_2026-11-03/ (erp/f15_*, inventory_normal/).
LIVE_SQL_COLLECTIONS = """
WITH p AS (SELECT item_number, COALESCE(NULLIF(collection_code, ''), '(blank)') AS coll FROM products
           WHERE organization_id = :org_id AND NOT COALESCE(deleted, false)),
i AS (SELECT DISTINCT ON (base_item_code) base_item_code, qty_on_hand, qty_available, created_at FROM inventories
      WHERE organization_id = :org_id ORDER BY base_item_code, created_at DESC)
SELECT p.coll, count(DISTINCT p.item_number) AS products, count(i.base_item_code) AS with_inv,
       count(*) FILTER (WHERE i.qty_on_hand > 0 OR i.qty_available > 0) AS with_qty, max(i.created_at) AS last_written,
       (SELECT count(*) FROM inventories WHERE organization_id = :org_id) AS inv_rows_total
FROM p LEFT JOIN i ON i.base_item_code = p.item_number GROUP BY p.coll ORDER BY products DESC LIMIT 60
"""
# Foundation item 6 (2026-11-04): the import-log read is the shared load ledger (rules/load_ledger.py, one SQL shape).
# OW1 reads block_chars of the Inventory feed: load_ledger.sql(org_id, now-WINDOW_DAYS, now), then as_sizes().
# The v0.3 read also counted warnings across every block of a row; the ledger counts them per block.
LIVE_SQL_LOADS = load_ledger.LEDGER_SQL
# v0.3 (Kylor's review): sizes are measured on the server over the full text. A read that returns left(data, N) makes
# every large load the same size (F15's ~90,000-character loads all looked like 6,000) and hides a change of file.


def inventory_block_size(data: str) -> int:
    """Characters of the Inventory block of one import event (live reads; fixtures carry the size)."""
    start = data.find("- - Inventory")
    if start < 0:
        return 0
    nxt = data.find("\n- - ", start + 1)
    return (nxt if nxt > 0 else len(data)) - start


def shapes(loads: list[list]) -> tuple[list[tuple[str, int]], dict[int, set]]:
    """Each load with warnings gets a shape: sizes within SIZE_RATIO of the next smaller size share one."""
    warned = [(at, int(size)) for at, size in loads if int(size) > EMPTY_BLOCK]
    shape_of, k, prev = {}, 0, None
    for s in sorted({s for _a, s in warned}):
        if prev is not None and s > prev * SIZE_RATIO:
            k += 1
        shape_of[s], prev = k, s
    seq = [(at, shape_of[s]) for at, s in warned]
    days: dict[int, set] = {}
    for at, sh in seq:
        days.setdefault(sh, set()).add(at[:10])
    return seq, days


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def classify(fx: dict) -> dict:
    loads = sorted(load_ledger.as_sizes(load_ledger.from_fixture(fx), "Inventory"))
    seq, days = shapes(loads)
    recurring = {sh for sh, d in days.items() if len(d) >= SHAPE_DAYS}
    returns, seen, prev = [], [], None
    for at, sh in seq:
        if sh not in recurring:
            continue
        if prev is not None and sh != prev and sh in seen:
            returns.append(at)
        if sh not in seen:
            seen.append(sh)
        prev = sh
    by_day: dict[str, set] = {}
    for at, sh in seq:
        if sh in recurring:
            by_day.setdefault(at[:10], set()).add(sh)
    same_day = sorted(d for d, s in by_day.items() if len(s) > 1)
    last_day = loads[-1][0][:10] if loads else ""
    alternating = len(recurring) >= 2 and len(returns) >= RETURNS_MIN
    recent = bool(alternating and _days(returns[-1][:10], last_day) <= RECENT_DAYS)
    colls = [dict(x) for x in fx.get("collections") or []]
    for x in colls:
        x["cover"] = int(x["with_inv"]) / int(x["products"]) if int(x["products"]) else 0.0
    judged = [x for x in colls if int(x["products"]) >= MIN_PRODUCTS]
    empty = [x for x in judged if x["cover"] <= EMPTY_MAX]
    # The current run: the loads at the end that share the last load's shape. "One file since" = its first load.
    run_start = None
    for at, sh in reversed(seq):
        if sh != (seq[-1][1] if seq else None):
            break
        run_start = at
    # Review round 5: before the current run, over every shape (not only recurring ones), did a load go back to a
    # shape seen before? The last load before the current run is when the earlier files stopped.
    before = [(at, sh) for at, sh in seq if run_start is None or at < run_start]
    any_return, seen_all, prev_all = False, set(), None
    for _at, sh in before:
        if prev_all is not None and sh != prev_all and sh in seen_all:
            any_return = True
        seen_all.add(sh)
        prev_all = sh
    return {"loads": loads, "seq": seq, "returns": returns, "same_day": same_day, "alternating": alternating,
            "recent": recent, "warned": len(seq), "judged": judged, "empty": empty, "run_start": run_start,
            "before_end": before[-1][0] if before else None,
            "turns_before": any_return,
            # LOCKED 34: the file's warnings changed shape once and never went back. The log keeps no row count or
            # file name, so a grown file and a different file look the same: the note says that is NOT CHECKED.
            "one_way": bool(before) and not any_return}


def _name(x: dict) -> str:
    return x.get("name") or x["code"]


def evaluate(fx: dict) -> Result:
    c = classify(fx)
    one_way = False
    loads, judged, empty, returns = c["loads"], c["judged"], c["empty"], c["returns"]
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    products = sum(int(x["products"]) for x in judged)
    covered = sum(int(x["with_inv"]) for x in judged)
    facts: dict = {
        "window": WINDOW_DAYS, "loads": len(loads), "warned": c["warned"], "returns": len(returns),
        "first": loads[0][0][:10] if loads else "", "last": loads[-1][0][:16] if loads else "",
        "colls": len(judged), "products": f"{products:,}", "covered": f"{covered:,}", "min": MIN_PRODUCTS,
        "rows_total": f"{int(fx.get('inv_rows_total') or 0):,}",
        "same_day": len(c["same_day"]), "same_days": ", ".join(c["same_day"][-8:]) or "none",
        "last_return": returns[-1][:10] if returns else "", "case": fx.get("case", "none named"),
        "not_in_file": fx.get("last_load_not_found", "")}
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    base = [f"inventory loads {len(loads)}; with warnings {c['warned']}; returns {len(returns)}; alternating "
            f"{c['alternating']}; recent {c['recent']}; collections judged {len(judged)}; empty {len(empty)}"]

    rows = []
    for x in sorted(judged, key=lambda x: (x["cover"], -int(x["products"])))[:SHOW_ROWS]:
        facts["row"] = {"name": _name(x), "inv": f"{int(x['with_inv']):,}", "products": f"{int(x['products']):,}"}
        rows.append(F("row"))
    if len(judged) > SHOW_ROWS:
        facts["more"] = {"n": len(judged) - SHOW_ROWS, "noun": plural(len(judged) - SHOW_ROWS, "collection", "collections")}
        rows.append(F("more_rows"))

    def note(extra: list[str]) -> str:
        lines = [T("note_mechanism"), F("note_loads"), F("note_colls")]
        if c["alternating"]:
            lines.append(F("note_returns"))
        if fx.get("last_load_not_found"):
            lines.append(F("note_not_in_file"))
        lines += extra + [F("note_case"), T("note_not_checked")]
        return internal_note(CONTRACT, lines)

    if not loads:
        answer = card2("not_checked", F("headline_no_loads"), happened=[T("happened_no_loads")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, base, [], note([]), "support")
    checked = F("checked")

    if c["recent"]:
        g = sum(int(x["products"]) for x in empty)
        facts["empty"] = {"n": len(empty), "products": f"{g:,}", "noun": plural(len(empty), "collection", "collections"),
                          "show": plural(len(empty), "has", "have")}
        line = F("v3_line_empty") if empty else F("v3_line_none_empty")
        answer = card3("alert", F("v3_head"), line, T("v3_q"), found_title=T("found_title"), found=rows,
                       self_serve=list(T("steps")), tail=[F("tail_same_day")] if c["same_day"] else None, checked=checked,
                       means=[T("means")])
        outcome, audience, extra = ALERT, "client", [T("note_alternating")]
    elif judged and len(empty) == len(judged):
        answer = card2("alert", T("headline_empty"), happened=[F("happened_empty")], found=rows, checked=checked)
        outcome, audience, extra = ALERT, "support", [T("note_empty")]
    elif c["alternating"]:
        facts["since"] = c["run_start"][:10] if c["run_start"] else facts["last"][:10]
        facts["until"] = facts["last_return"]
        answer = card2("nothing", T("headline_nothing"), happened=[F("happened_stopped")], found=rows, checked=checked)
        outcome, audience, extra = NOTHING, "support", [F("note_stopped")]
    elif c["warned"] == 0:
        answer = card2("not_checked", T("headline_clean"), happened=[F("happened_clean")], found=rows, checked=checked)
        outcome, audience, extra = NOT_CHECKED, "support", [T("note_clean")]
    elif c["turns_before"]:  # review round 5: files took turns, with too few returns to call it alternating
        facts["since"] = c["run_start"][:10]
        facts["until"] = c["before_end"][:10]
        facts["empty"] = {"n": len(empty)}
        facts["returns_min"], facts["min_days"] = RETURNS_MIN, SHAPE_DAYS
        answer = card2("nothing", T("headline_nothing"), happened=[F("happened_stopped")], found=rows if empty else None,
                       checked=checked)
        outcome, audience, extra = NOTHING, "support", [F("note_turns_ended")] + ([F("note_empty_colls")] if empty else [])
    else:
        facts["empty"] = {"n": len(empty)}
        # mistake 6 (hardening): a clean run-record line carries counts only; the collection rows stay only when some
        # collection has no stock to speak of (a finding keeps its rows in the note)
        answer = card2("nothing", T("headline_nothing"), happened=[F("happened_one_shape")], found=rows if empty else None,
                       checked=checked)
        outcome, audience, extra = NOTHING, "support", ([F("note_empty_colls")] if empty else [])
        one_way = c["one_way"]

    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    n_eval = c["warned"] if outcome != NOT_CHECKED else 0
    res = Result(RULE_ID, VERSION, outcome, n_eval, len(loads), answer, base, [], note(extra), audience)
    res.conditions = {"one_way"} if one_way else set()
    return res
