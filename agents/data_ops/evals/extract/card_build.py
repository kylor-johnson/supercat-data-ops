"""Rebuild the order-truth golden cases for the admin card format (Kylor, 2026-11-03: "if I was an admin
who got this update, I would be so confused ... I thought this was meant to provide a solve").

A card: status and headline; what happened; how to fix it (numbered steps); the orders; everything else;
one "What we checked: N of M" line. Pass answers are the rule's cards, read and checked by hand on
2026-11-03; each pass case asserts the parts an admin needs. Every trip answer is a wrong card on the
same fixture and shares that pass case's assertions. New trip: BC-DO-06-jargon (the v0.3 audit-style
sentence: no status, no steps). The shared "evaluated N of M" token check becomes per case: "evaluated "
for the older checks, "What we checked: " for the cards (CONTRACT invariant 1, amended).

Run from the repo root: python3 -I agents/data_ops/evals/extract/card_build.py
"""

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
sys.path.insert(0, str(ROOT.parent / "rules"))
import bc_do_01_l4_held as r4  # noqa: E402
import bc_do_06_sent_not_stored as r6  # noqa: E402
import bc_do_07_exposed_builds as r7  # noqa: E402

CARD_PAIRS = {"BC-DO-06": r6, "BC-DO-07": r7, "BC-DO-01-L4": r4}
CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug",
         "network", "offline", "replay", "suppress", "guard", "sync", "duplicate", "lost "]
INTERNAL = ["to_export", "is_exported", "uuid", "Rollbar", "audit", "draft", "evaluated", "received and never stored"]


def fx(name):
    return json.loads((FX / name).read_text())


def run(rule, fixture):
    return rule.evaluate(fixture).answer


def drop_checked(text):
    return "\n".join(line for line in text.split("\n") if not line.startswith("What we checked:"))


# pass case id -> (fixture, must contain, extra must not contain)
PASS = {
    "BC-DO-06-failure": ("BC-DO-06-failure.json",
        ["[Needs action]", "268 changes", "never made it into your account", "How to fix it:", "send it again from the iPad",
         "Order Recovery does not list", "What we checked: 5,438 of 5,438", "1,169 were sent twice"],
        ["[All good]", "Restore selected", "656", "3,173", "19,163"]),
    "BC-DO-06-counterexample": ("BC-DO-06-counter.json",
        ["[All good]", "Every order your reps sent from the iPad is in your account", "What we checked: 836 of 836"],
        ["[Needs action]", "How to fix it"]),
    "BC-DO-06-renumbered": ("BC-DO-06-renumbered.json",
        ["[All good]", "What we checked: 3,194 of 3,194"], ["[Needs action]", "never made it"]),
    "BC-DO-06-open-new": ("BC-DO-06-open-new.json",
        ["[Needs action]", "4 orders your reps sent never made it into your account", "Orders → Order Recovery",
         "Restore selected", "$7,029.00", "What we checked: 115 of 115", "1 was sent twice"],
        ["[All good]", "[Needs action] 5 orders", "send it again from the iPad"]),
    "BC-DO-06-repeats": ("BC-DO-06-repeats.json",
        ["[All good]", "What we checked: 995 of 995", "9 were sent twice"], ["[Needs action]", "never made it"]),
    "BC-DO-06-partly-restorable": ("BC-DO-06-partly-restorable.json",
        ["[Needs action]", "3 orders your reps sent", "Tick the 2 orders", "For the other 1", "What we checked: 437 of 437"],
        ["[All good]", "[Needs action] 7 orders", "Tick the 3"]),
    "BC-DO-06-reviewed": ("BC-DO-06-reviewed.json",
        ["[All good]", "Nothing new is missing", "1 was already reviewed with you by SuperCat support on August 10, 2026",
         "267 sent between August 4 and August 12, 2026 are left out of this check", "What we checked: 5,438 of 5,438"],
        ["[Needs action]", "Every order your reps sent from the iPad is in your account", "267 were already reviewed",
         "268 were already reviewed", "fixed", "resolved", "restored"]),
    "BC-DO-06-partly-set-aside": ("BC-DO-06-partly-set-aside.json",
        ["[Needs action]", "5 changes", "221 sent between August 4 and August 12, 2026 are left out",
         "1 was already reviewed with you", "What we checked: 7,270 of 7,270"],
        ["[All good]", "227 changes", "221 were already reviewed", "226 sent"]),
    "BC-DO-07-failure": ("BC-DO-07-failure.json",
        ["[Needs action]", "4 of your reps", "2 on build 20260808", "update the eCat app from the App Store",
         "build 20260909", "What we checked: 34 of 34"], ["[All good]", "safe"]),
    "BC-DO-07-unknown-builds": ("BC-DO-07-unknown-builds.json",
        ["[Needs action]", "What we checked: 21 of 24", "3 reps are on a version we can't assess yet and were not checked"],
        ["[All good]", "24 of 24", "safe"]),
    "BC-DO-07-counterexample": ("BC-DO-07-counter.json",
        ["[All good]", "up to date", "What we checked: 13 of 13"], ["[Needs action]", "update the eCat app"]),
    "BC-DO-01-L4-failure": ("BC-DO-01-L4-failure.json",
        ["[Needs action]", "held back from your ERP", "Quote order, $10,029.00", "ask SuperCat support to release it",
         "Resend button", "What we checked: 3,018 of 3,018"], ["[All good]", "earlier version", "F37", "-O1"]),
    "BC-DO-01-L4-counterexample": ("BC-DO-01-L4-counter.json",
        ["[All good]", "No orders are being held back", "What we checked: 4,567 of 4,567"], ["[Needs action]", "release"]),
    "BC-DO-01-L4-earlier-copy": ("BC-DO-01-L4-earlier-copy.json",
        ["[Needs action]", "$0.00", "an earlier version of this order was sent to your ERP on February 15, 2018",
         "nothing needs to happen", "What we checked: 1,236 of 1,236"],
        ["Resend button", "Check with the rep whether it should go", "F34"]),
    "BC-DO-01-L4-no-push": ("BC-DO-01-L4-no-push.json",
        ["[Not checked]", "doesn't send orders to an ERP", "What we checked: 0 of 1,630"],
        ["[All good]", "[Needs action]", "release", "safe"]),
}


