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
        fx["loads"] = [ld for ld in fx["loads"] if not (ld["feed"] == "Products" and ld["at"] >= "2026-10-12")]

    def gaps(fx):
        fx["products_changed_from"] = None  # as if the read's id test could prove some products old
        fx["follows"]["gaps"].update(story=3, picture=2)
        fx["follows"]["rows"] = [{"item": "ITEM-1", "name": "", "lacks": ["story", "picture"]}]

    def unread(fx):
        fx["follows"] = None

    cases = [  # (what, change, file, status, must say, must not say)
        ("the latest night missing", drop("Customers", {"2026-11-11"}), "Customers", "Needs attention",
         "The nightly customers file didn't come in on November 11.", None),
        ("one missed night of the last seven, then a good whole file", drop("Inventory", {"2026-11-07"}), "Inventory",
         "Up to date", "it came in on 6 of the last 7 days (nothing came November 7).", "\n  attention: "),
        ("two missed nights of the last seven", drop("Inventory", {"2026-11-07", "2026-11-09"}), "Inventory",
         "Needs attention", "The nightly inventory file didn't come in on November 7 and 9.", None),
        ("a missed night outside the last seven", None, "Inventory", "Up to date", "it came in on 7 of the last 7 days.",
         "\n  attention: "),
        ("the latest file not used", last_fatal, "Customers", "Needs attention", "wasn't used.", None),
        ("a by-hand file with no update in the window", no_products, "Products", "Up to date", "Manual import; last updated",
         "didn't come in"),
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
    late = _line_of(built(drop("Products", {f"2026-11-{d:02d}" for d in range(5, 12)}), weekly), "Products")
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
        if not ia.page_text(acc).startswith(ia.DRAFT_MARK + "\n"):
            fails.append(f"{code}: the draft page doesn't open with {ia.DRAFT_MARK!r}")
        free = _free(acc)
        if free:
            fails.append(f"{code}: sentences no pattern rendered: {free[:2]}")
    if ia.page_text(ia.build(_fx("L1"), ia.load_record("L1"))).startswith(ia.DRAFT_MARK):
        fails.append("L1: a page that isn't a draft carries the draft mark")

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
    n = len(_fx("L7")["no_main_picture"])
    if pic["status"] != "Confirm" or f"{n:,} of the" not in pic["rows"][0]["text"]:
        fails.append("L7 Pictures: not one Confirm count from the current catalog")

    # ruling 1: a file that comes in always gets a line, even for a product the client's plans don't name (L9)
    l9 = build("L9")
    if "Order history" not in {ln["file"] for ln in l9["lines"]}:
        fails.append("L9: the order history file comes in but has no line")
    gone = build("L9", lambda fx: fx.update(loads=[ld for ld in fx["loads"] if ld["feed"] != "Portal Orders"]))
    if "Order history" in {ln["file"] for ln in gone["lines"]}:
        fails.append("L9: seeded: an order history file that doesn't come in, for a product not held, still has a line")

    # rulings 6 and 9: a situation with no pattern is one placeholder row on a draft and fails a page that isn't one
    waiting = [r for r in _line_of(l7, "Orders to Exporter X3")["rows"] if r.get("placeholder")]
    if len(waiting) != 1 or not waiting[0]["text"].startswith("Not written yet: "):
        fails.append("L7: the waiting orders and quotes aren't one placeholder row")
    if not any(u["key"] == "waiting_orders" and u["facts"].get("quotes") for u in l7["unwritten"]):
        fails.append("L7: the waiting orders' facts aren't on the list for Kylor")
    if not any(r.get("placeholder") for r in _line_of(build("L12"), "Pictures")["rows"]):
        fails.append("L12 Pictures: the colour-space warning isn't a placeholder row")
    saved = ia.DRAFTS
    try:
        ia.DRAFTS = tuple(c for c in saved if c != "L12")
        try:
            build("L12")
            fails.append("L12 as a page that isn't a draft: a situation with no pattern didn't fail the build")
        except ia.P.NoPattern:
            pass
    finally:
        ia.DRAFTS = saved

    # the record's multi-currency line (L12): no amount is printed; the seeded case puts it on a client with amounts
    def multi(rec):
        rec["lines"].append({"id": "L7-K9", "section": "known_pattern", "field": "currency", "label": "Verified",
                             "source": ["seeded"], "value": {"multi_currency": True}})
    try:
        build("L7", rec_change=multi)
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
    if "PROMOS" not in json.dumps(ia.scrub(dict(raw, code="L6"))):  # the six keep the scrub they were frozen with
        fails.append("scrub: the six's frozen copies would change under the new steps")
    return accs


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
                    need = ["issue"] + why + (["steps"] if r["kind"] == "attention" else ["yes", "no", "notes"])
                    on_row = r["parts"][-1] == "record" and "\nOn record: " in r["text"]
                    if r["parts"][:len(need)] != need or on_row == bool(r.get("on_record")) or (
                            not on_row and not r["on_record"].startswith("On record: ")):
                        fails.append(f"{code} {ln['file']}: a v0.7 row without its parts: {first[:60]!r}")
                    if first.startswith(("What's wrong", "What we see", "Reps sent", "Follows", "Sent by hand")):
                        fails.append(f"{code} {ln['file']}: a v0.7 row that doesn't open with the issue: {first[:60]!r}")
                    if r["kind"] == "confirm" and not all(v in r["text"] for v in (
                            "\n[ ] Yes, this is right as it is. ", "\n[ ] No, fix it:\n1. ", "\nNotes: ")):
                        fails.append(f"{code} {ln['file']}: a Confirm row without its drawn reply choices")
                    if r["kind"] == "attention" and "\nWhat to do:\n1. " not in r["text"]:
                        fails.append(f"{code} {ln['file']}: a row whose fix isn't numbered steps")
                    for hit in ia.plain_words.hits(r["text"], reader="card"):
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
    want = [  # (client, must appear)
        # the nightly hour, every missed night dated, in the client's time (ruling B); now a detail under the file
        ("L1", "Coming in: Customers [Up to date]: Automated, nightly; it came in on 6 of the last 7 days (nothing came November 5)."),
        ("L1", "it came in at its nightly hour on 19 of 23 nights. Nothing came November 2, 3 and 5;"),
        ("L1", "it came in at its nightly hour on 18 of 23 nights. Nothing came October 21 and November 3;"),
        # round 2 (the sixth verifier), 14: a Known line names the nights that file itself missed
        ("L1", "Known: the nightly QuickBooks jobs stopped until the change of November 4 went in (an update earlier that day came before it); this file's nightly run didn't come at its hour on November 2, 3 and 4 and came back on November 6."),
        ("L1", "this file's nightly run didn't come at its hour on November 3 and 4 and came back on November 5."),
        ("L1", "Coming in: Inventory [Up to date]"),
        ("L1", "support: Inventory: Not in our notes: since October 20 it also came in 9 times outside the nightly run"),
        ("L1", "support: Customers: Not in our notes: since October 20 it also came in 10 times outside the nightly run"),
        # L1 per Kylor: the stuck order leads, in the client's words; the rest is the summary or for support
        # round 3 (the seventh verifier), 1: the two QuickBooks fields the steps depend on, before the wait
        # v0.7 sample (L1; Kylor's read of 2026-11-18): the issue first, numbered steps, Confirm with drawn choices
        ("L1", "Going out: Orders to QuickBooks [Needs attention]\n  attention: The $8,800.00 order for NAME-"),
        # Kylor, 2026-11-18 late (note 3): the same fix, worded plainer; the customers file is his daily QuickBooks import
        ("L1", "from October 27 isn't in QuickBooks: the order has no customer number, so eCat couldn't send it.\nThis happens when a rep adds a new customer on the iPad that isn't in QuickBooks yet: your customers file comes from QuickBooks each night, so eCat has the customer's number only once the customer is set up there.\nWhy it matters: "),
        ("L1", "To confirm: whether a retired related item should come back and whether the products without a main picture are right as they are. Up to date: 6 of the 9 files.\nNEEDS ATTENTION OR A YES OR NO\nGoing out: Orders to QuickBooks [Needs attention]\n"),
        # note 4: the portal files named by what they do; the iPad's sales history is another file
        ("L1", "Coming in: Order history [Up to date]"), ("L1", "Coming in: Invoice history [Up to date]"),
        ("L1", "support: Order history and Invoice history: eCat Online's Sales Portal pages show them"),
        ("L1", "\nWhat to do:\n1. In QuickBooks, find NAME-"),
        ("L1", "or set it up as a customer: active, not a sub-customer, with its Customer # filled in (20 characters or fewer, and not a number another customer has), its name and billing address (street, city, province or state, postal code and country), a default sales tax code (GST/HST), and, if it has an email, a valid one.\n2. The next morning, after your nightly customers file from QuickBooks, look for the customer in Admin Console → Customers → Customers."),
        ("L1", "3. Admin Console → Orders → Orders, search for the order number, open it, click Edit beside Bill to, put the Customer # in Bill to code, and click Save.\n4. Click Resend order at the top of the order."),
        ("L1", "On record: nothing with the client about this order in tickets or emails (read November 18); a SuperCat note of November 13"),
        ("L1", "  details: Reps sent 122 orders from their iPads, and all 122 are saved in eCat."),
        ("L1", "Coming in: Pictures [Confirm]\n  confirm: 4 of the 5,778 products are without a main picture on the iPad: "),
        ("L1", "[ ] Yes, this is right as it is. These products won't be flagged again.\n[ ] No, fix it:\n1. Upload their pictures to the FTP pictures folder"),
        ("L1", "Coming in: Products [Confirm]\n  confirm: A product still links to ITEM-"),
        ("L1", ", which was retired from eCat: was ITEM-"), ("L1", " taken out of your products file on purpose?\nThe product: "),
        ("L1", "related items in your products file, so future imports stay right.\n[ ] No, fix it:\n1. Put ITEM-"),
        ("L1", "On record: nothing on record in tickets or emails (read November 18)."),
        ("L1", "  details: Manual import; last updated November 11."),
        ("L1", "Coming in: Product stories [Up to date]: Last updated July 9."),
        ("L1", "details: This file covers more products than are in eCat; stock comes in for the ones that are in eCat."),
        ("L1", "support: Subscriptions, read November 18: 2 active plans"),
        ("L1", "and the reads of November 18 (subscriptions and tickets and emails)"),
        # round 3, 3 and 4: a plain count where a second read gives one; only what is seen where none does
        ("L5", "Coming in: Pictures [Confirm]\n  confirm: 17 of the 2,145 products are without a main picture on the iPad: "),
        ("L6", "Coming in: Product stories [Up to date]: Last updated November 2.\n"),
        ("L1", "not checked: Whether there are products without a story couldn't be checked. The one read that counts them (run November 17) looks only at products last changed by November 11"),
        ("L6", "not checked: Whether there are products without a story couldn't be checked."),
        ("L6", "Coming in: Pictures [Up to date]: Last updated November 4. No product added since then lacks a main picture."),
        ("L3", "Coming in: Pictures [Up to date]: Last updated October 12. No product added since then lacks a main picture."),
        ("L2", "Coming in: Pictures [Confirm]\n  confirm: 41 of the 5,649 products are without a main picture on the iPad: "),
        ("L1", "support: Inventory: The nightly run of November 11 didn't come at its hour; 2 updates came later that morning, so the day counts as in."),
        ("L3", "after that file's last update, so whether the products without a stock number are new since then can't be told."),
        ("L4", "after that file's last update, so whether the products without a story are new since then can't be told."),
        ("L4", "To confirm: whether a related item that isn't in eCat is sold in the US,"),
        ("L1", "From now on: reps will keep adding new customers on the iPad, so this will come up again; this page flags each new one, and eCat emails the person on Admin Console → Settings → Administrative → Error email recipients each time."),
        ("L1", "row details: Order NAME-"),
        ("L1", "eCat didn't send it: its own rule stopped it with \"Customer number is required\""),
        ("L1", "support: Orders to QuickBooks: Known: as of November 10, the day these notes were read, nothing retried a failed order on its own"),
        ("L1", "before QuickBooks went live, have not been sent to QuickBooks"),
        ("L1", "support: Reports folder:"),
        # L2 per Kylor: files that came in are up to date; the unread messages are what we couldn't check; two fixes
        ("L2", "Coming in: Products [Up to date]"), ("L2", "Coming in: Inventory [Up to date]"),
        ("L2", "Coming in: Product stories [Up to date]"), ("L2", "Coming in: Categories [Up to date]"),
        ("L2", "it came in at its nightly hour on 31 of 31 nights."),
        ("L2", "not checked: Products: 346 lines didn't come in and eCat gave 346,145 warnings. Why isn't known: the import messages couldn't be read."),
        ("L2", "not checked: Inventory: eCat gave 522 warnings. What they say isn't known"),
        ("L2", "not checked: Customers: 593 lines didn't come in."),
        # notes 5 and 6: the ERP by name (Infor, the client's call of November 16); why each order went no further
        ("L2", "Going out: Orders to Infor [Needs attention]"),
        ("L2", "is in eCat but wasn't sent to Infor: it has no Warehouse, and eCat doesn't send an order to Infor without one."),
        ("L2", "was sent from an iPad but isn't saved in eCat, so it didn't reach Infor."),
        ("L2", "has one more part on its number than a first submission, which would make it the rep's second try; no saved read shows an earlier submission of it."),
        ("L2", "1. Confirm with the rep who sent it that it's a real order.\n2. Check whether it's already in Infor (someone may have entered it from the order email). If it is, there's nothing more to do.\n3. If it isn't, recover it: Admin Console → Orders → Order Recovery"),
        ("L2", "On record: nothing on this order in tickets or emails (read November 18); support's call with the client on November 16 was about order history, not this order."),
        ("L2", "support: Orders to Infor: The $3,778.80 order for NAME-"),
        ("L2", "1. Ask SuperCat support to set the Warehouse on this order (the Admin Console shows it on the order but can't edit it) and to click Resend order on it."),
        ("L2", "To stop it happening again: Warehouse is already a required order field, and it is assigned to 12 of the 14 user groups: assign it to the other 2 groups"),
        ("L2", "in Admin Console → Orders → Custom Fields → Warehouse"),
        ("L2", "Why it matters: Infor doesn't have them, so they won't ship or be invoiced from there unless someone entered them another way."),
        ("L2", "3 users in them have logged in on an iPad since October 12."),
        ("L2", "its own rule stopped it with \"Warehouse custom field is required\""),
        ("L2", "it also came in 18 times outside the nightly run, on October 13, 15, 16, 17, 18, 19, 21, 22, 23, November 2 and 9"),
        # the orchestrator's ruling on v0.6 (1): one plain sentence; each order's own answer and fix in the details
        # note 7: after go-live (LOCKED 26 doesn't apply), said plainly
        ("L2", "attention: 8 orders and 1 quote from June 3 to August 7 ($112,710.23 together) are in eCat but didn't get into Infor: Infor sent each one back with an error.\n"),
        ("L2", "row details: These aren't from before Infor went live: Infor answered each one itself"),
        ("L2", "1. Decide which of these are still wanted; each one is listed in the details"), ("L2", "On record: tickets of July 31 and August 3 (both closed)"),
        ("L2", ". Infor answered \"The system couldn't capture the order. ... Customer "),
        ("L2", "Invalid Promo Code\". To fix it: ask SuperCat support to correct the code"),
        ("L2", "Credit Hold\". To fix it: release the hold in Infor, then click Resend."),
        ("L2", "To fix it: put a new PO number in the order's Customer PO (Admin Console → Orders → Edit), then click Resend."),
        ("L2", "To fix it: this order is shaped like a copy of an earlier order, so check Infor for the earlier order first: a new PO number would send it twice."),
        ("L2", "Known: on July 31 the client asked support to change the promo code"),
        ("L2", "Known: on August 3 support set the Warehouse"),
        ("L2", "Coming in: Price list [Up to date]: Last updated November 2. No product added since then lacks a price."), ("L2", "Coming in: Picture sync [Up to date]: Last updated September 29."), ("L2", "not checked: Picture sync: Why the picture sync hasn't run since September 29 isn't shown: it runs only after a products update whose file names pictures by web link"),
        ("L2", "Coming in: Customers [Up to date]: Manual import; last updated November 9."),
        ("L2", "support: The Sales Portal isn't among the client's plans (read November 18), so portal history isn't listed here."), ("L2", "support: Known: on November 6 the client asked to bring its order and invoice history into SuperCat"),
        # L3: the same treatment
        # note 8: in NetSuite since November 16 by the client's word (ticket 15633): a detail, not Needs attention
        ("L3", "Nothing needs attention. To confirm: whether orders with no amount"),
        ("L3", "Going out: Orders to NetSuite [Confirm]"),
        ("L3", "details: The $5,300.00 order for NAME-"),
        ("L3", "didn't reach NetSuite at first: eCat sent it once and no answer came back in time. Known: the client raised it by email on November 13;"),
        ("L3", "2 orders with no amount ($0.00) were sent from an iPad and aren't saved in eCat"),
        ("L3", "[ ] Yes, this is right as it is. They weren't meant as orders, and they won't be flagged again."),
        ("L3", "Coming in: Inventory [Live]: Live: it came in once, in August 2026, and nothing has changed it since."),
        ("L3", "Going out: Error emails [Not set up]: They go to no one, so no one is told when an order doesn't reach NetSuite."),
        ("L3", "EVERYTHING ELSE (3 up to date, 1 live, 1 not set up)"),
        ("L3", "Up to date: 3 of the 6 files."), ("L3", "not checked: Subscriptions, read November 18: 0 plans on record"),
        ("L3", "support: Orders to NetSuite: Known: on the October 29 call, a Hold for Confirmation order had gone into NetSuite as a sales order, and sending them as NetSuite Quotes was agreed; on the October 30 call, the fix was to go in that day; on November 13, SuperCat said the order-type mapping isn't configured yet and is being built."),
        # L4 per Kylor: the related item is a Confirm with what the build notes hold; the follows-products files
        ("L4", "Coming in: Products [Confirm]"),
        ("L4", "isn't sold in the US, so it stays out of eCat, and these links won't be flagged again."), ("L4", "1. Send SuperCat the US price for ITEM-"),
        ("L4", "Coming in: Pictures [Confirm]\n  confirm: 7 of the 1,033 products are without a main picture on the iPad: "),
        ("L4", "1. Send SuperCat the pictures for these products, as files or web links, named by item number."),
        ("L4", "  details: Last updated September 24."),
        ("L4", "Coming in: Product stories [Confirm]\n  confirm: 156 of the 1,033 products are without a story on the iPad: "),
        ("L4", "support: Products: A follow-up asking the client for a US price list that includes the related item is drafted in SuperCat's build notes (July 27); whether it was sent isn't in what we read."),
        ("L3", "details: 58 of the 154 products have no stock number."),
        ("L3", "were sent before NetSuite went live on October 30 and aren't saved."),
        ("L6", 'the latest, on November 11, said "-32545 more rows with invalid products"'),
        ("L2", "It ran on November 17, so a product that lacked something on November 11 and got it by then reads as fine."),
        ("L4", "Going out: Error emails [Not set up]: They go to no one, so no one is told if a nightly file fails."),
        ("L4", "support: Error emails: If a nightly file fails, the inventory on the iPads would stop updating, and nobody would know. Support adds a recipient the client names."),
        ("L4", "confirm: 9 products still link to ITEM-"), ("L4", "\nThe products: "),
        ("L4", "row details: SuperCat's build notes from July record it as a new item"),
        ("L4", "Going out: Orders [Not set up]"),
        ("L4", "one inventory file comes in a night"),
        ("L4", "details: This file covers more products than are in eCat; stock comes in for the ones that are in eCat."),
        ("L4", '"Product ITEM-'),  # products by name: the frozen names are tokens
        ("L4", "it came in at its nightly hour on 31 of 31 nights."),
        # L5 per Kylor: the option files are set at setup; orders by customer, amount and date
        ("L5", "Coming in: Options [Live]: Live: it came in once, in June 2026, and nothing has changed it since."),
        ("L5", "Coming in: Option groups [Live]: Live: it came in once, in June 2026"),
        ("L5", "Coming in: Matrix options [Live]: Live: it came in once, in June 2026"),
        ("L5", "Coming in: Option pictures [Live]: Live: it came in once, in May 2026"),
        ("L5", "Coming in: Products [Up to date]: Automated, through the day; it came in on 7 of the last 7 days, the last on November 11."),
        ("L5", "(3 of them: baseitemcode, collectioncodes, tradenamecode)"),
        ("L5", "were empty, so they weren't used"),
        ("L5", "hasn't got into Business Central: Business Central answered \"We can't save your changes right now\"."),
        ("L5", "1. Look in Business Central for the order by its number.\n2. If part of it is there, remove that partial order in Business Central; with it left there, Business Central answers that the order already exists.\n3. Admin Console → Orders → Orders, search for the order number and open it, and click Resend order at the top."),
        ("L5", "Why it matters: eCat sent it and Business Central answered with that error; part of it may be in Business Central"),
        # note 2 (ticket 15431 is this order): the client finished it in Business Central, so a Confirm
        ("L5", "from September 18 shows in eCat as not sent to Business Central, but it was finished manually in Business Central."),
        ("L5", "On record: support recovered this order into eCat on October 6"),
        ("L5", "row details: It reached eCat on October 6."),
        ("L5", "1. Look in Business Central for the order by its number and check it is complete."),
        ("L5", "support: Orders to Business Central: 2 orders, written May 20 to June 25, are resubmissions (a copy of an earlier order)."),
        ("L5", "Resend can't clear them"),
        ("L5", "5 resubmitted orders, written August 4 to August 7, fall in that time"),
        ("L5", "still sit in eCat as waiting to send: eCat's own rule stopped 3; 2 haven't been tried, and the same rule would stop them"),
        ("L5", "Known: from August 4 to 13 support told the client that an iPad app update of July 28"),
        ("L5", "support tracked it down in October; it is in eCat now but needs a ship-to code"),
        ("L5", "not checked: Orders to Business Central: Whether each order sent from an iPad was saved in eCat couldn't be read"),
        # L6 per Kylor: customers and the daily bundle are judged by the last seven days; October 18 and 19 are details
        ("L6", "Coming in: Customers [Needs attention]\n  attention: Customer "), ("L6", "  details: Automated, nightly; it came in on 7 of the last 7 days."),
        ("L6", "Coming in: Inventory [Up to date]: Automated, nightly; it came in on 7 of the last 7 days."),
        ("L6", "details: From October 12 to November 11 it came in at its nightly hour on 29 of 31 nights. Nothing came October 18; October 19's files came in the afternoon instead of overnight."),
        ("L6", "isn't on the iPads: its buyer email in the customers file isn't a valid address."),
        ("L6", "Coming in: Products [Up to date]"),
        ("L6", "support thought they were still on the rep's iPad"),
        ("L6", "A lead, not shown by any saved read: on August 13 support told the client"),
        # notes 10 and 11: the customers file comes nightly from the client's ERP; ticket 15595 is other orders
        ("L6", "1. Correct the buyer email (it has to be a valid address) for customer "),
        ("L6", "in your ERP: your system sends the customers file nightly, so it has to be corrected there."),
        ("L6", "2. Check whether someone already entered it from the order email. If so, there's nothing more to do.\n3. If not, recover it"),
        ("L6", "On record: nothing on this order in tickets or emails (read November 18); a ticket of November 6 (closed November 11) was about two other orders"),
    ]
    for code, s in want:
        if s not in text[code]:
            fails.append(f"{code}: missing {s!r}")
    unwant = [("L3", "confirmed on October 30"), ("L5", "where Business Central answered, correct what its answer names"),
              ("L2", "answered \"The system couldn't capture the order\" and"), ("L5", "for each of the 7 resubmitted"),
              ("L3", "attention: What's wrong: 2 Hold for Confirmation"), ("L1", "attention: What's wrong: Not in our notes"),
              ("L3", "If a nightly file fails"), ("L4", "attention: What's wrong: Import error emails"),
              ("L1", "QuickBooks answered \"Customer number is required"),
              ("L5", "answered \"Order is a resubmission"), ("L6", "confirm: What we see: \"Product"),
              ("L1", "product names: products"), ("L4", "product names: products"),
              ("L5", "one not tried yet can be sent with Resend"), ("L5", "Known: the client's Business Central partner sometimes sends a customers"),
              ("L2", "fill in the order's Warehouse field"), ("L1", "has listed about"), ("L4", "has listed about"),
              ("L6", "It missed October"), ("L6", "attention: What's wrong: The nightly"),
              ("L2", "wasn't checked.\n    row details"), ("L1", "[Up to date]: Known:"), ("L2", "the client releases"),
              ("L5", "Resubmitted orders (for support) ["), ("L1", "Orders that never left an iPad ["),
              ("L1", "Reports folder ["), ("L1", "Orders from before QuickBooks went live ["),
              ("L2", "for 5, the client's order system answered"), ("L2", "for the 4 orders whose PO number"),
              ("L5", "from October 6 hasn't got into"), ("L4", "doesn't show the link. SuperCat's build notes"),
              ("L3", "[Not set up]: They go to no one."),
              # the sixth verifier's eight wrong claims and its can't-check, each as it read on ffa7304d3
              ("L1", "(Admin Console → Orders → Edit), then click Resend.\nTo stop it happening again: there is no setting"),
              ("L1", "118 to 126"), ("L2", "eCat hasn't sent them"), ("L2", "Admin Console → Order Custom Fields"),
              ("L3", "during the NetSuite build"), ("L5", "eCat hasn't sent it"),
              ("L5", "click Resend only if it isn't there"), ("L6", "-31747"),
              ("L4", "follow-up asked the client"), ("L1", "jobs stopped on November 2"),
              ("L4", "added or changed since the last"), ("L3", "added or changed since the setup file"),
              # the seventh verifier (round 3): rulings 1, 3, 4, 7, 9, 10 and 11, each as it read before
              ("L1", "(or find it there); wait for the next nightly customers update"),
              ("L1", "Pictures [Up to date]"), ("L5", "Pictures [Up to date]"),
              ("L1", "lacks a main picture"), ("L5", "lacks a main picture"),
              ("L1", "lacks a story"), ("L6", "lacks a story"),
              ("L1", "That is how an order looks"), ("L4", "is still sold"), ("L2", "9 orders written"),
              ("L5", "(Admin Console → Orders → Edit), then check Business Central first"),
              ("L3", "a story, a main picture or a stock number"), ("L4", "a story, a main picture or a stock number"),
              # v0.7 sample (L1): each of Kylor's calls of 2026-11-18 that applies to L1, as the page read before
              ("L1", "Sent by hand"), ("L1", "Follows products"), ("L1", "Set at setup"),
              ("L1", "[Needs attention]: Reps sent"), ("L1", "What's wrong:"), ("L1", "How to fix it:"),
              ("L1", "Pictures [Needs attention]"), ("L1", "skipped ("), ("L1", "aren't products in eCat"),
              ("L1", "lines are skipped"), ("L1", "What we see:"), ("L1", "lists ITEM-"),
              ("L1", "check two things on it in QuickBooks"), ("L1", "So the gap is on the order"),
              ("L1", "eCat didn't send it, since the order itself"), ("L1", "or set at setup"),
              ("L1", "not checked: The plans are named by tier"),
              # v0.7 to L2 to L6 (2026-11-18, evening): inventory extras never flagged or skipped; no Portal line for L2;
              # the picture sync is never "run by hand"; "Set at setup" is "Live"
              ("L4", "lines are skipped"), ("L5", "lines are skipped"), ("L6", "lines are skipped"),
              ("L4", "skipped them"), ("L5", "skipped them"), ("L6", "skipped them"),
              ("L2", "Portal history ["), ("L2", "Run by hand"), ("L2", "now and then"),
              ("L3", "[Set at setup]"), ("L5", "[Set at setup]"), ("L4", "Pictures [Needs attention]"),
              ("L5", "Pictures [Needs attention]"), ("L2", "No product added since then lacks a main picture")]
    for code in ia.SIX:  # C: what support thought is never written as found
        for k in ia._known(ia.load_record(code)):
            if re.search(r"\bsupport found\b", k["says"]):
                fails.append(f"{code}: a known line says support found what it only thought: {k['id']}")
    for code, acc_ in accs.items():  # the footer names the reads the page is built from; a read used isn't asked again
        if "the reads of November 17" not in text[code] or "saved reads of November 11" not in text[code]:
            fails.append(f"{code}: the footer doesn't name the reads it is built from")
        text[code] += "\n" + json.dumps(acc_["reads_to_ask"])
    for code, s in unwant:
        if s in text[code]:
            fails.append(f"{code}: should not say {s!r}")
    # A known line never raises a row; without it, the same orders are a row (the opposite).
    rec3 = ia.load_record("L3")
    bare = dict(rec3, lines=[ln for ln in rec3["lines"] if ln["section"] != "known"])
    acc = ia.build(_fx("L3"), bare)
    if "attention: 2 Hold for Confirmation" not in ia.page_text(acc):
        fails.append("L3 without its known line: the order-type row is missing")
    rec4 = ia.load_record("L4")  # and L4's related item without the build notes asks the plain question
    bare = dict(rec4, lines=[ln for ln in rec4["lines"] if ln["id"] != "L4-N3"])
    if "related items in the products file, so future imports stay right." not in ia.page_text(ia.build(_fx("L4"), bare)):
        fails.append("L4 without its build-notes line: the related item should take the plain yes (retired on purpose)")
    _rhythm_cases(fails)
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
    raw_dir = ia.PRIVATE / "live_2026-11-11" / "rerun"
    if raw_dir.is_dir():
        for code in ia.SIX:
            fresh = ia.compact(ia.scrub(ia.collect(raw_dir, code, "2026-11-11")))
            if fresh != (ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8"):
                fails.append(f"{code}: frozen inputs differ from the saved reads (run --freeze)")
    drafts = _draft_cases(fails)
    for f in fails:
        print(f"IMPORT ACCOUNT FAIL: {f}")
    print(f"IMPORT ACCOUNT: {len(accs)} pages, {sum(len(a['lines']) for a in accs.values())} lines, "
          f"{sum(a['sentences_checked'] for a in accs.values())} sentences checked; {len(drafts)} drafts, "
          f"{sum(len(a['unwritten']) for a in drafts)} situations not written yet; {len(fails)} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
