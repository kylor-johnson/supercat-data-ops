"""Claim check: deterministic rules over every card and support note, ported from Felix's claim rules.

Source: supercat_server felix/local bc649401d, app/services/rep_assistant/claims/ (checker.rb, slot_policy.rb,
rules/*.rb). The shapes are Felix's; this agent has no model step, so there is no retry: a part with a failing claim
is dropped at once and counted in the run record (Felix's SlotPolicy without the regenerate call). Dropping any part
that check.yml marks required fails the card, and a failed card is never a pass (Felix's Nov 4 smoke dropped most of
Prep and its narrow check still passed).

A claim is {text, about: {kind, name, scope?}, cites: [fact ids]}. A part is a named list of claims. A card is its
parts plus the as-of it speaks for. Rules, in the order they run (the first failure decides, as in Felix):

| Rule | From Felix | Fails when |
|---|---|---|
| fact_ids_resolve | fact_ids_resolve.rb | a cited id is not in the registry |
| one_as_of | (new; Felix has an as_of fact) | a cited fact's period ends after the card's as-of |
| subject_matches | subject_matches_about.rb | a numeric fact's subject is not the claim's `about`; a count's unit word names another subject ("259 customers loads"); two counts of one subject in a claim have different scopes ("3,839 customers now (0 percent of those sent)") |
| no_bare_numbers | no_bare_numbers.rb | a digit in the text is not a cited fact's value; years and cited codes (metric 'code') pass |
| cause_requires_fact | cause_requires_fact.rb | a causal phrase with no cited cause fact (metric in facts.CAUSE_METRICS) whose words the sentence reuses (two significant words, Felix's overlap test) |
| status_words | status_in_allowed_values.rb | a headline whose status tag is not in the fixed list, or a status word outside it ("fixed", "resolved", ...) |
| banned_claims | (ours: banned_claims.json) | a banned term for the audience |

Cards from a check not yet on typed facts are checked untyped: each line is a part, the headline and the "What we
checked" line are required, and only status_words and banned_claims run. The other rules are recorded as NOT CHECKED
for that card, never as passed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from common import check_banned
from facts import CAUSE_METRICS, Fact, Registry, as_dt

HERE = Path(__file__).resolve().parent
_STATUS = json.loads((HERE / "templates.json").read_text(encoding="utf-8"))["status"]
STATUS_TAGS = tuple(f"[{v}]" for v in _STATUS.values())

TYPED_RULES = ("fact_ids_resolve", "one_as_of", "subject_matches", "no_bare_numbers", "cause_requires_fact",
               "status_words", "banned_claims")
UNTYPED_RULES = ("status_words", "banned_claims")


@dataclass
class Claim:
    text: str
    about: dict
    cites: list[str] = field(default_factory=list)


@dataclass
class Part:
    name: str
    claims: list[Claim]
    required: bool = False


@dataclass
class Card:
    check: str  # contract id, e.g. BC-DO-11 (banned-claims groups are per contract)
    audience: str  # 'client' or 'internal' (the support note)
    as_of: str
    parts: list[Part]
    typed: bool = True


@dataclass
class Outcome:
    kept: list[Part]
    dropped: list[dict]
    required_dropped: list[str]
    not_checked: list[str]

    @property
    def failed(self) -> bool:
        return bool(self.required_dropped)

    def record(self) -> dict:
        return {"parts": len(self.kept) + len(self.dropped), "kept": len(self.kept), "dropped": self.dropped,
                "required_dropped": self.required_dropped, "failed": self.failed, "not_checked": self.not_checked}


# ------------------------------------------------------------------------------------------------ helpers

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
STOP = {"the", "a", "an", "and", "or", "of", "for", "with", "on", "in", "to", "from", "their", "they", "is", "are",
        "was", "were", "than", "that", "this", "it", "its", "be", "by", "at", "as"}
# A unit word after a number names the subject the number counts. Values: subject kinds or metrics it may count.
UNIT_WORDS = {
    "customer": {"customer"}, "customers": {"customer"},
    "load": {"load"}, "loads": {"load"}, "update": {"load"}, "updates": {"load"}, "file": {"load"}, "files": {"load"},
    "row": {"refused_lines"}, "rows": {"refused_lines"}, "line": {"refused_lines"}, "lines": {"refused_lines"},
    "order": {"order"}, "orders": {"order"}, "item": {"item"}, "items": {"item"}, "product": {"item"},
    "products": {"item"}, "picture": {"item"}, "pictures": {"item"},
    "percent": {"share"},
}
CONTEXT_KINDS = ("org", "feed")  # Felix's CONTEXT_KINDS role: context a claim may cite whatever it is about


def value_forms(fact: Fact) -> set[str]:
    """Every way a fact's value may be written in a sentence (the digit runs it can account for)."""
    v = fact.value
    forms: set[str] = set()
    if isinstance(v, bool):
        return forms
    if isinstance(v, int):
        forms |= {str(v), f"{v:,}"}
    elif isinstance(v, float):
        forms |= {repr(v), f"{v:.1f}", f"{v:.0f}", f"{v:,.0f}"}
        if 0 <= v <= 1 and fact.metric == "share":
            forms |= {str(round(100 * v)), f"{100 * v:.1f}"}
    else:
        text = str(v)
        forms |= set(_NUM.findall(text))
        try:
            d = as_dt(text)
            forms |= {str(d.day), str(d.year), f"{d:%H:%M}", f"{d.hour}", f"{d.minute:02d}"}
        except ValueError:
            pass
    return {f.strip(",") for f in forms if f}


