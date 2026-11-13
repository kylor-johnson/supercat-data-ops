"""CO1 · Rows outside the catalog: confirm once, then watch what loaded (main track step 5; plan/LOCKED.md item 39;
plan/tasks/READABLE_FINDINGS.md section 2; the sorting table in IMPORT_BEHAVIOR.md, "Sorting a turned-away row").

A load can turn rows away (or warn on them) for things outside the client's catalog: an inventory line for an item
that isn't an active product, a sales line for one, a related item that isn't a product. If the rest loads, that is
not a problem on every run: it is one question ("is this expected?"), then quiet. This check owns those messages
(REASONS, from server code at supercat_server 9a42cee9c); RV1 and EL1 count them but no longer raise them.

- No mark in the client context record: a confirm-once question, a card design only Kylor reads.
- A mark (context record, section intent, field expected_patterns; LOCKED 34's who, role, when and source): a
  run-record line only, while what loaded stays at 90% or more of the count at confirmation (Kylor, Stop 1 answer 1:
  "10% or more below ... on any one load") and no new reason or customer code appears.
- What loaded falls 10% or more, an outside-the-catalog reason the mark doesn't list, or a customer code the mark
  doesn't list (Kylor, Stop 1 answer 2: a mark may list codes, never the reason as a whole; any new code asks again):
  a finding in five parts (LOCKED 40).

What loaded comes from a count read (rules/loaded_count_reads.py), saved with its receipt and put on the fixture as
fx["loaded"][<feed>]. Without one, what loaded is NOT CHECKED: a question (where one is due) is still asked, a marked
pattern's drop can't be judged.

Sales data's 50-line cap: after 50 refused rows the importer logs none, and its summary counts both reasons in one
number it calls "invalid products" (sales_data_importer.rb:10, 78-80, 125-127, 196-220). So only the 50 logged lines
can be sorted, and a customer code can be seen only if it is in them. The card says so in plain words (Kylor, Stop 1
answer 2).
"""

from __future__ import annotations

import re

import every_load
import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, day, day_range, shape

RULE_ID = "CO1"
VERSION = "0.5"
QUESTION = "Are the rows my files turn away ones I expect?"
SPEAK_UP_BELOW = 0.9  # Kylor, Stop 1 answer 1 (2026-11-10): 10% or more below the count at confirmation, any one load

# Reason id -> (feeds, message regex, sort, plain words). From server code at 9a42cee9c; IMPORT_BEHAVIOR.md.
OUTSIDE, SHOULD = "outside", "should"
REASONS: dict[str, dict] = {
    "product_not_found": {"feeds": ("Inventory", "Product Stories"), "sort": OUTSIDE,
                          "rx": re.compile(r"^Product not found, record ignored"),
                          "words": "name items that aren't active products in eCat", "words_one": "names an item that isn't an active product in eCat",
                          "code": "inventory_importer.rb:113-118; importer.rb:353-361"},
    "not_active_product": {"feeds": ("Sales Data", "Customer Favorites"), "sort": OUTSIDE,
                           "rx": re.compile(r"^Base item code .* does not match an active product"),
                           "words": "are for items that aren't active products in eCat", "words_one": "is for an item that isn't an active product in eCat",
                           "code": "sales_data_importer.rb:193-205"},
    "related_item": {"feeds": ("Products",), "sort": OUTSIDE,
                     "rx": re.compile(r"^Related item: .*not found"),
                     "words": "link a related item that isn't a product in eCat", "words_one": "links a related item that isn't a product in eCat",
                     "code": "product_importer_lib/validators.rb:185; transforms.rb:26"},
    "supplement_not_found": {"feeds": ("Product Supplements",), "sort": OUTSIDE,
                             "rx": re.compile(r"not found$"),
                             "words": "update an item that isn't in the catalog", "words_one": "updates an item that isn't in the catalog",
                             "code": "product_supplement_importer.rb:17-23"},
    "bill_to_unknown": {"feeds": ("Sales Data", "Customer Favorites"), "sort": SHOULD,
                        "rx": re.compile(r"^BillToCode \((.*)\) is invalid"),
                        "words": "name a customer code eCat doesn't have", "words_one": "names a customer code eCat doesn't have",
                        "code": "sales_data_importer.rb:207-225"},
}
OUTSIDE_REASONS = tuple(k for k, v in REASONS.items() if v["sort"] == OUTSIDE)
# LOCKED 47(a): a line that names one item (a related item, a supplement's item) is marked by its item numbers, never
# as a whole kind of line: a new item asks again.
ITEM_REASONS = ("related_item", "supplement_not_found")
# PLAIN_OUTPUT (LOCKED 45, COMMUNICATION.md): each kind of line in the client's words (one, many), and in support's.
PLAIN = {
    "product_not_found": ("names an item that isn't one of {who} products in eCat",
                          "name items that aren't {who} products in eCat"),
    "not_active_product": ("is for an item that isn't one of {who} products in eCat",
                           "are for items that aren't {who} products in eCat"),
    "related_item": ("lists a related item that isn't one of {who} products in eCat",
                     "list related items that aren't {who} products in eCat"),
    "supplement_not_found": ("updates an item that isn't one of {who} products in eCat",
                             "update items that aren't {who} products in eCat"),
    "bill_to_unknown": ("names a customer code that isn't one of {who} customers in eCat",
                        "name customer codes that aren't {who} customers in eCat"),
}
_ITEM_LINE = re.compile(r"Related item:? '*([^'\s,]+)'* not found(?:, BaseItemCode=(\S+))?|^(\S+) not found$")
UNSORTED = re.compile(r"^\"?(-?\d+|-N) more rows with invalid products")
UNITS = {"active_products_with_stock_row": "of your products had stock", "sales_rows": "sales lines came in"}
MEANS = {"Sales Data": "Fewer of your sales lines are in eCat than when you confirmed, so reps see less sales history.",
         "Inventory": "Fewer of your products show stock on the iPad than when it was confirmed."}
