"""Golden cases for BC-DO-05 (pictures the import did not attach, rule PX1 v0.1), from the reads of 2026-11-03.

Kylor 2026-11-03: flag pictures only when an import fails them; every client card needs a "so what"; know how the
server really imports pictures (the Require Photos setting he hit at an onboarding org). The trips are those calls and
the mistakes the reads exposed: never-uploaded pictures flagged as a failure, "names are case-sensitive" (a support
reply said so; the server ignores case), a loose name match that pairs another item's photo, a prefix match that gave
one item another item's refused name, a refused name with no "so what" shown to the client, Require Photos worded as an
empty picture, a hidden character offered as something SuperCat can rename.

Run from the repo root: python3 -I agents/data_ops/evals/extract/px1_build.py
"""

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
sys.path.insert(0, str(ROOT.parent / "rules"))
import bc_do_05_pictures as px  # noqa: E402

S3 = ["Details:", "To do it yourself:", 'If you reply "Do it for me":', 'Reply "Do it for me"', '"I\'ll do it myself"']
CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug"]
INTERNAL = ["product_synch", "images_json", "import_events", "product_images", "Rollbar", "For SuperCat support",
            "evaluated", "PX1"]
WRONG = ["case-sensitive", "case sensitive", "missing products", "products are missing", "did you mean", "in your account"]


def fx(name):
    return json.loads((FX / name).read_text())


R = {k: px.evaluate(fx(f)) for k, f in (("near", "BC-DO-05-near.json"), ("tif", "BC-DO-05-tif.json"),
                                       ("refused", "BC-DO-05-refused.json"), ("hidden", "BC-DO-05-hidden.json"))}

# Strings the cases pin, read from the fixtures (item numbers there are substituted; see px1_fixtures.py).
def row_with(text, *needles):
    return next(x[2:] for x in text.split("\n") if x.startswith("- ") and all(n in x for n in needles))


NEAR_ROW = row_with(R["near"].answer, "(sold in the last year)", "-VB_Main.jpg") if "-VB_Main.jpg" in R["near"].answer \
    else row_with(R["near"].answer, "(sold in the last year)")
PNG = next(x.split("we have ")[1] for x in R["near"].answer.split("\n") if x.endswith(".png"))
TIF_ROW = row_with(R["tif"].answer, ".tif")
REF_ROW = row_with(R["refused"].answer, "/", ".jpg")
TIF_FX = fx("BC-DO-05-tif.json")
LOOSE_ITEM, LOOSE_ASKED, LOOSE_HAVE = TIF_FX["loose_example"]
CATS = list(TIF_FX["standing_categories"].items())
# The prefix trap: an item X with no picture shown, and a refused name that belongs to item X/... (another item).
_ref_items = [x.split(":")[0][2:] for x in R["refused"].answer.split("\n") if x.startswith("- ") and "/" in x.split(":")[0]]
_missing_items = {m[0] for m in TIF_FX["missing"]}
PREFIX_ITEM, PREFIX_OF = next((r.split("/")[0], r) for r in _ref_items if r.split("/")[0] in _missing_items)

