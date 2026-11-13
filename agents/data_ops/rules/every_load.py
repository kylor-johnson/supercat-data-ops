"""EL1 · Every load, every file type (main track step 4; plan/tasks/EVERY_LOAD.md; plan/LOCKED.md items 31, 35 to 38).

One run-record line per load of every file type the importer writes: what landed, refused rows, a file refused whole,
and whether the type replaces, adds or updates (FILE_TYPES, from server code at 9a42cee9c; IMPORT_BEHAVIOR.md). Each
line is judged against the client's data map in the context record (context/L*.json, section data_in): who moves that
file, when, and what a load of it does at this org. A file type with no check of its own says so on its line, and is on
the missing list (MISSING).

Findings (support only; never a client card here):
- the null or empty file (LOCKED 35, class L): a load refused whole whose header was the word 'null' ("Field name null
  is unknown", the log's words) or whose file the cleaner found empty ("Error running cleancsv: ... EOF"). It is a
  finding even when a good file followed: nothing loaded from it, and it came from the sender's side;
- options without option groups: an Options load with no Option Groups load in the same import event. Loading options
  sets every option group's option list to null (services/importer/option_importer.rb:48-51), so until an option
  groups file loads, the groups list no options;
- (v0.2 and before) sales data rows dropped with no line. v0.3 (main track step 5, plan/LOCKED.md item 39): the
  load's line still says how many rows were turned away and that the log names 50 (sales_data_importer.rb:10,
  125-127, 193-220), but it is no longer a finding here: rules/confirm_once.py (CO1) sorts the turned-away rows, asks
  the confirm-once question, and watches what loaded.

The SQL is the shared ledger read (rules/load_ledger.py); this module adds no read.
"""

from __future__ import annotations

import re

import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, day, parse_ts, shape

RULE_ID = "EL1"
VERSION = "0.5"
QUESTION = "Did every file I sent load, and what did each one do?"
LIVE_SQL = load_ledger.LEDGER_SQL  # load_ledger.sql(org_id, now-30d, now, with_text=True)
LIVE_SQL_WINDOW_DAYS = 30

