"""The one pattern table for the import account's v0.7 pages (plan/LOCKED.md item 54; plan/tasks/IMPORT_ACCOUNT.md,
"Pattern round"). rules/import_account.py composes no sentence on a v0.7 page: it picks a situation's pattern and fills
its named slots with facts. A sentence not rendered from a pattern fails the build (FreeSentence, in Page.say); a
situation with no pattern fails the build (NoPattern) with the facts it would have used.

Each entry is one situation, shared across clients: two that read the same are one. A row situation has parts (opener,
more, why, steps, yes, again, short, many); a sentence situation has one part, text. Every entry cites the call of
Kylor's it rests on (COMMUNICATION.md, "Kylor's wording calls", or the line of "The shape" / "Name things the way the
client does"); rules/test_import_account.py checks each cite is there. COMMUNICATION.md's section "The pattern list" is
generated from this table (python3 -I agents/data_ops/rules/patterns.py --write) and a test fails if they differ.

A change to a pattern's words alone is a wording change (LOCKED 54(d)). A change to a slot's fact or a status rule is
not.

Slots, in a pattern's words:
    {x}                 the value as it is (a name, a code, the ERP's name, a number as written)
    {x:num}             a count with thousands commas: 5,778
    {x:money}           an amount: $3,778.80
    {x:day}             a date in words: November 3
    {x:days}            dates in words, months shared: October 13, 15 and November 2
    {x:month}           a month and year: June 2026
    {x:list}            a list joined with commas and "and"
    {x:comma}           a list joined with commas only
    {x:or}              a list joined with commas and "or"
    {x:your}            a record's "the client's ERP" as the client says it: "your ERP"
    {x:my}              the same in the client's own voice, on a reply form: "my ERP"
    {x:lower}           lower case; {x:cap} first letter capital; {x:words} One, Two ... Ten
    {x:n:order}         a count and its noun: 1 order, 2 orders; {x:n:person/people} for an irregular plural
    {x?one|many}        the first branch when x is one (1, a one-item list, True), else the second
    {x??yes|no}         the first branch when x is there at all (non-empty, non-zero, True), else the second
Branches may hold slots of their own. Record text from the client context record ({says}) and an import or ERP message
quoted word for word ({msg}) are slots like any other: their words are the record's or the message's, never composed
here.
"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMUNICATION = HERE.parent / "COMMUNICATION.md"

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"}


class FreeSentence(ValueError):
    """A sentence on a v0.7 page that no pattern rendered."""


class NoPattern(KeyError):
    """A situation with no pattern: listed for Kylor with the facts it would use, never moved to What we couldn't check."""


# ------------------------------------------------------------------------------------------------ slot formatting

DATE = None  # the caller's day of a timestamp (rules/import_account.py sets the client's time zone)


def _date(v) -> date:
    if isinstance(v, date) and not isinstance(v, datetime):
        return v
    if DATE is not None:
        return DATE(v)
    return datetime.fromisoformat(str(v)[:19].replace(" ", "T")).date() if len(str(v)) > 10 else date.fromisoformat(str(v)[:10])


def day(v) -> str:
    d = _date(v)
    return f"{MONTHS[d.month - 1]} {d.day}"


def days(vs) -> str:
    """Dates in words, the month said once per run of days in it: "October 13, 15 and November 2"."""
    ds = sorted({_date(v) for v in vs})
    bits, month = [], None
    for d in ds:
        bits.append(f"{MONTHS[d.month - 1]} {d.day}" if d.month != month else str(d.day))
        month = d.month
    return join(bits)


def join(xs, last: str = "and") -> str:
    xs = [str(x) for x in xs]
    if not xs:
        return ""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + f" {last} " + xs[-1]


def _one(v) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v == 1
    if isinstance(v, (list, tuple, set, dict)):
        return len(v) == 1
    return bool(v)


def _there(v) -> bool:
    return bool(v)


def _fmt(v, how: str, arg: str | None) -> str:
    if how == "num":
        return f"{int(v):,}"
    if how == "money":
        return f"${float(v):,.2f}"
    if how == "day":
        return day(v)
    if how == "days":
        return days(v)
    if how == "month":
        d = _date(v) if not isinstance(v, str) or re.match(r"\d{4}-\d{2}-\d{2}", v) else None
        if d is None:
            y, m = (int(x) for x in str(v).split("-")[:2])
            return f"{MONTHS[m - 1]} {y}"
        return f"{MONTHS[d.month - 1]} {d.year}"
    if how == "list":
        return join(v)
    if how == "or":
        return join(v, "or")
    if how == "comma":
        return ", ".join(str(x) for x in v)
    if how == "lower":
        return str(v).lower()
    if how == "low1":
        s = str(v)
        return s[:1].lower() + s[1:]
    if how == "cap":
        s = str(v)
        return s if s.startswith("eCat") else s[:1].upper() + s[1:]
    if how == "your":  # the client's own system, as the client says it ("your ERP"; COMMUNICATION.md, "your")
        s = str(v)
        s = s.split(", ")[0]  # the system's name, not the clause after it
        return "your " + s[len("the client's "):] if s.startswith("the client's ") else s
    if how == "my":  # the client's own system in the client's own voice, on a reply form ("my ERP")
        s = str(v)
        s = s.split(", ")[0]
        return "my " + s[len("the client's "):] if s.startswith("the client's ") else s
    if how == "words":
        return WORDS.get(int(v), str(v))
    if how == "n":
        one, _, many = (arg or "").partition("/")
        n = int(v)
        return f"{n:,} {one if n == 1 else (many or one + 's')}"
    raise ValueError(f"unknown slot format {how!r}")


