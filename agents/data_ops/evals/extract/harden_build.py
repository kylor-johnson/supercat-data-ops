"""Hardening golden cases (plan/tasks/HARDEN.md, main track step 2): the live run's eight mistakes and the three shared
rules, each frozen from the saved 2026-11-06 reads with its opposite. New cases only (ids HD-*); no existing
expectation changes.

Step 1 (--fixtures): freeze each check's input with live_run_freeze.freeze_fx (scrubbed, L-codes only) into
evals/fixtures/HD-*.json; two are derived from a frozen input, and say so.
Step 2 (default): run every case's check on its fixture twice (evals/extract/harden_answers.py): with this tree's
rules for the right answers (expect pass), and with the rules before the hardening (--old, a checkout of main at
988e36a) for the wrong answers the live run wrote (expect trip). Each trip shares its pass partner's assertions and
must trip on them. Appends the cases to evals/golden_set.json (bumping its release id) after a history copy.
LOCKED item 27 (2026-11-10): the HD-I27 cases; their one wrong answer is what the branch wrote before item 27
(--pre27, a checkout of do/harden at 90890a8: the ship-to refusal support-only).

    python3 -I agents/data_ops/evals/extract/harden_build.py --fixtures
    python3 -I agents/data_ops/evals/extract/harden_build.py --old <checkout of main at 988e36a> --pre27 <checkout at 90890a8>
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_OPS = HERE.parents[1]
REPO = DATA_OPS.parents[1]
FIX = DATA_OPS / "evals" / "fixtures"
GOLDEN = DATA_OPS / "evals" / "golden_set.json"
HISTORY = DATA_OPS / "evals" / "history"
REL = "agents/data_ops/evals/fixtures"

# fixture name -> (org id, live code, rule key); derived ones -> (base fixture, what to remove, why)
FROZEN = {
    "HD-L2-RV1": (287, "L2", "RV1"), "HD-L4-RV1": (273, "L4", "RV1"),
    "HD-L2-DO-06": (287, "L2", "DO-06"), "HD-L4-DO-06": (273, "L4", "DO-06"),
    "HD-L2-FS1": (287, "L2", "BC-DO-09"), "HD-L4-FS1": (273, "L4", "BC-DO-09"), "HD-L1-FS1": (227, "L1", "BC-DO-09"),
    "HD-L2-A1": (287, "L2", "BC-DO-01-L5"), "HD-L1-A1": (227, "L1", "BC-DO-01-L5"),
    "HD-L2-OT6": (287, "L2", "BC-DO-06"), "HD-L3-OT6": (302, "L3", "BC-DO-06"),
    "HD-L2-CR1": (287, "L2", "BC-DO-11"), "HD-L4-OW1": (273, "L4", "BC-DO-08"),
    "HD-L2-PX1": (287, "L2", "BC-DO-05"), "HD-L3-PX1": (302, "L3", "BC-DO-05"),
}
SHIP_TO = "No records found for the specified ShipTo"


def _refused(r: dict) -> bool:
    """The order L2's ERP refused on its ship-to (counted, not the Quote the ERP takes none of)."""
    return SHIP_TO in r.get("error_text", "") and r.get("type") != "Quote"


def _drop(fx: dict, keep) -> dict:
    """Remove orders from the stuck list and from the order counts they were part of, so the counts still close."""
    gone = [r for r in fx["stuck"] if not keep(r)]
    fx["stuck"] = [r for r in fx["stuck"] if keep(r)]
    fx["orders"]["submitted"] -= len(gone)
    for t in fx.get("type_counts") or []:
        t["submitted"] -= sum(1 for r in gone if r.get("type") == t["type"])
    return fx


def _tie(fx: dict) -> dict:
    """L2's order reads with the two orders whose only message is the 'PO# Already Exists' 400 removed: that message
    and 'Warehouse custom field is required' then tie at 3 orders each (the opposite for the tie wording). LOCKED item
    27: the ship-to refusal is removed too, so the support-only headline the tie wording lives in is still written."""
    fx["stuck"] = [r for r in fx["stuck"] if not ("Already Exists" in r.get("error_text", "") and " | " not in r["error_text"])
                   and not _refused(r)]
    return fx


