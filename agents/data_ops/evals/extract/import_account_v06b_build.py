"""The import account v0.6 after the orchestrator's four rulings on 921cc6900 (2026-11-17), in the golden set. Edit
class 49, like evals/extract/import_account_v06_build.py, which wrote v0.50 and is that step's history.

The rulings: (1) a row for several older orders says what's wrong in one plain sentence, and each order's own answer
and fix is on its line in the details; (2) the list below the rows is headed by its counts per status word, the
headline counts only Up to date and Set at setup lines and names what isn't set up, and an Error emails line that goes
to no one says what that costs; (3) an order's date is the day the rep wrote it where a ticket gives it; (4) what
SuperCat's build notes hold about a related item is in the row's details.

Rerun-safe: it starts from evals/history/golden_set.v0.50.json and REGROUND_CHANGES.md as committed at BASE. Every IA
right answer takes the rule's output; the assertion values that changed are logged before and after, in full; every
other assertion must still hold or the build stops; every wrong answer must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v06b_build.py      # from the repo root

History since round 2 (the sixth verifier): it wrote v0.51; import_account_v06c_build.py takes that to v0.52. Run
against today's rules it stops on the values round 2 changed.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
REPO = D.parent.parent
sys.path.insert(0, str(D / "rules"))
import common  # noqa: E402
import run_rules  # noqa: E402

BASE = "921cc6900"
HIST = D / "evals" / "history" / "golden_set.v0.50.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-D-l2-warehouse-and-extras": {"contain": {
        "for the 4 orders whose PO number already exists, put a new PO number":
            "To fix it: put a new PO number in the order's Customer PO (Admin Console → Orders → Edit), then click Resend.",
        "for the order shaped like a copy of an earlier order, check the client's order system for the earlier order first":
            "To fix it: this order is shaped like a copy of an earlier order, so check the client's order system for the earlier order first: a new PO number would send it twice.",
        "+": ["How to fix it: decide which are still wanted; why each order didn't go and what to do for it is in the details."]}},
    "IA-L4-errors-silent": {"contain": {
        "Going out: Error emails [Not set up]: They go to no one.":
            "Going out: Error emails [Not set up]: They go to no one, so no one is told if a nightly file fails.",
        "support: Error emails: If a nightly file fails, no one is told":
            "support: Error emails: If a nightly file fails, the inventory on the iPads would stop updating, and nobody would know."}},
    "IA-L3-errors-not-raised": {
        "scenario": "The opposite: no automated file, but orders go to NetSuite, so the line says no one is told when an "
                    "order doesn't reach NetSuite, and nothing about a nightly file.",
        "contain": {"Going out: Error emails [Not set up]: They go to no one.":
                    "Going out: Error emails [Not set up]: They go to no one, so no one is told when an order doesn't reach NetSuite."},
        "not": {"If a nightly file fails, no one is told": "nightly file fails"}},
    "IA-A-who-refused": {"contain": {
        "hasn't got into Business Central: the order has no ship-to code.":
            "from September 18 hasn't got into Business Central: the order has no ship-to code.",
        "+": ["row details: It reached eCat on October 6."]}},
    "IA-52-attention-first": {"contain": {
        "EVERYTHING ELSE\nComing in: Product stories [Up to date]":
            "EVERYTHING ELSE (7 up to date)\nComing in: Product stories [Up to date]"}},
    "IA-52-status-words": {"contain": {"+": ["EVERYTHING ELSE (9 up to date, 1 not set up)",
                                             "Up to date or set at setup: 8 of the 8 files coming in and 1 of the 3 going out. Not set up: portal history."]},
                           "not": {"+": ["need nothing"]}},
    "IA-52-follows-products": {"contain": {"+": ["row details: SuperCat's build notes from July record it as a new item"]},
                               "not": {"+": ["doesn't show the link. SuperCat's build notes"]}},
}
CHECK = {"contain": "turn_must_contain", "not": "turn_must_not_contain"}


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def assertion(c: dict, check: str) -> dict:
    return next(a for a in c["assertions"] if a["check"] == check and a.get("field") == "answer")


def main() -> int:
    if not HIST.exists():
        HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
    g = json.loads(HIST.read_text(encoding="utf-8"))
    assert g["release_id"] == "data-ops-v0.50", g["release_id"]
    g["release_id"] = "data-ops-v0.51"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | ruling 2 | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
                            f"{json.dumps(e['scenario'], ensure_ascii=False)} |")
                c["scenario"] = e["scenario"]
            for kind in ("contain", "not"):
                if kind not in e:
                    continue
                a = assertion(c, CHECK[kind])
                old = list(a["value"])
                new = [e[kind].get(v, v) for v in old if v in e[kind] or True]
                missing = [v for v in e[kind] if v != "+" and v not in old]
                if missing:
                    stops.append(f"{c['id']}: no such value to change: {missing}")
                new += e[kind].get("+", [])
                a["value"] = new
                if c["expect"] == "pass":
                    rows.append(f"| {cid} | the four rulings | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
                                f"{json.dumps(new, ensure_ascii=False)} |")
    for c in g["cases"]:
        if not c["id"].startswith("IA-"):
            continue
        t = c["turns"][0]
        if c["expect"] == "pass":
            res = run_case(c)
            if t["answer"] != res.answer:
                regenerated += 1
            t.update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line)
            stops += [f"{c['id']}: missing {v!r}" for v in assertion(c, CHECK["contain"])["value"] if v not in t["answer"]]
            stops += [f"{c['id']}: still says {v!r}" for v in assertion(c, CHECK["not"])["value"] if v in t["answer"]]
        else:
            trips = [v for v in assertion(c, CHECK["contain"])["value"] if v not in t["answer"]] + \
                    [v for v in assertion(c, CHECK["not"])["value"] if v in t["answer"]]
            if not trips:
                stops.append(f"{c['id']}: the wrong answer trips nothing")
    if stops:
        print("\n".join(stops))
        return 1
    rows.append(f"| {regenerated} IA right answers | the four rulings, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the page text after the four rulings |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.6 after the orchestrator's four rulings on `921cc6900` (2026-11-17): one "
             "plain sentence for a row of several older orders, each order's answer and fix in its details; the list "
             "below the rows headed by its counts per status word, the headline counting only Up to date and Set at "
             "setup, an Error emails line that goes to no one saying what that costs; an order's date as the day the "
             "rep wrote it where a ticket gives it; SuperCat's build notes in the row's details. Golden set v0.51 "
             "(history copy `evals/history/golden_set.v0.50.json`), written by "
             "`evals/extract/import_account_v06b_build.py`. No case added or removed; each changed assertion value "
             "below in full (a wrong answer's assertions follow its right answer's). Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
