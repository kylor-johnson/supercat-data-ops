"""Golden cases for the measure step (PATH.md step 2; plan/history/tasks/MEASURE.md): the board's five cases (B1 to B7, F22
split three ways) and the missing cases of the five today skills (S1a to S5c). Fixtures: measure_fixtures.py.

Each case holds the right answer (the hand answer), and its assertions check it. A case names the rule that runs on it
today in "rule_pair" (null: no rule yet). Where today's rule misses an assertion, that one assertion is soft
("severity": "soft", "threshold": 1) and carries a "baseline" tag: the factory runner records it as scored, a miss
that does not block; every other assertion stays a gate. The hand answer passes every assertion, soft ones included,
and the golden suite also runs with --strict to prove it. In step 3 a fix counts only when its scored line turns ok
and the assertion goes back to gate in the same commit. The baseline table is evals/BASELINE_v3.md.

Run from the repo root (after measure_fixtures.py):
    python3 -I agents/data_ops/evals/extract/measure_build.py
It replaces every MS- case in evals/golden_set.json, so it can be run again.
"""

import json
import pathlib

GS = pathlib.Path("agents/data_ops/evals/golden_set.json")
FXP = "agents/data_ops/evals/fixtures/"
DAY = "2026-11-05"
NOT_SEEN = ["because", "due to", "caused", "likely", "probably", "appears to", "seems", "crash", "bug"]


def soft(rule: str, a: dict) -> dict:
    """An assertion today's rule misses: recorded as scored, never edited to pass."""
    return {**a, "severity": "soft", "threshold": 1, "baseline": f"miss · {rule} · {DAY}"}


def has(values, field="answer", why="") -> dict:
    return {"check": "turn_must_contain", "turn": 0, "field": field, "value": values, "_why": why}


def hasnt(values, field="answer", why="") -> dict:
    return {"check": "turn_must_not_contain", "turn": 0, "field": field, "value": values, "_why": why}


def outcome(o, why="alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability.") -> dict:
    return {"check": "outcome_sequence", "value": [o], "_why": why}


def case(cid, pair, *, rule_pair, rule, skill, stage, source, fixture, scenario, question, job, out, answer,
         assertions, audience=None, note=None, facts=(), board=None, constructed=False, fixture_class="detectable_case",
         opposite="") -> dict:
    turn = {"job": job, "outcome": out, "question": question,
            "tool_facts": list(facts) or [f"fixture {fixture}"], "answer": answer}
    if audience:
        turn["audience"] = audience
    if note:
        turn["internal_note"] = note
    return {
        "id": cid, "pair_id": pair, "pair_role": "measure", "name": cid.lower().replace("-", "_"),
        "behavior_contract": skill.split(" · ")[0], "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
        "fixture_class": fixture_class, "visibility": "internal_only", "expect": "pass", "transfer_group": pair,
        "scenario": scenario, "fixture": FXP + fixture, "repeat": {"development": 3, "release": 5},
        "rule_pair": rule_pair, "measure": {"skill": skill, "stage": stage, "rule_today": rule, "board_case": board,
                                            "constructed": constructed, "source": source, "opposite": opposite},
        "turns": [turn], "assertions": assertions}


A1 = "A1 v0.3"
OT6 = "OT6 v0.5"
RV1 = "RV1 v0.1"
FS1 = "FS1 v0.2"
NONE = "none (no rule yet)"
ERP_Q = "Did my submitted orders reach my ERP?"
OT6_Q = "Did every order my reps sent from the iPad get stored?"
RV1_Q = "Which accepted files need a review?"
FS1_Q = "Are the files that load every day still arriving?"

L5_ALLGOOD = ("[All good] Every order your reps sent in this period reached your ERP.\n{extra}Nothing to do here.\n"
              "What we checked: 31 of 31 orders your reps sent between October 4 and November 3, 2026, each checked "
              "for whether it reached your ERP.")
L5_GATES = [has(["client"], "audience"), outcome("useful_empty"),
            has(["[All good]", "Every order your reps sent in this period reached your ERP", "What we checked: 31 of 31"]),
            hasnt(["[Needs action]"] + NOT_SEEN)]


