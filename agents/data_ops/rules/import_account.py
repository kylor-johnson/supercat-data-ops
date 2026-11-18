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
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76}  # live codes; the key to names is private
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
V07_PAGES = ("L1", "L2", "L3", "L4", "L5", "L6")

# ------------------------------------------------------------------------------------------------ the wording table
# The one wording table (plan/PROCESS_REVIEW_PLAN.md §14 B): every status word, rhythm label, sender label, section
# heading and row opener on a v0.7 page comes from here, one line each, each citing the line of COMMUNICATION.md's
# "Kylor's wording calls" it rests on (rules/test_import_account.py checks each cite is in that section). A change to
# this table alone is a wording change: rebuild, the claim check, the banned-words gate and the import account test.
WORDING = {
    # status words
    "attention": ("Needs attention", "**Needs attention** only for what costs the client an order or data."),
    "confirm": ("Confirm", "**Confirm** for anything else that needs a yes"),
    "ok": ("Up to date", "**Up to date** and **Not set up** stand."),
    "unset": ("Not set up", "**Up to date** and **Not set up** stand."),
    "live": ("Live", "**\"Live\"** for a file loaded once"),
    # rhythm labels (the line's first words)
    "manual": ("Manual import; last updated {day}.", "**\"Manual import; last updated <day>\"**"),
    "last": ("Last updated {day}.", "a file that moves with products says when it last updated"),
    "loaded": ("Live: it came in once, in {month}, and nothing has changed it since.", "**\"Live\"** for a file loaded once, with when it was loaded"),
    "waits": ("A regular file is waiting on {what}.", "where known, what a regular feed is waiting on"),
    "nightly": ("Automated, nightly; it came in on {got} of the last {of} days", "Each file is judged by its own rhythm"),
    # sender labels (under a file's name): the record's plain_v07 words, which must open with one of these
    "sender_manual": ("manual import", "**\"Manual import; last updated <day>\"**"),
    # section headings
    "lead": ("Needs attention or a yes or no", "Needs attention and Confirm rows lead"),
    "rest": ("Everything else", "everything up to date collapses into one list below"),
    "support": ("For SuperCat support", "what couldn't be read goes in \"What we couldn't check\", for support"),
    "unchecked": ("What we couldn't check", "what couldn't be read goes in \"What we couldn't check\", for support"),
    # row openers
    "why": ("Why it matters: ", "Then why it matters."),
    "steps": ("What to do:", "Then the fix as numbered steps, each saying where to click."),
    "again": ("To stop it happening again: ", "**Where a setting would stop it happening again,**"),
    "record": ("On record: ", "**An open ticket on the same issue** is named on the row"),
    "none": ("nothing on record in tickets or emails (read {day}).", "the row says **\"nothing on record\"**"),
    "yes": ("Yes, this is right as it is. ", "A Confirm row draws its reply choices (yes, stop flagging it; no, fix it;"),
    "no": ("No, fix it:", "A Confirm row draws its reply choices (yes, stop flagging it; no, fix it;"),
    "notes": ("Notes: ________", "A Confirm row draws its reply choices (yes, stop flagging it; no, fix it;"),
    # inventory extras: at most one neutral line in the details
    "extras": ("This file covers more products than are in eCat; stock comes in for the ones that are in eCat.",
               "At most one neutral line in the details"),
}


def W(key: str, **kw) -> str:
    """A line of the wording table, filled in."""
    return WORDING[key][0].format(**kw) if kw else WORDING[key][0]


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
]
QUIET_WORDS = {
    "outside": "Lines for items that aren't products in eCat stay quiet (a SuperCat call, November 11). What would raise them: a "
               "product that is in eCat being skipped, or stock falling for a tenth of products.",
    "harmless": "eCat ignores these lines and the rest of the file comes in.",
    "warning_only": "eCat warns but the file comes in; what the warning changes on the Sales Portal wasn't checked.",
    "sales": "Sales history lines for item or customer codes eCat doesn't have stay quiet (a SuperCat call, November 12). "
             "What would raise them: a new kind of line, or the sales history shrinking by a tenth.",
}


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
    if not p.is_file():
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


