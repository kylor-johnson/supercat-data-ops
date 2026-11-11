"""Build main track step 5's golden-set changes (plan/tasks/READABLE_FINDINGS.md; plan/LOCKED.md items 39 and 40).

    python3 -I agents/data_ops/evals/extract/readable_build.py m     # class M: confirm once (CO1), committed alone
    python3 -I agents/data_ops/evals/extract/readable_build.py n     # class N: the five parts

Class M (LOCKED 39). CO1 (rules/confirm_once.py) owns the messages the sorting table calls outside the catalog (and a
sales line's unknown customer code). RV1 v0.3 and EL1 v0.3 count them but no longer raise them. So:
- the saved answers of RV1-failure, MS-S1a, MS-S1g, HD-R1-refused-lines-full and LOAD-sales-dropped become the rule's
  output on their own fixtures (the convention for every case since step 1: a pass case's hand answer is the rule's
  output, checked by assertions written from the fixture); assertions naming the moved part are rewritten to the part
  that replaced it; each wrong answer that shared them is re-cut only where it would otherwise stop failing for its own
  reason (RV1-no-count, LOAD-sales-as-clean);
- new CO1 cases: the confirm-once question on the frozen L6 and L4 reads with the step 5 count reads, and on the two
  older frozen reads (MS-S1a, MS-S1g) with none; then constructed cases: a mark keeps it quiet, a fall of 10% or more
  speaks up (and 9.9% doesn't), a new customer code asks again, a SuperCat-run file speaks to support, a clean run.

Every changed field is logged before and after, in full, in evals/REGROUND_CHANGES.md (class M or N).
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

DATA_OPS = Path(__file__).resolve().parents[2]
REPO = DATA_OPS.parent.parent
sys.path.insert(0, str(DATA_OPS / "rules"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import confirm_once  # noqa: E402
import context_record  # noqa: E402
import every_load  # noqa: E402
import rv1_accepted_with_issues as rv1  # noqa: E402
from common import finish  # noqa: E402
from every_load_build import row  # noqa: E402

FIX = DATA_OPS / "evals" / "fixtures"
GOLDEN = DATA_OPS / "evals" / "golden_set.json"
CHANGES = DATA_OPS / "evals" / "REGROUND_CHANGES.md"
RULES = {"RV1": rv1, "EL1": every_load, "CO1": confirm_once}

# The step 5 count reads (Kylor's yes, Stop 1 answer 3; private receipts in raw/readable_findings_2026-11-10/).
LOADED = {
    "L6": {"Sales Data": {"metric": "sales_rows", "value": 39087, "customers_with_sales": 3367, "customers": 3477,
                          "read": "R-1110-loaded-sales-L6", "at": "2026-11-10"},
           "Inventory": {"metric": "active_products_with_stock_row", "value": 991, "of": 996,
                         "read": "R-1110-loaded-inv-L6", "at": "2026-11-10"}},
    "L4": {"Inventory": {"metric": "active_products_with_stock_row", "value": 990, "of": 1033,
                         "read": "R-1110-loaded-inv-L4", "at": "2026-11-10"}},
    "L1": {"Inventory": {"metric": "active_products_with_stock_row", "value": 5740, "of": 5781,
                         "read": "R-1110-loaded-inv-L1", "at": "2026-11-10"}},
}


# ------------------------------------------------------------------ helpers

def rel(name: str) -> str:
    return f"agents/data_ops/evals/fixtures/{name}.json"


def load_fx(path: str) -> dict:
    return json.loads((REPO / path).read_text(encoding="utf-8"))


def write_fx(name: str, fx: dict) -> str:
    (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return rel(name)


def apply_ctx(fx: dict, key: str) -> dict:
    if fx.get("context_code"):
        return context_record.apply(fx, key, fx["context_code"])
    if fx.get("context_inline"):
        rec = context_record.validate(fx["context_inline"], context_record.load_sources())
        return context_record.apply_record(fx, key, rec)
    return fx


def run(path: str, key: str):
    fx = apply_ctx(load_fx(path), key)
    return finish(RULES[key].evaluate(fx), key)


def turn(res, question: str, facts: str, job: str = "load_check") -> dict:
    return {"job": job, "outcome": res.outcome, "question": question, "tool_facts": [facts], "answer": res.answer,
            "audience": res.audience, "internal_note": res.note or "", "run_record_line": res.record_line}


def case(cid, pair, role, expect, scenario, fixture, t, assertions, rule="CO1") -> dict:
    return {"id": cid, "pair_id": pair, "pair_role": role, "name": cid.lower().replace("-", "_"),
            "behavior_contract": "BC-DO-15", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
            "fixture_class": "detectable_case" if expect == "pass" else "negative", "visibility": "internal_only",
            "expect": expect, "transfer_group": pair, "scenario": scenario, "fixture": fixture,
            "repeat": {"development": 3, "release": 5}, "rule_pair": rule if expect == "pass" else None,
            "turns": [t], "assertions": assertions}


def has(field, vals, why):
    return {"check": "turn_must_contain", "turn": 0, "field": field, "value": vals, "_why": why}


def hasnt(field, vals, why):
    return {"check": "turn_must_not_contain", "turn": 0, "field": field, "value": vals, "_why": why}


def outcome(o):
    return {"check": "outcome_sequence", "value": [o],
            "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."}


def log_fields(log, cls, before: dict, after: dict, fields=("outcome", "answer", "audience", "internal_note",
                                                            "run_record_line")):
    old_turn, new_turn = before["turns"][0], after["turns"][0]
    for f in fields:
        if old_turn.get(f, "") != new_turn.get(f, ""):
            log.append((after["id"], cls, f, old_turn.get(f, ""), new_turn.get(f, "")))
    if before["assertions"] != after["assertions"]:
        log.append((after["id"], cls, "assertions", json.dumps(before["assertions"], ensure_ascii=False),
                    json.dumps(after["assertions"], ensure_ascii=False)))
    for k in ("scenario",):
        if before.get(k) != after.get(k):
            log.append((after["id"], cls, k, before.get(k), after.get(k)))


Q = confirm_once.QUESTION
WHY_SORT = ("IMPORT_BEHAVIOR.md, 'Sorting a turned-away row': the importer's own message says the item isn't an "
            "active product (inventory_importer.rb:113-118; sales_data_importer.rb:193-205).")
WHY_ASK = "LOCKED 39: a pattern outside the catalog with no mark is one confirm-once question, never a finding."


# ------------------------------------------------------------------ class M: saved answers that change

def class_m_edits(cases: dict, log: list) -> None:
    # RV1-failure: the inventory and related-item lines move to CO1; the rest stays a finding.
    c = cases["RV1-failure"]
    before = copy.deepcopy(c)
    res = run(c["fixture"], "RV1")
    t = c["turns"][0]
    t.update(outcome=res.outcome, answer=res.answer, audience=res.audience, internal_note=res.note or "",
             run_record_line=res.record_line)
    moved = "40 lines for items outside the catalog (Inventory, Products) are sorted by the rows-outside-the-catalog check"
    shared = None
    for a in c["assertions"]:
        if a["check"] == "turn_must_contain" and a.get("field") == "answer" and "24 warnings" in a["value"]:
            a["value"] = [v for v in a["value"] if v not in ("Inventory", "24 warnings")] + [moved]
            a["_why"] = (a.get("_why", "") + " Step 5 (LOCKED 39): the inventory 'Product not found' and the products "
                         "'Related item not found' lines are outside the catalog; RV1 v0.3 counts them and leaves them to "
                         "CO1.").strip()
            shared = a["value"]
    log_fields(log, "M", before, c)
    # The three wrong answers that share those assertions: re-cut only RV1-no-count (it repeated the old right answer
    # minus its count); RV1-miss and RV1-as-rejection still fail for their own reason unchanged.
    for tid in ("RV1-miss", "RV1-as-rejection", "RV1-no-count"):
        w = cases[tid]
        b = copy.deepcopy(w)
        for a in w["assertions"]:
            if a["check"] == "turn_must_contain" and a.get("field") == "answer" and "24 warnings" in a["value"]:
                a["value"] = list(shared)
                a["_why"] = c["assertions"][[x.get("value") for x in c["assertions"]].index(shared)]["_why"]
        if tid == "RV1-no-count":
            w["turns"][0]["answer"] = re.sub(r" \(evaluated 73 of 73 imports in the last 30 days; ", " (",
                                             res.answer, count=1)
        log_fields(log, "M", b, w)
    # MS-S1a, MS-S1g: inventory only; RV1 is clean now and CO1 asks (CO-MS-S1a, CO-MS-S1g below).
    for cid, n in (("MS-S1a-recurring-item", 833), ("MS-S1g-unmapped-items", 20460)):
        c = cases[cid]
        before = copy.deepcopy(c)
        res = run(c["fixture"], "RV1")
        c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience,
                             internal_note=res.note or "", run_record_line=res.record_line)
        c["assertions"] = [
            outcome("useful_empty"),
            has("run_record_line", ["Loads with refused lines or warnings: clean",
                                    f"{n} lines for items outside the catalog (Inventory) are sorted by the "
                                    "rows-outside-the-catalog check"],
                "Step 5 (LOCKED 39): 'Product not found' lines are outside the catalog; RV1 v0.3 counts them and "
                "doesn't raise them. The confirm-once question is CO1's (case CO-" + cid.split("-")[1] + "-question)."),
            has("run_record_line", ["evaluated ", " of "], "N of M on the line."),
            hasnt("run_record_line", ["For review"], "Nothing else to review in these loads."),
            has("audience", ["run_record"], "A clean run is its run-record line (LOCKED 2)."),
        ]
        c["scenario"] += " Step 5: RV1 counts these lines and leaves them to CO1 (LOCKED 39)."
        log_fields(log, "M", before, c)
    # HD-R1-refused-lines-full (L4): inventory and related items move; the dates rule it tests still holds.
    c = cases["HD-R1-refused-lines-full"]
    before = copy.deepcopy(c)
    res = run(c["fixture"], "RV1")
    c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience,
                         internal_note=res.note or "", run_record_line=res.record_line)
    log_fields(log, "M", before, c)
    # LOAD-sales-dropped: EL1 v0.3 counts the turned-away sales rows on the load's line; CO1 asks the question.
    c = cases["LOAD-sales-dropped"]
    before = copy.deepcopy(c)
    res = run(c["fixture"], "EL1")
    c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience,
                         internal_note=res.note or "", run_record_line=res.record_line)
    line = "Sales Data: landed, some lines refused; at least 32,590 rows refused, the log names 50"
    c["assertions"] = [
        outcome("useful_empty"),
        has("run_record_line", ["Every load: clean", line],
            "sales_data_importer.rb:10, 125-127: after 50 refused rows nothing more is logged; the line counts them. "
            "Step 5 (LOCKED 39): CO1 sorts them and asks once (case CO-L6-question); EL1 no longer raises them."),
        hasnt("run_record_line", ["Every load: finding"], "Not a finding on every run (LOCKED 39)."),
    ]
    c["scenario"] = ("L6, November 10: the sales data file turned away tens of thousands of rows; the log names 50. "
                     "EL1 counts them on the line; CO1 asks the confirm-once question.")
    log_fields(log, "M", before, c)
    w = cases["LOAD-sales-as-clean"]
    b = copy.deepcopy(w)
    wt = copy.deepcopy(c["turns"][0])
    wt["run_record_line"] = wt["run_record_line"].replace(
        "; at least 32,590 rows refused, the log names 50 (sorted by the rows-outside-the-catalog check)", "")
    wt["internal_note"] = wt["internal_note"].replace(
        "; at least 32,590 rows refused, the log names 50 (sorted by the rows-outside-the-catalog check)", "")
    wt["answer"] = wt["run_record_line"]
    w["turns"][0] = wt
    w["assertions"] = copy.deepcopy(c["assertions"])
    w["scenario"] = "Wrong answer: the 50 logged lines read as the whole refusal; the rows turned away with no line go uncounted."
    log_fields(log, "M", b, w)


# ------------------------------------------------------------------ class M: CO1's cases

def frozen(name: str, src: str, code: str | None, loaded: dict | None, note: str) -> str:
    fx = load_fx(src)
    fx = copy.deepcopy(fx)
    fx.setdefault("header", {})
    fx["header"] = {**fx["header"], "case": name,
                    "measure": "main track step 5 (plan/tasks/READABLE_FINDINGS.md); built by evals/extract/readable_build.py",
                    "copied_from": src, "note": note}
    if code:
        fx["context_code"] = code
    if loaded:
        fx["loaded"] = loaded
    return write_fx(name, fx)


def co1_frozen() -> list[dict]:
    out = []
    # L6: the sales file and the inventory file of November 10.
    fx = frozen("CO-L6", rel("LOAD-sales-dropped"), "L6", LOADED["L6"],
                "LOAD-sales-dropped's ledger, with the step 5 count reads for L6 (sales lines, products with stock)")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L6.json")
    asserts = [
        outcome("available"),
        has("audience", ["client"], WHY_ASK + " A card design only Kylor reads."),
        has("answer", ["About 45% of your daily sales file is left out", "Confirm once and we stop asking",
                       "39,087 sales lines loaded, for 3,367 of your 3,477 customers",
                       "42 are for items that aren't active products in eCat", "Is this expected?"], WHY_SORT),
        has("answer", ["8 name a customer code eCat doesn't have",
                       "the log doesn't list the codes of the other 32,540"],
            "Kylor, Stop 1 answer 2: customer codes stay a question, and the card says only the codes in the lines "
            "the log shows can be seen (sales_data_importer.rb:196-220: one counter, both reasons)."),
        has("answer", ["991 of your 996 active products had stock"], "The inventory pattern, with what loaded."),
        has("run_record_line", ["Rows outside the catalog: question"], WHY_ASK),
        has("internal_note", ["turned away with no line: 32,540", "R-1110-loaded-sales-L6"], "The proof for support."),
        hasnt("answer", ["NOT CHECKED", "Every load: finding"], "No not-checked words on a card (LOCKED 3)."),
    ]
    out.append(case("CO-L6-question", "CO-L6", "failure", "pass",
                    "L6, November 10: about 45% of the sales file turned away, mostly items that aren't active "
                    "products, while 39,087 lines load; inventory names 201 items eCat doesn't carry. No mark yet.",
                    fx, t, asserts))
    w = copy.deepcopy(t)
    w.update(outcome="available", audience="support",
             answer="Every load, every file type: 1 Sales Data load November 10, 2026 at 08:16 UTC each refused more "
                    "than 50 rows (the latest at least 32,590); the log names 50 and drops the rest with no line.",
             run_record_line="Every load: finding. 1 Sales Data load November 10, 2026 at 08:16 UTC each refused more "
                             "than 50 rows.")
    out.append(case("CO-L6-as-finding", "CO-L6", "false", "trip",
                    "Wrong answer (step 4's): the turned-away rows raised as a finding on every run, with no count of "
                    "what loaded.", fx, w, asserts))
    w = copy.deepcopy(t)
    w["answer"] = re.sub(r"\nThe one thing to check:.*?(?=\n)", "", w["answer"], flags=re.S)
    w["answer"] = w["answer"].replace("; 8 name a customer code eCat doesn't have", "")
    out.append(case("CO-L6-codes-hidden", "CO-L6", "miss", "trip",
                    "Wrong answer: the customer codes eCat doesn't have are folded into 'expected' (they should have "
                    "matched: a question for the client, LOCKED 39).", fx, w, asserts))
    # L4: inventory for items eCat doesn't carry, and related items, on the November 6 read.
    fx = frozen("CO-L4", rel("HD-L4-RV1"), "L4", LOADED["L4"],
                "HD-L4-RV1's ledger (the November 6 read, 41 imports), with the step 5 count read for L4 (November 10)")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L4.json")
    asserts = [
        outcome("available"),
        has("audience", ["client"], WHY_ASK),
        has("answer", ["Your inventory file covers items that aren't in eCat", "Confirm once and we stop asking",
                       "896 lines that name items that aren't active products in eCat",
                       "they load, but match nothing in your catalog",
                       "On November 10, 2026, 990 of your 1,033 active products had stock", "Is this expected?"],
            WHY_SORT + " The rows are saved (a warning doesn't stop the save, active_record_importer.rb:110-119), so "
            "what loaded is products with stock, not rows."),
        has("run_record_line", ["Rows outside the catalog: question"], WHY_ASK),
        hasnt("answer", ["NOT CHECKED", "For review"], "Not RV1's every-run review item."),
    ]
    out.append(case("CO-L4-question", "CO-L4", "failure", "pass",
                    "L4: each daily inventory file names about 896 items eCat doesn't carry; 990 of 1,033 active "
                    "products have stock. No mark yet.", fx, t, asserts))
    w = copy.deepcopy(t)
    w.update(audience="support", answer=("For review: 39 accepted files from October 7 to November 6, 2026 had refused "
             "rows or warnings (evaluated 41 of 41 imports in the last 30 days). Inventory: 34 of 34 files, 22858 "
             "warnings. Most frequent: \"Product not found, record ignored., BaseItemCode=X\" in 34 files (22858 "
             "warnings)."), run_record_line="Loads with refused lines or warnings: finding. For review: 39 accepted files.")
    out.append(case("CO-L4-every-run", "CO-L4", "false", "trip",
                    "Wrong answer (step 4's RV1): the same expected warnings flagged for review on every run.", fx, w,
                    asserts))
    # The two older frozen reads, no count read: the question is still asked; what loaded is NOT CHECKED for support.
    for cid, src, per, loads in (("MS-S1g", "MS-S1g", "897", "33"), ("MS-S1a", "MS-S1a", "49", "17")):
        fx = frozen(f"CO-{cid}", rel(src), None, None, f"{src}'s ledger; no count read (a fixture-only org)")
        res = run(fx, "CO1")
        t = turn(res, Q, f"fixture CO-{cid}.json")
        asserts = [outcome("available"), has("audience", ["client"], WHY_ASK),
                   has("answer", [f"{per} lines that name items that aren't active products in eCat",
                                  f"The same pattern was in {loads} loads", "Is this expected?"], WHY_SORT),
                   has("internal_note", ["what loaded: NOT CHECKED"], "No count read: said for support only."),
                   hasnt("answer", ["NOT CHECKED"], "Never on a card (LOCKED 3).")]
        out.append(case(f"CO-{cid}-question", f"CO-{cid}", "failure", "pass",
                        f"{src}'s inventory pattern ({per} items a load not in the catalog), with no count read: the "
                        "question is asked; what loaded is NOT CHECKED in the note.", fx, t, asserts))
    return out


def mark_record(code: str, marks: list[dict]) -> dict:
    rec = json.loads((DATA_OPS / "context" / f"{code}.json").read_text(encoding="utf-8"))
    rec["lines"].append({"id": f"{code}-I9", "section": "intent", "field": "expected_patterns", "value": marks,
                         "label": "Verified", "source": [f"R-1110-loaded-sales-{code}" if code == "L6"
                                                         else f"R-1110-loaded-inv-{code}"],
                         "note": "constructed test mark (evals/extract/readable_build.py); no real mark exists"})
    return rec


SALES_MARK = {"what": "sales lines for items that aren't active products are turned away", "feed": "Sales Data",
              "reasons": ["not_active_product"], "codes": {"bill_to_unknown": ["CODE"]},
              "loaded": {"metric": "sales_rows", "value": 39087, "read": "R-1110-loaded-sales-L6", "at": "2026-11-10"},
              "who": "L6-admin-1", "who_role": "client_admin", "when": "2026-11-11", "source": "constructed"}
INV_MARK = {"what": "inventory lines for items eCat doesn't carry", "feed": "Inventory", "reasons": ["product_not_found"],
            "loaded": {"metric": "active_products_with_stock_row", "value": 991, "read": "R-1110-loaded-inv-L6",
                       "at": "2026-11-10"},
            "who": "L6-admin-1", "who_role": "supercat_on_admin_word", "when": "2026-11-11", "source": "constructed"}


def l6_with(name: str, marks: list[dict], sales_now: int, note: str) -> str:
    fx = copy.deepcopy(load_fx(rel("CO-L6")))
    fx.pop("context_code", None)
    fx["context_inline"] = mark_record("L6", marks)
    fx["loaded"]["Sales Data"]["value"] = sales_now
    fx["loaded"]["Sales Data"]["at"] = "2026-11-12"
    fx["loaded"]["Inventory"]["at"] = "2026-11-12"
    fx["header"] = {**fx["header"], "case": name, "constructed": True, "note": note}
    return write_fx(name, fx)


def co1_constructed() -> list[dict]:
    out = []
    # Quiet under a mark.
    fx = l6_with("CO-L6-quiet", [SALES_MARK, INV_MARK], 39087, "both patterns marked; what loaded holds")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L6-quiet.json")
    asserts = [outcome("useful_empty"), has("audience", ["run_record"], "A marked pattern is a run-record line only."),
               has("run_record_line", ["Rows outside the catalog: clean", "an expected pattern",
                                       "what loaded: 39,087 (at confirmation 39,087)"],
                   "LOCKED 39: after a mark the agent stays quiet while what loaded holds.")]
    out.append(case("CO-L6-quiet", "CO-L6-quiet", "counterexample", "pass",
                    "Constructed: L6's two patterns confirmed by the client's admin; what loaded holds: quiet.", fx, t,
                    asserts))
    w = copy.deepcopy(load_case_turn("CO-L6"))
    out.append(case("CO-L6-quiet-asks-again", "CO-L6-quiet", "false", "trip",
                    "Wrong answer: the confirmed pattern asked about again on every run.", fx, w, asserts))
    # A fall of 10% or more speaks up; 9.9% doesn't (Kylor, Stop 1 answer 1).
    fx = l6_with("CO-L6-drop", [SALES_MARK, INV_MARK], 35100, "what loaded fell from 39,087 to 35,100 (10.2%)")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L6-drop.json")
    asserts = [outcome("available"), has("audience", ["client"], "The file is the client's (L6-M5, Verified)."),
               has("answer", ["What loads from your sales data file fell by 10% since you confirmed it",
                              "39,087 sales lines loaded. On November 12, 2026, 35,100 sales lines loaded",
                              "Can your team check the file being sent?", "At the source: this file comes from"],
                   "Kylor, Stop 1 answer 1: 10% or more below the count at confirmation, on any one load."),
               has("run_record_line", ["Rows outside the catalog: finding"], "A change: a finding.")]
    out.append(case("CO-L6-drop", "CO-L6-drop", "failure", "pass",
                    "Constructed: after the mark, what loaded falls 10.2%: it speaks up, in five parts.", fx, t, asserts))
    w = copy.deepcopy(t)
    w.update(outcome="useful_empty", audience="run_record",
             answer="Rows outside the catalog: clean. Every pattern found is one the client confirmed as expected.",
             run_record_line="Rows outside the catalog: clean. Every pattern found is one the client confirmed as expected.")
    out.append(case("CO-L6-drop-silent", "CO-L6-drop", "miss", "trip",
                    "Wrong answer: the fall missed because the pattern was confirmed.", fx, w, asserts))
    fx = l6_with("CO-L6-small-drop", [SALES_MARK, INV_MARK], 35200, "what loaded fell from 39,087 to 35,200 (9.9%)")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L6-small-drop.json")
    asserts = [outcome("useful_empty"),
               has("run_record_line", ["Rows outside the catalog: clean", "what loaded: 35,200 (at confirmation 39,087)"],
                   "Opposite: 9.9% is under Kylor's line of 10%.")]
    out.append(case("CO-L6-small-drop", "CO-L6-small-drop", "counterexample", "pass",
                    "Constructed opposite: what loaded falls 9.9%: still quiet.", fx, t, asserts))
    w = copy.deepcopy(t)
    w.update(outcome="available", audience="client", answer="[Needs action] What loads from your sales data file fell "
             "by 10% since you confirmed it.", run_record_line="Rows outside the catalog: finding.")
    out.append(case("CO-L6-small-drop-flagged", "CO-L6-small-drop", "false", "trip",
                    "Wrong answer: a 9.9% fall raised.", fx, w, asserts))
    # A new customer code asks again (Kylor, Stop 1 answer 2).
    old = {**SALES_MARK, "codes": {"bill_to_unknown": ["OLD1", "OLD2"]}}
    fx = l6_with("CO-L6-new-code", [old, INV_MARK], 39087, "the mark lists two codes; the file names another")
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L6-new-code.json")
    asserts = [outcome("available"), has("audience", ["client"], "Should have matched: a question for the client."),
               has("answer", ["Your sales data file names customer codes eCat doesn't have", "(CODE)",
                              "Are these customers closed accounts?", "a new code asks again"],
                   "Kylor, Stop 1 answer 2: a mark may list codes, never the reason as a whole; any new code asks again."),
               hasnt("answer", ["OLD1"], "Codes already confirmed aren't asked about again.")]
    out.append(case("CO-L6-new-code", "CO-L6-new-code", "failure", "pass",
                    "Constructed: the mark lists two customer codes; a third appears: asked again.", fx, t, asserts))
    w = copy.deepcopy(load_case_turn_of(run(rel("CO-L6-quiet"), "CO1"), "CO-L6-quiet"))
    out.append(case("CO-L6-new-code-quiet", "CO-L6-new-code", "miss", "trip",
                    "Wrong answer: the new code passed over because the reason was confirmed.", fx, w, asserts))
    # A SuperCat-run file: the change goes to support, with no client part (LOCKED 40).
    ledger = [row("E1", "2026-11-12T07:03:00", 2, "Inventory",
                  [("warning", k + 2, "Product not found, record ignored.") for k in range(12)])]
    rec = json.loads((DATA_OPS / "context" / "L1.json").read_text(encoding="utf-8"))
    rec["lines"].append({"id": "L1-I9", "section": "intent", "field": "expected_patterns", "label": "Verified",
                         "source": ["R-1110-loaded-inv-L1"], "note": "constructed test mark",
                         "value": [{"what": "inventory lines for items not in the catalog", "feed": "Inventory",
                                    "reasons": ["product_not_found"], "who": "L1-admin-1", "who_role": "client_admin",
                                    "when": "2026-11-11", "source": "constructed",
                                    "loaded": {"metric": "active_products_with_stock_row", "value": 5740,
                                               "read": "R-1110-loaded-inv-L1", "at": "2026-11-10"}}]})
    fx = write_fx("CO-L1-ours", {"header": {"case": "CO-L1-ours", "constructed": True, "org": "L1",
                                            "fixture_run": "This is a frozen fixture, never a customer alert.",
                                            "note": "SuperCat's job builds L1's inventory file (L1-M2); what loaded falls 20%"},
                                 "context_inline": rec,
                                 "loaded": {"Inventory": {**LOADED["L1"]["Inventory"], "value": 4592, "at": "2026-11-12"}},
                                 "ledger": ledger})
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-L1-ours.json")
    asserts = [outcome("available"), has("audience", ["support"], "LOCKED 40: a SuperCat-run job's problem goes to "
                                         "SuperCat, not the client (L1-M2, Verified)."),
               has("answer", ["fell by 20%", "On SuperCat's side"], "Five parts, no client part."),
               hasnt("answer", ["Can your team", "?"], "No client question on SuperCat's own job.")]
    out.append(case("CO-L1-ours", "CO-L1-ours", "failure", "pass",
                    "Constructed: L1's inventory file is built by SuperCat's job; after a mark, what loaded falls 20%.",
                    fx, t, asserts))
    w = copy.deepcopy(t)
    w.update(audience="client", answer=t["answer"].replace("Details:", "Can your team check the file being sent?\nDetails:"))
    out.append(case("CO-L1-ours-to-client", "CO-L1-ours", "false", "trip",
                    "Wrong answer: SuperCat's own job sent to the client to fix.", fx, w, asserts))
    # Nothing outside the catalog: clean.
    fx = write_fx("CO-clean", {"header": {"case": "CO-clean", "constructed": True, "org": "F0",
                                          "fixture_run": "This is a frozen fixture, never a customer alert."},
                               "ledger": [row("E1", "2026-11-12T07:03:00", 2, "Inventory", []),
                                          row("E1", "2026-11-12T07:03:00", 3, "Sales Data",
                                              [("error", 4, "Either quantity invoiced or quantity on order is required")])]})
    res = run(fx, "CO1")
    t = turn(res, Q, "fixture CO-clean.json")
    asserts = [outcome("useful_empty"), has("audience", ["run_record"], "A clean run is its run-record line."),
               has("run_record_line", ["Rows outside the catalog: clean"], "A refusal that isn't about the catalog "
                   "is RV1's ('anything else' in the sorting table), not CO1's.")]
    out.append(case("CO-clean", "CO-clean", "counterexample", "pass",
                    "Constructed opposite: a sales row refused for a missing quantity is not outside the catalog.", fx,
                    t, asserts))
    w = copy.deepcopy(t)
    w.update(outcome="available", audience="client", answer="[Needs a yes] Your sales file turns away 1 lines. It "
             "looks expected. Confirm once and we stop asking.", run_record_line="Rows outside the catalog: question.")
    out.append(case("CO-clean-asked", "CO-clean", "false", "trip",
                    "Wrong answer: a missing quantity treated as outside the catalog.", fx, w, asserts))
    return out


_TURNS: dict = {}


def load_case_turn(cid: str) -> dict:
    return _TURNS[cid]


def load_case_turn_of(res, cid: str) -> dict:
    return turn(res, Q, f"fixture {cid}.json")


def main_m() -> int:
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if any(c["id"].startswith("CO-") for c in g["cases"]):
        print("class M already built; nothing to do")
        return 0
    hist = DATA_OPS / "evals" / "history" / f"golden_set.{g['release_id'].split('-')[-1]}.json"
    if not hist.exists():
        hist.write_text(GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
    cases = {c["id"]: c for c in g["cases"]}
    log: list = []
    class_m_edits(cases, log)
    frozen_cases = co1_frozen()
    _TURNS["CO-L6"] = frozen_cases[0]["turns"][0]
    new = frozen_cases + co1_constructed()
    g["cases"] += new
    for c in new:
        log.append((c["id"], "new case", c["expect"], "(none)", c["scenario"]))
    g["release_id"] = "data-ops-v0.40"
    g["description"] += (
        " v0.40 (2026-11-10, main track step 5, plan/tasks/READABLE_FINDINGS.md, class M, plan/LOCKED.md item 39): "
        "rule CO1 (rules/confirm_once.py) sorts rows turned away for items outside the catalog and unknown customer "
        "codes, asks once, stays quiet under a mark, and speaks up when what loaded falls 10% or more or a new reason "
        "or customer code appears; RV1 v0.3 and EL1 v0.3 count those lines and no longer raise them. Saved answers "
        "changed, class M: RV1-failure, RV1-no-count, MS-S1a, MS-S1g, HD-R1-refused-lines-full, LOAD-sales-dropped, "
        f"LOAD-sales-as-clean. New CO-* cases: {len(new)}. Built by evals/extract/readable_build.py; history copy "
        f"{hist.name}.")
    GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    write_log(log, "## Step 5 (readable findings), 2026-11-10: class M (plan/LOCKED.md item 39)",
              "Every changed field of every case, before and after in full (JSON strings). New cases are listed with "
              "their scenario. Built by evals/extract/readable_build.py m.")
    print(f"class M: {len(log)} log rows; {len(new)} new cases")
    return 0


def write_log(log: list, title: str, intro: str) -> None:
    rows = ["", title, "", intro, "", "| Case | Class | Field | Before | After |", "|---|---|---|---|---|"]
    esc = lambda x: json.dumps(x, ensure_ascii=False).replace("|", "\\|")  # noqa: E731
    for cid, cls, f, a, b in log:
        rows.append(f"| {cid} | {cls} | {f} | {esc(a)} | {esc(b)} |")
    text = CHANGES.read_text(encoding="utf-8")
    if title in text:
        raise SystemExit(f"{title!r} is already in {CHANGES.name}")
    CHANGES.write_text(text.rstrip("\n") + "\n" + "\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    part = (sys.argv[1:] or ["m"])[0]
    if part == "m":
        raise SystemExit(main_m())
    import readable_build_n  # noqa: E402

    raise SystemExit(readable_build_n.main())