LOADED_WORDS = {
    "active_products_with_stock_row": "{value:,} of your {of:,} products in eCat had stock",
    "sales_rows": "{value:,} sales lines came in, for {customers_with_sales:,} of your {customers:,} customers",
}


def _clean(message: str) -> str:
    return re.sub(r"^(?:Line \d+:\s*|error=\s*)", "", message.strip())


def reason_of(feed: str, message: str) -> str | None:
    """The reason id this check owns for a message in a feed, or None (RV1 keeps it)."""
    msg = _clean(message)
    for rid, r in REASONS.items():
        if feed in r["feeds"] and r["rx"].search(msg):
            return rid
    return None


def owns(feed: str, message: str) -> bool:
    """RV1 and EL1 ask this: is the message one this check sorts (so they count it but don't raise it)?"""
    return reason_of(feed, message) is not None or (feed in ("Sales Data", "Customer Favorites")
                                                    and bool(UNSORTED.search(_clean(message))))


def _code(feed: str, message: str) -> str | None:
    m = REASONS["bill_to_unknown"]["rx"].search(_clean(message))
    return m.group(1) if m else None


_ITEM = re.compile(r"(?i)baseitemcode\s*=\s*([^\s,:]+)|Item not found: (\S+)")


def _item(message: str) -> str | None:
    m = _ITEM.search(message)
    return (m.group(1) or m.group(2)).rstrip(".") if m else None


def _block(row: dict) -> list[tuple]:
    text = (row or {}).get("block_text")
    return load_ledger.decode_block(text) if text else []


def sort_feeds(led, with_stopped: bool = False) -> dict[str, dict]:
    """Per feed with an owned message: the latest load that wasn't refused whole, its lines per reason, the customer
    codes it names, the rows it turned away with no line (sales data), and how many loads carried an owned message.

    v0.2 (follow-ups, LOCKED 42a): where the log's text was read, an item-not-found line for a product the latest
    Products load before it (or in the same run) refused is counted apart as one that should have matched ("should").
    with_stopped (follow-ups item 3): a feed whose pattern isn't in its latest load is kept with latest None, the day
    it was last seen and its lines in the window, so the check can say "seen until <day>, not in the latest load"."""
    events = sorted(load_ledger.as_events(led), key=lambda e: e["created_at"])
    rows = {(r["event_id"], r["feed"]): r for r in led.rows}
    out: dict[str, dict] = {}
    refused_products: set = set()
    for e in events:
        secs = sorted(e.get("sections", []), key=lambda s: int((rows.get((e["event"], s["file_type"])) or {})
                                                                .get("block_no") or 0))
        for sec in secs:
            ft = sec["file_type"]
            if sec.get("rejected_whole"):
                continue
            block = _block(rows.get((e["event"], ft)))
            if ft == "Products" and block:
                refused_products = {c for sev, _ln, msg in block if sev == "error" for c in [_item(msg)] if c}
            by_reason: dict[str, int] = {}
            codes: dict[str, int] = {}
            for i in sec.get("issues", []):
                rid = reason_of(ft, i["pattern"])
                if not rid:
                    continue
                by_reason[rid] = by_reason.get(rid, 0) + int(i["rows"])
                if rid == "bill_to_unknown":
                    c = _code(ft, i["pattern"])
                    codes[c] = codes.get(c, 0) + int(i["rows"])
            unsorted = every_load._dropped(rows.get((e["event"], ft), {})) if ft in ("Sales Data", "Customer Favorites") else None
            if not by_reason and not unsorted:
                if ft in out:
                    out[ft]["latest"] = None  # a later load of the feed carried none: the pattern stopped
                    out[ft]["latest_clean_at"] = e["created_at"]
                continue
            at = str((rows.get((e["event"], ft)) or {}).get("loaded_at") or e["created_at"]).replace(" ", "T")
            should_lines = [c for sev, _ln, msg in block if reason_of(ft, msg) == "product_not_found"
                            for c in [_item(msg)] if c and c in refused_products] if ft != "Products" else []
            should = sorted(set(should_lines))
            f = out.setdefault(ft, {"loads": 0, "first": at, "lines": 0})
            f["loads"] += 1
            f["lines"] += sum(by_reason.values())
            f["last_seen"] = at
            items: dict[str, dict] = {}
            for _sev, _ln, msg in block:
                rid = reason_of(ft, msg)
                m = _ITEM_LINE.search(_clean(msg)) if rid in ITEM_REASONS else None
                if m:  # verifier 2026-11-12: one item can be missing on many parents; keep each
                    bases = items.setdefault(rid, {}).setdefault(m.group(1) or m.group(3), [])
                    if m.group(2) and m.group(2) not in bases:
                        bases.append(m.group(2))
            f["latest"] = {"at": at, "by_reason": by_reason, "codes": codes, "unsorted": unsorted, "items": items,
                           "logged": sum(by_reason.values()), "should": should, "should_lines": len(should_lines),
                           "text": bool(block)}
    if with_stopped:
        return out
    return {ft: f for ft, f in out.items() if f.get("latest")}


