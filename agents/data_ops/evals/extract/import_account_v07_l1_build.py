"""The import account v0.7 sample, L1 only (Kylor's read of 2026-11-18; plan/tasks/IMPORT_ACCOUNT.md, "v0.7: Kylor's
read of 2026-11-18"; plan/LOCKED.md item 53), in the golden set. Edit class 49, like the four build scripts before it,
which are those steps' history.

Only the cases built on L1's frozen inputs change (rules/import_account.py builds L1 to v0.7 and leaves the other five
pages' text as it was). Each of Kylor's calls that applies to L1 becomes a value the answer must not contain (the
wording as it read at BASE), with the wording that replaces it a value it must contain. An edit names the old value by
how it starts. Rerun-safe: it starts from evals/history/golden_set.v0.53.json and REGROUND_CHANGES.md as committed at
BASE. Every IA right answer takes the rule's output; every changed assertion value is logged before and after, in
full; every other assertion must still hold or the build stops; every wrong answer must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v07_l1_build.py      # from the repo root

History since the six fixes to the sample: it wrote v0.54; import_account_v07_l1b_build.py takes that to v0.55.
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

BASE = "6d4f29e20"
HIST = D / "evals" / "history" / "golden_set.v0.53.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-B-nightly-hour": {
        "contain": {"Each full update since November 5 has listed 118 to 125 of them":
                    "details: This file covers more products than are in eCat; stock comes in for the ones that are in eCat."},
        "not": {"+": ["aren't products in eCat", "lines are skipped", "has listed 118"]}},
    "IA-52-attention-first": {
        "scenario": "v0.7 (L1): a row opens with the issue itself, then why it matters, then numbered steps; a Confirm row "
                    "draws its reply choices; a count that names no issue is a detail; what is internal is for support "
                    "(LOCKED 52(c) and (d); LOCKED 53).",
        "contain": {
            "Going out: Orders to QuickBooks [Needs attention]: Reps sent 122 orders":
                "Going out: Orders to QuickBooks [Needs attention]\n  attention: The $8,800.00 order for NAME-",
            "didn't reach QuickBooks: the order has no customer number.":
                "is not in QuickBooks: eCat didn't send it, since the order itself has no customer number on it.\nSo the gap is on the order, not in the customers file. eCat stopped before it looked the customer up, so it didn't check whether this customer is in QuickBooks.",
            "EVERYTHING ELSE (6 up to date)\nComing in: Product stories [Up to date]":
                "EVERYTHING ELSE (6 up to date)\nComing in: Product stories [Up to date]: Last updated July 9.",
            "How to fix it: set the customer up in QuickBooks":
                "\nWhat to do:\n1. In QuickBooks, find the customer, or create it. It has to be an active customer and not a sub-customer.\n2. On that customer in QuickBooks, check that these are filled in: the Customer # field (20 characters or fewer, and not a number another customer has); the name; the billing street, city, province or state and postal code; a default sales tax code (GST/HST); and, if it has an email, that the email is a valid address.\n3. Wait for the next nightly customers update, then look for the customer in Admin Console → Customers → Customers.",
            "Coming in: Pictures [Needs attention]":
                "Coming in: Pictures [Confirm]\n  confirm: 4 of the 5,778 products are without a main picture on the iPad: ",
            "+": ["4. Open the order: Admin Console → Orders → Orders, search for the order number, open it, and click Edit beside Bill to. Put the Customer # in Bill to code and click Save.\n5. Click Resend order at the top of the order.",
                  "[ ] Yes, this is right as it is. These products won't be flagged again.\n[ ] No, fix it:\n1. Upload their pictures to the FTP pictures folder",
                  "confirm: A product still links to a related item that was retired from eCat.\nThe product, still in eCat: ",
                  "\nNotes: ",
                  "On record: nothing with the client about this order in tickets or emails (read November 18)",
                  "On record: nothing on record in tickets or emails (read November 18).",
                  "  details: Reps sent 122 orders from their iPads, and all 122 are saved in eCat.",
                  "  details: Manual import; last updated November 11."]},
        "not": {"+": ["Sent by hand", "Follows products", "[Needs attention]: Reps sent", "What's wrong:", "How to fix it:",
                      "Pictures [Needs attention]", "aren't products in eCat", "lines are skipped", "What we see:",
                      "check two things on it in QuickBooks"]}},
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
    assert g["release_id"] == "data-ops-v0.53", g["release_id"]
    g["release_id"] = "data-ops-v0.54"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | v0.7 sample (L1) | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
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
                    rows.append(f"| {cid} | v0.7 sample (L1) | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows.append(f"| {regenerated} IA right answers | v0.7 sample (L1), regenerated | answer, run_record_line | the page "
                f"text at {BASE} | L1's page text at v0.7; the other five pages' text unchanged |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.7 sample, L1 only (2026-11-18): Kylor's read of the pages "
             "(`plan/tasks/IMPORT_ACCOUNT.md`, its v0.7 section; LOCKED 53). Golden set v0.54 (history copy "
             "`evals/history/golden_set.v0.53.json`), written by `evals/extract/import_account_v07_l1_build.py`. Only the "
             "cases on L1's inputs change; the other five pages' answers are the same text as before. Each call that "
             "applies to L1 is a value the answer must not contain (the wording as it read before), with its "
             "replacement a value it must contain. No case added or removed. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