def _ours(fx: dict) -> dict:
    """LOCKED item 27, opposite: L2's order reads without the ship-to refusal; what's left failed on SuperCat's own
    check before sending ('Warehouse custom field is required') or on an ERP 400 that names no missing record."""
    return _drop(fx, lambda r: not _refused(r))


LIVE_SINCE = "2026-08-10"


def _before_live(fx: dict) -> dict:
    """LOCKED items 26 and 27: a go-live date set after the August 7 refusal (made up for the test; L2's push took
    orders from May), so the refusal is build noise."""
    fx["org"]["push_live_since"] = LIVE_SINCE
    return fx


def _before_live_only(fx: dict) -> dict:
    """As _before_live, with every stuck order but the two ship-to refusals removed (the Quote stays left out by type)."""
    return _drop(_before_live(fx), lambda r: SHIP_TO in r.get("error_text", ""))


DERIVED = {
    "HD-L2-A1-no-type-counts": ("HD-L2-A1", "type_counts",
                                "the order-type read's per-type counts removed, as the live run's input had them"),
    "HD-L1-A1-none-waiting": ("HD-L1-A1", "waiting_no_failure",
                              "the orders waiting with no failure removed (derived; the opposite of mistake 3)"),
    "HD-L2-A1-tie": ("HD-L2-A1", _tie, "the two orders whose only message is the PO# 400 removed, so two messages "
                                       "tie at the top (derived; the opposite for the tie wording, review round 4); "
                                       "the ship-to refusal removed too (LOCKED item 27)"),
    "HD-L2-A1-ours": ("HD-L2-A1", _ours, "the ship-to refusal removed, with the order counts it was part of (derived; "
                                         "LOCKED item 27's opposite: what's left is SuperCat's own check or an ERP 400 "
                                         "that names no missing record)"),
    "HD-L2-A1-before-live": ("HD-L2-A1", _before_live, f"a go-live date of {LIVE_SINCE} added, after the ship-to "
                                                       "refusal (made up for the test; LOCKED items 26 and 27)"),
    "HD-L2-A1-before-live-only": ("HD-L2-A1", _before_live_only,
                                  f"a go-live date of {LIVE_SINCE} added (made up for the test), and every stuck order "
                                  "but the two ship-to refusals removed with the order counts they were part of "
                                  "(LOCKED items 26 and 27)"),
}


def write_fixtures() -> None:
    sys.path.insert(0, str(HERE))
    import live_run_freeze

    for name, (org, code, key) in FROZEN.items():
        fx = live_run_freeze.freeze_fx(org, code, key)
        (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"froze {name} ({key}, {code}): {len(json.dumps(fx)):,} bytes")
    for name, (base, drop, why) in DERIVED.items():
        fx = json.loads((FIX / f"{base}.json").read_text(encoding="utf-8"))
        if callable(drop):
            fx = drop(fx)
        else:
            fx[drop] = [] if drop == "waiting_no_failure" else None
            if fx[drop] is None:
                del fx[drop]
        fx["frozen"] = f"{fx['frozen']}; derived from {base}.json: {why}"
        (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"derived {name} from {base}")


def answers(rules_dir: Path, jobs: list[dict]) -> dict:
    proc = subprocess.run([sys.executable, "-I", str(HERE / "harden_answers.py"), str(rules_dir)],
                          input=json.dumps(jobs), capture_output=True, text=True, cwd=str(REPO))
    if proc.returncode:
        raise SystemExit(proc.stderr)
    return json.loads(proc.stdout)


C, N = "turn_must_contain", "turn_must_not_contain"
QUESTIONS = {"RV1": "Which loads were accepted with refused lines or warnings?", "DO-06": "Was any file refused whole?",
             "BC-DO-09": "Are the files that load every day still arriving?",
             "BC-DO-01-L5": "Did my submitted orders reach my ERP?",
             "BC-DO-06": "Is every order my reps sent in my Orders list?",
             "BC-DO-11": "Did every customer in my customers file load?",
             "BC-DO-08": "Is one inventory file replacing another?",
             "BC-DO-05": "Did an import fail any of my pictures?"}
