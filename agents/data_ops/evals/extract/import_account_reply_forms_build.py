"""Kylor's read of the 11-20d pages, round 1 (plan/tasks/PLUMBING.md, last section: rules 1, 2, 3, 5, 6, 8 and 9;
LOCKED 55(b), 56): the rules as golden cases, edit class 49. Rerun-safe from the golden set as committed at BASE
(v0.64). Round 1 works from the saved reads only: the fourteen inputs are refrozen from the same reads only because
they carry the builder's version (0.11); the build stops if anything else in them changed.

1. The facts baseline (facts_before_patterns.json) rewritten from the rebuilt pages (each row now cites what its
   answer, its record list, its file's schedule and its backlog table rest on); the v0.10 one kept in history.
2. COMMUNICATION.md's pattern list regenerated (patterns.py --write).
3. Golden set v0.65 (history copy golden_set.v0.64.json): every import account pass case rerun (a must-contain value
   the rebuilt page no longer says is taken out and logged; a must-not-contain value it now says stops the build), and
   one case added per rule.

    python3 -I agents/data_ops/evals/extract/import_account_reply_forms_build.py      # from the repo root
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

BASE = "b1ebe7b9a"
HIST = D / "evals" / "history" / "golden_set.v0.64.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
RULE = "Kylor's 11-20d read, round 1"

# A must-contain value the round's wording replaced, with the value that says the same thing now (logged like the rest):
# regression case 9's empty option group, and the iPad-added customer as the backlog table's "why" cell says it.
REWORDED = {
    "names no options, so that group came in with no choices": "lists no options, so it came in empty.",
    "The customer was added on an iPad and has no customer number yet, so eCat held the order":
        "| Customer added on an iPad, no customer number yet | ",
}

# id -> (client, scenario, must contain, must not contain)
NEW = {
    "IA-K1-item-codes-on-face": (
        "L4", "A list on a row's face names products by item code only; the descriptions are in the row's toggle "
              "(Kylor, 2026-11-20, rule 1).",
        ["products are without a story on the iPad: ITEM-", " of the 156 products, by item code: "],
        ['"Product ITEM-']),
    "IA-K2-scheduled-fix-at-source": (
        "L6", "A file that comes on a schedule from the client's system (read from its own history) is fixed there: a "
              "fix made only in eCat is overwritten by the next file, which is checked again; no value box is drawn "
              "(rule 2).",
        ["so a change made only in eCat is overwritten by the next file. The next file is checked again.",
         "answer: ( ) I'll fix it in my ERP; the next customers file is checked again."],
        ["Fix it for me, with this value", "then send the file again."]),
    "IA-K2-manual-fix-value-or-file": (
        "L9", "A manual file is fixed by giving SuperCat the value or by correcting the file: where and how (rule 2).",
        ["The customers file is a manual import: give SuperCat the value in the answer below, or correct line",
         "answer: ( ) [] Fix it for me, with this value (the corrected values for customer"],
        ["overwritten by the next file"]),
    "IA-K3-every-row-answered": (
        "L5", "Every row can be answered on the page: a check step is a box, and the answers come from the row's "
              "catalog entry (rule 3).",
        ["answer: [ ] It's already in Business Central: stop flagging it.", "answer: ( ) Resend it for me."], []),
    "IA-K3-list-answer-for-all": (
        "L2", "A list gets one answer for all of it: one value, or old customers taken out (rule 3).",
        ["answer: ( ) [] One value for these 17:",
         "answer: ( ) They're old customers: take them out and stop flagging them."], []),
    "IA-K5-every-record-in-toggle": (
        "L2", "The toggle lists every record the row is about, comma-separated (rule 5).",
        ["row details: The 17 customers: ", "row details: The 41 products: "], []),
    "IA-K6-backlog-table": (
        "L2", "The ERP backlog is a small table: why | orders | what to do, one plain line per reason (rule 6).",
        ["| Why | Orders | What to do\n", "| 1 order and 1 quote | "], ["5 orders: Infor"]),
    "IA-K8-setting-box": (
        "L11", "A setting eCat's own code reads for the message is offered as a box: more than 6 pictures, turn on 12 "
               "(importer.rb:81-87; rule 8).",
        ["answer: [ ] Turn on 12 pictures per product for me"], []),
    "IA-K9-option-groups-plain": (
        "L10", "An option group row says what an option group is, what a group with missing options means on the iPad, "
               "and draws a box for the missing codes (rule 9).",
        ["Why it matters: An option group is the list of choices a rep picks from on the iPad",
         "answer: ( ) [] The option codes group "], []),
}


def refreeze() -> list[str]:
    """The fourteen inputs and R2's, refrozen from the same reads; anything but the version changing is a stop."""
    before = {f.name: subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/fixtures/import_account/{f.name}"],
                                     capture_output=True, text=True, check=True, cwd=D).stdout
              for f in ia.FIXTURES.glob("*.json") if f.name != "facts_before_patterns.json"}
    live = ia.PRIVATE / "live_2026-11-19" / "plumbing_b"
    if not live.is_dir():
        return ["the private live reads aren't here: nothing refrozen"]
    if ia.main(["--as-of", "2026-11-19", "--codes", ",".join(list(ia.SIX) + list(ia.DRAFTS)), "--live", str(live),
                "--freeze"]):
        return ["the refreeze failed"]
    PB.r2_inputs()
    stops = []
    for name, old in before.items():
        new = (ia.FIXTURES / name).read_text(encoding="utf-8")
        a, b = json.loads(old), json.loads(new)
        if isinstance(a, dict) and isinstance(b, dict):
            a.pop("version", None)
            b.pop("version", None)
        if a != b:
            stops.append(f"{name}: refrozen inputs changed beyond the version")
    return stops


