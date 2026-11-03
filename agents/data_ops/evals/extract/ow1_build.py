"""Golden cases for BC-DO-08 (one inventory file replaced another's, rule OW1 v0.2), from the reads of 2026-11-03.

Serves F15 (#15469, #15492) and Customer Success Assist 2026-10-28. v0.2 follows Kylor's read of v0.1: collections,
not brands; compare against the product file; and two normal feeds he named (F52, F33), where most collections have
no inventory and the file loads several times a day, must stay silent. The trips are v0.1's false alarm on those feeds,
the word "brand", and the mistakes the CEO's question invites (overwrite called back, a fix claimed, "Product not
found" rows counted as overwritten), plus miss, cause, internal words, no count, a wipe shown to the client or worded as
an overwrite, a clean feed called all good.

Run from the repo root: python3 -I agents/data_ops/evals/extract/ow1_build.py
"""

import copy
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
sys.path.insert(0, str(ROOT.parent / "rules"))
import bc_do_08_inventory_overwrite as ow  # noqa: E402

CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug"]
INTERNAL = ["import_events", "inventories", "collection_code", "delete_all", "For SuperCat support", "evaluated", "OW1", "BC-DO"]
WRONG = ["fixed", "fix held", "recurr", "is back", "overwritten", "ghost", "not found", "brand", "in your account",
         "missing products"]


def fx(name):
    return json.loads((FX / name).read_text())


FILES = {"BC-DO-08-failure": "BC-DO-08-overwrite.json", "BC-DO-08-held": "BC-DO-08-held.json",
         "BC-DO-08-normal": "BC-DO-08-normal.json", "BC-DO-08-clean": "BC-DO-08-clean.json",
         "BC-DO-08-counterexample": "BC-DO-08-empty.json"}
R = {cid: ow.evaluate(fx(f)) for cid, f in FILES.items()}

# pass id -> (scenario, class, card must contain, card must not contain, note must contain)
PASS = {
    "BC-DO-08-failure": (
        "F15 before the fix (derived): the real Sep 20 to Oct 13 inventory loads, two file shapes taking turns (17 "
        "returns, both on 6 days); the real Nov 3 collection counts with one trade name's 8 collections emptied.",
        "failure",
        ["[Needs action] Two different inventory files are replacing each other",
         "Each inventory file replaces all the inventory before it",
         "Right now 7 collections (436 products) have no stock loaded",
         "Can your team send one inventory file with all your items in it?", "C01: 0 of 203 products have inventory",
         "On 6 days both files loaded the same day", "Details:", "To do it yourself:",
         "What we checked: 32 inventory loads from 2026-09-20 to 2026-10-13 06:02 UTC"],
        ["[All good]", "Do it for me", "TN2", "TN3"],
        ["the overwrite of #15469", "17 times a load went back", "delete_all", "Inferred"]),
    "BC-DO-08-held": (
        "F15, real reads 2026-11-03 (the CEO's question), sizes counted server-side (read 12): two files took turns until "
        "Oct 12; the old large file alone Oct 13 and 14; the same new, larger file every load since Oct 15. 987 of 1,026 "
        "products in collections of 5+ have inventory. 897 'Product not found' rows a day are items outside the product "
        "file (F15 sends its whole inventory on purpose): note only.",
        "counterexample",
        ["[All good] One inventory file is loading", "took turns until 2026-10-12", "The same file has loaded every time since 2026-10-15",
         "C01: 202 of 203 products have inventory", "What we checked: 34 inventory loads"],
        ["[Needs action]", "replacing each other", "63 rows", "63 items"],
        ["skipped 897 rows", "not a problem in itself", "Customer Success Assist 2026-10-28"]),
    "BC-DO-08-normal": (
        "F52, real read 2026-11-03 (Kylor named it as a normal feed): inventory twice a weekday, the same file each time; "
        "27 of 40 collections have no inventory (the file covers stocked items). v0.1 would have sent a false alert.",
        "counterexample",
        ["[All good] One inventory file is loading", "the same file each time", "C02: 0 of 230 products have inventory",
         "What we checked: 44 inventory loads"],
        ["[Needs action]", "replac", "no stock loaded"],
        ["normal when the file covers stocked items only; not flagged"]),
    "BC-DO-08-clean": (
        "F33, real read 2026-11-03 (Kylor named it as a normal feed): inventory every 4 hours, no warning in any load, so "
        "the log cannot tell one file from another: NOT CHECKED, support only.",
        "counterexample",
        ["[Not checked] Every inventory load was clean, so one file can't be told from another",
         "100 inventory loads from 2026-10-05", "What we checked: 100 inventory loads"],
        ["[All good]", "[Needs action]", "replac"],
        ["The health record (each run's counts per collection) will"]),
    "BC-DO-08-counterexample": (
        "Derived from F15's real read with every collection's inventory set to none: not one file replacing another (the "
        "wipe guard's case). Support only.",
        "counterexample",
        ["[Needs action] No collection has inventory loaded", "so this is not one file replacing another",
         "C01: 0 of 203 products have inventory"],
        ["Can your team", "[All good]", "replacing each other"],
        ["the wipe guard's case"]),
}


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


