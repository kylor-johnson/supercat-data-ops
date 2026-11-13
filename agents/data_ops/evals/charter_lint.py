"""The charter lint (plan/LOCKED.md item 8): every expected output in the golden set must be one the charter allows.

It reads the right answers (expect: pass) in evals/golden_set.json and fails on:
  clean_run_client    a client reader on a clean run (outcome useful_empty) or on a check that couldn't run
                      (LOCKED item 2: a clean run is a run-record line; item 1: a check that couldn't run is a
                      support note)
  cant_see_on_client  can't-see or not-checked wording on a client card (LOCKED item 3)
  client_no_question  a client card with no question (CHARTER, "Who reads what": headline, one line, one question)
  in_your_account     "in your account" in any output (CHARTER, Never)
  no_reader           a case with no reader, or a reader outside run_record, support, client (LOCKED item 1)
  no_record_line      a right answer with no run-record line (LOCKED item 1: one line per load and order run,
                      clean or not)
  clean_not_record    a clean run whose output is anything but its run-record line, or a set with no such case
                      (the test that a clean run produces a run-record line and no card)
  tag_on_clean        the "All good" or "Nothing found" tag, or "Nothing to do here", on a clean run (LOCKED item 2)

  note_without_not_checked  a support output with no not-checked line (LOCKED item 3); a gate since main track step 1
                      reached 0 (plan/tasks/NOT_CHECKED.md item 1)
  one_question        a client card without exactly one question and one reply instruction, a reply outside the fixed
                      set, a reply whose next step the support note doesn't name, or an ask worded as a statement
                      ("Let us know whether ...", "Tell us ...") outside the reply instruction (CHARTER, "one question
                      per card"; KNOWN_LIMITS row 19; LOCKED 43). A question mark inside a quoted label ("Require
                      Photos?") isn't a question; the five-part heading that restates the reply isn't a second one.

  plain_words         LOCKED 45(b) and COMMUNICATION.md: a client card, a support output, or the visible part of a
                      support note (above its "Proof:") with a word the gate refuses (rules/plain_words.py: check
                      names and ids, Verified or Inferred, "evaluated N of M", import-log and check vocabulary, field
                      names outside a step that says where to find them)
  three_parts         LOCKED 45(a) and (b): a client card without "What's wrong:", "Why it matters:" and "How to fix
                      it:"; a support output on a finding without "What's wrong:"
  dont_send_passes    LOCKED 45(d): one of Kylor's 16 "don't send" outputs from the rerun page
                      (evals/fixtures/rerun_dont_send.json) that the plain-words gate lets through

One tally is recorded and never fails:
  client_card_without_note  a client card with no support note beside it

GATE is True once the hits reached zero (re-grounding fix, item 3). run_rules.py calls lint() and fails the suite on
any gate hit.

    python3 -I agents/data_ops/evals/charter_lint.py      # from the repo root
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rules"))
import common  # noqa: E402  (the fixed reply set and how a reply is read: one definition, LOCKED 43)
import plain_words  # noqa: E402  (LOCKED 45: one word list for the gate and its trip cases)

GOLDEN = Path(__file__).resolve().parent / "golden_set.json"
DONT_SEND = Path(__file__).resolve().parent / "fixtures" / "rerun_dont_send.json"
GATE = True
READERS = ("run_record", "support", "client")
KINDS = ("clean_run_client", "cant_see_on_client", "client_no_question", "in_your_account", "no_reader",
         "no_record_line", "clean_not_record", "tag_on_clean", "note_without_not_checked", "one_question",
         "plain_words", "three_parts", "dont_send_passes")
TALLIES = ("client_card_without_note",)
CANT_SEE = re.compile(r"(?i:\bwe can(?:'|no)t see\b|\bwe don't read\b|\bisn't in this check\b|\[not checked\])"
                      r"|NOT CHECKED")
NOT_CHECKED_LINE = re.compile(r"(?i)not checked|\bwe can(?:'|no)t see\b|\bwe don't read\b|\bnot read\b|"
                              r"\bwe couldn't check\b")
TAGS = ("[All good]", "[Nothing found]", "Nothing to do here")
_QUOTED = re.compile(r'"[^"\n]*"')
_STATEMENT_ASK = re.compile(r"(?i)\b(let us know|tell us|please (confirm|let us))\b")


def one_question(answer: str, note: str) -> list[str]:
    """Why a client card breaks the one-question rule (empty when it holds)."""
    why = []
    lines = [x for x in answer.split("\n") if not common._REPLY_HEADING.match(x.strip())]
    n_q = _QUOTED.sub("", "\n".join(lines)).count("?")
    if n_q != 1:
        why.append(f"{n_q} questions")
    replies = common.reply_sentences(answer)
    if len(replies) != 1:
        why.append(f"{len(replies)} reply instructions")
    vals = common.reply_values(answer)
    off = [v for v in vals if v not in common.REPLIES]
    if off:
        why.append(f"replies outside the fixed set: {off}")
    unnamed = [v for v in vals if v in common.REPLIES and f'"{v}": ' not in (note or "")]
    if unnamed:
        why.append(f"no next step in the note for {unnamed}")
    sentences = [s for x in lines for s in common._SENTENCE.split(x)]
    asks = [s for s in sentences if _STATEMENT_ASK.search(_QUOTED.sub("", s)) and not common._REPLY.search(s)]
    if asks:
        why.append(f"an ask worded as a statement: {asks[0][:80]!r}")
    return why


def lint(golden: dict) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {k: [] for k in KINDS + TALLIES}
    record_cases = 0
    for c in golden["cases"]:
        turn = c["turns"][0]
        reader = turn.get("audience")
        if c["expect"] != "pass":
            if reader not in READERS:
                hits["no_reader"].append(c["id"])
            continue
        answer, note = turn.get("answer", ""), turn.get("internal_note", "")
        line = turn.get("run_record_line", "")
        outcome = turn.get("outcome")
        if reader not in READERS:
            hits["no_reader"].append(c["id"])
        if not line.strip():
            hits["no_record_line"].append(c["id"])
        if "in your account" in " ".join((answer, note, line)).lower():
            hits["in_your_account"].append(c["id"])
        if reader == "client":
            if outcome != "available":
                hits["clean_run_client"].append(c["id"])
            if CANT_SEE.search(answer):
                hits["cant_see_on_client"].append(c["id"])
            if outcome == "available" and "?" not in answer:
                hits["client_no_question"].append(c["id"])
            if outcome == "available" and not note.strip():
                hits["client_card_without_note"].append(c["id"])
            if outcome == "available":
                why = one_question(answer, note)
                if why:
                    hits["one_question"].append(f"{c['id']} ({'; '.join(why)})")
        if outcome == "useful_empty":
            if any(t in answer for t in TAGS):
                hits["tag_on_clean"].append(c["id"])
            if reader == "run_record":
                if answer != line or note:
                    hits["clean_not_record"].append(c["id"])
                else:
                    record_cases += 1
        if reader == "support" and not NOT_CHECKED_LINE.search(" ".join((answer, note))):
            hits["note_without_not_checked"].append(c["id"])
        if reader in ("client", "support"):
            words = plain_hits(answer, note, reader)
            if words:
                hits["plain_words"].append(f"{c['id']} ({'; '.join(words[:4])})")
            missing = three_parts(answer, reader, outcome)
            if missing:
                hits["three_parts"].append(f"{c['id']} (no {', '.join(missing)})")
    for item in dont_send():
        if not plain_words.hits(item["text"], "card" if item["kind"] == "client card" else "note"):
            hits["dont_send_passes"].append(f"rerun item {item['item']} ({item['client']}, {item['title']})")
    if record_cases == 0:
        hits["clean_not_record"].append("(no right answer is a clean run given as its run-record line alone)")
    return hits


def plain_hits(answer: str, note: str, reader: str) -> list[str]:
    """The gate's hits on what the reader sees first: the card or support output, and the note above its Proof."""
    return (plain_words.hits(answer, "card" if reader == "client" else "note")
            + plain_words.hits(common.visible(note or ""), "note"))


