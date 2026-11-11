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
fx["loaded"][<feed>]. Without one, what loaded is NOT CHECKED: a question is still asked, a marked pattern's drop
can't be judged.

Sales data's 50-line cap: after 50 refused rows the importer logs none, and its summary counts both reasons in one
number it calls "invalid products" (sales_data_importer.rb:10, 78-80, 125-127, 196-220). So only the 50 logged lines
can be sorted, and a customer code can be seen only if it is in them. The card says so in plain words (Kylor, Stop 1
answer 2).
"""

from __future__ import annotations

import re

import every_load
import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, day, day_range

RULE_ID = "CO1"
VERSION = "0.2"
QUESTION = "Are the rows my files turn away ones I expect?"
SPEAK_UP_BELOW = 0.9  # Kylor, Stop 1 answer 1 (2026-11-10): 10% or more below the count at confirmation, any one load

# Reason id -> (feeds, message regex, sort, plain words). From server code at 9a42cee9c; IMPORT_BEHAVIOR.md.
OUTSIDE, SHOULD = "outside", "should"
REASONS: dict[str, dict] = {
    "product_not_found": {"feeds": ("Inventory", "Product Stories"), "sort": OUTSIDE,
                          "rx": re.compile(r"^Product not found, record ignored"),
                          "words": "name items that aren't active products in eCat",
                          "code": "inventory_importer.rb:113-118; importer.rb:353-361"},
    "not_active_product": {"feeds": ("Sales Data", "Customer Favorites"), "sort": OUTSIDE,
                           "rx": re.compile(r"^Base item code .* does not match an active product"),
                           "words": "are for items that aren't active products in eCat",
                           "code": "sales_data_importer.rb:193-205"},
    "related_item": {"feeds": ("Products",), "sort": OUTSIDE,
                     "rx": re.compile(r"^Related item: .*not found"),
                     "words": "link a related item that isn't a product in eCat",
                     "code": "product_importer_lib/validators.rb:185; transforms.rb:26"},
    "supplement_not_found": {"feeds": ("Product Supplements",), "sort": OUTSIDE,
                             "rx": re.compile(r"not found$"),
                             "words": "update an item that isn't in the catalog",
                             "code": "product_supplement_importer.rb:17-23"},
    "bill_to_unknown": {"feeds": ("Sales Data", "Customer Favorites"), "sort": SHOULD,
                        "rx": re.compile(r"^BillToCode \((.*)\) is invalid"),
                        "words": "name a customer code eCat doesn't have",
                        "code": "sales_data_importer.rb:207-225"},
}
OUTSIDE_REASONS = tuple(k for k, v in REASONS.items() if v["sort"] == OUTSIDE)
UNSORTED = re.compile(r"^\"?(-?\d+|-N) more rows with invalid products")
UNITS = {"active_products_with_stock_row": "active products had stock", "sales_rows": "sales lines loaded"}
MEANS = {"Sales Data": "Fewer of your sales lines are in eCat than when you confirmed, so reps see less sales history.",
         "Inventory": "Fewer of your products have stock in eCat than when it was confirmed."}
LOADED_WORDS = {
    "active_products_with_stock_row": "{value:,} of your {of:,} active products had stock",
    "sales_rows": "{value:,} sales lines loaded, for {customers_with_sales:,} of your {customers:,} customers",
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
            f["latest"] = {"at": at, "by_reason": by_reason, "codes": codes, "unsorted": unsorted,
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
    """quiet | question | speak, with why."""
    lt = f["latest"]
    outside = sorted(r for r in lt["by_reason"] if REASONS[r]["sort"] == OUTSIDE)
    codes = sorted(c for c in lt["codes"])
    if not mark:
        return {"state": "question", "outside": outside, "codes": codes}
    new_reasons = [r for r in outside if r not in (mark.get("reasons") or [])]
    allowed = set((mark.get("codes") or {}).get("bill_to_unknown") or [])
    new_codes = [c for c in codes if c not in allowed]
    base = (mark.get("loaded") or {}).get("value")
    drop = None
    if ld and base and ld.get("metric") == (mark.get("loaded") or {}).get("metric"):
        if ld["value"] < SPEAK_UP_BELOW * base:
            drop = {"now": ld["value"], "then": base, "fell": round(100 * (base - ld["value"]) / base)}
    state = "speak" if (drop or new_reasons) else ("codes" if new_codes else "quiet")
    return {"state": state, "outside": outside, "codes": codes, "new_reasons": new_reasons, "new_codes": new_codes,
            "drop": drop, "drop_checked": bool(ld and base)}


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
    return f"the {feed.lower()} SuperCat loads for you" if ours else f"your {feed.lower()} file"


def _describe(feed: str, f: dict, ld: dict | None, ours: bool = False) -> list[str]:
    """What happened, per feed, in plain words."""
    lt = f["latest"]
    when = _when(lt["at"])
    out = []
    if feed in ("Sales Data", "Customer Favorites"):
        share = _sales_share(lt, ld)
        head = (f"Your sales file of {when} turned away {_turned_away(lt):,} lines"
                + (f", about {share}% of the file" if share is not None else ""))
        lw = _loaded_words(ld)
        out.append(head + (f"; {lw}." if lw and share is not None else "."))
        out.append(f"The log names {lt['logged']} of them: " + _reason_list(lt) + ".")
    else:
        n = lt["logged"]
        what = (f"The {feed.lower()} SuperCat loaded for you on {when}" if ours
                else f"Your {feed.lower()} file of {when}")
        out.append(f"{what} has {n:,} {'line' if n == 1 else 'lines'} that "
                   + _reason_list(lt, bare=True) + "; they load, but match nothing in your catalog."
                   if feed == "Inventory" else
                   f"{what} has {n:,} {'line' if n == 1 else 'lines'} that " + _reason_list(lt, bare=True) + ".")
        lw = _loaded_words(ld)
        if lw:
            out.append(f"On {_when(ld['at'])}, {lw}.")
    if f["loads"] > 1:
        a, b = day_range(load_ledger_ts(f["first"]), load_ledger_ts(lt["at"]))
        out.append(f"The same pattern was in {f['loads']} loads from {a} to {b}.")
    return [re.sub(r" {2,}", " ", x).strip() for x in out]


def _reason_list(lt: dict, bare: bool = False) -> str:
    parts = []
    for rid in sorted(lt["by_reason"], key=lambda r: (REASONS[r]["sort"] != OUTSIDE, r)):
        n = lt["by_reason"][rid]
        parts.append(REASONS[rid]["words"] if bare and len(lt["by_reason"]) == 1 else f"{n} {REASONS[rid]['words']}")
    return "; ".join(parts)


def _codes_line(lt: dict, codes: list[str], later: bool = False) -> str:
    n = sum(lt["codes"].get(c, 0) for c in codes)
    shown = ", ".join(codes[:8]) + (f" and {len(codes) - 8} more" if len(codes) > 8 else "")
    seen = (f"These codes come from the {lt['logged']} lines the log names; the log doesn't list the codes of the other "
            f"{lt['unsorted']:,}." if lt.get("unsorted") else "")
    return (f"The one thing to check: {n} {'line names' if n == 1 else 'lines name'} customer codes eCat doesn't have "
            f"({shown}). If those are closed accounts, that's fine; if they're live customers, they're missing from "
            f"your customers file. {seen}"
            + (" Once you've answered the question above, we ask about these codes on their own." if later else "")).strip()


def _mover(ctx: dict, feed: str) -> dict | None:
    return (ctx.get("data_in") or {}).get(feed)


def evaluate(fx: dict) -> Result:
    led = load_ledger.from_fixture(fx)
    ctx = fx.get("context") or {}
    loaded = fx.get("loaded") or {}
    feeds = sort_feeds(led)
    n_loads = len(load_ledger.per_load(led))
    if not n_loads:
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, "NOT CHECKED: no file was imported in the window, so there "
                      "were no turned-away rows to sort (evaluated 0 of 0).", audience="support")
    if not feeds:
        seen = _seen_until({ft: f for ft, f in sort_feeds(led, with_stopped=True).items() if not f.get("latest")})
        head = ("No latest load turned rows away for items outside the catalog" if seen
                else "No load turned rows away for items outside the catalog")
        res = Result(RULE_ID, VERSION, NOTHING, n_loads, n_loads,
                     " ".join([f"{head} (evaluated {n_loads} of {n_loads} loads).", *seen]), audience="support")
        return res
    judged = {ft: _judge(ft, f, _mark_for(ctx, ft), loaded.get(ft)) for ft, f in feeds.items()}
    _kylor_42a(feeds, judged, ctx)
    stopped = {ft: f for ft, f in sort_feeds(led, with_stopped=True).items() if not f.get("latest")}
    conditions = ({"sales"} if any(ft in ("Sales Data", "Customer Favorites") for ft in feeds) else set()) | (
        {"no_count"} if any(ft not in loaded for ft in feeds) else set()) | ({"found"} if feeds else set())
    res = _decide(feeds, judged, loaded, ctx, n_loads, stopped)
    res.conditions = conditions
    return res


def _kylor_42a(feeds: dict, judged: dict, ctx: dict) -> None:
    """LOCKED 42(a), for a client whose context record carries it (outside_catalog): an inventory line for an item
    outside the catalog is expected without a mark (state "kylor": counted, quiet); a line for a product the client's
    products file named and the latest products load refused should have matched (state "should": a finding); a file
    SuperCat makes goes to support, On SuperCat's side (state "ours"), never as a client question."""
    rule = ctx.get("outside")
    if not rule:
        return
    for ft, f in feeds.items():
        j, lt = judged[ft], f["latest"]
        if j["state"] not in ("question",):
            continue  # a mark already speaks for this file type (LOCKED 39)
        if ft in rule.get("quiet_feeds", []) and set(lt["by_reason"]) <= {"product_not_found"}:
            j["state"] = "should" if lt["should"] else "kylor"
        elif rule.get("ours_to_support") and _ours(ctx, ft) and not lt["codes"]:
            j["state"] = "ours"


