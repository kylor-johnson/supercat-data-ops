"""The plain-words gate (LOCKED 45(b) and (d); COMMUNICATION.md, "Words we don't use"). One word list, used by the
charter lint on every client card and every support output and note (the part above its "Proof:" heading), and by its
own trip cases: Kylor's 16 "don't send" outputs from the rerun page, as he read them, must each trip it.

What the gate refuses, on a card and on the visible part of a support note alike:
  ids            check names and ids, context-record ids (L1-D1), LOCKED and KNOWN_LIMITS numbers, "class N"
  labels         "Verified", "Inferred", "NOT CHECKED", "evaluated N of M", "What we checked"
  check words    "finding", "for review", "pattern", "the ... check", "sorted by", "confirm-once"
  import words   refused, rejected, turned away, load / loaded / landed, feed, file type, reached SuperCat,
                 Orders list, push / pushed / exported, held (an order), outside the catalog, not an active product
  field names    snake_case and CamelCase tokens, and the named eCat columns, unless the line is a numbered step
                 that says where to find them (a "→" path, or "column")
On a client card only (a support person may meet these words; a client admin never does): import log, import
event, UTC, "because".

    python3 -I agents/data_ops/rules/plain_words.py FILE...     # prints the hits in each file's text
"""

from __future__ import annotations

import re
import sys

_W = r"(?<![\w-])"
RULES: list[tuple[str, re.Pattern, str]] = [
    # (name, pattern, where: "both" or "card")
    ("unfilled placeholder", re.compile(r"\{[A-Za-z_]+(?:\.[A-Za-z_]+)+\}"), "both"),
    ("check id", re.compile(r"\b(?:BC-DO-\d+[\w-]*|DO-\d+|CO1|CR1|EL1|RV1|FS1|OW1|OT\d|PX1|A[1-3]\b|HC-DO-\d+)"), "both"),
    ("record id", re.compile(r"\bL\d-[A-Z]{1,2}\d+\b|\b[A-Z]{1,4}-L\d-\d+\b"), "both"),
    ("locked or limits ref", re.compile(r"\bLOCKED\b|\bKNOWN_LIMITS\b|\b[Ii]tem \d+\(?[a-z]?\)?|\bclass [A-Z0-9]{1,2}\b"),
     "both"),
    ("label", re.compile(r"\bVerified\b|\bInferred\b|NOT CHECKED|\bevaluated \d[\d,]* of\b|What we checked"), "both"),
    ("check word", re.compile(r"(?i)\bfindings?\b|\bfor review\b|\bpatterns?\b|\bsorted by\b|confirm-once|"
                              r"\b(?:this|the|our|that|a|each|every) check\b|\bchecks\b|\bsorts these\b"), "both"),
    ("refused", re.compile(r"(?i)\brefus(?:ed|es|al|als|e)\b|\breject(?:ed|s|ion)?\b|\bturned away\b|\bturns away\b"),
     "both"),
    ("load", re.compile(r"(?i)" + _W + r"(?:re)?load(?:s|ed|ing)?\b|\blanded\b|\blands\b"), "both"),
    ("feed", re.compile(r"(?i)\bfeeds?\b|\bfile types?\b"), "both"),
    ("reached SuperCat", re.compile(r"(?i)\breached (?:SuperCat|us)\b"), "both"),
    ("Orders list", re.compile(r"(?i)\bOrders list\b"), "both"),
    ("push", re.compile(r"(?i)\bpush(?:ed|es|ing)?\b|\bexported\b|\border export\b|\bexport(?:s|ing)? (?:the |an |this |each )?orders?\b"),
     "both"),
    ("held", re.compile(r"(?i)\bheld back\b|\b(?:orders?|is|was|were|are) held\b|\bheld orders?\b"), "both"),
    ("catalog words", re.compile(r"(?i)\boutside the catalog\b|\bnot an active product\b|\bactive products?\b"), "both"),
    ("field name", re.compile(r"\b[a-z]+_[a-z_]+\b|\b(?!eCat\b|iPad\b|iPads\b)[A-Z]?[a-z]+[A-Z][a-z]+[A-Za-z]*\b|"
                              r"\bBill to code\b|\bMappedBillToCode\b|\bBaseItemCode\b|\bDefaultPriceCode\b"), "both"),
    # LOCKED 48: counts that show how we checked go to the proof, never a card or a note's three parts
    ("coverage count", re.compile(r"(?i)\b\d[\d,]* of (?:the )?\d[\d,]* (?:counted )?orders\b|\bthe other \d[\d,]* "
                                  r"(?:orders|customers)\b|\b\d[\d,]* not counted\b"), "both"),
    # LOCKED 48: a support note talks about the client in the third person
    ("second person", re.compile(r"(?i)\byou(?:r|rs|'re|'ve|'ll)?\b"), "note"),
    ("import log", re.compile(r"(?i)\bimport (?:log|event)s?\b|\bthe log\b"), "card"),
    ("UTC", re.compile(r"\bUTC\b"), "card"),
    ("because", re.compile(r"(?i)\bbecause\b"), "card"),
]
# Words that look like field names but are names the client uses (ERPs, products, tools).
ALLOWED = {"SuperCat", "QuickBooks", "NetSuite", "HelpScout", "BigQuery", "PostgreSQL", "OrderXpert", "eCat", "iPad",
           "iPads", "SmartList", "SmartLists", "ShipTo", "JavaScript", "McKinley"}
_STEP_WITH_PATH = re.compile(r"^(?:\d+\.|How to fix it:) .*(?:→|\bcolumns?\b|\bfield\b)")


def hits(text: str, reader: str = "card") -> list[str]:
    """The gate's hits in an output's visible text. reader: "card" (a client card) or "note" (a support output, or
    the visible part of a support note). A field name inside a numbered step that says where to find it is allowed."""
    out = []
    for ln in (text or "").split("\n"):
        # quoted text (an ERP's own answer, a reply) is someone else's words; an ERP's JSON answer nests its quotes, so
        # on a line that carries one, everything from the first quote to the last is theirs
        q = re.sub(r'"[^\n]*"', '""', ln) if "{" in ln else re.sub(r'"[^"\n]{0,200}"', '""', ln)
        for name, rx, where in RULES:
            if (where == "card" and reader != "card") or (where == "note" and reader != "note"):
                continue
            for m in rx.finditer(q):
                word = m.group(0)
                if name == "field name" and (word in ALLOWED or _STEP_WITH_PATH.match(ln.strip())
                                             or ln.startswith("- ")):  # a list line names the client's own things
                    continue
                out.append(f"{name}: {word!r}")
    return out


def main(paths: list[str]) -> int:
    n = 0
    for p in paths:
        for h in hits(open(p, encoding="utf-8").read()):
            print(f"{p}: {h}")
            n += 1
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
