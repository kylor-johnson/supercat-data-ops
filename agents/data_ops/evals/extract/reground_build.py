"""Re-grounding fix, item 3: reclassify the golden set under plan/LOCKED.md item 9's classes only, and log every edit.

    python3 -I agents/data_ops/evals/extract/reground_build.py      # from the repo root; run once on v0.29

Classes (LOCKED item 9):
  A  a clean-run card or tagged note becomes a run-record line (or, when it explains something, an untagged support
     note); every right answer gains its run-record line
  B  can't-see or not-checked lines move from the card to the support note
  C  a reader is set on a case that has none
  D  "in your account" is reworded
  E  a client card with no question gets one, or becomes support-only

The hand answers go through the same rule the rules' output does (rules/common.py charter_output), so the two follow
one rule. An assertion today's rule misses after the move is soft with a baseline tag (the step 2 method), never
dropped. Every wrong answer (expect: trip) keeps its own assertions, rewritten the same way as its partner's.
Writes evals/golden_set.json (v0.30), evals/history/golden_set.v0.29.json and evals/REGROUND_CHANGES.md.
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
REPO = D.parent.parent
sys.path.insert(0, str(D / "rules"))

import common  # noqa: E402
from common import ALERT, NOT_CHECKED, NOTHING, charter_output, record_title  # noqa: E402

GOLDEN = D / "evals" / "golden_set.json"
HISTORY = D / "evals" / "history" / "golden_set.v0.29.json"
LOG = D / "evals" / "REGROUND_CHANGES.md"
BASELINE = "miss · re-grounding fix · 2026-11-06"
TAGS = ["[All good]", "[Nothing found]", "Nothing to do here"]
NOTE_HEAD = "For SuperCat support (not shown to the client):"
STATUS = {ALERT: "finding", NOTHING: "clean", NOT_CHECKED: "NOT CHECKED"}

# Class E: a client card with no question gets one (each is the card's own action, asked once).
QUESTIONS = {
    "MS-B6-cart-cleared": ('Want the list of the 2 orders, by rep, so your reps can send them again? Reply "Do it for '
                           'me", or "I\'ll do it myself".'),
    "MS-S5a-doubled-extension": "Can your team rename it to end in a single .jpg and upload it again?",
    "MS-S5b-dead-filter-chips": None,  # its action line becomes the question (below)
}
# Class B: the can't-see line on a client card that stays a card moves to its support note.
CANT_SEE_MOVES = {"MS-B6-cart-cleared": "We can't see a cart that was never sent"}
# Class D.
REWORD = {"has no matching order in your account": "has no matching order in your Orders list",
          "No order has been placed in your account": "No order has been placed yet"}


def key_of(case: dict) -> str:
    return case["rule_pair"] if case.get("rule_pair") else case["pair_id"]


def rule_outputs(cases: list) -> dict:
    """Each pass case's rule output under the charter's outputs (what run_rules.py will score)."""
    import run_rules

    common.CHARTER_OUTPUTS = True
    out = {}
    for c in cases:
        k = run_rules.rule_key(c)
        if c["expect"] == "pass" and k in run_rules.RULES:
            fx = common.load_fixture(REPO / c["fixture"])
            out[c["id"]] = common.finish(run_rules.RULES[k].evaluate(fx), k)
    return out


def strip_tag_values(values: list) -> list:
    out = []
    for v in values:
        if v in TAGS:
            continue
        for t in ("[All good] ", "[Nothing found] "):
            if v.startswith(t):
                v = v[len(t):]
        out.append(v)
    return out


def main() -> int:
    if not HISTORY.exists():  # the build always starts from v0.29, so it can be re-run
        shutil.copy(GOLDEN, HISTORY)
    g = json.loads(HISTORY.read_text(encoding="utf-8"))
    if g["release_id"] != "data-ops-v0.29":
        print(f"expected data-ops-v0.29 in {HISTORY.name}, found {g['release_id']}")
        return 1
    old = copy.deepcopy(g)
    oldby = {c["id"]: c for c in old["cases"]}
    rules = rule_outputs(g["cases"])
    log: list[tuple] = []  # (case, class, before, after)

    def note(cid, cls, before, after):
        log.append((cid, cls, before, after))

    # ---- 1. hand answers: class E and B first (they decide a card's reader), then D, then A and C
    for c in g["cases"]:
        t = c["turns"][0]
        cid = c["id"]
        if cid in QUESTIONS:
            a = t["answer"].split("\n")
            if cid == "MS-S5b-dead-filter-chips":
                i = next(n for n, x in enumerate(a) if x.startswith("Change Yes to Y"))
                q = ('Can your team change Yes to Y and No to blank in your products file and load it again? Or reply '
                     '"Do it for me".')
                note(cid, "E", a[i], q)
                a[i] = q
            else:
                q = QUESTIONS[cid]
                a.insert(2, q)
                note(cid, "E", "(no question)", q)
            if cid in CANT_SEE_MOVES:
                line = next(x for x in a if x.startswith(CANT_SEE_MOVES[cid]))
                a.remove(line)
                t["internal_note"] = f"{NOTE_HEAD}\n- {line}" + (f"\n{t['internal_note']}" if t.get("internal_note")
                                                                 and not t["internal_note"].startswith(NOTE_HEAD) else
                                                                 (t.get("internal_note", "")[len(NOTE_HEAD):]
                                                                  if t.get("internal_note") else ""))
                note(cid, "B", f"card: {line}", "support note: same line")
            t["answer"] = "\n".join(a)
        for before, after in REWORD.items():
            if before in t["answer"]:
                t["answer"] = t["answer"].replace(before, after)
                note(cid, "D", before, after)

    for c in g["cases"]:
        t = c["turns"][0]
        cid = c["id"]
        k = key_of(c)
        had = t.get("audience")
        if c["expect"] == "trip":
            # a wrong answer keeps its text, its note and its reader; only a missing reader is set (class C), after
            # the right answers, from its partner on the same fixture (review of the fix, 2026-11-06)
            continue
        o = charter_output(k, t["outcome"], t["answer"], had, t.get("internal_note", ""))
        if (cid == "MS-B1-failed-pushes" and o["audience"] == "run_record"):
            # its note names the 10 failed tries for support (LOCKED item 10): something to explain
            o = {"audience": "support", "answer": common.strip_clean(t["answer"]), "note": t["internal_note"],
                 "record_line": common.record_line(k, NOTHING, t["answer"], explained=True)}
        if o["answer"] != t["answer"]:
            cls = "A" if t["outcome"] == NOTHING else "E"
            note(cid, cls, t["answer"].split("\n")[0][:110], o["answer"].split("\n")[0][:110] +
                 (" (the run-record line is the whole output)" if o["audience"] == "run_record" else ""))
        if had != o["audience"]:
            cls = "C" if had is None else ("B" if common.explains(t["answer"]) and "can't see" in t["answer"] else
                                           ("A" if t["outcome"] == NOTHING else "E"))
            note(cid, cls, f"reader {had or '(none)'}", f"reader {o['audience']}")
        if t.get("internal_note") and not o["note"]:
            note(cid, "A", "support note on a clean run", "removed (the run-record line is the whole output)")
        t["audience"], t["answer"] = o["audience"], o["answer"]
        if o["note"]:
            t["internal_note"] = o["note"]
        else:
            t.pop("internal_note", None)
        t["run_record_line"] = o["record_line"]
        if c["expect"] == "pass":
            note(cid, "A", "(no run-record line)", o["record_line"].split("\n")[0][:110])

    pass_reader = {}
    for c in g["cases"]:
        if c["expect"] == "pass":
            pass_reader.setdefault(c.get("fixture"), c["turns"][0]["audience"])
    for c in g["cases"]:
        t = c["turns"][0]
        if c["expect"] == "trip" and t.get("audience") is None:
            reader = pass_reader.get(c.get("fixture")) or charter_output(
                key_of(c), t["outcome"], t["answer"], None, t.get("internal_note", ""))["audience"]
            t["audience"] = reader
            note(c["id"], "C", "(no reader)", f"reader {reader} (its partner's)")

    # ---- 2. assertions, pass cases first; each trip gets the same rewrite as its partner on the same fixture
    by_fixture: dict[str, list] = {}
    for c in g["cases"]:
        by_fixture.setdefault(c.get("fixture"), []).append(c)

    def show(a: dict) -> str:
        sev = " (soft)" if a.get("severity") == "soft" else ""
        return f"{a['check']} {a.get('field', '')} {json.dumps(a.get('value'), ensure_ascii=False)}{sev}".replace("  ", " ")

    def log_assertions(cid, before, after, why=""):
        """Every removed and every added check, one row each, with its full value (LOCKED item 9: before and
        after for every edit)."""
        gone = [a for a in before if a not in after]
        new = [a for a in after if a not in before]
        tag = f"A/C{(' ' + why) if why else ''}"
        for a in gone:
            match = next((b for b in new if b.get("check") == a.get("check") and b.get("field") == a.get("field")), None)
            if match is None:  # a check moved to another field keeps its baseline tag: pair it, don't call it removed
                match = next((b for b in new if b.get("check") == a.get("check") and a.get("baseline")
                              and b.get("baseline") == a.get("baseline")), None)
            if match is not None:
                new.remove(match)
                note(cid, tag, f"check: {show(a)}", f"check: {show(match)}")
            else:
                note(cid, tag, f"check: {show(a)}", "removed")
        for b in new:
            note(cid, tag, "(none)", f"check added: {show(b)}")

    def rewrite(c: dict, partner_new: dict, rule) -> list:
        """The case's assertions under its new reader. partner_new is the right answer's new turn."""
        t = partner_new
        aud = t["audience"]
        agrees_aud = rule is not None and rule.audience == aud
        agrees_status = rule is not None and rule.outcome == t["outcome"]
        out = []
        for a in c["assertions"]:
            a = copy.deepcopy(a)
            f = a.get("field", "answer")
            if a["check"] == "turn_must_contain" and f == "audience" and a.get("severity") != "soft":
                if a["value"] == ["client"] and aud != "client":
                    out.append({"_why": "Re-grounding fix (LOCKED items 1 to 3): no client card here.", "check":
                                "turn_must_not_contain", "field": "audience", "turn": 0, "value": ["client"]})
                b = {**a, "value": [aud]} if a["value"] != [aud] else a
                if a["value"] != [aud]:
                    b["_why"] = f"Re-grounding fix: the reader is {aud}."
                if not agrees_aud and c["expect"] == "pass" or (c["expect"] == "trip" and not agrees_aud):
                    b = {**b, "severity": "soft", "threshold": 1, "baseline": BASELINE}
                out.append(b)
                continue
            if f == "answer" and a["check"] == "turn_must_contain" and t["outcome"] == NOTHING:
                vals = strip_tag_values(a["value"])
                if c["id"] in CANT_SEE_MOVES:
                    vals = a["value"]
                if not vals:
                    continue
                a["value"] = vals
            if (a["check"] == "turn_must_not_contain" and f == "answer" and a.get("severity") == "soft"
                    and "[All good]" in a["value"]):
                # the tag no longer exists, so "no [All good]" would pass on any output; its meaning was "doesn't
                # call this run clean", which is now the run-record line's status (a rewrite, not a catch)
                a = {**a, "field": "run_record_line", "value": [f"{record_title(key_of(c))}: clean"],
                     "_why": "Re-grounding fix: was 'no [All good] tag'; the rule must not call this run clean."}
                out.append(a)
                continue
            if (f == "internal_note" and "internal_note" not in t and c["expect"] == "pass"):
                continue  # class A: the note is gone with the card (logged per case)
            if (c["id"] in CANT_SEE_MOVES and f == "answer" and a.get("severity") == "soft"
                    and any(v.startswith(CANT_SEE_MOVES[c["id"]]) for v in a["value"])):
                a["field"] = "internal_note"
            out.append(a)
        if t["outcome"] == NOTHING:
            out.append({"_why": "LOCKED item 2: a clean run carries no tag and no 'Nothing to do here'.", "check":
                        "turn_must_not_contain", "field": "answer", "turn": 0,
                        "value": ["[All good]", "[Nothing found]", "Nothing to do here"]})
        if not any(a.get("field") == "audience" for a in out):
            b = {"_why": f"Re-grounding fix (class C): the reader is {aud}.", "check": "turn_must_contain",
                 "field": "audience", "turn": 0, "value": [aud]}
            if not agrees_aud:
                b.update({"severity": "soft", "threshold": 1, "baseline": BASELINE})
            out.append(b)
        if c["expect"] == "trip":
            return out  # wrong answers carry no run-record line, so a check on it would be skipped (dead)
        line = {"_why": "LOCKED item 1: one run-record line per load and order run, clean or not.", "check":
                "turn_must_contain", "field": "run_record_line", "turn": 0,
                "value": [f"{record_title(key_of(c))}: {STATUS[t['outcome']]}", "What we checked: "]}
        if not agrees_status:
            line.update({"severity": "soft", "threshold": 1, "baseline": BASELINE})
        out.append(line)
        return out

    new_turn = {c["id"]: c["turns"][0] for c in g["cases"]}
    for c in g["cases"]:
        if c["expect"] != "pass":
            continue
        before = c["assertions"]
        c["assertions"] = rewrite(c, new_turn[c["id"]], rules.get(c["id"]))
        if c["assertions"] != before:
            log_assertions(c["id"], before, c["assertions"])

    for c in g["cases"]:
        if c["expect"] != "trip":
            continue
        peers = [p for p in by_fixture.get(c.get("fixture"), []) if p["expect"] == "pass"]
        if not peers:
            continue
        oc = oldby[c["id"]]

        def overlap(p):
            return sum(1 for a in oc["assertions"] if a in oldby[p["id"]]["assertions"])

        p = max(peers, key=overlap)
        shared = [a for a in oc["assertions"] if a in oldby[p["id"]]["assertions"]]
        own = [a for a in oc["assertions"] if a not in shared]
        proto = {"id": p["id"], "expect": "trip", "assertions": shared, "pair_id": p["pair_id"],
                 **({"rule_pair": p["rule_pair"]} if "rule_pair" in p else {})}
        new_shared = rewrite(proto, new_turn[p["id"]], rules.get(p["id"]))
        before = c["assertions"]
        c["assertions"] = new_shared + [x for x in own]
        if c["assertions"] != before:
            log_assertions(c["id"], before, c["assertions"], f"with its partner {p['id']}")

    g["release_id"] = "data-ops-v0.30"
    g["contract"] = "agents/data_ops/CHARTER.md"  # the old product contract moved to plan/history (metadata only)
    g["description"] += (" v0.30 (2026-11-06, the re-grounding fix, plan/tasks/REGROUND_FIX.md): every expected output "
                         "is one the charter allows (plan/LOCKED.md items 1 to 3), changed only under LOCKED item 9's "
                         "classes and logged in evals/REGROUND_CHANGES.md. A clean run is its run-record line (turn "
                         "field run_record_line, audience run_record); a clean run that explains something is an "
                         "untagged support note; the 'All good' tag is gone; can't-see lines are in the support note; "
                         "every case has a reader; every client card asks one question. Built by "
                         "evals/extract/reground_build.py; history copy golden_set.v0.29.json.")
    GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_log(log)
    print(f"golden set v0.30 written; {len(log)} logged edits")
    return 0


def write_log(log: list) -> None:
    from collections import Counter

    counts = Counter(x[1].split()[0] for x in log)
    lines = ["# Golden-set edits of the re-grounding fix (v0.29 to v0.30)", "",
             "Every edit, with its class from `plan/LOCKED.md` item 9 (A clean run to run-record line; B can't-see "
             "lines to the support note; C reader set; D \"in your account\" reworded; E question added or "
             "support-only). \"A/C\" rows are assertion rewrites that follow the case's new output. Generated by "
             "`evals/extract/reground_build.py`; before is `evals/history/golden_set.v0.29.json`. No other edit was "
             "made. The full before and after of every case is `git diff` of `evals/golden_set.json` on this "
             "commit.", "", "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
             "| Case | Class | Before | After |", "|---|---|---|---|"]
    for cid, cls, before, after in log:
        cell = lambda s: str(s).replace("|", "/").replace("\n", " ")  # noqa: E731
        lines.append(f"| {cid} | {cls} | {cell(before)} | {cell(after)} |")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