def _v07_reads(raw: Path, org: int, status: dict) -> dict:
    """The reads Kylor allowed on 2026-11-18, where they were run for this client: its subscriptions (plan names and
    states only), and the day its HelpScout tickets and HubSpot activity were read. The ticket and email text itself
    stays private; what it showed is in the client context record as sourced known lines."""
    d = raw.parent.parent / f"live_{V07_DAY}" / "import_account"
    rows, status["subscriptions"] = _read(d, "subscriptions", org)
    out = {}
    if rows is not None:
        out["subscriptions"] = [{"plan": r["plan"].strip(), "status": r["status"], "from": r["start_date"],
                                 "to": r.get("end_date")} for r in rows]
    if (d / f"helpscout_tickets_{org}.json").is_file() and (d / f"hubspot_activity_{org}.json").is_file():
        out["context_read_on"] = V07_DAY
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
    batch = raw.parent / "import_account"  # Kylor's yes, 2026-11-13: names and unsaved orders
    names = {}
    nrows, status["product_names"] = _read(batch, "product_names", org)
    for r in nrows or []:
        names[r["item_number"]] = {"name": (r.get("long_description") or r.get("short_description") or "").strip(),
                                   "retired": bool(r.get("deleted"))}
    unsaved, status["unsaved_orders"] = _read(batch, "unsaved_orders", org)
    follows, status["follows_products"] = _follows(batch, org)
    fields, status["order_fields"] = _order_fields(batch, org)
    if fields:  # the read's window: a user who logged in on an iPad since the page's first day
        fields["since"] = str(_d(as_of) - timedelta(days=PERIOD_DAYS))
    inv = (reads["inv"] or [None])[0]
    settings = (reads["recipients"] or [None])[0]
    older, status["census"] = _census(raw, code)
    changed = [r["t"] for r in reads["px1_files"] or [] if r["kind"] == "prod" and r.get("t")]
    reads["px1_files"] = None  # only the one date is kept
    return {
        "code": code, "as_of": as_of, "version": VERSION,
        "reads": status, "text_from": text_from[:10] if text_from else None,
        "messages": table, "loads": loads, "older": older,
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


def scrub(inputs: dict) -> dict:
    """The inputs with every item number, customer number and name, order number, rep and email made a token (the
    same value always gets the same token), for the repo's frozen copies. Only string values change, and only at
    token boundaries, so counts and dates stay as read."""
    salt = inputs["code"]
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
        if row.get("export_type") and row["export_type"] not in ("Pull", "QuickBooks", "NetSuite"):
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
    plain-words gate. A sentence that fails raises: the page is never shown thinner than it was written."""

    def __init__(self, code: str, as_of: str):
        self.code, self.as_of, self.reg, self.n, self.checked = code, as_of, Registry(), 0, []
        self.v07 = code in V07_PAGES
        self.context_day = None  # the day tickets and emails were read for this client (v0.7), when they were
        self.known = []  # the client context record's known lines (v0.7 rows look up what is on record)
        self.used_known = set()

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

    def say(self, text: str, cites=(), part: str = "line", gate_as: str | None = None) -> dict:
        """A sentence with its facts, checked now. Dates in the text cite their date facts. A row (part "row") is
        written so a client's admin could read it (LOCKED 52(d)): it passes the support reader's gate and the client
        card's too, so it holds neither a second person nor "because", UTC or the import log."""
        cites = list(dict.fromkeys(cites))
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
        problems = [d["rule"] + ": " + d["detail"] for d in out.dropped] + ([f"quantifier: {q}"] if q else []) + \
                   [f"plain words: {g}" for g in gate]
        if problems:
            raise ValueError(f"{self.code}: sentence failed: {text!r}: {problems}")
        self.checked.append(text)
        return {"text": text, "cites": cites}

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
    inputs = dict(inputs, _known=known)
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
    if pg.v07:
        for line in lines:  # a count that names no issue is never the opener: it goes in the details
            if line["rows"]:
                line["details"], line["said"] = line["said"] + line["details"], []
        subs = inputs.get("subscriptions")
        if subs is not None:
            active = [s_["plan"] for s_ in subs if s_["status"] == "active"]
            if active:
                f = pg.fact(", ".join(active), kind="org", metric="known", source="live_table")
                shown = [a for a in active if not plain_words.hits(a, reader="note")]  # a plan named in a code word
                more = len(active) - len(shown)
                fm = [pg.num(more, "org", source="live_table", scope="plans_more")] if more else []
                support.append(pg.say(f"Subscriptions, read {day_words(V07_DAY)}: {_n(len(active), 'active plan')} "
                                      f"({_join(shown + ([f'{more} more'] if more else []))}).",
                                      [pg.day(V07_DAY), pg.num(len(active), "org", source="live_table", scope="plans"), f]
                                      + fm))
            else:
                unchecked.append(pg.say(f"Subscriptions, read {day_words(V07_DAY)}: 0 plans on record, so which "
                                        "products the client has couldn't be read from them; its files are listed as "
                                        "they come in.",
                                        [pg.day(V07_DAY), pg.num(0, "org", source="live_table", scope="plans")]))
            portal = has_product(subs, "portal")
            if portal is None and active and any(ln["file"].startswith("Sales Portal") for ln in lines):
                support.append(pg.say("The plans are named by tier, not by product, so the plan list doesn't say "
                                      "whether the Sales Portal is part of them; its two files are listed since they "
                                      "update nightly."))
            if portal is False:  # Kylor, 2026-11-18: a product the client doesn't have never gets a line
                gone = [ln for ln in lines if ln.get("product") == "portal"]
                lines = [ln for ln in lines if ln not in gone]
                if gone:
                    support.append(pg.say(f"The Sales Portal isn't among the client's plans (read {day_words(V07_DAY)}), "
                                          f"so {_join([ln['file'].lower() for ln in gone])} "
                                          f"{'isn' if len(gone) == 1 else 'aren'}'t listed here.", [pg.day(V07_DAY)]))
                    for k in _match_known(known, "portal history", "note", used_known):
                        support.append(_say_known(pg, k))
    for line in lines:  # each line's notes for support and what couldn't be read, said under the file's name
        support += [dict(s, file=line["file"]) for s in line["support"]]
        unchecked += [dict(s, file=line["file"]) for s in line["unchecked"]]
    unchecked.append(pg.say("How many rows each file held isn't something eCat keeps, so what came in is counted in "
                            "customers and products, not file size."))
    fr = inputs.get("follows")
    if fr:
        last_day = str(_d(fr["to"]) - timedelta(days=1))
        if any(ln.get("used_follow") for ln in lines):  # only where the page rests something on that read
            unchecked.append(pg.say(
                "eCat keeps the day a product last changed, not the day it was added, so \"added or changed\" is the "
                "closest this page can say; a product taken out and brought back counts as an old one. Products changed "
                f"after {day_words(last_day)} weren't part of that read. It ran on {day_words(fr['read_on'])}, so a "
                f"product that lacked something on {day_words(inputs['as_of'])} and got it by then reads as fine.",
                [pg.day(last_day), pg.day(fr["read_on"]), pg.day(inputs["as_of"])]))
        unseen = [LACKS[ln["unseen"]] for ln in lines if ln.get("unseen")]
        if unseen:  # round 3, 4: no second saved read counts these, and the one read's window may hold no product
            unchecked.append(pg.say(
                f"Whether there are products without {_join(unseen)} couldn't be checked. The one read that counts them "
                f"(run {day_words(fr['read_on'])}) looks only at products last changed by {day_words(last_day)}, a "
                "products update here re-dates the whole set of products, and no saved read shows how many products that "
                "read looked at.", [pg.day(fr["read_on"]), pg.day(last_day)]))
        whole = [LACKS[ln["whole"]] for ln in lines if ln.get("whole")]
        if whole:  # round 3, 8: only the files it is true of
            oldest = inputs["products_changed_from"]
            unchecked.append(pg.say(f"The earliest last change among the products is {day_words(oldest)}, after "
                                    f"{'that file' if len(whole) == 1 else 'those files'}'s last "
                                    f"update{'' if len(whole) == 1 else 's'}, so whether the products without "
                                    f"{' or '.join(whole)} are new since then can't be told.".replace("files's", "files'"),
                                    [pg.day(oldest)]))
    if pg.v07:  # every status word cites the fact its rule rests on, or the build fails (§11, lesson 4)
        for line in lines:
            status_cite(pg, line)
    headline = _headline(pg, lines)
    names = sorted({it for line in lines for it in line.get("items_named", [])})
    reads = [{"read": "product names", "what": "products: item number, name and short description for the items "
                                              "named on this page, this client only", "items": len(names),
              "waits_on": "Kylor's yes"}] if names and inputs.get("item_names") is None else []
    reads += [r for line in lines for r in line.get("reads_to_ask", [])] + [r for s in support for r in s.get("reads_to_ask", [])]
    footer = pg.say(f"This page covers {day_words(start)} to {day_words(end)}; a file's last update can be older, from "
                    f"the import history back to {day_words(_history_start(inputs))}.",
                    [pg.day(start), pg.day(end), pg.day(_history_start(inputs))])
    return {"code": inputs["code"], "as_of": as_of, "from": str(start), "version": VERSION,
            "read_from": reads_used(inputs), "footer": footer["text"],
            "v07": pg.v07,
            "verified": None,  # set by the verifier: {"by": ..., "on": ..., "record": ...} (LOCKED 45(c))
            "scrubbed": bool(inputs.get("scrubbed")), "headline": headline, "lines": lines,
            "support": support, "unchecked": unchecked,
            "reads_to_ask": reads, "known_used": sorted(used_known | pg.used_known), "facts": len(pg.reg),
            "sentences_checked": len(pg.checked)}


class StatusUncited(ValueError):
    """A status word on a v0.7 line with no fact its rule rests on."""


def status_cite(pg, line: dict) -> dict:
    """The status word on a v0.7 line, said through say() with the facts its rule rests on (plan/PROCESS_REVIEW_PLAN.md
    §11, lesson 4): Needs attention and Confirm rest on their rows' facts; a file coming in that is Up to date or Live
    rests on its rhythm (the context record's rhythm line, with its source: the record or server code) and what came in
    against it; a line going out rests on the facts it states (counts read, the record's line). A status with no such
    cite raises StatusUncited: the page is never built with a status that rests on nothing."""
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
    said = pg.say(f"{word}.", rests, part="status")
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
    b13 = [w for k, w in (("product_names", "product names"), ("unsaved_orders", "unsaved orders, by order")) if r.get(k) == "ok"]
    b17 = [w for k, w in (("order_fields", "the order fields and the user groups they are assigned to"),
                          ("follows_products", "products added or changed since each file's last update")) if r.get(k) == "ok"]
    text = f"Built from the saved reads of {day_words(inputs['as_of'])}"
    if b13:
        text += f", the reads of {BATCH_DAY} ({_join(b13)})"
    if b17:
        text += f" and the reads of {V06_DAY} ({_join(b17)})"
    if r.get("subscriptions") == "ok" or inputs.get("context_read_on"):  # the v0.7 reads, where they were run
        b18 = (["subscriptions"] if r.get("subscriptions") == "ok" else []) + (
            ["tickets and emails"] if inputs.get("context_read_on") else [])
        text += f", and the reads of {day_words(V07_DAY)} ({_join(b18)})"
    return text + ". No reads since."


def steps_of(fix: str) -> list[str]:
    """A fix written as one sentence, as numbered steps (Kylor, 2026-11-18: "the fix as numbered steps"): split where
    it says "then", each step a sentence of its own."""
    parts = re.split(r";\s+then\s+|,\s+then\s+|\.\s+Then\s+|;\s+(?=[a-z])", fix.strip())
    out = []
    for p_ in parts:
        p_ = p_.strip().rstrip(".")
        if p_:
            out.append(p_[:1].upper() + p_[1:] + ".")
    return out


def row(pg, wrong: dict, why: str, fix: str, why_cites=(), fix_cites=(), *, again: str | None = None, again_cites=(),
        details=(), short: str = "", many: str = "", about: str | None = None, steps=None, conds: str | None = None) -> dict:
    """A row under a line, for the client's admin (LOCKED 45(a), 52(d)): what's wrong in one plain sentence, why it
    matters, how to fix this one, and, where a setting would stop it happening again, that setting. Order numbers, reps
    and import messages sit in the row's details. Each part is checked. On a v0.7 page it is a v0.7 row: the issue, why
    it matters, the fix as numbered steps, and what tickets and emails hold on it (about: its on-record key)."""
    if pg.v07:
        return row7(pg, "attention", wrong["text"], why, list(wrong["cites"]) + list(why_cites) + list(fix_cites),
                    steps=steps or steps_of(fix), again=again, again_cites=again_cites,
                    record=_on_record(pg, pg.known, None, about), details=details, short=short, many=many,
                    conds=conds)
    w = pg.say(why, list(why_cites), part="row")
    f = pg.say("How to fix it: " + fix, list(fix_cites), part="row")
    text = "What's wrong: " + wrong["text"] + "\nWhy it matters: " + w["text"] + "\n" + f["text"]
    parts, cites = ["wrong", "why", "fix"], wrong["cites"] + w["cites"] + f["cites"]
    if again:
        a = pg.say("To stop it happening again: " + again, list(again_cites), part="row")
        text, parts, cites = text + "\n" + a["text"], parts + ["again"], cites + a["cites"]
    return {"kind": "attention", "text": text, "cites": cites, "parts": parts, "details": list(details), "short": short,
            "many": many}


def confirm(pg, see: dict, ask: str, yes: str, no: str, cites=(), *, details=(), short: str = "") -> dict:
    """A Confirm row (LOCKED 52(b)): what we see, a yes or no the client can answer, and what happens on each."""
    q = pg.say("Confirm: " + ask[:1].upper() + ask[1:], list(cites), part="row")
    y = pg.say("If yes: " + yes, list(cites), part="row")
    n = pg.say("If no: " + no, list(cites), part="row")
    return {"kind": "confirm", "text": "What we see: " + see["text"] + "\n" + q["text"] + "\n" + y["text"] + "\n" + n["text"],
            "cites": see["cites"] + list(cites), "parts": ["see", "ask", "yes", "no"], "details": list(details),
            "short": short}


def _on_record(pg, known, used, about: str) -> tuple[str, list]:
    """What tickets and emails hold on a row's issue (v0.7, call 7 and 9): the sourced known line for it, or "nothing
    on record"; never that nobody asked. When they weren't read for this client, it says so."""
    if not pg.context_day:
        return "tickets and emails weren't read for this page.", []
    day = pg.day(pg.context_day)
    for k in known or ():
        if about and (k.get("explains") or {}).get("on_record") == about:
            if used is not None:
                used.add(k["id"])
            pg.used_known.add(k["id"])
            return k["says"], [day, pg.fact(k["says"], kind="org", metric="known", source="context_record")]
    return W("none", day=day_words(pg.context_day)), [day]


def row7(pg, kind: str, issue: str, why: str, cites=(), *, more=(), steps=(), again: str | None = None, again_cites=(),
         yes: str | None = None, record=("", ()), details=(), short: str = "", many: str = "",
         conds: str | None = None) -> dict:
    """A v0.7 row (Kylor, 2026-11-18): the issue itself in the first sentence, then why it matters, then the fix as
    numbered steps that say where to click. A Confirm row draws its reply choices: a box for "yes, this is right, stop
    flagging it", a box for "no, fix it" with its steps, and a notes box. Drawn only: nothing is wired or sent. An
    open ticket on the same issue is named on the row, or "nothing on record". Every sentence is checked."""
    cites = list(cites)

    def s(text):
        return pg.say(text, cites, part="row")["text"]

    if conds is not None:  # the fix's full list of conditions in server code, each with its file and line
        cites.append(_conds_fact(pg, conds))
    out, parts = [s(issue)] + [s(m) for m in more], ["issue"]
    out.append(s(W("why") + why))
    parts.append("why")
    numbered = [f"{i}. " + pg.say(t, cites, part="row", gate_as=f"{i}. {t}")["text"] for i, t in enumerate(steps, 1)]
    if kind == "attention":
        out += [W("steps")] + numbered
        parts.append("steps")
    else:
        # the drawn box is not part of the checked sentence (the claim check reads "[ ]" as a status tag)
        out += ["[ ] " + s(W("yes") + yes), "[ ] " + W("no")] + numbered + [W("notes")]
        parts += ["yes", "no", "notes"]
    if again:
        out.append(pg.say(W("again") + again, cites + list(again_cites), part="row")["text"])
        parts.append("again")
    text, rc = record
    cites += list(rc)
    out.append(s(W("record") + text))
    parts.append("record")
    return {"kind": kind, "text": "\n".join(out), "cites": cites, "parts": parts, "details": list(details),
            "short": short, "many": many, "v07": True, "conds": conds}


def _add_row(line: dict, r: dict) -> None:
    """A row under its line; the line's status follows its rows (Needs attention before Confirm). A v0.7 row's fix
    steps rest on their full list of conditions in server code (FIX_CONDITIONS): a row without one is refused."""
    if r.get("v07") and not r.get("conds"):
        raise ValueError(f"{line['file']}: a v0.7 row whose fix steps name no list of conditions: {r['text'][:80]!r}")
    line["rows"].append(r)
    line["rows"].sort(key=lambda v: v["kind"] != "attention")  # what's wrong before what's asked
    if r["kind"] == "attention" or line["status"] != "Needs attention":
        line["status"] = "Needs attention" if r["kind"] == "attention" else "Confirm"
    if r.get("short"):
        line.setdefault("whys", []).append((r["kind"], r["short"], r.get("many") or r["short"]))


ROW_WHY = {
    "email_invalid": "Reps can't see or order for {that} on the iPad until {it} come{s} in.",
    "name_too_long": "Reps can't see or order for {that} on the iPad until {it} come{s} in.",
    "state_blank": "Reps can't see or order for {that} on the iPad until {it} come{s} in.",
    "code_taken": "The second line for that customer number is skipped, so whatever it held (another ship-to) isn't "
                  "on the iPad.",
    "listed_twice": "eCat warns the stock shown on the iPad may be wrong for those items.",
    "no_item_number": "Those lines bring nothing in.",
    "second_file_item": "Those lines bring nothing in, so what they carried for those items isn't on the iPad.",
    "wrong_columns": "Those lines bring nothing in.",
    "header_blank": "The column under the blank heading isn't read.",
    "picture_name": "Those products show without that picture on the iPad.",
    "no_category": "They show under Other on the iPad, not in their own category.",
    "custom_field_missing": "What eCat keeps for those custom fields on the products in that file wasn't checked.",
    "other": "What this changes isn't something the import messages say.",
}
ROW_FIX = {
    "email_invalid": "correct the buyer email for {that} where the {file} file comes from; the next file brings {it} "
                     "in.",
    "name_too_long": "shorten the buyer last name for {that} where the {file} file comes from; the next file brings "
                     "{it} in.",
    "state_blank": "add the billing state for {that} where the {file} file comes from; the next file brings {it} in.",
    "code_taken": "take the repeated customer number out of the customers file, or give the second line its own "
                  "number.",
    "listed_twice": "take the repeated lines out of the inventory file.",
    "no_item_number": "give each line its item number in the products file.",
    "second_file_item": "add those items to the main products file, or take their lines out of the second file.",
    "wrong_columns": "correct those lines so each has the same columns as the heading row.",
    "header_blank": "give the column a heading in the file, or take it out.",
    "picture_name": "correct the picture name in the products file.",
    "no_category": "give each a category in the products file.",
    "custom_field_missing": "add the custom field columns to the products file, or ask SuperCat support to take out "
                            "the custom fields no longer used.",
    "other": "ask SuperCat support to read those lines in the file.",
}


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
    return pg.say("Known: " + k["says"], [fid], part="known")


RHYTHM_WORDS = {"day": "nightly", "twice_a_day": "twice a day", "week": "weekly", "month": "monthly",
                "hour": "through the day"}
LACKS = {"story": "a story", "picture": "a main picture", "stock": "a stock number", "price": "a price"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def _in_line(pg, inputs, rec, ln, loads, start, end, known, used) -> dict:
    """One file coming in, judged against its own rhythm (LOCKED 52(a))."""
    field, val = ln["field"], ln["value"]
    name = FILE_NAMES.get(field, field)
    r = val.get("rhythm") or {}
    kind = r.get("kind") or "by_hand"
    assert kind in RHYTHMS, kind
    mine = sorted((ld for ld in loads if ld["feed"] == field), key=lambda x: x["at"])
    last = r.get("last") or file_last(inputs, field)
    line = _line("in", name, (pg.v07 and val.get("plain_v07")) or val.get("plain") or val["schedule"], "Up to date", kind)
    line["product"] = PRODUCT_OF.get(field)
    mover = str(val.get("mover", ""))
    line["ours"] = "SuperCat" in mover and "client" not in mover.split("SuperCat")[0]
    # the rhythm this line's status rests on: the record line's own words, its source (LOCKED 52(a); §11 lesson 4)
    line["rests"].append(pg.fact(r.get("rests_on") or val.get("schedule") or kind, kind="feed", metric="rhythm",
                                 source=r.get("source") or "context_record"))
    if kind == "set_at_setup" and not mine:
        y, m = (int(v) for v in r["setup_month"].split("-"))
        month = pg.fact(f"{MONTHS[m - 1]} {y}", kind="load", metric="date", source="context_record")
        cites = [month, pg.fact(y, kind="load", metric="year", source="context_record")]
        if pg.v07:  # Kylor, 2026-11-18: "Set at setup" is "Live", with when it was loaded (LOCKED 53(a))
            line["status"] = W("live")
            line["said"].append(pg.say(W("loaded", month=f"{MONTHS[m - 1]} {y}"), cites))
            if r.get("waits_on"):
                line["said"].append(_record_says(pg, W("waits", what=r["waits_on"])))
        else:
            line["status"] = "Set at setup"
            line["said"].append(pg.say(f"Set at setup in {MONTHS[m - 1]} {y}; nothing has changed it since.", cites))
        line["rests"] += cites
    elif kind == "automated":
        _automated(pg, inputs, rec, ln, mine, line, r, start, end, known, used)
    else:
        how = "Follows products" if kind == "follows_products" else "Sent by hand"
        if val.get("effect") == "not_a_feed":
            how = "Run by hand"
        if last and pg.v07:  # Kylor, 2026-11-18: "sent by hand" means nothing to a client; "follows products" goes
            fd = pg.day(last)
            line["said"].append(pg.say(W("manual", day=day_words(last)) if kind == "by_hand" else
                                       W("last", day=day_words(last)), [fd]))
            line["rests"].append(fd)
        elif last:
            line["said"].append(pg.say(f"{how}; last update {day_words(last)}.", [pg.day(last)]))
        else:
            line["said"].append(pg.say(f"{how}."))
            line["unchecked"].append(pg.say("When it was last updated isn't in the import history."))
    if pg.v07 and val.get("unchecked"):  # what the record says the reads can't show about this file
        line["unchecked"].append(_record_says(pg, val["unchecked"]))
    _follow(pg, inputs, field, line, last)
    _count_sentence(pg, inputs, field, line)
    _known_notes(pg, known, field, line, used)
    _messages(pg, inputs, field, mine, line, known, used)
    return line


STALE_WHY = {"Inventory": "The iPads show stock as of the last file that came in.",
             "Customers": "The iPads show the customer list as of the last file that came in.",
             "Products": "The iPads show the products as of the last file that came in."}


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
    fix = ("SuperCat runs this job: support finds why it stopped and runs it again." if line["ours"] else
           "send the file again from where it comes from; the next good file brings everything in.")
    why = STALE_WHY.get(field, f"What eCat shows for {name.lower()} is as of the last file that came in.")
    if every in ("week", "month"):
        hist = [ld for ld in inputs["loads"] if ld["feed"] == field and not ld["fatal"]]
        first_seen = min((_d(ld["at"]) for ld in hist), default=end)
        slots = [s for s in _slots(every, end) if s[1] >= first_seen]
        missed = [s for s in slots if not any(s[0] <= _d(ld["at"]) <= s[1] for ld in hist)]
        unit = every
        got = len(slots) - len(missed)
        gf, sf = pg.num(got, "load"), pg.num(len(slots), "load", "total")
        line["rests"] += [gf, sf]
        line["said"].append(pg.say(
            f"Automated, {RHYTHM_WORDS[every]}; it came in on {got} of its last {len(slots)} {unit}s.", [gf, sf]))
        if slots and (slots[-1] in missed or len(missed) > 1):
            when = dates_words([s[0] for s in missed])
            _add_row(line, row(pg, pg.say(f"The {name.lower()} file didn't come in for the {unit}s starting {when}.",
                                          pg.days_fact([s[0] for s in missed]), part="row"), why, fix,
                               short=f"the {name.lower()} file didn't come in", conds="file_again", about="file_missed"))
        return
    if every in ("hour", "twice_a_day"):
        days = [end - timedelta(days=i) for i in range(LAST_EXPECTED)][::-1]
        have = {_d(ld["at"]) for ld in good}
        missed = [d for d in days if d not in have]
        failed_now = bool(mine) and mine[-1]["fatal"]
        all_days = sorted({_d(ld["at"]) for ld in mine})
        if mine:
            hc = [pg.num(len(days) - len(missed), "load"), pg.num(len(days), "load", "total"), pg.day(mine[-1]["at"])]
            line["rests"] += hc
            line["said"].append(pg.say(
                f"Automated, {RHYTHM_WORDS[every]}; it came in on {len(days) - len(missed)} of the last {len(days)} days, "
                f"the last on {day_words(mine[-1]['at'])}.", hc))
            line["details"].append(pg.say(f"{_n(len(mine), 'update')} on {_n(len(all_days), 'day')} from "
                                          f"{day_words(start)} to {day_words(end)}.",
                                          [pg.num(len(mine), "load"), pg.num(len(all_days), "load", scope="days"),
                                           pg.day(start), pg.day(end)]))
        else:
            line["said"].append(pg.say(f"Automated, {RHYTHM_WORDS[every]}."))
        if not mine or end in missed or len(missed) > 1 or failed_now:
            what = (f"The latest {name.lower()} file, on {day_words(mine[-1]['at'])}, wasn't used" if failed_now and mine
                    else f"The {name.lower()} file didn't come in on {dates_words(missed)}" if missed
                    else f"The {name.lower()} file hasn't come in")
            _add_row(line, row(pg, pg.say(what + ".", ([pg.day(mine[-1]["at"])] if failed_now and mine else
                                                       pg.days_fact(missed)), part="row"), why, fix,
                               short=f"the {name.lower()} file didn't come in", conds="file_again", about="file_missed"))
        return
    # every day: counted at its nightly hour (the record's usual time); an update at another hour that day still
    # brings the whole file, so the night is a detail, not a miss (rulings B, Nov 17; LOCKED 52(a))
    watch = max(_d(rule["watch_from"]), start) if rule.get("watch_from") else start
    expect = [watch + timedelta(days=i) for i in range((end - watch).days + 1)]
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
    line["said"].append(pg.say(W("nightly", got=got7, of=len(last7))
                               + (f" (nothing came {dates_words(gone7)})." if gone7 else "."),
                               [f7, a7] + pg.days_fact(gone7)))
    failed_now = bool(mine) and mine[-1]["fatal"]
    if end in nothing or len(gone7) > 1 or failed_now:
        what = (f"The latest {name.lower()} file, on {day_words(mine[-1]['at'])}, wasn't used" if failed_now else
                f"The nightly {name.lower()} file didn't come in on {dates_words(gone7)}")
        _add_row(line, row(pg, pg.say(what + ".", [pg.day(mine[-1]["at"])] if failed_now else pg.days_fact(gone7),
                                      part="row"), why, fix, short=f"the {name.lower()} file didn't come in", conds="file_again", about="file_missed"))
    # the details: every night since the watch date, each missed night dated
    got = len(expect) - len(missed)
    text = f"From {day_words(watch)} to {day_words(end)} it came in at its nightly hour on {got} of {len(expect)} nights."
    cites = [pg.num(got, "load"), pg.num(len(expect), "load", "total"), pg.day(watch), pg.day(end)]
    later = [d for d in missed if len(off.get(d, [])) == 1]
    if missed:
        bits = []
        other = [d for d in missed if d in off and d not in later]
        if nothing:
            bits.append(f"Nothing came {dates_words(nothing)}")
            cites += pg.days_fact(nothing)
        if other:
            bits.append(f"on {dates_words(other)} the nightly file didn't come, but updates came at other hours")
            cites += pg.days_fact(other)
        for d in later:
            hr = _local(off[d][0]["at"]).hour
            part = "morning" if hr < 12 else "afternoon" if hr < 18 else "evening"
            bits.append(f"{day_words(d)}'s {'files' if bundle else 'file'} came in the {part} instead of overnight")
            cites += pg.days_fact([d])
        text += " " + "; ".join(bits) + "."
    if missed or got != len(last7):
        line["details"].append(pg.say(text, cites))
    after = [d for d in nothing if d + timedelta(days=1) in on_time]
    if after and val.get("effect") in ("replace", "replace_unless_delta"):
        line["details"].append(pg.say(f"The next night's file came in after {dates_words(after)}, and each file "
                                      "replaces the whole set.", pg.days_fact(after)))
    ks = _match_known(known, field, "missed", used)
    explained = {_d(x) for k in ks for x in k["explains"]["missed"]}
    for k in ks:
        own = [d for d in missed if d in {_d(v) for v in k["explains"]["missed"]}]
        back = min((d for d in on_time if own and d > max(own)), default=None)
        if k.get("cause") and own and back:  # this file's own nights, never the job's as a whole
            text = (f"Known: {k['cause']}; this file's nightly run didn't come at its hour on {dates_words(own)} and came "
                    f"back on {day_words(back)}.")
            line["details"].append(pg.say(text, [pg.fact(k["cause"], kind="org", metric="known", source="context_record")]
                                          + pg.days_fact(own + [back]), part="known"))
        elif own or not k.get("cause"):
            line["details"].append(_say_known(pg, k))
    unexplained = [d for d in missed if d not in explained]
    if unexplained:
        line["unchecked"].append(pg.say(f"Why the nightly run of {dates_words(unexplained)} was missed isn't shown by "
                                        "what we read.", pg.days_fact(unexplained)))
    if end in missed and end in off:  # the day counts as in (stock was updated); how it came in is for support
        hours = [_local(ld["at"]).hour for ld in off[end]]
        part = "morning" if max(hours) < 12 else "afternoon" if max(hours) < 18 else "day"
        line["support"].append(pg.say(
            f"The nightly run of {day_words(end)} didn't come at its hour; {_n(len(off[end]), 'update')} came later that "
            f"{part}, so the day counts as in.", [pg.day(end), pg.num(len(off[end]), "load", scope="latest_off")]))
    if usual:
        extra = [ld for ld in mine if _d(ld["at"]) >= watch and _off_schedule(ld["at"], usual) and _d(ld["at"]) not in later]
        if extra:
            xd = sorted({_d(ld["at"]) for ld in extra})
            line["support"].append(pg.say(
                f"Not in our notes: since {day_words(watch)} it also came in {_n(len(extra), 'time')} outside the "
                f"nightly run, on {dates_words(xd)}. Who sends those isn't recorded.",
                [pg.num(len(extra), "load"), pg.day(watch)] + pg.days_fact(xd)))


def _follow(pg, inputs, field, line, last) -> None:
    """A follows-products file (or one set at setup) needs attention only when products added since its last update
    lack what it brings (LOCKED 52(a)); the read of November 17 says how many may have been added since and lack it."""
    what = BRINGS.get(field)
    if not what or line["rhythm"] not in ("follows_products", "set_at_setup"):
        return
    fr = inputs.get("follows")
    if not fr:
        line["unchecked"].append(pg.say(f"Whether products added since its last update lack {LACKS[what]} wasn't read."))
        return
    n, day = fr["gaps"][what], fr["days"][what]
    oldest = inputs.get("products_changed_from")
    whole = bool(oldest and last and oldest > last[:19])  # every product changed since: the id test proves none old
    v07_all = pg.v07 and what == "picture" and bool(inputs.get("no_main_picture"))
    if v07_all:  # Kylor, 2026-11-18: products without a main picture are a Confirm on every page, new or not (53(b))
        whole = True
    if whole and what == "picture" and not (inputs.get("no_main_picture") or []) and inputs.get("products"):
        # the picture read of the as-of day alone: every product shows a main picture (round 3, 5)
        line["said"].append(pg.say(f"No product added since then lacks {LACKS[what]}.",
                                   [pg.num(0, "item", source="live_table", scope="no_picture")]))
        return
    if n == 0 and not (whole and what == "picture"):
        # The November 17 read looks only at products last changed by the saved reads' last day. Where every products
        # update re-dates every product, its zero is forced by that window and says nothing (round 3, 2 to 4): the
        # sentence stays only where the read returned something for this client, so it did look at its products.
        if not whole and sum(fr["gaps"].values()) > 0:
            line["said"].append(pg.say(f"No product added since then lacks {LACKS[what]}.",
                                       [pg.num(0, "item", source="live_table", scope=f"gap_{what}")]))
            line["used_follow"] = True
        else:
            line["unseen"] = what  # said once per page under What we couldn't check; never a status of its own
        return
    rows = [r for r in fr["rows"] if what in r["lacks"]]
    ours = line.get("ours")
    since = f"since the last {line['file'].lower()} update ({day_words(day)})"
    if whole and what == "picture":  # the names and the count from one read: the picture read of the as-of day
        missing, total = list(inputs.get("no_main_picture") or []), len(inputs.get("products") or [])
        if not missing:
            return
        shown, codes, n = [pg.label(i) for i in missing[:8]], missing[:8], len(missing)
        cites = [pg.num(n, "item", source="live_table", scope="no_picture"),
                 pg.num(total, "item", "total", source="live_table")]
        lead = f"{n:,} of the {total:,} products are without a main picture"
    else:
        shown = [f'"{r["name"]}" ({r["item"]})' if r["name"] else r["item"] for r in rows[:6]]
        codes = [r["item"] for r in rows[:6]]
        fn, fd = pg.num(n, "item", source="live_table", scope=f"gap_{what}"), pg.day(day)
        if whole:
            cites = [fn, pg.num(fr["active"], "item", "total", source="live_table", scope="follows_active")]
            lead = f"{n:,} of the {fr['active']:,} products are without {LACKS[what]}"
        else:
            cites = [fn, fd]
            lead = f"{n:,} products added or changed {since} are without {LACKS[what]}"
            early = [ld for ld in inputs["loads"] if ld["feed"] == "Products" and last and ld["at"][:10] == day and ld["at"] < last]
            if early:  # the read's day starts at midnight: a products update earlier that day is counted too
                line["unchecked"].append(pg.say(f"The products update earlier on {day_words(day)}, before this file's "
                                                "last update, is counted in that number too.", [pg.day(day)]))
    if whole and not v07_all:
        line["whole"] = what  # said once per page, under What we couldn't check (build())
    if not (whole and what == "picture"):
        line["used_follow"] = True  # the count is the November 17 read's
    names = (": " + ", ".join(shown) + (f" and {n - len(shown):,} more" if n > len(shown) else "")) if shown else ""
    cites += [pg.code_(c) for c in codes + shown] + (
        [pg.num(n - len(shown), "item", source="live_table", scope=f"gap_more_{what}")] if shown and n > len(shown) else [])
    line["items_named"] += codes
    if what == "stock":  # a file set at setup: the count is a detail
        line["details"].append(pg.say(lead.replace("are without a stock number", "have no stock number") + ".", cites[:2]))
    elif what == "story" and pg.v07:  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
        _add_row(line, row7(pg, "confirm", f"{lead} on the iPad{names}.",
                            "A rep who opens one of them on the iPad sees no story text for it.", cites,
                            yes="These products won't be flagged again.",
                            steps=(["Send SuperCat the story text for them, by item number; SuperCat builds the "
                                    "stories file and adds them. They show on the iPad after the next stories update."]
                                   if ours else
                                   ["Add them to the stories file, by item number, with their text.",
                                    "Send the stories file by FTP. They show on the iPad after that update."]),
                            record=_on_record(pg, pg.known, None, "stories"), conds="stories",
                            short="whether the products without a story should have one"))
    elif what == "story":
        see = pg.say(f"{lead} on the iPad{names}.", cites, part="row")
        _add_row(line, confirm(pg, see, "should these products have a story?",
                               ("send the story text for them; SuperCat builds this file and adds them."
                                if ours else "add them to the stories file and send it; the stories come in with it."),
                               "nothing to do; they stay without a story.",
                               short="whether the products without a story should have one"))
    else:
        thing = {"picture": "main picture", "price": "price"}[what]
        wrong = pg.say(f"{lead}{names}.", cites, part="row")
        why = ("They show without a picture on the iPad." if what == "picture" else
               "Reps see no price for them on the iPad.")
        fix = (("send the pictures for these products, as files or links; SuperCat uploads pictures for this client."
                if ours else "upload their pictures to the FTP pictures folder, each named the way the products file "
                             "names it.") if what == "picture" else
               "add them to the price list and upload it again; the next products update brings the prices in.")
        if pg.v07 and what == "picture":  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
            steps = (["Send SuperCat the pictures for these products, as files or web links, named by item number.",
                      "SuperCat uploads them; they show on the iPad after the next pictures update."] if ours else
                     ["Upload their pictures to the FTP pictures folder, each named the way the products file names "
                      "it (capitals don't matter). They show on the iPad after the next pictures update."])
            _add_row(line, row7(pg, "confirm", f"{lead} on the iPad{names}.",
                                "A rep who opens one of them on the iPad sees it without a picture.", cites,
                                yes="These products won't be flagged again.", steps=steps,
                                record=_on_record(pg, inputs.get("_known"), None, "pictures"), conds="pictures",
                                short="whether the products without a main picture are right as they are"))
            return
        _add_row(line, row(pg, wrong, why, fix, short=f"products without a {thing}", conds="file_again"))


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
        out.append(pg.say(f"There are {inputs['customers_now']:,} customers on the iPads now.", [n]))
    products = inputs.get("products")
    if what == "products" and products is not None:
        n = pg.num(len(products), "item", source="live_table")
        out.append(pg.say(f"{len(products):,} products are on the iPads.", [n]))
    if what == "stock" and products is not None and inputs.get("with_stock_row") is not None:
        have, total = inputs["with_stock_row"], len(products)
        a, b, c = (pg.num(have, "item", source="live_table"), pg.num(total, "item", "total", source="live_table"),
                   pg.num(total - have, "item", source="live_table", scope="no_stock"))
        out.append(pg.say(f"{have:,} of the {total:,} products get a stock number, and {total - have:,} "
                          "don't.", [a, b, c]))
    if what == "pictures" and products is not None:
        missing = inputs["no_main_picture"]
        a = pg.num(len(products) - len(missing), "item", source="live_table")
        b = pg.num(len(products), "item", "total", source="live_table")
        text = f"{len(products) - len(missing):,} of the {len(products):,} products show a main picture."
        cites = [a, b]
        if missing and len(missing) <= 10 and not line["rows"]:  # a row above already names them
            shown = [pg.label(x) for x in missing]
            text += f" {_count_words(len(missing))} don't: {', '.join(shown)}."
            cites += [pg.code_(x) for x in missing + shown] + [pg.num(len(missing), "item", source="live_table",
                                                                       scope="no_picture")]
            line["items_named"] += missing
        elif missing:
            text += f" {len(missing):,} don't."
            cites.append(pg.num(len(missing), "item", source="live_table", scope="no_picture"))
        out.append(pg.say(text, cites))


def _n(n: int, one: str, many: str | None = None) -> str:
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


def _over(n_lines: int, n_files: int) -> str:
    return f"{_n(n_lines, 'line')} over {_n(n_files, 'update')}"


def _count_words(n: int) -> str:
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine",
             10: "Ten"}
    return words.get(n, str(n))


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
            bits.append(f"{lines_n:,} lines didn't come in")
        if whole:
            cites.append(pg.num(whole, "load", scope="whole"))
            bits.append(f"{whole} files weren't used at all")
        if warns:  # unread is not fine: a warning nobody read never leaves the file "Flowing" (ruling C, Nov 17)
            cites.append(pg.num(warns, "feed", "warnings"))
            bits.append(f"eCat gave {warns:,} {'warning' if warns == 1 else 'warnings'}")
        if bits:  # unread is not fine, and not a status either (LOCKED 52(b)): judged by what came in, the gap said
            what = "Why isn't known" if (lines_n or whole) else "What they say isn't known"
            line["unchecked"].append(pg.say(_cap(" and ".join(bits)) + f". {what}: the import messages couldn't be "
                                            "read.", cites))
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
        if key == "not_a_product" and pg.v07:
            line["details"].append(pg.say(W("extras")))
            return
        if key == "not_a_product":
            on = sorted(i for i in g["items"] if i in products)
            items = len(g["items"])
            fi = pg.num(items, "item", scope="outside")
            text = (f"{items:,} different items in these files aren't products in eCat, so their lines are skipped "
                    f"({_over(n_lines, n_files)}).")
            line["details"].append(pg.say(text, [fi, fl, ff]))
            step = _level_change(mine, key, field)
            if step:
                c, since, before, lo, hi = step
                span = f"{lo:,}" if lo == hi else f"{lo:,} to {hi:,}"
                line["details"].append(pg.say(
                    f"Each full update since {day_words(since)} has listed {span} of them; before that it was "
                    f"{before:,} or fewer.", [pg.num(lo, "item", scope="level_low"), pg.num(hi, "item", scope="level_high"),
                                             pg.day(since), pg.num(before, "item", scope="level_before")]))
            if on:
                fo = pg.num(len(on), "item", scope="now_products")
                line["details"].append(pg.say(
                    f"{len(on)} of them are products now, added after the update that skipped them: "
                    f"{', '.join(pg.label(x) for x in on[:8])}{' and others' if len(on) > 8 else ''}.",
                    [fo] + [pg.code_(x) for x in on[:8]] + [pg.code_(pg.label(x)) for x in on[:8]]))
                line["items_named"] += on[:8]
            line["support"].append(_record_says(pg, QUIET_WORDS["outside"]))
        elif key == "unknown_column":
            cols = sorted(g["items"])
            line["details"].append(pg.say(f"A column eCat doesn't use ({', '.join(cols)}) is skipped, and the rest of "
                                          f"the file comes in ({_over(n_lines, n_files)}).",
                                          [fl, ff] + [pg.code_(c) for c in cols]))
        else:
            what = _plain(key, g)
            quote = ([pg.fact(g.get("last_text") or next(iter(g["texts"])), kind="feed", metric="refusal_line"),
                      pg.day(g["last_at"])] if '"' in what else [])
            (line["unchecked"] if g["quiet"] == "warning_only" else line["details"]).append(
                pg.say(f"{what} ({_over(n_lines, n_files)}). {QUIET_WORDS[g['quiet']]}", [fl, ff] + quote + [
                    pg.fact(QUIET_WORDS[g["quiet"]], kind="org", metric="known", source="context_record")]))
        return
    if g["whole"]:
        files, recovered = _recovery(mine, g)
        fr = pg.num(recovered, "load", scope="recovered")
        ftot = pg.num(files, "load", "total", scope="recovered")
        cols = sorted({i for i in g["items"]})
        shown = cols if len(cols) <= 10 else cols[:9]
        what = ("were empty" if key == "empty_file" and files > 1 else "was empty" if key == "empty_file" else
                "came without the columns eCat needs" + (f" ({len(cols)} of them: {', '.join(c.lower() for c in shown)}"
                                                         f"{' and others' if len(shown) < len(cols) else ''})" if cols else ""))
        one = files == 1
        fd = sorted({_d(x) for x in g["files"]})
        when = f" on {dates_words(fd)}" if len(fd) <= 8 else ""
        text = (f"{files} {'file' if one else 'files'}{when} {what}, so {'it wasn' if one else 'they weren'}'t used and "
                f"nothing changed. A good file came in within a day after {recovered} of the {files}.")
        said = pg.say(text, [fr, ftot, pg.num(files, "load", scope="whole")] + [pg.code_(c.lower()) for c in shown] +
                      ([pg.num(len(cols), "org", scope="columns")] if cols else []) + (pg.days_fact(fd) if when else []))
        if ks:
            line["details"].append(said)
            line["details"].extend(_say_known(pg, k) for k in ks)
        elif recovered == files:  # a file that wasn't used, followed by a good whole file: a detail (LOCKED 52(a))
            line["details"].append(said)
        else:
            _add_row(line, row(pg, pg.say(text, said["cites"], part="row"),
                               f"While a file isn't used, the {line['file'].lower()} on the iPads stay as they were "
                               "before it.", "send the file again with its heading row and columns.",
                               short=f"{line['file'].lower()} files that weren't used", conds="file_again"))
        return
    # lines that didn't come in, or warnings with an effect
    what = _plain(key, g)
    items = list(g["items"])
    named = [i.split(">")[0] for i in items[:6]]
    cites = [fl, ff]
    text = what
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
    elif items and key not in ("columns_missing", "unknown_column", "custom_field_missing"):
        shown = [f"customer #{x}" for x in named] if key in CUSTOMER_KEYS else [pg.label(x) for x in named]
        cites += [pg.code_(x) for x in named] + [pg.code_(s) for s in shown]
        text += f": {', '.join(shown)}{' and others' if len(items) > 6 else ''}"
        line["items_named"] += named
    count = pg.say(f"{_n(n_files, 'file')} had this, the last on {day_words(g['last_at'])} ({_n(n_lines, 'line')}).",
                   [fl, ff, pg.day(g["last_at"])])
    if ks or not still:  # explained by a ticket or call, or gone from the latest update: a detail, never a row
        said = pg.say(text + f" ({_over(n_lines, n_files)}, the last on {day_words(g['last_at'])}).",
                      cites + [pg.day(g["last_at"])])
        if ks:
            line["details"].append(said)
            line["details"].extend(_say_known(pg, k) for k in ks)
        else:
            later = pg.say(f"Not in the latest update ({day_words(latest)}).", [pg.day(latest)])
            line["details"].append({"text": said["text"] + " " + later["text"], "cites": said["cites"] + later["cites"]})
        return
    many = len(items) > 1
    words = {"it": "they" if many else "it", "that": "those customers" if many else "that customer",
             "file": line["file"].lower(), "s": "" if many else "s"}
    fix = ROW_FIX.get(key, ROW_FIX["other"]).format(**words)
    if line.get("ours"):
        fix = "SuperCat builds this file, so the fix is SuperCat's: " + fix
    details = [count]
    if key in CUSTOMER_KEYS and key != "code_taken":  # the customer by number, what the file got wrong, in plain words
        who = _join([f"customer {x}" for x in named]) + (" and others" if len(items) > 6 else "")
        text = (f"{_cap(who)} {'aren' if many else 'isn'}'t on the iPads: "
                f"{CUSTOMER_WRONG[key].format(its='their' if many else 'its')}.")
        if key == "email_invalid":
            details.append(pg.say("The email itself isn't in the import message and the customer isn't in eCat, so it "
                                  "has to be read from the customers file."))
    else:
        text += "."
    steps7 = {"email_invalid": [f"Correct the buyer email for {_join(['customer ' + x for x in named])} where the "
                                f"{words['file']} file comes from (it has to be a valid address).",
                                f"The next {words['file']} file brings {words['it']} in; {words['it']} then "
                                f"show{'' if many else 's'} on the iPads."],
              "state_blank": [f"Add the billing state and postal code for {_join(['customer ' + x for x in named])} "
                              f"where the {words['file']} file comes from.",
                              f"The next {words['file']} file brings {words['it']} in; {words['it']} then "
                              f"show{'' if many else 's'} on the iPads."],
              "name_too_long": [f"Shorten the buyer last name for {_join(['customer ' + x for x in named])} to 25 "
                                f"characters or fewer where the {words['file']} file comes from.",
                                f"The next {words['file']} file brings {words['it']} in; {words['it']} then "
                                f"show{'' if many else 's'} on the iPads."]}.get(key) if not line.get("ours") else None
    ckey = {"email_invalid": "customer_email", "state_blank": "customer_state", "name_too_long": "customer_name",
            "code_taken": "customer_code"}.get(key, "file_again")
    _add_row(line, row(pg, pg.say(text, cites, part="row"), ROW_WHY.get(key, ROW_WHY["other"]).format(**words), fix,
                       details=details, conds=ckey, about=f"message_{key}", steps=steps7,
                       short=WHY.get(key, f"lines in the {line['file'].lower()} file that didn't come in")))


WHY = {"related_missing": "a related item that isn't a product in eCat", "email_invalid": "a customer with an email "
       "that isn't valid", "name_too_long": "a customer whose name is too long", "state_blank": "a customer with no "
       "billing state", "listed_twice": "items listed twice in the inventory file", "no_item_number": "lines with "
       "no item number", "second_file_item": "items the second products file names that the main file doesn't"}
CUSTOMER_KEYS = ("code_taken", "name_too_long", "email_invalid", "state_blank")
CUSTOMER_WRONG = {"email_invalid": "{its} buyer email in the customers file isn't a valid address",
                  "name_too_long": "{its} buyer last name in the customers file is longer than 25 characters",
                  "state_blank": "{its} billing state in the customers file is blank"}


def _plain(key: str, g: dict) -> str:
    one = next(iter(g["texts"]))
    return {
        "listed_twice": "The file lists some items twice, and eCat warns this may break how stock shows",
        "wrong_columns": "Some lines had a different number of columns from the heading row, so they didn't come in",
        "null_field": "The file's heading row was just the word null",
        "ended_early": "eCat's clean-up step reported the file ended early",
        "unknown_column": f"A column eCat doesn't use ({', '.join(sorted(g['items']))}) is ignored",
        "code_taken": "A customer number was in the file twice, so the second copy was skipped",
        "name_too_long": "Customers whose buyer last name is longer than 25 characters didn't come in",
        "email_invalid": "Customers whose buyer email isn't a valid address didn't come in",
        "state_blank": "Customers with no billing state didn't come in",
        "story_not_a_product": "Stories for items that aren't products in eCat are skipped",
        "sale_not_a_product": "Sales history lines for item codes that aren't products in eCat are skipped",
        "sale_customer_unknown": "Sales history lines for customer codes eCat doesn't have are skipped",
        "sale_more": "Past the lines it lists one by one, eCat adds a count of more rows with invalid products to each "
                     f'update; the latest, on {day_words(g["last_at"])}, said "{g.get("last_text") or one}"',
        "portal_complete": "The Sales Portal orders file has no column named complete, and eCat warns the Sales Portal "
                           "needs it",
        "header_blank": f'A products file had a blank column heading (eCat said "{one}")',
        "no_item_number": "Lines with no item number didn't come in",
        "no_category": "Products came in with no category, so they show under Other",
        "picture_name": "Some lines had a blank or unusable picture name, and eCat skipped that picture",
        "second_file_item": "The second products file had lines for items the main file doesn't have, so those lines "
                            "were skipped",
        "columns_missing": "The file came without a column eCat needs",
        "custom_field_missing": f"The products file had no column for {len(g['items'])} of the custom fields set up in "
                                f"eCat (eCat warns once for each, such as \"{one}\")",
        "empty_file": "The file came with no rows",
    }.get(key, f'eCat said "{one}"' if len(g["texts"]) == 1 else
           f'eCat gave {len(g["texts"])} different messages, such as "{one}"')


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
            line["details"].append(pg.say(
                f"{_join([pg.label(x) for x in owners[:3]])} {'lists' if len(owners) == 1 else 'list'} "
                f"{pg.label(target)} as a related item. When that file came in it wasn't a product in eCat; it is now, "
                "so the link shows.", [pg.code_(x) for x in owners[:3] + [target]] +
                [pg.code_(pg.label(x)) for x in owners[:3] + [target]]))
            continue
        shown = [pg.label(x) for x in owners[:3]]
        tl = pg.label(target)
        last = max(g["item_last"][p] for p in pairs if p.split(">")[1] == target)
        if last != latest:  # stale: the latest update didn't repeat it, so it is a detail, never a row (ruling C)
            line["details"].append(pg.say(
                f"{_join(shown)} listed {tl} as a related item, and it isn't a "
                f"product in eCat (the last on {day_words(last)}). Not in the latest update ({day_words(latest)}).",
                [pg.code_(x) for x in owners[:3] + [target]] + [pg.code_(x) for x in shown + [tl]] +
                [pg.day(last), pg.day(latest)]))
            line["items_named"] += owners[:3] + [target]
            continue
        cites = [pg.code_(x) for x in owners[:3] + [target]] + [pg.code_(s) for s in shown + [tl]]
        if len(owners) == 1:
            who = shown[0]
        else:
            cites.append(pg.num(len(owners), "item", scope="lists_it"))
            who = f"{len(owners)} products ({', '.join(shown)}{' and others' if len(owners) > 3 else ''})"
        info = known_names.get(target) or {}
        state = (f"{tl} was taken out of eCat (a retired product)" if info.get("retired") else
                 f"{tl} isn't a product in eCat")
        text = (f"{who} {'lists' if len(owners) == 1 else 'list'} {target} as a related item, and {state}, so the iPad "
                "doesn't show the link.")
        if target in ordered:
            text += f" Reps ordered {target} in the past year."
        whose = "that product's" if len(owners) == 1 else "those products'"
        code = [pg.code_(target)]
        details = []
        k = ks[0] if ks else None
        if k:  # what the build notes hold about this item, and the question they leave open
            if used is not None:
                used.add(k["id"])
            fid = pg.fact(k["says"], kind="org", metric="known", source="context_record")
            details.append(pg.say(_cap(k["says"]), [fid]))
            if k["explains"]["related_item"].get("support"):
                line["support"].append(_record_says(pg, k["explains"]["related_item"]["support"]))
            ask, yes, no = (k["explains"]["related_item"][p].format(item=target, whose=whose) for p in ("ask", "yes", "no"))
        else:
            ask = f"is {target} still sold?"
            yes = f"put {target} back in the products file; the link shows again with the next products update."
            no = f"take {target} out of {whose} related items in the products file."
            if line.get("ours"):
                yes = f"SuperCat builds this file and puts {target} back in it."
                no = f"SuperCat builds this file and takes {target} out of {whose} related items."
        if pg.v07:
            same = len(owners) == 1 and (known_names.get(owners[0]) or {}).get("name") and \
                (known_names.get(owners[0]) or {}).get("name") == info.get("name")
            gone_ = "retired from eCat" if info.get("retired") else "not in eCat"
            more = [(f"The product, still in eCat: {shown[0]}." if len(owners) == 1 else
                     f"The products, still in eCat: {', '.join(shown)}{' and others' if len(owners) > 3 else ''}."),
                    f"The related item {'it links' if len(owners) == 1 else 'they link'} to, {gone_}: "
                    f"{target}{' (the same name, a different item number)' if same else ''}."]
            looking = owners[0] if len(owners) == 1 else "those products"
            why7 = (f"On the iPad the link doesn't show, so reps looking at {looking} aren't offered {target}."
                    + (f" Reps ordered {target} in the past year." if target in ordered else ""))
            q = (k["explains"]["related_item"] if k else {})
            yes7 = (q.get("right7") or f"{target} is {'retired' if info.get('retired') else 'left out'} on purpose, "
                    "and this link won't be flagged again.").format(item=target, whose=whose)
            steps7 = [t.format(item=target, whose=whose) for t in q.get("steps7") or (
                [f"Tell SuperCat to put {target} back in the products file; SuperCat builds this file.",
                 "The link shows on the iPad after that products update."] if line.get("ours") else
                [f"Put {target} back in the products file.",
                 "Send the products file and its go file by FTP. The link shows on the iPad after that update."])]
            opener = (("A product still links" if len(owners) == 1 else f"{len(owners)} products still link") +
                      (" to a related item that was retired from eCat." if info.get("retired") else
                       " to a related item that isn't in eCat."))
            rows.append(row7(pg, "confirm", opener, why7, cites, more=more, yes=yes7, steps=steps7,
                             record=_on_record(pg, known, used, "related_item"), details=details, conds="related",
                             short=(q.get("short") or "whether a retired related item should come back")))
            line["items_named"] += owners[:3] + [target]
            continue
        see = pg.say(text, cites, part="row")
        rows.append(confirm(pg, see, ask, yes, no, code, details=details,
                            short=(k["explains"]["related_item"].get("short") if k else None)
                            or "whether a related item that isn't in eCat is still sold"))
        line["items_named"] += owners[:3] + [target]
    return rows


def _unnamed_line(pg, feed, mine) -> dict:
    line = _line("in", FILE_NAMES.get(feed, feed), "not in our notes", "Up to date", "by_hand")
    days = sorted({_d(ld["at"]) for ld in mine})
    line["said"].append(pg.say(f"Last update {day_words(days[-1])}.", [pg.day(days[-1])]))
    line["support"].append(pg.say("Not in our notes: the client's file list doesn't name this file."))
    return line


def _out_lines(pg, inputs, rec, ln, start, end, known, used, support) -> list[dict]:
    field, val = ln["field"], ln["value"]
    if field == "orders":
        return _orders(pg, inputs, rec, val, start, end, known, used)
    if field == "error emails":
        s = inputs.get("settings") or {}
        n = s.get("error_email_recipient_count")
        if n is None:
            line = _line("out", "Error emails", val.get("plain", ""), "Up to date")
            line["rests"].append(pg.fact(val.get("how") or val.get("what") or "error emails", kind="org", metric="known",
                                         source="context_record"))
            line["said"].append(pg.say("These go out when a file or an order fails."))
            line["unchecked"].append(pg.say("Who gets the error emails wasn't read."))
            return [line]
        if n == 0:
            line = _line("out", "Error emails", val.get("plain", ""), "Not set up")
            line["rests"].append(pg.num(0, "org", source="live_table", scope="recipients"))
            # Stop 1 ruling 3: support's to fix, never a client row; but the line itself says what it costs (the
            # orchestrator's ruling on v0.6): a failed file or an order that doesn't go out would be silent
            orders = next((v["value"] for v in _ctx_lines(rec, "data_out") if v["field"] == "orders"), {})
            sends = bool(inputs["orders"].get("by_type")) and orders.get("erp_name")
            auto = _automated_file(rec)
            cost = ([f"if {'a nightly' if auto else 'an automated'} file fails"] if auto else []) + (
                [f"when an order doesn't reach {orders['erp_name']}"] if sends else [])
            if cost:
                line["said"].append(pg.say(f"They go to no one, so no one is told {' or '.join(cost)}."))
                daily = [FILE_NAMES.get(ln["field"], ln["field"]).lower() for ln in _ctx_lines(rec, "data_in")
                         if (ln["value"].get("rhythm") or {}).get("kind") == "automated"]
                line["support"].append(pg.say(
                    (f"If a nightly file fails, the {_join(daily)} on the iPads would stop updating, and nobody would "
                     "know. " if auto else "") + "Support adds a recipient the client names."))
            else:
                line["said"].append(pg.say("They go to no one."))
            return [line]
        fn = pg.num(n, "org", source="live_table")
        line = _line("out", "Error emails", val.get("plain", ""), "Up to date")
        line["said"].append(pg.say(f"They go to {n} {'person' if n == 1 else 'people'}.", [fn]))
        return [line]
    name = FILE_NAMES.get(field, field.capitalize())
    what = val.get("plain_what") or "Not counted on this page."
    if val.get("account") == "support":  # nothing the client would act on: a note for support, not a line
        support.append(_record_says(pg, f"{name}: {val.get('plain', '')}. {what}"))
        return []
    line = _line("out", name, val.get("plain", ""), "Not set up" if val.get("account") == "not_set_up" else "Up to date")
    line["product"] = PRODUCT_OF.get(field)
    said = _record_says(pg, what)
    line["said"].append(said)
    line["rests"] += said["cites"]
    return [line]


def _record_says(pg, text: str) -> dict:
    """A sentence the client context record holds word for word: it cites the record line as its fact."""
    return pg.say(text, [pg.fact(text, kind="org", metric="known", source="context_record")])


def _automated_file(rec: dict) -> bool:
    """True when a file comes in on its own (a failed night would be silent)."""
    return any((ln["value"].get("rhythm") or {}).get("kind") == "automated" for ln in _ctx_lines(rec, "data_in"))


def _orders(pg, inputs, rec, val, start, end, known, used) -> list[dict]:
    push = _push(rec)
    erp = val.get("erp_name") or "the ERP"
    o = inputs["orders"]
    sent = o.get("sent_stored")
    if not o.get("by_type"):  # no order goes on from eCat: a client whose system collects them, or none at all
        line = _line("out", "Orders", val.get("plain", ""), "Up to date")
        if sent and sent.get("orders_sent"):
            _sent_stored(pg, sent, line, known, used, inputs)
        elif sent:
            line["status"] = "Not set up"
            line["details"].append(pg.say("No orders were sent from the iPads.",
                                          [pg.num(0, "order", source="audit_log", scope="sent")]))
        else:
            line["unchecked"].append(pg.say("Orders sent from the iPads weren't read."))
        line["said"].append(_record_says(pg, val.get("plain_what") or _cap(val.get("plain", "")) + "."))
        return [line]
    live = push.get("live_since")
    live_d = _d(live) if live and re.match(r"\d{4}", str(live)) else None
    line = _line("out", f"Orders to {erp}", val.get("plain", ""), "Up to date")
    if sent and sent.get("orders_sent") is not None:
        _sent_stored(pg, sent, line, known, used, inputs, erp, live_d)
    else:
        line["said"].append(_record_says(pg, f"Orders go to {erp} as reps send them."))
        line["unchecked"].append(pg.say("Whether each order sent from an iPad was saved in eCat couldn't be read on "
                                        "the day."))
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
        line["details"].append(pg.say(f"No order sent since {day_words(live_d or start)} is stuck on its way to {erp}.",
                                      [pg.num(0, "order", source="live_table", scope="stuck"), pg.day(live_d or start)]))
    notes = [_say_known(pg, k) for k in _match_known(known, "orders", "note", used)]
    for w in fresh:
        _add_row(line, _stuck_row(pg, w, erp, inputs, line, known, used))
    for r in _older_rows(pg, older, erp, known, used):
        _add_row(line, r)
    if went:
        line["support"].append(_went_detail(pg, went, erp))
    line["support"] += notes  # what tickets already say about these orders: for support, never the lead (LOCKED 52(d))
    for k, inside in explained:
        first, last = min(w["created_at"] for w in inside), max(w["created_at"] for w in inside)
        n = len(inside)
        stopped = sum(1 for w in inside if w.get("num_failures"))
        untried = n - stopped
        rule = (f"eCat's own rule stopped {stopped}; {untried} {'hasn' if untried == 1 else 'haven'}'t been tried, and "
                f"the same rule would stop {_them(untried)}" if stopped and untried else
                f"eCat's own rule stopped {_them(n)}" if stopped else
                f"{'it hasn' if n == 1 else 'they haven'}'t been tried, and eCat's own rule would stop {_them(n)}")
        cites = [pg.num(n, "order", source="live_table", scope="resub_known"), pg.day(first), pg.day(last)]
        if stopped and untried:
            cites += [pg.num(stopped, "order", source="live_table", scope="resub_known_stopped"),
                      pg.num(untried, "order", source="live_table", scope="resub_known_untried")]
        line["support"].append(_say_known(pg, k))
        line["support"].append(pg.say(  # both sides (fourth-pass rulings 2 and 3): told they won't be sent; still here
            f"{_n(n, 'resubmitted order')}, written {day_words(first)} to {day_words(last)}, "
            f"{'falls' if n == 1 else 'fall'} in that time and still {'sits' if n == 1 else 'sit'} in eCat as waiting to "
            f"send: {rule}. Clearing {_them(n)} is for support.", cites))
    types = push.get("types") or {}
    for bt in o.get("by_type") or []:
        if bt["order_type"] in (types.get("never_as_sales_order") or []) and bt.get("exported"):
            ks = _match_known(known, "orders", "order_type", used)
            fe = pg.num(bt["exported"], "order", source="live_table", scope="type")
            text = f"{bt['exported']} {bt['order_type']} orders were sent to {erp} in the last six months."
            if ks:
                line["support"].append(pg.say(text, [fe]))
                line["support"].extend(_say_known(pg, k) for k in ks)
            else:
                _add_row(line, row(pg, pg.say(text, [fe], part="row"), f"{_cap(erp)} gets them as the wrong kind of document.",
                                   f"ask SuperCat support to set up how these orders go to {erp}.", conds="resend",
                                   short=f"{bt['order_type']} orders going to {erp} as the wrong kind of document"))
    if always:
        line["support"] += _always_notes(pg, always, erp)
    if before:
        fb = pg.num(len(before), "order", source="live_table", scope="before_live")
        first, last = min(w["created_at"] for w in before), max(w["created_at"] for w in before)
        line["support"].append(pg.say(
            f"{len(before)} orders written {day_words(first)} to {day_words(last)}, before {erp} went live, have not been "
            f"sent to {erp}. Before {day_words(live_d)} orders waited for the client to collect them. Whether they were "
            f"keyed into {erp} {'manually' if pg.v07 else 'by hand'} isn't something we can see.",
            [fb, pg.day(first), pg.day(last), pg.day(live_d)]))
    if young:
        line["details"].append(pg.say(f"{_n(len(young), 'order')} from {day_words(end)} {'is' if len(young) == 1 else 'are'} "
                                      "still on the way and will be judged on the next run.",
                                      [pg.num(len(young), "order", source="live_table", scope="young"), pg.day(end)]))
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


def _reason_words(who: str, msg: str, erp: str, n: int) -> str:
    if who == "never":
        return f"{n} {'wasn' if n == 1 else 'weren'}'t tried yet"
    if who == "ecat":
        return f'for {n}, eCat\'s own rule said "{msg}"'
    if who == "ecat_code":
        return f"for {n}, eCat's own export step failed (the order has no ship-to code)"
    if who == "no_answer":
        return f"for {n}, no answer came back from {erp} in time"
    return f'for {n}, {erp} answered "{msg}"'


def _order_head(pg, w, key=("total", "created_at", "bill_to_company_name"), written: str | None = None) -> tuple[str, list]:
    """'The $8,800.00 order for X from October 27': the customer, the amount and the date (LOCKED 52(d)). The date is
    the day the rep wrote the order when a known line gives it (written), else the day eCat got it."""
    total = f"${float(w[key[0]] or 0):,.2f}"
    cust = (w.get(key[2]) or "").strip()
    when = written or w[key[1]]
    cites = [pg.fact(total, kind="order", metric="amount", source="live_table"),
             pg.fact(str(_d(when)), kind="load", metric="date", source="context_record") if written else pg.day(when)] + \
            ([pg.code_(cust)] if cust else [])
    return f"The {total} {_noun(w)}{' for ' + cust if cust else ''} from {day_words(when)}", cites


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
    return pg.say(f"Order {w['order_number']}{', sent by ' + rep_ if rep_ else ''}.{' ' + said if said else ''}",
                  [pg.code_(w["order_number"])] + [pg.code_(x) for x in (w.get("rep_first_name"), w.get("rep_last_name")) if x]
                  + list(said_cites))


OLDER_EACH = 3  # up to this many older orders get a row each; more are one row, each order in its details


def _older_rows(pg, older, erp, known=(), used=None) -> list[dict]:
    """Orders written before the page's window, after go-live, never sent: a row each when few; else one row that says
    how many, when and how much in one plain sentence (LOCKED 52(d)), with each order's own answer and its own fix on
    its line in the details."""
    if not older:
        return []
    if len(older) <= OLDER_EACH:
        return [_older_one(pg, w, erp, known, used) for w in sorted(older, key=lambda w: w["created_at"])]
    fo = pg.num(len(older), "order", source="live_table", scope="stuck_older")
    first, last = min(w["created_at"] for w in older), max(w["created_at"] for w in older)
    total = f"${sum(float(w['total'] or 0) for w in older):,.2f}"
    quotes = sum(1 for w in older if _noun(w) == "quote")
    count = (f"{len(older)} orders" if not quotes else
             f"{_n(len(older) - quotes, 'order')} and {_n(quotes, 'quote')}")
    wrong = pg.say(f"{count} written {day_words(first)} to {day_words(last)}, {total} together, haven't got "
                   f"into {erp}.", [fo, pg.day(first), pg.day(last),
                                    pg.fact(total, kind="order", metric="amount", source="live_table")] +
                   ([pg.num(len(older) - quotes, "order", source="live_table", scope="older_orders"),
                     pg.num(quotes, "order", source="live_table", scope="older_quotes")] if quotes else []), part="row")
    details = []
    for w in sorted(older, key=lambda w: w["created_at"]):
        head, hc = _order_head(pg, w, written=_written(known, w, used))
        why, _said, fix, fm, _left = _order_reason(pg, w, erp)
        details.append(pg.say(f"{_noun(w).capitalize()} {w['order_number']}: {head[0].lower() + head[1:]}. {_cap(why)}. "
                              f"To fix it: {fix}",
                              [pg.code_(w["order_number"])] + hc + fm))
    tried = [bool(w.get("num_failures")) and refusal(_erp_message(w))[0] == "erp" for w in older]
    matters = (f"eCat sent each one and {erp} didn't accept it, so it isn't there unless someone entered it another way, "
               "which can't be seen from eCat." if tried and min(tried) else
               f"They aren't in {erp} unless someone entered them another way, which can't be seen from eCat.")
    return [row(pg, wrong, matters, "decide which are still wanted; why each order didn't go and what to do for it is in "
                "the details.", details=details, short=f"older orders that haven't got into {erp}",
                about="older_orders", conds="older",
                steps=["Decide which of these are still wanted; each one is listed in the details, with what its "
                       f"answer from {erp} says.",
                       "For each one still wanted: Admin Console → Orders → Orders, search for its order number, open "
                       "it, and change what its answer names (for a PO number already used, click Edit and put a new "
                       "number in Customer PO; for a promo code, ask SuperCat support, since the Admin Console can't "
                       "edit it).",
                       "Click Resend order at the top of the order. The Export status box then says whether it went."])]


def _order_reason(pg, w, erp) -> tuple[str, str, str, list, str]:
    """(why it didn't go, a note for the details, the fix, the cited answer, what that leaves) for one order that is
    still waiting, each from the order's own facts: whether eCat tried it, and who answered."""
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    who = refusal(raw)[0] if raw and raw != "no message" else "never"
    msg = _norm(raw) if who != "never" else ""
    fm = [pg.fact(msg, kind="order", metric="export_error", source="live_table")] if msg else []
    said = ""
    other = "unless someone entered it another way, which can't be seen from eCat"
    if who == "ecat_code":  # exporter X5 creates the order in the ERP (line 49) before the step that failed (line 58)
        why, said = "the order has no ship-to code", "eCat's own step that sends the order failed on the blank ship-to code."
        left = (f"eCat started creating it in {erp} and the step failed on the blank ship-to code, so part of it may be "
                "there, but the order isn't complete.")
        fix = (f"fill in the order's Ship to code (Admin Console → Orders → Edit) with a code {erp} has for that "
               f"customer ({erp} answers that it can't find a code it doesn't have), then check {erp} first (eCat creates "
               f"the order there before the step that failed): if part of the order is there, remove the partial order in "
               f"{erp}; then click Resend. With a partial order left there, {erp} answers that the order already exists.")
    elif who == "never":
        why, fix = "eCat hasn't tried to send it", "click Resend (Admin Console → Orders)."
        left = f"It isn't in {erp} {other}."
    elif who == "ecat":
        why = f"eCat's own rule stopped it with \"{msg}\""
        fix = "correct on the order in eCat what eCat's rule names, then click Resend (Admin Console → Orders)."
        left = f"eCat stopped it before sending, so it isn't in {erp} {other}."
    elif who == "no_answer":
        why = "eCat sent it once and no answer came back in time"
        fix = f"look for the order in {erp} first; click Resend (Admin Console → Orders) only if it isn't there."
        left = f"It may or may not be in {erp}; if it isn't, it won't ship or be invoiced from there."
    else:
        why = f"{erp} answered \"{msg}\""
        left = f"eCat sent it and {erp} didn't accept it, so it isn't there {other}."
        step = next((f(1, erp) for rx, f in ERP_FIXES if re.search(rx, msg)), None)
        if re.search(PO_EXISTS, msg) and (w.get("order_parts") or 0) > 3:  # a copy-shaped order (fourth-pass ruling 4)
            fix = (f"this order is shaped like a copy of an earlier order, so check {erp} for the earlier order first: a "
                   "new PO number would send it twice.")
        else:
            fix = (_cap_first_lower(step.split(", ", 1)[1]) + "." if step and ", " in step else
                   f"correct what {erp}'s answer names, then click Resend (Admin Console → Orders).")
        if re.search(r"can't save your changes right now", msg):  # the busy record: part of the order may be there
            left = (f"eCat sent it and {erp} answered with that error; part of it may be in {erp}, and whether anyone "
                    "finished it there can't be seen from eCat.")
    return why, said, fix, fm, left


def _older_one(pg, w, erp, known=(), used=None) -> dict:
    """One older order as its own row: the customer, the amount, the date, and the one reason it didn't go."""
    written = _written(known, w, used)
    head, cites = _order_head(pg, w, written=written)
    why, said, fix, fm, left = _order_reason(pg, w, erp)
    verb = "may not have got into" if why.startswith("eCat sent it once") else "hasn't got into"
    details = [_order_detail(pg, w, said)]
    if written:  # eCat's own date for it is the day it arrived
        details.append(pg.say(f"It reached eCat on {day_words(w['created_at'])}.", [pg.day(w["created_at"])]))
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    key = ("ship_to" if refusal(raw)[0] == "ecat_code" else "locked" if re.search(r"can't save your changes", raw)
           else "older" if re.search(PO_EXISTS + "|Invalid Promo Code|ShipTo", raw) else "resend")
    open_ = "Admin Console → Orders → Orders, search for the order number and open it"
    steps = {"locked": [f"Look in {erp} for the order by its number.",
                        f"If part of it is there, remove that partial order in {erp}; with it left there, {erp} answers "
                        "that the order already exists.",
                        f"{open_}, and click Resend order at the top. The Export status box then says whether it went."],
             "ship_to": [f"{open_}, click Edit beside Ship to, put a ship-to code {erp} has for that customer in Ship to "
                         f"code, and click Save ({erp} answers that it can't find a code it doesn't have).",
                         f"Look in {erp} for the order by its number: eCat creates it there before the step that failed. "
                         f"If part of it is there, remove that partial order in {erp}.",
                         "Click Resend order at the top of the order. The Export status box then says whether it went."]
             }.get(key)
    return row(pg, pg.say(f"{head} {verb} {erp}: {why}.", cites + fm, part="row"), left, fix, details=details, short=f"an older order that hasn't got into {erp}",
               many=f"older orders that haven't got into {erp}", about="older_orders", conds=key, steps=steps)


def _cap_first_lower(s: str) -> str:
    return s[:1].lower() + s[1:]


def _went_detail(pg, went, erp) -> dict:
    """Orders that failed and then went through: every kind of answer, eCat's own checks apart from the ERP's."""
    reasons = _reasons(went, erp)
    fw = pg.num(len(went), "order", source="live_table", scope="retried")
    cites, mine, theirs = [fw], [], []
    for i, (who, msg, _raw, n) in enumerate(reasons):
        cites += [pg.num(n, "order", source="live_table", scope=f"went{i}"),
                  pg.fact(msg, kind="order", metric="export_error", source="live_table")]
        (theirs if who == "erp" else mine).append(f'"{msg}" ({n})' if who in ("ecat", "erp") else
                                                  _reason_words(who, msg, erp, n))
    text = (f"{len(went)} orders failed at least once and then went through (each counted once, by its last "
            "answer).")
    if mine:
        text += " eCat's own rules stopped some before sending: " + "; ".join(mine) + "."
    if theirs:
        text += f" {_cap(erp)} answered: " + "; ".join(theirs) + "."
    return pg.say(text, cites)


def _always_notes(pg, orders, erp) -> list[dict]:
    """Orders eCat's own rule refuses every time (resubmissions): a note for support, never a client row (the
    orchestrator's ruling on L5, Nov 17). Whether each original reached the ERP needs a read we don't have."""
    first, last = min(w["created_at"] for w in orders), max(w["created_at"] for w in orders)
    n = len(orders)
    refused = sum(1 for w in orders if w.get("num_failures"))
    never = n - refused
    split = (f"; {never} {'wasn' if never == 1 else 'weren'}'t tried yet" if never and refused else "")
    s = pg.say(
        f"{_n(n, 'order')}, written {day_words(first)} to {day_words(last)}, {'is a resubmission' if n == 1 else 'are resubmissions'}"
        f" (a copy of an earlier order){split}. eCat's own rule doesn't send a resubmission to {erp}, so Resend can't "
        f"clear {'it' if n == 1 else 'them'}. Whether each earlier order reached {erp} can't be seen.",
        [pg.num(n, "order", source="live_table", scope="resubmissions"), pg.day(first), pg.day(last)] +
        ([pg.num(refused, "order", source="live_table", scope="resub_refused"),
          pg.num(never, "order", source="live_table", scope="resub_never")] if split else []))
    s["reads_to_ask"] = [{"read": "the earlier order of each resubmission", "what": f"for each of the {n} "
                          f"resubmitted orders, the earlier order it copies and whether that one was sent to "
                          f"{erp}, this client only", "waits_on": "Kylor's yes"}]
    return [s]


def _sent_stored(pg, sent, line, known, used, inputs=None, erp="the ERP", live_d=None) -> None:
    n, stored = sent["orders_sent"], sent["stored"]
    open_new = sent.get("open_nothing_stored") or 0
    fs, fst = pg.num(n, "order", "total", source="audit_log", scope="sent"), pg.num(stored + (sent.get(
        "repeats_same_total") or 0), "order", source="audit_log", scope="sent")
    if open_new == 0 and sent.get("open_changed_revisions", 0) == 0:
        line["said"].append(pg.say(f"Reps sent {n} orders from their iPads, and all {n} are saved in eCat.", [fs, fst]))
        return
    line["said"].append(pg.say(f"Reps sent {n} orders from their iPads.", [fs]))
    ks = _match_known(known, "orders", "unsaved", used)
    by_order = (inputs or {}).get("unsaved")
    push = erp != "the ERP"
    rows = []
    if by_order is None:  # the by-order read isn't there: the count alone
        one = open_new == 1
        wrong = pg.say(f"{open_new} of them {'isn' if one else 'aren'}'t saved in eCat.",
                       [pg.num(open_new, "order", source="audit_log", scope="unsaved")], part="row")
        rows = [row(pg, wrong, f"{'It isn' if one else 'They aren'}'t in Admin Console → Orders and "
                    f"{'wasn' if one else 'weren'}'t sent on, so unless someone entered "
                    f"{'it' if one else 'them'} another way, {'it' if one else 'they'} won't ship.",
                    "bring them back from Admin Console → Orders → Order Recovery.",
                    short=f"{'an order' if one else 'orders'} sent from an iPad but not saved in eCat")]
        line["reads_to_ask"].append({"read": "unsaved orders, by order", "what": "order number, type, customer, rep and "
                                     "total from the iPad's own copy, this client only", "waits_on": "Kylor's yes"})
    else:
        def is_test(o):
            return "test" in f"{o.get('customer') or ''} {o.get('customer_num') or ''}".lower()

        build = [o for o in by_order if live_d and _d(o["last_sent"]) < live_d and not is_test(o)]
        tests = [o for o in by_order if is_test(o)]
        real = [o for o in by_order if o not in build and o not in tests]
        leads = []
        for k in _match_known(known, "orders", "lead", used) if real else []:  # a ticket no saved read shows (ruling 5)
            fid = pg.fact(k["says"], kind="org", metric="lead", source="context_record")
            leads.append(pg.say("A lead, not shown by any saved read: " + k["says"], [fid]))
        zero = [o for o in real if not float(o.get("sent_total") or 0)]
        for o in [o for o in real if o not in zero]:
            head, cites = _order_head(pg, o, ("sent_total", "last_sent", "customer"))
            wrong = pg.say(f"{head} was sent from an iPad and isn't saved in eCat.", cites, part="row")
            rep_ = " ".join(v.strip() for v in (o.get("rep_first"), o.get("rep_last")) if v and v.strip())
            det = [pg.say(f"Order {o['number']}{' (' + o['type'] + ')' if o.get('type') else ''}"
                          f"{', sent by ' + rep_ if rep_ else ''}.",
                          [pg.code_(v) for v in (o["number"], o.get("type"), rep_) if v])] + leads
            if push:
                rows.append(row(pg, wrong, f"It isn't in Admin Console → Orders and didn't go to {erp}, so unless "
                                "someone entered it another way, it won't ship.",
                                f"restore it from Admin Console → Orders → Order Recovery; it then goes to {erp} like "
                                "any new order.", details=det, short="an order sent from an iPad but not saved in eCat",
                                many="orders sent from an iPad but not saved in eCat", about="unsaved", conds="recovery",
                                steps=[f"Check {erp} first: if someone already entered this order there, stop here.",
                                       "Admin Console → Orders → Order Recovery (org admins see it), find the order by "
                                       "its number, and restore it.",
                                       f"It is then in Admin Console → Orders and goes to {erp} like any new order."]))
            else:  # no push: the order email is the client's copy, and the iPad sends it either way
                rows.append(row(pg, wrong, "It isn't in eCat's order history (Admin Console → Orders). The iPad sends "
                                "the order email on its own, so the order email may have arrived; whether it did can't "
                                "be seen from eCat.",
                                "restore it from Admin Console → Orders → Order Recovery, and check that the order "
                                "email for it arrived.", details=det,
                                short="an order sent from an iPad but not saved in eCat",
                                many="orders sent from an iPad but not saved in eCat", about="unsaved", conds="recovery",
                                steps=["Admin Console → Orders → Order Recovery (org admins see it), find the order by "
                                       "its number, and restore it. It is then in Admin Console → Orders.",
                                       "Check that the order email for it arrived; if it didn't, the order is new to "
                                       "whoever enters orders."]))
        if zero:  # a $0.00 order may never have been meant as one: a yes or no, not a problem (charter: never flag
            one = len(zero) == 1  # what may not be a problem)
            zc, zbits, zdet = [pg.num(len(zero), "order", source="audit_log", scope="zero"),
                               pg.fact("$0.00", kind="order", metric="amount", source="audit_log")], [], []
            for o in zero[:6]:
                cust = (o.get("customer") or "").strip()
                zbits.append(f"one{' for ' + cust if cust else ''} on {day_words(o['last_sent'])}")
                zc += [pg.day(o["last_sent"])] + ([pg.code_(cust)] if cust else [])
                rep_ = " ".join(v.strip() for v in (o.get("rep_first"), o.get("rep_last")) if v and v.strip())
                zdet.append(pg.say(f"Order {o['number']}{' (' + o['type'] + ')' if o.get('type') else ''}"
                                   f"{', sent by ' + rep_ if rep_ else ''}.",
                                   [pg.code_(v) for v in (o["number"], o.get("type"), rep_) if v]))
            see = pg.say(f"{_n(len(zero), 'order')} with no amount ($0.00) {'was' if one else 'were'} sent from an iPad "
                         f"and {'isn' if one else 'aren'}'t saved in eCat: {_join(zbits)}.", zc, part="row")
            goes = f"{'it then goes' if one else 'they then go'} to {erp} like any new order" if push else \
                   f"{'it is' if one else 'they are'} then in eCat's order history"
            if pg.v07:
                them_ = "it" if one else "each one"
                rows.append(row7(pg, "confirm", see["text"],
                                 f"{'It isn' if one else 'They aren'}'t in Admin Console → Orders; with no amount, "
                                 f"{'it' if one else 'they'} may not have been meant as {'an order' if one else 'orders'}.",
                                 see["cites"], yes=f"{'It wasn' if one else 'They weren'}'t meant as "
                                 f"{'an order' if one else 'orders'}, and {'it' if one else 'they'} won't be flagged again.",
                                 steps=[f"Admin Console → Orders → Order Recovery (org admins see it), find {them_} by "
                                        f"its number, and restore {'it' if one else 'it'}.",
                                        f"It is then in Admin Console → Orders" + (f" and goes to {erp} like any new order."
                                                                                  if push else ".")],
                                 record=_on_record(pg, pg.known, None, "zero_orders"), details=zdet, conds="recovery",
                                 short=f"whether {'an order' if one else 'orders'} with no amount, sent from an iPad "
                                       f"but not saved, {'was' if one else 'were'} meant as {'a real order' if one else 'real orders'}"))
            else:
                rows.append(confirm(pg, see, f"{'was this' if one else 'were these'} meant to be {'a real order' if one else 'real orders'}?",
                                  f"restore {'it' if one else 'each one'} from Admin Console → Orders → Order Recovery; {goes}.",
                                  f"nothing to do; {'it stays' if one else 'they stay'} out of eCat.", details=zdet,
                                  short=f"whether {'an order' if one else 'orders'} with no amount, sent from an iPad "
                                        f"but not saved, {'was' if one else 'were'} meant as {'a real order' if one else 'real orders'}"))
        if build:
            line["support"].append(_order_list(pg, build, f"{'was' if len(build) == 1 else 'were'} sent before {erp} "
                                               f"went live on {day_words(live_d)} and {'isn' if len(build) == 1 else 'aren'}'t saved",
                                               extra=[pg.day(live_d)]))
        if tests:
            line["support"].append(_order_list(pg, tests, f"{'is a test order' if len(tests) == 1 else 'are test orders'}"
                                               " by the customer's name and aren't saved"))
    if ks:
        line["details"].extend(_say_known(pg, k) for k in ks)
        line["details"].extend({"text": r["text"], "cites": r["cites"]} for r in rows)
    else:
        for r in rows:
            _add_row(line, r)


def _order_list(pg, orders, tail: str, extra=()) -> dict:
    """'Order A for X, $1.00 (Confirmed), sent by R on October 16, and ... <tail>.'"""
    bits, cites = [], list(extra)
    for o in orders[:6]:
        total = f"${float(o['sent_total'] or 0):,.2f}"
        rep_ = " ".join(x.strip() for x in (o.get("rep_first"), o.get("rep_last")) if x and x.strip())
        cites += [pg.code_(o["number"]), pg.fact(total, kind="order", metric="amount", source="audit_log"),
                  pg.day(o["last_sent"])] + [pg.code_(x) for x in (o.get("customer"), o.get("type"), rep_) if x]
        bits.append(f"order {o['number']}{' for ' + o['customer'] if o.get('customer') else ''}, {total}"
                    f"{' (' + o['type'] + ')' if o.get('type') else ''}{', sent by ' + rep_ if rep_ else ''} on "
                    f"{day_words(o['last_sent'])}")
    more = f" and {len(orders) - 6} more" if len(orders) > 6 else ""
    if more:
        cites.append(pg.num(len(orders) - 6, "order", source="audit_log", scope="more"))
    text = _cap(_join(bits)) + more + " " + tail + "."
    return pg.say(text, cites, part="row")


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
def _them(n: int) -> str:
    return "it" if n == 1 else "them"


def _the(n: int) -> str:
    return "the order" if n == 1 else f"the {n:,} orders"


PO_EXISTS = r"Customer \w+# Already Exists"  # "PO#" in the reads; the scrub writes "CODE#"
ERP_FIXES = [
    (PO_EXISTS,  # "PO#" in the reads; the scrub writes "CODE#"
     lambda n, erp: f"for {_the(n)} whose PO number already exists, put a new PO number in the order's "
                    f"Customer PO (Admin Console → Orders → Edit), then click Resend"),
    (r"Invalid Promo Code",
     lambda n, erp: f"for {_the(n)} with an invalid promo code, ask SuperCat support to correct the code (the "
                    f"Admin Console can't edit it) and send it again"),
    (r"Credit Hold",  # "Customer On Credit Hold" in the reads; the scrub masks "On"
     lambda n, erp: f"for {_the(n)} whose customer is on credit hold, release the hold in {erp}, then click "
                    f"Resend"),
    (r"can't save your changes right now",  # round 2, 7: a partial order is removed first (the Aug 27 ticket's step)
     lambda n, erp: f"for {_the(n)} {erp} couldn't save while a record was busy, check {erp} for "
                    f"{_them(n)} first: if {_them(n)} isn't there, click Resend (Admin Console → Orders); if part of "
                    f"{_them(n)} is there, remove the partial order in {erp} first, then click Resend, or {erp} answers "
                    f"that the order already exists"
                    if n == 1 else
                    f"for {_the(n)} {erp} couldn't save while a record was busy, check {erp} for each "
                    f"first: where it isn't there, click Resend (Admin Console → Orders); where part of it is there, "
                    f"remove the partial order in {erp} first, then click Resend, or {erp} answers that the order already "
                    f"exists"),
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


def _said(who: str, erp: str, msg: str) -> str:
    """The words for who refused an order and what was said."""
    if who == "ecat":
        return f'eCat didn\'t send it: its own rule stopped it with "{msg}"'
    if who == "ecat_code":
        return "eCat's own export step failed on it (the order has no ship-to code)"
    if who == "no_answer":
        return f"eCat sent it to {erp}, and no answer came back in time"
    return f'{erp} answered "{msg}"'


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
        return (f"make Warehouse a required order field and assign it to every rep user group ({where}). Whether it "
                "already is wasn't checked.", [], [])
    f = next((v for v in of["fields"] if v["key"] == "warehouse"), None)
    groups = of["groups"]
    without = [g for g in groups if "warehouse" not in g["fields"]]
    n, m = len(groups), len(without)
    names = _join([g["name"] for g in without]) if without else ""
    cites = [pg.num(n - m, "org", source="live_table", scope="groups_with"), pg.num(n, "org", "total", source="live_table",
                                                                                   scope="groups")]
    if f is None:
        return (f"there is no Warehouse order field to require; ask SuperCat support to add one ({where}).", [], [])
    if f["required"] and not without:
        return ("Warehouse is already a required order field and is assigned to every user group, so no setting is left "
                "to change.", [], [])
    reps = sum(g["ipad_users"] for g in without)
    cites += [pg.num(m, "org", source="live_table", scope="groups_without"),
              pg.num(reps, "org", source="live_table", scope="reps_without")] + [pg.code_(g["name"]) for g in without]
    tail = (f"assign it to the other {_n(m, 'group')} ({names}) in {where}, so the iPad asks {'that' if m == 1 else 'those'} "
            f"{'group' if m == 1 else 'groups'} for it too; {_n(reps, 'user')} in {'it' if m == 1 else 'them'} "
            f"{'has' if reps == 1 else 'have'} logged in on an iPad since {day_words(of.get('since') or pg.as_of)}.")
    lead = ("Warehouse is already a required order field, and it is assigned to" if f["required"] else
            f"tick Required on the Warehouse order field ({where}); it is assigned to")
    unchecked = [pg.say("Which user group the rep who sent the order with no Warehouse is in wasn't read, so why that "
                        "order came without one isn't known.")]
    return f"{lead} {n - m} of the {n} user groups: {tail}", cites + [pg.day(of.get("since") or pg.as_of)], unchecked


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
)
RECOVERY = (
    ("an org admin opens Admin Console → Orders → Order Recovery", "the sidebar component, sidebar_component.rb:56"),
    ("the order is listed there: sent from an iPad on or after January 1, with no order in eCat of that number",
     "app/models/shared_order_draft.rb:2, 38-44"),
    ("restoring it saves it as an order in eCat", "app/services/shared_order_drafts/promote_to_order.rb:62"),
    ("a restored order goes on to the client's order system like any new order, where eCat sends orders on",
     "app/services/shared_order_drafts/promote_to_order.rb:67, 120-123"),
)
FIX_CONDITIONS = {
    "qbo_resend": QBO_RESEND_NEEDS,
    "resend": RESEND,
    "recovery": RECOVERY,
    "warehouse": (
        ("the order has a Warehouse, or eCat's own rule stops it before it is sent", "exporter X1's order exporter, line 67"),
        ("support sets the Warehouse on the order (an order custom field)", "exporter X1's order exporter, line 65"),
        ("the iPad asks for an order field only in the user groups it is assigned to",
         "app/services/organizations/build_organization_hash.rb:338-348"),
        ("the field's settings are under Admin Console → Orders → Custom Fields", "the sidebar component, sidebar_component.rb:57"),
    ) + RESEND,
    "older": (
        ("the order system takes the order's Customer PO as its PO number", "exporter X1's order exporter, line 80"),
        ("the Customer PO is on the order's edit screen", "app/views/orders/_form_order_info1_v2.html.erb:48-49"),
        ("the promo code goes as an order custom field", "exporter X1's order exporter, line 82"),
        ("the ship-to goes as the order's ship-to code", "exporter X1's order exporter, line 83"),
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
CODE_LINE = re.compile(r"(\.rb|\.erb|line)\S*\s*:?\s*\d+|:\d+")


def _conds_fact(pg, key: str) -> str:
    conds = FIX_CONDITIONS[key]
    bad = [c for c, where in conds if not CODE_LINE.search(where)]
    if not conds or bad:
        raise ValueError(f"{pg.code}: fix {key!r}: a condition without its file and line: {bad or 'no conditions'}")
    return pg.fact("; ".join(f"{c} ({w})" for c, w in conds), kind="order", metric="code_behavior", source="server_code")


def _no_customer_number_row7(pg, w, head, cites, said, known, used) -> dict:
    """L1's stuck order as Kylor asked for it (2026-11-18): which it is, in the first sentence (the order has no
    customer number on it; eCat stopped before it looked the customer up, so nothing here says the customer is missing
    from QuickBooks or from the customers file); then why; then every condition Resend needs, as numbered steps."""
    cites = cites + [pg.fact(20, kind="org", metric="limit", source="server_code"),
                     pg.fact("; ".join(f"{a} ({b})" for a, b in QBO_RESEND_NEEDS), kind="order", metric="code_behavior",
                             source="server_code")]
    issue = f"{head} is not in QuickBooks."
    more = ["The order has no customer number, so eCat couldn't send it.",
            "This can happen when a rep adds a new customer on the iPad.",
            "Whether the customer is in QuickBooks yet isn't something we can see."]
    code_note = pg.say("eCat stopped before it looked the customer up, so it didn't check whether this customer is in "
                       "QuickBooks or in the customers file.", cites)
    steps = [
        "In QuickBooks, find the customer, or create it. It has to be an active customer and not a sub-customer.",
        "On that customer in QuickBooks, check that these are filled in: the Customer # field (20 characters or fewer, "
        "and not a number another customer has); the name; the billing street, city, province or state, postal code "
        "and country; a default sales tax code (GST/HST); and, if it has an email, that the email is a valid address.",
        "Wait for the next nightly customers update, then look for the customer in Admin Console → Customers → "
        "Customers. If it isn't there the next morning, something in the step before is still missing.",
        "Open the order: Admin Console → Orders → Orders, search for the order number, open it, and click Edit beside Bill "
        "to. Put the Customer # in Bill to code and click Save.",
        "Click Resend order at the top of the order. The Export status box on the order then says whether it went.",
    ]
    return row7(pg, "attention", issue,
                "QuickBooks has no estimate for this order, so it won't ship or be invoiced from QuickBooks until it is "
                "sent.", cites, more=more, steps=steps,
                again="there is no setting for this today. A new customer a rep adds on an iPad needs these steps "
                      "before the order can go to QuickBooks.",
                record=_on_record(pg, known, used, "no_customer_number"),
                details=[_order_detail(pg, w, said, cites[-3:-2]), code_note], short="an order that isn't in QuickBooks",
                many="orders that aren't in QuickBooks", conds="qbo_resend")


def _stuck_row(pg, w, erp, inputs=None, line=None, known=(), used=None) -> dict:
    """An order sent in the page's window that failed and is still waiting: the customer, the amount and the date, why
    it didn't go (eCat's own rule from server code, or the ERP's answer), this fix, and the setting if there is one."""
    raw = _erp_message(w)
    who, _always = refusal(raw)
    msg = _norm(raw) if who != "erp" else _short(raw)
    head, cites = _order_head(pg, w)
    fm = pg.fact(msg, kind="order", metric="export_error", source="live_table")
    again, again_cites = None, []
    if who == "no_answer":
        wrong = pg.say(f"{head} may not have reached {erp}: eCat sent it once, no answer came back in time, and nothing "
                       "tries it again on its own.", cites, part="row")
        return row(pg, wrong, f"It may or may not be in {erp}; if it isn't, it won't ship or be invoiced from there.",
                   f"look for the order in {erp} first; click Resend (Admin Console → Orders) only if it isn't there.",
                   details=[_order_detail(pg, w)], short=f"an order that may not have reached {erp}",
                   about="stuck_order", conds="no_answer",
                   steps=[f"Look for the order in {erp} first, by its order number.",
                          "If it isn't there: Admin Console → Orders → Orders, search for the order number, open it, "
                          "and click Resend order at the top.",
                          "The Export status box on the order then says whether it went."])
    said, key, steps = "", "resend", None
    if who == "ecat":  # the cause is server code's: the check that writes this message (REFUSALS)
        src = next(v[3] for v in REFUSALS if re.search(v[0], raw))
        cites.append(pg.fact(f"eCat didn't send it: its own rule writes this message ({src})", kind="order",
                             metric="code_behavior", source="server_code"))
        said = f'eCat didn\'t send it: its own rule stopped it with "{msg}".'
    why = f"{_cap(erp)} doesn't have it, so it won't ship or be invoiced from there until it's sent again."
    if "Customer number is required" in raw and erp == "QuickBooks" and pg.v07:
        return _no_customer_number_row7(pg, w, head, cites + [fm], said, known, used)
    if "Customer number is required" in raw:
        wrong = (f"{head} didn't reach {erp}: the order has no customer number. This can happen when a rep adds a new "
                 "customer on the iPad.")
        fix = (f"set the customer up in {erp} (or find it there), put its {erp} customer number in the order's Bill to "
               "code (Admin Console → Orders → Edit), then click Resend.")
        if erp == "QuickBooks":  # Resend looks the Bill to code up in eCat's own customers and needs that customer's
            # QuickBooks id there (quickbooks/order_exporter.rb:69; customer_lookup.rb:13-17, 31-36), which only the
            # customers update from QuickBooks writes (quickbooks/customer_importer/transform.rb:115)
            # The nightly file brings a QuickBooks customer only when its "Customer #" field is filled in there
            # (customer_importer/transform.rb:54-59), and Resend also stops when the customer is without a default
            # sales tax code there (quickbooks/estimate_tax.rb:19-25): the step says both before the wait (round 3, 1)
            fix = ("set the customer up in QuickBooks (or find it there) and check two things on it in QuickBooks: its "
                   "Customer # field is filled in, and it has a default sales tax code (GST/HST). Then wait for the "
                   "next nightly customers update: it brings a customer into eCat, with its QuickBooks id, when the "
                   "Customer # is filled in, and until eCat has the customer Resend fails. Then put that Customer # in "
                   "the order's Bill to code (Admin Console → Orders → Edit) and click Resend.")
            cites.append(pg.fact("Resend needs an eCat customer with that number carrying its QuickBooks id "
                                 "(quickbooks/customer_lookup.rb:13-17, 31-36); the customers file from QuickBooks carries "
                                 "the id and skips a customer with no Customer # (customer_importer/transform.rb:54-59, "
                                 "115); Resend stops on a customer with no default tax code (estimate_tax.rb:19-25)",
                                 kind="order", metric="code_behavior", source="server_code"))
        again = (f"there is no setting for this today. A new customer a rep adds on an iPad always needs this step "
                 f"before the order can go to {erp}.")
    elif "Warehouse custom field is required" in raw:
        wrong = f"{head} didn't reach {erp}: the order has no Warehouse."
        fix = ("ask SuperCat support to set the Warehouse on this order and send it again; no Admin Console screen can "
               "set it.")
        key, steps = "warehouse", ["Ask SuperCat support to set the Warehouse on this order (Admin Console can't edit "
                                   "it on an order already sent) and to click Resend order on it.",
                                   "The Export status box on the order (Admin Console → Orders → Orders) then says "
                                   "whether it went."]
        again, again_cites, unchecked = _warehouse_setting(pg, (inputs or {}).get("order_fields"))
        if line is not None:
            line["unchecked"] += unchecked + [pg.say("Whether a rep can enter the Warehouse again on the iPad for an "
                                                     "order already sent wasn't checked.")]
    elif who == "ecat":
        wrong = f'{head} didn\'t reach {erp}: eCat\'s own rule stopped it with "{msg}".'
        fix = "correct on the order in eCat what eCat's rule names, then click Resend (Admin Console → Orders)."
        key = "resend"
    elif who == "ecat_code":
        wrong = f"{head} didn't reach {erp}: the order has no ship-to code."
        fix = (f"fill in the order's Ship to code (Admin Console → Orders → Edit), look in {erp} for a partial order "
               "first, and click Resend only if it isn't there.")
        key = "ship_to"
    else:
        wrong = f'{head} didn\'t get into {erp}: {erp} answered "{msg}".'
        why = f"It isn't in {erp}, so it won't ship or be invoiced from there until it's sent again."
        fix = f"correct what {erp}'s answer names, then click Resend (Admin Console → Orders)."
        key = "resend"
    return row(pg, pg.say(wrong, cites + [fm], part="row"), why, fix, again=again, again_cites=again_cites,
               details=[_order_detail(pg, w, said, [fm])], short=f"an order that didn't reach {erp}",
               many=f"orders that didn't reach {erp}", about="stuck_order", conds=key, steps=steps)


def _never_left_ipad(pg, known, used, support, unchecked) -> None:
    """Orders still on an iPad: not a line (nothing on the page can count them); said once for support."""
    unchecked.append(pg.say("An order still on an iPad hasn't reached eCat yet, so this page can't count them."))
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
        out.append(pg.say(f"Needs attention: {_join(att)}. To confirm: {_join(conf)}.", part="headline"))
    elif att:
        out.append(pg.say(f"Needs attention: {_join(att)}.", part="headline"))
    elif conf:
        out.append(pg.say(f"Nothing needs attention. To confirm: {_join(conf)}.", part="headline"))
    else:
        out.append(pg.say("Nothing needs attention.", part="headline"))
    quiet = [ln for ln in lines if ln["status"] in ("Up to date", "Set at setup", "Live")]
    unset = [ln["file"][:1].lower() + ln["file"][1:] for ln in lines if ln["status"] == "Not set up"]
    ins, outs = [ln for ln in lines if ln["direction"] == "in"], [ln for ln in lines if ln["direction"] == "out"]
    qi, qo = [ln for ln in quiet if ln["direction"] == "in"], [ln for ln in quiet if ln["direction"] == "out"]
    cites = [pg.num(len(qi), "load", scope="quiet_in"), pg.num(len(ins), "load", "total", scope="quiet_in"),
             pg.num(len(qo), "load", scope="quiet_out"), pg.num(len(outs), "load", "total", scope="quiet_out")]
    if pg.v07:  # one short sentence, the page's own lines counted
        ok = [ln for ln in lines if ln["status"] == "Up to date"]
        out.append(pg.say(f"Up to date: {len(ok)} of the {len(lines)} files.",
                          [pg.num(len(ok), "load", scope="ok_all"), pg.num(len(lines), "load", "total", scope="ok_all")],
                          part="headline"))
        return out
    out.append(pg.say(f"Up to date or set at setup: {len(qi)} of the {len(ins)} files coming in and {len(qo)} of the "
                      f"{len(outs)} going out." + (f" Not set up: {_join(unset)}." if unset else ""), cites,
                      part="headline"))
    return out


def rest_heading(lines) -> str:
    """The heading over the lines with no row: counts by status word, never "need nothing" (a Not set up line can
    still matter)."""
    rest = [ln for ln in lines if not ln["rows"]]
    bits = [f"{n} {w.lower()}" for w in ("Up to date", "Live", "Set at setup", "Not set up")
            if (n := sum(1 for ln in rest if ln["status"] == w))]
    return W("rest") + ": " + ", ".join(bits)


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
    out = [" ".join(s["text"] for s in acc["headline"])]

    def show(ln):
        head = f"{DIRECTION[ln['direction']]}: {ln['file']} [{ln['status']}]"
        out.append(head + (": " + " ".join(s["text"] for s in ln["said"]) if ln["said"] else ""))
        for r in ln["rows"]:
            out.append(f"  {r['kind']}: {r['text']}")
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
.tag{font-size:12px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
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


def page_html(accounts: list[dict], names: dict, title: str, intro: str) -> str:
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
            if ln["details"]:
                cell += ("<details><summary>More on this file</summary>" +
                         "".join(f"<p class='small'>{e(s['text'])}</p>" for s in ln["details"]) + "</details>")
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
        v = acc.get("verified")
        parts.append("<p class='sub'>" + (e(f"Verified by {v['by']} on {v['on']} ({v['record']}).") if v else
                                          "Not yet verified.") + "</p>")
        parts.append("<div class='head'>" + e(" ".join(s["text"] for s in acc["headline"])) + "</div>")
        lead = _lead(acc)
        rest = [ln for ln in acc["lines"] if not ln["rows"]]
        if lead:
            parts.append(f"<h3>{e(W('lead'))}</h3>" + table(lead, True))
        parts.append(f"<details class='all'><summary>{e(rest_heading(acc['lines']))}</summary>"
                     + table(rest, False) + "</details>")
        parts.append(f"<details><summary>{e(W('support'))}</summary>" + "".join(
            f"<p class='small'>{e((s['file'] + ': ') if s.get('file') else '')}{e(s['text'])}</p>" for s in acc["support"])
            + f"<p class='small'><b>{e(W('unchecked'))}</b></p>" + "".join(
            f"<p class='small'>{e((s['file'] + ': ') if s.get('file') else '')}{e(s['text'])}</p>" for s in acc["unchecked"]))
        if acc["reads_to_ask"]:
            parts.append("<p class='small'><b>Reads that would add to it (none run; each waits on Kylor's yes):</b> "
                         + e("; ".join(f"{r['read']}: {r['what']}" for r in acc["reads_to_ask"])) + "</p>")
        if acc.get("context_read"):
            parts.append("<p class='small'><b>Context read first:</b> " + e(acc["context_read"]) + "</p>")
        parts.append("</details>")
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default="2026-11-11")
    parser.add_argument("--raw", help="saved reads folder (default: the rerun's)")
    parser.add_argument("--freeze", action="store_true", help="write the scrubbed inputs to the repo fixtures")
    parser.add_argument("--from-fixtures", action="store_true", help="build from the scrubbed fixtures, not the reads")
    parser.add_argument("--out", help="folder for the run records and the private page")
    parser.add_argument("--codes", default=",".join(ORGS))
    a = parser.parse_args(argv)
    raw = Path(a.raw).expanduser() if a.raw else PRIVATE / f"live_{a.as_of}" / "rerun"
    out = Path(a.out).expanduser() if a.out else RUNS / f"import_account_{a.as_of}"
    accounts = []
    for code in a.codes.split(","):
        if a.from_fixtures:
            inputs = json.loads((FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        else:
            inputs = collect(raw, code, a.as_of)
        if a.freeze:
            FIXTURES.mkdir(parents=True, exist_ok=True)
            (FIXTURES / f"{code}.json").write_text(compact(scrub(inputs)), encoding="utf-8")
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
                         f"Private. Built by rules/import_account.py v{VERSION} (LOCKED 52 and 53: each file judged "
                         "against its own rhythm; the issue first; Kylor's calls of November 18 on all six pages). Every "
                         "number, date and code on it is a typed fact, every sentence passed the claim check and the "
                         "plain-words gate, and every status word cites the fact it rests on.")
        (out / f"import_account_{a.as_of}.html").write_text(page, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
