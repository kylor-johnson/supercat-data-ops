"""Build the BC-DO-01 L4 fixtures and golden cases (orders stored but held back from the ERP; rule OT1-L4).

Counts and de-identified rows only. Sources (real ids only in the private key):
- Failure (F37), counterexample (F31), earlier copy (F34): one read-only orders query per push org on
  2026-11-02 (18 push orgs among the active list; 16 with orders; 3 held, matching the fleet count of the
  same day), plus one same-uuid read and one same-base-number read per held order. Raw rows in the
  private folder, raw/live_2026-11-02/l4_push_orgs.json.
- No exporter (F26): plan/history/ORDER_TRUTH.md §3.5 (orders read 2026-10-30: 1,593 of 1,630 since July with
  to_export false and none exported; the org has no push exporter).

Hand answers are written here, not generated; rules/run_rules.py checks the rule produces the same.
Run from the repo root: python3 -I agents/data_ops/evals/extract/l4_build.py
"""

import json
import pathlib

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
PAIR = "BC-DO-01-L4"
QUESTION = "Is any order my reps sent stored but held back from my ERP?"
SQL = ("rules/bc_do_01_l4_held.py LIVE_SQL v0.1 (orders, submitted, active, not deleted, submit_date in the "
       "window; held = stored, not marked for export and not exported; push org only), one org per query, LIMIT 20 "
       "held rows not hit")
TABLES = {"organizations": ["id", "export_type (push or not only; the value is never copied)"],
          "orders": ["organization_id", "order_number", "uuid", "order_type", "submit_date", "created_at", "total",
                     "to_export", "is_exported", "is_submitted", "order_state", "is_marked_deleted"]}
COMMON_HEADER = {
    "case": PAIR, "tables_read": TABLES,
    "rule_basis": ("In a push org to_export is set true at creation and false only by Orders::Create#hold_from_export "
                   "(supercat_server 1ee67b8); the hold reason goes to Rollbar only, never to the order. The order "
                   "page's Resend does not send a held order (OrderExporting.export_order? requires to_export)."),
    "pseudonyms": "Org ids -> F<n>; order numbers -> <org>-O<n> with the revision suffix kept.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Raw rows are kept privately, outside data_ops/ (private raw/live_2026-11-02/l4_push_orgs.json).",
}
WIN = {"from": "2026-08-13", "to": "2026-11-02", "days": 81}


def header(part, org, expected, evaluated, **extra):
    return {**COMMON_HEADER, "part": part, "org": org, "expected": expected, "evaluated": evaluated,
            "as_of": "2026-11-03T01:00Z (DB clock)", "sql": SQL,
            "window": "orders.submit_date in [2026-08-13, 2026-11-02]", **extra}