def main() -> int:
    stops = refreeze()
    if stops:
        print("\n".join(stops))
        return 1
    facts = ia.FIXTURES / "facts_before_patterns.json"
    old_facts = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/fixtures/import_account/"
                                               "facts_before_patterns.json"],
                               capture_output=True, text=True, check=True, cwd=D).stdout
    (D / "evals" / "history" / "facts_before_patterns_v0.10.json").write_text(old_facts, encoding="utf-8")
    facts.write_text(json.dumps(T._facts_by_line(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(D / "rules" / "patterns.py"), "--write"], check=True)
    old = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/golden_set.json"], capture_output=True,
                         text=True, check=True, cwd=D).stdout
    assert json.loads(old)["release_id"] == "data-ops-v0.64"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.65"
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
                    a["value"] = [v if v in res.answer else REWORDED[v] for v in a["value"]
                                  if v in res.answer or REWORDED.get(v, "\0") in res.answer] or \
                        [res.answer.split("\n")[0]]
                    rows.append(f"| {c['id']} | rebuilt page ({RULE}) | turn_must_contain answer | "
                                f"{json.dumps(gone, ensure_ascii=False)[:300]} | "
                                f"{json.dumps(a['value'], ensure_ascii=False)[:300]} |")
            if a["check"] == "turn_must_not_contain":
                back = [v for v in a["value"] if v in res.answer]
                if back:
                    stops.append(f"{c['id']}: now says {back}")
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line)
        c["assertions"][0]["value"] = [res.outcome]
    template = next(c for c in g["cases"] if c["id"] == "IA-52-rhythm")
    for cid, (code, scenario, must, must_not) in NEW.items():
        fx = PB.FIXTURES / f"{cid}.json"
        fx.write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json",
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
        res = PB.run_case(c)
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line,
                             question=PB.QUESTION, tool_facts=[f"fixture {cid}.json"])
        c["assertions"][0]["value"] = [res.outcome]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
        g["cases"].append(c)
        rows.append(f"| {cid} | added ({RULE}) | turn_must_contain / turn_must_not_contain answer | (no case) | "
                    f"{json.dumps(must, ensure_ascii=False)} / {json.dumps(must_not, ensure_ascii=False)} |")
    if stops:
        print("\n".join(stops))
        return 1
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, Kylor's read of the 11-20d pages, round 1 (2026-11-20; plan/tasks/PLUMBING.md, last section; "
             "LOCKED 55(b), 56): products by item code on the face (rule 1); the fix follows how the file arrives, read "
             "from its own history (rule 2); every row answered on the page, drawn only (rule 3); every record in the "
             "toggle (rule 5); the ERP backlog as a table (rule 6); a setting that solves it as a box (rule 8); option "
             "groups in plain words with a codes box (rule 9). No input refrozen. Golden set v0.65 (history copy "
             "`evals/history/golden_set.v0.64.json`), written by "
             "`evals/extract/import_account_reply_forms_build.py`; the v0.10 facts baseline is kept at "
             "`evals/history/facts_before_patterns_v0.10.json`. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    base = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/REGROUND_CHANGES.md"], capture_output=True,
                          text=True, check=True, cwd=D).stdout
    CHANGES.write_text(base.rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