def _split_top(s: str, sep: str) -> list[str]:
    """Split s on sep where it isn't inside braces."""
    out, depth, cur, i = [], 0, "", 0
    while i < len(s):
        ch = s[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if depth == 0 and s.startswith(sep, i):
            out.append(cur)
            cur, i = "", i + len(sep)
            continue
        cur += ch
        i += 1
    return out + [cur]


def render(template: str, slots: dict) -> str:
    """The template with its slots filled. A slot the template names and the caller didn't give raises."""
    out, i = [], 0
    while i < len(template):
        ch = template[i]
        if ch != "{":
            out.append(ch)
            i += 1
            continue
        depth, j = 0, i
        while True:
            if template[j] == "{":
                depth += 1
            elif template[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        body = template[i + 1:j]
        i = j + 1
        q2 = _split_top(body, "??")
        if len(q2) == 2:
            name, rest = q2
            a, b = (_split_top(rest, "|") + [""])[:2]
            out.append(render(a if _there(slots[name]) else b, slots))
            continue
        q1 = _split_top(body, "?")
        if len(q1) == 2:
            name, rest = q1
            a, b = (_split_top(rest, "|") + [""])[:2]
            out.append(render(a if _one(slots[name]) else b, slots))
            continue
        name, *fmt = body.split(":", 2)
        if name not in slots:
            raise KeyError(f"slot {name!r} not given")
        v = slots[name]
        out.append(_fmt(v, fmt[0], fmt[1] if len(fmt) > 1 else None) if fmt else (f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v)))
    return "".join(out)


def slots_of(template: str) -> list[str]:
    names = re.findall(r"\{([A-Za-z_][A-Za-z_0-9]*)", template)
    return list(dict.fromkeys(names))


# ------------------------------------------------------------------------------------------------ the table
# Cites (the call each pattern rests on): short keys for lines of COMMUNICATION.md. Each value must appear there.
CALLS = {
    "lead": "**The issue leads.**",
    "setting": "**Where a setting would stop it happening again,**",
    "client": "**Written for the client,**",
    "record": "**An open ticket on the same issue**",
    "attention": "**Needs attention** only for what costs the client an order or data.",
    "confirm": "**Confirm** for anything else that needs a yes",
    "pictures": "Products with no picture or no story are **Confirm**",
    "status": "**Up to date** and **Not set up** stand.",
    "rhythm": "Each file is judged by its own rhythm",
    "manual": "**\"Manual import; last updated <day>\"**",
    "live": "**\"Live\"** for a file loaded once",
    "last": "a file that moves with products says when it last updated",
    "window": "The read window is said once, in the footer.",
    "your": "The client's own systems are \"your\"",
    "noface": "A row's face never says what we can't see",
    "named": "A file is named by what it does for the client",
    "extras": "At most one neutral line in the details",
    "subs": "A file is listed only for a product the client subscribes to",
    "page": "Needs attention and Confirm rows lead",
    "boxes": "A Confirm row draws its reply choices",
    "weeds": "Too much detail on the face of the page loses the reader",
    "support": "what couldn't be read goes in \"What we couldn't check\", in the support file",
    "erp": "**The ERP by name:**",
    "screen": "**The screen by its path:**",
    "item": "**The item:**",
    "counts": "**Counts that show how we checked stay in the proof:**",
    "note": "**A support note talks about the client, not to them:**",
    "length": "**The client page is short:**",
    "plain": "**Plain words a client can act on:**",
    "onrecord": "**On record is for support:**",
    "ongoing": "**A change that can't be stopped says so:**",
    "related": "**A related item asks one question:**",
    "lost": "**A lost or unsaved order: confirm, check, recover:**",
    "fixing": "**SuperCat is fixing:**",
    # Kylor's read of the 11-20d pages (2026-11-20; plan/tasks/PLUMBING.md, last section), round 1
    "codes": "**Products by item code.**",
    "cadence": "**The fix follows how the file arrives.**",
    "reply": "**Every row can be answered on the page.**",
    "records": "**Every affected record in the toggle.**",
    "status": "**A status says what came in, not only that a file arrived.**",
    "backlog": "**The ERP backlog is a small table.**",
    "setting_box": "**A setting that solves it is offered as a box.**",
    "options": "**Option groups in plain words.**",
    # round 2 (2026-11-20): rules 4, 7a and 7b, and the orchestrator's read of the 11-20e pages (LOCKED 46(c))
    "value": "**Show the failing value.**",
    "another": "**Pictures under another name.**",
    "versions": "**Versions share a picture.**",
    "oneanswer": "**One answer per row.**",
    "noadmin": "**No admin terms for option groups.**",
    # round 2 (2026-11-25): Kylor's read of the 11-25a pages
    "who": "**Every choice says who acts.**",
    "fixrow": "**Every row carries its fix.**",
    "built": "**Built files are fixed in the spreadsheet.**",
    "sendfile": "**Send us a file.**",
    "picwhere": "**Pictures by where they are.**",
    "reason": "**One reason per row.**",
    "quotes": "**Quotes follow the setting.**",
    "checked": "**Checked against live files.**",
    "terms": "**eCat terms in plain words.**",
    "links": "**Every place is a link.**",
    # LOCKED 54(b), as the generated pattern list states it: the draft pages' placeholder for a situation with no
    # pattern (the orchestrator's rulings on Builder A's stop, 6) rests on it
    "nopattern": "A situation with no pattern fails the build and is listed for Kylor.",
}

# The page's length rules (Kylor, 2026-11-18: the pages are "still so ungodly long"; COMMUNICATION.md, "Kylor's wording
# calls", "The client page is short"). FACE_WORDS: the most words a client's lead (the headline) plus its visible rows
# may hold; rules/test_face_budget.py fails a page over it and names the pattern lines that took it over.
# MORE_ON_FILE: the most "More on this file" lines a file shows on the client page, and the only patterns that may show
# there (a line the client acts on); every other line detail goes to the support file (the client page carries no
# support section; Kylor, 2026-11-18, LOCKED 49). Today no detail pattern is one the client acts on, so none shows.
FACE_WORDS = 250  # history: the page cap of 2026-11-18 (the orchestrator's number, not Kylor's); retired 2026-11-25
# Round 2 (Kylor's read of the 11-25a pages, note 7: one reason per row): a page grows with the number of real problems,
# so the cap is per row. ROW_FACE_WORDS: the most words one row shows without opening anything; HEAD_WORDS: the most the
# headline holds. A row over it folds its optional lines first; a row still over fails the build (test_face_budget).
ROW_FACE_WORDS = 55
HEAD_WORDS = 60
MORE_ON_FILE = 3
MORE_ON_FILE_ACTS: tuple[str, ...] = ()

# fmt: off
PATTERNS: dict[str, dict] = {
    # ---------------------------------------------------------------- words: status, rhythm, headings, reply boxes
    "word.attention": {"cites": "attention", "text": "Needs attention"},
    "word.confirm": {"cites": "confirm", "text": "Confirm"},
    "word.ok": {"cites": "status", "text": "Up to date"},
    "word.unset": {"cites": "status", "text": "Not set up"},
    "word.live": {"cites": "live", "text": "Live"},
    "word.supercat": {"cites": "fixing", "text": "SuperCat is fixing"},
    "word.status": {"cites": "status", "text": "{word}."},
    "head.lead": {"cites": "page", "text": "Needs attention or a yes or no"},
    "head.rest": {"cites": "page", "text": "Everything else"},
    "head.rest_counts": {"cites": "page", "text": "Everything else: {counts:comma}"},
    "head.support": {"cites": "support", "text": "For SuperCat support"},
    "head.unchecked": {"cites": "support", "text": "What we couldn't check"},
    "head.rest_bit": {"cites": "page", "text": "{n} {word:lower}"},
    "head.fold": {"cites": "weeds", "text": "Why it matters and what to do"},
    "head.steps": {"cites": "lead", "text": "What to do:"},
    "part.why": {"cites": "lead", "text": "Why it matters: {x}"},
    "part.again": {"cites": "setting", "text": "To stop it happening again: {x}"},
    "part.record": {"cites": "onrecord", "text": "On record: {x}"},
    "part.ongoing": {"cites": "ongoing", "text": "From now on: {x}"},
    "part.yes": {"cites": "boxes", "text": "{x}"},
    "part.conds": {"cites": "plain", "text": "This only works if {conds:list}."},
    "box.no": {"cites": "boxes", "text": "No, fix it:"},
    "sender.manual": {"cites": "manual", "text": "manual import"},
    "sender.stopped": {"cites": "rhythm", "text": "came in {every} until {last:day}"},

    # ---------------------------------------------------------------- a fix step's conditions that fail or aren't known
    # for this order (the full list, with file and line, is in the support file; conditions that hold are not printed)
    "cond.qbo_estimate": {"cites": "length", "text": "QuickBooks accepts the estimate number eCat sends (21 characters at "
                          "most, and not one used before)"},
    "cond.restore_content": {"cites": "length", "text": "the copy in Order Recovery has at least one item and its rep is "
                             "still in eCat"},
    "cond.still_on_ipad": {"cites": "length", "text": "the order is still on the rep's iPad (for a resubmit)"},
    "cond.ipad_checks": {"cites": "length", "text": "the iPad still takes the order as complete (order type, PO "
                         "number, required fields, dates)"},
    "cond.save_cause": {"cites": "length", "text": "whatever stopped eCat saving it the first time is gone"},
    "cond.ninety": {"cites": "plain", "text": "it's done within 90 days of the order date (after that, eCat keeps the "
                    "order back)"},

    # ---------------------------------------------------------------- the support file: what is still open
    "open.head": {"cites": "length", "text": "Still open after the last check ({record}):"},
    "open.item": {"cites": "length", "text": "{says}"},
    "open.none": {"cites": "length", "text": "Nothing on this page is still open from the last check."},

    # ---------------------------------------------------------------- the headline and the footer
    "headline.both": {"cites": "page", "text": "Needs attention: {att:list}. To confirm: {conf:list}."},
    "headline.attention": {"cites": "page", "text": "Needs attention: {att:list}."},
    "headline.confirm": {"cites": "page", "text": "Nothing needs attention. To confirm: {conf:list}."},
    "headline.fixing": {"cites": "fixing", "text": "SuperCat is fixing: {fixing:list}."},
    "headline.none": {"cites": "page", "text": "Nothing needs attention."},
    "headline.ok": {"cites": "page", "text": "Up to date: {ok} of the {all} files."},
    "footer.window": {"cites": "window", "text": "This page covers {start:day} to {end:day}; a file's last update can be "
                      "older, from the import history back to {first:day}."},
    "footer.reads": {"cites": "window", "text": "Built from the saved reads of {as_of:day}{b13??, the reads of {b13_day} "
                     "({b13:list})|}{b17?? and the reads of {b17_day} ({b17:list})|}{b18??, and the reads of {b18_day} "
                     "({b18:list})|}{late??, and the reads of {late_day} ({late:list})|}. No reads since."},

    # ---------------------------------------------------------------- a file's rhythm (the line's first words)
    "rhythm.manual": {"cites": "manual", "text": "Manual import; last updated {day:day}."},
    "rhythm.last": {"cites": "last", "text": "Last updated {day:day}."},
    "rhythm.live": {"cites": "live", "text": "Live: it came in once, in {month}, and nothing has changed it since."},
    "rhythm.nightly": {"cites": "rhythm", "text": "Automated, daily; it came in on {got} of the last {of} days"
                       "{gone?? (nothing came {gone:days}).|.}"},
    "rhythm.every": {"cites": "rhythm", "text": "Automated, {every}; it came in on {got} of its last {of} {unit}s."},
    "rhythm.daily_last": {"cites": "rhythm", "text": "Automated, {every}; it came in on {got} of the last {of} days, the "
                          "last on {last:day}."},
    "rhythm.bare": {"cites": "rhythm", "text": "Automated, {every}."},
    # a file that comes in on weekdays only (the rulings on Builder A's stop, 3): a weekend is never a miss. New line,
    # shown to Kylor on the no-pattern list for his words
    "rhythm.weekdays": {"cites": "rhythm", "text": "Automated, {every} on weekdays; it came in on {got} of the last {of} "
                        "weekdays, the last on {last:day}."},
    "rhythm.none": {"cites": "rhythm", "text": "{how}."},
    "line.no_last": {"cites": "support", "text": "When it was last updated isn't in the import history."},
    "line.unnamed_last": {"cites": "last", "text": "Last update {day:day}."},
    "line.unnamed": {"cites": "note", "text": "Not in our notes: the client's file list doesn't name this file."},

    # ---------------------------------------------------------------- what is on the iPads (details)
    "count.customers": {"cites": "counts", "text": "There are {n:num} customers on the iPads now."},
    "count.products": {"cites": "counts", "text": "{n:n:product} {n?is|are} on the iPads."},
    "count.stock": {"cites": "counts", "text": "{have:num} of the {total:n:product} {total?gets|get} a stock number, and {none:num} "
                    "don't."},
    "count.pictures": {"cites": "counts", "text": "{have:num} of the {total:n:product} {total?shows|show} a picture."
                       "{named?? {missing:words} don't: {named:comma}.|{missing?? {missing:num} don't.|}}"},
    "count.updates": {"cites": "counts", "text": "{loads:n:update} on {days:n:day} from {start:day} to {end:day}."},
    "count.nights": {"cites": "rhythm", "text": "From {watch:day} to {end:day} it came in at its nightly hour on {got} of "
                     "{of} nights.{bits?? {bits}.|}"},
    "count.nights.nothing": {"cites": "rhythm", "text": "Nothing came {d:days}"},
    "count.nights.other": {"cites": "rhythm", "text": "on {d:days} the nightly file didn't come, but updates came at other "
                           "hours"},
    "count.nights.later": {"cites": "rhythm", "text": "{d:day}'s {bundle?files|file} came in the {part} instead of "
                           "overnight"},
    "count.nights.join": {"cites": "rhythm", "text": "{bits:cap}"},
    "count.next_night": {"cites": "rhythm", "text": "The next night's file came in after {d:days}, and each file replaces "
                         "the whole set."},
    "count.no_gap": {"cites": "last", "text": "No product added since then lacks {lacks}."},
    "count.stock_gap": {"cites": "counts", "text": "{n:num} of the {total:n:product} {total?has|have} no stock number."},
    "count.stock_gap_since": {"cites": "counts", "text": "{n:n:product} added or changed since the last {file} update "
                              "({day:day}) have no stock number."},
    "quiet.outside": {"cites": "extras", "text": "Lines for items that aren't products in eCat stay quiet (a SuperCat "
                      "call, November 11). What would raise them: a product that is in eCat being skipped, or stock "
                      "falling for a tenth of products."},
    "quiet.harmless": {"cites": "client", "text": "eCat ignores these lines and the rest of the file comes in."},
    "quiet.warning_only": {"cites": "support", "text": "eCat warns but the file comes in; what the warning changes on the "
                           "Sales Portal wasn't checked."},
    "quiet.sales": {"cites": "note", "text": "Sales history lines for item or customer codes eCat doesn't have stay quiet "
                    "(a SuperCat call, November 12). What would raise them: a new kind of line, or the sales history "
                    "shrinking by a tenth."},
    "extras.inventory": {"cites": "extras", "text": "This file covers more products than are in eCat; stock comes in for "
                         "the ones that are in eCat."},

    # ---------------------------------------------------------------- the nightly run, for support
    "night.known": {"cites": "record", "text": "Known: {cause}; this file's nightly run didn't come at its hour on "
                    "{own:days} and came back on {back:day}."},
    "night.unexplained": {"cites": "support", "text": "Why the nightly run of {d:days} was missed isn't shown by what we "
                          "read."},
    "night.late": {"cites": "rhythm", "text": "The nightly run of {d:day} didn't come at its hour; {n:n:update} came later "
                   "that {daypart}, so the day counts as in."},
    "night.extra": {"cites": "note", "text": "Not in our notes: since {watch:day} it also came in {n:n:time} outside the "
                    "nightly run, on {d:days}. Who sends those isn't recorded."},

    # ---------------------------------------------------------------- what tickets, emails and the record already say
    "known.says": {"cites": "record", "text": "Known: {says}"},
    "record.says": {"cites": "record", "text": "{says}"},
    "record.cap": {"cites": "record", "text": "{says:cap}"},
    "record.file": {"cites": "record", "text": "{file}: {plain}. {what}"},
    "record.none": {"cites": "record", "text": "nothing on record in tickets or emails (read {day:day})."},
    "record.unread": {"cites": "record", "text": "tickets and emails weren't read for this page."},
    "waits.on": {"cites": "live", "text": "A regular file is waiting on {what}."},

    # ---------------------------------------------------------------- the page's own notes for support
    "subs.active": {"cites": "subs", "text": "Subscriptions, read {day:day}: {n:n:active plan} ({plans:list})."},
    "subs.none": {"cites": "subs", "text": "Subscriptions, read {day:day}: 0 plans on record, so which products the "
                  "client has couldn't be read from them; its files are listed as they come in."},
    "subs.no_portal": {"cites": "subs", "text": "The Sales Portal isn't among the client's plans (read {day:day}), so "
                       "{files:list} {one?isn|aren}'t listed here."},
    "subs.portal_named": {"cites": "named", "text": "{files:list}: eCat Online's Sales Portal pages show {one?it|them} "
                          "(orders, invoices and each customer's sales) where the site has the Sales Portal turned on; the "
                          "iPad's sales history comes from a separate sales history file, which this client doesn't send. "
                          "No plan names the Sales Portal, so the {one?file is|files are} named by what {one?it brings|"
                          "they bring}. Whether the site has the Sales Portal turned on wasn't read."},
    "page.rows": {"cites": "counts", "text": "How many rows each file held isn't something eCat keeps, so what came in is "
                  "counted in customers and products, not file size."},
    "page.follows_read": {"cites": "support", "text": "eCat keeps the day a product last changed, not the day it was "
                          "added, so \"added or changed\" is the closest this page can say; a product taken out and "
                          "brought back counts as an old one. Products changed after {last:day} weren't part of that "
                          "read. It ran on {read_on:day}, so a product that lacked something on {as_of:day} and got it "
                          "by then reads as fine."},
    "page.unseen": {"cites": "support", "text": "Whether there are products without {lacks:list} couldn't be checked. The "
                    "one read that counts them (run {read_on:day}) looks only at products last changed by {last:day}, a "
                    "products update here re-dates the whole set of products, and no saved read shows how many "
                    "products that read looked at."},
    "page.whole": {"cites": "support", "text": "The earliest last change among the products is {oldest:day}, after "
                   "{one?that file's last update|those files' last updates}, so whether the products without "
                   "{lacks:or} are new since then can't be told."},
    "page.never_left": {"cites": "support", "text": "An order still on an iPad hasn't reached eCat yet, so this page can't "
                        "count them."},
    "page.read_not": {"cites": "support", "text": "Whether products added since its last update lack {lacks} wasn't "
                      "read."},
    "page.early": {"cites": "support", "text": "The products update earlier on {day:day}, before this file's last "
                   "update, is counted in that number too."},
    "page.removed_asked": {"cites": "record", "text": "Known: {says} They aren't products in eCat, so this page leaves "
                           "them out, as asked."},

    # ---------------------------------------------------------------- import messages (details, support, unchecked)
    "msg.unread": {"cites": "support", "text": "{bits:cap}. {why?Why isn't known|What they say isn't known}: the import "
                   "messages couldn't be read."},
    "msg.unread.lines": {"cites": "support", "text": "{n:num} lines didn't come in"},
    "msg.unread.whole": {"cites": "support", "text": "{n} files weren't used at all"},
    "msg.unread.warn": {"cites": "support", "text": "eCat gave {n:num} {n?warning|warnings}"},
    "msg.unread.join": {"cites": "support", "text": "{a} and {b}"},
    "msg.column": {"cites": "client", "text": "A column eCat doesn't use ({cols:comma}) is skipped, and the rest of the "
                   "file comes in ({lines:n:line} over {files:n:update})."},
    "msg.quiet": {"cites": "client", "text": "{plain} ({lines:n:line} over {files:n:update}). {quiet}"},
    "msg.stale": {"cites": "client", "text": "{plain}{named??: {named:comma}{others?? and others|}|} ({lines:n:line} over "
                  "{files:n:update}, the last on {last:day}). Not in the latest update ({latest:day})."},
    "msg.known": {"cites": "record", "text": "{plain}{named??: {named:comma}{others?? and others|}|} ({lines:n:line} over "
                  "{files:n:update}, the last on {last:day})."},
    "msg.count": {"cites": "counts", "text": "{files:n:file} had this, the last on {last:day} ({lines:n:line})."},
    "msg.email_where": {"cites": "client", "text": "The email itself isn't in the import message and the customer isn't "
                        "in eCat, so it has to be read from the customers file."},
    "msg.unused": {"cites": "client", "text": "{files} {files?file|files}{when?? on {when:days}|} {empty??{many?were|was} "
                   "empty|came without the columns eCat needs{cols?? ({ncols} of them: {cols:comma}{others?? and others|})|}}, "
                   "so {files?it wasn|they weren}'t used and nothing changed. A good file came in within a day after "
                   "{recovered} of the {files}."},
    "msg.related_now": {"cites": "item", "text": "{owners:list} {one?lists|list} {target} as a related item. When that "
                        "file came in it wasn't a product in eCat; it is now, so the link shows."},
    "msg.related_stale": {"cites": "item", "text": "{owners:list} listed {target} as a related item, and it isn't a "
                          "product in eCat (the last on {last:day}). Not in the latest update ({latest:day})."},
    # the plain words for each import message (a phrase, used inside msg.* sentences and the rows below)
    "plain.listed_twice": {"cites": "client", "text": "The file lists some items twice, and eCat warns this may break how "
                           "stock shows"},
    "plain.wrong_columns": {"cites": "client", "text": "Some lines had a different number of columns from the heading "
                            "row, so they didn't come in"},
    "plain.null_field": {"cites": "client", "text": "The file's heading row was just the word null"},
    "plain.ended_early": {"cites": "client", "text": "eCat's clean-up step reported the file ended early"},
    "plain.unknown_column": {"cites": "client", "text": "A column eCat doesn't use ({cols:comma}) is ignored"},
    "plain.code_taken": {"cites": "client", "text": "A customer number was in the file twice, so the second copy was "
                         "skipped"},
    "plain.name_too_long": {"cites": "client", "text": "Customers whose buyer last name is longer than 25 characters "
                            "didn't come in"},
    "plain.email_invalid": {"cites": "client", "text": "Customers whose buyer email isn't a valid address didn't come in"},
    "plain.state_blank": {"cites": "client", "text": "Customers with no billing state didn't come in"},
    "plain.story_not_a_product": {"cites": "client", "text": "Stories for items that aren't products in eCat are "
                                  "skipped"},
    "plain.sale_not_a_product": {"cites": "client", "text": "Sales history lines for item codes that aren't products in "
                                 "eCat are skipped"},
    "plain.sale_customer_unknown": {"cites": "client", "text": "Sales history lines for customer codes eCat doesn't have "
                                    "are skipped"},
    "plain.sale_more": {"cites": "client", "text": "Past the lines it lists one by one, eCat adds a count of more rows "
                        "with invalid products to each update; the latest, on {last:day}, said \"{msg}\""},
    "plain.portal_complete": {"cites": "client", "text": "The {file} file has no column named complete, and eCat warns "
                              "the Sales Portal needs it"},
    "plain.header_blank": {"cites": "client", "text": "A products file had a blank column heading (eCat said \"{msg}\")"},
    "plain.no_item_number": {"cites": "client", "text": "Lines with no item number didn't come in"},
    "plain.no_category": {"cites": "client", "text": "Products came in with no category, so they show under Other"},
    "plain.picture_name": {"cites": "client", "text": "Some lines had a blank or unusable picture name, and eCat skipped "
                           "that picture"},
    "plain.second_file_item": {"cites": "client", "text": "The second products file had lines for items the main file "
                               "doesn't have, so those lines were skipped"},
    "plain.columns_missing": {"cites": "client", "text": "The file came without a column eCat needs"},
    "plain.custom_field_missing": {"cites": "client", "text": "The products file had no column for {n} of the custom "
                                   "fields set up in eCat (eCat warns once for each, such as \"{msg}\")"},
    "plain.empty_file": {"cites": "client", "text": "The file came with no rows"},
    "plain.other_one": {"cites": "client", "text": "eCat said \"{msg}\""},
    "plain.other_many": {"cites": "client", "text": "eCat gave {n} different messages, such as \"{msg}\""},

    # ---------------------------------------------------------------- rows coming in: a file that didn't come
    "row.file_missed": {
        "cites": "lead",
        "opener": "{latest??The latest {file:lower} file, on {latest:day}, wasn't used.|{when??The {nightly??nightly |}"
                  "{file:lower} file didn't come in {unit??for the {unit}s starting|on} {when:days}.|The {file:lower} "
                  "file hasn't come in.}}",
        "why": "{shows??The iPads show {shows} as of the last file that came in.|What eCat shows for {file:lower} is as of "
               "the last file that came in.}",
        "steps": ["{ours??SuperCat runs this job: support finds why it stopped and runs it again.|Send the file again from "
                  "where it comes from.}", "{ours??|The next good file brings everything in.}"],
        "short": "the {file:lower} file didn't come in"},
    "row.file_unused": {
        "cites": "lead",
        "opener": "{unused}",
        "why": "While a file isn't used, the {file:lower} on the iPads stay as they were before it.",
        "steps": ["Send the file again with its heading row and columns."],
        "short": "{file:lower} files that weren't used"},
    # ---------------------------------------------------------------- rows coming in: customers that didn't come in
    "row.customer": {
        "cites": "lead",
        "opener": "{who:cap} {many?isn|aren}'t on the iPads: {many?its|their} {wrong}.",
        "why": "Reps can't see or order for {many?that customer|those customers} on the iPad until {many?it comes|they "
               "come} in.",
        "steps": ["{ours??SuperCat builds this file, so the fix is SuperCat's: {fix} for {who}.|{auto??{fix:cap} for {who} "
                  "in {source:your}: your system sends the {file:lower} file {every}, so it has to be corrected there.|{fix:cap} "
                  "for {who} in the {file:lower} file, then send the file again.}}",
                  "The next {file:lower} file brings {many?it|them} in; {many?it then shows|they then show} on the iPads."],
        "short": "{short}"},
    "wrong.email_invalid": {"cites": "client", "text": "buyer email in the customers file isn't a valid address"},
    "wrong.name_too_long": {"cites": "client", "text": "buyer last name in the customers file is longer than 25 "
                            "characters"},
    "wrong.state_blank": {"cites": "client", "text": "billing state in the customers file is blank"},
    "fix.email_invalid": {"cites": "client", "text": "correct the buyer email (it has to be a valid address)"},
    "fix.name_too_long": {"cites": "client", "text": "shorten the buyer last name to 25 characters or fewer"},
    "fix.state_blank": {"cites": "client", "text": "add the billing state and postal code"},
    "short.email_invalid": {"cites": "page", "text": "a customer with an email that isn't valid"},
    "short.name_too_long": {"cites": "page", "text": "a customer whose name is too long"},
    "short.state_blank": {"cites": "page", "text": "a customer with no billing state"},
    # ---------------------------------------------------------------- rows coming in: other lines that didn't come in
    "row.lines": {
        "cites": "lead",
        "opener": "{plain}{named??: {named:comma}{others?? and others|}|}.",
        "why": "{why}",
        "steps": ["{ours??SuperCat builds this file, so the fix is SuperCat's: {fix}|{fix:cap}}"],
        "short": "{short}"},
    "why.code_taken": {"cites": "client", "text": "The second line for that customer number is skipped, so whatever it "
                       "held (another ship-to) isn't on the iPad."},
    "why.listed_twice": {"cites": "client", "text": "eCat warns the stock shown on the iPad may be wrong for those items."},
    "why.no_item_number": {"cites": "client", "text": "Those lines bring nothing in."},
    "why.second_file_item": {"cites": "client", "text": "Those lines bring nothing in, so what they carried for those "
                             "items isn't on the iPad."},
    "why.wrong_columns": {"cites": "client", "text": "Those lines bring nothing in."},
    "why.header_blank": {"cites": "client", "text": "The column under the blank heading isn't read."},
    "why.picture_name": {"cites": "client", "text": "Those products show without that picture on the iPad."},
    "why.no_category": {"cites": "client", "text": "They show under Other on the iPad, not in their own category."},
    "why.custom_field_missing": {"cites": "client", "text": "What eCat keeps for those custom fields on the products in "
                                 "that file wasn't checked."},
    "why.other": {"cites": "client", "text": "What this changes isn't something the import messages say."},
    "fix.code_taken": {"cites": "client", "text": "take the repeated customer number out of the customers file, or give "
                       "the second line its own number."},
    "fix.listed_twice": {"cites": "client", "text": "take the repeated lines out of the inventory file."},
    "fix.no_item_number": {"cites": "client", "text": "give each line its item number in the products file."},
    "fix.second_file_item": {"cites": "client", "text": "add those items to the main products file, or take their lines "
                             "out of the second file."},
    "fix.wrong_columns": {"cites": "client", "text": "correct those lines so each has the same columns as the heading "
                          "row."},
    "fix.header_blank": {"cites": "client", "text": "give the column a heading in the file, or take it out."},
    "fix.picture_name": {"cites": "client", "text": "correct the picture name in the products file."},
    "fix.no_category": {"cites": "client", "text": "give each a category in the products file."},
    "fix.custom_field_missing": {"cites": "client", "text": "add the custom field columns to the products file, or ask "
                                 "SuperCat support to take out the custom fields no longer used."},
    "fix.other": {"cites": "client", "text": "ask SuperCat support to read those lines in the file."},
    "short.listed_twice": {"cites": "page", "text": "items listed twice in the inventory file"},
    "short.no_item_number": {"cites": "page", "text": "lines with no item number"},
    "short.second_file_item": {"cites": "page", "text": "items the second products file names that the main file "
                               "doesn't"},
    "short.lines": {"cites": "page", "text": "lines in the {file:lower} file that didn't come in"},
    # ---------------------------------------------------------------- rows coming in: related items (Confirm)
    "row.related": {
        "cites": "related",
        "opener": "{one?A product still links|{n} products still link} to {target}, which {retired?is no longer in "
                  "your catalog|isn't in eCat}: was {target} taken out of your products file on purpose?",
        "more": ["{one?The product: {owners:comma}.|The products: {owners:comma}{others?? and others|}.}"],
        "yes": "Yes, it was taken out on purpose. {right??{right}|{ours??Tell SuperCat, and SuperCat takes {target} out of {one?that product's|those "
               "products'} related items in the products file|Take {target} out of {one?that product's|those products'} "
               "related items in your products file}, so future imports stay right.}",
        "steps": ["{steps??{s1}|{ours??Tell SuperCat to put {target} back in the products file; SuperCat builds this "
                  "file.|Put {target} back in the products file.}}",
                  "{steps??{s2}|{ours??The link shows on the iPad after that products update.|Send the products file and "
                  "its go file by FTP. The link shows on the iPad after that update.}}"],
        "short": "{short??{short}|whether a related item no longer in the catalog should come back}"},
    # ---------------------------------------------------------------- rows coming in: products without a story or picture
    "row.no_story": {
        "cites": "terms",
        "opener": "{lead} on the iPad{named??: {named:comma}{more?? and {more:num} more|}|}.",
        "more": ["A story is the description a rep reads on a product's page on the iPad: what it is, what it's made "
                 "of, its sizes."],
        "why": "A rep who opens one of them on the iPad sees no description for it.",
        "yes": "Yes, these are right without a story; they stay unflagged.",
        "steps": ["Write the story for each one (Details lists them) in a spreadsheet: the item code in one column, "
                  "its story in the next.",
                  "{ours??Send it to SuperCat in the answer below; SuperCat adds it to the product stories file it "
                  "builds and brings it in.|Add them to the product stories file and upload it, or send the "
                  "spreadsheet to SuperCat in the answer below.}",
                  "The stories show on the iPad after that update."],
        "short": "whether the products without a story should have one"},
    "row.no_picture": {
        "cites": "pictures",
        "opener": "{lead}{pn??| on the iPad}{named??: {named:comma}{more?? and {more:num} more|}|}.",
        "why": "A rep who opens one of them on the iPad sees it without a picture.",
        "yes": "Yes, these are right without a picture; they stay unflagged.",
        "steps": ["{ours??Send SuperCat the pictures for these products, as files or web links, named by item number.|"
                  "{un??Name a picture for each in the products file's picture column (ImageFileName), and upload "
                  "those pictures to the FTP pictures folder under the same names: eCat finds a product's picture only "
                  "by the name the products file gives it.|Upload their pictures to the FTP pictures folder, each "
                  "named the way the products file names it (capitals don't matter).} They show on the iPad after the "
                  "next pictures update.}",
                  "{ours??SuperCat uploads them; they show on the iPad after the next pictures update.|}"],
        "short": "whether the products without a picture are right as they are"},
    "row.no_price": {
        "cites": "attention",
        "opener": "{lead}{named??: {named:comma}{more?? and {more:num} more|}|}.",
        "why": "Reps see no price for them on the iPad.",
        "steps": ["Add them to the price list and upload it again.", "The next products update brings the prices in."],
        "short": "products without a price"},
    "lead.pictures": {"cites": "pictures", "text": "{un??{un:num} of the {total:n:product} {total?has|have} no picture; "
                      "the products file names no picture for them|}{un??{nm??, and |}|}{nm??{nm:num} "
                      "name a picture that isn't in the pictures folder|}"},
    "lead.whole": {"cites": "counts", "text": "{n:num} of the {total:n:product} {total?is|are} without {lacks}"},
    "lead.since": {"cites": "counts", "text": "{n:n:product} added or changed since the last {file:lower} update "
                   "({day:day}) are without {lacks}"},
    "lacks.story": {"cites": "client", "text": "a story"},
    "lacks.picture": {"cites": "client", "text": "a picture"},
    "lacks.stock": {"cites": "client", "text": "a stock number"},
    "lacks.price": {"cites": "client", "text": "a price"},

    # ---------------------------------------------------------------- going out: error emails and other lines
    "emails.unread_said": {"cites": "client", "text": "These go out when a file or an order fails."},
    "emails.unread": {"cites": "support", "text": "Who gets the error emails wasn't read."},
    "emails.none_cost": {"cites": "lead", "text": "They go to no one, so no one is told {cost:or}."},
    "emails.cost_file": {"cites": "lead", "text": "if {auto?a daily|an automated} file fails"},
    "emails.cost_order": {"cites": "lead", "text": "when an order doesn't reach {erp}"},
    "emails.none": {"cites": "lead", "text": "They go to no one."},
    "emails.support": {"cites": "note", "text": "{auto??If a nightly file fails, the {daily:list} on the iPads would stop "
                       "updating, and nobody would know. |}Support adds a recipient the client names."},
    "emails.some": {"cites": "status", "text": "They go to {n} {n?person|people}."},

    # ---------------------------------------------------------------- going out: orders, the line
    "orders.none_sent": {"cites": "counts", "text": "No orders were sent from the iPads."},
    "orders.unread": {"cites": "support", "text": "Orders sent from the iPads weren't read."},
    "orders.go": {"cites": "erp", "text": "Orders go to {erp} as reps send them."},
    "orders.saved_unread": {"cites": "support", "text": "Whether each order sent from an iPad was saved in eCat couldn't "
                            "be read on the day."},
    "orders.none_stuck": {"cites": "counts", "text": "No order sent since {since:day} is stuck on its way to {erp}."},
    "orders.sent_all": {"cites": "counts", "text": "Reps sent {n:n:order} from their iPads, and {n?it is|{both??both are|all {n:num} are}} saved in eCat."},
    "orders.sent": {"cites": "counts", "text": "Reps sent {n:n:order} from their iPads."},
    "orders.young": {"cites": "counts", "text": "{n:n:order} from {end:day} {n?is|are} still on the way and will be judged "
                     "on the next run."},
    "orders.before_live": {"cites": "note", "text": "{n} orders written {first:day} to {last:day}, before {erp} went live, "
                           "have not been sent to {erp}. Before {live:day} orders waited for the client to collect them. "
                           "Whether they were keyed into {erp} manually isn't something we can see."},
    "orders.type_sent": {"cites": "erp", "text": "{n} {type} orders were sent to {erp} in the last six months."},
    "orders.went": {"cites": "note", "text": "{n} orders failed at least once and then went through (each counted once, "
                    "by its last answer).{mine?? eCat's own rules stopped some before sending: {mine}.|}{theirs?? {erp:cap} "
                    "answered: {theirs}.|}"},
    "orders.went.quote": {"cites": "note", "text": "\"{msg}\" ({n})"},
    "orders.went.never": {"cites": "note", "text": "{n} {n?wasn|weren}'t tried yet"},
    "orders.went.code": {"cites": "note", "text": "for {n}, eCat's own export step failed (the order has no ship-to code)"},
    "orders.went.no_answer": {"cites": "note", "text": "for {n}, no answer came back from {erp} in time"},
    "orders.went.join": {"cites": "note", "text": "{a}; {b}"},
    "orders.resub": {"cites": "note", "text": "{n:n:order}, written {first:day} to {last:day}, {n?is a resubmission|are "
                     "resubmissions} (a copy of an earlier order){split??; {never} {never?wasn|weren}'t tried yet|}. eCat's "
                     "own rule doesn't send a resubmission to {erp}, so Resend can't clear {n?it|them}. Whether each "
                     "earlier order reached {erp} can't be seen."},
    "orders.resub_known": {"cites": "note", "text": "{n:n:resubmitted order}, written {first:day} to {last:day}, {n?falls|"
                           "fall} in that time and still {n?sits|sit} in eCat as waiting to send: {rule}. Clearing {n?it|"
                           "them} is for support."},
    "orders.resub_known.both": {"cites": "note", "text": "eCat's own rule stopped {stopped}; {untried} {untried?hasn|haven}'t "
                                "been tried, and the same rule would stop {untried?it|them}"},
    "orders.resub_known.stopped": {"cites": "note", "text": "eCat's own rule stopped {n?it|them}"},
    "orders.resub_known.untried": {"cites": "note", "text": "{n?it hasn|they haven}'t been tried, and eCat's own rule "
                                   "would stop {n?it|them}"},
    "orders.list": {"cites": "item", "text": "{orders:list}{more?? and {more} more|} {tail}."},
    "orders.list.one": {"cites": "item", "text": "{first?Order|order} {number}{customer?? for {customer}|}, {total:money}"
                        "{type?? ({type})|}{rep??, sent by {rep}|} on {day:day}"},
    "orders.list.before": {"cites": "note", "text": "{n?was|were} sent before {erp} went live on {live:day} and "
                           "{n?isn|aren}'t saved"},
    "orders.list.test": {"cites": "note", "text": "{n?is a test order|are test orders} by the customer's name and aren't "
                         "saved"},
    "orders.match": {"cites": "client", "text": "Order {order}: its bill-to has the same {how} as {name}, a "
                     "customer eCat already has as {code}."},
    "orders.twin": {"cites": "client", "text": "The same rep sent order {twin} for the same customer and the same "
                    "total {mins:n:minute} later; it isn't saved either. Restore one; restore both only if both orders "
                    "were meant."},
    "orders.detail": {"cites": "client", "text": "Order {number}{type?? ({type})|}{rep??, sent by {rep}|}.{said?? {said}|}"},
    "orders.head": {"cites": "item", "text": "The {total:money} {noun}{customer?? for {customer}|} from {day:day}"},
    "orders.reached": {"cites": "client", "text": "It reached eCat on {day:day}."},
    "orders.said.ecat": {"cites": "client", "text": "eCat didn't send it: its own rule stopped it with \"{msg}\"."},
    "orders.said.code": {"cites": "client", "text": "eCat's own step that sends the order failed on the blank ship-to "
                         "code."},
    "orders.backlog_detail": {"cites": "item", "text": "{noun:cap} {number}: {head:low1}. {why:cap}."},
    "orders.older_detail": {"cites": "item", "text": "{noun:cap} {number}: {head:low1}. {why:cap}. To fix it: {fix}"},
    "orders.no_customer_note": {"cites": "client", "text": "eCat stopped before it looked the customer up, so it didn't "
                                "check whether this customer is in QuickBooks or in the customers file."},
    "orders.warehouse_group": {"cites": "support", "text": "Which user group the rep who sent the order with no Warehouse "
                               "is in wasn't read, so why that order came without one isn't known."},
    "orders.warehouse_again": {"cites": "support", "text": "Whether a rep can enter the Warehouse again on the iPad for an "
                               "order already sent wasn't checked."},
    "orders.done_later": {"cites": "record", "text": "{head} didn't reach {erp} at first: {why}. Known: {says}"},
    "orders.resent_open": {"cites": "support", "text": "Order {number} has one more part on its number than a first "
                           "submission, which would make it the rep's second try; no saved read shows an earlier "
                           "submission of it."},
    "read.product_names": {"cites": "support", "text": "product names: products: item number, name and short description "
                           "for the items named on this page, for this client alone"},
    "read.resub_earlier": {"cites": "support", "text": "the earlier order of each resubmission: for each of the {n} "
                           "resubmitted orders, the earlier order it copies and whether that one was sent to {erp}, for this "
                           "client alone"},
    "read.unsaved_by_order": {"cites": "support", "text": "unsaved orders, by order: order number, type, customer, rep and "
                              "total from the iPad's own copy, for this client alone"},
    "orders.unsaved_why": {"cites": "note", "text": "{head} reached eCat and wasn't saved. eCat keeps what the iPad sent, "
                           "not why it wasn't saved: that answer goes back to the iPad alone, so support asks the rep what "
                           "the iPad showed."},
    # the reason one order didn't go (a phrase inside the rows below)
    "reason.no_customer": {"cites": "client", "text": "the order has no customer number"},
    "fixd.no_customer": {"cites": "client", "text": "set the customer up in {erp} (or find it there), put its {erp} "
                         "customer number in the order's Bill to code (Admin Console → Orders → Edit), then click Resend."},
    "ongoing.no_customer": {"cites": "ongoing", "text": "reps will keep adding new customers on the iPad, so this will "
                            "come up again; this page flags each new one{emails??, and eCat emails {emails?the person|the "
                            "{emails:num} people} on Admin Console → Company Settings → Administrative → Error email recipients "
                            "each time|}."},
    "setting.unread": {"cites": "setting", "text": "make Warehouse a required order field and assign it to every rep user "
                       "group ({where}). Whether it already is wasn't checked."},
    "setting.no_field": {"cites": "setting", "text": "there is no Warehouse order field to require; ask SuperCat support "
                         "to add one ({where})."},
    "setting.done": {"cites": "setting", "text": "Warehouse is already a required order field and is assigned to every "
                     "user group, so no setting is left to change."},
    "setting.groups": {"cites": "setting", "text": "{required??Warehouse is already a required order field, and it is "
                       "assigned to|tick Required on the Warehouse order field ({where}); it is assigned to} {with} of the "
                       "{n} user groups: assign it to the other {m:n:group} ({names:list}) in {where}, so the iPad asks "
                       "{m?that group|those groups} for it too; {reps:n:user} in {m?it|them} {reps?has|have} logged in on "
                       "an iPad since {since:day}."},
    "name.orders_to": {"cites": "erp", "text": "Orders to {erp}"},
    "name.orders": {"cites": "client", "text": "Orders"},
    "name.emails": {"cites": "client", "text": "Error emails"},
    "record.sentence": {"cites": "record", "text": "{says:cap}."},
    "reason.ship_to": {"cites": "client", "text": "the order has no ship-to code"},
    "reason.never": {"cites": "client", "text": "eCat hasn't tried to send it"},
    "reason.ecat": {"cites": "client", "text": "eCat's own rule stopped it with \"{msg}\""},
    "reason.no_answer": {"cites": "client", "text": "eCat sent it once and no answer came back in time"},
    "reason.erp": {"cites": "erp", "text": "{erp} answered \"{msg}\""},
    "left.ship_to": {"cites": "client", "text": "eCat started creating it in {erp} and the step failed on the blank "
                     "ship-to code, so part of it may be there, but the order isn't complete."},
    "left.never": {"cites": "client", "text": "It isn't in {erp} unless someone entered it another way."},
    "left.ecat": {"cites": "client", "text": "eCat stopped it before sending, so it isn't in {erp} unless someone entered "
                  "it another way."},
    "left.no_answer": {"cites": "client", "text": "It may or may not be in {erp}; if it isn't, it won't ship or be "
                       "invoiced from there."},
    "left.erp": {"cites": "client", "text": "eCat sent it and {erp} didn't accept it, so it isn't there unless someone "
                 "entered it another way."},
    "left.locked": {"cites": "client", "text": "eCat sent it and {erp} answered with that error; part of it may be in "
                    "{erp}."},
    "fixd.ship_to": {"cites": "client", "text": "fill in the order's Ship to code (Admin Console → Orders → Edit) with a "
                     "code {erp} has for that customer ({erp} answers that it can't find a code it doesn't have), then "
                     "check {erp} first (eCat creates the order there before the step that failed): if part of the order "
                     "is there, remove the partial order in {erp}; then click Resend. With a partial order left there, "
                     "{erp} answers that the order already exists."},
    "fixd.never": {"cites": "client", "text": "click Resend (Admin Console → Orders)."},
    "fixd.no_answer": {"cites": "client", "text": "look for the order in {erp} first; click Resend (Admin Console → "
                       "Orders) only if it isn't there."},
    "fixd.copy": {"cites": "client", "text": "this order is shaped like a copy of an earlier order, so check {erp} for the "
                  "earlier order first: a new PO number would send it twice."},
    "fixd.po": {"cites": "client", "text": "put a new PO number in the order's Customer PO (Admin Console → Orders → "
                "Edit), then click Resend."},
    "fixd.promo": {"cites": "client", "text": "ask SuperCat support to correct the code (the Admin Console can't edit it) "
                   "and send it again."},
    "fixd.hold": {"cites": "client", "text": "release the hold in {erp}, then click Resend."},
    "fixd.locked": {"cites": "client", "text": "check {erp} for it first: if it isn't there, click Resend (Admin Console "
                    "→ Orders); if part of it is there, remove the partial order in {erp} first, then click Resend, or "
                    "{erp} answers that the order already exists."},

    # ---------------------------------------------------------------- going out: rows
    "row.no_customer_number": {
        "cites": "lead",
        "opener": "{head} isn't in {erp}: the order has no customer number, so eCat couldn't send it.",
        "more": ["This happens when a rep adds a new customer on the iPad that isn't in {erp} yet: your customers file "
                 "comes from {erp} each night, so eCat has the customer's number only once the customer is set up "
                 "there."],
        "why": "{erp} has no estimate for this order, so the office can't ship or invoice it from {erp} until it is sent.",
        "steps": ["In {erp}, find {customer??{customer}|the customer} or set it up as a customer: active, not a "
                  "sub-customer, with its Customer # filled in (20 characters or fewer, and not a number another "
                  "customer has), its name and billing address (street, city, province or state, postal code and "
                  "country), a default sales tax code (GST/HST), and, if it has an email, a valid one.",
                  "The next morning, after the daily customers file from {erp}, look for the customer in Admin "
                  "Console → Customers → Customers. If it isn't there, something in step 1 is still missing.",
                  "Admin Console → Orders → Orders, search for the order number, open it, click Edit beside Bill to, put "
                  "the Customer # in Bill to code, and click Save.",
                  "Click Resend order at the top of the order. The Export status box on the order then says whether it "
                  "went."],
        "ongoing": "{ongoing}",
        "short": "an order that isn't in {erp}", "many": "orders that aren't in {erp}"},
    "row.no_answer": {
        "cites": "lead",
        "opener": "{head} got no answer from {erp}: eCat sent it once, no answer came back in time, and nothing tries "
                  "it again on its own.",
        "why": "eCat can't tell whether {erp} has it; if it doesn't, the office won't ship or invoice it from there.",
        "steps": ["Look for the order in {erp} first, by its order number.",
                  "If it isn't there: Admin Console → Orders → Orders, search for the order number, open it, and click "
                  "Resend order at the top.",
                  "The Export status box on the order then says whether it went."],
        "short": "an order {erp} didn't answer"},
    "row.warehouse": {
        "cites": "setting",
        "opener": "{head} is in eCat but wasn't sent to {erp}: it has no Warehouse, and eCat doesn't send an order to "
                  "{erp} without one.",
        "why": "{erp} doesn't have it, so the office can't ship or invoice it from there until it's sent again.",
        "steps": ["Ask SuperCat support to set the Warehouse on this order (the Admin Console shows it on the order "
                  "but can't edit it) and to click Resend order on it.",
                  "The Export status box on the order (Admin Console → Orders → Orders) then says whether it went."],
        "again": "{setting}",
        "short": "an order that didn't reach {erp}", "many": "orders that didn't reach {erp}"},
    "row.stuck": {
        "cites": "lead",
        "opener": "{head} isn't in {erp}: {reason}.",
        "why": "{erp:cap} doesn't have it, so the office can't ship or invoice it from there until it's sent again.",
        "steps": ["{s1}", "{s2}", "{s3}", "{s4}"],
        "again": "{again}",
        "ongoing": "{ongoing}",
        "short": "an order that didn't reach {erp}", "many": "orders that didn't reach {erp}"},
    # rows whose words are a catalog's (rules/erp_replies.py: ERP replies and order states; PLUMBING, cause 1)
    "row.catalog": {
        "cites": "lead",
        "opener": "{opener}",
        "why": "{matters}",
        "yes": "{yes}",
        "steps": ["{s1}", "{s2}", "{s3}", "{s4}"],
        "short": "{short}", "many": "{many}"},
    # a backlog: orders stuck for one reason from before the window, or more than three of a kind (PLUMBING, cause 4)
    "row.rollup": {
        "cites": "reason",
        # the count is each reason's, in the table below the opener (rule 6); the opener says how much and since when
        "opener": "{money??{total:money} in {count}|{count:cap}} since {first:day} {all?isn't|aren't} in {erp}: "
                  "{reason}.",
        "more": ["{reasons}", "{listed}"],
        "why": "{matters}",
        "yes": "Yes, {all?it stays|they stay} out of {erp}; {all?it isn't|they aren't} wanted there.",
        "steps": ["{s1}", "{s2}", "{s3}", "{s4}"],
        "short": "{short}", "many": "{short}"},
    "rollup.reason": {"cites": "counts", "text": "{count}: {say}"},
    "older.count_kinds": {"cites": "counts", "text": "{orders??orders{quotes?? and quotes|}|quotes}"},
    "rollup.listed": {"cites": "counts", "text": "{noun:cap} {number}: {head}."},
    "older.count_mixed": {"cites": "counts", "text": "{orders??{orders:n:order}{quotes?? and {quotes:n:quote}|}|"
                          "{quotes:n:quote}}"},
    "rollup.office": {"cites": "reason", "text": "Until each one is in {erp}, the office can't ship or invoice it "
                      "from there."},
    "rollup.short": {"cites": "counts", "text": "orders that didn't reach {erp}"},
    "rollup.unsaved": {"cites": "counts", "text": "orders sent from an iPad but not saved in eCat"},
    "rollup.unsaved_one": {"cites": "counts", "text": "an order sent from an iPad but not saved in eCat"},
    "orders.zero_unchecked": {"cites": "support", "text": "The items on the {n:n:order} with no amount weren't read, so "
                              "whether {n?it is a sample order|they are sample orders} wasn't checked against the "
                              "products file."},
    "rollup.zero": {"cites": "counts", "text": "whether {n?an order|orders} with no amount, sent from an iPad but not "
                    "saved, {n?was|were} meant as {n?a real order|real orders}"},
    "orders.unsaved_lead": {"cites": "support", "text": "Known: {says}"},
    "row.wrong_type": {
        "cites": "erp",
        "opener": "{n} {type} orders were sent to {erp} in the last six months.",
        "why": "{erp:cap} gets them as the wrong kind of document.",
        "steps": ["Ask SuperCat support to set up how these orders go to {erp}."],
        "short": "{type} orders going to {erp} as the wrong kind of document"},
    "orders.erp_detail": {"cites": "support", "text": "{x}"},
    "orders.reply_detail": {"cites": "counts", "text": "{noun:cap} {number}: {head}."},
    "orders.reason_head": {"cites": "backlog", "text": "{reason} ({count}):"},
    "reason.reply": {"cites": "erp", "text": "{say}"},
    "orders.unsaved_no_export": {"cites": "support", "text": "Sent from an iPad but not saved in eCat, on a client whose "
                                 "iPads email each order and don't send orders to an ERP, so it goes to support: {text}"},
    "subs.portal_named_sales": {"cites": "support", "text": "The {files:list} {one?file comes|files come} in although no "
                                "active plan names the Sales Portal; the sales history file comes in too."},
    "older.after_live": {"cites": "note", "text": "These aren't from before {erp} went live: {erp} answered each one "
                         "itself, and it took {exported} orders from eCat in the last six months."},
    "older.count": {"cites": "counts", "text": "{quotes??{orders:n:order} and {quotes:n:quote}|{all} orders}"},
    # orders received from an iPad that eCat didn't save (support's tickets: the order email and the order travel
    # separately; a failed send is not retried on the next sync; a resubmit from the order screen takes the next number
    # on the iPad, GeneratesOrderNumber.swift:18-42, and ticket 15595 shows one arriving under its same number)
    "zero.bit": {"cites": "item", "text": "one{customer?? for {customer}|} on {day:day}"},

    # ---------------------------------------------------------------- drafts: a situation with no pattern yet
    # (the rulings on Builder A's stop, 6): on a draft page only, the row says "Not written yet" and names the situation;
    # the situation and the facts it would use are listed for Kylor. A page that isn't a draft fails the build instead.
    # ---------------------------------------------------------------- rows from the message catalog (LOCKED 56(a))
    "row.message": {
        "cites": "lead",
        "opener": "{say}",
        "more": ["{same}", "{m1??{m1}|}", "{m2??{m2}|}", "{m3??{m3}|}"],
        "why": "{matters}",
        "yes": "{yes}",
        "steps": ["{s1}", "{s2}"],
        "short": "{short}"},
    # a catalog row whose fixer is SuperCat (it builds the file, or the cause is eCat's own): one status, the value
    # named, no reply boxes and no steps for the client; SuperCat's to-do is in the support file
    "row.supercat": {
        "cites": "fixing",
        "opener": "{say}",
        "more": ["{same}", "{val??{val}|}"],
        "why": "{matters}",
        "short": "{short}"},
    "same.more": {"cites": "counts", "text": "The same for {n:n:more line/more lines}{named??: {others??{named:comma} "
                  "and {others:num} more|{named:list}}|}."},
    "msg.todo": {"cites": "fixing", "text": "SuperCat's to-do: {todo} ({say})"},
    "msg.history": {"cites": "support", "text": "Gone from the latest file (of {latest:day}): {say} ({n:n:line} "
                    "before, the last on {last:day})."},
    "msg.since": {"cites": "support", "text": "{say} First seen {first:day}, in {files:n:file} since."},
    "msg.handled": {"cites": "onrecord", "text": "Handled, by what tickets and emails say: {say} Known: {says}"},
    "msg.support": {"cites": "support", "text": "{say}{named?? Also: {named:comma}{others?? and {others:num} others|}.|}"
                    " ({n:n:line} like it.)"},
    "page.refused_row": {"cites": "support", "text": "A row on this file was held back by a check and is listed in the "
                         "support file with the reason."},
    "page.as_of": {"cites": "window", "text": "As of {day:day}: what the files and orders showed by the end of that "
                   "day."},
    "msg.line_at": {"cites": "fixrow", "text": "In the {file:lower} file that came in on {day:day}, it is line {line}."},
    "msg.cut": {"cites": "support", "text": "{n:n:line} that didn't come in from the latest file (of {day:day}) {n?wasn't|"
                "weren't} read: the read keeps the first {cap:num} characters of each file's messages."},
    "msg.rest_loaded": {"cites": "client", "text": "The rest of the {file:lower} file came in."},
    "script.sets": {"cites": "client", "text": "Your order item numbers are built from the options picked in "
                    "{sets:list}, so a group with no choices leaves those item numbers without that part."},
    "script.group_yes": {"cites": "client", "text": "Your order item numbers use that group: {code} is in "
                         "{sets:list}, which the item number script reads, so those item numbers miss that part."},
    "script.group_no": {"cites": "client", "text": "Your order item numbers don't use that group: {code} is in "
                        "{gsets:list}, and the item number script reads {sets:list}."},
    "script.group_unused": {"cites": "client", "text": "No product uses that group ({code}), so no item number misses "
                            "that part."},
    "script.every": {"cites": "client", "text": "Your order item numbers are built from the options picked."},
    "script.other": {"cites": "client", "text": "Your order item numbers are built by a script from the options picked."},
    # the fix follows how the file arrives (Kylor, 2026-11-20, rule 2): a file that comes on a schedule from the client's
    # system is fixed there, since the next file overwrites a fix made only in eCat; a manual file is fixed by giving
    # SuperCat the value or by correcting the file. The schedule is read from the file's own history (FEED_CADENCE).
    "fixm.client_auto": {"cites": "cadence", "text": "Make the change in {source:your}: the {file:lower} file "
                         "comes in from it {every}, so a change made only in eCat is overwritten by the next file. The "
                         "next file is checked again."},
    "fixm.client": {"cites": "cadence", "text": "The {file:lower} file is a manual import: {value??give SuperCat the "
                    "value in the answer below, or correct|correct} {where} in the {file:lower} file and upload the "
                    "file again."},
    "terms.option_code": {"cites": "terms", "text": "An option code is the short code each choice has in your options "
                          "file, such as a fabric's code; Admin Console \u2192 Products \u2192 Options shows each group "
                          "with the codes it holds."},
    "fixm.built": {"cites": "built", "text": "SuperCat builds the {file:lower} file from your spreadsheet: "
                   "{value??give SuperCat the value in the answer below, or correct|correct} it in your spreadsheet and "
                   "send it to SuperCat, which builds the file again and brings it in."},
    "fixm.support_1": {"cites": "fixrow", "text": "This is an error in eCat itself, not in your file: SuperCat "
                       "support finds what caused it and loads the file again."},
    "fixm.support_2": {"cites": "fixrow", "text": "Pick it in the answer below; the next file is checked again."},
    "fixm.folder": {"cites": "client", "text": "It shows on the iPad after the next pictures update."},
    "every.day": {"cites": "cadence", "text": "each day"},
    "every.weekday": {"cites": "cadence", "text": "each weekday"},
    "every.many": {"cites": "cadence", "text": "several times a day"},
    "every.week": {"cites": "cadence", "text": "each week"},
    "where.line": {"cites": "cadence", "text": "line {line}"},
    "where.that": {"cites": "cadence", "text": "that line"},

    # ---------------------------------------------------------------- the answer drawn under each row (Kylor,
    # 2026-11-20, rule 3): every row can be answered on the page; the forms come from the row's catalog entry. Drawn
    # only: disabled controls in no form, nothing is sent.
    "reply.head": {"cites": "reply", "text": "Your answer:"},
    # Every choice says who acts, first (Kylor's read of the 11-25a pages, note 1): "SuperCat ...", "Your team ..." or
    # "No change: ...", then what happens next. No "I'll", "me" or "for me". One kind of control per list: round
    # buttons only, a value box or an attach box sitting inside its own round button (note 4 of his go).
    "reply.value": {"cites": "reply", "text": "SuperCat corrects the {file:lower} file with this value and brings it "
                    "in again{what?? ({what})|}:"},
    "reply.self_auto": {"cites": "cadence", "text": "Your team fixes it in {source:your}; the next {file:lower} file "
                        "brings the change in and is checked again."},
    "reply.self_auto_all": {"cites": "cadence", "text": "Your team fixes the {n:num} in {source:your} (Details lists them); "
                            "the next {file:lower} file brings the changes in and is checked again."},
    "reply.self_manual": {"cites": "cadence", "text": "Your team corrects the {file:lower} file and uploads it again; "
                          "it is checked again when it comes in."},
    "reply.self_sheet": {"cites": "built", "text": "Your team corrects it in your spreadsheet and sends it to "
                         "SuperCat; SuperCat builds the {file:lower} file from it and brings it in."},
    "reply.sheet_value": {"cites": "built", "text": "SuperCat corrects it in your spreadsheet and builds the "
                          "{file:lower} file again, with this value{what?? ({what})|}:"},
    "reply.self_folder": {"cites": "reply", "text": "Your team uploads them to the FTP pictures folder, each named the "
                          "way the products file names it; they show on the iPad after the next pictures update."},
    "reply.right": {"cites": "reply", "text": "No change: {x}"},
    "reply.right_default": {"cites": "reply", "text": "No change: this is right as it is; this page stops flagging it."},
    "reply.check_in": {"cites": "reply", "text": "No change: {n?it's|they're} already in {erp}; this page stops "
                       "flagging {n?it|them}."},
    "reply.check_real": {"cites": "reply", "text": "No change: {n?it wasn't a real order|they weren't real orders}; "
                         "this page stops flagging {n?it|them}."},
    "reply.recover": {"cites": "reply", "text": "SuperCat recovers {n?it|them} from Order Recovery; {n?it then goes|they "
                      "then go} to {erp} like any new order."},
    "reply.resend": {"cites": "reply", "text": "SuperCat resends {n?it|them} to {erp}; the Export status on the order "
                     "then says whether it went."},
    "reply.self_order": {"cites": "reply", "text": "Your team makes the change and clicks Resend order on the order "
                         "in Admin Console."},
    "reply.self_orders": {"cites": "reply", "text": "Your team makes the fix on each one and clicks Resend order on "
                          "each in Admin Console."},
    "reply.order_value": {"cites": "reply", "text": "SuperCat puts this {what} on the order and resends it:"},
    "reply.not_wanted": {"cites": "reply", "text": "No change: {n?it isn't|they aren't} wanted in {erp} any more; this "
                         "page stops flagging {n?it|them}."},
    "reply.bulk_value": {"cites": "reply", "text": "SuperCat uses one value for all {n:num}:"},
    "reply.leave_off": {"cites": "oneanswer", "text": "No change: leave {n?it|them} off the iPads; this page stops "
                        "flagging {n?it|them}."},
    "reply.name_pictures_sheet": {"cites": "built", "text": "SuperCat puts {n?the name of the picture|the names of the {n:num} pictures} eCat "
                                  "already has in your products spreadsheet (Details lists {n?it|them}) and brings the "
                                  "products file in again."},
    "reply.name_pictures_self": {"cites": "another", "text": "Your team puts {n?the name of the picture|the names of the {n:num} pictures} eCat "
                                 "already has (Details lists {n?it|them}) in the picture column in {source:your}; the next "
                                 "products file brings them in."},
    "reply.name_pictures_file": {"cites": "another", "text": "Your team puts {n?the name of the picture|the names of the {n:num} pictures} eCat "
                                 "already has (Details lists {n?it|them}) in the picture column of the products file and "
                                 "uploads it again."},
    "reply.rename_upload": {"cites": "another", "text": "SuperCat renames {n?it|them} without brackets or slashes and "
                            "uploads {n?it|them} again, to these names:"},
    "reply.rename_ftp": {"cites": "another", "text": "SuperCat renames the {n:num} in the FTP pictures folder to the "
                         "names the products file gives:"},
    "reply.email_add": {"cites": "reply", "text": "SuperCat adds this address:"},
    "reply.self_emails": {"cites": "reply", "text": "Your team adds an address in Admin Console \u2192 Company Settings \u2192 "
                          "Administrative \u2192 Error email recipients."},
    "reply.self_upload": {"cites": "another", "text": "Your team uploads the {n:num} {n?picture|pictures} to the FTP "
                          "pictures folder under the {n?name|names} the products file gives; they show on the iPad "
                          "after the next pictures update."},
    "reply.self_upload_name": {"cites": "another", "text": "Your team uploads the {n:num} {n?picture|pictures} to the "
                               "FTP pictures folder and names each in the picture column {where}."},
    "reply.send_pictures": {"cites": "sendfile", "text": "Your team sends SuperCat the {n:num} {n?picture|pictures} "
                            "(picture files, or web links to them), by item code; SuperCat uploads them under the "
                            "{n?name|names} the products file gives. Attach the file:"},
    "reply.send_pictures_name": {"cites": "sendfile", "text": "Your team sends SuperCat the {n:num} {n?picture|"
                                 "pictures} (picture files, or web links to them), by item code; SuperCat uploads "
                                 "them, names each in the products file and brings it in again. Attach the file:"},
    "reply.send_pictures_auto": {"cites": "sendfile", "text": "Your team sends SuperCat the {n:num} {n?picture|"
                                 "pictures} (picture files, or web links to them), by item code; SuperCat uploads "
                                 "each named for its item code (such as \"{ex}\") and your team puts those names in "
                                 "the picture column in {source:your}. Attach the file:"},
    "reply.send_stories": {"cites": "sendfile", "text": "Your team sends SuperCat the story text, one per item code; "
                           "SuperCat adds it to the product stories file and brings it in. Attach the file:"},
    "reply.send_codes": {"cites": "sendfile", "text": "Your team sends SuperCat the option codes each group should "
                         "list; SuperCat corrects the option groups file and brings it in again. Attach the file:"},
    "reply.send_values": {"cites": "sendfile", "text": "Your team sends SuperCat the corrected {noun} ({what}); "
                          "SuperCat corrects the {file:lower} file and brings it in again. Attach the file:"},
    "reply.self_link": {"cites": "another", "text": "Your team puts a working web link to a picture of each in the "
                        "picture column in {source:your}; the next products file brings them in."},
    "reply.bulk_remove": {"cites": "reply", "text": "Your team takes these old {noun} out of the {file:lower} file "
                          "before its next upload; this page stops flagging them."},
    "reply.bulk_right": {"cites": "reply", "text": "No change for all {n:num}: {x}"},
    "reply.setting": {"cites": "setting_box", "text": "SuperCat {x}"},
    "reply.skip_quotes": {"cites": "quotes", "text": "SuperCat turns on Skip Non-Confirmed Orders, so quotes stay in "
                          "eCat and stop going to {erp}; this page stops flagging them."},
    "reply.codes": {"cites": "options", "text": "SuperCat lists these option codes in group {group??{group}|this "
                    "group}:"},
    "reply.codes_add": {"cites": "options", "text": "SuperCat adds these options to the options file, each with its "
                        "name:"},
    "reply.self_reupload": {"cites": "another", "text": "Your team saves {n?it|them} again as .jpg and uploads {n?it|them} "
                            "to the FTP pictures folder under the same {n?name|names}; {n?it shows|they show} on the iPad "
                            "after the next pictures update."},
    "reply.feed_self_stopped": {"cites": "fixrow", "text": "Your team starts the export in your own system that sends "
                                "the {file:lower} file again{source??|}; the next file is checked again."},
    "reply.feed_self_empty": {"cites": "fixrow", "text": "Your team fixes the export in your own system that makes the "
                              "{file:lower} file, so it comes with its rows{source??|}; the next file is checked again."},
    "todo.feed_empty": {"cites": "fixrow", "text": "finds why the job that makes the {file:lower} file sends it empty, "
                        "and runs it again; the next file is checked again."},
    "todo.feed_stopped": {"cites": "fixrow", "text": "finds why the job that sends the {file:lower} file stopped, and "
                          "starts it again; the next file is checked again."},
    "where.pic_system": {"cites": "built", "text": "in {source:your}; the next products file brings the names in"},
    "where.pic_built": {"cites": "built", "text": "of your products spreadsheet and sends it to SuperCat, which builds "
                        "the products file again"},
    "where.pic_upload": {"cites": "built", "text": "of the products file and uploads it again"},
    "reply.support_order": {"cites": "fixrow", "text": "SuperCat finds why {erp} turned {n?it|them} down, fixes it "
                            "on its side and resends {n?it|them}."},
    "reply.self_resend": {"cites": "reply", "text": "Your team clicks Resend order on the order in Admin Console."},
    "reply.support_fix": {"cites": "reply", "text": "SuperCat {todo}"},

    # ---------------------------------------------------------------- the failing value (round 2, rule 4): read from
    # the file the message came from (rules/ftp_files.py); quoted on the face, every record with its value in the toggle
    "val.fields": {"cites": "value", "text": "In the file: {pairs:list}."},
    "val.guess": {"cites": "value", "text": "It has no ending after the company name: is it \"{guess}\"?"},
    "val.guess_from": {"cites": "support", "text": "The proposed address \"{guess}\" adds {file_??the ending the file's "
                       "other addresses at that company use|\".com\", the usual ending; no other address in the file "
                       "is at that company}."},
    "fix.email_guess": {"cites": "value", "text": "Change customer {customer}'s buyer email to \"{guess}\", if that is "
                        "the right address."},
    "val.pair": {"cites": "value", "text": "{field} \"{value}\""},
    "val.blank": {"cites": "value", "text": "{field} blank"},
    "val.cut": {"cites": "value", "text": "The file has \"{full}\"; eCat kept \"{kept}\"."},
    "val.short": {"cites": "value", "text": "Shortened to fit: \"{short}\"."},
    "val.email": {"cites": "value", "text": "Corrected, it reads \"{fixed}\"."},
    "val.line": {"cites": "value", "text": "That line is {what}, with the quote marks in: {bad}"},
    "val.what.order": {"cites": "value", "text": "order {order}{cust?? for customer {cust}|}{day?? of {day:day}, "
                       "{year}|}"},
    "val.what.invoice": {"cites": "value", "text": "invoice {invoice}{order?? (order {order})|}{cust?? for customer "
                         "{cust}|}{day?? of {day:day}, {year}|}"},
    "val.what.tracking": {"cites": "value", "text": "the tracking for invoice {invoice}"},
    "val.what.line": {"cites": "value", "text": "line {line}"},
    "val.next": {"cites": "value", "text": "The line after line {line} in the saved file (of {day:day}) is a whole "
                 "record{whole??|: it isn't, so eCat read on from the wrong place}."},
    "val.missing": {"cites": "support", "text": "No value shown for line {line}{key?? ({key})|}: {note}."},
    "val.from": {"cites": "support", "text": "Values on this row come from the saved file {file} (line {line}{how?? "
                 "found by {how}|})."},
    "val.rec": {"cites": "value", "text": "{key} ({says})"},
    # ---------------------------------------------------------------- pictures (round 2, rules 7a and 7b): from the
    # products file, eCat's record of the pictures it took, and the FTP pictures folder (rules/picture_match.py)
    "row.quotes_waiting": {
        "cites": "quotes",
        "opener": "{n:n:quote} ({total:money}){one?? from {first:day}| from {first:day} to {last:day}} {n?isn't|aren't} "
                  "in {erp}.",
        "more": ["Your eCat is set to send quotes to {erp} as well as orders (Skip Non-Confirmed Orders is off), so it "
                 "tried to send {n?this one|these}.",
                 "Why {n?it|they} didn't go: {why_}."],
        "why": "If quotes don't belong in {erp}, nothing is lost, and turning the setting on stops eCat sending them; "
               "if they do, the office can't work from {n?this quote|these quotes} in {erp} until {n?it goes|they go}.",
        "yes": "Yes, {n?it can|they can} stay out of {erp}; {n?it stays|they stay} unflagged.",
        "steps": ["If quotes don't belong in {erp}: pick the answer below that has SuperCat turn on Skip Non-Confirmed "
                  "Orders (a SuperCat staff setting), so eCat stops sending quotes to {erp}.",
                  "If they do: make the fix the reason names, then click Resend order on {n?the quote|each one} in "
                  "Admin Console \u2192 Orders \u2192 Orders (Details lists each by number)."],
        "short": "quotes not in {erp}"},
    "quotes.reason_n": {"cites": "quotes", "text": "{n:num}: {reason}"},
    "quotes.unread": {"cites": "support", "text": "{n:n:quote} didn't reach the ERP, and whether the org sends quotes "
                      "(Skip Non-Confirmed Orders) wasn't read: not flagged."},
    "quotes.skipped": {"cites": "support", "text": "{n:n:quote} {n?is|are} in eCat only: Skip Non-Confirmed Orders is "
                       "on, so eCat never sends a quote; not flagged."},
    "row.no_error_emails": {
        "cites": "lead",
        "opener": "No one gets an email {cost:or}: who should?",
        "why": "Until someone notices on their own, the office isn't told.",
        "yes": "Yes, no one needs them; it stays unflagged.",
        "steps": ["Add an address in Admin Console \u2192 Company Settings \u2192 Administrative \u2192 Error email recipients."],
        "short": "no one gets error emails"},
    "row.empty_file": {
        "cites": "status",
        "opener": "The last {n:num} {file} files{atleast?? (since at least {since:day})| ({since:day} to {last:day})} "
                  "came in empty, their column headings and nothing under them, so nothing new has come in from them.",
        "why": "An empty file brings nothing new into eCat, so what eCat shows from the {file} file is from before "
               "these files.",
        "steps": ["{ours??SuperCat makes this file: SuperCat is checking why it comes out empty.|Check the export in your "
                  "system that makes the {file} file: it sends the column headings and nothing under them.}",
                  "The next file is checked again."],
        "short": "files that came in empty"},
    "row.stopped_file": {
        "cites": "status",
        "opener": "{file} came in {every} until {last:day} and hasn't come in since.",
        "why": "Anything newer than {last:day} from this file isn't in eCat, so reps and the office don't see it.",
        "yes": "Yes, it stopped on purpose; it stays unflagged.",
        "steps": ["Find out whether the export that sends the {file} file is still running.",
                  "The next file is checked again."],
        "short": "a file that stopped coming"},
    "row.pic_unnamed": {
        "cites": "picwhere",
        "opener": "{nocol??The products file is missing its picture column (ImageFileName), so {n:n:product} "
                  "{n?has|have} none|{n:n:product} {n?has|have} a blank picture column in the products file}: {named:comma}{more?? "
                  "and {more:num} more|}.",
        "more": ["{found??{found:num} of them already {found?has|have} a picture in eCat, named for {found?its|their} "
                 "item code (such as \"{ex}\"): the products file just doesn't name it.|}",
                 "{nowhere??{found??The other {nowhere:num}|{nowhere?It|They}} {nowhere?isn't|aren't} in {link??eCat|the FTP "
                 "pictures folder or in eCat}, by item code or by another name.|}",
                 "{hid??{hid:num} more that the products file marks {how} are left out.|}"],
        "why": "eCat finds a product's picture only by the name the products file gives it, so a rep sees these on "
               "the iPad without a picture.",
        "yes": "Yes, these are right without a picture; they stay unflagged.",
        "steps": ["{found??Put {found?the name of the picture|the names of the {found:num} pictures} eCat already has "
                  "(Details lists {found?it|them}) in the picture column (ImageFileName){fixat}.|}",
                  "{nowhere??{link??Put a working web link to a picture of each of the {nowhere:num} in the picture "
                  "column{fixat}.|For the {nowhere:num} not in the folder or in eCat: upload a picture for each to the FTP "
                  "pictures folder and name it in the picture column{found??{fixat2}|{fixat}}; or send the pictures to SuperCat, who "
                  "uploads them.}|}",
                  "They show on the iPad after the next pictures update. Admin Console \u2192 Admin Reports \u2192 Images "
                  "Missing from Server is the list of products still without their pictures."],
        "short": "products the products file names no picture for"},
    "row.pic_named": {
        "cites": "picwhere",
        "opener": "{n:n:product} {n?names|name} a picture eCat doesn't have: {named:comma}{more?? and {more:num} more|}.",
        "more": ["{renames??{renames:num} {renames?is|are} in the FTP pictures folder under another name, such as "
                 "\"{have}\" where the products file says \"{want}\": eCat doesn't match {renames?it|them}.|}",
                 "{inecat??{inecat:num} {inecat?is|are} in eCat under another name, such as \"{have2}\" where the "
                 "products file says \"{want2}\".|}",
                 "{miss??{split??{miss:num}|{miss?It|They}} {miss?isn't|aren't} in {link??eCat|the FTP pictures folder or in eCat}, by that "
                 "name or another.|}",
                 "{hid??{hid:num} more that the products file marks {how} are left out.|}"],
        "why": "A rep who opens one of them on the iPad sees it without a picture.",
        "yes": "Yes, these are right without a picture; they stay unflagged.",
        "steps": ["{renames??Rename the {renames:num} in the FTP pictures folder to the names the products file gives "
                  "(Details lists each one).|}",
                  "{inecat??Put the {inecat:num} {inecat?name|names} eCat already has in the picture column "
                  "(ImageFileName){fixat} (Details lists {inecat?it|them}).|}",
                  "{miss??{link??Open each web link the products file gives (Details lists them) and fix the ones that "
                  "don't show a picture{fixat}.|Upload the {miss:num} to the FTP pictures folder under the names the "
                  "products file gives (capitals don't matter), or send them to SuperCat, who uploads them.}|}",
                  "They show on the iPad after the next pictures update. Admin Console \u2192 Admin Reports \u2192 Images "
                  "Missing from Server is the list of products still without their pictures."],
        "short": "pictures the products file names that eCat doesn't have"},
    "fixat2.system": {"cites": "built", "text": " in {source:your}"},
    "fixat2.built": {"cites": "built", "text": " of your products spreadsheet"},
    "fixat2.upload": {"cites": "built", "text": " of the products file"},
    "fixat.system": {"cites": "built", "text": " in {source:your}: the products file comes in from it {every}, so a "
                     "change made only in eCat is overwritten by the next file"},
    "fixat.built": {"cites": "built", "text": " of your products spreadsheet, and send it to SuperCat, who builds "
                    "the products file from it"},
    "fixat.upload": {"cites": "built", "text": " of the products file, and upload the file again"},
    "row.pic_left": {
        "cites": "another",
        "opener": "{n:num} {n?picture|pictures} in the FTP pictures folder for products without a picture "
                  "{n?wasn't|weren't} used: {left:comma}{more?? and {more:num} more|}.",
        "why": "eCat didn't take {n?it|them}, so the products {n?it is|they are} for show on the iPad without a "
               "picture.",
        "yes": "Yes, {n?it can|they can} stay as {n?it is|they are}; {n?it stays|they stay} unflagged.",
        "steps": ["{empty??Upload {empty:list} again: the copy in the folder is empty.|}",
                  "{renam??Rename {renam:list} without brackets or slashes, to the name the products file gives, and "
                  "upload again.|}",
                  "{failed??Open {failed:list}, save {nf?it|them} again as .jpg and upload {nf?it|them} under the same "
                  "name.|}",
                  "{ext??Rename {ext:list} to .jpg: the folder takes only .jpg, .png, .gif and .tif.|}"],
        "short": "pictures in the FTP folder eCat didn't take"},
    "left.empty": {"cites": "another", "text": "\"{name}\" (an empty file)"},
    "left.brackets": {"cites": "another", "text": "\"{name}\" (brackets in its name)"},
    "left.failed": {"cites": "another", "text": "\"{name}\" (eCat couldn't read it)"},
    "left.extension": {"cites": "another", "text": "\"{name}\" (eCat doesn't read {ext})"},
    "fam.line": {"cites": "versions", "text": "{k?One of them is a version|{k:num} of them are versions} of "
                 "{nb?one item|{nb:num} items} (the same item code with a different ending, such as a finish), and a "
                 "version can show its item's picture: Details lists them."},
    "fam.rec": {"cites": "versions", "text": "{base}: {codes:comma}{pic?? (could use \"{pic}\")|}"},
    "rec.fam": {"cites": "versions", "text": "Versions of one item, each set able to use one picture: "
                "{items}."},
    "stories.files": {"cites": "support", "text": "The saved products file {prodf} and stories file {storyf} give {k:n:product} "
                      "without a story{same??, as the read does: Details lists every one| and the read "
                      "{n:num}: Details keeps the read's list}."},
    "short.empty": {"cites": "status", "text": "files that came in empty"},
    "short.stopped": {"cites": "status", "text": "a file that stopped coming"},
    "pic.hidden": {"cites": "another", "text": "{n:n:product} without a picture are marked {how} in the products "
                   "file: left off the page's picture rows, since reps don't see them."},
    "pic.rec": {"cites": "another", "text": "{code} \u2192 \"{name}\""},
    "pic.rename": {"cites": "another", "text": "rename \"{have}\" to \"{want}\""},
    "pic.name": {"cites": "another", "text": "name \"{have}\" in the products file"},
    "pic.again": {"cites": "another", "text": "upload \"{want}\" again"},
    "pic.named": {"cites": "another", "text": "named \"{want}\", not in eCat"},
    "stopped.came_with": {"cites": "client", "text": "Its last import, on {day:day}, also brought in the {files} {many?files|file}."},
    "pic.shared": {"cites": "another", "text": "named \"{want}\", the same name as {k:num} of these products, not in eCat"},
    "pic.only_as": {"cites": "another", "text": "named \"{want}\", only as \"{have}\" at SuperCat, which the iPad can't show"},
    "pic.nowhere": {"cites": "picwhere", "text": "no picture in the FTP pictures folder or in eCat"},
    "pic.nolink": {"cites": "picwhere", "text": "no picture link in the products file, and no picture in eCat"},
    "pic.badlink": {"cites": "another", "text": "the link \"{want}\" gives no picture"},
    "pic.again_support": {"cites": "support", "text": "{n:num} of the products name a picture eCat took under that "
                          "very name before that isn't showing now: on the page they count with the pictures to upload "
                          "again."},
    "rec.one": {"cites": "records", "text": "{items:comma}."},
    "group.fix_many": {"cites": "noadmin", "text": "List each group's option codes on its line ({lines:list})."},
    "where.lines": {"cites": "cadence", "text": "lines {lines:list}"},
    "group.same": {"cites": "counts", "text": "The same for {n:num} more {n?group|groups}: {named:comma}{others?? "
                   "and {others:num} more|}."},
    "pic.support": {"cites": "support", "text": "Pictures checked against the products file {file} ({rows:n:product}"
                    "), eCat's record of the pictures it took ({codes:num} of {without:n:product} without "
                    "a picture have one whose name starts with their item code), and the FTP pictures folder "
                    "({left:num} left there unused)."},
    "pic.unused": {"cites": "support", "text": "Left in the FTP pictures folder, not for a product without a picture: "
                   "{names:comma}."},
    "pic.not_in_file": {"cites": "support", "text": "{n:n:product} without a picture aren't in the products file "
                        "of {day:day}: {codes:comma}."},
    "group.say_one": {"cites": "noadmin", "text": "Option group {code} (line {line} of the option groups file) has no "
                      "choices listed, so it came in empty."},
    "group.say_many": {"cites": "noadmin", "text": "Option groups {codes:list}{more?? and {more:num} more|} have no "
                       "choices listed in the option groups file, so they came in empty."},
    "group.say_codes": {"cites": "noadmin", "text": "Option group {code} (line {line} of the option groups file) "
                        "lists options {codes}, which aren't in your options file, so it came in without them."},
    "group.rec": {"cites": "noadmin", "text": "line {line}: {codes}"},
    "group.script": {"cites": "support", "text": "For support, how the order item number script reads it: {x}"},
    # ---------------------------------------------------------------- every affected record, in the row's toggle (rule 5)
    "rec.all": {"cites": "records", "text": "The {n:num} {noun}: {items:comma}."},
    "rec.some": {"cites": "records", "text": "{k:num} of the {n:num} {noun}, by item code: {items:comma}."},
    "rec.short": {"cites": "support", "text": "The reads name {k:num} of the {n:num} {noun} the row counts; the row's "
                  "Details list shows those and says so."},
    # ---------------------------------------------------------------- the ERP backlog as a small table (rule 6)
    "table.head": {"cites": "backlog", "text": "| Why | Orders | What to do"},
    "table.row": {"cites": "backlog", "text": "| {reason} | {count} | {todo}"},
    # a draft's catch-all message (eCat's own words only), by kind: the situation its placeholder row names; the same
    # kind across clients is one situation on the list for Kylor (rules/import_account.py, MSG_KINDS)
}
# fmt: on

# Kylor's flagged phrases, one list (PLUMBING, cause 5): none may appear on a client page. Sources, in the private
# memory notes: wording feedback 2026-11-19 (retired, main picture, entered it from the order email), client page plain
# steps 2026-11-19 (provenance and on-record lines are support-only), reader feedback 2026-11-18 (set at setup, sent by
# hand, skipped), the client card bar 2026-11-03 (in your account), the length gate 2026-11-18 (support sections,
# what we couldn't check), and the orchestrator's read of 2026-11-19 (Not written yet, A drawing of the reply to come,
# nothing here is sent, A lead, saved read, eCat's rule names). Matched as words, capitals ignored.
BANNED = ("retired", "main picture", "Not written yet", "entered it from the order email", "from the order email",
          "A drawing of the reply to come", "nothing here is sent", "set at setup", "sent by hand", "in your account",
          "A lead", "saved read", "saved reads", "what eCat's rule names", "run record", "NOT CHECKED",
          "What we couldn't check", "For SuperCat support", "On record:", "skipped lines", "not shown by any")


# Phrases Kylor's marks rejected on a row's face (head, why, fix, choices), 2026-12-01 marks of Candidate 1; each new
# mark's note adds here, so a rejected phrase fails every client's build, written by code or by the model. Details
# (for the technical admin) may still name the folder, file and column.
FACE_BANNED = ("catalog system", "never arrived", "on credit hold there", "busy with another change", "turned it away",
               "turned the order away", "pictures folder", "under another name", "doesn't name it",
               "the product list doesn't name", "isn't saved in eCat", "so it created nothing", "catalog API",
               "default price code", "picture column", "Details lists each of the",
               # 12-02 marks gate: what the reader stuck on in the rows he rejected, and in fixed wording since then
               "your ERP", "product feed", "picture link", "never reached eCat", "What sent it isn't on record",
               # 12-02, Kylor's Candidate 2 marks: phrases he stuck on, now worded in fixed_wording.py for every client
               "names Details shows", "fixes its name itself", "fixes their names itself", "would be undone by",
               "connection drops", "choices file", "choice file", "is damaged", "the damaged one",
               "finds out what sends this file", "didn't finish uploading", "brings it back", "brings them back",
               "fixed for good",
               # 12-02, Kylor's Candidate 3 marks: the cause goes in the head; these phrases he stuck on
               "didn't go in", "don't use this file", "options list", "option lists", "as Details lists",
               "busy saving something else", "the reason is lost", "fills in its name itself",
               "fills in the names itself", "links it itself", "links them itself", "slightly different name",
               "warehouse question", "product list", "not in eCat: the next",
               # 2026-12-02 self-review: a hedge is a guess about what happens next (rule 9)
               "should work", "should go through")


def face_banned_hits(text: str) -> list[str]:
    return [b for b in FACE_BANNED if re.search(r"(?<![A-Za-z])" + re.escape(b) + r"(?![A-Za-z])", text, re.I)]


def banned_hits(text: str) -> list[str]:
    """The flagged phrases a text says (capitals ignored, whole words)."""
    return [b for b in BANNED if re.search(r"(?<![A-Za-z])" + re.escape(b) + r"(?![A-Za-z])", text, re.I)]

PHRASES = ("word.", "head.", "part.", "cond.", "box.", "sender.", "name.", "plain.", "lacks.", "reason.", "left.", "fixd.", "fix.",
           "why.", "short.", "wrong.", "fixm.", "every.", "where.", "reply.", "rec.", "table.", "group.", "fixk.", "script.", "msg.rest_", "lead.whole", "lead.pictures", "lead.since", "msg.unread.", "count.nights.", "orders.went.",
           "orders.list.", "orders.resub_known.", "emails.cost_", "setting.", "again.", "ongoing.", "older.count", "zero.bit",
           "quiet.", "val.pair", "val.blank", "val.what.", "val.rec", "fam.rec", "pic.rec")


def kind_of(pid: str) -> str:
    """'row' (a row situation with its parts), 'phrase' (a word, heading or phrase other patterns take as a slot) or
    'sentence' (a sentence situation of its own)."""
    if "text" not in PATTERNS[pid]:
        return "row"
    return "phrase" if pid.startswith(PHRASES) else "sentence"


ROW_PARTS = ("opener", "more", "why", "yes", "steps", "again", "ongoing", "short", "many")


def pattern(pid: str, facts: dict | None = None) -> dict:
    try:
        return PATTERNS[pid]
    except KeyError:
        raise NoPattern(f"no pattern for the situation {pid!r}; the facts it would use: "
                        f"{sorted((facts or {}).items())}") from None


def text(pid: str, **slots) -> str:
    """A sentence situation's words, filled."""
    p = pattern(pid, slots)
    if "text" not in p:
        raise NoPattern(f"{pid!r} is a row situation; it has no single sentence")
    return render(p["text"], slots)


def no_change(yes: str) -> str:
    """A Confirm row's yes ("Yes, these are right ...") as the first choice of its answer, who acts first: "No change:
    these are right ..." (Kylor's read of the 11-25a pages, note 1). The one place this is said: the answer builder and
    the gate both call it."""
    x = re.sub(r"^Yes, ", "", yes or "")
    x = x[:1].lower() + x[1:] if x and not x.startswith(("eCat", "SuperCat")) else x
    return render(PATTERNS["reply.right"]["text"], {"x": x})


def row_parts(pid: str, **slots) -> dict:
    """A row situation's parts, filled; a step that renders empty is left out."""
    p = pattern(pid, slots)
    out = {}
    for part in ROW_PARTS:
        if part not in p:
            continue
        v = p[part]
        if isinstance(v, list):
            out[part] = [s for s in (render(t, slots).strip() for t in v) if s]
        else:
            out[part] = render(v, slots)
    return out


# ------------------------------------------------------------------------------------------------ the readable copy

START, END = "<!-- pattern list: generated by rules/patterns.py --write; do not edit by hand -->", "<!-- end of the pattern list -->"


def section() -> str:
    """COMMUNICATION.md's "The pattern list", generated from the table: one line per situation, its words with their
    slots, and the call it rests on."""
    groups: dict = {}
    for pid, p in PATTERNS.items():
        groups.setdefault(pid.split(".")[0], []).append((pid, p))
    rows = ["## The pattern list (generated from `rules/patterns.py`; LOCKED 54)", "",
            "Every sentence on a v0.7 page is one of these, its {slots} filled with facts. A situation with no pattern "
            "fails the build and is listed for Kylor. A change to a pattern's words alone is a wording change.",
            f"{len(PATTERNS)} patterns: {sum(1 for p in PATTERNS if kind_of(p) == 'row')} row situations (opener, why it "
            f"matters, numbered steps, on record), {sum(1 for p in PATTERNS if kind_of(p) == 'sentence')} sentence "
            f"situations, and {sum(1 for p in PATTERNS if kind_of(p) == 'phrase')} words, headings and phrases that "
            "fill other patterns' slots.", ""]
    for g, items in groups.items():
        rows.append(f"**{g}**")
        for pid, p in items:
            call = CALLS[p["cites"]]
            if "text" in p:
                rows.append(f"- `{pid}`: {p['text']!s} (rests on: {call})")
            else:
                rows.append(f"- `{pid}` (rests on: {call})")
                for part in ROW_PARTS:
                    if part in p:
                        v = p[part]
                        if isinstance(v, list):
                            for i, s in enumerate(v, 1):
                                rows.append(f"  - {part} {i}: {s}")
                        else:
                            rows.append(f"  - {part}: {v}")
        rows.append("")
    return START + "\n" + "\n".join(rows).rstrip() + "\n" + END


def write_section(path: Path = COMMUNICATION) -> bool:
    doc = path.read_text(encoding="utf-8")
    new = section()
    if START in doc:
        before, rest = doc.split(START, 1)
        after = rest.split(END, 1)[1]
        out = before + new + after
    else:
        raise SystemExit("COMMUNICATION.md has no pattern list markers")
    changed = out != doc
    path.write_text(out, encoding="utf-8")
    return changed


def in_sync(path: Path = COMMUNICATION) -> bool:
    doc = path.read_text(encoding="utf-8")
    return START in doc and doc.split(START, 1)[1].split(END, 1)[0] == section()[len(START):-len(END)]


if __name__ == "__main__":
    if "--write" in sys.argv:
        print("COMMUNICATION.md pattern list", "rewritten" if write_section() else "unchanged")
    else:
        print("in sync" if in_sync() else "OUT OF SYNC: run python3 -I agents/data_ops/rules/patterns.py --write")
