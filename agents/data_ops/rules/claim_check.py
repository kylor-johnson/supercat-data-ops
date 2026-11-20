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
| quantifier_covers_set | (ours: main track step 1) | "every", "all", "only" without a count and a total of the claim's own subject and scope, equal and above 0; "only <N>" without that count N from a source that counts the whole set; "none", "never", "no <noun>" without a 0 count of that subject from a source that counts the whole set (import log, live table, audit log) |

quantifier_covers_set trusts the claim's about.scope: a sentence about orders sent, tagged with scope 'received', gets
past it. That is why the order headlines were reworded (plan/LOCKED.md items 17 and 19) rather than re-tagged. A
claim that states a limit (NOT CHECKED, "can't see", "isn't in this check") claims nothing about the set and is not
judged by it. It drops a part only on a check whose check.yml lists it in claim_rules (enforced); on any other typed
card each sentence it can't back is kept and recorded (Outcome.quantifiers, "not covered: ..."), counted on the run,
never passed: the checks that cite no count for their "every" and "none" yet (main track step 1's finding). On untyped
cards it can't run: the outcome lists every quantifier sentence it saw
(Outcome.quantifiers) and records the rule as NOT CHECKED, never as passed.

A support note must carry its not-checked part (main track step 1; plan/LOCKED.md item 3): a note card lists
`not_checked` in `needs`, and a needed part that is absent fails the card ("not_checked (absent)"), the same as a
dropped required part. On an untyped note a line is that part only when it is word for word a line the check.yml
declares, so a reworded line counts as absent; a case with no check.yml (no rule today) is matched on the words
NOT CHECKED or "can't see" instead, and says so in its record.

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
               "status_words", "banned_claims", "quantifier_covers_set")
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
    needs: tuple = ()  # part names that must be present at all (a support note: "not_checked")


@dataclass
class Outcome:
    kept: list[Part]
    dropped: list[dict]
    required_dropped: list[str]
    not_checked: list[str]
    quantifiers: list[str] = field(default_factory=list)  # untyped: the quantifier sentences the rule couldn't judge

    @property
    def failed(self) -> bool:
        return bool(self.required_dropped)

    def kept_card(self, card: "Card") -> "Card":
        """Hardening rule 2: the card as written after a drop, its kept parts only. A dropped sentence goes; the
        finding stays (the check writes it for support, and common.finish names the sentence and the rule)."""
        return Card(card.check, card.audience, card.as_of, list(self.kept), card.typed, ())

    def record(self) -> dict:
        return {"parts": len(self.kept) + len(self.dropped), "kept": len(self.kept), "dropped": self.dropped,
                "required_dropped": self.required_dropped, "failed": self.failed, "not_checked": self.not_checked,
                **({"quantifiers_not_checked": self.quantifiers} if self.quantifiers else {})}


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
# Felix's CONTEXT_KINDS role: context a claim may cite whatever it is about. Loads are context too ("Customer A was
# left out of the last 2 updates"); a load count with the wrong unit word is still caught by the unit check.
CONTEXT_KINDS = ("org", "feed", "load")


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
    out, pos = [], end
    while True:  # consecutive words separated by spaces only: punctuation or a number ends the run
        m = re.match(r"[ \t]+([A-Za-z]+)\b", text[pos:])
        if not m or m.group(1).lower() not in UNIT_WORDS:
            return out
        out.append(m.group(1).lower())
        pos += m.end()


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
    for tok, _s, e in numbers_in(claim.text):  # the unit word after a written number must name its fact's subject
        owners = [f for f in nums if tok in value_forms(f)]
        run = unit_words(claim.text, e)
        if owners and run and all(unit_problem(run, f) for f in owners):  # two facts may share a value ("1 row (1 customer)")
            f = owners[0]
            return (f"unit '{unit_problem(run, f)}' on {f.id}, a count of "
                    f"{f.metric if f.metric == 'refused_lines' else f.subject_kind}")
    if about.get("scope"):  # a claim that names its scope cites only counts of that scope (totals excepted)
        off = [f.id for f in nums if f.subject_kind == about["kind"] and f.metric != "total" and f.scope != about["scope"]]
        if off:
            return f"scope {about['scope']} claim cites {', '.join(off)}"
    for s in (f for f in nums if f.metric == "share"):  # a share is a share of its own scope: never beside another
        other = [f.id for f in nums if f.subject_kind == s.subject_kind and f.metric not in ("share", "total")
                 and f.scope != s.scope]
        if other:
            return f"share {s.id} ({s.scope}) beside {', '.join(other)} of another scope"
    return None