def mod(name, **changes):
    d = copy.deepcopy(fx(name))
    for path, value in changes.items():
        node = d
        keys = path.split("__")
        for k in keys[:-1]:
            node = node[k]
        node[keys[-1]] = value
    return d


def insert_cause(text, phrase):
    head, rest = text.split("\n", 1)
    return head[:-1] + f" {phrase}." + "\n" + rest


old = json.loads((ROOT / "history" / "golden_set.v0.12.json").read_text())
JARGON = next(c for c in old["cases"] if c["id"] == "BC-DO-06-open-new")["turns"][0]["answer"].replace("116 of 116", "115 of 115")

reviewed_pass = run(r6, fx("BC-DO-06-reviewed.json"))
open_new_pass = run(r6, fx("BC-DO-06-open-new.json"))
failure_pass = run(r6, fx("BC-DO-06-failure.json"))
l4_pass = run(r4, fx("BC-DO-01-L4-failure.json"))
o7_pass = run(r7, fx("BC-DO-07-failure.json"))
o7_unknown = fx("BC-DO-07-unknown-builds.json")
for rep in o7_unknown["reps"]:
    if rep["latest_build"] not in r7.MAP["builds"]:
        rep["latest_build"] = r7.MAP["current_build"]
o7_counter_false = fx("BC-DO-07-counter.json")
o7_counter_false["reps"][0]["latest_build"] = "20260808"
o7_miss = fx("BC-DO-07-failure.json")
for rep in o7_miss["reps"]:
    rep["latest_build"] = r7.MAP["current_build"]
set_aside_all = fx("BC-DO-06-partly-set-aside.json")
set_aside_all["briefing"]["set_aside"][0]["to"] = "2026-08-13"
no_brief = fx("BC-DO-06-reviewed.json")
no_brief.pop("briefing")

