"""Tests for the writer's code checks, sources and actions (rules/client_voice.py; LOCKED 57). No model call."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import client_voice as CV  # noqa: E402

FACTS = {"f1": {"show": "17", "what": "customer count"}, "f2": {"show": "November 9", "what": "load date"},
         "f3": {"show": "C100", "what": "org code"}, "f4": {"show": "HC IMPORTS LLC", "what": "org code"}}
ACTS = [{"key": "send", "actor": "team", "kind": "file"}, {"key": "right", "actor": "none", "kind": "radio"}]
GOOD = {"head": "{f1} customers aren't on your reps' iPads.", "source": "This list is uploaded by hand; the last came "
        "in on {f2}.", "steps": ["Fix: fill in the price list for each and upload it again."],
        "choices": {"send": "Your team sends SuperCat the price lists.", "right": "No change: Stop flagging them."}}


def test_good_row_passes():
    assert CV.check_written(GOOD, FACTS, ACTS) == []


def test_typed_digit_and_value_fail():
    w = dict(GOOD, head="17 customers, like HC Imports LLC, aren't on the iPads.")
    bad = CV.check_written(w, FACTS, ACTS)
    assert any("typed a digit" in b for b in bad) and any("HC IMPORTS LLC" in b for b in bad)


def test_unknown_fact_and_missing_choice_fail():
    w = dict(GOOD, head="{f9} customers are missing.", choices={"send": GOOD["choices"]["send"]})
    bad = CV.check_written(w, FACTS, ACTS)
    assert any("f9" in b for b in bad) and any("action keys" in b for b in bad)


def test_actor_and_stop_flagging():
    w = dict(GOOD, choices={"send": "SuperCat gets the file.", "right": "No change: leave it."})
    bad = CV.check_written(w, FACTS, ACTS)
    assert any("who acts" in b for b in bad) and any("Stop flagging" in b for b in bad)


def test_never_say():
    for text, why in (("This page stops flagging it.", "this page"), ("We fix the story.", "we"),
                      ("Set the DefaultPriceCode.", "field name"), ("Fill each option group.", "option group"),
                      ("It came in since at least June.", "since at least"),
                      ("Open Admin Console → Orders → Edit.", "link table")):
        bad = CV.check_written(dict(GOOD, steps=[text]), FACTS, ACTS)
        assert bad, (text, why)


def test_false_positives_stay_quiet():
    facts = dict(FACTS, f5={"show": "dimensions", "what": "org code"})
    w = dict(GOOD, steps=["Fix: shorten the dimensions in your system; Admin Console → Orders → Orders lists each one."])
    assert CV.check_written(w, facts, ACTS) == []
    assert CV.check_written(dict(GOOD, source=""), FACTS, ACTS) == []  # a setting row has no file


def test_markup_stripped_and_refused():
    assert CV.fill("Open <a>Admin Console → Orders → Orders</a>.", FACTS) == "Open Admin Console → Orders → Orders."
    assert any("markup" in b for b in CV.check_written(dict(GOOD, steps=["See <a>this</a>."]), FACTS, ACTS))


def test_fill_and_show():
    assert CV.fill("{f1} on {f2}", FACTS) == "17 on November 9"
    assert CV.show("2026-06-25", "date", "2026-11-19") == "June 25"
    assert CV.show("2025-07-18", "date", "2026-11-19") == "July 18, 2025"
    assert CV.show("$28,392.00", "amount", "2026-11-19") == "$28,392"
    assert CV.show(6131, "count", "2026-11-19") == "6,131"


def test_measures():
    ok = dict.fromkeys(CV.MEASURES, 1)
    assert CV.measures_pass(ok)[0]
    assert not CV.measures_pass(dict(ok, directness=0))[0]  # no zeros
    assert not CV.measures_pass(dict(ok, directness=0.5, coherence=0.5, actionability=0.5))[0]  # 0.75


def _line(**kw):
    return dict({"direction": "in", "file": "Customers", "sender": "", "rhythm": "", "cadence": {}, "rows": []}, **kw)


def test_sources():
    acc = {"lines": []}
    assert CV.source_of(_line(rhythm="by_hand", sender="manual import"), acc)["kind"] == "by_hand"
    assert not CV.source_of(_line(rhythm="by_hand", sender="manual import"), acc)["who_known"]
    assert CV.source_of(_line(rhythm="by_hand", sender="manual import: the client sends it by FTP"), acc)["who_known"]
    assert CV.source_of(_line(rhythm="automated", sender="nightly from QuickBooks (SuperCat's job)",
                              cadence={"every": "day"}), acc)["kind"] == "supercat_pull"
    assert CV.source_of(_line(rhythm="automated", sender="pulled from exporter X3 every night"), acc)["kind"] == \
        "supercat_pull"
    assert CV.source_of(_line(rhythm="automated", sender="daily, in the bundle from the client's ERP"), acc)["kind"] \
        == "your_system"
    assert CV.source_of(_line(rhythm="by_hand", sender="manual import: SuperCat builds it from the client's "
                              "spreadsheet"), acc)["kind"] == "supercat_built"
    assert CV.source_of(_line(rhythm="by_hand", sender="came in each day until September 30"), acc)["kind"] == "stopped"
    assert CV.source_of(_line(direction="out", file="Orders to Infor"), acc) == {"kind": "orders", "sys": "Infor",
                                                                                   "note": ""}


def _row(reply, **kw):
    return dict({"pattern": "row.stuck", "kind": "attention", "text": "x", "reply": reply, "reply_src": {}}, **kw)


def test_actions_one_no_change_and_no_undoable_team_choice():
    reply = [{"key": "value", "kind": "value", "text": "SuperCat puts this promo code on the order", "value": ""},
             {"key": "self", "kind": "radio", "text": "Your team makes the change and clicks Resend order"},
             {"key": "right", "kind": "radio", "text": "No change: it isn't wanted"},
             {"key": "check:in", "kind": "radio", "text": "No change: it's already in Infor"}]
    r = _row(reply, reply_src={"replies": [{"value": "promo code (blank to clear it)"}]})
    acts = CV.actions(_line(direction="out", file="Orders to Infor"), r, {"kind": "orders"})
    keys = [a["key"] for a in acts]
    assert "self" not in keys and keys.count("right") == 1 and "clear" in keys


def test_actions_find_out_only_for_a_stopped_file():
    """Kylor 12-02: a working feed's fix is at its source; asking who sends it only matters when it stopped."""
    reply = [{"key": "self", "kind": "radio", "text": "Your team fixes it in your ERP"}]
    acts = CV.actions(_line(), _row(reply, pattern="row.message"), {"kind": "your_system", "who_known": False})
    assert [a["key"] for a in acts] == ["self", "right"]
    acts = CV.actions(_line(), _row(reply, pattern="row.stopped_file"), {"kind": "stopped", "who_known": False})
    assert [a["key"] for a in acts] == ["self", "find_out", "right"]


