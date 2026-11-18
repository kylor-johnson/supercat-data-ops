"""The import account's pattern round (plan/tasks/IMPORT_ACCOUNT.md, "Pattern round", 2026-11-18 late; LOCKED 54): every
v0.7 sentence rendered from one pattern table (rules/patterns.py), and Kylor's eleven notes of 2026-11-18 late (his
read of the six v0.7 pages). Edit class 49, like the build scripts before it.

An edit names the old value by how it starts. Rerun-safe: it starts from evals/history/golden_set.v0.56.json and
REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the rule's output; every changed assertion value
is logged before and after, in full; every other assertion must still hold or the build stops; every wrong answer
must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_patterns_build.py      # from the repo root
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

BASE = "3f4df5a5a"
HIST = D / "evals" / "history" / "golden_set.v0.56.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-L6-open-and-gone": {"contain": {  # note 10: the customers file comes nightly from the client's ERP
        "1. Correct the buyer email for customer ": "1. Correct the buyer email (it has to be a valid address) for customer "}},
    "IA-A-who-refused": {"contain": {  # note 2: ticket 15431 is the September 18 order, finished in Business Central
        "from September 18 hasn't got into Business Central: the order has no ship-to code.":
            "from September 18 shows in eCat as not sent to Business Central, but your team finished it manually in "
            "Business Central.",
        "Why it matters: eCat started creating it in Business Central":
            "Why it matters: Sending it again from eCat could put it in Business Central twice",
        "2. Look in Business Central for the order by its number: eCat creates it there":
            "1. Look in Business Central for the order by its number and check it is complete.",
        "(Business Central answers that it can't find a code it doesn't have).\n2. Look in Business Central":
            "On record: support recovered this order into eCat on October 6"}},
    "IA-D-l2-warehouse-and-extras": {"contain": {  # notes 5 to 7: Infor by name; after go-live; said plainly
        "To fix it: this order is shaped like a copy of an earlier order, so check the client's order system":
            "To fix it: this order is shaped like a copy of an earlier order, so check Infor for the earlier order "
            "first: a new PO number would send it twice.",
        "Why it matters: eCat sent each one and the client's order system didn't accept it":
            "Why it matters: Infor doesn't have them, so they won't ship or be invoiced from there unless someone "
            "entered them another way.",
        "attention: 8 orders and 1 quote written June 3 to August 7":
            "attention: 8 orders and 1 quote from June 3 to August 7 ($112,710.23 together) are in eCat but didn't get "
            "into Infor: Infor sent each one back with an error."}},
    "IA-52-two-fixes": {"contain": {
        "not checked: Orders to the client's order system: Which user group":
            "not checked: Orders to Infor: Which user group the rep who sent the order with no Warehouse is in wasn't "
            "read"}},
    "IA-52-attention-first": {"contain": {  # note 3: the same fix, worded plainer; note 4: files named by use
        "from October 27 is not in QuickBooks.\nThe order has no customer number":
            "from October 27 isn't in QuickBooks: the order has no customer number, so eCat couldn't send it.\nThis "
            "happens when a rep adds a new customer on the iPad that isn't in QuickBooks yet",
        "\nWhat to do:\n1. In QuickBooks, find the customer, or create it.":
            "\nWhat to do:\n1. In QuickBooks, find NAME-",
        "4. Open the order: Admin Console → Orders → Orders":
            "3. Admin Console → Orders → Orders, search for the order number, open it, click Edit beside Bill to, put "
            "the Customer # in Bill to code, and click Save.\n4. Click Resend order at the top of the order.",
        "support: The plans are named by tier, not by product":
            "support: Order history and Invoice history: eCat Online's Sales Portal pages show them"}},
    "IA-52-confirm": {"contain": {  # note 8: the November 11 order is in NetSuite since November 16 (ticket 15633)
        "attention: The $5,300.00 order": "details: The $5,300.00 order"}},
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
    assert g["release_id"] == "data-ops-v0.56", g["release_id"]
    g["release_id"] = "data-ops-v0.57"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | pattern round | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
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
                    rows.append(f"| {cid} | pattern round | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows.append(f"| {regenerated} IA right answers | pattern round, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the six pages' text from the pattern table |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account's pattern round (2026-11-18, late; plan/tasks/IMPORT_ACCOUNT.md, \"Pattern "
             "round\"; LOCKED 54): every v0.7 sentence rendered from one pattern table (`rules/patterns.py`), and Kylor's "
             "eleven notes of that evening (L1's stuck order worded plainer; L1's portal files named by use; L2's ERP "
             "named Infor; L2's unsaved, Warehouse and older orders said plainly; L3's November 11 order in NetSuite; L4's "
             "removal list and pictures on record; L5's September 18 order finished in Business Central; L6's customers "
             "file from its ERP). Golden set v0.57 (history copy `evals/history/golden_set.v0.56.json`), written by "
             "`evals/extract/import_account_patterns_build.py`. No case added or removed. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
