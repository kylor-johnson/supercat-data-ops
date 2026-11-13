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

from common import ALERT, NOT_CHECKED, NOTHING, add_not_checked, charter_output, lines_for  # noqa: E402

CLEAN = ("[All good] Every order that reached SuperCat from your reps in this period reached your ERP.\nNothing to do "
         "here.\nWhat we checked: 31 of 31 orders that reached SuperCat from your reps between October 4 and November 3, "
         "2026.")  # LOCKED items 17 and 19 (classes F and G)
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
    expect("a clean run whose note only says what wasn't checked is its run-record line (LOCKED item 16)",
           o["audience"] == "run_record" and not o["note"])
    o = charter_output("BC-DO-11", NOTHING, CLEAN, "support", "For SuperCat support:\n- Serves: HelpScout #15344.")
    expect("a clean run serving a ticket about this check keeps its note (LOCKED item 16)",
           o["audience"] == "support" and o["note"])
    o = charter_output("BC-DO-11", NOTHING, CLEAN, "support", "For SuperCat support:\n- See also HelpScout #15344.")
    expect("the opposite: a ticket mentioned outside the Serves line is not a reason (LOCKED item 16)",
           o["audience"] == "run_record")
    o = charter_output("BC-DO-01-L5", NOTHING, CLEAN, "client", "For SuperCat support:\n- 10 orders failed on a try "
                       "and reached the ERP on a later try.")
    expect("an earlier problem now recovered, in the note, keeps the note", o["audience"] == "support")
    o = charter_output("BC-DO-06", NOTHING, CLEAN.replace("Nothing to do here.", "9 were sent twice."), "client")
    expect("a repeat not counted is not a reason any more (LOCKED item 16)", o["audience"] == "run_record")

    lines = lines_for("BC-DO-01-L5", {"push", "erp", "netsuite"})
    expect("lines_for applies when: conditions", any("payment token" in x for x in lines)
           and not any("was held" in x for x in lines))
    expect("the opposite: no NetSuite, no token line", not any("payment token" in x for x in lines_for("BC-DO-01-L5",
                                                                                                         {"push"})))
    o = add_not_checked(charter_output("BC-DO-01-L5", NOTHING, CLEAN, "client"), lines)
    expect("a clean run's not-checked lines go on its run-record line, and no note is made (LOCKED item 16)",
           o["audience"] == "run_record" and "payment token" in o["record_line"] and o["answer"] == o["record_line"]
           and not o["note"])
    o = add_not_checked(charter_output("BC-DO-01-L5", ALERT, CARD, "client", "For SuperCat support:\n- trail"), lines)
    expect("a finding's lines go in the support note and on the line, never on the client card (LOCKED item 3)",
           "payment token" in o["note"] and "payment token" in o["record_line"] and "payment token" not in o["answer"])
    o = add_not_checked(charter_output("BC-DO-08", ALERT, NO_QUESTION, "support"), lines_for("BC-DO-08"))
    expect("a support finding with no note gets one holding the lines", o["note"].startswith("For SuperCat support")
           and "NOT CHECKED" in o["note"])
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
                      ("no_reader", "g"), ("no_record_line", "f"), ("clean_not_record", None),
                      ("note_without_not_checked", "f")):
        expect(f"lint catches {kind}", (cid in h[kind]) if cid else bool(h[kind]))
    expect("lint: the opposite, a client card with a question and no can't-see line, is not flagged",
           "b" not in h["client_no_question"])

    # follow-ups item 7 (KNOWN_LIMITS row 19, LOCKED 43): one question, one reply from the fixed set, every card
    note = ("For SuperCat support (not shown to the client):\n- On each reply (LOCKED 43): \"This is expected\": "
            "write a mark.")
    one = ("[Needs a yes] Your sales file is left out.\nIs this expected? Reply \"This is expected\" and we stop "
           "asking.\nDetails:\n- Codes: 167HO.")
    expect("one-question lint: the good card passes", charter_lint.one_question(one, note) == [])
    for why, card in (
            ("a second question in other words",
             one + "\nLet us know as well whether the customer codes below are closed accounts."),
            ("a second literal question", one + "\nAre the customer codes below closed accounts?"),
            ("a statement ask", one.replace("asking.", "asking.") + "\nTell us if any were real."),
            ("a reply outside the fixed set", one.replace('"This is expected"', '"Yes, closed"')),
            ("no reply instruction", one.replace(' Reply "This is expected" and we stop asking.', "")),
            ("two reply instructions", one + '\nReply "Done" once it\'s changed.'),
    ):
        expect(f"one-question lint catches {why}", bool(charter_lint.one_question(card, note)))
    expect("one-question lint: a reply whose next step the note doesn't name is caught",
           bool(charter_lint.one_question(one, "For SuperCat support (not shown to the client):")))
    expect("one-question lint: a quoted label with a question mark isn't a question",
           charter_lint.one_question(one.replace("Codes: 167HO.", 'Turn off "Require Photos?" in settings.'),
                                     note) == [])
    expect("one-question lint: the five-part heading that restates the reply isn't a second instruction",
           charter_lint.one_question(one.replace("Details:", 'Details:\nOr approve and we fix it (reply "Done"):'),
                                     note + '; "Done": check.') == [])

    from common import Result, quantifier_record

    r = Result("X", "0", NOTHING, 3, 3, "Every customer in the file loaded.\nWhat we checked: 3 of 3.")
    q = quantifier_record(r)
    expect("run record: an untyped run lists its quantifier sentences and records the rule NOT CHECKED",
           q["rule"].startswith("NOT CHECKED") and q["sentences"] == ["Every customer in the file loaded."])
    r.answer = "2 orders reached your ERP.\nWhat we checked: 3 of 3."
    expect("the opposite: no quantifier, nothing listed", quantifier_record(r)["sentences"] == [])

    import json as _json

    import a1_push_not_resent
    from facts import latest_read, read_as_of

    fx = _json.loads((HERE.parent / "evals" / "fixtures" / "MS-B1.json").read_text(encoding="utf-8"))
    expect("derived fixture: each section names its read", read_as_of(fx, "orders", "x") == "2026-11-03"
           and read_as_of(fx, "failed_then_exported", "x") == "2026-11-05" and latest_read(fx, "2026-11-01") == "2026-11-06")
    reg = a1_push_not_resent.evaluate(fx).cards["card"][1]
    expect("A1: the count carries its own read's date, the failed tries theirs (item 6)",
           reg["orders.submitted"].period["as_of"] == "2026-11-03" and reg["ft.count"].period["as_of"] == "2026-11-05")
    expect("the opposite: a one-read fixture's facts carry its one date",
           read_as_of({"header": {"as_of": "2026-11-03"}}, "orders", "2026-11-03") == "2026-11-03")

    from common import check_banned

    expect("banned: a client card naming the agent fails",
           bool(check_banned("Your Data Health Monitor found 2 orders.", "BC-DO-06", audience="client")))
    expect("banned: a client card promising SuperCat for Operations fails",
           bool(check_banned("This comes with SuperCat for Operations.", "BC-DO-11", audience="client")))
    expect("banned: the opposite, a support note naming the Data Health Monitor, passes",
           not check_banned("The Data Health Monitor read 31 orders.", "BC-DO-06", audience="internal"))
    expect("banned: 'operations' alone stays usable on a card",
           not check_banned("Ask your operations team to resend it.", "BC-DO-06", audience="client"))

    import checks
    import claim_check

    nc = checks.declared_lines("BC-DO-08")
    note = "For SuperCat support (not shown to the client):\n- trail\n- " + nc[0]
    out = claim_check.check(claim_check.untyped("BC-DO-08", "internal", "2100-01-01", note, nc))
    expect("claim check: a note carrying a declared line keeps its not-checked part", not out.failed)
    out = claim_check.check(claim_check.untyped("BC-DO-08", "internal", "2100-01-01", note.replace(nc[0], "trail 2"), nc))
    expect("claim check: a note with no not-checked part fails (not_checked absent)",
           out.failed and "not_checked (absent)" in out.required_dropped)
    out = claim_check.check(claim_check.untyped("BC-DO-08", "internal", "2100-01-01",
                                                note.replace(nc[0], nc[0].replace("NOT CHECKED", "not looked at")), nc))
    expect("claim check: a reworded line counts as absent", out.failed)
    out = claim_check.check(claim_check.untyped("X", "internal", "2100-01-01", note, None))
    expect("claim check: a case with no check.yml is matched on the words NOT CHECKED", not out.failed)
    good = {"check": "Z", "not_checked": [{"line": "A thing: NOT CHECKED."}]}
    expect("check.yml: a block with an unconditional NOT CHECKED line is valid", checks.SAYS_NOT_CHECKED.search(
        good["not_checked"][0]["line"]) is not None)
    import tempfile
    from pathlib import Path as _P

    def problems(block: str) -> list[str]:
        d = _P(tempfile.mkdtemp())
        (d / "Z").mkdir()
        src = (checks.CHECKS / "BC-DO-08" / "check.yml").read_text().split("# What this check can't see")[0]
        (d / "Z" / "check.yml").write_text(src.replace("check: BC-DO-08", "check: Z").replace("owns_cases:", "owns_x:")
                                           + "owns_cases: []\n" + block)
        (d / "Z" / "contract.md").write_text("x")
        keep, checks.CHECKS = checks.CHECKS, d
        try:
            return [b for b in checks.validate({"cases": []}) if b.startswith("Z:")]
        finally:
            checks.CHECKS = keep
    expect("check.yml: no not_checked lines and no none_because is refused",
           any("no not_checked" in b for b in problems("not_checked: []\n")))
    expect("check.yml: the opposite, none_because with a reason, is valid",
           not any("not_checked" in b for b in problems("not_checked: []\nnone_because: it reads the whole set\n")))
    expect("check.yml: a line that says neither NOT CHECKED nor can't see is refused",
           any("says neither" in b for b in problems("not_checked:\n- line: Rows sent per file.\n")))
    expect("check.yml: a line with a digit is refused",
           any("digit" in b for b in problems("not_checked:\n- line: The 3 files: NOT CHECKED.\n")))
    expect("check.yml: every line conditional is refused",
           any("one must always apply" in b for b in problems("not_checked:\n- line: X: NOT CHECKED.\n  when: erp\n")))

    # LOCKED 45(b) and (d): the plain-words gate (rules/plain_words.py) refuses the words COMMUNICATION.md lists,
    # lets plain words through, allows a column name only inside a step that says where it is, and trips on every
    # one of Kylor's 16 "don't send" outputs
    import plain_words

    for bad_text, kind in (("Your ERP refused 4 orders.", "refused"), ("1 order isn't in your Orders list.", "Orders list"),
                           ("It reached SuperCat on May 2.", "reached SuperCat"), ("Every load has a line.", "load"),
                           ("client context record L1-D1, Verified", "record id"), ("evaluated 3 of 3", "label"),
                           ("Sorted by the rows-outside-the-catalog check.", "check word"),
                           ("Put it in MappedBillToCode.", "field name"), ("We checked the import log.", "import log"),
                           ("It didn't come, because the job stopped.", "because")):
        expect(f"plain-words gate refuses {kind!r}", any(h.startswith(kind) for h in plain_words.hits(bad_text, "card")))
    plain = ("4 orders from November didn't get into Business Central. We sent each one, and Business Central sent it "
             "back with an error, so they won't ship until they're fixed.\nAn order Sam sent from their iPad on "
             "November 3 didn't save in SuperCat. It isn't in Admin Console → Orders.")
    expect("plain-words gate passes COMMUNICATION.md's own rewrites", plain_words.hits(plain, "card") == [])
    expect("plain-words gate allows a column name inside a step that says where",
           plain_words.hits("2. Put the iPad's code in the MappedBillToCode column of your customers file.", "card") == [])
    expect("plain-words gate: import log and UTC are allowed in a support note, not on a card",
           plain_words.hits("The import log shows it at 06:10 UTC.", "note") == []
           and plain_words.hits("The import log shows it at 06:10 UTC.", "card") != [])
    sys.path.insert(0, str(HERE.parent / "evals"))
    import charter_lint

    ds = charter_lint.dont_send()
    expect("all 16 of Kylor's don't-send outputs are in the set", len(ds) == 16)
    expect("the gate trips on each of Kylor's don't-send outputs",
           all(plain_words.hits(i["text"], "card" if i["kind"] == "client card" else "note") for i in ds))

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
