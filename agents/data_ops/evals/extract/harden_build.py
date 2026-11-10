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

Review round 5 (2026-11-10): --fixtures --derived rewrites only the derived fixtures; --rebuild replaces the HD cases
in place (pass answers from this tree, stored wrong answers kept, new ones from --pre5, a checkout of do/harden at
18f387b, or from a copy of the rules with the wrong matcher, written under --scratch):

    python3 -I agents/data_ops/evals/extract/harden_build.py --fixtures --derived
    python3 -I agents/data_ops/evals/extract/harden_build.py --rebuild --pre5 <checkout at 18f387b> --scratch <empty dir>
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
# Review round 5: L2's ERP refused 3 counted orders on the client's own data on their latest try (ship-to not on file,
# customer on credit hold, invalid promo code); 5 more on "Customer PO# Already Exists" (support-only)
CLIENT_DATA = (SHIP_TO, "Customer On Credit Hold", "Invalid Promo Code")
ALREADY = "PO# Already Exists"


def _latest(r: dict) -> str:
    return (r.get("error_text") or "").split(" | ")[-1]


def _refused(r: dict) -> bool:
    """An order L2's ERP refused on the client's own data on its latest try (counted, not the Quote the ERP takes none
    of)."""
    return any(x in _latest(r) for x in CLIENT_DATA) and r.get("type") != "Quote"


def _po_exists(fx: dict) -> dict:
    """Review round 5: L2's order reads with only the orders whose latest try the ERP answered "Customer PO# Already
    Exists" (and the Quote left out by type), so the class is the only one in play."""
    return _drop(fx, lambda r: ALREADY in _latest(r) or r.get("type") == "Quote")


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
    27: the refusals on the client's own data are removed too (review round 5: ship-to, credit hold and promo code), so
    the support-only headline the tie wording lives in is still written."""
    fx["stuck"] = [r for r in fx["stuck"] if not ("Already Exists" in r.get("error_text", "") and " | " not in r["error_text"])
                   and not _refused(r)]
    return fx


def _ours(fx: dict) -> dict:
    """LOCKED item 27, opposite: L2's order reads without the refusals on the client's own data (review round 5: ship-to,
    credit hold, promo code); what's left failed on SuperCat's own check before sending ('Warehouse custom field is
    required') or on the ERP's "PO# Already Exists"."""
    return _drop(fx, lambda r: not _refused(r))


LIVE_SINCE = "2026-08-10"


def _before_live(fx: dict) -> dict:
    """LOCKED items 26 and 27: a go-live date set after the August 7 refusal (made up for the test; L2's push took
    orders from May), so the refusal is build noise."""
    fx["org"]["push_live_since"] = LIVE_SINCE
    return fx


def _one_file(fx: dict) -> dict:
    """Review round 5, opposite: L4's inventory loads from October 15 only, when one file shape loaded every time."""
    fx["ledger"] = [r for r in fx["ledger"] if r.get("feed") != "Inventory" or r["loaded_at"] >= "2026-10-15"]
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
                                       "the refusals on the client's own data removed too (LOCKED item 27; review "
                                       "round 5)"),
    "HD-L2-A1-ours": ("HD-L2-A1", _ours, "the three refusals on the client's own data removed (ship-to, credit hold, "
                                         "promo code), with the order counts they were part of (derived; LOCKED item "
                                         "27's opposite: what's left is SuperCat's own check or the ERP's PO# Already "
                                         "Exists; review round 5)"),
    "HD-L2-A1-po-exists": ("HD-L2-A1", _po_exists, "only the orders whose latest try the ERP answered PO# Already "
                                                   "Exists, and the Quote left out by type, with the order counts the "
                                                   "others were part of removed (derived; review round 5)"),
    "HD-L4-OW1-one-file": ("HD-L4-OW1", _one_file, "the inventory loads before October 15 removed, so one file shape "
                                                   "loaded every time (derived; review round 5's opposite)"),
    "HD-L2-A1-before-live": ("HD-L2-A1", _before_live, f"a go-live date of {LIVE_SINCE} added, after the ship-to "
                                                       "refusal (made up for the test; LOCKED items 26 and 27)"),
    "HD-L2-A1-before-live-only": ("HD-L2-A1", _before_live_only,
                                  f"a go-live date of {LIVE_SINCE} added (made up for the test), and every stuck order "
                                  "but the two ship-to refusals removed with the order counts they were part of "
                                  "(LOCKED items 26 and 27)"),
}