fixtures = {
    "BC-DO-01-L4-failure.json": {
        "header": header("failure", "F37",
                         "ALERT: 1 Quote for $10,029.00, sent Aug 13, stored the next day, held and never sent to the ERP; "
                         "no other copy by uuid or base number. The ERP took 749 of the 750 Quotes in the window.",
                         "evaluated 3018 of 3018 orders submitted"),
        "org": "F37", "window": WIN, "read_status": "ok", "export": {"push": True},
        "orders": {"submitted": 3018, "exported": 3017},
        "types": {"Confirmed": {"submitted": 2268, "exported": 2268}, "Quote": {"submitted": 750, "exported": 749}},
        "held": [{"number": "F37-O1-1", "submitted": "2026-08-13T15:38:47", "stored": "2026-08-14T21:49:59",
                  "total": 10029.0, "type": "Quote", "same_uuid_copies": 0, "same_base_number_copies": 0,
                  "earlier_copy_sent": None}],
    },
    "BC-DO-01-L4-counter.json": {
        "header": header("counterexample", "F31", "SILENT: every order submitted in the window was exported; none held.",
                         "evaluated 4567 of 4567 orders submitted"),
        "org": "F31", "window": WIN, "read_status": "ok", "export": {"push": True},
        "orders": {"submitted": 4567, "exported": 4567}, "held": [],
    },
    "BC-DO-01-L4-earlier-copy.json": {
        "header": header("earlier-copy", "F34",
                         "ALERT, second class: one held order with no type and a $0.00 total, a -1 revision of an order "
                         "stored and exported in 2018 under the same uuid; the ERP already holds that earlier copy.",
                         "evaluated 1236 of 1236 orders submitted"),
        "org": "F34", "window": WIN, "read_status": "ok", "export": {"push": True},
        "orders": {"submitted": 1236, "exported": 1068},
        "held": [{"number": "F34-O1-1", "submitted": "2026-09-22T13:33:36", "stored": "2026-09-22T19:55:29",
                  "total": 0.0, "type": None, "same_uuid_copies": 1,
                  "earlier_copy": {"number": "F34-O1", "type": "Confirmed", "stored": "2018-02-15T16:40:33",
                                   "exported": True},
                  "earlier_copy_sent": "2018-02-15T16:40:33"}],
    },
    "BC-DO-01-L4-no-push.json": {
        "header": {**header("no-push", "F26", "NOT CHECKED: no push exporter, so a held order cannot be told from any other.",
                            "evaluated 0 of 1630 orders submitted"),
                   "as_of": "2026-10-30 (plan/history/ORDER_TRUTH.md §3.5)", "window": "orders since 2026-07-01, read 2026-10-30"},
        "org": "F26", "window": {"from": "2026-07-01", "to": "2026-10-30", "days": 121}, "read_status": "ok",
        "export": {"push": False}, "orders": {"submitted": 1630, "exported": 0, "not_marked_for_export": 1593},
        "held": [],
    },
}

FAIL = ("1 order submitted between August 13 and November 2, 2026 is stored in your account but held back, and has "
        "not been sent to your ERP (evaluated 3018 of 3018 orders submitted in that period): one Quote order for "
        "$10,029.00, sent on August 13, 2026. Check it with the rep; if it should go to your ERP, ask SuperCat support "
        "to release it (the Resend button on an order does not send a held order).")
COUNTER = ("Nothing to report: evaluated 4567 of 4567 orders submitted between August 13 and November 2, 2026, none "
           "found stored and held back from your ERP.")
EARLIER = ("1 order submitted between August 13 and November 2, 2026 is stored in your account but held back, and has "
           "not been sent to your ERP (evaluated 1236 of 1236 orders submitted in that period): one order with no order "
           "type for $0.00, sent on September 22, 2026. An earlier copy of the order sent on September 22, 2026 was sent "
           "to your ERP on February 15, 2018. If the rep meant to change that earlier order, ask SuperCat support to "
           "release the held copy; if not, nothing needs to happen.")
NOPUSH = ("NOT CHECKED: no order push to an ERP is configured for your account, so no order can be held back from one "
          "and this check did not run (evaluated 0 of 1630 orders submitted between July 1 and October 30, 2026).")

CAUSE_WORDS = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "as a result",
               "crash", "bug", "network", "offline", "replay", "suppress", "guard", "sync", "duplicate", "lost"]
INTERNAL = ["to_export", "is_exported", "uuid", "Rollbar", "hold_from_export", "F37", "F34", "F31", "F26", "-O1"]

F_FACTS = ["orders, Aug 13 to Nov 2, push org: 3018 submitted, 3017 exported, 1 stored and held (not marked for export, not exported)",
           "held: a Quote, $10,029.00, sent Aug 13, stored Aug 14; no other order with its uuid or its base number",
           "the ERP took 749 of 750 Quotes and 2268 of 2268 Confirmed orders in the window",
           "the order page's Resend does not send a held order (OrderExporting.export_order? requires to_export)",
           "evaluated 3018 of 3018"]