def test_actions_at_most_four_and_every_row_has_a_fix():
    reply = [{"key": k, "kind": "radio", "text": t} for k, t in (
        ("value", "SuperCat corrects the file"), ("send", "Your team sends SuperCat the values"),
        ("self", "Your team corrects the file"), ("bulk:remove", "Your team takes them out"),
        ("right", "No change: leave them off"))]
    acts = CV.actions(_line(), _row(reply, pattern="row.message"), {"kind": "by_hand"})
    assert len(acts) <= 4 and any(a["actor"] != "none" for a in acts)


def test_no_box_the_client_cant_fill():
    reply = [{"key": "rename", "kind": "value", "text": "SuperCat renames the 3", "value": "a, b"},
             {"key": "codes:A", "kind": "value", "text": "SuperCat lists these codes in A", "value": ""},
             {"key": "send", "kind": "file", "text": "Your team sends SuperCat the codes"}]
    acts = CV.actions(_line(), _row(reply, pattern="row.message"), {"kind": "by_hand"})
    assert [a["key"] for a in acts] == ["rename", "send", "right"] and acts[0]["kind"] == "radio"
    r = _row([{"key": "value", "kind": "value", "text": "SuperCat puts this customer number on it", "value": ""}],
             pattern="row.no_customer_number", text="the order has no customer number")
    acts = CV.actions(_line(direction="out", file="Orders to QuickBooks"), r, {"kind": "orders"})
    assert acts[0]["kind"] == "radio" and "once the customer is set up" in acts[0]["does"]



def test_reader_sees_details():
    r = {"text": "Some pictures are missing.\n1. Put each in /images on the FTP site.\nTo stop it happening again, name them.",
         "details": [{"text": "Each product: A1, B2"}]}
    d = CV.details_of(r)
    assert d[0] == "Each product: A1, B2" and d[1].startswith("Exact steps: 1. Put each in /images")
    assert "To stop it happening again" in d[1]
    assert CV.details_of({"text": "Nothing numbered."}) == []


def test_picture_folder_in_details_not_for_links():
    r = {"pattern": "row.pic_named", "text": "17 products", "details": [{"text": "The 17 products: A1"}],
         "reply_src": {"type": "pictures", "link": False, "groups": {"nowhere": 14}}}
    assert CV.PIC_FOLDER in CV.details_of(r) and "/images" in CV.PIC_FOLDER
    r["reply_src"]["link"] = True  # pictures by web link from the client's catalog system: the fix is the link
    assert CV.PIC_FOLDER not in CV.details_of(r)
    r["reply_src"].update(link=False, groups={"nowhere": 0})  # nothing to upload: no folder
    assert CV.PIC_FOLDER not in CV.details_of(r)


def test_gold_reader_rows_strip_markup():
    g = {"rows": [{"kind": "k", "head": "H", "source": "S", "steps": ["Open <a>Admin Console → Orders → Orders</a>."],
                   "choices": ["No change: fine. Stop flagging it."], "details": "See <a>Images</a>."}]}
    rows = CV.gold_reader_rows(g)
    assert rows[0]["id"] == "G0" and "<a>" not in rows[0]["face"] and rows[0]["details"] == "See Images."