def numbers_in(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0).rstrip(",."), m.start(), m.end()) for m in _NUM.finditer(text)]


def unit_words(text: str, end: int) -> list[str]:
    """The run of unit words right after a number: '259 customer updates' -> ['customer', 'updates']."""
    out = []
    for w in re.findall(r"[A-Za-z]+", text[end:end + 60]):
        if w.lower() not in UNIT_WORDS:
            break
        out.append(w.lower())
    return out


def unit_problem(run: list[str], f: Fact) -> str | None:
    """The last unit word is the head noun and must name the fact's subject; a plural before it is a second unit
    ('259 customers loads'), while a singular before it is a modifier ('252 customer updates')."""
    if not run:
        return None
    own = {f.subject_kind, f.metric}
    head, before = run[-1], run[:-1]
    if not UNIT_WORDS[head] & own:
        return head
    for w in before:
        if w.endswith("s") and not UNIT_WORDS[w] & own:
            return f"{w} {head}"
    return None


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP]


# ------------------------------------------------------------------------------------------------ the rules

def fact_ids_resolve(claim: Claim, reg: Registry, card: Card) -> str | None:
    missing = [c for c in claim.cites if c not in reg]
    return f"missing fact ids: {', '.join(missing)}" if missing else None


def one_as_of(claim: Claim, reg: Registry, card: Card) -> str | None:
    limit = as_dt(card.as_of)
    late = []
    for fid in claim.cites:
        f = reg[fid]
        if not f:
            continue
        end = f.period.get("to") or f.period["as_of"]
        if max(as_dt(end), f.as_of) > limit:
            late.append(f"{fid} (as of {f.period['as_of']})")
    return f"fact newer than the card's as-of {card.as_of}: {', '.join(late)}" if late else None


def subject_matches(claim: Claim, reg: Registry, card: Card) -> str | None:
    about = claim.about or {}
    if "kind" not in about:
        return "about required"
    nums = [reg[c] for c in claim.cites if reg[c] and reg[c].numeric]
    for f in nums:
        if f.subject_kind in CONTEXT_KINDS:
            continue
        if f.subject_kind != about["kind"] or (about.get("name") and f.subject_name and
                                               str(f.subject_name) != str(about["name"])):
            return f"subject mismatch for {f.id}: {f.subject_kind} {f.subject_name}, claim is about {about}"
    for f in nums:  # the unit word after each written number must name the fact's own subject
        forms = value_forms(f)
        for tok, _s, e in numbers_in(claim.text):
            if tok in forms:
                unit = unit_problem(unit_words(claim.text, e), f)
                if unit:
                    return f"unit '{unit}' on {f.id}, a count of {f.metric if f.metric == 'refused_lines' else f.subject_kind}"
    scopes: dict[str, set] = {}
    for f in nums:
        if f.metric != "total" and f.subject_kind not in CONTEXT_KINDS:
            scopes.setdefault(f.subject_kind, set()).add(f.scope)
    mixed = {k: sorted(v) for k, v in scopes.items() if len(v) > 1}
    return f"two scopes of one subject in one claim: {mixed}" if mixed else None


def no_bare_numbers(claim: Claim, reg: Registry, card: Card) -> str | None:
    text = _YEAR.sub("", claim.text)
    for fid in claim.cites:
        f = reg[fid]
        if f and f.metric == "code":
            text = re.sub(re.escape(str(f.value)), "", text, flags=re.I)
    allowed: set[str] = set()
    for fid in claim.cites:
        if reg[fid]:
            allowed |= value_forms(reg[fid])
    bare = [tok for tok, _s, _e in numbers_in(text) if tok not in allowed and tok.replace(",", "") not in allowed]
    return f"bare number outside cited facts: {', '.join(bare)}" if bare else None


CAUSAL = [re.compile(p, re.I) for p in (
    r"\bbecause\b", r"\bdue to\b", r"\bcaused by\b", r"\bas a result\b", r"\bthe reason\b", r"\bwhich is why\b",
    r"\bthat'?s why\b", r"\bso that\b", r"\bleads? to\b", r"\bresult(?:s|ed)? in\b")]
