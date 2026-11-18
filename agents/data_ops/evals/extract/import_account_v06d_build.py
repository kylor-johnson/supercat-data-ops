"""The import account v0.6, round 3 (the last): the orchestrator's twelve rulings on the seventh verifier pass
(evals/VERIFY_2026-11-17f.md; plan/tasks/IMPORT_ACCOUNT.md, its last section; 2026-11-18), in the golden set. Edit
class 49, like the three build scripts before it (v0.50, v0.51, v0.52), which are those steps' history.

Rulings 1, 3, 4, 7, 9, 10 and 11 each become a value an answer must not contain (the wording as it read at BASE), with
the wording that replaces it a value it must contain. Rerun-safe: it starts from evals/history/golden_set.v0.52.json
and REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the rule's output; every changed assertion
value is logged before and after, in full; every other assertion must still hold or the build stops; every wrong
answer must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v06d_build.py      # from the repo root

History since the v0.7 sample (L1): it wrote v0.53; import_account_v07_l1_build.py takes that to v0.54. Run against
today's rules it stops on the values the sample changed.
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

BASE = "6c6f7842f"
HIST = D / "evals" / "history" / "golden_set.v0.52.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-52-attention-first": {"contain": {
        "didn't reach QuickBooks: the order has no customer number. That is how an order looks when a rep adds a new customer on the iPad.":
            "didn't reach QuickBooks: the order has no customer number. This can happen when a rep adds a new customer on the iPad.",
        "wait for the next nightly customers update, which brings that customer into eCat with its QuickBooks id (until eCat has it, Resend fails); then put the customer's number in the order's Bill to code (Admin Console → Orders → Edit) and click Resend.":
            "How to fix it: set the customer up in QuickBooks (or find it there) and check two things on it in QuickBooks: its Customer # field is filled in, and it has a default sales tax code (GST/HST). Then wait for the next nightly customers update: it brings a customer into eCat, with its QuickBooks id, when the Customer # is filled in, and until eCat has the customer Resend fails. Then put that Customer # in the order's Bill to code (Admin Console → Orders → Edit) and click Resend.",
        "EVERYTHING ELSE (7 up to date)\nComing in: Product stories [Up to date]":
            "EVERYTHING ELSE (6 up to date)\nComing in: Product stories [Up to date]: Follows products; last update July 9.\n",
        "support: Orders to QuickBooks: Known: nothing retries a failed order on its own today":
            "support: Orders to QuickBooks: Known: as of November 10, the day these notes were read, nothing retried a failed order on its own",
        "+": ["Coming in: Pictures [Needs attention]: Follows products; last update November 11.\n  attention: What's wrong: 4 of the 5,778 products are without a main picture: ",
              "not checked: Whether there are products without a story couldn't be checked.",
              "support: Inventory: The nightly run of November 11 didn't come at its hour; 2 updates came later that morning, so the day counts as in."]},
        "not": {"+": ["That is how an order looks", "(or find it there); wait for the next nightly customers update",
                      "lacks a story", "lacks a main picture", "Pictures [Up to date]"]}},
    "IA-D-l2-warehouse-and-extras": {
        "contain": {"+": ["What's wrong: 8 orders and 1 quote written June 3 to August 7, $112,710.23 together, haven't got into the client's order system."]},
        "not": {"+": ["9 orders written"]}},
    "IA-A-who-refused": {
        "contain": {"+": ["fill in the order's Ship to code (Admin Console → Orders → Edit) with a code Business Central has for that customer (Business Central answers that it can't find a code it doesn't have), then check Business Central first",
                          "Coming in: Pictures [Needs attention]: Follows products; last update October 15.\n  attention: What's wrong: 17 of the 2,145 products are without a main picture: "]},
        "not": {"+": ["(Admin Console → Orders → Edit), then check Business Central first", "lacks a main picture",
                      "Pictures [Up to date]"]}},
    "IA-C-stale-and-thought": {
        "contain": {"+": ["Coming in: Product stories [Up to date]: Follows products; last update November 2.\n",
                          "not checked: Whether there are products without a story couldn't be checked."]},
        "not": {"+": ["lacks a story"]}},
    "IA-52-follows-products": {
        "contain": {"+": ["To confirm: whether a related item that isn't in eCat is sold in the US and",
                          "after those files' last updates, so whether the products without a story or a main picture are new since then can't be told."]},
        "not": {"+": ["is still sold", "a story, a main picture or a stock number"]}},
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
    assert g["release_id"] == "data-ops-v0.52", g["release_id"]
    g["release_id"] = "data-ops-v0.53"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | round 3 | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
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
                    rows.append(f"| {cid} | round 3 | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows.append(f"| {regenerated} IA right answers | round 3, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the page text after round 3 |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.6, round 3 (2026-11-18): the orchestrator's twelve rulings on the seventh "
             "verifier pass (`evals/VERIFY_2026-11-17f.md`). Golden set v0.53 (history copy "
             "`evals/history/golden_set.v0.52.json`), written by `evals/extract/import_account_v06d_build.py`. Rulings "
             "1, 3, 4, 7, 9, 10 and 11 are each a value the answer must not contain (the wording as it read before), "
             "with its replacement a value it must contain. No case added or removed; each changed assertion value "
             "below in full (a wrong answer's assertions follow its right answer's). Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
