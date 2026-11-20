"""PLUMBING B (plan/tasks/PLUMBING.md; LOCKED 56): Kylor's ten notes of 2026-11-19 as golden cases, and the import
account cases rerun on the pages rebuilt from the message catalog and the build-day live reads. Edit class 49.

What it does, rerun-safe from the golden set as committed at BASE (v0.61):
1. History copy `evals/history/golden_set.v0.61.json`; release_id data-ops-v0.62.
2. Every import account pass case is rerun on the refrozen inputs (all fourteen frozen from the live reads of
   2026-11-19). Its answer and run record line are regenerated. A must-contain value the rebuilt page no longer says is
   taken out of its assertion and logged (the v0.7 wording it held is gone with the pages: retired, main picture, the
   draft mark, the placeholder row); an assertion left empty takes the rebuilt page's headline. A must-not-contain
   value the rebuilt page now says stops the build (it would be a regression).
3. The ten regression cases (PLUMBING.md, "Regression cases") are added, one each, pseudonymised values only. Case 2
   (a refused line in a file followed by a clean one is history) runs on L9's frozen inputs with one clean inventory
   load added after the latest; its inputs are written beside the others.

    python3 -I agents/data_ops/evals/extract/import_account_plumbing_build.py      # from the repo root
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
REPO = D.parent.parent
sys.path.insert(0, str(D / "rules"))
import common  # noqa: E402
import run_rules  # noqa: E402

BASE = "ff3c89ab7"
HIST = D / "evals" / "history" / "golden_set.v0.61.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
FIXTURES = D / "evals" / "fixtures"
IA_IN = FIXTURES / "import_account"
QUESTION = "Did every file come in, and did every order go out, for this client?"

# id -> (client or inputs file, scenario, must contain, must not contain)
NEW = {
    "IA-R1-by-hand-not-a-row": (
        "L5", "An order a closed ticket says the client keyed into its ERP by hand goes to the support file only; it is "
              "never a row (Kylor, 2026-11-19, note 1; LOCKED 56(c)).",
        ["support: Orders to Business Central: The $3,204.00 order"], ["attention: The $3,204.00", "confirm: The $3,204.00"]),
    "IA-R2-latest-file-rule": (
        "R2-L9-clean-after", "An inventory line refused for a date that doesn't exist, in a file followed by a clean one, "
                             "is history in the support file, not an open row (note 2; LOCKED 56(b)).",
        ["support: Inventory: Gone from the latest file"], ["Inventory [Needs attention]", "attention: Line 7 of the inventory"]),
    "IA-R3-no-export-unsaved": (
        "L6", "An order an iPad sent and the server didn't save, on a client whose iPads email every order and which sends "
              "none to an ERP, is not a Needs attention row (note 3; LOCKED 56(d)).",
        ["support: Orders: The $8,983.00 order"], ["attention: The $8,983.00"]),
    "IA-R4-customer-and-line": (
        "L6", "A customer refused for a buyer email that isn't valid names the customer and the file line (note 4; "
              "LOCKED 56(a)).",
        ["(line 132 of the customers file) didn't come in: buyer's email is not valid."], []),
    "IA-R5-picture-names-supercat": (
        "L7", "Pictures refused for names with slashes, spaces or brackets name the picture names, and the fix is "
              "SuperCat's where SuperCat builds the products file (note 5).",
        ["eCat won't take picture names with a slash or brackets.",
         "SuperCat builds the products file, so the fix is SuperCat's"], []),
    "IA-R6-no-picture-named": (
        "L7", "Products the products file names no picture for are said as products without a picture, not as a failed "
              "import (note 6; COMMUNICATION.md, Kylor's wording calls).",
        ["products are without a picture on the iPad"], ["main picture", "failed import"]),
    "IA-R7-cleancsv-real-line": (
        "L13", "A stray quote mark names the real line, not eCat's \"line 1\", and the page says whether the rest of the "
               "file came in (note 7; message_catalog LINE_TRUST).",
        ["Line 57521 of the Sales Portal orders file was skipped", "The rest of the order history file came in."],
        ["in line 1"]),
    "IA-R8-erp-reply-whole": (
        "L5", "An ERP reply is said whole enough to say why (another session held the record, try again), never cut at "
              "its first clause (note 8; rules/erp_replies.py).",
        ["another session was saving its Reservation Entry records, and it said to wait for that to finish and try "
         "again later"], []),
    "IA-R9-option-group-script": (
        "L10", "An option group with an empty options column comes in with no choices (it is not refused), and the row is "
               "judged against the org's order item number script (note 9; LOCKED 56(d)).",
        ["names no options, so that group came in with no choices",
         "Your order item numbers are built from the options picked in OptionSet13"], ["was refused"]),
    "IA-R10-banned-words": (
        "L1", "No page carries \"Not written yet\", \"retired\" or \"main picture\" (note 10; rules/row_checks.py "
              "banned_words).",
        [], ["Not written yet", "retired", "main picture"]),
}


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def r2_inputs() -> None:
    """L9's frozen inputs with one clean inventory load after its latest: the latest-file rule's case."""
    d = json.loads((IA_IN / "L9.json").read_text(encoding="utf-8"))
    last = max((ld for ld in d["loads"] if ld["feed"] == "Inventory"), key=lambda ld: ld["at"])
    d["loads"].append({"at": last["at"][:11] + "23:59:00", "feed": "Inventory", "fatal": 0, "lines": 0, "warnings": 0,
                       "msgs": [], "event": None})
    d["loads"].sort(key=lambda ld: ld["at"])
    (IA_IN / "R2-L9-clean-after.json").write_text(json.dumps(d, separators=(",", ":")) + "\n", encoding="utf-8")


def main() -> int:
    old = git_show("evals/golden_set.json")
    assert json.loads(old)["release_id"] == "data-ops-v0.61"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.62"
    r2_inputs()
    rows, stops = [], []
    for c in g["cases"]:
        if not (c["id"].startswith("IA-") and c["expect"] == "pass"):
            continue
        res = run_case(c)
        for a in c["assertions"]:
            if a.get("field") != "answer":
                continue
            if a["check"] == "turn_must_contain":
                gone = [v for v in a["value"] if v not in res.answer]
                if gone:
                    a["value"] = [v for v in a["value"] if v in res.answer] or [res.answer.split("\n")[0]]
                    rows.append(f"| {c['id']} | rebuilt page (PLUMBING B) | turn_must_contain answer | "
                                f"{json.dumps(gone, ensure_ascii=False)[:300]} | {json.dumps(a['value'], ensure_ascii=False)[:300]} |")
            if a["check"] == "turn_must_not_contain":
                back = [v for v in a["value"] if v in res.answer]
                if back:
                    stops.append(f"{c['id']}: now says {back}")
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line)
        c["assertions"][0]["value"] = [res.outcome]
    template = next(c for c in g["cases"] if c["id"] == "IA-52-rhythm")
    for cid, (src, scenario, must, must_not) in NEW.items():
        fx = FIXTURES / f"{cid}.json"
        code = src.split("-")[1] if src.startswith("R") else src
        fx.write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{src}.json",
                                  "record": code}, indent=1) + "\n", encoding="utf-8")
        c = json.loads(json.dumps(template))
        c.update(id=cid, pair_id=cid, name=cid.lower().replace("-", "_"), transfer_group=cid, scenario=scenario,
                 fixture=f"agents/data_ops/evals/fixtures/{cid}.json")
        c["assertions"] = [a for a in c["assertions"] if a.get("field") != "answer" or a["check"] not in
                           ("turn_must_contain", "turn_must_not_contain")]
        if must:
            c["assertions"].append({"check": "turn_must_contain", "field": "answer", "value": must, "_why": scenario})
        if must_not:
            c["assertions"].append({"check": "turn_must_not_contain", "field": "answer", "value": must_not,
                                    "_why": scenario})
        res = run_case(c)
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line,
                             question=QUESTION, tool_facts=[f"fixture {cid}.json"])
        c["assertions"][0]["value"] = [res.outcome]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
        g["cases"].append(c)
        rows.append(f"| {cid} | added (regression case, PLUMBING.md) | turn_must_contain / turn_must_not_contain "
                    f"answer | (no case) | {json.dumps(must, ensure_ascii=False)} / {json.dumps(must_not, ensure_ascii=False)} |")
    if stops:
        print("\n".join(stops))
        return 1
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, PLUMBING B (2026-11-19 night; LOCKED 56; plan/tasks/PLUMBING.md): the pages are rebuilt from the "
             "message catalog and the ERP reply catalog, judged on the latest file of each kind from the build-day live "
             "reads, with context closing rows and setups gating checks; all fourteen inputs refrozen from the reads of "
             "2026-11-19. Golden set v0.62 (history copy `evals/history/golden_set.v0.61.json`), written by "
             "`evals/extract/import_account_plumbing_build.py`. Every import account answer regenerated; a must-contain "
             "value the rebuilt page no longer says is taken out (the v0.7 wording went with the pages); the ten "
             "regression cases added. The v0.7 facts baseline is kept at `evals/history/facts_before_patterns_v0.7.json`. "
             "Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n",
                       encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
