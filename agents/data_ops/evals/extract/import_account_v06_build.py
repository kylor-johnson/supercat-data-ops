"""The import account v0.6 in the golden set (plan/LOCKED.md item 52; plan/tasks/IMPORT_ACCOUNT.md, "Kylor on the six
pages (2026-11-17), and v0.6"). Edit class 49 (the import account's class): LOCKED 52 names no class of its own, and
every change here is to an IA case, so they are logged under 49 with item 52 as the reason.

Rerun-safe: it starts from evals/history/golden_set.v0.49.json and REGROUND_CHANGES.md as committed at BASE (the
branch before v0.6), so running it twice gives the same files.

1. The 13 IA cases take the rule's v0.6 output (hand answer = rule output). Each case's assertions are rewritten to
   the new status words and layout; every value that changed is logged before and after, in full. No assertion is
   dropped for being inconvenient: a value whose fact moved (to a file's details, to "For SuperCat support", to "What
   we couldn't check") is asserted where it now lives, and a value that is gone is logged with why.
2. Seven new cases, one per behaviour LOCKED 52 adds, each with its wrong answer: the same client's v0.5 page (the
   answer the golden set held at BASE), which must trip on the old status words and the words that left the page.
3. IA-L3-order-type-not-known's inline record is rebuilt from today's L3 record without its known lines (the record
   gained a rhythm on every file).

    python3 -I agents/data_ops/evals/extract/import_account_v06_build.py      # from the repo root

History since the orchestrator's four rulings on v0.6: it wrote golden set v0.50; import_account_v06b_build.py takes
that to v0.51. Run against today's rules it stops on the values those rulings changed.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
REPO = D.parent.parent
sys.path.insert(0, str(D / "rules"))
import common  # noqa: E402
import import_account as ia  # noqa: E402
import run_rules  # noqa: E402

BASE = "222c96f21"
HIST = D / "evals" / "history" / "golden_set.v0.49.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
FX = D / "evals" / "fixtures"
OLD = ["[Flowing]", "[Needs a look]", "[Missed]", "[Expected]", "[Not sent]", "[Can't see]", "[Set up]"]
GONE = ["this period", "since at least", "as far back as we read"]


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


def has(vals, why):
    return {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": vals, "_why": why}


def hasnt(vals, why):
    return {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": vals, "_why": why}


OUTCOME = {"check": "outcome_sequence", "value": ["available"],
           "_why": "alert = a line needs attention or a yes or no; useful_empty = nothing does."}

# case id -> (scenario, must contain, must not contain)
EDITS = {
    "IA-L1-known-missed": (
        "A nightly file's missed nights are named in its details; the ones tickets and code explain say Known, the rest "
        "are under What we couldn't check; with six of its last seven days in, the line is Up to date (LOCKED 52(a)).",
        ["it came in at its nightly hour on 19 of 23 nights. Nothing came November 2, 3 and 5;",
         "Known: the nightly QuickBooks jobs stopped on November 2 until the change of November 4 went in",
         "not checked: Customers: Why the nightly run of November 5 was missed isn't shown by what we read.",
         "Coming in: Customers [Up to date]: Automated, nightly; it came in on 6 of the last 7 days (nothing came November 5)."],
        ["Customers [Needs attention]", "Customers [Missed]", "Customers [Needs a look]"]),
    "IA-L1-not-in-notes": (
        "Updates outside the nightly run that the client's notes don't name are one 'Not in our notes' line for "
        "support, never a row (Stop 1 ruling 4; LOCKED 52(d)).",
        ["support: Customers: Not in our notes: since October 20 it also came in 10 times outside the nightly run",
         "Coming in: Inventory [Up to date]"],
        ["attention: What's wrong: Not in our notes", "rows: Not in our notes"]),
    "IA-L3-known-order-type": (
        "Orders of a type the calls say isn't mapped yet are Known and raise no row (Stop 1 ruling 1); the Known line "
        "is for support (LOCKED 52(d)).",
        ["support: Orders to NetSuite: Known: on the October 29 call, a Hold for Confirmation order had gone into NetSuite as a sales order, and sending them as NetSuite Quotes was agreed; on the October 30 call, the fix was to go in that day; on November 13, SuperCat said the order-type mapping isn't configured yet and is being built.",
         "support: Orders to NetSuite: 2 Hold for Confirmation orders were sent to NetSuite"],
        ["attention: What's wrong: 2 Hold for Confirmation", "rows: What's wrong: 2 Hold for Confirmation"]),
    "IA-L3-order-type-not-known": (
        "The opposite: with no known line, the same orders are a row that needs attention.",
        ["attention: What's wrong: 2 Hold for Confirmation orders were sent to NetSuite in the last six months.",
         "Why it matters: NetSuite gets them as the wrong kind of document.",
         "Going out: Orders to NetSuite [Needs attention]"],
        ["Known: Hold for Confirmation", "Known: on the October 29 call"]),
    "IA-L4-errors-silent": (
        "A client with an automated nightly file and no one getting error emails: the line is Not set up and the "
        "risk is a note for support, never a client row (Stop 1 ruling 3; LOCKED 52(d)).",
        ["Going out: Error emails [Not set up]: They go to no one.",
         "support: Error emails: If a nightly file fails, no one is told",
         "Support adds a recipient the client names."],
        ["attention: What's wrong: Import error emails go to no one.", "Error emails [Needs a look]",
         "Error emails [Needs attention]"]),
    "IA-L3-errors-not-raised": (
        "The opposite: no automated file, so no one getting error emails is a Not set up line with no note.",
        ["Going out: Error emails [Not set up]: They go to no one."],
        ["If a nightly file fails, no one is told"]),
    "IA-L4-quiet-outside": (
        "Inventory lines for items that aren't products in eCat stay quiet, with the day their number changed (LOCKED 44).",
        ["aren't products in eCat, so their lines are skipped", "Coming in: Inventory [Up to date]",
         "Each full update since October 15 has listed 896 to 936 of them; before that it was 257 or fewer."],
        ["Inventory [Needs attention]", "Inventory [Needs a look]"]),
    "IA-L2-cant-see": (
        "When the import messages couldn't be read, a file that came in is judged by what came in, and what couldn't "
        "be read is said under What we couldn't check, never as a status (LOCKED 52(b)).",
        ["Coming in: Products [Up to date]",
         "not checked: Products: 346 lines didn't come in and eCat gave 346,145 warnings. Why isn't known: the import messages couldn't be read.",
         "Coming in: Inventory [Up to date]", "not checked: Inventory: eCat gave 522 warnings."],
        ["[Can't see]", "[Flowing]", "can't be fully seen"]),
    "IA-L6-open-and-gone": (
        "A customer still left out of the latest file is a row; one that isn't in the latest file is a folded detail.",
        ["Coming in: Customers [Needs attention]",
         "isn't on the iPads: its buyer email in the customers file isn't a valid address.",
         "Why it matters: Reps can't see or order for that customer on the iPad until it comes in.",
         "How to fix it: correct the buyer email for that customer",
         "so it has to be read from the customers file",
         "Customers with no billing state didn't come in", "Not in the latest update (November 11).",
         "Nothing came October 18; October 19's files came in the afternoon instead of overnight.",
         "A lead, not shown by any saved read: on August 13 support told the client"],
        ["attention: What's wrong: Customers with no billing state", "It missed October", "rows: What's wrong"]),
    "IA-A-who-refused": (
        "Who refused the order, from server code: eCat's own rule is never written as the ERP's answer; a rule that "
        "refuses every time (resubmissions) is a note for support with no Resend fix (the orchestrator's ruling A, "
        "2026-11-17; LOCKED 52(d)).",
        ["support: Orders to Business Central: 2 orders, written May 20 to June 25, are resubmissions (a copy of an earlier order).",
         "Resend can't clear them", "Business Central answered",
         "eCat's own step that sends the order failed on the blank ship-to code.",
         "5 resubmitted orders, written August 4 to August 7, fall in that time",
         "check Business Central for it first (it may be partly there); click Resend only if it isn't there",
         "hasn't got into Business Central: the order has no ship-to code.",
         "(3 of them: baseitemcode, collectioncodes, tradenamecode)",
         "still sit in eCat as waiting to send: eCat's own rule stopped 3; 2 haven't been tried, and the same rule would stop them",
         "fill in the order's Ship to code (Admin Console → Orders → Edit)",
         "support tracked it down in October; it is in eCat now but needs a ship-to code"],
        ["answered \"Order is a resubmission", "the most common answer", "one not tried yet can be sent with Resend",
         "Known: the client's Business Central partner sometimes sends a customers",
         "Resubmitted orders (for support) ["]),
    "IA-B-nightly-hour": (
        "A nightly file is counted at its nightly hour; an update at another hour is an extra, never the night; every "
        "missed night is dated, in the client's time (ruling B, 2026-11-17); the count sits in the file's details.",
        ["it came in at its nightly hour on 19 of 23 nights. Nothing came November 2, 3 and 5;",
         "it came in at its nightly hour on 18 of 23 nights. Nothing came October 21 and November 3;",
         "November 4's file came in the morning instead of overnight",
         "Each full update since November 5 has listed 118 to 126 of them"],
        ["it came in at its nightly hour on 20 of 23 nights. Nothing came November 2, 3", "on 21 of 23 nights",
         "It missed November", "listed about"]),
    "IA-C-stale-and-thought": (
        "A stale message is a folded detail, never a row; what support thought is never written as found (ruling C, "
        "2026-11-17).",
        ["Coming in: Products [Up to date]", "Not in the latest update (November 10).",
         "support thought they were still on the rep's iPad"],
        ["support found", "Products [Needs attention]", "Products [Confirm]", "whether a related item"]),
    "IA-D-l2-warehouse-and-extras": (
        "An order eCat's own Warehouse rule stops: no Admin Console screen sets that field, so this fix is support's; a "
        "nightly file's updates at other hours are counted once as extras (rulings on the second verifier pass, "
        "2026-11-17).",
        ["no Admin Console screen can set it",
         "it also came in 18 times outside the nightly run, on October 13, 15, 16, 17, 18, 19, 21, 22, 23, November 2 and 9",
         "for the 4 orders whose PO number already exists, put a new PO number",
         "for the order shaped like a copy of an earlier order, check the client's order system for the earlier order first"],
        ["fill in the order's Warehouse field"]),
}

# new case id -> (client, the BASE case whose answer is the wrong one, scenario, must contain, must not contain)
NEW = {
    "IA-52-rhythm": ("L6", "IA-L6-open-and-gone",
                     "An automated file is judged against its own rhythm: in on each of its last seven days, it is Up "
                     "to date, and a missed night followed by a good whole file is a detail, never the line (LOCKED 52(a)).",
                     ["Coming in: Inventory [Up to date]: Automated, nightly; it came in on 7 of the last 7 days.",
                      "details: From October 12 to November 11 it came in at its nightly hour on 29 of 31 nights. Nothing came October 18; October 19's files came in the afternoon instead of overnight.",
                      "Coming in: Products [Up to date]: Sent by hand; last update November 10."],
                     ["Inventory [Flowing]: Came in 29 of the 31 nights", "Came in 29 of the 31 nights since October 12"] + GONE),
    "IA-52-status-words": ("L2", "IA-L2-cant-see",
                           "The status words are Up to date, Needs attention, Confirm, Set at setup and Not set up; "
                           "\"Can't see\" is never a status (LOCKED 52(b)).",
                           ["Coming in: Product stories [Up to date]", "Coming in: Categories [Up to date]",
                            "Going out: Portal history [Not set up]", "WHAT WE COULDN'T CHECK",
                            "not checked: Categories: 12 lines didn't come in. Why isn't known: the import messages couldn't be read."],
                           OLD + ["can't be fully seen"]),
    "IA-52-set-at-setup": ("L5", "IA-A-who-refused",
                           "A file set at setup says so with its month and is never \"not sent\" (LOCKED 52(a)).",
                           ["Coming in: Options [Set at setup]: Set at setup in June 2026; nothing has changed it since.",
                            "Coming in: Option groups [Set at setup]: Set at setup in June 2026",
                            "Coming in: Matrix options [Set at setup]: Set at setup in June 2026",
                            "Coming in: Option pictures [Set at setup]: Set at setup in May 2026"],
                           ["[Not sent]", "No updates since at least"] + GONE),
    "IA-52-follows-products": ("L4", "IA-L4-quiet-outside",
                               "A follows-products file needs a row only when products added or changed since its "
                               "last update lack what it brings: pictures need attention, stories are a yes or no "
                               "(LOCKED 52(a); the read of November 17).",
                               ["Coming in: Pictures [Needs attention]: Follows products; last update November 5.",
                                "7 products added or changed since the last pictures update (November 5) are without a main picture",
                                "Coming in: Product stories [Confirm]: Follows products; last update September 24.",
                                "156 products added or changed since the last product stories update (September 24) are without a story on the iPad",
                                "Confirm: Should these products have a story?"],
                               ["Product stories [Not sent]", "Not sent in this period"] + GONE),
    "IA-52-two-fixes": ("L2", "IA-D-l2-warehouse-and-extras",
                        "Where a setting would stop it happening again, the row has two fixes: this one, and the "
                        "setting, from the order fields read (LOCKED 52(d)).",
                        ["How to fix it: ask SuperCat support to set the Warehouse on this order and send it again; no Admin Console screen can set it.",
                         "To stop it happening again: Warehouse is already a required order field, and it is assigned to 12 of the 14 user groups: assign it to the other 2 groups",
                         "in Admin Console → Order Custom Fields → Warehouse",
                         "3 users in them have logged in on an iPad since October 12.",
                         "not checked: Orders to the client's order system: Which user group the rep who sent the order with no Warehouse is in wasn't read"],
                        ["whether the rep can enter it again on the iPad hasn't been checked.",
                         "How to fix it: support looks at it"]),
    "IA-52-attention-first": ("L1", "IA-L1-known-missed",
                              "The page leads with what needs the reader, each row saying coming in or going out and "
                              "written for the client (customer, amount, date); everything else is one list; what is "
                              "internal is for support (LOCKED 52(c) and (d)).",
                              ["NEEDS ATTENTION OR A YES OR NO\nComing in: Products [Confirm]",
                               "Going out: Orders to QuickBooks [Needs attention]: Reps sent 122 orders from their iPads, and all 122 are saved in eCat.",
                               "didn't reach QuickBooks: the order has no customer number. That is how an order looks when a rep adds a new customer on the iPad.",
                               "To stop it happening again: there is no setting for this today.",
                               "EVERYTHING ELSE\nComing in: Product stories [Up to date]",
                               "support: Orders to QuickBooks: Known: nothing retries a failed order on its own today",
                               "support: Reports folder:", "This page covers October 12 to November 11;"],
                              ["Orders that never left an iPad [", "Reports folder [",
                               "Orders from before QuickBooks went live [", "is stuck: eCat didn't send it"] + GONE),
    "IA-52-confirm": ("L3", "IA-L3-known-order-type",
                      "A Confirm row is a yes or no the client can answer, with what happens on each: an order with no "
                      "amount may never have been meant as one (LOCKED 52(b); the charter: never flag what may not be "
                      "a problem).",
                      ["confirm: What we see: 2 orders with no amount ($0.00) were sent from an iPad and aren't saved in eCat",
                       "Confirm: Were these meant to be real orders?",
                       "If yes: restore each one from Admin Console → Orders → Order Recovery; they then go to NetSuite like any new order.",
                       "If no: nothing to do; they stay out of eCat.",
                       "attention: What's wrong: The $5,300.00 order"],
                      ["[Needs a look]", "confirm: What we see: Order ", "rows: What's wrong: Order "] + GONE),
}


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def vals(c: dict, check: str) -> list:
    return next((a["value"] for a in c.get("assertions", []) if a["check"] == check and a.get("field") == "answer"), [])


def main() -> int:
    if not HIST.exists():
        HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
    g = json.loads(HIST.read_text(encoding="utf-8"))
    assert g["release_id"] == "data-ops-v0.49", g["release_id"]
    base_changes = git_show("evals/REGROUND_CHANGES.md")
    g["release_id"] = "data-ops-v0.50"
    cases = {c["id"]: c for c in g["cases"]}
    before = copy.deepcopy(cases)
    # 3. the inline record of the opposite case follows today's L3 record, without its known lines
    p = FX / "IA-L3-order-type-not-known.json"
    fx = json.loads(p.read_text(encoding="utf-8"))
    rec = ia.load_record("L3")
    fx["record_inline"] = dict(rec, lines=[ln for ln in rec["lines"] if ln["section"] != "known"])
    p.write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rows, stops = [], []
    for cid, (scenario, must, must_not) in EDITS.items():
        c = cases[cid]
        res = run_case(c)
        t = c["turns"][0]
        t.update(answer=res.answer, outcome=res.outcome, question=ia.QUESTION, run_record_line=res.record_line)
        for field, new in (("turn_must_contain", must), ("turn_must_not_contain", must_not)):
            old = vals(c, field)
            if old != new:
                rows.append(f"| {cid} | LOCKED 52 | {field} answer | {json.dumps(old, ensure_ascii=False)} | "
                            f"{json.dumps(new, ensure_ascii=False)} |")
        if c["scenario"] != scenario:
            rows.append(f"| {cid} | LOCKED 52 | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
                        f"{json.dumps(scenario, ensure_ascii=False)} |")
        c["scenario"] = scenario
        c["assertions"] = [OUTCOME, has(must, scenario), hasnt(must_not, scenario)]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
    rows.append(f"| the 13 IA cases | LOCKED 52, regenerated | answer, run_record_line, question | the v0.5 page text; "
                f"\"{before['IA-L1-known-missed']['turns'][0]['question']}\" | the v0.6 page text; \"{ia.QUESTION}\" |")
    new_cases = []
    for cid, (code, wrong_of, scenario, must, must_not) in NEW.items():
        name = f"{cid}.json"
        (FX / name).write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json",
                                           "record": code}, indent=1) + "\n", encoding="utf-8")
        c = copy.deepcopy(before["IA-L1-known-missed"])
        c.update(id=cid, name=cid.lower().replace("-", "_"), scenario=scenario,
                 fixture=f"agents/data_ops/evals/fixtures/{name}", pair_id=cid, transfer_group=cid, pair_role="failure")
        res = run_case(c)
        c["turns"] = [dict(c["turns"][0], answer=res.answer, outcome=res.outcome, question=ia.QUESTION,
                           tool_facts=[f"fixture {name}"], run_record_line=res.record_line)]
        c["assertions"] = [OUTCOME, has(must, scenario), hasnt(must_not, scenario)]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
        w = copy.deepcopy(c)  # the wrong answer: the same client's v0.5 page, as the golden set held it at BASE
        old_t = before[wrong_of]["turns"][0]
        w.update(id=cid + "-wrong", name=c["name"] + "_wrong", expect="trip", fixture_class="negative",
                 pair_role="wrong", scenario=f"Wrong (the v0.5 page): {scenario}")
        w.pop("rule_pair", None)
        w["turns"] = [dict(c["turns"][0], answer=old_t["answer"], run_record_line=old_t["run_record_line"])]
        trips = [v for v in must if v not in old_t["answer"]] + [v for v in must_not if v in old_t["answer"]]
        if not trips:
            stops.append(f"{cid}-wrong: the v0.5 answer trips nothing")
        new_cases += [c, w]
        rows.append(f"| {cid} | new case (LOCKED 52) | expect | \"(none)\" | \"pass: {scenario}\" |")
        rows.append(f"| {cid}-wrong | new case (LOCKED 52) | expect | \"(none)\" | \"trip: the v0.5 page of {code} "
                    f"({wrong_of}'s answer at {BASE}), on {len(trips)} of this case's assertions' values\" |")
    if stops:
        print("\n".join(stops))
        return 1
    last_ia = max(i for i, c in enumerate(g["cases"]) if c["id"].startswith("IA-"))
    g["cases"][last_ia + 1:last_ia + 1] = new_cases
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    title = "Class 49, the import account v0.6 (2026-11-17; `plan/LOCKED.md` item 52"
    intro = (f"{title}; `plan/tasks/IMPORT_ACCOUNT.md`, \"Kylor on the six pages (2026-11-17), and v0.6\"). "
             "`rules/import_account.py` v0.6; golden set v0.50 (history copy `evals/history/golden_set.v0.49.json`), "
             "written by `evals/extract/import_account_v06_build.py`. LOCKED 52 names no edit class, so these are "
             "logged under class 49, the import account's. The 13 IA answers regenerated from the rule (hand answer = "
             "rule output); every assertion rewritten to the new status words and layout, each changed value below in "
             "full. Values that left and why: \"Customers [Flowing]\"-style statuses (the word is now Up to date); "
             "\"Why November 5 was missed can't be seen\" (now under What we couldn't check); \"Error emails [Needs a "
             "look]\" and its row (now Not set up with a note for support: Stop 1 ruling 3 says it is never a client "
             "row); \"Products [Can't see]\" (never a status: 52(b)); \"Resubmitted orders (for support) [Needs a "
             "look]\" (a note for support, not a line); \"2 older orders, written June 5 to October 6\" (a row per "
             "order now: customer, amount, date); \"eCat's own export step failed\" (the row says the order has no "
             "ship-to code, and the detail says which step failed); \"no Admin Console screen can set an order's "
             "Warehouse field\" (reworded with the fix: support sets it). Seven new cases, one per behaviour item 52 "
             "adds, each with its wrong answer (the same client's v0.5 page). Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(base_changes.rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases ({len(new_cases)} new); {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