CONTRACTS = {"RV1": "RV1", "DO-06": "A2", "BC-DO-09": "BC-DO-09", "BC-DO-01-L5": "BC-DO-01", "BC-DO-06": "BC-DO-06",
             "BC-DO-11": "BC-DO-11", "BC-DO-08": "BC-DO-08", "BC-DO-05": "BC-DO-05"}
COVER_L2 = "October 30 to November 6, 2026, not 30 days"

# id, fixture, rule key, what it pins, assertions [(check, field, values, why)], trip (id, scenario) or None
CASES = [
    ("HD-R1-refused-lines-capped", "HD-L2-RV1", "RV1",
     "Rule 1 (mistake 1): L2's import-log read hit its LIMIT (500 events, October 30 to November 6); the refused-lines "
     "line names the dates it covered, never 'in the last 30 days'.",
     [(C, "run_record_line", ["Loads with refused lines or warnings: finding", COVER_L2], "the dates the read covered"),
      (N, "run_record_line", ["in the last 30 days"], "a capped read never speaks for 30 days"),
      (C, "internal_note", ["This read covers October 30 to November 6, 2026, not 30 days"], "support sees it too")],
     ("HD-R1-refused-lines-last30", "Wrong (the live run): the capped read said 'in the last 30 days'.")),
    ("HD-R1-refused-lines-full", "HD-L4-RV1", "RV1",
     "Rule 1, opposite: L4's read held every load in 30 days (41 imports); it is judged and says 'in the last 30 days'.",
     [(C, "run_record_line", ["in the last 30 days"], "a full read keeps its window"),
      (N, "run_record_line", ["This read covers", "not 30 days"], "no capped-read line on a full read")], None),
    ("HD-R1-refused-whole-capped", "HD-L2-DO-06", "DO-06",
     "Rule 1: the refused-whole check on L2's capped read names the dates it covered.",
     [(C, "run_record_line", ["Files refused whole: clean", "This read covers " + COVER_L2], "dates covered"),
      (C, "audience", ["run_record"], "a clean run is its run-record line")],
     ("HD-R1-refused-whole-no-dates", "Wrong (the live run): '500 of 500 imports' with no dates on a capped read.")),
    ("HD-R1-refused-whole-full", "HD-L4-DO-06", "DO-06",
     "Rule 1, opposite: L4's full read; no capped-read line.",
     [(C, "run_record_line", ["Files refused whole: clean", "41 of 41"], "judged"),
      (N, "run_record_line", ["This read covers"], "no capped-read line on a full read")], None),
    ("HD-M1-feeds-capped", "HD-L2-FS1", "BC-DO-09",
     "Mistake 1 (rule 1): on L2's capped read the feed check judges no feed, names the dates read, and calls none "
     "irregular.",
     [("outcome_sequence", None, ["suppressed_for_capability"], "NOT CHECKED, never judged on 7 days"),
      (C, "run_record_line", ["covers only October 30 to November 6, 2026", "NOT CHECKED"], "the dates read"),
      (N, "run_record_line", ["irregular"], "a capped read can't show a feed is irregular")],
     ("HD-M1-feeds-capped-irregular", "Wrong (the live run): every feed called irregular on a 7-day capped read.")),
    ("HD-M1-feeds-full", "HD-L4-FS1", "BC-DO-09",
     "Mistakes 1 and 7, opposite: L4's full read; daily Inventory still judged; irregular feeds aren't named as stopped.",
     [("outcome_sequence", None, ["useful_empty"], "judged and clean"),
      (C, "run_record_line", ["Inventory: each loaded on its usual day"], "the daily feed is still judged"),
      (N, "run_record_line", ["too new to watch", "covers only"], "no irregular feed named as stopped")], None),
    ("HD-M7-feeds-too-new", "HD-L1-FS1", "BC-DO-09",
     "Mistake 7: L1's feeds began loading daily in late October (too new for the 24-of-28 rhythm) and then missed days "
     "(the Nov 2 stop, a board case); the note names each with its missed days and last load, never silence.",
     [(C, "internal_note", ["Customers: NOT CHECKED: too new to watch (loaded daily October 19 to November 1, 2026, then "
                            "missed November 2, 3 and 5), last load November 6, 2026.",
                            "Inventory: NOT CHECKED: too new to watch"], "named for support"),
      (C, "run_record_line", ["Customers: NOT CHECKED: too new to watch"], "and on the run record"),
      (N, "run_record_line", ["Customers, Images, Inventory"], "not listed as irregular")],
     ("HD-M7-feeds-silent", "Wrong (the live run): the stopped daily feeds called irregular, nothing said.")),
    ("HD-R2-orders-sentence-dropped", "HD-L2-A1-no-type-counts", "BC-DO-01-L5",
     "Rule 2 (mistake 2's cause): with no per-type count, 'took none of' has nothing behind it and the claim check drops "
     "that sentence; the finding stays: 1 order refused by the ERP on its ship-to ($31,219.00, LOCKED item 27), 8 "
     "($65,045.23) on errors from the ERP or SuperCat's own checks, 1 Quote left out ($16,941.00), 107 of 117 reached, "
     "with the dropped sentence and the rule, for support. Not NOT CHECKED.",
     [("outcome_sequence", None, ["available"], "the finding stays"),
      (C, "audience", ["support"], "a card that lost a required part isn't shown"),
      (C, "run_record_line", ["Orders to the ERP: finding", "117 of 117",
                              "Not in your ERP: 10 orders ($113,205.23)",
                              "1 refused by your ERP on your own data ($31,219.00)",
                              "8 failed on other errors, from your ERP or from SuperCat's own checks before sending "
                              "($65,045.23)",
                              "1 of an order type your ERP took none of in this period ($16,941.00, not counted)",
                              "107 of the 117 orders that reached SuperCat from your reps in this period reached your ERP",
                              "Dropped from the card by the claim check (quantifier_covers_set"],
       "every class not in the ERP with its count and dollars, the N of M, and the dropped sentence (review round 1)"),
      (N, "run_record_line", ["doesn't list"], "the counts close (117 - 107 = 10): no gap is named (review round 2)"),
      (C, "run_record_line", ["Orders to the ERP: finding. Your ERP refused 1 order ($31,219.00) from your reps."],
       "the kept headline whole on the line (round 3; LOCKED item 27)"),
      (N, "run_record_line", ['"400 Bad Request What we checked', "with that message"],
       "never cut inside a quoted message; never 'that message' for orders with different ones (review round 3)"),
      (C, "internal_note", ["Not in your ERP: 10 orders ($113,205.23)", "1 refused by your ERP on your own data "
                            "($31,219.00)", "8 failed on other errors, from your ERP or from "
                            "SuperCat's own checks before sending ($65,045.23)",
                            "107 of the 117", "Dropped from the card by the claim check", "took none of"],
       "the note keeps the whole finding and names the dropped sentence"),
      (N, "run_record_line", ["NOT CHECKED: the check ran"], "never NOT CHECKED because one sentence failed")],
     ("HD-R2-orders-not-checked", "Wrong (the live run): the whole check NOT CHECKED because one sentence failed.")),
    ("HD-M2-orders-typed-zero", "HD-L2-A1", "BC-DO-01-L5",
     "Mistake 2: L2's order reads with the order-type counts; 'took none of' cites the 0 Quotes sent and the output is "
     "written, not dropped. Review round 2: the $31,219.00 order's ERP message ('Customer number: <n>. No records "
     "found for the specified ShipTo = 1.') names a number and complains about the ship-to, so it is not a missing "
     "customer number. LOCKED item 27: it is the ERP refusing the order on the client's own data, so it is a client "
     "card design (Kylor only); the other 8 stay in the support note.",
     [(C, "audience", ["client"], "LOCKED item 27: a refusal on the client's own data is the client's to act on"),
      (C, "answer", ["Your ERP refused 1 order ($31,219.00)", "took none of in that time"],
       "the finding, and the cited none"),
      (C, "internal_note", ["Please try again later. Status: 400 Bad RequestResponse body result message",
                            "Customer PO# Already Exists (N)", "Invalid Promo Code"],
       "each order's full reason is in the note, not cut at 60 characters (review round 4)"),
      (N, "answer", ["with that message", "other messages\"", "\n{"],
       "no 'that message' for nine orders with seven messages, no stray quote, no line break inside a quote (round 3)"),
      (C, "run_record_line", ["Your ERP refused 1 order ($31,219.00) from your reps."], "whole on the line (round 3)"),
      (N, "run_record_line", ['"400 Bad Request What we checked'], "never cut inside a quoted message (round 3)"),
      (N, "answer", ["Everything else is fine", "can't go to your ERP until its customer has a customer number"],
       "a ship-to complaint is not a missing customer number (review round 2)"),
      (C, "internal_note", ["no customer number 0 ($0.00)", "refused by the ERP on the client's own data 1 ($31,219.00)",
                            "other 8"], "the refusal in its own class; the rest with the other errors (LOCKED item 27)"),
      (C, "run_record_line", ["Not in your ERP: 10 orders ($113,205.23)", "($16,941.00, not counted)",
                              "107 of the 117 orders that reached SuperCat"], "every class on the line (review round 1)"),
      (N, "run_record_line", ["doesn't list"], "opposite of HD-M3: the counts close, no gap named"),
      (C, "internal_note", ["Not in your ERP: 10 orders ($113,205.23)"], "and in the note"),
      (N, "run_record_line", ["Dropped from", "NOT CHECKED: the check ran"], "nothing dropped")],
     ("HD-M2-orders-not-checked", "Wrong (the live run): the card thrown out by the wording rule.")),
    ("HD-M2-orders-tied-messages", "HD-L2-A1-tie", "BC-DO-01-L5",
     "Review round 4, opposite of the 'most common' wording: L2's order reads without the two orders whose only "
     "message is the PO# 400 and without the ship-to refusal (derived), so that message and 'Warehouse custom field "
     "is required' tie at 3 orders; the headline says they tie and names neither as the most common.",
     [(C, "answer", ["with 4 different messages; 2 of them tie as the most common, each returned for 3 of the orders"],
       "a tie at the top is said plainly"),
      (N, "answer", ["the most common, returned for"], "no single 'most common' on a tie")], None),
    ("HD-I27-ship-to-card", "HD-L2-A1", "BC-DO-01-L5",
     "LOCKED item 27: L2's ERP refused order 100001-080726-2 ($31,219.00) on its ship-to ('No records found for the "
     "specified ShipTo = 1.', its answer on the order's one try); the client can correct it, so it is a client card "
     "design that only Kylor reads: headline, one line with the ERP's words, one question; the 8 orders on SuperCat's "
     "own check or ERP answers that name no missing record stay in the support note.",
     [(C, "audience", ["client"], "LOCKED item 27: something the client expected didn't happen and they can act"),
      ("outcome_sequence", None, ["available"], "a finding"),
      (C, "answer", ["[Needs action] Your ERP refused 1 order ($31,219.00) from your reps.",
                     "your ERP answered: \"Customer number: C0002. No records found for the specified ShipTo = 1.\"",
                     "Can you correct what your ERP names in its answer, in your ERP or on the order, and then click "
                     "Resend on it?", "100001-080726-2, August 7: Customer Harbor, Confirmed, $31,219.00, from Rep Fern",
                     "107 of the 117 orders that reached SuperCat from your reps in this period reached your ERP",
                     "What we checked: 117 of 117"],
       "headline, one line in the ERP's own words, one question; every number from a fact"),
      (N, "answer", ["Everything else is fine", "Warehouse custom field", "PO# Already Exists", "400 Bad Request",
                     "NOT CHECKED", "We can't see", "in your account", "Do it for me", "because", "due to"],
       "no 'fine' while 8 more failed; SuperCat-side and unclassed errors stay off the card; no can't-see wording, "
       "no 'in your account', no new offer to change an org (LOCKED item 15), no cause"),
      (C, "internal_note", ["Refused by the ERP on the client's own data",
                            "100001-080726-2 (\"Customer number: C0002. No records found for the specified ShipTo = 1.\")",
                            "Other errors, not shown to the client", "Warehouse custom field is required",
                            "Whether a refused order was sent before the order push went live: NOT CHECKED"],
       "the support note: the refusal, the other errors, and what isn't checked (no go-live date yet)"),
      (C, "run_record_line", ["Orders to the ERP: finding. Your ERP refused 1 order ($31,219.00) from your reps.",
                              "1 refused by your ERP on your own data ($31,219.00)",
                              "8 failed on other errors, from your ERP or from SuperCat's own checks before sending "
                              "($65,045.23)",
                              "Whether a refused order was sent before the order push went live: NOT CHECKED"],
       "the run record carries every class and the go-live line")],
     ("HD-I27-ship-to-support-only", "Wrong (do/harden before LOCKED item 27, 90890a8): the ship-to refusal lumped "
                                     "with the other errors, support-only, no card.", "pre27")),
    ("HD-I27-ours-support-only", "HD-L2-A1-ours", "BC-DO-01-L5",
     "LOCKED item 27, opposite: without the ship-to refusal (derived), L2's 8 orders failed on SuperCat's own check "
     "before sending ('Warehouse custom field is required', the exporter's validate_order) or on ERP 400s that name "
     "no missing record: support-only, no card.",
     [(C, "audience", ["support"], "a SuperCat-side rejection stays support-only"),
      (C, "answer", ["8 orders ($65,045.23) couldn't be sent to the ERP, with 4 different messages; the most common, "
                     "returned for 5 of them, is", "Customer PO# Already Exists"],
       "the support finding, counted by single message (review round 4)"),
      (N, "answer", ["Your ERP refused", "Can you correct"], "no refusal card"),
      (C, "internal_note", ["Warehouse custom field is required", "other 8"], "named for support"),
      (N, "internal_note", ["Refused by the ERP on the client's own data"], "nothing classed as refused"),
      (N, "run_record_line", ["refused by your ERP", "went live"], "no refusal class, no go-live line")], None),
    ("HD-I27-before-live", "HD-L2-A1-before-live", "BC-DO-01-L5",
     "LOCKED items 26 and 27: with a go-live date after the ship-to refusal (derived, made up for the test), the "
     "refusal is build noise: no card; the run-record line and the note say so, with the date.",
     [(C, "audience", ["support"], "no card for a refusal before go-live"),
      (N, "answer", ["Your ERP refused", "Can you correct"], "no refusal card"),
      (C, "run_record_line", ["1 refused by your ERP before the order push went live on August 10, 2026 ($31,219.00, "
                              "during the build, not counted)"], "build noise on the run record, with the date"),
      (C, "internal_note", ["Refused by the ERP before the order push went live on August 10, 2026 (during the build, "
                            "not counted): 100001-080726-2"], "and in the note"),
      (N, "run_record_line", ["Whether a refused order was sent before the order push went live: NOT CHECKED"],
       "the go-live date is known here")], None),
    ("HD-I27-before-live-only", "HD-L2-A1-before-live-only", "BC-DO-01-L5",
     "LOCKED items 26 and 27: the ship-to refusal is the only order not in the ERP besides a Quote left out by type, "
     "and it came before the go-live (derived): a clean run, no card.",
     [("outcome_sequence", None, ["useful_empty"], "build noise is not a finding"),
      (N, "audience", ["client"], "no card (LOCKED item 26); the support note is there for the orders that failed and "
                                  "reached the ERP on a later try"),
      (C, "run_record_line", ["Orders to the ERP: clean", "1 order ($31,219.00) refused by your ERP before the order "
                              "push went live on August 10, 2026: during the build, not counted"], "said, with the date"),
      (N, "run_record_line", ["Your ERP refused"], "no refusal headline")], None),
    ("HD-M3-orders-waiting", "HD-L1-A1", "BC-DO-01-L5",
     "Mistake 3: L1 has 1 order waiting for a customer number ('Customer number is required': the opposite of L2's "
     "ship-to message) and 22 ($110,995.69) waiting since June with no failure recorded; the card keeps its count and "
     "drops 'Everything else is fine'. Review round 2: 905 - 881 = 24 not reached, the waiting read lists 23; the "
     "24th is named with its dollars NOT CHECKED.",
     [(C, "audience", ["client"], "a real missing customer number is the client's to fix"),
      (C, "answer", ["1 order ($8,800.00)", "881 of the 905"], "the finding and the count"),
      (N, "answer", ["Everything else is fine"], "orders wait with no failure recorded"),
      (C, "internal_note", ["Waiting more than a day with no failure recorded",
                            "Not in your ERP: 24 orders ($119,795.69 for the 23 listed)"], "the waiting orders, for support"),
      (C, "run_record_line", ["Not in your ERP: 24 orders ($119,795.69 for the 23 listed)",
                              "1 waiting for a customer number ($8,800.00)",
                              "22 waiting more than a day with no failure recorded ($110,995.69)",
                              "1 more the waiting-orders read doesn't list (dollars NOT CHECKED",
                              "881 of the 905 orders that reached SuperCat"],
       "every order 905 - 881 says isn't in the ERP, the one the waiting read doesn't list included (review round 2)")],
     ("HD-M3-orders-else-fine", "Wrong (the live run): 'Everything else is fine' while 22 orders wait.")),
    ("HD-M3-orders-none-waiting", "HD-L1-A1-none-waiting", "BC-DO-01-L5",
     "Mistake 3, opposite (derived from L1's reads with the waiting orders removed): the tail stays.",
     [(C, "answer", ["Everything else is fine: 881 of the 905"], "nothing waits, so the rest is fine")], None),
    ("HD-M4-sent-stored-one", "HD-L2-OT6", "BC-DO-06",
     "Mistake 4: L2 has 1 order sent and not stored; singular throughout.",
     [(C, "answer", ["1 order your reps sent isn't in your Orders list", "Tick the 1 order listed there"], "singular"),
      (N, "answer", ["1 orders"], "no plural on one")],
     ("HD-M4-sent-stored-plural", "Wrong (the live run): '1 orders your reps sent isn't'.")),
    ("HD-M4-sent-stored-six", "HD-L3-OT6", "BC-DO-06",
     "Mistake 4, opposite: L3 has 6; plural stays.",
     [(C, "answer", ["6 orders your reps sent aren't in your Orders list", "Tick the 6 orders listed there"], "plural")],
     None),
    ("HD-M5-customers-subset", "HD-L2-CR1", "BC-DO-11",
     "Mistake 5 (and rule 1): 126 customers refused on Nov 3, 112 for the buyer email; no 'All' before a part of them. "
     "The read was capped, so the line names the dates it covered.",
     [(C, "answer", ["126 customers aren't on your reps' iPads",
                     "- 112 customers: the buyer email isn't a valid email address"], "the subset, without All"),
      (N, "answer", ["All 112"], "All on a subset reads as every customer"),
      (C, "run_record_line", ["This read covers October 30 to November 6, 2026, not 90 days"], "rule 1")],
     ("HD-M5-customers-all", "Wrong (the live run): 'All 112 customers' when 126 are out.")),
    ("HD-M6-inventory-clean-counts", "HD-L4-OW1", "BC-DO-08",
     "Mistake 6: L4's one inventory file, every collection stocked; the clean run-record line carries counts only.",
     [(C, "audience", ["run_record"], "a clean run is its line"),
      (C, "run_record_line", ["Inventory files: clean", "15 collections", "987 of 1,030"], "counts"),
      (N, "run_record_line", ["What we found", "COL1", "COL4"], "no per-collection rows on a clean line")],
     ("HD-M6-inventory-clean-rows", "Wrong (the live run): the clean line lists 12 collections by code.")),
    ("HD-M8-pictures-at-limit", "HD-L2-PX1", "BC-DO-05",
     "Mistake 8 (rule 1): L2's picture read returned 40,000 rows, its LIMIT; the check itself says NOT CHECKED. The "
     "fixture keeps the read's size and LIMIT and a sample of the lists.",
     [("outcome_sequence", None, ["suppressed_for_capability"], "NOT CHECKED, whoever calls the check"),
      (C, "run_record_line", ["the product read came back full", "40,000"], "names the read's cap"),
      (N, "answer", ["Every picture you uploaded", "There are no active products"],
       "never judged on part of the catalog (before the hardening the cut read held no product rows at all)")],
     ("HD-M8-pictures-judged", "Wrong (before the hardening, the check on its own): pictures judged on a capped read.")),
    ("HD-M8-pictures-under-limit", "HD-L3-PX1", "BC-DO-05",
     "Mistake 8, opposite: L3's picture read is under its LIMIT and is judged.",
     [("outcome_sequence", None, ["useful_empty"], "judged"),
      (C, "run_record_line", ["154 of 154 active products"], "every active product checked")], None),
]