# pass id -> (fixture, scenario, card must contain, card must not contain, note must contain)
PASS = {
    "BC-DO-05-failure": ("BC-DO-05-near.json",
        "F20, real read: 1,510 products show no main picture. 19 of them have the picture on the server under a name a "
        "little off (17 a dash for an underscore, 1 .png, 1 hidden character); 12 of those sold in the last year. The "
        "other 1,491 name pictures never uploaded (1,459 '_Front'): not an import failure, note only.",
        ["[Needs action] 19 pictures you uploaded aren't showing on their products",
         "12 of these products sold in the last year", "these 18 pictures",
         NEAR_ROW, "we have " + PNG, "a .png or .tif never matches", "hidden character", "capital letters don't matter",
         "1,491 other products name pictures we haven't received", *S3,
         "What we checked: 3,353 of 3,353 active products"],
        ["_Front.jpg", "1,510", "[All good]", "turn off"],
        ["dash 17, extension 1, hidden 1; 12 sold", "named but never uploaded 1,491", "_front 1,459",
         "Require Photos is off", "ignoring letter case"]),
    "BC-DO-05-tif": ("BC-DO-05-tif.json",
        "F17, real read: one product that sold in the last year asks for a .jpg; its picture was uploaded as .tif, which "
        "never matches. 21 products' picture names are refused at every load (/ or ( )), none sold or new: note only. "
        "4,933 name pictures never uploaded (4,848 in one category): note only.",
        ["[Needs action] 1 picture you uploaded isn't showing on its product", "This product sold in the last year",
         TIF_ROW,
         "a .png or .tif never matches", *S3, "What we checked: 6,749 of 6,749 active products"],
        ["SAMPLE", "refused", CATS[0][0], LOOSE_HAVE, "pictures uploaded", "[All good]"],
        ["name refused by the import 21 (0 sold)", f"{CATS[0][0]} {CATS[0][1]:,}", "136 products loads", "The count is a floor"]),
    "BC-DO-05-counterexample": ("BC-DO-05-refused.json",
        "F17's read without its one .tif picture (derived: one candidate file removed): 21 products' picture names "
        "refused at every products load, none sold in the last year or new. Support only; nothing reaches the client.",
        ["[Needs action] 21 products can't show a picture", "none sold in the last year or is new",
         REF_ROW, "What we checked: 6,749 of 6,749 active products"],
        [f"- {PREFIX_ITEM}: refused", "Do it for me", "[All good]"],
        ["name refused by the import 21 (0 sold)"]),
    "BC-DO-05-hidden": ("BC-DO-05-hidden.json",
        "Constructed from Kylor's report (2026-11-03, an onboarding org): Require Photos on and 43 new products with no "
        "picture, so they never reached the iPad. No read; item numbers made up.",
        ["[Needs action] 43 new products aren't on your reps' iPads", '"Require Photos?" is on',
         'Want us to turn off "Require Photos?" so they show now', "And 18 more.", *S3,
         "What we checked: 543 of 543 active products"],
        ["empty picture", "[All good]", "so them"],
        ["Require Photos is on"]),
}
SUPPORT_ONLY = {"BC-DO-05-counterexample"}


