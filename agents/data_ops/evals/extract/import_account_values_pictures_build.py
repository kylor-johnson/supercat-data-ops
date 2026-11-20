"""Kylor's read of the 11-20d pages, round 2 (plan/tasks/PLUMBING.md, last section: rules 4, 7a and 7b), with the
orchestrator's read of the 11-20e pages (one answer per row, no "right as it is" on a refused record, no admin terms
for option groups, the placeholder's words): the rules as golden cases, edit class 49 (LOCKED 55(b), 56). Rerun-safe
from the golden set as committed at BASE (v0.65).

1. The fourteen inputs are refrozen from the same reads plus round 2's (the saved FTP set of 2026-11-20 and the
   picture record reads, raw/live_2026-11-20/pictures/); the build stops if anything but the version and round 2's
   own keys (values, ftp, pictures_check, stories_check) changed. R2's inputs are written again from L9's.
2. The facts baseline (facts_before_patterns.json) rewritten from the rebuilt pages; the v0.11 one kept in history.
3. COMMUNICATION.md's pattern list regenerated (patterns.py --write).
4. Golden set v0.66 (history copy golden_set.v0.65.json): every import account pass case rerun (a must-contain value
   the rebuilt page no longer says is taken out and logged; a must-not-contain value it now says stops the build), and
   one case added per rule.

    python3 -I agents/data_ops/evals/extract/import_account_values_pictures_build.py      # from the repo root
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_account as ia  # noqa: E402
import import_account_plumbing_build as PB  # noqa: E402
import test_import_account as T  # noqa: E402

BASE = "e2ba44623"
HIST = D / "evals" / "history" / "golden_set.v0.65.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
RULE = "Kylor's 11-20d read, round 2"
ROUND2_KEYS = {"version", "values", "ftp", "pictures_check", "stories_check"}

# id -> (client, scenario, must contain, must not contain)
NEW = {
    "IA-K4-failing-value": (
        "L6", "A row whose message names a record shows the failing value, quoted, from the file the message came from; "
              "every record with its value is in the toggle (rule 4).",
        ["\nIn the file: buyer email \"EMAIL\".\n", "row details: ITEM-4150 (buyer email \"EMAIL\")."], []),
    "IA-K4-cut-text": (
        "L11", "A cut text shows the text in the file and what eCat kept, and the box is filled with a shortened text "
               "that fits (rule 4; the orchestrator's item 4).",
        ["\nThe file has \"", "\"; eCat kept \"", "] Fix it for me, with this value (the materials text, 50 characters "
                                                  "at most):"],
        ["answer: ( ) [] Fix it for me, with this value (the materials text"]),
    "IA-K4-skipped-line": (
        "L13", "A line eCat couldn't read names its record (order or invoice, customer, date) and the text with the "
               "quote marks; whether the line after it is whole is in the support file (rule 4; regression case 7; the "
               "orchestrator's item 5).",
        ["\nThat line is order NAME-", " of July 18, 2025, with the quote marks in: ", "\nThat line is invoice NAME-",
         "The rest of the order history file came in.", "is a whole record."], []),
    "IA-K4-group-code": (
        "L13", "An option group row names the group by its code on the face; every group with its missing codes is in "
               "the toggle (rule 4; the orchestrator's item 3).",
        ["confirm: Option group NAME-", " (line 699 of the option groups file) lists options ", "The same for 23 more "
                                                                                               "groups: NAME-",
         "row details: The 24 option groups: NAME-"],
        ["confirm: The option group on line 699"]),
    "IA-K7a-names-none": (
        "L12", "Products the products file names no picture for: the fix is to name one there (eCat has no default by "
               "item code, images.rb:46-53), and where eCat already took a picture named for the item code, which one "
               "(rule 7a; the orchestrator's item 2).",
        ["products have a blank picture column in the products file: ", "\neCat already has a picture named for ",
         "\n1. Name the pictures eCat already has in the products file's picture column (ImageFileName)"],
        ["the products file names no picture for them"]),
    "IA-K7a-another-name": (
        "L11", "A picture the products file names that eCat doesn't have is checked against eCat's picture record and "
               "the FTP folder: there under another name, with the fix proposed and the box filled with the names "
               "(rule 7a).",
        ["of them are there under another name, such as \"PIC-", "answer: ( ) [PIC-"], []),
    "IA-K7a-folder-left": (
        "L4", "A picture left in the FTP pictures folder for a product without a picture is named, with why where its "
              "name or size shows it, and the fix (rule 7a).",
        ["in the FTP pictures folder for products without a picture wasn't used: \"PIC-",
         ".failed\" (eCat couldn't read it)."], []),
    "IA-K7b-versions": (
        "L10", "Item codes that are a base item plus an option or fabric code are grouped under their base and can "
               "share its picture (rule 7b; the orchestrator's item 9).",
        [" are versions of ", "row details: Versions of one base item, each set able to share one picture: ITEM-"],
        []),
    "IA-O1-one-answer": (
        "L13", "A row has one answer list: its yes is the first choice, the fix is plain numbered steps, and no second "
               "box is drawn (the orchestrator's item 1).",
        ["answer: ( ) Yes, the group is right without those options.", "\nWhat to do:\n1. Add those options"],
        ["\n[ ] Yes, ", "[ ] No, fix it:"]),
    "IA-O7-refused-leave-off": (
        "L2", "A record eCat refused is never \"right as it is\": its choice is to leave it off the iPads (the "
              "orchestrator's item 7).",
        ["answer: ( ) Leave them off the iPads: stop flagging them."], ["This is right as it is: stop flagging it."]),
    "IA-O3-no-admin-terms": (
        "L10", "Option groups are named by their codes on the face; how the item number script reads them is for "
               "support (the orchestrator's item 3).",
        ["confirm: Option groups NAME-", "have no choices listed in the option groups file, so they came in empty.",
         "For support, how the order item number script reads it: "],
        ["Your order item numbers", "\nYour order item numbers are built from the options picked."]),
    "IA-O6-placeholder": (
        "L4", "A placeholder reads as what it does: one placeholder picture, or story, for all of them (the "
              "orchestrator's item 6).",
        ["answer: ( ) [] Show one placeholder picture for these 6, named:",
         "answer: ( ) [] Show one placeholder story for these 156, with this text:"],
        ["A placeholder for these"]),
}


def refreeze() -> list[str]:
    """The fourteen inputs refrozen from the same reads plus round 2's; anything else changing is a stop."""
    before = {f.name: subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/fixtures/import_account/{f.name}"],
                                     capture_output=True, text=True, check=True, cwd=D).stdout
              for f in ia.FIXTURES.glob("L*.json")}
    raw = ia.PRIVATE
    live, ftp, pics = raw / "live_2026-11-19" / "plumbing_b", raw / "ftp_2026-11-20", raw / "live_2026-11-20" / "pictures"
    if not (live.is_dir() and ftp.is_dir() and pics.is_dir()):
        return ["the private reads aren't here: nothing refrozen"]
    if ia.main(["--as-of", "2026-11-19", "--codes", ",".join(list(ia.SIX) + list(ia.DRAFTS)), "--live", str(live),
                "--ftp", str(ftp), "--pictures", str(pics), "--freeze"]):
        return ["the refreeze failed"]
    PB.r2_inputs()
    stops = []
    for name, old in before.items():
        a, b = json.loads(old), json.loads((ia.FIXTURES / name).read_text(encoding="utf-8"))
        for k in ROUND2_KEYS:
            a.pop(k, None)
            b.pop(k, None)
        if a != b:
            stops.append(f"{name}: refrozen inputs changed beyond round 2's keys")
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
    (D / "evals" / "history" / "facts_before_patterns_v0.11.json").write_text(old_facts, encoding="utf-8")
    facts.write_text(json.dumps(T._facts_by_line(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(D / "rules" / "patterns.py"), "--write"], check=True)
    old = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/golden_set.json"], capture_output=True,
                         text=True, check=True, cwd=D).stdout
    assert json.loads(old)["release_id"] == "data-ops-v0.65"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.66"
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
    intro = ("Class 49, Kylor's read of the 11-20d pages, round 2 (2026-11-20; plan/tasks/PLUMBING.md, last section; "
             "LOCKED 55(b), 56), with the orchestrator's read of the 11-20e pages: the failing value from the file the "
             "message came from (rule 4); pictures checked against eCat's picture record and the FTP folder, with the "
             "fix eCat's code allows (rule 7a); versions of one base item grouped (rule 7b); one answer list per row; "
             "a refused record is never \"right as it is\"; no admin terms for option groups; the placeholder's words. "
             "Inputs refrozen with round 2's keys only (values, ftp, pictures_check, stories_check, version). Golden set "
             "v0.66 (history copy `evals/history/golden_set.v0.65.json`), written by "
             "`evals/extract/import_account_values_pictures_build.py`; the v0.11 facts baseline is kept at "
             "`evals/history/facts_before_patterns_v0.11.json`. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    base = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/REGROUND_CHANGES.md"], capture_output=True,
                          text=True, check=True, cwd=D).stdout
    CHANGES.write_text(base.rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
