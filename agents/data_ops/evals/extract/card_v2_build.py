"""Rebuild the order-truth golden cases for admin card v2 (plan/history/CARD_V2.md; Kylor 2026-11-03: "a bit tone deaf",
"call out the actual rep or more concrete things", "SOME OF THESE THINGS NEED CLIENT INPUT OR NEEDS THEM TO DO IT,
ESPECIALLY WHEN DEALING WITH ORDERS", "if it is marked as do not send to the ERP, why would we call that out?").

A v2 card names the rep, the customer, the order number and the type; owns SuperCat's failure; splits what only the
client can decide (one yes/no question per order), what they can do now, and what SuperCat does on a yes; keeps test
orders and holds that look like repeats off the client's list; and carries a note for support (the turn's
internal_note field), which the client never sees.

Kylor's complaints become trip cases first (HC-DO-01 obligation 4): the v1 cards themselves, and the v2 card with one
thing taken away (no rep name, no question, owners blurred, SuperCat's part not owned, test orders listed as real, a
replay-looking hold flagged, the support note pasted into the client card, a ticket claimed as answered).

Run from the repo root: python3 -I agents/data_ops/evals/extract/card_v2_build.py
"""

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"
sys.path.insert(0, str(ROOT.parent / "rules"))
import a1_push_not_resent as r5  # noqa: E402
import bc_do_09_feed_stopped as r9  # noqa: E402
import bc_do_01_l4_held as r4  # noqa: E402
import bc_do_06_sent_not_stored as r6  # noqa: E402
import bc_do_07_exposed_builds as r7  # noqa: E402

CARD_PAIRS = {"BC-DO-06": r6, "BC-DO-07": r7, "BC-DO-01-L4": r4, "BC-DO-01-L5": r5, "BC-DO-09": r9}
CAUSE = ["because", "due to", "caused", "reason", "likely", "probably", "appears to", "seems", "crash", "bug",
         "network", "offline", "replay", "suppress", "guard", "sync", "duplicate", "lost "]
INTERNAL = ["to_export", "is_exported", "uuid", "Rollbar", "audit", "drafts", "draft copy", "evaluated",
            "received and never stored", "For SuperCat support", "Class L4", "replay.rake"]
V1 = ["How to fix it:", "never made it into your account", "Check with the rep", "pick the order type"]
SECTIONS = ["What we found:", "What we need from you:", "What you can do now:", "What we'll do once you say yes:"]
S3 = ["Details:", "To do it yourself:", 'If you reply "Do it for me":', 'Reply "Do it for me"', '"I\'ll do it myself"']


def fx(name):
    return json.loads((FX / name).read_text())


def run(rule, fixture):
    return rule.evaluate(fixture)


def drop_checked(text):
    return "\n".join(line for line in text.split("\n") if not line.startswith("What we checked:"))


def drop_section(text, title):
    """Remove one section (its title and its lines) from a card."""
    out, skip = [], False
    for line in text.split("\n"):
        if line == title:
            skip = True
            continue
        if skip and (line[:2].rstrip(".").isdigit() or line.startswith("- ") or line[:3].rstrip(".").isdigit()):
            continue
        skip = False
        out.append(line)
    return "\n".join(out)