# Families (server code at 9a42cee9c): how a whole-file refusal and an empty file behave.
#   ARI: services/importer/active_record_importer.rb:46-77, 196-198: deletes the org's rows at the header; a row error
#        skips the row; no data row is fatal ("No import rows found"); a fatal rolls back.
#   GI:  models/importer/generic_importer.rb:3-23, 93-101: a missing required header is fatal before anything is
#        deleted; the prelude deletes; no empty-file check, so a header-only file empties the set with no line.
#   CS:  models/importer/csv_importer.rb:10-26 and import_strategy.rb:51-75: rows refused before the copy; then delete
#        all and insert; no empty-file check.
# effect words used on the line: replace, delta, delta_if_clean, replace_unless_delta, add, update_only, joined.
FILE_TYPES: dict[str, dict] = {
    "Customers": {"effect": "replace", "family": "own", "own": "customers refused (CR1)",
                  "code": "models/importer/customer_importer.rb:36-43, 169-175", "kb": "import-customers"},
    "Products": {"effect": "delta", "family": "own", "own": "files refused whole (A2) and the null file (EL1); the products-wipe guard is not wired yet",
                 "code": "services/importer/product_importer.rb:81, 97-113; models/importer/product_importer_orig.rb:396-458",
                 "kb": "import-product-file"},
    "Inventory": {"effect": "replace", "family": "ARI", "own": "two inventory files taking turns (OW1)",
                  "code": "services/importer/inventory_importer.rb:7, 77, 112-131", "kb": "import-inventory-file"},
    "Product Stories": {"effect": "replace", "family": "stories", "own": None,
                        "code": "models/importer.rb:222-256", "kb": "import-product-stories"},
    "Product Supplements": {"effect": "update_only", "family": "products", "own": None,
                            "code": "services/importer/product_supplement_importer.rb:13-18",
                            "kb": "multi-file-product-update"},
    "Options": {"effect": "replace", "family": "ARI", "own": "options without option groups (EL1)",
                "code": "services/importer/option_importer.rb:8-9, 48-51", "kb": "product-options"},
    "Option Groups": {"effect": "replace", "family": "GI", "own": None,
                      "code": "models/importer/option_group_importer.rb:9-24", "kb": "product-options"},
    "Kit Items": {"effect": "replace", "family": "GI", "own": None,
                  "code": "models/importer/kit_item_importer.rb:3-29", "kb": "kitting-help"},
    "Matrix Options": {"effect": "replace", "family": "CS", "own": None,
                       "code": "models/importer/matrix_options_importer.rb:21-45, 81-83", "kb": "import-matrix-options"},
    "Riser Prices": {"effect": "replace", "family": "CS", "own": None,
                     "code": "models/importer/riser_prices_importer.rb:16-33", "kb": "grade-jump-riser-pricing"},
    "Taxonomies": {"effect": "replace", "family": "CS", "own": None,
                   "code": "models/importer/taxonomy_importer.rb:21-41, 95-103",
                   "kb": "import-tradenames-collections-groups-and-categories"},
    "Contract Prices": {"effect": "replace", "family": "ARI", "own": None,
                        "code": "services/importer/contract_price_importer.rb:12-14, 70-97", "kb": "import-contract-prices"},
    "Sales Data": {"effect": "replace", "family": "sales", "own": "rows outside the catalog and unknown customer codes (CO1)",
                   "code": "models/importer/sales_data_importer.rb:10, 41-42, 110-131, 193-225", "kb": "sales-data-setup"},
    "Customer Favorites": {"effect": "replace", "family": "sales", "own": "rows outside the catalog and unknown customer codes (CO1)",
                           "code": "models/importer/import_event_formatter.rb:26 (the old label of Sales Data)",
                           "kb": "customer-favorites"},
    "Customer Payment Information": {"effect": "replace", "family": "CS", "own": None,
                                     "code": "models/importer/customer_payment_information_importer.rb:18-48", "kb": None},
    "Portal Order Headers/Items": {"effect": "joined", "family": "join", "own": None,
                                   "code": "models/importer/org_importer.rb:1098-1108",
                                   "kb": "sales-portal-file-specifications"},
    "Portal Orders": {"effect": "replace_unless_delta", "family": "portal", "own": None,
                      "code": "models/importer/import_strategy.rb:54-68; portal_order_importer.rb:152-166",
                      "kb": "sales-portal-file-specifications"},
    "Portal Invoice Headers/Items": {"effect": "joined", "family": "join", "own": None,
                                     "code": "models/importer/org_importer.rb:1110-1120",
                                     "kb": "sales-portal-file-specifications"},
    "Portal Invoices": {"effect": "replace_unless_delta", "family": "portal", "own": None,
                        "code": "models/importer/portal_invoice_importer.rb:13-18, 137-182; import_strategy.rb:54-68",
                        "kb": "sales-portal-file-specifications"},
    "Portal Invoice Tracking Data": {"effect": "replace_unless_delta", "family": "GI", "own": None,
                                     "code": "models/importer/portal_invoice_tracking_record_importer.rb:5-24",
                                     "kb": "shipment-tracking-setup"},
    "Territories": {"effect": "replace", "family": "GI", "own": None,
                    "code": "models/importer/territory_importer.rb:4-21", "kb": "territory-file"},
    "Sales Quotas": {"effect": "replace", "family": "ARI", "own": None,
                     "code": "services/importer/sales_quota_importer.rb:5-8", "kb": "sales-quota-setup-2"},
    "Images": {"effect": "add", "family": "pictures", "own": "pictures an import failed (PX1)",
               "code": "models/importer/org_importer.rb:907-968", "kb": "ecat-ftp-site"},
    "Image Timestamps": {"effect": "add", "family": "pictures", "own": "pictures an import failed (PX1)",
                         "code": "models/importer/org_importer.rb:1204-1209", "kb": "ecat-ftp-site"},
    "Option Images": {"effect": "add", "family": "pictures", "own": None,
                      "code": "models/importer/org_importer.rb:979-1040", "kb": "ecat-ftp-site"},
}
# Labels that are not a file type: preprocessing errors, an exception, a CDN picture sync (org_importer.rb:408, 528;
# services/cdn_image_sync.rb:78, '<Model> Downloads').
NOT_A_FEED = {"Import File Processing": "the files' preparation step", "Import": "an error outside any file type"}
_DOWNLOADS = re.compile(r" Downloads$")

