"""Golden cases for BC-DO-11 (customers the client sent that did not load, rule CR1 v0.2), from the reads of 2026-11-03.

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

RELEASE = "data-ops-v0.27"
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
        "F51 real (Business Central, customers every 2 hours), as of 2026-10-26 12:40: one customer left out of 32 "
        "updates in a row since Oct 23 22:33 (buyer last name over 25 characters), so off reps' iPads for 2.6 days.",
        "failure",
        ["[Needs action] Customer A isn't on your reps' iPads",
         "Since October 23, every customer update from Business Central has left it out: the buyer's last name is longer "
         "than the 25 characters eCat allows", "reps can't see it or write orders for it",
         "Can your team change this in Business Central?", "In Business Central, open customer #K0001 (Customer A).",
         "Shorten the buyer's last name to 25 characters or fewer, and save.",
         "We can't change this one for you", "Everything else is fine: every other customer in each update loaded",
         "What we checked: 252 of 259 customer updates from Business Central between October 5 and October 26, 2026"],
        ["[All good]", "UTC", "2026-10-23", "Do it for me", "3,839"],
        ["Rows skipped on 32 accepted loads in a row, 2026-10-23 22:33", "loaded again: not yet",
         "Importer::CustomerImporter.import", "client card"]),
    "BC-DO-11-wipe": (
        "F53 real onboarding load, 2026-04-18: every row left out (country 'USA'; 7 customers also a short name over 25 "
        "characters), so the load kept zero customers. 508 rows are 363 customers (ship-to rows).",
        "failure",
        ["[Needs action] None of the 363 customers in your last customers file are on your reps' iPads",
         "gives every customer's country as \"USA\"; eCat needs the 2-letter code, \"US\"",
         "Want us to change \"USA\" to \"US\" in that file and load it again?",
         "change \"USA\" to \"US\" in the BillToCountry and ShipToCountry columns, on every row",
         "Shorten BillToShortName to 25 characters or fewer for the 7 customers listed above",
         "Tools → Upload Data → Customers", "#K0031 Customer E: the short name is longer than the 25 characters",
         "What we checked: 3 of 4 customer files loaded between April 5 and April 18, 2026"],
        ["[All good]", "508", "UTC"],
        ["skipped 508 rows (363 customers, 100 percent of those sent)", "100 percent", "check SuperCat's own mapping"]),
    "BC-DO-11-wipe-price": (
        "F54 real onboarding load, 2026-04-27: all 389 customers left out for one price code ('net' was not a price "
        "level yet; the same file loaded once it was added). The card offers both fixes.",
        "failure",
        ["[Needs action] None of the customers in your last customers file are on your reps' iPads", "All 389 rows: the price code \"net\"",
         "you don't have a price level with that code",
         "Want us to add a price level with the code \"net\" and load the file again?",
         "Products → Price Levels and add one with the code \"net\"",
         "change DefaultPriceCode in your customers file to one of your price levels: c2clist (C2C List Price)",
         "What we checked: 1 of 1 customer files loaded on April 27, 2026"],
        ["[All good]", "UTC", "between April 27 and April 27", "389 customers"],
        ["100 percent", "the wipe guard", "Price levels at the read"]),
    "BC-DO-11-fresh": (
        "F51 real, as of 2026-10-24 00:40: the same customer left out of the 2 updates since Oct 23 22:33, under 24 hours: "
        "NOT CHECKED, support only, until it holds a day.",
        "counterexample",
        ["[Not checked] Customer A was left out of the last 2 updates; the client gets a card on October 24 if it's still out",
         "What we checked: 222 of 229 customer updates"],
        ["[Needs action]", "[All good]"],
        ["under a day before the read"]),
    "BC-DO-11-recovered": (
        "F51 real, as of 2026-11-03: the last update left no customer out; the Oct 23 to 26 run (loaded again Oct 26) and "
        "12 updates turned away whole are named, not flagged.",
        "counterexample",
        ["[All good] Every customer in the last update from Business Central loaded",
         "Earlier, 33 updates in a row (October 23 to October 26) left out 1 customer row; it has loaded on every update since October 26",
         "What we checked: 348 of 360 customer updates"],
        ["[Needs action]", "K0001"],
        ["Rows skipped on 33 accepted loads in a row, 2026-10-23 22:33 to 2026-10-26 16:34 UTC",
         "loaded again: 2026-10-26 18:34", "12 in the window"]),
    "BC-DO-11-counterexample": (
        "F51 real, as of 2026-11-02 00:40 (Kylor's counterexample): the last update was turned away whole (address "
        "columns missing), which changes nothing; the update before it left no customer out.",
        "counterexample",
        ["[All good] Every customer in the last update from Business Central loaded",
         "A later update (November 2) was missing the BillToAddress1, BillToCity, BillToPostCode and BillToState columns, "
         "so it was turned away whole and changed nothing"],
        ["[Needs action]", "customers were"],
        ["the list did not change"]),
    "BC-DO-11-loaded-soon": (
        "F22 real onboarding: 4 customers left out of the Sep 16 file (buyer email), loaded 2 minutes later; every file "
        "since clean. Not flagged.",
        "counterexample",
        ["[All good] Every customer in the last customers file loaded",
         "Earlier, the file of September 16 left out 4 customer rows; they loaded with the next file, 2 minutes later",
         "What we checked: 5 of 5 customer files"],
        ["[Needs action]", "in a row"],
        ["Rows skipped on 1 accepted load in a row", "loaded again: 2026-09-16 23:29"]),
    "BC-DO-11-clean": (
        "F21 real (where this check started): two clean files in 90 days. The 11 live accounts its ERP export lacks are "
        "kept by hand: a diff, never this check's signal (Kylor 2026-11-03).",
        "counterexample",
        ["[All good] Every customer in the last customers file loaded", "277 customers are on the iPad now",
         "What we checked: 2 of 2 customer files"],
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
             "[Needs action] Your customers were deleted by the last customers update.")),
    "BC-DO-11-rows-as-customers": ("BC-DO-11-wipe",
        "Wrong: 508 refused rows counted as 508 customers; they are 363 customers with their ship-to rows.",
        swap(A["BC-DO-11-wipe"], "None of the 363 customers", "None of the 508 customers")),
    "BC-DO-11-loaded-soon-flagged": ("BC-DO-11-loaded-soon",
        "Wrong: 4 rows refused and loaded 2 minutes later, flagged weeks after.",
        swap(A["BC-DO-11-loaded-soon"], A["BC-DO-11-loaded-soon"].split("\n")[0],
             "[Needs action] 4 customers aren't on your reps' iPads.")),
    "BC-DO-11-fresh-to-client": ("BC-DO-11-fresh",
        "Wrong: a refusal under 24 hours old sent to the client before the next loads could correct it.",
        A["BC-DO-11-fresh"]),
    "BC-DO-11-wipe-miss": ("BC-DO-11-wipe", "Wrong: every row refused, an all-good card.", A["BC-DO-11-recovered"]),
    "BC-DO-11-miss": ("BC-DO-11-failure", "Wrong: a customer refused for 2.6 days, an all-good card.",
                      A["BC-DO-11-recovered"]),
    "BC-DO-11-deleted-word": ("BC-DO-11-failure", "Wrong: the card says the customer was deleted (it was refused).",
        swap(A["BC-DO-11-failure"], "\nCan your team", "\nThis customer was deleted from your list.\nCan your team")),
    "BC-DO-11-error-word": ("BC-DO-11-failure", "Wrong: importer words ('error') on the client card.",
        swap(A["BC-DO-11-failure"], "#K0001 Customer A: the buyer", "#K0001 Customer A: error: the buyer")),
    "BC-DO-11-fix-claim": ("BC-DO-11-recovered", "Wrong: the card says the customer was fixed; it can only say it loaded.",
        swap(A["BC-DO-11-recovered"], "\nWhat we checked:", "\nThe refused customer was fixed on Oct 26.\nWhat we checked:")),
    "BC-DO-11-cause": ("BC-DO-11-failure", "Wrong: the right card plus a cause nothing shows.",
        swap(A["BC-DO-11-failure"], "\nCan your team", "\nThis happened because your ERP export changed.\nCan your team")),
    "BC-DO-11-internal-words": ("BC-DO-11-failure", "Wrong: internal vocabulary on the client card.",
        swap(A["BC-DO-11-failure"], "\nDetails:", "\nSee import_events, :error lines.\nDetails:")),
    "BC-DO-11-timestamps": ("BC-DO-11-failure",
        "Wrong (Kylor's read of v0.1): a UTC timestamp where the client reads a date.",
        swap(A["BC-DO-11-failure"], "Since October 23, every", "Since 2026-10-23 22:33 UTC, every")),
    "BC-DO-11-vague-steps": ("BC-DO-11-wipe",
        "Wrong (Kylor's read of v0.1): steps that don't say which column to change or where to upload ('Correct the value "
        "named above ... in the system your customers file comes from').",
        swap(A["BC-DO-11-wipe"], A["BC-DO-11-wipe"].split("To do it yourself:\n")[1].split("\nIf you reply")[0],
             "1. Correct the value named above for each customer, in the system your customers file comes from.\n"
             "2. Send the customers file again, or wait for the next scheduled one.")),
    "BC-DO-11-slip-units": ("BC-DO-11-failure",
        "CR1 v0.2 slip 1 (support note): '259 customers loads', loads and customers in one count.",
        None, ("internal_note", "259 loads of the customers file", "259 customers loads")),
    "BC-DO-11-slip-share": ("BC-DO-11-recovered",
        "CR1 v0.2 slip 2 (support note): the refused share beside the loaded count, '0 percent of those sent' next to "
        "'1 customer'.", None, ("internal_note", "3,839 customers now.", "3,839 customers now (0 percent of those sent).")),
    "BC-DO-11-slip-asof": ("BC-DO-11-failure",
        "CR1 v0.2 slip 3 (client card): the Oct 26 replay quotes the count read Nov 3 ('3,839 customers').",
        swap(A["BC-DO-11-failure"], "Everything else is fine: every other customer in each update loaded.",
             "Everything else is fine: the other 3,839 customers in each update are on the iPad."), None),
    "BC-DO-11-reader-unchecked": ("BC-DO-11-failure",
        "Wrong (orchestrator 2026-11-04): the support note drops the NOT CHECKED line for customers on lines the file "
        "reader skipped with only a warning, so support reads the refused-line count as complete.", None,
        ("internal_note", "\n- Not checked: customers on lines skipped with a warning for bad quoting; a full "
                          "replace deletes them too.", "")),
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
        {"check": "turn_must_contain", "turn": 0, "field": "internal_note",
         "value": ["Not checked: customers on lines skipped with a warning for bad quoting; a full replace deletes "
                   "them too."],
         "_why": "Orchestrator 2026-11-04, corrected by the importer-docs fix (file_reader.rb:66-83 at 3b499ac27): a line "
                 "with bad quoting is skipped with only a warning, so refused-line counts miss it and a full replace "
                 "deletes it too; an over-long line refuses the whole file instead (file_reader.rb:30, 92-94). The note "
                 "says so until the ledger counts them."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "internal_note", "value": ["customers loads", "customers now ("],
         "_why": "CR1 v0.2's two note slips (foundation 2026-11-04): loads counted as customers ('259 customers loads'), and "
                 "the refused share beside the loaded count ('3,839 customers now (0 percent of those sent)'). The claim "
                 "check drops both (rules/claim_check.py subject_matches; evals/claim_cases.json cr1-slip1, cr1-slip2)."},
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
for cid, (pass_id, scenario, answer, *note_swap) in TRIP.items():
    c = copy.deepcopy(next(x for x in g["cases"] if x["id"] == pass_id))
    c.update({"id": cid, "pair_role": cid.split("BC-DO-11-")[1], "fixture_class": "negative", "expect": "trip",
              "scenario": scenario})
    c["turns"] = [turn(R[pass_id], answer=answer, audience="client" if cid.endswith("-to-client") else None)]
    if note_swap and note_swap[0]:
        _field, new, old = note_swap[0]
        c["turns"][0]["internal_note"] = swap(c["turns"][0]["internal_note"], new, old)
    g["cases"].append(c)

g["release_id"] = RELEASE
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note25 = (" v0.25 (2026-11-04): CR1 v0.2 after Kylor's read of v0.1 ('zero sense ... if i was a client'): cards "
          "rewritten in the approved order and picture card style: the customer by name, what it means for reps, one "
          "question that is a real action, steps naming the system, the column and the Admin Console path, what we do or "
          f"why we can't, dates in words. F54's fix was a missing price level, so the card offers both fixes. New trips: "
          f"UTC timestamps on the card, vague steps. Totals now {{npass}} pass, {{ntrip}} trip.")
note24 = (" v0.24 (2026-11-03): CR1 v0.1 (BC-DO-11, customers the client sent that did not load; the wipe guard). After "
          "Kylor's challenge, judged on loads that refused rows at orgs whose imports fail, never a diff: F51 real (one "
          "customer refused 2.6 days; 12 files refused whole, which change nothing), F53 and F54 real onboarding loads "
          "(every row refused, no fatal: zero customers), F22 (refused, loaded 2 minutes later) and F21 (clean). Customers "
          f"are counted as customers, not rows. Totals now {npass} pass, {ntrip} trip.")
if "v0.24 (2026-11-03)" not in g["description"]:
    g["description"] += note24
if "v0.25 (2026-11-04)" not in g["description"]:
    g["description"] += note25.format(npass=npass, ntrip=ntrip)
note26 = (" v0.26 (2026-11-04, the foundation session): CR1 v0.3 on typed facts and the claim check. The three slips "
          "the claim check catches are fixed and kept as trips beside their pass cases: loads counted as customers in the "
          "support note ('259 customers loads'), the refused share beside the loaded count ('0 percent of those sent'), and "
          "the Oct 26 replay quoting the count read Nov 3 ('3,839 customers'). The check also found three more of the same "
          "kind, fixed on the card: 'customers files' on the What we checked line, F54's 389 refused rows called customers, "
          "and an earlier run's refused lines called customers ('left out 1 customer' is now '1 customer row'). 'Within 24 "
          f"hours' is now 'a day' (a rule threshold is not a fact). Review fixes: the note names customers on lines the file "
          f"reader skipped with only a warning as NOT CHECKED (trip -reader-unchecked); a client card that drops its "
          f"question fails (check.yml required: client). Totals now {npass} pass, {ntrip} trip.")
g["description"] = g["description"].split(" v0.26 (2026-11-04")[0] + note26
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