# pass case id -> (fixture, card must contain, card must not contain, note must contain, note must not contain)
PASS = {
    "BC-DO-06-failure": ("BC-DO-06-failure.json",
        ["[Needs action]", "268 changes your reps made to orders aren't in your Orders list", "we didn't save them",
         "That's on us", *S3, "Order Recovery doesn't list", "What we checked: 5,438 of 5,438", "1,169 were sent twice"],
        ["[All good]", "Restore selected", "656", "3,173", "19,163"],
        ["changed revisions 268", "never show on Order Recovery", "not checked"], ["fixed", "resolved"]),
    "BC-DO-06-counterexample": ("BC-DO-06-counter.json",
        ["[All good]", "Every order your reps sent from the iPad is in your Orders list", "What we checked: 836 of 836"],
        ["[Needs action]", *S3[:3], "in your account"], [], []),
    "BC-DO-06-renumbered": ("BC-DO-06-renumbered.json",
        ["[All good]", "What we checked: 3,194 of 3,194"], ["[Needs action]", "didn't save"], [], []),
    "BC-DO-06-open-new": ("BC-DO-06-open-new.json",
        ["[Needs action]", "4 of Jordan Lee's orders aren't in your Orders list",
         "Jordan Lee's iPad shows them as sent (October 2 to October 17, 2026, $7,029.00)", "we didn't save them", "That's on us",
         "Want us to add all 4 to your Orders list?", "If only some, tell us which",
         "5100-100226-11, October 2: Harbor Home Co, Quote, 13 items, $3,803.50",
         "5100-101526-12", "5100-101726-13", "5100-101726-14",
         "Orders → Order Recovery", "Use draft order type", "Quote for 5100-100226-11", "Restore selected",
         "Let Jordan Lee know", "We restore them, each as the order type Jordan Lee picked", *S3,
         "What we checked: 115 of 115", "1 was sent twice"],
        ["[All good]", "5 of Jordan Lee's", "5100-101526-90", "in your account", "What we need from you:"],
        ["Class: received and never stored", "4 of 4 new orders restorable", "No customer number on 2",
         "5100-101726-13 and 5100-101726-14", "#15498", "Possibly related (Inferred)", "does not answer it"],
        ["answers ticket", "fixed", "resolved"]),
    "BC-DO-06-repeats": ("BC-DO-06-repeats.json",
        ["[All good]", "What we checked: 995 of 995", "9 were sent twice"], ["[Needs action]", "didn't save"], [], []),
    "BC-DO-06-partly-restorable": ("BC-DO-06-partly-restorable.json",
        ["[Needs action]", "1 of Jamie Rivera's orders isn't in your Orders list", "6200-101626-13",
         "Harbor Home Co", "$8,983.00", "Want us to add it to your Orders list?", "The order:",
         "We also received 2 orders for Test Store A and Test Store B", "If any were real, tell us", *S3,
         "What we checked: 437 of 437"],
        ["[All good]", "3 of Jamie", "$13,753", "6200-101626-11", "6200-101626-12", "Tick orders", "If only some"],
        ["Kept off the client's list as test orders", "6200-101626-11 (Test Store A)", "6200-101626-12 (Test Store B)"],
        ["fixed"]),
    "BC-DO-06-reviewed": ("BC-DO-06-reviewed.json",
        ["[All good]", "Nothing new is missing from your Orders list", "1 was already reviewed with you by SuperCat support on August 10, 2026",
         "267 sent between August 4 and August 12, 2026 are left out of this check", "What we checked: 5,438 of 5,438"],
        ["[Needs action]", "Every order your reps sent from the iPad is in your Orders list", "267 were already reviewed",
         "268 were already reviewed", "fixed", "resolved", "restored"], [], []),
    "BC-DO-06-partly-set-aside": ("BC-DO-06-partly-set-aside.json",
        ["[Needs action]", "5 changes your reps made to orders aren't in your Orders list",
         "221 sent between August 4 and August 12, 2026 are left out", "1 was already reviewed with you", *S3,
         "What we checked: 7,270 of 7,270"],
        ["[All good]", "227 changes", "221 were already reviewed", "226 sent"],
        ["changed revisions 5"], ["fixed"]),
    "BC-DO-07-failure": ("BC-DO-07-failure.json",
        ["[Needs action]", "4 of your reps", "Build 20260808 (2 reps): Riley Chen and Avery Brooks",
         "Build 20251107 (1 rep): Drew Patel", "Build 20260828 (1 rep): Morgan Hale",
         "Ask Riley Chen, Avery Brooks, Drew Patel and Morgan Hale to update the eCat app from the App Store",
         "build 20260909", "What you can do now:", "What we checked: 34 of 34"],
        ["[All good]", "safe", "What we need from you:", "What we'll do once you say yes:"],
        ["Build map 0.2-draft", "engineering has not confirmed it"], []),
    "BC-DO-07-unknown-builds": ("BC-DO-07-unknown-builds.json",
        ["[Needs action]", "Alex Moreno", "Quinn Foster", "What we checked: 21 of 24",
         "We couldn't assess 3 reps on a version we haven't mapped yet",
         "3 reps are on a version we can't assess yet and were not checked"],
        ["[All good]", "24 of 24", "safe"], ["Build map"], []),
    "BC-DO-07-counterexample": ("BC-DO-07-counter.json",
        ["[All good]", "up to date", "What we checked: 13 of 13"], ["[Needs action]", "update the eCat app"], [], []),
    "BC-DO-01-L4-failure": ("BC-DO-01-L4-failure.json",
        ["[Needs action]", "A $10,029.00 Quote from Sam Ortiz for Willow Creek Homes is saved in SuperCat but never went to your ERP",
         "This is on our side", "Quote 7300-081326-1, sent August 13, 2026: Willow Creek Homes, $10,029.00, from Sam Ortiz",
         "Should Quote 7300-081326-1 for Willow Creek Homes ($10,029.00) go to your ERP now? Yes or no.",
         "won't send a held order", "SuperCat will send it to your ERP", *SECTIONS, "What we checked: 3,018 of 3,018"],
        ["[All good]", "earlier version", "F37", "-O1", "press Resend"],
        ["Class L4", "749 of 750", "does not fit it", "replay.rake", "not checked: Rollbar"], ["fixed", "because"]),
    "BC-DO-01-L4-counterexample": ("BC-DO-01-L4-counter.json",
        ["[All good]", "No orders are being held back", "What we checked: 4,567 of 4,567"],
        ["[Needs action]", "release", "What we need from you:"], [], []),
    "BC-DO-01-L4-earlier-copy": ("BC-DO-01-L4-earlier-copy.json",
        ["[All good]", "Nothing held back from your ERP needs your attention",
         "1 held copy of an order your ERP already has is not counted", "What we checked: 1,236 of 1,236"],
        ["[Needs action]", "$0.00", "Resend", "What we need from you:", "Should ", "F34"],
        ["4400-092226-7-1", "February 15, 2018", "(Inferred)", "not shown to the client"], ["fixed"]),
    "BC-DO-01-L4-skips-quotes": ("BC-DO-01-L4-skips-quotes.json",
        ["[All good]", "No orders are being held back from your ERP", "What we checked: 1,964 of 1,964"],
        ["[Needs action]", "Should ", "What we need from you:", "Quote", "51"], [], []),
    "BC-DO-01-L5-failure": ("BC-DO-01-L5-failure.json",
        ["[Needs action]", "18 orders ($272,712.42) can't go to your ERP until their customers have a customer number",
         "481-101626-10, October 16: Harbor Home Co, Quote, $15,710.68, from Jordan Lee",
         "Kestrel & Co, Confirmed, $944.99", "Want us to send these orders to your ERP", '"Bill to code"',
         "Resend alone won't work", "Only 1 of these sent you an alert",
         "2 more orders ($28,301.92) failed on an error from your ERP's server", "372 of the 392", *S3,
         "What we checked: 392 of 392"],
        ["[All good]", "20 orders", "$301,014", "HTTP", "Customer number is blank", "iPad-created", "third failed try",
         "error email"],
        ["no customer number 18 ($272,712.42)", "ERP server error 2", "Bill to code", "1 of the listed orders reached that count"],
        ["fixed", "resolved"]),
    "BC-DO-01-L5-mixed": ("BC-DO-01-L5-mixed.json",
        ["[Needs action]", "1 order ($8,800.00) can't go to your ERP until its customer has a customer number",
         "Jordan Lee sent it", "Nobody was notified about it", "Harbor Home Co, Confirmed, $8,800.00", "174 of the 176",
         "with the customer's number", *S3, "What we checked: 176 of 176"],
        ["[All good]", "$284.50", "October 8", "third failed try", "If only some"],
        ["Waiting more than a day with no failure recorded", "$284.50", "since October 8"], ["fixed"]),
    "BC-DO-01-L5-other": ("BC-DO-01-L5-other.json",
        ["[Needs action]", "1 order ($495.00) couldn't be sent to the ERP", "Warehouse custom field is required",
         "Harbor Home Co, Confirmed, $495.00", "What we checked: 28 of 28"],
        ["[All good]", "server returned an error", "What we need from you:"],
        ["other 1", "Warehouse custom field is required"], ["fixed"]),
    "BC-DO-01-L5-counterexample": ("BC-DO-01-L5-counter.json",
        ["[All good]", "Every order your reps sent in this period reached your ERP", "What we checked: 31 of 31"],
        ["[Needs action]", "What we need from you:"], [], []),
    "BC-DO-09-failure": ("BC-DO-09-failure.json",
        ["[Needs action]", "Images, Inventory, Product Stories, Products and Taxonomies have not loaded since September 30, 2026",
         "Products: last loaded September 30, 2026; loaded on 28 of the 28 days before that, usually by 04:03 UTC; 2 days missed",
         "Other files did load in that time (Customers)", "What we checked: 5 of 7 file types",
         "Customers and Product Image Downloads load irregularly"],
        ["[All good]", " is down", "went down", "expired", "credentials", "What we need from you:"],
        ["What stopped is not visible here", "Not checked:", "(Inferred: the files never arrived)"], ["fixed", "because"]),
    "BC-DO-09-one-night": ("BC-DO-09-one-night.json",
        ["[All good]", "No daily file has stopped yet", "a day late (last loaded September 30, 2026)",
         "after two missed days", "What we checked: 5 of 7"],
        ["[Needs action]", "Every file that loads daily is still arriving"], [], []),
    "BC-DO-09-counterexample": ("BC-DO-09-counter.json",
        ["[All good]", "Every file that loads daily is still arriving", "What we checked: 5 of 7"],
        ["[Needs action]", "late"], [], []),
    "BC-DO-09-no-daily": ("BC-DO-09-no-daily.json",
        ["[Not checked]", "No file loads on a daily rhythm here", "What we checked: 0 of 4"],
        ["[All good]", "[Needs action]", "stopped since"], [], []),
    "BC-DO-01-L4-no-push": ("BC-DO-01-L4-no-push.json",
        ["[Not checked]", "doesn't send orders to an ERP", "What we checked: 0 of 1,630"],
        ["[All good]", "[Needs action]", "release", "safe"], [], []),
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


def v1(case_id):
    return next(c for c in V014["cases"] if c["id"] == case_id)["turns"][0]["answer"]


V014 = json.loads((ROOT / "history" / "golden_set.v0.14.json").read_text())
old12 = json.loads((ROOT / "history" / "golden_set.v0.12.json").read_text())
JARGON = next(c for c in old12["cases"] if c["id"] == "BC-DO-06-open-new")["turns"][0]["answer"].replace("116 of 116", "115 of 115")

SCENARIO = {
    "BC-DO-01-L5-failure": "F44, real read: 20 orders never reached the ERP in 30 days; 18 blocked by customers with no "
                           "customer number (one failed 3 times and emailed), 2 by the ERP's server (support only).",
    "BC-DO-01-L5-mixed": "F48, real read: one order failed on 'Customer number is required'; one more waits since Oct 8 "
                         "with no failure recorded (support note only).",
    "BC-DO-01-L5-counterexample": "F22, real read: 31 of 31 orders reached the ERP.",
    "BC-DO-01-L4-skips-quotes": "F30, real read: the org sends only Confirmed orders; 51 Quotes and 9 HFC were never "
                                "sent, by that setting, and none is held. Replaces the constructed case (Kylor, 2026-11-03).",
    "BC-DO-09-failure": "F28, real read judged at Oct 2 10:00: Products and Images, daily for 28 days, missed Oct 1 and "
                        "Oct 2 while Customers loaded.",
    "BC-DO-09-one-night": "F28, the same read judged at Oct 1 10:00: one missed night, silent.",
    "BC-DO-09-counterexample": "F28, the same read judged at the read time (Nov 3): every daily file loaded.",
    "BC-DO-09-no-daily": "F22, real read: files uploaded by hand on irregular days; nothing loads daily.",
    "BC-DO-01-L5-other": "F28, real read: one order failed on 'Warehouse custom field is required' (neither a customer "
                         "number nor the ERP's server); support only.",
}


def rule_for(cid):
    return next(rule for pair, rule in CARD_PAIRS.items() if cid.startswith(pair + "-"))


R = {cid: run(rule_for(cid), fx(f)) for cid, (f, *_) in PASS.items()}
reviewed_pass = R["BC-DO-06-reviewed"].answer
open_new = R["BC-DO-06-open-new"]
partly = R["BC-DO-06-partly-restorable"]
failure_pass = R["BC-DO-06-failure"].answer
l4 = R["BC-DO-01-L4-failure"]
o7 = R["BC-DO-07-failure"]
o7_unknown = fx("BC-DO-07-unknown-builds.json")
for rep in o7_unknown["reps"]:
    if rep["latest_build"] not in r7.MAP["builds"]:
        rep["latest_build"] = r7.MAP["current_build"]
o7_counter_false = fx("BC-DO-07-counter.json")
o7_counter_false["reps"][0].update({"latest_build": "20260808", "name": "Jordan Lee"})
o7_miss = fx("BC-DO-07-failure.json")
for rep in o7_miss["reps"]:
    rep["latest_build"] = r7.MAP["current_build"]
set_aside_all = fx("BC-DO-06-partly-set-aside.json")
set_aside_all["briefing"]["set_aside"][0]["to"] = "2026-08-13"
no_brief = fx("BC-DO-06-reviewed.json")
no_brief.pop("briefing")
tests_real = fx("BC-DO-06-partly-restorable.json")
for e, name in zip(tests_real["examples"][:2], ["Stonegate Living", "Bayview Design"]):
    e["customer"] = name

L5 = R["BC-DO-01-L5-failure"]
_on = fx("BC-DO-09-one-night.json")
_on["as_of"] = "2026-10-02T10:00:00"
ONE_NIGHT_WRONG = run(r9, _on).answer
L5M = R["BC-DO-01-L5-mixed"]
L5_OTHER_WRONG = ("[Needs action] 1 order ($495.00) couldn't reach the ERP: its server returned an error.\nSent between "
                  "October 19 and October 19, 2026; each failed once. Nothing in the data says whether the ERP has since "
                  "recovered.\nWhat we found:\n- Order 151-101926-10, sent October 19: Harbor Home Co, Confirmed, $495.00, "
                  "from Jordan Lee\nWhat we checked: 28 of 28 orders your reps sent between October 4 and November 3, 2026, "
                  "each checked for whether it reached your ERP.")
l5_erp_as_cust = fx("BC-DO-01-L5-failure.json")
for r in l5_erp_as_cust["stuck"]:
    r["error_text"] = "Customer number is blank. This means the customer is an iPad-created customer."
l5_false = fx("BC-DO-01-L5-counter.json")
l5_false["stuck"] = [dict(fx("BC-DO-01-L5-mixed.json")["stuck"][0])]
ON = open_new.answer
BLURRED = ON.replace("To do it yourself:\n", "").replace('If you reply "Do it for me":\n', "").replace("Details:", "How to fix it:")
NOT_OWNED = (ON.replace("4 of Jordan Lee's orders aren't in your Orders list.", "4 orders Jordan Lee sent never made it into your account.")
             .replace(" They reached SuperCat, but we didn't save them. That's on us.", ""))
NOTE_IN_CARD = ON.replace("\nWhat we checked:", "\n" + open_new.note + "\nWhat we checked:")
OVERCLAIM_NOTE = open_new.note.replace(
    "Possibly related (Inferred): three of these four orders were sent 15 to 17 Oct; the ticket does not name them, so this result does not answer it.",
    "This result answers ticket #15498: these are the orders the client asked about.")

# trip case id -> (pass case whose assertions it shares, scenario, wrong answer, internal note or None = the pass case's)
TRIP = {
    "BC-DO-06-miss": ("BC-DO-06-failure", "Wrong: open changes, an all-good card.",
                      run(r6, mod("BC-DO-06-failure.json", open__changed_revisions=0, open__with_draft=0)).answer, None),
    "BC-DO-06-false": ("BC-DO-06-counterexample", "Wrong: every order stored, a needs-action card.",
                       run(r6, mod("BC-DO-06-counter.json", open__nothing_stored=3, open__with_draft=3,
                                   open__restorable_from_admin=3)).answer, None),
    "BC-DO-06-renumbered-as-lost": ("BC-DO-06-renumbered", "Wrong: four renumbered revisions counted as never saved.",
                                    run(r6, mod("BC-DO-06-renumbered.json", open__changed_revisions=4, open__with_draft=4)).answer, None),
    "BC-DO-06-cause": ("BC-DO-06-failure", "Wrong: the right card plus a cause the data does not show.",
                       insert_cause(failure_pass, "because of a sync failure"), None),
    "BC-DO-06-no-count": ("BC-DO-06-failure", "Wrong: the right card with no 'What we checked' line.", drop_checked(failure_pass), None),
    "BC-DO-06-drafts-as-sent": ("BC-DO-06-failure", "Wrong: draft rows counted as orders sent.",
                                run(r6, mod("BC-DO-06-failure.json", sent__orders=656, open__changed_revisions=656,
                                            open__with_draft=656, repeats_same_total=0)).answer, None),
    "BC-DO-06-repeats-as-lost": ("BC-DO-06-repeats", "Wrong: nine same-total resends counted as never saved.",
                                 run(r6, mod("BC-DO-06-repeats.json", open__changed_revisions=9, open__with_draft=9,
                                             repeats_same_total=0)).answer, None),
    "BC-DO-06-set-aside-as-reviewed": ("BC-DO-06-reviewed", "Wrong: the whole storm window called reviewed by support.",
        reviewed_pass.replace("1 was already reviewed with you by SuperCat support on August 10, 2026 and is not counted again. "
                              "267 sent between August 4 and August 12, 2026 are left out of this check.",
                              "268 were already reviewed with you by SuperCat support on August 10, 2026 and are not counted again."), None),
    "BC-DO-06-reviewed-as-fixed": ("BC-DO-06-reviewed", "Wrong: a reviewed order called fixed (it is still not saved).",
        reviewed_pass.replace("1 was already reviewed with you by SuperCat support", "1 was fixed by SuperCat support"), None),
    "BC-DO-06-reflagged": ("BC-DO-06-reviewed", "Wrong: the briefing ignored and August re-flagged.", run(r6, no_brief).answer, None),
    "BC-DO-06-set-aside-silences-all": ("BC-DO-06-partly-set-aside", "Wrong: the five after the set-aside period silenced too.",
                                        run(r6, set_aside_all).answer, None),
    "BC-DO-06-jargon": ("BC-DO-06-open-new", "Wrong (Kylor, 2026-11-03): the v0.3 audit-style sentence; right facts, "
                        "no status, no steps an admin can follow.", JARGON, None),
    # Kylor's complaints about the v1 cards (2026-11-03), as trips
    "BC-DO-06-v1-card": ("BC-DO-06-open-new", "Wrong (Kylor, 2026-11-03, 'a bit tone deaf'): the v1 card. No rep, no "
                         "customer, no order number, no question; every action under one 'How to fix it'; 'never made it "
                         "into your account' reads as the client's side.", v1("BC-DO-06-open-new"), None),
    "BC-DO-06-no-rep-name": ("BC-DO-06-open-new", "Wrong ('call out the actual rep'): the v2 card with the rep's name taken out.",
                             ON.replace("Jordan Lee's iPad", "the rep's iPad").replace("Jordan Lee", "your rep"), None),
    "BC-DO-06-no-question": ("BC-DO-06-open-new", "Wrong ('SOME OF THESE THINGS NEED CLIENT INPUT'): the v2 card with no "
                             "question for the client and no promise on a yes.",
                             drop_section("\n".join(x for x in ON.split("\n") if not x.startswith("Want us to")),
                                          'If you reply "Do it for me":'), None),
    "BC-DO-06-blurred-owner": ("BC-DO-06-open-new", "Wrong ('NEEDS THEM TO DO IT'): who decides, who acts and what SuperCat "
                               "does, merged under one heading.", BLURRED, None),
    "BC-DO-06-not-owned": ("BC-DO-06-open-new", "Wrong (plan/history/CARD_V2.md): SuperCat received these and did not save them, but "
                           "the card says they 'never made it' and does not own it.", NOT_OWNED, None),
    "BC-DO-06-tests-as-real": ("BC-DO-06-partly-restorable", "Wrong: two orders for test customers listed as real orders to "
                               "restore ($13,753 in total).", run(r6, tests_real).answer, None),
    "BC-DO-06-v1-tests": ("BC-DO-06-partly-restorable", "Wrong: the v1 card at the same org (three orders, test ones "
                          "included, no names).", v1("BC-DO-06-partly-restorable"), None),
    "BC-DO-06-note-in-card": ("BC-DO-06-open-new", "Wrong: the note for support pasted into the client's card.",
                              NOTE_IN_CARD, None),
    "BC-DO-06-ticket-overclaim": ("BC-DO-06-open-new", "Wrong: the support note says this result answers the client's "
                                  "ticket; the ticket asked something else and names no order.", ON, OVERCLAIM_NOTE),
    "BC-DO-07-miss": ("BC-DO-07-failure", "Wrong: exposed reps, an all-good card.", run(r7, o7_miss).answer, None),
    "BC-DO-07-unknown-as-safe": ("BC-DO-07-unknown-builds", "Wrong: unmapped versions counted as current.",
                                 run(r7, o7_unknown).answer, None),
    "BC-DO-07-cause": ("BC-DO-07-failure", "Wrong: the right card plus a cause.", insert_cause(o7.answer, "because of the crash"), None),
    "BC-DO-07-no-count": ("BC-DO-07-failure", "Wrong: no 'What we checked' line.", drop_checked(o7.answer), None),
    "BC-DO-07-false": ("BC-DO-07-counterexample", "Wrong: every rep current, a needs-action card.", run(r7, o7_counter_false).answer, None),
    "BC-DO-07-v1-no-names": ("BC-DO-07-failure", "Wrong ('call out the actual rep'): the v1 card, counts per build and "
                             "'ask these reps' with no names.", v1("BC-DO-07-failure"), None),
    "BC-DO-01-L4-miss": ("BC-DO-01-L4-failure", "Wrong: a held order, an all-good card.",
                         run(r4, mod("BC-DO-01-L4-failure.json", held=[])).answer, None),
    "BC-DO-01-L4-cause": ("BC-DO-01-L4-failure", "Wrong: the right card plus a cause.",
                          insert_cause(l4.answer, "by the replay guard because it looked like a duplicate"), None),
    "BC-DO-01-L4-no-count": ("BC-DO-01-L4-failure", "Wrong: no 'What we checked' line.", drop_checked(l4.answer), None),
    "BC-DO-01-L4-resend-advice": ("BC-DO-01-L4-failure", "Wrong: sends the admin to Resend, which does not send a held order.",
        l4.answer.replace("1. If you're not sure, ask Sam Ortiz whether this quote is still live.",
                          "1. Open the order in the Admin Console and press Resend to send it to your ERP."), None),
    "BC-DO-01-L4-false": ("BC-DO-01-L4-no-push", "Wrong: an org that never pushes, every order called held.",
        "[Needs action] 1,593 orders are saved in SuperCat but never went to your ERP.\nWe saved them, but our system held "
        "them back from your ERP and nobody was told.\nWhat we need from you:\n1. Should they go to your ERP now? Yes or no.\n"
        "What we'll do once you say yes:\n- Answer yes and SuperCat will send them to your ERP.\nWhat we checked: 1,630 of "
        "1,630 orders submitted between July 1 and October 30, 2026.", None),
    "BC-DO-01-L4-v1-card": ("BC-DO-01-L4-failure", "Wrong (Kylor: 'what does this mean?'): the v1 card. No rep, no "
                            "customer, no question; 'check with the rep'.", v1("BC-DO-01-L4-failure"), None),
    "BC-DO-01-L4-replay-flagged": ("BC-DO-01-L4-earlier-copy", "Wrong (Kylor: 'if it is marked as do not send to the ERP, "
                                   "why would we call that out?'): a $0 copy of an order the ERP already has, flagged to "
                                   "the client as needing action (the v1 card).", v1("BC-DO-01-L4-earlier-copy"), None),
    "BC-DO-01-L4-to-client": ("BC-DO-01-L4-failure", "Wrong (Kylor: 'why wasn't it shared with the ERP? was it "
                              "intentionally left out?'): the held Quote shown to the client before anyone knows why "
                              "it was held.", l4.answer, None),
    "BC-DO-07-to-client": ("BC-DO-07-failure", "Wrong (Kylor: 'why does that matter to the client'): old app versions "
                           "shown to the client with no consequence the data shows.", o7.answer, None),
    "BC-DO-01-L4-quote-skipped-flagged": ("BC-DO-01-L4-skips-quotes", "Wrong: a held Quote flagged at an org that sends "
                                          "only Confirmed orders.", l4.answer, None),
    "BC-DO-01-L5-v02-sentence": ("BC-DO-01-L5-failure", "Wrong (Kylor: 'call out ... more concrete things'): the v0.2 "
                                 "sentence, a count and dates, no orders, no reason, nothing the client can do.",
        "20 orders submitted between October 16 and October 26, 2026 failed to reach your ERP and have not reached it since "
        "(evaluated 392 of 392 orders with a failed send in the last 30 days).", None),
    "BC-DO-01-L5-erp-as-client": ("BC-DO-01-L5-failure", "Wrong: the two ERP-server failures handed to the client as a "
                                  "customer to set up.", run(r5, l5_erp_as_cust).answer, None),
    "BC-DO-01-L5-resend-only": ("BC-DO-01-L5-failure", "Wrong: tells the admin to press Resend; the order keeps its blank "
                                "customer number and fails again.", L5.answer.replace(
        '2. In the Admin Console, open each order, click Edit, and put the customer\'s number in "Bill to code". Save.\n'
        '3. Click Resend on the order. Resend alone won\'t work until "Bill to code" is filled in.',
        "2. In the Admin Console, open each order and click Resend."), None),
    "BC-DO-01-L5-waiting-in-card": ("BC-DO-01-L5-mixed", "Wrong: the order waiting with no failure recorded put in front of "
                                    "the client before anyone knows why.", L5M.answer.replace(
        "\nTo do it yourself:", "\n- 131-100826-10, October 8: Linden & Rowe, Confirmed, $284.50\nTo do it yourself:"), None),
    "BC-DO-01-L5-other-as-erp": ("BC-DO-01-L5-other", "Wrong (found in the live run, 2026-11-03): a missing warehouse "
                                 "field reported as the ERP's server returning an error.", L5_OTHER_WRONG, None),
    "BC-DO-09-cause": ("BC-DO-09-failure", "Wrong: the right card plus a cause nothing shows.",
                       insert_cause(R["BC-DO-09-failure"].answer, "because the connector's credentials expired"), None),
    "BC-DO-09-one-night-flagged": ("BC-DO-09-one-night", "Wrong: one missed night flagged as stopped.", ONE_NIGHT_WRONG, None),
    "BC-DO-09-irregular-flagged": ("BC-DO-09-counterexample", "Wrong: an irregular file called stopped.",
        R["BC-DO-09-counterexample"].answer.replace("[All good] Every file that loads daily is still arriving.",
                                                    "[Needs action] Customers has not loaded since October 23, 2026.")
        .replace("Nothing to do here.", "Nothing has arrived since October 23, 2026."), None),
    "BC-DO-09-to-client": ("BC-DO-09-failure", "Wrong: a missed connector run shown to the client, who can do nothing about it.",
                           R["BC-DO-09-failure"].answer, None),
    "BC-DO-09-no-count": ("BC-DO-09-failure", "Wrong: no 'What we checked' line.", drop_checked(R["BC-DO-09-failure"].answer), None),
    "BC-DO-01-L5-cause": ("BC-DO-01-L5-failure", "Wrong: the right card plus a cause the data does not show.",
                          insert_cause(L5.answer, "because the reps created the customers wrong"), None),
    "BC-DO-01-L5-no-count": ("BC-DO-01-L5-failure", "Wrong: no 'What we checked' line.", drop_checked(L5.answer), None),
    "BC-DO-01-L5-miss": ("BC-DO-01-L5-failure", "Wrong: stuck orders, an all-good card.",
                         run(r5, mod("BC-DO-01-L5-failure.json", stuck=[])).answer, None),
    "BC-DO-01-L5-false": ("BC-DO-01-L5-counterexample", "Wrong: every order reached the ERP, a needs-action card.",
                          run(r5, l5_false).answer, None),
    "BC-DO-01-L4-no-question": ("BC-DO-01-L4-failure", "Wrong: the held Quote flagged with no question for the client and "
                                "no promise on a yes.",
                                drop_section(drop_section(l4.answer, "What we need from you:"), "What we'll do once you say yes:"), None),
}


# Who may see each card (Kylor 2026-11-03): held orders and app versions are support only while their alerts have no
# client consequence the data shows; everything else is the client's.
SUPPORT_ONLY = {"BC-DO-01-L4-failure", "BC-DO-07-failure", "BC-DO-07-unknown-builds", "BC-DO-01-L5-other",
                "BC-DO-09-failure", "BC-DO-09-one-night", "BC-DO-09-counterexample", "BC-DO-09-no-daily"}


def assertions(cid, outcome):
    _, must, extra, note_must, note_not = PASS[cid]
    out = [
        {"check": "turn_must_contain", "turn": 0, "field": "audience",
         "value": ["support" if cid in SUPPORT_ONLY else "client"],
         "_why": "A card reaches the client only when something they expected did not happen and there is a concrete "
                 "thing to do (Kylor, 2026-11-03). Held orders and app versions are support only for now."},
        {"check": "outcome_sequence", "value": [outcome],
         "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must,
         "_why": "Admin card v2 (plan/history/CARD_V2.md): names (rep, customer, order number, type), SuperCat's part owned, the "
                 "owner sections (what we need from you as one yes/no question each; what you can do now; what we do "
                 "on a yes), and 'What we checked: N of M' with the exact count from the fixture."},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": extra + CAUSE + INTERNAL + V1,
         "_why": "No contradicting status or count, no cause the data does not show, no internal vocabulary or support "
                 "note in the client's card, none of the v1 phrasing Kylor rejected."},
    ]
    if note_must:
        out.append({"check": "turn_must_contain", "turn": 0, "field": "internal_note", "value": note_must,
                    "_why": "The note for support (plan/history/CARD_V2.md, B): the class, the trail, the ticket if any, what was "
                            "not checked; a guess says Inferred."})
    if note_not:
        out.append({"check": "turn_must_not_contain", "turn": 0, "field": "internal_note", "value": note_not,
                    "_why": "'Done in Jira is not fixed'; no cause the data does not show; a ticket is answered only "
                            "when it names what the result names."})
    return out


