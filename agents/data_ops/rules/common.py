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
    record_line: str = ""  # the run record's line for this run, clean or not (plan/LOCKED.md items 1 and 2; finish())
    conditions: set = field(default_factory=set)  # what holds for this org, for check.yml's not_checked `when:` (finish())
    cover: dict | None = None  # hardening rule 1: a read that hit its LIMIT (load_ledger.coverage); finish() says so
    record_extra: list = field(default_factory=list)  # lines a check adds to its run-record line and support note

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
                    **({"run_record_line": self.record_line} if self.record_line else {}),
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


# LOCKED 45 (2026-11-11) and COMMUNICATION.md: every client card and every support output has three parts, in this
# order: what is wrong (the thing by name), why it matters (what it costs, said for this finding), how to fix it (their
# steps, or the one reply that has us do it). The card's question and reply come last. Sources, counts, "What we
# checked" and every other line go under "Proof:", which finish() moves into the support note, folded. The old layouts
# (card, card2, card3, card5) keep their signatures and all write this one shape.
WRONG, WHAT, MATTERS, FIX, PROOF = "What's wrong:", "What happened:", "Why it matters:", "How to fix it:", "Proof:"
COULDNT = "We couldn't check:"


def shape(kind: str, headline: str, *, wrong: list[str] | None = None, items: list[str] | None = None,
          matters: list[str] | None = None, steps: list[str] | None = None, we_do: list[str] | None = None,
          asks: list[str] | None = None, question: str = "", proof: list[str] | None = None,
          ours: list[str] | None = None) -> str:
    """The three-part output (LOCKED 45). A part with nothing true to say is left out, never filled. A finding says
    "What's wrong:", anything else "What happened:". Refuses any unfilled fact."""
    parts = [headline, *(wrong or []), *(items or []), *(matters or []), *(steps or []), *(we_do or []),
             *(asks or []), question, *(proof or [])]
    left = [m.group(0) for p in parts for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in card: {left}")
    lines = [f"[{_TEMPLATES['status'][kind]}] {headline.rstrip('.')}."]
    wrong = [w for w in (wrong or []) if w]
    if wrong or items:
        lines.append(f"{WRONG if kind in ('alert', 'question') else WHAT} {' '.join(wrong)}".rstrip())
        lines += [f"- {x}" for x in (items or []) if x]
    matters = [m for m in (matters or []) if m]
    if matters:
        lines.append(f"{MATTERS} {' '.join(matters)}")
    steps = [x for x in (steps or []) if x]
    we_do = [x for x in (we_do or []) if x]
    if steps or we_do:
        lines.append(FIX if len(steps) != 1 or we_do else f"{FIX} {steps[0]}")
        if len(steps) > 1 or we_do:
            lines += [f"{i}. {x}" for i, x in enumerate(steps, 1)]
        if we_do:
            lines.append(_TEMPLATES["sections"]["we_do_v3"] + " " + " ".join(we_do))
    ours = [x for x in (ours or []) if x]
    if ours:  # SuperCat's own part (LOCKED 40): what we do, never a step for the client
        lines.append("On our side: " + " ".join(ours))
    lines += [f"{i}. {a}" if len(asks) > 1 else a for i, a in enumerate(asks or [], 1) if a]
    if question:
        lines.append(question)
    proof = [x for x in (proof or []) if x]
    if proof:
        lines.append(PROOF)
        lines += [x if x.startswith("- ") else f"- {x}" for x in proof]
    return "\n".join(lines)


def _checked_line(checked: str) -> list[str]:
    return [f"What we checked: {checked}"] if checked else []


def card(kind: str, headline: str, body: list[str], steps: list[str] | None = None, rows: list[str] | None = None,
         rows_title: str = "", tail: list[str] | None = None, checked: str = "") -> str:
    """The v1 card's arguments, written in the three-part shape (LOCKED 45)."""
    return shape(kind, headline, wrong=body, items=rows, steps=steps,
                 proof=[*(tail or []), *_checked_line(checked)])


def card2(kind: str, headline: str, *, happened: list[str], found: list[str] | None = None,
          ask: list[str] | None = None, self_serve: list[str] | None = None, we_do: list[str] | None = None,
          tail: list[str] | None = None, checked: str, means: list[str] | None = None,
          proof: list[str] | None = None) -> str:
    """The v2 card's arguments (plan/history/CARD_V2.md), written in the three-part shape (LOCKED 45): what happened and
    what we found are what's wrong; means is why it matters; the steps, what we do on a yes and the yes/no asks are how
    to fix it; everything else and What we checked go under Proof."""
    if we_do and not ask:
        raise ValueError("a promise on 'yes' needs a question to say yes to")
    return shape(kind, headline, wrong=happened, items=found, matters=means, steps=self_serve, we_do=we_do, asks=ask,
                 proof=[*(proof or []), *(tail or []), *_checked_line(checked)])


def card3(kind: str, headline: str, line: str, question: str, *, found_title: str = "", found: list[str] | None = None,
          self_serve: list[str] | None = None, we_do: list[str] | None = None, tail: list[str] | None = None,
          checked: str, means: list[str] | None = None, proof: list[str] | None = None) -> str:
    """The wireframe card's arguments (Kylor 2026-11-03), written in the three-part shape (LOCKED 45)."""
    return shape(kind, headline, wrong=[line], items=found, matters=means, steps=self_serve, we_do=we_do,
                 question=question, proof=[*(proof or []), *(tail or []), *_checked_line(checked)])


def card5(kind: str, headline: str, line: str, question: str = "", *, happened: list[str] | None = None,
          means: list[str] | None = None, self_serve: list[str] | None = None, we_do: list[str] | None = None,
          source: list[str] | None = None, ours: bool = False, source_ours: bool | None = None,
          tail: list[str] | None = None, checked: str, proof: list[str] | None = None) -> str:
    """LOCKED 40's five parts, written in LOCKED 45's three: what happened is what's wrong; what it means is why it
    matters; fix it yourself, approve and we fix it, and at the source (or on SuperCat's side) are how to fix it, the
    source as the last step (45(a)). An offer to fix it needs the question to say yes to."""
    if we_do and not question:
        raise ValueError("an offer to fix it needs a question to say yes to")
    side_ours = ours if source_ours is None else source_ours
    return shape(kind, headline, wrong=[line] if line else [], items=happened, matters=means,
                 steps=[*(self_serve or []), *([] if side_ours else (source or []))], we_do=we_do, question=question,
                 ours=source if side_ours else None, proof=[*(proof or []), *(tail or []), *_checked_line(checked)])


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
    """The template contract a run's sentences came from. Two checks (RV1, DO-06) write sentences, not templates: their
    record says so (moved here from rules/run_live.py at the hardening, so every runner writes the same)."""
    if contract not in _TEMPLATES:
        return f"templates v{_TEMPLATES['version']}, {contract}: no template (sentence check)"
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


_CODE: dict = {}


def code_version(repo: Path | None = None) -> dict:
    """The code a run ran on (hardening rule 3, Felix: evidence from one commit isn't proof for another): the commit
    and whether the working tree had changes, read from git once per process and repo. A tree git can't read says so
    ("unknown"), never a guessed commit."""
    import subprocess

    repo = Path(repo or HERE)
    key = str(repo.resolve())
    if key not in _CODE:
        try:
            top = subprocess.run(["git", "-C", key, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                                 check=True).stdout.strip()
            sha = subprocess.run(["git", "-C", top, "rev-parse", "HEAD"], capture_output=True, text=True,
                                 check=True).stdout.strip()
            status = subprocess.run(["git", "-C", top, "status", "--porcelain", "--untracked-files=all"],
                                    capture_output=True, text=True, check=True).stdout.splitlines()
            # a tracked file changed, or an untracked .py (code a run could import) anywhere in the tree (review
            # round 1: an untracked module next to the rules ran unrecorded)
            dirty = [x for x in status if not x.startswith("??") or x.rstrip().endswith(".py")]
            _CODE[key] = {"commit": sha, "tree_changed": bool(dirty)}
        except (OSError, subprocess.CalledProcessError):
            _CODE[key] = {"commit": "unknown", "tree_changed": None}
    return dict(_CODE[key])


def code_words(code: dict) -> str:
    """The code version in words, for a page or a run-record header: 'commit 1a2b3c4d5e6f, tree changed: no'."""
    changed = {True: "yes", False: "no"}.get(code.get("tree_changed"), "unknown")
    return f"commit {str(code.get('commit'))[:12]}, tree changed: {changed}"


def run_record(result: "Result", *, contract: str, org: str, inputs: dict, facts_used: list[str],
               facts: dict, release_id: str, read_status: str = "ok", gaps: list[str] | None = None,
               reads: list[dict] | None = None) -> dict:
    """HC-DO-01 obligation 1: one record per run. Written by the caller to the private folder only. Every record names
    its code version beside the release id (hardening rule 3) and, when the caller has them, the reads it rested on:
    rows returned against each read's LIMIT and the dates covered (hardening rule 1)."""
    return {
        "run_id": "-".join(str(x) for x in (contract, org, (inputs.get("window") or {}).get("from", ""),
                                              (inputs.get("window") or {}).get("to", ""), inputs.get("as_of", "na"))
                           if x).replace(":", "").replace(" ", "_"),
        "release_id": release_id,
        "code": code_version(),
        "reads": reads or [],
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
        "run_record_line": result.record_line,  # LOCKED item 1: the line for this run, clean or not (finish())
        "note_banned_hits": check_banned(result.note, contract, audience="internal") if result.note else [],
        "gaps": gaps or [],
        "quantifiers": quantifier_record(result),
        "action": None,
        "rubric": rubric_record(),
    }


def quantifier_record(result: "Result") -> dict:
    """The quantifier rule on this run (main track step 1): on a typed run it ran on the cards (rules/claim_check.py);
    on an untyped run it can't run, so every quantifier sentence the run wrote is listed and the rule is NOT CHECKED,
    never passed."""
    import claim_check

    if result.cards:  # review round 2: a check that doesn't enforce the rule keeps these sentences; the record lists them
        kept = [q for rec in (result.claims or {}).values() for q in rec.get("quantifiers_not_checked", [])]
        return {"rule": "run on the typed cards" + ("; not enforced for this check, so these are kept, not passed"
                                                    if kept else ""), "sentences": kept}
    text = "\n".join(x for x in (result.answer, result.note) if x)
    said = [ln.lstrip("- ").strip() for ln in text.split("\n") if claim_check.quantifiers_in(ln.lstrip("- "))]
    return {"rule": "NOT CHECKED (untyped output)", "sentences": said}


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


# ---------------------------------------------------------------------------------------------------------------
# The charter's outputs (plan/LOCKED.md items 1 to 3, re-grounding fix 2026-11-06). Every runner calls finish() on a
# rule's Result before it is scored, printed or recorded; the golden set's hand answers are the same transform of the
# old answers (evals/REGROUND_CHANGES.md).
#   run record    one line per load and per order run, clean or not: the main product, for Kylor and support
#   support note  only when there is something to explain: a finding, a check that couldn't run, an earlier problem
#                 now recovered, a removal marked intended, something set aside, a line on what we can't see
#   client card   a design only Kylor reads; only a finding the client can act on, with its one question
# A clean run is its run-record line and nothing else: no card, no note, no tag.

CHARTER_OUTPUTS = True

RECORD_TITLES = {  # the run record's name for each check, by rule key (run_rules.RULES) or pair id
    "DO-01": "Orders to the ERP", "BC-DO-01-L5": "Orders to the ERP", "BC-DO-01-L4": "Orders held back from the ERP",
    "DO-02": "ERP refusals", "DO-04": "Drafts submitted with no order", "DO-06": "Files refused whole",
    "BC-DO-12": "Order email recipients", "BC-DO-10": "Order replays past the window", "DO-12": "Customer price codes",
    "DO-13": "Prices on visible levels", "DO-14": "Products file against the live catalog",
    "RV1": "Loads with refused lines or warnings", "EL1": "Every load", "CO1": "Rows outside the catalog", "BC-DO-05": "Pictures an import failed",
    "BC-DO-06": "Orders sent and stored", "BC-DO-07": "Reps' app builds", "BC-DO-08": "Inventory files",
    "BC-DO-09": "Feeds still arriving", "BC-DO-11": "Customers loaded", "MS-B7": "ERP account status",
    "MS-S1d": "Shared load failures", "MS-S2a": "Products file from the right org", "MS-S2b": "Stock removals",
    "MS-S5b": "Filter chips", "MS-S5c": "Price levels",
}
STATUS_LINE = {ALERT: "finding", NOTHING: "clean", NOT_CHECKED: "NOT CHECKED"}
_TAG = re.compile(r"^\[(?:All good|Nothing found)\] ")
_DROP_LINES = ("Nothing to do here.", "Details:", "Proof:")
_PART_LABEL = re.compile(r"^(What's wrong|What happened|Why it matters|How to fix it):\s*")
# A clean run keeps a support note only when there is something to explain (plan/LOCKED.md item 16, narrowing item
# 1's list): a ticket about what this run checked, an earlier problem now recovered, a removal or period marked
# intended, or a part of the check that couldn't run. What it didn't check is never a reason by itself: those lines go
# on its run-record line (main track step 1). Answer phrases, by reason:
#   recovered:      "Earlier,", "took turns until"
#   marked intended or set aside by a decision:  "marked as intended", "already reviewed", "left out of this check",
#                   "are left out"
#   ticket:         "in your ticket"
#   couldn't run:   "turned away whole" (an update the check couldn't read), "last ran on", "no regular rhythm"
_EXPLAINS = re.compile(r"Earlier,|took turns until|marked as intended|already reviewed|left out of this check|"
                       r"are left out|turned away whole|in (?:your|the client's) ticket|last ran on|no regular rhythm|skipped whole")
# In the note: the ticket the case serves (its "Serves:" line names it, so it is about this check), or an earlier
# problem now recovered. A ticket mentioned anywhere else in the note is not enough (item 16).
_NOTE_EXPLAINS = re.compile(r"(?im)^- Serves:.*(?:HelpScout #|#\d{4,}|SERV-\d+)|^- Earlier,|\bon a later (?:try|one)\b")
# Checks whose run-record line carries one line per load even on a clean run (main track step 4, EL1: every load of
# every file type has its line; plan/LOCKED.md items 1 and 2 still hold: no card and no note for a clean run).
PER_LOAD_ALWAYS = {"EL1"}
_PER_LOAD = re.compile(r"^- (?:One line per load|[A-Z][a-z]{2} \d{1,2} \d{1,2}:\d{2} )")


def record_title(key: str) -> str:
    return RECORD_TITLES.get(key, key)


def _checked(answer: str, evaluated: int, in_scope: int) -> str:
    m = re.search(r"What we checked: (.+)", answer)
    if m:
        return m.group(1).strip().rstrip(".")
    m = re.search(r"evaluated (\d[\d,]*) of (\d[\d,]*)", answer)
    return f"{m.group(1)} of {m.group(2)}" if m else f"{evaluated:,} of {in_scope:,}"


def record_line(key: str, outcome: str, answer: str, evaluated: int = 0, in_scope: int = 0, note: str = "",
                explained: bool = False) -> str:
    """The run record's line: '<check>: <clean | clean, see the support note | finding | NOT CHECKED>. <what the
    answer says, one line, no tag; a finding gives its headline only>. What we checked: <N of M ...>.' A load check adds one line per load from its note."""
    status = STATUS_LINE.get(outcome, outcome)
    if outcome == ALERT and answer.startswith("[Needs a yes]"):  # LOCKED 39: a confirm-once question, never a finding
        status = "question"
    if outcome == NOTHING and explained:
        status = "clean, see the support note"
    body = []
    lines = answer.split("\n")
    if outcome != NOTHING:  # a finding or a check that couldn't run: its headline; the card or note holds the rest
        head, k = lines[0], 1
        while head.count('"') % 2 and k < len(lines):  # review round 3: never cut a headline inside an open quote
            head, k = f"{head} {lines[k]}", k + 1
        lines = [re.sub(r"^\[[A-Za-z ]+\] ", "", " ".join(head.split()))]
    for ln in lines:
        ln = _TAG.sub("", ln.strip())
        if ln.startswith("- What we checked"):
            continue
        if not ln or ln in _DROP_LINES or ln.startswith("What we checked"):
            continue
        ln = _PART_LABEL.sub("", ln.replace(" Nothing to do here.", ""))
        if not ln:
            continue
        body.append(ln[2:] if ln.startswith("- ") else ln)
    text = " ".join(x if x.endswith((".", ":", "?", ")")) else x + ";" for x in body).rstrip(";")
    line = f"{record_title(key)}: {status}. {text} What we checked: {_checked(answer, evaluated, in_scope)}."
    # a finding from a load check adds its note's one line per load; a clean run stays one line (its loads are
    # counted in What we checked; one line per load for every feed is Skill 1's next item, PATH.md section 3)
    loads = ([x[2:] for x in note.split("\n") if _PER_LOAD.match(x)]
             if outcome != NOTHING or key in PER_LOAD_ALWAYS else [])
    return "\n".join([re.sub(r" {2,}", " ", line).replace(".. ", ". ").replace(";.", "."), *loads])


def explains(answer: str, note: str = "") -> bool:
    return bool(_EXPLAINS.search(answer) or (note and _NOTE_EXPLAINS.search(note)))


def strip_clean(answer: str) -> str:
    """A clean run's answer as a support note: the tag and 'Nothing to do here' removed, its sentences kept."""
    lines = []
    for ln in answer.split("\n"):
        ln = _TAG.sub("", ln)
        if ln.strip() == "Nothing to do here.":
            continue
        ln = ln.replace(" Nothing to do here.", "")
        if _PART_LABEL.sub("", ln.strip()) == "" and ln.strip():
            continue  # a part label left with nothing after it
        lines.append(ln)
    return "\n".join(lines)


def charter_output(key: str, outcome: str, answer: str, audience: str | None, note: str = "", *, evaluated: int = 0,
                   in_scope: int = 0) -> dict:
    """What the charter lets this run write: {audience, answer, note, record_line}. Used on rule output (finish) and
    on the golden set's hand answers (evals/extract/reground_build.py), so both follow one rule."""
    explained = outcome == NOTHING and explains(answer, note)
    line = record_line(key, outcome, answer, evaluated, in_scope, note, explained)
    if outcome == NOTHING and not explained:  # LOCKED item 2: a clean run is its run-record line and nothing else
        return {"audience": "run_record", "answer": line, "note": "", "record_line": line}
    if outcome == NOTHING:  # something to explain: a support note, without the tag
        return {"audience": "support", "answer": strip_clean(answer), "note": note, "record_line": line}
    if outcome == NOT_CHECKED:  # LOCKED item 1: a check that couldn't run is a support note, never a client card
        return {"audience": "support", "answer": answer, "note": note, "record_line": line}
    if audience == "client" and "?" not in answer:  # a client card with no question is support-only (class E)
        return {"audience": "support", "answer": answer, "note": note, "record_line": line}
    return {"audience": audience or "support", "answer": answer, "note": note, "record_line": line}


NOTE_HEAD = "For SuperCat support (not shown to the client):"


def lines_for(key: str | None, conditions=()) -> list[str]:
    """The not-checked lines this run writes: its check's check.yml lines whose conditions hold (rules/checks.py)."""
    import checks

    return checks.not_checked_lines(checks.check_of(key), set(conditions) | ({key} if key else set()))


def add_not_checked(out: dict, lines: list[str]) -> dict:
    """Write the not-checked lines where the charter puts them (plan/LOCKED.md items 3 and 16), in place on a
    charter_output dict: always on the run-record line (its first line, after What we checked); in the support note
    whenever the run writes one (a support output, or the note beside a client card); never on a client card. A line
    already in the note is not written twice."""
    if not lines:
        return out
    head, *loads = out["record_line"].split("\n")
    more = [x for x in lines if x not in head]
    if more:
        head = f"{head} {' '.join(more)}"
    out["record_line"] = "\n".join([head, *loads])
    if out["audience"] == "run_record":
        out["answer"] = out["record_line"]
        return out
    note = out.get("note") or ""
    if not note and out["audience"] == "client":
        note = NOTE_HEAD  # the lines are support's; a client card's note is where they go
    elif not note:
        note = NOTE_HEAD
    new = [x for x in lines if x not in note and x not in out["answer"]]
    if new:
        note = "\n".join([note.rstrip("\n"), *[f"- {x}" for x in new]])
    out["note"] = note if note != NOTE_HEAD else ""
    return out


def cover_line(cov: dict) -> str:
    """Hardening rule 1: the dates a capped read actually covered, said on the run-record line and in the note. A
    check that needs the whole window says NOT CHECKED for the rest; it never speaks for days it didn't read."""
    first, last = day_range(parse_ts(str(cov["from"])), parse_ts(str(cov["to"])))
    what = cov.get("read", "import-log")
    unit = cov.get("unit", "loads")
    days = f", not {cov['days']} days" if cov.get("days") else ""
    return (f"This read covers {first} to {last}{days}: the {what} read returns at most {int(cov['limit']):,} "
            f"{unit}, so what came before {first} is NOT CHECKED.")


def dropped_lines(result: "Result") -> list[str]:
    """Hardening rule 2: each sentence the claim check dropped, with the rule that dropped it. The finding stays; only
    the sentence goes, and support sees which and why."""
    out = []
    for name, rec in (result.claims or {}).items():
        for d in rec.get("dropped") or []:
            where = "client card" if name == "card" and result.audience == "client" else name
            said_ = re.sub(r"\s+", " ", str(d["claim"])).strip()  # one line: the run record splits on newlines
            out.append(f"Dropped from the {where} by the claim check ({d['rule']}: {d['detail']}): \"{said_}\"")
    return out


def add_extra(out: dict, lines: list[str]) -> dict:
    """Lines every output that carries them must show (a capped read's dates, a dropped sentence): on the run-record
    line, and in the support note whenever the run writes one (never on a client card)."""
    lines = [x for x in lines if x]
    if not lines:
        return out
    head, *loads = out["record_line"].split("\n")
    head = " ".join([head, *[x for x in lines if x not in head]])
    out["record_line"] = "\n".join([head, *loads])
    if out["audience"] == "run_record":
        out["answer"] = out["record_line"]
        return out
    note = out.get("note") or NOTE_HEAD
    new = [x for x in lines if x not in note]
    out["note"] = "\n".join([note.rstrip("\n"), *[f"- {x}" for x in new]]) if new else note
    return out


# LOCKED 43(d): every client card carries exactly one reply instruction, drawn from this fixed set, and its support note
# names the next step for each reply it offers (check the data, write a mark, or hand to support).
REPLIES = {
    "Done": "check the data on the next run (the next load, or the order's state)",
    "This is expected": "write a confirm-once mark in the client context record, with who, when and source (LOCKED 34)",
    "These are tests": "write a test-order mark naming those customers only, with who, when and source (LOCKED 34, 43b)",
    "Do it for me": "hand to support: the change is made by a person, only on this yes (the agent writes nothing, "
                    "LOCKED 15)",
    "I'll do it myself": "check the data on the next run",
}
_REPLY_HEADING = re.compile(r'^(Or approve and we fix it \(reply [^)]*\):|If you reply "[^"]*":)')
_REPLY = re.compile(r'\b[Rr]eply "')
_SENTENCE = re.compile(r'(?<=[.?!])\s+(?=[A-Z0-9"])')
NEXT_STEP = "On each reply (LOCKED 43): "
# The same next steps in plain words, for the top of the support note (LOCKED 45b).
REPLIES_PLAIN = {
    "Done": "look at the next file or the order's state to see the problem is gone; the reply alone isn't proof",
    "This is expected": "record their yes in the client's record (who said it, when, and where), naming only what the "
                        "card names",
    "These are tests": "record their yes in the client's record (who, when, where), naming only those customers",
    "Do it for me": "make the change by hand, and only on this yes; the agent changes nothing itself",
    "I'll do it myself": "look at the next file or the order's state to see the problem is gone",
}


def reply_sentences(answer: str) -> list[str]:
    """The sentences of a card that give a reply instruction (a part heading that restates the reply isn't one)."""
    lines = [x for x in answer.split("\n") if not _REPLY_HEADING.match(x.strip())]
    return [s for x in lines for s in _SENTENCE.split(x) if _REPLY.search(s)]


def reply_values(answer: str) -> list[str]:
    """The quoted replies a card offers, in order: every quoted text after the word reply in its reply sentence."""
    out = []
    for s in reply_sentences(answer):
        tail = s[_REPLY.search(s).start():]
        out += [v for v in re.findall(r'"([^"]+)"', tail) if v not in out]
    return out


def next_step_line(answer: str) -> str:
    vals = [v for v in reply_values(answer) if v in REPLIES]
    return (NEXT_STEP + "; ".join(f'"{v}": {REPLIES[v]}' for v in vals) + ".") if vals else ""


def finish(result: "Result", key: str) -> "Result":
    """Apply the charter's outputs to a rule's Result, in place. A typed card that is no longer an output is dropped
    from result.cards, so the claim check checks what is written and nothing else. The check's not-checked lines are
    written on the run-record line and in the support note (add_not_checked), and a typed note card gains them as its
    required not_checked part."""
    out = charter_output(key, result.outcome, result.answer, result.audience, result.note,
                         evaluated=result.evaluated, in_scope=result.in_scope)
    lines = lines_for(key, result.conditions) if CHARTER_OUTPUTS else []
    add_not_checked(out, lines)
    add_extra(out, [cover_line(result.cover) if result.cover else "", *result.record_extra, *dropped_lines(result)])
    if not CHARTER_OUTPUTS:  # item 2 of the fix: the line only; item 3 turns the outputs on with the golden set
        result.record_line = out["record_line"]
        return result
    if out["audience"] == "run_record":  # no card and no note are written
        result.cards.pop("card", None)
        result.cards.pop("note", None)
    elif result.cards and out["note"]:
        _type_not_checked(result, [x for x in lines if x in out["note"]])
    if out["audience"] == "client" and result.outcome == ALERT:  # LOCKED 43(d)
        step = next_step_line(out["answer"])
        if step and step not in (out["note"] or ""):
            out["note"] = ((out["note"] or "For SuperCat support (not shown to the client):") + "\n- " + step)
    plain_outputs(out, plain_lines_for(key, result.conditions) if lines else [])
    result.audience, result.answer, result.note, result.record_line = (out["audience"], out["answer"], out["note"],
                                                                       out["record_line"])
    return result


def plain_lines_for(key: str | None, conditions=()) -> list[str]:
    import checks

    return checks.plain_lines(checks.check_of(key), set(conditions) | ({key} if key else set()))


def split_proof(text: str) -> tuple[str, list[str]]:
    """An output's visible part, and the lines under its "Proof:" heading (LOCKED 45: folded, for support)."""
    head, sep, tail = (text or "").partition("\n" + PROOF + "\n")
    if not sep and (text or "").startswith(PROOF + "\n"):
        head, tail = "", text[len(PROOF) + 1:]
    return head, [x for x in tail.split("\n") if x.strip()] if sep or tail else []


def visible(note: str) -> str:
    """The part of a support note support reads first: everything above its "Proof:" heading."""
    return split_proof(note)[0]


def _first_sentence(text: str) -> str:
    return _TAG_ANY.sub("", text.split("\n")[0]).strip()


_TAG_ANY = re.compile(r"^\[[A-Za-z' ]+\] ")


_VOICE = [(re.compile(r"\bYour reps\b"), "The client's reps"), (re.compile(r"\byour reps\b"), "the client's reps"),
          (re.compile(r"\bYour\b"), "The client's"), (re.compile(r"\byour\b"), "the client's"),
          (re.compile(r"\byou've\b"), "they've"), (re.compile(r"\byou're\b"), "they're"),
          (re.compile(r"\b(with|to|for|tell|tells|ask|give|send|show|let|from|at|and) you\b"), r"\1 the client"),
          (re.compile(r"\bYou\b"), "They"), (re.compile(r"\byou\b"), "they")]


def support_voice(text: str) -> str:
    """A card's sentence as support reads it: the client named, not addressed ("your file" -> "the client's file")."""
    for rx, to in _VOICE:
        text = rx.sub(to, text)
    return text


_EVAL = re.compile(r"\s*\((evaluated \d[\d,]* of [^()]*(?:\([^()]*\)[^()]*)*)\)|:? ?evaluated (\d[\d,]* of \d[\d,]*[^.;]*)")


def sentence_shape(kind: str, text: str, matters: str = "", fix: str = "", head: str = "") -> str:
    """A check that writes one sentence (A2, A3, the older A1 path) in the three-part shape (LOCKED 45b): its count
    ("evaluated N of M", "What we checked") goes under Proof, its status words ("Nothing to report:", "NOT CHECKED:")
    go, and the sentence is the headline."""
    proof = []
    m = re.search(r"\s*What we checked: (.+)$", text)
    if m:
        proof.append(f"What we checked: {m.group(1).rstrip('.')}")
        text = text[:m.start()]
    for mm in list(_EVAL.finditer(text)):
        proof.append("What we checked: " + (mm.group(1) or mm.group(2)).strip())
    text = _EVAL.sub("", text)
    text = support_voice(re.sub(r"^(Nothing to report(?: yet)?|NOT CHECKED): ", "", text.strip()))
    if not text.startswith(("eCat", "iPad")):
        text = text[:1].upper() + text[1:]
    if head:  # a short headline; the sentence is what's wrong
        return shape(kind, head, wrong=[text], matters=[matters] if matters else [], steps=[fix] if fix else [],
                     proof=proof)
    first, _, rest = text.partition(". ")
    return shape(kind, first.rstrip("."), wrong=[rest] if rest else [], matters=[matters] if matters else [],
                 steps=[fix] if fix else [], proof=proof)


def to_support(answer: str, why: str) -> str:
    """LOCKED 45(a): a card that can't say what it costs the client becomes support only. The same three parts in
    support's voice: the client named, not addressed; no question or reply; why it matters says why no one asks."""
    out = []
    for ln in answer.split("\n"):
        if _REPLY.search(ln) and not ln.startswith(PROOF):
            continue  # the card's question and reply, and the "If you reply" line
        out.append(ln if ln.startswith(("- What we checked", PROOF)) else support_voice(ln))
    text = "\n".join(out)
    if re.search(r"(?m)^Why it matters: ", text):
        text = re.sub(r"(?m)^(Why it matters: .*)$", lambda m: m.group(1) + " " + why, text, count=1)
    else:
        text = text.replace(f"\n{FIX}", f"\n{MATTERS} {why}\n{FIX}", 1)
    return text


def plain_outputs(out: dict, plain: list[str]) -> dict:
    """LOCKED 45 on a charter_output dict, in place. The card or support output keeps its three parts; its Proof goes
    to the support note. The note is rebuilt: its heading; for a client card, the same three parts written for support
    (what's wrong, why it matters, what support does on each reply); one plain line on what we couldn't check; then
    "Proof:" and every other line (sources, counts, the not-checked lines as declared, the reply steps as locked)."""
    if out["audience"] == "run_record":
        return out
    answer, proof = split_proof(out["answer"])
    couldnt = [x[len(COULDNT):].strip().rstrip(".") for x in answer.split("\n") if x.startswith(COULDNT)]
    if couldnt:  # a hand answer's own "We couldn't check" line belongs at the top of the support note
        answer = "\n".join(x for x in answer.split("\n") if not x.startswith(COULDNT))
        plain = [*couldnt, *[x for x in plain if x not in couldnt]]
    if out["audience"] == "support":  # LOCKED 45(b): written for support, the client named, not addressed
        answer = "\n".join(x if x.startswith("- What we checked") else support_voice(x) for x in answer.split("\n"))
    out["answer"] = answer
    old = [x for x in (out.get("note") or "").split("\n")[1:] if x.strip()]
    old_vis, old_proof = split_proof("\n".join(old))
    old_lines = [x for x in old_vis.split("\n") if x.strip()] + old_proof
    top = []
    if out["audience"] == "client":
        top.append(f"{WRONG} {support_voice(_first_sentence(answer))}")
        m = re.search(r"(?m)^Why it matters: (.+)$", answer)
        if m:
            top.append(f"{MATTERS} {support_voice(m.group(1))}")
        vals = [v for v in reply_values(answer) if v in REPLIES_PLAIN]
        if vals:
            top.append(f"{FIX} " + " ".join(f'If the client replies "{v}": {REPLIES_PLAIN[v]}.' for v in vals))
    if plain:
        top.append(f"{COULDNT} " + "; ".join(plain) + ".")
    rest = [x if x.startswith("- ") else f"- {x}" for x in proof + old_lines]
    rest = [x for i, x in enumerate(rest) if x not in rest[:i]]
    if not top and not rest:
        out["note"] = ""
        return out
    out["note"] = "\n".join([NOTE_HEAD, *top, *([PROOF, *rest] if rest else [])])
    return out


def _type_not_checked(result: "Result", lines: list[str]) -> None:
    """A typed run's note card gains the not-checked part, required and needed; a typed run with no note card gets one
    holding only that part (the support note is still written in full by add_not_checked)."""
    import claim_check

    base, reg = result.cards.get("note") or result.cards.get("card")
    part = claim_check.Part("not_checked", [claim_check.Claim(x, {"kind": "org"}) for x in lines], required=True)
    if "note" in result.cards:
        note = base
        note.parts = [p for p in note.parts if p.name != "not_checked"] + ([part] if lines else [])
    else:
        note = claim_check.Card(base.check, "internal", base.as_of, [part] if lines else [])
        result.cards["note"] = (note, reg)
    note.needs = ("not_checked",)