EFFECT_WORDS = {
    "replace": "replaced the whole set",
    "delta": "updated products and marked the ones left out of the file deleted, refused lines or not",
    "delta_if_clean": "updated products; the ones left out are marked deleted only on a load with no refused line",
    "replace_unless_delta": "replaced the whole set (delta imports off)",
    "delta_numbers": "replaced only the order or invoice numbers in the file (delta imports on)",
    "add": "added pictures; nothing deleted",
    "update_only": "updated products already in the catalog; added and deleted nothing",
    "joined": "joined header and item files into the portal file, then loaded it",
    "rides_products": "rides the products file",
}
# Products on the original importer (enable_new_product_importer off): product_importer_orig.rb:101-102 deletes the
# products left out only when the load had no :error or :fatal (importer.rb:171-173). On the new importer (the default)
# product_importer.rb:112 deletes them whatever the refused lines (FUNDAMENTALS.md section 2).
DELTA_IF_CLEAN = {False: "updated products and marked the ones left out deleted (no refused line)",
                  True: "updated products; the ones left out were not marked deleted (the load had refused lines)"}
ON_FATAL = {"ARI": "nothing changed (a refused file rolls back)", "GI": "nothing changed",
            "CS": "nothing changed", "own": "nothing changed", "stories": "nothing changed",
            "products": "nothing changed", "sales": "nothing changed", "portal": "nothing changed",
            "join": "the portal file was not loaded", "pictures": "the failed picture was not added"}
LINE_ONLY = "no check of its own yet: NOT CHECKED beyond the log"

_NULL_HEADER = re.compile(r"Field name null is unknown")
_EMPTY = re.compile(r"Error running cleancsv: .*EOF")
_DROPPED = re.compile(r'"?(-?\d+) more rows with invalid products')


def meaning(feed: str, data_in: dict | None = None) -> dict:
    """The file type's meaning at this org: FILE_TYPES, with the effect the client's data map states (a Products
    feed on the original path, or portal files with delta imports on) when the map has a line for it."""
    if feed in FILE_TYPES:
        m = dict(FILE_TYPES[feed])
    elif _DOWNLOADS.search(feed) or feed in NOT_A_FEED:
        return {"effect": None, "family": "not_a_feed", "own": None, "code": None, "kb": None}
    else:
        return {"effect": None, "family": "unknown", "own": None, "code": None, "kb": None}
    if data_in and data_in.get("effect") in EFFECT_WORDS:
        m["effect"] = data_in["effect"]
    return m


def _stamp(ts) -> str:
    t = parse_ts(str(ts).replace(" ", "T")[:19])
    return f"{t.strftime('%b')} {t.day} {t.strftime('%H:%M')}"


def _day(iso: str) -> str:
    t = parse_ts(f"{iso}T00:00:00")
    return f"{t.strftime('%b')} {t.day}"


def _first_fatal(text: str) -> str:
    for sev, ln, msg in load_ledger.decode_block(text or ""):
        if sev == "fatal":
            return (f"Line {ln}: " if ln else "") + msg
    return ""


def _empty_kind(row: dict) -> str | None:
    """'null' when the file's header was the word null; 'empty' when the cleaner hit the end of the file; else None.
    Only on a load refused whole, and only from the log's own words."""
    text = row.get("block_text") or ""
    if not int(row.get("fatal") or 0) or not text:
        return None
    if _NULL_HEADER.search(text):
        return "null"
    if _EMPTY.search(text):
        return "empty"
    return None


def _dropped(row: dict) -> int | None:
    """Sales data rows refused but not logged: the summary warning's count, sign removed (the importer prints it
    negative). None when the block has no such line or no text."""
    m = _DROPPED.search(row.get("block_text") or "")
    return abs(int(m.group(1))) if m else None