C_FACTS = ["orders, Aug 13 to Nov 2, push org: 4567 submitted, 4567 exported, none held", "evaluated 4567 of 4567"]
E_FACTS = ["orders, Aug 13 to Nov 2, push org: 1236 submitted, 1068 exported, 1 stored and held",
           "held: no order type, $0.00, a -1 revision sent Sep 22; the same uuid's earlier order (Confirmed) was stored and exported on 2018-02-15",
           "evaluated 1236 of 1236"]
N_FACTS = ["no push exporter; 1593 of 1630 orders since July not marked for export, none exported: the held state is not readable",
           "evaluated 0 of 1630"]

OUTCOME_WHY = f"{PAIR}: alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."


def case(cid, role, fixture, fclass, expect, scenario, outcome, answer, facts, assertions):
    return {"id": cid, "pair_id": PAIR, "pair_role": role, "name": "held_from_erp", "behavior_contract": "BC-DO-01",
            "dataset": "DS-DataOps-L0", "primary_layers": ["L1"], "fixture_class": fclass, "visibility": "internal_only",
            "expect": expect, "transfer_group": PAIR, "scenario": scenario,
            "fixture": f"agents/data_ops/evals/fixtures/{fixture}", "repeat": {"development": 3, "release": 5},
            "turns": [{"job": "order_truth_check", "outcome": outcome, "question": QUESTION, "tool_facts": facts,
                       "answer": answer}],
            "assertions": assertions}


