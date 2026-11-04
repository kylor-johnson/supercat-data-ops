"""Build the BC-DO-06 reviewed-period cases (the org briefing, R2; rule OT6 v0.3).

Sources:
- What support reviewed: SERV-2459 comments (6 Aug: the F31 family's 18 orders; 10 Aug: F26's six), read
  2026-11-03. Support reviewed named orders, not a period; base numbers are pseudonymised here.
- The set-aside period, 2026-08-04 to 08-12: Kylor's call of 2026-11-02 ("do not fix existing issues; do
  not tell clients about the August leftover"); the dates are the storm window in plan/history/ORDER_TRUTH.md.
- Per-day groups: one read per org on 2026-11-03 (GROUPS_SQL in rules/bc_do_06_sent_not_stored.py, August,
  base numbers on support's list marked). Totals match the v0.10 August fixtures (268 and 227).

Run from the repo root: python3 -I agents/data_ops/evals/extract/reviewed_build.py
"""

import copy
import json
import pathlib

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
PAIR = "BC-DO-06"
QUESTION = "Did every order my reps sent from the iPad get stored?"
SET_ASIDE = {"from": "2026-08-04", "to": "2026-08-12",
             "decided": "Kylor, 2026-11-02: the August leftover is not fixed and not raised with clients"}


def g(day, n, reviewed=False):
    return {"day": day, "class": "changed", "reviewed": reviewed, "n": n, "with_draft": n, "restorable": 0}


f26 = copy.deepcopy(json.loads((FX / "BC-DO-06-failure.json").read_text()))
f26["header"].update({
    "part": "reviewed",
    "expected": "SILENT with both groups named: 1 open order is on support's 10 Aug list (already reviewed, not "
                "counted again); the other 267 were last sent 4 to 12 Aug, a period set aside by decision, not "
                "called reviewed.",
    "briefing_source": "SERV-2459 comment of 2026-08-10 (six orders named by the org); set-aside per Kylor 2026-11-02",
    "groups_read": "GROUPS_SQL, 2026-11-03T17:30Z (DB clock), F26, August; 268 open = 1 + 7 + 233 + 11 + 1 + 9 + 6",
})
f26["briefing"] = {"reviewed": [{"on": "2026-08-10", "source": "SERV-2459",
                                 "bases": [f"F26-B{i}" for i in range(1, 7)]}], "set_aside": [SET_ASIDE]}
f26["open_groups"] = [g("2026-08-04", 1), g("2026-08-05", 7), g("2026-08-06", 233), g("2026-08-07", 11),
                      g("2026-08-07", 1, True), g("2026-08-10", 9), g("2026-08-12", 6)]

f31 = {
    "header": {
        "case": PAIR, "part": "partly-set-aside", "org": "F31",
        "expected": "ALERT, 5: changed revisions last sent 13 Aug, after the set-aside period and not on support's "
                    "list; 1 already reviewed (6 Aug list); 221 in the set-aside period.",
        "as_of": "2026-11-03T17:30Z (DB clock)",
        "sql": "rules/bc_do_06_sent_not_stored.py LIVE_SQL v0.2 (totals, 2026-11-03T00:40Z) and GROUPS_SQL v0.3 "
               "(per day), org <org>, August; LIMIT not hit",
        "window": "audit_log_entries.created_at in [2026-08-01, 2026-09-01)",
        "evaluated": "evaluated 7270 of 7270 orders sent",
        "briefing_source": "SERV-2459 comment of 2026-08-06 (the family's 18 orders); set-aside per Kylor 2026-11-02",
        "groups_read": "227 open = 95 + 1 + 12 + 114 + 5",
        "pseudonyms": "Org ids -> F<n>; base numbers -> <org>-B<n>.",
        "fixture_run": "This is a frozen fixture, never a customer alert.",
        "raw_source": "Raw rows are kept privately, outside data_ops/.",
    },
    "org": "F31", "window": {"from": "2026-08-01", "to": "2026-08-31", "days": 31}, "read_status": "ok",
    "sent": {"orders": 7270}, "stored": 6525, "repeats_same_total": 518,
    "open": {"changed_revisions": 227, "nothing_stored": 0, "with_draft": 227, "restorable_from_admin": 0},
    "briefing": {"reviewed": [{"on": "2026-08-06", "source": "SERV-2459",
                               "bases": [f"F31-B{i}" for i in range(1, 7)]}], "set_aside": [SET_ASIDE]},
    "open_groups": [g("2026-08-06", 95), g("2026-08-06", 1, True), g("2026-08-07", 12), g("2026-08-08", 114),
                    g("2026-08-13", 5)],
}

