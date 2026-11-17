"""The per-client import account (north star stage 1.0's lead output; plan/LOCKED.md items 49 to 51;
plan/tasks/IMPORT_ACCOUNT.md).

One page per client per period: every file coming in and everything going out, one plain line each, with a status word
from a fixed set, and the exceptions as rows under the line they belong to. Built in two stages so the repo can test it
without a client's data:

1. collect(): the private saved reads (raw/live_<date>/rerun/<read>_<org id>.json) -> the account's inputs, a plain JSON
   dict of counts, dates, log messages and order rows. Only this stage reads the private format. scrub() turns item
   numbers, customer names and numbers, order numbers and rep names into stable tokens, for the frozen copies in
   evals/fixtures/import_account/ (no client name or real code in the repo).
2. build(): inputs + the client context record (its data_in and data_out lines are the file list; its known lines say
   what tickets and calls already explain) -> the account: a headline, a line per file, rows, folded details. Every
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

VERSION = "0.5"
CHECK_ID = "IMPORT-ACCOUNT"
DATA_OPS = HERE.parent
FIXTURES = DATA_OPS / "evals" / "fixtures" / "import_account"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RUNS = PRIVATE.parent / "runs"
REPORTS = PRIVATE.parent / "reports"
ORGS = {"L1": 227, "L2": 287, "L3": 302, "L4": 273, "L5": 124, "L6": 76}  # live codes; the key to names is private
PERIOD_DAYS = 30

# The fixed status words (LOCKED 49; the orchestrator's Stop 1 rulings, 2026-11-13). The last two are for setting
# lines only.
STATUS = ("Flowing", "Needs a look", "Missed", "Expected", "Not sent", "Can't see", "Set up", "Not set up")
SETTING_STATUS = ("Set up", "Not set up")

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


def collect(raw: Path, code: str, as_of: str) -> dict:
    """The account's inputs for one client from the saved reads. No network, no database."""
    org = ORGS[code]
    reads, status = {}, {}
    for name in ("ledger_counts", "ledger_text", "cr1_count", "inv", "px1_context", "a1_orders", "a1_waiting",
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
    inv = (reads["inv"] or [None])[0]
    settings = (reads["recipients"] or [None])[0]
    return {
        "code": code, "as_of": as_of, "version": VERSION,
        "reads": status, "text_from": text_from[:10] if text_from else None,
        "messages": table, "loads": loads,
        "customers_now": (reads["cr1_count"] or [{}])[0].get("customers_now"),
        "products": sorted(r["item"] for r in products) if reads["px1_context"] else None,
        "no_main_picture": sorted(r["item"] for r in products if r["t"] != "true") if reads["px1_context"] else None,
        "ordered_last_year": sorted(ordered) if reads["px1_context"] else None,
        "with_stock_row": inv["active_products_with_stock_row"] if inv else None,
        "item_names": names if status["product_names"] == "ok" else None,
        "unsaved": unsaved,
        "settings": settings,
        "orders": {"by_type": reads["a1_orders"], "waiting": reads["a1_waiting"], "failed": reads["a1_failed"],
                   "sent_stored": (reads["ot6_sent"] or [None])[0], "held": (reads["l4_held"] or [None])[0]},
    }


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

    def say(self, text: str, cites=(), part: str = "line") -> dict:
        """A sentence with its facts, checked now. Dates in the text cite their date facts."""
        cites = list(dict.fromkeys(cites))
        kinds = {self.reg[c].subject_kind for c in cites
                 if self.reg[c] and self.reg[c].numeric and self.reg[c].subject_kind not in claim_check.CONTEXT_KINDS}
        about = {"kind": sorted(kinds)[0] if kinds else "feed"}
        claim = Claim(text, about, cites)
        card = Card(CHECK_ID, "internal", self.as_of, [Part(part, [claim], required=True)])
        out = claim_check.check(card, self.reg)
        q = claim_check.quantifier_covers_set(claim, self.reg, card)
        gate = plain_words.hits(text, reader="note")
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
    """The account: {code, period, headline, lines: [...], not_seen: [...], reads_to_ask: [...], checked: n}."""
    inputs = expand(inputs)
    as_of = inputs["as_of"]
    end = _d(as_of)
    start = end - timedelta(days=PERIOD_DAYS)
    pg = Page(inputs["code"], as_of)
    pg.names = inputs.get("item_names") or {}
    known = _known(rec)
    period_loads = [ld for ld in inputs["loads"] if _d(ld["at"]) >= start]
    lines, used_known = [], set()
    named_in = [ln["field"] for ln in _ctx_lines(rec, "data_in")]
    for ln in _ctx_lines(rec, "data_in"):
        lines.append(_in_line(pg, inputs, rec, ln, period_loads, start, end, known, used_known))
    for feed in sorted({ld["feed"] for ld in period_loads} - set(named_in)):
        lines.append(_unnamed_line(pg, feed, [ld for ld in period_loads if ld["feed"] == feed]))
    for ln in _ctx_lines(rec, "data_out"):
        lines.extend(_out_lines(pg, inputs, rec, ln, start, end, known, used_known))
    lines.append(_never_left_ipad(pg, known, used_known))
    headline = _headline(pg, inputs, lines)
    not_seen = [pg.say("How many rows each file held isn't logged, so what came in is counted in customers and "
                       "products, not file size.")["text"]]
    if inputs["reads"].get("ledger_text", "").startswith("failed"):
        not_seen.append(pg.say("The import messages for this period couldn't be read on the day, so which lines didn't "
                               "come in, and why, can't be seen yet.")["text"])
    names = sorted({it for line in lines for it in line.get("items_named", [])})
    reads = [{"read": "product names", "what": "products: item number, name and short description for the items "
                                              "named on this page, this client only", "items": len(names),
              "waits_on": "Kylor's yes"}] if names and inputs.get("item_names") is None else []
    reads += [r for line in lines for r in line.get("reads_to_ask", [])]
    return {"code": inputs["code"], "as_of": as_of, "from": str(start), "version": VERSION,
            "read_from": reads_used(inputs),
            "scrubbed": bool(inputs.get("scrubbed")), "headline": headline, "lines": lines, "not_seen": not_seen,
            "reads_to_ask": reads, "known_used": sorted(used_known), "facts": len(pg.reg),
            "sentences_checked": len(pg.checked)}


BATCH_DAY = "November 13"  # the two reads of Kylor's yes (rules/import_account_reads.py)


def reads_used(inputs: dict) -> str:
    """The page header's line: which saved reads the page is built from (every page names both reads of Nov 13)."""
    r = inputs.get("reads") or {}
    used = [w for k, w in (("product_names", "product names"), ("unsaved_orders", "unsaved orders, by order"))
            if r.get(k) == "ok"]
    unused = [w for k, w in (("product_names", "product names"), ("unsaved_orders", "unsaved orders, by order"))
              if r.get(k) != "ok"]
    text = f"Built from the saved reads of {day_words(inputs['as_of'])} and the two reads of {BATCH_DAY}"
    if used:
        text += f": {_join(used)} {'is' if len(used) == 1 else 'are'} used here"
    if unused:
        text += f"; {_join(unused)} {'wasn' if len(unused) == 1 else 'weren'}'t read for this client"
    return text + ". No reads since."


def row(pg, wrong: dict, why: str, fix: str, why_cites=(), fix_cites=()) -> dict:
    """A row under a line: what's wrong, why it matters, how to fix it (LOCKED 45(a)), each part checked."""
    w = pg.say(why, list(why_cites), part="row")
    f = pg.say("How to fix it: " + fix, list(fix_cites), part="row")
    return {"text": "What's wrong: " + wrong["text"] + "\nWhy it matters: " + w["text"] + "\n" + f["text"],
            "cites": wrong["cites"] + w["cites"] + f["cites"], "parts": ["wrong", "why", "fix"]}


ROW_WHY = {
    "email_invalid": "While {it} is left out, reps can't see or order for {that} on the iPad.",
    "name_too_long": "While {it} is left out, reps can't see or order for {that} on the iPad.",
    "state_blank": "While {it} is left out, reps can't see or order for {that} on the iPad.",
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
    "email_invalid": "correct the buyer email for {that} where the client's {file} file comes from; the next update "
                     "brings {it} in. The email itself isn't in the import message and the customer isn't in eCat, so "
                     "support reads it from the client's file.",
    "name_too_long": "shorten the buyer last name for {that} where the client's {file} file comes from; the next "
                     "update brings {it} in.",
    "state_blank": "add the billing state for {that} where the client's {file} file comes from; the next update "
                   "brings {it} in.",
    "code_taken": "take the repeated customer number out of the client's customers file, or give the second line its "
                  "own number.",
    "listed_twice": "take the repeated lines out of the inventory file.",
    "no_item_number": "give each line its item number in the products file.",
    "second_file_item": "add those items to the main products file, or take their lines out of the second file.",
    "wrong_columns": "correct those lines so each has the same columns as the heading row.",
    "header_blank": "give the column a heading in the file, or take it out.",
    "picture_name": "correct the picture name in the products file.",
    "no_category": "give each a category in the products file.",
    "custom_field_missing": "add the custom field columns to the products file, or support takes out the custom "
                            "fields the client no longer uses.",
    "other": "support reads those lines in the client's file and decides.",
}


def _line(direction: str, name: str, sender: str, status: str) -> dict:
    assert status in STATUS, status
    return {"direction": direction, "file": name, "sender": sender, "status": status, "said": [], "rows": [],
            "known": [], "details": [], "not_in_notes": [], "items_named": [], "reads_to_ask": []}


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


def _in_line(pg, inputs, rec, ln, loads, start, end, known, used) -> dict:
    field, val = ln["field"], ln["value"]
    name = FILE_NAMES.get(field, field)
    sender = val.get("plain") or val["schedule"]
    mine = sorted((ld for ld in loads if ld["feed"] == field), key=lambda x: x["at"])
    rule = _feed_rule(rec, field) or _rule_from_schedule(ln)
    rhythm = rule.get("rhythm")
    logged = any(ld["feed"] == field for ld in inputs["loads"])  # a sync that logs its own updates is counted
    if field == "pricing file (org setting)" or (val.get("effect") == "not_a_feed" and not logged):
        line = _line("in", name, sender, "Can't see" if not mine else "Flowing")
        line["said"].append(pg.say("Changes to this file don't show in the import messages, so updates can't be "
                                   "counted here."))
        return line
    if not mine:
        status = "Missed" if rhythm in WATCHED else "Expected" if rhythm == "none" else "Not sent"
        line = _line("in", name, sender, status)
        last = max((ld["at"] for ld in inputs["loads"] if ld["feed"] == field), default=None)
        if status == "Missed":
            line["why"] = f"the {name.lower()} file stopped coming in"
        if last:
            line["said"].append(pg.say(f"Not sent in this period; the last update was {day_words(last)}.",
                                       [pg.day(last)]))
        else:
            first = min((ld["at"] for ld in inputs["loads"]), default=None)
            line["said"].append(pg.say(f"No updates since at least {day_words(first)}, as far back as we read.",
                                       [pg.day(first), pg.num(0, "load", scope=f"none_{field}")]) if first else
                                pg.say("Not sent in this period."))
        _count_sentence(pg, inputs, field, line)
        _known_notes(pg, known, field, line, used)
        return line
    line = _line("in", name, sender, "Flowing")
    days = sorted({_d(ld["at"]) for ld in mine})
    # On schedule? A nightly file is counted at its nightly hour (the record's usual time); an update at another hour is
    # counted once, as an extra, never as the night (the orchestrator's ruling B, Nov 17).
    if rhythm in WATCHED:
        watch = max(_d(rule["watch_from"]), start) if rule.get("watch_from") else start
        expect = [watch + timedelta(days=i) for i in range((end - watch).days + 1)]
        usual = rule.get("usual_time_utc") if rule.get("label") == "Verified" else None
        on_time = {_night(ld["at"]) for ld in mine if not usual or not _off_schedule(ld["at"], usual)}
        missed = [d for d in expect if d not in on_time]
        got = len(expect) - len(missed)
        f_got, f_all = pg.num(got, "load"), pg.num(len(expect), "load", "total")
        since = pg.day(watch)
        text = f"Came in {got} of the {len(expect)} nights since {day_words(watch)}."
        cites = [f_got, f_all, since]
        # a missed night with exactly one update at another hour that day: that update replaced it (ruling on L6, Nov 17)
        off = {}
        for ld in mine:
            if usual and _off_schedule(ld["at"], usual):
                off.setdefault(_d(ld["at"]), []).append(ld)
        later = [d for d in missed if len(off.get(d, [])) == 1]
        whole_set = val.get("effect") in ("replace", "replace_unless_delta")
        never = [d for d in missed if d not in later]
        bundle = "bundle" in str(val.get("plain") or "")
        if missed:
            bits = []
            blank = [d for d in never if d not in off]
            other = [d for d in never if d in off]  # two or more updates at other hours: listed below as extras
            if blank:
                bits.append(f"Nothing came {dates_words(blank)}")
                cites += pg.days_fact(blank)
            if other:
                bits.append(f"on {dates_words(other)} the nightly file didn't come, but updates came at other hours")
                cites += pg.days_fact(other)
            for d in later:
                hr = _local(off[d][0]["at"]).hour
                part = "morning" if hr < 12 else "afternoon" if hr < 18 else "evening"
                bits.append(f"{day_words(d)}'s {'files' if bundle else 'file'} came in the {part} instead of overnight")
                cites += pg.days_fact([d])
            text += " " + "; ".join(bits) + "."
        line["said"].append(pg.say(text, cites))
        after = [d for d in missed if d not in later and d + timedelta(days=1) in on_time]
        if after and whole_set:
            line["said"].append(pg.say(f"The next night's file came in after {dates_words(after)}, and each file "
                                       "replaces the whole set.", pg.days_fact(after)))
        ks = _match_known(known, field, "missed", used)
        explained = {_d(x) for k in ks for x in k["explains"]["missed"]}
        for k in ks:
            line["known"].append(_say_known(pg, k))
        unexplained = [d for d in missed if d not in explained]
        if missed and end in missed and end not in set(days):
            line["status"] = "Missed"
            line.setdefault("whys", []).append(f"the {name.lower()} file didn't come in on {day_words(end)}")
        if unexplained and len(missed) > len(unexplained):
            line["known"].append(pg.say(f"Why {dates_words(unexplained)} {'was' if len(unexplained) == 1 else 'were'} "
                                        "missed can't be seen in what we read.", pg.days_fact(unexplained)))
        if usual:
            extra = [ld for ld in mine if _d(ld["at"]) >= watch and _off_schedule(ld["at"], usual)
                     and _d(ld["at"]) not in later]
            if extra:
                xd = sorted({_d(ld["at"]) for ld in extra})
                n = pg.num(len(extra), "load")
                line["not_in_notes"].append(pg.say(
                    f"Not in our notes: since {day_words(watch)} it also came in {_n(len(extra), 'time')} outside the "
                    f"nightly run, on {dates_words(xd)}. Who sends those isn't recorded.", [n, pg.day(watch)] + pg.days_fact(xd)))
    else:
        n, nd = pg.num(len(mine), "load"), pg.num(len(days), "load", scope="days")
        if len(days) <= 8:
            line["said"].append(pg.say(f"{_n(len(mine), 'update')} on {_n(len(days), 'day')} ({dates_words(days)}).",
                                       [n, nd] + pg.days_fact(days)))
        else:
            line["said"].append(pg.say(f"{_n(len(mine), 'update')} on {_n(len(days), 'day')}, the last on "
                                       f"{day_words(days[-1])}.", [n, nd, pg.day(days[-1])]))
    _count_sentence(pg, inputs, field, line)
    _known_notes(pg, known, field, line, used)
    mover = str(val.get("mover", ""))
    line["ours"] = "SuperCat" in mover and "client" not in mover.split("SuperCat")[0]
    _messages(pg, inputs, field, mine, line, known, used)
    return line


def _rule_from_schedule(ln: dict) -> dict:
    """With no feed line in the record, a data_in line whose schedule says daily (e.g. "daily, about 07:10 UTC") gives
    the rhythm and the nightly hour."""
    sched = str((ln.get("value") or {}).get("schedule") or "")
    if not sched.startswith("daily"):
        return {}
    m = re.search(r"(\d{2}:\d{2}) UTC", sched)
    return {"rhythm": "daily", "label": ln["label"], **({"usual_time_utc": m.group(1)} if m else {})}


def _known_notes(pg, known, field, line, used) -> None:
    for k in _match_known(known, field, "note", used):
        line["known"].append(_say_known(pg, k))


def _off_schedule(at: str, usual: str) -> bool:
    t = datetime.fromisoformat(at[:19])
    h, m = (int(x) for x in usual.split(":"))
    target = t.replace(hour=h, minute=m, second=0)
    return abs((t - target).total_seconds()) > ON_TIME_MINUTES * 60


def _count_sentence(pg, inputs, field, line) -> None:
    what = COUNTED_BY.get(field)
    if what == "customers" and inputs.get("customers_now") is not None:
        n = pg.num(inputs["customers_now"], "customer", source="live_table")
        line["said"].append(pg.say(f"There are {inputs['customers_now']:,} customers on the iPads now.", [n]))
    products = inputs.get("products")
    if what == "products" and products is not None:
        n = pg.num(len(products), "item", source="live_table")
        line["said"].append(pg.say(f"{len(products):,} products are on the iPads.", [n]))
    if what == "stock" and products is not None and inputs.get("with_stock_row") is not None:
        have, total = inputs["with_stock_row"], len(products)
        a, b, c = (pg.num(have, "item", source="live_table"), pg.num(total, "item", "total", source="live_table"),
                   pg.num(total - have, "item", source="live_table", scope="no_stock"))
        line["said"].append(pg.say(f"{have:,} of the {total:,} products get a stock number, and {total - have:,} "
                                   "don't.", [a, b, c]))
    if what == "pictures" and products is not None:
        missing = inputs["no_main_picture"]
        a = pg.num(len(products) - len(missing), "item", source="live_table")
        b = pg.num(len(products), "item", "total", source="live_table")
        text = f"{len(products) - len(missing):,} of the {len(products):,} products show a main picture."
        cites = [a, b]
        if missing and len(missing) <= 10:
            shown = [pg.label(x) for x in missing]
            text += f" {_count_words(len(missing))} don't: {', '.join(shown)}."
            cites += [pg.code_(x) for x in missing + shown] + [pg.num(len(missing), "item", source="live_table",
                                                                       scope="no_picture")]
            line["items_named"] += missing
        elif missing:
            text += f" {len(missing):,} don't."
            cites.append(pg.num(len(missing), "item", source="live_table", scope="no_picture"))
        line["said"].append(pg.say(text, cites))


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
        if bits:
            what = "Why can't be seen" if (lines_n or whole) else "What they say can't be seen"
            line["said"].append(pg.say(_cap(" and ".join(bits)) + f". {what}: the import messages for this period "
                                       "couldn't be read.", cites))
            line["status"] = "Can't see"
        return
    groups: dict = defaultdict(lambda: {"lines": 0, "files": set(), "items": Counter(), "dates": set(), "texts": Counter(),
                                        "quiet": None, "whole": False, "last_at": None, "item_last": {}})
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
            g["last_at"] = max(g["last_at"] or ld["at"], ld["at"])
    latest = mine[-1]["at"]
    products = set(inputs.get("products") or [])
    for key in sorted(groups, key=lambda k: -groups[k]["lines"]):
        _say_group(pg, inputs, field, key, groups[key], latest, mine, products, line, known, used)


def _level_change(mine, key, field):
    """(count in the latest full update, the day that level began, the most before it), or None when it didn't
    change in the period. Small updates (under a fifth of the latest level) are skipped: they are partial files."""
    counts = [(ld["at"], sum(1 for m in ld["msgs"] or [] if classify(field, m["text"])[0] == key)) for ld in mine]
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
            line["details"].append(_record_says(pg, QUIET_WORDS["outside"]))
        elif key == "unknown_column":
            cols = sorted(g["items"])
            line["details"].append(pg.say(f"A column eCat doesn't use ({', '.join(cols)}) is skipped, and the rest of "
                                          f"the file comes in ({_over(n_lines, n_files)}).",
                                          [fl, ff] + [pg.code_(c) for c in cols]))
        else:
            what = _plain(key, g)
            quote = [pg.fact(next(iter(g["texts"])), kind="feed", metric="refusal_line")] if '"' in what else []
            line["details"].append(pg.say(f"{what} ({_over(n_lines, n_files)}). "
                                          f"{QUIET_WORDS[g['quiet']]}", [fl, ff] + quote + [
                                              pg.fact(QUIET_WORDS[g["quiet"]], kind="org", metric="known",
                                                      source="context_record")]))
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
            line["known"].extend(_say_known(pg, k) for k in ks)
            line["details"].append(said)
        elif recovered == files:
            line["details"].append(said)
        else:
            line["rows"].append(row(pg, said, f"While a file isn't used, the {line['file'].lower()} on the iPads stay "
                                    "as they were before it.", "the sender sends the file again with its heading row "
                                    "and columns; support checks which sender it was."))
            line["status"] = "Needs a look"
            line.setdefault("whys", []).append(f"{line['file'].lower()} files that weren't used")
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
        rows = _related(pg, inputs, g, line, latest)
        line["rows"].extend(rows)
        if rows:
            if line["status"] == "Flowing":
                line["status"] = "Needs a look"
            line.setdefault("whys", []).append(WHY["related_missing"])
        return
    elif items and key not in ("columns_missing", "unknown_column", "custom_field_missing"):
        shown = [f"customer #{x}" for x in named] if key in CUSTOMER_KEYS else [pg.label(x) for x in named]
        cites += [pg.code_(x) for x in named] + [pg.code_(s) for s in shown]
        text += f": {', '.join(shown)}{' and others' if len(items) > 6 else ''}"
        line["items_named"] += named
    text += f" ({_over(n_lines, n_files)}, the last on {day_words(g['last_at'])})."
    cites.append(pg.day(g["last_at"]))
    said = pg.say(text, cites)
    if ks:
        line["known"].extend(_say_known(pg, k) for k in ks)
        line["details"].append(said)
        return
    if still:
        many = len(items) > 1
        words = {"it": "they" if many else "it", "that": "those customers" if many else "that customer",
                 "file": line["file"].lower()}
        fix = ROW_FIX.get(key, ROW_FIX["other"]).format(**words)
        if line.get("ours"):
            fix = "SuperCat builds this file, so the fix is ours: " + fix
        line["rows"].append(row(pg, said, ROW_WHY.get(key, ROW_WHY["other"]).format(**words), fix))
        if line["status"] == "Flowing":
            line["status"] = "Needs a look"
        line.setdefault("whys", []).append(WHY.get(key, f"lines in the {line['file'].lower()} file that didn't come in"))
    else:
        later = pg.say(f"Not in the latest update ({day_words(latest)}).", [pg.day(latest)])
        line["details"].append({"text": said["text"] + " " + later["text"], "cites": said["cites"] + later["cites"]})


WHY = {"related_missing": "a related item that isn't a product in eCat", "email_invalid": "a customer with an email "
       "that isn't valid", "name_too_long": "a customer whose name is too long", "state_blank": "a customer with no "
       "billing state", "listed_twice": "items listed twice in the inventory file", "no_item_number": "lines with "
       "no item number", "second_file_item": "items the second products file names that the main file doesn't"}
CUSTOMER_KEYS = ("code_taken", "name_too_long", "email_invalid", "state_blank")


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
        "sale_more": f'Past the lines it lists one by one, eCat said "{one}"',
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


def _related(pg, inputs, g, line, latest) -> list[dict]:
    """One row per missing related item: which products name it, that the iPad drops the link, and what to do."""
    pairs = sorted(g["items"])
    missing = Counter(p.split(">")[1] for p in pairs)
    ordered = set(inputs.get("ordered_last_year") or [])
    known_names = inputs.get("item_names") or {}
    products = set(inputs.get("products") or [])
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
        if info.get("retired"):
            state = f"{tl} was taken out of eCat (a retired product)"
        else:
            state = f"{tl} isn't a product in eCat"
        wrong = pg.say(f"{who} {'lists' if len(owners) == 1 else 'list'} {target} as a related item, and {state}, so "
                       "the iPad doesn't show the link.", cites, part="row")
        it = "that product" if len(owners) == 1 else "those products"
        why = f"Reps looking at {it} on the iPad don't see {target} offered with {'it' if len(owners) == 1 else 'them'}."
        why_cites = [pg.code_(target)]
        if target in ordered:
            why += f" Reps ordered {target} in the past year."
        whose = "that product's" if len(owners) == 1 else "those products'"
        fix = (f"if {target} is still sold, put it back in the products file; if not, take it out of {whose} related "
               "items in the products file.")
        if line.get("ours"):
            fix = "SuperCat builds this file, so the fix is ours: " + fix
        rows.append(row(pg, wrong, why, fix, why_cites, [pg.code_(target)]))
        line["items_named"] += owners[:3] + [target]
    return rows


def _unnamed_line(pg, feed, mine) -> dict:
    line = _line("in", FILE_NAMES.get(feed, feed), "not in our notes", "Flowing")
    days = sorted({_d(ld["at"]) for ld in mine})
    n, nd = pg.num(len(mine), "load"), pg.num(len(days), "load", scope="days")
    line["said"].append(pg.say(f"{_n(len(mine), 'update')} on {_n(len(days), 'day')}, the last on "
                               f"{day_words(days[-1])}.", [n, nd, pg.day(days[-1])]))
    line["not_in_notes"].append(pg.say("Not in our notes: the client's file list doesn't name this file."))
    return line


def _out_lines(pg, inputs, rec, ln, start, end, known, used) -> list[dict]:
    field, val = ln["field"], ln["value"]
    if field == "orders":
        return _orders(pg, inputs, rec, val, start, end, known, used)
    if field == "error emails":
        s = inputs.get("settings") or {}
        n = s.get("error_email_recipient_count")
        if n is None:
            line = _line("out", "Error emails", val.get("plain", ""), "Can't see")
            line["said"].append(pg.say("Who gets them wasn't read."))
            return [line]
        if n == 0:
            line = _line("out", "Error emails", val.get("plain", ""), "Not set up")
            line["said"].append(pg.say("They go to no one."))
            if _automated(rec):  # the orchestrator's Stop 1 ruling 3: a failed night would be silent
                daily = [FILE_NAMES.get(ln["field"], ln["field"]).lower() for ln in _ctx_lines(rec, "data_in")
                         if (_feed_rule(rec, ln["field"]) or _rule_from_schedule(ln)).get("rhythm") in WATCHED]
                line["rows"].append(row(pg, pg.say("Import error emails go to no one.", part="row"),
                                        f"If a nightly file fails, no one is told: the {_join(daily)} on the iPads "
                                        "would stop updating, and nobody would know.",
                                        "support adds a recipient the client names."))
                line["status"] = "Needs a look"
                line.setdefault("whys", []).append("if a nightly file fails, no one is told")
            return [line]
        fn = pg.num(n, "org", source="live_table")
        line = _line("out", "Error emails", val.get("plain", ""), "Set up")
        line["said"].append(pg.say(f"They go to {n} {'person' if n == 1 else 'people'}.", [fn]))
        return [line]
    line = _line("out", FILE_NAMES.get(field, field.capitalize()), val.get("plain", ""), "Expected")
    line["said"].append(_record_says(pg, val.get("plain_what") or "Not counted on this page."))
    return [line]


def _record_says(pg, text: str) -> dict:
    """A sentence the client context record holds word for word: it cites the record line as its fact."""
    return pg.say(text, [pg.fact(text, kind="org", metric="known", source="context_record")])


def _automated(rec: dict) -> bool:
    """True when a file comes in on its own every day (a failed night would be silent)."""
    return any((_feed_rule(rec, ln["field"]) or _rule_from_schedule(ln)).get("rhythm") in WATCHED
               for ln in _ctx_lines(rec, "data_in"))


def _orders(pg, inputs, rec, val, start, end, known, used) -> list[dict]:
    push = _push(rec)
    erp = val.get("erp_name") or "the ERP"
    o = inputs["orders"]
    sent = o.get("sent_stored")
    lines = []
    if not o.get("by_type"):  # no order goes on from eCat: a client whose system collects them, or none at all
        line = _line("out", "Orders", val.get("plain", ""), "Expected")
        if sent and sent.get("orders_sent"):
            _sent_stored(pg, sent, line, known, used, inputs)
        elif sent:
            line["said"].append(pg.say("No orders were sent from the iPads in this period.",
                                       [pg.num(0, "order", source="audit_log", scope="sent")]))
        else:
            line["status"] = "Can't see"
            line["said"].append(pg.say("Orders sent from the iPads weren't read for this period."))
        if val.get("plain_what"):
            line["said"].append(_record_says(pg, val["plain_what"]))
        return [line]
    live = push.get("live_since")
    live_d = _d(live) if live and re.match(r"\d{4}", str(live)) else None
    line = _line("out", f"Orders to {erp}", val.get("plain", ""), "Flowing")
    if sent and sent.get("orders_sent") is not None:
        _sent_stored(pg, sent, line, known, used, inputs, erp, live_d)
    else:
        line["said"].append(pg.say("Whether each order sent from an iPad was saved in eCat couldn't be read this "
                                   "time."))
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
        line["said"].append(pg.say(f"No order sent since {day_words(live_d or start)} is stuck on its way to {erp}.",
                                   [pg.num(0, "order", source="live_table", scope="stuck"), pg.day(live_d or start)]))
    for w in fresh:
        line["rows"].append(_stuck_row(pg, w, erp))
    if fresh:
        line["status"] = "Needs a look"
        line.setdefault("whys", []).append(f"{'an order' if len(fresh) == 1 else 'orders'} stuck on the way to {erp}")
    if older:
        line["rows"].append(_older_row(pg, older, erp))
        line["status"] = "Needs a look"
        line.setdefault("whys", []).append(f"{'an older order' if len(older) == 1 else 'older orders'} not sent to {erp}")
    if went:
        line["details"].append(_went_detail(pg, went, erp))
    for k in _match_known(known, "orders", "note", used):
        line["known"].append(_say_known(pg, k))
    for k, inside in explained:
        line["known"].append(_say_known(pg, k))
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
        line["details"].append(pg.say(  # both sides (fourth-pass rulings 2 and 3): told they won't be sent; still here
            f"{_n(n, 'resubmitted order')}, written {day_words(first)} to {day_words(last)}, "
            f"{'falls' if n == 1 else 'fall'} in that time and still {'sits' if n == 1 else 'sit'} in eCat as waiting to "
            f"send: {rule}. Clearing {_them(n)} is for support.", cites))
    types = push.get("types") or {}
    for bt in o.get("by_type") or []:
        if bt["order_type"] in (types.get("never_as_sales_order") or []) and bt.get("exported"):
            ks = _match_known(known, "orders", "order_type", used)
            fe = pg.num(bt["exported"], "order", source="live_table", scope="type")
            s = pg.say(f"{bt['exported']} {bt['order_type']} orders were sent to {erp} in the last six months.",
                       [fe])
            if ks:
                line["details"].append(s)
                line["known"].extend(_say_known(pg, k) for k in ks)
            else:
                line["rows"].append(row(pg, s, f"{_cap(erp)} gets them as the wrong kind of document.",
                                        f"support sets up how these orders go to {erp}."))
                line["status"] = "Needs a look"
    lines.append(line)
    if always:
        lines.append(_always_line(pg, always, erp))
    if before:
        b = _line("out", f"Orders from before {erp} went live", "", "Expected")
        fb = pg.num(len(before), "order", source="live_table", scope="before_live")
        first, last = min(w["created_at"] for w in before), max(w["created_at"] for w in before)
        b["said"].append(pg.say(
            f"{len(before)} orders written {day_words(first)} to {day_words(last)} have not been sent to {erp}. Before "
            f"{day_words(live_d)} orders waited for the client to collect them. Whether they were keyed into {erp} by hand isn't "
            "something we can see.", [fb, pg.day(first), pg.day(last), pg.day(live_d)]))
        lines.append(b)
    if young:
        line["details"].append(pg.say(f"{_n(len(young), 'order')} from {day_words(end)} {'is' if len(young) == 1 else 'are'} "
                                      "still on the way and will be judged on the next run.",
                                      [pg.num(len(young), "order", source="live_table", scope="young"), pg.day(end)]))
    return lines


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


def _older_row(pg, older, erp) -> dict:
    """Orders written before the period, after go-live, never sent: one row, each reason with who wrote it."""
    fo = pg.num(len(older), "order", source="live_table", scope="stuck_older")
    first, last = min(w["created_at"] for w in older), max(w["created_at"] for w in older)
    reasons = _reasons(older, erp)
    cites = [fo, pg.day(first), pg.day(last)]
    bits = []
    for i, (who, msg, _raw, n) in enumerate(reasons[:4]):
        bits.append(_reason_words(who, msg, erp, n))
        cites.append(pg.num(n, "order", source="live_table", scope=f"older_reason{i}"))
        if msg:
            cites.append(pg.fact(msg, kind="order", metric="export_error", source="live_table"))
    more = sum(n for *_x, n in reasons[4:])
    if more:
        bits.append(f"{more} more for other reasons")
        cites.append(pg.num(more, "order", source="live_table", scope="older_more"))
    wrong = pg.say(f"{_n(len(older), 'older order')}, written {day_words(first)} to {day_words(last)}, "
                   f"{'has' if len(older) == 1 else 'have'} not been sent to {erp}: {_join(bits)}.", cites, part="row")
    whos = {who for who, *_x in reasons}
    fix = ["support lists them for the client and asks which are still wanted"]
    generic = False
    for who, msg, _raw, n in reasons:
        if who != "erp":
            continue
        if re.search(PO_EXISTS, msg):  # fourth-pass ruling 4: a copy-shaped order may already be there under the old PO
            copies = sum(1 for w in older if (w.get("order_parts") or 0) > 3
                         and re.search(PO_EXISTS, _norm(_erp_message(w)) or ""))
            if n - copies:
                fix.append(ERP_FIXES[0][1](n - copies, erp))
                if copies:
                    cites.append(pg.num(n - copies, "order", source="live_table", scope="older_po_new"))
            if copies:
                cites.append(pg.num(copies, "order", source="live_table", scope="older_po_copy"))
                fix.append(f"for {'the order' if copies == 1 else f'the {copies} orders'} shaped like a copy of an "
                           f"earlier order, check {erp} for the earlier order first, since a new PO number would send "
                           f"it twice")
            continue
        step = next((f(n, erp) for rx, f in ERP_FIXES if re.search(rx, msg)), None)
        if step:
            fix.append(step)
        else:
            generic = True
    if generic:
        fix.append(f"{'for the rest, ' if len(fix) > 1 else ''}where {erp} answered, correct what its answer names and "
                   "click Resend (Admin Console → Orders)")
    if "ecat" in whos:
        fix.append("where eCat's own rule stopped it, correct the order in eCat and click Resend")
    if "never" in whos:  # a never-tried order that isn't a resubmission: Resend sends it
        fix.append("one not tried yet can be sent with Resend")
    for who, _msg, _raw, n in reasons:  # fourth-pass ruling 1: the client's fix; the header may already be in the ERP
        if who == "ecat_code":
            fix.append(f"for {_the(n)} with no ship-to code, the client fills in the Ship to code (Admin Console → "
                       f"Orders → Edit), looks in {erp} for a partial order first (eCat creates the order there before "
                       f"the step that failed), and clicks Resend only if {'it' if n == 1 else 'one'} isn't there")
    return row(pg, wrong, f"eCat hasn't sent {'it' if len(older) == 1 else 'them'} to {erp}; whether anyone entered "
               f"{'it' if len(older) == 1 else 'them'} there another way can't be seen.", "; ".join(fix) + ".",
               fix_cites=cites)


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
    text = (f"{len(went)} orders in this period failed at least once and then went through (each counted once, by "
            "its last answer).")
    if mine:
        text += " eCat's own rules stopped some before sending: " + "; ".join(mine) + "."
    if theirs:
        text += f" {_cap(erp)} answered: " + "; ".join(theirs) + "."
    return pg.say(text, cites)


def _always_line(pg, orders, erp) -> dict:
    """Orders eCat's own rule refuses every time (resubmissions): a line for support, not a client row (the
    orchestrator's ruling on L5, Nov 17). Whether each original reached the ERP needs a read we don't have."""
    line = _line("out", "Resubmitted orders (for support)", "", "Needs a look")
    first, last = min(w["created_at"] for w in orders), max(w["created_at"] for w in orders)
    n = len(orders)
    refused = sum(1 for w in orders if w.get("num_failures"))
    never = n - refused
    split = (f" ({never} {'wasn' if never == 1 else 'weren'}'t tried yet)" if never and refused else "")
    line["said"].append(pg.say(
        f"{_n(n, 'order')}, written {day_words(first)} to {day_words(last)}, {'is a resubmission' if n == 1 else 'are resubmissions'}"
        f" (a copy of an earlier order){split.replace(' (', '; ', 1).rstrip(')') if split else ''}. eCat's own rule doesn't send a resubmission to {erp}, so Resend can't "
        f"clear {'it' if n == 1 else 'them'}. Whether each earlier order reached {erp} can't be seen.",
        [pg.num(n, "order", source="live_table", scope="resubmissions"), pg.day(first), pg.day(last)] +
        ([pg.num(refused, "order", source="live_table", scope="resub_refused"),
          pg.num(never, "order", source="live_table", scope="resub_never")] if split else [])))
    line["whys"] = [f"{'a resubmitted order' if n == 1 else 'resubmitted orders'} for support to check"]
    line["reads_to_ask"].append({"read": "the earlier order of each resubmission", "what": f"for each of the {n} "
                                 f"resubmitted orders, the earlier order it copies and whether that one was sent to "
                                 f"{erp}, this client only", "waits_on": "Kylor's yes"})
    return line


def _sent_stored(pg, sent, line, known, used, inputs=None, erp="the ERP", live_d=None) -> None:
    n, stored = sent["orders_sent"], sent["stored"]
    open_new = sent.get("open_nothing_stored") or 0
    fs, fst = pg.num(n, "order", "total", source="audit_log", scope="sent"), pg.num(stored + (sent.get(
        "repeats_same_total") or 0), "order", source="audit_log", scope="sent")
    if open_new == 0 and sent.get("open_changed_revisions", 0) == 0:
        line["said"].append(pg.say(f"Reps sent {n} orders from their iPads in this period, and all {n} are saved in "
                                   "eCat.", [fs, fst]))
        return
    line["said"].append(pg.say(f"Reps sent {n} orders from their iPads in this period.", [fs]))
    ks = _match_known(known, "orders", "unsaved", used)
    by_order = (inputs or {}).get("unsaved")
    sent_to = f"sent to {erp}" if erp != "the ERP" else "sent on"
    if by_order is None:  # the by-order read isn't there: the count alone
        one = open_new == 1
        wrong = pg.say(f"{open_new} of them {'isn' if one else 'aren'}'t saved in eCat.",
                       [pg.num(open_new, "order", source="audit_log", scope="unsaved")], part="row")
        rows = [row(pg, wrong, f"{'It isn' if one else 'They aren'}'t in Admin Console → Orders and "
                    f"{'wasn' if one else 'weren'}'t {sent_to}, so unless someone entered "
                    f"{'it' if one else 'them'} another way, {'it' if one else 'they'} won't ship.",
                    "bring them back from Admin Console → Orders → Order Recovery.")]
        line["reads_to_ask"].append({"read": "unsaved orders, by order", "what": "order number, type, customer, rep and "
                                     "total from the iPad's own copy, this client only", "waits_on": "Kylor's yes"})
    else:
        def is_test(o):
            return "test" in f"{o.get('customer') or ''} {o.get('customer_num') or ''}".lower()

        build = [o for o in by_order if live_d and _d(o["last_sent"]) < live_d and not is_test(o)]
        tests = [o for o in by_order if is_test(o)]
        real = [o for o in by_order if o not in build and o not in tests]
        rows = []
        if real:
            wrong = _order_list(pg, real, f"{'isn' if len(real) == 1 else 'aren'}'t saved in eCat")
            one = len(real) == 1
            it, they = ("it", "It isn") if one else ("them", "They aren")
            if erp == "the ERP":  # no push: the order email is the client's copy, and the iPad sends it either way
                rows.append(row(pg, wrong, f"{they}'t in eCat's order history (Admin Console → Orders). The iPad sends "
                                "the order email on its own, so the client may have "
                                f"{'the order' if one else 'the orders'}; whether they do can't be seen.",
                                f"restore {'it' if one else 'each one'} from Admin Console → Orders → Order Recovery, and "
                                f"ask the client to check they have {it}."))
            else:
                rows.append(row(pg, wrong, f"{they}'t in Admin Console → Orders and "
                                f"{'wasn' if one else 'weren'}'t {sent_to}, so unless someone entered "
                                f"{it} another way, {'it' if one else 'they'} won't ship.",
                                f"restore {'it' if one else 'each one'} from Admin Console → Orders → Order Recovery; "
                                f"{'it then goes' if one else 'they then go'} on like any new order."))
        if build:
            line["details"].append(_order_list(pg, build, f"{'was' if len(build) == 1 else 'were'} sent during the "
                                               f"{erp} build, before {day_words(live_d)}, and {'isn' if len(build) == 1 else 'aren'}'t saved",
                                               extra=[pg.day(live_d)]))
        if tests:
            line["details"].append(_order_list(pg, tests, f"{'is a test order' if len(tests) == 1 else 'are test orders'}"
                                               " by the customer's name and aren't saved"))
    if rows:  # a ticket no saved read shows: a detail, never the row's cause (fourth-pass ruling 5)
        for k in _match_known(known, "orders", "lead", used):
            fid = pg.fact(k["says"], kind="org", metric="lead", source="context_record")
            line["details"].append(pg.say("A lead, not shown by any saved read: " + k["says"], [fid]))
    if ks:
        line["known"].extend(_say_known(pg, k) for k in ks)
        line["details"].extend({"text": r["text"], "cites": r["cites"]} for r in rows)
    elif rows:
        line["rows"].extend(rows)
        line["status"] = "Needs a look"
        one = len(rows) == 1 and (by_order is not None and len(real) == 1 or by_order is None and open_new == 1)
        line.setdefault("whys", []).append(f"{'an order' if one else 'orders'} sent from an iPad but not saved in eCat")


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
     lambda n, erp: f"for {_the(n)} with an invalid promo code, support corrects the code (the Admin Console "
                    f"can't edit it), then clicks Resend"),
    (r"Credit Hold",  # "Customer On Credit Hold" in the reads; the scrub masks "On"
     lambda n, erp: f"for {_the(n)} whose customer is on credit hold, the client releases the hold in "
                    f"{erp}, then clicks Resend"),
    (r"can't save your changes right now",
     lambda n, erp: f"for {_the(n)} {erp} couldn't save while a record was busy, check {erp} for "
                    f"{_them(n)} first ({_them(n)} may be partly there); click Resend only if {_them(n)} isn't there"
                    if n == 1 else
                    f"for {_the(n)} {erp} couldn't save while a record was busy, check {erp} for each "
                    f"first (each may be partly there); click Resend only for one that isn't there"),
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


