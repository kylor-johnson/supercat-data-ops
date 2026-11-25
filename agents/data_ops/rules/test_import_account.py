"""The per-client import account (plan/tasks/IMPORT_ACCOUNT.md, step 5b) on its six frozen, scrubbed inputs
(evals/fixtures/import_account/, written by rules/import_account.py --freeze). Fixture evidence about the builder,
never real-output validation (READ_FIRST.md, the evidence rule).

What it holds (plan/LOCKED.md item 52; plan/tasks/IMPORT_ACCOUNT.md, "Kylor on the six pages, and v0.6"):
- each client has a line for every file its context record names, in a fixed order by kind, each with a rhythm;
- the status words are Up to date, Needs attention, Confirm, Set at setup, Not set up, and the old set (Flowing, Needs
  a look, Missed, Expected, Not sent, Can't see, Set up) fails as a status;
- an automated file needs attention only when its latest expected update is missing or wasn't used, or more than one
  of its last seven was missed; a by-hand file is never missed; a follows-products file needs a row only when products
  added or changed since its last update lack what it brings; a set-at-setup file says its month;
- rows lead the page, each saying coming in or going out; a row has its three parts (and the setting, where one would
  stop it happening again), or the four parts of a Confirm; a row passes the client card's word list too;
- what is for support and what couldn't be checked sit in their own sections, never as a status; "this period", "since
  at least" and "as far back as we read" are nowhere on a page; the window is said once, in the footer;
- the earlier rulings that still stand: who refused an order (eCat's own rule or the ERP's answer, from server code); a
  nightly file counted at its nightly hour, every missed night dated, in the client's time; a stale message is a
  detail; what support thought is never "found"; a Known line never raises a row (and its opposite does);
- no internal word on the page (the plain-words gate) and every number cites a fact (the claim check): a sentence that
  fails either is an error, so the trip cases show say() refusing;
- the frozen inputs carry no email, no exporter name and no unmasked customer code; with the private reads present,
  collect() + scrub() still gives the frozen copy byte for byte.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import import_account as ia  # noqa: E402


def _accounts() -> dict:
    out = {}
    for code in ia.SIX:
        out[code] = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
    return out


def _fx(code: str) -> dict:
    return json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"))


def _line_of(acc: dict, name: str) -> dict:
    return next(ln for ln in acc["lines"] if ln["file"] == name)


def _rhythm_cases(fails: list[str]) -> None:
    """LOCKED 52(a) on L6's frozen inputs, changed one thing at a time: the rule and its opposite."""
    rec = ia.load_record("L6")

    def built(change=None, rec_=rec):
        fx = _fx("L6")
        if change:
            change(fx)
        return ia.build(fx, rec_)

    def drop(feed, days):
        def f(fx):
            fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == feed and str(ia._d(ld["at"])) in days)]
        return f

    def last_fatal(fx):
        mine = [ld for ld in fx["loads"] if ld["feed"] == "Customers"]
        max(mine, key=lambda ld: ld["at"])["fatal"] = 1

    def no_products(fx):
        fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == "Products" and ld["at"] >= "2026-10-20")]

    def gaps(fx):
        fx["products_changed_from"] = None  # as if the read's id test could prove some products old
        fx["follows"]["gaps"].update(story=3, picture=2)
        fx["follows"]["rows"] = [{"item": "ITEM-1", "name": "", "lacks": ["story", "picture"]}]

    def unread(fx):
        fx["follows"] = None

    cases = [  # (what, change, file, status, must say, must not say)
        ("the latest night missing", drop("Customers", {"2026-11-19"}), "Customers", "Needs attention",
         "The nightly customers file didn't come in on November 19.", None),
        ("one missed night of the last seven, then a good whole file", drop("Inventory", {"2026-11-15"}), "Inventory",
         "Up to date", "it came in on 6 of the last 7 days (nothing came November 15).", "\n  attention: "),
        ("two missed nights of the last seven", drop("Inventory", {"2026-11-15", "2026-11-17"}), "Inventory",
         "Needs attention", "The nightly inventory file didn't come in on November 15 and 17.", None),
        ("a missed night outside the last seven", None, "Inventory", "Up to date", "it came in on 7 of the last 7 days.",
         "\n  attention: "),
        ("the latest file not used", last_fatal, "Customers", "Needs attention", "wasn't used.", None),
        ("a by-hand file with no update in the window", no_products, "Products", "Up to date", "Manual import; last updated",
         "\n  attention: "),
        ("products since the last stories update without a story", gaps, "Product stories", "Confirm",
         "3 products added or changed since the last product stories update (November 2) are without a story", None),
        ("products since the last pictures update without a picture", gaps, "Pictures", "Confirm",
         "2 products added or changed since the last pictures update", None),
        ("the follows-products read missing", unread, "Pictures", "Up to date", "Last updated", "\n  attention: "),
    ]
    for what, change, name, status, must, must_not in cases:
        acc = built(change)
        ln = _line_of(acc, name)
        text = ia.page_text(dict(acc, lines=[ln]))
        if ln["status"] != status or must not in text or (must_not and must_not in text):
            fails.append(f"rhythm, {what}: {name} is {ln['status']!r}: {text[:300]!r}")
    acc = built(unread)
    if not any("wasn't read" in s["text"] for s in acc["unchecked"]):
        fails.append("rhythm: a missing follows-products read isn't in What we couldn't check")
    # a weekly file: met every week is up to date; nothing in its latest week needs attention
    weekly = json.loads(json.dumps(rec))
    for ln in weekly["lines"]:
        if ln["section"] == "data_in" and ln["field"] == "Products":
            ln["value"]["rhythm"] = {"kind": "automated", "every": "week", "rests_on": "a test"}
    ok = _line_of(built(None, weekly), "Products")
    late = _line_of(built(drop("Products", {f"2026-11-{d:02d}" for d in range(13, 20)}), weekly), "Products")
    if ok["status"] != "Up to date" or "Automated, weekly" not in ok["said"][0]["text"]:
        fails.append(f"rhythm, weekly and met: {ok['status']} {ok['said'][0]['text']!r}")
    if late["status"] != "Needs attention":
        fails.append(f"rhythm, weekly with its latest week missing: {late['status']}")
    # the context record refuses a rhythm it can't judge
    import context_record as cr

    srcs = cr.load_sources()
    base = next(ln for ln in rec["lines"] if ln["section"] == "data_in" and ln["field"] == "Customers")
    for bad in ({"kind": "nightly", "rests_on": "x"}, {"kind": "automated", "rests_on": "x"},
                {"kind": "by_hand", "every": "day", "rests_on": "x"}, {"kind": "set_at_setup", "rests_on": "x"},
                {"kind": "by_hand"}):
        try:
            cr.validate({"org": "L9", "lines": [dict(base, id="L9-M1", value=dict(base["value"], rhythm=bad))]}, srcs)
            fails.append(f"rhythm line let through: {bad}")
        except cr.RecordError:
            pass
    for word in ia.OLD_STATUS:  # the old words fail as statuses
        try:
            ia._line("in", "x", "", word)
            fails.append(f"old status {word!r} accepted")
        except AssertionError:
            pass