def _seen_until(stopped: dict) -> list[str]:
    """Follow-ups item 3: the lines RV1 hands this check that its latest loads don't show."""
    out = []
    for ft in sorted(stopped):
        f = stopped[ft]
        n = f["lines"]
        out.append(f"{ft}: {n:,} {'line' if n == 1 else 'lines'} for items outside the catalog in {f['loads']} "
                   f"{'load' if f['loads'] == 1 else 'loads'}, seen until {_when(f['last_seen'])}, not in the latest "
                   "load.")
    return out


def _decide(feeds, judged, loaded, ctx, n_loads, stopped=None) -> Result:
    stopped = stopped or {}
    order = sorted(feeds, key=lambda ft: (-_turned_away(feeds[ft]["latest"]), ft))
    checked = (f"{n_loads} of {n_loads} loads; {len(feeds)} file {'type' if len(feeds) == 1 else 'types'} with rows "
               f"outside the catalog ({', '.join(order)})")
    note = ["For SuperCat support (not shown to the client):"]
    for ft in order:
        f, j, ld, mark = feeds[ft], judged[ft], loaded.get(ft), _mark_for(ctx, ft)
        lt = f["latest"]
        reasons = ", ".join(f"{r} {n}" for r, n in sorted(lt["by_reason"].items()))
        note.append(f"- {ft}: latest load {lt['at'][:16].replace('T', ' ')} UTC; logged lines by kind: {reasons}"
                    + (f"; turned away with no line: {lt['unsorted']:,} (can't be sorted: one counter takes both "
                       "kinds, sales_data_importer.rb:196-220)" if lt["unsorted"] else "")
                    + f"; loads with the pattern: {f['loads']}.")
        if ld:
            note.append(f"- {ft}: what loaded: {_loaded_words(ld)} (count read {ld.get('read')}, {ld.get('at')}).")
        else:
            note.append(f"- {ft}: what loaded: NOT CHECKED (no count read for this run).")
        if mark:
            note.append(f"- {ft}: confirmed expected ({mark.get('line', 'mark')}): kinds {', '.join(mark.get('reasons') or [])}; "
                        f"by {mark.get('who')} ({mark.get('who_role')}) on {mark.get('when')}, source {mark.get('source')}; "
                        f"count at confirmation {((mark.get('loaded') or {}).get('value')) or 'none'}.")
            if not j["drop_checked"]:
                note.append(f"- {ft}: whether what loaded fell below 90% of the count at confirmation: NOT CHECKED "
                            "(no count on the mark or none read this run).")
        mv = _mover(ctx, ft)
        if mv:
            note.append(f"- {ft}: who sends it: {mv['mover']} ({mv['line']}).")

    speak = [ft for ft in order if judged[ft]["state"] == "speak"]
    ask = [ft for ft in order if judged[ft]["state"] in ("question", "codes")]
    quiet = [ft for ft in order if judged[ft]["state"] == "quiet"]
    kylor = [ft for ft in order if judged[ft]["state"] == "kylor"]
    support = [ft for ft in order if judged[ft]["state"] in ("ours", "should")]
    rule = ctx.get("outside") or {}
    kylor_lines = []
    for ft in kylor + [x for x in support if judged[x]["state"] == "should"]:
        lt = feeds[ft]["latest"]
        n = lt["logged"] - lt["should_lines"]
        if n:
            kylor_lines.append(f"{ft}: {n:,} {'line' if n == 1 else 'lines'} in the latest load ({_when(lt['at'])}) "
                               "name items that aren't active products in eCat: expected for this client without a "
                               f"mark ({rule.get('line', 'LOCKED 42a')}); no question.")
    seen = _seen_until(stopped)
    if seen:
        note = note + [f"- {x}" for x in seen]
    if kylor_lines:
        note = note + [f"- {x}" for x in kylor_lines]

    if speak:
        return _speak(speak, feeds, judged, loaded, ctx, checked, note, n_loads, held=ask)
    if ask:
        # review round 3: a card that would cover an unconfirmed type and a confirmed one asks only about the
        # unconfirmed (LOCKED 39: quiet on a confirmed pattern). The confirmed type's new codes are held for their own
        # card, which fires once this one is answered.
        open_q = [ft for ft in ask if judged[ft]["state"] == "question"]
        held = [ft for ft in ask if judged[ft]["state"] == "codes"] if open_q else []
        if support:
            note = note + [f"- {x}" for x in _support_lines(support, feeds, judged, ctx)]
        return _question(open_q or ask, quiet, feeds, judged, loaded, ctx, checked, note, n_loads, held)
    if support:
        return _support(support, feeds, judged, ctx, checked, note, n_loads, kylor_lines + seen)
    lines = []
    for ft in quiet:
        lt, ld, mark = feeds[ft]["latest"], loaded.get(ft), _mark_for(ctx, ft)
        base = (mark.get("loaded") or {}).get("value")
        lines.append(f"{ft}: an expected pattern ({mark.get('line', 'mark')}, confirmed {mark.get('when')}): "
                     f"{_turned_away(lt):,} lines turned away in the latest load, outside the catalog; what loaded: "
                     + (f"{ld['value']:,} (at confirmation {base:,})" if ld and base else "NOT CHECKED") + ".")
    head = ("Every pattern found is one the client confirmed as expected, and what loaded holds." if lines and not kylor_lines
            else "Every line outside the catalog is one this client's record expects, and none should have matched."
            if not lines else "Every pattern found is expected for this client (confirmed, or expected without a mark), "
                              "and what loaded holds.")
    res = Result(RULE_ID, VERSION, NOTHING, n_loads, n_loads,
                 "\n".join([head, *lines, *kylor_lines, *seen, f"What we checked: {checked}."]), audience="support")
    return res