def _stuck_row(pg, w, erp) -> dict:
    who_ = " ".join(x for x in (w.get("rep_first_name"), w.get("rep_last_name")) if x)
    total = f"${w['total']:,.2f}"
    raw = _erp_message(w)
    who, _always = refusal(raw)
    msg = _norm(raw) if who != "erp" else _short(raw)
    cites = [pg.code_(w["order_number"]), pg.fact(total, kind="order", metric="amount", source="live_table"),
             pg.day(w["created_at"]), pg.fact(msg, kind="order", metric="export_error", source="live_table"),
             *[pg.code_(x) for x in (w.get("bill_to_company_name"), w.get("rep_first_name"), w.get("rep_last_name")) if x]]
    cust = w.get("bill_to_company_name")
    head = (f"Order {w['order_number']}{' for ' + cust if cust else ''}, {total}{', sent by ' + who_ if who_ else ''} on "
            f"{day_words(w['created_at'])}")
    if who == "no_answer":
        wrong = pg.say(f"{head}, failed once: eCat sent it to {erp}, and no answer came back in time. Nothing tries it "
                       "again on its own.", cites[:3] + cites[4:], part="row")
        return row(pg, wrong, f"It may or may not be in {erp}; if it isn't, it won't ship or be invoiced from there.",
                   f"check {erp} for the order first; click Resend (Admin Console → Orders) only if it isn't there.")
    if who == "ecat":  # the cause is server code's: the check that writes this message (REFUSALS)
        src = next(x[3] for x in REFUSALS if re.search(x[0], raw))
        cites.append(pg.fact(f"eCat didn't send it: its own rule writes this message ({src})", kind="order",
                             metric="code_behavior", source="server_code"))
    wrong = pg.say(f"{head}, is stuck: {_said(who, erp, msg)}.", cites, part="row")
    if who == "ecat":
        why = f"{_cap(erp)} didn't get it, so it won't ship or be invoiced from there until it's sent again."
        if "Warehouse custom field is required" in raw:
            why = (f"The order needs a Warehouse value that no Admin Console screen can set, so {erp} doesn't get it "
                   "and it won't ship or be invoiced from there.")
    else:
        why = f"It isn't in {erp}, so it won't ship or be invoiced from there until it's sent again."
    if "Customer number is required" in raw:
        fix = (f"find or set up the customer in {erp}, put its number in the order's Bill to code (Admin Console → "
               "Orders → Edit), then click Resend.")
    elif "Warehouse custom field is required" in raw:
        fix = ("support looks at it: no Admin Console screen can set an order's Warehouse field, and whether the rep can "
               "enter it again on the iPad hasn't been checked.")
    elif who == "ecat":
        fix = "correct on the order in eCat what eCat's rule names, then click Resend (Admin Console → Orders)."
    else:
        fix = f"correct what {erp}'s answer names, then click Resend (Admin Console → Orders)."
    return row(pg, wrong, why, fix)