def _v07_cases(fails: list[str], accs: dict) -> None:
    """The v0.7 roll-out (plan/tasks/IMPORT_ACCOUNT.md, "Next round", items 2 to 5): the wording table cites Kylor's
    wording calls; every status cites the fact its rule rests on; every fix step rests on its full list of conditions
    in server code; subscriptions decide which files get a line. Each seeded wrong case names its page and layer, and
    its passing opposite runs on the same page."""
    comm = " ".join((ia.DATA_OPS / "COMMUNICATION.md").read_text(encoding="utf-8").split())
    for key, call in ia.P.CALLS.items():  # layer: the pattern table cites Kylor's calls (LOCKED 54(c))
        if " ".join(call.split()) not in comm:
            fails.append(f"pattern call {key!r}: its cite isn't a line of COMMUNICATION.md")
    for pid, pat in ia.P.PATTERNS.items():
        if pat.get("cites") not in ia.P.CALLS:
            fails.append(f"pattern {pid!r}: cites no call of Kylor's")
    for code, acc in accs.items():  # layer: status (every page)
        for ln in acc["lines"]:
            if not ln.get("status_cites"):
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} with no cite")
            elif ln["direction"] == "in" and ln["status"] in ("Up to date", "Live") and not any(
                    c["metric"] == "rhythm" for c in ln["status_cites"]):
                fails.append(f"{code} {ln['file']}: {ln['status']} doesn't cite its rhythm")
            for r in ln["rows"]:  # layer: fix steps
                if not r.get("conds") or r["conds"] not in ia.FIX_CONDITIONS:
                    fails.append(f"{code} {ln['file']}: a row whose steps name no list of conditions")
    for key, conds in ia.FIX_CONDITIONS.items():
        for c, where in conds:
            if not ia.CODE_LINE.search(where):
                fails.append(f"fix {key!r}: condition {c!r} has no file and line")
    # seeded wrong, L2, layer status: Picture sync with its rhythm fact taken away must fail the build
    pg = ia.Page("L2", "2026-11-11")
    ln = ia._line("in", "Picture sync", "", "Up to date", "follows_products")
    ln["rests"].append(pg.day("2026-09-29"))  # a date, but no rhythm
    try:
        ia.status_cite(pg, ln)
        fails.append("seeded wrong (L2, status): Picture sync Up to date with no rhythm fact was let through")
    except ia.StatusUncited:
        pass
    ln["rests"].append(pg.fact("the products import queues it (cdn_images.rb:16-30)", kind="feed", metric="rhythm",
                               source="server_code"))  # the passing opposite: with its rhythm from server code
    try:
        ia.status_cite(pg, ln)
    except ia.StatusUncited:
        fails.append("passing opposite (L2, status): Picture sync with its rhythm fact was refused")
    # seeded wrong, L3, layer status: a Not set up line going out that states nothing
    pg = ia.Page("L3", "2026-11-11")
    ln = ia._line("out", "Error emails", "", "Not set up")
    ln["said"].append(pg.p("emails.none"))
    try:
        ia.status_cite(pg, ln)
        fails.append("seeded wrong (L3, status): Error emails Not set up with no fact was let through")
    except ia.StatusUncited:
        pass
    ln["rests"].append(pg.num(0, "org", source="live_table", scope="recipients"))
    try:
        ia.status_cite(pg, ln)
    except ia.StatusUncited:
        fails.append("passing opposite (L3, status): Error emails with its recipient count was refused")
    # seeded wrong, L5, layer status: a Needs attention line whose row cites nothing
    pg = ia.Page("L5", "2026-11-11")
    ln = ia._line("out", "Orders to Business Central", "", "Needs attention")
    ln["rows"].append({"kind": "attention", "cites": [], "text": "x"})
    try:
        ia.status_cite(pg, ln)
        fails.append("seeded wrong (L5, status): Needs attention with an uncited row was let through")
    except ia.StatusUncited:
        pass
    # seeded wrong, L4, layer fix steps: a condition with no file and line; and a v0.7 row naming no list
    ia.FIX_CONDITIONS["_seeded"] = (("the pictures are uploaded", "the picture import"),)
    try:
        ia._conds_fact(ia.Page("L4", "2026-11-11"), "_seeded")
        fails.append("seeded wrong (L4, fix steps): a condition with no file and line was let through")
    except ValueError:
        pass
    ia.FIX_CONDITIONS["_seeded"] = (("the pictures are uploaded", "app/models/images.rb:46-58"),)
    try:
        ia._conds_fact(ia.Page("L4", "2026-11-11"), "_seeded")
    except ValueError:
        fails.append("passing opposite (L4, fix steps): a condition with its file and line was refused")
    del ia.FIX_CONDITIONS["_seeded"]
    try:
        ia._add_row(ia._line("in", "Pictures", "", "Up to date"), {"v07": True, "kind": "confirm", "text": "x", "conds": None})
        fails.append("seeded wrong (L4, fix steps): a v0.7 row with no list of conditions was let through")
    except ValueError:
        pass
    # layer subscriptions: L2 has no Sales Portal (no line); L1's tier plans can't tell (lines stay); L6 has it
    want = {"L1": None, "L2": False, "L3": None, "L6": True}
    for code, exp in want.items():
        got = ia.has_product(_fx(code).get("subscriptions"), "portal")
        if got is not exp:
            fails.append(f"{code}, subscriptions: Sales Portal is {got!r}, expected {exp!r}")
    if any(ln.get("product") == "portal" for ln in accs["L2"]["lines"]):
        fails.append("L2, subscriptions: a Sales Portal line on a client without the Sales Portal")
    if not any(ln.get("product") == "portal" for ln in accs["L6"]["lines"]):
        fails.append("L6, subscriptions (passing opposite): the Sales Portal lines are gone on a client that has it")
    # L2, layer context record: the picture sync's rhythm rests on server code, never "by hand"
    m8 = next(ln for ln in ia.load_record("L2")["lines"] if ln["id"] == "L2-M8")
    r = m8["value"]["rhythm"]
    if r["kind"] == "by_hand" or "cdn_images.rb:16-30" not in r["rests_on"] or r.get("source") != "server_code":
        fails.append("L2, context record: the picture sync's rhythm doesn't rest on the products import's code line")


