"""The per-client import account (north star stage 1.0's lead output; plan/LOCKED.md items 49 to 52;
plan/tasks/IMPORT_ACCOUNT.md).

One page per client: every file coming in and everything going out, each judged against its own rhythm (automated, by
hand, set at setup, follows products; LOCKED 52(a)) and given one of five status words. The lines that need the reader
lead, as rows written so a client's admin could read them; everything else is one list in a fixed order; what is for
support and what we couldn't check close the page. Built in two stages so the repo can test it without a client's data:

1. collect(): the private saved reads (raw/live_<date>/rerun/<read>_<org id>.json) -> the account's inputs, a plain JSON
   dict of counts, dates, log messages and order rows. Only this stage reads the private format. scrub() turns item
   numbers, customer names and numbers, order numbers and rep names into stable tokens, for the frozen copies in
   evals/fixtures/import_account/ (no client name or real code in the repo).
2. build(): inputs + the client context record (its data_in and data_out lines are the file list; its known lines say
   what tickets and calls already explain) -> the account: a headline, a line per file, rows, folded details, the
   support section and what we couldn't check. Every
   number, date and code on the page is a typed fact (rules/facts.py) and every sentence passes the claim check
   (rules/claim_check.py, the eight typed rules, quantifiers enforced) and the plain-words gate (rules/plain_words.py,
   reader "note": the page is for Kylor and support). A sentence that fails is an error here, never a thinner page.

    python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11            # the six, private pages (the rebuild)
    python3 -I agents/data_ops/rules/import_account.py --as-of 2026-11-11 --freeze  # refresh the scrubbed copies

It reads saved files only; it opens no database connection. It builds no new check: the lines present what the import
log, the saved count reads and the order reads already hold (task note section 3).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claim_check  # noqa: E402
import context_record  # noqa: E402
import patterns as P  # noqa: E402
import plain_words  # noqa: E402
from claim_check import Card, Claim, Part  # noqa: E402
from facts import Registry  # noqa: E402

VERSION = "0.7"
CHECK_ID = "IMPORT-ACCOUNT"
DATA_OPS = HERE.parent
FIXTURES = DATA_OPS / "evals" / "fixtures" / "import_account"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RUNS = PRIVATE.parent / "runs"
REPORTS = PRIVATE.parent / "reports"
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76,  # live codes; the key to names is private
        # Kylor's eight (2026-11-19; plan/tasks/IMPORT_ACCOUNT.md, "The eight new clients, as drafts"): their saved
        # reads are one folder, raw/live_2026-11-19/eight/, base reads and the import account's reads together
        "L7": 120, "L8": 164, "L9": 121, "L10": 171, "L11": 149, "L12": 152, "L13": 165, "L14": 166}
EIGHT_DIR = "eight"  # the folder name that marks the eight's one-folder layout
SIX = ("L1", "L2", "L3", "L4", "L5", "L6")  # the default run: the eight are drafts, built by --codes and --raw
PERIOD_DAYS = 30

# The fixed status words (LOCKED 52(b), replacing the Stop 1 set; "Live" replaces "Set at setup" on a v0.7 page,
# LOCKED 53(a)). "Can't see" is never a status: a file that came in is judged by what came in, and what couldn't be read
# goes to the page's "What we couldn't check" section.
STATUS = ("Up to date", "Needs attention", "Confirm", "Set at setup", "Not set up", "Live")
OLD_STATUS = ("Flowing", "Needs a look", "Missed", "Expected", "Not sent", "Can't see", "Set up")  # never a status now
# A file's rhythm (LOCKED 52(a)), from its data_in line's "rhythm" in the client context record.
RHYTHMS = ("automated", "by_hand", "set_at_setup", "follows_products")
EVERY = ("day", "twice_a_day", "week", "month", "hour")
# v0.7 (Kylor's read of 2026-11-18; plan/tasks/IMPORT_ACCOUNT.md, "v0.7" and "Next round"; LOCKED 53): all six pages.
# Kylor's eight (2026-11-19) are drafts (plan/tasks/IMPORT_ACCOUNT.md, "The eight new clients, as drafts"): each page
# and its support section print "Draft, facts not checked" at the top; a situation with no pattern prints the
# placeholder "Not written yet: <situation>" and is listed for Kylor (the rulings on Builder A's stop, 6). A page that
# isn't a draft still fails the build on a situation with no pattern (LOCKED 54(b)).
DRAFTS = ("L7", "L8", "L9", "L10", "L11", "L12", "L13", "L14")
DRAFT_MARK = "Draft, facts not checked"  # printed at the top of a draft's page and its support section
EIGHT_AS_OF = "2026-11-19"
V07_PAGES = SIX + DRAFTS

# ------------------------------------------------------------------------------------------------ the wording table
# The one wording table (plan/PROCESS_REVIEW_PLAN.md §14 B): every status word, rhythm label, sender label, section
# heading and row opener on a v0.7 page comes from here, one line each, each citing the line of COMMUNICATION.md's
# "Kylor's wording calls" it rests on (rules/test_import_account.py checks each cite is in that section). A change to
# this table alone is a wording change: rebuild, the claim check, the banned-words gate and the import account test.
WORDING = {  # the old wording table's keys -> their patterns (rules/patterns.py holds the words; LOCKED 54(a))
    "attention": "word.attention", "confirm": "word.confirm", "ok": "word.ok", "unset": "word.unset", "live": "word.live",
    "manual": "rhythm.manual", "last": "rhythm.last", "loaded": "rhythm.live", "waits": "waits.on",
    "nightly": "rhythm.nightly", "sender_manual": "sender.manual", "lead": "head.lead", "rest": "head.rest",
    "support": "head.support", "unchecked": "head.unchecked", "steps": "head.steps", "none": "record.none",
    "no": "box.no", "notes": "box.notes", "extras": "extras.inventory",
}


def W(key: str, **kw) -> str:
    """A heading or word of the pattern table, filled in."""
    return P.text(WORDING.get(key, key), **kw)


LAST_EXPECTED = 7  # an automated file needs attention when more than one of its last seven expected updates was missed
# Files keep a fixed order by kind, never by status (LOCKED 52(c)).
ORDER_IN = ["Products", "Taxonomies", "Product Stories", "Images", "Product Image Downloads",
            "pricing file (org setting)", "Options", "Option Groups", "Matrix Options", "Option Images", "Inventory",
            "Customers", "Sales Data", "Portal Orders", "Portal Invoices"]

# The import log's label -> the file's name on the page (COMMUNICATION.md: the file by what's in it).
FILE_NAMES = {"Customers": "Customers", "Inventory": "Inventory", "Products": "Products", "Images": "Pictures",
              "Product Stories": "Product stories", "Portal Invoices": "Sales Portal invoices",
              "Portal Orders": "Sales Portal orders", "Sales Data": "Sales history", "Taxonomies": "Categories",
              "Options": "Options", "Option Groups": "Option groups", "Matrix Options": "Matrix options",
              "Option Images": "Option pictures", "pricing file (org setting)": "Price list",
              "Product Image Downloads": "Picture sync"}
COUNTED_BY = {"Customers": "customers", "Inventory": "stock", "Products": "products", "Images": "pictures"}
WATCHED = ("nightly", "daily")
ON_TIME_MINUTES = 90  # a load within this of the record's usual time is the scheduled one (the clocks moved Nov 1)


# ------------------------------------------------------------------------------------------------ messages
# What each import-log message means, in plain words. Every message the log can write for these files is matched here
# or falls to OTHER, which quotes the log's own words. quiet: the reason a message never raises a row (LOCKED 44,
# 47(c)); it stays in the folded details. whole: the message refuses the whole file (server code: IMPORT_BEHAVIOR.md).
MESSAGES = [
    # key, feeds (None = any), regex, quiet reason or None, whole file
    ("not_a_product", ("Inventory",), r"Product not found, record ignored", "outside", False),
    ("story_not_a_product", ("Product Stories",), r"Product not found, record ignored", "harmless", False),
    ("listed_twice", ("Inventory",), r"Duplicate Line", None, False),
    ("wrong_columns", None, r"Number of fields different than header", None, False),
    ("empty_file", None, r"No import rows found", None, True),
    ("columns_missing", None, r"Column \w+ is missing and is required|BaseItemCode field is missing", None, True),
    ("null_field", None, r"Field name null is unknown", "harmless", False),
    ("ended_early", None, r"Error running cleancsv", "harmless", False),
    ("unknown_column", None, r"Field name \S+ is unknown", "harmless", False),
    ("code_taken", ("Customers",), r"Code has already been taken", None, False),
    ("name_too_long", ("Customers",), r"last name is too long", None, False),
    ("email_invalid", ("Customers",), r"email is invalid", None, False),
    ("state_blank", ("Customers",), r"Billing state can.?.?t be blank", None, False),
    ("sale_not_a_product", ("Sales Data",), r"does not match an active product", "sales", False),
    ("sale_customer_unknown", ("Sales Data",), r"BillToCode \(.*\) is invalid", "sales", False),
    ("portal_complete", ("Portal Orders",), r"Column complete is required", "warning_only", False),
    ("sale_more", ("Sales Data",), r"more rows with invalid products", "sales", False),
    ("header_blank", None, r"Header field \d+ is blank", None, False),
    ("no_item_number", None, r"Missing item number", None, False),
    ("related_missing", ("Products",), r"Related item: .* not found", None, False),
    ("no_category", ("Products",), r"Category code is missing", None, False),
    ("picture_name", ("Products",), r"ImageFileName:.*is not valid", None, False),
    ("second_file_item", ("Products",), r"Item not found: \S+", None, False),
    ("custom_field_missing", ("Products",), r"Custom field '.+' is missing", None, False),
    # a picture that comes in but isn't in the sRGB colour space: eCat warns the colours may show wrong on the iPad. No
    # plain words yet: on a draft it is a placeholder row and goes on the list for Kylor (the eight, L12)
    ("not_srgb", ("Images",), r"is not in the sRGB colorspace", None, False),
]
NO_PLAIN_YET = {"not_srgb": "confirm"}  # message kinds with no pattern yet, and the row kind their placeholder takes

# The catch-all ("other": a message we only have eCat's own words for) on a draft page: a situation with no pattern
# (LOCKED 54(b); Kylor's call that a row's face never says what we can't see), so a placeholder row (the rulings on
# Builder A's stop, 6). Each message is sorted into a kind here, and the same kind across clients is one situation on
# the list for Kylor; a message that fits none is "message" (eCat's words, kept in the facts). Pages that aren't drafts
# are unchanged (LOCKED 55).
MSG_KINDS = [
    ("msg_price_blank", r"Default price code can.?t be blank"),
    ("msg_price_unknown", r"Default price code .* must be a valid price level code"),
    ("msg_postcode_blank", r"Billing post code can.?t be blank"),
    ("msg_address_long", r"Billing address\d* is too long"),
    ("msg_cut_short", r"truncated to \d+ characters"),
    ("msg_bad_date", r"date format|Invalid next scheduled receipt date"),
    ("msg_quote_mark", r"quoted field|Illegal quoting"),
    ("msg_too_many", r"Too many errors"),
    ("msg_code_is_item", r"scan group codes are already used as an item number"),
    ("msg_listed_twice", r"listed more than once"),
    ("msg_no_options", r"^options is required"),
    ("msg_option_unknown", r"Invalid option codes"),
]


def msg_kind(text: str) -> str:
    return next((k for k, rx in MSG_KINDS if re.search(rx, text)), "message")


def classify(feed: str, text: str) -> tuple[str, str | None, bool]:
    for key, feeds, rx, quiet, whole in MESSAGES:
        if (feeds is None or feed in feeds) and re.search(rx, text):
            return key, quiet, whole
    return "other", None, False


def item_in(key: str, text: str) -> str | None:
    """The item number, customer number or column a message names (None when it names none)."""
    pats = {"not_a_product": r"BaseItemCode=(.+?)\s*$", "story_not_a_product": r"BaseItemCode=(.+?)\s*$",
            "code_taken": r"Customer # = (\S+)", "name_too_long": r"Customer # = (\S+)",
            "email_invalid": r"Customer # = (\S+)", "state_blank": r"Customer # = (\S+)",
            "related_missing": r"Related item: '+([^']+)'+ not found, BaseItemCode=(\S+)",
            "second_file_item": r"Item not found: (\S+)", "columns_missing": r"Column (\w+) is missing|(\w+) field is missing",
            "unknown_column": r"Field name (\S+) is unknown", "no_category": r"BaseItemCode: (\S+):",
            "sale_not_a_product": r"Base item code (.+?) does not match", "sale_customer_unknown": r"BillToCode \((.+?)\)",
            "custom_field_missing": r"Custom field '(.+)' is missing"}
    m = re.search(pats[key], text) if key in pats else None
    if not m:
        return None
    def clean(x: str) -> str:  # the log's YAML can leave a quote, or a wrapped " ( 21304 )", on a code: the same item
        return re.sub(r"\s*\(\s*\d+\s*\)$", "", x.strip("'\""))

    if key == "columns_missing":  # "Column x is missing" or "BaseItemCode field is missing": both name a column
        return clean(m.group(1) or m.group(2))
    return clean(m.group(1)) if key != "related_missing" else f"{clean(m.group(2))}>{clean(m.group(1))}"


def parse_block(text: str) -> list[dict]:
    """The messages in one import-log block (the log's YAML: '- - - :kind' then the quoted text, which may wrap)."""
    out = []
    for kind, q, body, bare in re.findall(r":(fatal|error|warning)\n\s+- (?:(['\"])(.*?)\2|([^'\"\n][^\n]*))"
                                         r"(?=\n\s*- - |\s*$)", text, re.S):
        msg = re.sub(r"\s+", " ", (body or bare).replace("''", "'")).strip()
        msg = re.sub(r"^Line \d+: ", "", msg)
        out.append({"kind": kind, "text": msg})
    return out


# ------------------------------------------------------------------------------------------------ stage 1: collect

def _read(raw: Path, name: str, org: int):
    p = raw / f"{name}_{org}.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))["rows"], "ok"
    nc = raw / f"NOT_CHECKED_{name}_{org}.txt"
    if nc.is_file():
        return None, "failed: " + nc.read_text(encoding="utf-8").strip().splitlines()[0][:200]
    return None, "not read"


CENSUS = ("every_load_2026-11-10", "results", "01-17_settings_census_int_inbound.json")
CENSUS_KEY = "census_2026-05-10_to_2026-11-10"


def _census(raw: Path, code: str):
    """Each file's first and last update and how many, over the six months to November 10 (the saved step 4 census
    read, counts only): the load history behind a file's rhythm when the import messages read starts later."""
    p = raw.parent.parent.joinpath(*CENSUS)
    if not p.is_file() or raw.name == EIGHT_DIR:  # the eight weren't in the six-month census; their 90-day log is the history
        return None, "not read"
    rows = json.loads(p.read_text(encoding="utf-8"))[CENSUS_KEY].get(code) or []
    return ({r[0]: {"updates": r[1], "days": r[2], "first": r[3].replace("T", " "), "last": r[4].replace("T", " ")}
             for r in rows}, "ok")


def _follows(batch: Path, org: int):
    """The follows-products read (Kylor's yes, 2026-11-17): how many products that may be new since each file's last
    update lack a story, a main picture, a stock row or a price, and the first of them. The days are read back from the
    SQL that ran, so the page says the day the read used."""
    p = batch / f"follows_products_{org}.json"
    if not p.is_file():
        nc = batch / f"NOT_CHECKED_follows_products_{org}.txt"
        return None, ("failed: " + nc.read_text(encoding="utf-8").strip().splitlines()[0][:200] if nc.is_file() else "not read")
    d = json.loads(p.read_text(encoding="utf-8"))
    days = {w: day for day, w in re.findall(r"< '(\d{4}-\d\d-\d\d)' THEN a\.id END\) AS m_(\w+)", d["sql"])}
    to = re.search(r"last_modified_at < '(\d{4}-\d\d-\d\d)'\s+LIMIT 50000", d["sql"])
    first = d["rows"][0]
    rows = [{"item": r["item_number"], "name": (r.get("name") or "").strip(),
             "lacks": [w for w in ("story", "picture", "stock", "price") if r.get(f"{w}_gap")]}
            for r in d["rows"] if r.get("item_number")]
    return {"read_on": d["as_of"], "days": days, "to": to.group(1) if to else None, "active": first["active_products"],
            "gaps": {w: first[f"{w}_gaps"] for w in ("story", "picture", "stock", "price")}, "rows": rows}, "ok"


def _order_fields(batch: Path, org: int):
    """The order custom fields read (Kylor's yes, 2026-11-17): each field's key, label and whether it is required, and each user
    group with its users, how many logged in on an iPad since the period began, and the fields assigned to it."""
    rows, state = _read(batch, "order_fields", org)
    if rows is None:
        return None, state
    key = {r["id"]: r["a"] for r in rows if r["kind"] == "field"}
    has = defaultdict(list)
    for r in rows:
        if r["kind"] == "assigned":
            has[int(r["a"])].append(key[r["id"]])
    return {"fields": [{"key": r["a"], "label": r["b"], "required": r["c"] == "true"} for r in rows if r["kind"] == "field"],
            "groups": [{"name": r["a"], "users": int(r["c"]), "ipad_users": int(r["d"]), "fields": sorted(has[r["id"]])}
                       for r in rows if r["kind"] == "group"]}, state


V07_DAY = "2026-11-18"
PX1_FILES_CAP = 40000  # the picture read's LIMIT (rules/rerun_reads.py)


def _v07_reads(raw: Path, org: int, status: dict) -> dict:
    """The reads Kylor allowed on 2026-11-18, where they were run for this client: its subscriptions (plan names and
    states only), and the day its HelpScout tickets and HubSpot activity were read. The ticket and email text itself
    stays private; what it showed is in the client context record as sourced known lines."""
    d = raw if raw.name == EIGHT_DIR else raw.parent.parent / f"live_{V07_DAY}" / "import_account"
    rows, status["subscriptions"] = _read(d, "subscriptions", org)
    out = {}
    if rows is not None:
        out["subscriptions"] = [{"plan": r["plan"].strip(), "status": r["status"], "from": r["start_date"],
                                 "to": r.get("end_date")} for r in rows]
    if (d / f"helpscout_tickets_{org}.json").is_file() and (d / f"hubspot_activity_{org}.json").is_file():
        out["context_read_on"] = json.loads((d / f"helpscout_tickets_{org}.json").read_text(encoding="utf-8")).get(
            "as_of", V07_DAY) if raw.name == EIGHT_DIR else V07_DAY
    return out


def collect(raw: Path, code: str, as_of: str) -> dict:
    """The account's inputs for one client from the saved reads. No network, no database."""
    org = ORGS[code]
    reads, status = {}, {}
    for name in ("ledger_counts", "ledger_text", "cr1_count", "inv", "px1_context", "px1_files", "a1_orders", "a1_waiting",
                 "a1_failed", "ot6_sent", "recipients", "l4_held"):
        reads[name], status[name] = _read(raw, name, org)
    texts = {}
    for r in reads["ledger_text"] or []:
        texts[(r["event_id"], r["block_no"])] = parse_block(r.get("block_text") or "")
    text_from = min((r["loaded_at"] for r in reads["ledger_text"] or []), default=None)
    loads, table, index = [], [], {}
    for r in reads["ledger_counts"] or []:
        msgs = texts.get((r["event_id"], r["block_no"]))
        refs = None
        if msgs is not None:
            refs = []
            for m in msgs:
                k = (m["kind"], m["text"])
                if k not in index:
                    index[k] = len(table)
                    table.append([m["kind"], m["text"]])
                refs.append(index[k])
        loads.append({"at": r["loaded_at"][:19], "feed": r["feed"], "fatal": r["fatal"], "lines": r["refused_lines"],
                      "warnings": r["warnings"], "msgs": refs})
        # how many different items this update's "not a product" lines name, counted here on the real item numbers:
        # the scrubbed copies' tokens can collide, so the count can't be redone from them
        outside = {item_in("not_a_product", m["text"]) for m in msgs or []
                   if classify(r["feed"], m["text"])[0] == "not_a_product"}
        if outside:
            loads[-1]["outside_items"] = len(outside)
    for r in reads["a1_waiting"] or []:  # the number of parts in the order number: eCat's resubmission rule counts them
        r["order_parts"] = len((r.get("order_number") or "").replace("-S", "").split("-"))
    ctx = reads["px1_context"] or []
    products = [r for r in ctx if r["kind"] == "prod"]
    ordered = set()
    for r in ctx:
        if r["kind"] == "ordered" and r["v"]:
            ordered |= set(r["v"].split("\n"))
    batch = raw if raw.name == EIGHT_DIR else raw.parent / "import_account"  # Kylor's yes, 2026-11-13: names and unsaved orders
    names = {}
    nrows, status["product_names"] = _read(batch, "product_names", org)
    for r in nrows or []:
        names[r["item_number"]] = {"name": (r.get("long_description") or r.get("short_description") or "").strip(),
                                   "retired": bool(r.get("deleted"))}
    unsaved, status["unsaved_orders"] = _read(batch, "unsaved_orders", org)
    for o in unsaved or []:  # a resubmission from the iPad carries one more part (-1): counted on the real number
        o["order_parts"] = len(str(o.get("number") or "").split("-"))
    follows, status["follows_products"] = _follows(batch, org)
    fields, status["order_fields"] = _order_fields(batch, org)
    if fields:  # the read's window: a user who logged in on an iPad since the page's first day
        fields["since"] = str(_d(as_of) - timedelta(days=PERIOD_DAYS))
    inv = (reads["inv"] or [None])[0]
    settings = (reads["recipients"] or [None])[0]
    older, status["census"] = _census(raw, code)
    changed = [r["t"] for r in reads["px1_files"] or [] if r["kind"] == "prod" and r.get("t")]
    notes = {}
    if raw.name == EIGHT_DIR:  # how the eight's reads were made, where it matters to a number (Builder A's notes)
        for rd in ("ledger_counts", "ledger_text", "a1_failed"):
            p = raw / f"{rd}_{org}.json"
            if p.is_file() and json.loads(p.read_text(encoding="utf-8")).get("windows"):
                notes[rd] = ("read in windows: the first came back at its cap; the days it hadn't reached were read "
                             "again with their own cap; nothing cut")
        if len(reads["px1_files"] or []) >= PX1_FILES_CAP:  # the products part may be cut: no earliest change
            notes["px1_files"] = ("came back at its LIMIT of 40,000 rows: the products part may be cut, so "
                                  "products_changed_from is left out")
            changed = []
        p = raw / f"ot6_sent_{org}.json"
        if p.is_file() and "note" in json.loads(p.read_text(encoding="utf-8")):
            notes["ot6_sent"] = "the first try timed out at 30 seconds; the one retry ran"
    reads["px1_files"] = None  # only the one date is kept
    return {
        "code": code, "as_of": as_of, "version": VERSION,
        **({"reads_on": as_of} if raw.name == EIGHT_DIR else {}),
        "reads": status, "text_from": text_from[:10] if text_from else None,
        "messages": table, "loads": loads, "older": older, **({"read_notes": notes} if notes else {}),
        # the earliest "last changed" among the products (the picture read of the as-of day): when it is later than a
        # file's last update, every product changed since, and "added or changed since" says nothing (round 2, 11)
        "products_changed_from": min(changed)[:19] if changed else None,
        "customers_now": (reads["cr1_count"] or [{}])[0].get("customers_now"),
        "products": sorted(r["item"] for r in products) if reads["px1_context"] else None,
        "no_main_picture": sorted(r["item"] for r in products if r["t"] != "true") if reads["px1_context"] else None,
        "ordered_last_year": sorted(ordered) if reads["px1_context"] else None,
        "with_stock_row": inv["active_products_with_stock_row"] if inv else None,
        "item_names": names if status["product_names"] == "ok" else None,
        "unsaved": unsaved, "follows": follows, "order_fields": fields,
        **_v07_reads(raw, org, status),
        "settings": settings,
        "orders": {"by_type": reads["a1_orders"], "waiting": reads["a1_waiting"], "failed": reads["a1_failed"],
                   "sent_stored": (reads["ot6_sent"] or [None])[0], "held": (reads["l4_held"] or [None])[0]},
    }


# Which products a plan gives (the task note's "Next round", item 2). Server code settles only this much: a plan is a
# name, a description and prices, and nothing ties a plan to a product (supercat_server d7ba05930,
# app/models/subscription_plan.rb:4-35; app/models/subscription.rb:36-43). So the table goes by the plan's own name: a
# plan named for a product gives that product; an add-on gives none; a plan named by tier (T1 to T3, "Commerce
# Professional", "Essentials") doesn't say which products it holds, so for those the answer is "can't tell" and every
# file keeps its line.
PLAN_PRODUCTS = [  # (regex on the plan's name, products it names; None: named by tier, products not said)
    (r"^eCat Online - Portal\b", ("portal",)),
    (r"^eCat Online\b", ("online",)),
    (r"^eCat \(?iPad\)?", ("ipad",)),
    (r"^Additional Users\b|FlipBook|Managed Integration Hosting", ()),
    (r"^T\d\b|Commerce Professional|Essentials|Enterprise", None),
]
PRODUCT_OF = {"Portal Orders": "portal", "Portal Invoices": "portal", "portal history": "portal"}


def has_product(subs, product: str):
    """True when an active plan names the product; False when every active plan names its products (or is an add-on)
    and none is this one; None when it can't be told (no plan on record, or a plan named by tier)."""
    active = [s_["plan"].strip() for s_ in subs or [] if s_["status"] == "active"]
    if not active:
        return None
    named = set()
    for plan in active:
        hit = next((prods for rx, prods in PLAN_PRODUCTS if re.search(rx, plan)), None)
        if hit is None:  # a plan named by tier, or a name the table doesn't know: can't tell
            return None
        named |= set(hit)
    return product in named


def file_last(inputs: dict, feed: str) -> str | None:
    """A file's latest update in what we hold: the import history read, else the six-month census."""
    ats = [ld["at"] for ld in inputs["loads"] if ld["feed"] == feed]
    old = ((inputs.get("older") or {}).get(feed) or {}).get("last")
    return max(ats + ([old] if old else []), default=None)


# What each follows-products file brings to a product (LOCKED 52(a)); the read's four days are these files' last
# updates, and the period's first day where the client has no such file.
BRINGS = {"Product Stories": "story", "Images": "picture", "Inventory": "stock", "pricing file (org setting)": "price"}


def follow_days(inputs: dict, rec: dict | None = None) -> dict:
    """{story, picture, stock, price}: the UTC day of the last update of the file that brings it, when that file follows
    products or was set at setup (the context record's rhythm line; its "last" when the import history can't show the
    file, as with a price list uploaded as a setting); otherwise the day the period began."""
    start = str(_d(inputs["as_of"]) - timedelta(days=PERIOD_DAYS))
    rec = rec or load_record(inputs["code"])
    rhythms = {ln["field"]: ln["value"].get("rhythm") or {} for ln in _ctx_lines(rec, "data_in")}
    out = {}
    for feed, what in BRINGS.items():
        r = rhythms.get(feed) or {}
        last = r.get("last") or file_last(inputs, feed)
        out[what] = last[:10] if last and r.get("kind") in ("follows_products", "set_at_setup") else start
    return out


def follow_files(rec: dict) -> list[str]:
    """What this client's follows-products and set-at-setup files bring: the kinds the read lists products for."""
    return [what for feed, what in BRINGS.items() for ln in _ctx_lines(rec, "data_in")
            if ln["field"] == feed and (ln["value"].get("rhythm") or {}).get("kind") in ("follows_products", "set_at_setup")]


# ------------------------------------------------------------------------------------------------ scrub

def _token(prefix: str, value: str, salt: str) -> str:
    return f"{prefix}{int(hashlib.sha256((salt + value).encode()).hexdigest()[:6], 16) % 9000 + 1000}"


GENERIC_EXPORTERS = ("Pull", "QuickBooks", "NetSuite", "EXPORTER")


def _exporter_names(d: dict) -> set[str]:
    """The names of the client's custom order exporter, as the reads carry them (an order type row's export type, the
    org setting's): a custom exporter's name can name its maker, so it never reaches the repo."""
    rows = (d.get("orders") or {}).get("by_type") or []
    return {str(r["export_type"]) for r in rows + [d.get("settings") or {}]
            if r.get("export_type") and str(r["export_type"]) not in GENERIC_EXPORTERS}


def scrub(inputs: dict, erp_code: str | None = None) -> dict:
    """The inputs with every item number, customer number and name, order number, rep and email made a token (the
    same value always gets the same token), for the repo's frozen copies. Only string values change, and only at
    token boundaries, so counts and dates stay as read.

    Since the eight (the rulings on Builder A's stop, 8; it was a private script before): in the import messages a
    value in single quotes, a BaseItemCode value, a list of option codes and a customer number after "Customer # ="
    become tokens too (a value can be a company name or another org's code); and a custom order exporter's name, read
    from the inputs themselves, becomes the client context record's code for it (erp_code, e.g. "X3"), with any web
    address that carries it written as "the ERP's address". Nothing here names an exporter. The six's frozen copies
    predate these steps and are closed (LOCKED 55(d)): re-frozen under them, L5's page would change, so the six keep
    the scrub they were frozen with (rules/test_import_account.py checks both)."""
    salt = inputs["code"]
    exporters = _exporter_names(inputs)
    d = json.loads(json.dumps(inputs))
    items = set(d.get("products") or []) | set(d.get("no_main_picture") or []) | set(d.get("ordered_last_year") or [])
    feed_of = {}
    for ld in d["loads"]:
        for i in ld["msgs"] or []:
            feed_of.setdefault(i, ld["feed"])
    for i, (_kind, text) in enumerate(d.get("messages") or []):
        key, _q, _w = classify(feed_of.get(i, ""), text)
        it = item_in(key, text)
        if it and key not in ("columns_missing", "unknown_column"):
            items |= set(it.split(">"))
    items |= set(d.get("item_names") or {})
    names = set()
    for row in (d["orders"]["waiting"] or []) + (d["orders"]["failed"] or []):
        for k in ("bill_to_company_name", "customer_num", "rep_first_name", "rep_last_name", "order_number"):
            if row.get(k):
                names.add(str(row[k]))
    for o in d.get("unsaved") or []:
        for k in ("number", "customer", "customer_num", "rep_first", "rep_last"):
            if o.get(k) and o.get(k).strip() and "test" not in o[k].lower():
                names.add(o[k].strip())
    for r in (d.get("follows") or {}).get("rows") or []:
        items.add(r["item"])
        r["name"] = "Product " + r["item"] if r.get("name") else ""
    for g in (d.get("order_fields") or {}).get("groups") or []:  # a user group's name can name a person or a place
        names.add(g["name"])
    for k, v in (d.get("item_names") or {}).items():  # a product's own words can carry a brand: tokens only
        v["name"] = f"Product {k}" if v.get("name") else ""
    mapping = {v: _token("ITEM-", v, salt) for v in items if v}
    mapping.update({v: _token("NAME-", v, salt) for v in names if v})
    keys = sorted((k for k in mapping if len(k) >= 2), key=len, reverse=True)
    rx = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(k) for k in keys) + r")(?![A-Za-z0-9])") if keys else None

    def fix(s: str) -> str:
        s = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "EMAIL", s)
        s = re.sub(r"(Customer #? ?=? ?|Customer |for |BillToCode \()([A-Z0-9][A-Za-z0-9-]{1,})", r"\1CODE", s) \
            if rx is None else s
        return rx.sub(lambda m: mapping[m.group(1)], s) if rx else s

    def walk(x):
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        return fix(x) if isinstance(x, str) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}[ T]?[\d:.]*", x) else x

    d = walk(d)
    if inputs["code"] in SIX:
        exporters = set()

    def tok(v: str) -> str:
        return v if re.fullmatch(r"(ITEM|NAME|CODE)-\d+|EMAIL|CODE", v) else _token("ITEM-" if re.search(r"\d", v) else "CODE-", v, salt)

    def fix_msg(t: str) -> str:
        # a value in single quotes; an apostrophe inside a word (can't) is not a quote
        t = re.sub(r"(?<![A-Za-z])'([^']{1,80})'(?![A-Za-z])", lambda m: "'" + tok(m.group(1)) + "'", t)
        t = re.sub(r"(BaseItemCode[=:] ?)([^\s,:]+)", lambda m: m.group(1) + tok(m.group(2)), t)
        t = re.sub(r"(Invalid option codes?: )(.+)$", lambda m: m.group(1) + ", ".join(tok(x.strip()) for x in
                                                                                     m.group(2).split(",")), t)
        return re.sub(r"(Customer # ?= ?)([^\s,:'\"]+)", lambda m: m.group(1) + tok(m.group(2)), t)

    if inputs["code"] not in SIX:
        d["messages"] = [[k, fix_msg(t)] for k, t in d.get("messages") or []]
        for row in (d["orders"].get("waiting") or []) + (d["orders"].get("failed") or []):
            if row.get("export_errors"):
                row["export_errors"] = fix_msg(row["export_errors"])
    if exporters:  # the exporter's name, wherever the reads carry it, becomes the record's code for it
        out = json.dumps(d, ensure_ascii=False)
        for name in sorted(exporters, key=len, reverse=True):
            out = re.sub(r"(?i)https?://[^\s\"\\]*" + re.escape(name) + r"[^\s\"\\]*", "the ERP's address", out)
            out = re.sub(r"(?i)" + re.escape(name), erp_code or "EXPORTER", out)
        d = json.loads(out)
    for r in (d.get("follows") or {}).get("rows") or []:  # "Product <item>" follows the item's token
        if r.get("name"):
            r["name"] = "Product " + r["item"]
    if d.get("item_names"):  # dict keys aren't walked: map them too
        d["item_names"] = {fix(k): v for k, v in d["item_names"].items()}
    for row in (d["orders"]["waiting"] or []) + (d["orders"]["failed"] or []):  # codes inside an ERP's answer
        if row.get("export_errors"):
            row["export_errors"] = re.sub(r"((?i:customer)(?: number| #)?\s*[:=]?\s*|for )([A-Z0-9][A-Za-z0-9-]{1,})(?![A-Za-z])",
                                          lambda m: m.group(1) + (m.group(2) if m.group(2).startswith(("ITEM-", "NAME-"))
                                                                  else "CODE"), row["export_errors"])
    for row in (d["orders"]["by_type"] or []) + [d.get("settings") or {}]:  # an export type can name the client
        if row.get("export_type") and row["export_type"] not in GENERIC_EXPORTERS:
            row["export_type"] = "EXPORTER"
    d["scrubbed"] = True
    return d


