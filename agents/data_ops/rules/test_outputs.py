"""Tests for the charter's outputs (plan/LOCKED.md items 1 to 3, 8): common.charter_output, the run-record line, the
charter lint and the path gate's "Who reads it" table. Each must has its opposite that must still pass.

    python3 -I agents/data_ops/rules/test_outputs.py      # from the repo root; test_foundation.py runs it too
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "evals"))
sys.path.insert(0, str(HERE.parent / "plan"))

from common import ALERT, NOT_CHECKED, NOTHING, charter_output  # noqa: E402

CLEAN = ("[All good] Every order your reps sent in this period reached your ERP.\nNothing to do here.\n"
         "What we checked: 31 of 31 orders your reps sent between October 4 and November 3, 2026.")
RECOVERED = ("[All good] Every customer in the last customers file loaded.\nEarlier, the file of September 16 left out 4 "
             "customer rows; they loaded with the next file.\nWhat we checked: 5 of 5 customer files.")
CARD = ("[Needs action] 1 order can't go to your ERP.\nCan your team add the Bill to code? Reply \"Do it for me\".\n"
        "Details:\nWhat we checked: 3 of 3 orders.")
NO_QUESTION = "[Needs action] 2 orders aren't in your Orders list.\nThat's on us.\nWhat we checked: 35 of 35 orders."


def run() -> list[str]:
    bad = []

    def expect(name, ok):
        if not ok:
            bad.append(f"outputs: {name}")

    o = charter_output("BC-DO-01-L5", NOTHING, CLEAN, "client")
    expect("a clean run is its run-record line only", o["audience"] == "run_record" and o["answer"] == o["record_line"]
           and not o["note"])
    expect("the run-record line has no tag and says clean with N of M", o["record_line"].startswith(
        "Orders to the ERP: clean. Every order") and "[All good]" not in o["record_line"]
           and "Nothing to do here" not in o["record_line"] and "What we checked: 31 of 31" in o["record_line"])
    o = charter_output("BC-DO-01-L5", NOTHING, CLEAN, "client", "For SuperCat support:\n- mechanism")
    expect("a clean run drops a note that explains nothing", o["audience"] == "run_record" and not o["note"])
    o = charter_output("BC-DO-08", NOTHING, CLEAN, "support", "For SuperCat support:\n- Not checked: which collections "
                       "each file carries.")
    expect("a clean run whose note says what wasn't checked keeps that note (review of the fix)",
           o["audience"] == "support" and "Not checked" in o["note"])
    o = charter_output("BC-DO-11", NOTHING, CLEAN, "support", "For SuperCat support:\n- Serves: HelpScout #15344.")
    expect("a clean run whose note names a ticket keeps that note", o["audience"] == "support" and o["note"])
    o = charter_output("BC-DO-11", NOTHING, RECOVERED, "support", "For SuperCat support:\n- trail")
    expect("an earlier problem now recovered keeps a support note, without the tag",
           o["audience"] == "support" and o["answer"].startswith("Every customer") and o["note"]
           and "clean, see the support note" in o["record_line"])
    o = charter_output("BC-DO-01-L4", NOT_CHECKED, "[Not checked] Doesn't send orders.\nWhat we checked: 0 of 9.",
                       "client")
    expect("a check that couldn't run is a support note, never a client card",
           o["audience"] == "support" and "NOT CHECKED" in o["record_line"])
    o = charter_output("BC-DO-01-L5", ALERT, CARD, "client", "For SuperCat support:\n- trail")
    expect("the opposite: a finding the client can act on keeps its card and note", o["audience"] == "client"
           and o["answer"] == CARD and o["note"])
    expect("a finding's run-record line is its headline, untagged", o["record_line"].startswith(
        "Orders to the ERP: finding. 1 order can't go to your ERP. What we checked: 3 of 3 orders."))
    o = charter_output("BC-DO-06", ALERT, NO_QUESTION, "client")
    expect("a client card with no question becomes support-only", o["audience"] == "support")
    o = charter_output("BC-DO-08", ALERT, NO_QUESTION, "support")
    expect("a support finding stays a support note", o["audience"] == "support")

    import charter_lint

    def case(cid, expect_, audience, outcome, answer, line=None, note=""):
        t = {"audience": audience, "outcome": outcome, "answer": answer, "internal_note": note}
        if line is not None:
            t["run_record_line"] = line
        return {"id": cid, "expect": expect_, "turns": [t]}

    good = charter_output("BC-DO-01-L5", NOTHING, CLEAN, "client")
    ok_set = {"cases": [case("ok", "pass", "run_record", NOTHING, good["answer"], good["record_line"])]}
    h = charter_lint.lint(ok_set)
    expect("lint: a clean run given as its line passes", charter_lint.gate_hits(h) == 0)
    bad_set = {"cases": [
        case("a", "pass", "client", NOTHING, CLEAN, "x"),
        case("b", "pass", "client", ALERT, "We can't see inside your ERP? x", "x", "n"),
        case("c", "pass", "client", ALERT, "No question here.", "x", "n"),
        case("d", "pass", "support", ALERT, "1 order in your account was held.", "x"),
        case("e", "pass", None, ALERT, "x?", "x"),
        case("f", "pass", "support", ALERT, "x"),
        case("g", "trip", None, ALERT, "x"),
    ]}
    h = charter_lint.lint(bad_set)
    for kind, cid in (("clean_run_client", "a"), ("tag_on_clean", "a"), ("cant_see_on_client", "b"),
                      ("client_no_question", "c"), ("in_your_account", "d"), ("no_reader", "e"),
                      ("no_reader", "g"), ("no_record_line", "f"), ("clean_not_record", None)):
        expect(f"lint catches {kind}", (cid in h[kind]) if cid else bool(h[kind]))
    expect("lint: the opposite, a client card with a question and no can't-see line, is not flagged",
           "b" not in h["client_no_question"])

    import check_path

    note_ok = ("**Who reads it**\n| Output | Reader | Charter line |\n|---|---|---|\n"
               "| run-record lines | run record (Kylor, support) | \"Every load in the period has a line\" |\n\n")
    expect("path gate: a full Who reads it table passes", check_path.who_reads_problems(note_ok) == [])
    expect("path gate: no table is refused", check_path.who_reads_problems("**Serves**\n- x\n\n") != [])
    expect("path gate: a client reader that isn't Kylor is refused", check_path.who_reads_problems(
        note_ok.replace("run record (Kylor, support)", "the client's admin")) != [])
    expect("path gate: an empty charter line is refused", check_path.who_reads_problems(
        note_ok.replace('"Every load in the period has a line"', " ")) != [])
    return bad


def main() -> int:
    bad = run()
    print(f"OUTPUT TESTS: {'PASS' if not bad else 'FAIL'}")
    for b in bad:
        print(" -", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
