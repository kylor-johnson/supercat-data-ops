"""The import account v0.7 sample (L1), after the orchestrator's read of the page as the client's admin (2026-11-18,
six fixes): Needs attention before Confirm at the top, the headline's plain count, the order row's short opening, no
"by hand" under a file's name, the plan note in the support section. Edit class 49, like the build scripts before it.

Only the cases on L1's frozen inputs change. An edit names the old value by how it starts. Rerun-safe: it starts from
evals/history/golden_set.v0.54.json and REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the
rule's output; every changed assertion value is logged before and after, in full; every other assertion must still
hold or the build stops; every wrong answer must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v07_l1b_build.py      # from the repo root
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

BASE = "f826612ed"
HIST = D / "evals" / "history" / "golden_set.v0.54.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-52-attention-first": {
        "contain": {
            "NEEDS ATTENTION OR A YES OR NO\nComing in: Products [Confirm]":
                "Up to date: 6 of the 9 files.\nNEEDS ATTENTION OR A YES OR NO\nGoing out: Orders to QuickBooks [Needs attention]\n  attention: The $8,800.00 order for NAME-",
            "is not in QuickBooks: eCat didn't send it, since the order itself":
                "from October 27 is not in QuickBooks.\nThe order has no customer number, so eCat couldn't send it.\nThis can happen when a rep adds a new customer on the iPad.\nWhether the customer is in QuickBooks yet isn't something we can see.\nWhy it matters: ",
            "+": ["support: The plans are named by tier, not by product"]},
        "not": {"+": ["So the gap is on the order", "eCat didn't send it, since the order itself", "or set at setup",
                      "not checked: The plans are named by tier", "by hand"]}},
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
    assert g["release_id"] == "data-ops-v0.54", g["release_id"]
    g["release_id"] = "data-ops-v0.55"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | v0.7 sample (L1), six fixes | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
                            f"{json.dumps(e['scenario'], ensure_ascii=False)} |")
                c["scenario"] = e["scenario"]
            for kind in ("contain", "not"):
                if kind not in e:
                    continue
                a = assertion(c, CHECK[kind])
                old = list(a["value"])
                new = [next((e[kind][k] for k in e[kind] if k != "+" and v.startswith(k)), v) for v in old]
                missing = [k for k in e[kind] if k != "+" and not any(v.startswith(k) for v in old)]
                if missing:
                    stops.append(f"{c['id']}: no such value to change: {missing}")
                new += e[kind].get("+", [])
                a["value"] = new
                if c["expect"] == "pass":
                    rows.append(f"| {cid} | v0.7 sample (L1), six fixes | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows.append(f"| {regenerated} IA right answers | v0.7 sample (L1), six fixes, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | L1's page text at v0.7; the other five pages' text unchanged |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.7 sample (L1) after the orchestrator's read of it (2026-11-18, six fixes): "
             "Needs attention before Confirm at the top, the headline's plain count, the order row's short opening, no "
             "\"by hand\" under a file's name, the plan note in the support section. Golden set v0.55 (history copy "
             "`evals/history/golden_set.v0.54.json`), written by `evals/extract/import_account_v07_l1b_build.py`. Only "
             "the cases on L1's inputs change. No case added or removed. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