# ------------------------------------------------------------------------------------------------ facts and sentences

CLIENT_TZ = ZoneInfo("America/New_York")  # the client's time: Eastern unless the context record says otherwise


def _local(ts: str) -> datetime:
    """A saved timestamp (UTC, as the database keeps it) in the client's time (the orchestrator's ruling B, Nov 17)."""
    t = datetime.fromisoformat(str(ts)[:19].replace(" ", "T"))
    return t.replace(tzinfo=ZoneInfo("UTC")).astimezone(CLIENT_TZ)


def _night(ts) -> date:
    """The night a nightly run belongs to, named by the morning it ends: a run from 8 pm on in the client's time counts
    for the next day (L2's 04:04 UTC run is 11:04 pm Eastern after the clocks changed on November 1)."""
    return (_local(ts) + timedelta(hours=4)).date()


def _d(ts) -> date:
    """The day a timestamp falls on in the client's time; a bare date stays as it is."""
    ts = str(ts)
    if len(ts) <= 10:
        return datetime.fromisoformat(ts[:10]).date()
    return _local(ts).date()


P.DATE = _d  # the pattern table's dates are the client's days


def day_words(d: date | str) -> str:
    d = _d(d) if isinstance(d, str) else d
    return f"{d:%B} {d.day}"


def dates_words(ds: list) -> str:
    """'October 21 and November 3'; 'November 2, 3 and 5' (one month named once)."""
    ds = sorted({_d(x) if isinstance(x, str) else x for x in ds})
    parts, last_month = [], None
    for d in ds:
        parts.append(str(d.day) if d.month == last_month else day_words(d))
        last_month = d.month
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


class Page:
    """One client's facts and sentences. say() checks a sentence at once: the claim check's typed rules and the
    plain-words gate. A sentence that fails raises: the page is never shown thinner than it was written. On a v0.7 page
    every sentence comes from a pattern (p(), or a row's parts): a sentence no pattern rendered raises FreeSentence
    (LOCKED 54(a))."""

    def __init__(self, code: str, as_of: str):
        self.code, self.as_of, self.reg, self.n, self.checked = code, as_of, Registry(), 0, []
        self.v07 = code in V07_PAGES
        self.draft = code in DRAFTS
        self.multi_currency = False  # the record says amounts come in more than one currency: no amount is printed
        self.unwritten = []  # a draft's situations with no pattern: listed for Kylor with their facts (rulings, 6)
        self.name_codes = []  # (name, fact id): a name with a digit in it (an ERP called "exporter X3"), cited as a code
        # wherever a sentence says it, so its digit is never read as a bare number
        self.context_day = None  # the day tickets and emails were read for this client (v0.7), when they were
        self.known = []  # the client context record's known lines (v0.7 rows look up what is on record)
        self.used_known = set()
        self.patterns_used = Counter()

    def fact(self, value, *, kind="feed", metric="count", scope="all", source="import_log", as_of=None, frm=None,
             name=None) -> str:
        self.n += 1
        fid = f"f{self.n}"
        period = {"as_of": as_of or self.as_of, **({"from": frm} if frm else {})}
        self.reg.register(id=fid, value=value, subject_kind=kind, subject_name=name or self.code, metric=metric,
                          scope=scope, period=period, source=source)
        return fid

    def num(self, value: int, kind: str, metric: str = "count", source: str = "import_log", scope: str = "all") -> str:
        return self.fact(int(value), kind=kind, metric=metric, source=source, scope=scope)

    def day(self, d) -> str:
        return self.fact(str(_d(d) if isinstance(d, str) else d), kind="load", metric="date")

    def code_(self, value: str) -> str:
        return self.fact(str(value), kind="org", metric="code")

    names: dict = {}

    def label(self, code: str) -> str:
        """An item by its name, in quotes, then its number (LOCKED 49(d)); the number alone when no name was read."""
        name = ((self.names.get(code) or {}).get("name") or "").strip()
        if not name:
            return code
        if len(name) > 60:
            name = name[:60].rsplit(" ", 1)[0] + " ..."
        return f'"{name}" ({code})'

    def p(self, pid: str, cites=(), part: str = "line", gate_as: str | None = None, **slots) -> dict:
        """A sentence situation's pattern, its slots filled with facts, then checked (say())."""
        return self.say(P.text(pid, **slots), cites, part, gate_as, _pid=pid)

    def say(self, text: str, cites=(), part: str = "line", gate_as: str | None = None, _pid: str | None = None) -> dict:
        """A sentence with its facts, checked now. Dates in the text cite their date facts. A row (part "row") is
        written so a client's admin could read it (LOCKED 52(d)): it passes the support reader's gate and the client
        card's too, so it holds neither a second person nor "because", UTC or the import log."""
        if self.v07 and _pid is None:
            raise P.FreeSentence(f"{self.code}: a sentence no pattern rendered: {text!r}")
        cites = list(dict.fromkeys(list(cites) + [fid for nm, fid in self.name_codes if nm.lower() in text.lower()]))
        kinds = {self.reg[c].subject_kind for c in cites
                 if self.reg[c] and self.reg[c].numeric and self.reg[c].subject_kind not in claim_check.CONTEXT_KINDS}
        about = {"kind": sorted(kinds)[0] if kinds else "feed"}
        claim = Claim(text, about, cites)
        card = Card(CHECK_ID, "internal", self.as_of, [Part(part, [claim], required=True)])
        out = claim_check.check(card, self.reg)
        q = claim_check.quantifier_covers_set(claim, self.reg, card)
        seen = gate_as or text  # a numbered step is gated as the reader sees it, with its number (the claim check
        # reads the sentence without it: a step's number is not a fact)
        gate = plain_words.hits(seen, reader="note") + (plain_words.hits(seen, reader="card") if part == "row" else [])
        names = [str(self.reg[c].value) for c in cites if self.reg[c] and self.reg[c].metric == "code"
                 and " " in str(self.reg[c].value)]  # a cited name of several words: a rep, a customer, a product
        if names:  # its words are the client's own, not a field name of ours (a rep named McSomething)
            gate = [g for g in gate if not (g.startswith("field name: ") and any(
                g.split(": ", 1)[1].strip("'") in n.split() for n in names))]
        if part == "row":  # a row is written to the client: its own systems are "your" (Kylor, 2026-11-18 late;
            # COMMUNICATION.md, "Naming"); every other second-person word still fails
            gate = [g for g in gate if g.lower() != "second person: 'your'"]
        problems = [d["rule"] + ": " + d["detail"] for d in out.dropped] + ([f"quantifier: {q}"] if q else []) + \
                   [f"plain words: {g}" for g in gate]
        if self.multi_currency and re.search(r"\$\d", text):  # no dollar figure is one number for this client
            problems.append("an amount on a page whose client keeps more than one currency (amounts are left out)")
        if problems:
            raise ValueError(f"{self.code}: sentence failed: {text!r}: {problems}")
        self.checked.append(text)
        if _pid:
            self.patterns_used[_pid.split(":")[0]] += 1
        return {"text": text, "cites": cites, "pattern": _pid}

    def days_fact(self, ds) -> list[str]:
        return [self.day(d) for d in ds]


# ------------------------------------------------------------------------------------------------ stage 2: build

def _ctx_lines(rec: dict, section: str) -> list[dict]:
    return [ln for ln in rec["lines"] if ln["section"] == section and ln["label"] != "Unknown"]


def _feed_rule(rec: dict, field: str) -> dict:
    for ln in _ctx_lines(rec, "feed"):
        if ln["field"] == field:
            return dict(ln["value"], label=ln["label"])
    return {}


def _known(rec: dict) -> list[dict]:
    return [dict(ln["value"], id=ln["id"], source=ln["source"]) for ln in _ctx_lines(rec, "known")]


def _push(rec: dict) -> dict:
    out = {}
    for ln in _ctx_lines(rec, "order_push") + _ctx_lines(rec, "order_rule"):
        out[ln["field"]] = ln["value"]
    return out


def expand(inputs: dict) -> dict:
    """The inputs with each update's message indexes turned back into {kind, text}."""
    table = inputs.get("messages") or []
    out = dict(inputs)
    out["loads"] = [dict(ld, msgs=None if ld["msgs"] is None else [{"kind": table[i][0], "text": table[i][1]}
                                                                    for i in ld["msgs"]]) for ld in inputs["loads"]]
    return out