# Lines whose cited facts Kylor's read of 2026-11-18 late changed (plan/tasks/IMPORT_ACCOUNT.md, that list): the
# facts-unchanged test prints these and lets them differ; every other v0.7 line cites the same facts as before the
# pattern round (evals/fixtures/import_account/facts_before_patterns.json, written from the fixtures at 3f4df5a5a).
FACTS_CHANGED = {
    ("L1", "in:Pictures"): "Kylor 2026-11-25 (round 2, notes 2 and 4): pictures grouped by where they are; the fix follows "
                           "where the products file comes from",
    ("L2", "in:Pictures"): "Kylor 2026-11-25 (round 2, notes 2 and 4): pictures grouped by where they are; the fix follows "
                           "where the products file comes from; no versions sentence",
    ("L3", "out:Error emails"): "red team 2026-11-24 (P5): no recipient is a question at the top, with a box for the address",
    ("L4", "out:Error emails"): "red team 2026-11-24 (P5): no recipient is a question at the top, with a box for the address",
    ("L5", "in:Pictures"): "Kylor 2026-11-24: the picture under another name shows the name the products file gives, and how many aren't there at all",
    ("L2", "in:Customers"): "Kylor 2026-11-19: name the customer, not a line number (one customer on several lines named once, both counted)",
    ("L1", "(page)"): "notes 2 and 4: support's answer on the emailed order (ticket 15606); the portal files named by use",
    ("L2", "out:Orders to the client's order system"): "notes 5 to 7: Infor by name; the unsaved order on record; after go-live",
    ("L3", "out:Orders to NetSuite"): "note 8: the November 11 order in NetSuite since November 16 (ticket 15633)",
    ("L4", "in:Pictures"): "note 9: SuperCat's email of October 27 on the 44 new products' pictures",
    ("L4", "(page)"): "note 9: the client's list of November 5 of items to remove",
    ("L5", "out:Orders to Business Central"): "note 2: ticket 15431 is the September 18 order, finished in Business Central",
    ("L6", "out:Orders"): "notes 2 and 11: the $8,983.00 order on record; ticket 15595 is other orders",
}
# Lines whose facts this pass changed: the check's round 1 fix list (evals/VERIFY_2026-11-18b.md, "Fix now"), printed
CHECK_FIXES = {
    ("L1", "(page)"): "fix now 6: support's November 10 answer (-1, Wi-Fi resubmit) apart from November 12's",
    ("L1", "out:Orders to QuickBooks"): "fix now 5: Resend's two conditions and QuickBooks accepting the estimate number",
    ("L2", "out:Orders to Infor"): "fix now 1 to 4: the lost-order list whole, the next-number fact, the second try "
                                   "to the still-open list, the custom-field line",
    ("L3", "out:Orders to NetSuite"): "fix now 1 and 2: the lost-order list whole",
    ("L6", "out:Orders"): "fix now 1 and 2: the lost-order list whole, the next-number fact",
}
RENAMED = {("L1", "in:Sales Portal orders"): "in:Order history", ("L1", "in:Sales Portal invoices"): "in:Invoice history",
           ("L2", "out:Orders to the client's order system"): "out:Orders to Infor"}


def _facts_by_line() -> dict:
    """Each page's lines, each with the facts its sentences cite (kind, metric, source, value), built from the fixtures."""
    cap = {}
    orig = ia.Page

    class Kept(orig):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            cap["pg"] = self

    ia.Page = Kept
    try:
        out = {}
        for code in ia.SIX:
            acc = ia.build(_fx(code), ia.load_record(code))
            reg = cap["pg"].reg

            def sig(c):
                f = reg[c]
                return f"{f.subject_kind}|{f.metric}|{f.source}|{f.value}"

            page = {}
            for ln in acc["lines"]:
                cs = [c for s in ln["said"] + ln["details"] + ln["support"] + ln["unchecked"] for c in s.get("cites", [])]
                for r in ln["rows"]:
                    cs += r["cites"] + [c for d in r.get("details", []) for c in d.get("cites", [])]
                page[ln["direction"] + ":" + ln["file"]] = sorted({sig(c) for c in cs if reg[c]})
            page["(page)"] = sorted({sig(c) for s in acc["support"] + acc["unchecked"] if not s.get("file")
                                     for c in s.get("cites", []) if reg[c]})
            out[code] = page
        return out
    finally:
        ia.Page = orig


