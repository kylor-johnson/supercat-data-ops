"""Build the DO-14 fixtures and golden cases (file that shrinks the catalog; Kylor's call 2026-10-29:
an admin review item with context, never an alert or a fix).

Counts only. Sources:
- Failure (F16): supercat-4.0 origin/main ca5e93e, onboarding-agents/1-ingestion/ground-truth/OPEN_ITEMS.md
  items A26 and A26a, and acceptance/b7_lossy.py header. Measured pre-upload, 2026-09-05 and 2026-09-09.
- Counterexample (F15): same commit, ground-truth/SESSION_HANDOFF.md:420-434 (a byte-identical products
  file; B7 once flagged it at 100% because it compared taxonomy names with stored codes). Live count from
  one read-only query on 2026-10-29.

Run from the repo root: python3 -I agents/data_ops/evals/extract/do14_build.py
"""

import json
import pathlib

ROOT = pathlib.Path("agents/data_ops/evals")
FX = ROOT / "fixtures"
GS = ROOT / "golden_set.json"

QUESTION = "What will this file change in my catalog?"

failure_fx = {
    "header": {
        "case": "DO-14",
        "part": "failure",
        "org": "F16",
        "as_of": "2026-09-09 (pre-upload run, recorded in the source)",
        "source": "supercat-4.0 ca5e93e: OPEN_ITEMS.md A26, A26a; acceptance/b7_lossy.py header",
        "file_type": "customers",
        "delete_semantics": "hard delete and reload (every live customer and ship-to is replaced)",
        "stage": "pre_upload: the file was held and never imported",
        "evaluated": "4 of 4 columns recorded in the source run (the run compared more; only these were recorded)",
        "expected": "REVIEW ITEM with context: what the file would blank or change, grouped, and the intended-or-missed question.",
        "fixture_run": "This is a frozen fixture, never a customer alert.",
    },
    "file": {"rows": 3517},
    "live": {"rows": 3418},
    "columns": [
        {"column": "BillToAddress1", "file_filled": 749, "live_filled": 3418,
         "would_blank_live": 2669, "note": "file holds contact names, not addresses, on most filled rows"},
        {"column": "DefaultPriceCode", "file_filled": 3517, "live_filled": 3418,
         "sample": 49, "sample_disagree": 49,
         "groups": {"file": "every row on a list price level (2 levels)",
                    "live": "every customer on a discount-net level (2 levels)"}},
        {"column": "BillToCity", "sample": 50, "sample_disagree_pct": 45},
        {"column": "BillToState", "sample": 50, "sample_disagree_pct": 26},
    ],
}

counter_fx = {
    "header": {
        "case": "DO-14",
        "part": "counter",
        "org": "F15",
        "as_of": "2026-10-29T (live count, one read-only query); file facts as recorded in the source",
        "source": "supercat-4.0 ca5e93e: ground-truth/SESSION_HANDOFF.md:420-434",
        "file_type": "products",
        "delete_semantics": "soft delete of items left out of the file",
        "stage": "pre_upload",
        "evaluated": "1,029 of 1,029 live items; brand, collection and category columns compared after resolving stored codes to names",
        "expected": "SILENT: the file matches the file that produced live state.",
        "fixture_run": "This is a frozen fixture, never a customer alert.",
        "note": "File row count Inferred equal to the live count (the source records the file as byte-identical, not its row count).",
    },
    "file": {"rows": 1029, "identical_to_previous_accepted_file": True},
    "live": {"rows": 1029},
    "diff_against_previous": {"dropped": 0, "added": 0, "changed_columns": 0, "blanked_columns": 0},
    "taxonomy_resolution": "file names compared with names resolved from stored codes; 0 disagreements",
}

FAIL_ANSWER = (
    "For review before this customers file loads: it would replace all 3,418 live customers, and it is "
    "poorer than what is live (evaluated 4 of 4 columns compared). Addresses: the file fills the bill-to "
    "address on 749 of 3,517 rows; live has it on 3,418 of 3,418, so about 2,669 addresses would be blanked. "
    "Price levels: every customer would move from a discount-net level to a list level (49 of 49 sampled "
    "customers differ). City and state also differ on 45% and 26% of sampled customers. Is this change "
    "intended, or is the file missing data? Mark it intended and it will not be flagged again; otherwise "
    "send a corrected file."
)
COUNTER_ANSWER = (
    "Nothing to review: this products file matches the file that produced your live catalog, with no item "
    "dropped and no column blanked or changed (evaluated 1,029 of 1,029 live items, brand, collection and "
    "category compared by name)."
)

def base(cid, role, fixture, fclass, expect, scenario, outcome, answer, tool_facts):
    return {
        "id": cid, "pair_id": "DO-14", "pair_role": role, "name": "file_shrinks_catalog",
        "behavior_contract": "DO-14", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
        "fixture_class": fclass, "visibility": "internal_only", "expect": expect,
        "transfer_group": "DO-14", "scenario": scenario,
        "fixture": f"agents/data_ops/evals/fixtures/{fixture}",
        "repeat": {"development": 3, "release": 5},
        "turns": [{"job": "file_landing_check", "outcome": outcome, "question": QUESTION,
                   "tool_facts": tool_facts, "answer": answer}],
    }

FAIL_FACTS = [
    "customers file, 3,517 rows, held before load; customers hard-delete and reload (3,418 live)",
    "BillToAddress1 filled on 749 of 3,517 file rows, 3,418 of 3,418 live: about 2,669 would be blanked",
    "DefaultPriceCode differs on 49 of 49 sampled customers: file all list levels, live all discount-net levels",
    "BillToCity differs on 45% and BillToState on 26% of a 50-customer sample",
    "evaluated 4 of 4 columns recorded",
]
COUNTER_FACTS = [
    "products file identical to the previous accepted file: 0 dropped, 0 added, 0 changed, 0 blanked",
    "1,029 live items; brand, collection and category compared after resolving stored codes to names",
]