def build(inputs: dict, rec: dict) -> dict:
    """The account: a headline, a line per file in a fixed order (each with its rhythm, status word, rows and folded
    details), what is for support, what we couldn't check, and one footer that says the read window."""
    inputs = expand(inputs)
    as_of = inputs["as_of"]
    end = _d(as_of)
    start = end - timedelta(days=PERIOD_DAYS)
    pg = Page(inputs["code"], as_of)
    pg.names = inputs.get("item_names") or {}
    pg.context_day = inputs.get("context_read_on")
    known = _known(rec)
    pg.known = known
    for ln in _ctx_lines(rec, "data_out"):  # an ERP whose name carries a digit is a name, not a number
        erp_name = str(ln["value"].get("erp_name") or "") if isinstance(ln["value"], dict) else ""
        if re.search(r"\d", erp_name):
            pg.name_codes.append((erp_name, pg.code_(erp_name)))
    cur = next((ln["value"] for ln in rec["lines"] if ln["field"] == "currency" and isinstance(ln["value"], dict)), {})
    pg.multi_currency = bool(cur.get("multi_currency"))
    subs = inputs.get("subscriptions")
    inputs = dict(inputs, _multi_currency=pg.multi_currency, _known=known, _portal=has_product(subs, "portal") if subs is not None else None,
                  _data_in={ln["field"]: ln["value"] for ln in _ctx_lines(rec, "data_in")})
    period_loads = [ld for ld in inputs["loads"] if _d(ld["at"]) >= start]
    lines, used_known = [], set()
    ins = sorted(_ctx_lines(rec, "data_in"), key=lambda ln: ORDER_IN.index(ln["field"]) if ln["field"] in ORDER_IN else 99)
    named_in = [ln["field"] for ln in ins]
    for ln in ins:
        lines.append(_in_line(pg, inputs, rec, ln, period_loads, start, end, known, used_known))
    for feed in sorted({ld["feed"] for ld in period_loads} - set(named_in)):
        lines.append(_unnamed_line(pg, feed, [ld for ld in period_loads if ld["feed"] == feed]))
    support, unchecked = [], []
    for ln in _ctx_lines(rec, "data_out"):
        lines.extend(_out_lines(pg, inputs, rec, ln, start, end, known, used_known, support))
    _never_left_ipad(pg, known, used_known, support, unchecked)
    for k in [k for k in known if (k.get("explains") or {}).get("removed_asked")]:  # a removal the client asked for
        used_known.add(k["id"])
        support.append(pg.p("page.removed_asked", [pg.fact(k["says"], kind="org", metric="known",
                                                            source="context_record")], says=k["says"]))
    for line in lines:  # a count that names no issue is never the opener: it goes in the details
        if line["rows"]:
            line["details"], line["said"] = line["said"] + line["details"], []
    subs_day = inputs.get("reads_on") or V07_DAY  # the eight's reads were all made on their as-of day
    if subs is not None:
        active = [s_["plan"] for s_ in subs if s_["status"] == "active"]
        if active:
            f = pg.fact(", ".join(active), kind="org", metric="known", source="live_table")
            shown = [a for a in active if not plain_words.hits(a, reader="note")]  # a plan named in a code word
            more = len(active) - len(shown)
            fm = [pg.num(more, "org", source="live_table", scope="plans_more")] if more else []
            support.append(pg.p("subs.active", [pg.day(subs_day), pg.num(len(active), "org", source="live_table",
                                                                         scope="plans"), f] + fm,
                                day=subs_day, n=len(active), plans=shown + ([f"{more} more"] if more else [])))
        else:
            unchecked.append(pg.p("subs.none", [pg.day(subs_day), pg.num(0, "org", source="live_table", scope="plans")],
                                  day=subs_day))
        portal = inputs["_portal"]
        loaded = {ld["feed"] for ld in inputs["loads"]}
        named_by_use = [ln for ln in lines if ln.get("product") == "portal" and ln.get("named_by_use")
                        and (portal is None or ln.get("field") in loaded)]
        sends_sales = "Sales Data" in inputs["_data_in"]
        if portal in (None, False) and active and named_by_use and sends_sales:
            # the pattern says the client sends no sales history file; for one that does, there is no pattern yet
            support.append(_unwritten_note(pg, "portal_named_sales", {
                "files": [ln["file"] for ln in named_by_use], "plans": active, "sales history file": "comes in"}))
        elif portal in (None, False) and active and named_by_use:  # Kylor, 2026-11-18 late: named by what they do (note 4)
            support.append(pg.p("subs.portal_named", [pg.fact(", ".join(active), kind="org", metric="known",
                                                              source="live_table"),
                                                      pg.fact("eCat Online's Sales Portal pages read the portal order "
                                                              "and invoice files (app/helpers/ecat_permissions_helper.rb:"
                                                              "20-28; app/controllers/ecat_orders_controller.rb:5); the "
                                                              "iPad's sales history is the sales history file only "
                                                              "(app/models/sales_data.rb:31-40)", kind="org",
                                                              metric="code_behavior", source="server_code")],
                                files=[ln["file"] for ln in named_by_use], one=len(named_by_use)))
        if portal is False:  # Kylor, 2026-11-18: a product the client doesn't have never gets a line, unless its file
            # comes in: a file that comes in always gets a line, named by what it does (the rulings on Builder A's
            # stop, 1; 53(f) keeps off only files for a product the client doesn't have that don't come in)
            gone = [ln for ln in lines if ln.get("product") == "portal" and ln.get("field") not in loaded]
            lines = [ln for ln in lines if ln not in gone]
            if gone:
                support.append(pg.p("subs.no_portal", [pg.day(subs_day)], day=subs_day,
                                    files=[ln["file"].lower() for ln in gone], one=len(gone)))
                for k in _match_known(known, "portal history", "note", used_known):
                    support.append(_say_known(pg, k))
    for line in lines:  # each line's notes for support and what couldn't be read, said under the file's name
        support += [dict(s, file=line["file"]) for s in line["support"]]
        unchecked += [dict(s, file=line["file"]) for s in line["unchecked"]]
    unchecked.append(pg.p("page.rows"))
    fr = inputs.get("follows")
    if fr:
        last_day = str(_d(fr["to"]) - timedelta(days=1))
        if any(ln.get("used_follow") for ln in lines):  # only where the page rests something on that read
            unchecked.append(pg.p("page.follows_read", [pg.day(last_day), pg.day(fr["read_on"]), pg.day(inputs["as_of"])],
                                  last=last_day, read_on=fr["read_on"], as_of=inputs["as_of"]))
        unseen = [P.text("lacks." + ln["unseen"]) for ln in lines if ln.get("unseen")]
        if unseen:  # round 3, 4: no second saved read counts these, and the one read's window may hold no product
            unchecked.append(pg.p("page.unseen", [pg.day(fr["read_on"]), pg.day(last_day)], lacks=unseen,
                                  read_on=fr["read_on"], last=last_day))
        whole = [P.text("lacks." + ln["whole"]) for ln in lines if ln.get("whole")]
        if whole:  # round 3, 8: only the files it is true of
            oldest = inputs["products_changed_from"]
            unchecked.append(pg.p("page.whole", [pg.day(oldest)], oldest=oldest, one=len(whole), lacks=whole))
    for line in lines:  # every status word cites the fact its rule rests on, or the build fails (§11, lesson 4)
        status_cite(pg, line)
    headline = _headline(pg, lines)
    names = sorted({it for line in lines for it in line.get("items_named", [])})
    reads = [dict(pg.p("read.product_names"), read="product names", items=len(names), waits_on="Kylor's yes")
             ] if names and inputs.get("item_names") is None else []
    reads += [r for line in lines for r in line.get("reads_to_ask", [])] + [r for s in support for r in s.get("reads_to_ask", [])]
    footer = pg.p("footer.window", [pg.day(start), pg.day(end), pg.day(_history_start(inputs))], start=start, end=end,
                  first=_history_start(inputs))
    return {"code": inputs["code"], "as_of": as_of, "from": str(start), "version": VERSION,
            "read_from": reads_used(inputs), "footer": footer["text"],
            "footer_said": [footer, {"text": reads_used(inputs), "pattern": "footer.reads"}],
            "v07": pg.v07,
            "verified": None,  # set by the verifier: {"by": ..., "on": ..., "record": ...} (LOCKED 45(c))
            "scrubbed": bool(inputs.get("scrubbed")), "headline": headline, "lines": lines,
            "support": support, "unchecked": unchecked,
            "reads_to_ask": reads, "known_used": sorted(used_known | pg.used_known), "facts": len(pg.reg),
            "sentences_checked": len(pg.checked), "patterns_used": dict(sorted(pg.patterns_used.items())),
            "draft": pg.draft, "unwritten": pg.unwritten}


class StatusUncited(ValueError):
    """A status word on a v0.7 line with no fact its rule rests on."""


def status_cite(pg, line: dict) -> dict:
    """The status word on a v0.7 line, said through its pattern with the facts its rule rests on
    (plan/PROCESS_REVIEW_PLAN.md §11, lesson 4): Needs attention and Confirm rest on their rows' facts; a file coming
    in that is Up to date or Live rests on its rhythm (the context record's rhythm line, with its source: the record or
    server code) and what came in against it; a line going out rests on the facts it states (counts read, the record's
    line). A status with no such cite raises StatusUncited: the page is never built with a status that rests on
    nothing."""
    word = line["status"]
    if word in ("Needs attention", "Confirm"):
        kind = "attention" if word == "Needs attention" else "confirm"
        rests = [c for r in line["rows"] if r["kind"] == kind for c in r["cites"]]
        need = "its rows' facts"
    elif line["direction"] == "in":
        rests = list(line.get("rests") or [])
        if not any(pg.reg[c] and pg.reg[c].metric == "rhythm" for c in rests):
            rests = []
        need = "its rhythm (a rhythm fact from the context record or server code)"
    else:
        rests = list(line.get("rests") or []) + [c for x in line["said"] for c in x.get("cites", [])]
        need = "a fact it states (a count read or the record's line)"
    rests = list(dict.fromkeys(c for c in rests if pg.reg[c]))
    if not rests:
        raise StatusUncited(f"{pg.code} {line['file']}: status {word!r} cites no fact its rule rests on ({need})")
    said = pg.p("word.status", rests, part="status", word=word)
    line["status_cites"] = [{"id": c, "source": pg.reg[c].source, "metric": pg.reg[c].metric} for c in rests]
    line["status_said"] = said
    return said


def _history_start(inputs: dict) -> str:
    """The earliest update in what we hold: the six-month census when it was read, else the import history read."""
    firsts = [v["first"] for v in (inputs.get("older") or {}).values()] + [ld["at"] for ld in inputs["loads"]]
    return min(firsts) if firsts else inputs["as_of"]


BATCH_DAY = "November 13"  # the two reads of Kylor's yes (rules/import_account_reads.py)
V06_DAY = "November 17"  # the seven reads of Kylor's yes for v0.6 (LOCKED 52)


def reads_used(inputs: dict) -> str:
    """The footer's line on what the page is built from: the saved reads, and which of the later reads this client has."""
    r = inputs.get("reads") or {}
    if inputs.get("reads_on") == inputs["as_of"]:  # the eight: every read was made on the as-of day, in one batch
        return P.text("footer.reads", as_of=inputs["as_of"], b13=[], b13_day="", b17=[], b17_day="", b18=[], b18_day="",
                      late=[], late_day="")
    b13 = [w for k, w in (("product_names", "product names"), ("unsaved_orders", "unsaved orders, by order")) if r.get(k) == "ok"]
    b17 = [w for k, w in (("order_fields", "the order fields and the user groups they are assigned to"),
                          ("follows_products", "products added or changed since each file's last update")) if r.get(k) == "ok"]
    b18 = []
    if r.get("subscriptions") == "ok" or inputs.get("context_read_on"):  # the v0.7 reads, where they were run
        b18 = (["subscriptions"] if r.get("subscriptions") == "ok" else []) + (
            ["tickets and emails"] if inputs.get("context_read_on") else [])
    return P.text("footer.reads", as_of=inputs["as_of"], b13=b13, b13_day=BATCH_DAY, b17=b17, b17_day=V06_DAY, b18=b18,
                  b18_day=P.day(V07_DAY), late=[], late_day="")








def _on_record(pg, known, used, about: str) -> tuple[str, list]:
    """What tickets and emails hold on a row's issue (v0.7, call 7 and 9): the sourced known line for it, or "nothing
    on record"; never that nobody asked. When they weren't read for this client, it says so."""
    if not pg.context_day:
        return P.text("record.unread"), []
    day = pg.day(pg.context_day)
    for k in known or ():
        if about and (k.get("explains") or {}).get("on_record") == about:
            if used is not None:
                used.add(k["id"])
            pg.used_known.add(k["id"])
            # Kylor, 2026-11-19: on the client row only when the record changes what the client does
            return P.text("record.says", says=k["says"]), [day, pg.fact(k["says"], kind="org", metric="known",
                                                                        source="context_record")], \
                bool(k["explains"].get("client_acts"))
    return P.text("record.none", day=pg.context_day), [day]


def row7(pg, kind: str, pid: str, slots: dict, cites=(), *, record=("", ()), details=(), conds: str | None = None,
         again_cites=(), cond_days=None) -> dict:
    """A v0.7 row from its situation's pattern (Kylor, 2026-11-18; LOCKED 54): the issue itself in the first sentence,
    then why it matters, then the fix as numbered steps that say where to click. A Confirm row draws its reply choices:
    a box for "yes, this is right, stop flagging it", a box for "no, fix it" with its steps, and a notes box. Drawn only:
    nothing is wired or sent. An open ticket on the same issue is named on the row, or "nothing on record". Every
    sentence is checked."""
    cites = list(cites)
    states = []
    if conds is not None:  # the fix's full list of conditions in server code, each with its file and line
        cites.append(_conds_fact(pg, conds))
        states = cond_states(conds, pg.as_of, cond_days)
    shown = list(dict.fromkeys(s["pattern"] for s in states if s["state"] in ("fails", "unknown") and s["pattern"]))
    pp = P.row_parts(pid, **slots)

    def s(text, part):
        return pg.say(text, cites, part="row", _pid=f"{pid}:{part}")["text"]

    out, parts = [s(pp["opener"], "opener")] + [s(m, "more") for m in pp.get("more", [])], ["issue"]
    if pp.get("why"):  # a related item asks one question and leaves out the explanation (Kylor, 2026-11-19)
        out.append(pg.p("part.why", cites, part="row", x=pp["why"])["text"])
        parts.append("why")
    numbered = [f"{i}. " + pg.say(t, cites, part="row", gate_as=f"{i}. {t}", _pid=f"{pid}:steps")["text"]
                for i, t in enumerate(pp["steps"], 1)]
    if kind == "attention":
        out += [W("steps")] + numbered
        parts.append("steps")
    else:
        # the drawn box is not part of the checked sentence (the claim check reads "[ ]" as a status tag)
        out += ["[ ] " + pg.p("part.yes", cites, part="row", x=pp["yes"])["text"], "[ ] " + W("no")] + numbered + \
               [W("notes")]
        parts += ["yes", "no", "notes"]
    if shown:  # only the conditions that fail or aren't known for this order; the rest are in the support file
        out.append(pg.p("part.conds", cites, part="row", conds=[P.text(c) for c in shown])["text"])
        parts.append("conds")
    if pp.get("again"):
        out.append(pg.p("part.again", cites + list(again_cites), part="row", x=pp["again"])["text"])
        parts.append("again")
    if pp.get("ongoing"):  # what is true when it can't be stopped (Kylor, 2026-11-19)
        out.append(pg.p("part.ongoing", cites + list(again_cites), part="row", x=pp["ongoing"])["text"])
        parts.append("ongoing")
    text, rc, *acts = record
    cites += list(rc)
    on_record = pg.p("part.record", cites, part="row", x=text)["text"] if text else ""
    if on_record and acts and acts[0]:  # a record that changes what the client does stays on the row
        out.append(on_record)
        parts.append("record")
        on_record = ""
    short = pp.get("short", "")
    return {"kind": kind, "text": "\n".join(out), "cites": cites, "parts": parts, "details": list(details),
            "short": short, "many": pp.get("many") or short, "v07": True, "conds": conds, "pattern": pid,
            "conditions": states, "shown_conditions": shown, "on_record": on_record}


def _unwritten(pg, kind: str, key: str, facts: dict, cites=(), **slots) -> dict:
    """A situation with no pattern (LOCKED 54(b)). On a page that isn't a draft it fails the build, with the facts it
    would use. On a draft page (the rulings on Builder A's stop, 6) it is one placeholder row, "Not written yet:
    <situation>", from the pattern table (no free sentence); the situation and its facts go on the list for Kylor.
    kind: "attention" when the situation costs the client an order or data, else "confirm"."""
    if not pg.draft:
        raise P.NoPattern(f"{pg.code}: no pattern for the situation {key!r}; the facts it would use: {sorted(facts.items())}")
    situation = P.text("unwritten." + key, **slots)
    said = pg.p("draft.unwritten", cites, part="row", situation=situation)
    pg.unwritten.append({"key": key, "situation": situation, "facts": facts})
    return {"kind": kind, "text": said["text"], "cites": said["cites"], "parts": ["unwritten"], "details": [],
            "short": situation, "many": situation, "v07": True, "conds": None, "placeholder": True,
            "pattern": "draft.unwritten", "conditions": [], "shown_conditions": [], "on_record": ""}


def _unwritten_note(pg, key: str, facts: dict, **slots) -> dict:
    """A support-file line with no pattern: on a draft, the placeholder sentence and a line on the list for Kylor; on a
    page that isn't a draft, the build fails (LOCKED 54(b))."""
    if not pg.draft:
        raise P.NoPattern(f"{pg.code}: no pattern for the situation {key!r}; the facts it would use: {sorted(facts.items())}")
    situation = P.text("unwritten." + key, **slots)
    pg.unwritten.append({"key": key, "situation": situation, "facts": facts})
    return pg.p("draft.unwritten", situation=situation)


def _add_row(line: dict, r: dict) -> None:
    """A row under its line; the line's status follows its rows (Needs attention before Confirm). A v0.7 row's fix
    steps rest on their full list of conditions in server code (FIX_CONDITIONS): a row without one is refused. A draft's
    placeholder row has no steps, so no conditions."""
    if r.get("v07") and not r.get("conds") and not r.get("placeholder"):
        raise ValueError(f"{line['file']}: a v0.7 row whose fix steps name no list of conditions: {r['text'][:80]!r}")
    line["rows"].append(r)
    line["rows"].sort(key=lambda v: v["kind"] != "attention")  # what's wrong before what's asked
    if r["kind"] == "attention" or line["status"] != "Needs attention":
        line["status"] = "Needs attention" if r["kind"] == "attention" else "Confirm"
    if r.get("short"):
        line.setdefault("whys", []).append((r["kind"], r["short"], r.get("many") or r["short"]))




def _line(direction: str, name: str, sender: str, status: str, rhythm: str = "") -> dict:
    assert status in STATUS, status
    return {"direction": direction, "file": name, "sender": sender, "rhythm": rhythm, "status": status, "said": [],
            "rows": [], "details": [], "support": [], "unchecked": [], "items_named": [], "reads_to_ask": [],
            "rests": []}


def _match_known(known, file_key: str, kind: str, used: set):
    out = []
    for k in known:
        if k.get("file") == file_key and kind in (k.get("explains") or {}):
            out.append(k)
            used.add(k["id"])
    return out


def _say_known(pg: Page, k: dict) -> dict:
    fid = pg.fact(k["says"], kind="org", metric="known", source="context_record")
    return pg.p("known.says", [fid], part="known", says=k["says"])


RHYTHM_WORDS = {"day": "nightly", "twice_a_day": "twice a day", "week": "weekly", "month": "monthly",
                "hour": "through the day"}
