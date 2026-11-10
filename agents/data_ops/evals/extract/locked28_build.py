"""LOCKED item 28 (Kylor, 2026-11-10: "sure, if that is the elite path"): the four order tests' saved expected answers
are updated to what the order check writes since the hardening, and only that:

  - BC-DO-01-L5-mixed (F48): "Everything else is fine" dropped from the card's tail (one order waits with no failure
    recorded); the count "174 of the 176 ..." stays;
  - BC-DO-01-L5-failure (F44's failed-order case), BC-DO-01-L5-mixed (F48) and MS-S4b-resend-failed-again: the
    "Not in your ERP" line added to the run-record line and the support note, where the rule writes it.

Each edit gets one assertion that pins it, so the saved answer is tested, not only stored. The line's text is taken
from the rule's own output on the same fixture (evals/rules_run/candidates/<case>.json, written by run_rules.py), so
the saved answer and the rule agree word for word. History copy first (evals/history/golden_set.<release>.json), then
release v0.33; every edit is logged before and after in evals/REGROUND_CHANGES.md, like items 17 to 22.

    python3 -I agents/data_ops/evals/extract/locked28_build.py      # from the repo root, after run_rules.py
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_OPS = HERE.parents[1]
GOLDEN = DATA_OPS / "evals" / "golden_set.json"
HISTORY = DATA_OPS / "evals" / "history"
CANDIDATES = DATA_OPS / "evals" / "rules_run" / "candidates"
LOG = DATA_OPS / "evals" / "REGROUND_CHANGES.md"
RELEASE = "data-ops-v0.33"
CLASS = "item 28"
ELSE_FINE = "Everything else is fine: "
NOT_IN = re.compile(r"Not in your ERP: .*? reached your ERP\.")
CASES = {"BC-DO-01-L5-failure": False, "BC-DO-01-L5-mixed": True, "MS-S4b-resend-failed-again": False}
WHY = "LOCKED item 28 (Kylor, 2026-11-10): the saved answer updated to what the order check writes since the hardening."


def _line(cid: str) -> str:
    turn = json.loads((CANDIDATES / f"{cid}.json").read_text(encoding="utf-8"))["turns"][0]
    m = NOT_IN.search(turn["run_record_line"])
    if not m or f"- {m.group(0)}" not in turn.get("internal_note", ""):
        raise SystemExit(f"{cid}: the rule's output has no 'Not in your ERP' line on both its run-record line and note")
    return m.group(0)


def main() -> int:
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if g["release_id"] == RELEASE:
        raise SystemExit(f"already at {RELEASE}")
    old_rel = g["release_id"]
    shutil.copy(GOLDEN, HISTORY / f"golden_set.{old_rel.replace('data-ops-', '')}.json")
    rows = []
    by_id = {c["id"]: c for c in g["cases"]}
    for cid, drop_fine in CASES.items():
        c, line = by_id[cid], _line(cid)
        turn = c["turns"][0]
        if drop_fine:
            before = next(x for x in turn["answer"].split("\n") if x.startswith(ELSE_FINE))
            turn["answer"] = turn["answer"].replace(before, before[len(ELSE_FINE):])
            rows.append((cid, "client card", before, before[len(ELSE_FINE):]))
            c["assertions"].append({"check": "turn_must_not_contain", "turn": 0, "field": "answer",
                                    "value": ["Everything else is fine"], "_why": WHY + " One order waits with no "
                                    "failure recorded, so the rest isn't called fine (hardening, mistake 3)."})
        if line in turn["run_record_line"] or line in turn["internal_note"]:
            raise SystemExit(f"{cid}: the line is already there")
        turn["run_record_line"] = f"{turn['run_record_line']} {line}"
        turn["internal_note"] = f"{turn['internal_note'].rstrip()}\n- {line}"
        rows.append((cid, "run-record line", "(no Not in your ERP line)", f"... {line}"))
        rows.append((cid, "support note", "(no Not in your ERP line)", f"- {line}"))
        for field in ("run_record_line", "internal_note"):
            c["assertions"].append({"check": "turn_must_contain", "turn": 0, "field": field, "value": [line],
                                    "_why": WHY + " Every order not in the ERP, each class with its count and dollars "
                                    "(hardening rule 2)."})
        rows.append((cid, "assertions", "(none for this)", "run-record line and support note must contain the line"
                     + ("; the card must not contain \"Everything else is fine\"" if drop_fine else "")))
    g["release_id"] = RELEASE
    g["description"] += (f" v0.33 (2026-11-10, plan/LOCKED.md item 28): the saved answers of BC-DO-01-L5-failure, "
                         "BC-DO-01-L5-mixed and MS-S4b-resend-failed-again updated to the order check's output since "
                         "the hardening (F48's \"Everything else is fine\" dropped; the \"Not in your ERP\" line added to "
                         "the run-record line and the note), each pinned by an assertion; logged in "
                         f"evals/REGROUND_CHANGES.md. History copy golden_set.{old_rel.replace('data-ops-', '')}.json.")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")  # the set's own format
    log = LOG.read_text(encoding="utf-8").rstrip("\n")
    log += (f"\n\n## LOCKED item 28 ({old_rel.replace('data-ops-', '')} to {RELEASE.replace('data-ops-', '')}, "
            "2026-11-10)\n\n"
            "Kylor's yes (\"sure, if that is the elite path\"): the four order tests' saved expected answers updated to "
            "what the order check writes since the hardening. Class \"item 28\" (approved in `plan/LOCKED.md` item 28, "
            "outside item 9's letters). Generated by `evals/extract/locked28_build.py` from the rule's own output on "
            f"each case's fixture; before is `evals/history/golden_set.{old_rel.replace('data-ops-', '')}.json`. No "
            "other edit was made; every wrong answer still trips on its own assertions.\n\n"
            f"Counts: {CLASS} {len(rows)} ({sum(1 for r in rows if r[1] != 'assertions')} answer edits, "
            f"{sum(1 for r in rows if r[1] == 'assertions')} assertion rows)\n\n"
            "| Case | Class | Where | Before | After |\n|---|---|---|---|---|\n")
    log += "\n".join(f"| {cid} | {CLASS} | {where} | {b.replace('|', '/')} | {a.replace('|', '/')} |"
                     for cid, where, b, a in rows) + "\n"
    LOG.write_text(log, encoding="utf-8")
    print(f"{len(rows)} rows logged; release {RELEASE}; history copy golden_set.{old_rel.replace('data-ops-', '')}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