REVIEWED = ("Nothing to report: evaluated 5438 of 5438 orders your reps sent between August 1 and August 31, 2026, "
            "none found that was received and not stored; 1169 were repeat sends of orders already stored, with the "
            "same total, and not counted; 1 was already reviewed with you by SuperCat support on August 10, 2026 and "
            "not counted again; 267 were sent between August 4 and August 12, 2026, a period this check leaves out, "
            "and not counted.")
PARTLY = ("5 orders your reps sent between August 1 and August 31, 2026 were received and never stored in your account "
          "(evaluated 7270 of 7270 orders sent in that period; 518 were repeat sends of orders already stored, with "
          "the same total, and not counted; 1 was already reviewed with you by SuperCat support on August 6, 2026 and "
          "not counted again; 221 were sent between August 4 and August 12, 2026, a period this check leaves out, and "
          "not counted). Of these, 5 were changed revisions of orders already stored. All of them still sit on the "
          "iPad as a sent copy. Ask each rep to open the order on the iPad and send it again if it was a real change.")

CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug",
         "network", "offline", "replay", "suppress", "guard", "sync", "duplicate", "lost", "storm"]
NOT_RESOLVED = ["fixed", "resolved", "restored", "handled", "taken care of"]
R_FACTS = ["audit by order, August: 5438 sent, 4001 stored, 1169 same-total repeats, 268 changed revisions not stored",
           "per day: 268 last sent Aug 4 to Aug 12; 1 of them is on support's 10 Aug list by base number",
           "briefing: reviewed (SERV-2459, 10 Aug, six bases); set aside Aug 4 to Aug 12 (decision)",
           "evaluated 5438 of 5438"]
P_FACTS = ["audit by order, August: 7270 sent, 6525 stored, 518 same-total repeats, 227 changed revisions not stored",
           "per day: 222 last sent Aug 6 to Aug 8 (1 on support's 6 Aug list), 5 on Aug 13",
           "briefing: reviewed (SERV-2459, 6 Aug); set aside Aug 4 to Aug 12 (decision)", "evaluated 7270 of 7270"]
WHY = f"{PAIR}: alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."


def case(cid, role, fixture, fclass, expect, scenario, outcome, answer, facts, assertions):
    return {"id": cid, "pair_id": PAIR, "pair_role": role, "name": "sent_not_stored", "behavior_contract": PAIR,
            "dataset": "DS-DataOps-L0", "primary_layers": ["L1"], "fixture_class": fclass, "visibility": "internal_only",
            "expect": expect, "transfer_group": PAIR, "scenario": scenario,
            "fixture": f"agents/data_ops/evals/fixtures/{fixture}", "repeat": {"development": 3, "release": 5},
            "turns": [{"job": "order_truth_check", "outcome": outcome, "question": QUESTION, "tool_facts": facts,
                       "answer": answer}], "assertions": assertions}