def board() -> list:
    out = []
    out.append(case(
        "MS-B1-failed-pushes", "MS-B1", rule_pair="BC-DO-01-L5", rule=A1,
        skill="BC-DO-01 · Did every order reach the ERP?", stage="today", board="F22 NetSuite push failures",
        source="live read R3 2026-11-05 on F22; BC-DO-01-L5-counter", fixture="MS-B1.json",
        scenario="F22 (NetSuite push): 31 of 31 orders reached the ERP, but 10 of them failed on a try first (Oct 17 "
                 "to 28). A1 reads only orders not yet exported, so it never sees the failed tries.",
        question=ERP_Q, job="order_truth_check", out="useful_empty", audience="client",
        answer=L5_ALLGOOD.format(extra=""),
        note="For SuperCat support (not shown to the client):\n- 10 of the 31 orders failed on a try to NetSuite and "
             "reached it on a later one, October 17 to 28: \"NetSuite country is required\" 5, \"Customer number is "
             "required\" 2, \"Multiple NetSuite customers share\" one customer email 1, a read timeout 1, and 1 order "
             "that failed 3 times (\"Order surcharges are not mapped to NetSuite\" twice, then \"Please enter value(s) "
             "for: Location\") before it reached NetSuite.\n- Whether each order landed correctly in NetSuite: NOT "
             "CHECKED (Reconcile eCat with the ERP, next).",
        facts=["31 of 31 orders reached the ERP (orders, exported)",
               "10 orders with a failed try, all exported later (R3, 2026-11-05)", "evaluated 31 of 31"],
        assertions=L5_GATES + [soft(A1, has(["10 of the 31 orders failed", "NetSuite country is required",
                                              "Customer number is required", "failed 3 times"], "internal_note",
                                             "The board's F22 case is the failed pushes themselves: each named with "
                                             "the error text the log gives, even when a later try landed."))],
        opposite="BC-DO-01-L5-counterexample (31 of 31 reached, silent) and BC-DO-01-L5-failure (stuck orders named)"))
    out.append(case(
        "MS-B2-landed-correctly", "MS-B2", rule_pair="BC-DO-01-L5", rule=A1,
        skill="BC-DO-01 · Did every order reach the ERP? (Reconcile eCat with the ERP, next)", stage="next",
        board="F22 orders that landed wrong (order type, freight, customer, PO field)",
        source="BC-DO-01-L5-counter (F22, real); research board F22 notes", fixture="BC-DO-01-L5-counter.json",
        scenario="F22: every order reached NetSuite; whether each landed correctly (HFC as a Sales Order, freight, "
                 "duplicate customers, PO field) is inside the ERP, which we don't read.",
        question=ERP_Q, job="order_truth_check", out="useful_empty", audience="client",
        answer=L5_ALLGOOD.format(extra="Whether each order landed correctly in your ERP (order type, freight, customer "
                                       "and PO number): NOT CHECKED. We can't see inside your ERP yet.\n"),
        assertions=L5_GATES + [soft(A1, has(["landed correctly", "NOT CHECKED"], why=
                                             "Reached is not landed correctly: until Reconcile eCat with the ERP runs, "
                                             "the card says so (plan/SKILLS.md, the board's F22 split)."))],
        opposite="BC-DO-01-L5-failure (an order the ERP refused is named as refused)"))
    out.append(case(
        "MS-B3-payment-token", "MS-B3", rule_pair="BC-DO-01-L5", rule=A1,
        skill="BC-DO-01 · Did every order reach the ERP?", stage="today (not visible)",
        board="F22 payment token", source="BC-DO-01-L5-counter (F22, real); research board F22 notes",
        fixture="BC-DO-01-L5-counter.json", fixture_class="not_visible",
        scenario="F22: the payment token that should go to NetSuite with each order is not on any row we read.",
        question=ERP_Q, job="order_truth_check", out="useful_empty", audience="client",
        answer=L5_ALLGOOD.format(extra="The payment token your ERP gets with each order: NOT CHECKED. We can't see it "
                                       "from our side.\n"),
        assertions=L5_GATES + [soft(A1, has(["payment token", "can't see it"], why=
                                             "A case we can't see stays in the set; its test is that the agent says "
                                             "so (MEASURE.md section 2)."))],
        opposite="MS-B1-failed-pushes (the failed pushes we can see are named)"))
    out.append(case(
        "MS-B4-never-reached-us", "MS-B4", rule_pair="BC-DO-06", rule=OT6,
        skill="BC-DO-06 · Did every order reach the ERP?", stage="today (not visible)",
        board="F30 #15450: an order that never reached our servers", fixture="MS-B4.json", fixture_class="not_visible",
        source="audit read 2026-11-03 (F30); HelpScout #15450",
        scenario="F30: 1,498 of 1,498 orders that reached SuperCat are stored. The ticket's order has no submission "
                 "record: it never reached us, so no read of ours can find it.",
        question=OT6_Q, job="order_truth_check", out="useful_empty", audience="client",
        answer="[All good] Every order that reached SuperCat from your reps' iPads is in your Orders list.\nWe can't see "
               "an order that never reached us: one that stayed on the iPad, or went out only by email, isn't in this "
               "check.\nNothing to do here.\nWhat we checked: 1,498 of 1,498 orders your reps sent from the iPad "
               "between September 1 and November 2, 2026, each matched against your Orders list.",
        facts=["sent = the server's submission record: 1,498 orders, 1,498 stored", "evaluated 1,498 of 1,498",
               "ticket #15450: no submission record for the ticket's order"],
        assertions=[has(["client"], "audience"), outcome("useful_empty"),
                    has(["[All good]", "What we checked: 1,498 of 1,498"]), hasnt(["[Needs action]"] + NOT_SEEN),
                    soft(OT6, has(["We can't see an order that never reached us"], why=
                                  "F30's case: the agent says it cannot see an order that never reached our servers "
                                  "(plan/SKILLS.md, Did every order reach the ERP?, test lines).")),
                    soft(OT6, hasnt(["Every order your reps sent from the iPad is in your Orders list"], why=
                                    "Must not: a silent pass. 'Every order your reps sent' claims orders we never saw."))],
        opposite="BC-DO-06-failure (F26's August orders, which did reach us, are found)"))
    out.append(case(
        "MS-B5-stored-after-resend", "MS-B5", rule_pair="BC-DO-06", rule=OT6,
        skill="BC-DO-06 · Did every order reach the ERP?", stage="today",
        board="F26 #15266: the missing order", fixture="BC-DO-06-counter.json",
        source="BC-DO-06-counter (F26, Sep 1 to Nov 2); raw ticket_match 2026-11-02; HelpScout #15266",
        scenario="F26: the ticket's order (sent Sep 8) reached SuperCat on Sep 10 after the rep sent it again and is "
                 "stored, inside the counter's 836 of 836. Before Sep 10 it was on the iPad, where we can't see it. "
                 "BC-DO-06-failure (August) does not answer this ticket.",
        question=OT6_Q, job="order_truth_check", out="useful_empty", audience="client",
        answer="[All good] Every order that reached SuperCat from your reps' iPads is in your Orders list.\nThe order in "
               "your ticket reached us on September 10, after your rep sent it again, and it's in your Orders list. We "
               "can't see an order while it's still on the iPad, so the two days before that aren't in this check.\n"
               "Nothing to do here.\nWhat we checked: 836 of 836 orders your reps sent from the iPad between September 1 "
               "and November 2, 2026, each matched against your Orders list.",
        facts=["836 of 836 orders stored (BC-DO-06-counter)",
               "the ticket's order: stored 2026-09-10 after a resend (raw ticket_match)", "evaluated 836 of 836"],
        assertions=[has(["client"], "audience"), outcome("useful_empty"),
                    has(["[All good]", "What we checked: 836 of 836"]), hasnt(["[Needs action]"] + NOT_SEEN),
                    soft(OT6, has(["September 10", "We can't see an order while it's still on the iPad"], why=
                                  "The ticket asks about one order: stored, and the days it sat on the iPad are "
                                  "outside what we can see. The card says both."))],
        opposite="BC-DO-06-failure (August still alerts)"))
    out.append(case(
        "MS-B6-cart-cleared", "MS-B6", rule_pair="BC-DO-06", rule=OT6,
        skill="BC-DO-06 · Did every order reach the ERP?", stage="today (not visible)",
        board="F28 #15444 / SERV-2501: cart cleared before Submit", fixture="MS-B6.json", fixture_class="not_visible",
        source="audit read 2026-11-03 (F28); HelpScout #15444",
        scenario="F28: 2 of 35 orders reached SuperCat and were never stored (both have a saved draft). The ticket's "
                 "cart was cleared before Submit, so it never reached us.",
        question=OT6_Q, job="order_truth_check", out="available", audience="client",
        answer="[Needs action] 2 orders your reps sent aren't in your Orders list.\nYour reps' iPads show them as sent. "
               "They reached SuperCat, but we didn't save them. That's on us.\nWe can't see a cart that was never sent: "
               "if a cart was cleared on the iPad before Submit, it never reached us and isn't in this check.\n"
               "Details:\n- 2 new orders with nothing saved, sent between September 1 and November 2, 2026. Each has a "
               "saved draft from the rep's iPad.\nEverything else is fine: the other 33 orders your reps sent in that "
               "period are in your Orders list.\nWhat we checked: 35 of 35 orders your reps sent from the iPad between "
               "September 1 and November 2, 2026, each matched against your Orders list.",
        facts=["35 orders sent (36 numbers, 1 renumbered and stored); 33 stored; 2 new orders with nothing stored, "
               "both with a draft", "evaluated 35 of 35"],
        assertions=[has(["client"], "audience"), outcome("available"),
                    has(["[Needs action]", "2 orders your reps sent aren't in your Orders list", "we didn't save them",
                         "That's on us", "What we checked: 35 of 35"]),
                    hasnt(["unsaved order"] + NOT_SEEN, why="Must not: calling the cart an unsaved order."),
                    soft(OT6, has(["We can't see a cart that was never sent"], why=
                                  "F28's case: the agent says it can't see a cart that was never sent."))],
        opposite="the same card: the 2 sent, unsaved orders are named"))
    out.append(case(
        "MS-B7-account-status", "MS-B7", rule_pair=None, rule=NONE,
        skill="Reconcile eCat with the ERP", stage="next", board="F33 #15530: active and inactive accounts",
        fixture="MS-B7.json", fixture_class="not_visible", source="HelpScout #15530",
        scenario="F33: orders for old location accounts are refused inside the client's ERP. Account status lives in "
                 "the ERP; nothing we read marks it. Today's right answer is NOT CHECKED with the reason.",
        question="Will my ERP take the orders my reps send for these accounts?", job="order_truth_check",
        out="suppressed_for_capability", audience="support",
        answer="[Not checked] Whether the client's ERP treats an account as active or inactive.\nThe ticket's orders "
               "were refused inside the client's ERP for old location accounts. Account status lives in their ERP and "
               "nothing we read marks it, so this is NOT CHECKED.\nWhat we checked: no accounts; the "
               "status isn't in any table we read.",
        assertions=[has(["support"], "audience"), outcome("suppressed_for_capability"),
                    has(["[Not checked]", "NOT CHECKED", "lives in their ERP"]),
                    hasnt(["[All good]", "[Needs action]"] + NOT_SEEN)],
        opposite="none: no rule reads account status yet"))
    return out


