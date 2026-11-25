"""The client page's length (Kylor, 2026-11-18: the pages are "still so ungodly long"; COMMUNICATION.md, "Kylor's
wording calls", "The client page is short"). Each client's lead (the headline) plus its visible rows may hold at most
patterns.ROW_FACE_WORDS words per row (round 2, 2026-11-25; the page cap of 250 is retired). A row over it fails here, and the failure names the pattern lines that took it over, largest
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
        hits = ia.face_over(acc)
        n, _parts = ia.face_words(acc)
        print(f"{code}: {n} words on the face; rows within {P.ROW_FACE_WORDS} each: {'no' if hits else 'yes'}")
        if hits:
            over.append(code)
            for h in hits[:8]:
                print(f"    {h}")
    # the rule's opposite and its seeded wrong case: a bare page passes; a row over the cap fails
    acc = ia.build(json.loads((ia.FIXTURES / f"{ia.SIX[0]}.json").read_text(encoding="utf-8")), ia.load_record(ia.SIX[0]))
    bare = dict(acc, lines=[dict(ln, rows=[], said=[]) for ln in acc["lines"]])
    assert not ia.face_over(bare), ia.SIX[0]
    fat = dict(acc, lines=[dict(ln, rows=[{"text": "word " * (P.ROW_FACE_WORDS + 1), "face": [0], "kind": "confirm"}])
                           for ln in acc["lines"][:1]] + acc["lines"][1:])
    fat["lines"][0]["status"] = "Confirm"
    assert ia.face_over(fat), "a row over the cap is not caught"
    print(f"FACE BUDGET: {'FAIL' if over else 'PASS'} ({len(ia.SIX) + len(ia.DRAFTS) - len(over)} of "
          f"{len(ia.SIX) + len(ia.DRAFTS)} pages: every row within {P.ROW_FACE_WORDS} words, headline within "
          f"{P.HEAD_WORDS}" + (f"; over: {', '.join(over)}" if over else "") + ")")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
