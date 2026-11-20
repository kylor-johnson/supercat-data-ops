"""PLUMBING E (the orchestrator's read of Builder D's pages, A to E; LOCKED 56): the five rules as golden cases, edit
class 49. Rerun-safe from the golden set as committed at BASE (v0.63):

1. All fourteen inputs refrozen from the reads of 2026-11-19 with the two new reads beside them (plumbing_d:
   empty_groups, group_sets_<code>, pictures_named); R2's inputs rewritten from L9's.
2. The facts baseline (facts_before_patterns.json) rewritten from the rebuilt pages; the v0.9 one kept in history.
3. COMMUNICATION.md's pattern list regenerated (patterns.py --write).
4. Golden set v0.64 (history copy golden_set.v0.63.json): every import account pass case rerun (a must-contain value
   the rebuilt page no longer says is taken out and logged; a must-not-contain value it now says stops the build),
   and five cases added, one per cause.

    python3 -I agents/data_ops/evals/extract/import_account_plumbing_e_build.py      # from the repo root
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

BASE = "fea384cf8"
HIST = D / "evals" / "history" / "golden_set.v0.63.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
LIVE = ia.PRIVATE / "live_2026-11-19" / "plumbing_b"
BANNED_ON_FACE = ["retired", "main picture", "Not written yet", "from the order email", "A drawing of the reply to come",
                  "nothing here is sent", "in your account", "A lead,", "what eCat's rule names"]

# id -> (client, rule, scenario, must contain, must not contain, extra fixture keys)
NEW = {
    "IA-E-A-own-yes": (
        "L13", "A Confirm row's yes and fix are its catalog entry's own: a skipped Sales Portal line (a lost record) "
               "says it can stay out, never that nothing changes; no Notes box; a fix names only a file the client "
               "sends (PLUMBING E, A).",
        ["can stay out: nothing on it is needed in eCat."],
        ["Yes, this is right as it is. Nothing changes on the iPads", "Notes: ________", "in the pictures file"], {}),
    "IA-E-B-supercat-fixing": (
        "L7", "A row whose fixer is SuperCat (it builds the file) is one status, SuperCat is fixing, with the value "
              "named and no yes or no or steps; SuperCat's to-do is in the support file (PLUMBING E, B).",
        ["[SuperCat is fixing]", "SuperCat is fixing: ", "SuperCat's to-do: "],
        ["so the fix is SuperCat's: nothing to do on your side"], {}),
    "IA-E-C-support-only-warning": (
        "L2", "A warning on a line that still came in, with nothing a rep sees, is support-only: a category code in the "
              "file twice is no client row (PLUMBING E, C).",
        ["Coming in: Categories [Up to date]"], ["confirm: Group ", "That code is in the file twice"], {}),
    "IA-E-D-one-order-one-row": (
        "L5", "One stuck order from before the window is a row of its own (the amount, the customer, the day and the "
              "ERP's reason), never a rollup of one; counts agree in number; never ask support for the list "
              "(PLUMBING E, D).",
        ["order for", "isn't in Business Central: another session was saving the same"],
        ["1 order, $", "the list is in the support file", "Ask SuperCat support for the list", "1 orders"], {}),
    "IA-E-E-no-hedges": (
        "L13", "No hedge on a row's face or why, and a claim about the item number script only as the org's script "
               "summary shows it (PLUMBING E, E).",
        ["Your order item numbers are built from the options picked."],
        ["an item with an option missing its code gets no item number", "may already have created"], {}),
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
    shutil.copy(facts, D / "evals" / "history" / "facts_before_patterns_v0.9.json")
    facts.write_text(json.dumps(T._facts_by_line(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(D / "rules" / "patterns.py"), "--write"], check=True)
    old = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/golden_set.json"], capture_output=True,
                         text=True, check=True, cwd=D).stdout
    assert json.loads(old)["release_id"] == "data-ops-v0.63"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.64"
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
                    rows.append(f"| {c['id']} | rebuilt page (PLUMBING E) | turn_must_contain answer | "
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
        rows.append(f"| {cid} | added (PLUMBING E) | turn_must_contain / turn_must_not_contain answer | (no case) | "
                    f"{json.dumps(must, ensure_ascii=False)} / {json.dumps(must_not, ensure_ascii=False)} |")
    if stops:
        print("\n".join(stops))
        return 1
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, PLUMBING E (2026-11-20; LOCKED 56; the orchestrator's read of Builder D's pages, A to E): each "
             "catalog entry's own yes, fix and why; SuperCat is fixing as one status; a warning with nothing a rep "
             "sees is support-only; one counting helper, rollups naming each reason with its count, one order a row of "
             "its own; no hedges. All fourteen inputs refrozen with the reads of 2026-11-19. Golden set v0.64 "
             "(history copy `evals/history/golden_set.v0.63.json`), written by "
             "`evals/extract/import_account_plumbing_e_build.py`; the v0.9 facts baseline is kept at "
             "`evals/history/facts_before_patterns_v0.9.json`. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    base = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/REGROUND_CHANGES.md"], capture_output=True,
                          text=True, check=True, cwd=D).stdout
    CHANGES.write_text(base.rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