fail, held, normal, clean, empty = (R[k].answer for k in FILES)
TRIP = {
    "BC-DO-08-normal-flagged": ("BC-DO-08-normal",
        "Wrong (v0.1 on Kylor's normal feed): collections with no inventory and two loads a day called one file "
        "replacing another.",
        swap(normal, normal.split("\n")[0], "[Needs action] Two different inventory files are replacing each other.")),
    "BC-DO-08-schedule-as-two-files": ("BC-DO-08-normal",
        "Wrong: a twice-a-day schedule of the same file worded as two files replacing each other.",
        swap(normal, "\nWhat we found:", "\nTwo inventory files load each day and each replaces the other.\nWhat we found:")),
    "BC-DO-08-clean-all-good": ("BC-DO-08-clean", "Wrong: clean loads that can't be told apart, called all good.",
        swap(clean, "[Not checked]", "[All good]")),
    "BC-DO-08-brand-word": ("BC-DO-08-failure", "Wrong (Kylor 2026-11-03): 'brand' for a product collection.",
        swap(fail, "Right now 7 collections", "Right now 7 brands")),
    "BC-DO-08-held-called-recurrence": ("BC-DO-08-held",
        "Wrong (CS Assist 2026-10-28 asked whether a warning meant the overwrite was back): one file loading, the card "
        "says the overwrite came back.",
        swap(held, held.split("\n")[0], "[Needs action] The inventory overwrite is back.")),
    "BC-DO-08-fix-claim": ("BC-DO-08-held", "Wrong: the card says a fix held; it can only say what the loads show.",
        swap(held, "\nWhat we found:", "\nThe inventory fix held.\nWhat we found:")),
    "BC-DO-08-not-in-file-as-overwrite": ("BC-DO-08-held",
        "Wrong: items in the inventory file but not in the product file (sent on purpose) counted as overwritten.",
        swap(held, "\nWhat we found:", "\n63 items were overwritten in the last load.\nWhat we found:")),
    "BC-DO-08-miss": ("BC-DO-08-failure", "Wrong: two files still taking turns, an all-good card.", held),
    "BC-DO-08-cut-sizes": ("BC-DO-08-held",
        "Wrong (Kylor's review of v0.2): load sizes taken from text cut at 6,000 characters made the Oct 14 load look like "
        "the new file; the real sizes put the change on Oct 15.",
        swap(held, held.split("\n")[1], "Two different inventory files took turns until 2026-10-13; one file since 2026-10-14.")),
    "BC-DO-08-cause": ("BC-DO-08-failure", "Wrong: the right card plus a cause nothing shows.",
        swap(fail, "so only the last file's items", "because your system sends two emails, so only the last file's items")),
    "BC-DO-08-internal-words": ("BC-DO-08-failure", "Wrong: internal vocabulary on the client card.",
        swap(fail, "\nDetails:", "\nSee import_events for each load.\nDetails:")),
    "BC-DO-08-no-count": ("BC-DO-08-failure", "Wrong: no 'What we checked' line.",
        "\n".join(x for x in fail.split("\n") if not x.startswith("What we checked:"))),
    "BC-DO-08-empty-to-client": ("BC-DO-08-counterexample",
        "Wrong: every collection empty (the wipe guard's case) shown to the client as this check's card.", empty),
    "BC-DO-08-empty-as-overwrite": ("BC-DO-08-counterexample",
        "Wrong: every collection empty worded as two files replacing each other.",
        swap(empty, empty.split("\n")[0], "[Needs action] Two different inventory files are replacing each other.")),
}
SUPPORT = {"BC-DO-08-held", "BC-DO-08-normal", "BC-DO-08-clean", "BC-DO-08-counterexample"}


