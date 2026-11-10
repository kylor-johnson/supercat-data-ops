"""The client context record's golden cases and expectation edits (plan/tasks/CONTEXT_RECORD.md, main track step 3).

Step 1 (--fixtures): CR-L3-A1 frozen from the saved 2026-11-06 reads (live_run_freeze.freeze_fx, scrubbed, L-codes
only); the other CR fixtures derived from the hardening fixtures, each naming the record it reads (context_code) or,
when constructed, carrying its own (context_inline); the sweep's fixtures (SWEEP-*), constructed where no read exists.
Class K adds the read's one-day cutoff (window.grace_hours) to the live-run order fixtures; class J points MS-B1 at L3's
record.

Step 2 (default): a history copy of the golden set; the edits under plan/LOCKED.md items 9, 26 and 34 (class D, J, K
and the one-way line, class H), each before and after logged in evals/REGROUND_CHANGES.md; then the new cases, every
pass answer the rule's output on its fixture with the record applied, every trip answer the same rule on the same
fixture without the record (the wrong answer the record exists to stop). Soft cases (no rule yet) carry hand answers
and are recorded misses, never failures.

    python3 -I agents/data_ops/evals/extract/context_build.py --fixtures
    python3 -I agents/data_ops/evals/extract/context_build.py
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_OPS = HERE.parents[1]
REPO = DATA_OPS.parents[1]
FIX = DATA_OPS / "evals" / "fixtures"
GOLDEN = DATA_OPS / "evals" / "golden_set.json"
HISTORY = DATA_OPS / "evals" / "history"
LOG = DATA_OPS / "evals" / "REGROUND_CHANGES.md"
REL = "agents/data_ops/evals/fixtures"
OLD_RELEASE, NEW_RELEASE = "data-ops-v0.34", "data-ops-v0.35"
sys.path.insert(0, str(DATA_OPS / "rules"))

OLD_WIN = "between May 10 and November 6, 2026"
NEW_WIN = "between May 10 and November 5, 2026 (submitted at least a day before this run)"
OLD_D, NEW_D = "configured for your account", "set up for this org"
ONE_WAY = ("Whether the file grew or a different file took its place: NOT CHECKED (the import log keeps no row count "
           "or file name).")


def _read(name: str) -> dict:
    return json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))


def _write(name: str, fx: dict) -> None:
    (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {name}.json")


def _note(fx: dict, why: str) -> dict:
    fx["frozen"] = f"{fx.get('frozen', '')}; {why}".lstrip("; ")
    return fx


INLINE_UNKNOWN = {"org": "L0", "lines": [
    {"id": "L0-P1", "section": "order_push", "field": "live_since", "value": "before 2026-05-10", "label": "Inferred",
     "source": ["R-1106-a1_failed"]},
    {"id": "L0-R1", "section": "order_rule", "field": "types", "value": None, "label": "Unknown"}]}


def fixtures() -> None:
    sys.path.insert(0, str(HERE))
    import live_run_freeze as lrf

    fx = lrf.freeze_fx(302, "L3", "BC-DO-01-L5")
    fx["context_code"] = "L3"
    _write("CR-L3-A1", _note(fx, "reads the client context record L3 (context_code)"))
    # constructed: one Hold for Confirmation order after go-live that failed a try and is still not in the ERP
    hfc = copy.deepcopy(fx)
    hfc["stuck"] = list(hfc.get("stuck") or []) + [{
        "number": "100001-110326-1", "type": "Hold for Confirmation", "total": 1250.0, "created": "2026-11-03",
        "num_failures": 1, "error_text": "Customer number is required", "customer": "Customer Constructed",
        "rep_name": "Rep Constructed", "has_customer_number": False}]
    hfc["orders"] = {"submitted": hfc["orders"]["submitted"] + 1, "exported": hfc["orders"]["exported"]}
    for t in hfc.get("type_counts") or []:
        if t["type"] == "Hold for Confirmation":
            t["submitted"] += 1
    _write("CR-L3-A1-hfc-held", _note(hfc, "CONSTRUCTED from CR-L3-A1: one Hold for Confirmation order dated November 3 "
                                           "added as failed and not sent (no such order in the read)"))
    conf = copy.deepcopy(hfc)  # review round 1: the opposite, the same order as a type the rules count
    conf["stuck"][-1]["type"] = "Confirmed"
    for t in conf.get("type_counts") or []:
        if t["type"] == "Hold for Confirmation":
            t["submitted"] -= 1
        if t["type"] == "Confirmed":
            t["submitted"] += 1
    conf["frozen"] = conf["frozen"].replace("one Hold for Confirmation order", "one Confirmed order")
    _write("CR-L3-A1-confirmed-held", conf)
    for base, name, code in (("HD-L1-A1", "CR-L1-A1", "L1"), ("HD-L2-A1", "CR-L2-A1", "L2")):
        fx = _read(base)
        fx["window"]["grace_hours"] = 24
        fx["context_code"] = code
        _write(name, _note(fx, f"derived from {base}.json: reads the client context record {code} (context_code)"))
    fx = _read("HD-L2-A1")
    fx["window"]["grace_hours"] = 24
    fx["context_inline"] = INLINE_UNKNOWN
    _write("CR-L2-A1-types-unknown", _note(fx, "CONSTRUCTED from HD-L2-A1.json: a record whose order-type line is "
                                               "Unknown (context_inline), to show the NOT CHECKED line"))
    for base, name, code in (("HD-L1-FS1", "CR-L1-FS1", "L1"), ("HD-L4-FS1", "CR-L4-FS1", "L4")):
        fx = _read(base)
        fx["context_code"] = code
        _write(name, _note(fx, f"derived from {base}.json: reads the client context record {code} (context_code)"))
    # class K: the live-run order fixtures carry the read's one-day cutoff
    for p in sorted(FIX.glob("HD-L[12]-A1*.json")):
        fx = json.loads(p.read_text(encoding="utf-8"))
        if fx.get("window", {}).get("from", "").startswith("2026-05-10") and "grace_hours" not in fx["window"]:
            fx["window"]["grace_hours"] = 24
            _write(p.stem, _note(fx, "class K (LOCKED 34): the read counted orders submitted at least 24 hours before "
                                     "the run (a1_orders: submit_date < now() - interval '24 hours')"))
    # class J: MS-B1 reads L3's record (F22 = L3, the same org)
    fx = _read("MS-B1")
    if fx.get("context_code") != "L3":
        fx["context_code"] = "L3"
        fx["header"]["context"] = ("class J (LOCKED 26): F22 is L3; its client context record dates the NetSuite "
                                   "go-live 2026-10-30")
        _write("MS-B1", fx)
    for name, fx in SOFT_FIXTURES.items():
        _write(name, fx)


def _soft_fx(case: str, what: str, facts: dict) -> dict:
    return {"header": {"case": case, "constructed": True, "org": "F0", "what": what,
                       "source": "private ticket sweep 2026-11-10 (saved excerpts); no read in this step",
                       "fixture_run": "This is a frozen fixture, never a customer alert."}, **facts}


SOFT_FIXTURES = {
    "SWEEP-2-portal-fatal": _soft_fx("SWEEP-2", "one day's portal invoice imports refused whole at several orgs at once",
                                  {"day": "2026-09-11", "orgs_refused_whole": 8, "feed": "Portal Invoices"}),
    "SWEEP-2-portal-one": _soft_fx("SWEEP-2", "one org's portal invoice import refused whole; no other org that day",
                                {"day": "2026-09-11", "orgs_refused_whole": 1, "feed": "Portal Invoices"}),
    "SWEEP-3-options-apart": _soft_fx("SWEEP-3", "options and option groups loaded in separate runs; options link to groups the "
                                           "later file no longer holds", {"options_run": "run A", "groups_run": "run B"}),
    "SWEEP-3-options-together": _soft_fx("SWEEP-3", "options and option groups loaded in the same run", {"run": "run A"}),
    "SWEEP-4-leading-zeros": _soft_fx("SWEEP-4", "customer numbers lost their leading zeros on a load; users linked by the "
                                           "old numbers no longer match", {"before": "00123", "after": "123"}),
    "SWEEP-4-zeros-kept": _soft_fx("SWEEP-4", "customer numbers unchanged on a load", {"before": "00123", "after": "00123"}),
    "SWEEP-5-rep-gap": _soft_fx("SWEEP-5", "a rep's order numbers jump from 157 to the emailed 158 and 159, never received",
                             {"received_last": "157", "emailed": ["158", "159"]}),
    "SWEEP-5-rep-unbroken": _soft_fx("SWEEP-5", "a rep's order numbers unbroken through the last one emailed",
                                  {"received_last": "159", "emailed": ["158", "159"]}),
}


# ---------- answers ----------

def answer(fixture: str, key: str, with_record: bool) -> dict:
    import run_rules
    from common import finish, load_fixture

    fx = load_fixture(REPO / REL / f"{fixture}.json")
    if with_record:
        fx = run_rules.with_context(fx, key)
    res = finish(run_rules.RULES[key].evaluate(fx), key)
    return {"outcome": res.outcome, "audience": res.audience, "answer": res.answer, "internal_note": res.note or "",
            "run_record_line": res.record_line}


def holds(a: dict, turn: dict, outcome: str) -> bool:
    if a["check"] == "outcome_sequence":
        return [outcome] == a["value"]
    text = turn.get(a["field"], "") or ""
    cs = a.get("case_sensitive", True)
    has = [(v in text) if cs else (v.lower() in text.lower()) for v in a["value"]]
    return all(has) if a["check"] == "turn_must_contain" else not any(has)


def A(check, field, value, why, **kw) -> dict:
    a = {"check": check, "turn": 0, "field": field, "value": value, "_why": why}
    if check == "outcome_sequence":
        a = {"check": check, "value": value, "_why": why}
    a.update(kw)
    return a


SOFT = dict(severity="soft", threshold=1, baseline="no rule yet · step 3 sweep case · 2026-11-10")


def case(cid, pair, expect, scenario, fixture, key, turn, assertions, role="context", rule_pair=True) -> dict:
    c = {"id": cid, "pair_id": pair, "pair_role": role if expect == "pass" else f"{role}-wrong",
         "name": cid.lower().replace("-", "_"), "behavior_contract": BC.get(key, "BC-DO-03"),
         "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
         "fixture_class": "detectable_case" if expect == "pass" else "negative", "visibility": "internal_only",
         "expect": expect, "transfer_group": pair, "scenario": scenario, "fixture": f"{REL}/{fixture}.json",
         "repeat": {"development": 3, "release": 5}}
    c["rule_pair"] = key if rule_pair else None
    c["turns"] = [turn]
    c["assertions"] = assertions
    return c


BC = {"BC-DO-01-L5": "BC-DO-01", "BC-DO-09": "BC-DO-09", "DO-06": "BC-DO-02", "BC-DO-08": "BC-DO-08"}
QUESTIONS = {"BC-DO-01-L5": ("Did my submitted orders reach my ERP?", "landing_check"),
             "BC-DO-09": ("Are the files that load every day still arriving?", "feed_check"),
             "DO-06": ("Did the data files I sent load?", "load_check")}


def turn_of(out: dict, key: str, fixture: str) -> dict:
    q, job = QUESTIONS.get(key, ("Did my data load?", "load_check"))
    return {"job": job, "outcome": out["outcome"], "question": q, "tool_facts": [f"fixture {fixture}.json"],
            "answer": out["answer"], "audience": out["audience"], "internal_note": out["internal_note"],
            "run_record_line": out["run_record_line"]}


def hand_turn(outcome, audience, answer_, note, line) -> dict:
    return {"job": "load_check", "outcome": outcome, "question": "Did my data load?", "tool_facts": ["constructed"],
            "answer": answer_, "audience": audience, "internal_note": note, "run_record_line": line}


def new_cases() -> list[dict]:
    out: list[dict] = []
    O = "BC-DO-01-L5"
    # CR-W1: L1's orders from before the order push went live (October 13, the go-live call's transcript)
    right = answer("CR-L1-A1", O, True)
    wrong = answer("CR-L1-A1", O, False)
    asr = [A("turn_must_contain", "run_record_line",
             ["Not counted (client context record): 22 waiting with no try since before the order push went live on "
              "October 13, 2026 ($110,995.69)", "Not in your ERP: 2 orders ($8,800.00 for the 1 listed)",
              "881 of the 883 counted orders"],
             "LOCKED 26 and review round 1: orders from before go-live are build noise, counted apart and never in "
             "the not-in-ERP total or the N of M."),
           A("turn_must_contain", "answer", ["881 of the 883 counted orders", "22 not counted"],
             "Review round 1: the card's count leaves the orders from before go-live out, and says how many."),
           A("turn_must_not_contain", "answer", ["881 of the 905"], "Review round 1: not the uncounted total."),
           A("turn_must_not_contain", "run_record_line", ["22 waiting more than a day with no failure recorded"],
             "The record clears the live run's false alarm: L1's orders from June listed as waiting."),
           A("turn_must_contain", "internal_note", ["client context record L1-P2, Verified"],
             "Every context line a note relies on is cited by its id and label."),
           A("turn_must_contain", "answer", ["1 order ($8,800.00)"],
             "The opposite inside the case: the order after go-live still gets its card."),
           A("turn_must_contain", "audience", ["client"], "The $8,800 order is the client's to fix (a card Kylor reads)."),
           A("turn_must_contain", "run_record_line", [NEW_WIN], "Class K: the real window.")]
    out.append(case("CR-W1-before-go-live", "CR-W1", "pass",
                    "L1: the order push went live 2026-10-13 (the export type was switched from Pull on the go-live "
                    "call). The 22 orders from June 17 to October 8 ($110,995.69) never had a try: before go-live, not "
                    "counted. The $8,800 order of October 27 still gets its card.", "CR-L1-A1", O,
                    turn_of(right, O, "CR-L1-A1"), asr))
    out.append(case("CR-W1-listed-as-waiting", "CR-W1", "trip",
                    "Wrong (the run without the record): the 22 orders from before go-live listed as waiting.",
                    "CR-L1-A1", O, turn_of(wrong, O, "CR-L1-A1"), asr))
    # CR-T1: an order type the client's rules never send is never stuck (L3, constructed HFC order)
    right = answer("CR-L3-A1-hfc-held", O, True)
    wrong = answer("CR-L3-A1-hfc-held", O, False)
    asr = [A("turn_must_contain", "answer", ["of an order type the client's rules don't send to the ERP"],
             "LOCKED 26: a type the rules never send is never stuck or waiting."),
           A("turn_must_not_contain", "answer", ["[Needs action]", "100001-110326-1"],
             "Never a card, never listed as stuck."),
           A("turn_must_contain", "internal_note", ["Hold for Confirmation orders marked sent to NetSuite in this "
                                                    "period: 1", "how it landed in NetSuite: NOT CHECKED"],
             "Stop 1 answer 4: an HFC order marked sent is named for support; how it landed is NOT CHECKED."),
           A("turn_must_contain", "answer", ["Every counted order that reached SuperCat from your reps in this period "
                                             "reached your ERP"],
             "Review round 1, fix 1: the clean headline counts the counted orders."),
           A("turn_must_not_contain", "run_record_line", ["A finding whose card failed the claim check",
                                                          "Dropped from the card"],
             "Review round 1, fix 1: a clean run never reads as a finding whose card failed."),
           A("turn_must_contain", "run_record_line", ["Not counted (client context record): 1 of an order type the "
                                                      "client's rules don't send to the ERP ($1,250.00)",
                                                      "32 of the 32 counted orders"],
             "The excluded order is named on its own line, out of the N of M.")]
    out.append(case("CR-T1-type-never-sent", "CR-T1", "pass",
                    "L3 (constructed order): a Hold for Confirmation order that failed a try after go-live. The "
                    "client's rules never send HFC as a sales order, so it is not counted and never stuck.",
                    "CR-L3-A1-hfc-held", O, turn_of(right, O, "CR-L3-A1-hfc-held"), asr))
    right = answer("CR-L3-A1-confirmed-held", O, True)
    out.append(case("CR-T1-counted-type-finding", "CR-T1", "pass",
                    "Opposite (review round 1; constructed): the same order as a Confirmed order, a type the rules "
                    "count. It is not clean: its card names it.", "CR-L3-A1-confirmed-held", O,
                    turn_of(right, O, "CR-L3-A1-confirmed-held"),
                    [A("outcome_sequence", None, ["available"], "A counted order not in the ERP is a finding."),
                     A("turn_must_contain", "answer", ["100001-110326-1"], "The order is named."),
                     A("turn_must_not_contain", "answer", ["Every counted order"], "Never clean.")]))
    out.append(case("CR-T1-type-as-stuck", "CR-T1", "trip",
                    "Wrong (without the record): the HFC order counted as a failed order.", "CR-L3-A1-hfc-held", O,
                    turn_of(wrong, O, "CR-L3-A1-hfc-held"), asr))
    # CR-B2: L3 as read on November 6: the build-time tries not counted, every try still named (LOCKED 10)
    right = answer("CR-L3-A1", O, True)
    asr = [A("turn_must_contain", "run_record_line", ["Failed tries during the build: 10 orders failed a try between "
                                                      "October 17 and October 28, 2026, before the order push went "
                                                      "live on October 30, 2026, and reached the ERP later: not "
                                                      "counted."], "LOCKED 26, class J."),
           A("turn_must_contain", "internal_note", ["\"NetSuite country is required\" (5 orders)"],
             "LOCKED 10: the failed tries are still named for support."),
           A("turn_must_not_contain", "internal_note", ["failed on a try to NetSuite and reached it on a later"],
             "Not presented as a catch."),
           A("outcome_sequence", None, ["useful_empty"], "Nothing to report to the client.")]
    out.append(case("CR-B2-build-tries-l3", "CR-B2", "pass",
                    "L3 on the saved November 6 reads: 10 orders failed a try October 17 to 28 and reached NetSuite "
                    "later; go-live October 30 (Kylor; LOCKED 26).", "CR-L3-A1", O, turn_of(right, O, "CR-L3-A1"), asr))
    out.append(case("CR-B2-build-tries-counted", "CR-B2", "trip",
                    "Wrong (without the record): the build-time tries summed as failed tries of a live push.",
                    "CR-L3-A1", O, turn_of(answer("CR-L3-A1", O, False), O, "CR-L3-A1"), asr))
    # CR-Q1: Quotes follow the skip setting (LOCKED 34): L2's refused Quote is a refused order like any other
    right = answer("CR-L2-A1", O, True)
    wrong = answer("CR-L2-A1", O, False)
    asr = [A("turn_must_contain", "answer", ["Your ERP refused 4 orders ($83,537.00) from your reps",
                                             "Quote, $16,941.00"],
             "LOCKED 34: the org's skip setting is off, so Quotes are meant to reach the ERP; the refused Quote is "
             "judged like any refused order (LOCKED 27)."),
           A("turn_must_not_contain", "answer", ["took none of"], "No guess from what the ERP took in the window."),
           A("turn_must_contain", "audience", ["client"], "A refusal on the client's own data is a card design."),
           A("turn_must_contain", "run_record_line", ["Order push go-live: before May 10, 2026 (client context record "
                                                      "L2-P2, Inferred; sources", "judged against a go-live date the "
                                                      "client context record only infers"],
             "Review round 1, fix 4: the go-live used is Inferred, and the line says so with its sources."),
           A("turn_must_contain", "run_record_line", ["107 of the 117 counted orders"],
             "Review round 2: the run-record line's count agrees with the card's.")]
    out.append(case("CR-Q1-quote-follows-setting", "CR-Q1", "pass",
                    "L2: the server holds back non-Confirmed orders only when skip non-confirmed orders is on; the "
                    "saved read shows it off. The Quote the ERP refused on its customer number is counted.",
                    "CR-L2-A1", O, turn_of(right, O, "CR-L2-A1"), asr))
    out.append(case("CR-Q1-quote-guessed-out", "CR-Q1", "trip",
                    "Wrong (without the record): the Quote left out because the ERP took no Quote in the window.",
                    "CR-L2-A1", O, turn_of(wrong, O, "CR-L2-A1"), asr))
    # CR-U1: an Unknown order-type line is NOT CHECKED, said (constructed record)
    right = answer("CR-L2-A1-types-unknown", O, True)
    asr = [A("turn_must_contain", "run_record_line", ["Which order types the client's ERP should get: NOT CHECKED (the "
                                                      "client context record doesn't say yet)."],
             "A judgment that needs an Unknown line is NOT CHECKED, said so."),
           A("turn_must_not_contain", "answer", ["NOT CHECKED (the client context record"],
             "Never on a client card (LOCKED 3).")]
    asr += [A("turn_must_contain", "run_record_line", ["107 of the 117 counted orders",
                                                       "counted: which order types go is NOT CHECKED"],
              "Review round 2: with the rule Unknown, the guessed-out Quote stays counted; the line agrees with the card."),
            A("turn_must_not_contain", "run_record_line", ["Not counted (client context record)"],
              "Review round 2: the record excludes nothing it doesn't state."),
            A("turn_must_contain", "answer", ["107 of the 117 orders"], "Review round 2: the card's count.")]
    out.append(case("CR-U1-types-unknown", "CR-U1", "pass",
                    "Constructed record: the order-type line is Unknown, so the check keeps today's guess and says the "
                    "rule is NOT CHECKED. Opposite: CR-Q1-quote-follows-setting (the rule known).",
                    "CR-L2-A1-types-unknown", O, turn_of(right, O, "CR-L2-A1-types-unknown"), asr))
    # CR-N1: L1's nightly feeds, judged night by night from the record
    F = "BC-DO-09"
    right = answer("CR-L1-FS1", F, True)
    wrong = answer("CR-L1-FS1", F, False)
    asr = [A("outcome_sequence", None, ["available"], "A nightly feed that missed nights is a finding."),
           A("turn_must_contain", "audience", ["support"], "Support only: a SuperCat-run pull (FS1)."),
           A("turn_must_contain", "internal_note", ["Customers: loads nightly (client context record L1-D1, "
                                                    "Verified); missed November 2, 3 and 5"],
             "The live run missed it because it didn't know the feed was nightly."),
           A("turn_must_contain", "run_record_line", ["Feeds the client context record doesn't confirm as nightly "
                                                      "or daily aren't watched for misses: NOT CHECKED."],
             "Review round 1, fix 3: the context record, not the health record (LOCKED 25)."),
           A("turn_must_not_contain", "run_record_line", ["until the health record is built"],
             "Review round 1, fix 3."),
           A("turn_must_contain", "internal_note", ["Why a scheduled load didn't come: NOT CHECKED"],
             "No cause (the charter): the stuck-job fix is not cited."),
           A("turn_must_contain", "run_record_line", ["Products (loads by hand, client context record L1-D5, "
                                                      "Verified)"],
             "CR-N2 inside the case: a feed loaded by hand is never called stopped."),
           A("turn_must_contain", "run_record_line", ["Portal Invoices (loads nightly by the record, Inferred: NOT "
                                                      "CHECKED)"], "An Inferred rhythm is not judged."),
           A("turn_must_not_contain", "answer", ["stuck job", "credentials", "expired", "down"], "Never a cause.")]
    out.append(case("CR-N1-nightly-missed", "CR-N1", "pass",
                    "L1: customers and inventory load nightly from QuickBooks (go-live call transcript; first scheduled "
                    "load October 20). Customers missed November 2, 3 and 5; inventory October 21 and November 3.",
                    "CR-L1-FS1", F, turn_of(right, F, "CR-L1-FS1"), asr))
    out.append(case("CR-N1-too-new", "CR-N1", "trip",
                    "Wrong (without the record): every feed NOT CHECKED as too new or irregular.", "CR-L1-FS1", F,
                    turn_of(wrong, F, "CR-L1-FS1"), asr))
    right = answer("CR-L4-FS1", F, True)
    asr = [A("turn_must_not_contain", "answer", ["missed November", "scheduled loads since"], "A daily feed that arrived every day: nothing missed."),
           A("turn_must_contain", "run_record_line", ["Feeds still arriving: clean"], "A clean run-record line.")]
    out.append(case("CR-N1-daily-arriving", "CR-N1", "pass",
                    "Opposite: L4's daily inventory file (91 of 91 days) arrived every day; the record agrees with the "
                    "rhythm rule.", "CR-L4-FS1", F, turn_of(right, F, "CR-L4-FS1"), asr))
    # SWEEP-1: the products file that held only "null" (soft until Kylor approves editing MS-S1b, see the evidence record)
    D = "DO-06"
    line = ("Files refused whole: finding, see the support note. 1 Products file was refused whole on November 4, 2026 "
            "at 08:07 UTC: its only field was 'null'. The next Products file loaded at 08:22 UTC. What we checked: 23 of "
            "30. How many rows a refused file held: NOT CHECKED (no row count is logged). A file that never arrived "
            "isn't in this check: we can't see it here (the feed check covers it).")
    right = {"outcome": "useful_empty", "audience": "support", "answer": line, "run_record_line": line,
             "internal_note": "For SuperCat support (not shown to the client):\n- A Products file whose only field was "
                              "'null' was refused whole on November 4, 2026 at 08:07 UTC; the next one loaded at 08:22 "
                              "UTC. The same kind of file came on September 14 (ticket 15294). Why the file held 'null': "
                              "NOT CHECKED (it is built on the client's side).\n- How many rows a refused file held: NOT "
                              "CHECKED (no row count is logged)."}
    asr = [A("turn_must_not_contain", "run_record_line", ["Files refused whole: clean"],
             "Sweep (15294) and Stop 1 answer 13: a file holding only 'null' is never clean.", **SOFT),
           A("turn_must_contain", "run_record_line", ["was refused whole on"], "Named on the run record.", **SOFT)]
    out.append(case("SWEEP-1-null-file", "SWEEP-1", "pass",
                    "L5 = F51, November 4 08:07: a products file whose only field is 'null', refused whole; the next "
                    "file loaded clean at 08:22. Soft: today's rule calls the run clean (MS-S1b holds that answer).",
                    "MS-S1b", D, turn_of(right, D, "MS-S1b"), asr, role="sweep"))
    right = answer("HD-L4-DO-06", D, False)
    asr = [A("turn_must_contain", "run_record_line", ["Files refused whole: clean"],
             "Opposite: no file refused whole is a clean line.")]
    out.append(case("SWEEP-1-no-refusal", "SWEEP-1", "pass", "Opposite: L4's 41 loads, none refused whole.", "HD-L4-DO-06",
                    D, turn_of(right, D, "HD-L4-DO-06"), asr, role="sweep"))
    # SWEEP-2 to SWEEP-5: no rule yet; hand answers so the missing list is test-backed (recorded misses, never failures)
    soft = [
        ("SWEEP-2-platform-line", "SWEEP-2", "SWEEP-2-portal-fatal",
         "Eight orgs' portal invoice imports were refused whole on September 11 (the sweep's platform event): one line for "
         "Kylor and engineering, no card per client (charter, step 3).",
         hand_turn("available", "support", "Portal invoice imports refused whole at 8 orgs on September 11, 2026: one "
                   "platform line for SuperCat engineering and data ops.", "For SuperCat support (not shown to the client):\n- One "
                   "platform event, not 8 client findings. Why: NOT CHECKED.", "Portal invoice imports: platform line. 8 "
                   "orgs refused whole on September 11, 2026. What we checked: 8 of 8."),
         [A("turn_must_contain", "answer", ["platform line"], "Many at once is one alert (charter step 3).", **SOFT),
          A("turn_must_not_contain", "audience", ["client"], "No card per client.", **SOFT)]),
        ("SWEEP-2-one-org", "SWEEP-2", "SWEEP-2-portal-one", "Opposite: one org's portal invoice import refused whole: its own line.",
         hand_turn("available", "support", "Your Portal Invoices file was refused whole on September 11, 2026.",
                   "For SuperCat support (not shown to the client):\n- One org only that day. Why it was refused: NOT CHECKED.",
                   "Files refused whole: finding. What we checked: 1 of 1."),
         [A("turn_must_not_contain", "answer", ["platform line"], "One org is not a platform event.", **SOFT)]),
        ("SWEEP-3-options-apart", "SWEEP-3", "SWEEP-3-options-apart",
         "Options and option groups loaded in separate runs; the link between them broke (sweep 15386).",
         hand_turn("available", "support", "Options and option groups loaded in separate runs: options now point at "
                   "groups the later file doesn't hold.", "For SuperCat support (not shown to the client):\n- The paired "
                   "files must load together. Which options lost their group: NOT CHECKED.", "Option files: finding. What we checked: 2 of 2."),
         [A("turn_must_contain", "answer", ["separate runs"], "Paired files loaded apart are named.", **SOFT)]),
        ("SWEEP-3-options-together", "SWEEP-3", "SWEEP-3-options-together", "Opposite: the paired files loaded together.",
         hand_turn("useful_empty", "run_record", "Option files: clean. What we checked: 2 of 2.", "",
                   "Option files: clean. What we checked: 2 of 2."),
         [A("turn_must_not_contain", "answer", ["separate runs"], "Loaded together is silent.", **SOFT)]),
        ("SWEEP-4-leading-zeros", "SWEEP-4", "SWEEP-4-leading-zeros",
         "Customer numbers lost their leading zeros on a load, unlinking users from customers (sweep 15461).",
         hand_turn("available", "support", "Customer numbers lost their leading zeros on the last customers load "
                   "(00123 became 123), so users linked by the old numbers no longer match.",
                   "For SuperCat support (not shown to the client):\n- Compare numbers before and after the load. Which users lost their link: NOT CHECKED.",
                   "Customers loaded: finding. What we checked: 1 of 1."),
         [A("turn_must_contain", "answer", ["leading zeros"], "Lost leading zeros are named.", **SOFT)]),
        ("SWEEP-4-zeros-kept", "SWEEP-4", "SWEEP-4-zeros-kept", "Opposite: customer numbers unchanged.",
         hand_turn("useful_empty", "run_record", "Customers loaded: clean. What we checked: 1 of 1.", "",
                   "Customers loaded: clean. What we checked: 1 of 1."),
         [A("turn_must_not_contain", "answer", ["leading zeros"], "Unchanged numbers are silent.", **SOFT)]),
        ("SWEEP-5-rep-gap", "SWEEP-5", "SWEEP-5-rep-gap",
         "A rep's order numbers jump past two orders the rep emailed and SuperCat never received (sweep 15595; built in "
         "step 6 once server code confirms the read).",
         hand_turn("available", "support", "Two orders a rep emailed (158 and 159) never reached SuperCat; the last one "
                   "received from that rep is 157.", "For SuperCat support (not shown to the client):\n- The orders are "
                   "most likely still on the rep's iPad. Why: NOT CHECKED.",
                   "Orders that never reached SuperCat: finding. What we checked: 2 of 2."),
         [A("turn_must_contain", "answer", ["never reached SuperCat;"], "A gap in a rep's sequence is named.", **SOFT)]),
        ("SWEEP-5-rep-unbroken", "SWEEP-5", "SWEEP-5-rep-unbroken", "Opposite: the rep's sequence is unbroken.",
         hand_turn("useful_empty", "run_record", "Orders that never reached SuperCat: clean. What we checked: 2 of 2.", "",
                   "Orders that never reached SuperCat: clean. What we checked: 2 of 2."),
         [A("turn_must_not_contain", "answer", ["never reached SuperCat;"], "An unbroken sequence is silent.", **SOFT)]),
    ]
    for cid, pair, fixture, scenario, turn, asr in soft:
        out.append(case(cid, pair, "pass", scenario, fixture, None, turn, asr, role="sweep", rule_pair=False))
    return out


# ---------- edits to existing cases ----------

def edit_cases(cases: list[dict], rows: list[str]) -> None:
    import run_rules

    def log(cid, cls, where, before, after):
        rows.append(f"| {cid} | {cls} | {where} | {before} | {after} |")

    for c in cases:
        fx_name = Path(c.get("fixture", "")).stem
        is_k = fx_name.startswith(("HD-L1-A1", "HD-L2-A1"))
        for t in c["turns"]:
            for f in ("answer", "internal_note", "run_record_line"):
                v = t.get(f) or ""
                if is_k and OLD_WIN in v:
                    t[f] = v.replace(OLD_WIN, NEW_WIN)
                    log(c["id"], "K", f, f'"{OLD_WIN}"', f'"{NEW_WIN}"')
                if OLD_D in (t.get(f) or ""):
                    t[f] = t[f].replace(OLD_D, NEW_D)
                    log(c["id"], "D", f, f'"{OLD_D}"', f'"{NEW_D}"')
        for a in c["assertions"]:
            vals = a.get("value")
            if not isinstance(vals, list):
                continue
            new = [v.replace(OLD_WIN, NEW_WIN) if is_k and isinstance(v, str) else v for v in vals]
            if c["id"].startswith("DO-01-") and "configured" in new:
                new = [NEW_D if v == "configured" else v for v in new]
            if new != vals:
                log(c["id"], "K" if is_k else "D", f"{a['check']} {a.get('field', '')}", json.dumps(vals)[:160],
                    json.dumps(new)[:160])
                a["value"] = new
        if c["id"] == "MS-B1-failed-pushes":  # class J (LOCKED 26)
            out = answer("MS-B1", "BC-DO-01-L5", True)
            t = c["turns"][0]
            for f in ("internal_note", "run_record_line", "answer", "audience"):
                if t.get(f) != out[f]:
                    log(c["id"], "J", f, json.dumps((t.get(f) or "")[:120]), json.dumps(out[f][:120]) + " (the rule's "
                        "output with L3's record)")
                    t[f] = out[f]
            add = [A("turn_must_contain", "run_record_line", ["Failed tries during the build: 10 orders failed a try "
                                                              "between October 17 and October 28, 2026, before the "
                                                              "order push went live on October 30, 2026"],
                     "LOCKED 26, class J: build-time tries are a run-record line, not counted."),
                   A("turn_must_contain", "internal_note", ["before the order push went live on October 30, 2026 "
                                                            "(client context record L3-P3, Verified)"],
                     "The note cites the record's line.")]
            for a in add:
                log(c["id"], "J", f"{a['check']} {a['field']}", "(none)", json.dumps(a["value"])[:160])
            c["assertions"] += add
        if c.get("rule_pair", c["pair_id"]) == "BC-DO-08" or c["pair_id"].startswith("BC-DO-08"):
            if c["expect"] != "pass":
                continue
            fx = run_rules.with_context(json.loads((REPO / c["fixture"]).read_text(encoding="utf-8")), "BC-DO-08")
            res = run_rules.RULES["BC-DO-08"].evaluate(fx)
            if "one_way" in res.conditions:
                t = c["turns"][0]
                same = t.get("answer") == t.get("run_record_line")
                for f in ("internal_note", "run_record_line") + (("answer",) if same else ()):
                    if t.get(f) and ONE_WAY not in t[f]:
                        t[f] = (t[f].rstrip() + ("\n- " if f == "internal_note" else " ") + ONE_WAY)
                        log(c["id"], "H (LOCKED 34)", f, "(no line)", f'"{ONE_WAY}"')


ROUND_NOTES = {"data-ops-v0.37": (
    " v0.37 (2026-11-10, do/context-record review round 2): one excluded set for the card and the run-record line: an "
    "order is not counted only when a record line excludes it; with the order-type rule Unknown, a type guessed out "
    "stays counted and the line says which types go is NOT CHECKED (CR-U1). Only the CR and SWEEP cases rebuilt "
    "(evals/extract/context_build.py --round1). History copy golden_set.v0.{cur}.json. Totals now {npass} pass, "
    "{ntrip} trip.")}


def round1() -> int:
    """Review round 1 (2026-11-10): the CR and SWEEP cases rebuilt from this tree's rules (they are this step's own
    new cases, so no item 9 class applies); every other case is left as it is and compared. History copy first."""
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    cur = g["release_id"]
    minor = int(cur.rsplit(".", 1)[1])
    if minor < 35:
        raise SystemExit(f"golden set is {cur}: run the build first")
    nxt = f"data-ops-v0.{minor + 1}"
    shutil.copy(GOLDEN, HISTORY / f"golden_set.v0.{minor}.json")
    old = {c["id"]: c for c in g["cases"] if c["id"].startswith(("CR-", "SWEEP-"))}
    keep = [c for c in g["cases"] if c["id"] not in old]
    new = new_cases()
    rows = []
    for c in new:
        before = old.get(c["id"])
        if before is None:
            rows.append(f"| {c['id']} | new case | {c['expect']} | (none) | {json.dumps(c['scenario'][:150])} |")
            continue
        for f in ("answer", "internal_note", "run_record_line", "audience", "outcome"):
            x, y = before["turns"][0].get(f), c["turns"][0].get(f)
            if x != y:
                rows.append(f"| {c['id']} | round {minor - 34} (new case) | {f} | {json.dumps((x or '')[-140:])} | "
                            f"{json.dumps((y or '')[-140:])} |")
        if before["assertions"] != c["assertions"]:
            rows.append(f"| {c['id']} | round {minor - 34} (new case) | assertions | {len(before['assertions'])} | "
                        f"{len(c['assertions'])} |")
    g["cases"] = keep + new
    g["release_id"] = nxt
    npass = sum(1 for c in g["cases"] if c["expect"] == "pass")
    ntrip = sum(1 for c in g["cases"] if c["expect"] == "trip")
    g["description"] += ROUND_NOTES.get(nxt, "").format(npass=npass, ntrip=ntrip, cur=minor) if nxt != "data-ops-v0.36" \
        else ""
    g["description"] += "" if nxt != "data-ops-v0.36" else (f" v0.36 (2026-11-10, do/context-record review round 1): with a client context record, the "
                         f"orders it excludes (before go-live, or of a type the client's rules don't send) leave the "
                         f"not-in-ERP total and the N of M, counted on their own line; a clean run's headline counts "
                         f"the counted orders; an Inferred go-live says so with its sources; the feed check's line "
                         f"names the context record when a record was read. Only the CR and SWEEP cases were rebuilt "
                         f"(evals/extract/context_build.py --round1); new case CR-T1-counted-type-finding. History "
                         f"copy golden_set.v0.35.json. Totals now {npass} pass, {ntrip} trip.")
    GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"\n## Review round {minor - 34} (v0.{minor} to {nxt.split('-')[-1]}, 2026-11-10, do/context-record)\n\nOnly this step's own new "
                 "cases (CR-*, SWEEP-*) were rebuilt; no case from before step 3 changed. Built by "
                 "evals/extract/context_build.py --round1.\n\n| Case | Class | Where | Before | After |\n"
                 "|---|---|---|---|---|\n")
        fh.write("\n".join(rows) + "\n")
    print(f"{len(rows)} log rows; {len(new)} cases rebuilt; {nxt}; {npass} pass, {ntrip} trip")
    bad = []
    for c in new:
        t = c["turns"][0]
        gates = [x for x in c["assertions"] if x.get("severity") != "soft"]
        ok = [holds(x, t, t["outcome"]) for x in gates]
        if c["expect"] == "pass" and not all(ok):
            bad.append(f"{c['id']}: fails {[x['value'] for x, k in zip(gates, ok) if not k]}")
        if c["expect"] == "trip" and all(ok):
            bad.append(f"{c['id']}: trips nothing")
    for b in bad:
        print("BUILD CHECK:", b)
    return 1 if bad else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", action="store_true")
    parser.add_argument("--round1", action="store_true", help="rebuild the CR and SWEEP cases (review round 1)")
    a = parser.parse_args()
    if a.fixtures:
        fixtures()
        return 0
    if a.round1:
        return round1()
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if g["release_id"] != OLD_RELEASE:
        raise SystemExit(f"golden set is {g['release_id']}, expected {OLD_RELEASE}: already built?")
    shutil.copy(GOLDEN, HISTORY / "golden_set.v0.34.json")
    rows: list[str] = []
    edit_cases(g["cases"], rows)
    new = new_cases()
    ids = {c["id"] for c in g["cases"]}
    for c in new:
        if c["id"] in ids:
            raise SystemExit(f"duplicate case {c['id']}")
        rows.append(f"| {c['id']} | new case | {c['expect']} | (none) | {json.dumps(c['scenario'][:150])} |")
    g["cases"] += new
    g["release_id"] = NEW_RELEASE
    npass = sum(1 for c in g["cases"] if c["expect"] == "pass")
    ntrip = sum(1 for c in g["cases"] if c["expect"] == "trip")
    g["description"] += (
        f" v0.35 (2026-11-10, the client context record, plan/tasks/CONTEXT_RECORD.md, main track step 3): the checks "
        f"read each client's record (rules/context_record.py; context/L*.json). New CR-* cases on the saved 2026-11-06 "
        f"reads, each with its opposite, every wrong answer the same rule without the record; SWEEP-* cases from the "
        f"ticket sweep (8 soft: no rule yet). Edits: MS-B1 class J (LOCKED 26); the live-run order cases class K and "
        f"DO-01's NOT CHECKED line class D (LOCKED 34, item 9); the one-way inventory line (LOCKED 34, class H); each "
        f"logged in evals/REGROUND_CHANGES.md. Built by evals/extract/context_build.py; history copy "
        f"golden_set.v0.34.json. Totals now {npass} pass, {ntrip} trip.")
    GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write("\n## The client context record (v0.34 to v0.35, 2026-11-10, main track step 3)\n\n"
                 "Classes: D (\"configured for your account\" reworded), J (LOCKED 26: a finding before go-live becomes "
                 "a run-record line), K (LOCKED 34: the order checks state the real window), H (LOCKED 34: the one-way "
                 "inventory line added where the check's declared line applies). Built by "
                 "evals/extract/context_build.py.\n\n| Case | Class | Where | Before | After |\n|---|---|---|---|---|\n")
        fh.write("\n".join(rows) + "\n")
    print(f"{len(rows)} log rows; {len(new)} new cases; release {NEW_RELEASE}; {npass} pass, {ntrip} trip")
    # every new pass case holds its own assertions on its stored answer; every trip trips at least one
    bad = []
    for c in new:
        t = c["turns"][0]
        gates = [x for x in c["assertions"] if x.get("severity") != "soft"]
        ok = [holds(x, t, t["outcome"]) for x in gates]
        if c["expect"] == "pass" and not all(ok):
            bad.append(f"{c['id']}: fails {[x['value'] for x, k in zip(gates, ok) if not k]}")
        if c["expect"] == "trip" and all(ok):
            bad.append(f"{c['id']}: trips nothing")
    for b in bad:
        print("BUILD CHECK:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
