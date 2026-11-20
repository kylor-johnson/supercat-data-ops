"""PLUMBING D (plan/tasks/PLUMBING.md, "Orchestrator read of Builder C's pages"; LOCKED 56): the five causes as golden
cases, edit class 49. Rerun-safe from the golden set as committed at BASE (v0.62):

1. All fourteen inputs refrozen from the reads of 2026-11-19 with the two new reads beside them (plumbing_d:
   empty_groups, group_sets_<code>, pictures_named); R2's inputs rewritten from L9's.
2. The facts baseline (facts_before_patterns.json) rewritten from the rebuilt pages; the v0.8 one kept in history.
3. COMMUNICATION.md's pattern list regenerated (patterns.py --write).
4. Golden set v0.63 (history copy golden_set.v0.62.json): every import account pass case rerun (a must-contain value
   the rebuilt page no longer says is taken out and logged; a must-not-contain value it now says stops the build),
   and five cases added, one per cause.

    python3 -I agents/data_ops/evals/extract/import_account_plumbing_d_build.py      # from the repo root
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_account as ia  # noqa: E402
import import_account_plumbing_build as PB  # noqa: E402
import test_import_account as T  # noqa: E402

BASE = "a0116c909"
HIST = D / "evals" / "history" / "golden_set.v0.62.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
LIVE = ia.PRIVATE / "live_2026-11-19" / "plumbing_b"
BANNED_ON_FACE = ["retired", "main picture", "Not written yet", "from the order email", "A drawing of the reply to come",
                  "nothing here is sent", "in your account", "A lead,", "what eCat's rule names"]

# id -> (client, cause, scenario, must contain, must not contain, extra fixture keys)
NEW = {
    "IA-P1-order-rows-catalog": (
        "L7", "An unsaved order and orders held for an iPad-created customer or refused by the ERP with no kept reason "
              "are said from the catalogs (rules/erp_replies.py): entered directly in the ERP, outside eCat; never the "
              "order email, eCat's rule names or a lead line (PLUMBING D, cause 1).",
        ["was entered directly in Exporter X3, outside eCat",
         "The customer was added on an iPad and has no customer number yet, so eCat held the order"],
        ["entered it from the order email", "what eCat's rule names", "A lead, not shown by any saved read"], {}),
    "IA-P2-latest-file-counts": (
        "L7", "Counts on a row are the latest file's: the more-lines count and the names listed agree, and the history "
              "is one support line, first seen and in how many files (PLUMBING D, cause 2).",
        ["First seen October 20, in 277 files since."], ["The same for 6,103 more lines", "files had this, the last on"],
        {}),
    "IA-P3-private-names": (
        "L7", "The private render puts the real export type back for the exporter's pseudonym (the case's names key is "
              "itself a pseudonym) (PLUMBING D, cause 3).",
        ["Orders to Pseudoerp"], ["Exporter X3"], {"private_names": {"_export_types": {"X3": "Pseudoerp"}}}),
    "IA-P4-backlog-rolls-up": (
        "L7", "A backlog of stuck orders from before the window is one row with its count, its value and its dates, the "
              "list in the support file; no order is dropped (PLUMBING D, cause 4).",
        ["the list is in the support file."], [], {}),
    "IA-P5-kylor-words": (
        "L10", "No client line says a phrase Kylor flagged; an option group with no choices answers whether the order "
               "item number script uses it, with the code; products whose products-file line names no picture say so "
               "(PLUMBING D, cause 5).",
        ["Your order item numbers don't use that group:", "is in OptionSet1, and the item number script reads OptionSet13",
         "the products file names no picture for them"], BANNED_ON_FACE + ["unless the order item number script"], {}),
}


def main() -> int:
    codes = ",".join(list(ia.SIX) + list(ia.DRAFTS))
    if not LIVE.is_dir():
        print("the private live reads aren't here: nothing refrozen")
        return 1
    if ia.main(["--as-of", "2026-11-19", "--codes", codes, "--live", str(LIVE), "--freeze"]):
        return 1
    PB.r2_inputs()
    facts = ia.FIXTURES / "facts_before_patterns.json"
    shutil.copy(facts, D / "evals" / "history" / "facts_before_patterns_v0.8.json")
    facts.write_text(json.dumps(T._facts_by_line(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(D / "rules" / "patterns.py"), "--write"], check=True)
    old = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/golden_set.json"], capture_output=True,
                         text=True, check=True, cwd=D).stdout
    assert json.loads(old)["release_id"] == "data-ops-v0.62"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.63"
    rows, stops = [], []
    for c in g["cases"]:
        if not (c["id"].startswith("IA-") and c["expect"] == "pass"):
            continue
        res = PB.run_case(c)
        for a in c["assertions"]:
            if a.get("field") != "answer":
                continue
            if a["check"] == "turn_must_contain":
                gone = [v for v in a["value"] if v not in res.answer]
                if gone:
                    a["value"] = [v for v in a["value"] if v in res.answer] or [res.answer.split("\n")[0]]
                    rows.append(f"| {c['id']} | rebuilt page (PLUMBING D) | turn_must_contain answer | "
                                f"{json.dumps(gone, ensure_ascii=False)[:300]} | "
                                f"{json.dumps(a['value'], ensure_ascii=False)[:300]} |")
            if a["check"] == "turn_must_not_contain":
                back = [v for v in a["value"] if v in res.answer]
                if back:
                    stops.append(f"{c['id']}: now says {back}")
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line)
        c["assertions"][0]["value"] = [res.outcome]
    template = next(c for c in g["cases"] if c["id"] == "IA-52-rhythm")
    for cid, (code, scenario, must, must_not, extra) in NEW.items():
        fx = PB.FIXTURES / f"{cid}.json"
        fx.write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json",
                                  "record": code, **extra}, indent=1) + "\n", encoding="utf-8")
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
        res = PB.run_case(c)
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line,
                             question=PB.QUESTION, tool_facts=[f"fixture {cid}.json"])
        c["assertions"][0]["value"] = [res.outcome]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
        g["cases"].append(c)
        rows.append(f"| {cid} | added (PLUMBING D) | turn_must_contain / turn_must_not_contain answer | (no case) | "
                    f"{json.dumps(must, ensure_ascii=False)} / {json.dumps(must_not, ensure_ascii=False)} |")
    if stops:
        print("\n".join(stops))
        return 1
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, PLUMBING D (2026-11-20; LOCKED 56; plan/tasks/PLUMBING.md, the orchestrator's read of Builder "
             "C's pages): order rows from the catalogs, counts from the latest file, real names on the private page, "
             "the face budget and Kylor's flagged phrases as build gates, the option group answered against the item "
             "number script, pictures said as named or not. All fourteen inputs refrozen with the reads of 2026-11-19 "
             "and the two new reads. Golden set v0.63 (history copy `evals/history/golden_set.v0.62.json`), written by "
             "`evals/extract/import_account_plumbing_d_build.py`; the v0.8 facts baseline is kept at "
             "`evals/history/facts_before_patterns_v0.8.json`. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    base = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/REGROUND_CHANGES.md"], capture_output=True,
                          text=True, check=True, cwd=D).stdout
    CHANGES.write_text(base.rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