DENIAL = [re.compile(p, re.I) for p in (
    r"reason isn'?t", r"reason is not", r"reason unknown", r"no reason", r"don'?t know why", r"not checked")]


def cause_requires_fact(claim: Claim, reg: Registry, card: Card) -> str | None:
    text = claim.text
    if any(p.search(text) for p in DENIAL) or not any(p.search(text) for p in CAUSAL):
        return None
    hay = text.lower()
    for fid in claim.cites:
        f = reg[fid]
        if not f or f.metric not in CAUSE_METRICS:
            continue
        significant = [w for w in words(str(f.value)) if len(w) > 3]
        if sum(1 for w in set(significant) if w in hay) >= 2:
            return None
    return "unsupported causal explanation"


FORBIDDEN_STATUS = [re.compile(p, re.I) for p in (
    # Status claims, not verbs about an action: "is fixed" fails, "can't be fixed by renaming" (PX1) passes. The
    # broader "\bfixed\b" dropped that PX1 line on 2026-11-04 (a finding: evals/RESULT_v0.26.md).
    r"\b(?:is|are|was|were|been|now|got)\s+(?:fixed|resolved)\b", r"\b(?:fixed|resolved)\s+now\b",
    r"\bhealthy\b", r"\ball good\b", r"\ball clear\b", r"\bworking again\b", r"\bback to normal\b")]


def status_words(claim: Claim, reg: Registry, card: Card, *, headline: bool = False) -> str | None:
    text = claim.text.strip()
    if headline and text.startswith("[") and not text.startswith(STATUS_TAGS):
        return f"status tag not in the fixed list: {text.split(']')[0]}]"
    body = text[len(next((t for t in STATUS_TAGS if text.startswith(t)), "")):] if headline else text
    hit = next((p.pattern for p in FORBIDDEN_STATUS if p.search(body)), None)
    return f"status word outside the fixed list ({hit})" if hit else None


def banned_claims(claim: Claim, reg: Registry, card: Card) -> str | None:
    hits = check_banned(claim.text, card.check, audience=card.audience)
    return f"banned: {'; '.join(hits)}" if hits else None


RULES = {"fact_ids_resolve": fact_ids_resolve, "one_as_of": one_as_of, "subject_matches": subject_matches,
         "no_bare_numbers": no_bare_numbers, "cause_requires_fact": cause_requires_fact,
         "status_words": status_words, "banned_claims": banned_claims}


def first_failure(claim: Claim, reg: Registry, card: Card, names: tuple[str, ...], headline: bool) -> tuple | None:
    for name in names:
        rule = RULES[name]
        detail = rule(claim, reg, card, headline=headline) if name == "status_words" else rule(claim, reg, card)
        if detail:
            return name, detail
    return None


def check(card: Card, reg: Registry | None = None, rules: tuple[str, ...] | None = None) -> Outcome:
    """Run the rules over every claim; drop each part with a failing claim; count; fail on a required drop."""
    reg = reg if reg is not None else Registry()
    names = rules or (TYPED_RULES if card.typed else UNTYPED_RULES)
    unknown = [n for n in names if n not in RULES]
    if unknown:
        raise ValueError(f"unknown claim rules: {unknown}")
    kept, dropped, req = [], [], []
    for i, part in enumerate(card.parts):
        fail = None
        for j, claim in enumerate(part.claims):
            hit = first_failure(claim, reg, card, names, headline=(i == 0 and j == 0))
            if hit:
                fail = {"part": part.name, "claim": claim.text, "rule": hit[0], "detail": hit[1]}
                break
        if fail:
            dropped.append(fail)
            if part.required:
                req.append(part.name)
        else:
            kept.append(part)
    not_checked = [] if card.typed else [r for r in TYPED_RULES if r not in names]
    return Outcome(kept, dropped, req, not_checked)


def untyped(check_id: str, audience: str, as_of: str, text: str) -> Card:
    """A rendered card or note from a check not yet on typed facts: one part per line. Required: the headline and
    the 'What we checked' line (CONTRACT invariant: every check states N of M). Note headers are skipped."""
    parts = []
    lines = [x for x in text.split("\n") if x.strip()]
    for i, line in enumerate(lines):
        if line.startswith("For SuperCat support"):
            continue
        name = "headline" if i == 0 and audience == "client" else ("checked" if line.startswith("What we checked")
                                                                      else f"line{i}")
        body = re.sub(r"^(?:- |\d+\. )", "", line)
        parts.append(Part(name, [Claim(body, {})], required=name in ("headline", "checked")))
    return Card(check_id, audience, as_of, parts, typed=False)


def render(parts: list[Part]) -> list[str]:
    return [" ".join(c.text for c in p.claims) for p in parts]
