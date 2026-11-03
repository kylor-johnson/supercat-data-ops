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


def check_banned(sentence: str, contract: str | None = None) -> list[str]:
    """Banned terms found in a sentence (empty = clean). Run before any sentence is shown."""
    hits: list[str] = []
    for group in _BANNED["groups"]:
        only = group.get("only_for")
        if only and contract not in only:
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
        "gaps": gaps or [],
        "action": None,
    }