def _free(acc: dict) -> list[str]:
    """The sentences on a page that no pattern rendered: every part of the page, the reads lines and the footer
    included (check round 1 of the pattern round, LOCKED 54(a))."""
    said = acc["headline"] + acc["support"] + acc["unchecked"] + [ln["status_said"] for ln in acc["lines"]] + \
        acc["reads_to_ask"] + acc.get("footer_said", [])
    for ln in acc["lines"]:
        said += ln["said"] + ln["details"] + ln["support"] + ln["unchecked"] + ln["rows"] + \
            [d for r in ln["rows"] for d in r.get("details", [])]
    return [s["text"][:60] for s in said if not s.get("pattern")]


def _pattern_cases(fails: list[str], accs: dict) -> None:
    """LOCKED 54: every v0.7 sentence comes from the pattern table; a free sentence or a situation with no pattern
    fails the build; COMMUNICATION.md's pattern list is the table's; the facts each line cites are unchanged except
    where Kylor's notes changed them (printed)."""
    # seeded wrong, L1, layer patterns: a sentence no pattern rendered; its passing opposite through its pattern
    pg = ia.Page("L1", "2026-11-11")
    try:
        pg.say("They go to no one.")
        fails.append("seeded wrong (L1, patterns): a free sentence on a v0.7 page was let through")
    except ia.P.FreeSentence:
        pass
    try:
        pg.p("emails.none")
    except ia.P.FreeSentence:
        fails.append("passing opposite (L1, patterns): a sentence from its pattern was refused")
    # seeded wrong, L2, layer patterns: a situation with no pattern names the facts it would use
    try:
        ia.row7(ia.Page("L2", "2026-11-11"), "attention", "row._seeded", {"head": "an order", "erp": "Infor"})
        fails.append("seeded wrong (L2, patterns): a situation with no pattern was let through")
    except ia.P.NoPattern as e:
        if "Infor" not in str(e):
            fails.append("seeded wrong (L2, patterns): the missing pattern doesn't list the facts it would use")
    # seeded wrong, L2, layer patterns: a "Reads that would add to it" line composed in place is caught by the sweep
    l2 = accs["L2"]
    if not _free(dict(l2, reads_to_ask=l2["reads_to_ask"] + [{"read": "x", "what": "y", "text": "x: y"}])):
        fails.append("seeded wrong (L2, patterns): a reads line with no pattern was let through")
    if not ia.P.in_sync():
        fails.append("COMMUNICATION.md's pattern list differs from rules/patterns.py (run patterns.py --write)")
    comm = (ia.DATA_OPS / "COMMUNICATION.md").read_text(encoding="utf-8")
    if "## When a model writes or rewords" in comm:
        fails.append("COMMUNICATION.md still has \"When a model writes or rewords\" (LOCKED 54(c))")
    for code, acc in accs.items():  # every sentence on the page names the pattern that rendered it
        free = _free(acc)
        if free:
            fails.append(f"{code}: sentences with no pattern: {free[:3]}")
    before = json.loads((ia.FIXTURES / "facts_before_patterns.json").read_text(encoding="utf-8"))
    after = _facts_by_line()
    for code, page in before.items():
        for key, facts in page.items():
            now = after[code].get(RENAMED.get((code, key), key))
            if now is None:
                fails.append(f"{code} {key}: the line is gone")
                continue
            fixed = CHECK_FIXES.get((code, RENAMED.get((code, key), key)))
            if fixed:
                print(f"IMPORT ACCOUNT facts changed by check round 1: {code} {RENAMED.get((code, key), key)}: {fixed}")
            if set(now) != set(facts):
                if fixed and (code, key) not in FACTS_CHANGED:
                    continue
                if (code, key) in FACTS_CHANGED:
                    print(f"IMPORT ACCOUNT facts changed by Kylor's notes: {code} {key}: {FACTS_CHANGED[(code, key)]}; "
                          f"{len(set(facts) - set(now))} out, {len(set(now) - set(facts))} in")
                else:
                    fails.append(f"{code} {key}: its facts changed with no note of Kylor's behind it: "
                                 f"out {sorted(set(facts) - set(now))[:2]}, in {sorted(set(now) - set(facts))[:2]}")