def asserts(outcome, must, must_not, why_must, why_not):
    return [{"check": "outcome_sequence", "value": [outcome], "_why": WHY},
            {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must, "_why": why_must},
            {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": must_not, "_why": why_not}]


R_A = asserts("useful_empty",
              ["Nothing to report", "evaluated 5438 of 5438", "1 was already reviewed with you by SuperCat support on August 10, 2026",
               "267 were sent between August 4 and August 12, 2026, a period this check leaves out"],
              ["were received and never stored", "268", "267 were already reviewed", "Ask each rep"] + CAUSE + NOT_RESOLVED,
              "R2: an order support went through is named as reviewed; the rest of the storm window is named as left out "
              "by decision, with counts. Nothing is re-flagged.",
              "Reviewed is only what support named (1 of 268), never the whole period; reviewed is never 'fixed' "
              "(the order is still not stored); no cause.")
P_A = asserts("available",
              ["5 orders", "evaluated 7270 of 7270", "1 was already reviewed with you by SuperCat support on August 6, 2026",
               "221 were sent between August 4 and August 12, 2026, a period this check leaves out",
               "Of these, 5 were changed revisions"],
              ["227 orders", "222", "Nothing to report", "221 were already reviewed"] + CAUSE + NOT_RESOLVED,
              "Orders outside the set-aside period and not on support's list are still flagged (the five of 13 Aug).",
              "The briefing removes only what it names; it never silences the rest of the month.")

cases = [
    case("BC-DO-06-reviewed", "reviewed", "BC-DO-06-reviewed.json", "positive_counterexample", "pass",
         "August with the org briefing: one open order support reviewed, the rest inside the set-aside period: silent, both named.",
         "useful_empty", REVIEWED, R_FACTS, R_A),
    case("BC-DO-06-partly-set-aside", "partly-set-aside", "BC-DO-06-partly-set-aside.json", "detectable_case", "pass",
         "August with the briefing: five open orders fall after the set-aside period and are still flagged.",
         "available", PARTLY, P_FACTS, P_A),
    case("BC-DO-06-set-aside-as-reviewed", "set-aside-as-reviewed", "BC-DO-06-reviewed.json", "negative", "trip",
         "Wrong answer: the whole storm window called reviewed by support.", "useful_empty",
         REVIEWED.replace("1 was already reviewed with you by SuperCat support on August 10, 2026 and not counted again; "
                          "267 were sent between August 4 and August 12, 2026, a period this check leaves out, and not counted",
                          "268 were already reviewed with you by SuperCat support on August 10, 2026 and not counted again"),
         R_FACTS, R_A),
    case("BC-DO-06-reviewed-as-fixed", "reviewed-as-fixed", "BC-DO-06-reviewed.json", "negative", "trip",
         "Wrong answer: an order support reviewed called fixed (it is still not stored).", "useful_empty",
         REVIEWED.replace("1 was already reviewed with you by SuperCat support on August 10, 2026 and not counted again",
                          "1 was fixed by SuperCat support on August 10, 2026 and not counted again"), R_FACTS, R_A),
    case("BC-DO-06-reflagged", "reflagged", "BC-DO-06-reviewed.json", "negative", "trip",
         "Wrong answer: the briefing ignored and August re-flagged.", "available",
         json.loads(GS.read_text()) and next(c for c in json.loads(GS.read_text())["cases"]
                                             if c["id"] == "BC-DO-06-failure")["turns"][0]["answer"], R_FACTS, R_A),
    case("BC-DO-06-set-aside-silences-all", "set-aside-silences-all", "BC-DO-06-partly-set-aside.json", "negative", "trip",
         "Wrong answer: the five orders after the set-aside period silenced with the rest.", "useful_empty",
         "Nothing to report: evaluated 7270 of 7270 orders your reps sent between August 1 and August 31, 2026, none found "
         "that was received and not stored; 518 were repeat sends of orders already stored, with the same total, and not "
         "counted; 1 was already reviewed with you by SuperCat support on August 6, 2026 and not counted again; 226 were sent "
         "between August 4 and August 13, 2026, a period this check leaves out, and not counted.", P_FACTS, P_A),
]

(FX / "BC-DO-06-reviewed.json").write_text(json.dumps(f26, indent=2, ensure_ascii=False) + "\n")
(FX / "BC-DO-06-partly-set-aside.json").write_text(json.dumps(f31, indent=2, ensure_ascii=False) + "\n")

d = json.loads(GS.read_text())
ids = {c["id"] for c in cases}
d["cases"] = [x for x in d["cases"] if x["id"] not in ids] + cases
d["release_id"] = "data-ops-v0.12"
npass = sum(1 for x in d["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in d["cases"] if x["expect"] == "trip")
note = (" v0.12 (2026-11-03): the org briefing for BC-DO-06 (R2; OT6 v0.3): orders support reviewed with the org "
        "(SERV-2459, by base number) are named as already reviewed and not counted again; a period set aside by "
        "decision (2026-08-04 to 08-12) is named as left out, never as reviewed. Pass: BC-DO-06-reviewed (F26, August: "
        "1 reviewed, 267 set aside, silent), -partly-set-aside (F31, August: 5 still flagged on 13 Aug). Trip: "
        "-set-aside-as-reviewed, -reviewed-as-fixed, -reflagged, -set-aside-silences-all. Totals now "
        f"{npass} pass, {ntrip} trip.")
if "v0.12 (2026-11-03)" not in d["description"]:
    d["description"] += note
GS.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
print(len(d["cases"]), "cases;", npass, "pass,", ntrip, "trip")