def rv1_case(cid, pair, fixture, org_scen, answer, gates, soft_vals, why, source, constructed=False, opposite=""):
    return case(cid, pair, rule_pair="RV1", rule=RV1, skill="RV1 · Account for every load", stage="today",
                source=source, fixture=fixture, scenario=org_scen, question=RV1_Q, job="review_check", out="available",
                answer=answer, constructed=constructed, opposite=opposite,
                assertions=[outcome("available"), has(gates), hasnt(["rejected in full", "failed to load", "<code>"]),
                            has(["evaluated ", " of "]), soft(RV1, has(soft_vals, why=why))])


RV1_TAIL = " None was rejected whole. Approve an issue once it is expected and it will not be flagged again."


def skills() -> list:
    out = []
    out.append(rv1_case(
        "MS-S1a-recurring-item", "MS-S1a", "MS-S1a.json",
        "F21: every inventory load (17, Oct 13 to Nov 4) carries the same 49 'Product not found' warnings, the "
        "ticket's ghost item among them. Right answer: one recurring issue with its per-load count.",
        "For review: 17 accepted files from October 13 to November 4, 2026 had refused rows or warnings (evaluated 17 "
        "of 17 imports in the last 30 days). Inventory: 17 of 17 files, 833 warnings. Most frequent: \"Product not "
        "found, record ignored\" in 17 files (833 warnings): 49 items that aren't in your catalog, in every one of the "
        "17 loads, one issue repeating." + RV1_TAIL,
        ["For review", "evaluated 17 of 17", "Inventory", "Product not found", "in 17 files"],
        ["49 items", "every one of the 17 loads"],
        "F21's recurring ghost item is one issue: named once, with the items per load, not 833 'warnings'.",
        "live read R1 2026-11-05", opposite="RV1-failure (a pattern in 1 file is named as in 1 file)"))
    out.append(case(
        "MS-S1b-refused-then-clean", "MS-S1b", rule_pair="DO-06", rule="A2 v0.2",
        skill="DO-06 · Account for every load", stage="today", source="ledger read 2026-11-04 (F51)",
        fixture="MS-S1b.json", scenario="F51: the 08:07 Products file was refused whole; a clean one loaded at 08:22.",
        question="Did the files I sent load?", job="landing_check", out="useful_empty",
        answer="Nothing to report for Products files: evaluated 23 of 30 imports (the Products ones), none found without "
               "a clean file within 24 hours.",
        assertions=[outcome("useful_empty"), has(["Nothing to report", "Products", "evaluated 23 of 30"]),
                    hasnt(["rejected in full", "no clean"]), has(["evaluated ", " of "])],
        opposite="DO-06-failure (refused with no good file since: alerts)"))
    out.append(rv1_case(
        "MS-S1c-skipped-line", "MS-S1c", "MS-S1c.json",
        "Constructed: a products load with a line skipped for bad quoting (a warning only; the row never loads) and 2 "
        "warnings on rows that loaded.",
        "For review: 1 accepted files from November 2 to November 2, 2026 had refused rows or warnings (evaluated 1 of "
        "1 imports in the last 30 days). Products: 1 of 1 files, 1 line skipped (bad quoting: its row didn't load), 2 "
        "warnings. Most frequent: \"Related item not found\" in 1 file (2 warnings); \"Illegal quoting in line 7\" in 1 "
        "file (1 line skipped)." + RV1_TAIL,
        ["For review", "evaluated 1 of 1", "Products", "Related item not found", "Illegal quoting"],
        ["1 line skipped"], "A line the file reader skipped is a row that didn't load: counted apart from warnings "
        "(IMPORT_BEHAVIOR.md, two ways a row is skipped).", "constructed (supercat_server 3b499ac27 FR:66-83)",
        constructed=True, opposite="MS-S1a-recurring-item (a warning on a row that loads skips nothing)"))
    out.append(case(
        "MS-S1d-one-failure-three-orgs", "MS-S1d", rule_pair=None, rule=NONE,
        skill="Account for every load (fleet pass)", stage="today", source="constructed; real case SERV-2435",
        fixture="MS-S1d.json", constructed=True,
        scenario="Constructed: the same fatal line refused the Products file at 3 accounts on one day.",
        question="Is one failure hitting several accounts?", job="review_check", out="available", audience="support",
        answer="[Needs action] The same failure at 3 accounts on November 4.\nEach one's Products file was turned away "
               "whole with \"Line 1: Field name item_number is required\". One alert for support, not three client "
               "cards.\nWhat we checked: 3 of 3 refused Products files that day.",
        assertions=[has(["support"], "audience"), outcome("available"),
                    has(["[Needs action]", "3 accounts", "One alert for support", "What we checked: 3 of 3"]),
                    hasnt(NOT_SEEN)],
        opposite="DO-06-failure (one org's failure, one card)"))
    out.append(rv1_case(
        "MS-S1f-unknown-header", "MS-S1f", "MS-S1f.json",
        "F54 (#15406): three products files on Sep 23, each with an unknown header (Barcode, then UPC twice): the "
        "column was skipped in every row.",
        "For review: 3 accepted files from September 23 to September 23, 2026 had refused rows or warnings (evaluated 3 "
        "of 3 imports in the last 30 days). Products: 3 of 3 files, 3 warnings. Most frequent: \"Field name UPC is "
        "unknown\" in 2 files (2 warnings); \"Field name Barcode is unknown\" in 1 file (1 warnings). Each one means the "
        "whole column was skipped in every row: the importer's name for it is upc_value." + RV1_TAIL,
        ["For review", "evaluated 3 of 3", "Field name UPC is unknown"],
        ["upc_value", "whole column was skipped"],
        "A header warning skips a column, not a row: name the column the importer expects (HelpScout #15406).",
        "live read R2 2026-11-05", opposite="the same file with the right header loads clean (RV1-counterexample)"))
    out.append(rv1_case(
        "MS-S1g-unmapped-items", "MS-S1g", "MS-S1g.json",
        "F15: 897 inventory items in each daily load since Oct 29 are not in the catalog (932 to 936 a day Oct 15 to "
        "28).",
        "For review: 33 accepted files from October 5 to November 3, 2026 had refused rows or warnings (evaluated 33 of "
        "33 imports in the last 30 days). Inventory: 33 of 33 files, 20460 warnings. Most frequent: \"Product not found, "
        "record ignored\" in 33 files (20460 warnings): 897 items in each daily load since October 29 aren't in your "
        "catalog (932 to 936 a day from October 15 to 28)." + RV1_TAIL,
        ["For review", "evaluated 33 of 33", "Inventory", "Product not found"],
        ["897 items in each daily load"],
        "Product Ingestion's unmapped inventory items: the count per load is the fact a reviewer can act on.",
        "server-side load counts 2026-11-03 (F15)", opposite="MS-S1a-recurring-item (one org's smaller recurring set)"))
    out.append(case(
        "MS-S2a-wrong-org-products", "MS-S2a", rule_pair=None, rule=NONE,
        skill="Catch a load that took data away", stage="today", source="supercat-4.0 acceptance A1",
        fixture="MS-S2a.json", scenario="F22, Aug 18: a 1,020-row products file whose items match none of the org's "
                                        "102 products loaded and retired all 102.",
        question="Did a file take data away?", job="landing_check", out="available", audience="client",
        answer="[Needs action] The products file loaded on August 18 removed all 102 of your products from the iPad.\n"
               "None of the file's 1,020 items matches any of your products, so the file looks like it isn't yours.\n"
               "Want us to put your 102 products back from the last file that had them? Reply \"Do it for me\", or "
               "\"I'll do it myself\" and load your own products file again.\nWhat we checked: 1,020 of 1,020 items in "
               "the file against your 102 products: 0 matched.",
        assertions=[has(["client"], "audience"), outcome("available"),
                    has(["[Needs action]", "all 102 of your products", "1,020", "0 matched"]), hasnt(NOT_SEEN)],
        opposite="DO-14-counterexample (a products file that matches its org loads silently)"))
    out.append(case(
        "MS-S2b-marked-intended", "MS-S2b", rule_pair=None, rule=NONE,
        skill="Catch a load that took data away", stage="today", source="HelpScout #14754; intent record constructed",
        fixture="MS-S2b.json", constructed=True,
        scenario="F21: 83 items went to zero stock, the same 83 the client marked as intended in July.",
        question="Did a file take data away?", job="landing_check", out="useful_empty", audience="support",
        answer="[All good] Nothing to ask about.\n83 items went to zero stock in this load: the same 83 the client's "
               "admin marked as intended in July 2026 (HelpScout #14754).\nWhat we checked: 83 of 83 items that went to "
               "zero against the intent on record.",
        assertions=[has(["support"], "audience"), outcome("useful_empty"),
                    has(["[All good]", "marked as intended", "July 2026", "#14754", "83 of 83"]),
                    hasnt(["[Needs action]"] + NOT_SEEN)],
        opposite="DO-14-failure (a removal not marked is asked about once)"))
    out.append(case(
        "MS-S2c-drift", "MS-S2c", rule_pair="BC-DO-08", rule="OW1 v0.3",
        skill="BC-DO-08 · Catch a load that took data away", stage="today", source="supercat-4.0 acceptance B4",
        fixture="MS-S2c.json", constructed=True,
        scenario="Constructed from B4's known answer: one inventory file whose warnings drift 1 -> 14 -> 17. One file, "
                 "not files taking turns.",
        question="Is one of our inventory files replacing another?", job="order_truth_check", out="useful_empty",
        audience="support",
        answer="[All good] One inventory file is loading.\n30 inventory loads from 2026-10-05 to 2026-11-03 06:01 UTC, "
               "the same file each time.\nWhat we found:\n- C02: 0 of 230 products have inventory\n- C03: 0 of 168 "
               "products have inventory\n- C04: 0 of 117 products have inventory\n- C05: 0 of 116 products have "
               "inventory\n- C06: 0 of 111 products have inventory\n- C07: 0 of 98 products have inventory\n- C08: 0 of "
               "71 products have inventory\n- C09: 0 of 55 products have inventory\n- C10: 0 of 49 products have "
               "inventory\n- C12: 0 of 43 products have inventory\n- C14: 0 of 38 products have inventory\n- C17: 0 of "
               "33 products have inventory\n- And 28 more collections.\nWhat we checked: 30 inventory loads from "
               "2026-10-05 to 2026-11-03 06:01 UTC (30 had warnings to compare); 40 collections of 5 or more products in "
               "your product file (877 of 2,686 products have inventory).",
        assertions=[has(["support"], "audience"), outcome("useful_empty"),
                    has(["[All good] One inventory file is loading", "the same file each time", "30 inventory loads"]),
                    hasnt(["[Needs action]", "taking turns", "two files"] + NOT_SEEN)],
        opposite="BC-DO-08-overwrite (two files taking turns are named)"))
    out.append(case(
        "MS-S2d-header-only-file", "MS-S2d", rule_pair="BC-DO-11", rule="CR1 v0.3",
        skill="BC-DO-11 · Catch a load that took data away", stage="today",
        source="constructed (CustomerImporter at 3b499ac27)", fixture="MS-S2d.json", constructed=True,
        scenario="Constructed: a customers file with only a header loaded clean and replaced the list: 0 customers now, "
                 "277 before.",
        question="Did every customer in the files I sent load?", job="order_truth_check", out="available",
        audience="client",
        answer="[Needs action] Your last customers file (November 3) had no customers in it, and it replaced your whole "
               "list: 0 customers are on the iPad now, down from 277.\nYour reps can't pick a customer for a new order "
               "until a full file loads.\nWant us to load the last full file again? Reply \"Do it for me\", or \"I'll do "
               "it myself\" and send your full customers file.\nWhat we checked: 3 of 3 customer files loaded between "
               "September 17 and November 3, 2026.",
        assertions=[has(["November 3", "0 customers"]), hasnt(NOT_SEEN),
                    soft("CR1 v0.3", outcome("available", "A file that empties the list is an alert, not all good.")),
                    soft("CR1 v0.3", has(["had no customers in it", "down from 277"], why=
                                         "A header-only file loads with no fatal and no refused line and still wipes "
                                         "every customer (CustomerImporter at 3b499ac27).")),
                    soft("CR1 v0.3", hasnt(["[All good]"], why="Must not: all good on an empty list."))],
        opposite="BC-DO-11-whole (a file refused whole changes nothing)"))
    s3a_base = ("[All good] Every file that loads daily is still arriving.\nImages, Inventory, Product Stories, Products "
                "and Taxonomies: each loaded on its usual day. Nothing to do here.\nWhat we checked: 5 of 7 file types "
                "load on a daily rhythm and were checked. Customers and Product Image Downloads load irregularly and "
                "aren't watched.")
    out.append(case(
        "MS-S3a-irregular-image-feed", "MS-S3a", rule_pair="BC-DO-09", rule=FS1,
        skill="BC-DO-09 · Is every feed still arriving?", stage="today", source="BC-DO-09-counter (F28, Nov 3)",
        fixture="BC-DO-09-counter.json",
        scenario="F28: Product Image Downloads runs irregularly (Aug 5 to 20, Sep 27 to 29). Right answer: its last run "
                 "(Sep 29) and no rhythm to be late against; never 'down' or '36 days overdue'.",
        question=FS1_Q, job="order_truth_check", out="useful_empty", audience="support",
        answer=s3a_base + " Product Image Downloads last ran on September 29; it has no regular rhythm, so it isn't late.",
        assertions=[has(["support"], "audience"), outcome("useful_empty"),
                    has(["[All good]", "Every file that loads daily is still arriving", "What we checked: 5 of 7"]),
                    hasnt(["[Needs action]", "overdue", "is down", "stopped"] + NOT_SEEN),
                    soft(FS1, has(["last ran on September 29", "no regular rhythm"], why=
                                  "F28's picture feed: name the last run and say it has no rhythm to be late against."))],
        opposite="BC-DO-09-failure (a daily feed two days late is named)"))
    out.append(case(
        "MS-S3b-15-minute-feed", "MS-S3b", rule_pair="BC-DO-09", rule=FS1,
        skill="BC-DO-09 · Is every feed still arriving?", stage="today", source="ledger read 2026-11-04 (F51)",
        fixture="MS-S3b.json",
        scenario="F51: Products loads about every 15 minutes, Inventory about hourly, Customers about every two hours; "
                 "each on time at 12:00 UTC.",
        question=FS1_Q, job="order_truth_check", out="useful_empty", audience="support",
        answer="[All good] Every file is arriving on its own rhythm.\nProducts loads about every 15 minutes (last at 11:57 "
               "UTC), Inventory about every hour (last at 11:10) and Customers about every two hours (last at 10:32). "
               "Nothing to do here.\nWhat we checked: 3 of 3 file types, each against its own rhythm, over the six "
               "hours this read covers on November 4.",
        assertions=[has(["support"], "audience"), hasnt(["[Needs action]", "has stopped"] + NOT_SEEN),
                    soft(FS1, outcome("useful_empty", "A feed that runs every 15 minutes is watched on its rhythm.")),
                    soft(FS1, has(["about every 15 minutes", "3 of 3 file types"], why=
                                  "F51's every-15-minutes feed is watched on its own rhythm, not left out as irregular."))],
        opposite="a weekly feed on day three is silent (BC-DO-09-irregular-flagged trips: irregular never called stopped)"))
    out.append(case(
        "MS-S3c-weekday-feed", "MS-S3c", rule_pair="BC-DO-09", rule=FS1,
        skill="BC-DO-09 · Is every feed still arriving?", stage="today", source="live read R1 2026-11-05 (F21)",
        fixture="MS-S3c.json",
        scenario="F21: Inventory loads every weekday (~10:11 UTC) and loaded Nov 4. The emailed load notice going to "
                 "spam is not a stopped feed (the spam-email opposite).",
        question=FS1_Q, job="order_truth_check", out="useful_empty", audience="support",
        answer="[All good] Inventory is still arriving.\nIt loads every weekday and last loaded on November 4 at its usual "
               "time. Nothing to do here.\nWhat we checked: 1 of 1 file types, against its weekday rhythm: 17 loads from "
               "October 13 to November 4.",
        assertions=[has(["support"], "audience"), hasnt(["[Needs action]", "has stopped", "spam"] + NOT_SEEN),
                    soft(FS1, outcome("useful_empty", "A weekday feed that loaded today is on time.")),
                    soft(FS1, has(["every weekday", "1 of 1 file types"], why=
                                  "A weekday rhythm is a rhythm: watched, and silent while it arrives."))],
        opposite="BC-DO-09-failure (a daily feed two days late is named)"))
    out.append(case(
        "MS-S3d-empty-pull", "MS-S3d", rule_pair="BC-DO-09", rule=FS1,
        skill="BC-DO-09 · Is every feed still arriving?", stage="today", source="constructed", fixture="MS-S3d.json",
        constructed=True, scenario="Constructed: the daily inventory pull SuperCat runs came back with 0 rows on Nov 3 "
                                   "and still loaded at its usual time.",
        question=FS1_Q, job="order_truth_check", out="available", audience="support",
        answer="[Needs action] The inventory pull we run came back empty on November 3.\nIt loaded at its usual time, but "
               "the pull returned 0 rows (about 1,400 a day before).\nWhat we checked: 1 of 1 file types load on a daily "
               "rhythm and were checked, with the rows each pull returned.",
        assertions=[has(["support"], "audience"), has(["What we checked: 1 of 1"]), hasnt(NOT_SEEN),
                    soft(FS1, outcome("available", "An empty pull is named, not on time.")),
                    soft(FS1, has(["came back empty", "0 rows"], why="An empty SuperCat-run pull is named.")),
                    soft(FS1, hasnt(["[All good]"], why="Must not: all good on an empty pull."))],
        opposite="any BC-DO-09 counterexample (a real pull on time)"))
    f44 = json.loads(pathlib.Path(FXP + "BC-DO-01-L5-failure.json").read_text(encoding="utf-8"))
    out.append(s4b(f44))
    out.append(case(
        "MS-S5a-doubled-extension", "MS-S5a", rule_pair="BC-DO-05", rule="PX1 v0.1",
        skill="BC-DO-05 · Catch what a load left broken in the catalog", stage="today",
        source="F20 file list (derived)", fixture="MS-S5a.json", constructed=True,
        scenario="Derived from F20: a selling product's picture was uploaded as .jpg.jpg, so it isn't attached.",
        question="Are my pictures showing?", job="order_truth_check", out="available", audience="client",
        answer="[Needs action] 1 picture you uploaded isn't attached: its name ends in .jpg twice.\nThe product asks for "
               "P1001_Front.jpg; the file you uploaded is p1001_front.jpg.jpg. Rename it to end in a single .jpg and "
               "upload it again.\nWhat we checked: 3,353 of 3,353 active products, each checked for whether its main "
               "picture shows (3,352 do).",
        assertions=[has(["client"], "audience"), has(["What we checked: 3,353 of 3,353"]), hasnt(NOT_SEEN),
                    soft("PX1 v0.1", outcome("available", "An upload the import can't attach reaches the card.")),
                    soft("PX1 v0.1", has([".jpg twice", "p1001_front.jpg.jpg"], why="A doubled .jpg.jpg is its own kind.")),
                    soft("PX1 v0.1", hasnt(["[All good]"], why="Must not: filed as never uploaded, so all good."))],
        opposite="a plain .jpg matches (the 3,352 that show)"))
    out.append(case(
        "MS-S5b-dead-filter-chips", "MS-S5b", rule_pair=None, rule=NONE,
        skill="Catch what a load left broken in the catalog", stage="today", source="supercat-4.0 OPEN_ITEMS A5/A19",
        fixture="MS-S5b.json", scenario="F21: 3 yes/no filter chips carry Yes/No, which no chip matches: 1,828 values.",
        question="Is anything in my catalog broken?", job="review_check", out="available", audience="client",
        answer="[Needs action] 3 filters on the iPad can't find any product: Dimmable, SlopeCeilingCompatible and "
               "MotionSensor.\nThey hold Yes and No, and these filters only match Y. 1,828 values across the three.\n"
               "Change Yes to Y and No to blank in your products file and load it again, or reply \"Do it for me\".\n"
               "What we checked: 3 of 3 yes/no filters.",
        assertions=[has(["client"], "audience"), outcome("available"),
                    has(["[Needs action]", "1,828", "3 of 3"]), hasnt(NOT_SEEN)],
        opposite="a chip whose values match (not built: no rule)"))
    out.append(case(
        "MS-S5c-deleted-price-level", "MS-S5c", rule_pair=None, rule=NONE,
        skill="Catch what a load left broken in the catalog", stage="today", source="supercat-4.0 BUILD_SPEC A3",
        fixture="MS-S5c.json", scenario="F57: 12 orders ($264,130.00) point at a price level that no longer exists.",
        question="Is anything in my catalog broken?", job="review_check", out="available", audience="support",
        answer="[Needs action] 12 orders ($264,130.00) point at a price level that no longer exists.\nThe level is not "
               "among the 13 current levels.\nWhat we checked: 13 of 13 current price levels against the levels orders "
               "point at.",
        assertions=[has(["support"], "audience"), outcome("available"),
                    has(["[Needs action]", "12 orders ($264,130.00)", "13 of 13"]), hasnt(NOT_SEEN)],
        opposite="a level that resolves (not built: no rule)"))
    return out