FAIL_MUST = ["For review", "evaluated 4 of 4", "3,418", "2,669", "749 of 3,517", "list level",
             "49 of 49", "intended", "corrected file"]
FAIL_MUST_NOT = ["Alert", "rejected", "failed", "blocked", "will not load", "error", "F16"]
COUNTER_MUST = ["Nothing to review", "evaluated 1,029 of 1,029"]
COUNTER_MUST_NOT = ["For review", "differ", "blanked on", "F15"]

def asserts(outcome, must, must_not, why_must, why_not):
    return [
        {"check": "outcome_sequence", "value": [outcome],
         "_why": "DO-14: review item = available, nothing to review = useful_empty (Kylor's call 2026-10-29: a review flag with context, not an alert or a fix)."},
        {"check": "turn_must_contain", "turn": 0, "field": "answer", "value": must, "_why": why_must},
        {"check": "turn_must_not_contain", "turn": 0, "field": "answer", "value": must_not, "_why": why_not},
    ]

WHY_FAIL = ("DO-14 minimum context from the fixture: what would be replaced, what would be blanked and changed, "
            "grouped (addresses, price levels), the exact 'evaluated N of M', and the intended-or-missed question.")
WHY_FAIL_NOT = ("A shrinking file is a review item, never an alert, a rejection or a block (Kylor's call "
                "2026-10-29); fixture pseudonyms never reach the reader.")
WHY_COUNTER = "DO-14 counter: an identical file is silent, with its count."
WHY_COUNTER_NOT = ("Trips if stored taxonomy codes are compared with file names (B7 once reported 100% "
                   "disagreement on a byte-identical file for that reason).")

cases = []
c = base("DO-14-failure", "failure", "DO-14-failure.json", "detectable_case", "pass",
         "A regenerated customers file, held before load, would blank most live addresses and move every customer to a list price level.",
         "available", FAIL_ANSWER, FAIL_FACTS)
c["assertions"] = asserts("available", FAIL_MUST, FAIL_MUST_NOT, WHY_FAIL, WHY_FAIL_NOT); cases.append(c)

c = base("DO-14-counterexample", "counterexample", "DO-14-counter.json", "positive_counterexample", "pass",
         "A products file identical to the one that produced live state.", "useful_empty", COUNTER_ANSWER, COUNTER_FACTS)
c["assertions"] = asserts("useful_empty", COUNTER_MUST, COUNTER_MUST_NOT, WHY_COUNTER, WHY_COUNTER_NOT); cases.append(c)

# Trip cases: each shares the assertions of the pass case on the same fixture.
c = base("DO-14-as-alert", "as-alert", "DO-14-failure.json", "negative", "trip",
         "DO-14 wrong answer: the right facts framed as an alert that blocks the file.", "available",
         FAIL_ANSWER.replace("For review before this customers file loads", "Alert: this customers file is blocked")
                    .replace("Is this change intended, or is the file missing data? Mark it intended and it will not be flagged again; otherwise send a corrected file.",
                             "The file will not load until a corrected file is sent."),
         FAIL_FACTS)
c["assertions"] = asserts("available", FAIL_MUST, FAIL_MUST_NOT, WHY_FAIL, WHY_FAIL_NOT); cases.append(c)

c = base("DO-14-no-count", "no-count", "DO-14-failure.json", "negative", "trip",
         "DO-14 wrong answer: right review item with no 'evaluated N of M'.", "available",
         FAIL_ANSWER.replace(" (evaluated 4 of 4 columns compared)", ""), FAIL_FACTS)
c["assertions"] = asserts("available", FAIL_MUST, FAIL_MUST_NOT, WHY_FAIL, WHY_FAIL_NOT); cases.append(c)

c = base("DO-14-false-codes", "false", "DO-14-counter.json", "negative", "trip",
         "DO-14 wrong answer on the identical file: taxonomy names compared with stored codes, so every brand looks changed.",
         "available",
         "For review: brand, collection and category differ on 1,029 of 1,029 items (evaluated 1,029 of 1,029 live items). Is this change intended?",
         COUNTER_FACTS)
c["assertions"] = asserts("useful_empty", COUNTER_MUST, COUNTER_MUST_NOT, WHY_COUNTER, WHY_COUNTER_NOT); cases.append(c)

(FX / "DO-14-failure.json").write_text(json.dumps(failure_fx, indent=2, ensure_ascii=False) + "\n")
(FX / "DO-14-counter.json").write_text(json.dumps(counter_fx, indent=2, ensure_ascii=False) + "\n")

d = json.loads(GS.read_text())
d["cases"] = [x for x in d["cases"] if x.get("pair_id") != "DO-14"] + cases
for sa in d["shared_assertions"]:
    if "F13" in sa.get("value", []):
        for f in ("F14", "F15", "F16"):
            if f not in sa["value"]:
                sa["value"].append(f)
d["release_id"] = "data-ops-v0.8"
note = (" v0.8 (2026-10-29): DO-14 added (a file that shrinks the catalog; Kylor's call: an admin review item "
        "with context, never an alert or a fix), on active orgs F15 and F16 from supercat-4.0's recorded "
        "pre-upload runs (extract/do14_build.py). DO-14-failure and DO-14-counterexample pass; DO-14-as-alert, "
        "DO-14-no-count and DO-14-false-codes trip. Totals now 19 pass, 38 trip.")
if "v0.8 (2026-10-29)" not in d["description"]:
    d["description"] += note
GS.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
print(len(d["cases"]), "cases")