def no_bare_numbers(claim: Claim, reg: Registry, card: Card) -> str | None:
    text = _YEAR.sub("", claim.text)
    codes = sorted({str(reg[fid].value) for fid in claim.cites if reg[fid] and reg[fid].metric == "code"}, key=len,
                   reverse=True)  # longest first: "F22-O10-1" before "F22-O1", or a stray digit is left behind
    for code in codes:  # at its edges only: a short code ("1") must not eat the digits of a date or a count
        text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(code) + r"(?![A-Za-z0-9])", "", text, flags=re.I)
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
    text = unquoted(claim, reg)  # the log's own words ("This may lead to ...") aren't our cause; ours between them are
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


COUNTED = ("orders?|rows?|lines?|customers?|items?|products?|pictures?|loads?|files?|updates?|collections?|"
           "feeds?|reps?")
UNIVERSAL = re.compile(r"\b(every|all|only)\b", re.I)
LABEL = r"(?:numbers?|codes?|names?|levels?|types?|counts?)"  # "no customer number" is a label, not a set
ZERO = re.compile(rf"\b(none|never)\b|\b(no)\s+(?:[a-z]+\s+)?(?=(?:{COUNTED})\b(?!\s+{LABEL}\b))", re.I)
FREQUENCY = re.compile(r"\bevery\s+(?:\d[\d,]*|few)\s+(?:minutes?|hours?|days?|weekdays?|weeks?|months?|years?)\b",
                       re.I)  # a schedule ("every 2 hours"); "every day this month" stays a claim over days
# Hardening (review round 1, fix 2): each quoted span on its own, never first quote to last, so our own words between
# two quoted spans are still judged. Log text that holds quotes of its own (an ERP's JSON) is marked where the note is
# built: a cited fact whose metric is one of LOG_METRICS is the log's words, and its exact text is blanked first.
QUOTED = re.compile(r'"[^"\n]*"')
LOG_METRICS = ("export_error", "refusal_line", "issue_pattern")


def unquoted(claim: "Claim", reg) -> str:
    """The claim's own words. Review rounds 1, 2 and 4: cited log text (LOG_METRICS facts) is blanked only where it
    sits whole in quotes ("<value>") or parentheses ("(<value>)"), never elsewhere in the sentence; then each quoted span on its own. If a quote is left
    unpaired, nothing more is blanked: the whole sentence is judged."""
    text = claim.text
    for fid in claim.cites:
        f = reg[fid] if reg is not None else None
        if f and f.metric in LOG_METRICS and isinstance(f.value, str) and f.value.strip():
            for v in (f.value, re.sub(r" {2,}", " ", f.value).strip()):  # common.fill collapses runs of spaces
                text = text.replace(f'"{v}"', " ").replace(f"({v})", " ")  # quoted, or a parenthetical
    if text.count('"') % 2:
        return text
    return QUOTED.sub(" ", text)


STATES_A_LIMIT = re.compile(r"(?i:not checked)|\bcan(?:'|no)t see\b|isn't in this check|aren't in this check|^Serves:")
WHOLE_SET = ("import_log", "live_table", "audit_log")
INSTRUCTION_PARTS = ("self_serve", "steps", "ask", "we_do", "question")  # what to do, not a claim about a set
_SKIP = {"other", "of", "the", "your", "these", "those", "its", "their", "this", "that", "one", "single", "but"}