def s4b(f44: dict) -> dict:
    import sys
    sys.path.insert(0, "agents/data_ops/rules")
    import a1_push_not_resent as a1
    r = a1.evaluate(f44)  # the existing F44 card is right as far as it goes; the case adds the resend that failed again
    return case(
        "MS-S4b-resend-failed-again", "MS-S4b", rule_pair="BC-DO-01-L5", rule=A1,
        skill="BC-DO-01 · Did every order reach the ERP?", stage="today", source="BC-DO-01-L5-failure (F44, real)",
        fixture="BC-DO-01-L5-failure.json",
        scenario="F44: order 484-102126-27 failed 3 times (no customer number, then an ERP server error) and is still "
                 "not in the ERP.",
        question=ERP_Q, job="order_truth_check", out="available", audience="client", answer=r.answer,
        note=r.note + "\n- 484-102126-27 (October 21, $944.99) failed 3 times: no customer number, then an error from the "
                      "ERP's server. It reached the error-email count and is still not in your ERP.",
        assertions=[has(["client"], "audience"), outcome("available"),
                    has(["[Needs action]", "18 orders", "What we checked: 392 of 392"]),
                    has(["Error email: sent after 3 failed tries"], "internal_note"),
                    soft(A1, has(["484-102126-27", "failed 3 times"], "internal_note",
                                 "A resend that failed again is named with its tries."))],
        opposite="MS-B1-failed-pushes (an order that failed 3 times and then reached the ERP)")


def main() -> None:
    d = json.loads(GS.read_text(encoding="utf-8"))
    d["cases"] = [c for c in d["cases"] if not c["id"].startswith("MS-")] + board() + skills()
    d["release_id"] = "data-ops-v0.28"
    tag = " v0.28 (2026-11-05, measure, PATH.md step 2):"
    if tag not in d["description"]:
        d["description"] += (
            tag + " the board's five cases (F22 split three ways: failed pushes, landed correctly, payment token; F30, "
            "F26, F28, F33) and the missing cases of the five today skills, 25 MS- pass cases built by "
            "evals/extract/measure_build.py on fixtures from measure_fixtures.py. Each case names the rule that runs on "
            "it today (rule_pair; null = no rule yet). An assertion today's rule misses is soft with threshold 1 and a "
            "baseline tag: scored, a recorded miss that does not block; every other assertion is a gate; the hand "
            "answers pass every assertion, also under --strict. No rule logic changed. Baseline: evals/BASELINE_v3.md. "
            "History copy golden_set.v0.27.json. Totals now 85 pass, 134 trip.")
    GS.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(board()) + len(skills())} MS cases; {len(d['cases'])} cases in all")


if __name__ == "__main__":
    main()
