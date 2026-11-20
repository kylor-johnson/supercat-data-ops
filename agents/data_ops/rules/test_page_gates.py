"""The page gates of PLUMBING D (plan/tasks/PLUMBING.md, the orchestrator's read of Builder C's pages), each a build
failure, run on the fourteen frozen, scrubbed inputs (fixture evidence, not real-output validation):

- the face budget: each client's headline plus what its rows show unfolded is at most patterns.FACE_WORDS words
  (rules/test_face_budget.py);
- Kylor's words: no client page says any phrase of patterns.BANNED, and no row says "unless" in its reason;
- private names: the private render puts the real export type back for every exporter pseudonym, and a private page
  with a pseudonym left fails (import_account.page_gate);
- PLUMBING E's row gates (import_account.row_gate and page_gate): a Confirm row's yes is its own entry's words, never a
  generic "nothing changes" on a lost line; no empty toggle and no Notes box; a fix names only a file the client sends
  (pictures are a folder); a row SuperCat fixes asks nothing and gives no steps; every why names what a rep or the
  office sees; no hedge on the face or the why; every "N <noun>" agrees and a "same for N more" adds up.
Each rule has a seeded wrong case that must fail.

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
        fails += [f"row gate: {h}" for h in ia.row_gate(acc)]
        if code == "L13":
            seeded_rows(acc, fails)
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
    for page, what in (("<details><summary>Why</summary></details>", "an empty toggle"),
                       ("<p>Notes: ________</p>", "a Notes box")):
        if not ia.page_gate(page, private=False):
            fails.append(f"{what} not caught")
    for text, what in (("Reps sent 1 orders from their iPads.", "1 orders"), ("and all 2 are saved", "all 2"),
                       ("The same for 23 more lines: Q-1, Q-2 and 2 more.", "a same-for that doesn't add up"),
                       ("9 order and 2 quote", "a plural count in the singular")):
        if not ia.count_hits(text):
            fails.append(f"count gate: {what} not caught")
    for f in fails:
        print("PAGE GATES FAIL: " + f)
    print(f"PAGE GATES: {'FAIL' if fails else 'PASS'} (face budget {P.FACE_WORDS}, {len(P.BANNED)} flagged phrases, "
          f"private names, PLUMBING E row gates)")
    return 1 if fails else 0


def seeded_rows(acc: dict, fails: list) -> None:
    """Seed one wrong row per PLUMBING E rule into a copy of a real page; each must fail row_gate."""
    import copy
    ln = next(x for x in acc["lines"] if any(r["kind"] == "confirm" and r.get("entry") for r in x["rows"]))
    good = next(r for r in ln["rows"] if r["kind"] == "confirm" and r.get("entry"))
    yes = "[ ] " + ia.row_checks.expected_yes(good)
    seeds = {
        "a generic yes": good["text"].replace(yes, "[ ] Yes, this is right as it is. Nothing changes on the iPads."),
        "a hedge on the face": good["text"].replace("\n", " It may be fine.\n", 1),
        "a why with no rep": "\n".join(x if not x.startswith("Why it matters:") else "Why it matters: The code is in "
                                        "the file twice." for x in good["text"].split("\n")),
        "a file the client doesn't send": good["text"] + "\n1. Correct it in the pictures file.",
        "a count that disagrees": good["text"] + "\nThe same for 23 more lines: Q-1, Q-2 and 2 more.",
    }
    for what, text in seeds.items():
        bad = copy.deepcopy(acc)
        row = next(r for x in bad["lines"] for r in x["rows"] if r["text"] == good["text"])
        row["text"] = text
        row["face"] = list(range(len(text.split("\n"))))
        if not ia.row_gate(bad):
            fails.append(f"row gate: {what} not caught")
    bad = copy.deepcopy(acc)
    row = next(r for x in bad["lines"] for r in x["rows"] if r["text"] == good["text"])
    row["kind"] = "supercat"
    if not ia.row_gate(bad):
        fails.append("row gate: a SuperCat row with yes and no boxes not caught")


if __name__ == "__main__":
    sys.exit(main())