def quantifiers_in(text: str) -> list[tuple[str, str]]:
    """The quantifiers a sentence uses as a claim about a set, each with the noun it governs ('' when none follows).
    A stated limit, and a frequency ("every 2 hours", "every day"), are not claims about a set."""
    if STATES_A_LIMIT.search(text):
        return []
    body = FREQUENCY.sub(" ", re.sub(r"^\[[^\]]*\]\s*", "", text.strip()))
    if body.count('"') % 2 == 0:  # hardening: a log's quoted words are not our claim; an unpaired quote blanks nothing
        body = QUOTED.sub(" ", body)
    out = []
    for m in list(UNIVERSAL.finditer(body)) + list(ZERO.finditer(body)):
        if m.group(0).lower() == "only" and (re.search(r"\b(?:the|an?|its|their|your)\s+$", body[:m.start()], re.I)
                                             or re.match(r"\s+(?:until|when|if|after|before|once|while|for|to|in|on|at|"
                                                         r"by|as|because|then)\b", body[m.end():], re.I)):
            continue  # "the only count" (an adjective), "support only until they repeat" (an adverb): not a set
        word = (m.group(1) or m.group(2) or m.group(0)).lower() if m.lastindex else m.group(0).lower()
        ahead = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z']*|\d[\d,]*", body[m.end():])[:8]
                 if w.lower() not in _SKIP and not w[0].isdigit()]
        noun = next((w for w in ahead[:3] if w in UNIT_WORDS), ahead[0] if ahead else "")
        if word == "only" and re.match(r"\s+\d", body[m.end():]):
            word = "only_n"  # "only 2 orders": a complete count, not N of N
        out.append((word, noun))
    return out


def _subject(noun: str, about: dict) -> tuple[set, bool]:
    """The subject kinds or metrics a quantified noun counts (UNIT_WORDS); the claim's about.kind when the noun
    names none. The bool says whether the claim's scope applies (only when the noun is the claim's own subject)."""
    kinds = UNIT_WORDS.get(noun)
    if not kinds:
        return {about.get("kind")}, True
    return set(kinds), about.get("kind") in kinds


def quantifier_covers_set(claim: Claim, reg: Registry, card: Card) -> str | None:
    found = quantifiers_in(unquoted(claim, reg))
    if not found:
        return None
    about = claim.about or {}
    nums = [reg[c] for c in claim.cites if reg[c] and reg[c].numeric]
    for word, noun in found:
        kinds, own_scope = _subject(noun, about)
        scope = about.get("scope") if own_scope else None
        own = [f for f in nums if (f.subject_kind in kinds or f.metric in kinds) and (scope is None or f.scope == scope)]
        what = f"{noun or about.get('kind')} {scope or ''}".strip()
        if word == "only_n":
            n = re.match(r"\s+(\d[\d,]*)", claim.text[claim.text.lower().find("only") + 4:])
            want = int(n.group(1).replace(",", "")) if n else None
            if not any(f.value == want and f.metric != "total" and f.source in WHOLE_SET for f in own):
                return f"'only {want}' needs that count of {what} from a source that counts the whole set"
        elif word in ("every", "all", "only"):
            totals = [f for f in own if f.metric == "total"]
            counts = [f for f in own if f.metric != "total"]
            if not any(t.value > 0 and any(c.value == t.value for c in counts) for t in totals):
                have = ", ".join(f"{f.id}={f.value} ({f.metric}, {f.scope})" for f in own) or "no count of that subject"
                return f"'{word}' needs N of N {what}, above 0; cites {have}"
        elif not any(f.value == 0 and f.metric != "total" and f.source in WHOLE_SET for f in own):
            return f"'{word}' needs a 0 count of {what} from a source that counts the whole set"
    return None


