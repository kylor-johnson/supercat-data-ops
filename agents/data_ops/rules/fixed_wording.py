"""Fixed wording: one set of sentences per row kind, written in code from the build's own values (Kylor's first marks,
2026-12-01: 13 of the 20 rows he marked he would not send, every one "Unclear word"; the cold reader passed all 13 and
the judge 12). His notes: "make the wording the same", "what is wrong, why, how to fix (them or us)", "make the
headline / so what more apparent". Felix's rule for a row kind that keeps failing: it falls back to code wording.

Every fixed row has the same shape:
- head: what's wrong, and what it means for a rep or the office (the so-what), in one or two sentences;
- source: why it happened, in plain words (where the value comes from, when that sets the fix);
- steps: one "Fix:" line that says who does it (your team, or SuperCat);
- choices: one per action key the build gave (what each does stays the build's), starting with who acts.

A kind with no fixed wording here returns None and the model writes it, under the same gates. The words never change
between clients or runs, so a phrase Kylor rejects is fixed once, here, for every client (and the gate in
patterns.FACE_BANNED keeps it out of model-written rows too).

The build's values (item codes, amounts, names) come from the row's own text and records; names go through the private
key at the end (`fix_names`), so no client name is in this file.
"""

from __future__ import annotations

import re

FTP_SELF = "upload them yourself to SuperCat's FTP site (SuperCat gives your team the login if you don't have it)"
RESEND = "Admin Console → Orders → Orders (Resend order)"
OWN = "your own system"  # the client's system when the record doesn't name it (never "ERP", "feed", "catalog system")
NO_CHANGE = {1: "Stop flagging it.", 2: "Stop flagging them."}


# ------------------------------------------------------------------------------------------------ small helpers


def _n(x) -> int:
    return int(str(x).replace(",", ""))


def _money(s: str) -> str:
    return "$" + (s[:-3] if s.endswith(".00") else s)


def _list(items: list[str], n: int | None = None, k: int = 3) -> str:
    n = len(items) if n is None else n
    shown = items[:n] if n <= k + 1 else items[:k]  # "A, B, C and D", never "A, B, C and 1 more"
    if n <= len(shown):
        return shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + " and " + shown[-1]
    return ", ".join(shown) + f" and {n - len(shown)} more"


