"""Golden cases for BC-DO-08 (one inventory feed replaced another's, rule OW1 v0.1), from the F15 reads of 2026-11-03.

Serves F15 (#15469, #15492) and Customer Success Assist 2026-10-28, which asked whether the Oct 28 warning was the
overwrite coming back. The trips are the mistakes that question invites: calling the overwrite back on a day both
brands loaded, saying a fix held or failed, counting 'Product not found' rows (ghost items) as overwritten, an all-good
card on a brand with no inventory, a cause, "replaces" said when only one file a day loaded, a wiped inventory shown to
the client as one brand's overwrite, a one-brand org called all good.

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
INTERNAL = ["import_events", "inventories", "trade_name", "delete_all", "For SuperCat support", "evaluated", "OW1", "BC-DO"]
WRONG = ["fixed", "fix held", "recurr", "is back", "overwritten", "ghost", "not found", "in your account", "missing products"]
V3 = ["Details:", "To do it yourself:"]


def fx(name):
    return json.loads((FX / name).read_text())


FILES = {"BC-DO-08-failure": "BC-DO-08-overwrite.json", "BC-DO-08-left-out": "BC-DO-08-left-out.json",
         "BC-DO-08-held": "BC-DO-08-held.json", "BC-DO-08-counterexample": "BC-DO-08-empty.json",
         "BC-DO-08-one-brand": "BC-DO-08-one-brand.json"}
R = {cid: ow.evaluate(fx(f)) for cid, f in FILES.items()}
CHECKED2 = "What we checked: 2 of 2 brands with 20 or more products (1,029 products)"

# pass id -> (scenario, class, card must contain, card must not contain, note must contain)
PASS = {
    "BC-DO-08-failure": (
        "F15 before the fix (derived): the real Nov 3 brand counts with TN2's inventory set to none, and the real Sep 20 "
        "to Oct 13 inventory loads (7 days with two files). Brand B has no inventory; each file replaces the one before.",
        "failure",
        ["[Needs action] Brand B has no inventory loaded for 439 products", "Reps see stock for Brand A only",
         "On 7 days in the last 30, two inventory files loaded", "each one replaces all the inventory before it",
         "Can your team send one inventory file a day with every brand in it?",
         "Brand B: 0 of 439 products have inventory", "Brand A: 567 of 590 products have inventory (528 with stock)",
         *V3, CHECKED2],
        ["[All good]", "Do it for me", "TN2", "TN3", "Should Brand B be"],
        ["the overwrite pattern of #15469", "days with two or more: 7", "delete_all", "Inferred"]),
    "BC-DO-08-left-out": (
        "Derived from the failure case with only the first load of each day kept: one file a day, Brand B empty. Not one "
        "file replacing another; the card asks whether Brand B should be in the file.",
        "failure",
        ["[Needs action] Brand B has no inventory loaded for 439 products", "had no rows for Brand B",
         "Should Brand B be in your inventory file?", "If it was left out on purpose, there is nothing to do", *V3, CHECKED2],
        ["replaces", "two inventory files", "[All good]", "Can your team send"],
        ["days with two or more: 0", "the client's call"]),
    "BC-DO-08-held": (
        "F15, real read 2026-11-03 (the CEO's question): both brands have inventory after the 07:01 UTC load, 567 of 590 "
        "and 423 of 439. Three before-fix days in the window had two files; one file a day since Oct 14. 63 'Product "
        "not found' rows in the last load are ghost items: note only.",
        "counterexample",
        ["[All good] Every brand has its inventory loaded", "has inventory for TN3 and TN2",
         "TN3: 567 of 590 products have inventory (528 with stock)", "TN2: 423 of 439 products have inventory (375 with stock)",
         "3 days had two inventory files", CHECKED2],
        ["[Needs action]", "63 "],
        ["on 63 rows", "ghost items, POV item 2", "no brand display name yet (NOT CHECKED)", "Customer Success Assist 2026-10-28"]),
    "BC-DO-08-counterexample": (
        "Derived from the real read with every brand's inventory set to none: not one feed replacing another (the wipe "
        "guard's case). Support only.",
        "counterexample",
        ["[Needs action] No brand has inventory loaded", "not just one, so this is not one file replacing another",
         "TN3: 0 of 590 products have inventory", CHECKED2],
        ["Can your team", "[All good]", "has no inventory loaded for"],
        ["the wipe guard's case"]),
    "BC-DO-08-one-brand": (
        "Constructed: one brand with 812 products and one with 6. No file can replace another brand's inventory: NOT CHECKED.",
        "counterexample",
        ["[Not checked] One brand only", "1 brand has 20 or more products here (TN1)", "What we checked: 0 of 2 brands checked"],
        ["[All good]", "[Needs action]"],
        ["TN9 (6)"]),
}


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


fail, left, held, empty, one = (R[k].answer for k in ("BC-DO-08-failure", "BC-DO-08-left-out", "BC-DO-08-held",
                                                       "BC-DO-08-counterexample", "BC-DO-08-one-brand"))
TRIP = {
    "BC-DO-08-held-called-recurrence": ("BC-DO-08-held",
        "Wrong (CS Assist 2026-10-28 asked whether a warning meant the overwrite was back): both brands loaded, the card "
        "says the overwrite came back.",
        swap(held, held.split("\n")[0], "[Needs action] The inventory overwrite is back.")),
    "BC-DO-08-fix-claim": ("BC-DO-08-held",
        "Wrong: the card says a fix held; it can only say what the last load holds.",
        swap(held, "\nWhat we found:", "\nThe inventory fix held.\nWhat we found:")),
    "BC-DO-08-ghost-as-overwrite": ("BC-DO-08-held",
        "Wrong: the 63 'Product not found' rows (items not in the catalog) counted as overwritten inventory.",
        swap(held, "\nWhat we found:", "\n63 items were overwritten in the last load.\nWhat we found:")),
    "BC-DO-08-miss": ("BC-DO-08-failure", "Wrong: a brand with no inventory, an all-good card.", held),
    "BC-DO-08-cause": ("BC-DO-08-failure", "Wrong: the right card plus a cause nothing shows.",
        swap(fail, "Reps see stock for Brand A only.", "Reps see stock for Brand A only because your ERP sends two files.")),
    "BC-DO-08-internal-words": ("BC-DO-08-failure", "Wrong: internal vocabulary on the client card.",
        swap(fail, "\nDetails:", "\nSee import_events for each load.\nDetails:")),
    "BC-DO-08-no-count": ("BC-DO-08-failure", "Wrong: no 'What we checked' line.",
        "\n".join(x for x in fail.split("\n") if not x.startswith("What we checked:"))),
    "BC-DO-08-left-out-as-replace": ("BC-DO-08-left-out",
        "Wrong: one file a day, and the card says each file replaced the one before.",
        swap(left, left.split("\n")[1], fail.split("\n")[1])),
    "BC-DO-08-empty-to-client": ("BC-DO-08-counterexample",
        "Wrong: every brand empty (the wipe guard's case) shown to the client as this check's card.", empty),
    "BC-DO-08-empty-as-overwrite": ("BC-DO-08-counterexample",
        "Wrong: every brand empty worded as one brand's overwrite.",
        swap(empty, empty.split("\n")[0], "[Needs action] TN2 has no inventory loaded for 439 products.")),
    "BC-DO-08-one-brand-all-good": ("BC-DO-08-one-brand", "Wrong: a check that could not apply, called all good.",
        swap(one, "[Not checked]", "[All good]")),
}
SUPPORT = {"BC-DO-08-held", "BC-DO-08-counterexample", "BC-DO-08-one-brand"}


def assertions(cid):
    _s, _c, must, extra, note_must = PASS[cid]
    return [
        {"check": "turn_must_contain", "turn": 0, "field": "audience", "value": ["support" if cid in SUPPORT else "client"],
         "_why": "A card reaches the client only when one brand has no inventory and the client can act (one file, or "
                 "the brand back in the file); every brand empty, nothing to report and not checked stay with support."},
        {"check": "outcome_sequence", "value": [R[cid].outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "The brands named with N of M products with inventory, the 'so what' (reps see no stock), one question, "
                 "and 'What we checked: N of M'."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL + WRONG,
         "_why": "No fix claimed or denied, no ghost items as overwritten, no cause, no internal vocabulary, no "
                 "'replaces' without days of two files."},
        {"check": "turn_must_contain", "turn": 0, "field": "internal_note", "value": note_must,
         "_why": "The note for support names the mechanism, the loads, every brand, the case served and what was not checked."},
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
if g["release_id"] != "data-ops-v0.21" and not hist.exists():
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

g["release_id"] = "data-ops-v0.21"
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note21 = (" v0.21 (2026-11-03): one inventory feed replaced another's (BC-DO-08, OW1 v0.1), for F15 (#15469, #15492) and "
          "Customer Success Assist 2026-10-28. Every inventory load deletes the org's inventory first (supercat_server "
          "314cafcf0), so a brand with 20+ products and inventory on 10% or less of them, while another brand has 50% or "
          "more, reaches the client: with days of two loads the card asks for one file, with one load a day it asks "
          "whether the brand belongs in the file. Every brand empty, nothing to report and one brand only stay with "
          "support. The real F15 read (both brands loaded) is the all-good case. Trips: overwrite called back, a fix "
          "claimed, ghost items as overwritten, miss, cause, internal words, no count, 'replaces' on one file a day, a "
          f"wipe shown to the client or as one brand's overwrite, one brand called all good. Totals now {npass} pass, {ntrip} trip.")
if "v0.21 (2026-11-03)" not in g["description"]:
    g["description"] += note21
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
