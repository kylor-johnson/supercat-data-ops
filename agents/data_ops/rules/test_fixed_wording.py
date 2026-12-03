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
    # Kylor 12-02 (Candidate 3): what's broken and why, both in the head
    assert "isn't on your reps' iPads because it has an incomplete email address" in w["head"] and '"a@b.com"' in w["steps"][0]
    assert "not in eCat" not in w["steps"][0]  # Kylor 12-02: "why do we need the 'not in eCat' wording?"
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
    assert w["head"].startswith("5 customers aren't on your reps' iPads because they have no price list in your "
                                "customers file") and "1, 2, 3 and 2 more" in w["head"]
    assert w["source"].startswith("eCat needs a price list for each customer")


def test_customers_with_different_gaps_say_what_each_is_missing():
    """Kylor on L9, 12-02: "like what is missing, this is wildly unhelpful"."""
    line = {"file": "Customers", "direction": "in"}
    r = {"pattern": "row.message", "text": "Customer 1 didn't come in.",
         "records": {"all": ["1", "2", "3"], "n": 3, "values": {
             "1": "billing state blank, billing post code blank and default price code blank",
             "2": "billing post code blank", "3": "billing post code blank"}},
         "reply_src": {"entry": "customer_invalid", "groups": {"customer": "1", "problems": "Billing state can't be "
                                                               "blank, Default price code can't be blank"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team corrects the file."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    assert "1 has no billing state, billing postcode or price list; 2 and 3 have no billing postcode" in w["head"]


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
    # and on Candidate 3: "give a quick explanation as to why those are good based on naming"
    assert w["head"].startswith("5 products show no picture on the iPad because SuperCat has no picture under the name")
    assert "2 are there under almost the same name" in w["source"] and "renames them to match" in w["source"]
    assert "product list" not in CV.face_text(w)  # Kylor: "'product list' is confusing ... you mean product file?"
    assert "images folder" in w["steps"][0]


def test_link_pictures_never_say_ftp():
    line = {"file": "Pictures", "direction": "in"}
    r = {"pattern": "row.pic_unnamed", "records": {"all": ["A1", "A2"], "n": 2},
         "reply_src": {"link": True, "groups": {"inecat": 0, "nowhere": 2}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team adds the links."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "pictures"})
    _ok(w, acts)
    assert "FTP" not in CV.face_text(w) and "picture field" in w["head"] and "web address" in w["steps"][0]


def test_orders_say_why_and_who_and_that_one_resend_fixes_it():
    line = {"file": "Orders to Infor", "direction": "out"}
    for reason, want in (("the customer is on credit hold in Infor", "credit hold"),
                         ("Infor has no ship-to 1 for customer 9", "ship-to address number 1"),
                         ("Infor was busy with another change when the order arrived and turned it away for now; "
                          "sending it again should work", "in the middle of saving another change")):
        r = {"pattern": "row.stuck", "text": f"The $100.00 order for Shop A from June 5 isn't in Infor: {reason}, so it "
             "created nothing.", "reply_src": {"replies": [{"value": ""}]},
             "reply": [{"key": "we", "kind": "radio", "text": "SuperCat resends it."},
                       {"key": "self", "kind": "radio", "text": "Your team resends it."},
                       {"key": "right", "kind": "radio", "text": "No change."}]}
        w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
        _ok(w, acts)
        # Kylor 12-02: the head says who stopped it, and (Candidate 3) why, not buried in the line below
        assert w["head"].startswith("Infor turned down the $100 order for Shop A (June 5) because ")
        assert want in w["head"], (want, w["head"])
        assert "can't ship or invoice it" in w["source"]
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
    assert "because eCat received it from the rep's iPad but never saved it, so Infor has no record of it" in w["head"]
    assert "Admin Console → Orders → Order Recovery" in w["steps"][0] and "search 1-2-3" in w["steps"][0]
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
    assert "3 of your 4 user groups ticked" in w["source"] and "Group D" in w["steps"][0]
    # Kylor 12-02: "ZERO idea what the Warehouse question is": the order field's page, not the group's own setting
    assert "not the Distribution Center setting" in w["steps"][0]
    assert w["head"].startswith("eCat didn't send the $10 order for Shop A (June 5) to Infor because the order has no "
                                "warehouse")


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
    assert 'reps see "Oak;A" and miss "sh;Elm"' in w["head"] and "your own system" in w["steps"][0]
    assert [a["key"] for a in acts] == ["self", "right"]  # no "SuperCat finds out what sends this file"


def test_stopped_portal_file_says_sales_portal_not_ipad():
    line = {"file": "Invoice history", "direction": "in"}
    r = {"pattern": "row.stopped_file", "text": "Invoice history came in each day until September 30.",
         "yes_src": {"slots": {"file": "Invoice history", "last": "2026-09-30", "every": "each day"}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team restarts it."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "stopped", "who_known": False})
    _ok(w, acts)
    assert "Sales Portal shows no invoices after" in w["head"] and "iPad" not in w["head"]  # Kylor: "wtf does this mean"


def test_quotes_say_each_reason_and_whether_the_erp_takes_quotes():
    """Kylor 12-02 (Candidate 3): "they went to <ERP> but 'didn't go in'?? ... if they are quotes and we only send
    orders, then why is there an issue?"; "what does their team need to fix???"."""
    line = {"file": "Orders to Infor", "direction": "out"}
    reply = [{"key": "setting:skip_nonconfirmed_orders", "kind": "radio", "text": "SuperCat turns it on."},
             {"key": "self", "kind": "radio", "text": "Your team fixes them."},
             {"key": "right", "kind": "radio", "text": "No change."}]
    sl = {"n": 3, "total": 300.0, "first": "2026-06-01", "last": "2026-06-09", "sent": 95,
          "why_": "2: the customer was added on an iPad and has no customer number yet, so eCat held the order; "
                  "1: Infor turned the order down, and eCat didn't keep Infor's reason"}
    r = {"pattern": "row.quotes_waiting", "yes_src": {"slots": sl}, "reply": reply}
    w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
    _ok(w, acts)
    assert w["head"].startswith("3 quotes ($300, June 1 to June 9) aren't in Infor: 2 because their customers were added")
    assert "Infor has taken 95 other quotes" in w["source"] and "sets up the 2 customers in Infor" in w["steps"][0]
    sl.update(n=1, sent=0, why_="Infor has no ship-to 1 for customer 9, so it created nothing")
    w, acts = _face(line, r, {"kind": "orders", "sys": "Infor"})
    _ok(w, acts)
    assert "because customer 9 has no ship-to address number 1 in Infor" in w["head"]
    assert "hasn't taken one yet" in w["source"] and "add ship-to address 1 for customer 9" in w["choices"]["self"]
    sl.pop("sent")
    assert _face(line, r, {"kind": "orders", "sys": "Infor"})[0] is None  # no count of sent quotes: the model writes it


def test_option_groups_use_the_ecat_word():
    """Kylor 12-02: "what are option lists??? you mean options? option groups?"."""
    line = {"file": "Option groups", "direction": "in", "sender": "manual import"}
    r = {"pattern": "row.message", "text": "Option groups A and B have no choices.",
         "records": {"all": ["A", "B"], "n": 2, "values": {"A": "line 6", "B": "line 9"}},
         "reply_src": {"entry": "option_group_no_options", "groups": {}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team adds them."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    assert w["head"].startswith("2 option groups are empty because your option groups file lists no options for them")
    assert "options list" not in CV.face_text(w)


def test_picture_limit_is_short():
    """Kylor on L11, 12-02: "so simple it's overly worded"."""
    line = {"file": "Products", "direction": "in"}
    r = {"pattern": "row.message", "text": "Item A1 names more than 6 pictures.",
         "reply_src": {"entry": "picture_limit", "groups": {"item": "A1", "max": "6", "images": "x.jpg"}},
         "reply": [{"key": "setting:enable_twelve_product_images", "kind": "radio", "text": "SuperCat turns on 12."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    assert w["head"] == "Product A1 has 7 pictures, but the iPad shows only 6, so reps don't see x.jpg."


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


def test_one_product_is_singular_in_every_pattern():
    """2026-12-02 self-review: "1 products name a picture" reached a page. Every products count agrees in number."""
    import re
    for pid, v in P.PATTERNS.items() if hasattr(P, "PATTERNS") else []:
        for t in ([v] if isinstance(v, str) else [v.get("text", ""), v.get("opener", "")] if isinstance(v, dict) else []):
            assert not re.search(r"\{[a-z_]+:num\} products\b", t or ""), pid
    assert P.render("{n:n:product} {n?names|name} a picture", {"n": 1}) == "1 product names a picture"
    assert P.render("{n:n:product} {n?names|name} a picture", {"n": 3}) == "3 products name a picture"


def test_by_hand_file_is_never_fixed_at_the_clients_system():
    """2026-12-02 self-review: a products file the client record says is loaded by hand ran 5 times in 4 days and the
    page sent the picture fix to "your product file". The record wins over a count of loads."""
    import import_account as IA
    sched = {"kind": "scheduled", "every": "week"}
    assert IA.file_origin(ours=False, cad=sched) == "system"
    assert IA.file_origin(ours=False, cad=sched, rhythm="by_hand") == "upload"
    assert IA.file_origin({"rhythm": "by_hand", "cadence": sched, "ours": True}) == "built"


def test_charge_items_are_left_out_of_picture_rows():
    """2026-12-02 self-review: a picture row asked for pictures of delivery and tax charges, items the
    client's file types N (non-stock charges). They are left out like hidden products; R products stay in."""
    import import_account as IA
    how = IA.HIDE_COLS["prodtype"][1]
    assert IA._hides("N", how) and IA._hides(" n ", how)
    assert not IA._hides("R", how) and not IA._hides("", how) and not IA._hides("F", how)


def test_cut_emails_are_said_for_every_customer_without_a_guess():
    """2026-12-02 self-review: 4 buyer emails stopped after the company name (one cut mid-word); the row guessed
    ".com" for one and named only one. One head for all 4, no guessed address."""
    line = {"file": "Customers", "direction": "in", "sender": "daily, in the bundle from the client's ERP",
            "rhythm": "automated", "cadence": {"kind": "scheduled", "every": "day"}}
    vals = {"A1": 'buyer email "x@foo"', "B2": 'buyer email "y@barbazco"'}
    r = {"kind": "attention", "pattern": "row.message", "text": "Customer A1 didn't come in: buyer's email is not valid.",
         "records": {"noun": "customers", "all": ["A1", "B2"], "n": 2, "values": vals},
         "reply_src": {"type": "message", "entry": "customer_invalid",
                       "groups": {"problems": "Buyer email is invalid", "customer": "A1"}}}
    src = CV.source_of(line, ACC)
    w, acts = _face(line, r, src)
    assert w, "no fixed wording for cut emails"
    face = CV.face_text(w)
    assert "2 customers" in face and ".com\"" not in face and "probably" not in face, face
    assert "after the company name" not in face, face  # 12-03: one of the 4 stopped mid-word


def test_long_descriptions_uploaded_by_hand_are_fixed_in_that_file():
    """2026-12-03 self-review (rules 4, 5): fresh reads put two story rows on files the client uploads by hand; they came
    out as "story" and "stay unflagged". The face says long description, sends the fix to the file and Import Data,
    names a fourth product instead of "and 1 more", and says "has none" only when the saved files agree."""
    line = {"file": "Product stories", "direction": "in", "sender": "manual import", "rhythm": "follows_products",
            "cadence": {"kind": "manual"},
            "details": [{"text": "Last updated November 2.", "pattern": "rhythm.last"}],
            "support": [{"text": "The saved files give 4 products without a story, as the read does.",
                         "pattern": "stories.files"}]}
    r = {"pattern": "row.no_story", "text": "4 of the 900 products are without a story.",
         "yes_src": {"slots": {"lead": "4 of the 900 products are without a story", "named": ["D", "A", "B"]}},
         "records": {"noun": "products", "all": ["A", "B", "C", "D"], "n": 4},
         "reply_src": {"type": "follow", "what": "story", "ours": False, "origin": "upload"},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team corrects the file."},
                   {"key": "send", "kind": "file", "text": "Your team sends SuperCat the text."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    _ok(w, acts)
    face = CV.face_text(w)
    assert "long description" in face and "story" not in face.lower().replace("product stories", ""), face
    assert "D, A, B and C" in w["head"] and "1 more" not in w["head"], w["head"]
    assert "last on November 2, and it has none for these products" in w["source"], w["source"]
    assert "Tools \u2192 Import Data" in w["steps"][0] and w["choices"]["right"].endswith("Stop flagging them."), w
    line["support"] = []
    w, acts = _face(line, r, {"kind": "by_hand", "who_known": False})
    assert w["source"].endswith("last on November 2."), w["source"]  # no "has none" without the files' agreement
    assert FW._list(["a", "b", "c", "d", "e"], 4848) == "a, b, c and 4,845 more"


def test_unnamed_pictures_say_to_add_the_name_where_the_file_is_made():
    """2026-12-03 self-review (rules 3, 4): L10's fix said upload "named by item code", but eCat shows a product's
    picture only under the name its products file gives (supercat_server product.rb, no item-code default), and L10's
    item codes have slashes. The name goes in the client's own products file; only where SuperCat makes it does
    SuperCat add the names."""
    r = {"pattern": "row.pic_unnamed", "records": {"all": ["A/1", "A/2", "A/3"], "n": 3},
         "reply_src": {"groups": {"inecat": 0, "rename": 0, "nowhere": 3}},
         "reply": [{"key": "self", "kind": "radio", "text": "Your team uploads them."},
                   {"key": "send", "kind": "file", "text": "Your team sends them."},
                   {"key": "right", "kind": "radio", "text": "No change."}]}
    line = {"file": "Pictures", "direction": "in"}
    for sender, want in (("manual import", "ImageFileName column of your products file, then upload it again"),
                         ("SuperCat builds it from your team's spreadsheet", "SuperCat adds the names to your products file")):
        acc = {"code": "L0", "lines": [{"file": "Products", "direction": "in", "sender": sender, "rhythm": "by_hand",
                                        "cadence": {"kind": "manual"}}]}
        src = {"kind": "pictures"}
        acts = CV.actions(line, r, src)
        w = FW.face(acc, line, r, src, acts)
        _ok(w, acts)
        assert want in w["steps"][0], w["steps"][0]
        if sender == "manual import":
            assert "named by item code" not in w["steps"][0], w["steps"][0]


if __name__ == "__main__":
    k = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            k += 1
    print(f"FIXED WORDING TESTS: PASS ({k})")