def _when(at: str) -> str:
    return day(load_ledger_ts(at))


def load_ledger_ts(at: str):
    from common import parse_ts
    return parse_ts(str(at).replace(" ", "T")[:19])


def _loaded_words(ld: dict | None) -> str | None:
    if not ld:
        return None
    tpl = LOADED_WORDS.get(ld.get("metric"))
    try:
        return tpl.format(**ld) if tpl else None
    except (KeyError, ValueError):
        return None


def _mark_for(ctx: dict, feed: str) -> dict | None:
    for m in (ctx.get("expected") or []):
        if m.get("feed") == feed:
            return m
    return None


def _judge(feed: str, f: dict, mark: dict | None, ld: dict | None) -> dict:
    """quiet | question | codes | speak, with why. LOCKED 47(a): for a line that names items, a mark covers the item
    numbers it lists and nothing else; a new item asks again (state "question", about the new items only)."""
    lt = f["latest"]
    outside = sorted(r for r in lt["by_reason"] if REASONS[r]["sort"] == OUTSIDE)
    codes = sorted(c for c in lt["codes"])
    items = {r: sorted(v) for r, v in (lt.get("items") or {}).items()}
    if not mark:
        return {"state": "question", "outside": outside, "codes": codes, "new_items": items}
    marked_items = mark.get("items") or {}
    new_items = {r: [i for i in v if i not in (marked_items.get(r) or [])] for r, v in items.items()}
    new_items = {r: v for r, v in new_items.items() if v}
    new_reasons = [r for r in outside if r not in (mark.get("reasons") or []) and r not in ITEM_REASONS]
    allowed = set((mark.get("codes") or {}).get("bill_to_unknown") or [])
    new_codes = [c for c in codes if c not in allowed]
    base = (mark.get("loaded") or {}).get("value")
    drop = None
    if ld and base and ld.get("metric") == (mark.get("loaded") or {}).get("metric"):
        if ld["value"] < SPEAK_UP_BELOW * base:
            drop = {"now": ld["value"], "then": base, "fell": round(100 * (base - ld["value"]) / base)}
    state = ("speak" if (drop or new_reasons) else "question" if new_items else "codes" if new_codes else "quiet")
    return {"state": state, "outside": outside, "codes": codes, "new_reasons": new_reasons, "new_codes": new_codes,
            "new_items": new_items, "drop": drop, "drop_checked": bool(ld and base)}


def _turned_away(lt: dict) -> int:
    return lt["logged"] + (lt["unsorted"] or 0)


def _sales_share(lt: dict, ld: dict | None) -> int | None:
    """The share of the latest sales file turned away, only when the count was read after that load (sales data is
    replaced whole, so the table then holds that load)."""
    if not ld or ld.get("metric") != "sales_rows" or str(ld.get("at", ""))[:10] < str(lt["at"])[:10]:
        return None
    total = _turned_away(lt) + ld["value"]
    return round(100 * _turned_away(lt) / total) if total else None