def load_line(load: dict, row: dict, ctx: dict) -> tuple[str, list[dict]]:
    """One run-record line for one load, and the findings it carries ({kind, feed, at, rows?}). load: a
    load_ledger.per_load() entry."""
    feed = load["feed"]
    data_in = (ctx.get("data_in") or {}).get(feed)
    m = meaning(feed, data_in)
    findings: list[dict] = []
    at = str(load["loaded_at"])
    when = _stamp(load["loaded_at"])
    if m["family"] == "not_a_feed":
        state = "not a file type" + (f" ({NOT_A_FEED[feed]})" if feed in NOT_A_FEED else " (a picture sync)")
        return f"- {when} {feed}: {state}; {_counts(load)}.", findings
    kind = _empty_kind(row)
    if load["outcome"] == "refused_whole":
        what = _first_fatal(row.get("block_text") or "")
        if kind == "null":
            state = "refused whole: its only field was 'null'"
            findings.append({"kind": "null", "feed": feed, "at": at})
        elif kind == "empty":
            state = "refused whole: the file cleaner reached the end of the file at once (an empty file)"
            findings.append({"kind": "empty", "feed": feed, "at": at})
        else:
            state = f"refused whole ({what})" if what else "refused whole (its message: NOT CHECKED, no text read)"
        effect = ON_FATAL.get(m["family"], "nothing changed")
    else:
        state = {"clean": "landed", "warnings": "landed with warnings",
                 "rows_refused": "landed, some lines refused"}[load["outcome"]]
        effect = EFFECT_WORDS.get(m["effect"] or "", "what a load of this type does: NOT CHECKED (not in server code)")
        if m["effect"] == "delta_if_clean":
            effect = DELTA_IF_CLEAN[bool(load["refused_lines"])]
    drop = _dropped(row) if m["family"] == "sales" else None
    if drop:  # v0.3: counted on the line; CO1 sorts and judges them (LOCKED 39)
        state = f"{state}; at least {50 + drop:,} rows refused, the log names 50 (sorted by the rows-outside-the-catalog check)"
    # The log can't say who moved a file: Admin uploads, the upload API, SuperCat's pull jobs and a client's FTP all
    # land in the same drop under the same name (tools_controller.rb:432-462; FUNDAMENTALS.md section 1). Only the
    # client data map can say.
    # v0.2 (review round 1): a map line can say the day its mover took over (since). A load before that day isn't
    # credited to the mover: the map's line starts later, and the log can't say who moved it.
    since = (data_in or {}).get("since")
    if data_in and data_in.get("mover") and since and at[:10] < since:
        who = (f"who moved it: NOT CHECKED (before {_day(since)}, when the client data map's mover took over, "
               f"{data_in['line'].split(',')[0]}; the log can't say)")
    elif data_in and data_in.get("mover"):
        who = f"map: {data_in['mover']} ({data_in['line']})"
    else:
        who = "who moved it: NOT CHECKED (the log can't say, and the client data map has no line for it)"
    own = f"own check: {m['own']}" if m["own"] else LINE_ONLY
    if m["family"] == "unknown":
        own = "a label server code doesn't name: NOT CHECKED"
    return f"- {when} {feed}: {state}; {effect}; {_counts(load)}; {who}; {own}.", findings


def _counts(load: dict) -> str:
    parts = [f"{load['refused_lines']} refused lines", f"{load['warnings'] if load['warnings'] is not None else 'some'} warnings"]
    if load.get("reader_skipped"):
        parts.append(f"{load['reader_skipped']} lines skipped by the file reader")
    return ", ".join(parts)


def options_apart(led) -> list[dict]:
    """Options loads with no Option Groups load in the same import event (option_importer.rb:48-51)."""
    by_event: dict = {}
    for r in led.rows:
        by_event.setdefault(r["event_id"], {"at": r["loaded_at"], "feeds": set()})["feeds"].add(r["feed"])
    out = []
    for e in sorted(by_event.values(), key=lambda e: str(e["at"])):
        if "Options" in e["feeds"] and "Option Groups" not in e["feeds"]:
            out.append({"kind": "options_apart", "feed": "Options", "at": str(e["at"])})
    return out


