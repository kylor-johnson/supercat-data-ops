"""BC-DO-05 · Pictures the import did not attach (rule PX1). Plan: plan/history/BEHAVIOR_CONTRACTS.md, BC-DO-05.

Kylor 2026-11-03: flag pictures only when an import fails them, never a catalog that simply has few pictures; every
client card needs a "so what"; check how the server really imports pictures (the Require Photos setting he hit).

How pictures attach (Verified, supercat_server origin/master 314cafcf0):
- A product shows its main picture when the first name in its ImageFileName column matches an uploaded file, ignoring
  letter case (UpdatesProductImageAttributes; Images.products_missing_images uses LOWER too).
- A name containing / ( or ) is refused at every products load with the warning "ImageFileName: <name> is not valid
  and will not be imported" (Product::VALID_IMAGE_REGEX, ProductImporterLib::Transforms#filter_valid_image_file_names).
- Every name in the products file is read as .jpg (Images.force_jpg_extension); an uploaded .png keeps its .png name
  (ProductImage.create_or_update_product_image), so it never matches.
- "Require Photos?" (organizations.product_synch_requires_photo, Admin eCat App Behavior): a product with no main
  picture is not sent to the iPad at all (Products::QueryForApi, Products::GetForOrganization), and a category or
  collection left with no pictured product drops with it (Categories::GetCategories, TradeNames::GetTradeNames).

What PX1 v0.1 flags, by class:
- near: the picture was uploaded, but its name is a little off from the name the products file asks for: a dash for
  an underscore, a hidden character or space, or a .png or .tif for the .jpg the file asks for. Only a file no other active
  product uses counts. Never a looser match (2026-11-03 read: dropping punctuation paired an item's "<number>.jpg" with another item's seventh photo).
- refused: the products file names a picture the import refuses (/ ( or ) in the name).
- hidden: Require Photos is on, so every product without a main picture is missing from the reps' iPads.
- standing: the products file names a picture that was never uploaded and nothing close exists. Never a client card
  (Kylor: not an import failure); counted in the support note only.
A near or refused group reaches the client only when one of its products sold in the last SOLD_DAYS days or is marked
new (the "so what"); otherwise it is support only. Hidden always reaches the client: products are missing from iPads.
Not built in v0.1 (no real case yet): a picture lost in a load (needs the previous run's state), picture links that
failed to download (CdnImageSync logs a "Product Image Downloads" import event).
"""

from __future__ import annotations

import re

import load_ledger
from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, fill, internal_note, plural,
                    template)

RULE_ID = "PX1"
VERSION = "0.1"
CONTRACT = "BC-DO-05"
QUESTION = "Are the pictures we sent showing on our products?"
SOLD_DAYS = 365
SHOW_ROWS = 25

# One org per read; bind :org_id. The 2026-11-03 reads, kept as run (private raw/live_2026-11-03/pictures): (1) every
# product_images file name and every active product's images_json; (2) the Require Photos setting, the item numbers
# ordered in the last SOLD_DAYS days, new_item and category codes, and the image-related import_events of the last 45
# days (v0.1 cut each event at 30,000 characters, so refused names were a floor). Foundation item 6 (2026-11-04): the
# import-log part is now the shared load ledger, uncut: load_ledger.sql(org_id, now-45d, now, with_text=True) on the
# Products and Images feeds. A correlated near-name query in SQL timed out
# at 30 s; the matching runs here instead.
LIVE_SQL_FILES = """
SELECT 'file' AS kind, NULL AS item, lower(product_image_file_name) AS v, product_image_updated_at::text AS t
FROM product_images WHERE organization_id = :org_id
UNION ALL
SELECT 'prod', item_number, images_json::text, last_modified_at::text
FROM products WHERE organization_id = :org_id AND deleted IS NOT TRUE
LIMIT 40000
"""
LIVE_SQL_CONTEXT = f"""
SELECT 'setting' AS kind, 'requires_photo' AS item, product_synch_requires_photo::text AS v, NULL AS t
FROM organizations WHERE id = :org_id
UNION ALL
SELECT 'ordered', NULL, string_agg(DISTINCT e->>'item_number', chr(10)), NULL
FROM orders o CROSS JOIN json_array_elements(o.order_items::json) e
WHERE o.organization_id = :org_id AND o.created_at > now() - interval '{SOLD_DAYS} days' AND o.is_submitted
  AND left(o.order_items, 1) = '['
UNION ALL
SELECT 'prod', item_number, concat(coalesce(new_item::text, '-'), ' | ', coalesce(category_codes, '-')), image_exists::text
FROM products WHERE organization_id = :org_id AND deleted IS NOT TRUE
LIMIT 20000
"""
REFUSED_LINE = re.compile(r"ImageFileName: (.+?) is not valid and will not be imported")
_HIDDEN = re.compile("[​‌‍﻿ ]")
_EXT = re.compile(r"\.[a-z0-9]+$")


