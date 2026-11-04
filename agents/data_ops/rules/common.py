"""Shared helpers for the data ops detection rules.

Every rule returns a Result. The outcome names follow the golden set's mapping:
alert = available, nothing to report = useful_empty,
NOT CHECKED = suppressed_for_capability (the factory enum has no NOT CHECKED value).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ALERT = "available"
NOTHING = "useful_empty"
NOT_CHECKED = "suppressed_for_capability"


@dataclass
class Result:
    rule_id: str
    rule_version: str
    outcome: str
    evaluated: int
    in_scope: int
    answer: str
    facts: list[str] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)  # review items (RV1); not part of the answer turn
    note: str = ""  # card v2: the note for SuperCat support, never shown to the client (common.internal_note)
    audience: str = "client"  # who may see the card: "client", or "support" only (Kylor 2026-11-03: a card reaches the
    # client only when something they expected did not happen and there is a concrete thing to do)
    cards: dict = field(default_factory=dict)  # foundation (2026-11-04): {"card"|"note": (claim_check.Card, Registry)}
    claims: dict = field(default_factory=dict)  # the claim check's record per output (dropped parts, failed)

    def candidate(self, question: str) -> dict:
        """The runner's conversation candidate: one turn, as a hand answer would be."""
        return {
            "turns": [
                {
                    "job": "landing_check",
                    "outcome": self.outcome,
                    "question": question,
                    "tool_facts": [
                        f"rule {self.rule_id} v{self.rule_version}",
                        f"evaluated {self.evaluated} of {self.in_scope}",
                        *self.facts,
                    ],
                    "answer": self.answer,
                    "audience": self.audience,
                    **({"internal_note": self.note} if self.note else {}),
                }
            ]
        }


def load_fixture(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "").split("+")[0])


def day(ts: datetime, year: bool = True) -> str:
    text = f"{ts:%B} {ts.day}"
    return f"{text}, {ts.year}" if year else text


def day_range(first: datetime, last: datetime) -> tuple[str, str]:
    """'June 24' and 'September 4, 2026'; both carry the year when the years differ."""
    same_year = first.year == last.year
    return day(first, year=not same_year), day(last)


def window_days(window: str, default: int) -> int:
    """Read the look-back from a fixture window such as 'submit_date in [now()-30d, now()-24h]'."""
    match = re.search(r"now\(\)-(\d+)d", window or "")
    return int(match.group(1)) if match else default


def times(k: int) -> str:
    return "once" if k == 1 else f"{k} times"


# ---------------------------------------------------------------- templates, banned claims, run records
# Added 2026-11-02 for the order-truth contracts (FELIX_PARTS_MAP.md, Take): a template names its
# facts, code fills every number; a banned-claims list runs on every sentence; one record per run.

HERE = Path(__file__).resolve().parent
_TEMPLATES = json.loads((HERE / "templates.json").read_text(encoding="utf-8"))
_BANNED = json.loads((HERE / "banned_claims.json").read_text(encoding="utf-8"))

_PLACEHOLDER = re.compile(r"\{([a-z_]+(?:\.[a-z_]+)*)\}")


class MissingFact(KeyError):
    """A template asked for a fact the read did not produce."""


def template(contract: str, name: str):
    return _TEMPLATES[contract][name]