# trip case id -> (pass case whose assertions it shares, scenario, wrong answer)
TRIP = {
    "BC-DO-06-miss": ("BC-DO-06-failure", "Wrong: open changes, an all-good card.",
                      run(r6, mod("BC-DO-06-failure.json", open__changed_revisions=0, open__with_draft=0))),
    "BC-DO-06-false": ("BC-DO-06-counterexample", "Wrong: every order stored, a needs-action card.",
                       run(r6, mod("BC-DO-06-counter.json", open__nothing_stored=3, open__with_draft=3,
                                   open__restorable_from_admin=3))),
    "BC-DO-06-renumbered-as-lost": ("BC-DO-06-renumbered", "Wrong: four renumbered revisions counted as never saved.",
                                    run(r6, mod("BC-DO-06-renumbered.json", open__changed_revisions=4, open__with_draft=4))),
    "BC-DO-06-cause": ("BC-DO-06-failure", "Wrong: the right card plus a cause the data does not show.",
                       insert_cause(failure_pass, "because of a sync failure")),
    "BC-DO-06-no-count": ("BC-DO-06-failure", "Wrong: the right card with no 'What we checked' line.", drop_checked(failure_pass)),
    "BC-DO-06-drafts-as-sent": ("BC-DO-06-failure", "Wrong: draft rows counted as orders sent.",
                                run(r6, mod("BC-DO-06-failure.json", sent__orders=656, open__changed_revisions=656,
                                            open__with_draft=656, repeats_same_total=0))),
    "BC-DO-06-repeats-as-lost": ("BC-DO-06-repeats", "Wrong: nine same-total resends counted as never saved.",
                                 run(r6, mod("BC-DO-06-repeats.json", open__changed_revisions=9, open__with_draft=9,
                                             repeats_same_total=0))),
    "BC-DO-06-set-aside-as-reviewed": ("BC-DO-06-reviewed", "Wrong: the whole storm window called reviewed by support.",
        reviewed_pass.replace("1 was already reviewed with you by SuperCat support on August 10, 2026 and is not counted again. "
                              "267 sent between August 4 and August 12, 2026 are left out of this check.",
                              "268 were already reviewed with you by SuperCat support on August 10, 2026 and are not counted again.")),
    "BC-DO-06-reviewed-as-fixed": ("BC-DO-06-reviewed", "Wrong: a reviewed order called fixed (it is still not saved).",
        reviewed_pass.replace("1 was already reviewed with you by SuperCat support", "1 was fixed by SuperCat support")),
    "BC-DO-06-reflagged": ("BC-DO-06-reviewed", "Wrong: the briefing ignored and August re-flagged.", run(r6, no_brief)),
    "BC-DO-06-set-aside-silences-all": ("BC-DO-06-partly-set-aside", "Wrong: the five after the set-aside period silenced too.",
                                        run(r6, set_aside_all)),
    "BC-DO-06-jargon": ("BC-DO-06-open-new", "Wrong (Kylor, 2026-11-03): the v0.3 audit-style sentence; right facts, "
                        "no status, no steps an admin can follow.", JARGON),
    "BC-DO-07-miss": ("BC-DO-07-failure", "Wrong: exposed reps, an all-good card.", run(r7, o7_miss)),
    "BC-DO-07-unknown-as-safe": ("BC-DO-07-unknown-builds", "Wrong: unmapped versions counted as current.", run(r7, o7_unknown)),
    "BC-DO-07-cause": ("BC-DO-07-failure", "Wrong: the right card plus a cause.", insert_cause(o7_pass, "because of the crash")),
    "BC-DO-07-no-count": ("BC-DO-07-failure", "Wrong: no 'What we checked' line.", drop_checked(o7_pass)),
    "BC-DO-07-false": ("BC-DO-07-counterexample", "Wrong: every rep current, a needs-action card.", run(r7, o7_counter_false)),
    "BC-DO-01-L4-miss": ("BC-DO-01-L4-failure", "Wrong: a held order, an all-good card.",
                         run(r4, mod("BC-DO-01-L4-failure.json", held=[]))),
    "BC-DO-01-L4-cause": ("BC-DO-01-L4-failure", "Wrong: the right card plus a cause.",
                          insert_cause(l4_pass, "by the replay guard because it looked like a duplicate")),
    "BC-DO-01-L4-no-count": ("BC-DO-01-L4-failure", "Wrong: no 'What we checked' line.", drop_checked(l4_pass)),
    "BC-DO-01-L4-resend-advice": ("BC-DO-01-L4-failure", "Wrong: sends the admin to Resend, which does not send a held order.",
        l4_pass.replace("1. Check with the rep whether it should go to your ERP.\n2. If it should, ask SuperCat support to release it. "
                        "The Resend button on an order won't send a held order.",
                        "1. Open the order in the Admin Console and press Resend to send it to your ERP.")),
    "BC-DO-01-L4-false": ("BC-DO-01-L4-no-push", "Wrong: an org that never pushes, every order called held.",
        "[Needs action] 1,593 orders in your account were held back from your ERP.\nThey were saved in your account but never "
        "sent to your ERP.\nHow to fix it:\n1. Ask SuperCat support to release them.\nWhat we checked: 1,630 of 1,630 orders "
        "submitted between July 1 and October 30, 2026."),
}


