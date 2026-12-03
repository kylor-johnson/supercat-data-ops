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

FTP_SELF = ("upload them yourself to the images folder on SuperCat's FTP site (SuperCat gives your team the login if you "
            "don't have it)")
ORDER_RECOVERY = "Admin Console → Orders → Order Recovery"  # client admins can restore there (org_admin, server code)
PORTAL_FILES = ("Invoice history", "Order history", "Shipment tracking", "Sales Portal orders", "Sales Portal invoices")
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
    return ", ".join(shown) + f" and {n - len(shown):,} more"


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
    # Kylor 12-02 (Candidate 3): "why do we need the 'not in eCat' wording?" "in {sys_}" already says where
    if kind in ("pull", "supercat_pull"):
        return f"Fix: your team corrects {it} in {sys_}, and SuperCat's next pull{when} brings the change in."
    if kind in ("auto", "your_system"):
        return f"Fix: your team corrects {it} in {sys_}, and the next file{when} brings the change in."
    if kind in ("built", "supercat_built"):
        return f"Fix: send SuperCat {thing}. SuperCat updates your list and brings it in."
    return (f"Fix: your team corrects {it} and uploads the file again. Or send SuperCat {thing}; correct it at "
            f"your end too, or your next upload brings the old value back.")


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


PROBLEMS = (  # eCat's refusal (its message text) -> (what the customer has, what to send, eCat's rule in plain words)
    (r"Default price code can't be blank", "no price list", "the price list",
     "eCat needs a price list for each customer, because it sets the prices reps see"),
    (r"Buyer email is invalid", "an incomplete email address", "the right email",
     "eCat needs each customer's email address to be complete"),
    (r"Billing address2 is too long \(maximum is (\d+) characters\)",
     r"a second address line over \1 characters", "a shorter second address line",
     r"eCat takes up to \1 characters on the second address line"),
    (r"Billing state can't be blank", "no billing state", "the billing state",
     "eCat needs a full billing address for each customer"),
    (r"Billing post code can't be blank", "no billing postcode", "the billing postcode",
     "eCat needs a full billing address for each customer"),
)
VALUE_WORDS = {  # the build's short form of the same refusals (records' values) -> what the customer has
    "default price code blank": "price list", "billing state blank": "billing state",
    "billing post code blank": "billing postcode", "buyer email blank": "email address",
}


def _problem(text: str) -> tuple[str, str, str]:
    has, send, rule = [], [], []
    for part in [p.strip() for p in re.split(r",\s*(?=[A-Z])", text or "") if p.strip()]:
        for rx, h, s, why in PROBLEMS:
            m = re.fullmatch(rx, part)
            if m:
                has.append(m.expand(h))
                send.append(s)
                rule.append(m.expand(why))
                break
        else:
            has.append(part[0].lower() + part[1:])
            send.append("the right value")
    j = (lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1])
    rules = list(dict.fromkeys(rule))
    return j(has), j(list(dict.fromkeys(send))), (rules[0] if len(rules) == 1 else "")


def _missing_by_customer(values: dict) -> str | None:
    """'C0946 has no billing state, billing postcode or price list; C0961 and C0962 have no billing postcode' (Kylor on
    L9, 12-02: "like what is missing, this is wildly unhelpful"). None when a value isn't a known blank."""
    groups: dict[tuple, list] = {}
    for cid, v in values.items():
        parts = [p.strip() for p in re.split(r",| and ", v or "") if p.strip()]
        words = [VALUE_WORDS.get(p) for p in parts]
        if not words or None in words:
            return None
        groups.setdefault(tuple(words), []).append(cid)
    if len(groups) > 3:
        return None
    out = []
    for words, ids in groups.items():
        miss = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]
        out.append(f"{_list(ids)} {_it(len(ids), 'has', 'have')} no {miss}")
    return "; ".join(out)


