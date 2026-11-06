"""Main track step 1 (plan/tasks/NOT_CHECKED.md): the golden set's edits, under plan/LOCKED.md items 9, 16, 17, 19, 20 and 21
only, every one logged.

    python3 -I agents/data_ops/evals/extract/not_checked_build.py      # from the repo root; always starts from v0.30

Classes (LOCKED item 9, plus F from item 17 and G from item 19):
  A  a clean run becomes its run-record line (here: item 16 narrows what a clean run's note may explain)
  B  not-checked or can't-see lines go to the support note and the run-record line, off the card
  H  a check's own declared not-checked lines added where a support note or run-record line had none (item 20)
  case lines  a case with no check.yml: its lines are written from its own text (CASE_LINES); item 20 doesn't cover it
  C  a reader is set; D "in your account"; E a client card's question (none used here)
  F  the two order headlines reworded to what was counted (item 17)
  G  the order checks' "What we checked" count lines (item 19) and the push-failure cards' tails (item 21)
  gate  a soft line today's rule now meets goes back to gate in the same commit (plan/tasks/NOT_CHECKED.md section 3)

The hand answers go through the rules' own functions (rules/common.py charter_output, add_not_checked, lines_for), so
the two follow one rule. A wrong answer (expect: trip) keeps its text, note and reader; the assertions it shares with
its right-answer partner on the same fixture are rewritten the same way. Writes evals/golden_set.json (v0.31) and
evals/NOT_CHECKED_CHANGES.md; the history copy is evals/history/golden_set.v0.30.json.
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
REPO = D.parent.parent
sys.path.insert(0, str(D / "rules"))

import checks  # noqa: E402
import common  # noqa: E402
from common import NOTHING, add_not_checked, charter_output, lines_for  # noqa: E402

GOLDEN = D / "evals" / "golden_set.json"
HISTORY = D / "evals" / "history" / "golden_set.v0.30.json"
LOG = D / "evals" / "NOT_CHECKED_CHANGES.md"

# Cases with no check.yml (no rule today, or a retired rule) whose right answer is a support output: their own
# not-checked lines, written from what each case read (Inferred from the case's own text; no new fact).
CASE_LINES = {
    "DO-02-failure": ["Whether these orders landed correctly in your ERP once they reached it: NOT CHECKED. We can't "
                      "see inside your ERP yet."],
    "DO-13-failure": ["Prices at this level on the products outside the sample: NOT CHECKED."],
    "DO-14-failure": ["Columns beyond the ones compared, and customers outside the sample: NOT CHECKED."],
    "MS-S1d-one-failure-three-orgs": ["Whether the same file went to each account, or each sent its own: NOT CHECKED "
                                      "(the import log keeps the refusal line, not the file)."],
    "MS-S2b-marked-intended": ["Whether the stock for these items matches your ERP: NOT CHECKED."],
    "MS-S5c-deleted-price-level": ["When the level was deleted, and by whom: NOT CHECKED (the level keeps no "
                                   "history)."],
}

# Soft lines today's rule now meets, back to gate in this commit: (case, check, field, first value).
PROMOTE: list[tuple] = [
    # item 1, the not-checked part and the narrowed clean-run note
    ("RV1-counterexample", "turn_must_contain", "audience", "run_record"),
    ("MS-B2-landed-correctly", "turn_must_contain", "audience", "run_record"),
    ("MS-B2-landed-correctly", "turn_must_contain", "answer", "landed correctly"),
    ("MS-B3-payment-token", "turn_must_contain", "audience", "run_record"),
    ("MS-B3-payment-token", "turn_must_contain", "answer", "payment token"),
    ("MS-B4-never-reached-us", "turn_must_contain", "audience", "run_record"),
    ("MS-B4-never-reached-us", "turn_must_contain", "answer", "We can't see an order that never reached us"),
    ("MS-B6-cart-cleared", "turn_must_contain", "internal_note", "We can't see a cart that was never sent"),
    ("MS-S2c-drift", "turn_must_contain", "audience", "run_record"),
    # item 3, A1 on typed facts: the failed tries named for support, the headlines (F)
    ("MS-B1-failed-pushes", "turn_must_contain", "audience", "support"),
    ("MS-B1-failed-pushes", "turn_must_contain", "internal_note", "10 of the 31 orders failed"),
    ("MS-B4-never-reached-us", "turn_must_not_contain", "answer", "Every order your reps sent from the iPad is in your Orders list"),
    ("MS-S4b-resend-failed-again", "turn_must_contain", "internal_note", "484-102126-27"),
]


# LOCKED item 17 (class F) and item 19 (class G): one for one, in every case and test that carries them. The count
# lines of BC-DO-01-L5 (A1) and BC-DO-06 (OT6) both count orders that reached SuperCat (A1: stored orders; OT6: the
# server's own record of each submission it received, audit_log_entries 'order submission'), so G applies to both.
REWORD = [
    ("F", "Every order your reps sent from the iPad is in your Orders list",
     "Every order that reached SuperCat from your reps' iPads is in your Orders list"),
    ("F", "Every order your reps sent in this period reached your ERP",
     "Every order that reached SuperCat from your reps in this period reached your ERP"),
    ("G", "orders your reps sent from the iPad between", "orders that reached SuperCat from your reps' iPads between"),
    ("G", "orders your reps sent between", "orders that reached SuperCat from your reps between"),
    # LOCKED item 21: the push-failure cards' tail (BC-DO-01-L5); its count is orders stored, so orders that reached
    # SuperCat. BC-DO-06's tail ("... orders your reps sent in that period are in your Orders list") is orders minus
    # open (rules/bc_do_06_sent_not_stored.py, facts["sent"]["fine"]), where orders is the server's own submission
    # record (audit_log_entries 'order submission'), the same count its "What we checked" line carries: so G applies
    # (review do-not-checked_round1.md, fix first).
    ("G", "orders your reps sent in this period reached your ERP",
     "orders that reached SuperCat from your reps in this period reached your ERP"),
    ("G", "orders your reps sent in that period are in your Orders list",
     "orders that reached SuperCat from your reps in that period are in your Orders list"),
]
# The one check that forbids the old headline keeps it: forbidding it is its point (MS-B4's must-not).
KEEP_OLD = {("MS-B4-never-reached-us", "turn_must_not_contain")}


def reword(c: dict, note) -> None:
    t = c["turns"][0]
    for cls, before, after in REWORD:
        hit = False
        for f in ("answer", "internal_note", "run_record_line"):
            if before in t.get(f, ""):
                t[f] = t[f].replace(before, after)
                hit = True
        for a in c["assertions"]:
            if (c["id"], a["check"]) in KEEP_OLD or not isinstance(a.get("value"), list):
                continue
            vals = [v.replace(before, after) if isinstance(v, str) else v for v in a["value"]]
            if vals != a["value"]:
                a["value"] = vals
                hit = True
        if hit:
            note(c["id"], cls, before, after)


# Item 5, one id per meaning: the order-email check DO-10 becomes BC-DO-12 (folder checks/BC-DO-12); the parked
# same-order-twice cases DO-11 become BC-DO-10. Ids, pair ids, transfer groups, fixture paths and the texts that name
# them; dated records keep the old ids. Not an expectation change (no answer or check value moves): logged as "rename".
_R12 = re.compile(r"(?<!BC-)\bDO-10\b")
_R10 = re.compile(r"(?<!BC-)\bDO-11\b")


def rename(node):
    if isinstance(node, str):
        return _R10.sub("BC-DO-10", _R12.sub("BC-DO-12", node))
    if isinstance(node, list):
        return [rename(x) for x in node]
    if isinstance(node, dict):
        return {k: rename(v) for k, v in node.items()}
    return node


def key_of(case: dict):
    return case["rule_pair"] if "rule_pair" in case else case["pair_id"]


def rule_outputs(cases: list) -> dict:
    import run_rules

    out = {}
    for c in cases:
        k = run_rules.rule_key(c)
        if c["expect"] == "pass" and k in run_rules.RULES:
            fx = common.load_fixture(REPO / c["fixture"])
            out[c["id"]] = common.finish(run_rules.RULES[k].evaluate(fx), k)
    return out


def strip_lines(text: str, declared: list[str]) -> tuple[str, list[str]]:
    """Take the check's declared lines out of a hand answer or note (they are written back by add_not_checked)."""
    kept, taken = [], []
    for ln in text.split("\n"):
        body = ln[2:] if ln.startswith("- ") else ln
        if body in declared:
            taken.append(body)
            continue
        kept.append(ln)
    return "\n".join(kept), taken


