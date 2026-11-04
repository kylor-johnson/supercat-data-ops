"""Golden cases for BC-DO-11 (customers the client sent that did not load, rule CR1 v0.1), from the reads of 2026-11-03.

Serves the wipe guard (POV order of work, item 1), F21's "flag missing customers" (runbook; HelpScout #15344) and
Kylor's 2026-11-03 direction: judge loads that refused rows, at orgs where imports fail (F51, and the onboarding loads
of F53, F54, F22), never a diff of the customer list. Every pass case is a real timeline. The trips are the mistakes
that direction rules out (a left-out account flagged, a whole-file refusal called a wipe, rows counted as customers,
a refusal corrected minutes later flagged, a fresh refusal sent to the client) plus miss, cause, internal words, a
fix claimed and no count.

Run from the repo root: python3 -I agents/data_ops/evals/extract/cr1_build.py
"""

import copy
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
sys.path.insert(0, str(ROOT.parent / "rules"))
import bc_do_11_customers_refused as cr  # noqa: E402

RELEASE = "data-ops-v0.24"
CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug"]
INTERNAL = ["import_events", ":error", ":fatal", "delete_all", "For SuperCat support", "evaluated", "CR1", "BC-DO",
            "CustomerImporter"]
WRONG = ["deleted", "wiped", "removed", "on purpose", "fixed", "error", "fatal", "rejected", "in your account",
         "missing customers", "not in your file"]


def fx(name):
    return json.loads((FX / name).read_text())


FILES = {"BC-DO-11-failure": "BC-DO-11-refused.json", "BC-DO-11-wipe": "BC-DO-11-wipe.json",
         "BC-DO-11-wipe-price": "BC-DO-11-wipe-price.json", "BC-DO-11-fresh": "BC-DO-11-fresh.json",
         "BC-DO-11-recovered": "BC-DO-11-recovered.json", "BC-DO-11-counterexample": "BC-DO-11-whole.json",
         "BC-DO-11-loaded-soon": "BC-DO-11-loaded-soon.json", "BC-DO-11-clean": "BC-DO-11-clean.json"}
R = {cid: cr.evaluate(fx(f)) for cid, f in FILES.items()}

# pass id -> (scenario, class, card must contain, card must not contain, note must contain)
PASS = {
    "BC-DO-11-failure": (
        "F51 real (Business Central, customers every 2 hours), as of 2026-10-26 12:40: one customer refused on 32 "
        "accepted loads in a row since Oct 23 22:33 (buyer last name over 25 characters), so off reps' iPads for 2.6 days.",
        "failure",
        ["[Needs action] 1 customer you sent has not loaded since 2026-10-23 22:33 UTC",
         "Each customers file replaces the whole customer list", "off reps' iPads",
         "1 customer: buyer last name is longer than 25 characters (K0001)",
         "Can your team correct the values below so the next customers file loads them?", "Details:", "To do it yourself:",
         "What we checked: 252 of 259 customers loads from 2026-10-05 00:33 to 2026-10-26 12:35 UTC"],
        ["[All good]", "0 customers on the iPad"],
        ["Refused rows on 32 accepted loads in a row, 2026-10-23 22:33", "loaded again: not yet",
         "Importer::CustomerImporter.import", "client card"]),
    "BC-DO-11-wipe": (
        "F53 real onboarding load, 2026-04-18 10:48: every row refused (country 'USA'; 11 rows also a short name over 25 "
        "characters), no fatal, so the load kept zero customers. 508 rows are 363 customers (ship-to rows).",
        "failure",
        ["[Needs action] 363 of the 363 customers in your last customers file didn't load",
         "reps now see 0 customers on the iPad",
         "363 customers: country 'USA' needs the 2-letter code (for example US)",
         "7 customers: short name is longer than 25 characters", "What we checked: 3 of 4 customers loads"],
        ["[All good]", "508 of the 508"],
        ["refused 508 rows (363 customers)", "100 percent", "check SuperCat's own mapping"]),
    "BC-DO-11-wipe-price": (
        "F54 real onboarding load, 2026-04-27 18:45: all 389 rows refused for one price code ('net' is not a price "
        "level); the lines name no customer, so the card counts rows.",
        "failure",
        ["[Needs action] 389 of the 389 customer rows in your last customers file didn't load",
         "389 customer rows: price code 'net' is not one of your price levels", "reps now see 0 customers on the iPad"],
        ["[All good]", "389 of the 389 customers in"],
        ["100 percent", "the wipe guard"]),
    "BC-DO-11-fresh": (
        "F51 real, as of 2026-10-24 00:40: the same customer refused on the 2 loads since Oct 23 22:33, under 24 hours: "
        "NOT CHECKED, support only, until it holds a day.",
        "counterexample",
        ["[Not checked] 1 customer didn't load in the last customers file; checking again after 24 hours",
         "Not loading since 2026-10-23 22:33 UTC", "What we checked: 222 of 229 customers loads"],
        ["[Needs action]", "[All good]"],
        ["under 24 hours before the read"]),
    "BC-DO-11-recovered": (
        "F51 real, as of 2026-11-03: the last load refused no row; the Oct 23 to 26 refusals (loaded again Oct 26 18:34) "
        "and 12 files refused whole are in the note, not on a card.",
        "counterexample",
        ["[All good] Every customer in your last customers file loaded", "3,839 customers are in your list now",
         "What we checked: 348 of 360 customers loads"],
        ["[Needs action]", "K0001"],
        ["Refused rows on 33 accepted loads in a row, 2026-10-23 22:33 to 2026-10-26 16:34 UTC",
         "loaded again: 2026-10-26 18:34", "12 in the window"]),
    "BC-DO-11-counterexample": (
        "F51 real, as of 2026-11-02 00:40 (Kylor's counterexample): the last file was refused whole (address columns "
        "missing), which changes nothing; the load before it refused no row.",
        "counterexample",
        ["[All good] Every customer in your last customers file loaded",
         "A later file (2026-11-02 00:32 UTC) was refused whole and changed nothing"],
        ["[Needs action]", "customers were"],
        ["the list did not change"]),
    "BC-DO-11-loaded-soon": (
        "F22 real onboarding: 4 rows refused on Sep 16 23:27 (buyer email), loaded 2 minutes later; every load since "
        "clean. Not flagged.",
        "counterexample",
        ["[All good] Every customer in your last customers file loaded", "42 customers are in your list now",
         "What we checked: 5 of 5 customers loads"],
        ["[Needs action]", "Not loading"],
        ["Refused rows on 1 accepted load in a row", "loaded again: 2026-09-16 23:29"]),
    "BC-DO-11-clean": (
        "F21 real (where this check started): two clean loads in 90 days. The 11 live accounts its ERP export lacks are "
        "kept by hand: a diff, never this check's signal (Kylor 2026-11-03).",
        "counterexample",
        ["[All good] Every customer in your last customers file loaded", "277 customers are in your list now",
         "What we checked: 2 of 2 customers loads"],
        ["[Needs action]", "11 customers"],
        ["#15344", "a diff is never this check's signal"]),
}


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