def _ours(ctx: dict, feed: str) -> bool:
    """The client data map says SuperCat's own job makes this file (then it isn't 'your file')."""
    mv = _mover(ctx, feed)
    return bool(mv and re.match(r"(?i)supercat", mv["mover"]))


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _file(feed: str, ours: bool) -> str:
    return f"the {feed.lower()} file SuperCat makes for you" if ours else f"your {feed.lower()} file"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _n(n: int, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


def _kind(rid: str, n: int, who: str = "your") -> str:
    one, many = PLAIN[rid]
    return (one if n == 1 else many).format(who=who if n == 1 else ("your" if who == "your" else "the client's"))


def _reason_list(lt: dict, who: str = "the client's") -> str:
    """'3 lines name items that aren't the client's products in eCat; 1 line names a customer code ...'."""
    parts = []
    for rid in sorted(lt["by_reason"], key=lambda r: (REASONS[r]["sort"] != OUTSIDE, r)):
        n = lt["by_reason"][rid]
        parts.append(f"{_n(n, 'line', 'lines')} {_kind(rid, n, who)}")
    return "; ".join(parts)


def _shown(codes: list[str], k: int = 8) -> str:
    return ", ".join(codes[:k]) + (f" and {len(codes) - k} more" if len(codes) > k else "")


def _mover(ctx: dict, feed: str) -> dict | None:
    return (ctx.get("data_in") or {}).get(feed)


def evaluate(fx: dict) -> Result:
    led = load_ledger.from_fixture(fx)
    ctx = fx.get("context") or {}
    loaded = fx.get("loaded") or {}
    feeds = sort_feeds(led)
    n_loads = len(load_ledger.per_load(led))
    if not n_loads:
        answer = shape("not_checked", "No file came in during the period, so there was nothing to look at",
                       proof=["What we checked: 0 of 0 loads"])
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, audience="support")
    if not feeds:
        seen = _seen_until({ft: f for ft, f in sort_feeds(led, with_stopped=True).items() if not f.get("latest")})
        head = ("The latest files have no lines for items that aren't the client's products in eCat" if seen
                else "No file in the period had lines for items that aren't the client's products in eCat")
        answer = shape("nothing", head, wrong=seen,
                       proof=[f"What we checked: {n_loads} of {n_loads} loads"])
        return Result(RULE_ID, VERSION, NOTHING, n_loads, n_loads, answer, audience="support")
    judged = {ft: _judge(ft, f, _mark_for(ctx, ft), loaded.get(ft)) for ft, f in feeds.items()}
    _kylor_42a(feeds, judged, ctx)
    stopped = {ft: f for ft, f in sort_feeds(led, with_stopped=True).items() if not f.get("latest")}
    conditions = ({"sales"} if any(ft in ("Sales Data", "Customer Favorites") for ft in feeds) else set()) | (
        {"no_count"} if any(ft not in loaded for ft in feeds) else set()) | ({"found"} if feeds else set())
    res = _decide(feeds, judged, loaded, ctx, n_loads, stopped, fx)
    due = res.audience == "client" and "This is expected" in res.answer
    speaks = res.audience == "client" and not due
    res.conditions = conditions | ({"unasked"} if not due and not speaks else {"held"} if speaks and any(
        judged[ft]["state"] in ("question", "codes") for ft in judged) else {"asked"} if due else {"unasked"})
    return res


def _kylor_42a(feeds: dict, judged: dict, ctx: dict) -> None:
    """LOCKED 42(a) and 44: an inventory line for an item that isn't a product in eCat is expected without a mark
    (state "kylor": counted, quiet); a line for a product the client's products file named and the latest products load
    refused should have matched (state "should"); a file SuperCat makes goes to support (state "ours"). LOCKED 47(c):
    a sales file's lines for items that aren't products, with no mark, go to the support note (state "sales"): no cost
    to the client can be said (45a), so nobody is asked."""
    rule = ctx.get("outside") or {}
    quiet = set(rule.get("quiet_feeds", [])) | {"Inventory"}
    for ft, f in feeds.items():
        j, lt = judged[ft], f["latest"]
        if j["state"] not in ("question",):
            continue
        if ft in quiet and set(lt["by_reason"]) <= {"product_not_found"}:
            j["state"] = "should" if lt["should"] else "kylor"
        elif rule.get("ours_to_support") and _ours(ctx, ft) and not lt["codes"]:
            j["state"] = "ours"
        elif ft in ("Sales Data", "Customer Favorites") and j["outside"] and not _mark_for(ctx, ft):
            j["state"] = "sales"


def _seen_until(stopped: dict) -> list[str]:
    """Follow-ups item 3: kinds of line the latest files no longer show."""
    out = []
    for ft in sorted(stopped):
        f = stopped[ft]
        out.append(f"{ft}: {_n(f['lines'], 'line', 'lines')} for items that aren't the client's products in eCat, in "
                   f"{_n(f['loads'], 'file', 'files')}; last seen {_when(f['last_seen'])}, not in the latest file.")
    return out


def _ordered(fx: dict, items: list[str]) -> list[str] | None:
    """The items, of these, on submitted orders in eCat in the last year; None when the orders read wasn't run."""
    if "ordered_items" not in fx:
        return None
    have = set(fx["ordered_items"])
    return [i for i in items if i in have]