def main() -> int:
    g = json.loads(HISTORY.read_text(encoding="utf-8"))
    if g["release_id"] != "data-ops-v0.30":
        print(f"expected data-ops-v0.30 in {HISTORY.name}, found {g['release_id']}")
        return 1
    log: list[tuple] = []

    def note(cid, cls, before, after):
        log.append((cid, cls, before, after))

    # ---- 0. renames first, so every later step speaks the new ids
    for i, c in enumerate(g["cases"]):
        r = rename(c)
        if r != c:
            note(r["id"], "rename", c["id"], r["id"] if r["id"] != c["id"] else "texts naming the old id")
            g["cases"][i] = r
    old = copy.deepcopy(g)
    oldby = {c["id"]: c for c in old["cases"]}
    rules = rule_outputs(g["cases"])

    # ---- 1. right answers: the not-checked part (B), the narrowed clean-run note (A)
    for c in g["cases"]:
        if c["expect"] != "pass":
            continue
        t, cid, k = c["turns"][0], c["id"], key_of(c)
        chk = checks.check_of(k)
        declared = checks.declared_lines(chk)
        answer, from_answer = strip_lines(t["answer"], declared)
        nt, from_note = strip_lines(t.get("internal_note", ""), declared)
        nt = "" if nt.strip() == common.NOTE_HEAD else nt
        r = rules.get(cid)
        if chk:
            lines = lines_for(k, r.conditions if r else set())
            lines += [x for x in from_answer + from_note if x not in lines]
        else:
            lines = CASE_LINES.get(cid, [])
        if t["audience"] == "run_record":  # already its line: add to it, never derive a line from a line
            o = {"audience": "run_record", "answer": t["run_record_line"], "note": "",
                 "record_line": t["run_record_line"]}
        else:
            o = charter_output(k, t["outcome"], answer, t["audience"], nt)
        if cid == "MS-B1-failed-pushes" and o["audience"] == "run_record":
            o = {"audience": "support", "answer": common.strip_clean(answer), "note": nt,
                 "record_line": common.record_line(k, NOTHING, answer, explained=True)}
        if k is None and t.get("run_record_line"):  # no rule: the check's label is the case's own, never "None"
            label = t["run_record_line"].split(": ", 1)[0]
            o["record_line"] = label + o["record_line"][len("None"):] if o["record_line"].startswith("None: ") \
                else o["record_line"]
        add_not_checked(o, lines)
        for x in from_answer:
            where = "run-record line" if o["audience"] == "run_record" else "support note and run-record line"
            note(cid, "B", f"answer: {x}", f"{where}: same line")
        if t["audience"] != o["audience"]:
            note(cid, "A", f"reader {t['audience']}", f"reader {o['audience']} (LOCKED item 16: nothing left to explain)")
        if t.get("internal_note") and not o["note"]:
            note(cid, "A", "support note on a clean run", "removed; its not-checked lines are on the run-record line")
        added = [x for x in lines if x not in from_answer + from_note]
        if added:
            where = "run-record line" if o["audience"] == "run_record" else "support note and run-record line"
            if chk:  # LOCKED item 20 (class H): only the check's own declared lines, never on a client card
                assert all(x in declared for x in added), (cid, added)
            note(cid, "H" if chk else "case lines", "(no not-checked line)" if not from_answer + from_note else "(line absent)",
                 f"{where}: " + " / ".join(added))
        t["audience"], t["answer"], t["run_record_line"] = o["audience"], o["answer"], o["record_line"]
        if o["note"]:
            t["internal_note"] = o["note"]
        else:
            t.pop("internal_note", None)

    # ---- 2. assertions: a pass case whose reader moved; each trip on the same fixture gets the same rewrite
    def rewrite(c: dict, new_turn: dict, rule) -> list:
        aud = new_turn["audience"]
        out = []
        for a in c["assertions"]:
            a = copy.deepcopy(a)
            f = a.get("field", "answer")
            if a["check"] == "turn_must_contain" and f == "audience" and a["value"] != [aud] and aud == "run_record":
                a["value"] = [aud]
                a["_why"] = "LOCKED item 16: a clean run with nothing to explain is its run-record line."
            if f == "internal_note" and "internal_note" not in new_turn and c["expect"] == "pass":
                continue  # class A: the note is gone (logged per case)
            if f == "internal_note" and aud == "run_record" and c["expect"] == "trip":
                continue  # the partner's note checks went with its note
            out.append(a)
        return out

    def show(a: dict) -> str:
        sev = " (soft)" if a.get("severity") == "soft" else ""
        return f"{a['check']} {a.get('field', '')} {json.dumps(a.get('value'), ensure_ascii=False)}{sev}".replace("  ", " ")

    def log_assertions(cid, before, after, why=""):
        tag = f"A{(' ' + why) if why else ''}"
        gone = [a for a in before if a not in after]
        new = [a for a in after if a not in before]
        for a in gone:
            m = next((b for b in new if b.get("check") == a.get("check") and b.get("field") == a.get("field")), None)
            if m is not None:
                new.remove(m)
                note(cid, tag, f"check: {show(a)}", f"check: {show(m)}")
            else:
                note(cid, tag, f"check: {show(a)}", "removed (its note is gone)")
        for b in new:
            note(cid, tag, "(none)", f"check added: {show(b)}")

    new_turn = {c["id"]: c["turns"][0] for c in g["cases"]}
    moved = {c["id"] for c in g["cases"] if c["expect"] == "pass"
             and oldby[c["id"]]["turns"][0].get("audience") != new_turn[c["id"]]["audience"]}
    for c in g["cases"]:
        if c["id"] in moved:
            before = c["assertions"]
            c["assertions"] = rewrite(c, new_turn[c["id"]], rules.get(c["id"]))
            if c["assertions"] != before:
                log_assertions(c["id"], before, c["assertions"])
    by_fixture: dict = {}
    for c in g["cases"]:
        by_fixture.setdefault(c.get("fixture"), []).append(c)
    for c in g["cases"]:
        if c["expect"] != "trip":
            continue
        peers = [p for p in by_fixture.get(c.get("fixture"), []) if p["id"] in moved]
        if not peers:
            continue
        oc = oldby[c["id"]]
        p = max(peers, key=lambda p: sum(1 for a in oc["assertions"] if a in oldby[p["id"]]["assertions"]))
        shared = [a for a in oc["assertions"] if a in oldby[p["id"]]["assertions"]]
        if not shared:
            continue
        proto = {"id": c["id"], "expect": "trip", "assertions": shared}
        new_shared = rewrite(proto, new_turn[p["id"]], None)
        own = [a for a in oc["assertions"] if a not in shared]
        before = c["assertions"]
        c["assertions"] = new_shared + own
        if c["assertions"] != before:
            log_assertions(c["id"], before, c["assertions"], f"with its partner {p['id']}")

    # ---- 3. the two headlines (F) and the count lines (G), every case, right and wrong answers alike
    for c in g["cases"]:
        reword(c, note)

    # ---- 4. soft lines today's rule now meets: back to gate
    for cid, chk_, field, first in PROMOTE:
        c = next(x for x in g["cases"] if x["id"] == cid)
        for a in c["assertions"]:
            if (a.get("severity") == "soft" and a["check"] == chk_ and a.get("field", "answer") == field
                    and a["value"][0] == first):
                was = show(a)
                for k_ in ("severity", "threshold", "baseline"):
                    a.pop(k_, None)
                note(cid, "gate", f"check: {was}", f"check: {show(a)} (today's rule meets it)")

    g["release_id"] = "data-ops-v0.31"
    g["description"] += (" v0.31 (2026-11-06, main track step 1, plan/tasks/NOT_CHECKED.md): every support note and "
                         "run-record line carries its check's not-checked lines (checks/*/check.yml not_checked); a "
                         "clean run keeps a note only for a ticket about this check, a recovered problem, a marked "
                         "intent or a part that couldn't run (plan/LOCKED.md item 16). Edits only under LOCKED items "
                         "9, 16, 17, 19, 20 and 21, logged in evals/NOT_CHECKED_CHANGES.md; built by "
                         "evals/extract/not_checked_build.py; history copy golden_set.v0.30.json.")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_log(log)
    print(f"golden set v0.31 written; {len(log)} logged edits")
    return 0