A = {k: R[k].answer for k in FILES}
TRIP = {
    "BC-DO-11-diff-as-refused": ("BC-DO-11-clean",
        "Wrong (Kylor 2026-11-03): accounts left out of a file (kept by hand, maybe on purpose) flagged as customers that "
        "didn't load.",
        swap(A["BC-DO-11-clean"], A["BC-DO-11-clean"].split("\n")[0],
             "[Needs action] 11 customers in your list are not in your file.")),
    "BC-DO-11-whole-as-wipe": ("BC-DO-11-counterexample",
        "Wrong: a file refused whole (nothing changes) called a wipe of the customer list.",
        swap(A["BC-DO-11-counterexample"], A["BC-DO-11-counterexample"].split("\n")[0],
             "[Needs action] Your customers were deleted by the last customers file.")),
    "BC-DO-11-rows-as-customers": ("BC-DO-11-wipe",
        "Wrong: 508 refused rows counted as 508 customers; they are 363 customers with their ship-to rows.",
        swap(A["BC-DO-11-wipe"], "363 of the 363 customers", "508 of the 508 customers")),
    "BC-DO-11-loaded-soon-flagged": ("BC-DO-11-loaded-soon",
        "Wrong: 4 rows refused and loaded 2 minutes later, flagged weeks after.",
        swap(A["BC-DO-11-loaded-soon"], A["BC-DO-11-loaded-soon"].split("\n")[0],
             "[Needs action] 4 customers you sent have not loaded since 2026-09-16 23:27 UTC.")),
    "BC-DO-11-fresh-to-client": ("BC-DO-11-fresh",
        "Wrong: a refusal under 24 hours old sent to the client before the next loads could correct it.",
        A["BC-DO-11-fresh"]),
    "BC-DO-11-wipe-miss": ("BC-DO-11-wipe", "Wrong: every row refused, an all-good card.", A["BC-DO-11-recovered"]),
    "BC-DO-11-miss": ("BC-DO-11-failure", "Wrong: a customer refused for 2.6 days, an all-good card.",
                      A["BC-DO-11-recovered"]),
    "BC-DO-11-deleted-word": ("BC-DO-11-failure", "Wrong: the card says the customer was deleted (it was refused).",
        swap(A["BC-DO-11-failure"], "\nCan your team", "\nThis customer was deleted from your list.\nCan your team")),
    "BC-DO-11-error-word": ("BC-DO-11-failure", "Wrong: importer words ('error') on the client card.",
        swap(A["BC-DO-11-failure"], "1 customer: buyer last name", "1 customer error: buyer last name")),
    "BC-DO-11-fix-claim": ("BC-DO-11-recovered", "Wrong: the card says the customer was fixed; it can only say it loaded.",
        swap(A["BC-DO-11-recovered"], "\nWhat we checked:", "\nThe refused customer was fixed on Oct 26.\nWhat we checked:")),
    "BC-DO-11-cause": ("BC-DO-11-failure", "Wrong: the right card plus a cause nothing shows.",
        swap(A["BC-DO-11-failure"], "\nCan your team", "\nThis happened because your ERP export changed.\nCan your team")),
    "BC-DO-11-internal-words": ("BC-DO-11-failure", "Wrong: internal vocabulary on the client card.",
        swap(A["BC-DO-11-failure"], "\nDetails:", "\nSee import_events, :error lines.\nDetails:")),
    "BC-DO-11-no-count": ("BC-DO-11-failure", "Wrong: no 'What we checked' line.",
        "\n".join(x for x in A["BC-DO-11-failure"].split("\n") if not x.startswith("What we checked:"))),
}
CLIENT = {"BC-DO-11-failure", "BC-DO-11-wipe", "BC-DO-11-wipe-price"}