def _note_head(feeds, judged, loaded, ctx, order) -> list[str]:
    note = ["For SuperCat support (not shown to the client):"]
    for ft in order:
        f, j, ld, mark = feeds[ft], judged[ft], loaded.get(ft), _mark_for(ctx, ft)
        lt = f["latest"]
        reasons = ", ".join(f"{r} {n}" for r, n in sorted(lt["by_reason"].items()))
        note.append(f"- {ft}: latest load {lt['at'][:16].replace('T', ' ')} UTC; logged lines by kind: {reasons}"
                    + (f"; turned away with no line: {lt['unsorted']:,} (can't be sorted: one counter takes both "
                       "kinds, sales_data_importer.rb:196-220)" if lt["unsorted"] else "")
                    + f"; loads with the pattern: {f['loads']}.")
        for rid, its in sorted((lt.get("items") or {}).items()):
            note.append(f"- {ft}: items named ({rid}): " + "; ".join(
                (f"{i} (missing on {len(b)} {'item' if len(b) == 1 else 'items'}: {', '.join(b)})" if b else i)
                for i, b in sorted(its.items())) + ".")
        if ld:
            note.append(f"- {ft}: what loaded: {_loaded_words(ld)} (count read {ld.get('read')}, {ld.get('at')}).")
        else:
            note.append(f"- {ft}: what loaded: NOT CHECKED (no count read for this run).")
        if mark:
            note.append(f"- {ft}: confirmed expected ({mark.get('line', 'mark')}): kinds {', '.join(mark.get('reasons') or [])}"
                        + (f"; items {mark.get('items')}" if mark.get("items") else "")
                        + f"; by {mark.get('who')} ({mark.get('who_role')}) on {mark.get('when')}, source "
                          f"{mark.get('source')}; count at confirmation {((mark.get('loaded') or {}).get('value')) or 'none'}.")
            if not j.get("drop_checked"):
                note.append(f"- {ft}: whether what loaded fell below 90% of the count at confirmation: NOT CHECKED "
                            "(no count on the mark or none read this run).")
        mv = _mover(ctx, ft)
        if mv:
            note.append(f"- {ft}: who sends it: {mv['mover']} ({mv['line']}).")
    return note


def _decide(feeds, judged, loaded, ctx, n_loads, stopped=None, fx=None) -> Result:
    fx = fx or {}
    stopped = stopped or {}
    order = sorted(feeds, key=lambda ft: (-_turned_away(feeds[ft]["latest"]), ft))
    checked = (f"{n_loads} of {n_loads} loads; {len(feeds)} file {'type' if len(feeds) == 1 else 'types'} with rows "
               f"outside the catalog ({', '.join(order)})")
    note = _note_head(feeds, judged, loaded, ctx, order)
    rule = ctx.get("outside") or {}
    expected = []
    for ft in order:
        if judged[ft]["state"] not in ("kylor", "should"):
            continue
        lt = feeds[ft]["latest"]
        n = lt["logged"] - lt["should_lines"]
        if n:
            expected.append(f"{ft}: {_n(n, 'line', 'lines')} in the latest file ({_when(lt['at'])}) "
                            "name items that aren't the client's products in eCat: expected for this client "
                            "without a question.")
            note.append(f"- {ft}: expected for this client without a mark ({rule.get('line', 'LOCKED 44')}); no "
                        "question.")
    seen = _seen_until(stopped)
    note += [f"- {x}" for x in seen]

    speak = [ft for ft in order if judged[ft]["state"] == "speak"]
    asked = [ft for ft in order if judged[ft]["state"] in ("question", "codes")]
    cards = [ft for ft in asked if _card_cost(ft, feeds[ft], judged[ft], ctx, fx)]
    told = [ft for ft in asked if ft not in cards]
    support = [ft for ft in order if judged[ft]["state"] in ("ours", "should", "sales")] + told
    quiet = [ft for ft in order if judged[ft]["state"] == "quiet"]
    if speak:
        return _speak(speak, feeds, judged, loaded, ctx, checked, note, n_loads, held=cards + told)
    if cards:
        note += [f"- {x}" for x in _support_lines(support, feeds, judged, ctx, fx)]
        return _question(cards[0], feeds, judged, loaded, ctx, checked, note, n_loads, fx,
                         held=cards[1:], quiet=quiet)
    should = [ft for ft in support if judged[ft]["state"] == "should"]
    if should and not _ours(ctx, "Products"):
        note += [f"- {x}" for x in _support_lines([x for x in support if x not in should], feeds, judged, ctx, fx)]
        return _should_card(should, feeds, ctx, checked, note, n_loads)
    if support:
        return _support(support, feeds, judged, ctx, checked, note, n_loads, fx, expected + seen)
    lines = []
    for ft in quiet:
        lt, ld, mark = feeds[ft]["latest"], loaded.get(ft), _mark_for(ctx, ft)
        base = (mark.get("loaded") or {}).get("value")
        lines.append(f"{ft}: the client confirmed these lines as expected on {mark.get('when')}; the latest file has "
                     f"{_n(_turned_away(lt), 'line', 'lines')} like them; what came in: "
                     + (f"{ld['value']:,} (at confirmation {base:,})" if ld and base else "no count this run") + ".")
    head = ("Every kind of line found is one the client confirmed as expected, and what came in holds"
            if lines and not expected else
            "Every line for an item that isn't the client's product in eCat is expected for this client, and none "
            "should have matched" if not lines else
            "Every kind of line found is expected for this client, confirmed or without a question, and what came in "
            "holds")
    answer = shape("nothing", head, wrong=[*lines, *expected, *seen], proof=[f"What we checked: {checked}"])
    return Result(RULE_ID, VERSION, NOTHING, n_loads, n_loads, answer, note="\n".join(note), audience="support")