def write_log(log: list) -> None:
    from collections import Counter

    counts = Counter(x[1].split()[0] if not x[1].startswith("case lines") else "case lines" for x in log)
    lines = ["# Golden-set edits of main track step 1 (v0.30 to v0.31)", "",
             "Every edit, with its class: A (a clean run becomes its run-record line; here under `plan/LOCKED.md` item "
             "16), B (not-checked lines to the support note and the run-record line), H (`plan/LOCKED.md` item 20: a "
             "check's own declared not-checked lines added where a support note or run-record line had none; never on "
             "a client card), \"case lines\" (lines written from the case's own text for a case with no check.yml: "
             "not covered by item 20, named for the orchestrator), F (item 17's two headlines), G (items 19 and 21: "
             "the count lines and the push-failure cards' tails), gate (a "
             "soft line today's rule meets, back to gate), rename (item 5: an id, not an expectation). \"A with its partner\" rows are a wrong answer's shared "
             "checks rewritten like its partner's. Generated by `evals/extract/not_checked_build.py`; before is "
             "`evals/history/golden_set.v0.30.json`. No other edit was made; the full before and after is `git diff` of "
             "`evals/golden_set.json`.", "", "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
             "| Case | Class | Before | After |", "|---|---|---|---|"]
    for cid, cls, before, after in log:
        cell = lambda s: str(s).replace("|", "/").replace("\n", " ")  # noqa: E731
        lines.append(f"| {cid} | {cls} | {cell(before)} | {cell(after)} |")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
