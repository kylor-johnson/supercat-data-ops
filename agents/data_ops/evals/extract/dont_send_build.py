"""LOCKED 45(d): Kylor's 16 "don't send" outputs from the rerun page, as he read them, kept as wrong answers that the
plain-words gate must trip (evals/charter_lint.py, kind dont_send_passes; and 16 trip cases in the golden set).

Reads the rerun's run records as they were when he graded them (private, runs/rerun_2026-11-11/, written by
e320ae645's code) and his grades file for which outputs he graded, rebuilds each output's visible text the way the
grading page showed it (a client card's text; a support output's sentence and the visible part of its note), then
scrubs it: every rep, customer and company name the saved reads hold, and the six clients' names from the private
key, become placeholders; every id with a digit in it (order numbers, customer codes, item numbers, ticket numbers)
is masked to the same shape. The output holds no real name or id; run name_scan --all after it. Nothing here names
anyone: the names are read from the private folder at run time.

    python3 -I agents/data_ops/evals/extract/dont_send_build.py      # from the repo root
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules"))
import grading_page  # noqa: E402

PRIVATE = Path("~/scratch/dataops/private").expanduser()
RUNS = PRIVATE / "runs" / "rerun_2026-11-11"
RAW = PRIVATE / "raw" / "live_2026-11-11" / "rerun"
GRADES = PRIVATE / "reports" / "rerun_grades_2026-11-11.md"
OUT = D / "evals" / "fixtures" / "rerun_dont_send.json"
NAME_FIELDS = re.compile(r"name|company")


def graded() -> list[tuple[int, str, str, str]]:
    """(item number, live code, check title, kind) for each output Kylor marked 'don't send', from his grades file."""
    text = GRADES.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^## (\d+)\. (L\d) · [^·]+ · (.+?) · (client card|support note)\n(.*?)(?=^## |\Z)", text,
                         re.S | re.M):
        if re.search(r"(?m)^4\. no\b", m.group(5)):
            out.append((int(m.group(1)), m.group(2), m.group(3).strip(), m.group(4)))
    return out


def names() -> list[str]:
    found = set()
    for f in RAW.glob("*.json"):
        for r in json.loads(f.read_text(encoding="utf-8")).get("rows") or []:
            if isinstance(r, dict):
                found |= {v.strip() for k, v in r.items() if isinstance(v, str) and NAME_FIELDS.search(k) and v.strip()}
    for full in grading_page.names().values():  # "Name (shortname, org N)"
        m = re.match(r"(.+?) \((\w+), org (\d+|\?)\)", full)
        if m:
            found |= {m.group(1).strip(), *[x.strip() for x in m.group(1).split("/")]}
    return sorted((n for n in found if len(n) >= 3), key=len, reverse=True)


def scrub(text: str, nm: list[str]) -> str:
    for k, n in enumerate(nm):
        text = re.sub(re.escape(n), f"Name{k % 26:02d}", text)
    # ids: anything with a digit joined to letters or hyphens, and bare numbers of five or more digits
    text = re.sub(r"\b(?=[\w-]*\d)(?=[\w-]*[A-Za-z-])[\w]+(?:-[\w]+)+\b|\b[A-Za-z]+\d+[A-Za-z\d]*\b|\b\d{5,}\b",
                  lambda m: re.sub(r"\d", "9", re.sub(r"[A-Za-z]", "X", m.group(0))), text)
    return text


def visible(c: dict, kind: str) -> str:
    if kind == "client card":
        return c["card"]
    sentence = ((c.get("record") or {}).get("sentence") or "") if c.get("audience") == "support" else ""
    keep = grading_page._plain(c["note"])[0]
    return "\n".join(x for x in (sentence and grading_page._plain(sentence, trim=False)[0], keep) if x)


def main() -> int:
    nm = names()
    items = []
    for n, code, title, kind in graded():
        rec = json.loads((RUNS / f"live-run-{code}-2026-11-11.json").read_text(encoding="utf-8"))
        c = next(c for s in rec["skills"] for c in s["checks"] if c["title"] == title)
        items.append({"item": n, "client": code, "check": c["key"], "title": title, "kind": kind,
                      "grade": "don't send: \"this reads like only me and the agent could understand\"",
                      "text": scrub(visible(c, kind), nm)})
    OUT.write_text(json.dumps({"about": __doc__.split("\n\n")[0], "source": "rerun page 2026-11-11, items graded "
                               "don't send", "items": items}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(items)} outputs written to {OUT.relative_to(D.parent.parent)}")
    return 0 if len(items) == 16 else 1


if __name__ == "__main__":
    sys.exit(main())