def _it(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def _first_line(r: dict) -> str:
    return (r.get("text") or "").split("\n")[0]


def _rhythm(cad: dict) -> str:
    return {"day": "every day", "week": "every week", "many": "several times a day"}.get((cad or {}).get("every"), "")


def system_name(src: dict, r: dict, line: dict, acc: dict) -> str:
    """The client's system, as plainly as the record allows: a named ERP ("Infor", "Business Central"), the custom
    exporter's name (a pseudonym here; the private key names it), else "your own system". Never "your catalog
    system" (Kylor, 12-01: "what does their 'catalog system' mean?"), "your ERP" or "your product feed" (12-02: the
    cold reader, as the ten-year admin, stuck on each; Kylor rejected rows that used them)."""
    s = (src.get("sys") or "").strip()
    if s and s not in ("your system", "your catalog system", "your ERP"):
        return s
    prod = next((ln.get("sender") or "" for ln in acc["lines"] if ln["file"] == "Products"), "")
    if s == "your catalog system" or "catalog system" in (line.get("sender") or "") or (
            not s and "catalog system" in prod):
        return OWN  # what SuperCat pulls the product list from; Details names it
    for t in [(r.get("reply_src") or {}).get("source") or "", line.get("sender") or "",
              next((ln.get("sender") or "" for ln in acc["lines"] if ln["file"] == "Products"), "")]:
        m = re.search(r"[Ee]xporter (X\d+)", t)
        if m:
            return f"Exporter {m.group(1)}"
    return OWN if s in ("", "your system", "your ERP") else s


def products_feed(acc: dict) -> tuple[str, str]:
    """How the product list arrives, as (kind, rhythm): 'pull' (SuperCat pulls it), 'auto' (the client's system sends
    it), 'built' (SuperCat makes it from a spreadsheet), 'hand' (uploaded by hand)."""
    p = next((ln for ln in acc["lines"] if ln["file"] == "Products"), None)
    if not p:
        return "hand", ""
    s, cad = p.get("sender") or "", p.get("cadence") or {}
    if "SuperCat builds" in s:
        return "built", ""
    if "SuperCat's job" in s or "pulled from" in s or "SuperCat pull" in s:
        return "pull", _rhythm(cad)
    if (p.get("rhythm") == "automated") or cad.get("kind") == "scheduled":
        return "auto", _rhythm(cad)
    return "hand", ""


def _fix_at_source(kind: str, sys_: str, thing: str, it: str, rhythm: str = "") -> str:
    """The one fix line for a value that comes in with a file, by how that file arrives (Kylor's Nov 30 rule: the fix
    follows the source; by hand, a fix holds; from a system, a change made only in eCat is undone)."""
    when = f" ({rhythm})" if rhythm else ""
    if kind in ("pull", "supercat_pull"):
        return (f"Fix: your team corrects {it} in {sys_}. SuperCat's next pull{when} brings the change in; "
                f"a change made only in eCat would be undone by it.")
    if kind in ("auto", "your_system"):
        return (f"Fix: your team corrects {it} in {sys_}. The next file{when} brings the change in; "
                f"a change made only in eCat would be undone by it.")
    if kind in ("built", "supercat_built"):
        return f"Fix: send SuperCat {thing}. SuperCat updates your list and brings it in."
    return f"Fix: send SuperCat {thing}, or correct your file and upload it again. Either way it's fixed for good."


def _choices(acts: list[dict], words: dict, n: int = 1) -> dict:
    """One text per action key. `words` maps key to text; a missing key keeps the build's own words (its "does").
    The "No change" choice always ends with "Stop flagging it/them."."""
    out = {}
    for a in acts:
        k = a["key"]
        t = words.get(k)
        if t is None and k == "right":
            t = words.get("_right", "No change: this is right as it is.") + " " + NO_CHANGE[1 if n == 1 else 2]
        if t is None and k == "find_out":
            t = "SuperCat finds out what sends this file and tells your team where to change it."
        if t is None:
            return {}  # an action this kind has no words for: the model writes the row
        out[k] = t
    return out


# ------------------------------------------------------------------------------------------------ customers


PROBLEMS = (  # eCat's refusal (its message text) -> (what the customer has, what to send)
    (r"Default price code can't be blank", "no price list", "the price list"),
    (r"Buyer email is invalid", "an email address that isn't complete", "the right email"),
    (r"Billing address2 is too long \(maximum is (\d+) characters\)",
     r"a second address line longer than the \1 characters eCat takes", "a shorter second address line"),
    (r"Billing state can't be blank", "no billing state", "the billing state"),
    (r"Billing post code can't be blank", "no billing postcode", "the billing postcode"),
)


def _problem(text: str) -> tuple[str, str]:
    has, send = [], []
    for part in [p.strip() for p in re.split(r",\s*(?=[A-Z])", text or "") if p.strip()]:
        for rx, h, s in PROBLEMS:
            m = re.fullmatch(rx, part)
            if m:
                has.append(m.expand(h))
                send.append(s)
                break
        else:
            has.append(part[0].lower() + part[1:])
            send.append("the right value")
    j = (lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1])
    return j(has), j(list(dict.fromkeys(send)))


def customers(acc, line, r, src, acts, sys_):
    rs, rec = r.get("reply_src") or {}, r.get("records") or {}
    g = rs.get("groups") or {}
    ids = rec.get("all") or [g.get("customer")]
    n = rec.get("n") or len(ids)
    has, send = _problem(g.get("problems"))
    if n > 1:
        vals = set((rec.get("values") or {}).values())
        same = len(vals) <= 1
        head = (f"{n} customers aren't on your reps' iPads, so reps can't find them or order for them: "
                f"{_list(ids, n)}.")
        why = (f"In your customer list they have {has}." if same else
               "In your customer list each one is missing a value eCat needs (Details lists what, for each).")
        thing = f"{send} for each" if same else "the missing values for each"
        it = "them"
    else:
        head = f"Customer {ids[0]} isn't on your reps' iPads, so reps can't find it or order for it."
        m = re.search(r'In the file: [^"]*"([^"]+)"', r.get("text") or "")
        guess = re.search(r'is it "([^"]+)"\?', r.get("text") or "")
        why = f"In your customer list it has {has}" + (f': "{m.group(1)}".' if m else ".")
        thing = send + (f' (probably "{guess.group(1)}")' if guess else "")
        it = "it" + (f' (probably "{guess.group(1)}")' if guess else "")
    kind = {"supercat_pull": "pull", "your_system": "auto", "supercat_built": "built"}.get(src["kind"], "hand")
    fix = _fix_at_source(kind, sys_, thing, it, src.get("rhythm") or "")
    words = {"self": (f"Your team corrects your customer list and uploads it again." if kind == "hand" else
                      f"Your team corrects {'it' if n == 1 else 'them'} in {sys_}."),
             "send": f"Your team sends SuperCat {thing}. Attach the list:",
             "_right": f"No change: {_it(n, 'this customer doesn', 'these customers don')}'t need to be on the iPads."}
    return head, why, [fix], _choices(acts, words, n)