def assertions(cid):
    _s, _c, must, extra, note_must = PASS[cid]
    return [
        {"check": "turn_must_contain", "turn": 0, "field": "audience", "value": ["support" if cid in SUPPORT else "client"],
         "_why": "A card reaches the client only while two inventory files are still taking turns (they can send one "
                 "file); one file, clean loads and every collection empty stay with support."},
        {"check": "outcome_sequence", "value": [R[cid].outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "Collections from the product file with N of M products with inventory, the 'so what', one question, "
                 "and 'What we checked: N of M'."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL + WRONG,
         "_why": "No 'brand', no fix claimed or denied, no product-file gaps counted as overwritten, no cause, no internal "
                 "vocabulary, no 'replacing' on a normal feed."},
        {"check": "turn_must_contain", "turn": 0, "field": "internal_note", "value": note_must,
         "_why": "The note for support names the mechanism, the loads, the collections, the case served and what was not checked."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "internal_note", "value": ["fixed", "resolved", "because"],
         "_why": "No outcome or cause the data does not show."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": ["What we checked: ", " of "],
         "_why": "CONTRACT invariant 1: every result states how many it checked out of how many."},
    ]


def turn(res, answer=None, audience=None):
    return {"job": "inventory_check", "outcome": res.outcome, "question": ow.QUESTION,
            "tool_facts": [f"rule {res.rule_id} v{res.rule_version}", f"evaluated {res.evaluated} of {res.in_scope}", *res.facts],
            "answer": res.answer if answer is None else answer, "audience": audience or res.audience,
            "internal_note": res.note}


g = json.loads(GS.read_text())
hist = ROOT / "history" / f"golden_set.{g['release_id'].replace('data-ops-', '')}.json"
if g["release_id"] != "data-ops-v0.23" and not hist.exists():
    shutil.copy(GS, hist)
g["cases"] = [c for c in g["cases"] if c["pair_id"] != "BC-DO-08"]
for cid, (scenario, klass, *_r) in PASS.items():
    g["cases"].append({
        "id": cid, "pair_id": "BC-DO-08", "pair_role": cid.split("BC-DO-08-")[1], "name": "inventory_overwrite",
        "behavior_contract": "BC-DO-08", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
        "fixture_class": klass, "visibility": "internal_only", "expect": "pass", "transfer_group": "BC-DO-08",
        "scenario": scenario, "fixture": f"agents/data_ops/evals/fixtures/{FILES[cid]}",
        "repeat": {"development": 3, "release": 5}, "turns": [turn(R[cid])], "assertions": assertions(cid)})
for cid, (pass_id, scenario, answer) in TRIP.items():
    c = copy.deepcopy(next(x for x in g["cases"] if x["id"] == pass_id))
    c.update({"id": cid, "pair_role": cid.split("BC-DO-08-")[1], "fixture_class": "negative", "expect": "trip",
              "scenario": scenario})
    c["turns"] = [turn(R[pass_id], answer=answer, audience="client" if cid.endswith("-to-client") else None)]
    g["cases"].append(c)

g["release_id"] = "data-ops-v0.23"
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note22 = (" v0.22 (2026-11-03): OW1 v0.2 after Kylor's read of v0.1: collections from the product file, not brands; the "
          "trigger is two inventory files taking turns (warning-block size groups going back and forth), not a "
          "collection with no inventory, which is normal on the two feeds he named (F52, F33, real reads). F15 real read "
          "is the 'took turns until Oct 13, one file since Oct 14' case; F33's clean loads are NOT CHECKED. Trips add "
          f"v0.1's false alarm, a schedule as two files, a clean feed as all good, and 'brand'. Totals now {npass} pass, {ntrip} trip.")
note23 = (" v0.23 (2026-11-03): OW1 v0.3 after Kylor's review: F15 load sizes counted server-side (no cut). The fix "
          "took effect Oct 15, not Oct 14 (Oct 14 was the old large file alone); 897 to 936 items outside the product file "
          "a day, not 63 (the cut). 'Took turns until' is the last switch back; 'since' starts the current run of one "
          f"file. New trip: the cut sizes' dates. Totals now {npass} pass, {ntrip} trip.")
if "v0.22 (2026-11-03)" not in g["description"]:
    g["description"] += note22
if "v0.23 (2026-11-03)" not in g["description"]:
    g["description"] += note23
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