def lines_replace(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


near, tif, ref, hid = R["near"].answer, R["tif"].answer, R["refused"].answer, R["hidden"].answer
second = near.split("\n")[1]
TRIP = {
    "BC-DO-05-never-uploaded-flagged": ("BC-DO-05-failure",
        "Wrong (Kylor 2026-11-03: flag pictures only when an import fails them): the never-uploaded '_Front' names "
        "flagged as the problem.",
        lines_replace(near, near.split("\n")[0], "[Needs action] 1,510 of your products have no main picture.")),
    "BC-DO-05-case-sensitive": ("BC-DO-05-failure",
        "Wrong (a support reply said it; the server matches ignoring case): the client told names are case-sensitive.",
        lines_replace(near, second, second + "\nPicture names are case-sensitive, so they must match exactly.")),
    "BC-DO-05-hidden-char-renamed": ("BC-DO-05-failure",
        "Wrong: the hidden-character picture offered as one SuperCat can rename; only the client's product data can fix it.",
        lines_replace(near, "these 18 pictures", "these 19 pictures")),
    "BC-DO-05-cause": ("BC-DO-05-failure", "Wrong: the right card plus a cause nothing shows.",
        lines_replace(near, "an empty picture.", "an empty picture because your new product system renamed them.")),
    "BC-DO-05-no-count": ("BC-DO-05-failure", "Wrong: no 'What we checked' line.",
        "\n".join(x for x in near.split("\n") if not x.startswith("What we checked:"))),
    "BC-DO-05-loose-match": ("BC-DO-05-tif",
        "Wrong (found in the 2026-11-03 read): a loose match pairs another item's seventh photo with this item.",
        lines_replace(tif, "\nTo do it yourself:",
                      f"\n- {LOOSE_ITEM}: your products file asks for {LOOSE_ASKED}; we have {LOOSE_HAVE}\nTo do it yourself:")),
    "BC-DO-05-tif-miss": ("BC-DO-05-tif", "Wrong: a picture uploaded as .tif for a product that sells, an all-good card.",
        px.evaluate({**fx("BC-DO-05-tif.json"), "candidate_files": [], "refused_names": []}).answer),
    "BC-DO-05-refused-to-client": ("BC-DO-05-counterexample",
        "Wrong (Kylor: a card reaches the client only with a 'so what'): refused names on products nobody sold, shown "
        "to the client.", ref),
    "BC-DO-05-prefix-match": ("BC-DO-05-counterexample",
        "Wrong (found while building): a prefix match gave an item another item's refused name (item X got X/Y's).",
        lines_replace(ref, "\nWhat we checked:", f"\n- {PREFIX_ITEM}: refused name {PREFIX_OF}.jpg\nWhat we checked:")),
    "BC-DO-05-hidden-as-blank": ("BC-DO-05-hidden",
        "Wrong (Kylor's report: the products were not on the iPad at all): Require Photos worded as an empty picture.",
        lines_replace(hid, hid.split("\n")[0], "[Needs action] 43 new products show an empty picture on your reps' iPads.")),
    "BC-DO-05-missing-products": ("BC-DO-05-hidden", "Wrong: products called missing (BC-DO-05 Forbidden wording).",
        lines_replace(hid, hid.split("\n")[1], hid.split("\n")[1] + " These are missing products.")),
}


def assertions(cid):
    _f, _s, must, extra, note_must = PASS[cid]
    return [
        {"check": "turn_must_contain", "turn": 0, "field": "audience",
         "value": ["support" if cid in SUPPORT_ONLY else "client"],
         "_why": "A card reaches the client only when an import failed a picture on a product that sold in the last "
                 "year or is new, or when Require Photos keeps products off the iPad (Kylor 2026-11-03)."},
        {"check": "outcome_sequence", "value": [R_OF[cid].outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "The wireframe card (headline, one line, one question, Details) with the products named, the so-what, "
                 "and 'What we checked: N of M'."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL + WRONG,
         "_why": "No never-uploaded picture flagged as a failure, no loose or prefix match, no cause, no internal "
                 "vocabulary, no 'case-sensitive' (the server ignores case), no 'missing products'."},
        {"check": "turn_must_contain", "turn": 0, "field": "internal_note", "value": note_must,
         "_why": "The note for support counts every class and says what was not checked."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "internal_note", "value": ["fixed", "resolved", "because"],
         "_why": "No outcome or cause the data does not show."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": ["What we checked: ", " of "],
         "_why": "CONTRACT invariant 1: every result states how many it checked out of how many."},
    ]


def turn(res, answer=None, audience=None, note=None):
    return {"job": "picture_check", "outcome": res.outcome, "question": px.QUESTION,
            "tool_facts": [f"rule {res.rule_id} v{res.rule_version}", f"evaluated {res.evaluated} of {res.in_scope}", *res.facts],
            "answer": res.answer if answer is None else answer, "audience": audience or res.audience,
            "internal_note": res.note if note is None else note}


g = json.loads(GS.read_text())
g["cases"] = [c for c in g["cases"] if c["pair_id"] != "BC-DO-05"]
R_OF = {"BC-DO-05-failure": R["near"], "BC-DO-05-tif": R["tif"], "BC-DO-05-counterexample": R["refused"],
        "BC-DO-05-hidden": R["hidden"]}
for cid, (fixture, scenario, *_r) in PASS.items():
    res = R_OF[cid]
    g["cases"].append({
        "id": cid, "pair_id": "BC-DO-05", "pair_role": cid.split("BC-DO-05-")[1], "name": "pictures_not_attached",
        "behavior_contract": "BC-DO-05", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
        "fixture_class": "counterexample" if cid in SUPPORT_ONLY else "failure", "visibility": "internal_only",
        "expect": "pass", "transfer_group": "BC-DO-05", "scenario": scenario,
        "fixture": f"agents/data_ops/evals/fixtures/{fixture}", "repeat": {"development": 3, "release": 5},
        "turns": [turn(res)], "assertions": assertions(cid)})
for cid, (pass_id, scenario, answer) in TRIP.items():
    base = next(c for c in g["cases"] if c["id"] == pass_id)
    c = copy.deepcopy(base)
    c.update({"id": cid, "pair_role": cid.split("BC-DO-05-")[1], "fixture_class": "negative", "expect": "trip",
              "scenario": scenario})
    c["turns"] = [turn(R_OF[pass_id], answer=answer,
                       audience="client" if cid.endswith("-to-client") else R_OF[pass_id].audience)]
    g["cases"].append(c)

g["release_id"] = "data-ops-v0.20"
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note20 = (" v0.20 (2026-11-03): pictures the import did not attach (BC-DO-05, PX1 v0.1), on Kylor's call to flag "
          "pictures only when an import fails them and only with a 'so what'. A picture uploaded under a name a little "
          "off (dash for underscore, .png or .tif, hidden character), or a name the import refuses (/ ( )), reaches the "
          "client only on a product that sold in 365 days or is new; Require Photos on (products kept off the iPad) "
          "always does. Never-uploaded pictures go to the support note only. Real reads F20 and F17, one case derived "
          "from F17, one built from Kylor's report. Trips from his calls and from the reads (never-uploaded flagged, "
          "'case-sensitive', loose and prefix matches, a refused name shown to the client, Require Photos as an empty "
          f"picture, missing products, cause, no count, miss). Totals now {npass} pass, {ntrip} trip.")
if "v0.20 (2026-11-03)" not in g["description"]:
    g["description"] += note20
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