def _support_lines(support, feeds, judged, ctx) -> list[str]:
    """The lines LOCKED 42(a) sends to support: a SuperCat-made file's lines outside the catalog, and inventory lines
    for products the products file refused (they should have matched)."""
    out = []
    for ft in support:
        lt, mv = feeds[ft]["latest"], _mover(ctx, ft) or {}
        when = _when(lt["at"])
        if judged[ft]["state"] == "should":
            n, codes = lt["should_lines"], lt["should"]
            shown = ", ".join(codes[:8]) + (f" and {len(codes) - 8} more" if len(codes) > 8 else "")
            out.append(f"{ft}: {n} {'line' if n == 1 else 'lines'} in the load of {when} name products the latest "
                       f"products load refused ({shown}), so they should have matched; they keep a finding "
                       "(LOCKED 42a).")
        else:
            n = lt["logged"]
            out.append(f"{ft}: {n} {'line' if n == 1 else 'lines'} in the load of {when} "
                       + _reason_list(lt, bare=True) + f"; SuperCat makes this file ({mv.get('mover', 'the client data map')}, "
                       f"{mv.get('line', 'no line')}), so it goes to support, not to the client (LOCKED 42a).")
    return out


def _support(support, feeds, judged, ctx, checked, note, n, extra) -> Result:
    """LOCKED 42(a)'s support finding, in five parts (LOCKED 40). Where the file that should have matched is the
    client's own (the products file's mover isn't SuperCat), it is a client card instead."""
    should = [ft for ft in support if judged[ft]["state"] == "should"]
    ours_products = _ours(ctx, "Products")
    client = bool(should) and not ours_products
    happened = _support_lines(support, feeds, judged, ctx)
    parts = []
    if should:
        k = sum(feeds[ft]["latest"]["should_lines"] for ft in should)
        head = (f"{k} inventory {'line names a product' if k == 1 else 'lines name products'} the products file "
                "turned away, so no stock shows for "
                + ("it" if k == 1 else "them"))
    else:
        ft = support[0]
        head = f"The {ft.lower()} file SuperCat makes for this client names items that aren't in eCat"
    if client:
        parts = [f"[Needs action] {head}.", *happened,
                 "What it means for you: those products aren't in eCat, so reps see neither them nor their stock.",
                 "Can your team correct those products in your products file? Reply \"Done\" once it's sent again, "
                 "and we check the next load.", "Details:"]
    else:
        parts = [f"[Needs action] {head}.", *happened,
                 "What it means for the client: "
                 + ("those products aren't in eCat, so reps see neither them nor their stock."
                    if should else "the lines load nothing; the rest of the file loads."),
                 "Details:",
                 "On SuperCat's side: SuperCat's own job or build makes these files (client data map: "
                 + "; ".join(f"{ft}: {(_mover(ctx, ft) or {}).get('line', 'no line')}"
                             for ft in sorted(set(support) | ({"Products"} if should else set())))
                 + "). Support checks the products the products file turned away and the items the file names; "
                   "nothing for the client to do."]
    parts += [*extra, f"What we checked: {checked}."]
    return Result(RULE_ID, VERSION, ALERT, n, n, "\n".join(parts), note="\n".join(note),
                  audience="client" if client else "support")


