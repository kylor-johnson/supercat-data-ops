"""The import account v0.7 on all six pages (plan/tasks/IMPORT_ACCOUNT.md, "Next round", 2026-11-18 evening): L2 to L6
built to Kylor's calls of November 18 (LOCKED 53), the wording table, status words citing their facts, every fix step
from its full list of conditions in server code, subscriptions deciding which files get a line, L2's picture sync
started by the products import, "Live", inventory extras never flagged. Edit class 49, like the build scripts before it.

An edit names the old value by how it starts. Rerun-safe: it starts from evals/history/golden_set.v0.55.json and
REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the rule's output; every changed assertion value
is logged before and after, in full; every other assertion must still hold or the build stops; every wrong answer
must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v07_all_build.py      # from the repo root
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

BASE = "570971446"
HIST = D / "evals" / "history" / "golden_set.v0.55.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-L3-order-type-not-known": {"contain": {
        "attention: What's wrong: 2 Hold for Confirmation orders were sent to NetSuite in the last six months.":
            "attention: 2 Hold for Confirmation orders were sent to NetSuite in the last six months."}},
    "IA-L4-quiet-outside": {"contain": {
        "aren't products in eCat, so their lines are skipped":
            "details: This file covers more products than are in eCat; stock comes in for the ones that are in eCat.",
        "Each full update since October 15 has listed 896 to 936 of them; before that it was 257 or fewer.":
            "Coming in: Inventory [Up to date]: Automated, nightly; it came in on 7 of the last 7 days."},
        "not": {"+": ["lines are skipped", "skipped them", "Each full update since"]}},
    "IA-L6-open-and-gone": {"contain": {
        "How to fix it: correct the buyer email for that customer":
            "1. Correct the buyer email for customer "}},
    "IA-A-who-refused": {"contain": {
        "How to fix it: check Business Central for it first: if it isn't there, click Resend":
            "1. Look in Business Central for the order by its number.\n2. If part of it is there, remove that partial order in Business Central; with it left there, Business Central answers that the order already exists.\n3. Admin Console → Orders → Orders, search for the order number and open it, and click Resend order at the top.",
        "if part of the order is there, remove the partial order in Business Central; then click Resend.":
            "2. Look in Business Central for the order by its number: eCat creates it there before the step that failed. If part of it is there, remove that partial order in Business Central.",
        "fill in the order's Ship to code (Admin Console → Orders → Edit) with a code":
            "(Business Central answers that it can't find a code it doesn't have).\n2. Look in Business Central",
        "fill in the order's Ship to code (Admin Console → Orders → Edit)":
            "click Edit beside Ship to, put a ship-to code Business Central has for that customer in Ship to code, and click Save",
        "Coming in: Pictures [Needs attention]: Follows products; last update October 15.":
            "Coming in: Pictures [Confirm]\n  confirm: 17 of the 2,145 products are without a main picture on the iPad: "}},
    "IA-C-stale-and-thought": {"contain": {
        "Coming in: Product stories [Up to date]: Follows products; last update November 2.":
            "Coming in: Product stories [Up to date]: Last updated November 2.\n"}},
    "IA-D-l2-warehouse-and-extras": {"contain": {
        "no Admin Console screen can set it": "(Admin Console can't edit it on an order already sent)",
        "How to fix it: decide which are still wanted;":
            "1. Decide which of these are still wanted; each one is listed in the details",
        "What's wrong: 8 orders and 1 quote written June 3 to August 7, $112,710.23 together":
            "attention: 8 orders and 1 quote written June 3 to August 7, $112,710.23 together, haven't got into the client's order system."}},
    "IA-52-rhythm": {"contain": {
        "Coming in: Products [Up to date]: Sent by hand; last update November 10.":
            "Coming in: Products [Up to date]: Manual import; last updated November 10."},
        "not": {"+": ["Sent by hand", "Follows products", "Set at setup"]}},
    "IA-52-status-words": {"contain": {
        "Going out: Portal history [Not set up]":
            "support: The Sales Portal isn't among the client's plans (read November 18), so portal history isn't listed here.",
        "EVERYTHING ELSE (9 up to date, 1 not set up)": "EVERYTHING ELSE (8 up to date)",
        "Up to date or set at setup: 8 of the 8 files coming in and 1 of the 3 going out. Not set up: portal history.":
            "Up to date: 8 of the 10 files."},
        "not": {"+": ["Portal history ["]}},
    "IA-52-set-at-setup": {"contain": {
        "Coming in: Options [Set at setup]: Set at setup in June 2026; nothing has changed it since.":
            "Coming in: Options [Live]: Live: it came in once, in June 2026, and nothing has changed it since.",
        "Coming in: Option groups [Set at setup]: Set at setup in June 2026":
            "Coming in: Option groups [Live]: Live: it came in once, in June 2026",
        "Coming in: Matrix options [Set at setup]: Set at setup in June 2026":
            "Coming in: Matrix options [Live]: Live: it came in once, in June 2026",
        "Coming in: Option pictures [Set at setup]: Set at setup in May 2026":
            "Coming in: Option pictures [Live]: Live: it came in once, in May 2026"},
        "not": {"+": ["[Set at setup]"]}},
    "IA-52-follows-products": {"contain": {
        "Coming in: Pictures [Needs attention]: Follows products; last update November 5.":
            "Coming in: Pictures [Confirm]\n  confirm: 7 of the 1,033 products are without a main picture on the iPad: ",
        "What's wrong: 7 of the 1,033 products are without a main picture: ":
            "1. Send SuperCat the pictures for these products, as files or web links, named by item number.",
        "Coming in: Product stories [Confirm]: Follows products; last update September 24.":
            "Coming in: Product stories [Confirm]\n  confirm: 156 of the 1,033 products are without a story on the iPad: ",
        "What we see: 156 of the 1,033 products are without a story on the iPad: ":
            "  details: Last updated September 24.",
        "Confirm: Should these products have a story?":
            "1. Send SuperCat the story text for them, by item number;",
        "To confirm: whether a related item that isn't in eCat is sold in the US and":
            "To confirm: whether a related item that isn't in eCat is sold in the US,",
        "after those files' last updates, so whether the products without a story or a main picture":
            "after that file's last update, so whether the products without a story are new since then can't be told."},
        "not": {"+": ["Pictures [Needs attention]", "Follows products"]}},
    "IA-52-two-fixes": {"contain": {
        "How to fix it: ask SuperCat support to set the Warehouse on this order and send it again;":
            "1. Ask SuperCat support to set the Warehouse on this order (Admin Console can't edit it on an order already sent) and to click Resend order on it."}},
    "IA-52-attention-first": {"contain": {
        "\nWhat to do:\n1. In QuickBooks, find the customer, or create it.":
            "\nWhat to do:\n1. In QuickBooks, find the customer, or create it. It has to be an active customer and not a sub-customer.\n2. On that customer in QuickBooks, check that these are filled in: the Customer # field (20 characters or fewer, and not a number another customer has); the name; the billing street, city, province or state, postal code and country; a default sales tax code (GST/HST); and, if it has an email, that the email is a valid address.\n3. Wait for the next nightly customers update, then look for the customer in Admin Console → Customers → Customers."}},
    "IA-52-confirm": {"contain": {
        "confirm: What we see: 2 orders with no amount ($0.00)":
            "confirm: 2 orders with no amount ($0.00) were sent from an iPad and aren't saved in eCat",
        "Confirm: Were these meant to be real orders?":
            "[ ] Yes, this is right as it is. They weren't meant as orders, and they won't be flagged again.",
        "If yes: restore each one from Admin Console → Orders → Order Recovery;":
            "1. Admin Console → Orders → Order Recovery (org admins see it), find each one by its number, and restore it.",
        "If no: nothing to do; they stay out of eCat.": "2. It is then in Admin Console → Orders and goes to NetSuite like any new order.",
        "attention: What's wrong: The $5,300.00 order": "attention: The $5,300.00 order"}},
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
    assert g["release_id"] == "data-ops-v0.55", g["release_id"]
    g["release_id"] = "data-ops-v0.56"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | v0.7, all six pages | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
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
                    rows.append(f"| {cid} | v0.7, all six pages | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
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
    rows.append(f"| {regenerated} IA right answers | v0.7, all six pages, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the six pages' text at v0.7 |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.7 on all six pages (2026-11-18, evening; plan/tasks/IMPORT_ACCOUNT.md, "
             "\"Next round\"): L2 to L6 built to Kylor's calls of November 18, the wording table, status words citing "
             "their facts, fix steps from their full lists of conditions, subscriptions deciding which files get a line, "
             "L2's picture sync, \"Live\", inventory extras never flagged. Golden set v0.56 (history copy "
             "`evals/history/golden_set.v0.55.json`), written by `evals/extract/import_account_v07_all_build.py`. No case "
             "added or removed. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