def _when(at: str) -> str:
    t = parse_ts(at[:19])
    return f"{day(t)} at {at[11:16]} UTC"


MEANS = {"null": "Nothing in {what} came in. eCat skips a file like this whole, so what eCat had stayed as it was, but "
                 "those files updated nothing.",
         "empty": "Nothing in {what} came in. eCat skips a file like this whole, so what eCat had stayed as it was, but "
                  "those files updated nothing.",
         "options_apart": "An options file on its own empties every option group's list of options, so until an "
                          "option groups file comes in, reps see option groups with no options to pick."}
HEADER_ONLY = {"Customers": "A customers file with only its header row isn't skipped: eCat deletes every customer and "
                            "brings none in."}


def five_parts(findings: list[dict], ctx: dict) -> tuple[list[str], list[str], bool]:
    """Why it matters, and whose side each file is on (the client data map; a SuperCat job is SuperCat's side)."""
    means, source, ours_all = [], [], True
    by_kind: dict = {}
    for f in findings:
        by_kind.setdefault(f["kind"], set()).add(f["feed"])
    for kind, feeds in sorted(by_kind.items()):
        what = " and ".join(f"the {x.lower()} files" for x in sorted(feeds))
        means.append(MEANS[kind].format(what=what))
    for feed in sorted({f["feed"] for f in findings}):
        d = (ctx.get("data_in") or {}).get(feed)
        if not d:
            ours_all = False
            source.append(f"{feed}: we don't know who sends this file; ask the client who makes it.")
            continue
        ours = bool(re.match(r"(?i)supercat", d["mover"]))
        ours_all = ours_all and ours
        if ours:
            source.append(f"{feed}: SuperCat's own job sends this file. Look at the job for the runs that sent "
                          "nothing; nothing for the client to do.")
        else:
            source.append(f"{feed}: the client's side sends this file. Ask them not to send it when the export comes "
                          "back empty." + (" " + HEADER_ONLY[feed] if feed in HEADER_ONLY else ""))
    return means, source, ours_all


def summarize(findings: list[dict]) -> list[str]:
    """One plain sentence per kind of file and file type: how many, the first and the latest (the proof holds every
    file's own line)."""
    groups: dict = {}
    for f in findings:
        groups.setdefault((f["kind"], f["feed"]), []).append(f)
    out = []
    for (kind, feed), fs in sorted(groups.items(), key=lambda kv: kv[1][0]["at"]):
        fs = sorted(fs, key=lambda f: f["at"])
        n, first, last = len(fs), fs[0]["at"], fs[-1]["at"]
        span = _when(first) if n == 1 else f"from {_when(first)} to {_when(last)}"
        if kind == "null":
            out.append(f"{n} {feed.lower()} {'file' if n == 1 else 'files'} {span} held only the word \"null\": "
                       f"eCat skipped {'it' if n == 1 else 'each one'}, so nothing in {'it' if n == 1 else 'them'} came in")
        elif kind == "empty":
            out.append(f"{n} {feed.lower()} {'file' if n == 1 else 'files'} {span} {'was' if n == 1 else 'were'} "
                       f"empty: eCat skipped {'it' if n == 1 else 'each one'}, so nothing in {'it' if n == 1 else 'them'} came in")
        elif kind == "options_apart":
            out.append(f"{n} options {'file' if n == 1 else 'files'} {span} came without an option groups file in the "
                       "same run: an options file empties every option group's list of options until an option groups "
                       "file comes in")
    return out


def _span_words(td) -> str:
    mins = round(td.total_seconds() / 60)
    if mins < 60:
        return f"{mins} {'minute' if mins == 1 else 'minutes'}"
    h = round(mins / 60)
    return f"about {h} {'hour' if h == 1 else 'hours'}"