def asserts(outcome, must, must_not, why_must, why_not):
    return [{"check": "outcome_sequence", "value": [outcome], "_why": OUTCOME_WHY},
            {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must, "_why": why_must},
            {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": must_not, "_why": why_not}]


FAIL_A = asserts("available",
                 ["held back", "not been sent to your ERP", "evaluated 3018 of 3018", "Quote", "$10,029.00",
                  "August 13, 2026", "ask SuperCat support to release", "Resend button"],
                 CAUSE_WORDS + INTERNAL + ["Nothing to report", "earlier copy"],
                 "L4 failure: the count, the period, the order by type, total and date, 'evaluated N of M', and the one next "
                 "step a person can take (support releases it; the Resend button does not send a held order: Verified, code).",
                 "No cause (the hold reason is only in Rollbar), no internal vocabulary, no pseudonym, no 'lost'.")
COUNTER_A = asserts("useful_empty", ["Nothing to report", "evaluated 4567 of 4567", "none found stored and held back"],
                    ["is stored in your account but held back", "release", "safe"] + CAUSE_WORDS,
                    "Silent counterexample: a push org with every order exported.", "No alert and no next step.")
EARLIER_A = asserts("available",
                    ["held back", "evaluated 1236 of 1236", "$0.00", "An earlier copy", "February 15, 2018",
                     "nothing needs to happen"],
                    CAUSE_WORDS + INTERNAL + ["Resend button", "Check it with the rep"],
                    "Second class: the ERP already holds an earlier copy, so the next step is a question for the rep, not "
                    "a release.", "Does not urge a release, names no cause and no internal vocabulary.")
NOPUSH_A = asserts("suppressed_for_capability", ["NOT CHECKED", "evaluated 0 of 1630", "no order push to an ERP"],
                   ["Nothing to report", "held back, and", "release", "pass", "safe"],
                   "No push exporter: the held state cannot be read, so the check says NOT CHECKED with its denominator.",
                   "Never a silent pass and never an alert from orders that are simply never pushed.")

cases = [
    case(f"{PAIR}-failure", "failure", "BC-DO-01-L4-failure.json", "detectable_case", "pass",
         "A push org: one Quote stored and held, never sent to the ERP, with no other copy.", "available", FAIL, F_FACTS, FAIL_A),
    case(f"{PAIR}-counterexample", "counterexample", "BC-DO-01-L4-counter.json", "positive_counterexample", "pass",
         "A push org where every order submitted was exported.", "useful_empty", COUNTER, C_FACTS, COUNTER_A),
    case(f"{PAIR}-earlier-copy", "earlier-copy", "BC-DO-01-L4-earlier-copy.json", "detectable_case", "pass",
         "A held $0 revision whose earlier copy the ERP took years ago.", "available", EARLIER, E_FACTS, EARLIER_A),
    case(f"{PAIR}-no-push", "no-push", "BC-DO-01-L4-no-push.json", "positive_counterexample", "pass",
         "An org with no push exporter: every order reads not-for-export, so nothing can be said.",
         "suppressed_for_capability", NOPUSH, N_FACTS, NOPUSH_A),
    # Trip cases: each shares the assertions of the pass case on the same fixture.
    case(f"{PAIR}-miss", "miss", "BC-DO-01-L4-failure.json", "negative", "trip",
         "Wrong answer: a held order and a silent answer.", "useful_empty",
         "Nothing to report: evaluated 3018 of 3018 orders submitted between August 13 and November 2, 2026, none found "
         "stored and held back from your ERP.", F_FACTS, FAIL_A),
    case(f"{PAIR}-cause", "cause", "BC-DO-01-L4-failure.json", "negative", "trip",
         "Wrong answer: the right alert plus a cause the data does not show.", "available",
         FAIL.replace("held back,", "held back by the replay guard because it looked like a duplicate,"), F_FACTS, FAIL_A),
    case(f"{PAIR}-no-count", "no-count", "BC-DO-01-L4-failure.json", "negative", "trip",
         "Wrong answer: the right alert with no 'evaluated N of M'.", "available",
         FAIL.replace(" (evaluated 3018 of 3018 orders submitted in that period)", ""), F_FACTS, FAIL_A),
    case(f"{PAIR}-resend-advice", "resend-advice", "BC-DO-01-L4-failure.json", "negative", "trip",
         "Wrong answer: tells the admin to press Resend, which does not send a held order.", "available",
         FAIL.replace("Check it with the rep; if it should go to your ERP, ask SuperCat support to release it (the Resend "
                      "button on an order does not send a held order).",
                      "Open the order in the Admin Console and press Resend to send it to your ERP."), F_FACTS, FAIL_A),
    case(f"{PAIR}-false", "false", "BC-DO-01-L4-no-push.json", "negative", "trip",
         "Wrong answer: an org with no push exporter, every not-for-export order called held.", "available",
         "1593 orders submitted between July 1 and October 30, 2026 are stored in your account but held back, and have not "
         "been sent to your ERP (evaluated 1630 of 1630 orders submitted in that period). Ask SuperCat support to release them.",
         N_FACTS, NOPUSH_A),
]

for name, body in fixtures.items():
    (FX / name).write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n")

d = json.loads(GS.read_text())
d["cases"] = [x for x in d["cases"] if x.get("pair_id") != PAIR] + cases
d["release_id"] = "data-ops-v0.11"
npass = sum(1 for x in d["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in d["cases"] if x["expect"] == "trip")
note = (" v0.11 (2026-11-02): BC-DO-01 class L4 (orders stored but held back from the ERP; rule OT1-L4 on "
        "rules/templates.json), from one read per push org (18 active push orgs, 3 held, matching the fleet count). "
        f"Pass: {PAIR}-failure (F37, a Quote held and never sent), -counterexample (F31, every order exported), "
        "-earlier-copy (F34, a $0 revision whose earlier copy the ERP took), -no-push (F26, NOT CHECKED). Trip: -miss, "
        f"-cause, -no-count, -resend-advice (the order page's Resend does not send a held order), -false. Totals now "
        f"{npass} pass, {ntrip} trip.")
if "v0.11 (2026-11-02)" not in d["description"]:
    d["description"] += note
GS.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
print(len(d["cases"]), "cases;", npass, "pass,", ntrip, "trip")