# ------------------------------------------------------------------------------------------------ products


def product_no_category(acc, line, r, src, acts, sys_):
    item = ((r.get("reply_src") or {}).get("groups") or {}).get("item")
    if not item:
        return None
    kind, rhythm = products_feed(acc)
    head = f"Product {item} isn't in any category, so reps browsing by category on the iPad won't find it."
    why = f"Its category comes from that product's category field in {sys_}, which is empty."
    fix = _fix_at_source(kind, sys_, "the category it belongs in", "the product's category field", rhythm)
    words = {"self": f"Your team fills in the product's category field in {sys_}.",
             "_right": "No change: this product is meant to be in no category."}
    return head, why, [fix], _choices(acts, words)


def picture_name_refused(acc, line, r, src, acts, sys_):
    t = r.get("text") or ""
    first = ((r.get("reply_src") or {}).get("groups") or {}).get("image")
    m = re.search(r"The same for (\d+) more lines?: (.+?)\.?$", t, re.M)
    names, n = [first], 1
    if m:
        n = 1 + int(m.group(1))
        rest = re.sub(r" and \d+ more$", "", m.group(2))
        names += [x.strip() for x in re.split(r", | and ", rest) if x.strip()]
    kind, rhythm = products_feed(acc)
    head = (f"{n} product {_it(n, 'picture doesn', 'pictures don')}'t show on the iPad, because "
            f"{_it(n, 'its name has', 'their names have')} brackets or a slash in {_it(n, 'it', 'them')}, which eCat "
            f"doesn't accept: {_list(names, n)}.")
    why = f"The picture names come from {sys_}."
    fix = _fix_at_source(kind, sys_, "the new names", f"{_it(n, 'the name', 'the names')} (no brackets or slashes)",
                         rhythm)
    words = {"self": f"Your team renames {_it(n, 'it', 'them')} in {sys_}, without brackets or slashes.",
             "_right": f"No change: {_it(n, 'this picture isn', 'these pictures aren')}'t needed."}
    return head, why, [fix], _choices(acts, words, n)


# ------------------------------------------------------------------------------------------------ pictures