def strict_key(name: str) -> str:
    """The only differences PX1 calls 'one character off': letter case, extension, hidden characters and spaces, and a
    dash for an underscore. Anything looser pairs other items' photos (2026-11-03 read)."""
    stem = _EXT.sub("", (name or "").lower())
    return _HIDDEN.sub("", stem).replace(" ", "").replace("-", "_")


def near_kind(asked: str, have: str) -> str:
    a, h = asked.lower(), have.lower()
    if _HIDDEN.search(a) or _HIDDEN.search(h):
        return "hidden"
    if _EXT.sub("", a) == _EXT.sub("", h):
        return "extension"
    if a.replace(" ", "") == h.replace(" ", "") or _EXT.sub("", a).replace(" ", "") == _EXT.sub("", h).replace(" ", ""):
        return "space"
    return "dash"


def refused_for(item: str, refused: list[str]) -> list[str]:
    """Refused names that belong to this item: the name, without its extension and a trailing _<n> picture number,
    is the item number (2026-11-03 read: a prefix match gave item "X-BLUE" the refused name "X-BLUE/NATURAL.jpg" of
    another item)."""
    base = item.lower().rstrip(" ,.;")
    out = []
    for n in refused:
        stem = _EXT.sub("", n.lower()) if re.search(r"\.(jpe?g|png|tiff?|gif)$", n.lower()) else n.lower()
        if base in (stem, re.sub(r"_\d+$", "", stem)):
            out.append(n)
    return out


def classify(fx: dict) -> dict:
    files = fx.get("candidate_files") or []  # [[file name, used by another active product]]
    by_key: dict[str, list] = {}
    for name, used in files:
        by_key.setdefault(strict_key(name), []).append((name, bool(used)))
    refused_names = sorted(set(fx.get("refused_names") or []))
    near, refused, standing = [], [], []
    for item, asked, sold, new in fx.get("missing") or []:
        hits = [n for n, used in by_key.get(strict_key(asked), []) if not used and n.lower() != asked.lower()]
        r = refused_for(item, refused_names)
        row = {"item": item, "asked": asked, "sold": bool(sold), "new": bool(new)}
        if hits:
            near.append({**row, "have": hits[0], "kind": near_kind(asked, hits[0])})
        elif r:
            refused.append({**row, "names": r})
        else:
            standing.append(row)
    no_name = []
    for item, sold, new in fx.get("no_name") or []:
        r = refused_for(item, refused_names)
        row = {"item": item, "asked": "", "sold": bool(sold), "new": bool(new)}
        (refused if r else no_name).append({**row, "names": r} if r else row)
    first = lambda r: (not r["sold"], not r["new"], r["item"])  # noqa: E731  (the "so what" rows lead the list)
    return {"near": sorted(near, key=first), "refused": sorted(refused, key=first), "standing": standing, "no_name": no_name}


def _so_what(rows: list[dict]) -> bool:
    return any(r["sold"] or r["new"] for r in rows)


def _suffix(name: str) -> str:
    stem = _EXT.sub("", name.lower())
    return "_" + stem.rsplit("_", 1)[1] if "_" in stem else "(item number only)"


def _px1_loads(fx: dict) -> dict:
    """The products-load count PX1 states, from the ledger (load_ledger.summary(feed='Products').loads)."""
    s = fx.get("ledger_summary") or {}
    if fx.get("ledger"):
        s = {**load_ledger.summary(load_ledger.from_fixture(fx), "Products"), "days": s.get("days", 0)}
    return {"products": s.get("loads", 0), "days": s.get("days", 0)} if s else {}


FILES_LIMIT = 40000  # the picture-files read's LIMIT (LIVE_SQL above)


def evaluate(fx: dict) -> Result:
    res = _evaluate(fx)
    if not res.conditions:
        res.conditions = {"judged"}  # the catalog was read whole, so every product was judged
    return res