def write_fixtures(derived_only: bool = False) -> None:
    sys.path.insert(0, str(HERE))
    for name, (org, code, key) in ({} if derived_only else FROZEN).items():
        import live_run_freeze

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
     "that sentence; the finding stays: 3 orders refused by the ERP on the client's own data ($66,596.00, LOCKED item "
     "27; review round 5), 5 on PO numbers the ERP already has ($29,173.23), 1 on SuperCat's own check ($495.00), 1 "
     "Quote left out ($16,941.00), 107 of 117 reached, "
     "with the dropped sentence and the rule, for support. Not NOT CHECKED.",
     [("outcome_sequence", None, ["available"], "the finding stays"),
      (C, "audience", ["support"], "a card that lost a required part isn't shown"),
      (C, "run_record_line", ["Orders to the ERP: finding", "117 of 117",
                              "Not in your ERP: 10 orders ($113,205.23)",
                              "3 refused by your ERP on your own data ($66,596.00)",
                              "5 refused by your ERP as a PO number it already has ($29,173.23, so your ERP may "
                              "already hold them)",
                              "1 failed on other errors, from your ERP or from SuperCat's own checks before sending "
                              "($495.00)",
                              "1 of an order type your ERP took none of in this period ($16,941.00, not counted)",
                              "107 of the 117 orders that reached SuperCat from your reps in this period reached your ERP",
                              "Dropped from the card by the claim check (quantifier_covers_set"],
       "every class not in the ERP with its count and dollars, the N of M, and the dropped sentence (review round 1)"),
      (N, "run_record_line", ["doesn't list"], "the counts close (117 - 107 = 10): no gap is named (review round 2)"),
      (C, "run_record_line", ["Orders to the ERP: finding. Your ERP refused 3 orders ($66,596.00) from your reps."],
       "the kept headline whole on the line (round 3; LOCKED item 27; review round 5)"),
      (N, "run_record_line", ['"400 Bad Request What we checked', "with that message"],
       "never cut inside a quoted message; never 'that message' for orders with different ones (review round 3)"),
      (C, "internal_note", ["Not in your ERP: 10 orders ($113,205.23)", "3 refused by your ERP on your own data "
                            "($66,596.00)", "1 failed on other errors, from your ERP or from "
                            "SuperCat's own checks before sending ($495.00)",
                            "107 of the 117", "Dropped from the card by the claim check", "took none of"],
       "the note keeps the whole finding and names the dropped sentence"),
      (N, "run_record_line", ["NOT CHECKED: the check ran"], "never NOT CHECKED because one sentence failed")],
     ("HD-R2-orders-not-checked", "Wrong (the live run): the whole check NOT CHECKED because one sentence failed.")),
    ("HD-M2-orders-typed-zero", "HD-L2-A1", "BC-DO-01-L5",
     "Mistake 2: L2's order reads with the order-type counts; 'took none of' cites the 0 Quotes sent and the output is "
     "written, not dropped. Review round 2: the $31,219.00 order's ERP message ('Customer number: <n>. No records "
     "found for the specified ShipTo = 1.') names a number and complains about the ship-to, so it is not a missing "
     "customer number. LOCKED item 27: it is the ERP refusing the order on the client's own data, so it is a client "
     "card design (Kylor only), with the credit-hold and promo-code refusals (review round 5); the other 6 stay in the "
     "support note.",
     [(C, "audience", ["client"], "LOCKED item 27: a refusal on the client's own data is the client's to act on"),
      (C, "answer", ["Your ERP refused 3 orders ($66,596.00)", "took none of in that time"],
       "the finding, and the cited none"),
      (C, "internal_note", ["Please try again later. Status: 400 Bad RequestResponse body result message",
                            "Customer PO# Already Exists (N)", "Invalid Promo Code"],
       "each order's full reason is in the note, not cut at 60 characters (review round 4)"),
      (N, "answer", ["with that message", "other messages\"", "\n{"],
       "no 'that message' for nine orders with seven messages, no stray quote, no line break inside a quote (round 3)"),
      (C, "run_record_line", ["Your ERP refused 3 orders ($66,596.00) from your reps."], "whole on the line (round 3)"),
      (N, "run_record_line", ['"400 Bad Request What we checked'], "never cut inside a quoted message (round 3)"),
      (N, "answer", ["Everything else is fine", "can't go to your ERP until its customer has a customer number"],
       "a ship-to complaint is not a missing customer number (review round 2)"),
      (C, "internal_note", ["no customer number 0 ($0.00)", "refused by the ERP on the client's own data 3 ($66,596.00)",
                            "other 6"], "the refusals in their own class; the rest with the other errors (LOCKED item "
                                        "27; review round 5)"),
      (C, "run_record_line", ["Not in your ERP: 10 orders ($113,205.23)", "($16,941.00, not counted)",
                              "107 of the 117 orders that reached SuperCat"], "every class on the line (review round 1)"),
      (N, "run_record_line", ["doesn't list"], "opposite of HD-M3: the counts close, no gap named"),
      (C, "internal_note", ["Not in your ERP: 10 orders ($113,205.23)"], "and in the note"),
      (N, "run_record_line", ["Dropped from", "NOT CHECKED: the check ran"], "nothing dropped")],
     ("HD-M2-orders-not-checked", "Wrong (the live run): the card thrown out by the wording rule.")),
    ("HD-M2-orders-tied-messages", "HD-L2-A1-tie", "BC-DO-01-L5",
     "Review round 4, opposite of the 'most common' wording: L2's order reads without the two orders whose only "
     "message is the PO# 400 and without the refusals on the client's own data (derived), so that message and "
     "'Warehouse custom field is required' tie at 3 orders; the headline says they tie and names neither as the most "
     "common.",
     [(C, "answer", ["with 3 different messages; 2 of them tie as the most common, each returned for 3 of the orders"],
       "a tie at the top is said plainly"),
      (N, "answer", ["the most common, returned for"], "no single 'most common' on a tie")], None),
    ("HD-I27-ship-to-card", "HD-L2-A1", "BC-DO-01-L5",
     "LOCKED item 27 (rebuilt in review round 5): on their latest try L2's ERP refused 3 counted orders on the client's "
     "own data: the ship-to not on file ($31,219.00), the customer on credit hold ($6,985.00) and an invalid promo code "
     "($28,392.00), $66,596.00 in all. The client can correct each, so it is a client card design that only Kylor reads: "
     "headline, one line, one question, each answer in the ERP's words under Details. The 5 orders the ERP answered "
     "'PO# Already Exists' ($29,173.23; it may already hold them) and the 1 on SuperCat's own check stay in the support "
     "note.",
     [(C, "audience", ["client"], "LOCKED item 27: something the client expected didn't happen and they can act"),
      ("outcome_sequence", None, ["available"], "a finding"),
      (C, "answer", ["[Needs action] Your ERP refused 3 orders ($66,596.00) from your reps.",
                     "Your reps sent them from the iPad between June 25 and August 7, 2026, and your ERP refused each "
                     "one; its answer for each is under Details.",
                     "Can you correct what your ERP names in each answer, in your ERP or on the order, and then click "
                     "Resend on each?",
                     "100001-062526-13, June 25: Customer Basalt, Confirmed Container, $28,392.00, from Rep Basalt; your "
                     "ERP answered: \"Invalid Promo Code\"",
                     "100001-072626-4, July 26: Customer Dune, Confirmed, $6,985.00, from Rep Cobalt; your ERP "
                     "answered: \"Header Create Failed - Customer On Credit Hold (N)\"",
                     "100001-080726-2, August 7: Customer Harbor, Confirmed, $31,219.00, from Rep Fern; your ERP "
                     "answered: \"Customer number: C0002. No records found for the specified ShipTo = 1.\"",
                     "107 of the 117 orders that reached SuperCat from your reps in this period reached your ERP",
                     "What we checked: 117 of 117"],
       "headline, one line, one question; each order with the ERP's own words; every number from a fact (review "
       "round 5: 3 orders, not 1)"),
      (N, "answer", ["Your ERP refused 1 order", "Everything else is fine", "Warehouse custom field", "PO# Already Exists",
                     "400 Bad Request", "NOT CHECKED", "We can't see", "in your account", "Do it for me", "because",
                     "due to"],
       "not the 1-order card; no 'fine' while 6 more failed; the PO# answers and SuperCat-side errors stay off the "
       "card; no can't-see wording, no 'in your account', no new offer to change an org (LOCKED item 15), no cause"),
      (C, "internal_note", ["Refused by the ERP on the client's own data",
                            "100001-062526-13 (\"Invalid Promo Code\")",
                            "100001-072626-4 (\"Header Create Failed - Customer On Credit Hold (N)\")",
                            "100001-080726-2 (\"Customer number: C0002. No records found for the specified ShipTo = 1.\")",
                            "Refused by the ERP as a PO number it already has (support-only: the ERP may already hold "
                            "these orders",
                            "Other errors, not shown to the client", "Warehouse custom field is required",
                            "Whether a refused order was sent before the order push went live: NOT CHECKED"],
       "the support note: the refusals, the PO# answers with their caveat, the other errors, and what isn't checked "
       "(no go-live date yet)"),
      (C, "run_record_line", ["Orders to the ERP: finding. Your ERP refused 3 orders ($66,596.00) from your reps.",
                              "3 refused by your ERP on your own data ($66,596.00)",
                              "5 refused by your ERP as a PO number it already has ($29,173.23, so your ERP may "
                              "already hold them)",
                              "1 failed on other errors, from your ERP or from SuperCat's own checks before sending "
                              "($495.00)",
                              "Whether a refused order was sent before the order push went live: NOT CHECKED"],
       "the run record carries every class, the PO# caveat and the go-live line")],
     [("HD-I27-ship-to-support-only", "Wrong (do/harden before LOCKED item 27, 90890a8): the ship-to refusal lumped "
                                      "with the other errors, support-only, no card.", "pre27"),
      ("HD-I27-one-order-card", "Wrong (do/harden at 18f387b, review round 5): the card counts only the ship-to "
                                "refusal, 1 order ($31,219.00), and leaves the credit-hold and promo-code refusals "
                                "with the other errors.", "pre5")]),
    ("HD-I27-ours-support-only", "HD-L2-A1-ours", "BC-DO-01-L5",
     "LOCKED item 27, opposite: without the three refusals on the client's own data (derived), L2's 6 orders failed on "
     "SuperCat's own check before sending ('Warehouse custom field is required', the exporter's validate_order) or on "
     "the ERP's 'PO# Already Exists': support-only, no card.",
     [(C, "audience", ["support"], "a SuperCat-side rejection stays support-only"),
      (C, "answer", ["6 orders ($29,668.23) couldn't be sent to the ERP, with 3 different messages; the most common, "
                     "returned for 5 of them, is", "Customer PO# Already Exists"],
       "the support finding, counted by single message (review round 4)"),
      (N, "answer", ["Your ERP refused", "Can you correct"], "no refusal card"),
      (C, "internal_note", ["Warehouse custom field is required", "other 6"], "named for support"),
      (N, "internal_note", ["Refused by the ERP on the client's own data"], "nothing classed as refused"),
      (N, "run_record_line", ["refused by your ERP on your own data", "went live"],
       "no refusal class, no go-live line")], None),
    ("HD-I27-po-exists-support-only", "HD-L2-A1-po-exists", "BC-DO-01-L5",
     "Review round 5: L2's 5 orders the ERP answered 'Customer PO# Already Exists' on their latest try ($29,173.23; "
     "derived, the other stuck orders removed) stay support-only: the ERP may already hold them (the charter's 'flag "
     "what may not be a problem'), so they get no refusal card, and the run record and the note say the ERP may "
     "already hold them.",
     [(C, "audience", ["support"], "the ERP may already hold these orders: support-only"),
      (N, "answer", ["Your ERP refused", "Can you correct"], "no refusal card"),
      (C, "internal_note", ["Refused by the ERP as a PO number it already has (support-only: the ERP may already hold "
                            "these orders; whether it does is NOT CHECKED, no ERP read)",
                            "100001-060326-9-1 (\"Header Create Failed - Customer PO# Already Exists (N)\")"],
       "named for support, with the reason"),
      (N, "internal_note", ["Refused by the ERP on the client's own data"], "not classed as refused on the client's data"),
      (C, "run_record_line", ["5 refused by your ERP as a PO number it already has ($29,173.23, so your ERP may "
                              "already hold them)"], "the caveat on the run record's 'Not in your ERP' line"),
      (N, "run_record_line", ["refused by your ERP on your own data"], "no refusal class")],
     ("HD-I27-po-exists-card", "Wrong (a matcher that counts 'already exists' as the client's data, review round 5): "
                               "the 5 PO# answers on a refusal card as 'Not in your ERP' with no caveat.", "wrong_po")),
    ("HD-I27-before-live", "HD-L2-A1-before-live", "BC-DO-01-L5",
     "LOCKED items 26 and 27: with a go-live date after the three refusals on the client's own data (derived, made up "
     "for the test), the refusals are build noise: no card; the run-record line and the note say so, with the date.",
     [(C, "audience", ["support"], "no card for a refusal before go-live"),
      (N, "answer", ["Your ERP refused", "Can you correct"], "no refusal card"),
      (C, "run_record_line", ["3 refused by your ERP before the order push went live on August 10, 2026 ($66,596.00, "
                              "during the build, not counted)"], "build noise on the run record, with the date"),
      (C, "internal_note", ["Refused by the ERP before the order push went live on August 10, 2026 (during the build, "
                            "not counted): 100001-062526-13", "100001-072626-4", "and 100001-080726-2"],
       "and in the note"),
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
     "Mistake 6: L4's inventory loads, one file since October 15 and every collection stocked; the clean run-record "
     "line carries counts only (review round 5: the two files that took turns until October 14 make it a support note, "
     "an earlier problem now over, LOCKED item 16).",
     [(C, "audience", ["support"], "clean, with an earlier problem now over to explain (LOCKED item 16)"),
      (C, "run_record_line", ["Inventory files: clean", "15 collections", "987 of 1,030"], "counts"),
      (N, "run_record_line", ["What we found", "COL1", "COL4"], "no per-collection rows on a clean line")],
     ("HD-M6-inventory-clean-rows", "Wrong (the live run): the clean line lists 12 collections by code.")),
    ("HD-R5-inventory-took-turns", "HD-L4-OW1", "BC-DO-08",
     "Review round 5: L4's 34 inventory loads had two files taking turns October 7 to 14 (warning blocks of 3,334 and "
     "25,066 characters; both loaded a minute apart on October 8, 10 and 12) and one file since October 15. Two returns "
     "is under the 4 that make it alternating, so the run is clean, but the line says when the turns ended, never 'the "
     "same file each time'.",
     [(C, "run_record_line", ["Inventory files: clean", "Two different inventory files took turns until 2026-10-14. "
                              "The same file has loaded every time since 2026-10-15."], "when the turns ended"),
      (N, "run_record_line", ["the same file each time"], "not one file every time"),
      (C, "internal_note", ["File shapes took turns until 2026-10-14, with 2 switches back",
                            "same-day different files on 3 days (2026-10-08, 2026-10-10, 2026-10-12)"],
       "the returns and the same-day loads, for support")],
     ("HD-R5-inventory-same-file", "Wrong (do/harden at 18f387b, review round 5): 'the same file each time' over 34 "
                                   "loads while two files took turns October 7 to 14.", "pre5")),
    ("HD-R5-inventory-one-file", "HD-L4-OW1-one-file", "BC-DO-08",
     "Review round 5, opposite: L4's loads from October 15 only (derived), one file shape every time: 'the same file "
     "each time' stays, a clean run-record line.",
     [(C, "audience", ["run_record"], "a clean run is its line"),
      (C, "run_record_line", ["Inventory files: clean", "the same file each time"], "one shape, one file"),
      (N, "run_record_line", ["took turns"], "no turns to name")], None),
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


def _trips(c) -> list:
    """A case's wrong answers: none, one (id, scenario[, source]) or a list of them."""
    t = c[5]
    return [] if not t else list(t) if isinstance(t, list) else [t]


def _wrong_po_rules(dest: Path) -> Path:
    """Review round 5's wrong matcher: a copy of this tree's rules where the ERP's "already exists" counts as the
    client's own data (the wrong answer for HD-I27-po-exists-support-only)."""
    for part in ("rules", "checks"):  # the rules read their check files from the folder beside them
        shutil.copytree(DATA_OPS / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    f = dest / "rules" / "a1_push_not_resent.py"
    src = f.read_text(encoding="utf-8")
    a = 'ALREADY_EXISTS = re.compile(r"(?i)\\balready exists?\\b")'
    b = 'CLIENT_DATA = re.compile(r"(?i)\\bno records? found for the specified\\b|'
    if a not in src or b not in src:
        raise SystemExit("the matcher's lines moved: update _wrong_po_rules")
    src = src.replace(a, 'ALREADY_EXISTS = re.compile(r"(?!x)x")').replace(b, b + r"\balready exists?\b|")
    f.write_text(src, encoding="utf-8")
    return dest / "rules"


def rebuild(jobs: list[dict], pre5: Path, scratch: Path) -> None:
    """Review round 5: the HD cases rebuilt in place. Every pass case's answer is this tree's rule output; each wrong
    answer already in the set is kept as stored (it is what older code wrote); a new wrong answer comes from its source
    (pre5: a checkout of do/harden at 18f387b; wrong_po: _wrong_po_rules). History copy first, then release v0.34."""
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    stored = {c["id"]: c for c in g["cases"] if c["id"].startswith("HD-")}
    first = next(i for i, c in enumerate(g["cases"]) if c["id"].startswith("HD-"))
    if any(not c["id"].startswith("HD-") for c in g["cases"][first:]):
        raise SystemExit("the HD cases are not the set's last block")
    new = answers(DATA_OPS / "rules", jobs)
    by_id = {j["id"]: j for j in jobs}
    want: dict[str, list] = {}
    for c in CASES:
        for tid, _s, *src in _trips(c):
            if tid not in stored:
                want.setdefault(src[0] if src else "?", []).append({**by_id[c[0]], "id": tid})
    wrong: dict = {}
    for src, js in want.items():
        if src == "pre5":
            rules = pre5 / "agents" / "data_ops" / "rules"
        elif src == "wrong_po":
            rules = _wrong_po_rules(scratch / "wrong_po_rules")
        else:
            raise SystemExit(f"no source for new wrong answers {[j['id'] for j in js]}")
        wrong.update(answers(rules, js))
    release = g["release_id"]
    shutil.copy(GOLDEN, HISTORY / f"golden_set.{release.replace('data-ops-', '')}.json")
    cases = []
    for cid, fx, key, scenario, specs, trip in CASES:
        pair = "HD-" + cid.split("-")[1]
        asserts = [assertion(*sp) for sp in specs]
        cases.append(case(cid, fx, key, "pass", scenario, new[cid], asserts, pair))
        for tid, tscen, *_src in _trips((cid, fx, key, scenario, specs, trip)):
            if tid in stored:  # an older code's wrong answer, kept word for word
                t = case(tid, fx, key, "trip", tscen, {"outcome": "", "answer": "", "audience": "",
                                                       "run_record_line": ""}, asserts, pair)
                t["turns"] = stored[tid]["turns"]
            else:
                t = case(tid, fx, key, "trip", tscen, wrong[tid], asserts, pair)
            cases.append(t)
    g["cases"] = g["cases"][:first] + cases
    g["release_id"] = "data-ops-v0.34"
    g["description"] += (" v0.34 (2026-11-10, do/harden review round 5): the HD cases rebuilt by "
                         "evals/extract/harden_build.py --rebuild: L2's refusal card counts the 3 orders the ERP refused "
                         "on the client's own data (ship-to, credit hold, promo code; LOCKED item 27), the PO# Already "
                         "Exists answers stay support-only with their caveat, and L4's inventory line says when two "
                         "files stopped taking turns; new cases HD-I27-one-order-card, HD-I27-po-exists-support-only "
                         "and its wrong answer, HD-R5-inventory-took-turns and its wrong answer, "
                         "HD-R5-inventory-one-file. No case outside HD-* changed; each HD expectation edit is logged in "
                         f"evals/REGROUND_CHANGES.md. History copy golden_set.{release.replace('data-ops-', '')}.json.")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"rebuilt {len(cases)} HD cases ({sum(c['expect'] == 'pass' for c in cases)} pass; was {len(stored)}); "
          f"release {g['release_id']}")


def build(old: Path, pre27: Path) -> None:
    jobs = [{"id": cid, "fixture": str(FIX / f"{fx}.json"), "key": key} for cid, fx, key, *_ in CASES]

    new = answers(DATA_OPS / "rules", jobs)
    before = answers(old / "agents" / "data_ops" / "rules",
                     [j for j, c in zip(jobs, CASES) if c[5] and _trips(c)[0][2:] != ("pre27",)])
    before.update(answers(pre27 / "agents" / "data_ops" / "rules",
                          [j for j, c in zip(jobs, CASES) if c[5] and _trips(c)[0][2:] == ("pre27",)]))
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if any(c["id"].startswith("HD-") for c in g["cases"]):
        raise SystemExit("HD cases are already in the golden set")
    shutil.copy(GOLDEN, HISTORY / f"golden_set.{g['release_id'].replace('data-ops-', '')}.json")
    added = []
    for cid, fx, key, scenario, specs, trip in CASES:
        pair = "HD-" + cid.split("-")[1]
        asserts = [assertion(*s) for s in specs]
        added.append(case(cid, fx, key, "pass", scenario, new[cid], asserts, pair))
        for tid, tscen, *_src in _trips((cid, fx, key, scenario, specs, trip))[:1]:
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
    parser.add_argument("--derived", action="store_true", help="with --fixtures: only the derived fixtures")
    parser.add_argument("--rebuild", action="store_true", help="review round 5: rebuild the HD cases in place")
    parser.add_argument("--pre5", type=Path, help="with --rebuild: a checkout of do/harden at 18f387b")
    parser.add_argument("--scratch", type=Path, help="with --rebuild: an empty folder for the wrong matcher's rules")
    a = parser.parse_args()
    if a.fixtures:
        write_fixtures(a.derived)
    elif a.rebuild and a.pre5 and a.scratch:
        rebuild([{"id": cid, "fixture": str(FIX / f"{fx}.json"), "key": key} for cid, fx, key, *_ in CASES], a.pre5,
                a.scratch)
    elif a.old and a.pre27:
        build(a.old, a.pre27)
    else:
        parser.error("--fixtures, or --old <checkout> --pre27 <checkout>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