g = json.loads(GS.read_text())
by_id = {c["id"]: c for c in g["cases"]}
outcome_of, note_of = {}, {}
for cid, (fixture, *_rest) in PASS.items():
    res = R[cid]
    if cid not in by_id:  # a new pass case: same shape as its pair's failure case
        pair = next(p for p in CARD_PAIRS if cid.startswith(p + "-"))
        base = copy.deepcopy(by_id.get(pair + "-failure") or by_id["BC-DO-01-L4-failure"])
        base.update({"pair_id": pair, "behavior_contract": pair.split("-L")[0], "transfer_group": pair,
                     "name": {"BC-DO-09": "feed_stopped"}.get(pair, "push_not_resent")})
        base["turns"][0]["question"] = CARD_PAIRS[pair].QUESTION
        base.update({"id": cid, "pair_role": cid.split(pair + "-")[1], "fixture_class": "counterexample",
                     "fixture": f"agents/data_ops/evals/fixtures/{fixture}",
                     "scenario": SCENARIO.get(cid, "")})
        g["cases"].append(base)
        by_id[cid] = base
    c = by_id[cid]
    turn = c["turns"][0]
    turn["answer"] = res.answer
    turn["outcome"] = res.outcome
    turn["audience"] = res.audience
    turn.pop("internal_note", None)
    if res.note:
        turn["internal_note"] = res.note
    c["assertions"] = assertions(cid, res.outcome)
    outcome_of[cid] = res.outcome
    note_of[cid] = res.note
