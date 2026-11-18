"""The import account's length pass (2026-11-18, night; Kylor: the pages are "still so ungodly long"; the client page
carries no support section, LOCKED 49 dated line): a fix step prints only the conditions that fail or aren't known for
its order; the full list with file and line goes to the private support file. Edit class 49, like the build scripts
before it. It also logs, late, the wrong case's assertion edit of the fix pass (e5207e9c6) that the check's round 2
found unlogged (evals/VERIFY_2026-11-18c.md).

Rerun-safe: it starts from evals/history/golden_set.v0.58.json and REGROUND_CHANGES.md as committed at BASE. Every IA
right answer takes the rule's output; every other assertion must still hold or the build stops; every wrong answer must
still trip.

    python3 -I agents/data_ops/evals/extract/import_account_length_build.py      # from the repo root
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

BASE = "f933f613b"
HIST = D / "evals" / "history" / "golden_set.v0.58.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS: dict = {}  # no assertion value changes in this pass
# The unlogged edit the check's round 2 found (evals/VERIFY_2026-11-18c.md): the fix pass (e5207e9c6) changed this
# wrong case's must-contain value the same way as IA-52-two-fixes and logged only the right case. Logged here.
LATE_LOG = [
    "| IA-52-two-fixes-wrong | check round 1 fixes (e5207e9c6), logged late | turn_must_contain answer | "
    "\"1. Ask SuperCat support to set the Warehouse on this order (Admin Console can't edit it on an order already sent) "
    "and to click Resend order on it.\" | \"1. Ask SuperCat support to set the Warehouse on this order (the Admin "
    "Console shows it on the order but can't edit it) and to click Resend order on it.\" |",
]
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
    assert g["release_id"] == "data-ops-v0.58", g["release_id"]
    g["release_id"] = "data-ops-v0.59"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | check round 1 fixes | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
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
                    rows.append(f"| {cid} | check round 1 fixes | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows += LATE_LOG
    rows.append(f"| {regenerated} IA right answers | length pass, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the six pages' text after the length pass |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account's length pass (2026-11-18, night; Kylor: the pages are \"still so ungodly "
             "long\"; the client page carries no support section, LOCKED 49): a fix step prints only the conditions "
             "that fail or aren't known for its order (\"Before this works: ...\"), the full list with file and line in "
             "the support file; the client page split from a private support file. Golden set v0.59 (history copy "
             "`evals/history/golden_set.v0.58.json`), written by `evals/extract/import_account_length_build.py`. No "
             "case added or removed; no assertion value changed in this pass; one earlier edit logged late. Before and "
             "after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
