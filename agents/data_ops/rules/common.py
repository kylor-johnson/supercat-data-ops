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