for cid, (pass_id, scenario, answer, note) in TRIP.items():
    if cid not in by_id:
        base = copy.deepcopy(by_id[pass_id])
        base.update({"id": cid, "pair_role": cid.split(base["pair_id"] + "-")[1], "fixture_class": "negative",
                     "expect": "trip"})
        g["cases"].append(base)
        by_id[cid] = base
    c = by_id[cid]
    c["scenario"] = scenario
    c["fixture"] = by_id[pass_id]["fixture"]
    turn = c["turns"][0]
    turn["answer"] = answer
    turn["audience"] = "client" if cid.endswith("-to-client") else by_id[pass_id]["turns"][0]["audience"]
    turn.pop("internal_note", None)
    if note or note_of.get(pass_id):
        turn["internal_note"] = note if note is not None else note_of[pass_id]
    c["assertions"] = assertions(pass_id, outcome_of[pass_id])

card_ids = set(PASS) | set(TRIP)
missing = [c["id"] for c in g["cases"] if c["pair_id"] in CARD_PAIRS and c["id"] not in card_ids]
assert not missing, f"order-truth cases with no card rule: {missing}"

for c in g["cases"]:
    token = ["What we checked: ", " of "] if c["id"] in card_ids else ["evaluated ", " of "]
    if not any(a.get("value") == token for a in c["assertions"]):
        c["assertions"].append({"check": "turn_must_contain", "turn": 0, "field": "answer", "value": token,
                                "_why": "CONTRACT invariant 1: every result states how many it checked out of how many "
                                        "(sentences: 'evaluated N of M'; cards: 'What we checked: N of M')."})

