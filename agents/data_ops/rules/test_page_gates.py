"""The page gates of PLUMBING D (plan/tasks/PLUMBING.md, the orchestrator's read of Builder C's pages), each a build
failure, run on the fourteen frozen, scrubbed inputs (fixture evidence, not real-output validation):

- the face budget: each client's headline plus what its rows show unfolded is at most patterns.FACE_WORDS words
  (rules/test_face_budget.py);
- Kylor's words: no client page says any phrase of patterns.BANNED, and no row says "unless" in its reason;
- private names: the private render puts the real export type back for every exporter pseudonym, and a private page
  with a pseudonym left fails (import_account.page_gate). Each rule has a seeded wrong case that must fail.

    python3 -I agents/data_ops/rules/test_page_gates.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import import_account as ia  # noqa: E402
import patterns as P  # noqa: E402
import test_face_budget  # noqa: E402


def main() -> int:
    fails = []
    if test_face_budget.main():
        fails.append("face budget")
    for code in ia.SIX + ia.DRAFTS:
        acc = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
        page = ia.page_html([acc], {}, "x", "")
        hits = ia.page_gate(page, private=False)
        if hits:
            fails.append(f"{code}: {hits}")
        for ln in acc["lines"]:
            for r in ln["rows"]:
                if " unless " in ia.face_lines(r)[0]:
                    fails.append(f"{code} {ln['file']}: a row hedges with 'unless': {r['text'][:80]!r}")
                if "drawing of the reply" in ia._row7_html(r):
                    fails.append(f"{code}: the drawing note is back")
    # seeded wrong cases: each must fail its gate
    for b in P.BANNED:
        if not ia.page_gate(f"<p>Something {b} here.</p>", private=False):
            fails.append(f"banned phrase not caught: {b!r}")
    if ia.page_gate("<p>The order didn't reach Exporter X3.</p>", private=True) == []:
        fails.append("pseudonym on a private page not caught")
    key = {"_export_types": {"X3": "Pseudoerp"}}
    fixed = ia.real_names("Orders to Exporter X3: exporter X3 answered; X3 is down.", key)
    if fixed != "Orders to Pseudoerp: Pseudoerp answered; Pseudoerp is down." or ia.page_gate(fixed, private=True):
        fails.append(f"real_names: {fixed!r}")
    over = {"headline": [{"text": "word " * (P.FACE_WORDS + 1)}], "lines": []}
    if ia.face_words(over)[0] <= P.FACE_WORDS:
        fails.append("an over-budget face is not caught")
    for f in fails:
        print("PAGE GATES FAIL: " + f)
    print(f"PAGE GATES: {'FAIL' if fails else 'PASS'} (face budget {P.FACE_WORDS}, {len(P.BANNED)} flagged phrases, "
          f"private names)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
