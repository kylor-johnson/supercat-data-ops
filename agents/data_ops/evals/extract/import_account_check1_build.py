"""The import account's fix pass after the check's round 1 (evals/VERIFY_2026-11-18b.md, "Fix now" 1 to 7; LOCKED 29, 54
and 55): the lost-order fix steps' whole list of conditions, the next-number wording, L2's "second try" moved to the
still-open list, the custom-field line, Resend and QuickBooks on L1's list, the November 10 date, the reads lines from
patterns; and two pattern-word changes ("your team", "your office"; Kylor's call: "your" only for the client's own
systems). Edit class 49, like the build scripts before it.

An edit names the old value by how it starts. Rerun-safe: it starts from evals/history/golden_set.v0.57.json and
REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the rule's output; every changed assertion value
is logged before and after, in full; every other assertion must still hold or the build stops; every wrong answer
must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_check1_build.py      # from the repo root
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

BASE = "ede3828f8"
HIST = D / "evals" / "history" / "golden_set.v0.57.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-A-who-refused": {"contain": {  # "your team" back to Kylor's call: "your" only for the client's own systems
        "from September 18 shows in eCat as not sent to Business Central, but your team finished it":
            "from September 18 shows in eCat as not sent to Business Central, but it was finished manually in "
            "Business Central."}},
    "IA-D-l2-warehouse-and-extras": {"contain": {  # fix now 4: worded to what the code shows (custom fields read-only)
        "(Admin Console can't edit it on an order already sent)": "(the Admin Console shows it on the order but can't "
                                                                   "edit it)"}},
    "IA-52-two-fixes": {"contain": {
        "1. Ask SuperCat support to set the Warehouse on this order (Admin Console can't edit it on an order already sent)":
            "1. Ask SuperCat support to set the Warehouse on this order (the Admin Console shows it on the order but "
            "can't edit it) and to click Resend order on it."}},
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
    assert g["release_id"] == "data-ops-v0.57", g["release_id"]
    g["release_id"] = "data-ops-v0.58"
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
    rows.append(f"| {regenerated} IA right answers | check round 1 fixes, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the six pages' text after the fix pass |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account's fix pass after the check's round 1 (2026-11-18, late; "
             "`evals/VERIFY_2026-11-18b.md`, \"Fix now\" 1 to 7; LOCKED 29, 54, 55): the lost-order fix steps' whole list "
             "of conditions from server and iPad code, the resubmit's next number said as the code says it (not \"ends in "
             "-1\" as a rule), L2's \"second try\" moved from the row to What we couldn't check, the Admin Console's "
             "custom-field wording backed by `_form_order_info1_v2.html.erb:120-127`, L1's Resend and QuickBooks "
             "conditions, L1's support line dated November 10, the reads lines rendered from patterns; and two "
             "pattern-word changes (\"your team\", \"your office\"). Golden set v0.58 (history copy "
             "`evals/history/golden_set.v0.57.json`), written by `evals/extract/import_account_check1_build.py`. No case "
             "added or removed. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