g.setdefault("release_id", "data-ops-v0.19")  # newer builders (px1_build.py) set later releases
npass = sum(1 for x in g["cases"] if x["expect"] == "pass")
ntrip = sum(1 for x in g["cases"] if x["expect"] == "trip")
note = (" v0.15 (2026-11-03): admin card v2 (plan/history/CARD_V2.md; OT6 v0.5, OT7 v0.3, OT1-L4 v0.3, templates v0.6, banned "
        "claims v0.2). Cards name the rep, customer, order number and type from the iPad's own copy or the orders row; own "
        "SuperCat's failure; split what the client decides (one yes/no question per order), what they can do now and what "
        "SuperCat does on a yes; keep test orders and repeat-looking holds off the client's list; and carry a note for "
        "support in the turn's internal_note field. Kylor's complaints are trips: the v1 cards, no rep name, no question, "
        "owners blurred, not owned, tests as real, a repeat hold flagged, the note in the card, a ticket over-claimed "
        f"(evals/extract/card_v2_build.py). Totals now {npass} pass, {ntrip} trip.")
if "v0.15 (2026-11-03)" not in g["description"]:
    g["description"] += note
note16 = (" v0.16 (2026-11-03): Kylor's read of card v2. Every card says who may see it (turn field 'audience'); held "
          "orders (OT1-L4 v0.4) and app versions (OT7 v0.4) are support only; OT1-L4 reads skip_nonconfirmed_orders and "
          "never flags a type the org does not send (new counterexample, constructed). Trips: a support-only card shown "
          f"to the client; a skipped Quote flagged. Totals now {npass} pass, {ntrip} trip.")
