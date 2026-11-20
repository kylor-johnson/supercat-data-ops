"""The row gates of the import account (plan/tasks/PLUMBING.md, B, "Felix's core, not its rule pile"; LOCKED 56(e)).

Every row on a client page passes six general checks at build time. Five carry Felix's names, so the port reads the
same (supercat_server origin/felix/local, app/services/rep_assistant/checks/): fact_ids_resolve, codes_verbatim,
cause_requires_fact, choice_in_options, still_true; the sixth is the banned-words check (regression case 10). A row
that fails one is not rendered: it is listed by name (client, file, check, reason) in the build output and the
support file, never silently dropped (Felix's Nov 4 smoke dropped most slots without saying so). No check is named
for one client or one case.

    still_true          a catalog row's problem (the catalog's same-problem key) is in the latest load of its file in
                        the build's inputs (the live read at build time); an order row's order is still waiting
    fact_ids_resolve    the row cites facts, and every cited id is in the page's registry
    codes_verbatim      every value the row names (a customer number, an item, a picture name) is quoted exactly as the
                        fact holds it
    cause_requires_fact a row that says why (its "why it matters" part) cites a fact about the cause: a catalog matters
                        line or the message itself, server code, or the client's own setup or record
    choice_in_options   a Confirm row's yes is its own entry's (or pattern's) text exactly, the first choice of its one
                        answer list; no "No, fix it" control, no second answer drawn in the text (round 2);
                        a lost line never says nothing changes; a SuperCat row draws no box and no steps
    banned_words        no "Not written yet", "retired" or "main picture" on a row
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import message_catalog as MC  # noqa: E402
import patterns as P  # noqa: E402
from facts import CAUSE_METRICS  # noqa: E402

BANNED = P.BANNED  # Kylor's flagged phrases, one list (rules/patterns.py)
CAUSE_SOURCES = ("server_code", "context_record")
CHOICE_TEXT = {"box.no": "[ ] " + P.text("box.no")}  # never drawn since round 2: a row has one answer list
ORDER_PATTERNS = ("row.stuck", "row.older", "row.no_customer_number", "row.warehouse", "row.no_answer", "row.catalog",
                  "row.rollup")


def fact_ids_resolve(row: dict, reg, inputs: dict) -> str | None:
    if not row.get("cites"):
        return "the row cites no fact"
    missing = [c for c in row["cites"] if not reg[c]]
    return f"cites facts that don't exist: {missing[:3]}" if missing else None


def codes_verbatim(row: dict, reg, inputs: dict) -> str | None:
    text = row.get("text") or ""
    off = [v for v in row.get("values") or [] if v and str(v) not in text]
    return f"values not quoted as the facts hold them: {off[:3]}" if off else None


def cause_requires_fact(row: dict, reg, inputs: dict) -> str | None:
    if "why" not in (row.get("parts") or []):
        return None
    for c in row.get("cites") or []:
        f = reg[c]
        if f and (f.metric in CAUSE_METRICS or f.source in CAUSE_SOURCES or f.metric in ("known", "code_behavior")):
            return None
    return "says why it matters with no cited fact about the cause"


def expected_yes(row: dict) -> str:
    """The yes box a Confirm row must say, worked out again from where its words come from: the catalog entry's own yes
    (message_catalog.yes_text) for a catalog row, else its pattern's yes part with the row's slots."""
    src = row.get("yes_src") or {}
    if src.get("entry"):
        return MC.yes_text(MC.BY_ID[src["entry"]], src["feed"], src["groups"])
    if src.get("pattern"):
        return P.row_parts(src["pattern"], **src["slots"]).get("yes", "")
    return ""


def choice_in_options(row: dict, reg, inputs: dict) -> str | None:
    """A Confirm row's yes is its own (exactly the entry's or pattern's words), and it is the first choice of the row's
    one answer list, never a box of its own in the row's text; "No, fix it" is no control at all, the fix is plain
    numbered steps (one answer per row, the orchestrator's read of the 11-20e pages); a yes on an entry whose effect
    loses a line or a file never says nothing changes; a row SuperCat fixes draws no box and no steps (PLUMBING E, A
    and B)."""
    text = row.get("text") or ""
    boxes = re.findall(r"(?m)^\[ \] .*$", text)
    if row.get("kind") == "supercat":
        if boxes or "What to do:" in text or re.search(r"(?m)^\d+\. ", text):
            return "a row SuperCat fixes asks the client a question or gives steps"
        return None
    if boxes or re.search(r"(?m)^(?:\[ \] )?No, fix it", text):
        return f"a second answer drawn in the row's text: {(boxes or ['No, fix it'])[0]!r}"
    if row.get("kind") != "confirm":
        return None
    want = expected_yes(row)
    if not want.startswith("Yes, "):
        return f"a Confirm row with no yes text of its own: {want!r}"
    if row.get("yes") != want:
        return f"reply choices aren't the row's own: {row.get('yes')!r}"
    reply = row.get("reply")
    if reply is not None and (not reply or reply[0].get("key") != "right" or reply[0].get("text") != want):
        return f"the row's yes isn't the first choice of its answer: {[o.get('text') for o in reply][:1]}"
    entry = MC.BY_ID.get((row.get("yes_src") or {}).get("entry") or "")
    if entry and entry["effect"] in MC.LOST_EFFECTS and re.search(r"(?i)nothing changes|right as it is", want):
        return f"a lost line's yes says nothing changes: {want!r}"
    return None


def _latest_identities(inputs: dict, feed: str) -> set | None:
    table = inputs.get("messages") or []
    mine = [ld for ld in inputs.get("loads") or [] if ld["feed"] == feed and ld.get("msgs") is not None]
    if not mine:
        return None
    latest = max(mine, key=lambda ld: ld["at"])
    out = set()
    for i in latest["msgs"]:
        m = i if isinstance(i, dict) else {"kind": table[int(str(i).lstrip("m"))][0],
                                             "text": table[int(str(i).lstrip("m"))][1]}
        hit = MC.classify(feed, m["kind"], m["text"])
        if hit:
            out.add(key_of(MC.identity(hit)))
    return out


def key_of(identity) -> str:
    """The catalog's same-problem key as one comparable string (tuples and lists alike)."""
    import json
    return json.dumps([list(x) if isinstance(x, (tuple, list)) else x for x in identity])


def still_true(row: dict, reg, inputs: dict) -> str | None:
    still = row.get("still")
    if still:  # a catalog row: its problem is in the latest load of its file, read live at build time
        now = _latest_identities(inputs, still["file"]) or set()
        return None if key_of(still["identity"]) in now else f"not in the latest {still['file']} load"
    if str(row.get("pattern") or "").startswith(ORDER_PATTERNS) and row.get("kind") == "attention":
        o = inputs.get("orders") or {}
        if not (o.get("waiting") or inputs.get("unsaved")):
            return "no order is waiting or unsaved in the build's reads"
    return None


def banned_words(row: dict, reg, inputs: dict) -> str | None:
    hit = P.banned_hits(row.get("text") or "")
    return f"says {hit}" if hit else None


CHECKS = (("still_true", still_true), ("fact_ids_resolve", fact_ids_resolve), ("codes_verbatim", codes_verbatim),
          ("cause_requires_fact", cause_requires_fact), ("choice_in_options", choice_in_options),
          ("banned_words", banned_words))


def run(row: dict, reg, inputs: dict) -> tuple[str, str] | None:
    """The first check the row fails, as (name, reason), or None."""
    for name, fn in CHECKS:
        why = fn(row, reg, inputs)
        if why:
            return name, why
    return None