def three_parts(answer: str, reader: str, outcome: str | None) -> list[str]:
    need = ([common.WRONG, common.MATTERS, common.FIX] if reader == "client" and outcome == "available"
            else [common.WRONG] if reader == "support" and outcome == "available" else [])
    return [x.rstrip(":") for x in need if not re.search(rf"(?m)^{re.escape(x)}", answer or "")]


def dont_send() -> list[dict]:
    return json.loads(DONT_SEND.read_text(encoding="utf-8"))["items"] if DONT_SEND.exists() else []


def gate_hits(hits: dict[str, list[str]]) -> int:
    return sum(len(hits[k]) for k in KINDS)


def report(hits: dict[str, list[str]]) -> str:
    n = gate_hits(hits)
    mode = "gate" if GATE else "soft: recorded, not blocking"
    out = [f"CHARTER LINT: {'PASS' if n == 0 else ('FAIL' if GATE else 'MISS')} ({n} hits; {mode}); tallies: "
           + ", ".join(f"{k} {len(hits[k])}" for k in TALLIES)]
    for k in KINDS:
        if hits[k]:
            out.append(f"  {k} ({len(hits[k])}): {', '.join(hits[k])}")
    return "\n".join(out)


def main() -> int:
    hits = lint(json.loads(GOLDEN.read_text(encoding="utf-8")))
    print(report(hits))
    return 1 if GATE and gate_hits(hits) else 0


if __name__ == "__main__":
    sys.exit(main())