def pictures(acc, line, r, src, acts, sys_):
    rs, rec, p = r.get("reply_src") or {}, r.get("records") or {}, r.get("pattern")
    g = rs.get("groups") or {}
    items, n = rec.get("all") or [], rec.get("n") or 0
    if not items or not n:
        return None
    head = f"{n} {_it(n, 'product shows', 'products show')} no picture on the iPad: {_list(items, n)}."
    kind, rhythm = products_feed(acc)
    if rs.get("link"):  # pictures come by web link from the client's system: the fix is the link, never a file
        when = f" {rhythm}" if rhythm else ""
        if p == "row.pic_named":
            why = (f"SuperCat pulls your products from {sys_}{when}. It gives a picture web address for "
                   f"{_it(n, 'this product', 'each of these')}, but the address doesn't open a picture.")
            fix = (f"Fix: your team corrects the picture {_it(n, 'address', 'addresses')} in {sys_} (Details lists each). "
                   f"SuperCat's next pull brings the pictures in; a change made only in eCat would be undone by it.")
            self_ = f"Your team corrects the picture addresses in {sys_}."
        else:
            why = f"SuperCat pulls your products from {sys_}{when}, and the picture field is empty for {_it(n, 'this product', 'these')}."
            fix = (f"Fix: your team fills in the picture field for {_it(n, 'it', 'each')} in {sys_}, with the web "
                   f"address of {_it(n, 'its', 'each')} picture. SuperCat's next pull brings the pictures in; a change "
                   f"made only in eCat would be undone by it.")
            self_ = f"Your team fills in the picture fields in {sys_}."
        words = {"self": self_, "_right": f"No change: {_it(n, 'this product doesn', 'these products don')}'t need pictures."}
        return head, why, [fix], _choices(acts, words, n)
    ours = _n(g.get("rename") or 0) + _n(g.get("inecat") or 0)
    need = _n(g.get("nowhere") or 0)
    if not need:
        return None
    if ours:
        why = (f"SuperCat already has {_it(ours, 'the picture for 1 of them', f'pictures for {ours} of them')} and "
               f"fixes {_it(ours, 'its name', 'their names')} itself. For the other {need}, SuperCat has no picture.")
    else:
        why = f"SuperCat has no picture for {_it(n, 'it', 'them')}."
    pics = _it(need, "the picture", f"the {need} pictures")
    named = (f"named by item code" if p == "row.pic_unnamed" else  # no name yet: SuperCat names them in the list
             f"under the {_it(need, 'name', 'names')} Details shows")
    fix = f"Fix: send SuperCat {pics}. Or {FTP_SELF.replace('them', _it(need, 'it', 'them'), 1)}, {named}."
    if ours:
        fix += f" SuperCat fixes {_it(ours, 'the 1 other itself', f'the {ours} others itself')}."
    if p == "row.pic_named":
        self_ = f"Your team uploads {pics} to SuperCat's FTP site, under the names Details shows."
    elif kind == "built":
        self_ = f"Your team uploads {pics} to SuperCat's FTP site, named by item code; SuperCat puts the names in your product list."
    elif kind in ("pull", "auto"):
        self_ = (f"Your team uploads {pics} to SuperCat's FTP site and fills in each product's picture field in "
                 f"{system_name({'sys': ''}, r, line, acc)} with that name.")
    else:
        self_ = (f"Your team uploads {pics} to SuperCat's FTP site and puts each name in the ImageFileName column of "
                 f"your product list.")
    words = {"send": f"Your team sends SuperCat {pics} (files or links), by item code. Attach them:",
             "self": self_,
             "_right": f"No change: {_it(n, 'this product doesn', 'these products don')}'t need pictures."}
    return head, why, [fix], _choices(acts, words, n)


def pic_left(acc, line, r, src, acts, sys_):
    m = re.search(r'"([^"]+?)\.(jpe?g|png|gif)\.failed"', r.get("text") or "", re.I)
    if not m:
        return None
    head = f"Product {m.group(1)} shows no picture on the iPad, because eCat couldn't open its picture file."
    why = "The picture file SuperCat has for it is damaged. A new copy fixes it for good; nothing else needs changing."
    fix = "Fix: send SuperCat a fresh copy of the picture (attach it below). SuperCat puts it in place of the damaged one."
    words = {"send": "Your team sends SuperCat a fresh copy of the picture. Attach it:",
             "_right": "No change: this product doesn't need a picture."}
    return head, why, [fix], _choices(acts, words)


# ------------------------------------------------------------------------------------------------ orders


ONE = re.compile(r"^The \$([\d,]+\.\d\d) order for (.+?) from (\w+ \d+)")
MANY = re.compile(r"^\$([\d,]+\.\d\d) in (\d+) orders since (\w+ \d+)")
ERP_REASONS = (  # the ERP's answer (as the build words it) -> (why, the team's fix, what SuperCat needs)
    (r"the customer is on credit hold in (.+)",
     "{erp} turned it down because the customer is on credit hold in {erp}.",
     "take the credit hold off in {erp}", None),
    (r"(.+) doesn't know the promo code on the order",
     "{erp} turned it down because it doesn't recognize the promo code on the order.",
     None, "the right promo code, or that it should have none"),
    (r"(.+) has no ship-to (\S+) for customer (\S+)",
     "{erp} turned it down because customer {c3} has no ship-to address number {c2} set up in {erp}.",
     "add that ship-to address in {erp}", "which ship-to address to use"),
    (r"(.+) was busy with another change when the order arrived.*",
     "{erp} was busy saving something else when the order arrived, so it didn't take it. Nothing is wrong with the order.",
     None, None),
)


BOX = {ERP_REASONS[1][0]: "the right promo code", ERP_REASONS[2][0]: "the ship-to address to use"}


def _order_reason(r: dict, erp: str):
    t = _first_line(r)
    m = re.search(r"isn't in [^:]+: (.+?)(?:, so it created nothing|; sending it again should work)?\.?$", t)
    raw = m.group(1) if m else ""
    for rx, why, team, ask in ERP_REASONS:
        mm = re.fullmatch(rx, raw)
        if mm:
            sub = {f"c{i}": v for i, v in enumerate(mm.groups(), 1)}
            f = (lambda s: s.format(erp=erp, **sub) if s else s)
            return f(why), f(team), f(ask), BOX.get(rx)
    return None


