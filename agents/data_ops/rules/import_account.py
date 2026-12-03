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
import erp_replies as ER  # noqa: E402
import ftp_files as FF  # noqa: E402
import message_catalog as MC  # noqa: E402
import picture_match as PM  # noqa: E402
import patterns as P  # noqa: E402
import plain_words  # noqa: E402
import row_checks  # noqa: E402
from claim_check import Card, Claim, Part  # noqa: E402
from facts import Registry  # noqa: E402

VERSION = "0.12"  # Kylor's 11-20d read, round 2: the failing value, pictures under another name, versions; one answer per row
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
STATUS = ("Up to date", "Needs attention", "Confirm", "Set at setup", "Not set up", "Live")  # round 2: no "SuperCat is fixing"
OLD_STATUS = ("Flowing", "Needs a look", "Missed", "Expected", "Not sent", "Can't see", "Set up")  # never a status now
# A file's rhythm (LOCKED 52(a)), from its data_in line's "rhythm" in the client context record.
RHYTHMS = ("automated", "by_hand", "set_at_setup", "follows_products")
EVERY = ("day", "twice_a_day", "week", "month", "hour")
# v0.8 (PLUMBING B; LOCKED 56): all fourteen pages are built the same way. There are no drafts and no placeholder row:
# a situation with no pattern fails the build (LOCKED 54(b)); a message with no catalog entry is listed for Kylor; a
# row a gate refuses is not rendered and is listed by name (client, file, reason).
DRAFTS = ("L7", "L8", "L9", "L10", "L11", "L12", "L13", "L14")  # the eight Kylor added on 2026-11-19 (their reads)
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
    "no": "box.no", "extras": "extras.inventory", "fold": "head.fold",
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
              "Product Image Downloads": "Picture sync", "Portal Invoice Tracking Data": "Shipment tracking"}
COUNTED_BY = {"Customers": "customers", "Inventory": "stock", "Products": "products", "Images": "pictures"}
WATCHED = ("nightly", "daily")
ON_TIME_MINUTES = 90  # a load within this of the record's usual time is the scheduled one (the clocks moved Nov 1)


# ------------------------------------------------------------------------------------------------ messages
# Every import-log message is read with the message catalog (rules/message_catalog.py, LOCKED 56(a)): its entry says
# what eCat did, who fixes it, the row it makes and the sentence, with the message's own values in it. A message no
# entry matches is listed for Kylor (by file and shape, no values) and never rendered. The old hand-sorted kinds
# (MESSAGES, MSG_KINDS, the draft placeholder) are gone (PLUMBING B; LOCKED 56(e)).


def msg_hit(feed: str, sev: str | None, text: str) -> dict | None:
    """The catalog's reading of one stored message, or None."""
    return MC.classify(feed, sev, text)


def parse_block(text: str) -> list[dict]:
    """The messages in one import-log block, as stored ("Line N: " kept), each with its severity."""
    return [{"kind": sev, "text": t} for sev, t in MC.messages(text or "")]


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


LIVE_READS = ("live_days", "live_latest", "setup", "orders_now", "orders_waiting_now", "unsaved_now")  # import_account_reads
EXTRA_DIR = "plumbing_d"  # beside the live reads: empty_groups, group_sets_<code>, pictures_named (PLUMBING, cause 5)


def setup_of(row: dict | None) -> dict | None:
    """The org's setups a check applies to (LOCKED 56(d)), from the live setup read: orders exported to an ERP or by
    email only, Sales Portal on, options used, and the order item number script's option groups (the codes it names,
    read from the script's text). The export type itself and the script text are not kept."""
    if not row:
        return None
    script = row.get("item_number_script") or ""
    sets = sorted(set(re.findall(r"optionTypeCode\s*===?\s*['\"](OptionSet\d+)['\"]", script)),
                  key=lambda x: int(x[len("OptionSet"):]))  # eCat's own option set names only, never a client's codes
    every = bool(re.search(r"options\.map\(\s*function\s*\(\s*\w+\s*\)\s*\{\s*return\s+\w+\.sortValue", script))
    return {"order_export": bool((row.get("export_type") or "").strip()),
            "ipad_emails_orders": bool(row.get("send_order_email_on_submit")),
            "sales_portal": bool(row.get("sales_portal")),
            "options_used": bool(row.get("imports_options")) or int(row.get("options") or 0) > 0,
            "option_groups": int(row.get("option_groups") or 0),
            "item_script": {"option_sets": sets, "every_sort_value": every} if script.strip() else None,
            # Skip Non-Confirmed Orders (a superadmin setting; order_exporting.rb:113): on, eCat sends only confirmed
            # orders and never a quote (round 2, note 8: quotes are flagged only where the org sends them)
            "skip_nonconfirmed": bool(row["skip_nonconfirmed"]) if "skip_nonconfirmed" in row else None}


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


def collect(raw: Path, code: str, as_of: str, live: Path | None = None, ftp: Path | None = None,
            pictures: Path | None = None, more: Path | None = None) -> dict:
    """The account's inputs for one client from the saved reads, and, when live is given, the reads made at build time
    (rules/import_account_reads.py --batch live; LOCKED 56(b)): each file's loads through the build day, the latest
    load of each file with its messages, the org's setup, and the orders as they stand. No network, no database."""
    org = ORGS[code]
    reads, status = {}, {}
    for name in ("ledger_counts", "ledger_text", "cr1_count", "inv", "px1_context", "px1_files", "a1_orders", "a1_waiting",
                 "a1_failed", "ot6_sent", "recipients", "l4_held"):
        reads[name], status[name] = _read(raw, name, org)
    lv = {}
    if live is not None:
        for name in LIVE_READS:
            lv[name], status["live_" + name.removeprefix("live_")] = _read(live, name, org)
    extra = {}  # the reads of PLUMBING cause 5, beside the live reads: empty option groups and picture names
    # round 2 (note 10): the items on $0 orders not saved in eCat, to check against the products file before flagging
    for d_ in [x for x in (more, live) if x is not None]:
        rows_, st_ = _read(d_, "unsaved_items", org)
        if rows_ is not None:
            extra["unsaved_items"] = [{"number": r["number"], "items": [
                {k: i.get(k) for k in ("itemNumber", "quantity", "itemPrice")}
                for i in (json.loads(r["items"]) if isinstance(r["items"], str) else r["items"]) if isinstance(i, dict)]}
                for r in rows_]  # item codes only, no descriptions; a list, so the scrub tokens the order numbers
            status["unsaved_items"] = st_
            break
    else:
        status["unsaved_items"] = "not read"
    if live is not None and (live.parent / EXTRA_DIR).is_dir():
        d = live.parent / EXTRA_DIR
        rows, status["empty_groups"] = _read(d, "empty_groups", org)
        if rows is not None:
            extra["empty_groups"] = []
            for r in rows:
                sets, _status = _read(d, f"group_sets_{r['code']}", org)
                extra["empty_groups"].append({"code": r["code"], "line": int(r["rn"]) + 1,
                                              "sets": sorted({x["option_set"] for x in sets or [] if x["option_set"]})
                                              if sets is not None else None})
        rows, st_cm = _read(d, "customer_match", org)
        if rows is not None:
            status["customer_match"] = st_cm  # per waiting order with no customer number: the existing customer it matches, best
            # first (phone and street number both, then either); 2026-12-02 self-review
            best = {}
            for r in rows:
                score = 2 * bool(r.get("phone_same")) + bool(r.get("number_same"))
                if score > best.get(r["order_number"], (0, None))[0]:
                    best[r["order_number"]] = (score, {"code": r["code"], "name": r["name"], "city": r.get("city"),
                                                       "phone": bool(r.get("phone_same")),
                                                       "street": bool(r.get("number_same"))})
            extra["customer_match"] = {k: v[1] for k, v in best.items()}
        rows, st_pn = _read(d, "pictures_now", org)
        if rows is not None:  # 12-03 self-review (rule 8): products with a picture now, or deleted, since the read
            status["pictures_now"] = st_pn
            extra["pictures_fixed"] = sorted({r["item_number"] for r in rows})
        for f_ in sorted(d.glob(f"day_events_*_{org}.json")):  # 12-03: the imports of one day, with their files
            day_ = f_.stem[len("day_events_"):-len(f"_{org}")]
            rows_, st_ = _read(d, f"day_events_{day_}", org)
            if rows_ is not None:
                extra.setdefault("day_events", {})[day_] = [list(r_.get("feeds") or []) for r_ in rows_]
        rows, status["pictures_named"] = _read(d, "pictures_named", org)
        if rows:
            extra["pictures_named"] = rows[0]
    texts = {}
    for r in reads["ledger_text"] or []:
        texts[(r["event_id"], r["block_no"])] = parse_block(r.get("block_text") or "")
    text_from = min((r["loaded_at"] for r in reads["ledger_text"] or []), default=None)
    loads, table, index = [], [], {}

    def refs_of(msgs):
        if msgs is None:
            return None
        out = []
        for m in msgs:
            k = (m["kind"], m["text"])
            if k not in index:
                index[k] = len(table)
                table.append([m["kind"], m["text"]])
            out.append(index[k])
        return out

    def outside(feed, msgs):  # how many different items "not a product" lines name, on the real item numbers
        its = set()
        for m in msgs or []:
            h = msg_hit(feed, m["kind"], m["text"])
            if h and h["entry"]["id"] == "inventory_item_not_in_catalog":
                its.add((h["groups"].get("item") or h["groups"].get("row_item") or m["text"]).strip())
        return len(its)

    for r in reads["ledger_counts"] or []:
        msgs = texts.get((r["event_id"], r["block_no"]))
        loads.append({"at": r["loaded_at"][:19], "feed": r["feed"], "fatal": r["fatal"], "lines": r["refused_lines"],
                      "warnings": r["warnings"], "msgs": refs_of(msgs), "event": r["event_id"]})
        n = outside(r["feed"], msgs)
        if n:
            loads[-1]["outside_items"] = n
    latest = {}
    if live is not None:
        saved_to = max((ld["at"] for ld in loads), default="")
        for r in lv.get("live_days") or []:  # every load since the saved reads end, counted (no text)
            for i, t in enumerate(r["times"]):
                at = str(t).replace("T", " ")[:19]
                if at <= saved_to:
                    continue
                loads.append({"at": at, "feed": r["feed"], "fatal": r["fatal"][i], "lines": r["refused_lines"][i],
                              "warnings": r["warnings"][i], "msgs": None, "counted": True})
        for r in lv.get("live_latest") or []:  # the latest load of each file, with its messages, read live
            at = str(r["loaded_at"]).replace("T", " ")[:19]
            msgs = parse_block(r.get("block_text") or "")
            cut = int(r.get("block_chars") or 0) > len(r.get("block_text") or "")
            if cut and msgs:
                msgs = msgs[:-1]  # the last message may be cut mid-way: it is not read
            latest[r["feed"]] = {"event": r["event_id"], "at": at, "fatal": r["fatal"], "lines": r["refused_lines"],
                                 "warnings": r["warnings"], "cut": cut, "msgs": refs_of(msgs)}
            same = [ld for ld in loads if ld["feed"] == r["feed"] and ld["at"] == at]
            if same:
                for ld in same:
                    ld.update(msgs=latest[r["feed"]]["msgs"], event=r["event_id"], counted=False, cut=cut)
            else:
                loads.append({"at": at, "feed": r["feed"], "fatal": r["fatal"], "lines": r["refused_lines"],
                              "warnings": r["warnings"], "msgs": latest[r["feed"]]["msgs"], "event": r["event_id"],
                              "cut": cut})
        loads.sort(key=lambda ld: ld["at"])
    for r in (lv.get("orders_waiting_now") if lv.get("orders_waiting_now") is not None else reads["a1_waiting"]) or []:  # the number of parts in the order number: eCat's resubmission rule counts them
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
    if lv.get("unsaved_now") is not None:  # as it stands at the build day: a recovered order is gone from it
        unsaved = lv["unsaved_now"]
    for o in unsaved or []:  # a resubmission from the iPad carries one more part (-1): counted on the real number
        o["order_parts"] = len(str(o.get("number") or "").split("-"))
    fresh = live.parent / EXTRA_DIR if live is not None else None  # 12-03: a follows read made at build time wins
    follows, status["follows_products"] = _follows(fresh if fresh and (fresh / f"follows_products_{org}.json").is_file()
                                                   else batch, org)
    fixed_ = set(extra.get("pictures_fixed") or [])
    if follows and fixed_:  # 12-03 self-review (rule 8): a product with a picture now, or deleted, isn't a picture gap
        gone = 0
        for r_ in follows["rows"]:
            if "picture" in r_["lacks"] and r_["item"] in fixed_:
                r_["lacks"].remove("picture")
                gone += 1
        follows["rows"] = [r_ for r_ in follows["rows"] if r_["lacks"]]
        follows["gaps"]["picture"] = max(0, int(follows["gaps"]["picture"] or 0) - gone)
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
    out = {
        "code": code, "as_of": as_of, "version": VERSION,
        **({"reads_on": as_of} if raw.name == EIGHT_DIR else {}),
        "reads": status, "text_from": text_from[:10] if text_from else None,
        "messages": table, "loads": loads, "older": older, **({"read_notes": notes} if notes else {}),
        # the earliest "last changed" among the products (the picture read of the as-of day): when it is later than a
        # file's last update, every product changed since, and "added or changed since" says nothing (round 2, 11)
        "products_changed_from": min(changed)[:19] if changed else None,
        "customers_now": (reads["cr1_count"] or [{}])[0].get("customers_now"),
        "products": sorted(r["item"] for r in products) if reads["px1_context"] else None,
        "no_main_picture": sorted(r["item"] for r in products if r["t"] != "true"
                                  and r["item"] not in set(extra.get("pictures_fixed") or []))
        if reads["px1_context"] else None,
        "ordered_last_year": sorted(ordered) if reads["px1_context"] else None,
        "with_stock_row": inv["active_products_with_stock_row"] if inv else None,
        "item_names": names if status["product_names"] == "ok" else None,
        "unsaved": unsaved, "follows": follows, "order_fields": fields,
        **_v07_reads(raw, org, status),
        "settings": settings,
        "latest": latest, "setup": setup_of((lv.get("setup") or [None])[0]), "live": live is not None, **extra,
        "orders": {"by_type": reads["a1_orders"],
                   "waiting": lv["orders_waiting_now"] if lv.get("orders_waiting_now") is not None else reads["a1_waiting"],
                   "failed": lv["orders_now"] if lv.get("orders_now") is not None else reads["a1_failed"],
                   "sent_stored": (reads["ot6_sent"] or [None])[0], "held": (reads["l4_held"] or [None])[0]},
    }
    if ftp is not None:
        out.update(ftp_checks(out, code, as_of, Path(ftp), Path(pictures) if pictures else None, follows))
    return out


# ------------------------------------------------------------------------------------------------ round 2: the saved
# FTP files and eCat's picture record (Kylor's read of the 11-20d pages, rules 4, 7a and 7b; plan/tasks/PLUMBING.md, last
# section). Read once at collect time into plain JSON, so the frozen, scrubbed copies carry them and build() reads no
# file: the failing value of every message on each file's latest load that names a record (rules/ftp_files.py), and
# for every product without a picture what the products file names and whether it is there under another name, with
# the versions of one base item and the FTP folder's leftovers (rules/picture_match.py).
VALUE_ENTRIES = ("customer_invalid", "customer_shipto_invalid", "product_text_cut", "option_group_no_options",
                 "option_group_codes_unknown", "inventory_arrival_date_unread") + FF.QUOTE_ENTRIES
# A products file column that hides a product from reps, by its normalised name: (what the page calls it, how the value
# hides it). "no": a no value hides it (eCatVisible N, Active false); "yes": any yes or mark hides it (Discontinued ***).
HIDE_COLS = {"ecatvisible": ("not shown in eCat", "no"), "visible": ("not shown", "no"),
             "showinecat": ("not shown in eCat", "no"), "active": ("inactive", "no"), "isactive": ("inactive", "no"),
             "inactive": ("inactive", "yes"), "notfordisplay": ("not for display", "yes"),
             "discontinued": ("discontinued", "yes"), "hidden": ("hidden", "yes"),
             # an ERP export's item type: N is a non-stock charge (delivery, storage, card fees, sales tax), never a
             # product a rep opens; verified on one client's own file 2026-12-02 (all 17 N rows are charges, every
             # product is R): a picture row asked for pictures of delivery and tax charges
             "prodtype": ("as a charge, not a product", "eq:n")}


def _hides(v: str, how: str) -> bool:
    v = (v or "").strip().lower()
    if how.startswith("eq:"):
        return v == how[3:]
    if how == "no":
        return v in ("n", "no", "false", "0", "f")
    return bool(v) and v not in ("n", "no", "false", "0", "f")


PICTURE_READS = ("picture_candidates", "picture_candidate_tails", "picture_candidates_count")


def value_key(feed: str, at: str, entry: str, line) -> str:
    return f"{feed}|{str(at)[:19]}|{entry}|{line or ''}"


def _num0(x: str) -> bool:
    try:
        return float(str(x).replace("$", "").replace(",", "")) == 0
    except ValueError:
        return False


def ftp_checks(inputs: dict, code: str, as_of: str, ftp: Path, pictures: Path | None, follows: dict | None) -> dict:
    org = ORGS[code]
    short = FF.load_codes(ftp).get(code)
    ss = FF.SavedSet(ftp, short) if short else None
    out = {"ftp": {"set": ftp.name, "found": bool(ss and ss.files)}}
    table = inputs.get("messages") or []
    values = {}
    for feed in sorted({ld["feed"] for ld in inputs["loads"]}):
        read = [ld for ld in inputs["loads"] if ld["feed"] == feed and ld.get("msgs") is not None]
        if not read:
            continue
        ld = read[-1]
        for i in ld["msgs"]:
            kind, text = table[i]
            hit = MC.classify(feed, kind, text)
            if not hit or hit["entry"]["id"] not in VALUE_ENTRIES:
                continue
            k = value_key(feed, ld["at"], hit["entry"]["id"], hit["groups"].get("line"))
            if k not in values:
                v = FF.value_for(ss, hit["entry"]["id"], feed, hit["groups"], ld["at"])
                v.pop("raw", None)
                values[k] = v
    out["values"] = values
    if ss is not None and ss.files and inputs.get("unsaved_items"):  # round 2, note 10: each $0 order's items in the
        # latest products file: there or not, marked a sample, and priced $0 at every price level reps order from
        f = ss.latest("products.csv", as_of)
        if f:
            head, recs = ss.records(f)
            ic = next((i for i, h in enumerate(head) if h in ("baseitemcode", "itemnumber", "item")), None)
            scol = next((i for i, h in enumerate(head) if h == "sample"), None)
            pcs = [i for i, h in enumerate(head) if re.match(r"price_?[a-z0-9]", h)]  # the price levels (Price_<code>)
            by = {r[ic].strip(): r for r in recs.values() if ic is not None and len(r) > ic}
            zi = []
            for o_ in inputs["unsaved_items"]:
                zi.append({"number": o_["number"], "items": []})
                for it in o_["items"]:
                    code_ = str(it.get("itemNumber") or "").strip()
                    r = by.get(code_)
                    prices = [r[i] for i in pcs if r is not None and len(r) > i and r[i].strip()] if r else []
                    zi[-1]["items"].append({"item": code_, "in_file": r is not None,
                                    "sample": bool(r is not None and scol is not None and len(r) > scol and
                                                   r[scol].strip().upper() in ("Y", "YES", "TRUE", "1")),
                                    "zero": bool(prices) and all(_num0(x) for x in prices)})
            out["zero_items"] = {"file": f["path"].name, "orders": zi}
    if ss is None or not ss.files:
        return out
    # a file that came in with its headings and no rows (the red team of the 11-24b pages, P1): the latest saved copy of
    # each file type, and from the folder's listing the run of same-size copies before it (".bak" only; the server
    # keeps a few, so "since at least" when the run reaches the oldest one kept)
    empty, listing = {}, ss.leftovers("data")
    for feed in sorted({ld["feed"] for ld in inputs["loads"]}):
        base = FF.FEED_FILE.get(feed)
        mine = [ld for ld in inputs["loads"] if ld["feed"] == feed and str(ld["at"])[:10] <= as_of]
        f = ss.for_load(feed, mine[-1]["at"]) if base and mine else None
        if f is None or f["kind"] != "bak":
            continue
        _h, rows_ = ss.records(f)
        if any(any(x.strip() for x in r_) for r_ in rows_.values()):
            continue
        size = f["path"].stat().st_size
        ent = sorted(((m.group("d"), m.group("kind"), e["size"]) for e in listing for m in [FF.STAMP.match(e["name"])]
                      if m and m.group("base").lower() == base and m.group("d") <= as_of.replace("-", "")))
        baks = [x for x in ent if x[1] == "bak"]
        run = []
        for d_, _k, sz in reversed(baks):
            if sz != size:
                break
            run.append(d_)
        if not run:
            run = [f["at"].strftime("%Y%m%d")]
        iso = lambda d_: f"{d_[:4]}-{d_[4:6]}-{d_[6:8]}"  # noqa: E731
        empty[feed] = {"n": len(run), "since": iso(run[-1]), "last": iso(run[0]), "atleast": len(run) == len(baks),
                       "file": f["path"].name}
    out["empty_files"] = empty
    # pictures (7a, 7b): the products file of the as-of day, the products without a picture, what eCat took
    prodf = ss.latest("products.csv", as_of)
    missing = list(inputs.get("no_main_picture") or [])
    if prodf is None:
        return out
    header, rows = ss.records(prodf)
    kc, ic = FF._col(header, ("baseitemcode",)), FF._col(header, ("imagefilename",))
    dc = FF._col(header, ("shortdesc", "mediumdesc", "longdesc"))
    hide_cols = [(i, how) for i, h in enumerate(header) for how in [HIDE_COLS.get(FF._norm(h))] if how]
    prods = {}
    for r in rows.values():
        if kc is None or kc >= len(r) or not r[kc].strip():
            continue
        named = [x.strip() for x in (r[ic] if ic is not None and ic < len(r) else "").split(",") if x.strip()
                 and not re.fullmatch(r"(?i)[0.\-]+|n/?a|none|null", x.strip())]  # "0" is no name (L11 BP52-WWOK, 12-03)
        hidden = next((how[0] for i, how in hide_cols if i < len(r) and _hides(r[i], how[1])), None)
        prods.setdefault(r[kc].strip(), {"named": named, "desc": (r[dc].strip() if dc is not None and dc < len(r)
                                                                   else "")[:80], "hidden": hidden})
    # who else names a picture: a rename onto a name more than one product gives, or of a picture another product
    # names, puts the wrong picture on a product (the red team of the 11-24b pages, L10 and L11)
    users = Counter(PM.force_jpg(n).lower() for p_ in prods.values() for n in p_["named"][:1])
    any_named = Counter(PM.force_jpg(n).lower() for p_ in prods.values() for n in p_["named"])
    if missing:
        have_by: dict = defaultdict(list)
        cand_count = None
        if pictures is not None:
            rows_c, _s = _read(pictures, "picture_candidates", org)
            for r in rows_c or []:
                have_by[r["code"]] += [(n, "ecat") for n in r["names"] or []]
            rows_t, _s = _read(pictures, "picture_candidate_tails", org)
            if rows_t:  # one line per code: the code, the count, the shortest candidate's part after the code
                for ln in (rows_t[0].get("tails") or "").split("\n"):
                    key, _n, tail = (ln.split(" ", 2) + ["", ""])[:3]
                    if key:
                        have_by[key].append(("\0" + tail, "ecat"))  # the head is the product's own code, read without case
            rows_n, _s = _read(pictures, "picture_candidates_count", org)
            cand_count = (rows_n or [None])[0]
        left = []
        for f in ss.leftovers("images"):
            lo = PM.leftover(f["name"], f["size"])
            left.append(dict(f, **lo))
        codes_n = {PM.norm(c) for c in prods}
        items = {}
        for it in missing:
            p_ = prods.get(it)
            key = PM.norm(it.split("/", 1)[0])
            have = [((it.split("/", 1)[0] + n[1:]) if n.startswith("\0") else n, src) for n, src in have_by.get(key, [])]
            have += [(f["name"], "ftp") for f in left if f["why"] in ("waiting", "extension")]
            fails = [(f["base"], "failed") for f in left if f["why"] in ("empty", "brackets", "failed")]
            if p_ is None:
                items[it] = {"cls": "not_in_file"}
                continue
            have = [h for h in have if PM.same_version(it, h[0])]  # never another finish's picture
            m = PM.match_picture(it, p_["named"], have, codes_n)
            if m and p_["named"] and m["by"] == "code":
                m = None  # 12-03 self-review (rule 9): the file names its own pictures (L13 131123 names six finish
                # pictures); a picture named for the bare code is a guess at which one, so no proposal
            if m and PM.split_ext(m["have"])[1].lower() not in PM.SHOWN_EXT:
                tif = m["have"]  # 12-03 (L11 "50552-BNK-SF.tif"): only in a format the iPad can't show; naming or
                m = None  # renaming it doesn't help, a .jpg copy does
            else:
                tif = None
            if m and m["kind"] != "same" and p_["named"] and (users[(m["want"] or "").lower()] > 1 or
                                                             any_named[m["have"].lower()] > 0):
                m = None  # the name is shared, or the picture is another product's: no proposal
            fm = PM.match_picture(it, p_["named"], fails, codes_n) if fails else None
            if fm and (m is None or m["kind"] != "same"):
                lf = next(f for f in left if f["base"] == fm["have"])
                items[it] = {"cls": "failed", "left": lf["name"], "why": lf["why"], "want": fm["want"] or
                             PM.rename_to(lf["base"])}
            elif not p_["named"]:
                items[it] = {"cls": "unnamed_found", "have": m["have"], "kind": m["kind"], "src": m["source"]} if m else \
                    {"cls": "unnamed"}
            elif m is None:
                items[it] = {"cls": "named_missing", "want": PM.force_jpg(p_["named"][0])}
                if tif:
                    items[it]["only_as"] = tif
            else:  # there under another name: rename the picture to the named one, or (a picture named for the item
                # code) name it in the products file; eCat's own record of that very name: upload it again
                items[it] = {"cls": "named_same" if m["kind"] == "same" else "named_found", "have": m["have"],
                             "want": m["want"], "kind": m["kind"], "src": m["source"],
                             # a rename happens in the FTP folder only: a picture eCat already took is named instead
                             "act": "again" if m["kind"] == "same" else
                             ("rename" if m["by"] == "want" and m["source"] == "ftp" else "name")}
            if p_.get("hidden"):
                items[it]["hidden"] = p_["hidden"]
        fam = PM.families(prods, [it for it in missing if it in prods and not prods[it].get("hidden")])
        used_left = {v.get("left") for v in items.values()} | {v.get("have") for v in items.values() if v.get("src") == "ftp"}
        out["pictures_check"] = {
            "file": prodf["path"].name, "day": prodf["at"].date().isoformat(), "rows": len(prods), "has_column": ic is not None,
            "items": items, "families": fam,
            "left": [{"name": f["name"], "why": f["why"], "size": f["size"]} for f in left
                     if f["why"] != "waiting" and f["name"] not in used_left],
            "candidates": cand_count}
    # stories (the orchestrator's item 8): the products in the products file with no line in the stories file
    storyf = ss.latest("stories.csv", as_of)
    if storyf is not None and follows and (follows.get("gaps") or {}).get("story"):
        sh, srows = ss.records(storyf)
        skc = FF._col(sh, ("baseitemcode", "itemnumber"))
        with_story = {r[skc].strip() for r in srows.values() if skc is not None and skc < len(r)}
        out["stories_check"] = {"products_file": prodf["path"].name, "stories_file": storyf["path"].name,
                                "missing": sorted(c for c in prods if c not in with_story)}
    return out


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
    for i, (kind, text) in enumerate(d.get("messages") or []):  # the items a message names, by the catalog's groups
        hit = MC.classify(feed_of.get(i, ""), kind, text)
        for k in ("item", "row_item", "related", "customer", "image", "images", "images2"):
            v = ((hit or {}).get("groups") or {}).get(k)
            if v and k.startswith("images"):  # a list of picture names: each name is the client's own
                items |= {x.strip() for x in re.split(r",\s*", v) if x.strip() and not re.match(r"and \d+ more", x.strip())}
            elif v:
                items.add(v)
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
    for o in d.get("unsaved_items") or []:  # round 2: the $0 orders read for their items
        names.add(str(o["number"]))
    for r in (d.get("follows") or {}).get("rows") or []:
        items.add(r["item"])
        r["name"] = "Product " + r["item"] if r.get("name") else ""
    for g in (d.get("order_fields") or {}).get("groups") or []:  # a user group's name can name a person or a place
        names.add(g["name"])
    for k, v in (d.get("item_names") or {}).items():  # a product's own words can carry a brand: tokens only
        v["name"] = f"Product {k}" if v.get("name") else ""
    pn = d.get("pictures_named") or {}  # the picture read's items (PLUMBING, cause 5): tokens like every other item
    items |= set(pn.get("unnamed_items") or []) | set(pn.get("named_items") or [])
    names |= {g["code"] for g in d.get("empty_groups") or []}  # an option group's code is the client's own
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

    _scrub_ftp(d, mapping, salt)  # round 2: the values and picture names read from the client's files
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
    # an email inside an ERP's answer or a message, and a message's index (a bare number a scan can read as a customer
    # number): the index is kept as "m<n>" (expand() reads both)
    d = json.loads(re.sub(r"/import/[^/\s\"\\]+/", "/import/ORG/",  # a server path names the org's folder
                          re.sub(r"[\w.+-]+@+[\w-]+(?:\.[\w-]+)+", "EMAIL", json.dumps(d))))
    for ld in d["loads"]:
        if ld.get("msgs") is not None:
            ld["msgs"] = [f"m{i}" for i in ld["msgs"]]
    d["scrubbed"] = True
    return d


