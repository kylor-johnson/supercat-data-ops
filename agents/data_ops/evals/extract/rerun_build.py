"""The graded rerun, section 1 (plan/tasks/RERUN.md): the three fixes before any read, in the golden set.

Rerun-safe: it starts from evals/history/golden_set.v0.46.json and REGROUND_CHANGES.md as committed at the branch
point (f9ebb52ed), so running it twice gives the same files.

1. Every pass case whose rule output changed takes the new output, logged before and after, class N (the task note:
   "Edit class N where a saved answer changes"). The two output fixes:
   - CO1 v0.3: a not-checked line names a question only where the run asks one (LOCKED 42(a) made L1 quiet and L2,
     L4 support); BC-DO-15 check.yml splits its two lines by `asked` / `unasked`.
   - OT6 v0.8: the held test-order line says what releases it (the first run with no other order on the card open),
     not "once this one is answered" (bc_do_06_sent_not_stored.py: asked only when open_count == 0).
2. Assertions: the pass cases that carry the fixed lines must not carry the old ones.
3. Wrong answers: each keeps the old line and must trip.

The third fix (the X5 header write at line 394, not 350) is in context/SOURCES.json; rules/test_context.py pins it.

    python3 -I agents/data_ops/evals/extract/rerun_build.py      # from the repo root
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb  # noqa: E402
import run_rules  # noqa: E402
import common  # noqa: E402

HIST = D / "evals" / "history" / "golden_set.v0.46.json"
BASE = "f9ebb52ed"
F = ("outcome", "answer", "audience", "internal_note", "run_record_line")
OLD_CO1 = ["the client's answer to the question settles it", "a question is still asked"]
NEW_CO1 = "no question is asked about it on this run"
OLD_OT6 = "it gets its own card once this one is answered"
NEW_OT6 = "it gets its own card on the first run where no other order on this card is still open"


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


if not HIST.exists():
    HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
g = json.loads(HIST.read_text(encoding="utf-8"))
assert g["release_id"] == "data-ops-v0.46", g["release_id"]
rb.CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log: list = []


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(rb.REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


# 1. pass cases whose rule output changed
changed_ids = []
for cid, c in cases.items():
    if c["expect"] != "pass" or run_rules.rule_key(c) not in run_rules.RULES:
        continue
    res = run_case(c)
    t = c["turns"][0]
    new = {"outcome": res.outcome, "answer": res.answer, "audience": res.audience, "internal_note": res.note or "",
           "run_record_line": res.record_line}
    old_cand = json.loads(git_show(f"evals/rules_run/candidates/{cid}.json"))["turns"][0]
    changed = [f for f in F if (old_cand.get(f) or "") != (new[f] or "")]
    if not changed:
        continue
    before = copy.deepcopy(c)
    for f in changed:
        if f in t or new[f]:
            t[f] = new[f]
    # 2. the case must not carry the old line where the fix removed it
    for f in ("internal_note", "run_record_line", "answer"):
        gone = [x for x in OLD_CO1 if x in (before["turns"][0].get(f) or "") and x not in (t.get(f) or "")]
        if gone:
            c["assertions"].append(rb.hasnt(f, gone, "Rerun section 1 item 1: no output says a question is asked "
                                                     "where none is (LOCKED 42a); a held one says it is held."))
    if NEW_OT6 in (t.get("internal_note") or ""):
        c["assertions"].append(rb.hasnt("internal_note", [OLD_OT6], "Rerun section 1 item 2: the held test-order "
                                        "question is released when no other order is open, not on a reply."))
        c["assertions"].append(rb.has("internal_note", [NEW_OT6], "Rerun section 1 item 2: the note says what "
                                      "releases it (bc_do_06_sent_not_stored.py: asked only when open_count == 0)."))
    rb.log_fields(log, "N", before, c)
    changed_ids.append(cid)

# 3. wrong answers: each keeps the old line and must trip
new = []


def wrong(src_id: str, wid: str, field: str, old: str, new_text: str, scenario: str) -> None:
    src = cases[src_id]
    t = copy.deepcopy(src["turns"][0])
    assert new_text in t[field], (src_id, field)
    t[field] = t[field].replace(new_text, old)
    w = copy.deepcopy(src)
    w.update({"id": wid, "name": wid.lower().replace("-", "_"), "pair_id": src.get("pair_id") or src_id,
              "pair_role": "false", "expect": "trip", "fixture_class": "negative", "rule_pair": None,
              "scenario": scenario, "turns": [t]})
    w["assertions"] = [a for a in src["assertions"] if a.get("field") == field and a["check"] == "turn_must_not_contain"
                       and any(v in old for v in a["value"])]
    assert w["assertions"], wid
    new.append(w)


q1 = next(cid for cid in ("CO-L1-quiet",) if cid in changed_ids)
wrong(q1, "CO-L1-quiet-old-question-line", "run_record_line",
      "NOT CHECKED; the client's answer to the question settles it",
      "NOT CHECKED; no question is asked about it on this run",
      "Wrong answer: L1's quiet run-record line still says the client's answer to a question settles it, where LOCKED "
      "42(a) asks none.")
q2 = "CO-L2-support"
wrong(q2, "CO-L2-support-old-question-line", "internal_note",
      "NOT CHECKED; a question is still asked, a marked pattern's fall is NOT CHECKED",
      "NOT CHECKED; a marked pattern's fall is NOT CHECKED",
      "Wrong answer: L2's support note still says a question is still asked, where LOCKED 42(a) asks none.")
wrong("BC-DO-06-partly-restorable", "BC-DO-06-held-on-reply", "internal_note", OLD_OT6, NEW_OT6,
      "Wrong answer: the held test-order note says it is asked once this card is answered; the check asks it only "
      "when no other order is open.")

g["cases"] += new
for c in new:
    log.append((c["id"], "new case", "expect", "(none)", c["expect"] + ": " + c["scenario"]))
g["release_id"] = "data-ops-v0.47"
g["description"] += (" v0.47 (the graded rerun's section 1, plan/tasks/RERUN.md): no output says a question is asked "
                     "where none is (CO1 v0.3); the held test-order note says what releases it (OT6 v0.8); class N, "
                     "logged. History copy golden_set.v0.46.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## The graded rerun, section 1, 2026-11-11",
             "plan/tasks/RERUN.md section 1, items 1 and 2 (item 3 is a source line, context/SOURCES.json). Class N "
             "(the task note: \"Edit class N where a saved answer changes\"). Built by evals/extract/rerun_build.py.")
print(len(changed_ids), "cases changed:", ", ".join(changed_ids))
print(len(log), "log rows;", len(new), "new cases")