def _draft_cases(fails: list[str]) -> list:
    """Kylor's eight as drafts (plan/tasks/IMPORT_ACCOUNT.md, "The eight new clients, as drafts", and the orchestrator's
    rulings on Builder A's stop): every draft builds with every sentence from the pattern table and prints the draft
    mark; each new behaviour has a seeded wrong case and its passing opposite. Fixture evidence only."""
    import copy

    def build(code, change=None, rec_change=None):
        fx = copy.deepcopy(_fx(code))
        rec = copy.deepcopy(ia.load_record(code))
        if change:
            change(fx)
        if rec_change:
            rec_change(rec)
        return ia.build(fx, rec)

    def status(acc, name):
        return _line_of(acc, name)["status"]

    accs = []
    for code in ia.DRAFTS:  # every draft builds, from patterns alone, and says it is a draft at the top
        try:
            acc = build(code)
        except Exception as e:  # noqa: BLE001
            fails.append(f"{code}: the draft didn't build: {e}")
            continue
        accs.append(acc)
        for word in ("Not written yet", "retired", "main picture"):  # regression case 10 (PLUMBING.md)
            if word.lower() in ia.page_text(acc).lower():
                fails.append(f"{code}: the page says {word!r}")
        free = _free(acc)
        if free:
            fails.append(f"{code}: sentences no pattern rendered: {free[:2]}")

    # ruling 3: a weekday-only file never counts a weekend as a miss (L10, sent twice each weekday)
    if status(build("L10"), "Inventory") != "Up to date":
        fails.append("L10 Inventory: a weekday-only file came in every weekday and isn't Up to date")
    def no_flag(rec):
        for ln in rec["lines"]:
            if isinstance(ln["value"], dict) and isinstance(ln["value"].get("rhythm"), dict):
                ln["value"]["rhythm"].pop("weekdays_only", None)
    if status(build("L10", rec_change=no_flag), "Inventory") != "Needs attention":
        fails.append("L10 Inventory: seeded wrong case: without weekdays_only, the weekend should read as missed")
    def drop_weekdays(fx):
        fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == "Inventory" and ld["at"][:10] in
                                                       ("2026-11-18", "2026-11-19"))]
    if status(build("L10", drop_weekdays), "Inventory") != "Needs attention":
        fails.append("L10 Inventory: seeded wrong case: two weekdays with nothing still read as Up to date")
    if "weekdays" not in " ".join(s["text"] for s in _line_of(build("L10"), "Inventory")["said"]):
        fails.append("L10 Inventory: the weekday rhythm line isn't said")

    # ruling 4: a many-times-a-day file is judged per day: a failed last update after a good one that day is in
    def last_fails(fx, same_day=True):
        mine = [ld for ld in fx["loads"] if ld["feed"] == "Inventory"]
        last = max(mine, key=lambda ld: ld["at"])
        last["fatal"] = True
        if not same_day:
            for ld in mine:
                if ld["at"][:10] == last["at"][:10]:
                    ld["fatal"] = True
    if status(build("L7", last_fails), "Inventory") != "Up to date":
        fails.append("L7 Inventory: a good update earlier the same day didn't count the day as in")
    if status(build("L7", lambda fx: last_fails(fx, False)), "Inventory") != "Needs attention":
        fails.append("L7 Inventory: seeded wrong case: a day whose every update failed read as Up to date")

    # ruling 5: products refreshed daily: the pictures count is the current catalog's, a Confirm
    l7 = build("L7")
    pic = _line_of(l7, "Pictures")
    pn = _fx("L7").get("pictures_named")  # PLUMBING D: the picture read's two counts, when it was made
    n = int(pn["unnamed"]) + int(pn["named_missing"]) if pn else len(_fx("L7")["no_main_picture"])
    pc = _fx("L7").get("pictures_check")
    if pc:  # round 2: the rows split what the products file says, and together count every product without a picture
        n = len(_fx("L7")["no_main_picture"]) - sum(1 for v in pc["items"].values() if v["cls"] == "not_in_file" or
                                                    v.get("hidden"))  # hidden: counted once
        if pic["status"] != "Confirm" or sum(r["records"]["n"] for r in pic["rows"]) != n:
            fails.append("L7 Pictures: not one Confirm count from the current catalog")
    elif pic["status"] != "Confirm" or f"{n:,} of the" not in pic["rows"][0]["text"]:
        fails.append("L7 Pictures: not one Confirm count from the current catalog")

    # ruling 1: a file that comes in always gets a line, even for a product the client's plans don't name (L9)
    l9 = build("L9")
    if "Order history" not in {ln["file"] for ln in l9["lines"]}:
        fails.append("L9: the order history file comes in but has no line")
    gone = build("L9", lambda fx: fx.update(loads=[ld for ld in fx["loads"] if ld["feed"] != "Portal Orders"]))
    if "Order history" in {ln["file"] for ln in gone["lines"]}:
        fails.append("L9: seeded: an order history file that doesn't come in, for a product not held, still has a line")

    # v0.8 (PLUMBING B): no placeholder row anywhere; a message no catalog entry matches is listed, never rendered
    for acc in (l7, build("L12")):
        if any(r.get("placeholder") or r["text"].startswith("Not written yet") for ln in acc["lines"] for r in ln["rows"]):
            fails.append(f"{acc['code']}: a placeholder row was rendered")

    # the record's multi-currency line (L12): no amount is printed; the seeded case puts it on a client with amounts
    def multi(rec):
        rec["lines"].append({"id": "L7-K9", "section": "known_pattern", "field": "currency", "label": "Verified",
                             "source": ["seeded"], "value": {"multi_currency": True}})
    try:  # a row with an amount is refused (listed by name, not rendered) or the build fails: never printed
        acc7 = build("L7", rec_change=multi)
        if "$" in "\n".join(r["text"] for ln in acc7["lines"] for r in ln["rows"]) or not any(
                "currency" in r["reason"] for r in acc7.get("refused") or []):
            fails.append("L7 seeded multi-currency: an amount was printed")
    except ValueError as e:
        if "currency" not in str(e):
            fails.append(f"L7 seeded multi-currency: failed for another reason: {e}")
    if "$" in ia.page_text(build("L12")):
        fails.append("L12: an amount on a multi-currency client's page")

    # ruling 8: the scrub (it was a private script)
    raw = {"code": "LX", "loads": [], "messages": [
        ["error", "error=Validation failed: Billing city can't be blank: Customer # = ZZTOP"],
        ["error", "BaseItemCode: AB1: Invalid collection code: 'PROMOS'"], ["error", "Acmeerp didn't answer"]],
        "orders": {"waiting": [{"order_number": "1-2-3", "export_errors": "[HTTP error sending to http://erp.Acmeerp.com:9/svc]"}],
                   "failed": [], "by_type": [{"export_type": "Acmeerp", "order_type": "Confirmed"}]}, "settings": None}
    out = json.dumps(ia.scrub(raw, "X9"))
    for bad in ("ZZTOP", "PROMOS", "cmeerp", "AB1"):
        if bad in out:
            fails.append(f"scrub: {bad!r} survived")
    for good in ("can't be blank", "the ERP's address", "X9"):
        if good not in out:
            fails.append(f"scrub: {good!r} missing")
    return accs