def _never_left_ipad(pg, known, used) -> dict:
    line = _line("out", "Orders that never left an iPad", "", "Can't see")
    line["said"].append(pg.say("An order still on an iPad hasn't reached eCat yet, so this page can't count them."))
    for k in _match_known(known, "orders_never_reached", "note", used):
        line["known"].append(_say_known(pg, k))
    return line


def _headline(pg, inputs, lines) -> list[dict]:
    """Two sentences about the whole client, never one order: how the files coming in are doing, then what needs a
    look, each in a few words (the lines' own reasons)."""
    ins = [ln for ln in lines if ln["direction"] == "in"]
    flowing = [ln for ln in ins if ln["status"] == "Flowing"]
    quiet = [ln for ln in ins if ln["status"] in ("Not sent", "Expected")]
    blind = [ln for ln in ins if ln["status"] == "Can't see"]
    bits = [f"{len(flowing)} of the {len(ins)} files coming in {'is' if len(flowing) == 1 else 'are'} flowing"]
    cites = [pg.num(len(flowing), "load", scope="flowing"), pg.num(len(ins), "load", "total", scope="flowing")]
    if quiet:
        bits.append(f"{len(quiet)} {'wasn' if len(quiet) == 1 else 'weren'}'t sent in this period, which is usual for "
                    f"{'it' if len(quiet) == 1 else 'them'}")
        cites.append(pg.num(len(quiet), "load", scope="quiet"))
    if blind:
        bits.append(f"{len(blind)} can't be fully seen")
        cites.append(pg.num(len(blind), "load", scope="blind"))
    first = bits[0] + ("; " + ", and ".join(bits[1:]) if len(bits) > 1 else "") + "."
    out = [pg.say(first, cites, part="headline")]
    whys = [w for ln in lines for w in ln.get("whys", [])]
    whys = list(dict.fromkeys(whys))
    if whys:
        out.append(pg.say("Needs a look: " + _join(whys) + ".", part="headline"))
    else:
        out.append(pg.say("Nothing on this page needs a look.", part="headline"))
    return out


