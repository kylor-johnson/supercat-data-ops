"""The graded rerun, after Stop 2: LOCKED 44 (class 44) and the three card defects (class N), in the golden set.

Rerun-safe: it starts from evals/history/golden_set.v0.47.json and REGROUND_CHANGES.md as committed at the branch
point (e320ae645, after the rebase onto LOCKED 44's main), so running it twice gives the same files.

1. Pass cases whose rule output changed take the new output, logged before and after: class 44 for the confirm-once
   cases (inventory lines outside eCat quiet for every client, L6 included), N for the customers case (singular).
   Assertions that held the old behaviour are replaced by ones that hold the new; each old answer becomes a wrong
   answer that must trip.
2. Three new pass cases, one per card defect, each with a wrong answer that keeps the old wording:
   - BC-DO-06-unlisted-restorable: 3 orders not saved, 2 restorable, no per-order rows (L6's rerun shape);
   - BC-DO-11-one-unnamed: one refused customer with no name (L6's shape);
   - CO-one-related-line: one related-item line in a client's products file (L1's shape).

    python3 -I agents/data_ops/evals/extract/rerun_build2.py      # from the repo root
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb  # noqa: E402
import run_rules  # noqa: E402
import common  # noqa: E402
import load_ledger  # noqa: E402

HIST = D / "evals" / "history" / "golden_set.v0.47.json"
BASE = "e320ae645"
F = ("outcome", "answer", "audience", "internal_note", "run_record_line")


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


if not HIST.exists():
    HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
g = json.loads(HIST.read_text(encoding="utf-8"))
assert g["release_id"] == "data-ops-v0.47", g["release_id"]
rb.CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log: list = []
new: list = []


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(rb.REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def holds(a: dict, t: dict) -> bool:
    v, txt = a.get("value"), t.get(a.get("field") or "", "") or ""
    if a["check"] == "turn_must_contain":
        return all(x in txt for x in v)
    if a["check"] == "turn_must_not_contain":
        return not any(x in txt for x in v)
    if a["check"] == "outcome_sequence":
        return v == [t["outcome"]]
    return True


Q44 = "expected for this client without a mark"
WHY44 = "LOCKED 44: inventory lines outside eCat are quiet for every client, L6 included; the count stays on the run record and in the support note."


def trip_of(src: dict, old_turn: dict, wid: str, scenario: str, assertions: list) -> dict:
    w = copy.deepcopy(src)
    w.update({"id": wid, "name": wid.lower().replace("-", "_"), "pair_id": src.get("pair_id") or src["id"],
              "pair_role": "false", "expect": "trip", "fixture_class": "negative", "rule_pair": None,
              "scenario": scenario, "turns": [old_turn], "assertions": assertions})
    return w


# 1. pass cases whose rule output changed
for cid, c in cases.items():
    if c["expect"] != "pass" or run_rules.rule_key(c) not in run_rules.RULES:
        continue
    res = run_case(c)
    t = c["turns"][0]
    out = {"outcome": res.outcome, "answer": res.answer, "audience": res.audience, "internal_note": res.note or "",
           "run_record_line": res.record_line}
    old_cand = json.loads(git_show(f"evals/rules_run/candidates/{cid}.json"))["turns"][0]
    changed = [f for f in F if (old_cand.get(f) or "") != (out[f] or "")]
    if not changed:
        continue
    before = copy.deepcopy(c)
    old_turn = copy.deepcopy(t)
    for f in changed:
        if f in t or out[f]:
            t[f] = out[f]
    cls = "44" if cid.startswith("CO-") else "N"
    dropped = [a for a in c["assertions"] if not holds(a, t)]
    c["assertions"] = [a for a in c["assertions"] if holds(a, t)]
    if cls == "44" and "Inventory" in (t.get("internal_note", "") + t.get("run_record_line", "")):
        where = "internal_note" if Q44 in t.get("internal_note", "") else "run_record_line"
        c["assertions"].append(rb.has(where, [Q44], WHY44))
        if t["audience"] == "client":
            c["assertions"].append(rb.hasnt("answer", ["Your inventory file", "your inventory file",
                                                      "Inventory's confirm-once question"], WHY44))
        else:
            c["assertions"] += [rb.outcome(t["outcome"]), rb.has("audience", [t["audience"]], WHY44)]
    rb.log_fields(log, cls, before, c)
    if dropped and cls == "44":  # the old answer still trips on the new assertions
        new_asserts = [a for a in c["assertions"] if not holds(a, old_turn)]
        if new_asserts:
            new.append(trip_of(c, old_turn, f"{cid}-old-inventory-question",
                               "Wrong answer: the answer before LOCKED 44, asking about inventory lines outside eCat.",
                               new_asserts))


# 2. three new pass cases, each with its wrong answer
def mk(cid, pair, fixture, key, q, assertions, contract, scenario, old_from: str, old_to: str):
    r = common.finish(run_rules.RULES[key].evaluate(run_rules.with_context(common.load_fixture(rb.REPO / fixture), key)),
                      key)
    t = rb.turn(r, q, f"fixture {Path(fixture).name}")
    c = rb.case(cid, pair, "failure", "pass", scenario, fixture, t, assertions, rule=key)
    c["behavior_contract"] = contract
    for a in assertions:
        assert holds(a, t), (cid, a, t["answer"][:300])
    w = copy.deepcopy(t)
    assert old_to in w["answer"], (cid, old_to)
    w["answer"] = w["answer"].replace(old_to, old_from)
    trip = trip_of(c, w, cid + "-old-wording", "Wrong answer: the card's wording before the rerun fix.",
                   [a for a in assertions if not holds(a, w)])
    assert trip["assertions"], cid
    new.extend([c, trip])


src = rb.load_fx("agents/data_ops/evals/fixtures/BC-DO-06-partly-restorable.json")
fx = copy.deepcopy(src)
fx["header"] = {**fx["header"], "case": "BC-DO-06-unlisted-restorable", "constructed": True,
                "note": "BC-DO-06-partly-restorable with no per-order rows (the rerun's L6 shape: the by-order read "
                        "wasn't on the list): 3 not saved, a sent copy of each, 2 restorable"}
fx["examples"] = []
p = rb.write_fx("BC-DO-06-unlisted-restorable", fx)
A6 = [rb.outcome("available"),
      rb.has("answer", ["3 orders your reps sent aren't in your Orders list", "add the 2 that can be restored",
                        "1 of the 3 can't be restored there", "2 of them can be restored from your Order Recovery page"],
             "Rerun (L6, class N): the count the card asks about matches the count it names; the third is said from "
             "the read (a sent copy with no order number or no items)."),
      rb.hasnt("answer", ["add all 2", "add all 3"], "Rerun (L6): no ask for 'all 2' after naming 3."),
      rb.has("internal_note", ["Which order, and which of the two is missing: NOT CHECKED"],
             "What the read can't say goes in the note (LOCKED 3).")]
mk("BC-DO-06-unlisted-restorable", "BC-DO-06-unlisted-restorable", p, "BC-DO-06", run_rules.RULES["BC-DO-06"].QUESTION,
   A6, "BC-DO-06", "Constructed from the rerun's L6 shape: 3 orders not saved, 2 restorable, no per-order rows.",
   "Want us to add all 2 to your Orders list?", "Want us to add the 2 that can be restored to your Orders list?")

src = rb.load_fx("agents/data_ops/evals/fixtures/BC-DO-11-refused.json")
fx = copy.deepcopy(src)
fx.update({"latest_refused": ["Line 5: error=Validation failed: Buyer email is invalid: Customer # = ZX42"],
           "customers": {}, "source": None, "schedule": None})
fx["header"] = {**fx.get("header", {}), "case": "BC-DO-11-one-unnamed", "constructed": True,
                "note": "BC-DO-11-refused as a customers file with one unnamed refused customer (the rerun's L6 shape)"}
p = rb.write_fx("BC-DO-11-one-unnamed", fx)
A11 = [rb.outcome("available"),
       rb.has("answer", ["Customer #ZX42 isn't on your reps' iPads", "Want us to correct this customer",
                         "reps can't look this customer up", "Correct the customer in your customers file",
                         "look up this customer", "We correct the customer named above",
                         "leaves the same customer out again"],
              "Rerun (L6, class N): one customer is singular all the way through: headline, parts, reply."),
       rb.hasnt("answer", ["these customers", "Correct each customer", "the customers named above"],
                "Rerun (L6): no plural for one customer.")]
mk("BC-DO-11-one-unnamed", "BC-DO-11-one-unnamed", p, "BC-DO-11", run_rules.RULES["BC-DO-11"].QUESTION, A11,
   "BC-DO-11", "Constructed from the rerun's L6 shape: one refused customer, no name, a file not a feed.",
   "Want us to correct these customers", "Want us to correct this customer")

block = "Products\n  - - - :warning\n      - 'Line 2: Related item: B1 not found'\n"
row = {"event_id": "1", "loaded_at": "2026-11-11T16:49:09", "feed": "Products", "fatal": 0, "refused_lines": 0,
       "warnings": 1, "block_chars": len(block), "block_text": block,
       "issues": load_ledger.issues_from_text(block)}
fx = {"header": {"org": "L9", "as_of": "2026-11-11", "case": "CO-one-related-line", "constructed": True,
                 "note": "one related-item line in a client's own products file (the rerun's L1 shape)"},
      "ledger": [row]}
p = rb.write_fx("CO-one-related-line", fx)
A1 = [rb.outcome("available"),
      rb.has("answer", ["1 line in your products file links a related item that isn't a product in eCat",
                        "has 1 line that links a related item"],
             "Rerun (L1, class N): the headline says what the one line shows and no more; the verb agrees."),
      rb.hasnt("answer", ["covers items that aren't in eCat", "1 line that link "],
               "Rerun (L1): no 'covers items' from one line; no '1 line that link'.")]
mk("CO-one-related-line", "CO-one-related-line", p, "CO1", run_rules.RULES["CO1"].QUESTION, A1, "BC-DO-15",
   "Constructed from the rerun's L1 shape: one related-item line in the client's products file.",
   "Your products file covers items that aren't in eCat", "1 line in your products file links a related item that "
   "isn't a product in eCat")

g["cases"] += new
for c in new:
    log.append((c["id"], "new case", "expect", "(none)", c["expect"] + ": " + c["scenario"]))
g["release_id"] = "data-ops-v0.48"
g["description"] += (" v0.48 (the graded rerun after Stop 2): LOCKED 44, inventory lines outside eCat quiet for every "
                     "client (class 44); the three card defects from the rerun's evidence record (class N). History copy "
                     "golden_set.v0.47.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## The graded rerun, LOCKED 44 and the card defects, 2026-11-11",
             "plan/LOCKED.md item 44 (class 44) and the rerun's evidence record, section 5 (class N): L6's orders card "
             "asks about the count it names; L6's customers card is singular for one customer; L1's products card says "
             "what its one line shows. Built by evals/extract/rerun_build2.py.")
print(len(log), "log rows;", len(new), "new cases:", ", ".join(c["id"] for c in new))