def waits(findings: list[dict], loads: list[dict]) -> dict:
    """PLAIN_OUTPUT (Stop 1 review item 6): per file type, the longest wait from a skipped file to the next file of
    that type that came in, and how many skipped files had none after them in the read."""
    out = {}
    for feed in sorted({f["feed"] for f in findings if f["kind"] in ("null", "empty")}):
        good = sorted(parse_ts(str(x["loaded_at"])[:19].replace(" ", "T")) for x in loads
                      if x["feed"] == feed and x["outcome"] != "refused_whole")
        longest, none_after = None, 0
        for f in findings:
            if f["feed"] != feed or f["kind"] not in ("null", "empty"):
                continue
            t = parse_ts(f["at"][:19].replace(" ", "T"))
            nxt = next((g for g in good if g > t), None)
            if nxt is None:
                none_after += 1
            elif longest is None or nxt - t > longest:
                longest = nxt - t
        out[feed] = {"longest": longest, "none_after": none_after}
    return out


def evaluate(fx: dict) -> Result:
    led = load_ledger.from_fixture(fx)
    ctx = fx.get("context") or {}
    rows = {(r["event_id"], r["feed"], str(r["loaded_at"])): r for r in led.rows}
    loads = load_ledger.per_load(led)
    if not loads:
        res = Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0,
                     shape("not_checked", "No file came in during the period, so there was nothing to account for",
                           proof=["What we checked: 0 of 0 loads"]), audience="support")
        res.cover = load_ledger.coverage(led, LIVE_SQL_WINDOW_DAYS)
        return res
    lines, findings = [], []
    for ld in loads:
        row = rows.get((ld["event_id"], ld["feed"], str(ld["loaded_at"])), {})
        ln, f = load_line(ld, row, ctx)
        lines.append(ln)
        findings += f
    findings += options_apart(led)
    n, feeds = len(loads), sorted({x["feed"] for x in loads})
    has_text = all("block_text" in r for r in led.rows)
    no_own = sorted(f for f in feeds if meaning(f)["family"] not in ("not_a_feed",) and not meaning(f)["own"])
    tail = (f"What we checked: {n} of {n} loads, {len(feeds)} file types ({', '.join(feeds)}). "
            + (f"File types with no check of their own: {', '.join(no_own)}. " if no_own else ""))
    conditions = set() if has_text else {"no_text"}
    if findings and _client_card(findings, ctx):
        res = _card(findings, ctx, lines, n, feeds, no_own, loads)
    elif findings:
        said = summarize(findings)
        means, source, ours = five_parts(findings, ctx)
        head = ("Some files came in with nothing in them" if {f["kind"] for f in findings} <= {"null", "empty"}
                else "Some files came in a way that leaves data missing")
        checked = (f"What we checked: {n} of {n} loads, {len(feeds)} file types ({', '.join(feeds)})"
                   + (f"; file types with no check of their own: {', '.join(no_own)}" if no_own else ""))
        answer = shape("alert", head, wrong=[], items=[x + "." for x in said], matters=means, steps=source,
                       proof=[checked])
        note = "\n".join(["For SuperCat support (not shown to the client):", "- One line per load:", *lines])
        res = Result(RULE_ID, VERSION, ALERT, n, n, answer, note=note, audience="support")
    else:
        answer = shape("nothing", f"Every file has a line: {n} files of {len(feeds)} kinds in the period",
                       proof=[tail.strip()])
        res = Result(RULE_ID, VERSION, NOTHING, n, n, answer, audience="support")
        res.record_extra = []
        res.note = "\n".join(lines)
    res.conditions = conditions
    res.cover = load_ledger.coverage(led, LIVE_SQL_WINDOW_DAYS)
    return res


# v0.4 (follow-ups item 2, LOCKED 42b): the null and empty files are a client card design (only Kylor reads it) when
# the client context record names who sent them, with sources, and that sender is on the client's side. The card names
# the sender; what wasn't checked (an upload by hand under the same name) goes to the support note only.
def _client_card(findings: list[dict], ctx: dict) -> bool:
    snd = ctx.get("sender") or {}
    kinds = {f["kind"] for f in findings}
    return (snd.get("side") == "client" and kinds <= {"null", "empty"}
            and {f["feed"] for f in findings} <= set(snd.get("feeds") or []) and _client_card_ok(findings))


def _client_card_ok(findings: list[dict]) -> bool:
    return any(f["feed"] == "Customers" for f in findings)