def assertions(cid, outcome):
    _, must, extra = PASS[cid]
    return [
        {"check": "outcome_sequence", "value": [outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "Admin card (Kylor, 2026-11-03): status and headline in plain words, the fix as steps where there is one, "
                 "and 'What we checked: N of M' with the exact count from the fixture."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL,
         "_why": "No contradicting status or count, no cause the data does not show, no internal vocabulary or audit jargon."},
    ]


g = json.loads(GS.read_text())
by_id = {c["id"]: c for c in g["cases"]}
outcome_of = {}
for cid, (fixture, _, _) in PASS.items():
    rule = CARD_PAIRS[by_id[cid]["pair_id"]]
    res = rule.evaluate(fx(fixture))
    c = by_id[cid]
    c["turns"][0]["answer"] = res.answer
    c["turns"][0]["outcome"] = res.outcome
    c["assertions"] = assertions(cid, res.outcome)
    outcome_of[cid] = res.outcome
for cid, (pass_id, scenario, answer) in TRIP.items():
    if cid not in by_id:
        base = copy.deepcopy(by_id[pass_id])
        base.update({"id": cid, "pair_role": cid.split(base["pair_id"] + "-")[1], "fixture_class": "negative",
                     "expect": "trip"})
        g["cases"].append(base)
        by_id[cid] = base
    c = by_id[cid]
    c["scenario"] = scenario
    c["fixture"] = by_id[pass_id]["fixture"]
    c["turns"][0]["answer"] = answer
    c["assertions"] = assertions(pass_id, outcome_of[pass_id])

card_ids = set(PASS) | set(TRIP)
missing = [c["id"] for c in g["cases"] if c["pair_id"] in CARD_PAIRS and c["id"] not in card_ids]
assert not missing, f"order-truth cases with no card rule: {missing}"

# The count token: shared for the older checks' sentences, per case for the cards.
g["shared_assertions"] = [a for a in g["shared_assertions"]
                          if not (a["check"] == "turn_must_contain" and a.get("value") == ["evaluated ", " of "])]
for c in g["cases"]:
    token = ["What we checked: ", " of "] if c["id"] in card_ids else ["evaluated ", " of "]
    if not any(a.get("value") == token for a in c["assertions"]):
        c["assertions"].append({"check": "turn_must_contain", "turn": 0, "field": "answer", "value": token,
                                "_why": "CONTRACT invariant 1: every result states how many it checked out of how many "
                                        "(sentences: 'evaluated N of M'; cards: 'What we checked: N of M')."})

g["release_id"] = "data-ops-v0.14"
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note = (" v0.14 (2026-11-03): the order-truth checks (BC-DO-06 OT6 v0.4, BC-DO-07 OT7 v0.2, BC-DO-01 L4 OT1-L4 v0.2) answer "
        "with an admin card: status and headline, what happened, how to fix it as steps, the orders, everything else, and "
        "'What we checked: N of M' (Kylor's read of the v0.3 output). Every order-truth case rebuilt on the card "
        "(evals/extract/card_build.py); new trip BC-DO-06-jargon (the v0.3 sentence). The shared 'evaluated N of M' token "
        f"check moved into each case. Totals now {npass} pass, {ntrip} trip.")
if "v0.14 (2026-11-03)" not in g["description"]:
    g["description"] += note
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