def _evaluate(fx: dict) -> Result:
    read = fx.get("files_read") or {}
    if read.get("limit") and int(read.get("rows") or 0) >= int(read["limit"]):
        # hardening rule 1, the check itself: a picture-files read at its LIMIT is missing products after the cut, so
        # judging it would call shown pictures missing. NOT CHECKED, whoever calls the check (not only the runner).
        facts = {"read": {"rows": f"{int(read['rows']):,}", "limit": f"{int(read['limit']):,}"}}
        F = lambda name: fill(template(CONTRACT, name), facts)[0]  # noqa: E731
        answer = card2("not_checked", F("headline_capped"), happened=[F("happened_capped")], checked=F("checked_capped"))
        res = Result(RULE_ID, VERSION, NOT_CHECKED, 0, int(read["rows"]), answer,
                     [f"picture-files read at its LIMIT: {read['rows']} of {read['limit']} rows"], audience="support")
        res.conditions = {"capped"}  # verifier 2026-11-12: say the check couldn't finish; nothing was counted
        return res
    org = fx["org"]
    active = int(fx["active"])
    shown = int(fx["shown"])
    c = classify(fx)
    near, refused, standing, no_name = c["near"], c["refused"], c["standing"], c["no_name"]
    blank = active - shown
    facts: dict = {"active": f"{active:,}", "shown": f"{shown:,}", "blank": f"{blank:,}", "sold_days": SOLD_DAYS,
                   "loads": _px1_loads(fx)}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    checked = F("checked")
    base = [f"active {active}; main picture showing {shown}; near {len(near)}; refused {len(refused)}; "
            f"never uploaded {len(standing)}; no picture named {len(no_name)}; require photos {bool(org.get('requires_photo'))}"]
    if active == 0:
        answer = card2("not_checked", T("headline_no_products"), happened=[T("happened_no_products")], checked=F("checked"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, base)

    audience, outcome = "client", ALERT
    fixable = [r for r in near if r["kind"] != "hidden"]
    hidden_char = [r for r in near if r["kind"] == "hidden"]
    tail: list[str] = []

    if org.get("requires_photo") and blank > 0:
        new = sum(1 for r in standing + no_name + near + refused if r["new"])
        all_new = new == blank
        facts["hid"] = {"count": f"{blank:,}", "new": "new " if all_new else "", "noun": plural(blank, "product", "products"),
                        "isnt": plural(blank, "isn't", "aren't"), "these": plural(blank, "it has", "these have"),
                        "they_show": plural(blank, "it shows", "they show"), "sold": sum(1 for r in standing + no_name + near + refused if r["sold"]),
                        "these_products": plural(blank, "this product", "these products"),
                        "it_each": plural(blank, "it", "each")}
        found = [r["item"] for r in (standing + no_name + near + refused)[:SHOW_ROWS]]
        if blank > SHOW_ROWS:
            facts["more"] = {"n": f"{blank - SHOW_ROWS:,}"}
            found.append(F("more_rows"))
        tail.append(F("else_hidden"))
        answer = card3("alert", F("v3_head_hidden"), F("v3_line_hidden"), F("v3_q_hidden"),
                       found_title=T("v3_found_title_hidden"), found=found, self_serve=list(T("steps_hidden")),
                       means=[F("means_hidden")],
                       we_do=[T("v3_we_do_hidden")], tail=tail, checked=checked)
    elif (fixable or hidden_char) and _so_what(near):
        n, nf = len(near), len(fixable)
        sold = sum(1 for r in near if r["sold"])
        facts["near"] = {"count": n, "pictures": plural(n, "picture", "pictures"), "arent": plural(n, "isn't", "aren't"),
                         "their": plural(n, "its", "their"), "products": plural(n, "product", "products"),
                         "each": plural(n, "The picture's name is", "Each picture's name is"),
                         "the_product": plural(n, "the product shows", "each product shows"),
                         "sold": sold, "sold_these": plural(n, "This product", "of these products").strip(),
                         "sold_line": ""}
        facts["near"]["sold_line"] = (" " + (F("sold_one") if n == 1 else F("sold_some"))) if sold else ""
        facts["fix"] = {"count": nf, "these": plural(nf, "this picture", f"these {nf} pictures"), "s": plural(nf, "", "s")}
        found = []
        for r in near[:SHOW_ROWS]:
            facts["row"] = {"item": r["item"], "asked": r["asked"], "have": r["have"],
                            "mark": " (sold in the last year)" if r["sold"] else (" (new)" if r["new"] else "")}
            found.append(F("v3_row_near"))
        if hidden_char:
            facts["hid_char"] = {"items": ", ".join(r["item"] for r in hidden_char), "count": len(hidden_char),
                                 "number": plural(len(hidden_char), "item number has", "item numbers have")}
            tail.append(F("hidden_char_line"))
        if refused and _so_what(refused):
            facts["ref"] = _refused_facts(refused)
            tail.append(F("refused_tail"))
        facts["else"] = {"standing": f"{len(standing):,}", "noun": plural(len(standing), "product names a picture", "products name pictures")}
        if standing:
            tail.append(F("else_standing"))
        if len(near) > SHOW_ROWS:
            facts["more"] = {"n": f"{len(near) - SHOW_ROWS:,}"}
            found.append(F("more_rows"))
        steps = list(T("steps_near")) + ([T("step_png")] if any(r["kind"] == "extension" for r in near) else [])
        if fixable:
            answer = card3("alert", F("v3_head_near"), F("v3_line_near"), F("v3_q_near"),
                           found_title=T("v3_found_title_near"), found=found, self_serve=steps, means=[F("means_near")],
                           we_do=[F("v3_we_do_near")], tail=tail, checked=checked)
        else:  # only hidden characters: nothing SuperCat can rename; the fix is in the client's product data
            answer = card3("alert", F("v3_head_near"), F("v3_line_near"), F("v3_q_hidden_char"),
                           found_title=T("v3_found_title_near"), found=found, self_serve=[F("step_hidden_char")],
                           means=[F("means_near")],
                           tail=tail, checked=checked)
    elif refused and _so_what(refused):
        facts["ref"] = _refused_facts(refused)
        found = []
        for r in refused[:SHOW_ROWS]:
            facts["row"] = {"item": r["item"], "name": r["names"][0], "mark": " (sold in the last year)" if r["sold"] else (" (new)" if r["new"] else "")}
            found.append(F("v3_row_refused"))
        answer = card3("alert", F("v3_head_refused"), F("v3_line_refused"), F("v3_q_refused"),
                       found_title=T("v3_found_title_refused"), found=found, self_serve=list(T("steps_refused")),
                       means=[F("means_refused")],
                       we_do=[T("v3_we_do_refused")], tail=[F("else_standing_short")] if standing else None,
                       checked=checked)
    elif near or refused:  # an import failure on products nobody sold or marked new: support only (no "so what")
        audience = "support"
        facts["sup"] = {"near": len(near), "refused": len(refused), "count": len(near) + len(refused),
                        "noun": plural(len(near) + len(refused), "product", "products")}
        found = []
        for r in near[:SHOW_ROWS]:
            facts["row"] = {"item": r["item"], "asked": r["asked"], "have": r["have"], "mark": ""}
            found.append(F("v3_row_near"))
        for r in refused[:SHOW_ROWS]:
            facts["row"] = {"item": r["item"], "name": r["names"][0], "mark": ""}
            found.append(F("v3_row_refused"))
        more = len(near[SHOW_ROWS:]) + len(refused[SHOW_ROWS:])
        facts["more"] = {"n": f"{more:,}"}
        if more:
            found.append(F("more_rows"))
        answer = card2("alert", F("headline_support"), happened=[F("happened_support")], found=found, checked=checked)
    else:
        answer = card2("nothing", T("headline_nothing"), happened=[F("happened_nothing")], checked=checked)
        outcome = NOTHING

    # The note for support: the trail and what was not checked, every class counted.
    loads = _px1_loads(fx)
    facts["note"] = {"near": len(near), "near_sold": sum(1 for r in near if r["sold"]),
                     "kinds": ", ".join(f"{k} {sum(1 for r in near if r['kind'] == k)}" for k in ("dash", "extension", "space", "hidden")
                                        if any(r["kind"] == k for r in near)) or "none",
                     "refused": len(refused), "refused_sold": sum(1 for r in refused if r["sold"]),
                     "standing": f"{len(standing):,}", "standing_sold": sum(1 for r in standing if r["sold"]),
                     "no_name": len(no_name), "require": "on" if org.get("requires_photo") else "off",
                     "loads": loads.get("products", 0), "days": loads.get("days", 0)}
    suf: dict[str, int] = {}
    for r in standing:
        suf[_suffix(r["asked"])] = suf.get(_suffix(r["asked"]), 0) + 1
    facts["note"]["suffixes"] = ", ".join(f"{k} {v:,}" for k, v in sorted(suf.items(), key=lambda kv: -kv[1])[:4]) or "none"
    cats = fx.get("standing_categories") or {}
    facts["note"]["cats"] = ", ".join(f"{k} {v:,}" for k, v in list(cats.items())[:3])
    lines = [F("note_class"), F("note_require")]
    if refused:
        lines.append(F("note_refused"))
    if standing:
        lines.append(F("note_standing"))
        if cats:
            lines.append(F("note_cats"))
    lines.append(T("note_case"))
    lines.append(T("note_not_checked"))
    note = internal_note(CONTRACT, lines)
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, active, active, answer, base, [], note, audience)


def _refused_facts(refused: list[dict]) -> dict:
    n = len(refused)
    return {"count": n, "noun": plural(n, "product", "products"), "cant": plural(n, "can't", "can't"),
            "their": plural(n, "its", "their"), "sold": sum(1 for r in refused if r["sold"]),
            "number": plural(n, "item number has", "item numbers have"),
            "these": plural(n, "this product", "these products"), "s": plural(n, "s", ""),
            "them": plural(n, "it", "them")}