def _row_check_cases(fails: list[str]) -> None:
    """PLUMBING B's row gates (rules/row_checks.py): each check fails its seeded wrong row and passes the opposite;
    every row on the fourteen rebuilt pages passes them all (a refused row is listed, never rendered)."""
    import row_checks as RC
    from facts import Registry
    reg = Registry()
    reg.register(id="f1", value="ITEM-1", subject_kind="org", subject_name="LX", metric="code", scope="all",
                 period={"as_of": "2026-11-19"}, source="import_log")
    reg.register(id="f2", value="eCat refuses it", subject_kind="org", subject_name="LX", metric="code_behavior",
                 scope="all", period={"as_of": "2026-11-19"}, source="server_code")
    inputs = {"loads": [{"at": "2026-11-18 01:00:00", "feed": "Inventory", "msgs": [0]},
                        {"at": "2026-11-19 01:00:00", "feed": "Inventory", "msgs": []}],
              "messages": [["error", "Line 7: error=Invalid value: field=nextavaildate3, value='2/29/2027', "
                                     "error=unknown date format"]], "orders": {"waiting": []}}
    import message_catalog as MC
    hit = MC.classify("Inventory", "error", inputs["messages"][0][1])
    yes = MC.yes_text(hit["entry"], "Inventory", hit["groups"])  # the entry's own yes (PLUMBING E, A)
    good = {"kind": "confirm", "text": "Item ITEM-1 is here.\nWhy it matters: x\nWhat to do:\n1. z",
            "cites": ["f1", "f2"], "values": ["ITEM-1"], "yes": yes,
            "parts": ["issue", "why", "steps"],
            "yes_src": {"entry": hit["entry"]["id"], "feed": "Inventory", "groups": hit["groups"]}}
    seeded = {
        "fact_ids_resolve": dict(good, cites=["f1", "f99"]),
        "codes_verbatim": dict(good, values=["ITEM-2"]),
        "cause_requires_fact": dict(good, cites=["f1"]),
        "choice_in_options": dict(good, yes="Yes, this is right as it is. Nothing changes on the iPads."),
        "still_true": dict(good, still={"file": "Inventory", "identity": list(MC.identity(hit)), "latest": "x"}),
        "banned_words": dict(good, text=good["text"] + " It was retired."),
    }
    if RC.run(good, reg, inputs):
        fails.append(f"row checks: the good row was refused: {RC.run(good, reg, inputs)}")
    for name, row in seeded.items():
        got = RC.run(row, reg, inputs)
        if not got or got[0] != name:
            fails.append(f"row checks: seeded {name} row not refused by {name}: {got}")
    inputs["loads"][1]["msgs"] = [0]  # the opposite: still in the latest file, so still true
    if RC.run(seeded["still_true"], reg, inputs):
        fails.append("row checks: a problem still in the latest file was refused")
    for code in ia.ORGS:  # every rendered row passes; nothing refused on the frozen inputs goes unlisted
        acc = ia.build(_fx(code), ia.load_record(code))
        for r in acc.get("refused") or []:
            if not (r.get("client") and r.get("file") and r.get("reason")):
                fails.append(f"{code}: a refused row without its name, file or reason")


