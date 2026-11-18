"""The import account v0.6, round 2: the sixth verifier's eight wrong claims, its can't-check and the orchestrator's
rulings on its notes (evals/VERIFY_2026-11-17e.md; 2026-11-17), in the golden set. Edit class 49, like
import_account_v06_build.py (v0.50) and import_account_v06b_build.py (v0.51), which are those steps' history.

Each of the eight wrong claims becomes a value an answer must not contain (the sentence as it read at BASE), with the
sentence that replaces it as a value it must contain, so the old text trips. Rerun-safe: it starts from
evals/history/golden_set.v0.51.json and REGROUND_CHANGES.md as committed at BASE. Every IA right answer takes the
rule's output; every changed assertion value is logged before and after, in full; every other assertion must still
hold or the build stops; every wrong answer must still trip.

    python3 -I agents/data_ops/evals/extract/import_account_v06c_build.py      # from the repo root

History since round 3 (the seventh verifier): it wrote v0.52; import_account_v06d_build.py takes that to v0.53. Run
against today's rules it stops on the values round 3 changed.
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

BASE = "2e8778ca5"
HIST = D / "evals" / "history" / "golden_set.v0.51.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"

# case id -> {old value: new value (None: taken out), or "+": [values added]}, for must-contain unless under "not"
EDITS = {
    "IA-L1-known-missed": {"contain": {
        "Known: the nightly QuickBooks jobs stopped on November 2 until the change of November 4 went in":
            "Known: the nightly QuickBooks jobs stopped until the change of November 4 went in (an update earlier that day came before it); this file's nightly run didn't come at its hour on November 2, 3 and 4 and came back on November 6."},
        "not": {"+": ["jobs stopped on November 2"]}},
    "IA-B-nightly-hour": {"contain": {
        "Each full update since November 5 has listed 118 to 126 of them":
            "Each full update since November 5 has listed 118 to 125 of them"},
        "not": {"+": ["118 to 126"]}},
    "IA-52-attention-first": {
        "contain": {"+": ["wait for the next nightly customers update, which brings that customer into eCat with its QuickBooks id (until eCat has it, Resend fails); then put the customer's number in the order's Bill to code (Admin Console → Orders → Edit) and click Resend."]},
        "not": {"+": ["(Admin Console → Orders → Edit), then click Resend.\nTo stop it happening again", "118 to 126",
                      "jobs stopped on November 2"]}},
    "IA-D-l2-warehouse-and-extras": {
        "contain": {"+": ["Why it matters: eCat sent each one and the client's order system didn't accept it, so it isn't there unless someone entered it another way, which can't be seen from eCat."]},
        "not": {"+": ["eCat hasn't sent them", "Admin Console → Order Custom Fields"]}},
    "IA-52-two-fixes": {"contain": {
        "in Admin Console → Order Custom Fields → Warehouse": "in Admin Console → Orders → Custom Fields → Warehouse"},
        "not": {"+": ["Admin Console → Order Custom Fields"]}},
    "IA-52-confirm": {"contain": {"+": ["were sent before NetSuite went live on October 30 and aren't saved."]},
                      "not": {"+": ["during the NetSuite build"]}},
    "IA-A-who-refused": {"contain": {
        "check Business Central for it first (it may be partly there); click Resend only if it isn't there":
            "How to fix it: check Business Central for it first: if it isn't there, click Resend (Admin Console → Orders); if part of it is there, remove the partial order in Business Central first, then click Resend, or Business Central answers that the order already exists.",
        "+": ["Why it matters: eCat sent it and Business Central answered with that error; part of it may be in Business Central",
              "Why it matters: eCat started creating it in Business Central and the step failed on the blank ship-to code, so part of it may be there, but the order isn't complete.",
              "if part of the order is there, remove the partial order in Business Central; then click Resend."]},
        "not": {"+": ["eCat hasn't sent it", "click Resend only if it isn't there"]}},
    "IA-C-stale-and-thought": {
        "contain": {"+": ["the latest, on November 11, said \"-32545 more rows with invalid products\""]},
        "not": {"+": ["-31747"]}},
    "IA-52-follows-products": {"contain": {
        "7 products added or changed since the last pictures update (November 5) are without a main picture":
            "What's wrong: 7 of the 1,033 products are without a main picture: ",
        "156 products added or changed since the last product stories update (September 24) are without a story on the iPad":
            "What we see: 156 of the 1,033 products are without a story on the iPad: ",
        "+": ["support: Products: A follow-up asking the client for a US price list that includes the related item is drafted in SuperCat's build notes (July 27); whether it was sent isn't in what we read."]},
        "not": {"+": ["follow-up asked the client", "added or changed since the last"]}},
}
CHECK = {"contain": "turn_must_contain", "not": "turn_must_not_contain"}


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def assertion(c: dict, check: str) -> dict:
    return next(a for a in c["assertions"] if a["check"] == check and a.get("field") == "answer")


def main() -> int:
    if not HIST.exists():
        HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
    g = json.loads(HIST.read_text(encoding="utf-8"))
    assert g["release_id"] == "data-ops-v0.51", g["release_id"]
    g["release_id"] = "data-ops-v0.52"
    cases = {c["id"]: c for c in g["cases"]}
    rows, stops, regenerated = [], [], 0
    for cid, e in EDITS.items():
        for c in (cases[cid], cases.get(cid + "-wrong")):
            if c is None:
                continue
            if e.get("scenario") and c["expect"] == "pass":
                rows.append(f"| {cid} | round 2 | scenario | {json.dumps(c['scenario'], ensure_ascii=False)} | "
                            f"{json.dumps(e['scenario'], ensure_ascii=False)} |")
                c["scenario"] = e["scenario"]
            for kind in ("contain", "not"):
                if kind not in e:
                    continue
                a = assertion(c, CHECK[kind])
                old = list(a["value"])
                new = [e[kind].get(v, v) for v in old if v in e[kind] or True]
                missing = [v for v in e[kind] if v != "+" and v not in old]
                if missing:
                    stops.append(f"{c['id']}: no such value to change: {missing}")
                new += e[kind].get("+", [])
                a["value"] = new
                if c["expect"] == "pass":
                    rows.append(f"| {cid} | round 2 | {CHECK[kind]} answer | {json.dumps(old, ensure_ascii=False)} | "
                                f"{json.dumps(new, ensure_ascii=False)} |")
    for c in g["cases"]:
        if not c["id"].startswith("IA-"):
            continue
        t = c["turns"][0]
        if c["expect"] == "pass":
            res = run_case(c)
            if t["answer"] != res.answer:
                regenerated += 1
            t.update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line)
            stops += [f"{c['id']}: missing {v!r}" for v in assertion(c, CHECK["contain"])["value"] if v not in t["answer"]]
            stops += [f"{c['id']}: still says {v!r}" for v in assertion(c, CHECK["not"])["value"] if v in t["answer"]]
        else:
            trips = [v for v in assertion(c, CHECK["contain"])["value"] if v not in t["answer"]] + \
                    [v for v in assertion(c, CHECK["not"])["value"] if v in t["answer"]]
            if not trips:
                stops.append(f"{c['id']}: the wrong answer trips nothing")
    if stops:
        print("\n".join(stops))
        return 1
    rows.append(f"| {regenerated} IA right answers | round 2, regenerated | answer, run_record_line | the page "
                f"text at {BASE} | the page text after round 2 |")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, the import account v0.6, round 2 (2026-11-17): the sixth verifier's eight wrong claims, its "
             "can't-check and the orchestrator's rulings on its notes (`evals/VERIFY_2026-11-17e.md`). Golden set v0.52 "
             "(history copy `evals/history/golden_set.v0.51.json`), written by "
             "`evals/extract/import_account_v06c_build.py`. Each wrong claim is now a value the answer must not contain "
             "(the sentence as it read before), with its replacement a value it must contain. No case added or "
             "removed; each changed assertion value below in full (a wrong answer's assertions follow its right "
             "answer's). Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n", encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {regenerated} IA answers regenerated; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