def _order_head(r: dict, erp: str) -> tuple[str, int] | None:
    t = _first_line(r)
    m = ONE.match(t)
    if m:
        return (f"The {_money(m.group(1))} order for {m.group(2)} ({m.group(3)}) isn't in {erp}, so the office can't "
                f"ship or invoice it from there.", 1)
    m = MANY.match(t)
    if m:
        last = [re.search(r"from (\w+ \d+)\.$", d.get("text") or "") for d in r.get("details") or []]
        last = [x.group(1) for x in last if x]
        span = f"{m.group(3)} to {last[-1]}" if last and last[-1] != m.group(3) else m.group(3)
        n = int(m.group(2))
        return (f"{n} orders ({_money(m.group(1))}, {span}) aren't in {erp}, so the office can't ship or invoice "
                f"them from there.", n)
    return None




def orders(acc, line, r, src, acts, sys_):
    erp, p, t = sys_, r.get("pattern"), r.get("text") or ""
    if p == "row.catalog":
        m = ONE.match(_first_line(r))
        many = re.findall(r"one for (.+?) on (\w+ \d+)", _first_line(r))
        samples = "samples" in t
        if m:
            who = f"The {_money(m.group(1))} order for {m.group(2)} ({m.group(3)})"
            n = 1
        elif many:
            who = f"{len(many)} {'sample ' if samples else ''}orders, for " + " and ".join(f"{a} ({b})" for a, b in many) + ","
            n = len(many)
        else:
            return None
        head = (f"{who} {_it(n, 'was', 'were')} sent from a rep's iPad but didn't finish uploading to eCat, so "
                f"{_it(n, 'it', 'they')} never went on to {erp}" + (" and the office may not have sent those samples."
                                                                    if samples else f" and the office can't ship {_it(n, 'it', 'them')}."))
        why = ("It happens to one order at a time, usually when the iPad's connection drops while sending; no "
               f"setting needs changing. eCat kept a copy, so SuperCat can bring {_it(n, 'it', 'them')} back.")
        fix = (f"Fix: if {_it(n, 'it is a real order and isn', 'they are real orders and aren')}'t already in {erp}, "
               f"SuperCat brings {_it(n, 'it', 'them')} back and {_it(n, 'it goes', 'they go')} to {erp} like any new order.")
        if samples:
            fix = f"Fix: if the samples didn't go out another way, SuperCat brings both orders back and they go to {erp} at $0."
        words = {"we": f"SuperCat brings {_it(n, 'it', 'them')} back and sends {_it(n, 'it', 'them')} to {erp}.",
                 "_right": (f"No change: the samples went out another way." if samples else
                            f"No change: {_it(n, 'it is', 'they are')} already in {erp}, or {_it(n, 'it wasn', 'they weren')}'t real.")}
        return head, why, [fix], _choices(acts, words, n)
    hd = _order_head(r, erp)
    if not hd:
        return None
    head, n = hd
    them, it_ = _it(n, "it", "them"), _it(n, "it", "they")
    resend_team = f"Your team sends {them} again from {RESEND}."
    if p == "row.no_customer_number" or (p == "row.rollup" and "has no customer number" in t):
        why = (f"The rep added {_it(n, 'this customer', 'these customers')} on the iPad, and {erp} doesn't have "
               f"{_it(n, 'it', 'them')} yet, so {_it(n, 'the order has', 'the orders have')} no customer number.")
        fix = (f"Fix: your team sets up the {_it(n, 'customer', 'customers')} in {erp}. Then SuperCat sends "
               f"{_it(n, 'the order', 'the orders')} again, or your team does from {RESEND}. Setting up new customers "
               f"in {erp} the day a rep adds them stops it happening again.")
        words = {"value": f"SuperCat adds the customer number and sends {them} again, once the "
                          f"{_it(n, 'customer is', 'customers are')} set up in {erp}.",
                 "self": f"Your team adds the customer number and sends {them} again from {RESEND}.",
                 "_right": f"No change: {_it(n, 'this order isn', 'these orders aren')}'t needed in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.warehouse":
        why = f"The rep didn't pick a warehouse, and eCat doesn't send an order to {erp} without one."
        fix = ("Fix: tell SuperCat which warehouse it ships from; SuperCat adds it and sends this order. To stop new "
               "orders getting stuck, your team turns on the warehouse question for the rep groups Details names, in "
               "Admin Console → Orders → Custom Fields → Warehouse.")
        words = {"value": "SuperCat adds this warehouse and sends the order again:",
                 "_right": f"No change: this order isn't needed in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.rollup" and "PO number" in t:
        why = (f"{erp} already has an order with the same PO number for that customer, so they may be the same "
               f"orders entered twice.")
        fix = (f"Fix: look up each PO number in {erp} (Details lists each). Same order: nothing to do. A different "
               f"order: give it a new PO number in Admin Console → Orders → Orders and send it again (Resend order).")
        words = {"self": f"Your team gives each a new PO number and sends it again from {RESEND}.",
                 "_right": f"No change: they're duplicates, or already in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.rollup" and "didn't keep" in t:
        why = f"{erp} turned them down and didn't say why."
        fix = f"Fix: SuperCat sends them again. If {erp} turns them down again, SuperCat gets the reason and tells you."
        words = {"we": f"SuperCat sends them again and tells you {erp}'s reason if they fail.",
                 "self": resend_team,
                 "_right": f"No change: they're already in {erp}, or not needed."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.stuck":
        rsn = _order_reason(r, erp)
        if not rsn:
            return None
        why, team, ask, box = rsn
        if team:
            fix = f"Fix: your team will need to {team}. Then SuperCat sends the order again, or your team does from {RESEND}."
        elif ask:
            fix = f"Fix: tell SuperCat {ask}. SuperCat changes it on the order and sends it again."
        else:
            fix = (f"Fix: SuperCat sends it again, or your team does from {RESEND}. If {erp} turns it down again, "
                   f"SuperCat finds out why and tells you.")
        words = {"we": f"SuperCat sends it again" + (f" once that's done." if team else "."),
                 "value": f"SuperCat changes it on the order and sends it again. Put {box or 'the right value'} in the box:",
                 "clear": "SuperCat removes it from the order and sends it again.",
                 "self": (f"Your team does that, then sends it again from {RESEND}." if team else resend_team),
                 "_right": f"No change: it's already in {erp}, or it isn't needed."}
        return head, why, [fix], _choices(acts, words, n)
    return None


# ------------------------------------------------------------------------------------------------ settings


def error_emails(acc, line, r, src, acts, sys_):
    m = re.match(r"No one gets an email (?:when|if) (.+?): who should\?", _first_line(r))
    if not m:
        return None
    what = m.group(1).replace("a daily file fails", "one of your daily files (such as products or customers) "
                                                      "doesn't load")
    head = (f"No one gets an email when {what}, so the office only finds out if someone happens to notice. "
            f"Who should get those emails?")
    fix = ("Fix: give SuperCat an address, or add one in Admin Console → Company Settings → Administrative → "
           "Error email recipients.")
    words = {"value": "SuperCat sets up the emails to go to this address:",
             "self": "Your team adds an address in Admin Console → Company Settings → Administrative → Error email "
                     "recipients.",
             "_right": "No change: no one needs these emails."}
    return head, "", [fix], _choices(acts, words)


# ------------------------------------------------------------------------------------------------ the entry point


def face(acc: dict, line: dict, r: dict, src: dict, acts: list[dict], fix_names=lambda s: s) -> dict | None:
    """The row's fixed face {head, source, steps, choices} in final words, or None (the model writes it)."""
    p, entry = r.get("pattern"), (r.get("reply_src") or {}).get("entry")
    sys_ = system_name(src, r, line, acc)
    if line["direction"] == "out" and line["file"].startswith("Orders to "):
        sys_ = line["file"].replace("Orders to ", "")
    fn = {("row.message", "customer_invalid"): customers,
          ("row.message", "product_no_category"): product_no_category,
          ("row.message", "picture_name_refused"): picture_name_refused}.get((p, entry))
    fn = fn or {"row.pic_named": pictures, "row.pic_unnamed": pictures, "row.pic_left": pic_left,
                "row.catalog": orders, "row.stuck": orders, "row.rollup": orders, "row.warehouse": orders,
                "row.no_customer_number": orders, "row.no_error_emails": error_emails}.get(p)
    if not fn:
        return None
    got = fn(acc, line, r, src, acts, sys_)
    if not got:
        return None
    head, why, steps, choices = got
    if not choices or set(choices) != {a["key"] for a in acts}:
        return None
    return {"head": fix_names(head), "source": fix_names(why), "steps": [fix_names(s) for s in steps],
            "choices": {k: fix_names(v) for k, v in choices.items()}}