RULES = {"fact_ids_resolve": fact_ids_resolve, "one_as_of": one_as_of, "subject_matches": subject_matches,
         "no_bare_numbers": no_bare_numbers, "cause_requires_fact": cause_requires_fact,
         "status_words": status_words, "banned_claims": banned_claims,
         "quantifier_covers_set": quantifier_covers_set}


_ENFORCED: dict = {}


def quantifier_enforced(check_id: str) -> bool:
    """True when the card's check.yml lists quantifier_covers_set in claim_rules (rules/checks.py)."""
    if check_id not in _ENFORCED:
        import checks

        folder = checks.check_of(check_id) or check_id
        path = checks.CHECKS / folder / "check.yml"
        _ENFORCED[check_id] = path.is_file() and "quantifier_covers_set" in (checks.load(path).get("claim_rules") or [])
    return _ENFORCED[check_id]


def first_failure(claim: Claim, reg: Registry, card: Card, names: tuple[str, ...], headline: bool,
                  part: str = "") -> tuple | None:
    for name in names:
        if name == "quantifier_covers_set" and (part in INSTRUCTION_PARTS or not quantifier_enforced(card.check)):
            continue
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
            hit = first_failure(claim, reg, card, names, headline=(i == 0 and j == 0), part=part.name)
            if hit:
                fail = {"part": part.name, "claim": claim.text, "rule": hit[0], "detail": hit[1]}
                break
        if fail:
            dropped.append(fail)
            if part.required:
                req.append(part.name)
        else:
            kept.append(part)
    present = {p.name for p in card.parts}
    req += [f"{n} (absent)" for n in card.needs if n not in present]
    not_checked = [] if card.typed else [r for r in TYPED_RULES if r not in names]
    if "quantifier_covers_set" not in names:  # untyped: the rule can't run; every quantifier sentence is listed
        quants = [c.text for p in card.parts for c in p.claims if p.name not in INSTRUCTION_PARTS and quantifiers_in(c.text)]
    elif not quantifier_enforced(card.check):  # typed, not enforced: kept, recorded as not covered, never passed
        quants = [f"not covered: {c.text} ({d})" for p in card.parts if p.name not in INSTRUCTION_PARTS
                  for c in p.claims for d in [quantifier_covers_set(c, reg, card)] if d]
    else:
        quants = []
    return Outcome(kept, dropped, req, not_checked, quants)


_SAYS = re.compile(r"NOT CHECKED|\bcan't see\b|^We couldn't check:")  # PLAIN_OUTPUT: the note's plain line counts


def untyped(check_id: str, audience: str, as_of: str, text: str, declared: list[str] | None = ()) -> Card:
    """A rendered card or note from a check not yet on typed facts: one part per line. Required: the headline and
    the 'What we checked' line (CONTRACT invariant: every check states N of M). Note headers are skipped. A note
    (audience 'internal') needs its not-checked part: a line equal to one of `declared` (the check.yml's lines), or,
    with declared=None (no check.yml for this case), a line that says NOT CHECKED or "can't see"."""
    parts = []
    lines = [x for x in text.split("\n") if x.strip()]
    for i, line in enumerate(lines):
        if line.startswith("For SuperCat support"):
            continue
        name = "headline" if i == 0 and audience == "client" else ("checked" if line.startswith("What we checked")
                                                                      else f"line{i}")
        body = re.sub(r"^(?:- |\d+\. )", "", line)
        if audience == "internal" and (body in (declared or ()) or (declared is None and _SAYS.search(body))):
            name = "not_checked"
        parts.append(Part(name, [Claim(body, {})], required=name in ("headline", "checked", "not_checked")))
    needs = ("not_checked",) if audience == "internal" else ()
    return Card(check_id, audience, as_of, parts, typed=False, needs=needs)


def render(parts: list[Part]) -> list[str]:
    return [" ".join(c.text for c in p.claims) for p in parts]