def _card_cost(ft, f, j, ctx, fx) -> bool:
    """LOCKED 45(a): a card only where what it costs the client can be said for this finding. A customer code eCat
    doesn't have: its sales aren't in eCat. A related item that was on orders in eCat in the last year: reps can't
    order it now. Anything else (a related item never ordered, or with no orders read; a story or supplement for an
    item that isn't a product; a file SuperCat makes) goes to the support note."""
    if _ours(ctx, ft):
        return False
    if j["state"] == "codes" or (not j["outside"] and j["codes"]):
        return True
    lt = f["latest"]
    if set(lt["by_reason"]) <= {"related_item"}:
        items = (j.get("new_items") or {}).get("related_item") or []
        return bool(_ordered(fx, items))
    return False


def _support_lines(support, feeds, judged, ctx, fx) -> list[str]:
    """What the support note says about each file that isn't a card, in plain words."""
    out = []
    for ft in support:
        lt, mv, j = feeds[ft]["latest"], _mover(ctx, ft) or {}, judged[ft]
        when = _when(lt["at"])
        if j["state"] == "should":
            n, codes = lt["should_lines"], lt["should"]
            out.append(f"{ft} file of {when}: {_n(n, 'line names a product', 'lines name products')} eCat couldn't "
                       f"bring in from the latest products file ({_shown(codes)}), so no stock shows for "
                       f"{'it' if n == 1 else 'them'}.")
        elif j["state"] == "ours":
            parents = (lt.get("items") or {}).get("related_item") or {}
            on = [f"{i}, missing on {len(b)} {'item' if len(b) == 1 else 'items'}" if b else i
                  for i, b in sorted(parents.items())]
            out.append(f"{ft} file of {when} (SuperCat makes it): " + _reason_list(lt)
                       + (f" ({'; '.join(on[:8])}{' and more' if len(on) > 8 else ''}; the list is in the proof)"
                          if on else "") + ".")
        elif j["state"] == "sales":
            out.append(f"Sales file of {when}: eCat skipped {_turned_away(lt):,} lines; of the {lt['logged']} it "
                       "names, " + _reason_list(lt) + ".")
        else:
            items = (j.get("new_items") or {}).get("related_item") or []
            ordered = _ordered(fx, items)
            parents = (lt.get("items") or {}).get("related_item") or {}
            on = [f"{i}, missing on {len(parents[i])} {'item' if len(parents[i]) == 1 else 'items'}" if parents.get(i)
                  else i for i in items]
            out.append(f"{ft} file of {when}: " + _reason_list(lt)
                       + (f" ({'; '.join(on[:8])}{' and more' if len(on) > 8 else ''}; the list is in the proof)"
                          if items else "")
                       + ("; none of them is on an order in eCat in the last year" if ordered == [] and items else
                          "; the client's orders weren't read this run" if ordered is None and items else "") + ".")
    return out


def _support(support, feeds, judged, ctx, checked, note, n, fx, extra) -> Result:
    """A support output: lines for items that aren't the client's products where no cost to the client can be said
    (LOCKED 45a, 47c), or a file SuperCat makes (LOCKED 42a). Three parts, written for support."""
    happened = _support_lines(support, feeds, judged, ctx, fx)
    states = {judged[ft]["state"] for ft in support}
    if "should" in states:
        head = "Products in an inventory file aren't in eCat: the products file didn't bring them in"
        matters = ["Reps can't see those products or their stock on the iPad."]
        fix = ["SuperCat makes the products file for this client, so the fix is ours: look at why the latest products "
               "file left those products out, correct it and run it again. Nothing for the client to do."]
    elif states <= {"ours"}:
        head = f"The {support[0].lower()} file SuperCat makes for this client names items that aren't in eCat"
        matters = ["Those lines bring nothing in; the rest of the file comes in. If the client asks why an item "
                   "doesn't show, this is where to look."]
        fix = ["SuperCat makes this file, so nothing for the client to do: look at the items it names and at how the "
               "file is built."]
    else:
        head = "Lines in the client's files are for items that aren't their products in eCat"
        matters = ["eCat skips those lines and the rest of each file comes in. No cost to the client can be said from "
                   "what we read, so the client isn't asked. If they ask why some sales history or a related item is "
                   "missing, these lines are the answer."]
        fix = ["Nothing to do unless the client asks. If they say these lines are expected, record their yes in the "
               "client's record (who, when, where), naming only the items or kinds of line listed here."]
    answer = shape("alert", head, wrong=[], items=[*happened, *extra], matters=matters, steps=fix,
                   proof=[f"What we checked: {checked}"])
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note), audience="support")


