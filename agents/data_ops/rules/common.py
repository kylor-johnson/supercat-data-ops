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


def card5(kind: str, headline: str, line: str, question: str = "", *, happened: list[str] | None = None,
          means: list[str] | None = None, self_serve: list[str] | None = None, we_do: list[str] | None = None,
          source: list[str] | None = None, ours: bool = False, source_ours: bool | None = None,
          tail: list[str] | None = None, checked: str) -> str:
    """A finding in five parts (plan/LOCKED.md item 40; main track step 5): a headline, one plain line, one question
    (a client card; none on a support-only finding about SuperCat's own job), then under Details: what happened (the
    list), what it means for you, how to fix it yourself, or approve and we fix it (wording only: the agent writes
    nothing, LOCKED 15), and what to change at the source, or what SuperCat changes on its side. A part with nothing
    true to say is left out, never filled. Everything else, then What we checked: N of M."""
    parts = [headline, line, question, *(happened or []), *(means or []), *(self_serve or []), *(we_do or []),
             *(source or []), *(tail or []), checked]
    left = [m.group(0) for p in parts for m in _PLACEHOLDER.finditer(p)]
    if left:
        raise MissingFact(f"unfilled in card: {left}")
    if we_do and not question:
        raise ValueError("an offer to fix it needs a question to say yes to")
    sec = _TEMPLATES["sections"]
    lines = [f"[{_TEMPLATES['status'][kind]}] {headline}.", line]
    if question:
        lines.append(question)
    lines.append(sec["details"])
    for title, body, numbered in ((sec["happened_v5"], happened, False),
                                  (sec["means_ours_v5"] if ours else sec["means_v5"], means, False),
                                  (sec["self_serve_v5"], self_serve, True), (sec["we_do_v5"], we_do, False),
                                  (sec["ours_v5"] if (ours if source_ours is None else source_ours) else sec["source_v5"],
                                   source, False)):
        body = [x for x in (body or []) if x]
        if body:
            lines.append(title)
            lines += [f"{i}. {x}" if numbered else f"- {x}" for i, x in enumerate(body, 1)]
    lines += [x for x in (tail or []) if x]
    lines.append(f"What we checked: {checked}")
    return "\n".join(x for x in lines if x)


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
_DROP_LINES = ("Nothing to do here.", "Details:")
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
                       r"are left out|turned away whole|in your ticket|last ran on|no regular rhythm")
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
        if not ln or ln in _DROP_LINES or ln.startswith("What we checked"):
            continue
        ln = ln.replace(" Nothing to do here.", "")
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
        lines.append(ln.replace(" Nothing to do here.", ""))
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
_REPLY_HEADING = re.compile(r'^(Or approve and we fix it \(reply [^)]*\):|If you reply "[^"]*":)\s*$')
_REPLY = re.compile(r'\b[Rr]eply "')
_SENTENCE = re.compile(r'(?<=[.?!])\s+(?=[A-Z0-9"])')
NEXT_STEP = "On each reply (LOCKED 43): "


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
    result.audience, result.answer, result.note, result.record_line = (out["audience"], out["answer"], out["note"],
                                                                       out["record_line"])
    return result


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
