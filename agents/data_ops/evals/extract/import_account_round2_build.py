#!/usr/bin/env python3
"""Golden set: round 2 of the import account pages (Kylor's read of the 11-25a pages, 2026-11-25; plan/tasks/PLUMBING.md,
"Round 2"). Approved class: Kylor's own notes (LOCKED 46(c)); logged in evals/REGROUND_CHANGES.md.

1. A history copy of the golden set before the change (evals/history/golden_set.before_round2_2026-11-25.json).
2. Every turn_must_contain or turn_must_not_contain string whose wording his notes replaced is set to the new wording
   (RENAMED), each new string checked present in the new page text (or absent, for a must-not).
3. Every stored IA answer is set to the new rendering, after a check that each removed line is one of the round's
   wordings (CHANGED_BY): a line any other change removed stops the build.
4. One new case per note (NEW), each pinned to a page that shows it, with its opposite as a must-not.

    python3 -I agents/data_ops/evals/extract/import_account_round2_build.py [--check]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_OPS = HERE.parent.parent
ROOT = DATA_OPS.parent.parent
sys.path.insert(0, str(DATA_OPS / "rules"))

import import_account as ia  # noqa: E402

GOLDEN = DATA_OPS / "evals" / "golden_set.json"
HISTORY = DATA_OPS / "evals" / "history" / "golden_set.before_round2_2026-11-25.json"
RELEASE = "data-ops-v0.67"

# case id -> ({old string: new string}) for its turn_must_contain / turn_must_not_contain lists; None drops the string
RENAMED = {
    "IA-R6-no-picture-named": {
        "Needs attention: Orders to Exporter X3. To confirm: Pictures and Orders to Exporter X3. SuperCat is fixing: "
        "Products and Customers. Up to date: 8 of the 12 files.": "Up to date: 8 of the 12 files."},
    "IA-D-draft-placeholder": {
        "Needs attention: Orders to Exporter X3. To confirm: Pictures and Orders to Exporter X3. SuperCat is fixing: "
        "Products and Customers. Up to date: 8 of the 12 files.": "Up to date: 8 of the 12 files."},
    "IA-P4-backlog-rolls-up": {
        "Needs attention: Orders to Exporter X3. To confirm: Pictures and Orders to Exporter X3. SuperCat is fixing: "
        "Products and Customers. Up to date: 8 of the 12 files.": "Up to date: 8 of the 12 files."},
    "IA-P1-order-rows-catalog": {
        "| Customer added on an iPad, no customer number yet | ":
            "aren't in Exporter X3: the customer was added on an iPad and has no customer number yet."},
    "IA-E-B-supercat-fixing": {
        "[SuperCat is fixing]": "Make the change in your exporter X3 ERP:",
        "SuperCat is fixing: ": "answer: ( ) Your team fixes it in your exporter X3 ERP;",
        "SuperCat's to-do: ": None},
    "IA-E-D-one-order-one-row": {
        "isn't in Business Central: Business Central was busy saving another change to the same records":
            "isn't in Business Central: Business Central was busy with another change when the order arrived and "
            "turned it away for now; sending it again should work."},
    "IA-K2-scheduled-fix-at-source": {
        "answer: ( ) I'll fix it in my ERP; the next customers file is checked again.":
            "answer: ( ) Your team fixes it in your ERP; the next customers file brings the change in and is checked "
            "again."},
    "IA-K2-manual-fix-value-or-file": {
        "answer: ( ) [] Fix it for me, with this value (the right value for customer":
            "answer: ( ) [] SuperCat corrects the customers file with this value and brings it in again (the right "
            "value for customer"},
    "IA-K3-every-row-answered": {
        "answer: [ ] It's already in Business Central: stop flagging it.":
            "answer: ( ) No change: it's already in Business Central; this page stops flagging it.",
        "answer: ( ) Resend it for me.":
            "answer: ( ) SuperCat resends it to Business Central; the Export status on the order then says whether it "
            "went."},
    "IA-K3-list-answer-for-all": {
        "answer: ( ) [] One value for these 17:":
            "answer: ( ) [attach] Your team sends SuperCat the corrected customers (the value for each)",
        "answer: ( ) They're old customers: take them out and stop flagging them.":
            "answer: ( ) Your team takes these old customers out of the customers file before its next upload; this "
            "page stops flagging them."},
    "IA-K6-backlog-table": {
        "| Why | Orders | What to do\n": "in 5 orders since June 3 aren't in Infor: Infor turned down the order",
        "| 1 order | ": "isn't in Infor: Infor turned down the order and created nothing: \"Header Create Failed - "
                       "Customer CODE Credit Hold"},
    "IA-K8-setting-box": {
        "answer: [ ] Turn on 12 pictures per product for me":
            "answer: ( ) SuperCat turns on 12 pictures per product (eCat then shows up to 12 for each item)."},
    "IA-K9-option-groups-plain": {
        "answer: ( ) [] The option codes group ": "answer: ( ) [] SuperCat lists these option codes in group "},
    "IA-K4-cut-text": {
        "] Fix it for me, with this value (the materials text, 50 characters at most):":
            "] SuperCat corrects the products file with this value and brings it in again (the materials text, 50 "
            "characters at most):",
        "answer: ( ) [] Fix it for me, with this value (the materials text":
            "answer: ( ) [] SuperCat corrects the products file with this value and brings it in again (the materials "
            "text, 50 characters at most):  ["},
    "IA-K7a-names-none": {
        "\neCat already has a picture named for ": " already have a picture in eCat, named for their item code",
        "\n1. Name the pictures eCat already has in the products file's picture column (ImageFileName)":
            "\n1. Put the names of the 10 pictures eCat already has (Details lists them) in the picture column "
            "(ImageFileName) in your ERP"},
    "IA-K7a-another-name": {
        "eCat already has a picture for 10 of them under a different name, such as \"PIC-":
            "10 are in eCat under another name, such as \"PIC-"},
    "IA-K7b-versions": {
        " are versions of ": None,
        "row details: Versions of one item, each set able to use one picture: ITEM-": None},
    "IA-52-follows-products": {
        "1. Send SuperCat the story text for them, by item number;":
            "1. Write the story for each one (Details lists them) in a spreadsheet"},
    "IA-O1-one-answer": {
        "answer: ( ) Yes, the group is right without those options.":
            "answer: ( ) No change: the group is right without those options."},
    "IA-O7-refused-leave-off": {
        "answer: ( ) Leave them off the iPads: stop flagging them.":
            "answer: ( ) No change: leave them off the iPads; this page stops flagging them.",
        "This is right as it is: stop flagging it.": "No change: this is right as it is; this page stops flagging it."},
    "IA-O6-placeholder": {
        "answer: ( ) [] Show one placeholder picture for these 6, named:":
            "answer: ( ) [attach] Your team sends SuperCat the 5 pictures",
        "answer: ( ) [] Show one placeholder story for these 156, with this text:":
            "answer: ( ) [attach] Your team sends SuperCat the story text, one per item code"},
}
# the versions case turns into its opposite: the sentence is gone (Kylor's note 17: "this makes zero sense")
MUST_NOT_ADD = {"IA-K7b-versions": [" are versions of ", "Versions of one item"],
                "IA-O6-placeholder": ["placeholder"],
                "IA-E-B-supercat-fixing": ["SuperCat is fixing"],
                "IA-K6-backlog-table": ["| Why | Orders | What to do"]}

# the lines of a stored answer this round may change: a removed line must match one of these
CHANGED_BY = re.compile("|".join([
    r"answer: ", r"SuperCat is fixing", r"Needs attention: .*Up to date", r"To confirm: .*Up to date",
    r"^\| ", r"Why it matters: ", r"What to do:", r"^\d+\. ", r"Coming in: ", r"Going out: ", r"  (?:attention|confirm|supercat): ",
    r"versions? of", r"Details", r"row details: ", r"under a different name", r"aren't in the folder or in eCat",
    r"isn't in the folder or in eCat", r"eCat already has", r"for support: ", r"The same for", r"\(line \d+ of the",
    r"Business Central was busy", r"quote", r"sender", r"pictures update", r"Admin Console", r"Order Recovery",
    r"\$[\d,]+\.\d\d", r"An option code is", r"A story is", r"In the .* file that came in on", r"came in each day until",
    r"manual import", r"Infor", r"Exporter X3", r"FTP pictures folder", r"products file", r"Skip Non-Confirmed",
    r"items on them", r"samples?", r"^\s*$", r"NEEDS ATTENTION", r"EVERYTHING ELSE", r"Up to date", r"Confirm\]",
    r"Needs attention\]", r"error email", r"picture", r"details: Manual import; last updated",
]))

NEW = [  # (id, page, scenario, must contain, must not contain)
    ("IA-R2-who-acts", "L1", "Every choice starts with who acts (SuperCat, your team, or no change); never I, me or "
     "for me (Kylor, 2026-11-25, note 1: \"me and I'll are confusing about who does what\").",
     ["answer: ( ) [] SuperCat puts this customer number QuickBooks has for it on the order and resends it:",
      "answer: ( ) Your team makes the change and clicks Resend order on the order in Admin Console."],
     ["I'll ", "for me", "myself"]),
    ("IA-R2-round-buttons-only", "L5", "One kind of control per answer list: round buttons, never a checkbox beside "
     "them (Kylor's go, 2026-11-25, change 4).",
     ["answer: ( ) No change: it's already in Business Central; this page stops flagging it."], ["answer: [ ]"]),
    ("IA-R2-fix-in-their-system", "L7", "A file SuperCat's job pulls from the client's system is fixed in that "
     "system, never \"SuperCat is fixing\" (note 16: the customers file is pulled from their ERP every night).",
     ["Make the change in your exporter X3 ERP: the customers file comes in from it each day",
      "answer: ( ) Your team fixes it in your exporter X3 ERP; the next customers file brings the change in"],
     ["SuperCat is fixing", "SuperCat's to-do"]),
    ("IA-R2-built-file-spreadsheet", "L4", "A file SuperCat builds from the client's spreadsheet is fixed in the "
     "spreadsheet, never \"upload the file again\" (Kylor's go, change 2; round 1's deferred P3).",
     ["of your products spreadsheet, and send it to SuperCat, who builds the products file from it",
      "answer: ( ) SuperCat puts the name of the picture eCat already has in your products spreadsheet"],
     ["The products file is a manual import: correct the picture column"]),
    ("IA-R2-send-a-file", "L10", "Where the fix is data the client holds, one choice sends SuperCat a file, with an "
     "attach box (note 3).",
     ["answer: ( ) [attach] Your team sends SuperCat the 238 pictures",
      "answer: ( ) [attach] Your team sends SuperCat the option codes each group should list"], []),
    ("IA-R2-pictures-by-where", "L13", "Pictures by where they are: each group its count and its own choice; the "
     "\"name it\" choice is only for the pictures eCat has (note 19).",
     ["2 are in eCat under another name", "137 aren't in the FTP pictures folder or in eCat, by that name or another.",
      "answer: ( ) Your team puts the names of the 2 pictures eCat already has"],
     ["Name the pictures eCat already has in the products file for me", "versions of"]),
    ("IA-R2-one-reason-per-row", "L2", "Orders that didn't go for different reasons get a row each, with their own "
     "answer; no table of reasons (notes 7 and 13).",
     ["in 5 orders since June 3 aren't in Infor: Infor turned down the order",
      "The $6,985.00 order for NAME-2014 from July 26 isn't in Infor:"],
     ["| Why | Orders | What to do"]),
    ("IA-R2-quotes-follow-the-setting", "L2", "Quotes are flagged only where the org sends them; the row says the "
     "setting sends them and offers turning it on (note 8; Kylor's go, change 1).",
     ["Your eCat is set to send quotes to Infor as well as orders (Skip Non-Confirmed Orders is off)",
      "answer: ( ) SuperCat turns on Skip Non-Confirmed Orders, so quotes stay in eCat"],
     ["this matters only if one should have been an order"]),
    ("IA-R2-quotes-not-sent", "L8", "Where Skip Non-Confirmed Orders is on, eCat never sends a quote and no quote "
     "row shows (note 8).", [], ["Skip Non-Confirmed Orders is off", "quotes not in"]),
    ("IA-R2-sample-orders", "L3", "A $0 order is checked against the products file before it is flagged: every "
     "item a sample, said as a sample order (note 10).",
     ["They're orders for samples.", "are marked samples in your products file"],
     ["they can be a test rather than an order"]),
    ("IA-R2-busy-detail", "L5", "Business Central's busy reply in plain words; the table it named goes to Details "
     "(note 12).",
     ["sending it again should work.", "Business Central's message named the records it was saving: "],
     ["busy saving another change to the same records ("]),
    ("IA-R2-story-in-plain-words", "L4", "\"Story\" is said in plain words where it is used (note 11).",
     ["A story is the description a rep reads on a product's page on the iPad"], ["placeholder"]),
    ("IA-R2-option-code-in-plain-words", "L10", "\"Option code\" is said in plain words, with where to find the codes "
     "(note 18).",
     ["An option code is the short code each choice has in your options file",
      "Admin Console → Products → Options shows each group with the codes it holds."], []),
    ("IA-R2-stopped-not-manual", "L9", "A file that came on a schedule until it stopped is never called a manual "
     "import, and its fix is the export that sends it (round 1's deferred P3).",
     ["came in each day until September 30", "answer: ( ) Your team starts the export in your own system that "
      "sends the invoice history file again"], ["corrects the invoice history file and uploads it again"]),
    ("IA-R2-no-line-number-at-source", "L7", "A line number is a place only in a file the client edits by hand; on a "
     "file from their system it moves to Details (round 1's deferred P9).",
     ["didn't come in: billing address2 is longer than 60 characters.",
      "row details: In the customers file that came in on November 19, it is line 3141."],
     ["  attention: Customer ITEM-5660 (line 3141"]),
]


def text_of(code: str) -> str:
    fx = {"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json", "record": code}
    return ia.evaluate(fx).answer


def main(argv: list[str]) -> int:
    check = "--check" in argv
    d = json.loads(GOLDEN.read_text(encoding="utf-8"))
    pages: dict[str, str] = {}
    bad = []
    for c in d["cases"]:
        if not c["id"].startswith("IA-") or c.get("expect") != "pass":  # a seeded wrong pair keeps its own answer
            continue
        fx = json.loads((ROOT / c["fixture"]).read_text(encoding="utf-8"))
        m = re.search(r"/import_account/(L\d+)\.json$", fx.get("account_inputs") or "")
        code = m.group(1) if m and fx.get("record") == m.group(1) else None
        if not code or fx.get("record_inline") or fx.get("private_names"):
            new_text = ia.evaluate(fx).answer
        else:
            new_text = pages.setdefault(code, text_of(code))
        old_text = c["turns"][-1]["answer"]
        removed = [x for x in old_text.split("\n") if x not in new_text.split("\n")]
        odd = [x for x in removed if not CHANGED_BY.search(x)]
        if odd:
            bad.append(f"{c['id']}: {len(odd)} removed lines no change of this round explains: {odd[:2]}")
        c["turns"][-1]["answer"] = new_text
        ren = RENAMED.get(c["id"], {})
        for a in c["assertions"]:
            if a["check"] not in ("turn_must_contain", "turn_must_not_contain"):
                continue
            vals = []
            for v in a["value"]:
                nv = ren.get(v, v) if v in ren else v
                if nv is None:
                    continue
                vals.append(nv)
            a["value"] = vals
            for v in vals:
                there = v in new_text
                if (a["check"] == "turn_must_contain") != there:
                    bad.append(f"{c['id']}: {a['check']} {v[:70]!r} doesn't hold on the new page")
        for v in MUST_NOT_ADD.get(c["id"], []):
            if v in new_text:
                bad.append(f"{c['id']}: must-not {v!r} is on the new page")
            mn = next((a for a in c["assertions"] if a["check"] == "turn_must_not_contain"), None)
            if mn is None:
                mn = {"check": "turn_must_not_contain", "field": "answer", "value": [],
                      "_why": "Kylor's read of the 11-25a pages, 2026-11-25 (round 2)."}
                c["assertions"].append(mn)
            if v not in mn["value"]:
                mn["value"].append(v)
        c["assertions"] = [a for a in c["assertions"] if a["check"] == "outcome_sequence" or a["value"]]
    template = next(c for c in d["cases"] if c["id"] == "IA-K8-setting-box")
    have = {c["id"] for c in d["cases"]}
    for cid, code, scen, must, mustnot in NEW:
        fx_path = DATA_OPS / "evals" / "fixtures" / f"{cid}.json"
        text = pages.setdefault(code, text_of(code))
        for v in must:
            if v not in text:
                bad.append(f"{cid}: must {v[:70]!r} isn't on {code}'s page")
        for v in mustnot:
            if v in text:
                bad.append(f"{cid}: must-not {v[:70]!r} is on {code}'s page")
        if cid in have:
            continue
        case = json.loads(json.dumps(template))
        case.update(id=cid, pair_id=cid, transfer_group=cid, name=cid.lower().replace("-", "_"), scenario=scen,
                    fixture=f"agents/data_ops/evals/fixtures/{cid}.json")
        case["turns"][-1]["answer"] = text
        case["turns"][-1]["tool_facts"] = [f"fixture {cid}.json"]
        look = "available" if ("NEEDS ATTENTION" in text) else "useful_empty"
        case["assertions"] = [{"check": "outcome_sequence", "value": [look],
                               "_why": "alert = a line needs attention or a yes or no; useful_empty = nothing does."}]
        if must:
            case["assertions"].append({"check": "turn_must_contain", "field": "answer", "value": must, "_why": scen})
        if mustnot:
            case["assertions"].append({"check": "turn_must_not_contain", "field": "answer", "value": mustnot,
                                       "_why": scen})
        d["cases"].append(case)
        if not check:
            fx_path.write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json",
                                           "record": code}, indent=1) + "\n", encoding="utf-8")
    for b in bad:
        print("ROUND 2 BUILD: " + b)
    if bad:
        return 1
    if check:
        print("ROUND 2 BUILD: --check, nothing written")
        return 0
    if not HISTORY.exists():
        HISTORY.write_text(GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
    d["release_id"] = RELEASE
    GOLDEN.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"ROUND 2 BUILD: {len(RENAMED)} cases' strings renamed, {sum(1 for c in d['cases'] if c['id'].startswith('IA-'))}"
          f" IA answers re-rendered, {len(NEW)} new cases; {len(d['cases'])} cases; {RELEASE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