def _should_card(should, feeds, ctx, checked, note, n) -> Result:
    """LOCKED 42(a): inventory lines for products the client's own products file named and eCat couldn't bring in.
    They should have matched: the products are missing, so the client loses them on the iPad."""
    k = sum(feeds[ft]["latest"]["should_lines"] for ft in should)
    codes = sorted({c for ft in should for c in feeds[ft]["latest"]["should"]})
    lt = feeds[should[0]]["latest"]
    it = "it" if len(codes) == 1 else "them"
    head = (f"{_n(len(codes), 'product', 'products')} in your inventory file "
            f"{'isn' if len(codes) == 1 else 'aren'}'t in eCat, so reps can't see {it} or {'its' if len(codes) == 1 else 'their'} stock")
    answer = shape(
        "alert", head,
        wrong=[f"Your inventory file of {_when(lt['at'])} has stock for {_n(len(codes), 'product', 'products')} "
               f"({_shown(codes)}) that your latest products file named, but eCat couldn't bring "
               f"{it} in from that file."],
        matters=[f"Until {it} come{'s' if len(codes) == 1 else ''} in, your reps can't find {it} or see "
                 f"{'its' if len(codes) == 1 else 'their'} stock on the iPad."],
        steps=["Correct those products in your products file and send it again."],
        question="Can your team do that? Reply \"Done\" once the file is sent again, and we'll look at the next one.",
        proof=[f"Inventory lines for those products: {k}", f"What we checked: {checked}"])
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note), audience="client")


def _question(ft, feeds, judged, loaded, ctx, checked, note, n, fx, held=(), quiet=()) -> Result:
    """The client card for one file, where a cost can be said (LOCKED 45a): customer codes eCat doesn't have, or
    related items that were on orders in eCat in the last year. One question, one reply (LOCKED 43)."""
    j, lt = judged[ft], feeds[ft]["latest"]
    when = _when(lt["at"])
    unmarked = j["state"] == "question"
    if j["state"] == "codes" or (not j["outside"] and j["codes"]):
        codes = j["new_codes"] if j["state"] == "codes" else j["codes"]
        k = sum(lt["codes"].get(c, 0) for c in codes)
        it = "it" if len(codes) == 1 else "them"
        head = (f"Your {ft.lower()} file names {_n(len(codes), 'customer code', 'customer codes')} that "
                f"{'isn' if len(codes) == 1 else 'aren'}'t customers in eCat")
        seen = ("" if not lt.get("unsorted") else
                f" These are the codes in the first {lt['logged']} lines eCat lists; it doesn't list the codes in the "
                f"other {lt['unsorted']:,} lines it skipped.")
        answer = shape(
            "alert", head,
            wrong=[f"Your {ft.lower()} file of {when} has {_n(k, 'line', 'lines')} for {_shown(codes)}, and eCat "
                   f"has no customer with {'that code' if len(codes) == 1 else 'those codes'}.{seen}"],
            matters=[f"If {'it is a live customer' if len(codes) == 1 else 'any of them are live customers'}, "
                     f"{'its' if len(codes) == 1 else 'their'} sales aren't in eCat, so your reps don't see that "
                     "history."],
            steps=[f"If {'it is a live customer' if len(codes) == 1 else 'they are live customers'}, add {it} to your "
                   f"customers file; {'its' if len(codes) == 1 else 'their'} sales come in with the next sales file."],
            question=(f"{'Is this a closed account' if len(codes) == 1 else 'Are these closed accounts'}? If "
                      f"{'it is' if len(codes) == 1 else 'they are'}, reply \"This is expected\" and we won't ask about "
                      f"{'this code' if len(codes) == 1 else 'these codes'} again; a new code asks again."),
            proof=[f"What we checked: {checked}"])
        note = note + [f"- One \"This is expected\" confirms exactly these customer codes for {ft}: {', '.join(codes)}. "
                       "Each is added to the mark one by one (LOCKED 41(b))."]
    else:
        pairs = (lt.get("items") or {}).get("related_item") or {}
        new = (j.get("new_items") or {}).get("related_item") or []
        items = _ordered(fx, new)
        bases = [pairs.get(i) for i in items if pairs.get(i)]
        one = len(items) == 1
        on1 = (pairs.get(items[0]) or []) if one else []
        base1 = on1[0] if len(on1) == 1 else (f"{len(on1)} of your products" if on1 else "")
        it = "it" if one else "them"
        head = (f"{_and(items) if len(items) <= 3 else _n(len(items), 'item', 'items')} "
                f"{'is' if one else 'are'}n't {'one of your products' if one else 'your products'} in eCat, so your "
                f"reps can't order {it}")
        wrong = ([f"Your products file of {when} lists {items[0]} as a related item of {base1}. "
                  f"{items[0]} isn't in that file and isn't one of your products in eCat, so eCat left the link off: "
                  + (f"{base1} doesn't show it" if len(on1) == 1 else "those products don't show it")
                  + " as a related item on the iPad."] if one and bases else
                 [f"Your products file of {when} lists these as related items, but none of them is in that file or "
                  "is one of your products in eCat, so eCat left each link off:"])
        listed = [] if one else [f"{i}, listed with {', '.join(pairs.get(i))}" if pairs.get(i) else i for i in items]
        answer = shape(
            "alert", head, wrong=wrong, items=listed,
            matters=[f"{_and(items) if one else 'Each of them'} was ordered in eCat within the past year. If you "
                     f"still sell {it}, your reps can't find {it} or order {it} on the iPad now."],
            steps=[f"If you still sell {it}, add {it} to your products file and send the file as usual. "
                   + (f"{'It shows' if one else 'They show'} on the iPad, linked to {base1}." if one and bases else
                      "They show on the iPad, each linked to its product.")],
            question=(f"Do you still sell {items[0] if one else 'them'}? If you've stopped, reply \"This is "
                      f"expected\" and we won't ask about {'it' if one else 'these items'} again."),
            proof=[f"What we checked: {checked}"])
        note = note + [f"- On the orders read ({fx.get('ordered_read', 'px1_context')}): {', '.join(items)} "
                       f"{'is' if one else 'are'} on submitted orders in eCat in the last 365 days, and "
                       f"{'is' if one else 'are'}n't in the products list read (deleted is not true).",
                       f"- One \"This is expected\" confirms exactly these items for {ft} (related_item): "
                       f"{', '.join(items)}. Write one mark listing those item numbers and nothing else (LOCKED 47a); "
                       "a new item asks again. A file with no count read can't be marked until one is read (the "
                       "loader refuses a mark without a count)."]
        other = [i for i in new if i not in items]
        if other:
            note = note + [f"- Also named, not on the card (no order in eCat in the last year, so no cost can be "
                           f"said): {', '.join(other)}."]
    for h in held:
        note = note + [f"- Held for its own card, after this one is answered (one question per card): {h}."]
    for q in quiet:
        note = note + [f"- Already confirmed as expected: {q}."]
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note), audience="client")