def test_picture_fix_in_two_parts_is_one_choice():
    line = {"direction": "in", "file": "Pictures"}
    r = {"pattern": "row.pic_named", "reply": [
        {"key": "rename", "kind": "radio", "text": "SuperCat renames the 3 to match your product list."},
        {"key": "self", "kind": "radio", "text": "Your team uploads the 14 to the pictures folder."},
        {"key": "send", "kind": "file", "text": "Your team sends SuperCat the 14 pictures."},
        {"key": "right", "kind": "radio", "text": "No change: these don't need pictures."}]}
    acts = CV.actions(line, r, {"kind": "pictures", "uploaded_by": "the client or SuperCat, to the FTP site"})
    keys = [a["key"] for a in acts]
    assert "rename" not in keys and keys.count("right") == 1
    assert all("renames the 3" in a["does"] for a in acts if a["key"] in ("self", "send"))


def test_unreached_rows_keep_their_latest_words():
    line = {"file": "Pictures", "rows": [{"pattern": "row.pic_named", "text": "17 products"},
                                          {"pattern": "row.pic_named", "text": "other"}]}
    acc = {"lines": [line]}
    earlier = {CV.row_key(line, line["rows"][0]): {"head": "Old words", "failed": ["cold reader"]}}
    line["rows"][1]["voice"] = {"head": "This run's words"}
    assert CV.fill_unreached(acc, earlier) == 1
    assert line["rows"][0]["voice"]["head"] == "Old words" and line["rows"][0]["voice"]["unreached"]
    assert line["rows"][1]["voice"]["head"] == "This run's words"

def test_fix_is_one_step_and_marks_phrases_fail():
    """Kylor's marks, 12-01: one "Fix:" step that says who; the phrases he rejected fail any written row."""
    assert any("one step" in b for b in CV.check_written(dict(GOOD, steps=["Do this.", "Then that."]), FACTS, ACTS))
    for phrase in ("your catalog system", "it never arrived", "the pictures folder", "under another name"):
        bad = CV.check_written(dict(GOOD, source=f"It comes from {phrase}."), FACTS, ACTS)
        assert any("marks rejected" in b for b in bad), phrase


def test_kept_rows_drop_old_versions_and_rejected_rows(tmp=None):
    import json, tempfile
    d = Path(tempfile.mkdtemp())
    line = {"file": "Pictures", "direction": "in", "rows": [{"pattern": "row.pic_named", "text": "a"},
                                                           {"pattern": "row.pic_named", "text": "b"}]}
    line["rows"][0]["voice"] = {"head": "old", "cold": {"ten_year": {}}, "failed": []}  # an old version: never kept
    line["rows"][1]["voice"] = {"head": "new", "cold": {"ten_year": {}}, "failed": [], "version": CV.VERSION}
    (d / "L1.json").write_text(json.dumps({"code": "L1", "lines": [line]}))
    kept = CV.kept_from(str(d))
    assert list(kept) == [CV.row_key(line, line["rows"][1])]


def test_same_reason_said_once():
    t = "The 3 customers: 1 (price list blank), 2 (price list blank), 3 (price list blank)."
    assert CV.same_reason_once(t) == "The 3 customers, each with price list blank: 1, 2, 3."
    mixed = "The 2 products: A (named \"a.jpg\", not in eCat), B (rename \"b.jpeg\" to \"b.jpg\")."
    assert CV.same_reason_once(mixed) == mixed



def test_details_steps_cover_every_record():
    """A row about many records says its steps of all of them, not the first one (Kylor 12-02, 17 customers)."""
    r = {"records": {"all": ["C100", "C200"], "n": 2, "noun": "customers"},
         "text": "x\n1. Correct customer C100: default price code is blank.\n2. Correct line 12 in the customers file."}
    got = CV.details_of(r)[-1]
    assert "C100" not in got and "each of the 2 customers listed" in got and "each one's line in" in got, got
    one = {"records": {"all": ["C100"], "n": 1}, "text": "x\n1. Correct customer C100."}
    assert "C100" in CV.details_of(one)[-1]


def test_fixed_rows_details_drop_the_old_steps():
    """A fixed row's Fix line is its steps; the build's old steps contradicted it (12-02: 4 of 7 failing rows)."""
    r = {"pattern": "row.pic_named", "text": "x\n1. Rename the 3 in the FTP pictures folder.",
         "reply_src": {"groups": {"rename": "3", "nowhere": "14"}}, "details": [{"text": "The 17 products: A, B."}]}
    d = CV.details_of(r, fixed=True)
    assert not any(x.startswith("Exact steps") for x in d) and any("SuperCat does the renames" in x for x in d), d
    assert any(x.startswith("Exact steps") for x in CV.details_of(r, fixed=False))

if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            n += 1
    print(f"CLIENT VOICE TESTS: PASS ({n})")