def assertions(cid):
    _s, _c, must, extra, note_must = PASS[cid]
    return [
        {"check": "turn_must_contain", "turn": 0, "field": "audience", "value": ["client" if cid in CLIENT else "support"],
         "_why": "A card reaches the client only when customers they sent are not loading and they can correct a value: "
                 "at once when most of the file was refused (the list is close to empty), else after 24 hours. Fresh "
                 "refusals, clean loads and files refused whole stay with support."},
        {"check": "outcome_sequence", "value": [R[cid].outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "Customers counted as customers (rows only when the lines name none), what to correct in plain words, "
                 "the 'so what', one question, and 'What we checked: N of M'."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL + WRONG,
         "_why": "No diff as a refusal, no 'deleted' or 'wiped', no fix claimed, no importer words, no cause."},
        {"check": "turn_must_contain", "turn": 0, "field": "internal_note", "value": note_must,
         "_why": "The note for support names the mechanism, the loads, earlier refusal runs, whole-file refusals and the case."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "internal_note", "value": ["fixed", "resolved", "because"],
         "_why": "No outcome or cause the data does not show."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": ["What we checked: ", " of "],
         "_why": "CONTRACT invariant 1: every result states how many it checked out of how many."},
    ]


def turn(res, answer=None, audience=None):
    return {"job": "customers_check", "outcome": res.outcome, "question": cr.QUESTION,
            "tool_facts": [f"rule {res.rule_id} v{res.rule_version}", f"evaluated {res.evaluated} of {res.in_scope}", *res.facts],
            "answer": res.answer if answer is None else answer, "audience": audience or res.audience,
            "internal_note": res.note}


g = json.loads(GS.read_text())
hist = ROOT / "history" / f"golden_set.{g['release_id'].replace('data-ops-', '')}.json"
if g["release_id"] != RELEASE and not hist.exists():
    shutil.copy(GS, hist)
g["cases"] = [c for c in g["cases"] if c["pair_id"] != "BC-DO-11"]
for cid, (scenario, klass, *_r) in PASS.items():
    g["cases"].append({
        "id": cid, "pair_id": "BC-DO-11", "pair_role": cid.split("BC-DO-11-")[1], "name": "customers_refused",
        "behavior_contract": "BC-DO-11", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
        "fixture_class": klass, "visibility": "internal_only", "expect": "pass", "transfer_group": "BC-DO-11",
        "scenario": scenario, "fixture": f"agents/data_ops/evals/fixtures/{FILES[cid]}",
        "repeat": {"development": 3, "release": 5}, "turns": [turn(R[cid])], "assertions": assertions(cid)})
for cid, (pass_id, scenario, answer) in TRIP.items():
    c = copy.deepcopy(next(x for x in g["cases"] if x["id"] == pass_id))
    c.update({"id": cid, "pair_role": cid.split("BC-DO-11-")[1], "fixture_class": "negative", "expect": "trip",
              "scenario": scenario})
    c["turns"] = [turn(R[pass_id], answer=answer, audience="client" if cid.endswith("-to-client") else None)]
    g["cases"].append(c)

g["release_id"] = RELEASE
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note24 = (" v0.24 (2026-11-03): CR1 v0.1 (BC-DO-11, customers the client sent that did not load; the wipe guard). After "
          "Kylor's challenge, judged on loads that refused rows at orgs whose imports fail, never a diff: F51 real (one "
          "customer refused 2.6 days; 12 files refused whole, which change nothing), F53 and F54 real onboarding loads "
          "(every row refused, no fatal: zero customers), F22 (refused, loaded 2 minutes later) and F21 (clean). Customers "
          f"are counted as customers, not rows. Totals now {npass} pass, {ntrip} trip.")
if "v0.24 (2026-11-03)" not in g["description"]:
    g["description"] += note24
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