def _speak(speak, feeds, judged, loaded, ctx, checked, note, n, held=()) -> Result:
    """A confirmed kind of line changed: what came in fell 10% or more, or a new kind of line appeared."""
    ft = speak[0]
    j, lt, ld, mark = judged[ft], feeds[ft]["latest"], loaded.get(ft), _mark_for(ctx, ft)
    mv = _mover(ctx, ft)
    ours = bool(mv and re.search(r"(?i)^supercat", mv["mover"]))
    who = "the client" if ours else "you"
    confirmed = day(load_ledger_ts(str(mark.get("when")) + "T00:00:00"))
    if j["drop"]:
        d = j["drop"]
        unit = UNITS.get((mark.get("loaded") or {}).get("metric"), "")
        head = f"Less is coming in from {_file(ft, ours)} than when {who} confirmed it: down {d['fell']}%"
        wrong = (f"When {who} confirmed on {confirmed} that the lines eCat skips in this file are expected, "
                 f"{d['then']:,} {unit}. On {_when(ld['at'])}, {_loaded_words(ld)}.")
        means = MEANS.get(ft, "Less of this file's data is in eCat than when it was confirmed.")
    else:
        rs = "; ".join(_kind(r, 2) for r in j["new_reasons"])
        head = _cap(_file(ft, ours)) + " has a new kind of line eCat skips"
        wrong = (f"Since {who} confirmed this file on {confirmed}, its latest copy (on {_when(lt['at'])}) has lines "
                 f"that {rs}.")
        means = "Those lines didn't come into eCat, and they weren't part of what was confirmed."
    if ours:
        answer = shape("alert", head, wrong=[wrong], matters=[means],
                       steps=["SuperCat's own job makes this file: look at the job for that day. "
                              "Nothing for the client to do."], proof=[f"What we checked: {checked}"])
    else:
        answer = shape("alert", head, wrong=[wrong], matters=[means],
                       steps=["Check the file being sent: something in it changed where it is made."],
                       question="Can your team check it? Reply \"Done\" once it's checked, and we'll look at the "
                                "next file.", proof=[f"What we checked: {checked}"])
    for h in [x for x in held if x != ft]:
        note = note + [f"- Held for its own card, once this one is answered (one question per card): {h}."]
    for h in speak[1:]:
        note = note + [f"- Held: {h} changed too ({'what loaded fell' if judged[h]['drop'] else 'a new kind of line'}); "
                       "it gets its own card once this one is answered."]
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note),
                  audience="support" if ours else "client")