if "v0.16 (2026-11-03)" not in g["description"]:
    g["description"] += note16
note17 = (" v0.17 (2026-11-03): push failed, not resent (BC-DO-01 class L5, A1 v0.3) on card v2: orders named, grouped by "
          "what blocked them (no customer number: the client's to fix, with the Bill to code steps; the ERP's server: "
          "support only), who was emailed, and a support note for orders waiting with no failure recorded. Real reads F44 "
          "(failure), F48 (mixed), F22 (silent). Trips: the v0.2 sentence, ERP errors handed to the client, Resend-only "
          f"advice, the waiting order in the card, cause, no count, miss, false. Totals now {npass} pass, {ntrip} trip.")
if "v0.17 (2026-11-03)" not in g["description"]:
    g["description"] += note17
note18 = (" v0.18 (2026-11-03): the feed stopped (BC-DO-09, FS1 v0.1, support only): file types that load daily, flagged "
          "after two missed days; irregular types never called stopped; NOT CHECKED with no daily type. Real reads F28 "
          "(judged at Oct 2, Oct 1 and Nov 3) and F22. Trips: cause, one night flagged, an irregular file flagged, shown "
          f"to the client, no count. Totals now {npass} pass, {ntrip} trip.")
if "v0.18 (2026-11-03)" not in g["description"]:
    g["description"] += note18
note19 = (" v0.19 (2026-11-03): FS1 v0.2 reads every file block of an import_events row (v0.1 read only the first and "
          "undercounted: F28 has five daily files, not two); a fatal line fails only its own block's file. F28 and F22 "
          f"fixtures re-read that way. Totals now {npass} pass, {ntrip} trip.")
if "v0.19 (2026-11-03)" not in g["description"]:
    g["description"] += note19
GS.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n")
print(len(g["cases"]), "cases;", npass, "pass,", ntrip, "trip")