def card(kind: str, headline: str, body: list[str], steps: list[str] | None = None, rows: list[str] | None = None,
         rows_title: str = "", tail: list[str] | None = None, checked: str = "") -> str:
    """An admin card (Kylor, 2026-11-03): status and headline; what happened; how to fix it as numbered steps;
    the rows; everything else; one 'What we checked' line with the N of M. Plain text, one part per line."""
    parts = [headline, *body, *(steps or []), *(rows or []), *(tail or []), checked]
    left = [m.group(0) for p in parts for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in card: {left}")
    lines = [f"[{_TEMPLATES['status'][kind]}] {headline}."]
    lines += [b for b in body if b]
    if steps:
        lines.append("How to fix it:")
        lines += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    if rows:
        lines.append(rows_title)
        lines += [f"- {r}" for r in rows]
    lines += [t for t in (tail or []) if t]
    lines.append(f"What we checked: {checked}")
    return "\n".join(lines)


def card2(kind: str, headline: str, *, happened: list[str], found: list[str] | None = None,
          ask: list[str] | None = None, self_serve: list[str] | None = None, we_do: list[str] | None = None,
          tail: list[str] | None = None, checked: str) -> str:
    """Admin card v2 (plan/history/CARD_V2.md, Kylor 2026-11-03: concrete, SuperCat owns its failures, who has to do what, one
    clear question when the client must decide). Sections, each only when it has content: what happened; What we
    found (orders or reps, by name); What we need from you (one yes/no question each); What you can do now (steps);
    What we'll do once you say yes; everything else; What we checked: N of M. Refuses any unfilled fact."""
    parts = [headline, *happened, *(found or []), *(ask or []), *(self_serve or []), *(we_do or []), *(tail or []), checked]
    left = [m.group(0) for p in parts for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in card: {left}")
    if we_do and not ask:
        raise ValueError("a promise on 'yes' needs a question to say yes to")
    sec = _TEMPLATES["sections"]
    lines = [f"[{_TEMPLATES['status'][kind]}] {headline}."]
    lines += [h for h in happened if h]
    for title, body, numbered in ((sec["found"], found, False), (sec["ask"], ask, True),
                                  (sec["self_serve"], self_serve, True), (sec["we_do"], we_do, False)):
        if body:
            lines.append(title)
            lines += [f"{i}. {b}" if numbered else f"- {b}" for i, b in enumerate(body, 1)]
    lines += [x for x in (tail or []) if x]
    lines.append(f"What we checked: {checked}")
    return "\n".join(lines)


def card3(kind: str, headline: str, line: str, question: str, *, found_title: str = "", found: list[str] | None = None,
          self_serve: list[str] | None = None, we_do: list[str] | None = None, tail: list[str] | None = None,
          checked: str) -> str:
    """Client card, wireframe layout (Kylor 2026-11-03): a headline, one plain line, one question answered "Do it for
    me" or "I'll do it myself", and everything else under Details (the list, the steps, what we do on "Do it for me",
    everything else, What we checked). Support-only cards keep card2()."""
    parts = [headline, line, question, *(found or []), *(self_serve or []), *(we_do or []), *(tail or []), checked]
    left = [m.group(0) for p in parts for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in card: {left}")
    sec = _TEMPLATES["sections"]
    lines = [f"[{_TEMPLATES['status'][kind]}] {headline}.", line, question, sec["details"]]
    if found:
        lines.append(found_title)
        lines += [f"- {x}" for x in found]
    if self_serve:
        lines.append(sec["self_serve_v3"])
        lines += [f"{i}. {x}" for i, x in enumerate(self_serve, 1)]
    if we_do:
        lines.append(sec["we_do_v3"])
        lines += [f"- {x}" for x in we_do]
    lines += [x for x in (tail or []) if x]
    lines.append(f"What we checked: {checked}")
    return "\n".join(lines)


_INFERRED_CUE = re.compile(r"(?i)\b(possibly|may be|might|looks like|fits)\b")


def internal_note(contract: str, lines: list[str]) -> str:
    """The note for SuperCat support that travels with a result (plan/history/CARD_V2.md, B): the class, the trail, the ticket,
    what was not checked. Never shown to the client. A line that guesses must say Inferred; the internal guard runs."""
    left = [m.group(0) for p in lines for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in note: {left}")
    for line in lines:
        if _INFERRED_CUE.search(line) and "Inferred" not in line:
            raise ValueError(f"support note guesses without saying Inferred: {line!r}")
    note = "\n".join([_TEMPLATES["sections"]["note"], *[f"- {x}" for x in lines if x]])
    hits = check_banned(note, contract, audience="internal")
    if hits:
        raise ValueError(f"banned claim in {contract} support note: {hits}")
    return note


def template_version(contract: str) -> str:
    return f"templates v{_TEMPLATES['version']}, {contract} contract v{_TEMPLATES[contract]['contract_version']}"


def fill(text: str, facts: dict) -> tuple[str, list[str]]:
    """Fill {a.b} from a nested facts dict. Returns (sentence, facts used). Refuses a missing fact."""
    used: list[str] = []

    def lookup(path: str):
        node = facts
        for key in path.split("."):
            if not isinstance(node, dict) or key not in node:
                raise MissingFact(path)
            node = node[key]
        return node

    def sub(match: re.Match) -> str:
        path = match.group(1)
        value = lookup(path)
        used.append(path)
        return str(value)

    out = _PLACEHOLDER.sub(sub, text)
    if _PLACEHOLDER.search(out):
        raise MissingFact(_PLACEHOLDER.search(out).group(1))
    return re.sub(r" {2,}", " ", out).strip(), used


def check_banned(sentence: str, contract: str | None = None, audience: str = "client") -> list[str]:
    """Banned terms found in a sentence (empty = clean). Run before any sentence is shown. audience: 'client' (the
    admin card) or 'internal' (the note for support); each group in banned_claims.json says which it guards."""
    hits: list[str] = []
    for group in _BANNED["groups"]:
        only = group.get("only_for")
        if only and contract not in only:
            continue
        if audience not in group.get("applies_to", ["client", "internal"]):
            continue
        for term in group["terms"]:
            hay = sentence if group.get("case_sensitive") else sentence.lower()
            needle = term if group.get("case_sensitive") else term.lower()
            if needle in hay:
                hits.append(f"{group['name']}: {term!r}")
    return hits


def plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def run_record(result: "Result", *, contract: str, org: str, inputs: dict, facts_used: list[str],
               facts: dict, release_id: str, read_status: str = "ok", gaps: list[str] | None = None) -> dict:
    """HC-DO-01 obligation 1: one record per run. Written by the caller to the private folder only."""
    return {
        "run_id": "-".join(str(x) for x in (contract, org, (inputs.get("window") or {}).get("from", ""),
                                              (inputs.get("window") or {}).get("to", ""), inputs.get("as_of", "na"))
                           if x).replace(":", "").replace(" ", "_"),
        "release_id": release_id,
        "contract": contract,
        "contract_version": template_version(contract),
        "rule": f"{result.rule_id} v{result.rule_version}",
        "org": org,
        "inputs": inputs,
        "read_status": read_status,
        "evaluated": result.evaluated,
        "in_scope": result.in_scope,
        "outcome": result.outcome,
        "sentence": result.answer,
        "facts_used": facts_used,
        "facts": facts,
        "banned_hits": check_banned(result.answer, contract),
        "internal_note": result.note,
        "audience": result.audience,
        "note_banned_hits": check_banned(result.note, contract, audience="internal") if result.note else [],
        "gaps": gaps or [],
        "action": None,
        "rubric": rubric_record(),
    }


_RUBRIC = json.loads((HERE / "rubric.json").read_text(encoding="utf-8"))


def rubric_record() -> dict:
    """The five rubric questions with empty scores: a person fills them (plan/GRADING_RUBRIC.md), never a test."""
    return {"version": _RUBRIC["version"], "scores": {q["id"]: None for q in _RUBRIC["questions"]}, "scored_by": None,
            "scored_at": None}


def rubric_html() -> str:
    """The rubric block every private page prints under each card (local HTML only, never published)."""
    rows = "".join(f"<tr><td>{i}. {q['ask']}</td><td class=scale>{q['scale']}</td><td class=score></td></tr>"
                   for i, q in enumerate(_RUBRIC["questions"], 1))
    return (f"<table class=rubric><caption>Grade this card (rubric v{_RUBRIC['version']}, scored apart from the "
            f"tests)</caption><tr><th>Question</th><th>Answer with</th><th>Kylor / Kyla</th></tr>{rows}</table>")