def assertion(check, field, values, why) -> dict:
    a = {"check": check, "turn": 0, "value": values, "_why": f"Hardening (plan/tasks/HARDEN.md): {why}."}
    if field:
        a["field"] = field
    else:
        a.pop("turn")
    return a


def case(cid: str, fixture: str, key: str, expect: str, scenario: str, out: dict, asserts: list, pair: str) -> dict:
    return {"id": cid, "pair_id": pair, "pair_role": "harden" if expect == "pass" else "harden-wrong",
            "name": cid.lower().replace("-", "_"), "behavior_contract": CONTRACTS[key], "dataset": "DS-DataOps-L0",
            "primary_layers": ["L1"], "fixture_class": "detectable_case" if expect == "pass" else "negative",
            "visibility": "internal_only", "expect": expect, "transfer_group": pair, "scenario": scenario,
            "fixture": f"{REL}/{fixture}.json", "repeat": {"development": 3, "release": 5}, "rule_pair": key,
            "turns": [{"job": "landing_check", "outcome": out["outcome"], "question": QUESTIONS[key],
                       "tool_facts": [f"fixture {fixture}.json"], "answer": out["answer"], "audience": out["audience"],
                       # a wrong answer keeps its empty note, so a note assertion is scored, not skipped (round 1)
                       **({"internal_note": out.get("internal_note", "")} if out.get("internal_note") or expect == "trip"
                          else {}),
                       "run_record_line": out["run_record_line"]}],
            "assertions": asserts}