def main() -> int:
    fails: list[str] = []
    accs = _accounts()
    _pattern_cases(fails, accs)
    for code, acc in accs.items():
        rec = ia.load_record(code)
        names = {ln["file"] for ln in acc["lines"]}
        for ln in rec["lines"]:
            if ln["section"] == "data_in" and ln["field"] not in {x.get("field") for x in acc["lines"]}:
                fails.append(f"{code}: no line for incoming file {ln['field']}")
            if ln["section"] == "data_in" and (ln["value"].get("rhythm") or {}).get("kind") not in ia.RHYTHMS:
                fails.append(f"{code}: incoming file {ln['field']} has no rhythm in its record line")
        subs = _fx(code).get("subscriptions")  # a product the client doesn't have never gets a line (LOCKED 53(f))
        outs = [ln for ln in rec["lines"] if ln["section"] == "data_out" and ln["value"].get("account") != "support"
                and not (ia.PRODUCT_OF.get(ln["field"]) and ia.has_product(subs, ia.PRODUCT_OF[ln["field"]]) is False)]
        if sum(1 for ln in acc["lines"] if ln["direction"] == "out") < len(outs):
            fails.append(f"{code}: fewer outgoing lines than the record names")
        order = [ia.ORDER_IN.index(ln["field"]) for ln in acc["lines"] if ln["direction"] == "in"]
        if order != sorted(order):
            fails.append(f"{code}: incoming files out of their fixed order")
        for ln in acc["lines"]:
            if ln["status"] not in ia.STATUS or ln["status"] in ia.OLD_STATUS:
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} not in the fixed set")
            if not ln["said"] and not (code in ia.V07_PAGES and ln["rows"]):  # v0.7: a row leads its line
                fails.append(f"{code} {ln['file']}: a line with nothing said")
            if ln["direction"] == "in" and ln["rhythm"] not in ia.RHYTHMS:
                fails.append(f"{code} {ln['file']}: no rhythm")
            if bool(ln["rows"]) != (ln["status"] in ("Needs attention", "Confirm")):
                fails.append(f"{code} {ln['file']}: status {ln['status']!r} with {len(ln['rows'])} rows")
            if ln["rows"] and ln["status"] != ("Needs attention" if any(r["kind"] == "attention" for r in ln["rows"]) else "Confirm"):
                fails.append(f"{code} {ln['file']}: status doesn't follow its rows")
            for r in ln["rows"]:  # every row has its parts (LOCKED 45(a), 52(b) and (d)); v0.7 rows have their own
                if r.get("v07"):
                    first = r["text"].split("\n")[0]
                    # Kylor, 2026-11-19: a related item asks one question, no "why"; "On record" goes to the support
                    # file unless it changes what the client does
                    why = [] if r.get("pattern") == "row.related" else ["why"]
                    need = ["issue"] + why + {"supercat": []}.get(r["kind"], ["steps"])  # one answer per row (round 2)
                    on_row = r["parts"][-1] == "record" and "\nOn record: " in r["text"]
                    if r["parts"][:len(need)] != need or on_row == bool(r.get("on_record")) or (
                            not on_row and not r["on_record"].startswith("On record: ")):
                        fails.append(f"{code} {ln['file']}: a v0.7 row without its parts: {first[:60]!r}")
                    if first.startswith(("What's wrong", "What we see", "Reps sent", "Follows", "Sent by hand")):
                        fails.append(f"{code} {ln['file']}: a v0.7 row that doesn't open with the issue: {first[:60]!r}")
                    if r["kind"] == "confirm" and not (r.get("reply") and r["reply"][0]["key"] == "right" and
                                                       r["reply"][0]["text"].startswith("No change: ") and
                                                       "\nWhat to do:\n1. " in r["text"]):
                        fails.append(f"{code} {ln['file']}: a Confirm row whose yes isn't the first choice of its "
                                     "one answer, or whose fix isn't numbered steps")
                    if r["kind"] == "attention" and "\nWhat to do:\n1. " not in r["text"]:
                        fails.append(f"{code} {ln['file']}: a row whose fix isn't numbered steps")
                    for hit in ia.plain_words.hits(r["text"], reader="card"):
                        word = hit.split(": ", 1)[-1].strip("'")
                        if any(re.sub(r"^[Ii]tem ", "", word) in str(v) for v in r.get("values") or []):
                            continue  # a value quoted from the client's own file (PLUMBING B: codes verbatim)
                        if "field name" not in hit:  # a field's name is allowed inside a numbered step with its path
                            fails.append(f"{code} {ln['file']}: a row a client's admin couldn't read: {hit}")
                    continue
                labels = (("What's wrong: ", "\nWhy it matters: ", "\nHow to fix it: ") if r["kind"] == "attention" else
                          ("What we see: ", "\nConfirm: ", "\nIf yes: ", "\nIf no: "))
                parts = ["wrong", "why", "fix"] if r["kind"] == "attention" else ["see", "ask", "yes", "no"]
                if r["parts"][:len(parts)] != parts or not all(x in r["text"] for x in labels) or (
                        "again" in r["parts"]) != ("\nTo stop it happening again: " in r["text"]):
                    fails.append(f"{code} {ln['file']}: a row without its parts: {r['text'][:60]!r}")
                hits = ia.plain_words.hits(r["text"], reader="card")
                if hits:
                    fails.append(f"{code} {ln['file']}: a row a client's admin couldn't read: {hits}")
            for s in ln["said"] + ln["rows"] + ln["details"] + ln["support"] + ln["unchecked"] + [
                    d for r in ln["rows"] for d in r["details"]]:
                hits = ia.plain_words.hits(s["text"], reader="note")
                vals = [str(v) for v in s.get("values") or []]
                hits = [h for h in hits if not any(re.sub(r"^[Ii]tem ", "", h.split(": ", 1)[-1].strip("'")) in v
                                                   for v in vals)]  # a value quoted from the client's own file
                if s in ln["rows"]:  # a row is written to the client: its own systems are "your" (Kylor, Nov 18 late)
                    hits = [h for h in hits if h.lower() != "second person: 'your'"]
                if hits:
                    fails.append(f"{code} {ln['file']}: plain words {hits}")
        if len(acc["headline"]) != 2:
            fails.append(f"{code}: the headline is two sentences")
        if acc["sentences_checked"] < sum(len(ln["said"]) for ln in acc["lines"]):
            fails.append(f"{code}: fewer sentences checked than said")
        if "verified" not in acc or acc["verified"] is not None:
            fails.append(f"{code}: the run record's verified mark is the verifier's to set")
    text = {c: ia.page_text(a) for c, a in accs.items()}
    for code, t in text.items():  # the layout (LOCKED 52(c)) and the words that left the page (52(a), (b))
        heads = [t.find(h) for h in ("EVERYTHING ELSE", "FOR SUPERCAT SUPPORT", "WHAT WE COULDN'T CHECK", "This page covers")]
        if -1 in heads or heads != sorted(heads):
            fails.append(f"{code}: the page's sections are missing or out of order")
        lead, rest = t.split("EVERYTHING ELSE")[0], t.split("EVERYTHING ELSE")[1].split("FOR SUPERCAT SUPPORT")[0]
        if "attention: " in rest or "confirm: " in rest or (accs[code]["lines"] and any(ln["rows"] for ln in accs[code]["lines"])
                                                             and "NEEDS ATTENTION OR A YES OR NO" not in lead):
            fails.append(f"{code}: a row below the lines that need nothing, or no lead section")
        for ln in t.split("\n"):
            if re.match(r"^(?!Coming in: |Going out: )[A-Z][^:\n]* \[", ln):
                fails.append(f"{code}: a line that doesn't say coming in or going out: {ln[:60]!r}")
        if "EVERYTHING ELSE (" not in t:
            fails.append(f"{code}: the list below the rows doesn't count its lines by status word")
        for gone in ("this period", "since at least", "as far back as we read", "Can't see", "can't be fully seen",
                     "need nothing", "needs nothing") + tuple(
                f"[{w}]" for w in ia.OLD_STATUS):
            if gone in t:
                fails.append(f"{code}: {gone!r} is still on the page")
        if code in ia.V07_PAGES:  # v0.7: these words mean nothing to a client, anywhere on the page or under a file name
            seen = (t + "\n" + "\n".join(ln["sender"] for ln in accs[code]["lines"])).lower()
            for gone in ("by hand", "set at setup", "sent by hand", "follows products"):
                if gone in seen:
                    fails.append(f"{code}: {gone!r} is on a v0.7 page")
            lead_ = [ln for ln in t.split("EVERYTHING ELSE")[0].split("\n") if ln.startswith(("Coming in: ", "Going out: "))]
            kinds = ["[Needs attention]" in ln for ln in lead_]
            if kinds != sorted(kinds, reverse=True):
                fails.append(f"{code}: a Confirm line sits above a Needs attention line")
            if not re.search(r"Up to date: \d+ of the \d+ files\.\n", t):
                fails.append(f"{code}: the headline doesn't end with the plain count of files up to date")
        if t.count("This page covers") != 1:
            fails.append(f"{code}: the window is said once, in the footer")
    # v0.8 (PLUMBING B, edit class 49): the v0.7 page-text snapshots (want / unwant) and the L3 and L4 seeded rows
    # are retired with the pages they described; the regression cases (golden set, PLUMBING.md) and the
    # rules above test the rebuilt pages. History: evals/REGROUND_CHANGES.md.
    for code in ia.SIX:  # C: what support thought is never written as found
        for k in ia._known(ia.load_record(code)):
            if re.search(r"\bsupport found\b", k["says"]):
                fails.append(f"{code}: a known line says support found what it only thought: {k['id']}")
    _rhythm_cases(fails)
    _row_check_cases(fails)
    _v07_cases(fails, accs)
    # A, on every refusal the six clients' orders carry: an eCat rule is never written as the ERP's answer.
    for code in ia.SIX:
        inputs = json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        for w in (inputs["orders"]["waiting"] or []) + (inputs["orders"]["failed"] or []):
            m = ia._erp_message(w)
            who, _always = ia.refusal(m)
            if who != "erp" and re.search(r'answered "' + re.escape(ia._norm(m)[:30]), text[code]):
                fails.append(f"{code}: eCat's own message written as the ERP's answer: {ia._norm(m)[:50]!r}")
    # Trip cases: say() refuses a bare number, an internal word and an unbacked "every".
    pg = ia.Page("L9", "2026-11-11")
    for bad in ("5 orders didn't go.", "The feed loaded fine.", "Every order went to NetSuite."):
        try:
            pg.say(bad)
            fails.append(f"say() let through {bad!r}")
        except ValueError:
            pass
    # The context record's known section refuses an unsourced clearing and an unknown kind of explanation.
    import context_record as cr

    srcs = cr.load_sources()
    base = {"id": "L9-N1", "section": "known", "field": "Customers", "label": "Verified", "source": ["HS-15492"],
            "value": {"file": "Customers", "says": "a sentence.", "explains": {"missed": ["2026-11-02"]}}}
    bad = [dict(base, label="Inferred", source=["BOARD-1106"]),
           dict(base, value=dict(base["value"], explains={"guess": True})),
           dict(base, value=dict(base["value"], explains={"missed": ["Nov 2"]}))]
    for ln in bad:
        try:
            cr.validate({"org": "L9", "lines": [ln]}, srcs)
            fails.append(f"known line let through: {ln['label']} {ln['value']['explains']}")
        except cr.RecordError:
            pass
    cr.validate({"org": "L9", "lines": [base]}, srcs)  # the opposite: a sourced, Verified line loads
    # Kylor, 2026-11-19 (plain words): the client page prints no condition the client can't act on or check, no "On
    # record" line unless its record changes what the client does, and no "To stop it happening again" on an order
    # with no customer number; each holds for every client, and its opposite is checked too.
    page = ia.page_html(list(accs.values()), {}, "t", "t")
    for bad in ("Before this works", "QuickBooks accepts the estimate number", "the copy in Order Recovery has at least",
                "the iPad still takes the order as complete", "whatever stopped eCat saving it", "On record:"):
        if bad in page:
            fails.append(f"client page: {bad!r} is for the support file (Kylor, 2026-11-19)")
    support = ia.support_html(list(accs.values()), {}, "t")
    for need in ("On record: ", "support file only (Kylor, 2026-11-19)"):
        if need not in support:
            fails.append(f"support file: {need!r} missing; it moved there from the client page")
    for code, acc in accs.items():
        for ln in acc["lines"]:
            for r in ln["rows"]:
                if r.get("pattern") == "row.no_customer_number" and "To stop it happening again" in r["text"]:
                    fails.append(f"{code}: an iPad-created customer's order can't be stopped; the row says we flag it")
    # The frozen inputs: nothing that names a client or a customer.
    for code in ia.SIX:
        raw = (ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")
        if re.search(r"[\w.+-]+@[\w.-]+\.\w+", raw):
            fails.append(f"{code}: an email in the frozen inputs")
        if not json.loads(raw).get("scrubbed"):
            fails.append(f"{code}: frozen inputs not marked scrubbed")
    # Freshness: with the private reads present, the frozen copies are what the reads give today.
    live = ia.PRIVATE / "live_2026-11-19" / "plumbing_b"  # v0.8: all fourteen frozen from the build-day live reads
    if live.is_dir():
        for code in ia.ORGS:
            saved = ia.PRIVATE / "live_2026-11-19" / ia.EIGHT_DIR if code in ia.DRAFTS else ia.PRIVATE / "live_2026-11-11" / "rerun"
            erp = next((str(ln["value"].get("erp_name")) for ln in ia.load_record(code)["lines"] if ln["section"] ==
                        "data_out" and isinstance(ln["value"], dict) and ln["value"].get("erp_name")), "")
            x = re.search(r"\bX\d+\b", erp)
            ftp = ia.PRIVATE / "ftp_2026-11-20"  # round 2: the saved FTP set and the picture record reads
            pics = ia.PRIVATE / "live_2026-11-20" / "pictures"
            more = ia.PRIVATE / "live_2026-11-25" / "round2"  # round 2: the items on $0 orders (note 10)
            fresh = ia.compact(ia.scrub(ia.collect(saved, code, "2026-11-19", live, ftp if ftp.is_dir() else None,
                                                   pics if pics.is_dir() else None, more if more.is_dir() else None),
                                        x.group(0) if x else None))
            if fresh != (ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"):
                fails.append(f"{code}: frozen inputs differ from the saved reads (run --freeze)")
    drafts = _draft_cases(fails)
    for f in fails:
        print(f"IMPORT ACCOUNT FAIL: {f}")
    print(f"IMPORT ACCOUNT: {len(accs)} pages, {sum(len(a['lines']) for a in accs.values())} lines, "
          f"{sum(a['sentences_checked'] for a in accs.values())} sentences checked; {len(drafts)} drafts, "
          f"{sum(len(a.get('unmatched') or []) for a in drafts)} messages no catalog entry matches; {len(fails)} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