LACKS = {"story": "a story", "picture": "a main picture", "stock": "a stock number", "price": "a price"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def _in_line(pg, inputs, rec, ln, loads, start, end, known, used) -> dict:
    """One file coming in, judged against its own rhythm (LOCKED 52(a))."""
    field, val = ln["field"], ln["value"]
    name, by_use = _file_name(field, inputs)
    r = val.get("rhythm") or {}
    kind = r.get("kind") or "by_hand"
    assert kind in RHYTHMS, kind
    mine = sorted((ld for ld in loads if ld["feed"] == field), key=lambda x: x["at"])
    last = r.get("last") or file_last(inputs, field)
    line = _line("in", name, val.get("plain_v07") or val.get("plain") or val["schedule"], "Up to date", kind)
    line["product"] = PRODUCT_OF.get(field)
    line["named_by_use"] = by_use
    line["field"] = field
    mover = str(val.get("mover", ""))
    line["ours"] = "SuperCat" in mover and "client" not in mover.split("SuperCat")[0]
    # the rhythm this line's status rests on: the record line's own words, its source (LOCKED 52(a); §11 lesson 4)
    line["rests"].append(pg.fact(r.get("rests_on") or val.get("schedule") or kind, kind="feed", metric="rhythm",
                                 source=r.get("source") or "context_record"))
    if kind == "set_at_setup" and not mine:
        y, m = (int(v) for v in r["setup_month"].split("-"))
        month = pg.fact(f"{MONTHS[m - 1]} {y}", kind="load", metric="date", source="context_record")
        cites = [month, pg.fact(y, kind="load", metric="year", source="context_record")]
        line["status"] = W("live")  # Kylor, 2026-11-18: "Set at setup" is "Live", with when it was loaded (53(a))
        line["said"].append(pg.p("rhythm.live", cites, month=f"{MONTHS[m - 1]} {y}"))
        if r.get("waits_on"):
            line["said"].append(pg.p("waits.on", [pg.fact(r["waits_on"], kind="org", metric="known",
                                                          source="context_record")], what=r["waits_on"]))
        line["rests"] += cites
    elif kind == "automated":
        _automated(pg, inputs, rec, ln, mine, line, r, start, end, known, used)
    else:
        how = "Follows products" if kind == "follows_products" else "Sent by hand"
        if val.get("effect") == "not_a_feed":
            how = "Run by hand"
        if last:  # Kylor, 2026-11-18: "sent by hand" means nothing to a client; "follows products" goes
            fd = pg.day(last)
            line["said"].append(pg.p("rhythm.manual" if kind == "by_hand" else "rhythm.last", [fd], day=last))
            line["rests"].append(fd)
        else:
            line["said"].append(pg.p("rhythm.none", how=how))
            line["unchecked"].append(pg.p("line.no_last"))
    if val.get("unchecked"):  # what the record says the reads can't show about this file
        line["unchecked"].append(_record_says(pg, val["unchecked"]))
    _follow(pg, inputs, field, line, last)
    _count_sentence(pg, inputs, field, line)
    _known_notes(pg, known, field, line, used)
    _messages(pg, inputs, field, mine, line, known, used)
    return line




def _slots(every: str, end: date, n: int = LAST_EXPECTED) -> list[tuple[date, date]]:
    """The last n expected updates of a weekly or monthly file, oldest first, each as (first day, last day)."""
    out = []
    if every == "week":
        for i in range(n):
            out.append((end - timedelta(days=7 * i + 6), end - timedelta(days=7 * i)))
    else:  # month: each calendar month, the current one up to today
        y, m = end.year, end.month
        for i in range(n):
            first = date(y, m, 1)
            last_ = end if i == 0 else (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
            out.append((first, last_))
            y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out[::-1]


def _automated(pg, inputs, rec, ln, mine, line, r, start, end, known, used) -> None:
    """An automated file: it needs attention only when its latest expected update is missing or failed now, or more
    than one of its last seven expected updates was missed. A missed night followed by a good whole file is a detail."""
    field, val, name = ln["field"], ln["value"], line["file"]
    every = r.get("every") or "day"
    assert every in EVERY, every
    rule = _feed_rule(rec, field) or _rule_from_schedule(ln)
    good = [ld for ld in mine if not ld["fatal"]]
    if every in ("week", "month"):
        hist = [ld for ld in inputs["loads"] if ld["feed"] == field and not ld["fatal"]]
        first_seen = min((_d(ld["at"]) for ld in hist), default=end)
        slots = [s for s in _slots(every, end) if s[1] >= first_seen]
        missed = [s for s in slots if not any(s[0] <= _d(ld["at"]) <= s[1] for ld in hist)]
        got = len(slots) - len(missed)
        gf, sf = pg.num(got, "load"), pg.num(len(slots), "load", "total")
        line["rests"] += [gf, sf]
        line["said"].append(pg.p("rhythm.every", [gf, sf], every=RHYTHM_WORDS[every], got=got, of=len(slots), unit=every))
        if slots and (slots[-1] in missed or len(missed) > 1):
            _add_row(line, _file_row(pg, line, field, pg.days_fact([s[0] for s in missed]),
                                     when=[s[0] for s in missed], unit=every))
        return
    weekdays = bool(r.get("weekdays_only") or rule.get("weekdays_only"))
    if every in ("hour", "twice_a_day") or _many_a_day(val, rule):
        # judged per day (the rulings on Builder A's stop, 4): any good update that day means the day's file arrived; a
        # weekday-only file (ruling 3) is expected on weekdays alone, so a weekend is never a miss
        if every == "day":
            every = "hour"
        days = _expected_days(end, LAST_EXPECTED, weekdays)
        have = {_d(ld["at"]) for ld in good}
        missed = [d for d in days if d not in have]
        failed_now = bool(mine) and mine[-1]["fatal"] and _d(mine[-1]["at"]) not in have
        all_days = sorted({_d(ld["at"]) for ld in mine})
        if mine:
            hc = [pg.num(len(days) - len(missed), "load"), pg.num(len(days), "load", "total"), pg.day(mine[-1]["at"])]
            line["rests"] += hc
            line["said"].append(pg.p("rhythm.weekdays" if weekdays else "rhythm.daily_last", hc,
                                     every=RHYTHM_WORDS[every], got=len(days) - len(missed), of=len(days),
                                     last=mine[-1]["at"]))
            line["details"].append(pg.p("count.updates", [pg.num(len(mine), "load"),
                                                          pg.num(len(all_days), "load", scope="days"), pg.day(start),
                                                          pg.day(end)],
                                        loads=len(mine), days=len(all_days), start=start, end=end))
        else:
            line["said"].append(pg.p("rhythm.bare", every=RHYTHM_WORDS[every]))
        if not mine or end in missed or len(missed) > 1 or failed_now:
            if failed_now and mine:
                _add_row(line, _file_row(pg, line, field, [pg.day(mine[-1]["at"])], latest=mine[-1]["at"]))
            else:
                _add_row(line, _file_row(pg, line, field, pg.days_fact(missed), when=missed))
        return
    # every day: counted at its nightly hour (the record's usual time); an update at another hour that day still
    # brings the whole file, so the night is a detail, not a miss (rulings B, Nov 17; LOCKED 52(a))
    watch = max(_d(rule["watch_from"]), start) if rule.get("watch_from") else start
    expect = [watch + timedelta(days=i) for i in range((end - watch).days + 1)]
    if weekdays:  # a weekday-only file is never expected on a Saturday or a Sunday (the rulings on Builder A's stop, 3)
        expect = [d for d in expect if d.weekday() < 5]
    usual = rule.get("usual_time_utc") if rule.get("label") == "Verified" else None
    on_time = {_night(ld["at"]) for ld in good if not usual or not _off_schedule(ld["at"], usual)}
    off = {}
    for ld in good:
        if usual and _off_schedule(ld["at"], usual):
            off.setdefault(_d(ld["at"]), []).append(ld)
    missed = [d for d in expect if d not in on_time]  # the nightly run didn't come at its hour
    nothing = [d for d in missed if d not in off]  # and nothing else came that day either
    last7 = expect[-LAST_EXPECTED:]
    gone7 = [d for d in last7 if d in nothing]
    bundle = "bundle" in str(val.get("plain") or "")
    got7 = len(last7) - len(gone7)
    f7, a7 = pg.num(got7, "load", scope="last7"), pg.num(len(last7), "load", "total", scope="last7")
    line["rests"] += [f7, a7]
    if weekdays and good:
        lf = pg.day(good[-1]["at"])
        line["rests"].append(lf)
        line["said"].append(pg.p("rhythm.weekdays", [f7, a7, lf], every=RHYTHM_WORDS[every], got=got7, of=len(last7),
                                 last=good[-1]["at"]))
    else:
        line["said"].append(pg.p("rhythm.nightly", [f7, a7] + pg.days_fact(gone7), got=got7, of=len(last7),
                                 gone=gone7))
    failed_now = bool(mine) and mine[-1]["fatal"]
    if end in nothing or len(gone7) > 1 or failed_now:
        if failed_now:
            _add_row(line, _file_row(pg, line, field, [pg.day(mine[-1]["at"])], latest=mine[-1]["at"]))
        else:
            _add_row(line, _file_row(pg, line, field, pg.days_fact(gone7), when=gone7, nightly=True))
    # the details: every night since the watch date, each missed night dated
    got = len(expect) - len(missed)
    cites = [pg.num(got, "load"), pg.num(len(expect), "load", "total"), pg.day(watch), pg.day(end)]
    later = [d for d in missed if len(off.get(d, [])) == 1]
    bits = []
    if missed:
        other = [d for d in missed if d in off and d not in later]
        if nothing:
            bits.append(P.text("count.nights.nothing", d=nothing))
            cites += pg.days_fact(nothing)
        if other:
            bits.append(P.text("count.nights.other", d=other))
            cites += pg.days_fact(other)
        for d in later:
            hr = _local(off[d][0]["at"]).hour
            part = "morning" if hr < 12 else "afternoon" if hr < 18 else "evening"
            bits.append(P.text("count.nights.later", d=d, bundle=bundle, part=part))
            cites += pg.days_fact([d])
    if missed or got != len(last7):
        line["details"].append(pg.p("count.nights", cites, watch=watch, end=end, got=got, of=len(expect),
                                    bits="; ".join(bits)))
    after = [d for d in nothing if d + timedelta(days=1) in on_time]
    if after and val.get("effect") in ("replace", "replace_unless_delta"):
        line["details"].append(pg.p("count.next_night", pg.days_fact(after), d=after))
    ks = _match_known(known, field, "missed", used)
    explained = {_d(x) for k in ks for x in k["explains"]["missed"]}
    for k in ks:
        own = [d for d in missed if d in {_d(v) for v in k["explains"]["missed"]}]
        back = min((d for d in on_time if own and d > max(own)), default=None)
        if k.get("cause") and own and back:  # this file's own nights, never the job's as a whole
            line["details"].append(pg.p("night.known", [pg.fact(k["cause"], kind="org", metric="known",
                                                                 source="context_record")] + pg.days_fact(own + [back]),
                                        part="known", cause=k["cause"], own=own, back=back))
        elif own or not k.get("cause"):
            line["details"].append(_say_known(pg, k))
    unexplained = [d for d in missed if d not in explained]
    if unexplained:
        line["unchecked"].append(pg.p("night.unexplained", pg.days_fact(unexplained), d=unexplained))
    if end in missed and end in off:  # the day counts as in (stock was updated); how it came in is for support
        hours = [_local(ld["at"]).hour for ld in off[end]]
        part = "morning" if max(hours) < 12 else "afternoon" if max(hours) < 18 else "day"
        line["support"].append(pg.p("night.late", [pg.day(end), pg.num(len(off[end]), "load", scope="latest_off")],
                                    d=end, n=len(off[end]), daypart=part))
    if usual:
        extra = [ld for ld in mine if _d(ld["at"]) >= watch and _off_schedule(ld["at"], usual) and _d(ld["at"]) not in later]
        if extra:
            xd = sorted({_d(ld["at"]) for ld in extra})
            line["support"].append(pg.p("night.extra", [pg.num(len(extra), "load"), pg.day(watch)] + pg.days_fact(xd),
                                        watch=watch, n=len(extra), d=xd))


def _follow(pg, inputs, field, line, last) -> None:
    """A follows-products file (or one set at setup) needs attention only when products added since its last update
    lack what it brings (LOCKED 52(a)); the read of November 17 says how many may have been added since and lack it."""
    what = BRINGS.get(field)
    if not what or line["rhythm"] not in ("follows_products", "set_at_setup"):
        return
    lacks = P.text("lacks." + what)
    fr = inputs.get("follows")
    if not fr:
        line["unchecked"].append(pg.p("page.read_not", lacks=lacks))
        return
    n, day = fr["gaps"][what], fr["days"][what]
    oldest = inputs.get("products_changed_from")
    whole = bool(oldest and last and oldest > last[:19])  # every product changed since: the id test proves none old
    v07_all = what == "picture" and bool(inputs.get("no_main_picture"))
    if v07_all:  # Kylor, 2026-11-18: products without a main picture are a Confirm on every page, new or not (53(b))
        whole = True
    if whole and what == "picture" and not (inputs.get("no_main_picture") or []) and inputs.get("products"):
        # the picture read of the as-of day alone: every product shows a main picture (round 3, 5)
        line["said"].append(pg.p("count.no_gap", [pg.num(0, "item", source="live_table", scope="no_picture")],
                                 lacks=lacks))
        return
    if n == 0 and not (whole and what == "picture"):
        # The November 17 read looks only at products last changed by the saved reads' last day. Where every products
        # update re-dates every product, its zero is forced by that window and says nothing (round 3, 2 to 4): the
        # sentence stays only where the read returned something for this client, so it did look at its products.
        if not whole and sum(fr["gaps"].values()) > 0:
            line["said"].append(pg.p("count.no_gap", [pg.num(0, "item", source="live_table", scope=f"gap_{what}")],
                                     lacks=lacks))
            line["used_follow"] = True
        else:
            line["unseen"] = what  # said once per page under What we couldn't check; never a status of its own
        return
    rows = [r for r in fr["rows"] if what in r["lacks"]]
    ours = line.get("ours")
    if whole and what == "picture":  # the names and the count from one read: the picture read of the as-of day
        missing, total = list(inputs.get("no_main_picture") or []), len(inputs.get("products") or [])
        if not missing:
            return
        shown, codes, n = [pg.label(i) for i in missing[:8]], missing[:8], len(missing)
        cites = [pg.num(n, "item", source="live_table", scope="no_picture"),
                 pg.num(total, "item", "total", source="live_table")]
        lead = P.text("lead.whole", n=n, total=total, lacks=lacks)
    else:
        shown = [f'"{r["name"]}" ({r["item"]})' if r["name"] else r["item"] for r in rows[:6]]
        codes = [r["item"] for r in rows[:6]]
        fn, fd = pg.num(n, "item", source="live_table", scope=f"gap_{what}"), pg.day(day)
        if whole:
            cites = [fn, pg.num(fr["active"], "item", "total", source="live_table", scope="follows_active")]
            lead = P.text("lead.whole", n=n, total=fr["active"], lacks=lacks)
        else:
            cites = [fn, fd]
            lead = P.text("lead.since", n=n, file=line["file"], day=day, lacks=lacks)
            early = [ld for ld in inputs["loads"] if ld["feed"] == "Products" and last and ld["at"][:10] == day and ld["at"] < last]
            if early:  # the read's day starts at midnight: a products update earlier that day is counted too
                line["unchecked"].append(pg.p("page.early", [pg.day(day)], day=day))
    if whole and not v07_all:
        line["whole"] = what  # said once per page, under What we couldn't check (build())
    if not (whole and what == "picture"):
        line["used_follow"] = True  # the count is the November 17 read's
    more = n - len(shown) if shown and n > len(shown) else 0
    cites += [pg.code_(c) for c in codes + shown] + (
        [pg.num(more, "item", source="live_table", scope=f"gap_more_{what}")] if more else [])
    line["items_named"] += codes
    slots = {"lead": lead, "named": shown, "more": more, "ours": bool(ours)}
    if what == "stock":  # a file set at setup: the count is a detail
        if whole:
            line["details"].append(pg.p("count.stock_gap", cites[:2], n=n, total=fr["active"]))
        else:
            line["details"].append(pg.p("count.stock_gap_since", cites[:2], n=n, file=line["file"].lower(), day=day))
    elif what == "story":  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
        _add_row(line, row7(pg, "confirm", "row.no_story", slots, cites,
                            record=_on_record(pg, pg.known, None, "stories"), conds="stories"))
    elif what == "picture":  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
        _add_row(line, row7(pg, "confirm", "row.no_picture", slots, cites,
                            record=_on_record(pg, inputs.get("_known"), None, "pictures"), conds="pictures"))
    else:
        _add_row(line, row7(pg, "attention", "row.no_price", slots, cites,
                            record=_on_record(pg, pg.known, None, "prices"), conds="file_again"))


def _expected_days(end: date, n: int, weekdays: bool) -> list[date]:
    """The last n days a file is expected, oldest first: every day, or weekdays only (Monday to Friday)."""
    out, d = [], end
    while len(out) < n:
        if not weekdays or d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]


def _many_a_day(val: dict, rule: dict) -> bool:
    """A daily file that comes in many times a day with no nightly hour (the record's schedule says "times a day"): it
    is judged per day, not per night (the rulings on Builder A's stop, 4)."""
    sched = " ".join(str(x) for x in (val.get("schedule"), (val.get("rhythm") or {}).get("rests_on")) if x)
    return not rule.get("usual_time_utc") and bool(re.search(r"\btimes a day\b", sched))


def _rule_from_schedule(ln: dict) -> dict:
    """With no feed line in the record, a data_in line whose schedule says daily (e.g. "daily, about 07:10 UTC") gives
    the rhythm and the nightly hour."""
    sched = str((ln.get("value") or {}).get("schedule") or "")
    if not sched.startswith("daily"):
        return {}
    m = re.search(r"(\d{2}:\d{2}) UTC", sched)
    return {"rhythm": "daily", "label": ln["label"], **({"usual_time_utc": m.group(1)} if m else {})}


def _known_notes(pg, known, field, line, used) -> None:
    """What tickets and calls already explain about a file sits in its details: a Known line never leads (LOCKED 52(d))."""
    for k in _match_known(known, field, "note", used):
        line["details"].append(_say_known(pg, k))


def _off_schedule(at: str, usual: str) -> bool:
    t = datetime.fromisoformat(at[:19])
    h, m = (int(x) for x in usual.split(":"))
    target = t.replace(hour=h, minute=m, second=0)
    return abs((t - target).total_seconds()) > ON_TIME_MINUTES * 60


def _count_sentence(pg, inputs, field, line) -> None:
    """What is on the iPads now, in the reader's units: a detail under the file."""
    what = COUNTED_BY.get(field)
    out = line["details"]
    if what == "customers" and inputs.get("customers_now") is not None:
        n = pg.num(inputs["customers_now"], "customer", source="live_table")
        out.append(pg.p("count.customers", [n], n=inputs["customers_now"]))
    products = inputs.get("products")
    if what == "products" and products is not None:
        n = pg.num(len(products), "item", source="live_table")
        out.append(pg.p("count.products", [n], n=len(products)))
    if what == "stock" and products is not None and inputs.get("with_stock_row") is not None:
        have, total = inputs["with_stock_row"], len(products)
        a, b, c = (pg.num(have, "item", source="live_table"), pg.num(total, "item", "total", source="live_table"),
                   pg.num(total - have, "item", source="live_table", scope="no_stock"))
        out.append(pg.p("count.stock", [a, b, c], have=have, total=total, none=total - have))
    if what == "pictures" and products is not None:
        missing = inputs["no_main_picture"]
        a = pg.num(len(products) - len(missing), "item", source="live_table")
        b = pg.num(len(products), "item", "total", source="live_table")
        cites, named = [a, b], []
        if missing and len(missing) <= 10 and not line["rows"]:  # a row above already names them
            named = [pg.label(x) for x in missing]
            cites += [pg.code_(x) for x in missing + named] + [pg.num(len(missing), "item", source="live_table",
                                                                       scope="no_picture")]
            line["items_named"] += missing
        elif missing:
            cites.append(pg.num(len(missing), "item", source="live_table", scope="no_picture"))
        out.append(pg.p("count.pictures", cites, have=len(products) - len(missing), total=len(products),
                        missing=len(missing), named=named))


def _n(n: int, one: str, many: str | None = None) -> str:
    return f"{n:,} {one if n == 1 else (many or one + 's')}"






def _messages(pg, inputs, field, mine, line, known, used) -> None:
    """What didn't come in and why, from the log's messages (only when the text read covers the period)."""
    if not any(ld["lines"] or ld["fatal"] or ld["warnings"] for ld in mine):
        return
    if any(ld["msgs"] is None and (ld["lines"] or ld["fatal"] or ld["warnings"]) for ld in mine):
        lines_n = sum(ld["lines"] for ld in mine)
        whole = sum(1 for ld in mine if ld["fatal"])
        warns = sum(ld["warnings"] for ld in mine)
        cites, bits = [], []
        if lines_n:
            cites.append(pg.num(lines_n, "feed", "refused_lines"))
            bits.append(P.text("msg.unread.lines", n=lines_n))
        if whole:
            cites.append(pg.num(whole, "load", scope="whole"))
            bits.append(P.text("msg.unread.whole", n=whole))
        if warns:  # unread is not fine: a warning nobody read never leaves the file "Flowing" (ruling C, Nov 17)
            cites.append(pg.num(warns, "feed", "warnings"))
            bits.append(P.text("msg.unread.warn", n=warns))
        if bits:  # unread is not fine, and not a status either (LOCKED 52(b)): judged by what came in, the gap said
            joined = bits[0]
            for b in bits[1:]:
                joined = P.text("msg.unread.join", a=joined, b=b)
            line["unchecked"].append(pg.p("msg.unread", cites, bits=joined, why=bool(lines_n or whole)))
        return
    groups: dict = defaultdict(lambda: {"lines": 0, "files": set(), "items": Counter(), "dates": set(), "texts": Counter(),
                                        "quiet": None, "whole": False, "last_at": None, "item_last": {}, "last_text": None})
    for ld in mine:
        for m in ld["msgs"]:
            key, quiet, whole = classify(field, m["text"])
            g = groups[key]
            g["lines"] += 1
            g["files"].add(ld["at"])
            g["dates"].add(_d(ld["at"]))
            g["quiet"], g["whole"] = quiet, whole
            g["texts"][m["text"]] += 1
            it = item_in(key, m["text"])
            if it:
                g["items"][it] += 1
                g["item_last"][it] = max(g["item_last"].get(it, ld["at"]), ld["at"])
            if not g["last_at"] or ld["at"] >= g["last_at"]:
                g["last_text"] = m["text"]
            g["last_at"] = max(g["last_at"] or ld["at"], ld["at"])
    latest = mine[-1]["at"]
    products = set(inputs.get("products") or [])
    for key in sorted(groups, key=lambda k: -groups[k]["lines"]):
        _say_group(pg, inputs, field, key, groups[key], latest, mine, products, line, known, used)


def _level_change(mine, key, field):
    """(count in the latest full update, the day that level began, the most before it), or None when it didn't
    change in the period. Small updates (under a fifth of the latest level) are skipped: they are partial files."""
    counts = [(ld["at"], ld["outside_items"] if key == "not_a_product" and "outside_items" in ld else
               len({item_in(key, m["text"]) or m["text"] for m in ld["msgs"] or []
                    if classify(field, m["text"])[0] == key})) for ld in mine]  # different items, not lines
    counts = [(at, n) for at, n in counts if n]
    if not counts:
        return None
    c = max(n for _at, n in counts[-3:])  # the latest full update: a small partial file is not the level
    since, i = None, len(counts) - 1
    while i >= 0:
        at, n = counts[i]
        if n >= 0.8 * c:
            since = at
        elif n >= 0.2 * c:
            break
        i -= 1
    if since is None:
        return None
    earlier = [n for at, n in counts if at < since]
    if not earlier or since[:10] == counts[0][0][:10]:
        return None
    now = [n for at, n in counts if at >= since and n >= 0.8 * c]  # the full updates since: a range, not "about"
    return c, since, max(earlier), min(now), max(now)


def _recovery(mine, g) -> tuple[int, int]:
    """For a whole-file message: (files, of them followed by a file that came in within a day)."""
    ok = 0
    good = [ld["at"] for ld in mine if not ld["fatal"]]
    for at in g["files"]:
        t = datetime.fromisoformat(at)
        if any(timedelta(0) < datetime.fromisoformat(x) - t <= timedelta(days=1) for x in good):
            ok += 1
    return len(g["files"]), ok


def _say_group(pg, inputs, field, key, g, latest, mine, products, line, known, used) -> None:
    n_lines, n_files = g["lines"], len(g["files"])
    fl, ff = pg.num(n_lines, "feed", "refused_lines"), pg.num(n_files, "load")
    still = g["last_at"] == latest
    ks = [k for k in known if k.get("file") == field and (k.get("explains") or {}).get("message") == key]
    for k in ks:
        used.add(k["id"])
    whole_files = {ld["at"] for ld in mine if ld["fatal"]}
    if g["quiet"] == "harmless" and g["files"] <= whole_files:  # part of a file that wasn't used at all: said there
        return
    if g["quiet"]:
        if key == "not_a_product":  # Kylor, 2026-11-18: never flagged, never "skipped" (53(d))
            line["details"].append(pg.p("extras.inventory"))
            return
        if key == "unknown_column":
            cols = _heading_words(sorted(g["items"]))
            line["details"].append(pg.p("msg.column", [fl, ff] + [pg.code_(c) for c in cols], cols=cols, lines=n_lines,
                                        files=n_files))
        else:
            what = _plain(key, g, line["file"])
            quote = ([pg.fact(g.get("last_text") or next(iter(g["texts"])), kind="feed", metric="refusal_line"),
                      pg.day(g["last_at"])] if '"' in what else [])
            quiet = P.text("quiet." + g["quiet"])
            (line["unchecked"] if g["quiet"] == "warning_only" else line["details"]).append(
                pg.p("msg.quiet", [fl, ff] + quote + [pg.fact(quiet, kind="org", metric="known",
                                                              source="context_record")],
                     plain=what, lines=n_lines, files=n_files, quiet=quiet))
        return
    if g["whole"]:
        files, recovered = _recovery(mine, g)
        fr = pg.num(recovered, "load", scope="recovered")
        ftot = pg.num(files, "load", "total", scope="recovered")
        cols = sorted({i for i in g["items"]})
        shown = cols if len(cols) <= 10 else cols[:9]
        fd = sorted({_d(x) for x in g["files"]})
        when = fd if len(fd) <= 8 else []
        slots = dict(files=files, when=when, empty=key == "empty_file", many=files > 1, cols=[c.lower() for c in shown],
                     ncols=len(cols), others=len(shown) < len(cols), recovered=recovered)
        cites = [fr, ftot, pg.num(files, "load", scope="whole")] + [pg.code_(c.lower()) for c in shown] + \
                ([pg.num(len(cols), "org", scope="columns")] if cols else []) + (pg.days_fact(fd) if when else [])
        said = pg.p("msg.unused", cites, **slots)
        if ks:
            line["details"].append(said)
            line["details"].extend(_say_known(pg, k) for k in ks)
        elif recovered == files:  # a file that wasn't used, followed by a good whole file: a detail (LOCKED 52(a))
            line["details"].append(said)
        else:
            _add_row(line, row7(pg, "attention", "row.file_unused", {"unused": said["text"], "file": line["file"]},
                                said["cites"], conds="file_again", record=_on_record(pg, known, used, "file_unused")))
        return
    if key in NO_PLAIN_YET:  # a kind of message with no plain words yet (LOCKED 54(b); drafts: the rulings, 6)
        _add_row(line, _unwritten(pg, NO_PLAIN_YET[key], "message", {
            "file": line["file"], "message": g.get("last_text") or next(iter(g["texts"])), "lines": n_lines,
            "updates": n_files, "different messages": len(g["texts"]), "last": day_words(g["last_at"]),
            "still in the latest update": still}, [fl, ff], file=line["file"]))
        return
    # lines that didn't come in, or warnings with an effect
    what = _plain(key, g, line["file"])
    items = list(g["items"])
    named = [i.split(">")[0] for i in items[:6]]
    cites = [fl, ff]
    if key in ("other", "header_blank", "custom_field_missing"):
        cites.append(pg.fact(next(iter(g["texts"])), kind="feed", metric="refusal_line"))
    if key == "custom_field_missing" or (key == "other" and len(g["texts"]) > 1):
        cites.append(pg.num(len(g["items"]) if key != "other" else len(g["texts"]), "org", scope="kinds"))
    if key == "name_too_long":  # the limit is the server's (customer.rb, IMPORT_BEHAVIOR.md)
        cites.append(pg.fact(25, kind="org", metric="limit", source="server_code"))
    if key == "related_missing":
        for r in _related(pg, inputs, g, line, latest, known, used):
            _add_row(line, r)
        return
    shown = []
    if items and key not in ("columns_missing", "unknown_column", "custom_field_missing"):
        shown = [f"customer #{x}" for x in named] if key in CUSTOMER_KEYS else [pg.label(x) for x in named]
        cites += [pg.code_(x) for x in named] + [pg.code_(s) for s in shown]
        line["items_named"] += named
    others = len(items) > 6 and bool(shown)
    count = pg.p("msg.count", [fl, ff, pg.day(g["last_at"])], files=n_files, last=g["last_at"], lines=n_lines)
    if ks or not still:  # explained by a ticket or call, or gone from the latest update: a detail, never a row
        if ks:
            line["details"].append(pg.p("msg.known", cites + [pg.day(g["last_at"])], plain=what, named=shown,
                                        others=others, lines=n_lines, files=n_files, last=g["last_at"]))
            line["details"].extend(_say_known(pg, k) for k in ks)
        else:
            line["details"].append(pg.p("msg.stale", cites + [pg.day(g["last_at"]), pg.day(latest)], plain=what,
                                        named=shown, others=others, lines=n_lines, files=n_files, last=g["last_at"],
                                        latest=latest))
        return
    if key == "other" and pg.draft:  # eCat's own words only: no pattern yet, so a placeholder on a draft (see MSG_KINDS)
        _catch_all_unwritten(pg, mine, g, line)
        return
    many = len(items) > 1
    details = [count]
    record = _on_record(pg, known, used, f"message_{key}")
    if key in CUSTOMER_KEYS and key != "code_taken":  # the customer by number, what the file got wrong, in plain words
        if key == "email_invalid":
            details.append(pg.p("msg.email_where"))
        line_value = (inputs.get("_data_in") or {}).get(field) or {}
        rhythm = line_value.get("rhythm") or {}
        auto = (rhythm or {}).get("kind") == "automated"
        who = P.join([f"customer {x}" for x in named]) + (" and others" if len(items) > 6 else "")
        _add_row(line, row7(pg, "attention", "row.customer",
                            {"who": who, "many": not many, "wrong": P.text("wrong." + key), "fix": P.text("fix." + key),
                             "ours": bool(line.get("ours")), "auto": auto, "file": line["file"],
                             "source": (line_value or {}).get("source") or "the client's system",
                             "every": RHYTHM_WORDS.get((rhythm or {}).get("every") or "day", "nightly"),
                             "short": P.text("short." + key)},
                            cites, details=details, conds={"email_invalid": "customer_email",
                                                          "state_blank": "customer_state",
                                                          "name_too_long": "customer_name"}[key], record=record))
        return
    ckey = "customer_code" if key == "code_taken" else "file_again"
    fixk = "fix." + key if "fix." + key in P.PATTERNS else "fix.other"
    whyk = "why." + key if "why." + key in P.PATTERNS else "why.other"
    shortk = "short." + key if "short." + key in P.PATTERNS else None
    _add_row(line, row7(pg, "attention", "row.lines",
                        {"plain": what, "named": shown, "others": others, "why": P.text(whyk), "fix": P.text(fixk),
                         "ours": bool(line.get("ours")),
                         "short": P.text(shortk) if shortk else P.text("short.lines", file=line["file"])},
                        cites, details=details, conds=ckey, record=record))


def _catch_all_unwritten(pg, mine, g, line) -> None:
    """A draft's catch-all row (eCat's own words only) as "Not written yet: <situation>". The group's messages are
    sorted by kind (MSG_KINDS); the row names the kind with the most lines, and every kind goes on the list for Kylor
    with its facts, including whether the rest of the file came in (from the import log: a warning on a file that
    otherwise loaded is not lost data)."""
    kinds: dict = {}
    for ld in mine:
        for m in ld["msgs"] or []:
            if m["text"] not in g["texts"]:
                continue
            k = kinds.setdefault(msg_kind(m["text"]), {"lines": 0, "files": set(), "fatal": set(), "warn_only": True,
                                                       "last": None, "example": m["text"], "line1": False})
            k["lines"] += 1
            k["files"].add(ld["at"])
            if ld["fatal"]:
                k["fatal"].add(ld["at"])
            k["warn_only"] = k["warn_only"] and m.get("kind") == "warning"
            k["line1"] = k["line1"] or bool(re.search(r"\bline 1\b", m["text"]))
            if not k["last"] or ld["at"] >= k["last"]:
                k["last"], k["example"] = ld["at"], m["text"]
    order = sorted(kinds, key=lambda x: -kinds[x]["lines"])
    for i, kid in enumerate(order):
        k = kinds[kid]
        if k["fatal"]:
            rest = (f"no: eCat didn't use {len(k['fatal'])} of those {len(k['files'])} updates at all"
                    + ("; the others loaded" if len(k["fatal"]) < len(k["files"]) else ""))
        elif k["warn_only"]:
            rest = ("yes: eCat only warned" + (" about line 1" if k["line1"] else "") +
                    " and the rest of the file loaded, so this is not lost data")
        else:
            rest = "yes, the rest of the file loaded; these lines didn't"
        facts = {"kind": kid, "client": pg.code, "file": line["file"], "message kind": kid[4:].replace("_", " ")
                 if kid != "message" else "eCat's own words only", "eCat said, for example": k["example"],
                 "updates": len(k["files"]), "lines": k["lines"], "last": day_words(k["last"]),
                 "the file's other lines came in": rest}
        key = kid if kid != "message" else "message"
        if i == 0:
            row_kind = "confirm" if k["warn_only"] and not k["fatal"] else "attention"
            _add_row(line, _unwritten(pg, row_kind, key, facts,
                                      [pg.num(k["lines"], "feed", "refused_lines"), pg.num(len(k["files"]), "load")],
                                      file=line["file"]))
        else:
            _unwritten_note(pg, key, facts, file=line["file"])


CUSTOMER_KEYS = ("code_taken", "name_too_long", "email_invalid", "state_blank")


def _heading_words(cols: list[str]) -> list[str]:
    """A file's column headings as the file has them. A heading that reads as a code word (RowKey, i.qty_available) is
    quoted, as the file's own words, so the page never says it as ours (the rulings on Builder A's stop: L9 and L11);
    a plain heading stays as it is, so the six's pages are unchanged."""
    return [f'"{c}"' if plain_words.hits(c, reader="note") else c for c in cols]


def _plain(key: str, g: dict, file: str = "") -> str:
    """The plain words for an import message (a phrase from the pattern table: plain.<key>)."""
    one = next(iter(g["texts"]))
    slots = {"cols": _heading_words(sorted(g["items"])), "last": g["last_at"], "msg": g.get("last_text") or one, "n": len(g["items"]),
             "file": file}
    if key in ("header_blank", "custom_field_missing"):
        slots["msg"] = one
    pid = "plain." + key
    if pid not in P.PATTERNS:
        pid = "plain.other_one" if len(g["texts"]) == 1 else "plain.other_many"
        slots.update(msg=one, n=len(g["texts"]))
    return P.text(pid, **slots)


def _related(pg, inputs, g, line, latest, known=(), used=None) -> list[dict]:
    """One Confirm row per missing related item: which products name it, that the iPad drops the link, the yes or no
    the client can answer and what happens on each. A known line on the file's related item adds what SuperCat's notes
    already hold and its own question."""
    pairs = sorted(g["items"])
    missing = Counter(p.split(">")[1] for p in pairs)
    ordered = set(inputs.get("ordered_last_year") or [])
    known_names = inputs.get("item_names") or {}
    products = set(inputs.get("products") or [])
    ks = [k for k in known if k.get("file") == "Products" and "related_item" in (k.get("explains") or {})]
    rows = []
    for target, _n in missing.most_common(3):
        owners = sorted(p.split(">")[0] for p in pairs if p.split(">")[1] == target)
        if target in products:  # it became a product after the file that named it: the link shows now
            line["details"].append(pg.p("msg.related_now", [pg.code_(x) for x in owners[:3] + [target]] +
                                        [pg.code_(pg.label(x)) for x in owners[:3] + [target]],
                                        owners=[pg.label(x) for x in owners[:3]], one=len(owners), target=pg.label(target)))
            continue
        shown = [pg.label(x) for x in owners[:3]]
        tl = pg.label(target)
        last = max(g["item_last"][p] for p in pairs if p.split(">")[1] == target)
        if last != latest:  # stale: the latest update didn't repeat it, so it is a detail, never a row (ruling C)
            line["details"].append(pg.p("msg.related_stale", [pg.code_(x) for x in owners[:3] + [target]] +
                                        [pg.code_(x) for x in shown + [tl]] + [pg.day(last), pg.day(latest)],
                                        owners=shown, target=tl, last=last, latest=latest))
            line["items_named"] += owners[:3] + [target]
            continue
        cites = [pg.code_(x) for x in owners[:3] + [target]] + [pg.code_(s) for s in shown + [tl]]
        if len(owners) > 1:
            cites.append(pg.num(len(owners), "item", scope="lists_it"))
        info = known_names.get(target) or {}
        whose = "that product's" if len(owners) == 1 else "those products'"
        details = []
        k = ks[0] if ks else None
        q = {}
        if k:  # what the build notes hold about this item, and the question they leave open
            if used is not None:
                used.add(k["id"])
            fid = pg.fact(k["says"], kind="org", metric="known", source="context_record")
            details.append(pg.p("record.cap", [fid], says=k["says"]))
            if k["explains"]["related_item"].get("support"):
                line["support"].append(_record_says(pg, k["explains"]["related_item"]["support"]))
            q = k["explains"]["related_item"]
        same = len(owners) == 1 and (known_names.get(owners[0]) or {}).get("name") and \
            (known_names.get(owners[0]) or {}).get("name") == info.get("name")
        steps7 = [t.format(item=target, whose=whose) for t in q.get("steps7") or []]
        slots = {"one": len(owners), "n": len(owners), "retired": bool(info.get("retired")), "owners": shown,
                 "others": len(owners) > 3, "target": target, "same": bool(same),
                 "looking": owners[0] if len(owners) == 1 else "those products", "ordered": target in ordered,
                 "right": (q.get("right7") or "").format(item=target, whose=whose), "steps": bool(steps7),
                 "s1": steps7[0] if steps7 else "", "s2": steps7[1] if len(steps7) > 1 else "",
                 "ours": bool(line.get("ours")), "short": q.get("short") or ""}
        rows.append(row7(pg, "confirm", "row.related", slots, cites, record=_on_record(pg, known, used, "related_item"),
                         details=details, conds="related"))
        line["items_named"] += owners[:3] + [target]
    return rows


def _unnamed_line(pg, feed, mine) -> dict:
    line = _line("in", FILE_NAMES.get(feed, feed), "not in our notes", "Up to date", "by_hand")
    days = sorted({_d(ld["at"]) for ld in mine})
    line["said"].append(pg.p("line.unnamed_last", [pg.day(days[-1])], day=days[-1]))
    line["support"].append(pg.p("line.unnamed"))
    return line


def _out_lines(pg, inputs, rec, ln, start, end, known, used, support) -> list[dict]:
    field, val = ln["field"], ln["value"]
    if field == "orders":
        return _orders(pg, inputs, rec, val, start, end, known, used)
    if field == "error emails":
        s = inputs.get("settings") or {}
        n = s.get("error_email_recipient_count")
        name = P.text("name.emails")
        if n is None:
            line = _line("out", name, val.get("plain", ""), "Up to date")
            line["rests"].append(pg.fact(val.get("how") or val.get("what") or "error emails", kind="org", metric="known",
                                         source="context_record"))
            line["said"].append(pg.p("emails.unread_said"))
            line["unchecked"].append(pg.p("emails.unread"))
            return [line]
        if n == 0:
            line = _line("out", name, val.get("plain", ""), "Not set up")
            line["rests"].append(pg.num(0, "org", source="live_table", scope="recipients"))
            # Stop 1 ruling 3: support's to fix, never a client row; but the line itself says what it costs (the
            # orchestrator's ruling on v0.6): a failed file or an order that doesn't go out would be silent
            orders = next((v["value"] for v in _ctx_lines(rec, "data_out") if v["field"] == "orders"), {})
            sends = bool(inputs["orders"].get("by_type")) and orders.get("erp_name")
            auto = _automated_file(rec)
            cost = ([P.text("emails.cost_file", auto=True)] if auto else []) + (
                [P.text("emails.cost_order", erp=orders["erp_name"])] if sends else [])
            if cost:
                line["said"].append(pg.p("emails.none_cost", cost=cost))
                daily = [FILE_NAMES.get(ln["field"], ln["field"]).lower() for ln in _ctx_lines(rec, "data_in")
                         if (ln["value"].get("rhythm") or {}).get("kind") == "automated"]
                line["support"].append(pg.p("emails.support", auto=auto, daily=daily))
            else:
                line["said"].append(pg.p("emails.none"))
            return [line]
        fn = pg.num(n, "org", source="live_table")
        line = _line("out", name, val.get("plain", ""), "Up to date")
        line["said"].append(pg.p("emails.some", [fn], n=n))
        return [line]
    name = FILE_NAMES.get(field, field.capitalize())
    what = val.get("plain_what") or "Not counted on this page."
    if val.get("account") == "support":  # nothing the client would act on: a note for support, not a line
        support.append(pg.p("record.file", [pg.fact(f"{name}: {val.get('plain', '')}. {what}", kind="org",
                                                    metric="known", source="context_record")],
                            file=name, plain=val.get("plain", ""), what=what))
        return []
    line = _line("out", name, val.get("plain", ""), "Not set up" if val.get("account") == "not_set_up" else "Up to date")
    line["product"] = PRODUCT_OF.get(field)
    said = _record_says(pg, what)
    line["said"].append(said)
    line["rests"] += said["cites"]
    return [line]


def _record_says(pg, text: str) -> dict:
    """A sentence the client context record holds word for word: it cites the record line as its fact."""
    return pg.p("record.says", [pg.fact(text, kind="org", metric="known", source="context_record")], says=text)


def _automated_file(rec: dict) -> bool:
    """True when a file comes in on its own (a failed night would be silent)."""
    return any((ln["value"].get("rhythm") or {}).get("kind") == "automated" for ln in _ctx_lines(rec, "data_in"))


def _orders(pg, inputs, rec, val, start, end, known, used) -> list[dict]:
    push = _push(rec)
    erp = val.get("erp_name") or "the ERP"
    o = inputs["orders"]
    sent = o.get("sent_stored")
    if not o.get("by_type"):  # no order goes on from eCat: a client whose system collects them, or none at all
        line = _line("out", P.text("name.orders"), val.get("plain", ""), "Up to date")
        if sent and sent.get("orders_sent"):
            _sent_stored(pg, sent, line, known, used, inputs)
        elif sent:
            line["status"] = "Not set up"
            line["details"].append(pg.p("orders.none_sent", [pg.num(0, "order", source="audit_log", scope="sent")]))
        else:
            line["unchecked"].append(pg.p("orders.unread"))
        said = val.get("plain_what")
        line["said"].append(_record_says(pg, said) if said else
                            pg.p("record.sentence", [pg.fact(val.get("plain", ""), kind="org", metric="known",
                                                             source="context_record")], says=val.get("plain", "")))
        return [line]
    live = push.get("live_since")
    live_d = _d(live) if live and re.match(r"\d{4}", str(live)) else None
    line = _line("out", P.text("name.orders_to", erp=erp), val.get("plain", ""), "Up to date")
    if sent and sent.get("orders_sent") is not None:
        _sent_stored(pg, sent, line, known, used, inputs, erp, live_d)
    else:
        line["said"].append(pg.p("orders.go", [pg.fact(f"Orders go to {erp} as reps send them.", kind="org",
                                                       metric="known", source="context_record")], erp=erp))
        line["unchecked"].append(pg.p("orders.saved_unread"))
    waiting = [w for w in (o.get("waiting") or []) if live_d is None or _d(w["created_at"]) >= live_d]
    before = [w for w in (o.get("waiting") or []) if live_d and _d(w["created_at"]) < live_d]
    always = [w for w in waiting if refusal(_erp_message(w))[1] or is_resubmission(w, erp)]  # eCat refuses these every time
    waiting = [w for w in waiting if w not in always]
    explained = []  # resubmissions a known line places inside a dated window (third-pass ruling 6)
    for k in _match_known(known, "orders", "resubmissions", used):
        win = k["explains"]["resubmissions"]
        inside = [w for w in always if is_resubmission(w, erp) and win["from"] <= _d(w["created_at"]).isoformat() <= win["to"]]
        if inside:
            explained.append((k, inside))
            always = [w for w in always if w not in inside]
    stuck = [w for w in waiting if w.get("num_failures")]  # a failed try, whatever its day: nothing retries it
    fresh = [w for w in stuck if _d(w["created_at"]) >= start]
    older = [w for w in waiting if _d(w["created_at"]) < start]  # tried and refused, or never tried
    young = [w for w in waiting if not w.get("num_failures") and _d(w["created_at"]) >= end]
    failed = o.get("failed") or []
    went = [f for f in failed if f.get("is_exported") and (live_d is None or _d(f["created_at"]) >= live_d)
            and _d(f["created_at"]) >= start]
    if not stuck and not older:
        line["details"].append(pg.p("orders.none_stuck", [pg.num(0, "order", source="live_table", scope="stuck"),
                                                          pg.day(live_d or start)], since=live_d or start, erp=erp))
    notes = [_say_known(pg, k) for k in _match_known(known, "orders", "note", used)]
    if pg.draft and len(older) > OLDER_EACH and any(_who(w) != "erp" for w in older):
        # older orders not all answered by the ERP: row.older_many says the ERP sent each one back, so there is no
        # pattern for them. On a draft the waiting orders, older and newer, are one placeholder row with their facts
        # (the rulings on Builder A's stop, 6 and 9); a page that isn't a draft fails in _older_rows
        group = sorted(older + [w for w in fresh if not _known_order(known, w, "done_after")], key=lambda w: w["created_at"])
        _add_row(line, _unwritten(pg, "attention", "waiting_orders", _waiting_facts(group, erp, inputs, push),
                                  [pg.num(len(group), "order", source="live_table", scope="waiting")], erp=erp))
        fresh, older = [], []
    for w in fresh:
        k = _known_order(known, w, "done_after", used)
        if k:  # Kylor, 2026-11-18 late (note 8): in the ERP since, by what tickets and emails say: a detail, not a row
            head, hc = _order_head(pg, w)
            why = _order_reason(pg, w, erp)[0]
            line["details"].append(pg.p("orders.done_later", hc + [pg.fact(k["says"], kind="org", metric="known",
                                                                            source="context_record")],
                                        head=head, erp=erp, why=why, says=k["says"]))
            continue
        _add_row(line, _stuck_row(pg, w, erp, inputs, line, known, used))
    for r in _older_rows(pg, older, erp, known, used, o.get("by_type") or []):
        _add_row(line, r)
    if went:
        line["support"].append(_went_detail(pg, went, erp))
    line["support"] += notes  # what tickets already say about these orders: for support, never the lead (LOCKED 52(d))
    for k, inside in explained:
        first, last = min(w["created_at"] for w in inside), max(w["created_at"] for w in inside)
        n = len(inside)
        stopped = sum(1 for w in inside if w.get("num_failures"))
        untried = n - stopped
        rule = (P.text("orders.resub_known.both", stopped=stopped, untried=untried) if stopped and untried else
                P.text("orders.resub_known.stopped", n=n) if stopped else P.text("orders.resub_known.untried", n=n))
        cites = [pg.num(n, "order", source="live_table", scope="resub_known"), pg.day(first), pg.day(last)]
        if stopped and untried:
            cites += [pg.num(stopped, "order", source="live_table", scope="resub_known_stopped"),
                      pg.num(untried, "order", source="live_table", scope="resub_known_untried")]
        line["support"].append(_say_known(pg, k))
        line["support"].append(pg.p("orders.resub_known", cites, n=n, first=first, last=last, rule=rule))
    types = push.get("types") or {}
    for bt in o.get("by_type") or []:
        if bt["order_type"] in (types.get("never_as_sales_order") or []) and bt.get("exported"):
            ks = _match_known(known, "orders", "order_type", used)
            fe = pg.num(bt["exported"], "order", source="live_table", scope="type")
            if ks:
                line["support"].append(pg.p("orders.type_sent", [fe], n=bt["exported"], type=bt["order_type"], erp=erp))
                line["support"].extend(_say_known(pg, k) for k in ks)
            else:
                _add_row(line, row7(pg, "attention", "row.wrong_type", {"n": bt["exported"], "type": bt["order_type"],
                                                                         "erp": erp}, [fe], conds="resend",
                                    record=_on_record(pg, known, used, "order_type")))
    if always:
        line["support"] += _always_notes(pg, always, erp)
    if before:
        fb = pg.num(len(before), "order", source="live_table", scope="before_live")
        first, last = min(w["created_at"] for w in before), max(w["created_at"] for w in before)
        line["support"].append(pg.p("orders.before_live", [fb, pg.day(first), pg.day(last), pg.day(live_d)],
                                    n=len(before), first=first, last=last, erp=erp, live=live_d))
    if young:
        line["details"].append(pg.p("orders.young", [pg.num(len(young), "order", source="live_table", scope="young"),
                                                     pg.day(end)], n=len(young), end=end))
    return [line]


def _reasons(orders, erp) -> list[tuple[str, str, str, int]]:
    """(who, the words said, the raw last message, how many orders) per kind of answer, most first; never tried apart."""
    c, raw = Counter(), {}
    for w in orders:
        m = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
        who = refusal(m)[0] if m and m != "no message" else "never"
        key = (who, _norm(m) if who != "never" else "")
        c[key] += 1
        raw.setdefault(key, m)
    return [(who, msg, raw[(who, msg)], n) for (who, msg), n in c.most_common()]




def _order_head(pg, w, key=("total", "created_at", "bill_to_company_name"), written: str | None = None) -> tuple[str, list]:
    """'The $8,800.00 order for X from October 27': the customer, the amount and the date (LOCKED 52(d)). The date is
    the day the rep wrote the order when a known line gives it (written), else the day eCat got it."""
    total = f"${float(w[key[0]] or 0):,.2f}"
    cust = (w.get(key[2]) or "").strip()
    when = written or w[key[1]]
    cites = [pg.fact(total, kind="order", metric="amount", source="live_table"),
             pg.fact(str(_d(when)), kind="load", metric="date", source="context_record") if written else pg.day(when)] + \
            ([pg.code_(cust)] if cust else [])
    return P.text("orders.head", total=float(w[key[0]] or 0), noun=_noun(w), customer=cust, day=when), cites


def _noun(w: dict) -> str:
    """An order by its own type's word: a Quote is a quote (round 3, 10)."""
    return "quote" if str(w.get("order_type") or w.get("type") or "").lower() == "quote" else "order"


def _written(known, w, used=None) -> str | None:
    """The day a rep wrote an order, from a known line that names the order by its amount and that day (a ticket):
    eCat's own date for an order that arrived late is the day it arrived."""
    for k in known or ():
        ow = (k.get("explains") or {}).get("order_written")
        if ow and abs(float(ow["total"]) - float(w.get("total") or 0)) < 0.005 and str(_d(w["created_at"])) > ow["date"]:
            if used is not None:
                used.add(k["id"])
            return ow["date"]
    return None


def _order_detail(pg, w, said: str = "", said_cites=()) -> dict:
    """The order number and the rep, for the row's details."""
    rep_ = " ".join(x for x in (w.get("rep_first_name"), w.get("rep_last_name")) if x)
    return pg.p("orders.detail", [pg.code_(w["order_number"])] +
                [pg.code_(x) for x in (w.get("rep_first_name"), w.get("rep_last_name")) if x] + list(said_cites),
                number=w["order_number"], type="", rep=rep_, said=said)


OLDER_EACH = 3  # up to this many older orders get a row each; more are one row, each order in its details


def _older_rows(pg, older, erp, known=(), used=None, by_type=()) -> list[dict]:
    """Orders written before the page's window, after go-live, never sent: a row each when few; else one row that says
    how many, when and how much in one plain sentence (LOCKED 52(d)), with each order's own answer and its own fix on
    its line in the details. Whether they came after the order integration went live is said (LOCKED 26: failures
    before go-live are build noise)."""
    if not older:
        return []
    if len(older) <= OLDER_EACH:
        return [_older_one(pg, w, erp, known, used) for w in sorted(older, key=lambda w: w["created_at"])]
    if any(_who(w) != "erp" for w in older):  # the pattern says the ERP sent each one back (LOCKED 54(b))
        raise P.NoPattern(f"{pg.code}: no pattern for older orders not all answered by {erp}: "
                          f"{sorted(Counter(_who(w) for w in older).items())}")
    fo = pg.num(len(older), "order", source="live_table", scope="stuck_older")
    first, last = min(w["created_at"] for w in older), max(w["created_at"] for w in older)
    total = sum(float(w["total"] or 0) for w in older)
    quotes = sum(1 for w in older if _noun(w) == "quote")
    cites = [fo, pg.day(first), pg.day(last), pg.fact(f"${total:,.2f}", kind="order", metric="amount",
                                                      source="live_table")] + \
        ([pg.num(len(older) - quotes, "order", source="live_table", scope="older_orders"),
          pg.num(quotes, "order", source="live_table", scope="older_quotes")] if quotes else [])
    details = []
    sub = sum(int(b.get("submitted") or 0) for b in by_type)
    exp = sum(int(b.get("exported") or 0) for b in by_type)
    if exp:  # Kylor, 2026-11-18 late (note 7): they came after go-live, so they are real, not build noise
        details.append(pg.p("older.after_live", [pg.num(exp, "order", source="live_table", scope="exported_6m")],
                            erp=erp, exported=exp))
    for w in sorted(older, key=lambda w: w["created_at"]):
        head, hc = _order_head(pg, w, written=_written(known, w, used))
        why, _said, fix, fm, _left = _order_reason(pg, w, erp)
        details.append(pg.p("orders.older_detail", [pg.code_(w["order_number"])] + hc + fm, noun=_noun(w),
                            number=w["order_number"], head=head, why=why, fix=fix))
    count = P.text("older.count", orders=len(older) - quotes, quotes=quotes, all=len(older))
    return [row7(pg, "attention", "row.older_many", {"count": count, "first": first, "last": last, "total": total,
                                                     "erp": erp}, cites,
                 record=_on_record(pg, known, used, "older_orders"), details=details, conds="older")]


def _who(w: dict) -> str:
    """Who stopped a waiting order: "never" (not tried), or refusal()'s answer for its last message."""
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    return refusal(raw)[0] if raw and raw != "no message" else "never"


def _waiting_facts(group: list[dict], erp: str, inputs: dict, push: dict) -> dict:
    """The facts a placeholder row for waiting orders would use, for Kylor's list: how many orders and quotes, when,
    who stopped each kind, and whether quotes are meant to go (the record's order rule)."""
    quotes = [w for w in group if _noun(w) == "quote"]
    by = Counter()
    for w in group:
        who = _who(w)
        by[(who, _norm(_erp_message(w)) if who != "never" else "")] += 1
    facts = {"orders": len(group) - len(quotes), "quotes": len(quotes),
             "written": f"{day_words(min(w['created_at'] for w in group))} to {day_words(max(w['created_at'] for w in group))}",
             "stopped by": "; ".join(f"{n}: {'eCat itself' if who in ('ecat', 'ecat_code') else erp if who == 'erp' else who}"
                                     f"{' (' + msg + ')' if msg else ''}" for (who, msg), n in by.most_common())}
    if not inputs.get("_multi_currency"):
        facts["together"] = f"${sum(float(w['total'] or 0) for w in group):,.2f}"
    types = push.get("types") or {}
    if "skip_nonconfirmed" in types:
        facts["quotes meant to go"] = "yes: skip non-confirmed orders is off" if not types["skip_nonconfirmed"] else \
            "no: skip non-confirmed orders is on"
    sent = {b["order_type"]: (b.get("submitted"), b.get("exported")) for b in (inputs["orders"].get("by_type") or [])}
    if sent:
        facts["sent in six months, by type (submitted, sent)"] = "; ".join(f"{t} {a}, {b}" for t, (a, b) in sent.items())
    return facts


def _order_reason(pg, w, erp) -> tuple[str, str, str, list, str]:
    """(why it didn't go, a note for the details, the fix, the cited answer, what that leaves) for one order that is
    still waiting, each from the order's own facts: whether eCat tried it, and who answered."""
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    who = refusal(raw)[0] if raw and raw != "no message" else "never"
    msg = _norm(raw) if who != "never" else ""
    fm = [pg.fact(msg, kind="order", metric="export_error", source="live_table")] if msg else []
    said = ""
    if who == "ecat_code":  # exporter X5 creates the order in the ERP (line 49) before the step that failed (line 58)
        why, said = P.text("reason.ship_to"), P.text("orders.said.code")
        left, fix = P.text("left.ship_to", erp=erp), P.text("fixd.ship_to", erp=erp)
    elif who in ("never", "ecat", "no_answer"):
        why = P.text("reason." + who, msg=msg)
        fix, left = P.text("fixd." + who, erp=erp), P.text("left." + who, erp=erp)
    else:
        why, left = P.text("reason.erp", erp=erp, msg=msg), P.text("left.erp", erp=erp)
        step = next((pid for rx, pid in ERP_FIXES if re.search(rx, msg)), None)
        if re.search(PO_EXISTS, msg) and (w.get("order_parts") or 0) > 3:  # a copy-shaped order (fourth-pass ruling 4)
            fix = P.text("fixd.copy", erp=erp)
        else:
            fix = P.text(step or "fixd.erp", erp=erp)
        if re.search(r"can't save your changes right now", msg):  # the busy record: part of the order may be there
            left = P.text("left.locked", erp=erp)
    return why, said, fix, fm, left


def _older_one(pg, w, erp, known=(), used=None) -> dict:
    """One older order as its own row: the customer, the amount, the date, and the one reason it didn't go. An order the
    client finished by hand in the ERP (a ticket says so) is a Confirm, not Needs attention (Kylor, 2026-11-18 late,
    notes 2 and 6)."""
    written = _written(known, w, used)
    head, cites = _order_head(pg, w, written=written)
    why, said, fix, fm, left = _order_reason(pg, w, erp)
    details = [_order_detail(pg, w, said)]
    if written:  # eCat's own date for it is the day it arrived
        details.append(pg.p("orders.reached", [pg.day(w["created_at"])], day=w["created_at"]))
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    key = ("ship_to" if refusal(raw)[0] == "ecat_code" else "locked" if re.search(r"can't save your changes", raw)
           else "older" if re.search(PO_EXISTS + "|Invalid Promo Code|ShipTo", raw) else "resend")
    slots = {"head": head, "erp": erp, "reason": why, "left": left, "fix": fix,
             "maybe": why == P.text("reason.no_answer")}
    by_hand = _known_order(known, w, "done_by_hand", used)
    if by_hand:
        pg.used_known.add(by_hand["id"])
        return row7(pg, "confirm", "row.done_by_hand", slots, cites + fm, details=details, conds=key,
                    record=_on_record(pg, known, used, "done_by_hand"))
    pid = {"locked": "row.older_locked", "ship_to": "row.older_ship_to"}.get(key, "row.older_one")
    return row7(pg, "attention", pid, slots, cites + fm, details=details, conds=key,
                record=_on_record(pg, known, used, "older_orders"))




def _went_detail(pg, went, erp) -> dict:
    """Orders that failed and then went through: every kind of answer, eCat's own checks apart from the ERP's."""
    reasons = _reasons(went, erp)
    fw = pg.num(len(went), "order", source="live_table", scope="retried")
    cites, mine, theirs = [fw], [], []
    for i, (who, msg, _raw, n) in enumerate(reasons):
        cites += [pg.num(n, "order", source="live_table", scope=f"went{i}"),
                  pg.fact(msg, kind="order", metric="export_error", source="live_table")]
        bit = (P.text("orders.went.quote", msg=msg, n=n) if who in ("ecat", "erp") else
               P.text("orders.went.never", n=n) if who == "never" else
               P.text("orders.went.code", n=n) if who == "ecat_code" else P.text("orders.went.no_answer", n=n, erp=erp))
        (theirs if who == "erp" else mine).append(bit)
    return pg.p("orders.went", cites, n=len(went), mine="; ".join(mine), theirs="; ".join(theirs), erp=erp)


def _always_notes(pg, orders, erp) -> list[dict]:
    """Orders eCat's own rule refuses every time (resubmissions): a note for support, never a client row (the
    orchestrator's ruling on L5, Nov 17). Whether each original reached the ERP needs a read we don't have."""
    first, last = min(w["created_at"] for w in orders), max(w["created_at"] for w in orders)
    n = len(orders)
    refused = sum(1 for w in orders if w.get("num_failures"))
    never = n - refused
    split = bool(never and refused)
    s = pg.p("orders.resub", [pg.num(n, "order", source="live_table", scope="resubmissions"), pg.day(first),
                              pg.day(last)] +
             ([pg.num(refused, "order", source="live_table", scope="resub_refused"),
               pg.num(never, "order", source="live_table", scope="resub_never")] if split else []),
             n=n, first=first, last=last, split=split, never=never, erp=erp)
    s["reads_to_ask"] = [dict(pg.p("read.resub_earlier", [pg.num(n, "order", source="live_table", scope="resubmissions")],
                                   n=n, erp=erp), read="the earlier order of each resubmission", waits_on="Kylor's yes")]
    return [s]


def _sent_stored(pg, sent, line, known, used, inputs=None, erp="the ERP", live_d=None) -> None:
    """Orders sent from an iPad that eCat received and didn't save (support's tickets, Kylor's note 2 of 2026-11-18
    late: the order email and the order travel separately; a failed send isn't retried on the next sync; the order
    stays on the iPad until the rep submits it again, under the next number or its same one; Order Recovery where a synced draft
    exists)."""
    n, stored = sent["orders_sent"], sent["stored"]
    open_new = sent.get("open_nothing_stored") or 0
    fs, fst = pg.num(n, "order", "total", source="audit_log", scope="sent"), pg.num(stored + (sent.get(
        "repeats_same_total") or 0), "order", source="audit_log", scope="sent")
    if open_new == 0 and sent.get("open_changed_revisions", 0) == 0:
        line["said"].append(pg.p("orders.sent_all", [fs, fst], n=n))
        return
    line["said"].append(pg.p("orders.sent", [fs], n=n))
    ks = _match_known(known, "orders", "unsaved", used)
    by_order = (inputs or {}).get("unsaved")
    push = erp != "the ERP"
    rows = []
    if by_order is None:  # the by-order read isn't there: the count alone
        rows = [row7(pg, "attention", "row.unsaved_count", {"n": open_new, "erp": erp, "push": push},
                     [pg.num(open_new, "order", source="audit_log", scope="unsaved")], conds="recovery",
                     record=_on_record(pg, known, used, "unsaved"))]
        line["reads_to_ask"].append(dict(pg.p("read.unsaved_by_order"), read="unsaved orders, by order",
                                         waits_on="Kylor's yes"))
    else:
        def is_test(o):
            return "test" in f"{o.get('customer') or ''} {o.get('customer_num') or ''}".lower()

        build = [o for o in by_order if live_d and _d(o["last_sent"]) < live_d and not is_test(o)]
        tests = [o for o in by_order if is_test(o)]
        real = [o for o in by_order if o not in build and o not in tests]
        leads = []
        for k in _match_known(known, "orders", "lead", used) if real else []:  # a ticket no saved read shows (ruling 5)
            fid = pg.fact(k["says"], kind="org", metric="lead", source="context_record")
            leads.append(pg.p("lead.says", [fid], says=k["says"]))
        zero = [o for o in real if not float(o.get("sent_total") or 0)]
        code = pg.fact(UNSAVED_WHY, kind="order", metric="code_behavior", source="server_code")
        for o in [o for o in real if o not in zero]:
            head, cites = _order_head(pg, o, ("sent_total", "last_sent", "customer"))
            rep_ = " ".join(v.strip() for v in (o.get("rep_first"), o.get("rep_last")) if v and v.strip())
            det = [pg.p("orders.detail", [pg.code_(v) for v in (o["number"], o.get("type"), rep_) if v],
                        number=o["number"], type=o.get("type") or "", rep=rep_, said="")] + leads
            if (o.get("order_parts") or len(str(o["number"]).split("-"))) > 3:  # a resubmission suffix: no saved read
                # shows the earlier submission, so it goes on the still-open list, not the row (check round 1, fix now 3)
                line["unchecked"].append(pg.p("orders.resent_open", [pg.code_(o["number"])], number=o["number"]))
            rows.append(row7(pg, "attention", "row.unsaved", {"head": head, "erp": erp, "push": push},
                             cites + [code], details=det, conds="recovery", cond_days=[o["last_sent"]],
                             record=_on_record(pg, known, used, "unsaved")))
            line["support"].append(pg.p("orders.unsaved_why", cites + [code], head=head))
        if zero:  # a $0.00 order may never have been meant as one: a yes or no, not a problem (charter: never flag
            # what may not be a problem)
            zc, zbits, zdet = [pg.num(len(zero), "order", source="audit_log", scope="zero"),
                               pg.fact("$0.00", kind="order", metric="amount", source="audit_log")], [], []
            for o in zero[:6]:
                cust = (o.get("customer") or "").strip()
                zbits.append(P.text("zero.bit", customer=cust, day=o["last_sent"]))
                zc += [pg.day(o["last_sent"])] + ([pg.code_(cust)] if cust else [])
                rep_ = " ".join(v.strip() for v in (o.get("rep_first"), o.get("rep_last")) if v and v.strip())
                zdet.append(pg.p("orders.detail", [pg.code_(v) for v in (o["number"], o.get("type"), rep_) if v],
                                 number=o["number"], type=o.get("type") or "", rep=rep_, said=""))
            rows.append(row7(pg, "confirm", "row.unsaved_zero", {"n": len(zero), "bits": zbits, "push": push,
                                                                 "erp": erp},
                             zc, record=_on_record(pg, pg.known, None, "zero_orders"), details=zdet, conds="recovery",
                             cond_days=[o["last_sent"] for o in zero]))
        if build:
            line["support"].append(_order_list(pg, build, P.text("orders.list.before", n=len(build), erp=erp, live=live_d),
                                               extra=[pg.day(live_d)]))
        if tests:
            line["support"].append(_order_list(pg, tests, P.text("orders.list.test", n=len(tests))))
    if ks:
        line["details"].extend(_say_known(pg, k) for k in ks)
        for r in rows:  # a row's sentences, each already rendered from its pattern and checked, as details
            line["details"].append({"text": r["text"], "cites": r["cites"], "pattern": r["pattern"]})
    else:
        for r in rows:
            _add_row(line, r)


def _order_list(pg, orders, tail: str, extra=()) -> dict:
    """'Order A for X, $1.00 (Confirmed), sent by R on October 16, and ... <tail>.'"""
    bits, cites = [], list(extra)
    for i, o in enumerate(orders[:6]):
        total = float(o["sent_total"] or 0)
        rep_ = " ".join(x.strip() for x in (o.get("rep_first"), o.get("rep_last")) if x and x.strip())
        cites += [pg.code_(o["number"]), pg.fact(f"${total:,.2f}", kind="order", metric="amount", source="audit_log"),
                  pg.day(o["last_sent"])] + [pg.code_(x) for x in (o.get("customer"), o.get("type"), rep_) if x]
        bits.append(P.text("orders.list.one", first=i == 0, number=o["number"], customer=o.get("customer") or "",
                           total=total, type=o.get("type") or "", rep=rep_, day=o["last_sent"]))
    more = len(orders) - 6 if len(orders) > 6 else 0
    if more:
        cites.append(pg.num(more, "order", source="audit_log", scope="more"))
    return pg.p("orders.list", cites, part="row", orders=bits, more=more, tail=tail)


def _erp_message(row: dict) -> str:
    try:
        errs = json.loads(row.get("export_errors") or "[]")
    except json.JSONDecodeError:
        errs = [row.get("export_errors") or ""]
    return (errs[-1] if errs else "") or "no message"


# Who wrote each refusal (the orchestrator's ruling A, Nov 17), found in supercat_server (git show only, origin/master
# d7ba05930; file names that carry a client's exporter name stay in the private copy). "ecat": eCat's own check stopped
# the order before it went out; "ecat_code": eCat's own export step failed; "no_answer": eCat sent it and no answer came
# back in time; anything else is the ERP's own answer. always: the rule refuses the order every time, so Resend can't
# clear it.
REFUSALS = [
    # regex, who, always, the server code that writes it
    (r"^Customer number is required", "ecat", False, "quickbooks/order_exporter.rb:36 (and one other exporter)"),
    (r"^\[?\"?Customer number is blank", "ecat", False, "exporter X3's order exporter, validate_order (line 27): an "
     "order whose customer has no customer number isn't sent"),
    (r"^Warehouse custom field is required", "ecat", False, "exporter X1's order exporter, validate_order (line 67)"),
    (r"^Order is a resubmission", "ecat", True, "exporter X5's order exporting file, validate_order (line 94)"),
    (r"^QuickBooks customer has no default GST/HST tax code", "ecat", False, "quickbooks/estimate_tax.rb:25"),
    (r"^QuickBooks customer id is missing from billto_qbocustomerid", "ecat", False, "quickbooks/customer_lookup.rb:16"),
    (r"^NetSuite country is required", "ecat", False, "netsuite/sales_order_address.rb:53"),
    (r"^Multiple NetSuite customers share", "ecat", False, "netsuite/customer_resolver.rb:35"),
    (r"undefined method", "ecat_code", False, "exporter X5's order exporting file (line 58: a blank ship-to code)"),
    (r"Net::ReadTimeout", "no_answer", False, "the request timed out; no answer came back"),
]


# What changes before a Resend, per ERP answer whose fix is known (the orchestrator's rulings on the third verifier
# pass, 2 and 3). The Customer PO is an input on the order's edit screen and is what exporter X1 sends as the PO
# (orders/_form_order_info1_v2.html.erb:48-49; exporter X1's order exporter, line 80); the promo code is an order custom
# field (line 82), which the Admin Console shows read-only, so support sets it (the client's Jul 31 ticket).




PO_EXISTS = r"Customer \w+# Already Exists"  # "PO#" in the reads; the scrub writes "CODE#"
ERP_FIXES = [  # what changes before a Resend, per ERP answer whose fix is known (the third verifier pass, 2 and 3)
    (PO_EXISTS, "fixd.po"), (r"Invalid Promo Code", "fixd.promo"), (r"Credit Hold", "fixd.hold"),
    (r"can't save your changes right now", "fixd.locked"),
]


def is_resubmission(w: dict, erp: str) -> bool:
    """eCat's own rule for Business Central: an order number with more than three parts (after a trailing -S) is a
    resubmission and is never sent (exporter X5's order exporting file, lines 112-117). Applies to an order that was
    never tried too: the second verifier found two such orders on L5 (Nov 17)."""
    if erp != "Business Central":
        return False
    parts = w.get("order_parts")  # counted in collect(), so the scrubbed fixtures keep it
    if parts is None and w.get("order_number"):
        parts = len(w["order_number"].replace("-S", "").split("-"))
    return bool(parts and parts > 3)


def refusal(msg: str) -> tuple[str, bool]:
    """(who wrote it, whether it refuses every time) for an order's last message."""
    for rx, who, always, _src in REFUSALS:
        if re.search(rx, msg or ""):
            return who, always
    return "erp", False


def _norm(msg: str) -> str:
    """One wording per kind of answer, so orders group by what was said, not by the code or number inside it."""
    # the client's order system names its reason after "No Order Created|", past where _short() cuts; keep it (third
    # verifier, W2: the quote dropped the reason, so "correct what its answer names" had nothing to point at)
    reason = re.search(r"No Order Created\|-?\s*(?:Header Create Failed - )?([^|\\]+?)\s*(?:\(\d+\))?\s*\|", msg or "")
    msg = _short(msg)
    msg = re.sub(r"^:\s*", "", msg)
    msg = re.sub(r"^Exception: (?:\w+ - )?", "", msg)
    m = re.search(r"message=>(.*)$", msg)  # Business Central's JSON answer: its message
    if m:
        msg = m.group(1)
    msg = re.sub(r",? because .*$", " ...", msg)  # the quote is cut, never reworded
    msg = re.sub(r"\s*CorrelationId:.*$", "", msg)
    msg = re.sub(r"Identification fields and values:.*$", "", msg).strip()
    msg = re.sub(r"contains a value \([^)]*\)", "contains a value", msg)
    msg = re.sub(r"Customer \S+ is blocked", "the customer is blocked", msg)
    msg = re.sub(r"(billto_qbocustomerid) for .*$", r"\1 for that customer", msg)
    msg = re.sub(r"(Duplicate Document Number Error).*$", r"\1: that order number has already been used", msg)
    msg = re.sub(r"(couldn't capture the order\.).*$", r"\1" + (f" ... {reason.group(1)}" if reason else ""), msg)
    msg = re.sub(r"undefined method.*$", "eCat's export step failed on a blank ship-to code", msg)
    msg = re.sub(r"Net::ReadTimeout.*$", "no answer came back in time", msg)
    return msg.rstrip(" .")




def _cap(s: str) -> str:
    return s if s.startswith("eCat") else s[:1].upper() + s[1:]


def _short(msg: str) -> str:
    """The ERP's answer, cut to the part a person reads: the first Message in a JSON reply, at most about 110
    characters, ended at a word."""
    m = re.search(r'Message\\*"+\s*:\s*\\*"+([^"\\]+)', msg)
    if m:
        msg = m.group(1)
    msg = re.sub(r"\s+", " ", msg).strip()
    msg = re.split(r"\s*Status: \d{3}", msg)[0]
    msg = re.sub(r"^: A business validation error has occurred while processing your request: ", "", msg)
    msg = re.sub(r'[{}\\"]', "", msg)
    msg = re.sub(r"\bfor \S+$", "for that customer", msg)  # a customer code in QuickBooks' answer
    if len(msg) > 110:
        msg = msg[:110].rsplit(" ", 1)[0] + " ..."
    return msg.rstrip()


def _warehouse_setting(pg, of) -> tuple[str, list, list]:
    """The setting that would stop an order going out with no Warehouse (LOCKED 52(d)): the order field must be
    Required and assigned to every rep user group, since the iPad gets the field only for the groups it is assigned to
    (organizations/build_organization_hash.rb, order_custom_fields_attrs). From the order fields read of November 17."""
    where = "Admin Console → Orders → Custom Fields → Warehouse"  # the menu (the sidebar component, sidebar_component.rb:57)
    if not of:
        return P.text("setting.unread", where=where), [], []
    f = next((v for v in of["fields"] if v["key"] == "warehouse"), None)
    groups = of["groups"]
    without = [g for g in groups if "warehouse" not in g["fields"]]
    n, m = len(groups), len(without)
    cites = [pg.num(n - m, "org", source="live_table", scope="groups_with"), pg.num(n, "org", "total", source="live_table",
                                                                                   scope="groups")]
    if f is None:
        return P.text("setting.no_field", where=where), [], []
    if f["required"] and not without:
        return P.text("setting.done"), [], []
    reps = sum(g["ipad_users"] for g in without)
    cites += [pg.num(m, "org", source="live_table", scope="groups_without"),
              pg.num(reps, "org", source="live_table", scope="reps_without")] + [pg.code_(g["name"]) for g in without]
    since = of.get("since") or pg.as_of
    text = P.text("setting.groups", required=bool(f["required"]), where=where, **{"with": n - m}, n=n, m=m,
                  names=[g["name"] for g in without], reps=reps, since=since)
    return text, cites + [pg.day(since)], [pg.p("orders.warehouse_group")]


# Every condition a Resend to QuickBooks needs for an order that has no customer number, from supercat_server at
# d7ba05930 in one pass (v0.7; the full list with what each is for is in the evidence record, "v0.7 sample (L1)"):
QBO_RESEND_NEEDS = (
    ("the order has a customer number (its Bill to code)", "quickbooks/order_exporter.rb:36"),
    ("eCat has a customer with that number, carrying its QuickBooks id", "quickbooks/customer_lookup.rb:13-17, 31-36"),
    ("the QuickBooks customer is active and not a sub-customer, or the nightly job doesn't fetch it",
     "quickbooks/customer_importer/download.rb:11-12"),
    ("its Customer # field is filled in, or the nightly job leaves it out", "quickbooks/customer_importer/transform.rb:54-59"),
    ("the Customer # is 20 characters or fewer and not another customer's", "app/models/customer.rb:20, 66"),
    ("it has a name, billing address line 1 and city", "app/models/customer.rb:55-57"),
    ("it has a billing state or province and a postal code", "app/models/customer.rb:58-59"),
    ("its email, if it has one, is a valid address", "app/models/customer.rb:51-52"),
    ("if eCat checks countries for this client, its billing country is a two-letter country code, and a state and "
     "postal code are needed only for a US address", "app/models/customer.rb:62-64, 82, 460-462, 473-478"),
    ("the default price code the nightly job writes on every row", "quickbooks/customer_importer/transform.rb:76; "
     "app/models/customer.rb:60"),
    ("the nightly file carries the QuickBooks id as its last column", "quickbooks/customer_importer/transform.rb:82, 115"),
    ("QuickBooks still has the customer when the order is sent", "quickbooks/customer_lookup.rb:19-20"),
    ("the QuickBooks customer has a default sales tax code", "quickbooks/estimate_tax.rb:19-25"),
    ("QuickBooks accepts the estimate number eCat sends (the order's Customer PO or its eCat order number, by the "
     "client's setting): 21 characters at most and not one already used, by QuickBooks' own answers on 4 orders in the "
     "saved failed-orders read; the setting was changed to the eCat order number on November 13 (email), not read since "
     "November 10", "app/services/quickbooks/order_exporter.rb:92, 154-156"),
)


# Every fix step's full list of conditions in server code, each with its file and line (the task note's "Next round",
# item 5): what must hold for the fix to work, all of it, written before any check. Read with git show at supercat_server
# d7ba05930 (the commit the verifier passes read). A v0.7 row names its list (row7's conds); the build refuses a row
# with steps and no list, and a condition with no file and line. Exporter files whose names carry a client's name are
# named by their pseudonym (X1, X5) and the line.
RESEND = (
    ("the client's eCat sends orders on, so the order shows a Resend order button", "app/views/orders/edit_v2.html.erb:12-14"),
    ("Resend marks the order not sent and queues it to send again; nothing else retries it",
     "app/controllers/orders_controller.rb:221-236"),
    ("Resend sends the order only when it isn't held back, it is confirmed or the client sends every order type, eCat "
     "sends orders on, and the account isn't a sandbox", "app/services/order_exporting.rb:14-21, 110-118"),
)
# The lost-order steps' whole list, read in one pass at d7ba05930 and the iPad snapshot 5b8d712 (check round 1 of the
# pattern round, evals/VERIFY_2026-11-18b.md, fix now 1): step 1 (the order email), step 2 (Order Recovery), step 3
# (the rep resubmits). iPad files are under eCatalog/Classes/.
ORDER_EMAIL = (
    ("an order email exists only if the client's eCat has \"send order email on submit\" on and the rep's iPad has an "
     "email account set up; the iPad composes it itself, to the recipients in the client's settings, and the rep sends "
     "it", "OrderPreviewViewController.m:1607-1624"),
    ("the iPad composes it once the order is queued to send in the background, before eCat answers, so an email can "
     "arrive for an order eCat never saved (tickets 15595 and 15606)",
     "OrderSubmissionFlow.m:34-35, 51-56; OrderPreviewViewController.m:1406-1412"),
)
RECOVERY = ORDER_EMAIL + (
    ("an org admin opens Admin Console → Orders → Order Recovery, in the new Admin layout's sidebar",
     "app/controllers/admin_controller.rb:102-103; app/controllers/shared_order_draft_recoveries_controller.rb:11; "
     "the sidebar component, sidebar_component.rb:56"),
    ("the order is listed only if the iPad synced a draft of it whose latest copy is marked submitted and has an order "
     "number, created on or after the Since date (January 1 by default), with no order in eCat of that number or that "
     "UUID", "app/models/shared_order_draft.rb:2, 12, 17-44; app/controllers/shared_order_draft_recoveries_controller.rb:47-60"),
    ("the list shows the order number, customer number, rep, type, total, submitted date and line count, and searches "
     "by order number, customer number or UUID",
     "app/views/shared_order_draft_recoveries/index_v2.html.erb:83-116; app/models/shared_order_draft.rb:46-55"),
    ("restoring needs the draft to have content and its rep still in eCat",
     "app/services/shared_order_drafts/promote_to_order.rb:29-32, 74-78"),
    ("restoring re-runs eCat's own order save; if it fails, nothing is saved and the error shows on the draft",
     "app/services/shared_order_drafts/promote_to_order.rb:62-64, 84-87; "
     "app/controllers/shared_order_draft_recoveries_controller.rb:75-84"),
    ("a restored order goes on to the client's order system where eCat sends orders on, the account isn't a sandbox, "
     "and the order is confirmed or the client sends every order type (a client that requires an order type gets "
     "Confirmed on a restored order with none)",
     "app/services/shared_order_drafts/promote_to_order.rb:67, 97-102, 120-123; app/services/order_exporting.rb:14-21, "
     "110-118"),
    ("the resubmit step needs the order still on that iPad, marked submitted, and the rep's account allowing "
     "resubmission (on unless turned off)", "OrderPreviewViewController.m:505-508, 526-527; OrgUser.m:283-284"),
    ("the iPad is online and the order still passes the iPad's own submit checks (order type, PO number where "
     "required, required fields, ship and cancel dates)", "OrderPreviewViewController.m:455-503"),
    ("the resubmitted copy takes the next number on the iPad (-1 added, or one more on the last part)",
     "OrderSubmissionFlow.m:75-77; GeneratesOrderNumber.swift:18-42; OrderPreviewViewController.m:1367"),
    ("eCat keeps that number when no order with the same UUID is in eCat; if one is, it refuses any number but the "
     "next one and sends that back to the iPad", "app/models/order.rb:197-212, 818-833; app/services/orders/create.rb:60, "
     "106-108"),
    ("the rep is allowed to send orders", "app/services/orders/create.rb:45-50, 70-72"),
    ("the order has an order type where the client requires one", "app/services/orders/create.rb:110-112, 262-267"),
    ("whatever stopped eCat saving it the first time no longer holds: the resubmit runs the same save",
     "app/services/orders/create.rb:121-130"),
    ("a copy whose submit date is more than 90 days old is saved but held back from the order system, and Resend "
     "doesn't send a held order", "app/services/orders/create.rb:13, 119, 245-247, 253-254; "
     "app/services/order_exporting.rb:110-113"),
)
FIX_CONDITIONS = {
    "qbo_resend": QBO_RESEND_NEEDS + RESEND,
    "resend": RESEND,
    "recovery": RECOVERY,
    "warehouse": (
        ("the order has a Warehouse, or eCat's own rule stops it before it is sent", "exporter X1's order exporter, line 67"),
        ("support sets the Warehouse on the order (an order custom field)", "exporter X1's order exporter, line 65"),
        ("the iPad asks for an order field only in the user groups it is assigned to",
         "app/services/organizations/build_organization_hash.rb:338-348"),
        ("the field's settings are under Admin Console → Orders → Custom Fields", "the sidebar component, sidebar_component.rb:57"),
        ("the order's edit screen shows its custom fields read-only, so the Admin Console can't change the Warehouse "
         "on it", "app/views/orders/_form_order_info1_v2.html.erb:120-127"),
    ) + RESEND,
    "older": (
        ("the order system takes the order's Customer PO as its PO number", "exporter X1's order exporter, line 80"),
        ("the Customer PO is on the order's edit screen", "app/views/orders/_form_order_info1_v2.html.erb:48-49"),
        ("the promo code goes as an order custom field", "exporter X1's order exporter, line 82"),
        ("the ship-to goes as the order's ship-to code", "exporter X1's order exporter, line 83"),
        ("the order's edit screen shows its custom fields read-only, so the Admin Console can't change the promo code",
         "app/views/orders/_form_order_info1_v2.html.erb:120-127"),
    ) + RESEND,
    "no_answer": (
        ("eCat sent the order once and had no answer, so it isn't marked sent", "app/services/order_exporting.rb:43-47"),
    ) + RESEND,
    "locked": (
        ("eCat creates the order in Business Central, then adds to it, so a failed send can leave part of it there",
         "exporter X5's order exporting file, lines 49 and 58"),
    ) + RESEND,
    "ship_to": (
        ("the order has a ship-to code: eCat's own step fails on a blank one", "exporter X5's order exporting file, line 58"),
        ("eCat creates the order in Business Central before that step, so part of it may be there",
         "exporter X5's order exporting file, line 49"),
    ) + RESEND,
    "pictures": (
        ("a picture file whose name matches the products file's picture name, ignoring capitals",
         "app/models/images.rb:46-58"),
        ("in the FTP pictures folder, which the picture import reads after the other files",
         "app/models/importer/org_importer.rb:1727-1752"),
    ),
    "pictures_link": (
        ("a products file that names pictures by web link starts a picture sync after it comes in",
         "app/services/importer/concerns/cdn_images.rb:16-30"),
        ("a picture file whose name matches the products file's picture name, ignoring capitals",
         "app/models/images.rb:46-58"),
    ),
    "related": (
        ("the related item is a product in eCat when the products file comes in, or the link is dropped with a warning",
         "app/services/importer/product_importer_lib/transforms.rb:26; app/models/importer/product_importer_orig.rb:470"),
    ),
    "stories": (
        ("the stories file names the product by its item number", "app/models/importer.rb:222"),
        ("the stories file comes in with the other files", "app/models/importer/org_importer.rb:1223-1240, 1733"),
    ),
    "customer_email": (
        ("a customer's buyer email, if there is one, is a valid address, or the customer doesn't come in",
         "app/models/customer.rb:51-52"),
        ("each customers file replaces the whole set, so the next good file brings it in",
         "app/models/importer/customer_importer.rb:169-173"),
    ),
    "customer_state": (
        ("a US customer has a billing state and postal code", "app/models/customer.rb:58-59, 460-468"),
        ("each customers file replaces the whole set, so the next good file brings it in",
         "app/models/importer/customer_importer.rb:169-173"),
    ),
    "customer_name": (
        ("a buyer last name is 25 characters or fewer", "app/models/customer.rb:18"),
        ("each customers file replaces the whole set, so the next good file brings it in",
         "app/models/importer/customer_importer.rb:169-173"),
    ),
    "customer_code": (
        ("each customer number is used once", "app/models/customer.rb:66"),
    ),
    "file_again": (
        ("the next good file of the same kind comes in on the next run", "app/models/importer/org_importer.rb:1727-1752"),
    ),
}
# Each condition's state for the order on its row, in the same order as FIX_CONDITIONS (Kylor, 2026-11-18: a fix step
# shows only the conditions that fail or aren't known for this order; the full list goes to the support file):
#   "how"   how eCat works, not a condition the reader meets: support file only;
#   "step"  the row's own steps tell the reader to make it hold (or check it): said in the steps, not again;
#   "holds" true for the orders on these pages on the day of the reads (the check of November 18 re-derived each
#           one, evals/VERIFY_2026-11-18c.md): support file only;
#   "unknown:<pattern>"  not read for this order: printed on the row ("This only works if ...") from its pattern;
#   "support:<pattern>"  not read for this order, and not one the client can act on or check: support file only
#           (Kylor, 2026-11-19: "clients don't know admin terms");
#   "ninety" the 90-day hold: holds when every order on the row is under 90 days old on the page's day, else it fails
#           and is printed (cond.ninety).
RESEND_ST = ("holds", "how", "holds")
QBO_ST = ("step",) * 9 + ("how", "how", "step", "step", "support:cond.qbo_estimate")
ORDER_EMAIL_ST = ("how", "how")
RECOVERY_ST = ORDER_EMAIL_ST + ("step", "step", "how", "support:cond.restore_content", "how", "holds",
                                "step", "support:cond.ipad_checks", "how", "how",
                                "support:cond.save_cause", "support:cond.save_cause", "support:cond.save_cause", "ninety")
COND_STATES = {
    "qbo_resend": QBO_ST + RESEND_ST, "resend": RESEND_ST, "recovery": RECOVERY_ST,
    "warehouse": ("step", "step", "how", "step", "step") + RESEND_ST,
    "older": ("how", "step", "how", "how", "step") + RESEND_ST,
    "no_answer": ("how",) + RESEND_ST, "locked": ("step",) + RESEND_ST, "ship_to": ("step", "step") + RESEND_ST,
    "pictures": ("step", "step"), "pictures_link": ("how", "step"), "related": ("step",), "stories": ("step", "step"),
    "customer_email": ("step", "how"), "customer_state": ("step", "how"), "customer_name": ("step", "how"),
    "customer_code": ("step",), "file_again": ("how",),
}
STATE_WORDS = {"how": "how eCat works", "step": "the row's steps say it", "holds": "holds for this order",
               "unknown": "not known for this order: printed on the row", "fails": "fails for this order: printed on the row",
               "support": "not known for this order, and not one the client can act on or check: support file only "
                          "(Kylor, 2026-11-19)"}


def cond_states(key: str, as_of: str, days=None) -> list[dict]:
    """Each of a fix's conditions with its state for this row (COND_STATES) and, for one printed on the row, its
    pattern. The full list, file and line included, goes to the support file; the row prints only fails and unknown."""
    conds, states = FIX_CONDITIONS[key], COND_STATES[key]
    if len(conds) != len(states):
        raise ValueError(f"fix {key!r}: {len(conds)} conditions but {len(states)} states")
    out = []
    for (c, where), state in zip(conds, states):
        pid = None
        if state == "ninety":
            old = days is None or any((_d(as_of) - _d(x)).days >= 90 for x in days)
            state, pid = ("fails", "cond.ninety") if days is not None and old else (
                ("unknown", "cond.ninety") if days is None else ("holds", None))
        elif ":" in state:
            state, pid = state.split(":", 1)
        out.append({"condition": c, "where": where, "state": state, "pattern": pid})
    return out


CODE_LINE = re.compile(r"(\.rb|\.erb|line)\S*\s*:?\s*\d+|:\d+")


def _conds_fact(pg, key: str) -> str:
    conds = FIX_CONDITIONS[key]
    bad = [c for c, where in conds if not CODE_LINE.search(where)]
    if not conds or bad:
        raise ValueError(f"{pg.code}: fix {key!r}: a condition without its file and line: {bad or 'no conditions'}")
    return pg.fact("; ".join(f"{c} ({w})" for c, w in conds), kind="order", metric="code_behavior", source="server_code")




def _stuck_row(pg, w, erp, inputs=None, line=None, known=(), used=None) -> dict:
    """An order sent in the page's window that failed and is still waiting: the customer, the amount and the date, why
    it didn't go (eCat's own rule from server code, or the ERP's answer), this fix, and the setting if there is one."""
    raw = _erp_message(w)
    who, _always = refusal(raw)
    msg = _norm(raw) if who != "erp" else _short(raw)
    head, cites = _order_head(pg, w)
    fm = pg.fact(msg, kind="order", metric="export_error", source="live_table")
    record = _on_record(pg, known, used, "stuck_order")
    if who == "no_answer":
        return row7(pg, "attention", "row.no_answer", {"head": head, "erp": erp}, cites,
                    details=[_order_detail(pg, w)], conds="no_answer", record=record)
    said = ""
    if who == "ecat":  # the cause is server code's: the check that writes this message (REFUSALS)
        src = next(v[3] for v in REFUSALS if re.search(v[0], raw))
        cites.append(pg.fact(f"eCat didn't send it: its own rule writes this message ({src})", kind="order",
                             metric="code_behavior", source="server_code"))
        said = P.text("orders.said.ecat", msg=msg)
    details = [_order_detail(pg, w, said, [fm])]
    if "Customer number is required" in raw and erp == "QuickBooks":
        # Kylor, 2026-11-18 late (note 3): the fix is right, worded plainer; every condition Resend needs is in
        # FIX_CONDITIONS["qbo_resend"], each with its file and line
        cites = cites + [fm, pg.fact(20, kind="org", metric="limit", source="server_code"),
                         pg.fact("; ".join(f"{a} ({b})" for a, b in QBO_RESEND_NEEDS), kind="order",
                                 metric="code_behavior", source="server_code")]
        details.append(pg.p("orders.no_customer_note", cites))
        # Kylor, 2026-11-19: reps keep adding customers on the iPad, so this can't be stopped; the row says we flag every
        # new one, and names the real setting: QuickBooks emails each error email recipient on every failed try,
        # this one included (supercat_server app/services/quickbooks/order_exporter.rb:18-21, 35-38, 187-191)
        emails = int(((inputs or {}).get("settings") or {}).get("error_email_recipient_count") or 0)
        ongoing = P.text("ongoing.no_customer", emails=emails)
        return row7(pg, "attention", "row.no_customer_number",
                    {"head": head, "erp": erp, "customer": (w.get("bill_to_company_name") or "").strip(),
                     "ongoing": ongoing}, cites + ([pg.num(emails, "org", source="live_table",
                                                            scope="recipients")] if emails else []),
                    details=details, conds="qbo_resend", record=_on_record(pg, known, used, "no_customer_number"))
    if "Warehouse custom field is required" in raw:
        again, again_cites, unchecked = _warehouse_setting(pg, (inputs or {}).get("order_fields"))
        if line is not None:
            line["unchecked"] += unchecked + [pg.p("orders.warehouse_again")]
        return row7(pg, "attention", "row.warehouse", {"head": head, "erp": erp, "setting": again}, cites + [fm],
                    again_cites=again_cites, details=details, conds="warehouse", record=record)
    key, again, ongoing = "resend", "", ""
    if "Customer number is required" in raw:
        reason, fix = P.text("reason.no_customer"), P.text("fixd.no_customer", erp=erp)
        ongoing = P.text("ongoing.no_customer", emails=0)
    elif who == "ecat":
        reason, fix = P.text("reason.ecat", msg=msg), P.text("fixd.ecat", erp=erp)
    elif who == "ecat_code":
        reason, fix, key = P.text("reason.ship_to"), P.text("fixd.ship_to", erp=erp), "ship_to"
    else:
        reason, fix = P.text("reason.erp", erp=erp, msg=msg), P.text("fixd.erp", erp=erp)
    return row7(pg, "attention", "row.stuck", {"head": head, "erp": erp, "ecat": who != "erp", "reason": reason,
                                               "fix": fix, "again": again, "ongoing": ongoing}, cites + [fm],
                details=details, conds=key, record=record)


def _never_left_ipad(pg, known, used, support, unchecked) -> None:
    """Orders still on an iPad: not a line (nothing on the page can count them); said once for support."""
    unchecked.append(pg.p("page.never_left"))
    for k in _match_known(known, "orders_never_reached", "note", used):
        support.append(_say_known(pg, k))


def _headline(pg, lines) -> list[dict]:
    """Two sentences about the whole client, never one order: what needs the reader (each in a few words, the rows' own
    reasons), then how much is up to date."""
    whys = [w for ln in lines for w in ln.get("whys", [])]
    seen = Counter((k, s) for k, s, _m in whys)

    def words(kind):  # each reason once; several rows of one kind say it in the plural
        return list(dict.fromkeys(m if seen[(k, s)] > 1 else s for k, s, m in whys if k == kind))

    att, conf = words("attention"), words("confirm")
    out = []
    if att and conf:
        out.append(pg.p("headline.both", part="headline", att=att, conf=conf))
    elif att:
        out.append(pg.p("headline.attention", part="headline", att=att))
    elif conf:
        out.append(pg.p("headline.confirm", part="headline", conf=conf))
    else:
        out.append(pg.p("headline.none", part="headline"))
    ok = [ln for ln in lines if ln["status"] == "Up to date"]  # one short sentence, the page's own lines counted
    out.append(pg.p("headline.ok", [pg.num(len(ok), "load", scope="ok_all"), pg.num(len(lines), "load", "total",
                                                                                    scope="ok_all")],
                    part="headline", ok=len(ok), all=len(lines)))
    return out


def rest_heading(lines) -> str:
    """The heading over the lines with no row: counts by status word, never "need nothing" (a Not set up line can
    still matter)."""
    rest = [ln for ln in lines if not ln["rows"]]
    bits = [P.text("head.rest_bit", n=n, word=w) for w in ("Up to date", "Live", "Set at setup", "Not set up")
            if (n := sum(1 for ln in rest if ln["status"] == w))]
    return P.text("head.rest_counts", counts=bits)


def _join(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


# ------------------------------------------------------------------------------------------------ output

DIRECTION = {"in": "Coming in", "out": "Going out"}


def _lead(acc: dict) -> list[dict]:
    """The lines with a row, in the files' fixed order; on a v0.7 page Needs attention comes before Confirm, and the
    file order only breaks ties (the orchestrator's read of the L1 sample, 2026-11-18)."""
    rows = [ln for ln in acc["lines"] if ln["rows"]]
    return sorted(rows, key=lambda ln: ln["status"] != "Needs attention") if acc.get("v07") else rows


def page_text(acc: dict) -> str:
    """The page as plain text (the golden set's answer and the run record's line): the headline; the lines with a
    Needs attention or Confirm row first, each saying whether it is coming in or going out; everything else in one
    list, in the files' fixed order; what is for support; what we couldn't check; the footer with the read window."""
    out = ([DRAFT_MARK] if acc.get("draft") else []) + [" ".join(s["text"] for s in acc["headline"])]

    def show(ln):
        head = f"{DIRECTION[ln['direction']]}: {ln['file']} [{ln['status']}]"
        out.append(head + (": " + " ".join(s["text"] for s in ln["said"]) if ln["said"] else ""))
        for r in ln["rows"]:
            out.append(f"  {r['kind']}: {r['text']}")
            if r.get("on_record"):  # the run record keeps it; the client page doesn't (Kylor, 2026-11-19)
                out.append(f"    for support: {r['on_record']}")
            for s in r.get("details", []):
                out.append(f"    row details: {s['text']}")
        for s in ln["details"]:
            out.append(f"  details: {s['text']}")

    lead = _lead(acc)
    if lead:
        out.append(W("lead").upper())
        for ln in lead:
            show(ln)
    out.append(W("rest").upper() + " (" + rest_heading(acc["lines"]).split(": ", 1)[1] + ")")
    for ln in acc["lines"]:
        if not ln["rows"]:
            show(ln)
    out.append(W("support").upper())
    for s in acc["support"]:
        out.append(f"  support: {s['file'] + ': ' if s.get('file') else ''}{s['text']}")
    out.append(W("unchecked").upper())
    for s in acc["unchecked"]:
        out.append(f"  not checked: {s['file'] + ': ' if s.get('file') else ''}{s['text']}")
    out.append(acc["footer"] + " " + acc["read_from"])
    return "\n".join(out)


CSS = """:root{--bg:#fff;--fg:#1d1d1f;--mute:#6e6e73;--line:#e3e3e8;--ok:#1f7a3a;--warn:#a35a00;--bad:#b3261e;--card:#f7f7f9}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf0;--mute:#9a9aa2;--line:#2c2c31;--ok:#5cc27a;--warn:#e0a24a;--bad:#ff7b72;--card:#1c1c20}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:19px;margin:36px 0 8px;border-top:2px solid var(--line);padding-top:16px}
h3{font-size:13px;margin:18px 0 6px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
.sub,.small{color:var(--mute);font-size:13px}.head{background:var(--card);border-radius:8px;padding:12px 14px;margin:12px 0}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid var(--line);padding:8px 6px;vertical-align:top;text-align:left}
th{font-size:12px;color:var(--mute)}td:first-child{width:22%}td:nth-child(2){width:12%;font-weight:600}
.s-ok{color:var(--ok)}.s-mute{color:var(--mute)}.s-bad{color:var(--bad)}.s-ask{color:var(--warn)}
.row{border-left:3px solid var(--bad);padding:4px 10px;margin:8px 0}.row.confirm{border-left-color:var(--warn)}
.draft{color:var(--warn);margin:4px 0}.tag{font-size:12px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
details{margin:6px 0}summary{cursor:pointer;color:var(--mute);font-size:13px}details.all>summary{font-size:15px;color:var(--fg);font-weight:600}"""


def _h(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def _cls(status: str) -> str:
    return {"Up to date": "s-ok", "Set at setup": "s-mute", "Live": "s-ok", "Not set up": "s-mute", "Needs attention": "s-bad",
            "Confirm": "s-ask"}[status]


def _row7_html(r: dict) -> str:
    """A v0.7 row as a wireframe: the issue in bold, numbered steps as a list, and a Confirm row's reply choices drawn
    as two boxes and a notes box. Every control is disabled and sits in no form: nothing is wired and nothing is sent."""
    e = html.escape
    out, in_list = [], False
    lines = r["text"].split("\n")
    for i, ln in enumerate(lines):
        step = re.match(r"^\d+\. ", ln)
        if step and not in_list:
            out.append("<ol>")
            in_list = True
        if not step and in_list:
            out.append("</ol>")
            in_list = False
        if step:
            out.append(f"<li>{e(ln[step.end():])}</li>")
        elif ln.startswith("[ ] "):
            out.append(f"<div><label><input type='checkbox' disabled> {e(ln[4:])}</label></div>")
        elif ln.startswith("Notes:"):
            out.append("<div><label>Notes<br><textarea rows='2' cols='60' disabled></textarea></label></div>")
        else:
            out.append(f"<div>{'<b>' + e(ln) + '</b>' if i == 0 else e(ln)}</div>")
    if in_list:
        out.append("</ol>")
    if r["kind"] == "confirm":
        out.append("<div class='small'>A drawing of the reply to come: nothing here is sent.</div>")
    return "".join(out)


def _row_line_part(r: dict, line: str) -> str:
    """Which pattern line of a row a line of its text came from (for the face budget's report)."""
    pid = r.get("pattern") or "row"
    for prefix, part in (("Why it matters:", "part.why"), ("What to do:", "head.steps"), ("[ ] Yes", "part.yes"),
                         ("[ ] No", "box.no"), ("Notes:", "box.notes"), ("This only works if", "part.conds"),
                         ("To stop it happening again:", "part.again"), ("From now on:", "part.ongoing"),
                         ("On record:", "part.record")):
        if line.startswith(prefix):
            return part
    if re.match(r"^\d+\. ", line):
        return f"{pid}:steps {line.split('.', 1)[0]}"
    return f"{pid}:opener" if line == r["text"].split("\n", 1)[0] else f"{pid}:more"


def face_words(acc: dict) -> tuple[int, list[tuple[str, int]]]:
    """The words a client's page shows without expanding anything, as the face budget counts them (P.FACE_WORDS): the
    headline (its lead) plus the visible rows (each lead line's own sentences and its rows' text; details folded are
    not counted). Returns the total and each pattern line's words, largest first."""
    parts: list[tuple[str, int]] = [(s.get("pattern") or "headline", len(s["text"].split())) for s in acc["headline"]]
    for ln in _lead(acc):
        parts += [(s.get("pattern") or "said", len(s["text"].split())) for s in ln["said"]]
        for r in ln["rows"]:
            parts += [(f"{ln['file']} | {_row_line_part(r, x)}", len(x.split())) for x in r["text"].split("\n")]
    parts += [(s.get("pattern") or "more", len(s["text"].split())) for ln in acc["lines"] for s in more_on_file(ln)]
    return sum(n for _p, n in parts), sorted(parts, key=lambda x: -x[1])


def more_on_file(ln: dict) -> list[dict]:
    """The "More on this file" lines the client page shows: only lines the client acts on (P.MORE_ON_FILE_ACTS), at most
    P.MORE_ON_FILE of them. Every other line detail is in the support file (Kylor, 2026-11-18)."""
    return [s for s in ln["details"] if (s.get("pattern") or "") in P.MORE_ON_FILE_ACTS][:P.MORE_ON_FILE]


def page_html(accounts: list[dict], names: dict, title: str, intro: str) -> str:
    """The client page: only what the client reads and acts on (the issue, what it means, what to do). No support
    section, no "What we couldn't check", no code conditions (Kylor, 2026-11-18, LOCKED 49): those are in the support
    file (support_html)."""
    e = html.escape

    def table(lines, lead: bool) -> str:
        t = ["<table><tr><th>File</th><th>Status</th><th>" + ("What needs doing" if lead else "Where it stands") + "</th></tr>"]
        for ln in lines:
            cell = e(" ".join(s["text"] for s in ln["said"]))
            for r in ln["rows"]:
                cell += f"<div class='row {r['kind']}'>{_row7_html(r) if r.get('v07') else _h(r['text'])}"
                if r.get("details"):
                    cell += ("<details><summary>Details</summary>" +
                             "".join(f"<p class='small'>{e(s['text'])}</p>" for s in r["details"]) + "</details>")
                cell += "</div>"
            more = more_on_file(ln)
            if more:
                cell += ("<details><summary>More on this file</summary>" +
                         "".join(f"<p class='small'>{e(s['text'])}</p>" for s in more) + "</details>")
            sender = f"<br><span class='small'>{e(ln['sender'])}</span>" if ln["sender"] else ""
            t.append(f"<tr><td><span class='tag'>{DIRECTION[ln['direction']]}</span><br>{e(ln['file'])}{sender}</td>"
                     f"<td class='{_cls(ln['status'])}'>{e(ln['status'])}</td><td>{cell}</td></tr>")
        return "".join(t) + "</table>"

    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
             f"content='width=device-width,initial-scale=1'><title>{e(title)}</title><style>{CSS}</style></head><body>",
             f"<h1>{e(title)}</h1><p class='sub'>{e(intro)}</p>"]
    for acc in accounts:
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']})</h2>")
        if acc.get("draft"):
            parts.append(f"<p class='draft'><b>{e(DRAFT_MARK)}</b></p>")
        parts.append("<div class='head'>" + e(" ".join(s["text"] for s in acc["headline"])) + "</div>")
        lead = _lead(acc)
        rest = [ln for ln in acc["lines"] if not ln["rows"]]
        if lead:
            parts.append(f"<h3>{e(W('lead'))}</h3>" + table(lead, True))
        parts.append(f"<details class='all'><summary>{e(rest_heading(acc['lines']))}</summary>"
                     + table(rest, False) + "</details>")
        parts.append(f"<p class='small'>{e(acc['footer'])}</p>")
    parts.append("</body></html>")
    return "\n".join(parts)


# What is still open on each page after the last check (evals/VERIFY_2026-11-18c.md; SESSION_HANDOFF field 10), as it
# stands after the length pass of 2026-11-18: the condition items it listed are settled by the rule that a fix step
# prints only the conditions that fail or aren't known (each now has a state in COND_STATES, its file and line in the
# support file). Printed in the support file through the open.* patterns, never on the client page.
STILL_OPEN_RECORD = "evals/VERIFY_2026-11-18c.md, as settled by the length pass of November 18"
CARRIED = ("Figures aren't yet bound to their metric and period (plan/KNOWN_LIMITS.md 21).",
           "The page's lead-ins aren't patterns yet; seeded wrong cases for the three new known-line kinds aren't built.",
           "Order Recovery is only in the new Admin layout's sidebar (KNOWN_LIMITS 24 to 26).",
           "The page's headline and visible rows are over the 250-word budget (rules/test_face_budget.py lists the "
           "pattern lines).")
STILL_OPEN = {
    "L1": ("The order with no customer number: \"eCat emails the person on Admin Console → Settings → Administrative → "
           "Error email recipients each time\" rests on server code (app/services/quickbooks/order_exporter.rb:18-21, "
           "35-38, 187-191; app/views/organizations/_form.html.erb:107-111; _administrative_preferences.html.erb:1-6) "
           "and the saved count of 1 recipient; who that person is wasn't read, and no live screen was looked at.",),
    "L2": ("The Warehouse step's \"the Admin Console shows it on the order but can't edit it\" rests on the edit "
           "screen's code (app/views/orders/_form_order_info1_v2.html.erb:120-127); no live screen was looked at.",),
    "L3": (), "L4": (), "L5": (), "L6": (),
}


def _support_file_lines(acc: dict) -> list[tuple[str, str]]:
    """One client's section of the support file, as (heading or "", text) pairs, every sentence a pattern's."""
    out = [("open", P.text("open.head", record=STILL_OPEN_RECORD))]
    items = list(STILL_OPEN.get(acc["code"], ())) + list(CARRIED)
    out += [("open_item", P.text("open.item", says=s)) for s in items] or [("open_item", P.text("open.none"))]
    return out


def support_html(accounts: list[dict], names: dict, title: str) -> str:
    """The support file beside the client page (private, one section per client): the still-open list, what is for
    support, what we couldn't check, each fix step's full list of conditions with file and line and its state for the
    row's order, the line details, the reads that would add to the page, what was read first, and the footer's read
    line (Kylor, 2026-11-18: the client page carries no support section; LOCKED 49)."""
    e = html.escape
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
             f"content='width=device-width,initial-scale=1'><title>{e(title)}</title><style>{CSS}</style></head><body>",
             f"<h1>{e(title)}</h1><p class='sub'>Private, for SuperCat support and Kylor. Never shown to a client. "
             "Beside the client page of the same run.</p>"]
    kinds: dict = {}  # the drafts' catch-all messages, the same kind across clients as one situation (MSG_KINDS)
    for acc in accounts:
        for u in acc.get("unwritten") or []:
            if "kind" in u["facts"]:
                sit = u["situation"] if u["key"] != "message" else "messages with eCat's own words only"
                kinds.setdefault(u["key"], (sit, []))[1].append(u["facts"])
    if kinds:
        parts.append("<h2>Not written yet: eCat's messages by kind, across the drafts, for Kylor</h2><ol>" + "".join(
            f"<li><b>{e(sit)}</b> ({len(fs)} file{'s' if len(fs) != 1 else ''}, "
            f"{len({f['client'] for f in fs})} client{'s' if len({f['client'] for f in fs}) != 1 else ''})<ul>" + "".join(
                "<li class='small'>" + e("; ".join(f"{k}: {v}" for k, v in f.items() if k != "kind")) + "</li>"
                for f in fs) + "</ul></li>" for sit, fs in kinds.values()) + "</ol>")
    for acc in accounts:
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']})</h2>")
        if acc.get("draft"):
            parts.append(f"<p class='draft'><b>{e(DRAFT_MARK)}</b></p>")
            if acc.get("unwritten"):  # LOCKED 54(b): each situation with no pattern, with the facts it would use
                parts.append("<h3>Not written yet: situations with no pattern, for Kylor</h3><ul>" + "".join(
                    f"<li class='small'><b>{e(u['situation'])}</b>: " + e("; ".join(f"{k}: {v}" for k, v in u["facts"].items()))
                    + "</li>" for u in acc["unwritten"]) + "</ul>")
        v = acc.get("verified")
        parts.append("<p class='sub'>" + (e(f"Verified by {v['by']} on {v['on']} ({v['record']}).") if v else
                                          "Not yet verified.") + "</p>")
        if not acc.get("draft"):  # a draft was never checked, so it has no still-open list
            lines = _support_file_lines(acc)
            parts.append(f"<p><b>{e(lines[0][1])}</b></p><ul>" + "".join(f"<li>{e(x)}</li>" for _k, x in lines[1:])
                         + "</ul>")
        parts.append(f"<h3>{e(W('support'))}</h3>" + "".join(
            f"<p class='small'>{e((s['file'] + ': ') if s.get('file') else '')}{e(s['text'])}</p>" for s in acc["support"]))
        parts.append(f"<h3>{e(W('unchecked'))}</h3>" + "".join(
            f"<p class='small'>{e((s['file'] + ': ') if s.get('file') else '')}{e(s['text'])}</p>" for s in acc["unchecked"]))
        parts.append("<h3>Each fix step's conditions</h3>")
        for ln in acc["lines"]:
            for r in ln["rows"]:
                if not r.get("conditions"):
                    continue
                first = r["text"].split("\n", 1)[0]
                parts.append(f"<p class='small'><b>{e(ln['file'])}: {e(first)}</b> ({e(r['conds'])})</p><ol class='small'>"
                             + "".join(f"<li>{e(c['condition'])} ({e(c['where'])}): {e(STATE_WORDS[c['state']])}</li>"
                                       for c in r["conditions"]) + "</ol>")
        parts.append("<h3>On record, per row (tickets, emails and calls read; not on the client page)</h3>" + "".join(
            f"<p class='small'><b>{e(ln['file'])}: {e(r['text'].split(chr(10), 1)[0])}</b> {e(r['on_record'])}</p>"
            for ln in acc["lines"] for r in ln["rows"] if r.get("on_record")))
        parts.append("<h3>More on each file</h3>" + "".join(
            f"<p class='small'>{e(ln['file'])}: {e(s['text'])}</p>" for ln in acc["lines"] for s in ln["details"]))
        if acc["reads_to_ask"]:
            parts.append("<p class='small'><b>Reads that would add to it (none run; each waits on Kylor's yes):</b> "
                         + e("; ".join(r["text"] for r in acc["reads_to_ask"])) + "</p>")
        if acc.get("context_read"):
            parts.append("<p class='small'><b>Context read first:</b> " + e(acc["context_read"]) + "</p>")
        parts.append(f"<p class='small'>{e(acc['footer'])} {e(acc['read_from'])}</p>")
    parts.append("</body></html>")
    return "\n".join(parts)


# ------------------------------------------------------------------------------------------------ main

QUESTION = "Did every file come in, and did every order go out, for this client?"


def evaluate(fx: dict):
    """The golden set's entry (rules/run_rules.py, rule key IA): fx names a frozen inputs file and a context record.
    The answer is the page as text; the outcome is an alert when any line needs a look."""
    from common import ALERT, NOTHING, Result

    root = DATA_OPS.parent.parent
    inputs = json.loads((root / fx["account_inputs"]).read_text(encoding="utf-8"))
    rec = fx.get("record_inline") or load_record(fx["record"])
    acc = build(inputs, rec)
    look = any(ln["status"] in ("Needs attention", "Confirm") for ln in acc["lines"])
    n_in = sum(1 for ln in acc["lines"] if ln["direction"] == "in")
    return Result("IA", VERSION, ALERT if look else NOTHING, len(acc["lines"]), len(acc["lines"]), page_text(acc),
                  facts=[f"{n_in} files in, {len(acc['lines']) - n_in} out", f"{acc['facts']} facts, "
                         f"{acc['sentences_checked']} sentences checked"], audience="run_record")


def load_record(code: str) -> dict:
    return context_record.load(code) if hasattr(context_record, "load") else json.loads(
        (context_record.CONTEXT / f"{code}.json").read_text(encoding="utf-8"))


def compact(d: dict) -> str:
    """JSON with one line per top-level key and per list entry: small, and a diff still shows what moved."""
    out = []
    for k, v in d.items():
        if isinstance(v, list) and len(v) > 3:
            body = ",\n".join("  " + json.dumps(x, separators=(",", ":"), ensure_ascii=False) for x in v)
            out.append(f"{json.dumps(k)}: [\n{body}\n ]")
        else:
            out.append(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'), ensure_ascii=False)}")
    return "{\n " + ",\n ".join(out) + "\n}\n"


def _file_name(field: str, inputs: dict) -> tuple[str, bool]:
    """The file's name on the page (COMMUNICATION.md: the file by what's in it). A Sales Portal file for a client whose
    plans don't name the Sales Portal is named by what it brings (Kylor, 2026-11-18 late, note 4)."""
    if field in PORTAL_BY_USE and inputs.get("_portal") is not True:
        return PORTAL_BY_USE[field], True
    return FILE_NAMES.get(field, field), False


PORTAL_BY_USE = {"Portal Orders": "Order history", "Portal Invoices": "Invoice history"}


STALE_SHOWS = {"Inventory": "stock", "Customers": "the customer list", "Products": "the products"}


def _file_row(pg, line, field, cites, **slots) -> dict:
    """A file that didn't come in, or whose latest copy wasn't used: the row.file_missed situation."""
    base = {"file": line["file"], "latest": "", "when": [], "unit": "", "nightly": False,
            "shows": STALE_SHOWS.get(field, ""), "ours": line["ours"]}
    return row7(pg, "attention", "row.file_missed", dict(base, **slots), cites, conds="file_again",
                record=_on_record(pg, pg.known, None, "file_missed"))


def _known_order(known, w, kind: str, used=None) -> dict | None:
    """A known line that names this order by its amount and the day it was written (or reached eCat): what tickets and
    emails say happened to it after the saved reads (kind: done_after, done_by_hand)."""
    for k in known or ():
        ow = (k.get("explains") or {}).get(kind)
        if ow and abs(float(ow["total"]) - float(w.get("total") or 0)) < 0.005 and \
                ow["date"] in (str(_d(w["created_at"])), (k.get("explains") or {}).get("order_written", {}).get("date")):
            if used is not None:
                used.add(k["id"])
            return k
    return None


UNSAVED_WHY = ("eCat writes the submission to its audit log before it tries to save the order "
               "(app/services/orders/create.rb:44-48, 74-76); when the save fails, the errors go back to the iPad in "
               "the reply only (create.rb:50-62); a resubmission from the order screen takes the next number on the iPad "
               "(GeneratesOrderNumber.swift:18-42), and eCat asks for the next one only when an order with its UUID is "
               "already saved (app/models/order.rb:197-212, 818-833)")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default="2026-11-11")
    parser.add_argument("--raw", help="saved reads folder (default: the rerun's)")
    parser.add_argument("--freeze", action="store_true", help="write the scrubbed inputs to the repo fixtures")
    parser.add_argument("--from-fixtures", action="store_true", help="build from the scrubbed fixtures, not the reads")
    parser.add_argument("--out", help="folder for the run records and the private page")
    parser.add_argument("--codes", default=",".join(SIX))
    parser.add_argument("--day", help="the run's day in the page's file names (default: --as-of)")
    a = parser.parse_args(argv)
    day = a.day or a.as_of
    raw = Path(a.raw).expanduser() if a.raw else PRIVATE / f"live_{a.as_of}" / "rerun"
    out = Path(a.out).expanduser() if a.out else RUNS / f"import_account_{a.as_of}"
    accounts = []
    for code in a.codes.split(","):
        if a.from_fixtures:
            inputs = json.loads((FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        elif code in DRAFTS and not a.raw:  # the eight's own reads and day, whatever the six's run is
            inputs = collect(PRIVATE / f"live_{EIGHT_AS_OF}" / EIGHT_DIR, code, EIGHT_AS_OF)
        else:
            inputs = collect(raw, code, a.as_of)
        if a.freeze:
            FIXTURES.mkdir(parents=True, exist_ok=True)
            erp = next((str(ln["value"].get("erp_name")) for ln in load_record(code)["lines"]
                        if ln["section"] == "data_out" and isinstance(ln["value"], dict) and ln["value"].get("erp_name")), "")
            x = re.search(r"\bX\d+\b", erp)  # a custom exporter's code in the record (e.g. "Exporter X3")
            (FIXTURES / f"{code}.json").write_text(compact(scrub(inputs, x.group(0) if x else None)), encoding="utf-8")
        acc = build(inputs, load_record(code))
        accounts.append(acc)
        print(f"{code}: {len(acc['lines'])} lines; " + ", ".join(f"{ln['file']} {ln['status']}" for ln in acc["lines"]))
    if not a.freeze:
        out.mkdir(parents=True, exist_ok=True)
        for acc in accounts:
            (out / f"{acc['code']}.json").write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
        names_file = PRIVATE.parent / "import_account_names.json"  # the key to real names: private, never in the repo
        names = json.loads(names_file.read_text(encoding="utf-8")) if names_file.is_file() and not a.from_fixtures else {}
        ctx_file = PRIVATE.parent / "import_account_context.json"  # what was read first, per client: private
        if ctx_file.is_file() and not a.from_fixtures:
            read_first = json.loads(ctx_file.read_text(encoding="utf-8"))
            for acc in accounts:
                acc["context_read"] = read_first.get(acc["code"], "")
        page = page_html(accounts, names, "Import accounts",
                         f"Private: one page per client, only what the client reads and acts on. Built by "
                         f"rules/import_account.py v{VERSION}. Everything for support is in import_account_{day}_support.html "
                         "beside this page.")
        (out / f"import_account_{day}.html").write_text(page, encoding="utf-8")
        (out / f"import_account_{day}_support.html").write_text(
            support_html(accounts, names, "Import accounts: for support"), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
