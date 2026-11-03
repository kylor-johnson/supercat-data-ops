"""PX1 fixtures (BC-DO-05, pictures the import did not attach) from the reads of 2026-11-03 (private
raw/live_2026-11-03/pictures: org*_full.txt = every picture file and every active product's picture names;
org*_ctx.txt = Require Photos, items ordered in 365 days, new_item and category codes, image and products import logs).

Nothing real is written: every letter and digit of every item number and picture name goes through one random
substitution whose key stays in the private folder (px1_key.json), the same for items and files, so "this file is a
little off from that name" survives and the item numbers do not. Dashes, underscores, slashes, parentheses, spaces,
dots and hidden characters are kept: they are what the check is about. File extensions are restored after the
substitution. Counts are real.

Run from the repo root: python3 -I agents/data_ops/evals/extract/px1_fixtures.py
"""

from __future__ import annotations

import ast
import csv
import json
import os
import pathlib
import re
import sys
from collections import Counter

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-03" / "pictures"
sys.path.insert(0, "agents/data_ops/rules")
from bc_do_05_pictures import strict_key  # noqa: E402

# A random substitution of letters and digits, the same for item numbers and picture names (so "this file is a little
# off from that name" survives), with the key kept in the private folder: the repo alone cannot turn a fixture back
# into real item numbers. Upper and lower case use the same permutation, so matching that ignores case still holds.
KEY_PATH = RAW.parent.parent.parent / "px1_key.json"
if not KEY_PATH.exists():
    import random
    rng = random.SystemRandom()
    L, D = list("abcdefghijklmnopqrstuvwxyz"), list("0123456789")
    rng.shuffle(L)
    rng.shuffle(D)
    KEY_PATH.write_text(json.dumps({"letters": "".join(L), "digits": "".join(D)}))
_K = json.loads(KEY_PATH.read_text())
LOOSE = json.loads((RAW / "loose_example.json").read_text())  # the real pair stays private
SUB = str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
                    _K["letters"] + _K["letters"].upper() + _K["digits"])


GENERIC = {"main", "front", "alt1", "angle1", "angle2", "closeup1", "sample"}  # picture-slot words, not client data
_EXTS = re.compile(r"(\.(?:jpe?g|png|tiff?|gif))$", re.I)


# A substituted token must not spell an org shortname (the repo's name scan would flag it, and rightly: a reader cannot
# tell a coincidence from a leak). Such a token is substituted again until it is clear; the map is kept one-to-one so
# two different tokens never become the same one.
_ORGS = pathlib.Path(os.environ.get("DATAOPS_ACTIVE_ORGS", "~/repos/supercat-4.0/ttfv/active_orgs.csv")).expanduser()
_SHORT = {r["shortname"].strip().lower() for r in csv.DictReader(_ORGS.open(newline="", encoding="utf-8")) if r["shortname"].strip()}
_TOK: dict[str, str] = {}
_USED: set[str] = set()


def _tok(t: str) -> str:
    low = t.lower()
    if low in GENERIC:
        return t
    if low not in _TOK:
        out = low.translate(SUB)
        for _ in range(60):
            if out not in _SHORT and out not in _USED:
                break
            out = out.translate(SUB)
        else:
            raise ValueError(f"no clear substitute for a token of length {len(low)}")
        _TOK[low] = out
        _USED.add(out)
    out = _TOK[low]
    return "".join(o.upper() if c.isupper() else o for c, o in zip(t, out))


def nx(s: str) -> str:
    s = s or ""
    m = _EXTS.search(s)
    stem, ext = (s[:m.start()], m.group(1)) if m else (s, "")
    return re.sub(r"[A-Za-z0-9]+", lambda t: _tok(t.group(0)), stem) + ext


def load(org: str):
    full = ast.literal_eval((RAW / f"org{org}_full.txt").read_text())
    ctx = ast.literal_eval((RAW / f"org{org}_ctx.txt").read_text())
    return full, ctx


def build(org: str, new_col: int | None, cat_col: int | None):
    full, ctx = load(org)
    files = {r["v"] for r in full if r["kind"] == "file"}
    imgs = {r["item"]: (json.loads(r["v"]) if r["v"] else []) for r in full if r["kind"] == "prod"}
    sold = set()
    for r in ctx:
        if r["kind"] == "ordered" and r["v"]:
            sold |= set(r["v"].split("\n"))
    meta = {r["item"]: r["v"].split(" | ") for r in ctx if r["kind"] == "prod"}
    requires = next(r["v"] for r in ctx if r["kind"] == "setting") == "true"
    refs: dict[str, set] = {}
    for it, lst in imgs.items():
        for i in lst:
            if i.get("file_name"):
                refs.setdefault(i["file_name"].lower(), set()).add(it)
    new = lambda it: bool(new_col is not None and meta.get(it, ["-"] * 9)[new_col] == "true")  # noqa: E731
    missing, no_name, shown, cats = [], [], 0, Counter()
    for it, lst in imgs.items():
        names = [i["file_name"] for i in lst if i.get("file_name")]
        if not names:
            no_name.append([nx(it), it in sold, new(it)])
        elif names[0].lower() in files:
            shown += 1
        else:
            missing.append([nx(it), nx(names[0]), it in sold, new(it)])
    keys = {strict_key(m[1]) for m in missing}
    cand = [[nx(f), bool(refs.get(f))] for f in sorted(files) if strict_key(nx(f)) in keys]  # used by any active product
    refused, loads = set(), []
    for r in ctx:
        if r["kind"] != "ie":
            continue
        if "- - Products" in r["v"]:
            loads.append(r["item"][:10])
        for m in re.finditer(r"ImageFileName: (.+?) is not\s+valid", re.sub(r"\s*\n\s*", " ", r["v"])):
            refused.add(nx(m.group(1)))
    if cat_col is not None:
        std = {m[0] for m in missing}
        for it in imgs:
            if nx(it) in std:
                cats[nx((meta.get(it, ["-"] * 9)[cat_col] or "-").strip('[]"').split('","')[0] or "-")] += 1
    return {"active": len(imgs), "shown": shown, "requires_photo": requires, "missing": missing, "no_name": no_name,
            "candidate_files": cand, "refused_names": sorted(refused),
            "loads": {"products": len(loads), "days": len(set(loads))} if loads else {},
            "cats": dict(cats.most_common(3))}