def _card(findings: list[dict], ctx: dict, lines: list[str], n: int, feeds: list[str], no_own: list[str],
          loads: list[dict]) -> Result:
    """LOCKED 42(b) and 45(a): the client's empty files. Why it matters is the customers file: one with only its header
    row isn't skipped and erases every customer (customer_importer.rb:169-175)."""
    snd = ctx["sender"]
    sender = snd["sender"]
    fs = sorted(findings, key=lambda f: f["at"])
    by: dict = {}
    for f in fs:
        by.setdefault((f["kind"], f["feed"]), []).append(f)
    w = waits(findings, loads)
    cust = by.get(("empty", "Customers")) or by.get(("null", "Customers")) or []
    parts = []
    for (kind, feed), xs in sorted(by.items(), key=lambda kv: (kv[0][1] != "Customers", kv[1][0]["at"])):
        a, b = parse_ts(xs[0]["at"][:19]), parse_ts(xs[-1]["at"][:19])
        days = len({x["at"][:10] for x in xs})
        span = day(a) if a.date() == b.date() else f"between {day(a, year=False)} and {day(b)}"
        k = len(xs)
        what = "held only the word \"null\"" if kind == "null" else ("was empty" if k == 1 else "were empty")
        parts.append(f"{_cap(span)}, {k} of the {feed.lower()} files {sender} sends to your FTP folder {what}, on "
                     f"{days} different {'day' if days == 1 else 'days'}.")
    waited = [f"{_span_words(v['longest'])} for {feed.lower()}" for feed, v in sorted(
        w.items(), key=lambda kv: kv[0] != "Customers") if v["longest"]]
    parts.append("eCat skipped each of these files, so nothing changed"
                 + (f", and the next good file came within {_and(waited)}." if waited else "."))
    if cust:
        k = len(cust)
        a, b = parse_ts(cust[0]["at"][:19]), parse_ts(cust[-1]["at"][:19])
        head = (f"{k} of your customers files from {day(a, year=False)} to {day(b, year=False)} were empty. One with "
                "only a header row would erase every customer from your reps' iPads")
    else:
        head = f"{len(fs)} of your files came in empty"
    answer = shape(
        "alert", head, wrong=parts,
        matters=["Your customers and products stayed as they were this time. But if the customers export ever comes "
                 "through with its header row and "
                 "no customers, eCat doesn't skip it: it deletes every customer, and your reps can't look up a "
                 "customer or write an order on the iPad until the next full file comes in."],
        steps=[f"Ask {sender} to send no file when the export comes back with nothing in it."],
        question=f"Can you ask {sender} to make that change? Reply \"Done\" once they have, and we'll watch the next "
                 "files to make sure.",
        proof=[f"What we checked: {n} of {n} loads, {len(feeds)} file types ({', '.join(feeds)})"])
    note = ["For SuperCat support (not shown to the client):", *[f"- {x}." for x in summarize(findings)]]
    for feed, v in sorted(w.items()):
        note.append(f"- {feed}: longest wait from a skipped file to the next file that came in: "
                    + (str(v["longest"]) if v["longest"] else "none came in after")
                    + (f"; {v['none_after']} skipped with none after in the read" if v["none_after"] else "") + ".")
    note.append(f"- Who sent them ({snd['line']}; sources {', '.join(snd['sources'])}):")
    for feed in sorted({f["feed"] for f in findings}):
        why = (snd.get("why") or {}).get(feed)
        if why:
            note.append(f"  - {feed}: {why}.")
    note.append(f"- {_cap(snd['not_checked'])}: NOT CHECKED.")
    note.append("- The header-only line on the card: customer_importer.rb:169-175 (a header-only customers file "
                "deletes every customer and loads none, with no fatal).")
    if no_own:
        note.append(f"- File types with no check of their own: {', '.join(no_own)}.")
    note += ["- One line per load:", *lines]
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note), audience="client")


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


# The missing list (EVERY_LOAD.md "Who reads it"): which file types have a check of their own and which are line-only.
def missing_list() -> dict:
    own = {k: v["own"] for k, v in FILE_TYPES.items() if v["own"]}
    line_only = sorted(k for k, v in FILE_TYPES.items() if not v["own"])
    return {"own_check": own, "line_only": line_only}
