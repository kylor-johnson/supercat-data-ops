"""Tests for fixed wording (rules/fixed_wording.py): every kind it covers gives the three parts (head with the so-what,
why, one "Fix:" line that says who), one choice per action key, and none of the phrases Kylor's marks rejected. Made-up
rows (no client names). When the private frozen candidate is on this Mac, every one of its rows is swept as well.
No model call."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import client_voice as CV  # noqa: E402
import fixed_wording as FW  # noqa: E402
import patterns as P  # noqa: E402

ACC = {"code": "L0", "lines": [{"file": "Products", "direction": "in", "sender": "SuperCat's job from the client's system",
                                "rhythm": "automated", "cadence": {"kind": "scheduled", "every": "many"}}]}


def _face(line, r, src):
    acts = CV.actions(line, r, src)
    return FW.face(ACC, line, r, src, acts), acts


def _ok(w, acts):
    assert w, "no fixed wording"
    assert CV.check_fixed(w, acts, P.banned_hits) == [], CV.check_fixed(w, acts, P.banned_hits)
    assert len(w["steps"]) == 1 and w["steps"][0].startswith("Fix: ")
    assert not P.face_banned_hits(CV.face_text(w)), P.face_banned_hits(CV.face_text(w))


def test_customer_one_by_hand_and_from_a_system():
    line = {"file": "Customers", "direction": "in"}
    r = {"pattern": "row.message", "text": 'Customer C1 didn\'t come in: buyer\'s email is not valid.\nIn the file: buyer '
         'email "a@b". It has no ending after the company name: is it "a@b.com"?',
         "reply_src": {"entry": "customer_invalid", "groups": {"customer": "C1", "problems": "Buyer email is invalid"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team fixes it in your ERP."},
                   {"key": "right", "kind": "radio", "text": "No change: leave it off."}]}
    w, acts = _face(line, r, {"kind": "your_system", "sys": "your ERP", "rhythm": "every day", "who_known": False})
    _ok(w, acts)
    assert "isn't on your reps' iPads, so reps can't" in w["head"] and '"a@b.com"' in w["steps"][0]
    assert "not in eCat: the next file replaces" in w["steps"][0]
    assert "your own system" in w["steps"][0] and "ERP" not in CV.face_text(w)  # 12-02 gate: "ERP" stops the admin
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    assert "your next upload brings the old value back" in w["steps"][0]  # Kylor 12-02: a re-sent file undoes it


def test_customers_many_say_the_reason_once():
    line = {"file": "Customers", "direction": "in"}
    r = {"pattern": "row.message", "text": "Customer 1 didn't come in.",
         "records": {"all": ["1", "2", "3", "4", "5"], "n": 5, "values": {k: "price list blank" for k in "12345"}},
         "reply_src": {"entry": "customer_invalid", "groups": {"customer": "1",
                                                               "problems": "Default price code can't be blank"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team corrects the file."},
                   {"key": "send", "kind": "file", "text": "Your team sends SuperCat the values."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    assert w["source"].startswith("eCat only takes a customer that has a price list") and \
        w["source"].endswith("In your customer list these have no price list.") and "1, 2, 3 and 2 more" in w["head"]


def test_pictures_lead_with_sending_and_name_the_login():
    line = {"file": "Pictures", "direction": "in"}
    r = {"pattern": "row.pic_named", "records": {"all": ["A1", "A2", "A3", "A4", "A5"], "n": 5},
         "reply_src": {"link": False, "groups": {"rename": 2, "inecat": 0, "nowhere": 3}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team uploads the 3 to the FTP pictures folder."},
                   {"key": "send", "kind": "file", "text": "Your team sends SuperCat the 3 pictures."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "pictures", "uploaded_by": "your team sends them to SuperCat"})
    _ok(w, acts)
    assert w["steps"][0].startswith("Fix: send SuperCat the 3 pictures") and "login" in w["steps"][0]
    # Kylor 12-02: "what does 'fixes its name itself' mean?" Say it: a slightly different name, linked by SuperCat
    assert "already has 2 of them under a slightly different name" in w["source"]
    assert "images folder" in w["steps"][0]


def test_link_pictures_never_say_ftp():
    line = {"file": "Pictures", "direction": "in"}
    r = {"pattern": "row.pic_unnamed", "records": {"all": ["A1", "A2"], "n": 2},
         "reply_src": {"link": True, "groups": {"inecat": 0, "nowhere": 2}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team adds the links."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "pictures"})
    _ok(w, acts)
    assert "FTP" not in CV.face_text(w) and "picture field" in w["source"] and "web address" in w["steps"][0]


def test_orders_say_why_and_who_and_that_one_resend_fixes_it():
    line = {"file": "Orders to Infor", "direction": "out"}
    for reason, want in (("the customer is on credit hold in Infor", "credit hold"),
                         ("Infor has no ship-to 1 for customer 9", "ship-to address number 1"),
                         ("Infor was busy with another change when the order arrived and turned it away for now; "
                          "sending it again should work", "Nothing is wrong with the order")):
        r = {"pattern": "row.stuck", "text": f"The $100.00 order for Shop A from June 5 isn't in Infor: {reason}, so it "
             "created nothing.", "reply_src": {"replies": [{"value": ""}]},
             "reply": [{"key": "we", "kind": "radio", "text": "SuperCat resends it."},
                       {"key": "self", "kind": "radio", "text": "Your team resends it."},
                       {"key": "right", "kind": "radio", "text": "No change."}]}
        w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
        _ok(w, acts)
        # Kylor 12-02: the head says who stopped it ("was it ever sent to Infor?")
        assert w["head"].startswith("Infor turned down the $100 order for Shop A (June 5), so the office can't ship")
        assert want in w["source"], (want, w["source"])
    r = {"pattern": "row.stuck", "text": "The $100.00 order for Shop A from June 5 isn't in Infor: Infor says zzz.",
         "reply": [{"key": "we", "kind": "radio", "text": "SuperCat resends it."}]}
    assert _face(line, r, {"kind": "orders", "sys": "Infor"})[0] is None  # an unknown reason: no guessed words


def test_order_not_saved_names_order_recovery():
    """Kylor 12-02: "how do we bring it back?" The rep submitted it; client admins can restore it themselves."""
    line = {"file": "Orders to Infor", "direction": "out"}
    r = {"pattern": "row.catalog", "text": "The $10.00 order for Shop A from June 5 was sent from an iPad but isn't saved "
         "in eCat, so it didn't reach Infor.", "details": [{"text": "Order 1-2-3 (Confirmed), sent by a rep."}],
         "reply": [{"key": "we", "kind": "radio", "text": "SuperCat recovers it."},
                   {"key": "check:in", "kind": "radio", "text": "No change: it's already in Infor."}]}
    w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
    _ok(w, acts)
    assert "submitted on a rep's iPad but never saved in eCat" in w["head"]
    assert "Admin Console → Orders → Order Recovery" in w["steps"][0] and "(1-2-3)" in w["steps"][0]
    assert "connection" not in CV.face_text(w)  # no guessed cause


def test_warehouse_names_the_groups_the_ipad_doesnt_ask():
    line = {"file": "Orders to Infor", "direction": "out"}
    r = {"pattern": "row.warehouse", "text": "The $10.00 order for Shop A from June 5 is in eCat but wasn't sent.",
         "yes_src": {"slots": {"setting": "Warehouse is already a required order field, and it is assigned to 3 of the 4 "
                                          "user groups: assign it to the other 1 group (Group D) in Admin Console"}},
         "reply": [{"key": "value", "kind": "value", "text": "SuperCat sets it."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
    _ok(w, acts)
    assert "only 3 of your 4 rep groups" in w["source"] and "Group D" in w["steps"][0]
    assert w["head"].startswith("eCat held back")


def test_text_cut_shows_what_reps_see_and_the_fix_follows_the_file():
    line = {"file": "Products", "direction": "in", "sender": "sent four times a day",
            "cadence": {"kind": "scheduled", "every": "many"}}
    r = {"pattern": "row.message", "text": 'Item A1 came in with its materials cut to 5 characters.\nThe file has '
         '"Oak;Ash;Elm"; eCat kept "Oak;A".', "records": {"n": 2, "all": ["A1", "A2"]},
         "reply_src": {"entry": "product_text_cut", "groups": {"field": "materials", "max": "5", "item": "A1"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team shortens it."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "your_system", "sys": "your ERP", "who_known": False})
    _ok(w, acts)
    assert 'reps see "Oak;A" and miss "sh;Elm"' in w["head"] and "not in eCat" in w["steps"][0]
    assert [a["key"] for a in acts] == ["self", "right"]  # no "SuperCat finds out what sends this file"


def test_stopped_portal_file_says_sales_portal_not_ipad():
    line = {"file": "Invoice history", "direction": "in"}
    r = {"pattern": "row.stopped_file", "text": "Invoice history came in each day until September 30.",
         "yes_src": {"slots": {"file": "Invoice history", "last": "2026-09-30", "every": "each day"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team restarts it."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "stopped", "who_known": False})
    _ok(w, acts)
    assert "Sales Portal shows no invoices after" in w["head"] and "iPads don't use this file" in w["head"]


def test_every_fixed_choice_starts_with_who_acts():
    line = {"file": "Error emails", "direction": "out"}
    r = {"pattern": "row.no_error_emails", "text": "No one gets an email if a daily file fails: who should?",
         "reply": [{"key": "value", "kind": "value", "text": "SuperCat adds this address:"},
                   {"key": "self", "kind": "radio", "text": "Your team adds an address."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "setting"})
    _ok(w, acts)
    assert "so the office only finds out if someone happens to notice" in w["head"]


def test_frozen_candidate_rows_when_present():
    """Every row of the newest frozen candidate on this Mac: a fixed face passes every check, and no face has a
    phrase Kylor's marks rejected (private; skipped when the private folder isn't here)."""
    runs = sorted((CV.PRIVATE_ROOT / "reports").glob("candidate*")) if (CV.PRIVATE_ROOT / "reports").is_dir() else []
    if not runs:
        return
    import import_account as IA
    names = json.loads((CV.PRIVATE_ROOT / "import_account_names.json").read_text(encoding="utf-8"))
    fix = (lambda t: IA.real_names(t, names))
    n = 0
    for f in sorted(runs[-1].glob("L*.json")):
        acc = json.loads(f.read_text(encoding="utf-8"))
        for line in acc["lines"]:
            for r in line["rows"]:
                if not r.get("voice"):
                    continue
                src = CV.source_of(line, acc, fix)
                acts = CV.actions(line, r, src)
                w = FW.face(acc, line, r, src, acts, fix)
                if w:
                    assert CV.check_fixed(w, acts, P.banned_hits) == [], (acc["code"], line["file"],
                                                                         CV.check_fixed(w, acts, P.banned_hits))
                    n += 1
    assert n >= 30, n


if __name__ == "__main__":
    k = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            k += 1
    print(f"FIXED WORDING TESTS: PASS ({k})")