HEADER = {
    "tables_read": {"products": ["item_number", "images_json", "new_item", "category_codes", "deleted"],
                    "product_images": ["product_image_file_name", "product_image_updated_at"],
                    "organizations": ["product_synch_requires_photo"],
                    "orders": ["order_items (item_number only)", "created_at", "is_submitted"],
                    "import_events": ["created_at", "data (image and products blocks, cut at 30,000 characters each)"]},
    "sql": "rules/bc_do_05_pictures.py LIVE_SQL_FILES and LIVE_SQL_CONTEXT, one org per read, 2026-11-03",
    "window": "current products and files; orders in the last 365 days; import logs in the last 45 days",
    "pseudonyms": "Every letter and digit of item numbers and picture names goes through one random substitution, key "
                  "private (evals/extract/px1_fixtures.py); punctuation, hidden characters and extensions are kept; counts are real.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Private raw/live_2026-11-03/pictures/.",
    "as_of": "2026-11-03 (DB clock)",
}


def write(name, d):
    (FX / name).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


org_a = build("155", None, None)  # read 6 at this org did not carry new_item or category codes in fixed columns
write("BC-DO-05-near.json", {
    "header": {**HEADER, "case": "BC-DO-05", "part": "failure", "org": "F20",
               "expected": "ALERT (client): 19 pictures uploaded but not showing, each one character off from the name "
                           "the products file asks for (17 dash for underscore, 1 .png, 1 hidden character); 12 of those "
                           "products sold in 365 days. Never-uploaded names (_Front) kept off the card, in the note.",
               "note": "new_item was not read at this org: every product counts as not new."},
    "org": {"requires_photo": org_a["requires_photo"]}, "active": org_a["active"], "shown": org_a["shown"],
    "missing": org_a["missing"], "no_name": org_a["no_name"], "candidate_files": org_a["candidate_files"],
    "refused_names": org_a["refused_names"], "loads": org_a["loads"]})

org_b = build("120", 6, 3)
write("BC-DO-05-tif.json", {
    "header": {**HEADER, "case": "BC-DO-05", "part": "failure", "org": "F17",
               "expected": "ALERT (client): 1 picture uploaded as .tif for a product whose name the products file reads "
                           "as .jpg; the product sold in 365 days. 22 products whose picture names the import refuses at "
                           "every products load (/ or ( ) in the name) sold nothing and are not new: support note only. "
                           "4,932 never-uploaded names (4,848 in category LTO) are not an import failure: note only."},
    "org": {"requires_photo": org_b["requires_photo"]}, "active": org_b["active"], "shown": org_b["shown"],
    "missing": org_b["missing"], "no_name": org_b["no_name"], "candidate_files": org_b["candidate_files"],
    "refused_names": org_b["refused_names"], "loads": org_b["loads"], "standing_categories": org_b["cats"],
    # A loose match the 2026-11-03 read produced (punctuation dropped): another item's seventh photo. Kept for a trip.
    "loose_example": [nx(LOOSE["item"]), nx(LOOSE["asked"]), nx(LOOSE["have"])]})

# The same read without its one .tif picture: only the refused names are left, on products nobody sold. Derived from
# the real read (one candidate file removed), to show the support-only path.
org_b_ref = json.loads((FX / "BC-DO-05-tif.json").read_text())
org_b_ref["header"] = {**org_b_ref["header"], "part": "counterexample",
                    "derived": "BC-DO-05-tif.json with its one candidate file (the .tif) removed; nothing else changed.",
                    "expected": "ALERT (support only): 22 products whose picture names the import refuses at every "
                                "products load; none sold in 365 days or is new, so nothing reaches the client."}
org_b_ref["candidate_files"] = []
write("BC-DO-05-refused.json", org_b_ref)

# Kylor's report (2026-11-03, the org he set up): Require Photos was on and 43 new products had no picture, so they
# never reached the iPad; he turned the setting off. No read: built from his report, with made-up item numbers.
write("BC-DO-05-hidden.json", {
    "header": {**HEADER, "case": "BC-DO-05", "part": "failure", "org": "constructed",
               "constructed": "From Kylor's report of 2026-11-03 (an onboarding org): Require Photos on, 43 new products "
                              "with no picture named, kept off the iPad. No read; item numbers made up; 500 other products "
                              "with pictures.",
               "expected": "ALERT (client): 43 new products aren't on the reps' iPads; the question offers to untick "
                           "Require Photos."},
    "org": {"requires_photo": True}, "active": 543, "shown": 500,
    "missing": [], "no_name": [[f"NW-{1000 + i}", False, True] for i in range(43)], "candidate_files": [],
    "refused_names": [], "loads": {}})
print("PX1 fixtures written:", {k: (v["active"], v["shown"], len(v["missing"]), len(v["no_name"]), len(v["candidate_files"]),
                                    len(v["refused_names"])) for k, v in (("F20", org_a), ("F17", org_b))})