def _question(ask, quiet, feeds, judged, loaded, ctx, checked, note, n, held=()) -> Result:
    big = ask[0]
    lt, ld = feeds[big]["latest"], loaded.get(big)
    only_codes = all(judged[ft]["state"] == "codes" or not judged[ft]["outside"] for ft in ask)
    if big in ("Sales Data", "Customer Favorites") and not only_codes:
        share = _sales_share(lt, ld)
        head = (f"About {share}% of your daily sales file is left out" if share is not None
                else f"Your sales file turns away {_turned_away(lt):,} lines")
        head += ". It looks expected. Confirm once and we stop asking"
    elif only_codes:
        head = f"Your {big.lower()} file names customer codes eCat doesn't have"
    else:
        head = (_cap(_file(big, _ours(ctx, big))) + " covers items that aren't in eCat. Confirm once and we "
                "stop asking")
    body = []
    for ft in ask:
        body += _describe(ft, feeds[ft], loaded.get(ft), _ours(ctx, ft))
    mixed = any(feeds[ft]["latest"]["codes"] for ft in ask)
    why = [f"Why it looks expected: {'most of the lines' if mixed else 'every line'} the log shows "
           f"{'are' if mixed else 'is'} for items that aren't active products in eCat, and the rest of the file loads."
           if not only_codes else ""]
    # review round 1: one question per card (LOCKED 1). On the pattern's card the customer codes are the one thing to
    # check, not a second question; once the pattern is confirmed, the codes get their own card (state "codes").
    codes = [(_codes_line(feeds[ft]["latest"], judged[ft]["new_codes"] if judged[ft]["state"] == "codes"
                          else judged[ft]["codes"], later=not only_codes))
             for ft in ask if (judged[ft].get("new_codes") if judged[ft]["state"] == "codes" else judged[ft]["codes"])]
    if only_codes:
        # LOCKED 43(d): one reply from the fixed set
        q = ("Are these customers closed accounts? If they are, reply \"This is expected\" and we stop asking about "
             "these codes; a new code asks again.")
    else:
        # follow-ups item 6: the reply names every file it confirms; item 10: the 10% promise only where a count was
        # read (LOCKED 41a), since a fall can't be seen without one
        names = [_file(ft, _ours(ctx, ft)) for ft in ask]
        about = ("" if len(ask) == 1 else
                 f" about {'both' if len(ask) == 2 else 'all ' + str(len(ask))}: " + _and(names))
        counted = [ft for ft in ask if loaded.get(ft)]
        if counted and len(counted) == len(ask):
            watch = "We speak up again only if what loads falls by 10% or more, or a new kind of line appears."
        elif counted:
            watch = (f"We speak up again only if what loads from {_and([_file(ft, _ours(ctx, ft)) for ft in counted])} "
                     "falls by 10% or more, or a new kind of line appears.")
        else:
            watch = "We speak up again only if a new kind of line appears."
        q = f"Is this expected? Reply \"This is expected\" and we stop asking{about}. {watch}"
    answer = "\n".join([f"[Needs a yes] {head}.", *body, q, "Details:", *[w for w in why if w], *codes,
                        *[f"Already confirmed as expected: {ft}." for ft in [*held, *quiet]],
                        f"What we checked: {checked}."])
    # review round 2: the reason for asking, by state. No mark: the confirm-once question. A mark (state "codes"): the
    # pattern was confirmed; the latest load names customer codes the mark doesn't list (Kylor, Stop 1 answer 2).
    unmarked = [ft for ft in ask if judged[ft]["state"] == "question"]
    if unmarked:
        note = note + [f"- Confirm-once question (plan/LOCKED.md item 39): no mark in the client context record for "
                       f"{', '.join(unmarked)}. A yes from the client's admin, or from SuperCat on the admin's word, is "
                       "recorded with who, when and source (LOCKED 34)."]
        # follow-ups item 6: one yes covers exactly what the card named, one mark per file type
        note = note + ["- One \"This is expected\" confirms exactly: "
                       + "; ".join(f"{ft} ({', '.join(judged[ft]['outside'])})" for ft in unmarked)
                       + ". Write one mark per file type with those kinds and nothing else; the customer codes are "
                         "never part of it."
                       + ("" if all(loaded.get(ft) for ft in unmarked) else
                          " A file with no count read can't be marked until one is read (the loader refuses a mark "
                          "without a count).")]
    for ft in ask:
        if judged[ft]["state"] != "codes":
            continue
        m = _mark_for(ctx, ft) or {}
        listed = ((m.get("codes") or {}).get("bill_to_unknown") or [])
        note = note + [f"- {ft}: the pattern is already confirmed ({m.get('line', 'mark')}; by {m.get('who')}, "
                       f"{m.get('who_role')}, on {m.get('when')}); this card asks only about the customer codes in the "
                       f"latest load that the mark doesn't list: {', '.join(judged[ft]['new_codes'])}"
                       + (f" (the mark lists {', '.join(listed)})" if listed else " (the mark lists no codes)")
                       + ". Don't ask the client to confirm the pattern again. Each code they call closed is added to "
                       "the mark, one by one (LOCKED 41(b))."]
    for ft in held:
        m = _mark_for(ctx, ft) or {}
        note = note + [f"- {ft}: the pattern is already confirmed ({m.get('line', 'mark')}; by {m.get('who')}, "
                       f"{m.get('who_role')}, on {m.get('when')}), so this card doesn't ask about it. The latest load "
                       f"names customer codes the mark doesn't list: {', '.join(judged[ft]['new_codes'])}. They are "
                       "held for their own card, after this one is answered (one question per card). Don't ask the "
                       "client to confirm the pattern again."]
    return Result(RULE_ID, VERSION, ALERT, n, n, answer, note="\n".join(note), audience="client")


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _speak(speak, feeds, judged, loaded, ctx, checked, note, n, held=()) -> Result:
    """A confirmed pattern changed: five parts (LOCKED 40)."""
    ft = speak[0]
    j, lt, ld, mark = judged[ft], feeds[ft]["latest"], loaded.get(ft), _mark_for(ctx, ft)
    mv = _mover(ctx, ft)
    ours = bool(mv and re.search(r"(?i)^supercat", mv["mover"]))
    who = "the client" if ours else "you"
    confirmed = day(load_ledger_ts(str(mark.get("when")) + "T00:00:00"))
    if j["drop"]:
        d = j["drop"]
        unit = UNITS.get((mark.get("loaded") or {}).get("metric"), "")
        head = f"What loads from {_file(ft, ours)} fell by {d['fell']}% since {'it was confirmed' if ours else 'you confirmed it'}"
        happened = (f"When {who} confirmed on {confirmed} that the lines this file turns away are expected, "
                    f"{d['then']:,} {unit}. On {_when(ld['at'])}, {_loaded_words(ld)}.")
        means = MEANS.get(ft, "Less of this file's data is in eCat than when it was confirmed.")
    else:
        rs = ", ".join(REASONS[r]["words"] for r in j["new_reasons"])
        head = _cap(_file(ft, ours)) + " has a new kind of line turned away"
        happened = (f"Since {who} confirmed this file on {confirmed}, its latest load (on {_when(lt['at'])}) has lines "
                    f"that {rs}.")
        means = "These rows didn't load, and they weren't part of what was confirmed."
    parts = [f"[Needs action] {head}.", happened, f"What it means{'' if ours else ' for you'}: {means}"]
    if not ours:
        parts.append("Can your team check the file being sent? Reply \"Done\" once it's checked, and we look at the "
                     "next load.")
        parts.append("Details:")
        if mv:
            parts.append(f"At the source: this file comes from {mv['mover']}. The change is in the file as it is made.")
    else:
        parts.append("Details:")
        parts.append(f"On SuperCat's side: SuperCat's own job makes this file (client data map: {mv['mover']}, "
                     f"{mv['line']}). Support checks the job for that day; nothing for the client to do.")
    parts.append(f"What we checked: {checked}.")
    # follow-ups item 11: one question per card, so a question held for another file type is named for support
    for h in [x for x in held if x != ft]:
        held_state = judged[h]["state"]
        note = note + [f"- Held: {h}'s " + ("confirm-once question (no mark yet)" if held_state == "question" else
                                            f"customer codes the mark doesn't list ({', '.join(judged[h]['new_codes'])})")
                       + " isn't on this card (one question per card); ask it once this finding is answered."]
    for h in [x for x in speak[1:]]:
        note = note + [f"- Held: {h} changed too ({'what loaded fell' if judged[h]['drop'] else 'a new kind of line'}); "
                       "it gets its own card once this one is answered."]
    return Result(RULE_ID, VERSION, ALERT, n, n, "\n".join(parts), note="\n".join(note),
                  audience="support" if ours else "client")
