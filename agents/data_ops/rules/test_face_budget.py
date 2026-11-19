"""The client page's length (Kylor, 2026-11-18: the pages are "still so ungodly long"; COMMUNICATION.md, "Kylor's
wording calls", "The client page is short"). Each client's lead (the headline) plus its visible rows may hold at most
patterns.FACE_WORDS words. A page over it fails here, and the failure names the pattern lines that took it over, largest
first: the fix is a pattern-list decision (LOCKED 54, 55(b)), never wording trimmed freely to pass, and never a row's
steps or lead sentence deleted.

Run on the fourteen frozen, scrubbed inputs (evals/fixtures/import_account/): the six, and Kylor's eight as drafts
(reported the same way; a draft's placeholder rows count like any row). Fixture evidence, not real-output validation.

    python3 -I agents/data_ops/rules/test_face_budget.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import import_account as ia  # noqa: E402
import patterns as P  # noqa: E402


def main() -> int:
    over = []
    for code in ia.SIX + ia.DRAFTS:
        acc = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
        n, parts = ia.face_words(acc)
        print(f"{code}: {n} words on the face (budget {P.FACE_WORDS}){' (draft)' if code in ia.DRAFTS else ''}")
        if n > P.FACE_WORDS:
            over.append(code)
            for pid, w in parts[:8]:
                print(f"    {w:4} {pid}")
    # the rule's opposite: a page under the budget passes (the headline alone of each page)
    for code in ia.SIX + ia.DRAFTS:
        acc = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
        bare = dict(acc, lines=[dict(ln, rows=[], said=[]) for ln in acc["lines"]])
        assert ia.face_words(bare)[0] <= P.FACE_WORDS, code
    print(f"FACE BUDGET: {'FAIL' if over else 'PASS'} ({len(ia.SIX) + len(ia.DRAFTS) - len(over)} of {len(ia.SIX) + len(ia.DRAFTS)} pages within {P.FACE_WORDS} words"
          + (f"; over: {', '.join(over)}" if over else "") + ")")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