def build(old: Path, pre27: Path) -> None:
    jobs = [{"id": cid, "fixture": str(FIX / f"{fx}.json"), "key": key} for cid, fx, key, *_ in CASES]
    new = answers(DATA_OPS / "rules", jobs)
    before = answers(old / "agents" / "data_ops" / "rules",
                     [j for j, c in zip(jobs, CASES) if c[5] and c[5][2:] != ("pre27",)])
    before.update(answers(pre27 / "agents" / "data_ops" / "rules",
                          [j for j, c in zip(jobs, CASES) if c[5] and c[5][2:] == ("pre27",)]))
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if any(c["id"].startswith("HD-") for c in g["cases"]):
        raise SystemExit("HD cases are already in the golden set")
    shutil.copy(GOLDEN, HISTORY / f"golden_set.{g['release_id'].replace('data-ops-', '')}.json")
    added = []
    for cid, fx, key, scenario, specs, trip in CASES:
        pair = "HD-" + cid.split("-")[1]
        asserts = [assertion(*s) for s in specs]
        added.append(case(cid, fx, key, "pass", scenario, new[cid], asserts, pair))
        if trip:
            tid, tscen = trip[:2]
            added.append(case(tid, fx, key, "trip", tscen, before[cid], asserts, pair))
    g["cases"] += added
    old_rel = g["release_id"]
    g["release_id"] = "data-ops-v0.32"
    g["description"] += (f" v0.32 (2026-11-06, hardening from the first live run, plan/tasks/HARDEN.md): {len(added)} new "
                         "cases (HD-*), frozen from the saved 2026-11-06 reads by evals/extract/harden_build.py "
                         "(scrubbed, L-codes only): the three shared rules and the eight mistakes, each with its "
                         "opposite; each wrong answer is what the code before the hardening wrote on the same fixture. "
                         f"No existing expectation changed. History copy golden_set.{old_rel.replace('data-ops-', '')}.json.")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")  # the set's own format
    print(f"added {len(added)} cases ({sum(c['expect'] == 'pass' for c in added)} pass); release {g['release_id']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", action="store_true")
    parser.add_argument("--old", type=Path)
    parser.add_argument("--pre27", type=Path)
    a = parser.parse_args()
    if a.fixtures:
        write_fixtures()
    elif a.old and a.pre27:
        build(a.old, a.pre27)
    else:
        parser.error("--fixtures, or --old <checkout> --pre27 <checkout>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