def _scrub_ftp(d: dict, mapping: dict, salt: str) -> None:
    """Round 2's inputs made tokens for the repo's frozen copies, in place: every value read from a client's file
    (an email, an address, a cut text, an order's customer), every picture name and every item code. A cut text keeps
    its length, so what eCat kept and the shortened suggestion are worked out again from the token text; an email
    becomes "EMAIL", so no mechanical correction is left to suggest. Relations survive: the same value always gets the
    same token."""
    def tok(v: str, prefix: str = "VALUE-") -> str:
        v = str(v)
        if not v.strip():
            return v
        return mapping.get(v) or _token(prefix, v, salt)

    def pic(name: str) -> str:
        if not name:
            return name
        m = re.match(r"(?i)^(https?://)?(.*?)(\.[A-Za-z0-9]{2,4})?((?:\.failed)?)$", name)
        return (m.group(1) or "") + _token("PIC-", m.group(2), salt) + (m.group(3) or "") + (m.group(4) or "")

    def words(t: str) -> str:
        return re.sub(r"[A-Za-z0-9][A-Za-z0-9.&'/-]*", lambda m: tok(m.group(0)), t or "")

    def filler(n: int, seed: str) -> str:  # a token text of the same length, cut at word ends like any text
        out, i = [], 0
        while len(" ".join(out)) < n:
            out.append(_token("W", f"{seed}{i}", salt))
            i += 1
        return " ".join(out)[:n]

    for k, v in list((d.get("values") or {}).items()):
        for f_ in v.get("fields") or []:
            if f_.get("value"):
                f_["value"] = "EMAIL" if "@" in f_["value"] else words(f_["value"])
        if v.get("full") is not None:
            mx = len(v.get("kept") or "")
            v["full"] = filler(len(v["full"]), v["full"])
            v["kept"] = v["full"][:mx]
            v["suggest"] = FF.shorten(v["full"], mx) if mx else None
            for f_ in v.get("fields") or []:
                f_["value"] = v["full"]
        elif "suggest" in v:
            v["suggest"] = None
        if v.get("guess"):
            v["guess"] = "EMAIL"
        if v.get("group"):
            v["group"] = tok(v["group"], "NAME-")
            for f_ in v.get("fields") or []:
                f_["value"] = v["group"]
        rec = v.get("record") or {}
        for kk in ("order", "invoice", "customer", "tracking"):
            if rec.get(kk):
                rec[kk] = tok(rec[kk], "NAME-")
        if rec.get("name"):
            rec["name"] = tok(rec["name"], "NAME-")
        if v.get("bad"):
            v["bad"] = words(v["bad"])
    pc = d.get("pictures_check")
    if pc:
        items = {}
        for it, v in pc["items"].items():
            for kk in ("have", "want", "left"):
                if v.get(kk):
                    v[kk] = pic(v[kk])
            k_ = tok(it, "ITEM-")
            while k_ in items:  # two codes that hash to one token stay two products
                k_ += "X"
            items[k_] = v
        pc["items"] = items
        fam = pc.get("families") or {}
        for g in fam.get("groups") or []:
            g["base"] = tok(g["base"], "ITEM-")
            g["codes"] = [tok(c, "ITEM-") for c in g["codes"]]
            g["donor"] = tok(g["donor"], "ITEM-") if g.get("donor") else None
            g["picture"] = pic(g["picture"]) if g.get("picture") else None
        fam["parts"] = [tok(c, "ITEM-") for c in fam.get("parts") or []]
        for f_ in pc.get("left") or []:
            f_["name"] = pic(f_["name"])
    stc = d.get("stories_check")
    if stc:
        stc["missing"] = [tok(c, "ITEM-") for c in stc["missing"]]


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
        self.multi_currency = False  # the record says amounts come in more than one currency: no amount is printed
        self.unmatched = []  # messages no catalog entry matches: listed for Kylor by shape, never rendered (56(a))
        self.refused = []  # rows a gate refused: never rendered, listed by name (client, file, check, reason)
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
        own = [str(self.reg[c].value) for c in cites if self.reg[c] and self.reg[c].metric == "code"]
        if own:  # a value quoted verbatim from the client's own file (an item number, a column heading) is theirs, not
            # a field name of ours or a reference to a locked item (the catalog's rows name their values; PLUMBING B)
            def theirs(g):
                name, _, word = g.partition(": ")
                word = word.strip("'")
                if name == "field name":
                    return any(word in v for v in own)
                if name == "locked or limits ref":
                    num = re.sub(r"^[Ii]tem ", "", word)
                    return any(v.startswith(num) for v in own)
                return False
            gate = [g for g in gate if not theirs(g)]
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
    out["loads"] = [dict(ld, msgs=None if ld["msgs"] is None else [{"kind": table[int(str(i).lstrip("m"))][0],
                                                                      "text": table[int(str(i).lstrip("m"))][1]}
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
    pg.names = dict(inputs.get("item_names") or {})
    pg.context_day = inputs.get("context_read_on")
    known = _known(rec)
    pg.known = known
    pg.erp_code = None  # the exporter's key for rules/erp_replies.py: an X-code in the record, or a generic ERP's name
    for ln in _ctx_lines(rec, "data_out"):
        nm = str(ln["value"].get("erp_name") or "") if isinstance(ln["value"], dict) else ""
        x = re.search(r"\bX\d+\b", nm)
        if x or nm in ER.ERPS:
            pg.erp_code = x.group(0) if x else nm
    for ln in _ctx_lines(rec, "data_out"):  # an ERP whose name carries a digit is a name, not a number
        erp_name = str(ln["value"].get("erp_name") or "") if isinstance(ln["value"], dict) else ""
        if re.search(r"\d", erp_name):
            pg.name_codes.append((erp_name, pg.code_(erp_name)))
    cur = next((ln["value"] for ln in rec["lines"] if ln["field"] == "currency" and isinstance(ln["value"], dict)), {})
    pg.multi_currency = bool(cur.get("multi_currency"))
    subs = inputs.get("subscriptions")
    inputs = dict(inputs, _multi_currency=pg.multi_currency, _known=known, _portal=has_product(subs, "portal") if subs is not None else None,
                  _data_in={ln["field"]: ln["value"] for ln in _ctx_lines(rec, "data_in")})
    MC.PAGE_NAMES = {f: n for f, n in PORTAL_BY_USE.items() if inputs.get("_portal") is not True}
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
            support.append(pg.p("subs.portal_named_sales", files=[ln["file"] for ln in named_by_use],
                                one=len(named_by_use)))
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
    for line in lines:  # the row gates (rules/row_checks.py): a row that fails one is not rendered, listed by name
        kept = []
        for r in line["rows"]:
            bad = row_checks.run(r, pg.reg, inputs)
            if bad:
                pg.refused.append({"client": pg.code, "file": line["file"], "check": bad[0], "reason": bad[1]})
            else:
                kept.append(r)
        if len(kept) != len(line["rows"]):
            line["rows"] = kept
            line["status"] = ("Needs attention" if any(r["kind"] == "attention" for r in kept) else "Confirm") if kept \
                else "Up to date"
            line["unchecked"].append(pg.p("page.refused_row"))
    cm = inputs.get("customer_match") or {}
    for line in lines:  # an order with no customer number whose bill-to is a customer the client already has
        for r in line["rows"]:
            quote_row = r.get("pattern") == "row.quotes_waiting"
            if not cm or not (r.get("pattern") == "row.no_customer_number" or quote_row or
                              (r.get("pattern") == "row.rollup" and "no customer number" in r.get("text", ""))):
                continue
            nums = [m.group(1) for d in r.get("details") or [] for m in [re.match(r"Order (\S+?)[,: ]", d.get("text") or "")]
                    if m]
            if quote_row:  # 12-03: a quote held for its customer number, whose customer is already in the list
                nums = list((r.get("records") or {}).get("all") or []) or \
                    [x for d in r.get("details") or [] for x in re.findall(r"\b\d+-\d{6}-\d+(?:-\d+)?\b", d.get("text") or "")]
            r["matches"] = []
            for n_ in nums:
                m_ = cm.get(n_)
                if not m_:
                    continue
                how = " and ".join(x for x, ok in (("address", m_["street"]), ("phone", m_["phone"])) if ok)
                r["matches"].append(dict(m_, order=n_, how=how))
                r["details"].append(pg.p("orders.match", [pg.code_(n_), pg.code_(m_["code"]), pg.code_(m_["name"])],
                                         order=n_, code=m_["code"], name=m_["name"], how=how))
            if r["matches"] and len(r["matches"]) == len(nums) and not quote_row:
                # 2026-12-03 self-review (rule 9): "eCat never looked the customer up" read as a second cause beside
                # the match; once every order's customer is found, the note goes
                r["details"] = [d for d in r["details"] if d.get("pattern") != "orders.no_customer_note"]
    de = inputs.get("day_events") or {}
    for line in lines:  # 12-03 (rule 7): a stopped file, and the other files that came in its last import
        for r in line["rows"]:
            last_ = ((r.get("yes_src") or {}).get("slots") or {}).get("last")
            if r.get("pattern") != "row.stopped_file" or not last_ or str(last_)[:10] not in de:
                continue
            with_ = [fs for fs in de[str(last_)[:10]] if line.get("field") in fs]
            if not with_:
                continue
            others = [f_ for f_ in with_[-1] if f_ != line.get("field")]
            by_field = {ln.get("field"): ln for ln in lines}
            r["came_with"] = [{"file": by_field[f_]["file"], "rhythm": by_field[f_].get("rhythm")}
                              for f_ in others if f_ in by_field]
            r["details"] = list(r.get("details") or []) + [pg.p(
                "stopped.came_with", [pg.day(str(last_)[:10])] + [pg.code_(by_field[f_]["file"]) for f_ in others
                                                                   if f_ in by_field],
                day=str(last_)[:10], many=len([f_ for f_ in others if f_ in by_field]) > 1,
                files=" and ".join(by_field[f_]["file"].lower() for f_ in others if f_ in by_field))]
    for line in lines:  # the answer under each row, and every record it is about (rules 1, 3, 5, 8, 9)
        for r in line["rows"]:
            if _n_records(r) > 1:  # 12-03 self-review (rule 8): one line number under a row of many records is the
                # first one's only (L6 "line 3293" for 4 customers, L8 "line 70" for 20 items)
                r["details"] = [d for d in r.get("details") or [] if d.get("pattern") != "msg.line_at"]
            _attach_reply(pg, line, r)
            _attach_records(pg, r)
            fams = (r.get("pictures") or {}).get("families")
            if fams:  # the versions of one base item, each set with the picture it can share (rule 7b)
                d_ = dict(pg.p("rec.fam", items="ITEM"), items=len(fams))  # the client's own codes, quoted as read
                d_["text"] = P.text("rec.fam", items="; ".join(fams))
                r["details"] = list(r.get("details") or []) + [d_]
            short = next((d for d in r.get("details") or [] if d.get("short")), None)
            if short:  # fewer records read than the row counts: said once for support
                rec = r["records"]
                unchecked.append(dict(pg.p("rec.short", [_rec_num(pg, len(rec["all"]), rec["noun"], "records_read"),
                                                          _rec_num(pg, rec["n"], rec["noun"], "records")],
                                           k=len(rec["all"]), n=rec["n"], noun=rec["noun"]), file=line["file"]))
    for line in lines:  # every status word cites the fact its rule rests on, or the build fails (§11, lesson 4)
        status_cite(pg, line)
    headline = _headline(pg, lines)
    names = sorted({it for line in lines for it in line.get("items_named", [])})
    reads = [dict(pg.p("read.product_names"), read="product names", items=len(names), waits_on="Kylor's yes")
             ] if names and inputs.get("item_names") is None else []
    reads += [r for line in lines for r in line.get("reads_to_ask", [])] + [r for s in support for r in s.get("reads_to_ask", [])]
    footer = pg.p("footer.window", [pg.day(start), pg.day(end), pg.day(_history_start(inputs))], start=start, end=end,
                  first=_history_start(inputs))
    acc = {"code": inputs["code"], "as_of": as_of, "from": str(start), "version": VERSION,
            "read_from": reads_used(inputs), "footer": footer["text"],
            "footer_said": [footer, {"text": reads_used(inputs), "pattern": "footer.reads"}],
            "v07": pg.v07,
            "verified": None,  # set by the verifier: {"by": ..., "on": ..., "record": ...} (LOCKED 45(c))
            "scrubbed": bool(inputs.get("scrubbed")), "headline": headline, "lines": lines,
            "support": support, "unchecked": unchecked,
            "reads_to_ask": reads, "known_used": sorted(used_known | pg.used_known), "facts": len(pg.reg),
            "sentences_checked": len(pg.checked), "patterns_used": dict(sorted(pg.patterns_used.items())),
            "unmatched": pg.unmatched, "refused": pg.refused,
            "feeds": sorted({ld["feed"] for ld in inputs.get("loads") or []}),
            # each fact's value, for the writer (LOCKED 57(a)): it cites these ids and the build fills them
            "fact_values": {f.id: {"value": f.value, "kind": f.subject_kind, "metric": f.metric} for f in pg.reg}}
    _fit_face(acc)
    return acc


def _fit_face(acc: dict) -> None:
    """Long lists go in the toggle (the face budget, P.ROW_FACE_WORDS): a row over it folds its optional face lines
    under its toggle, the last one first, until it fits. Nothing is dropped: the line stays in the row, folded."""
    for ln in _lead(acc):
        for r in ln["rows"]:
            while row_face_words(r) > P.ROW_FACE_WORDS and set(r.get("face_optional") or []) & set(r["face"]):
                drop = next(i for i in reversed(r["face_optional"]) if i in r["face"])
                r["face"] = [i for i in r["face"] if i != drop]


def _words(x: str) -> int:  # a word has a letter or a digit: a table's "|" is a cell edge, not a word
    return sum(1 for w in x.split() if re.search(r"\w", w))


def row_face_words(r: dict) -> int:
    return sum(_words(x) for x in face_lines(r))


def face_over(acc: dict) -> list[str]:
    """What breaks the face budget (round 2): a row whose face is over P.ROW_FACE_WORDS, or a headline over
    P.HEAD_WORDS."""
    out = []
    head = sum(_words(s["text"]) for s in acc["headline"])
    if head > P.HEAD_WORDS:
        out.append(f"{acc['code']}: headline {head} words, over {P.HEAD_WORDS}")
    for ln in _lead(acc):
        for r in ln["rows"]:
            n = row_face_words(r)
            if n > P.ROW_FACE_WORDS:
                out.append(f"{acc['code']} {ln['file']}: a row shows {n} words, over {P.ROW_FACE_WORDS}: "
                           f"{r['text'][:70]!r}")
    return out


# ------------------------------------------------------------------------------------------------ the answer and the list
# (Kylor's read of the 11-20d pages, 2026-11-20, rules 1, 3, 5, 8 and 9; COMMUNICATION.md "Reply forms"). Every client
# row but one SuperCat fixes draws its answer under its toggle, from its catalog entry; every row about more than one
# record lists them all in its Details toggle. Both are drawings: disabled controls in no form, nothing is sent.
CHECK_STEP = re.compile(r"^(?:\d+\. )?(?:Check whether|Look for|Check that|Confirm with)\b")
REAL_STEP = re.compile(r"^(?:\d+\. )?Confirm with the reps? who sent")
REPLY_KINDS = ("radio", "value", "file")  # round 2: round buttons only (Kylor's go, note 4)
SHOW_RECORDS_TEXT = 60  # the run record (page_text) prints this many of a row's records; the page lists them all


def _steps_of(r: dict) -> list[str]:
    return [x for x in r["text"].split("\n") if re.match(r"^\d+\. ", x)]


DOES = re.compile(r"(^|\band |\bthen |, )(find|fix|run|correct|add|take|check|set|load|put|ask)\b", re.I)


def does(todo: str) -> str:
    """A SuperCat to-do ("Find why ... and fix it") as what SuperCat does ("finds why ... and fixes it"), for a choice
    that starts with SuperCat (round 2, note 1)."""
    out = DOES.sub(lambda m: m.group(1) + m.group(2).lower() + ("es" if m.group(2).lower() in ("fix",) else "s"), todo)
    return out[:1].lower() + out[1:]


def _mover_ours(dv: dict) -> bool:
    """SuperCat moves this file (builds it or pulls it), by the context record's mover line (as _in_line reads it)."""
    mover = str((dv or {}).get("mover", ""))
    return "SuperCat" in mover and "client" not in mover.split("SuperCat")[0]


def file_origin(line: dict | None = None, *, ours=None, cad: dict | None = None, rhythm: str | None = None) -> str:
    """Where a file's values are fixed (Kylor's read of the 11-25a pages, notes 2 and 16): "system" when it comes in on
    a schedule from the client's system, whether the client sends it or SuperCat's job pulls it (a change made only in
    eCat is overwritten by the next file, so the fix is in that system); "built" when SuperCat builds it by hand from
    the client's spreadsheet (the fix is in that spreadsheet); "upload" when the client uploads it by hand."""
    ours = line.get("ours") if ours is None and line else ours
    cad = cad if cad is not None else (line or {}).get("cadence")
    # The client context record wins over a count of loads (2026-12-02 self-review: a products file the record says
    # is loaded by hand ran five times in four days, read as "scheduled", and the page sent the fix to the client's
    # system, a "product file" the client doesn't send). By hand is never "system".
    rhythm = rhythm if rhythm is not None else (line or {}).get("rhythm")
    if rhythm in ("by_hand", "manual"):
        return "built" if ours else "upload"
    if cad and cad.get("kind") == "scheduled":
        return "system"
    return "built" if ours else "upload"


def _attach_reply(pg, line: dict, r: dict) -> None:
    """The row's answer (rule 3; round 2, notes 1 and 4): one list of round buttons, each {kind, text, value, key}, each
    label a pattern's and each starting with who acts (SuperCat, your team, or no change). kind: "radio"; "value" (a
    round button with a box to type in); "file" (a round button with an attach box). Never a checkbox."""
    r["reply"] = []
    cites = list(r["cites"])
    src = r.get("reply_src") or {}
    n_rec = (r.get("records") or {}).get("n") or 1
    if r.get("records"):
        cites.append(_rec_num(pg, n_rec, r["records"]["noun"], "records"))

    def add(kind, pid, value=None, key=None, extra=(), **slots):
        assert kind in REPLY_KINDS, kind
        r["reply"].append({"kind": kind, "text": pg.p(pid, cites + list(extra), part="row", **slots)["text"],
                           "value": value, "key": key or pid, "pid": pid})

    def right(x):  # the row's own yes, said as "No change: ..." (who acts, first)
        x = re.sub(r"^Yes, ", "", x or "")
        return x[:1].lower() + x[1:] if x and not x.startswith(("eCat", "SuperCat")) else x

    steps = _steps_of(r)
    if r["kind"] == "confirm":  # one answer per row: "this is right as it is" is its first choice (the row's own yes)
        add("radio", "reply.right", key="right", x=right(r.get("yes")))
    t = src.get("type")
    if t == "message":
        e = MC.BY_ID[src["entry"]]
        conf = MC.reply_of(e)
        slots = MC._slots(src["feed"], src["groups"])
        mode = src.get("mode")
        if mode == "support":  # eCat's own error: SuperCat's work, offered as a choice, never a promise (note 3)
            add("radio", "reply.support_fix", key="we", todo=src["todo"])
            add("radio", "reply.right_default" if e["effect"] not in MC.LOST_EFFECTS else "reply.leave_off",
                key="right", n=n_rec)
            return
        if conf.get("codes") and conf.get("prefill") == "codes":  # rule 9: the missing codes, filled in from the
            # messages themselves, for the options file
            add("value", "reply.codes_add", value=", ".join(src.get("codes") or []), key="codes:add",
                extra=[pg.code_(c) for c in src.get("codes") or []])
        elif conf.get("codes"):  # rule 9: a box for the missing codes, one per group the row names
            for g in src.get("group_codes") or [""]:
                add("value", "reply.codes", value="", key=f"codes:{g}", group=g, extra=[pg.code_(g)] if g else [])
        if conf.get("codes") and mode in ("manual", "built"):  # the codes are the client's: send them as a file
            add("file", "reply.send_codes", key="send")
        if mode == "manual" and conf["value"]:  # filled in only where the fix is mechanical (rule 4: a corrected
            # email, a text shortened to fit); otherwise empty, with the bad value on the row's face
            add("value", "reply.value", value=src.get("prefill") or "", key="value", file=line["file"],
                what=P.render(conf["value"], slots), extra=[pg.code_(src["prefill"])] if src.get("prefill") else [])
        elif mode == "built" and conf["value"]:
            add("value", "reply.sheet_value", value=src.get("prefill") or "", key="value", file=line["file"],
                what=P.render(conf["value"], slots), extra=[pg.code_(src["prefill"])] if src.get("prefill") else [])
        setting_ = MC.setting_for(e, src["groups"])
        if setting_:  # rule 8: the setting eCat's own code reads for this message, cited by its lines
            add("radio", "reply.setting", key="setting:" + setting_["setting"], x=setting_["offer"],
                extra=[pg.fact(f"{setting_['setting']} ({', '.join(setting_['code'])})", kind="org", metric="code_behavior",
                               source="server_code"), pg.fact(setting_["limit"], kind="item", metric="limit",
                                                              source="server_code")])
            r["setting"] = {"name": setting_["setting"], "code": setting_["code"]}
        if mode == "auto" and n_rec > 1:  # a list on a scheduled file: the client's own fix covers all of it
            # (2026-12-02 self-review: 4 bad buyer emails on a daily ERP file had no answer for all 4)
            add("radio", "reply.self_auto_all", key="self", n=n_rec, source=src["source"], file=line["file"])
            r["reply"][-1]["all"] = True
        elif mode == "auto":
            add("radio", "reply.self_auto", key="self", source=src["source"], file=line["file"])
        elif mode == "manual":
            add("radio", "reply.self_manual", key="self", file=line["file"])
        elif mode == "built":
            add("radio", "reply.self_sheet", key="self", file=line["file"])
        elif mode == "folder":
            add("radio", "reply.self_folder", key="self")
        if mode == "manual" and conf["value"] and n_rec > 1 and not conf.get("codes"):
            # values the client holds for many records: one file of them (note 3), and one value for all only where
            # one value can be right for all (the deferred "one box for many values")
            add("file", "reply.send_values", key="send", noun=r["records"]["noun"], file=line["file"],
                what=P.render(conf["value"], slots) if "{" not in conf["value"] else "the value for each")
        if n_rec > 1:  # a list: one answer for all of it
            for b in conf["bulk"]:
                if b == "value" and mode == "manual" and src.get("one_value"):
                    add("value", "reply.bulk_value", value="", key="bulk:value", n=n_rec)
                elif b == "remove" and mode in ("manual", "built"):
                    add("radio", "reply.bulk_remove", key="bulk:remove", noun=r["records"]["noun"], file=line["file"])
                elif b == "right" and e.get("yes") and r["kind"] == "attention":
                    add("radio", "reply.bulk_right", key="bulk:right", n=n_rec,
                        x=right(MC.yes_text(e, src["feed"], src["groups"])))
        if r["kind"] == "attention":
            if e.get("yes"):
                add("radio", "reply.right", key="right", x=right(MC.yes_text(e, src["feed"], src["groups"])))
            elif e["effect"] in MC.LOST_EFFECTS:  # a record eCat refused is never "right as it is": it stays off
                add("radio", "reply.leave_off", key="right", n=n_rec)
            else:
                add("radio", "reply.right_default", key="right")
    elif t == "follow":
        what, origin = src["what"], src.get("origin") or ("built" if src.get("ours") else "upload")
        if what == "picture":
            add("radio", "reply.self_folder", key="self")
            add("file", "reply.send_pictures", key="send", n=n_rec)
        elif what == "story":
            if origin == "built":
                add("file", "reply.send_stories", key="send")
            else:
                add("radio", "reply.self_manual", key="self", file="Product stories")
                add("file", "reply.send_stories", key="send")
        else:
            add("radio", "reply.self_manual", key="self", file=line["file"])
            add("radio", "reply.right_default", key="right")
    elif t == "pictures":  # round 2: one choice per group of products, shown only when the group has products in it
        g, origin = src.get("groups") or {}, src.get("origin") or "upload"
        where = P.text("where.pic_" + origin, source=src.get("source") or "")
        if g.get("rename"):
            add("value", "reply.rename_ftp", value=", ".join(src["renames"]), key="rename", n=g["rename"],
                extra=[pg.code_(x) for x in src["renames"]])
        if g.get("inecat"):
            pid = {"system": "reply.name_pictures_self", "built": "reply.name_pictures_sheet",
                   "upload": "reply.name_pictures_file"}[origin]
            add("radio", pid, key="name", n=g["inecat"], source=src.get("source") or "")
        if g.get("nowhere"):
            n = g["nowhere"]
            if src.get("link"):  # pictures named by web link: the link is fixed where the products file comes from
                add("radio", "reply.self_link", key="self", source=src.get("source") or "")
            elif src["what"] == "named":  # the products file already names them: only the pictures are missing
                add("radio", "reply.self_upload", key="self", n=n)
                add("file", "reply.send_pictures", key="send", n=n)
            else:  # named nowhere: a picture and its name in the products file, at the file's source
                add("radio", "reply.self_upload_name", key="self", n=n, where=where)
                if origin == "system":
                    add("file", "reply.send_pictures_auto", key="send", n=n, source=src.get("source") or "",
                        ex=src.get("ex_name") or "ITEM.jpg")
                else:
                    add("file", "reply.send_pictures_name", key="send", n=n, where=where)
        if src["what"] == "left":
            if src.get("renames"):
                add("value", "reply.rename_upload", value=", ".join(src["renames"]), key="rename",
                    n=len(src["renames"]), extra=[pg.code_(x) for x in src["renames"]])
            if src.get("failed"):  # a picture eCat couldn't read: saved again as .jpg, under the same name
                add("radio", "reply.self_reupload", key="self", n=src["failed"])
            else:
                add("radio", "reply.self_folder", key="self")
    elif t == "orders":
        erp, n, reps = src["erp"], src["n"], src["replies"]
        if any(x.get("check") for x in reps) or any(CHECK_STEP.match(x) and not REAL_STEP.match(x) for x in steps):
            add("radio", "reply.check_in", key="check:in", n=n, erp=erp)
        if any(x.get("real") for x in reps) or any(REAL_STEP.match(x) for x in steps):
            add("radio", "reply.check_real", key="check:real", n=n)
        if len(reps) == 1 and reps[0].get("value") and n == 1:
            add("value", "reply.order_value", value="", key="value", what=P.render(reps[0]["value"], {"erp": erp}))
        wes = {x.get("we") for x in reps}
        if len(wes) == 1 and next(iter(wes)):
            add("radio", next(iter(wes)), key="we", n=n, erp=erp)
        selfs = [x.get("self") for x in reps if x.get("self")]
        if selfs:
            add("radio", "reply.self_orders" if n > 1 or src.get("mixed") else selfs[0], key="self")
        if r["kind"] == "attention" and not any(o["key"] == "check:real" for o in r["reply"]):
            add("radio", "reply.not_wanted", key="right", n=n, erp=erp)
    elif t == "quotes":  # round 2, note 8: the setting sends quotes; offer turning it on, or a resend for this one
        add("radio", "reply.skip_quotes", key="setting:skip_nonconfirmed_orders", erp=src["erp"])
        add("radio", "reply.self_order" if src["n"] == 1 else "reply.self_orders", key="self")
    elif t == "emails":  # who should get error emails: an address box (the red team of the 11-24b pages)
        add("value", "reply.email_add", value="", key="value")
        add("radio", "reply.self_emails", key="self")
    elif t == "feed":  # a file that came in empty or stopped: the fix is where the file is made
        origin = src.get("origin")
        if src.get("ours"):
            add("radio", "reply.support_fix", key="we", todo=P.text("todo.feed_" + src["what"], file=line["file"]))
        else:
            add("radio", "reply.feed_self_" + src["what"], key="self", file=line["file"], source=src.get("source") or
                "the client's own system")
        if r["kind"] == "attention":
            add("radio", "reply.right_default", key="right")
    else:  # a row with no catalog entry of its own: its check steps as choices, the client's own fix, and "right"
        if any(CHECK_STEP.match(x) for x in steps):
            add("radio", "reply.check_in", key="check:in", n=1, erp=line.get("erp") or "your system")
        cad = line.get("cadence")
        origin = file_origin(line) if cad else None
        if origin == "built":
            add("radio", "reply.self_sheet", key="self", file=line["file"])
        elif origin == "system":
            add("radio", "reply.self_auto", key="self", source="the client's own system", file=line["file"])
        elif origin == "upload":
            add("radio", "reply.self_manual", key="self", file=line["file"])
        else:
            add("radio", "reply.self_order", key="self")
        if r["kind"] == "attention":
            add("radio", "reply.right_default", key="right")


def _rec_num(pg, n: int, noun: str, scope: str) -> str:
    """A count of a row's records, as the fact of its own kind (customers, products, lines)."""
    if noun == "customers":
        return pg.num(n, "customer", source="live_table", scope=scope)
    if noun in ("lines", "option groups"):
        return pg.num(n, "feed", "refused_lines", source="import_log", scope=scope)
    if noun == "orders":
        return pg.num(n, "order", source="live_table", scope=scope)
    return pg.num(n, "item", source="live_table", scope=scope)


def _attach_records(pg, r: dict) -> None:
    """Every record a row is about, comma-separated, in its Details toggle (rule 5); products by item code with the
    description where it was read (rule 1). Where the reads name fewer than the row counts, the line says how many."""
    rec = r.get("records")
    if not rec or not rec["all"] or (rec["n"] < 2 and not rec.get("values")):
        return
    names = rec.get("names") or {}
    says = rec.get("values") or {}  # each record with its value, from the file (round 2, rule 4)
    items = [P.text("val.rec", key=c, says=says[c]) if says.get(c) else f"{c} ({names[c]})" if names.get(c) else c
             for c in rec["all"]]
    cites = [pg.code_(c) for c in rec["all"]] + [pg.code_(names[c]) for c in rec["all"] if names.get(c)] + \
        [_rec_num(pg, rec["n"], rec["noun"], "records")]
    # the list is the client's own values, each cited as a code and quoted as read (an item code like "RV1", a
    # description with "only" in it): the sentence around it is checked, the values in it are not read as our words
    mask = ["ITEM"]
    if rec["n"] == 1 and len(items) == 1:  # one record: said as itself, with its value
        d = dict(pg.p("rec.one", cites, items=mask), items=1)
        d["text"] = P.text("rec.one", items=items)
    elif len(rec["all"]) >= rec["n"]:
        d = dict(pg.p("rec.all", cites, n=rec["n"], noun=rec["noun"], items=mask), items=len(items))
        d["text"] = P.text("rec.all", n=rec["n"], noun=rec["noun"], items=items)
    else:
        cites.append(_rec_num(pg, len(rec["all"]), rec["noun"], "records_read"))
        d = dict(pg.p("rec.some", cites, k=len(rec["all"]), n=rec["n"], noun=rec["noun"], items=mask),
                 items=len(items), short=rec["n"] - len(rec["all"]))
        d["text"] = P.text("rec.some", k=len(rec["all"]), n=rec["n"], noun=rec["noun"], items=items)
    r["details"] = [d] + list(r.get("details") or [])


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
    # shown: the issue, the answer a row gives on its face (face_text), and the "same for N more" count (PLUMBING E, D)
    face = [0] + [i for i, x in enumerate(out) if i and x in (slots.get("face_text"), slots.get("same"),
                                                               slots.get("reasons"), slots.get("val")) and x]  # shown (PLUMBING, cause 4: the face budget): the issue,
    # the reply choices of a Confirm row, and the first step of a fix; why it matters and the other steps sit under
    # the row's own "Why and how" toggle, right below it (Kylor, 2026-11-03: a short headline, one clear question,
    # the rest under a toggle)
    if pp.get("why"):  # a related item asks one question and leaves out the explanation (Kylor, 2026-11-19)
        out.append(pg.p("part.why", cites, part="row", x=pp["why"])["text"])
        parts.append("why")
    numbered = [f"{i}. " + pg.say(t, cites, part="row", gate_as=f"{i}. {t}", _pid=f"{pid}:steps")["text"]
                for i, t in enumerate(pp.get("steps", []), 1)]
    if kind not in KIND_STATUS:  # round 2 (Kylor's read of the 11-25a pages, notes 2 and 14): no "SuperCat is fixing"
        # row; every row carries its fix and an answer
        raise ValueError(f"a row of kind {kind!r}: every row is Needs attention or Confirm, with its fix")
    else:
        # one answer per row (the orchestrator's read of the 11-20e pages): the fix is plain numbered steps; a Confirm
        # row's yes is the first choice of the row's one answer list (_attach_reply), never a box of its own here
        if kind == "confirm":
            pg.p("part.yes", cites, part="row", x=pp["yes"])  # the yes is checked like every sentence
        out += [W("steps")] + numbered
        parts.append("steps")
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
    optional = [i for i in face if i and out[i] == slots.get("same")]  # folds first when a row is over its cap
    return {"kind": kind, "text": "\n".join(out), "face": face, "face_optional": optional, "cites": cites, "again_cites": list(again_cites),
            "parts": parts, "details": list(details),
            "short": short, "many": pp.get("many") or short, "v07": True, "conds": conds, "pattern": pid,
            "conditions": states, "shown_conditions": shown, "on_record": on_record,
            "yes": pp.get("yes") if kind == "confirm" else None,
            "yes_src": {"pattern": pid, "slots": {k: v for k, v in slots.items() if isinstance(v, (str, int, float, bool,
                                                                                               list))}}}


KIND_ORDER = ("attention", "confirm")
KIND_STATUS = {"attention": "Needs attention", "confirm": "Confirm"}  # round 2: every row carries its fix


def _add_row(line: dict, r: dict) -> None:
    """A row under its line; the line's status follows its rows (Needs attention before Confirm). A v0.7 row's fix
    steps rest on their full list of conditions in server code (FIX_CONDITIONS): a row without one is refused."""
    if r.get("v07") and not r.get("conds"):
        raise ValueError(f"{line['file']}: a v0.7 row whose fix steps name no list of conditions: {r['text'][:80]!r}")
    line["rows"].append(r)
    line["rows"].sort(key=lambda v: KIND_ORDER.index(v["kind"]))  # what's wrong before what's asked
    line["status"] = KIND_STATUS[line["rows"][0]["kind"]]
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
LACKS = {"story": "a story", "picture": "a picture", "stock": "a stock number", "price": "a price"}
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
    line["cadence"] = feed_cadence(inputs, field, _d(pg.as_of))  # how the file arrives, from its own history (rule 2)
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
    ef = (inputs.get("empty_files") or {}).get(field)
    if ef:
        _empty_row(pg, inputs, field, line, ef)
    elif kind == "by_hand" and last:
        _stopped_row(pg, inputs, field, line, last)
    return line


def _empty_row(pg, inputs, field, line, ef) -> None:
    """The latest copy of a file came in with its headings and no rows (the red team of the 11-24b pages, P1): nothing
    in it came in, whatever the file's rhythm says. Needs attention; the fix is at whoever makes the file."""
    dv = (inputs.get("_data_in") or {}).get(field) or {}
    cites = [pg.num(ef["n"], "feed", "empty_files", scope="empty_run"), pg.day(ef["since"]), pg.day(ef["last"]),
             pg.code_(ef["file"]), pg.fact("a file with headings and no rows brings nothing into eCat", kind="org",
                                           metric="code_behavior", source="server_code")]
    slots = {"n": ef["n"], "file": line["file"], "since": ef["since"], "last": ef["last"], "atleast": ef["atleast"],
             "source": dv.get("source") or "", "ours": bool(line.get("ours"))}
    r = row7(pg, "attention", "row.empty_file", slots, cites, conds="file_again",
             record=_on_record(pg, pg.known, None, f"empty_{field}"))
    r["short"] = P.text("short.empty")
    r["reply_src"] = {"type": "feed", "what": "empty", "ours": bool(line.get("ours")),
                      "source": dv.get("source") or "the client's own system"}
    _add_row(line, r)


STOP_DAYS = 7  # a file that came in on a schedule and has been silent this many days has stopped (P1)


def _stopped_row(pg, inputs, field, line, last) -> None:
    """A file the record calls by hand that came in on a schedule until it stopped (the red team of the 11-24b pages,
    P1: L9's invoice history, every day to September 30): a Confirm row asking whether it stopped on purpose."""
    end = _d(pg.as_of)
    lastd = _d(str(last)[:10])
    if (end - lastd).days < STOP_DAYS:
        return
    cad = feed_cadence(inputs, field, lastd)
    if cad["kind"] != "scheduled" or cad["every"] not in ("day", "weekday", "many"):
        return
    cites = [pg.day(lastd), pg.fact(f"the {line['file'].lower()} file came in on {cad['days']} of the {cad['of']} days "
                                    f"before {lastd}", kind="feed", metric="rhythm", source="import_log")]
    r = row7(pg, "confirm", "row.stopped_file", {"file": line["file"], "last": str(lastd),
                                                 "every": P.text("every." + cad["every"])}, cites, conds="file_again",
             record=_on_record(pg, pg.known, None, f"stopped_{field}"))
    r["short"] = P.text("short.stopped")
    dv = (inputs.get("_data_in") or {}).get(field) or {}
    r["reply_src"] = {"type": "feed", "what": "stopped", "ours": bool(line.get("ours")),
                      "source": dv.get("source") or "the client's own system"}
    # round 1's deferred P3: a file that came on a schedule until it stopped is never called a manual import
    line["sender"] = P.text("sender.stopped", every=P.text("every." + cad["every"]), last=str(lastd))
    line["said"] = [x for x in line["said"] if x.get("pattern") != "rhythm.manual"]
    _add_row(line, r)




CADENCE_DAYS = 28  # the window a file's cadence is read over (Kylor, 2026-11-20, rule 2: from the file's own history)
CADENCE_SHARE = 0.75  # in on at least this share of its days (or of its weekdays) is a file that comes on a schedule


def feed_cadence(inputs: dict, field: str, end: date) -> dict:
    """How a file arrives, read from its own history (rule 2; never guessed): "scheduled" when, over the last
    CADENCE_DAYS days, it came in on at least CADENCE_SHARE of the days or of the weekdays, or once in each of the last
    four weeks on the same weekday; else "manual". `every` says how often: day, weekday, many (more than one update a
    day on average), week."""
    mine = [ld for ld in inputs.get("loads") or [] if ld["feed"] == field]
    days_ = [end - timedelta(days=i) for i in range(CADENCE_DAYS)]
    have = Counter(_d(ld["at"]) for ld in mine if _d(ld["at"]) in set(days_))
    on = sum(1 for d in days_ if d in have)
    weekdays = [d for d in days_ if d.weekday() < 5]
    onw = sum(1 for d in weekdays if d in have)
    weeks = [[d for d in days_[i * 7:(i + 1) * 7] if d in have] for i in range(CADENCE_DAYS // 7)]
    out = {"field": field, "days": on, "of": CADENCE_DAYS, "weekdays": onw, "of_weekdays": len(weekdays),
           "loads": sum(have.values())}
    if on >= CADENCE_SHARE * CADENCE_DAYS:
        every = "many" if sum(have.values()) > 1.5 * on else "day"
        return dict(out, kind="scheduled", every=every)
    if onw >= CADENCE_SHARE * len(weekdays) and on - onw <= 1:
        return dict(out, kind="scheduled", every="many" if sum(have.values()) > 1.5 * on else "weekday")
    if all(len(w) == 1 for w in weeks) and len({w[0].weekday() for w in weeks}) == 1:
        return dict(out, kind="scheduled", every="week")
    return dict(out, kind="manual", every="")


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
        gf, storyf = pg.num(got, "load"), pg.num(len(slots), "load", "total")
        line["rests"] += [gf, storyf]
        line["said"].append(pg.p("rhythm.every", [gf, storyf], every=RHYTHM_WORDS[every], got=got, of=len(slots), unit=every))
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
    if what == "picture" and inputs.get("pictures_check") and inputs.get("no_main_picture"):
        _pictures_rows(pg, inputs, field, line)  # round 2, rules 7a and 7b: from the products file and eCat's record
        return
    rows = [r for r in fr["rows"] if what in r["lacks"]]
    ours = line.get("ours")
    if whole and what == "picture":  # the names and the count from one read: the picture read of the as-of day
        missing, total = list(inputs.get("no_main_picture") or []), len(inputs.get("products") or [])
        if not missing:
            return
        # products by item code on the face; the descriptions go in the toggle (Kylor, 2026-11-20, rule 1)
        shown, codes, n = list(missing[:SHOW_VALUES]), missing[:SHOW_VALUES], len(missing)
        all_items = list(missing)
        cites = [pg.num(n, "item", source="live_table", scope="no_picture"),
                 pg.num(total, "item", "total", source="live_table")]
        lead = P.text("lead.whole", n=n, total=total, lacks=lacks)
        pn = inputs.get("pictures_named")
        if pn:  # two separate counts, each a fact (PLUMBING, cause 5): no picture named, or a named picture missing
            un, nm = int(pn["unnamed"] or 0), int(pn["named_missing"] or 0)
            items = list(pn.get("unnamed_items") or []) or list(pn.get("named_items") or [])
            shown, codes = list(items[:SHOW_VALUES]), items[:SHOW_VALUES]
            n = un + nm
            cites = [pg.num(un, "item", source="live_table", scope="unnamed"),
                     pg.num(nm, "item", source="live_table", scope="named_missing"),
                     pg.num(n, "item", source="live_table", scope="no_picture"),
                     pg.num(total, "item", "total", source="live_table"),
                     pg.fact("the products file names no picture for them", kind="item", metric="code_behavior",
                             source="live_table")]
            lead = P.text("lead.pictures", un=un, nm=nm, total=total)
    else:
        shown = [r["item"] for r in rows[:SHOW_VALUES]]  # item codes on the face; names in the toggle (rule 1)
        codes = [r["item"] for r in rows[:SHOW_VALUES]]
        all_items = [r["item"] for r in rows]
        for r_ in rows:
            if r_.get("name"):
                pg.names.setdefault(r_["item"], {"name": r_["name"]})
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
    names_none = bool(whole and what == "picture" and inputs.get("pictures_named") and
                      int((inputs.get("pictures_named") or {}).get("unnamed") or 0))
    slots = {"lead": lead, "named": shown, "more": more, "ours": bool(ours),
             "pn": bool(whole and what == "picture" and inputs.get("pictures_named")), "un": names_none}
    # every product the row is about, by item code with its description where read (rules 1 and 5), and the answer
    stc = inputs.get("stories_check")
    if what == "story" and stc:  # every one, from the saved products and stories files, when they agree with the read
        k_ = len(stc["missing"])
        same_ = k_ == n
        if same_:
            all_items = list(stc["missing"])
        line["support"].append(pg.p("stories.files", [pg.code_(stc["products_file"]), pg.code_(stc["stories_file"]),
                                                      pg.num(k_, "item", source="live_table", scope="story_files"),
                                                      pg.num(n, "item", "total" if same_ else "count", source="live_table",
                                                             scope=f"gap_{what}")],  # "every one": k of the read's n
                                    prodf=stc["products_file"], storyf=stc["stories_file"], k=k_, n=n, same=same_))
    records = {"noun": "products", "all": list(dict.fromkeys(all_items)), "n": n,
               "names": {i: (pg.names.get(i) or {}).get("name") for i in all_items if (pg.names.get(i) or {}).get("name")}}
    reply_src = {"type": "follow", "what": what, "ours": bool(ours), "folder": BRINGS.get(field) == "picture",
                 "unnamed": names_none, "origin": file_origin(line)}
    if what == "stock":  # a file set at setup: the count is a detail
        if whole:
            line["details"].append(pg.p("count.stock_gap", cites[:2], n=n, total=fr["active"]))
        else:
            line["details"].append(pg.p("count.stock_gap_since", cites[:2], n=n, file=line["file"].lower(), day=day))
    elif what == "story":  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
        _add_row(line, dict(row7(pg, "confirm", "row.no_story", slots, cites,
                                 record=_on_record(pg, pg.known, None, "stories"), conds="stories"),
                            records=records, reply_src=reply_src))
    elif what == "picture":  # Kylor, 2026-11-18: a yes or no; "right as they are" stops the flag
        _add_row(line, dict(row7(pg, "confirm", "row.no_picture", slots, cites,
                                 record=_on_record(pg, inputs.get("_known"), None, "pictures"), conds="pictures"),
                            records=records, reply_src=reply_src, names_none=names_none))
    else:
        _add_row(line, dict(row7(pg, "attention", "row.no_price", slots, cites,
                                 record=_on_record(pg, pg.known, None, "prices"), conds="file_again"),
                            records=records, reply_src=reply_src))


LEFT_WHY = {"empty": "left.empty", "brackets": "left.brackets", "failed": "left.failed", "extension": "left.extension"}


def _fam_line(pg, fam: dict, codes: set) -> tuple[str, list, list]:
    """The face's one line on versions of one base item among these codes (rule 7b), its cites, and the toggle's
    groups."""
    groups = [dict(g, codes=[c for c in g["codes"] if c in codes]) for g in fam.get("groups") or []]
    groups = [g for g in groups if len(g["codes"]) >= 2 or (g["codes"] and g.get("donor"))]
    if not groups:
        return "", [], []
    k = sum(len(g["codes"]) for g in groups)
    cites = [pg.num(k, "item", source="live_table", scope="versions"),
             pg.num(len(groups), "item", source="live_table", scope="bases")]
    text = pg.p("fam.line", cites, part="row", k=k, nb=len(groups))["text"]
    recs = [P.text("fam.rec", base=g["base"], codes=g["codes"], pic=g.get("picture") or "") for g in groups]
    return text, cites, recs


def _pictures_rows(pg, inputs, field, line) -> None:
    """The Pictures line's rows from the products file, eCat's record of the pictures it took and the FTP pictures
    folder (round 2, rules 7a and 7b; the orchestrator's read of the 11-20e pages, item 2). eCat finds a product's
    picture only by the name the products file gives it (app/models/images.rb:46-53), so:
      - products the file names no picture for: the fix is to name one there, and where eCat already took a picture
        named for the item code, which one (the fix follows the products file's cadence, rule 2);
      - products the file names a picture for that eCat doesn't have: there under another name (we propose the
        rename) or not there (they upload);
      - pictures left in the FTP folder for these products: why, where the name or size shows it, and the fix.
    Versions of one base item are grouped under it (rule 7b)."""
    pc = inputs["pictures_check"]
    items = pc["items"]
    total = len(inputs.get("products") or [])
    cad = line.get("cadence") or {}
    pcad = feed_cadence(inputs, "Products", _d(pg.as_of))
    dv = (inputs.get("_data_in") or {}).get("Products") or {}
    by = defaultdict(list)
    hid = defaultdict(list)  # products the client's own file hides from reps: counted once, never listed (red team P2)
    for it, v in items.items():
        if v.get("hidden") and v["cls"] != "not_in_file":
            hid["un" if v["cls"].startswith("unnamed") else "fl" if v["cls"] == "failed" else "nm"].append(it)
            hid["how"].append(v["hidden"])
            continue
        by[v["cls"]].append(it)
    for k in by:
        by[k].sort()
    hid_how = Counter(hid["how"]).most_common(1)[0][0] if hid["how"] else ""
    fam = pc.get("families") or {}
    if hid["how"]:
        nh = len(hid["un"]) + len(hid["nm"]) + len(hid["fl"])
        line["support"].append(pg.p("pic.hidden", [pg.num(nh, "item", source="live_table", scope="hidden")],
                                    n=nh, how=hid_how))
    support_cites = [pg.code_(pc["file"]), pg.num(pc["rows"], "item", "total", source="live_table", scope="file_rows")]
    cand_n = pc.get("candidates") or {}
    line["support"].append(pg.p("pic.support", support_cites + [
        pg.num(cand_n.get("codes_with") or 0, "item", source="live_table", scope="with_candidates"),
        pg.num(cand_n.get("codes_without") or 0, "item", source="live_table", scope="without"),
        pg.num(len(pc.get("left") or []) + sum(1 for v in items.values() if v.get("left")), "item", source="live_table",
               scope="left")], file=pc["file"], rows=pc["rows"], codes=cand_n.get("codes_with") or 0,
        without=cand_n.get("codes_without") or 0, left=len(pc.get("left") or []) + sum(1 for v in items.values()
                                                                                  if v.get("left"))))
    if by["not_in_file"]:
        line["support"].append(pg.p("pic.not_in_file", [pg.num(len(by["not_in_file"]), "item", source="live_table",
                                                               scope="not_in_file"), pg.day(pc["day"])] +
                                    [pg.code_(c) for c in by["not_in_file"]],
                                    n=len(by["not_in_file"]), day=pc["day"], codes=by["not_in_file"]))
    if pc.get("left"):
        line["support"].append(pg.p("pic.unused", [pg.code_(f["name"]) for f in pc["left"]],
                                    names=[f["name"] for f in pc["left"]]))
    rec_cite = lambda n, scope: pg.num(n, "item", source="live_table", scope=scope)  # noqa: E731

    # where the picture names are fixed: where the products file comes from (round 2, note 2)
    p_ours = _mover_ours(dv)
    origin = file_origin(ours=p_ours, cad=pcad, rhythm=(dv.get("rhythm") or {}).get("kind"))
    src_name = dv.get("source") or "the client's own system"
    fixat = P.text("fixat." + origin, source=src_name, every=P.text("every." + pcad["every"]) if pcad.get("every")
                   else "")
    fixat2 = P.text("fixat2." + origin, source=src_name)
    origin_cite = pg.fact(f"the products file came in on {pcad['days']} of the last {pcad['of']} days "
                          f"({pcad['kind']}); {'SuperCat moves it' if p_ours else 'the client sends it'}",
                          kind="feed", metric="rhythm", source="import_log")
    link_file = any(re.match(r"(?i)https?://", v.get("want") or "") for v in items.values())  # names by web link
    checked = ["products_file", "ecat_pictures", "ftp_pictures"]  # the three places every picture row reads (note 4)

    # 1. named none in the products file
    un = by["unnamed"] + by["unnamed_found"]
    if un:
        un.sort()
        shown = un[:SHOW_VALUES]
        found = sorted(by["unnamed_found"])
        nowhere = sorted(by["unnamed"])
        ex = found[0] if found else None
        cites = [rec_cite(len(un), "unnamed"), pg.num(total, "item", "total", source="live_table")] + \
            [pg.code_(c) for c in shown] + ([rec_cite(len(un) - len(shown), "unnamed_more")] if len(un) > len(shown)
                                            else []) + \
            ([rec_cite(len(found), "unnamed_found"), pg.code_(items[ex]["have"])] if found else []) + \
            ([rec_cite(len(nowhere), "unnamed_nowhere")] if nowhere else []) + \
            [pg.fact("eCat finds a product's picture only by the name the products file gives it",
                     kind="org", metric="code_behavior", source="server_code"), origin_cite]
        slots = {"nocol": not pc["has_column"], "link": link_file, "n": len(un), "total": total, "named": shown,
                 "more": len(un) - len(shown), "found": len(found), "ex": items[ex]["have"] if ex else "",
                 "nowhere": len(nowhere), "fixat": fixat, "fixat2": fixat2, "hid": len(hid["un"]), "how": hid_how,
                 "face_text": ""}
        if hid["un"]:
            cites.append(rec_cite(len(hid["un"]), "hidden_unnamed"))
        r = row7(pg, "confirm", "row.pic_unnamed", slots, cites, conds="pictures_unnamed",
                 record=_on_record(pg, inputs.get("_known"), None, "pictures"))
        txt = r["text"].split("\n")
        r["face"] = sorted(set(r["face"]) | {i for i, x in enumerate(txt) if i and x and
                                               (" already ha" in x and "named for" in x or ", by item code or by another name." in x)})
        r["face_optional"] = [i for i in r["face"] if i]
        says = {c: P.text("pic.rec", code=c, name=items[c]["have"]) for c in found}
        # a products file that names pictures by web link: the fix is the link, never the FTP folder (L2, 2026-12-01)
        says.update({c: P.text("pic.nolink" if link_file else "pic.nowhere") for c in nowhere})
        r.update(records={"noun": "products", "all": un, "n": len(un), "values": says},
                 reply_src={"type": "pictures", "what": "unnamed", "origin": origin, "link": link_file,
                            "source": src_name, "groups": {"inecat": len(found), "nowhere": len(nowhere)},
                            "ex_name": (shown[0] + ".jpg") if shown else ""},
                 pictures={"proposals": [says[c] for c in found], "families": [], "unnamed": True}, checked=checked)
        _add_row(line, r)
        line["items_named"] += shown
    # 2. named a picture eCat doesn't have
    nm = sorted(by["named_missing"] + by["named_found"] + by["named_same"])
    if nm:
        shown = nm[:SHOW_VALUES]
        ren = sorted(by["named_found"])
        renf = [c for c in ren if items[c]["act"] == "rename"]  # in the FTP folder under another name: rename there
        rene = [c for c in ren if items[c]["act"] != "rename"]  # eCat already has it: name it in the products file
        again = sorted(by["named_same"])
        miss = sorted(by["named_missing"] + again)  # not anywhere eCat reads it: upload (again)
        ex = renf[0] if renf else None
        ex2 = rene[0] if rene else None
        cites = [rec_cite(len(nm), "named_missing")] + [pg.code_(c) for c in shown] + \
            ([rec_cite(len(nm) - len(shown), "named_more")] if len(nm) > len(shown) else []) + \
            ([rec_cite(len(renf), "renames"), pg.code_(items[ex]["have"]), pg.code_(items[ex]["want"])] if renf
             else []) + ([rec_cite(len(rene), "in_ecat"), pg.code_(items[ex2]["have"]), pg.code_(items[ex2]["want"])]
                         if rene else []) + \
            ([rec_cite(len(miss), "named_not_there")] if miss else []) + \
            ([rec_cite(len(hid["nm"]), "hidden_named")] if hid["nm"] else []) + \
            [pg.fact("eCat finds a picture by the name the products file gives it, without case",
                     kind="org", metric="code_behavior", source="server_code"), origin_cite]
        link = any(re.match(r"(?i)https?://", items[c].get("want") or "") for c in nm)  # pictures named by web link
        slots = {"n": len(nm), "named": shown, "more": len(nm) - len(shown), "renames": len(renf),
                 "have": items[ex]["have"] if ex else "", "want": items[ex]["want"] if ex else "",
                 "inecat": len(rene), "have2": items[ex2]["have"] if ex2 else "",
                 "want2": items[ex2]["want"] if ex2 else "", "hid": len(hid["nm"]), "how": hid_how,
                 "miss": len(miss), "split": bool(renf or rene), "fixat": fixat, "link": link}
        if again:
            line["support"].append(pg.p("pic.again_support", [rec_cite(len(again), "again")], n=len(again)))
        r = row7(pg, "confirm", "row.pic_named", slots, cites, conds="pictures_link" if link else "pictures_named",
                 record=_on_record(pg, inputs.get("_known"), None, "pictures"))
        txt = r["text"].split("\n")
        r["face"] = sorted(set(r["face"]) | {i for i, x in enumerate(txt) if i and x and
                                               (" under another name" in x or ", by that name or another." in x)})
        r["face_optional"] = [i for i in r["face"] if i]
        if not (renf or rene):  # one group only: the opener says it all; the "anywhere" line stays as the check
            pass

        users_ = Counter((items[c_].get("want") or "").lower() for c_ in nm if items[c_]["cls"] == "named_missing")

        def says_(c):
            v = items[c]
            if v["cls"] == "named_same":
                return P.text("pic.badlink" if link else "pic.again", want=v["want"])
            if v["cls"] == "named_found":
                return P.text("pic.rename", have=v["have"], want=v["want"]) if v["act"] == "rename" else \
                    P.text("pic.name", have=v["have"])
            if v.get("only_as"):
                return P.text("pic.only_as", want=v["want"], have=v["only_as"])
            k_ = users_.get((v.get("want") or "").lower(), 0)
            if v["cls"] == "named_missing" and k_ > 1:  # 12-03 (L10): one name several products give
                return P.text("pic.shared", want=v["want"], k=k_)
            return P.text("pic.named", want=v["want"])
        says = {c: says_(c) for c in nm}
        names_ = [items[c]["want"] for c in renf]  # the reply renames in the folder: always to the products file's name
        r.update(records={"noun": "products", "all": nm, "n": len(nm), "values": says},
                 reply_src={"type": "pictures", "what": "named", "link": link, "renames": names_, "origin": origin,
                            "source": src_name, "groups": {"rename": len(renf), "inecat": len(rene),
                                                           "nowhere": len(miss)}},
                 pictures={"proposals": [says[c] for c in ren], "families": [], "unnamed": False}, checked=checked)
        _add_row(line, r)
        line["items_named"] += shown
    # 3. pictures left in the FTP folder for these products
    fl = sorted(by["failed"])
    if fl:
        shown = fl[:SHOW_VALUES]
        lefts = [P.text(LEFT_WHY[items[c]["why"]], name=items[c]["left"],
                        ext=PM.split_ext(items[c]["left"])[1]) for c in shown]
        groups_ = defaultdict(list)
        for c in fl:
            groups_[items[c]["why"]].append(re.sub(r"(?i)\.failed$", "", items[c]["left"]))  # the name to upload
        cites = [rec_cite(len(fl), "left")] + [pg.code_(items[c]["left"]) for c in shown] + \
            ([rec_cite(len(fl) - len(shown), "left_more")] if len(fl) > len(shown) else []) + \
            [pg.fact("a picture eCat can't process is renamed .failed in the folder", kind="org",
                     metric="code_behavior", source="server_code")]
        slots = {"n": len(fl), "left": lefts, "more": len(fl) - len(shown), "empty": groups_["empty"],
                 "renam": groups_["brackets"], "failed": groups_["failed"], "nf": len(groups_["failed"]),
                 "ext": groups_["extension"]}
        r = row7(pg, "confirm", "row.pic_left", slots, cites, conds="pictures_left",
                 record=_on_record(pg, inputs.get("_known"), None, "pictures"))
        says = {c: P.text("pic.rec", code=items[c]["left"], name=items[c]["want"]) if items[c]["why"] in
                ("brackets", "extension") else P.text("pic.again", want=items[c]["want"]) for c in fl}
        r.update(records={"noun": "products", "all": fl, "n": len(fl), "values": says}, checked=checked,
                 reply_src={"type": "pictures", "what": "left", "failed": len(groups_["failed"]) + len(groups_["empty"]),
                            "renames": [items[c]["want"] for c in fl if items[c]["why"] in ("brackets", "extension")]},
                 pictures={"proposals": [says[c] for c in fl if items[c]["why"] in ("brackets", "extension")],
                           "families": [], "unnamed": False})
        _add_row(line, r)
        line["items_named"] += shown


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
    """What didn't come in and why, from the import log's messages read with the message catalog (LOCKED 56(a)).
    A problem is open only if the latest load of the file still carries it (the catalog's same-problem key,
    MC.identity); every earlier one is history for the support file (LOCKED 56(b)). A problem a ticket, an email or the
    context record shows handled goes to the support file only (56(c)). A message no entry matches is listed for Kylor
    by its shape, never rendered."""
    if not any(ld["lines"] or ld["fatal"] or ld["warnings"] for ld in mine):
        return
    read = [ld for ld in mine if ld["msgs"] is not None]
    if not read or read[-1] is not mine[-1]:  # the latest load's messages weren't read: nothing is judged open on it
        lines_n = sum(ld["lines"] for ld in mine if ld["msgs"] is None)
        warns = sum(ld["warnings"] for ld in mine if ld["msgs"] is None)
        whole = sum(1 for ld in mine if ld["msgs"] is None and ld["fatal"])
        cites, bits = [], []
        if lines_n:
            cites.append(pg.num(lines_n, "feed", "refused_lines"))
            bits.append(P.text("msg.unread.lines", n=lines_n))
        if whole:
            cites.append(pg.num(whole, "load", scope="whole"))
            bits.append(P.text("msg.unread.whole", n=whole))
        if warns:
            cites.append(pg.num(warns, "feed", "warnings"))
            bits.append(P.text("msg.unread.warn", n=warns))
        if bits:
            joined = bits[0]
            for b in bits[1:]:
                joined = P.text("msg.unread.join", a=joined, b=b)
            line["unchecked"].append(pg.p("msg.unread", cites, bits=joined, why=bool(lines_n or whole)))
        if not read:
            return
    latest = read[-1]
    groups: dict = {}
    for ld in read:
        for m in ld["msgs"]:
            hit = MC.classify(field, m["kind"], m["text"])
            if hit is None:
                pg.unmatched.append({"client": pg.code, "file": line["file"], "shape": MC.shape(m["text"])})
                continue
            g = groups.setdefault(MC.identity(hit), {"hit": hit, "n": 0, "loads": set(), "last": ld["at"],
                                                     "by_load": Counter()})
            g["n"] += 1
            g["loads"].add(ld["at"])
            g["by_load"][ld["at"]] += 1
            g.setdefault("lines_by", {}).setdefault(ld["at"], []).append(hit["groups"].get("line"))
            g.setdefault("names_by", {}).setdefault(ld["at"], []).append((MC.values(hit) or [""])[0])
            if ld["at"] >= g["last"]:
                g["hit"], g["last"] = hit, ld["at"]
    now = {k for k, g in groups.items() if latest["at"] in g["loads"]}
    if latest.get("cut"):  # the latest load was read in part: its refused lines past the cut are not read
        seen = sum(1 for k in now if groups[k]["hit"]["entry"]["effect"] == "line_refused")
        if latest["lines"] > seen:
            line["unchecked"].append(pg.p("msg.cut", [pg.num(latest["lines"] - seen, "feed", "refused_lines"),
                                                      pg.day(latest["at"]), pg.num(READ_CAP, "org", scope="read_cap")],
                                          n=latest["lines"] - seen, day=latest["at"], cap=READ_CAP))
    by_entry: dict = {}
    for k, g in groups.items():
        entry = g["hit"]["entry"]["id"]
        state = "open" if k in now else "history"
        by_entry.setdefault((entry, state), []).append(g)
    for (entry, state), gs in sorted(by_entry.items(), key=lambda x: (x[0][1] != "open", x[0][0])):
        gs.sort(key=lambda g: (g["last"], g["hit"]["groups"].get("line") or ""), reverse=True)
        try:
            _say_entry(pg, inputs, field, line, entry, state, gs, latest, known, used)
        except (ValueError, KeyError) as e:  # a row the gates refuse is never rendered and never silently dropped
            pg.refused.append({"client": pg.code, "file": line["file"], "check": "sentence",
                               "reason": f"{entry}: {str(e)[-260:]}"})


SHOW_VALUES = 3  # a row names at most this many values on its face; the rest are counted (the face budget)
READ_CAP = 3000  # the live_latest read keeps this many characters of each file's messages (import_account_reads.py)


def _closing_known(known, field: str, entry: str, used: set) -> dict | None:
    """A context record line that shows the problem handled (LOCKED 56(c)): a known line on this file that explains this
    catalog entry (explains.message), or a record entry for it (on_record / done_after / done_by_hand)."""
    for k in known or ():
        ex = k.get("explains") or {}
        if k.get("file") != field:
            continue
        if ex.get("message") == entry or any(ex.get(x) == entry for x in ("on_record", "done_after", "done_by_hand")):
            used.add(k["id"])
            return k
    return None


def _script_note(inputs: dict) -> str | None:
    """How the org's order item number script uses options, from the live setup read (LOCKED 56(d))."""
    s = (inputs.get("setup") or {}).get("item_script")
    if not s:
        return None
    if s.get("option_sets"):
        return P.text("script.sets", sets=s["option_sets"])
    if s.get("every_sort_value"):
        return P.text("script.every")
    return P.text("script.other")


def _group_answer(pg, inputs: dict, hit: dict) -> tuple[str, list]:
    """Whether the option group on the refused line is one the order item number script reads (Kylor's question on an
    option group with no choices): the group's code by its file line (the live empty_groups read), the option sets the
    products put it in, against the sets the script names. Not readable: the row is refused, never hedged."""
    line = int(hit["groups"].get("line") or 0)
    s = (inputs.get("setup") or {}).get("item_script")
    g = next((g for g in inputs.get("empty_groups") or [] if g["line"] == line), None)
    if not s:
        raise ValueError("the org's order item number script wasn't read")
    if g is None or g.get("sets") is None:
        raise ValueError(f"the code of the option group on line {line} wasn't read (empty_groups, group_sets)")
    cites = [pg.code_(g["code"])] + [pg.code_(x) for x in g["sets"] + s.get("option_sets", [])] + \
        [pg.fact(f"option group {g['code']} sits in {', '.join(g['sets']) or 'no option set'}", kind="org",
                 metric="code_behavior", source="live_table")]
    if not g["sets"]:
        return P.text("script.group_unused", code=g["code"]), cites
    if s.get("option_sets"):
        used = [x for x in g["sets"] if x in s["option_sets"]]
        if used:
            return P.text("script.group_yes", code=g["code"], sets=used), cites
        return P.text("script.group_no", code=g["code"], gsets=g["sets"], sets=s["option_sets"]), cites
    if s.get("every_sort_value"):
        return P.text("script.group_yes", code=g["code"], sets=g["sets"]), cites
    raise ValueError("the order item number script names no option set this build can read")


def _group_code(inputs: dict, hit: dict, line: int | None = None, at: str | None = None, feed: str = "") -> str | None:
    """The code of the option group on a message's line: from the saved option groups file the message came from
    (round 2, rule 4), else where the live empty_groups read has it (its row number in the org's option groups, plus
    the header line)."""
    if not str(hit["entry"]["id"]).startswith("option_group"):
        return None
    line = line or int(hit["groups"].get("line") or 0)
    v = (inputs.get("values") or {}).get(value_key(feed, at, hit["entry"]["id"], line)) if at else None
    if v and v.get("group"):
        return v["group"]
    g = next((g for g in inputs.get("empty_groups") or [] if g["line"] == line), None)
    return g["code"] if g else None


def _third(say: str) -> str:
    """A catalog sentence for the support file, which talks about the client, not to them (COMMUNICATION.md)."""
    return re.sub(r"\byour\b", "the client's", re.sub(r"\bYour\b", "The client's", say))


def _iso(d: str) -> str | None:
    """A file's date (07/18/2025, 2025-07-18) as ISO, or None."""
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})", d or "")
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", d or "")
    return m.group(0) if m else None


TAIL = 36  # a long text eCat couldn't read is shown by its last characters, where the quote mark is


def _tail(x: str) -> str:
    return x if len(x) <= TAIL + 4 else "\u2026" + x[-TAIL:]


def _values(pg, inputs, field, line, e, hit, latest, others_lines, cad, say, same):
    """The failing value of a catalog row and every record's (round 2, rule 4): the face's value line, the prefill
    for the value box (a mechanical fix only), each record's value for the toggle, and the cites. A value the saved
    files don't hold goes to the support file. Returns (say, value line, prefill, {record: says}, cites, same)."""
    at = latest["at"]
    first = hit["groups"].get("line")

    def vrec(ln_):
        return inputs["values"].get(value_key(field, at, e["id"], ln_))

    cites, val_line, prefill, rec_says = [], "", "", {}
    vinfo = {}
    v = vrec(first)
    if v is None:
        return say, "", "", {}, [], same, {}
    if not v.get("found"):
        line["support"].append(pg.p("val.missing", line=first or "", key=MC.values(hit)[0] if MC.values(hit) else "",
                                    note=v.get("note") or "not read"))
        return say, "", "", {}, [], same, {}
    line["support"].append(pg.p("val.from", [pg.code_(v["file"]), pg.code_(str(v.get("line") or first))],
                                file=v["file"], line=str(v.get("line") or first),
                                how="the record's own key" if v.get("how") == "key" else ""))

    def says_of(vv):
        out = []
        for f_ in vv.get("fields") or []:
            out.append(P.text("val.pair", field=f_["field"], value=f_["value"]) if str(f_["value"]).strip() else
                       P.text("val.blank", field=f_["field"]))
        return out

    eid = e["id"]
    if eid in ("customer_invalid", "customer_shipto_invalid", "inventory_arrival_date_unread"):
        pairs = says_of(v)
        cites += [pg.code_(f_["value"]) for f_ in v.get("fields") or [] if str(f_["value"]).strip()] + \
            [pg.code_(f_["field"]) for f_ in v.get("fields") or [] if re.search(r"\d", f_["field"])]
        val_line = pg.p("val.fields", cites, part="row", pairs=pairs)["text"] if pairs else ""
        if v.get("suggest"):
            prefill = v["suggest"]
        em = next((f_["value"] for f_ in v.get("fields") or [] if f_["field"].endswith("email")), None)
        if not any(str(f_["value"]).strip() for f_ in v.get("fields") or []):  # every value blank: the message
            val_line = ""  # already says so; the toggle keeps each record's
        if val_line and v.get("guess") and not prefill:  # only the ending is missing: propose it to confirm
            cites.append(pg.code_(v["guess"]))
            val_line += " " + pg.p("val.guess", [pg.code_(v["guess"])], part="row", guess=v["guess"])["text"]
            line["support"].append(pg.p("val.guess_from", [pg.code_(v["guess"])], guess=v["guess"],
                                        file_=v.get("guess_from") == "file"))
        vinfo = {"found": bool(val_line), "shown": val_line, "email": em is not None, "bad": em,
                 "guess": v.get("guess") if not prefill else None}
        for rec_, ln_ in others_lines:
            vv = vrec(ln_)
            if rec_ and vv and vv.get("found") and says_of(vv):
                rec_says[rec_] = P.join(says_of(vv))
    elif eid == "product_text_cut":
        cites += [pg.code_(v["full"]), pg.code_(v["kept"])]
        val_line = pg.p("val.cut", cites, part="row", full=v["full"], kept=v["kept"])["text"]
        prefill = v.get("suggest") or ""
        vinfo = {"found": True, "shown": val_line, "full": v["full"], "max": hit["groups"].get("max")}
        if prefill:
            cites.append(pg.code_(prefill))
            if (cad or {}).get("kind") == "scheduled":  # no value box on a scheduled file: the suggestion is a line
                line["support"].append(pg.p("val.short", [pg.code_(prefill)], short=prefill))
        for rec_, ln_ in others_lines:
            vv = vrec(ln_)
            if rec_ and vv and vv.get("found"):
                rec_says[rec_] = P.text("val.pair", field=vv["fields"][0]["field"], value=vv["full"])
    elif eid.startswith("option_group"):
        groups_ = []
        for _rec, ln_ in others_lines:
            vv = vrec(ln_)
            if vv and vv.get("group"):
                groups_.append((vv["group"], ln_))
        if not groups_:
            return say, "", "", {}, cites, same, {}
        cites += [pg.code_(g_) for g_, _l in groups_]
        vinfo = {"found": True, "shown": groups_[0][0] if eid == "option_group_no_options" else None}
        if eid == "option_group_no_options":
            codes_ = [g_ for g_, _l in groups_]
            if len(codes_) == 1:
                say = P.text("group.say_one", code=codes_[0], line=groups_[0][1])
            else:
                shown_ = codes_[:SHOW_VALUES + 2] if len(codes_) <= SHOW_VALUES + 2 else codes_[:SHOW_VALUES]
                more_ = len(codes_) - len(shown_)
                if more_:
                    cites.append(pg.num(more_, "feed", "refused_lines", scope="groups_more"))
                say = P.text("group.say_many", codes=shown_, more=more_)
                same = ""  # every group is named in the opener
        else:
            g0 = next((g_ for g_, l_ in groups_ if str(l_) == str(first)), groups_[0][0])
            say = P.text("group.say_codes", code=g0, line=first, codes=hit["groups"].get("codes") or "")
            vinfo["shown"] = g0
            rest_ = [g_ for g_, _l in groups_ if g_ != g0]
            if rest_:  # the other lines by their groups' codes, not their line numbers
                named_ = rest_[:SHOW_VALUES - 1]
                cites.append(pg.num(len(rest_), "feed", "refused_lines", scope="groups_rest"))
                if len(rest_) > len(named_):
                    cites.append(pg.num(len(rest_) - len(named_), "feed", "refused_lines", scope="groups_rest_more"))
                same = P.text("group.same", n=len(rest_), named=named_, others=len(rest_) - len(named_))
        for g_, l_ in groups_:  # each line's group and its missing codes, in the toggle
            rec_says[g_] = P.text("group.rec", line=l_, codes=_codes_on(inputs, field, at, e["id"], l_))
            rec_says.setdefault("\0lines", []).append(str(l_))
    elif eid in FF.QUOTE_ENTRIES:
        rec = v.get("record") or {}
        day_ = _iso(rec.get("date") or "")
        if rec.get("invoice") and rec.get("tracking") is not None and not rec.get("order"):
            what = P.text("val.what.tracking", invoice=rec["invoice"])
        elif rec.get("invoice"):
            what = P.text("val.what.invoice", invoice=rec["invoice"], order=rec.get("order") or "",
                          cust=(rec.get("customer") or "") + (f" ({rec['name']})" if rec.get("name") else ""),
                          day=day_ or "", year=(day_ or "")[:4])
        elif rec.get("order"):
            what = P.text("val.what.order", order=rec["order"], cust=(rec.get("customer") or "") +
                          (f" ({rec['name']})" if rec.get("name") else ""), day=day_ or "", year=(day_ or "")[:4])
        else:
            what = P.text("val.what.line", line=first)
        cites += [pg.code_(x) for k_, x in rec.items() if k_ != "date" and x] + ([pg.day(day_)] if day_ else [])
        bad = _tail(v.get("bad") or "")
        if bad:
            cites.append(pg.code_(bad))
            val_line = pg.p("val.line", cites, part="row", what=what, bad=bad)["text"]
            vinfo = {"found": True, "shown": val_line}
        line["support"].append(pg.p("val.next", [pg.day(at), pg.code_(str(v.get("line") or first))],
                                    line=str(v.get("line") or first), day=at,
                                    whole=bool(v.get("next_whole"))))
    return say, val_line, prefill, rec_says, cites, same, vinfo


def _codes_on(inputs, field, at, entry, ln_) -> str:
    """The option codes an option group line's own message names (eCat's message), for the toggle."""
    table = inputs.get("messages") or []
    for ld in inputs.get("loads") or []:
        if ld["feed"] != field or ld["at"][:19] != str(at)[:19] or ld.get("msgs") is None:
            continue
        for m in ld["msgs"]:
            kind, text = (m["kind"], m["text"]) if isinstance(m, dict) else table[int(str(m).lstrip("m"))]
            h = MC.classify(field, kind, text)
            if h and h["entry"]["id"] == entry and str(h["groups"].get("line")) == str(ln_):
                return h["groups"].get("codes") or P.text("val.blank", field="options")
    return ""


def _say_entry(pg, inputs, field, line, entry, state, gs, latest, known, used) -> None:
    hit = gs[0]["hit"]
    e = hit["entry"]
    n_lines = sum(g["n"] for g in gs)
    vals = list(dict.fromkeys(v for g in gs for v in MC.values(g["hit"])))
    shown = vals[:SHOW_VALUES]
    last = max(g["last"] for g in gs)
    others = max(len(vals) - len(shown), 0)
    cites = [pg.code_(v) for v in hit["groups"].values() if v] + [pg.code_(v) for v in shown] + \
        [pg.num(n_lines, "feed", "refused_lines"), pg.day(last)] + \
        ([pg.num(n_lines - 1, "feed", "refused_lines", scope="more")] if len(gs) > 1 else []) + \
        ([pg.num(others, "feed", "values", scope="others")] if others else []) + \
        [pg.fact(hit["say"], kind="feed", metric="refusal_line"),  # the message itself, and what the code says it does:
         pg.fact(e["matters"], kind="org", metric="code_behavior", source="server_code")]  # cause_requires_fact
    if state == "history":  # gone from the latest file of its kind: history, for support (LOCKED 56(b))
        line["support"].append(dict(pg.p("msg.history", cites + [pg.day(latest["at"])], say=_third(hit["say"]), n=n_lines,
                                         last=last, latest=latest["at"]), values=MC.values(hit) + vals))
        return
    k = _closing_known(known, field, entry, used)
    if k:  # handled by what tickets and emails say: support only (56(c))
        line["support"].append(pg.p("msg.handled", cites + [pg.fact(k["says"], kind="org", metric="known",
                                                                     source="context_record")],
                                    say=_third(hit["say"]), says=k["says"]))
        return
    row = hit["row"]
    if row == "support_only" or e["effect"] == "info" and row != "attention":
        line["support"].append(dict(pg.p("msg.support", cites, say=_third(hit["say"]), n=n_lines,
                                         others=len(vals) - len(shown), named=shown if len(gs) > 1 else []),
                                    values=MC.values(hit) + vals))
        return
    # Counts on a row are the latest file's alone (PLUMBING, cause 2): the lines, the values named and the "N more"
    # all come from the latest load of this file; the history is one line in the support file.
    first_seen = min(x for g in gs for x in g["loads"])
    files = len({x for g in gs for x in g["loads"]})
    gs = [g for g in gs if latest["at"] in g["loads"]]
    n_now = sum(g["by_load"][latest["at"]] for g in gs)
    vals = list(dict.fromkeys(v for g in gs for v in MC.values(g["hit"])))
    shown = vals[:SHOW_VALUES]
    # one name per line, so the names and the count agree (PLUMBING E, D): every other line of the latest file by its
    # own record (a customer, an item, a picture) when each line has one of its own, else by its line number
    first_line = hit["groups"].get("line")
    others_lines = [(nm, ln_) for g in gs for nm, ln_ in zip(g["names_by"][latest["at"]], g["lines_by"][latest["at"]])]
    me = next((x for x in others_lines if x[1] == first_line), others_lines[0] if others_lines else None)
    rest = [x for x in others_lines if x is not me]
    by_record = MC.VALUE_GROUPS.index(next((k for k in MC.VALUE_GROUPS if hit["groups"].get(k)), "column3")) < 4 \
        and len({x[0] for x in rest}) == len(rest) and all(x[0] for x in rest) and \
        (MC.values(hit) or [""])[0] not in {x[0] for x in rest}
    # a record named on several lines (one customer with many ship-tos): still name records, not line numbers, and
    # count both (orchestrator read of E's pages: "lines 1494, 2451" told the admin nothing)
    recs = list(dict.fromkeys(x[0] for x in rest if x[0] and x[0] not in MC.values(hit)))
    noun = next((k for k in ("customer", "item", "picture") if hit["groups"].get(k)), None)
    if not by_record and noun and recs and all(x[0] for x in rest):
        named = recs[:SHOW_VALUES - 1]
        n_more = len(rest)
        shown = list(dict.fromkeys(MC.values(hit) + named))
        k_more = len(recs) - len(named)
        lab = noun + ("s" if len(recs) != 1 else "")
        same = (f"The same for {n_more} more line{'s' if n_more != 1 else ''}, for {len(recs)} {lab}: "
                + (", ".join(named[:-1]) + " and " + named[-1] if len(named) > 1 and not k_more else
                   ", ".join(named) + (f" and {k_more} more" if k_more else "")) + ".")
    elif by_record:
        named = [x[0] for x in rest][:SHOW_VALUES - 1]
    else:
        named = [f"{x}" for x in sorted(int(x[1]) for x in rest)][:SHOW_VALUES - 1] \
            if all(str(x[1] or "").isdigit() for x in rest) else []
    if not (not by_record and noun and recs and all(x[0] for x in rest)):
        n_more = len(rest)
        shown = list(dict.fromkeys(MC.values(hit) + (named if by_record else [])))
        others = max(n_more - len(named), 0) if named else 0
        same = same_text(n_more, named, others, lines=not by_record)
    cites = [pg.code_(v) for v in hit["groups"].values() if v] + [pg.code_(v) for v in shown] + \
        [pg.num(n_now, "feed", "refused_lines", scope="latest"), pg.day(latest["at"])] + \
        ([pg.num(n_more, "feed", "refused_lines", scope="latest_more")] if n_more else []) + \
        ([pg.num(len(recs), "feed", noun, scope="latest_more")]
         if (not by_record and noun and recs and all(x[0] for x in rest)) else []) + \
        ([pg.num(others, "feed", "values", scope="latest_others")] if others else []) + \
        ([pg.code_(x) for x in named] if not by_record else []) + \
        [pg.fact(hit["say"], kind="feed", metric="refusal_line"),
         pg.fact(e["matters"], kind="org", metric="code_behavior", source="server_code")]
    line["support"].append(pg.p("msg.since", cites + [pg.day(first_seen), pg.num(files, "load", scope="since")],
                                say=_third(hit["say"]), first=first_seen, files=files))
    if e["id"] == "picture_not_srgb" and all(LINE_DRAWING.search(x[0] or "") for x in others_lines):
        # a line drawing is black and white: a print colour profile doesn't change what a rep sees (Kylor's rule)
        line["support"].append(dict(pg.p("msg.support", cites, say=_third(hit["say"]), n=n_now, others=0,
                                         named=[]), values=MC.values(hit)))
        return
    fixer = e["fixer"]  # round 2 (note 16): a file SuperCat's job pulls from the client's system is fixed there; the
    # "SuperCat is fixing" status is gone, and a file SuperCat builds is fixed in the client's spreadsheet (file_origin)
    dv = (inputs.get("_data_in") or {}).get(field) or {}
    cad = line.get("cadence") or feed_cadence(inputs, field, _d(pg.as_of))
    more = []
    face_text = ""
    say = hit["say"]
    if e["id"] == "option_group_no_options":  # is the group one the item number script uses: for support only (the
        # orchestrator's read: OptionSet and the item number script are admin terms, never on the client's face)
        try:
            script_say, group_cites = _group_answer(pg, inputs, hit)
            cites += group_cites
            line["support"].append(pg.p("group.script", group_cites, x=_third(script_say)))
        except ValueError as ex_:
            line["unchecked"].append(pg.p("group.script", x=str(ex_)))
    elif e["id"].startswith("option_group") and _script_note(inputs):  # what the org's script summary says: support
        stc = [pg.code_(x) for x in ((inputs.get("setup") or {}).get("item_script") or {}).get("option_sets") or []]
        line["support"].append(pg.p("group.script", stc, x=_third(_script_note(inputs))))
    # the failing value, from the file the message came from (round 2, rule 4; rules/ftp_files.py)
    vals = inputs.get("values")
    val_line, prefill, rec_says, vinfo = "", "", {}, {}
    if vals is not None:
        say, val_line, prefill, rec_says, vc, same, vinfo = _values(pg, inputs, field, line, e, hit, latest,
                                                                    others_lines, cad, say, same)
        cites += vc
    if val_line:
        more.append(val_line)
    if str(e["id"]).startswith("option_group"):  # round 2, note 18: what an option code is and where to find them
        more.append(P.text("terms.option_code"))
    if e["effect"] == "line_refused" and not latest["fatal"]:  # the rows after it: did the rest of the file load?
        more.append(P.text("msg.rest_loaded", file=line["file"]))
    why = MC.why(e, field, hit["groups"])
    cites.append(pg.fact(why, kind="org", metric="code_behavior", source="server_code"))
    slots = {"say": say, "matters": why, "same": same, "m1": more[0] if more else "",
             "m2": more[1] if len(more) > 1 else "", "m3": more[2] if len(more) > 2 else "",
             "short": MC.SHORT[e["effect"]], "face_text": face_text, "val": val_line}
    if fixer in ("supercat", "nobody"):  # eCat's own error: the fix is SuperCat's work, offered as a choice the
        # client picks, never a promise or a date (round 2, notes 2 and 3)
        todo = MC.todo_text(e, field, hit["groups"])
        line["support"].append(pg.p("msg.todo", cites, todo=todo, say=_third(hit["say"])))
        slots.update(s1=P.text("fixm.support_1"), s2=P.text("fixm.support_2"),
                     yes=MC.yes_text(e, field, hit["groups"]) if row == "confirm" and e.get("yes") else "")
        r = row7(pg, row if row in ("attention", "confirm") else "attention", "row.message", slots, cites,
                 conds="file_again", record=_on_record(pg, known, used, f"message_{entry}"))
        r["fix_mode"] = "support"
    else:
        # the fix follows how the file arrives, read from its own history (rule 2): on a schedule from the client's
        # system, fixed there; a manual file, the value to SuperCat or the file corrected
        origin = file_origin(line, cad=cad)
        mode = "folder" if field in MC.FOLDERS else {"system": "auto", "built": "built", "upload": "manual"}[origin]
        if mode in ("auto", "built"):  # round 1's deferred P9: a line number is a place only in a file the client
            # edits by hand; where the file comes from their system or their spreadsheet, it moves to Details
            at_line = LINE_AT.search(slots["say"])
            if at_line:
                slots["say"] = LINE_AT.sub("", slots["say"], count=1)
                details_line = pg.p("msg.line_at", cites, line=at_line.group(1), file=line["file"], day=latest["at"])
                line.setdefault("_line_details", {})[id(slots)] = details_line
        cites.append(pg.fact(f"the {line['file'].lower()} file came in on {cad['days']} of the last {cad['of']} days "
                             f"({cad['kind']})", kind="feed", metric="rhythm", source="import_log"))
        where = P.text("where.line", line=hit["groups"]["line"]) if hit["groups"].get("line") else P.text("where.that")
        s2 = P.text("fixm.folder") if mode == "folder" else \
            P.text("fixm.client_auto", file=line["file"], source=dv.get("source") or "the client's own system",
                   every=P.text("every." + cad["every"])) if mode == "auto" else \
            P.text("fixm.built", file=line["file"], value=bool(MC.reply_of(e)["value"])) if mode == "built" else \
            P.text("fixm.client", file=line["file"], where=where,
                   value=bool(MC.reply_of(e)["value"] or MC.reply_of(e).get("codes")))
        many_lines = (rec_says or {}).get("\0lines") or []
        if len(many_lines) > 1 and e["id"] == "option_group_no_options":  # every group's line, not the first one's
            s2 = s2.replace(P.text("where.line", line=hit["groups"]["line"]), P.text("where.lines", lines=many_lines)) \
                if hit["groups"].get("line") else s2
            fix1 = P.text("group.fix_many", lines=many_lines)
        else:
            fix1 = MC.fix_text(e, field, hit["groups"])
        if vinfo.get("guess") and hit["groups"].get("customer"):  # the likely address, to confirm (Kylor, 2026-11-24)
            fix1 = P.text("fix.email_guess", customer=hit["groups"]["customer"], guess=vinfo["guess"])
        slots.update(s1=fix1, s2=s2,
                     yes=MC.yes_text(e, field, hit["groups"]) if row == "confirm" else "")
        r = row7(pg, row, "row.message", slots, cites, conds="file_again",
                 record=_on_record(pg, known, used, f"message_{entry}"),
                 details=[(line.get("_line_details") or {}).pop(id(slots))] if id(slots) in
                 (line.get("_line_details") or {}) else ())
        if row == "confirm":
            r["yes_src"] = {"entry": entry, "feed": field, "groups": hit["groups"]}
        r["fix_mode"] = mode
    # every record the row is about, from the latest file (rule 5), and what the answer under it draws (rule 3)
    recs_all = [x[0] for x in others_lines] if (by_record or (noun and all(x[0] for x in others_lines))) else []
    lines_all = [str(x[1]) for x in others_lines if x[1]]
    if recs_all:
        recs_all = list(dict.fromkeys(recs_all))
        nouns = {"customer": "customers", "item": "items", "row_item": "items", "image": "pictures",
                 "images": "pictures", "images2": "pictures"}
        rnoun = next((nouns[k] for k in MC.VALUE_GROUPS if hit["groups"].get(k) and k in nouns), MC.reply_of(e)["noun"])
        r["records"] = {"noun": rnoun, "all": recs_all, "n": len(recs_all)}
    elif lines_all:
        r["records"] = {"noun": "lines", "all": sorted(dict.fromkeys(lines_all), key=lambda x: int(x) if x.isdigit()
                                                     else 0), "n": len(set(lines_all))}
    if rec_says and str(entry).startswith("option_group"):  # the option groups by their codes, each with its line
        # and the codes it lists that eCat left out (rule 4; the orchestrator's read: name the group, not the line)
        grp_lines = {k: v for k, v in rec_says.items() if not k.startswith("\0")}
        r["records"] = {"noun": "option groups", "all": list(grp_lines), "n": len(grp_lines), "values": grp_lines}
    elif rec_says and r.get("records"):  # every record with its value, in the toggle (rule 4 with rule 5)
        r["records"]["values"] = {k: v for k, v in rec_says.items() if k in r["records"]["all"]}
    codes = []
    for g in gs:
        for v in (g["hit"]["groups"].get("codes") or "").split(","):
            if v.strip():
                codes.append(v.strip())
    r["reply_src"] = {"type": "message", "entry": entry, "feed": field, "groups": hit["groups"], "mode":
                      r.get("fix_mode"), "source": dv.get("source") or "the client's own system",
                      "todo": does(MC.todo_text(e, field, hit["groups"])) if r.get("fix_mode") == "support" else "",
                      "codes": list(dict.fromkeys(codes)), "prefill": prefill,
                      "group_codes": [c for c in (_group_code(inputs, hit, x, latest["at"], field) for x in
                                                  sorted({int(x[1]) for x in others_lines
                                                          if str(x[1] or "").isdigit()})) if c]}
    r["facts_from"] = [f"import_event:{latest.get('event')}"] if latest.get("event") else []
    r["entry"], r["values"], r["say"] = entry, shown, hit["say"]
    r["value"] = vinfo  # the failing value read from the file (rule 4), for the gate
    r["still"] = {"file": field, "identity": [list(x) if isinstance(x, tuple) else x for x in MC.identity(hit)],
                  "latest": latest["at"]}
    _add_row(line, r)
    line["items_named"] += [v for v in shown if v]


LINE_AT = re.compile(r" \(line (\d+) of the [a-z ]+ file\)")  # "Customer X (line 3141 of the customers file)"
LINE_DRAWING = re.compile(r"line[_ -]?drawing", re.I)  # a black-and-white line drawing, by its picture name


def same_text(n_more: int, named: list, others: int, lines: bool = False) -> str:
    """"The same for N more lines: a, b and K more." from the one counting helper (P.text same.more); "" for none."""
    if not n_more:
        return ""
    lead = ""  # "more lines: 65 and 81", never "more lines: lines 65 and 81"
    return P.text("same.more", n=n_more, named=[lead + x if i == 0 else x for i, x in enumerate(named)], others=others)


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
            if cost:  # what it costs is a question at the top, with a box for the address (red team, P5)
                cites_ = [pg.num(0, "org", source="live_table", scope="recipients")]
                r = row7(pg, "confirm", "row.no_error_emails", {"cost": cost}, cites_, conds="error_emails",
                         record=_on_record(pg, pg.known, None, "error_emails"))
                r["reply_src"] = {"type": "emails"}
                _add_row(line, r)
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
            _guard(pg, line, "orders sent, not saved", lambda: _sent_stored(pg, sent, line, known, used, inputs))
        elif sent:
            # 12-03 self-review (rule 8): L4's export type is Pull, so orders are set up; reps just place none.
            # "Not set up" only where no export type is set
            line["status"] = "Up to date" if (inputs.get("setup") or {}).get("order_export") else "Not set up"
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
        _guard(pg, line, "orders sent, not saved",
               lambda: _sent_stored(pg, sent, line, known, used, inputs, erp, live_d))
    else:
        line["said"].append(pg.p("orders.go", [pg.fact(f"Orders go to {erp} as reps send them.", kind="org",
                                                       metric="known", source="context_record")], erp=erp))
        line["unchecked"].append(pg.p("orders.saved_unread"))
    waiting = [w for w in (o.get("waiting") or []) if live_d is None or _d(w["created_at"]) >= live_d]
    before = [w for w in (o.get("waiting") or []) if live_d and _d(w["created_at"]) < live_d]
    always = [w for w in waiting if refusal(_erp_message(w))[1] or is_resubmission(w, erp)]  # eCat refuses these every time
    waiting = [w for w in waiting if w not in always]
    # quotes aren't shipped or invoiced: never in an order backlog's money (the red team of the 11-24b pages, L7: $638k
    # of $650k was quotes); they get one row of their own that asks whether any should still go
    quotes_ = [w for w in waiting if _noun(w) == "quote"]
    waiting = [w for w in waiting if _noun(w) != "quote"]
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
    _waiting_rows(pg, line, fresh, older, erp, inputs, known, used)
    if quotes_:
        sent_q = (None if o.get("by_type") is None else  # quotes the ERP took: answers "should quotes go there?"
                  sum(int(bt.get("exported") or 0) for bt in o["by_type"] if _noun(bt) == "quote"))
        _quotes_row(pg, line, quotes_, erp, inputs, sent_q)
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


def _guard(pg, line, what: str, fn):
    """A row or sentence the gates refuse is not rendered and is listed by name (client, file, reason); never silently
    dropped (PLUMBING B, Felix's accept-or-drop changed)."""
    try:
        return fn()
    except (ValueError, KeyError) as e:
        pg.refused.append({"client": pg.code, "file": line["file"], "check": "sentence", "reason": f"{what}: {str(e)[-300:]}"})
        return None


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


def _quotes_row(pg, line, qs, erp, inputs=None, sent=None) -> None:
    """Quotes that didn't reach the ERP (round 2, Kylor's read of the 11-25a pages, note 8): flagged only where the org
    sends quotes (Skip Non-Confirmed Orders off, order_exporting.rb:113, read live); the row says the setting sends
    them, why these didn't go, and offers turning the setting on. Where the setting is on, eCat never sends a quote and
    nothing is flagged; where it wasn't read, nothing is flagged and the support file says so."""
    skip = ((inputs or {}).get("setup") or {}).get("skip_nonconfirmed")
    if skip is None:
        line["unchecked"].append(pg.p("quotes.unread", [pg.num(len(qs), "order", source="live_table",
                                                               scope="quotes_waiting")], n=len(qs)))
        return
    if skip:
        line["support"].append(pg.p("quotes.skipped", [pg.num(len(qs), "order", source="live_table",
                                                              scope="quotes_waiting")], n=len(qs)))
        return
    qs = sorted(qs, key=lambda w: w["created_at"])
    total = sum(float(w.get("total") or 0) for w in qs)
    setting_ = pg.fact("Skip Non-Confirmed Orders is off, so eCat sends quotes on to the ERP (live setup read; "
                       "app/services/order_exporting.rb:113)", kind="org", metric="code_behavior", source="server_code")
    cites = [pg.num(len(qs), "order", source="live_table", scope="quotes_waiting"), pg.day(qs[0]["created_at"]),
             pg.day(qs[-1]["created_at"]), pg.fact(f"${total:,.2f}", kind="order", metric="amount", source="live_table"),
             setting_]
    by = {}
    for w in qs:  # why each one didn't go: the ERP's own answer, from the catalog (never composed here)
        k = _guard(pg, line, f"quote {w.get('order_number')}", lambda w=w: _order_key(pg, w, erp))
        if k is None:
            continue
        by.setdefault(_lower1(_first_sentence(k["say"]), erp), []).append(w)
        cites += [pg.code_(v) for v in k["values"]]
    groups = sorted(by.items(), key=lambda x: -len(x[1]))
    if len(groups) == 1:
        why_ = groups[0][0]
    else:
        why_ = "; ".join(P.text("quotes.reason_n", n=len(g), reason=rsn) for rsn, g in groups)
        cites += [pg.num(len(g), "order", source="live_table", scope="quotes_reason") for _r, g in groups]
    r = row7(pg, "confirm", "row.quotes_waiting", {"n": len(qs), "total": total, "first": qs[0]["created_at"],
                                                   "last": qs[-1]["created_at"], "erp": erp, "why_": why_,
                                                   "one": _d(qs[0]["created_at"]) == _d(qs[-1]["created_at"]),
                                                   "face_text": "", "sent": sent},
             cites, conds="resend", record=_on_record(pg, pg.known, None, "quotes"))
    txt = r["text"].split("\n")
    r["face"] = sorted(set(r["face"]) | {i for i, x in enumerate(txt) if x.startswith("Your eCat is set")})
    r["face_optional"] = [i for i in r["face"] if i]
    r["records"] = {"noun": "orders", "all": [w["order_number"] for w in qs], "n": len(qs)}
    r["reply_src"] = {"type": "quotes", "erp": erp, "n": len(qs)}
    r["checked"] = ["setup_skip_nonconfirmed", "orders_waiting"]
    _add_row(line, r)


def _noun(w: dict) -> str:
    """An order by its own type's word: a Quote is a quote (round 3, 10)."""
    return "quote" if str(w.get("order_type") or w.get("type") or "").lower().startswith("quote") else "order"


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


OLDER_EACH = 3  # up to this many orders of one reason, all in the window, get a row each; more are one row (cause 4)


def _raw(w: dict) -> str:
    raw = _erp_message(w) if w.get("num_failures") or w.get("export_errors") else ""
    return "" if raw == "no message" else raw


def _order_key(pg, w, erp, n: int = 1) -> dict:
    """Why one waiting order didn't go, from the catalogs only (rules/erp_replies.py: the ERP's reply, or the state of
    an order nothing tried): its key (the entry and the sentence, so one reason is one group), the sentence, why it
    matters, the fix steps and the values it carries. A reply no entry matches raises: the row is refused and listed
    by name, never said in words composed here (PLUMBING, cause 1)."""
    raw = _raw(w)
    if not raw:
        stt = ER.state("not_tried", n=n, erp=erp)
        return {"key": "not_tried", "say": stt["say"], "matters": stt["matters"], "steps": stt["steps"],
                "row": stt["row"], "values": [], "kind": "never", "entry": stt["entry"],
                "do": ER.do_line(stt["entry"], erp), "reply": ER.reply_for(stt["entry"])}
    hit = ER.classify(pg.erp_code, raw)
    if hit and hit["entry"]["id"] == "co_ship_to_not_found" and not (w.get("customer_num") or "").strip():
        e_ = ER.BY_ID["co_ship_to_no_customer"]  # 12-03: the ERP's customer isn't the buyer; the number is blank
        hit = dict(hit, entry=e_, say=ER.say(e_, hit["groups"]))
    if hit is None:
        pg.unmatched.append({"client": pg.code, "file": "orders", "shape": "ERP reply: " + MC.shape(raw)[:120]})
        raise ValueError(f"no catalog entry for the ERP reply on order {w.get('order_number')}: {MC.shape(raw)[:120]}")
    if erp and erp != "the ERP":  # the client's own ERP by name, never "the ERP" (orchestrator read of E's pages)
        hit["say"] = re.sub(r"\b[Tt]he ERP\b", erp, hit["say"])
        hit["entry"] = dict(hit["entry"], matters=re.sub(r"\b[Tt]he ERP\b", erp, hit["entry"]["matters"]))
    return {"key": hit["entry"]["id"] + "|" + hit["say"], "say": hit["say"], "matters": hit["entry"]["matters"],
            "steps": ER.steps(hit["entry"], erp, n), "row": hit["row"], "kind": hit["kind"],
            "values": [v for v in hit["groups"].values() if v], "entry": hit["entry"],
            "do": ER.do_line(hit["entry"], erp, hit["say"]), "reply": ER.reply_for(hit["entry"]),
            "detail": P.render(hit["entry"]["detail"], hit["groups"]) if hit["entry"].get("detail") else ""}


def _step_slots(steps: list[str]) -> dict:
    if len(steps) > 4:
        raise ValueError(f"a catalog fix has {len(steps)} steps; a row shows at most 4")
    return {f"s{i}": (steps[i - 1][:1].upper() + steps[i - 1][1:]) if i <= len(steps) else "" for i in range(1, 5)}


def _rollup(pg, parts, erp, known=(), used=None, multi=False, scope="stuck_older", k=None) -> tuple[dict, list[dict]]:
    """A backlog as one row (PLUMBING, cause 4; PLUMBING E, D): how many, how much together, from when to when, and
    each reason with its own count on the face; each order on its own line under the row's Details toggle. parts:
    [(the reason, its orders)]; k: the row's why and steps (the one reason's, or backlog_mixed's)."""
    ws = sorted([w for _k, g in parts for w in g], key=lambda w: w.get("created_at") or w.get("last_sent"))
    k = k or parts[0][0]
    when = [w.get("created_at") or w.get("last_sent") for w in ws]
    quotes = sum(1 for w in ws if _noun(w) == "quote")
    total = sum(float(w.get("total") if w.get("total") is not None else w.get("sent_total") or 0) for w in ws)
    cites = [pg.num(len(ws), "order", source="live_table", scope=scope), pg.day(when[0]), pg.day(when[-1])] + \
        ([pg.num(len(ws) - quotes, "order", source="live_table", scope=scope + "_orders"),
          pg.num(quotes, "order", source="live_table", scope=scope + "_quotes")] if quotes else []) + \
        ([] if multi else [pg.fact(f"${total:,.2f}", kind="order", metric="amount", source="live_table")]) + \
        [pg.code_(v) for kk, _g in parts for v in kk["values"]] + \
        [pg.fact(k["matters"], kind="org", metric="code_behavior", source="server_code")]
    count = P.text("older.count_mixed", orders=len(ws) - quotes, quotes=quotes)
    # the backlog as a small table on the face (Kylor, 2026-11-20, rule 6): reason | orders | what to do, one plain
    # line per reason; the reason's own words and its fix are the catalog's (rules/erp_replies.py, do_line)
    table = []
    for kk, g in sorted(parts, key=lambda x: -len(x[1])):
        q = sum(1 for w in g if _noun(w) == "quote")
        if len(parts) > 1:
            cites += [pg.num(len(g), "order", source="live_table", scope=scope + "_reason")] + \
                ([pg.num(q, "order", source="live_table", scope=scope + "_reason_quotes"),
                  pg.num(len(g) - q, "order", source="live_table", scope=scope + "_reason_orders")] if q else [])
        todo = kk.get("do") or ER.do_line(kk["entry"], erp)
        cites.append(pg.fact(todo, kind="org", metric="code_behavior", source="server_code"))
        table.append((ER.why_line(kk["entry"], erp) or _cap(_reason_core(_first_sentence(kk["say"]))),
                      P.text("older.count_mixed", orders=len(g) - q, quotes=q), todo))
    slots = {"count": count, "money": not multi, "total": total, "first": when[0], "last": when[-1], "erp": erp,
             "kinds": P.text("older.count_kinds", orders=len(ws) - quotes, quotes=quotes),
             "all": len(ws), "reasons": "", "listed": "",
             "matters": k["matters"] if re.search(r"\b(?:[Rr]eps?|iPads?|office)\b", k["matters"]) else
             k["matters"].rstrip(".") + ". " + P.text("rollup.office", erp=erp),
             "short": P.text("rollup.short", erp=erp), **_step_slots(k["steps"])}
    listed = []
    # more than one reason: the Details list goes reason by reason, in the table's order, so "each order with its
    # reason" is true (orchestrator's read of the 11-23a pages, 2026-11-24: the list named no reason)
    groups = [(None, ws)] if len(parts) == 1 else \
        [((a, b), sorted(g, key=lambda w: w.get("created_at") or w.get("last_sent")))
         for (a, b, _c), (_kk, g) in zip(table, sorted(parts, key=lambda x: -len(x[1])))]
    for head_, gw in groups:
        if head_:
            listed.append(pg.p("orders.reason_head", cites, part="row", reason=head_[0], count=head_[1]))
        for w in gw:
            key = ("total", "created_at", "bill_to_company_name") if "created_at" in w else ("sent_total", "last_sent", "customer")
            head, hc = _order_head(pg, w, key, written=_written(known, w, used))
            number = w.get("order_number") or w.get("number")
            listed.append(pg.p("orders.reply_detail", [pg.code_(number)] + hc, noun=_noun(w), number=number, head=head))
    if len(parts) != 1:  # one reason per row (round 2, note 7): the many-reasons table is gone
        raise ValueError(f"a row of {len(parts)} reasons: one reason per row")
    slots["reason"] = _lower1(_reason_core(_first_sentence(parts[0][0]["say"])), erp)  # its own words, plural-safe
    row = row7(pg, k["row"], "row.rollup", slots, cites, record=_on_record(pg, known, used, "older_orders"),
               conds="older", details=listed)
    row["table"] = []
    row["reply_src"] = {"type": "orders", "erp": erp, "n": len(ws),
                        "replies": [kk.get("reply") or ER.reply_for(kk["entry"]) for kk, _g in parts],
                        "mixed": len(parts) > 1}
    return row, []


def _reason_core(say: str) -> str:
    """A reason as the backlog table says it: the cause, without the ", so it created nothing" every reason shares (the
    table's own heading says they didn't go). A quoted answer is never cut."""
    head, sep, _tail = say.partition(", so ")
    return head if sep and '"' not in _tail and len(head.split()) >= 4 else say


def _insert_lines(r: dict, at: int, lines: list[str], face: bool) -> None:
    """Put lines into a row's text at a line index, keeping its face marks on the lines they were on."""
    text = r["text"].split("\n")
    r["text"] = "\n".join(text[:at] + lines + text[at:])
    shift = len(lines)
    r["face"] = [i if i < at else i + shift for i in r.get("face", [])] + (list(range(at, at + shift)) if face else [])
    r["face"].sort()


def _lower1(x: str, erp: str) -> str:
    """A reason after a colon: its first letter lower case, unless it starts with a name (the ERP, eCat)."""
    return x if not x or x.startswith((erp, "eCat", "SuperCat")) else x[:1].lower() + x[1:]


def _first_sentence(say: str) -> str:
    """A reason's first sentence (a rollup names each reason on its face; its fix is in the toggle)."""
    return re.split(r"(?<=[a-z0-9)])\. (?=[A-Z])", say.strip(), maxsplit=1)[0].rstrip(".")


def _closed_order(pg, w, erp, known, used) -> dict | None:
    """An order a ticket or email shows keyed into the ERP by hand, or in it since: the support file only (56(c))."""
    k = _known_order(known, w, "done_after", used) or _known_order(known, w, "done_by_hand", used)
    if not k:
        return None
    pg.used_known.add(k["id"])
    head, hc = _order_head(pg, w)
    why = _order_key(pg, w, erp)["say"]
    return pg.p("orders.done_later", hc + [pg.fact(k["says"], kind="org", metric="known", source="context_record")],
                head=head, erp=erp, why=P.text("reason.reply", say=why.rstrip(".")), says=k["says"])


def _waiting_rows(pg, line, fresh, older, erp, inputs, known, used) -> None:
    """Every waiting order by its reason (one catalog entry and sentence is one reason): a reason with an order from
    before the window, or with more than OLDER_EACH orders, is one rolled-up row; else a row per order."""
    groups: dict = {}
    for w in fresh + older:
        closed = _guard(pg, line, f"order {w.get('order_number')}", lambda w=w: _closed_order(pg, w, erp, known, used))
        if closed:
            line["support"].append(closed)
            continue
        k = _guard(pg, line, f"order {w.get('order_number')}", lambda w=w: _order_key(pg, w, erp))
        if k is None:
            continue
        g = groups.setdefault(k["key"], {"k": k, "ws": [], "older": False})
        g["ws"].append(w)
        g["older"] |= w in older
    multi = bool(inputs.get("_multi_currency"))
    # one reason per row (Kylor's read of the 11-25a pages, notes 7 and 13: "the breakdown of this is confusing as
    # hell"): orders that didn't go for different reasons are never one row with one answer. A reason with one order is
    # that order's row; a reason with more, or with orders from before the window, is one row listing its orders.
    for g in sorted(groups.values(), key=lambda g: (-len(g["ws"]), g["k"]["key"])):
        if len(g["ws"]) == 1 or (not g["older"] and len(g["ws"]) <= OLDER_EACH):
            for w in g["ws"]:
                r = _guard(pg, line, f"order {w.get('order_number')}",
                           lambda w=w: _stuck_row(pg, w, erp, inputs, line, known, used))
                if r:
                    _add_row(line, r)
            continue
        k = _order_key(pg, g["ws"][0], erp, len(g["ws"]))
        out = _guard(pg, line, f"{len(g['ws'])} orders: {k['say'][:60]}",
                     lambda g=g, k=k: _rollup(pg, [(k, g["ws"])], erp, known, used, multi,
                                              scope="stuck_older" if g["older"] else "stuck_many"))
        if out:
            _add_row(line, out[0])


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
        line["said"].append(pg.p("orders.sent_all", [fs, fst], n=n, both=n == 2))
        return
    line["said"].append(pg.p("orders.sent", [fs], n=n))
    ks = _match_known(known, "orders", "unsaved", used)
    by_order = (inputs or {}).get("unsaved")
    push = erp != "the ERP"
    rows = []
    if by_order is None:  # the by-order read isn't there: the count alone
        stt = ER.state("unsaved_count", n=open_new, erp=erp)
        rows = [dict(row7(pg, "attention", "row.catalog", {"opener": stt["say"], "matters": stt["matters"], "yes": "",
                                                           "short": P.text("rollup.unsaved"),
                                                           "many": P.text("rollup.unsaved"),
                                                           **_step_slots(stt["steps"])},
                          [pg.num(open_new, "order", source="audit_log", scope="unsaved"),
                           pg.fact(UNSAVED_WHY, kind="order", metric="code_behavior", source="server_code")],
                          conds="recovery", record=_on_record(pg, known, used, "unsaved")),
                     reply_src=_order_src(erp, [stt["entry"]], open_new))]
        line["reads_to_ask"].append(dict(pg.p("read.unsaved_by_order"), read="unsaved orders, by order",
                                         waits_on="Kylor's yes"))
    else:
        def is_test(o):
            return "test" in f"{o.get('customer') or ''} {o.get('customer_num') or ''}".lower()

        build = [o for o in by_order if live_d and _d(o["last_sent"]) < live_d and not is_test(o)]
        tests = [o for o in by_order if is_test(o)]
        real = [o for o in by_order if o not in build and o not in tests]
        for k in _match_known(known, "orders", "lead", used) if real else []:  # what tickets say: support only
            line["support"].append(pg.p("orders.unsaved_lead", [pg.fact(k["says"], kind="org", metric="known",
                                                                        source="context_record")], says=k["says"]))
        zero = [o for o in real if not float(o.get("sent_total") or 0)]
        code = pg.fact(UNSAVED_WHY, kind="order", metric="code_behavior", source="server_code")
        sid = "unsaved_erp" if push else "unsaved_email"
        priced = [o for o in real if o not in zero]
        for o in priced:
            if (o.get("order_parts") or len(str(o["number"]).split("-"))) > 3:  # a resubmission suffix: no saved read
                # shows the earlier submission, so it goes on the still-open list, not the row (check round 1, fix now 3)
                line["unchecked"].append(pg.p("orders.resent_open", [pg.code_(o["number"])], number=o["number"]))
        if len(priced) > OLDER_EACH:  # a backlog: one row, each order in the support file (PLUMBING, cause 4)
            stt = ER.state("unsaved_many", n=len(priced), erp=erp)
            k = {"say": stt["say"], "matters": stt["matters"], "steps": stt["steps"], "row": stt["row"], "values": [],
                 "entry": stt["entry"], "do": ER.do_line(stt["entry"], erp), "reply": ER.reply_for(stt["entry"])}
            out = _guard(pg, line, f"{len(priced)} unsaved orders",
                         lambda: _rollup(pg, [(k, priced)], erp, known, used,
                                         bool((inputs or {}).get("_multi_currency")), scope="unsaved"))
            if out:
                out[0]["cites"].append(code)
                rows.append(out[0])
                line["support"] += out[1]
            priced = []
        # The same order sent twice: same customer, rep and total, an hour apart or less (2026-12-02 self-review: two
        # $75 orders 12 minutes apart, same item and quantity, only the note changed, were two identical rows). One
        # row; the second is named in its Details, never guessed to be the same order.
        twins = {}
        for i, o in enumerate(priced):
            for o2 in priced[i + 1:]:
                same = all((o.get(k) or "") == (o2.get(k) or "") for k in ("customer", "rep_first", "rep_last")) and \
                    float(o.get("sent_total") or 0) == float(o2.get("sent_total") or 0)
                gap = abs((datetime.fromisoformat(str(o2["last_sent"])[:19]) -
                           datetime.fromisoformat(str(o["last_sent"])[:19])).total_seconds()) / 60
                if same and gap <= 60 and id(o) not in twins.values() and id(o2) not in twins:
                    twins[id(o)] = (o2, round(gap))
        dropped = {id(t[0]) for t in twins.values()}
        priced = [o for o in priced if id(o) not in dropped]
        for o in priced:
            head, cites = _order_head(pg, o, ("sent_total", "last_sent", "customer"))
            rep_ = " ".join(v.strip() for v in (o.get("rep_first"), o.get("rep_last")) if v and v.strip())
            det = [pg.p("orders.detail", [pg.code_(v) for v in (o["number"], o.get("type"), rep_) if v],
                        number=o["number"], type=o.get("type") or "", rep=rep_, said="")]
            if id(o) in twins:
                t, mins = twins[id(o)]
                det.append(pg.p("orders.twin", [pg.code_(t["number"]), pg.num(mins, "order", source="audit_log",
                                                                              scope="twin_minutes")],
                                twin=t["number"], mins=mins))
            stt = ER.state(sid, head=head, erp=erp)
            rows.append(dict(row7(pg, "attention", "row.catalog",
                                  {"opener": stt["say"], "matters": stt["matters"], "yes": "",
                                   "short": P.text("rollup.unsaved_one"), "many": P.text("rollup.unsaved"),
                                   **_step_slots(stt["steps"])},
                                  cites + [code], details=det, conds="recovery", cond_days=[o["last_sent"]],
                                  record=_on_record(pg, known, used, "unsaved")),
                             reply_src=_order_src(erp if push else "your ERP", [stt["entry"]])))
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
            zi = {o_["number"]: o_["items"] for o_ in ((inputs or {}).get("zero_items") or {}).get("orders") or []}
            its = [it for o in zero for it in zi.get(o["number"], [])]
            samples = bool(its) and all(o["number"] in zi and zi[o["number"]] for o in zero) and \
                all(it["in_file"] and it["sample"] for it in its)  # the order's own total is $0.00 (the read)
            if samples:  # checked against the latest products file (round 2, note 10)
                zc += [pg.code_(it["item"]) for it in its] + [
                    pg.code_((inputs or {}).get("zero_items", {}).get("file") or ""),
                    pg.fact("the products file marks each item a sample (its Sample column)", kind="item",
                            metric="code_behavior", source="live_table")]
                stt = ER.state("unsaved_zero_samples", n=len(zero), bits=zbits, erp=erp,
                               items=list(dict.fromkeys(it["item"] for it in its)))
                zero_checked = ["unsaved_items", "products_file"]
            else:
                if not zi:
                    line["unchecked"].append(pg.p("orders.zero_unchecked", n=len(zero)))
                stt = ER.state("unsaved_zero", n=len(zero), bits=zbits, erp=erp)
                zero_checked = ["unsaved_items", "products_file"] if zi else []
            rows.append(dict(row7(pg, "confirm", "row.catalog", {"opener": stt["say"], "matters": stt["matters"],
                                                                 "yes": stt["yes"],
                                                                 "short": P.text("rollup.zero", n=len(zero)),
                                                                 "many": P.text("rollup.zero", n=len(zero)),
                                                                 **_step_slots(stt["steps"])},
                                  zc, record=_on_record(pg, pg.known, None, "zero_orders"), details=zdet,
                                  conds="recovery", cond_days=[o["last_sent"] for o in zero]),
                             reply_src=_order_src(erp, [stt["entry"]], len(zero)), zero=True,
                             checked=zero_checked))
        if build:
            line["support"].append(_order_list(pg, build, P.text("orders.list.before", n=len(build), erp=erp, live=live_d),
                                               extra=[pg.day(live_d)]))
        if tests:
            line["support"].append(_order_list(pg, tests, P.text("orders.list.test", n=len(tests))))
    setup = (inputs or {}).get("setup")
    if rows and setup and not setup.get("order_export"):  # the check applies where orders go to an ERP (LOCKED 56(d)):
        # the iPads email every order themselves here, so what was sent but not saved is for support only
        for r in rows:
            first = r["text"].split("\n")[0]
            line["support"].append(pg.p("orders.unsaved_no_export", r["cites"], text=first))
        rows = []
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
    "error_emails": (
        ("eCat emails every error email recipient when an order fails its third try", "app/services/order_exporting.rb:50, 124-128"),
        ("the recipients are set in Admin Console → Company Settings → Administrative → Error email recipients",
         "app/views/organizations/_form.html.erb:107-111"),
    ),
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
    # round 2, rule 7a: what eCat's code says finds a product's picture (rules/picture_match.py)
    "pictures_unnamed": (
        ("the products file's picture column (ImageFileName) names the picture; a blank one names none, and nothing "
         "else gives one: there is no default by item code", "app/models/images.rb:46-53"),
        ("a picture is found by that name without case, each name asked for as .jpg",
         "app/models/product_image.rb:9-12; app/models/images.rb:190-194"),
        ("in the FTP pictures folder, which the picture import reads after the other files",
         "app/models/importer/org_importer.rb:1727-1752"),
    ),
    "pictures_named": (
        ("a picture file whose name matches the products file's picture name, ignoring capitals, each name asked for "
         "as .jpg", "app/models/product_image.rb:9-12; app/models/images.rb:190-194"),
        ("an uploaded picture keeps its own name and extension, so a .png is never the .jpg the products file asks for",
         "app/models/product_image.rb:66-72"),
        ("in the FTP pictures folder, which the picture import reads after the other files",
         "app/models/importer/org_importer.rb:1727-1752"),
    ),
    "pictures_left": (
        ("the pictures folder takes only .jpg, .png, .gif, .tif and .tiff", "app/models/importer/org_importer.rb:1439-1443"),
        ("a picture eCat can't process is renamed .failed and left in the folder",
         "app/models/importer/org_importer.rb:574, 1712, 1723"),
        ("a picture name with a slash or a bracket is refused for a product", "app/models/product.rb:73"),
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
    "pictures": ("step", "step"), "pictures_link": ("how", "step"),
    "pictures_unnamed": ("step", "how", "step"), "pictures_named": ("how", "how", "step"),
    "pictures_left": ("step", "how", "step"), "related": ("step",), "stories": ("step", "step"),
    "customer_email": ("step", "how"), "customer_state": ("step", "how"), "customer_name": ("step", "how"),
    "customer_code": ("step",), "file_again": ("how",), "error_emails": ("how", "step"),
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
        return dict(row7(pg, "attention", "row.no_answer", {"head": head, "erp": erp}, cites,
                         details=[_order_detail(pg, w)], conds="no_answer", record=record),
                    reply_src=_order_src(erp, [ER.BY_ID["timeout"]]))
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
        return dict(row7(pg, "attention", "row.no_customer_number",
                         {"head": head, "erp": erp, "customer": (w.get("bill_to_company_name") or "").strip(),
                          "ongoing": ongoing}, cites + ([pg.num(emails, "org", source="live_table",
                                                                 scope="recipients")] if emails else []),
                         details=details, conds="qbo_resend", record=_on_record(pg, known, used, "no_customer_number")),
                    reply_src=_order_src(erp, [ER.BY_ID["customer_number_required"]]))
    if "Warehouse custom field is required" in raw:
        again, again_cites, unchecked = _warehouse_setting(pg, (inputs or {}).get("order_fields"))
        if line is not None:
            line["unchecked"] += unchecked + [pg.p("orders.warehouse_again")]
        return dict(row7(pg, "attention", "row.warehouse", {"head": head, "erp": erp, "setting": again},
                         cites + [fm], again_cites=again_cites, details=details, conds="warehouse", record=record),
                    reply_src=_order_src(erp, [ER.BY_ID["co_warehouse_required"]]))
    k = _order_key(pg, w, erp)  # the reason and the fix are the catalog's (PLUMBING, cause 1); none: refused
    if k.get("detail"):  # what the ERP's message names that the reader doesn't act on (the busy reply's table)
        details.append(pg.p("orders.erp_detail", cites + [fm] + [pg.code_(v) for v in k["values"]], x=k["detail"]))
    ongoing = P.text("ongoing.no_customer", emails=0) if k["kind"] == "customer_not_in_erp" else ""
    key = "ship_to" if who == "ecat_code" else "resend"
    return dict(row7(pg, "attention", "row.stuck", {"head": head, "erp": erp, "ecat": who != "erp",
                                                    "reason": P.text("reason.reply", say=_lower1(_first_sentence(k["say"]).rstrip("."), erp)),
                                                    "again": "", "ongoing": ongoing, **_step_slots(k["steps"])},
                     cites + [fm] + [pg.code_(v) for v in k["values"]],
                     details=details, conds=key, record=record),
                reply_src=_order_src(erp, [k["entry"]]))


def _order_src(erp: str, entries: list[dict], n: int = 1) -> dict:
    """What an order row's answer draws (rule 3), from its catalog entries (rules/erp_replies.py, reply_for)."""
    return {"type": "orders", "erp": erp, "n": n, "replies": [ER.reply_for(e) for e in entries], "mixed": False}


def _never_left_ipad(pg, known, used, support, unchecked) -> None:
    """Orders still on an iPad: not a line (nothing on the page can count them); said once for support."""
    unchecked.append(pg.p("page.never_left"))
    for k in _match_known(known, "orders_never_reached", "note", used):
        support.append(_say_known(pg, k))


def _headline(pg, lines) -> list[dict]:
    """Two sentences about the whole client, never one order: what needs the reader (each in a few words, the rows' own
    reasons), then how much is up to date."""
    def words(kind):  # the files with a row of this kind, by name: the rows say why (the face budget, cause 4)
        return [ln["file"] for ln in lines if any(r["kind"] == kind for r in ln["rows"])]

    att, conf, fixing = words("attention"), words("confirm"), words("supercat")
    out = []
    if att and conf:
        out.append(pg.p("headline.both", part="headline", att=att, conf=conf))
    elif att:
        out.append(pg.p("headline.attention", part="headline", att=att))
    elif conf:
        out.append(pg.p("headline.confirm", part="headline", conf=conf))
    else:
        out.append(pg.p("headline.none", part="headline"))
    if fixing:
        out.append(pg.p("headline.fixing", part="headline", fixing=fixing))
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
    out = [" ".join(s["text"] for s in acc["headline"])]

    def show(ln):
        head = f"{DIRECTION[ln['direction']]}: {ln['file']} [{ln['status']}]"
        out.append(head + (": " + " ".join(s["text"] for s in ln["said"]) if ln["said"] else ""))
        for r in ln["rows"]:
            out.append(f"  {r['kind']}: {r['text']}")
            if r.get("on_record"):  # the run record keeps it; the client page doesn't (Kylor, 2026-11-19)
                out.append(f"    for support: {r['on_record']}")
            for o in r.get("reply") or []:  # the answer drawn under the row (rule 3)
                box = {"radio": "( )", "file": "( ) [attach]"}.get(o["kind"], "( ) [" + (o.get("value") or "") + "]")
                out.append(f"    answer: {box} {o['text']}")
            for s in r.get("details", []):
                t = s["text"]
                if (s.get("pattern") or "").startswith("rec.") and (s.get("items") or 0) > SHOW_RECORDS_TEXT:  # the
                    # page lists them all; the run record keeps the first ones and how many the page lists
                    t = ", ".join(t.split(", ")[:SHOW_RECORDS_TEXT]) + f" ... (the page lists all {s['items']})"
                out.append(f"    row details: {t}")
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


CSS = """.src{color:var(--mute);font-size:.92em;margin:.2em 0}.failed{color:var(--bad);font-size:.85em}:root{--bg:#fff;--fg:#1d1d1f;--mute:#6e6e73;--line:#e3e3e8;--ok:#1f7a3a;--warn:#a35a00;--bad:#b3261e;--card:#f7f7f9}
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
table.mini{margin:6px 0}table.mini td,table.mini th{font-size:13px;padding:4px 6px}table.mini td:first-child{width:auto}
.reply{margin:8px 0 4px;padding:6px 8px;background:var(--card);border-radius:6px}.reply input[type=text]{font:inherit}
details{margin:6px 0}summary{cursor:pointer;color:var(--mute);font-size:13px}details.all>summary{font-size:15px;color:var(--fg);font-weight:600}"""


def _h(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def _cls(status: str) -> str:
    return {"Up to date": "s-ok", "Set at setup": "s-mute", "Live": "s-ok", "Not set up": "s-mute", "Needs attention": "s-bad",
            "Confirm": "s-ask"}[status]


# Every Admin Console place on a row links to its page (Kylor's read of the 11-25a pages, note 9). The host and the
# routes are the server code's (supercat_server origin/master 46a510e38: config/initializers/global_constants.rb:35-37,
# production DOMAIN_NAME; config/routes.rb, scope '/:org_shortname'; the new admin layout's sidebar component and its
# navigation map, under app/components, for the labels). The org's shortname is filled in at the private render from the private key
# (import_account_names.json "_shortnames", from the FTP set's codes.json); a fixture page keeps the L-code.
ADMIN_HOST = "https://supercat.supercatsolutions.com"
ADMIN_LINKS = (  # longest first: the place as the row says it, and its route
    ("Admin Console → Company Settings → Administrative → Error email recipients",
     "/supercat/organizations/@@ORGID@@/edit#administrative_preferences"),
    ("Admin Console → Orders → Custom Fields → Warehouse", "/@@ORG@@/order_custom_fields"),
    ("Admin Console → Orders → Custom Fields", "/@@ORG@@/order_custom_fields"),
    ("Admin Console → Orders → Order Recovery", "/@@ORG@@/shared_order_draft_recoveries"),
    ("Admin Console → Orders → Orders", "/@@ORG@@/orders"),
    ("Admin Console → Customers → Customers", "/@@ORG@@/customers"),
    ("Admin Console → Admin Reports → Images Missing from Server", "/@@ORG@@/tools/missing_images"),
    ("Admin Console → Products → Options", "/@@ORG@@/option_groups"),
    # supercat_server origin/master: _navigation.html.erb (Tools → Import Data, one item per file type) and
    # tools_controller.rb data_import_file_types ('Product Stories', 'stories.csv'); routes.rb '/tools' (12-03)
    ("Admin Console → Tools → Import Data → Product Stories", "/@@ORG@@/tools?file_type=stories.csv"),
)
ADMIN_PLACE = re.compile(r"Admin Console(?: → [A-Z][A-Za-z]*(?: [A-Za-z]+)*)+")


def _links(escaped: str) -> str:
    """An escaped line with each Admin Console place made a link to its page."""
    out = escaped
    for place, route in ADMIN_LINKS:
        ep = html.escape(place)
        if ep in out:
            out = out.replace(ep, f"<a href='{ADMIN_HOST}{route}' target='_blank'>{ep}</a>")
    return out


def _n_records(r: dict) -> int:
    rec = r.get("records") or {}
    try:
        return int(rec.get("n") or len(rec.get("all") or []) or 0)
    except (TypeError, ValueError):
        return 0


def unlinked_places(page: str) -> list[str]:
    """Admin Console places the page names without a link (the gate of note 9)."""
    bare = re.sub(r"<a\b[^>]*>.*?</a>", " ", page, flags=re.S)
    return sorted(set(ADMIN_PLACE.findall(html.unescape(re.sub(r"<[^>]+>", " ", bare)))))


def _voice_html(r: dict) -> str:
    """A row the writer wrote (LOCKED 57; rules/client_voice.py): what's wrong in bold, how the file arrives, the
    steps, then one round button per action, each keeping its action key. Nothing is wired and nothing is sent."""
    e, v = (lambda t, quote=True: html.escape(re.sub(r"</?a>", "", t), quote=quote)), r["voice"]
    out = [f"<div><b>{_links(e(v['head']))}</b></div>", f"<div class='src'>{_links(e(v['source']))}</div>"]
    out.append("<ol>" + "".join(f"<li>{_links(e(x))}</li>" for x in v["steps"]) + "</ol>")
    name = "v" + hashlib.sha1(v["head"].encode("utf-8")).hexdigest()[:8]
    out.append(f"<div class='reply'><b>{e(P.text('reply.head'))}</b>")
    for o in v["choices"]:
        box = {"file": " <input type='file' disabled>",
               "value": f" <input type='text' disabled size='28' value='{e(o.get('value') or '', quote=True)}'>"}
        out.append(f"<div><label><input type='radio' name='{name}' disabled data-action='{e(o['key'], quote=True)}'> "
                   f"{_links(e(o['text']))}{box.get(o['kind'], '')}</label></div>")
    out.append("</div>")
    if v.get("failed"):
        out.append("<div class='failed'>Writer check failed: " + e("; ".join(v["failed"])).replace("→", "&gt;") + "</div>")
    return "".join(out)


def voice_details(r: dict) -> list[str]:
    """Details under a written row: the build's own details (records, files, lines), then today's exact steps, for
    the technical admin (LOCKED 57(e): exact file, column and folder in Details)."""
    import client_voice as CV  # one source for what Details holds: the cold reader is shown the same (2026-12-01)
    return CV.details_of(r)


def _row7_html(r: dict) -> str:
    """A v0.7 row as a wireframe: the issue in bold, numbered steps as a list, and a Confirm row's reply choices drawn
    as two boxes and a notes box. Every control is disabled and sits in no form: nothing is wired and nothing is sent."""
    e = html.escape
    if r.get("voice"):
        return _voice_html(r)
    lines = r["text"].split("\n")
    shown = set(r["face"]) if "face" in r else set(range(len(lines)))
    folded = [x for i, x in enumerate(lines) if i not in shown]
    out = _lines_html([x for i, x in enumerate(lines) if i in shown], first_bold=True)
    answer = _reply_html(r)
    if folded:  # the why and the steps fold; the answer stays open under them (Kylor, 2026-11-24: answer without
        # opening anything)
        out.append(f"<details><summary>{e(W('fold'))}</summary>" + "".join(_lines_html(folded)) + "</details>")
    out.append(answer)
    return "".join(out)


def _reply_html(r: dict) -> str:
    """The row's answer as a drawing (rule 3): every control disabled, in no form, with no button: nothing is sent."""
    e = html.escape
    if not r.get("reply"):
        return ""
    name = "a" + hashlib.sha1(r["text"].encode("utf-8")).hexdigest()[:8]
    out = [f"<div class='reply'><b>{e(P.text('reply.head'))}</b>"]
    for o in r["reply"]:
        if o["kind"] == "radio":
            out.append(f"<div><label><input type='radio' name='{name}' disabled> {_links(e(o['text']))}</label></div>")
        elif o["kind"] == "file":  # send SuperCat a file (round 2, note 3): an attach box inside its own round button
            out.append(f"<div><label><input type='radio' name='{name}' disabled> {_links(e(o['text']))} "
                       f"<input type='file' disabled></label></div>")
        else:
            out.append(f"<div><label><input type='radio' name='{name}' disabled> {_links(e(o['text']))} "
                       f"<input type='text' disabled size='28' value='{e(o.get('value') or '', quote=True)}'>"
                       f"</label></div>")
    return "".join(out) + "</div>"


def _lines_html(lines: list[str], first_bold: bool = False) -> list[str]:
    e = html.escape
    out, in_list, table = [], False, []
    for i, ln in enumerate(lines + [""]):
        if ln.startswith("| "):  # the backlog's small table (rule 6): its head row, then one row per reason
            table.append([c.strip() for c in ln[2:].split(" | ")])
            continue
        if table:
            out.append("<table class='mini'>" + "".join(
                "<tr>" + "".join(f"<{'th' if j == 0 else 'td'}>{e(c)}</{'th' if j == 0 else 'td'}>" for c in row_)
                + "</tr>" for j, row_ in enumerate(table)) + "</table>")
            table = []
        if i == len(lines):
            break
        step = re.match(r"^\d+\. ", ln)
        if step and not in_list:
            out.append("<ol>")
            in_list = True
        if not step and in_list:
            out.append("</ol>")
            in_list = False
        if step:
            out.append(f"<li>{_links(e(ln[step.end():]))}</li>")
        elif ln.startswith("[ ] "):
            out.append(f"<div><label><input type='checkbox' disabled> {e(ln[4:])}</label></div>")
        else:
            out.append(f"<div>{'<b>' + _links(e(ln)) + '</b>' if i == 0 and first_bold else _links(e(ln))}</div>")
    if in_list:
        out.append("</ol>")
    return out


def _row_line_part(r: dict, line: str) -> str:
    """Which pattern line of a row a line of its text came from (for the face budget's report)."""
    pid = r.get("pattern") or "row"
    for prefix, part in (("Why it matters:", "part.why"), ("What to do:", "head.steps"), ("[ ] Yes", "part.yes"),
                         ("[ ] No", "box.no"), ("This only works if", "part.conds"),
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
    def words(x: str) -> int:  # a word has a letter or a digit: a table's "|" is a cell edge, not a word
        return sum(1 for w in x.split() if re.search(r"\w", w))

    parts: list[tuple[str, int]] = [(s.get("pattern") or "headline", words(s["text"])) for s in acc["headline"]]
    for ln in _lead(acc):
        parts += [(s.get("pattern") or "said", words(s["text"])) for s in ln["said"]]
        for r in ln["rows"]:
            parts += [(f"{ln['file']} | {_row_line_part(r, x)}", words(x)) for x in face_lines(r)]
    parts += [(s.get("pattern") or "more", words(s["text"])) for ln in acc["lines"] for s in more_on_file(ln)]
    return sum(n for _p, n in parts), sorted(parts, key=lambda x: -x[1])


def face_lines(r: dict) -> list[str]:
    """The lines of a row the page shows unfolded (row7's "face"); a row without the mark shows every line."""
    lines = r["text"].split("\n")
    return [x for i, x in enumerate(lines) if "face" not in r or i in r["face"]]


def more_on_file(ln: dict) -> list[dict]:
    """The "More on this file" lines the client page shows: only lines the client acts on (P.MORE_ON_FILE_ACTS), at most
    P.MORE_ON_FILE of them. Every other line detail is in the support file (Kylor, 2026-11-18)."""
    return [s for s in ln["details"] if (s.get("pattern") or "") in P.MORE_ON_FILE_ACTS][:P.MORE_ON_FILE]


PSEUDONYM = re.compile(r"\b[Ee]xporter X\d+\b|\bX[1-9]\b|\bEXPORTER\b|\b(?:ITEM|NAME|CODE)-\d{4}\b")


def real_names(text: str, names: dict) -> str:
    """The private render: each exporter pseudonym ("Exporter X3", "X3") back to the real export type, from the
    private key (import_account_names.json, "_export_types"). Nothing real is in the repo (PLUMBING, cause 3)."""
    short = names.get("_shortnames") or {}
    text = re.sub(r"@@ORG:(L\d+)@@", lambda m: short.get(m.group(1), m.group(1)), text)  # the org's shortname (links)
    key = names.get("_export_types") or {}

    def sub(m):
        x = re.search(r"X\d+", m.group(0)).group(0)
        return key.get(x, m.group(0))
    return re.sub(r"\b[Ee]xporter X\d+\b|\bX[1-9]\b", sub, text)


def page_gate(page: str, private: bool) -> list[str]:
    """What fails a client page: any of Kylor's flagged phrases (patterns.BANNED) and, on a private page, any pseudonym
    token left (an exporter's X-code, EXPORTER, or a scrub token). Read on the page's text, tags taken out."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    hits = [f"says {b!r}" for b in P.banned_hits(text)]
    if re.search(r"<details>(?:<summary>[^<]*</summary>)?\s*</details>", page):
        hits.append("an empty toggle")
    if re.search(r"\bNotes\b", text) or "<textarea" in page:
        hits.append("a Notes box")
    # the answers are drawings (rule 3): no form, no button, and every control disabled
    if re.search(r"<form\b|<button\b|type='submit'|type=\"submit\"", page):
        hits.append("a form or a button that could send")
    if any("disabled" not in m for m in re.findall(r"<input\b[^>]*>", page)):
        hits.append("a control that isn't disabled")
    if private:
        hits += [f"pseudonym {m!r}" for m in sorted(set(PSEUDONYM.findall(text)))]
        if "@@ORG" in page:
            hits.append("a link whose org isn't filled in")
    hits += [f"an Admin Console place with no link: {x!r}" for x in unlinked_places(page)]  # round 2, note 9
    if "type='checkbox'" in page or 'type="checkbox"' in page:  # round 2: round buttons only, never mixed
        hits.append("a checkbox on the page: answers are round buttons only")
    return hits


# The row gates of PLUMBING E (the orchestrator's read of Builder D's pages, A to E), on the rows as the client page
# shows them. Each has a seeded wrong case in rules/test_page_gates.py.
HEDGE = re.compile(r"\b(?:may(?! \d)|might|probably|likely|unless)\b", re.I)  # "May 21" is a month
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")
NOUNS = {"order": "orders", "quote": "quotes", "line": "lines", "customer": "customers", "product": "products",
         "file": "files", "picture": "pictures", "item": "items", "value": "values", "night": "nights", "day": "days",
         "invoice": "invoices", "group": "groups", "code": "codes", "reason": "reasons", "person": "people",
         "update": "updates", "load": "loads", "time": "times", "rep": "reps", "option": "options"}
COUNTED = re.compile(r"(?<![\d.,$])\b(\d[\d,]*) (?:more )?([a-z]+)\b")
SAME = re.compile(r"The same for (\d[\d,]*) more lines?(?:, for (\d[\d,]*) [a-z]+)?(?:: (.*?))?\.$")
FILE_NAMED = re.compile(r"\b(?:the|your)((?: (?!the\b|your\b)[A-Za-z]+){1,4}) file\b")
NOT_FILES = {"pictures", "option pictures", "picture sync"}  # folders and downloads, never a file (FOLDERS)


def _why(r: dict) -> str:
    return next((x for x in r["text"].split("\n") if x.startswith("Why it matters:")), "")


def count_hits(text: str) -> list[str]:
    """Every "N <noun>" agrees in number (1 order, 2 orders; never "all 2"), and a "same for N more lines" names as
    many lines as it counts."""
    out = []
    for m in COUNTED.finditer(text):
        n, noun = int(m.group(1).replace(",", "")), m.group(2)
        plural = {v: k for k, v in NOUNS.items()}
        if n == 1 and noun in plural:
            out.append(f"'{m.group(0)}': one takes the singular")
        if n != 1 and noun in NOUNS:
            out.append(f"'{m.group(0)}': more than one takes the plural")
    if re.search(r"\ball [0-9]\b", text):
        out.append("'all <N>' with a small count")
    for m in SAME.finditer(text):
        n, rest = int((m.group(2) or m.group(1)).replace(",", "")), m.group(3) or ""
        if not rest:
            continue
        more = re.search(r" and ([\d,]+) more$", rest)
        names = re.split(r", | and ", re.sub(r" and [\d,]+ more$", "", rest))
        if len(names) + (int(more.group(1).replace(",", "")) if more else 0) != n:
            out.append(f"'{m.group(0)}': names and count disagree")
    return out


def row_gate(acc: dict) -> list[str]:
    """What fails a client's rows (PLUMBING E): a hedge on the face or the why (A quote of eCat's or the ERP's own
    words aside); a why that names nothing a rep or the office sees; a SuperCat row with a box or a step; a Confirm row
    whose yes isn't its own; a file a step names that isn't one this client sends (a folder is not a file); a count
    whose noun disagrees, or a "same for N more" whose names don't add up."""
    out = []
    allowed = {ln["file"].lower() for ln in acc["lines"]} | {MC.file_name(f).lower() for f in acc.get("feeds") or []}
    allowed -= NOT_FILES
    for ln in acc["lines"]:
        for r in ln["rows"]:
            tag = f"{acc['code']} {ln['file']}"
            why = _why(r)
            for x in face_lines(r) + [why]:
                if HEDGE.search(QUOTED.sub("", x)):
                    out.append(f"{tag}: hedges: {x[:90]!r}")
            if r.get("v07") and not why:
                out.append(f"{tag}: a row with no why")
            elif why and not re.search(r"\b(?:[Rr]eps?|iPads?|Sales Portal|office)\b", why):
                out.append(f"{tag}: the why names nothing a rep or the office sees: {why[:90]!r}")
            bad = row_checks.choice_in_options(r, None, {})
            if bad:
                out.append(f"{tag}: {bad}")
            for m in FILE_NAMED.finditer(r["text"]):
                name = re.sub(r"^(?:(?:same|whole|latest|next|last|first|nightly|daily|weekly|own) )+", "",
                              m.group(1).strip().lower())
                if name in ("", "same", "next", "last", "latest", "whole"):
                    continue
                if name not in allowed:
                    out.append(f"{tag}: names a file this client doesn't send: 'the {name} file'")
            out += [f"{tag}: {h}" for h in count_hits(r["text"])]
    for ln in acc["lines"]:
        for r in ln["rows"]:
            out += [f"{acc['code']} {ln['file']}: {h}" for h in reply_gate(ln, r)]
    for s in acc["headline"]:
        out += [f"{acc['code']} headline: {h}" for h in count_hits(s["text"])]
    for ln in acc["lines"]:
        for s in ln["said"]:
            out += [f"{acc['code']} {ln['file']}: {h}" for h in count_hits(s["text"])]
    return out


# The gates of Kylor's rules of 2026-11-20 (round 1: rules 1, 2, 3, 5, 6, 8 and 9), on a row as the page shows it. Each
# has a seeded wrong case in rules/test_page_gates.py.
LABELLED = re.compile(r'"[^"]{2,}" \((?!line\b|character\b)[^()\s]+\)')  # '"A product name" (ITEM-1)' on a face
MORE_N = re.compile(r"\band ([\d,]+) more\b")
TABLE_COUNT = re.compile(r"(\d[\d,]*) (?:orders?|quotes?)")
OPTION_GROUP_WHAT = "An option group is the list of choices a rep picks from on the iPad"
ADMIN_TERMS = re.compile(r"\bOptionSet ?\d+\b|\bscripts?\b", re.I)  # the orchestrator's read: admin terms, support only


def reply_gate(ln: dict, r: dict) -> list[str]:
    """What fails one row against rules 1, 2, 3, 5, 6, 8 and 9 (round 1) and 4, 7a and 7b with the orchestrator's read
    of the 11-20e pages (round 2): one answer list per row, no "right as it is" on a refused record, no admin terms."""
    out, face = [], "\n".join(face_lines(r))
    keys = [o["key"] for o in r.get("reply") or []]
    rec = r.get("records") or {}
    # rule 1: a list on the face names products by item code; descriptions only in the toggle
    if LABELLED.search(face):
        out.append(f"rule 1: a product named by its description on the face: {LABELLED.search(face).group(0)!r}")
    for code, name in (rec.get("names") or {}).items():
        if name and name in face:
            out.append(f"rule 1: the description of {code} is on the face")
    # rule 2: the fix follows how the file arrives, from the file's own history
    mode, cad = r.get("fix_mode"), ln.get("cadence")
    if mode in ("auto", "manual"):
        want = "auto" if cad and cad["kind"] == "scheduled" and ln.get("rhythm") not in ("by_hand", "manual") \
            else "manual"  # a file loaded by hand is manual however often it ran (file_origin, 2026-12-02)
        if mode != want:
            out.append(f"rule 2: the fix says the file is {mode}, its history says {cad and cad['kind']}")
        steps = "\n".join(_steps_of(r))
        if mode == "auto" and ("overwritten by the next file" not in steps or "value" in keys):
            out.append("rule 2: a scheduled file's fix isn't in the client's system (or draws a value box)")
        if mode == "manual" and "manual import" not in steps:
            out.append("rule 2: a manual file's fix doesn't say where and how")
    # rule 3: every row can be answered on the page
    if r["kind"] == "supercat":
        if keys:
            out.append("rule 3: a row SuperCat fixes draws an answer")
    else:
        if not keys:
            out.append("rule 3: a row with no answer drawn")
        if r["kind"] == "attention" and not any(k == "right" or k.startswith("check:") or k == "bulk:remove"
                                                for k in keys):
            out.append("rule 3: no answer stops the flag")
        if mode == "auto" and "self" not in keys:
            out.append("rule 3: no \"I'll fix it in my system\" on a scheduled file")
        if any(CHECK_STEP.match(x) for x in _steps_of(r)) and not any(k.startswith("check:") for k in keys):
            out.append("rule 3: a check step with no box")
        if rec.get("n", 0) > 1 and r["kind"] == "attention" and not any(k.startswith("bulk:") for k in keys) and \
                not any(o.get("all") for o in r.get("reply") or []):
            out.append("rule 3: a list with no answer for all of it")
        for o in r.get("reply") or []:
            if o["kind"] not in REPLY_KINDS:
                out.append(f"rule 3: an answer of an unknown kind {o['kind']!r}")
    # rule 5: every record the face counts is listed in the toggle
    m = MORE_N.search(face)
    recd = next((d for d in r.get("details") or [] if (d.get("pattern") or "").startswith("rec.")), None)
    if m and not recd:
        out.append("rule 5: the face counts more than it names, and the toggle doesn't list them")
    if recd and recd.get("pattern") == "rec.all" and recd.get("items") != rec.get("n"):
        out.append(f"rule 5: the toggle lists {recd.get('items')} of {rec.get('n')}")
    if recd and recd.get("pattern") == "rec.some" and not recd.get("short"):
        out.append("rule 5: a part list that doesn't say it is part")
    if recd and recd.get("pattern") == "rec.some" and re.search(r"Details lists (?:the|each|them|every)", face):
        # 2026-12-02 self-review: "Details lists the products" over a list of 11 of 156
        out.append(f"rule 5: the face says Details lists them all; it lists {recd.get('items')} of {rec.get('n')}")
    # round 2, note 7 (one reason per row; it replaces rule 6's table): a row of many orders is about one reason, says it
    # on its face, and its Details list has no reason headings; no table of reasons sharing one answer
    if r.get("pattern") == "row.rollup":
        if any(x.startswith("| ") for x in r["text"].split("\n")) or r.get("table"):
            out.append("one reason per row: a table of reasons on a row")
        if any(d.get("pattern") == "orders.reason_head" for d in r.get("details") or []):
            out.append("one reason per row: the row's list is split by reason")
        if not re.search(r" in [^:]+: \S", face.split("\n")[0]):
            out.append("one reason per row: the row doesn't say its reason on its face")
    # rule 8: a setting that solves the row is offered, cited by the server lines that read it
    src = r.get("reply_src") or {}
    if src.get("type") == "message":
        setting_ = MC.setting_for(MC.BY_ID[src["entry"]], src["groups"])
        if setting_ and "setting:" + setting_["setting"] not in keys:
            out.append(f"rule 8: {setting_['setting']} solves this row and isn't offered")
        if setting_ and not all(re.match(r"^app/[\w/]+\.rb:\d+(?:-\d+)?$", c) for c in setting_["code"]):
            out.append("rule 8: a setting offered without its server lines")
    # round 2, the orchestrator's read: one answer per row; a refused record is never "right as it is"; no admin terms
    texts = [r["text"]] + [o["text"] for o in r.get("reply") or []]
    if re.search(r"(?m)^\[ \] ", r["text"]) or any("No, fix it" in t for t in texts):
        out.append("one answer: a second answer group (a box or \"No, fix it\") drawn beside the answer list")
    if src.get("type") == "message" and MC.BY_ID[src["entry"]]["effect"] in MC.LOST_EFFECTS and \
            any(o["text"] == P.text("reply.right_default") for o in r.get("reply") or []):
        out.append("one answer: a record eCat refused offered as \"right as it is\"")
    if ADMIN_TERMS.search("\n".join(texts)):
        out.append(f"no admin terms: {ADMIN_TERMS.search(chr(10).join(texts)).group(0)!r} on the client's page")
    # rule 4: a row whose file holds the failing value shows it, quoted, on its face; a filled-in box is only the
    # mechanical fix of that value
    val = r.get("value") or {}
    if val.get("found") and not any(val.get("shown") and val["shown"] in x for x in face_lines(r)):
        out.append("rule 4: the failing value was read but isn't on the row's face")
    box = next((o for o in r.get("reply") or [] if o["key"] == "value"), None)
    if box and box.get("value"):
        want = FF.suggest_email(val["bad"]) if val.get("email") else \
            FF.shorten(val["full"], int(val["max"])) if val.get("full") is not None and val.get("max") else None
        if box["value"] != want or (val.get("max") and len(box["value"]) > int(val["max"])):
            out.append(f"rule 4: the box is filled with {box['value']!r}, not the mechanical fix {want!r}")
    # rule 7a: a row whose products file names no picture never tells the client to name pictures the way the
    # products file names them; a rename proposal fills its box
    pic = r.get("pictures")
    pic_unnamed = (pic or {}).get("unnamed") or r.get("names_none")
    if pic_unnamed and any("the way the products file names it" in t for t in texts):
        out.append("rule 7a: the products file names no picture, and the fix says to name them the way it does")
    # the orchestrator's read of 11-20f: a client whose products file names pictures by web link is asked for a link,
    # never an FTP upload; a picture to upload again is named as it should be, never by its .failed copy; the
    # client's system is named by its name, not the clause after it ("your catalog API, with ..." )
    if r.get("pattern") == "row.pic_unnamed" and (r.get("reply_src") or {}).get("link") and \
            any("FTP pictures folder" in t for t in texts):
        out.append("rule 7a: the products file names pictures by web link, and the row says to upload to the FTP folder")
    if str(r.get("pattern", "")).startswith("row.pic") and (r.get("reply_src") or {}).get("link") and \
            any("FTP" in str(x) for x in [*((r.get("records") or {}).get("values") or {}).values(),
                                           *(d.get("text") or "" for d in r.get("details") or [])]):
        out.append("rule 7a: the products file names pictures by web link, and Details speak of the FTP folder")
    if any(re.search(r"(?i)upload \S+\.failed\b", t) for t in texts):
        out.append("rule 7a: a step tells the client to upload a .failed file")
    if any(re.search(r"\b(?:in|In) (?:your|my) [^:.\n]*, with\b", t) for t in texts):
        out.append("rule 2: the client's system is named with a trailing clause, not by its name")
    if pic and any(str(x).startswith("rename ") for x in pic.get("proposals") or []) and \
            not any(o["kind"] == "value" and o.get("value") and o["key"] == "rename"
                                                for o in r.get("reply") or []) and not pic.get("unnamed"):
        out.append("rule 7a: renames proposed, and the box isn't filled with the names")
    # rule 7b: versions of one base item among the row's products are said on its face
    if pic and pic.get("families") and not re.search(r"\bversions? of\b", r["text"]):
        out.append("rule 7b: versions of one base item found, and the row doesn't say so")
    out += round2_gate(ln, r)
    # rule 9: an option group row says what one is, what a missing option means on the iPad, and draws a codes box
    if str(r.get("entry") or "").startswith("option_group") and r["kind"] != "supercat":
        why = _why(r)
        if OPTION_GROUP_WHAT not in why or "iPad" not in why:
            out.append("rule 9: an option group row that doesn't say what one is on the iPad")
        if not any(k.startswith("codes:") for k in keys):
            out.append("rule 9: an option group row with no box for the codes")
    return out


# Round 2 (Kylor's read of the 11-25a pages, 2026-11-25): each note is a gate here, with a seeded wrong case in
# rules/test_page_gates.py. Every rule is general: it reads the row, never a client.
ACTOR = ("SuperCat ", "Your team ", "No change")
FIRST_PERSON = re.compile(r"\b(?:I|I'll|I'm|I've|me|my|myself|mine)\b")
CLIENT_HOLDS = ("send_pictures", "send_pictures_name", "send_pictures_auto", "send_stories", "send_codes", "send_values")
TERMS = (  # an eCat word a client may not know, and the sentence that says it in plain words on the same row
    (re.compile(r"\bstor(?:y|ies)\b", re.I), "A story is"),
    (re.compile(r"\boption groups?\b", re.I), OPTION_GROUP_WHAT),
    (re.compile(r"\boption codes?\b", re.I), "An option code is"),
)
REQUIRED_CHECKED = {  # what a row must have read before it shows (note 10): each a live source
    "row.pic_unnamed": {"products_file", "ecat_pictures", "ftp_pictures"},
    "row.pic_named": {"products_file", "ecat_pictures", "ftp_pictures"},
    "row.pic_left": {"products_file", "ecat_pictures", "ftp_pictures"},
    "row.quotes_waiting": {"setup_skip_nonconfirmed", "orders_waiting"},
    "zero_orders": {"unsaved_items", "products_file"},
}
BUILT_UPLOAD = re.compile(r"\bupload(?:s)? (?:the|it|the [a-z ]+ file) again\b|\bcorrect(?:s)? (?:it in )?the [a-z ]+ file "
                          r"and upload", re.I)
SUPERCAT_EDITS = ("reply.value", "reply.sheet_value", "reply.bulk_value", "reply.send_values", "reply.name_pictures_sheet",
                  "reply.send_pictures_name")


def round2_gate(ln: dict, r: dict) -> list[str]:
    """What fails a row against Kylor's notes of 2026-11-25 (round 2)."""
    out, reply = [], r.get("reply") or []
    texts = [r["text"]] + [o["text"] for o in reply]
    # note 1: every choice says who acts first, and never "I", "me" or "my"
    for o in reply:
        if not o["text"].startswith(ACTOR):
            out.append(f"who acts: a choice that doesn't start with SuperCat, your team or no change: {o['text'][:60]!r}")
        if FIRST_PERSON.search(o["text"]):
            out.append(f"who acts: first person in a choice: {FIRST_PERSON.search(o['text']).group(0)!r}")
        if re.search(r"\bfor me\b", o["text"], re.I):
            out.append("who acts: \"for me\" in a choice")
    # note 4 of his go: one kind of control per answer: round buttons only (a box or attach box inside its own button)
    kinds = {o["kind"] for o in reply}
    if kinds - {"radio", "value", "file"}:
        out.append(f"one kind of control: {sorted(kinds - {'radio', 'value', 'file'})} beside round buttons")
    # notes 2 and 14: no "SuperCat is fixing"; every row carries its fix (numbered steps) and an action to pick
    if r["kind"] not in ("attention", "confirm"):
        out.append(f"every row carries its fix: a {r['kind']!r} row")
    if r.get("v07") and not _steps_of(r):
        out.append("every row carries its fix: a row with no fix step")
    if r.get("v07") and not any(o["key"] not in ("right",) and not o["key"].startswith("check:") for o in reply):
        out.append("every row carries its fix: no choice does the fix")
    # note 3 of his go: SuperCat never promises a date
    if any(re.search(r"\b(?:by|within|before) (?:\w+day|tomorrow|next week|\d+ (?:days?|hours?))\b", t) for t in texts):
        out.append("no promise: a date or a deadline on a row")
    # note 2 (and round 1's deferred P3): fixes follow where the file comes from
    origin = file_origin(ln) if ln.get("cadence") else None
    src = r.get("reply_src") or {}
    org_ = src.get("origin") or origin
    if org_ == "built" and any(BUILT_UPLOAD.search(t) for t in [*_steps_of(r), *[o["text"] for o in reply]]):
        out.append("built file: a fix tells the client to correct or upload a file SuperCat builds")
    if org_ == "system" and any(o.get("pid") in SUPERCAT_EDITS for o in reply):
        out.append("system file: SuperCat offers a change the next file overwrites")
    # note 3: data the client holds is offered as a file to send
    holds = r.get("pattern") == "row.no_story" or (src.get("type") == "pictures" and (src.get("groups") or {})
                                                   .get("nowhere") and not src.get("link")) or \
        (src.get("type") == "message" and str(src.get("entry") or "").startswith("option_group") and
         src.get("mode") in ("manual", "built"))
    if holds and not any(o["kind"] == "file" for o in reply):
        out.append("send a file: the fix is data the client holds and no choice sends it as a file")
    # note 4 (pictures): a choice only for a group that has products; no placeholder, no versions sentence
    g = src.get("groups") or {}
    for key, group in (("rename", "rename"), ("name", "inecat"), ("self", "nowhere"), ("send", "nowhere")):
        if src.get("type") == "pictures" and src.get("what") != "left" and any(o["key"] == key for o in reply) \
                and not g.get(group):
            out.append(f"pictures: a {key!r} choice for an empty group ({group})")
    if any(re.search(r"(?i)\bplaceholder\b", t) for t in texts):
        out.append("pictures: a placeholder choice")
    if re.search(r"\bversions? of\b", r["text"]):
        out.append("pictures: the versions-of-items sentence")
    # note 10: a row shows only after it read the live sources it rests on
    need = REQUIRED_CHECKED.get(r.get("pattern")) or (REQUIRED_CHECKED["zero_orders"] if r.get("zero") else None)
    if need and not need <= set(r.get("checked") or []):
        out.append(f"checked: the row didn't read {sorted(need - set(r.get('checked') or []))}")
    # note 8 (quotes): flagged only where the org sends them, and the setting is offered
    if r.get("pattern") == "row.quotes_waiting":
        if "Skip Non-Confirmed Orders is off" not in r["text"]:
            out.append("quotes: the row doesn't say the setting sends quotes")
        if not any(o["key"] == "setting:skip_nonconfirmed_orders" for o in reply):
            out.append("quotes: turning on Skip Non-Confirmed Orders isn't offered")
    # notes 11 and 18: an eCat word on a row is said in plain words on the same row
    for rx, said in TERMS:
        if any(rx.search(t) for t in texts) and said not in r["text"]:
            out.append(f"plain words: {rx.pattern!r} on a row that doesn't say what it is")
    return out


# The client's own page speaks to them (the red team of the 11-24b pages, P7: "the client" on their own page): the
# record's and the conditions' third person, said to the reader. The support page keeps them as they are.
CLIENT_WORDS = [(r"\bthe client's\b", "your"), (r"\bThe client's\b", "Your"), (r"\bfor this client\b", "for your account"),
                (r"\b(?:told|with|to) the client\b", lambda m: m.group(0).rsplit(" ", 2)[0] + " your team"),
                (r"\bthe client\b", "your team"), (r"\bThe client\b", "Your team")]


def client_words(page: str) -> str:
    """The client page's text, the client named as "your" (tags and attributes untouched)."""
    def fix(m):
        t = m.group(0)
        for rx, to in CLIENT_WORDS:
            t = re.sub(rx, to, t)
        return t
    return re.sub(r">[^<]+<", fix, page)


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
                det = voice_details(r) if r.get("voice") else [s["text"] for s in r.get("details") or []]
                if det:
                    cell += ("<details><summary>Details</summary>" +
                             "".join(f"<p class='small'>{_links(e(t))}</p>" for t in det) + "</details>")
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
        start = len(parts)
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']})</h2>")
        # round 1's deferred P10: the page says the day its reads end, never the day it was built
        parts.append(f"<p class='small'>{e(P.text('page.as_of', day=acc['as_of']))}</p>")
        parts.append("<div class='head'>" + e(" ".join(s["text"] for s in acc["headline"])) + "</div>")
        lead = _lead(acc)
        rest = [ln for ln in acc["lines"] if not ln["rows"]]
        if lead:
            parts.append(f"<h3>{e(W('lead'))}</h3>" + table(lead, True))
        parts.append(f"<details class='all'><summary>{e(rest_heading(acc['lines']))}</summary>"
                     + table(rest, False) + "</details>")
        parts.append(f"<p class='small'>{e(acc['footer'])}</p>")
        parts[start:] = [x.replace("@@ORG@@", f"@@ORG:{acc['code']}@@").replace("@@ORGID@@", str(ORGS.get(acc["code"], acc["code"])))
                         for x in parts[start:]]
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
    "L1": ("The order with no customer number: \"eCat emails the person on Admin Console → Company Settings → Administrative → "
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
    unmatched = sorted({(u["client"], u["file"], u["shape"]) for acc in accounts for u in acc.get("unmatched") or []})
    if unmatched:  # LOCKED 56(a): a message no catalog entry matches is listed for Kylor, never rendered
        parts.append("<h2>Messages and replies no catalog entry matches, for Kylor</h2><ul>" + "".join(
            f"<li class='small'>{e(c)}, {e(f)}: {e(sh)}</li>" for c, f, sh in unmatched) + "</ul>")
    refused = [r for acc in accounts for r in acc.get("refused") or []]
    if refused:  # a row a gate refused: not rendered, listed by name (PLUMBING B)
        parts.append("<h2>Rows the gates refused, not shown on the client page</h2><ul>" + "".join(
            f"<li class='small'>{e(r['client'])}, {e(r['file'])}, {e(r['check'])}: {e(r['reason'])}</li>"
            for r in refused) + "</ul>")
    for acc in accounts:
        start = len(parts)
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']})</h2>")
        # round 1's deferred P10: the page says the day its reads end, never the day it was built
        parts.append(f"<p class='small'>{e(P.text('page.as_of', day=acc['as_of']))}</p>")
        parts.append("<div class='head'>" + e(" ".join(s["text"] for s in acc["headline"])) + "</div>")
        lead = _lead(acc)
        rest = [ln for ln in acc["lines"] if not ln["rows"]]
        if lead:
            parts.append(f"<h3>{e(W('lead'))}</h3>" + table(lead, True))
        parts.append(f"<details class='all'><summary>{e(rest_heading(acc['lines']))}</summary>"
                     + table(rest, False) + "</details>")
        parts.append(f"<p class='small'>{e(acc['footer'])}</p>")
        parts[start:] = [x.replace("@@ORG@@", f"@@ORG:{acc['code']}@@").replace("@@ORGID@@", str(ORGS.get(acc["code"], acc["code"])))
                         for x in parts[start:]]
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
    "L1": ("The order with no customer number: \"eCat emails the person on Admin Console → Company Settings → Administrative → "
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
        start = len(parts)
        who = names.get(acc["code"], acc["code"])
        parts.append(f"<h2>{e(who)} ({acc['code']})</h2>")
        v = acc.get("verified")
        parts.append("<p class='sub'>" + (e(f"Verified by {v['by']} on {v['on']} ({v['record']}).") if v else
                                          "Not yet verified.") + "</p>")
        if True:  # every page has its still-open list (no drafts since v0.8)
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
    text = page_text(acc)
    if fx.get("private_names"):  # the private render's names key, pseudonymised in the case (PLUMBING, cause 3)
        text = real_names(text, fx["private_names"])
    return Result("IA", VERSION, ALERT if look else NOTHING, len(acc["lines"]), len(acc["lines"]), text,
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
    parser.add_argument("--live", help="the build-time live reads folder (rules/import_account_reads.py --batch live; "
                        "LOCKED 56(b)); with it every page is judged on its latest files at --as-of")
    parser.add_argument("--ftp", help="the saved FTP set (raw/ftp_<day>/: <shortname>/data/, listings/, codes.json): the "
                        "failing value of each row and the pictures folder (round 2, rules 4 and 7a)")
    parser.add_argument("--pictures", help="the picture record reads (raw/live_<day>/pictures/: picture_candidates*, "
                        "import_account_reads.py): pictures eCat already took (rule 7a)")
    parser.add_argument("--more", help="a later folder of live reads beside --live (round 2: unsaved_items, the items "
                        "on $0 orders); a read there is used where --live has none")
    parser.add_argument("--voice", action="store_true", help="a model writes each row's face from its facts, a cold "
                        "reader and the six measures gate it (LOCKED 57; rules/client_voice.py)")
    parser.add_argument("--voice-keep", help="earlier --voice run folders, comma-separated, newest first: rows that passed there and are "
                        "unchanged keep their written face (a rerun pays only for the rest)")
    parser.add_argument("--voice-offline", action="store_true", help="--voice from the cache only; no model call")
    a = parser.parse_args(argv)
    day = a.day or a.as_of
    raw = Path(a.raw).expanduser() if a.raw else PRIVATE / f"live_{a.as_of}" / "rerun"
    out = Path(a.out).expanduser() if a.out else RUNS / f"import_account_{a.as_of}"
    accounts = []
    for code in a.codes.split(","):
        if a.from_fixtures:
            inputs = json.loads((FIXTURES / f"{code}.json").read_text(encoding="utf-8"))
        elif a.live:  # the saved reads as history, the live reads as today (LOCKED 56(b)); one build day for all
            saved = PRIVATE / f"live_{EIGHT_AS_OF}" / EIGHT_DIR if code in DRAFTS else PRIVATE / "live_2026-11-11" / "rerun"
            inputs = collect(Path(a.raw).expanduser() if a.raw else saved, code, a.as_of, Path(a.live).expanduser(),
                             Path(a.ftp).expanduser() if a.ftp else None,
                             Path(a.pictures).expanduser() if a.pictures else None,
                             Path(a.more).expanduser() if a.more else None)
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
        for r in acc.get("refused") or []:  # never silently dropped: every refused row by name
            print(f"  REFUSED {r['client']} | {r['file']} | {r['check']} | {r['reason']}")
        for u in sorted({(u["file"], u["shape"]) for u in acc.get("unmatched") or []}):
            print(f"  UNMATCHED {code} | {u[0]} | {u[1]}")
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
        voice_failed = []
        if a.voice or a.voice_offline:
            import client_voice as CV
            CV.SYSTEMS_EXAMPLE = names.get("_voice_systems") or CV.SYSTEMS_EXAMPLE
            CV.SYSTEMS += [v for v in (names.get("_export_types") or {}).values() if v not in CV.SYSTEMS]
            model = CV.Model(log=out / "voice_log.jsonl", offline=a.voice_offline)
            keep = CV.kept_from(Path(a.voice_keep).expanduser()) if a.voice_keep else None
            # the reader's gate first: it must pass every gold row, or no page is written (2026-12-01)
            try:
                if a.voice_offline:  # LOCKED 58 (2026-12-03): the gold/marks gate gates nothing; it runs only on a paid run
                    raise RuntimeError("")
                calib = CV.calibrate(model)
                calib += ["Kylor's marks: " + b for b in CV.calibrate_marks(model, lambda t: real_names(t, names))]
            except RuntimeError as ex:  # offline with no cached calibration, or over budget
                calib = [str(ex)] if str(ex) else []
            print(f"cold reader on the gold rows: {len(calib)} failing; {model.spent:,} tokens so far")
            voice_failed += ["gold calibration: " + b for b in calib]
            for acc in ([] if calib or a.voice_offline else accounts):  # offline: rows keep earlier words, then
                # refresh_fixed.py words every fixed row from code (LOCKED 58)
                try:
                    voice_failed += CV.voice_page(acc, model, fix_names=lambda t: real_names(t, names),
                                                  banned=P.banned_hits, keep=keep)
                except CV.OverBudget as ex:
                    voice_failed.append(str(ex))
                    break
                print(f"{acc['code']}: voice done; {model.spent:,} tokens so far, {model.calls} calls, {model.cached} cached")
            if a.voice_keep:  # rows the run didn't reach keep their latest written face (marked unreached)
                earlier = CV.kept_from(a.voice_keep, failed_too=True)
                for acc in accounts:
                    n = CV.fill_unreached(acc, earlier)
                    if n:
                        voice_failed.append(f"{acc['code']}: {n} rows not reached this run; earlier words kept")
            for acc in accounts:
                (out / f"{acc['code']}.json").write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
        page = page_html(accounts, names, "Import accounts",
                         f"Private: one page per client, only what each client's admin reads and acts on. Built by "
                         f"rules/import_account.py v{VERSION}. Everything for support is in import_account_{day}_support.html "
                         "beside this page.")
        sup = support_html(accounts, names, "Import accounts: for support")
        private = not a.from_fixtures
        if private:  # real export types back in place of the pseudonyms (PLUMBING, cause 3)
            page, sup = real_names(page, names), real_names(sup, names)
        page = client_words(page)
        (out / f"import_account_{day}.html").write_text(page, encoding="utf-8")
        (out / f"import_account_{day}_support.html").write_text(sup, encoding="utf-8")
        failed = []
        for acc in accounts:  # the build's gates on what it wrote: length, Kylor's words, no pseudonym on a private page
            failed += face_over(acc)
            one = page_html([acc], names, "x", "")
            failed += [f"{acc['code']}: {h}" for h in page_gate(real_names(one, names) if private else one, private)]
            failed += row_gate(acc)
        failed += ["VOICE " + f for f in voice_failed]
        for f in failed:
            print("GATE FAILED " + f)
        if failed:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
