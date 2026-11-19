"""Kylor's eight as drafts (plan/tasks/IMPORT_ACCOUNT.md, "The eight new clients, as drafts", Builder B, and the
orchestrator's rulings on Builder A's stop): one golden case per new behaviour, on the eight's frozen, scrubbed inputs.
Edit class 49, like the build scripts before it.

The new behaviours, one case each: a weekday-only file never counts a weekend as a miss (ruling 3, L10); a file that
comes in many times a day is judged per day (ruling 4, L7); a file that comes in always gets a line, even for a product
the client's plans don't name (ruling 1, L9); a draft page opens with "Draft, facts not checked" and a situation with no
pattern is one placeholder row (rulings 6 and 9, L7's waiting orders and quotes); no amount on a multi-currency client's
page (L12). No case changes and none is taken out; the six's answers are rerun and must not move.

Rerun-safe: it starts from the golden set as committed at BASE (v0.60) and REGROUND_CHANGES.md as committed at BASE.

    python3 -I agents/data_ops/evals/extract/import_account_drafts_build.py      # from the repo root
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

BASE = "1fd5e6ec1"
HIST = D / "evals" / "history" / "golden_set.v0.60.json"
GOLDEN = D / "evals" / "golden_set.json"
CHANGES = D / "evals" / "REGROUND_CHANGES.md"
FIXTURES = D / "evals" / "fixtures"
QUESTION = "Did every file come in, and did every order go out, for this client?"

# id -> (client, scenario, must contain, must not contain)
NEW = {
    "IA-D-weekdays": ("L10", "A file sent on weekdays only never counts a Saturday or a Sunday as a miss: it is judged on "
                      "its last seven weekdays (the orchestrator's rulings on Builder A's stop, 3).",
                      ["Coming in: Inventory [Up to date]: Automated, twice a day on weekdays; it came in on 7 of the "
                       "last 7 weekdays, the last on November 19."],
                      ["Coming in: Inventory [Needs attention]"]),
    "IA-D-per-day": ("L7", "A file that comes in many times a day is judged per day: any good update that day means the "
                     "day's file arrived; it is not a nightly file (the rulings on Builder A's stop, 4).",
                     ["Coming in: Inventory [Up to date]: Automated, through the day; it came in on 7 of the last 7 "
                      "days, the last on November 19."],
                     ["Coming in: Inventory [Up to date]: Automated, nightly"]),
    "IA-D-loads-get-a-line": ("L9", "A file that comes in always gets a line, named by what it does, even when the "
                              "client's plans don't name its product; the plan is a support line (the rulings on "
                              "Builder A's stop, 1).",
                              ["Coming in: Order history [Up to date]: Manual import; last updated November 18.",
                               "support: Order history and Invoice history: eCat Online's Sales Portal pages show them"],
                              ["aren't listed here"]),
    "IA-D-draft-placeholder": ("L7", "A draft page says so at the top, and a situation with no pattern is one "
                               "placeholder row, never a free sentence: L7's waiting orders and quotes, most stopped by "
                               "eCat's own rule before sending (the rulings on Builder A's stop, 6 and 9).",
                               ["Draft, facts not checked\n",
                                "  attention: Not written yet: orders and quotes eCat didn't send to Exporter X3."],
                               ["Exporter X3 answered \"Customer number is blank"]),
    "IA-D-multi-currency": ("L12", "A client that keeps more than one currency gets no amount on its page: no dollar "
                            "figure for it is one number (its context record's currency line).",
                            ["Draft, facts not checked\n"], ["$"]),
}


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def main() -> int:
    old = git_show("evals/golden_set.json")
    assert json.loads(old)["release_id"] == "data-ops-v0.60"
    HIST.write_text(old, encoding="utf-8")
    g = json.loads(old)
    g["release_id"] = "data-ops-v0.61"
    template = next(c for c in g["cases"] if c["id"] == "IA-52-rhythm")
    rows, stops = [], []
    for c in g["cases"]:  # the six's answers must not move
        if c["id"].startswith("IA-") and c["expect"] == "pass" and run_case(c).answer != c["turns"][0]["answer"]:
            stops.append(f"{c['id']}: the answer moved")
    for cid, (code, scenario, must, must_not) in NEW.items():
        fx = FIXTURES / f"{cid}.json"
        fx.write_text(json.dumps({"account_inputs": f"agents/data_ops/evals/fixtures/import_account/{code}.json",
                                  "record": code}, indent=1) + "\n", encoding="utf-8")
        c = json.loads(json.dumps(template))
        c.update(id=cid, pair_id=cid, name=cid.lower().replace("-", "_"), transfer_group=cid, scenario=scenario,
                 fixture=f"agents/data_ops/evals/fixtures/{cid}.json")
        for a in c["assertions"]:
            if a["check"] == "turn_must_contain" and a.get("field") == "answer":
                a["value"], a["_why"] = must, scenario
            if a["check"] == "turn_must_not_contain" and a.get("field") == "answer":
                a["value"], a["_why"] = must_not, scenario
        res = run_case(c)
        c["turns"][0].update(answer=res.answer, outcome=res.outcome, run_record_line=res.record_line,
                             question=QUESTION, tool_facts=[f"fixture {cid}.json"])
        c["assertions"][0]["value"] = [res.outcome]
        stops += [f"{cid}: missing {v!r}" for v in must if v not in res.answer]
        stops += [f"{cid}: still says {v!r}" for v in must_not if v in res.answer]
        g["cases"].append(c)
        rows.append(f"| {cid} | added (drafts) | turn_must_contain / turn_must_not_contain answer | (no case) | "
                    f"{json.dumps(must, ensure_ascii=False)} / {json.dumps(must_not, ensure_ascii=False)} |")
    if stops:
        print("\n".join(stops))
        return 1
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    intro = ("Class 49, Kylor's eight as drafts (2026-11-19; plan/tasks/IMPORT_ACCOUNT.md, \"The eight new clients, as "
             "drafts\", Builder B, and the orchestrator's rulings on Builder A's stop): one case per new behaviour, on "
             "the eight's frozen inputs. Golden set v0.61 (history copy `evals/history/golden_set.v0.60.json`), written "
             "by `evals/extract/import_account_drafts_build.py`. Five cases added; none changed or taken out; the six's "
             "answers rerun unchanged. Before and after:")
    table = ["", intro, "", "| Case | Change | Field | Before | After |", "|---|---|---|---|---|"] + rows
    CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md").rstrip("\n") + "\n" + "\n".join(table) + "\n",
                       encoding="utf-8")
    print(f"golden set {g['release_id']}: {len(g['cases'])} cases; {len(NEW)} added; {len(rows)} log rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