def customers(acc, line, r, src, acts, sys_):
    """The head says what's wrong and why (Kylor, 12-02 on Candidate 3: "if im reading that quickly ... id be confused
    what is broken"): the customers aren't on the iPads because of the value; the why line is eCat's rule."""
    rs, rec = r.get("reply_src") or {}, r.get("records") or {}
    g = rs.get("groups") or {}
    ids = rec.get("all") or [g.get("customer")]
    n = rec.get("n") or len(ids)
    has, send, rule = _problem(g.get("problems"))
    kind = {"supercat_pull": "pull", "your_system": "auto", "supercat_built": "built"}.get(src["kind"], "hand")
    where = "your customers file" if kind in ("hand", "built") else sys_
    after = f"Until it's fixed, reps can't find {_it(n, 'it', 'them')} or order for {_it(n, 'it', 'them')}."
    if n > 1:
        vals = rec.get("values") or {}
        same = len(set(vals.values())) <= 1
        if same:
            head = (f"{n} customers aren't on your reps' iPads because they have {has} in {where}: "
                    f"{_list(ids, n)}.")
            why = f"{rule}. {after}" if rule else after
        elif vals and all(re.match(r'buyer email "[^"@]*@[^".]+"$', v or "") for v in vals.values()):
            # 2026-12-02 self-review: 4 buyer emails, each with nothing after the company name (one cut mid-word):
            # say that of all of them, quote none on the face (Details quotes each), and guess no ending
            # 12-03: COR16's stops mid-word, so "after the company name" isn't true of every one; say what all share
            # 12-03 self-review (rule 9): what eCat sees is the file, so the head says the file, not their system
            src_file = where if kind in ("hand", "built") else f"the customers file from {sys_}"
            head = (f"{n} customers aren't on your reps' iPads because their email address in {src_file} has no "
                    f"ending such as .com: {_list(ids, n)}.")
            why = f"eCat needs each customer's email address to be complete. {after}"
            lens = sorted({len(re.search(r'"([^"]*)"', v).group(1)) for v in vals.values()})
            if len(vals) > 2 and lens[-1] - lens[0] <= 2:  # a fact, not a cause: every one stops at the same length
                at = f"{lens[0]}" if len(lens) == 1 else f"{lens[0]} or {lens[-1]}" if len(lens) == 2 else f"{lens[0]} to {lens[-1]}"
                head = head[:-1] + f"; each one stops at {at} characters."  # rule 2: the so-what line stays so-what
            send = "the complete email address"
        else:
            each = _missing_by_customer(vals)
            if not each:
                return None
            head = (f"{n} customers aren't on your reps' iPads because {where} leaves out values eCat needs: "
                    f"{each}.")
            why = f"eCat needs a price list and a full billing address for each customer. {after}"
        thing = f"{send} for each" if same else "the missing values for each"
        it = "them"
    else:
        m = re.search(r'In the file: [^"]*"([^"]+)"', r.get("text") or "")
        guess = re.search(r'is it "([^"]+)"\?', r.get("text") or "")
        head = f"Customer {ids[0]} isn't on your reps' iPads because it has {has} in {where}."
        why = (f'It reads "{m.group(1)}". ' if m else f"{rule}. " if rule else "") + after
        thing = send + (f' (probably "{guess.group(1)}")' if guess else "")
        it = "it" + (f' (probably "{guess.group(1)}")' if guess else "")
    fix = _fix_at_source(kind, sys_, thing, it, src.get("rhythm") or "")
    words = {"self": (f"Your team corrects your customers file and uploads it again." if kind == "hand" else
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
    head = (f"Product {item} isn't in any category because its category field in {sys_} is empty, so reps browsing by "
            f"category on the iPad won't find it.")
    why = f"Its category comes from {sys_}."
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
    why = (f"The picture names come from {sys_}. Renaming {_it(n, 'it', 'them')} there is half the fix: SuperCat also "
           f"needs the {_it(n, 'picture', 'pictures')} under the new {_it(n, 'name', 'names')}.")
    fix = (f"Fix: your team renames {_it(n, 'it', 'them')} in {sys_} (no brackets or slashes) and sends SuperCat the "
           f"{_it(n, 'picture', 'pictures')} under the new {_it(n, 'name', 'names')}, or "
           f"{FTP_SELF.replace('them', _it(n, 'it', 'them'), 1)}.")
    words = {"self": f"Your team renames {_it(n, 'it', 'them')} in {sys_}, without brackets or slashes, and sends "
                     f"SuperCat the {_it(n, 'picture', 'pictures')} under the new {_it(n, 'name', 'names')}.",
             "_right": f"No change: {_it(n, 'this picture isn', 'these pictures aren')}'t needed."}
    return head, why, [fix], _choices(acts, words, n)


def picture_limit(acc, line, r, src, acts, sys_):
    """A product with more pictures than eCat shows (Kylor on L11, 12-02: "so simple it's overly worded"; the fix is
    SuperCat turning on 12 and loading the latest products file again, or leaving it)."""
    g = (r.get("reply_src") or {}).get("groups") or {}
    item, mx, imgs = g.get("item"), g.get("max"), [x.strip() for x in (g.get("images") or "").split(",") if x.strip()]
    if not (item and mx and imgs):
        return None
    total, k = int(mx) + len(imgs), len(imgs)
    head = (f"Product {item} has {total} pictures, but the iPad shows only {mx}, so reps don't see {_list(imgs)}.")
    why = f"eCat shows {mx} pictures per product unless SuperCat turns on 12."
    fix = (f"Fix: SuperCat turns on 12 pictures per product and loads your latest products file again, so "
           f"{_it(k, 'it shows', 'they show')}.")
    words = {"setting:enable_twelve_product_images": "SuperCat turns on 12 pictures per product and loads your latest "
                                                     "products file again.",
             "self": f"Your team takes {_list(imgs)} off {item} in the products file and uploads it again.",
             "_right": f"No change: {mx} pictures are enough for this product."}
    return head, why, [fix], _choices(acts, words)


def _feed_of(line: dict) -> tuple[str, str]:
    """How this row's own file arrives, as products_feed says it for the products file."""
    s, cad = line.get("sender") or "", line.get("cadence") or {}
    if "SuperCat builds" in s:
        return "built", ""
    if "SuperCat's job" in s or "pulled from" in s or "SuperCat pull" in s:
        return "pull", _rhythm(cad)
    if cad.get("kind") == "scheduled":
        return "auto", _rhythm(cad)
    return "hand", ""


def text_cut(acc, line, r, src, acts, sys_):
    """Text eCat cut to its limit (Kylor on L8, 12-02: "what are reps seeing?"; on L11: a hand file sent again with the
    same text undoes a one-off fix). The head shows what reps see and what they miss."""
    g = (r.get("reply_src") or {}).get("groups") or {}
    rec = r.get("records") or {}
    field, mx, item = g.get("field"), g.get("max"), g.get("item")
    m = re.search(r'^The file has "(.*)"; eCat kept "(.*)"\.$', r.get("text") or "", re.M)
    if not (field and mx and item and m) or not m.group(1).startswith(m.group(2)):
        return None
    n = rec.get("n") or 1
    full, kept = m.group(1), m.group(2)
    gone = full[len(kept):]
    head = (f"{_it(n, 'One product', f'{n} products')} show{_it(n, 's', '')} cut-off {field} on the iPad, because eCat "
            f"keeps only the first {mx} characters. For {item}, reps see \"{kept}\" and miss \"{gone.strip()}\".")
    kind, rhythm = _feed_of(line)
    who = (f"{sys_} sends" if kind in ("pull", "auto") else "your products file has")
    why = f"{who[0].upper()}{who[1:]} more than {mx} characters of {field} for {_it(n, 'it', 'these')}."
    fix = _fix_at_source(kind, sys_, f"the shortened {field} for each", f"the {field} ({mx} characters or fewer)",
                         rhythm)
    words = {"self": (f"Your team shortens the {field} to {mx} characters in {sys_}." if kind in ("pull", "auto") else
                      f"Your team shortens the {field} to {mx} characters where the products file comes from, and "
                      f"uploads it again."),
             "send": f"Your team sends SuperCat the shortened {field} for each item. Attach the file with those values:",
             "_right": "No change: the shorter text is fine."}
    return head, why, [fix], _choices(acts, words, n)


def option_groups_empty(acc, line, r, src, acts, sys_):
    """Option groups with no options (Kylor on L10, 12-02: "what is a Choice file?"; then on Candidate 3: "what are
    option lists??? you mean options? option groups?": the eCat word his admins know is option group)."""
    rec = r.get("records") or {}
    ids, n = rec.get("all") or [], rec.get("n") or 0
    if not ids:
        return None
    lines = [re.match(r"line (\d+)", v).group(1) for v in (rec.get("values") or {}).values() if re.match(r"line \d+", v)]
    at = f" (line{_it(len(lines), '', 's')} {_list(lines)})" if lines else ""
    head = (f"{_it(n, 'An option group is', f'{n} option groups are')} empty because your option groups file lists "
            f"no options for {_it(n, 'it', 'them')}{at}: {_list(ids, n)}.")
    why = (f"A product that uses {_it(n, 'it', 'one of them')} offers the rep that choice, such as a fabric, with "
           f"nothing to pick. Admin Console → Products → Options shows each group.")
    kind, rhythm = _feed_of(line)
    fix = _fix_at_source(kind, sys_, "each group's options, or which groups to remove", "the option groups", rhythm)
    words = {"send": "Your team sends SuperCat each group's options, or which groups to remove. Attach them:",
             "self": "Your team adds the options in the option groups file and uploads it again.",
             "_right": f"No change: {_it(n, 'this group is', 'these groups are')} meant to be empty."}
    return head, why, [fix], _choices(acts, words, n)


def no_story(acc, line, r, src, acts, sys_):
    """Products without a story (Kylor on L4, 12-02: "is it stories or long/short description?")."""
    sl = ((r.get("yes_src") or {}).get("slots") or {})
    m = re.match(r"(\d[\d,]*) of the (\d[\d,]*) products", sl.get("lead") or "")
    named = sl.get("named") or []
    every = list(((r.get("records") or {}).get("all")) or [])
    if set(named) <= set(every):  # the row's own full list: "A, B, C and D", never "and 1 more"
        named = list(named) + [x for x in every if x not in named]
    origin = (r.get("reply_src") or {}).get("origin")
    if not m or not named or origin not in ("built", "upload"):
        return None
    n = _n(m.group(1))
    head = (f"{m.group(1)} of your {m.group(2)} products have no long description on the iPad: {_list(named, n)}. "
            f"That's the text a rep reads after opening a product (what it is, what it's made of, its sizes), not the "
            f"short description under its name.")
    words = {"send": "Your team sends SuperCat the long descriptions, one per item code. Attach the spreadsheet:",
             "_right": "No change: these products don't need long descriptions."}
    if origin == "built":
        why = "SuperCat builds your long descriptions from your spreadsheet, and these products have none in it."
        fix = ("Fix: your team sends SuperCat a spreadsheet with two columns, item code and long description (Details "
               "lists the products). SuperCat adds them and brings them in.")
        return head, why, [fix], _choices(acts, words, n)
    # 12-03 self-review (rules 4, 5): a file the client uploads by hand is fixed in that file, uploaded again; the
    # last upload's day from the line's own "Last updated" detail; "has none for them" only where the saved files
    # give exactly the read's products (the stories.files support line), never guessed (rule 9)
    last = next((re.match(r"Last updated (.+?)\.", d["text"]).group(1) for d in line.get("details") or []
                 if d.get("pattern") == "rhythm.last" and re.match(r"Last updated (.+?)\.", d["text"])), None)
    same = any(x.get("pattern") == "stories.files" and "as the read does" in x["text"] for x in line.get("support") or [])
    why = "Your team uploads the long descriptions file by hand" + (f", last on {last}" if last else "") + (
        ", and it has none for these products." if same else ".")
    fix = ("Fix: add them to your long descriptions file, two columns: item code and long description (Details lists "
           "the products). Upload it again in Admin Console \u2192 Tools \u2192 Import Data \u2192 Product Stories. "
           "Or send SuperCat the spreadsheet.")
    words["self"] = "Your team adds them to the long descriptions file and uploads it again."
    return head, why, [fix], _choices(acts, words, n)


PORTAL_SHOWS = {"Invoice history": "invoices", "Order history": "orders", "Shipment tracking": "shipment tracking",
                "Sales Portal orders": "orders", "Sales Portal invoices": "invoices"}


def stopped_portal_file(acc, line, r, src, acts, sys_):
    """A Sales Portal file that stopped (Kylor on L9, 12-02: "does it also affect their iPad?" No: invoice_data.csv is
    the Sales Portal's file (supercat_server tools_controller 'Portal Invoices'); the iPad's sales figures come from
    a separate sales data file)."""
    sl = ((r.get("yes_src") or {}).get("slots") or {})
    shows = PORTAL_SHOWS.get(line["file"])
    if not shows or not sl.get("last"):
        return None
    from datetime import date
    last = date.fromisoformat(sl["last"]).strftime("%B %-d")
    head = (f"Your {line['file'].lower()} file stopped arriving on {last}, so the Sales Portal shows no {shows} after "
            f"that.")  # Kylor 12-02: "wtf does this mean: Reps' iPads don't use this file" (dropped)
    cw = [c for c in r.get("came_with") or []]
    if cw and all(c.get("rhythm") in ("by_hand", "manual") for c in cw):
        # 12-03 self-review (rule 7): answered from the import log instead of asked (L9: invoices came in the same
        # daily import as customers and order history until Sep 30; those two come by hand since, invoices not at all)
        names = " and ".join(c["file"].lower() for c in cw)
        two = _it(len(cw), "that file has", "those have")
        why = (f"It came in {sl.get('every') or 'regularly'} in the same import as your {names} "
               f"{_it(len(cw), 'file', 'files')}. That import stopped on {last}; since then {two} come in by hand, "
               f"and this one hasn't come at all.")
        fix = (f"Fix: your team sends the {line['file'].lower()} file the same way as the {names} "
               f"{_it(len(cw), 'file', 'files')} now. Or SuperCat finds out why the daily import stopped and tells "
               f"your team how to restart it.")
    else:
        why = (f"It came in {sl.get('every') or 'regularly'} until {last}. SuperCat doesn't know yet whether your team "
               f"sent it by hand or your own system sent it.")
        fix = ("Fix: SuperCat finds out what sent it and tells your team how to get it coming again. If your team sent "
               "it by hand, send SuperCat the latest one.")
    words = {"self": f"Your team starts the {line['file'].lower()} file coming again.",
             "find_out": ("SuperCat finds out why the daily import stopped and tells your team how to restart it." if cw
                          else "SuperCat finds out what sent this file and tells your team how to get it coming again."),
             "_right": "No change: it stopped on purpose."}
    return head, why, [fix], _choices(acts, words)


# ------------------------------------------------------------------------------------------------ pictures


def pictures(acc, line, r, src, acts, sys_):
    """Products with no picture. The head says why (Kylor, 12-02 on Candidate 3: what's broken and why, on one read):
    no picture name at all (row.pic_unnamed), or a name SuperCat has no picture under (row.pic_named). The two stay
    separate rows because the cause and the fix differ (his L10 question: "why are they separate?")."""
    rs, rec, p = r.get("reply_src") or {}, r.get("records") or {}, r.get("pattern")
    g = rs.get("groups") or {}
    items, n = rec.get("all") or [], rec.get("n") or 0
    if not items or not n:
        return None
    show = f"{n} {_it(n, 'product shows', 'products show')} no picture on the iPad"
    kind, rhythm = products_feed(acc)
    no_need = f"No change: {_it(n, 'this product doesn', 'these products don')}'t need {_it(n, 'a picture', 'pictures')}."
    if rs.get("link"):  # pictures come by web link from the client's system: the fix is the link, never a file
        when = f" {rhythm}" if rhythm else ""
        if p == "row.pic_named":
            head = (f"{show} because the picture web address {sys_} gives for {_it(n, 'it', 'each')} doesn't open a "
                    f"picture: {_list(items, n)}.")
            why = f"SuperCat pulls your products from {sys_}{when}, picture addresses included. Details lists each address."
            fix = (f"Fix: your team corrects the picture {_it(n, 'address', 'addresses')} in {sys_}, and SuperCat's "
                   f"next pull brings the pictures in.")
            self_ = f"Your team corrects the picture addresses in {sys_}."
        else:
            head = (f"{show} because {_it(n, 'its', 'their')} picture field in {sys_} is empty: {_list(items, n)}.")
            why = f"SuperCat pulls your products from {sys_}{when}, picture addresses included."
            fix = (f"Fix: your team fills in the picture field for {_it(n, 'it', 'each')} in {sys_}, with the web "
                   f"address of {_it(n, 'its', 'each')} picture, and SuperCat's next pull brings the pictures in.")
            self_ = f"Your team fills in the picture fields in {sys_}."
        return head, why, [fix], _choices(acts, {"self": self_, "_right": no_need}, n)
    ours = _n(g.get("rename") or 0) + _n(g.get("inecat") or 0)
    need = _n(g.get("nowhere") or 0)
    if not need:
        return None
    ex = _have_example(r) if ours else None
    if p == "row.pic_unnamed":
        head = (f"{show} because your products file gives {_it(n, 'it', 'them')} no picture name: "
                f"{_list(items, n)}.")
        if ours:
            item, file = (ex[1], ex[2]) if ex and ex[0] == "named" else ("", "")
            names = _it(ours, "that name", "those names (Details lists each)")
            adds = (f"SuperCat adds {_it(ours, 'it', 'them')} to your products file" if kind == "built" else
                    f"put {names} in the picture field in {system_name({'sys': ''}, r, line, acc)}" if kind in ("pull", "auto")
                    else f"put {names} in the ImageFileName column")
            why = (f"{_it(ours, f'{item or 1} already has its picture', f'{ours} already have pictures')} on "
                   f"SuperCat's FTP site" + ((f' (such as "{file}")' if ours > 1 else f' as "{file}"') if file else "")
                   + f"; {adds}. The other {need} {_it(need, 'has', 'have')} none.")
        else:
            why = f"SuperCat has no picture for {_it(n, 'it', 'them')} either."
    else:
        head = (f"{show} because SuperCat has no picture under the name your products file gives "
                f"{_it(n, 'it', 'each')}: {_list(items, n)}.")
        if ours:
            # 12-03 self-review (rule 3): a rename on SuperCat's FTP site is SuperCat's; a picture eCat already has
            # under a close name needs that name in the products file, which is whoever makes that file
            ren, ine = _n(g.get("rename") or 0), _n(g.get("inecat") or 0)
            eg = (f' (\"{ex[1]}\" where your products file says \"{ex[2]}\")' if ex and ex[0] == "rename" else "")
            parts = []
            if ren:
                parts.append(f"{_it(ren, '1 is', f'{ren} are')} there under almost the same name{eg}; SuperCat "
                             f"renames {_it(ren, 'it', 'them')} to match.")
            if ine:
                names = _it(ine, "that name", "those names")
                put = (f"SuperCat puts {names} in your products file" if kind == "built" else
                       f"put {names} in the picture field in {system_name({'sys': ''}, r, line, acc)}"
                       if kind in ("pull", "auto") else f"put {names} in your products file")
                parts.append(f"{_it(ine, '1 is', f'{ine} are')} in eCat under a close name (Details lists "
                             f"{_it(ine, 'it', 'each')}); {put}.")
            why = " ".join(parts) + f" The other {need} {_it(need, 'has', 'have')} none."
        else:
            why = (f"SuperCat has no picture for {_it(n, 'it', 'them')} under any name. Details lists "
                   f"{_it(n, 'the name it needs', 'the name each needs')}.")
    shared = dict(re.findall(r'named "([^"]+)", the same name as (\d+) of these',
                             " ".join(d.get("text") or "" for d in r.get("details") or [])))
    big = max(shared.items(), key=lambda kv: int(kv[1]), default=None)
    many = {k: v for k, v in shared.items() if int(v) >= 3}
    if big and len(many) > 1:  # 12-03 (L11, rule 6): six shared names; naming one left the picture count unexplained
        tot = sum(int(v) for v in many.values())
        why += (f' {tot} of them share {len(many)} pictures, such as "{big[0]}" ({big[1]} products): one upload of '
                f"each shows it on all that name it; if it isn't each one's own picture, give each its own name.")
    elif big and int(big[1]) >= 3:  # 12-03 (L10, rule 6): a placeholder name many products give is the real value;
        # whether one picture is meant for all of them (L11's "DR12_Generic.jpg") isn't ours to guess
        why += (f' {big[1]} of them name the same picture, "{big[0]}": one upload shows it on all {big[1]}; if it '
                f"isn't each one's own picture, give each its own name.")
    dup = sum(int(k) - 1 for k in shared.values())  # pictures to send: one per name, not one per product
    need_pics = max(need - dup, 1)
    pics = _it(need_pics, "the picture", f"the {need_pics} pictures")
    first = _named_example(r)
    # 12-03 self-review (rules 3, 4; server code: a product's picture is only the name its products file gives, no
    # item-code default, product.rb default_image_record): an unnamed product shows nothing until the name is added
    where_ = (system_name({'sys': ''}, r, line, acc) if kind in ("pull", "auto") else "")
    named = (("named by item code; SuperCat adds the names to your products file" if kind == "built" else
              f"and put each name in the picture field in {where_}" if kind in ("pull", "auto") else
              "and put each name in the ImageFileName column of your products file, then upload it again")
             if p == "row.pic_unnamed" else
             _it(need_pics, "named as your products file names it" + (f' ("{first}")' if first else ""),
                 "each named as your products file names it" + (f' (for example "{first}")' if first else "")
                 + "; Details lists each name"))
    fix = (f"Fix: send SuperCat {pics}. Or {FTP_SELF.replace('them', _it(need_pics, 'it', 'them'), 1)}"
           f"{' ' if named.startswith('and ') else ', '}{named}.")
    if p == "row.pic_named":
        self_ = (f"Your team uploads {pics} to the images folder on SuperCat's FTP site, "
                 f"{_it(need_pics, 'named', 'each named')} as your products file names it.")
    elif kind == "built":
        self_ = f"Your team uploads {pics} to SuperCat's FTP site, named by item code; SuperCat adds the names to your products file."
    elif kind in ("pull", "auto"):
        self_ = (f"Your team uploads {pics} to SuperCat's FTP site and fills in each product's picture field in "
                 f"{system_name({'sys': ''}, r, line, acc)} with that name.")
    else:
        self_ = (f"Your team uploads {pics} to SuperCat's FTP site and puts each name in the ImageFileName column of "
                 f"your products file.")
    words = {"send": f"Your team sends SuperCat {pics} ({_it(need_pics, 'a file or link', 'files or links')}), by item "
                     f"code. Attach {_it(need_pics, 'it', 'them')}:",
             "self": self_, "_right": no_need}
    return head, why, [fix], _choices(acts, words, n)


def _have_example(r: dict):
    """One picture SuperCat already has, as Details shows it: ('named', 'AB12', 'ab12_0.jpg') for a product with no
    picture name, ('rename', 'ab12.jpeg', 'ab12.jpg') for one named slightly differently; None when Details has none."""
    t = " ".join(d.get("text") or "" for d in r.get("details") or [])
    m = re.search(r'(\S+) \(\S+ → "([^"]+)"\)', t)
    if m:
        return ("named", m.group(1), m.group(2))
    m = re.search(r'\(rename "([^"]+)" to "([^"]+)"\)', t)
    if m:
        return ("rename", m.group(1), m.group(2))
    return None


def _named_example(r: dict) -> str:
    t = " ".join(d.get("text") or "" for d in r.get("details") or [])
    m = re.search(r'\(named "([^"]+)", not in eCat\)', t)
    return m.group(1) if m else ""


def pic_left(acc, line, r, src, acts, sys_):
    """A picture eCat set aside as .failed (Kylor on L4, 12-02: "if you're unable to figure it out, that is fine, but
    just explain we need a new image"). eCat doesn't record why; the file isn't empty (FTP listing), so no cause."""
    m = re.search(r'"([^"]+?)\.(jpe?g|png|gif)\.failed"', r.get("text") or "", re.I)
    if not m:
        return None
    name = f"{m.group(1)}.{m.group(2)}"
    head = f"Product {m.group(1)} shows no picture on the iPad because eCat couldn't open its picture file, {name}."
    why = "The file is on SuperCat's FTP site, but eCat can't read it and doesn't say why. A new copy of the picture fixes it."
    fix = "Fix: send SuperCat a new copy of the picture, saved as a .jpg (attach it below). SuperCat puts it in place."
    fix += f" Or upload it yourself to the images folder on SuperCat's FTP site as {name} (Details says where)."
    words = {"send": "Your team sends SuperCat a new copy of the picture. Attach it:",
             "self": f"Your team uploads a new copy to SuperCat's FTP site as {name}.",
             "_right": "No change: this product doesn't need a picture."}
    return head, why, [fix], _choices(acts, words)


# ------------------------------------------------------------------------------------------------ orders


ONE = re.compile(r"^The \$([\d,]+\.\d\d) order for (.+?) from (\w+ \d+)")
MANY = re.compile(r"^\$([\d,]+\.\d\d) in (\d+) orders since (\w+ \d+)")
# Kylor, 12-02 on Candidate 3: the head says what is broken AND why ("<ERP> turned down the $X order ... and then
# you bury why it's being turned down below"). So each reason is a clause the head ends with ("because ..."); the why
# line carries the so-what (no record in the ERP, the office can't ship or invoice it).
ERP_REASONS = (  # the ERP's answer (as the build words it) -> (the head's because-clause, the team's fix, what SuperCat needs)
    (r"the customer is on credit hold in (.+)",
     "the customer is on credit hold in {erp}", "take the credit hold off in {erp}", None),
    (r"(.+) doesn't know the promo code on the order",
     "it doesn't recognize the promo code on the order", None, "the right promo code, or that it should have none"),
    (r"(.+) has no ship-to (\S+) for customer (\S+)",
     "customer {c3} has no ship-to address number {c2} set up in {erp}", "add that ship-to address in {erp}",
     "which ship-to address to use"),
    (r"(.+) was busy with another change when the order arrived.*",
     "it was in the middle of saving another change to the same records at that moment", None, None),
)
BUSY = ERP_REASONS[3][0]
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
            return f(why), f(team), f(ask), BOX.get(rx), rx == BUSY
    return None


def _order_what(r: dict) -> tuple[str, int] | None:
    """'the $8,800 order for X (October 27)' or '4 orders ($11,083.90, June 19 to August 5)', and how many."""
    t = _first_line(r)
    m = ONE.match(t)
    if m:
        return f"the {_money(m.group(1))} order for {m.group(2)} ({m.group(3)})", 1
    m = MANY.match(t)
    if m:
        last = [re.search(r"from (\w+ \d+)\.$", d.get("text") or "") for d in r.get("details") or []]
        last = [x.group(1) for x in last if x]
        span = f"{m.group(3)} to {last[-1]}" if last and last[-1] != m.group(3) else m.group(3)
        return f"{m.group(2)} orders ({_money(m.group(1))}, {span})", int(m.group(2))
    return None


def _no_record(erp: str, n: int, until: str = "sent again") -> str:
    return (f"Until {_it(n, 'it is', 'they are')} {until}, {erp} has no record of {_it(n, 'it', 'them')}, so the office "
            f"can't ship or invoice {_it(n, 'it', 'them')}.")


def _order_numbers(r: dict) -> list[str]:
    return [m.group(1) for d in r.get("details") or []
            for m in [re.match(r"Order (\S+?)[: ]", d.get("text") or "")] if m]


def _customers_arrive(acc: dict, n: int = 1) -> str:
    """When a customer set up in the client's system reaches eCat, from the customers file's own history (Kylor on L7,
    12-02: "if they send us the customer file each morning then just tell them ... the next day, but if it's
    intermittent, tell them they need to push us a new customer file, then resubmit")."""
    ln = next((x for x in acc["lines"] if x["file"] == "Customers"), None)
    kind, rhythm = _feed_of(ln) if ln else ("hand", "")
    if kind in ("pull", "auto"):
        return f"the next customers file{f' ({rhythm})' if rhythm else ''} brings {_it(n, 'it', 'them')} into eCat"
    return "your team uploads the customers file again, or sends it to SuperCat"


QUOTE_REASONS = (  # the build's reason for a group of quotes -> (the because-clause, the team's part); {k} {erp}
    (r"the customer was added on an iPad and has no customer number yet.*",
     "{their} customers were added on an iPad and have no {erp} customer number", "set up the {k} customers in {erp}"),
    (r".+ turned the order down, and eCat didn't keep .+",
     "{erp} turned {them} down with no reason eCat could see", None),
    (r"the order has no customer number \(the rep added the customer on the iPad\) and .+ looked for it under "
     r"customer (\S+), which isn't this customer.*",
     "{their} {cw} added on an iPad, so {erp} has no customer number for {them} and looked under customer {c1} "
     "instead", "set up the {cs} in {erp}"),
    (r".+ has no ship-to (\S+) for customer ([^\s,]+).*",
     "customer {c2} has no ship-to address number {c1} in {erp}", "add ship-to address {c1} for customer {c2} in {erp}"),
)


def quotes(acc, line, r, src, acts, sys_):
    """Quotes that went to the ERP and didn't go in. Kylor on L7, 12-02 (Candidate 3): "so they went to <ERP> but
    'didn't go in'?? ... if they are quotes and we only send orders, then why is there an issue?" and on L2: "what does
    their team need to fix???", "any other precedents to check around quotes?". So: the head names each reason; the
    why line says whether the ERP has taken this client's quotes before (the orders read, sent quotes by type), which
    answers "should quotes go there at all?" from the data instead of asking it."""
    sl = ((r.get("yes_src") or {}).get("slots") or {})
    n, total, erp = sl.get("n"), sl.get("total"), sys_
    if not n or total is None or sl.get("sent") is None:
        return None
    sent = int(sl["sent"])
    from datetime import date
    d = lambda x: date.fromisoformat(str(x)[:10]).strftime("%B %-d")
    span = d(sl["first"]) if d(sl["first"]) == d(sl["last"]) else f"{d(sl['first'])} to {d(sl['last'])}"
    money = _money(f"{total:,.2f}")
    raw = sl.get("why_") or ""
    groups = re.findall(r"(?:^|; )(\d+): ([^;]+)", raw) or [(str(n), raw)]
    clauses, teams, held, lost = [], [], 0, 0
    for k, why in groups:
        k = int(k)
        for rx, clause, team in QUOTE_REASONS:
            m = re.fullmatch(rx, why.strip())
            if m:
                sub = {f"c{i}": v for i, v in enumerate(m.groups(), 1)}
                f = lambda s: s.format(k=k, erp=erp, their=_it(k, "its", "their"), them=_it(k, "it", "them"),
                                       cw=_it(k, "customer was", "customers were"), cs=_it(k, "customer", "customers"),
                                       **sub)
                clauses.append((k, f(clause)))
                if team:
                    teams.append(f(team))
                held += k if ("customer was added" in rx or "no customer number" in rx) else 0
                lost += k if "didn't keep" in rx else 0
                break
        else:
            return None
    what = f"{_it(n, '1 quote', f'{n} quotes')} ({money}, {span})"
    if len(clauses) == 1:
        head = f"{what} {_it(n, 'isn', 'aren')}'t in {erp} because {clauses[0][1]}."
    else:
        head = f"{what} aren't in {erp}: " + ", and ".join(f"{k} because {c}" for k, c in clauses) + "."
    if sent:
        why = (f"{erp} has taken {sent} other quotes from eCat, so your quotes do go there. Until these go in, the office "
               f"can't work from them in {erp}.")
    else:
        why = (f"eCat sends your quotes to {erp} like orders, and {erp} hasn't taken one yet.")
    nm = len(r.get("matches") or []) if held else 0
    if nm:  # 12-03 self-review (rules 2, 7, 8): some quotes' customers are already in the list: the fix counts only
        # the customers still to set up, and SuperCat numbers the others (Details names each match)
        teams = [re.sub(r"set up the (\d+) customers", lambda m_: f"set up the {int(m_.group(1)) - nm} new "
                        f"{_it(int(m_.group(1)) - nm, 'customer', 'customers')}", t) for t in teams]
    parts = []
    if teams:
        then = (f"puts the numbers on those quotes and on the {nm} whose customers are already set up (Details), and sends them" if nm
                else f"puts the {_it(held, 'number on that quote and sends it', 'numbers on those quotes and sends them')}"
                if held else
                f"sends {_it(n - lost, 'it', 'them')} again")
        parts.append(f"your team sets up {' and '.join(t.replace('set up ', '', 1) for t in teams)}; then SuperCat {then}"
                     if all(t.startswith("set up ") for t in teams) else
                     f"your team will need to {' and '.join(teams)}; then SuperCat {then}")
    if lost:
        parts.append(f"SuperCat resends the {_it(lost, 'other one', f'other {lost}')} and asks {erp} why if "
                     f"{_it(lost, 'it fails', 'they fail')}")
    fix = "Fix: " + ". ".join(x[0].upper() + x[1:] if i else x for i, x in enumerate(parts)) + "."
    if not sent or any(a["key"] == "setting:skip_nonconfirmed_orders" for a in acts):
        # 12-03 self-review (rule 3): every answer offered is in the Fix line (L7 offered it without saying so)
        fix += f" Or, if quotes don't belong in {erp}, SuperCat sends only confirmed orders."
    words = {"setting:skip_nonconfirmed_orders": f"SuperCat sends only confirmed orders to {erp} from now on. Quotes "
                                                 f"stay in eCat.",
             "_right": f"No change: {_it(n, 'the quote can', 'the quotes can')} stay out of {erp}."}
    if any(a["key"] == "self" for a in acts):
        words["self"] = (f"Your team will {' and '.join(teams)}, then resend from {RESEND}." if teams else
                         f"Your team resends {_it(n, 'it', 'them')} from {RESEND}.")
    return head, why, [fix], _choices(acts, words, n)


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
        them = _it(n, "it", "them")
        # Kylor 12-02 on Candidate 3: "the office can't ship it" -> "so there is no visibility of that order in Infor"
        head = (f"{who} didn't go to {erp} because eCat received {them} from {_it(n, 'the rep', 'the reps')}' "
                f"iPad{_it(n, '', 's')} but never saved {them}, so {erp} has no record of {them}.").replace("rep' iPad", "rep's iPad")
        nums = _order_numbers(r)
        why = ((f"The office may not have sent those samples. " if samples else "")
               + f"The iPad{_it(n, ' still has a copy', 's still have copies')}, so eCat's Order Recovery page can "
               f"restore {them}.")
        restore = f"{ORDER_RECOVERY}, search " + (_list(nums) if nums else "the order number") + ", click Restore"
        if samples:
            fix = (f"Fix: if the samples haven't gone out, restore {_it(n, 'it', 'both')}: {restore}. "
                   f"{_it(n, 'It goes', 'They go')} to {erp} at $0 like any order. SuperCat can do this for you.")
        else:
            fix = (f"Fix: if {_it(n, 'it is a real order', 'they are real orders')} not yet in {erp}, restore "
                   f"{them}: {restore}. {_it(n, 'It goes', 'They go')} to {erp} like any new order. SuperCat can do "
                   f"this for you.")
        words = {"we": f"SuperCat restores {them} from Order Recovery and {_it(n, 'it goes', 'they go')} to {erp}.",
                 "_right": (f"No change: the samples went out another way." if samples else
                            f"No change: {_it(n, 'it is', 'they are')} already in {erp}, or {_it(n, 'it wasn', 'they weren')}'t real.")}
        return head, why, [fix], _choices(acts, words, n)
    wh = _order_what(r)
    if not wh:
        return None
    what, n = wh
    them, it_ = _it(n, "it", "them"), _it(n, "it", "they")
    resend_team = f"Your team sends {them} again from {RESEND}."
    ms = r.get("matches") or []
    if (p == "row.no_customer_number" or (p == "row.rollup" and "has no customer number" in t)) and ms and \
            len(ms) == n:
        # 2026-12-02 self-review: the bill-to was a customer the client already has (same address and phone); the old
        # head said the ERP didn't have the customer. Every order matched: say which customer, and the fix is the code.
        one = ms[0]
        head = (f"eCat didn't send {what} to {erp} because the rep added "
                f"{_it(n, 'the customer', 'the customers')} again on the iPad as new, so there's no customer number; "
                + (f"your customers list already has it as {one['code']} ({one['name']}, same {one['how']})."
                   if n == 1 else "your customers list already has each one (Details names each).")) 
        why = _no_record(erp, n, "sent")
        code = one["code"] if n == 1 else "each customer's number"
        steps_ = f"Admin Console → Orders → Orders, Edit beside Bill to, enter {code}, Save, then Resend order."
        fix = (f"Fix: SuperCat puts {code} on {_it(n, 'the order', 'each order')} and sends {them}, or your team does: "
               + steps_ if any(a["key"] == "value" for a in acts) else f"Fix: your team does it: " + steps_)
        words = {"value": f"SuperCat puts {code} on {_it(n, 'the order', 'each order')} and sends {them}.",
                 "self": f"Your team does it: Admin Console → Orders → Orders, Edit beside Bill to, enter {code}, "
                         f"Save, then Resend order.",
                 "_right": f"No change: {_it(n, 'this order isn', 'these orders aren')}'t needed in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.no_customer_number" or (p == "row.rollup" and "has no customer number" in t):
        other = re.search(r"looked for it under customer (\S+?),", t)
        if other:  # 12-03 (L2): eCat sent it with no number and the ERP answered about another customer
            head = (f"{erp} turned down {what} because the rep added {_it(n, 'the customer', 'the customers')} on the "
                    f"iPad, so {_it(n, 'it has', 'they have')} no customer number and {erp} looked under customer "
                    f"{other.group(1)} instead.")
        else:
            head = (f"eCat didn't send {what} to {erp} because the rep added {_it(n, 'the customer', 'the customers')} on "
                    f"the iPad and {erp} doesn't have {_it(n, 'it', 'them')} yet, so there's no customer number.")
        why = _no_record(erp, n, "sent")
        fix = (f"Fix: your team sets up the {_it(n, 'customer', 'customers')} in {erp}, and {_customers_arrive(acc, n)}. "
               f"Then SuperCat puts the customer number on {_it(n, 'the order', 'each order')} and sends {them}, or "
               f"your team does.")
        words = {"value": f"SuperCat puts the customer number on {_it(n, 'the order', 'each order')} and sends {them}, "
                          f"once the {_it(n, 'customer is', 'customers are')} in eCat.",
                 "self": f"Your team does it: Admin Console → Orders → Orders, Edit beside Bill to, enter the customer "
                         f"number, Save, then Resend order.",
                 "_right": f"No change: {_it(n, 'this order isn', 'these orders aren')}'t needed in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.warehouse":
        st = ((r.get("yes_src") or {}).get("slots") or {}).get("setting") or ""
        m = re.search(r"assigned to (\d+) of the (\d+) user groups: assign it to the other \d+ groups? \((.+?)\) in", st)
        if not m:
            return None
        a, b, missing = m.groups()
        k = int(b) - int(a)
        # Kylor 12-02: "i have ZERO idea what the 'Warehouse question' is ... i just checked <one of the 2 groups>
        # and Warehouse as a custom field is enabled": the group page's Distribution Center setting is
        # a different thing; the order field's own page ticks the groups (live read 12-02: still 2 unticked)
        head = (f"eCat didn't send {what} to {erp} because the order has no warehouse, and your eCat won't send an "
                f"order without one.")
        why = (f"The iPad asks for a warehouse only in the {a} of your {b} user groups ticked on Warehouse's page (Admin "
               f"Console → Orders → Custom Fields). This rep's group isn't ticked.")
        fix = (f"Fix: tell SuperCat which warehouse this order ships from; SuperCat adds it and sends it. To stop "
               f"repeats, your team ticks {missing} on that page (not the Distribution Center setting on each group).")
        words = {"value": "SuperCat adds this warehouse and sends the order again:",
                 "_right": f"No change: this order isn't needed in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.rollup" and "PO number" in t:
        head = (f"{erp} turned down {what} because {erp} already has an order with the same PO number for "
                f"{_it(n, 'that customer', 'each customer')}.")
        why = (f"They may be the same orders entered twice. If not, {erp} has no record of them, so the office can't "
               f"ship or invoice them.")
        fix = (f"Fix: look up each PO number in {erp} (Details lists each). Same order: nothing to do. A different "
               f"order: give it a new PO number in Admin Console → Orders → Orders and send it again (Resend order).")
        words = {"self": f"Your team gives each a new PO number and sends it again from {RESEND}.",
                 "_right": f"No change: they're duplicates, or already in {erp}."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.rollup" and "didn't keep" in t:
        # Kylor 12-02: "this makes us sound dumb and is confusing". Say what is known: the ERP answered with an error
        # and no reason eCat could record (export_errors: "non-200 status code", live 12-02), and how many are $0
        zero = sum(1 for d in r.get("details") or [] if re.search(r"The \$0\.00 order", d.get("text") or ""))
        head = f"{erp} turned down {what} and sent back an error code with no reason."
        why = ((f"{_it(zero, '1 of them is a $0 order', f'{zero} of them are $0 orders')}, which may not be needed. "
                if zero else "") + _no_record(erp, n))
        fix = (f"Fix: tell SuperCat which are needed. SuperCat sends those again and, if {erp} turns them down again, "
               f"asks {erp} for the reason.")
        words = {"we": f"SuperCat sends them again and gets {erp}'s reason if they fail.",
                 "self": resend_team,
                 "_right": f"No change: they're already in {erp}, or not needed."}
        return head, why, [fix], _choices(acts, words, n)
    if p == "row.stuck":
        rsn = _order_reason(r, erp)
        if not rsn:
            return None
        because, team, ask, box, busy = rsn
        head = f"{erp} turned down {what} because {because}."
        why = _no_record(erp, n)
        if busy:
            why = (f"{erp}'s answer is about that moment, not the order itself. Until it is sent again, "
                   f"the office can't ship or invoice it from {erp}.")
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
    # 12-03 self-review (rule 8): name the account's own scheduled files, never an example it doesn't have (L4's
    # products and customers come in by hand; only inventory is nightly)
    daily = [ln["file"].lower() for ln in acc.get("lines") or [] if ln.get("direction") == "in"
             and ln.get("rhythm") == "automated"]
    # 12-03 (L13): naming 2 of 6 files read as if those were all; over 3, say how many and that more come in
    own = (f"your {daily[0]} file" if len(daily) == 1 else
           f"one of your daily files ({', '.join(daily[:-1])} or {daily[-1]})" if 1 < len(daily) <= 3 else
           f"one of the {len(daily)} files that come in on their own ({daily[0]}, {daily[1]} and {len(daily) - 2} more)"
           if daily else "one of your files")
    what = m.group(1).replace("a daily file fails", f"{own} doesn't load")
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


QUOTE_WHY = {  # 12-03 self-review (rule 10): the skipped-line rows in fixed wording, "Stop flagging it" included
    "line_value_after_quote": "has a quote mark with more text after it",
    "line_unclosed_quote": "has a quote mark that is never closed",
}
QUOTE_FIX = {"line_value_after_quote": "takes out the extra quote marks", "line_unclosed_quote": "closes or takes out the open quote mark"}


def quote_line(acc, line, r, src, acts, sys_):
    """A line of a scheduled file eCat skipped for a stray quote mark (L13's order, invoice and tracking files)."""
    entry = (r.get("reply_src") or {}).get("entry")
    t = (r.get("text") or "").split("\n")
    m0 = re.match(r"Line (\d+) of the (.+?) file was skipped", t[0] if t else "")
    m1 = re.match(r"That line is (.+?), with the quote marks in: (.+)$", t[1] if len(t) > 1 else "")
    if not (m0 and m1 and entry in QUOTE_WHY):
        return None
    n_, file_, rec, val = m0.group(1), m0.group(2), m1.group(1), m1.group(2).strip()
    what = f"The tracking for {rec}" if file_ == "shipment tracking" else rec[0].upper() + rec[1:]
    head = (f"{what} is missing from the Sales Portal because line {n_} of your {file_} file {QUOTE_WHY[entry]} "
            f"({val}), so eCat skipped that line.")
    why = "The rest of the file came in. Reps looking it up in the Sales Portal don't see it until the line is fixed."
    _k, rhythm = _feed_of(line)
    fix = (f"Fix: your team {QUOTE_FIX[entry]} on that record in {sys_}, and the next {file_} file"
           + (f" ({rhythm})" if rhythm else "") + " brings it in.")
    words = {"self": f"Your team fixes it in {sys_}.", "_right": "No change: that line isn't needed in eCat."}
    return head, why, [fix], _choices(acts, words)


def option_codes_unknown(acc, line, r, src, acts, sys_):
    """Option groups that list option codes the options file doesn't have (L13: 24 groups)."""
    rs = r.get("reply_src") or {}
    t = (r.get("text") or "").split("\n")
    m0 = re.match(r"Option group (\S+) \(line (\d+) of the option groups file\) lists options? (.+?), which aren't", t[0] if t else "")
    if not m0:
        return None
    m1 = re.match(r"The same for (\d+) more groups?: (.+?)(?: and (\d+) more)?\.$", t[1] if len(t) > 1 else "")
    n = 1 + (int(m1.group(1)) if m1 else 0)
    first = f"{m0.group(1)} ({m0.group(3)})"
    named = [first] + ([x.strip() for x in m1.group(2).split(",")] if m1 else [])
    rest = n - len(named)
    lst = (", ".join(named) + (f" and {rest} more" if rest > 0 else "")) if n > 1 else named[0]
    head = (f"{_it(n, '1 option group', f'{n} option groups')} came in without some of {_it(n, 'its', 'their')} "
            f"options, because {_it(n, 'it lists', 'they list')} option codes your options file doesn't have: {lst}.")
    why = (f"Reps can't pick those options for a product that uses {_it(n, 'this group', 'these groups')}. "
           f"Details lists each group, its line and the missing codes.")
    if rs.get("mode") == "manual" or (line.get("rhythm") in ("by_hand", "manual")):
        fix = ("Fix: your team adds those options to the options file, or takes them off those lines of the option "
               "groups file, and uploads it again. Or SuperCat adds the options: put each one's name in the box.")
        self_ = "Your team corrects the option groups file and uploads it again."
    else:
        fix = (f"Fix: your team adds those options, or takes them off the groups, in {sys_}; the next file brings the "
               f"change in. Or SuperCat adds the options: put each one's name in the box.")
        self_ = f"Your team corrects them in {sys_}."
    words = {"codes:add": "SuperCat adds these options to the options file, each with its name:",
             "send": "Your team sends SuperCat the option codes each group should list. Attach the file:",
             "self": self_,
             "_right": f"No change: {_it(n, 'this group is', 'these groups are')} right without those options."}
    return head, why, [fix], _choices(acts, words, n)


def face(acc: dict, line: dict, r: dict, src: dict, acts: list[dict], fix_names=lambda s: s) -> dict | None:
    """The row's fixed face {head, source, steps, choices} in final words, or None (the model writes it)."""
    p, entry = r.get("pattern"), (r.get("reply_src") or {}).get("entry")
    sys_ = system_name(src, r, line, acc)
    if line["direction"] == "out" and line["file"].startswith("Orders to "):
        sys_ = line["file"].replace("Orders to ", "")
    fn = {("row.message", "customer_invalid"): customers,
          ("row.message", "product_text_cut"): text_cut,
          ("row.message", "option_group_no_options"): option_groups_empty,
          ("row.message", "product_no_category"): product_no_category,
          ("row.message", "picture_name_refused"): picture_name_refused,
          ("row.message", "picture_limit"): picture_limit,
          ("row.message", "line_value_after_quote"): quote_line,
          ("row.message", "line_unclosed_quote"): quote_line,
          ("row.message", "option_group_codes_unknown"): option_codes_unknown}.get((p, entry))
    fn = fn or {"row.quotes_waiting": quotes, "row.pic_named": pictures, "row.pic_unnamed": pictures, "row.pic_left": pic_left,
                "row.catalog": orders, "row.stuck": orders, "row.rollup": orders, "row.warehouse": orders,
                "row.no_customer_number": orders, "row.no_error_emails": error_emails,
                "row.no_story": no_story, "row.stopped_file": stopped_portal_file}.get(p)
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