def _join(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


# ------------------------------------------------------------------------------------------------ output

def page_text(acc: dict) -> str:
    """The page as plain text (the golden set's answer and the run record's line)."""
    out = [" ".join(s["text"] for s in acc["headline"])]
    if acc.get("read_from"):
        out.append(acc["read_from"])
    for ln in acc["lines"]:
        out.append(f"{ln['file']} [{ln['status']}]: " + " ".join(s["text"] for s in ln["said"]))
        for key in ("known", "not_in_notes", "rows", "details"):
            for s in ln[key]:
                out.append(f"  {key}: {s['text']}")
    out.append("Not seen: " + " ".join(acc["not_seen"]))
    return "\n".join(out)


CSS = """:root{--bg:#fff;--fg:#1d1d1f;--mute:#6e6e73;--line:#e3e3e8;--ok:#1f7a3a;--warn:#a35a00;--bad:#b3261e;--card:#f7f7f9}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf0;--mute:#9a9aa2;--line:#2c2c31;--ok:#5cc27a;--warn:#e0a24a;--bad:#ff7b72;--card:#1c1c20}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:19px;margin:36px 0 8px;border-top:2px solid var(--line);padding-top:16px}
h3{font-size:13px;margin:18px 0 6px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
.sub,.small{color:var(--mute);font-size:13px}.head{background:var(--card);border-radius:8px;padding:12px 14px;margin:12px 0}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid var(--line);padding:8px 6px;vertical-align:top;text-align:left}
th{font-size:12px;color:var(--mute)}td:first-child{width:22%}td:nth-child(2){width:12%;font-weight:600}
.s-Flowing,.s-Set{color:var(--ok)}.s-Expected,.s-Not-sent{color:var(--mute)}.s-Needs,.s-Missed,.s-Not-set{color:var(--bad)}.s-Can{color:var(--warn)}
.row{border-left:3px solid var(--warn);padding:4px 10px;margin:8px 0}.known{border-left:3px solid var(--line);padding:4px 10px;margin:8px 0;color:var(--mute)}
details{margin:6px 0}summary{cursor:pointer;color:var(--mute);font-size:13px}"""


def _h(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def _cls(status: str) -> str:
    return {"Flowing": "s-Flowing", "Set up": "s-Set", "Expected": "s-Expected", "Not sent": "s-Not-sent",
            "Needs a look": "s-Needs", "Missed": "s-Missed", "Not set up": "s-Not-set", "Can't see": "s-Can"}[status]


def page_html(accounts: list[dict], names: dict, title: str, intro: str) -> str:
    e = html.escape
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
             f"content='width=device-width,initial-scale=1'><title>{e(title)}</title><style>{CSS}</style></head><body>",
             f"<h1>{e(title)}</h1><p class='sub'>{e(intro)}</p>"]
    for acc in accounts:
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']}): every import, {day_words(acc['from'])} to "
                     f"{day_words(acc['as_of'])}</h2>")
        parts.append(f"<p class='sub'>{e(acc.get('read_from', ''))}</p>")
        parts.append("<div class='head'>" + e(" ".join(s["text"] for s in acc["headline"])) + "</div>")
        for direction, label in (("in", "Coming in"), ("out", "Going out")):
            parts.append(f"<h3>{label}</h3><table><tr><th>File</th><th>Status</th><th>What happened</th></tr>")
            for ln in (x for x in acc["lines"] if x["direction"] == direction):
                cell = e(" ".join(s["text"] for s in ln["said"]))
                cell += "".join(f"<div class='known'>{e(s['text'])}</div>" for s in ln["known"])
                cell += "".join(f"<div class='known'>{e(s['text'])}</div>" for s in ln["not_in_notes"])
                cell += "".join(f"<div class='row'>{_h(s['text'])}</div>" for s in ln["rows"])
                if ln["details"]:
                    cell += ("<details><summary>More on this file</summary>" +
                             "".join(f"<p class='small'>{e(s['text'])}</p>" for s in ln["details"]) + "</details>")
                sender = f"<br><span class='small'>{e(ln['sender'])}</span>" if ln["sender"] else ""
                parts.append(f"<tr><td>{e(ln['file'])}{sender}</td><td class='{_cls(ln['status'])}'>"
                             f"{e(ln['status'])}</td><td>{cell}</td></tr>")
            parts.append("</table>")
        parts.append("<p class='small'><b>Not on this page:</b> " + e(" ".join(acc["not_seen"])) + "</p>")
        if acc["reads_to_ask"]:
            parts.append("<p class='small'><b>Reads that would add to it (none run; each waits on Kylor's yes):</b> "
                         + e("; ".join(f"{r['read']}: {r['what']}" for r in acc["reads_to_ask"])) + "</p>")
        if acc.get("context_read"):
            parts.append("<p class='small'><b>Context read first:</b> " + e(acc["context_read"]) + "</p>")
    parts.append("</body></html>")
    return "\n".join(parts)


# ------------------------------------------------------------------------------------------------ main

QUESTION = "Did every file come in, and did every order go out, for this client this period?"


def evaluate(fx: dict):
    """The golden set's entry (rules/run_rules.py, rule key IA): fx names a frozen inputs file and a context record.
    The answer is the page as text; the outcome is an alert when any line needs a look."""
    from common import ALERT, NOTHING, Result

    root = DATA_OPS.parent.parent
    inputs = json.loads((root / fx["account_inputs"]).read_text(encoding="utf-8"))
    rec = fx.get("record_inline") or load_record(fx["record"])
    acc = build(inputs, rec)
    look = any(ln["status"] in ("Needs a look", "Missed") for ln in acc["lines"])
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
                         f"Private. Built by rules/import_account.py v{VERSION} from the saved reads of {a.as_of} and "
                         f"the two reads of {BATCH_DAY} (product names; unsaved orders, by order); no reads since. Every number, date and code on it is a typed fact, and every sentence passed the claim "
                         "check and the plain-words gate. Rebuilt after the fourth verifier pass (2 fixes on L5's page and three calls); not yet re-verified.")
        (out / f"import_account_{a.as_of}.html").write_text(page, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
