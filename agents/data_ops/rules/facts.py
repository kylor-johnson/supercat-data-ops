"""Typed facts: every number, date, code or cause a card or support note states is one of these.

The shape is Felix's, field for field (supercat_server felix/local bc649401d,
app/services/rep_assistant/facts/fact.rb and registry.rb), so a later Rails port is a mapping, not a rewrite:
id, value, subject_kind, subject_name, metric, scope, period, source. Only the allowed values are ours.

- subject_kind: what the fact is about (also the unit of a count: a count of loads is subject_kind 'load').
- metric: what is measured. 'code' marks a customer number, item number or level name (no_bare_numbers lets a cited
  code through, as Felix's does). CAUSE_METRICS mark a fact that states a cause (cause_requires_fact).
- scope: the slice, e.g. 'refused' or 'loaded' customers, 'accepted' loads. Two counts of one subject in one claim
  must share a scope (claim_check.subject_matches).
- period: always a dict with 'as_of' (ISO date or datetime: when the value was true); optional 'from' and 'to'
  for a window. Felix's Nov 4 review found current records labelled with a 12-month period: label what the evidence
  is. A count read on Nov 3 has as_of Nov 3, even in an Oct 26 replay (claim_check.one_as_of).
- source: where the value comes from. The registry refuses anything else, loudly: a fact that fails to register is
  an error, never a silently thinner card (Felix's Nov 4 review: a registration failure must be observable).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Iterator

SUBJECT_KINDS = ("org", "feed", "load", "customer", "item", "order")
# context_record: the client context record (main track step 3); today only an order push's go-live date, which a
# refused order is weighed against (plan/LOCKED.md items 26 and 27)
SOURCES = ("import_log", "live_table", "audit_log", "server_code", "ticket", "context_record")
# A fact read from one import event or one order carries that record's id in its source (PLUMBING B, Felix's shape:
# "which file" is a field, not prose): "import_event:<id>" or "order:<number>"; its kind is import_log or live_table.
SOURCE_IDS = {"import_event": "import_log", "order": "live_table"}
# A fact with one of these metrics states a cause: a refusal line from the import log, or a behaviour read in code.
CAUSE_METRICS = ("refusal_line", "code_behavior")


def as_dt(value: str) -> datetime:
    """'2026-10-26', '2026-10-26T12:40:00', '2026-10-26 12:40:00+00' -> naive datetime (start of day for a date)."""
    text = str(value).replace("Z", "").replace(" ", "T").split("+")[0]
    return datetime.fromisoformat(text[:19]) if "T" in text else datetime.fromisoformat(text[:10])


@dataclass(frozen=True)
class Fact:
    id: str
    value: Any
    subject_kind: str
    subject_name: str
    metric: str
    scope: str
    period: dict
    source: str

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id required")
        if not self.metric:
            raise ValueError(f"{self.id}: metric required")
        if self.subject_kind not in SUBJECT_KINDS:
            raise ValueError(f"{self.id}: unknown subject_kind {self.subject_kind!r}")
        if self.source not in SOURCES and self.source.split(":", 1)[0] not in SOURCE_IDS:
            raise ValueError(f"{self.id}: unknown source {self.source!r}")
        if not isinstance(self.period, dict) or not self.period.get("as_of"):
            raise ValueError(f"{self.id}: period must carry as_of")
        for key in ("as_of", "from", "to"):
            if self.period.get(key):
                as_dt(self.period[key])  # refuses a date it can't read

    @property
    def as_of(self) -> datetime:
        return as_dt(self.period["as_of"])

    @property
    def source_kind(self) -> str:
        """The source's kind: an import_event:<id> source is the import log."""
        head = self.source.split(":", 1)[0]
        return SOURCE_IDS.get(head, self.source) if ":" in self.source else self.source

    @property
    def numeric(self) -> bool:
        return isinstance(self.value, (int, float)) and not isinstance(self.value, bool)

    def to_dict(self) -> dict:
        return asdict(self)


class Registry:
    """The facts of one run. A duplicate id raises; so does an unknown subject or source (in Fact)."""

    def __init__(self) -> None:
        self._facts: dict[str, Fact] = {}

    def add(self, fact: Fact) -> Fact:
        if fact.id in self._facts:
            raise ValueError(f"duplicate fact id {fact.id}")
        self._facts[fact.id] = fact
        return fact

    def register(self, **attrs: Any) -> Fact:
        return self.add(Fact(**attrs))

    def fetch(self, fact_id: str) -> Fact:
        return self._facts[fact_id]

    def __getitem__(self, fact_id: str) -> Fact | None:
        return self._facts.get(fact_id)

    def __contains__(self, fact_id: str) -> bool:
        return fact_id in self._facts

    def __len__(self) -> int:
        return len(self._facts)

    def __iter__(self) -> Iterator[Fact]:
        return iter(self._facts.values())

    def ids(self) -> list[str]:
        return list(self._facts)

    def to_dict(self) -> dict:
        return {k: f.to_dict() for k, f in self._facts.items()}


def read_as_of(fx: dict, key: str, default: str) -> str:
    """The date of the read a fixture section came from (main track step 1: a fixture built from reads of different
    dates says which read holds which section, header "reads"); the default when the fixture is one read. A fact
    registered from that section carries this date, so one_as_of judges each fact by its own read."""
    for r in (fx.get("header") or {}).get("reads") or []:
        if key in (r.get("holds") or []):
            return str(r["as_of"])
    return default


def latest_read(fx: dict, default: str) -> str:
    """The latest read a fixture holds: a derived card speaks as of it, never as of an earlier one."""
    reads = [str(r["as_of"]) for r in (fx.get("header") or {}).get("reads") or []]
    return max(reads + [default], key=lambda x: as_dt(x)) if reads else default
