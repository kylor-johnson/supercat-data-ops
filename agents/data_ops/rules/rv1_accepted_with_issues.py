"""RV1 · Accepted with issues, flag for review (Kylor's decision 1, 2026-10-27). Meaning lines: RULES.md, RV1.

A2 alerts on a file rejected whole (fatal). Everything else that came back with refused rows
(error) or warnings is not an alert: it is a review item. Issues are grouped by file type and
by message pattern (the message with its codes and line numbers taken out), so an issue that
repeats across files shows once with its count. Repeats usually mean a setup mismatch, such as
a field configured in the Admin Console that the file does not carry. A reviewer approves an
expected pattern once; approved patterns are counted, never flagged again.

Lane: internal_ops until D6 (who sends the files) is answered; then also customer_product.

v0.2 (fix queue row 2, every load accounted for; plan/history/tasks/EVERY_LOAD.md, 2026-11-05):
- one line per load, every feed, in the support note (load_ledger.per_load): clean, warnings that skip nothing, rows
  refused, refused whole (A2's tier; A2 keeps its own alert), each pattern recurring or new;
- a pattern in every load of a feed is counted per load (items each load names), not as the total of its lines: the
  answer leaves its line total out (the note keeps each load's lines);
- lines the file reader skipped for bad quoting or encoding are counted apart, as rows that didn't load
  (file_reader.rb:62-83 at 3b499ac27);
- an unknown header is named as a column skipped in every row (importer.rb:128-131 keeps the name,
  transformer.rb:262-270 sets nothing for it); the importer's own column is named only where the server names it;
- grouped by the onboarding agents' mask (load_ledger.mask); on typed facts with the claim check (rules/facts.py,
  rules/claim_check.py); support only (Skill 1's open question, its recommendation).

v0.3 (main track step 5, plan/LOCKED.md item 39): the messages CO1 sorts (rules/confirm_once.py REASONS: items
outside the catalog, and a sales line's unknown customer code) are counted here but no longer raised; CO1 asks the
confirm-once question or stays quiet under a mark.
"""

from __future__ import annotations

import re

import claim_check
import confirm_once
import load_ledger
from common import shape, ALERT, NOT_CHECKED, NOTHING, Result, day, day_range, internal_note, parse_ts
from facts import Registry

RULE_ID = "RV1"
VERSION = "0.5"
CONTRACT = "BC-DO-03"
AUDIENCE = "support"  # Skill 1: a recurring unknown item is support only; nothing reaches a client (no alert channel)
QUESTION = "Which accepted files need a review?"
LANE = "internal_ops"
LOOKBACK_DAYS = 30
RECURRING_FILES = 2  # a pattern in this many files or more is marked as repeating
SEVERITIES = ("error", "warning")  # information (image lists, halted jobs) is never flagged
SHOWN_PER_TYPE = 2

# Same read as A2 (import_events, one org), over 30 days; decoding as in extract/rv1_decode.rb.
# Foundation item 6 (2026-11-04): the import-log read is the shared load ledger (rules/load_ledger.py, one SQL shape).
# Window LOOKBACK_DAYS; the issue patterns are decoded from the block text (extract/rv1_decode.rb).
LIVE_SQL = load_ledger.LEDGER_SQL  # load_ledger.sql(org_id, now-LOOKBACK_DAYS, now, with_text=True)

_STRIP = [
    (re.compile(r"\s+"), " "),
    (re.compile(r"^Line \d+:\s*"), ""),
    (re.compile(r"Item not found: .*?(?= File:|$)"), "Item not found: <code>"),
    (re.compile(r"\s*File: \S+"), ""),
    (re.compile(r"\s*Line no: \d+"), ""),
    (re.compile(r"Customer # = .*$"), "Customer # = <code>"),
    (re.compile(r"BaseItemCode=\S+"), "BaseItemCode=<code>"),
    (re.compile(r"item: '[^']*'"), "item: <code>"),
    (re.compile(r"^error=\s*"), ""),
]


def pattern(message: str) -> str:
    """The message with its codes and line numbers taken out."""
    text = message.strip()
    for rx, repl in _STRIP:
        text = rx.sub(repl, text).strip()
    return text


_LABEL = [
    (re.compile(r":\s*\.\.\.$"), ""),  # a masked data value ('following text: ...')
    (re.compile(r"^Validation failed: "), ""),
    (re.compile(r":? ?Customer # = <code>$"), ""),
    (re.compile(r",? ?BaseItemCode=<code>$"), ""),
    (re.compile(r": <code>"), ""),
    (re.compile(r" <code>"), ""),
    (re.compile(r"[.,]+$"), ""),
]


def label(pat: str) -> str:
    """The pattern as a reviewer reads it: 'Billing state can't be blank', 'Item not found'."""
    text = pat
    for rx, repl in _LABEL:
        text = rx.sub(repl, text).strip()
    return text


# Items a warning names, per load: only where the message names one item per line and says it isn't in the catalog
# (inventory_importer.rb:113-118: "Product not found, record ignored." for a BaseItemCode with no product; the row is
# saved). Counted per load, from the ledger's distinct codes when the text was read, else its lines (reads of
# 2026-11-05: distinct codes equal lines at F21 and F15).
ITEM_LABELS = {"Product not found, record ignored": "aren't in your catalog"}
UNKNOWN_FIELD = re.compile(r"^Field name (.+?) is unknown\.?$")
# The importer's own column for an unknown header, only where the server names it: upc_value is the products field
# (product_importer.rb:50, labelled 'UPC Value' in custom_field.rb:78) and support's answer in #15406 (rename UPC).
IMPORTER_COLUMN = {"upc": "upc_value"}
PER_LOAD_STEADY = 0.01  # an earlier stretch counts as one range while its per-load counts stay within 1% of each other
SERVER = "supercat_server 3b499ac27"


class _Typed:
    """The run's typed facts (rules/facts.py) and the claims that cite them (rules/claim_check.py)."""

    def __init__(self, as_of: str) -> None:
        self.reg, self.as_of = Registry(), as_of

    def fact(self, fid: str, value, kind: str = "load", metric: str = "count", scope: str = "all",
             source: str = "import_log") -> str:
        if fid not in self.reg:
            self.reg.register(id=fid, value=value, subject_kind=kind, subject_name="", metric=metric, scope=scope,
                              period={"as_of": self.as_of}, source=source)
        return fid

    def at(self, ts) -> str:
        return self.fact(f"at.{ts.isoformat()}", ts.isoformat(), metric="loaded_at")


class _S:
    """One sentence: text written next to the facts it cites."""

    def __init__(self, typed: _Typed, about: str = "load") -> None:
        self.t, self.parts, self.cites, self.about = typed, [], [], about

    def w(self, text: str) -> "_S":
        self.parts.append(text)
        return self

    def n(self, fid: str, value, **kw) -> "_S":
        self.cites.append(self.t.fact(fid, value, **kw))
        self.parts.append(f"{value}")
        return self

    def cite(self, *fids: str) -> "_S":
        self.cites += list(fids)
        return self

    def date(self, text: str, *stamps) -> "_S":
        self.cites += [self.t.at(s) for s in stamps]
        self.parts.append(text)
        return self

    @property
    def text(self) -> str:
        return "".join(self.parts)

    def claim(self) -> claim_check.Claim:
        return claim_check.Claim(self.text, {"kind": self.about}, list(dict.fromkeys(self.cites)))


def _as_of(fx: dict) -> str:
    return str(fx["header"].get("as_of") or fx.get("as_of")).split(" ")[0].rstrip("Z")


def _hm(ts) -> str:
    return f"{ts.hour}:{ts.minute:02d}"


def _when(ts) -> str:
    return f"{ts:%b} {ts.day} {_hm(ts)}"


def _span(a, b) -> str:
    """'October 15 to 28' or 'October 30 to November 2'."""
    return f"{day(a, year=False)} to {b.day if (a.year, a.month) == (b.year, b.month) else day(b, year=False)}"


def _daily(stamps: list) -> bool:
    return len(stamps) > 1 and all(20 * 3600 <= (b - a).total_seconds() <= 28 * 3600 for a, b in zip(stamps, stamps[1:]))


def _per_load_clause(s: _S, ft: str, key: str, verb: str, series: list[tuple]) -> None:
    """The item count per load for a pattern in every load of the feed: one count when every load had it, else the
    latest steady run and the stretch before it."""
    vals = [v for _ts, v in series]
    if len(set(vals)) == 1:
        s.about = "item"
        s.w(": ").n(f"{ft}.{key}.items_per_load", vals[0], kind="item", scope="per_load").w(f" items that {verb}, in every one of the ")
        s.n(f"{ft}.loads", len(series)).w(" loads, one issue repeating")
        return
    k = len(series) - 1
    while k > 0 and vals[k - 1] == vals[-1]:
        k -= 1
    run = series[k:]
    if len(run) < 2:
        s.about = "item"
        s.w(": between ").n(f"{ft}.{key}.items_min", min(vals), kind="item", scope="per_load").w(" and ")
        s.n(f"{ft}.{key}.items_max", max(vals), kind="item", scope="per_load").w(f" items in each load {verb}")
        return
    each = "each daily load" if _daily([ts for ts, _v in run]) else "each load"
    s.about = "item"
    s.w(": ").n(f"{ft}.{key}.items_per_load", vals[-1], kind="item", scope="per_load").w(f" items in {each} since ")
    s.date(day(run[0][0], year=False), run[0][0]).w(f" {verb}")
    j = k
    while j > 0:
        window = vals[j - 1:k]
        if max(window) - min(window) > PER_LOAD_STEADY * max(window):
            break
        j -= 1
    before = series[j:k]
    if len(before) >= 2:
        lo, hi = min(v for _t, v in before), max(v for _t, v in before)
        per = "a day" if _daily([ts for ts, _v in before]) else "a load"
        s.w(" (").n(f"{ft}.{key}.items_before_min", lo, kind="item", scope="per_load").w(" to ")
        s.n(f"{ft}.{key}.items_before_max", hi, kind="item", scope="per_load").w(f" {per} from ")
        s.date(_span(before[0][0], before[-1][0]), before[0][0], before[-1][0]).w(")")


def evaluate(fx: dict) -> Result:
    led = load_ledger.from_fixture(fx)
    days = fx["header"].get("window_days", LOOKBACK_DAYS)
    res = _evaluate(fx, led, days)
    res.cover = load_ledger.coverage(led, days)  # hardening rule 1: a capped read says which dates it covered
    return res


def _span_words(s: "_S", led, days: int, t_days: str) -> "_S":
    """'in the last 30 days', or, when the read hit its LIMIT, the dates it actually covered (hardening rule 1)."""
    cov = load_ledger.coverage(led, days)
    if not cov:
        return s.w(" imports in the last ").cite(t_days).w(f"{days} days")
    a, b = parse_ts(cov["from"]), parse_ts(cov["to"])
    first, last = day_range(a, b)
    # follow-ups item 13: "not 30 days" cites the window fact, so the claim check keeps the sentence
    return s.w(" imports, which cover ").date(first, a).w(" to ").date(last, b).cite(t_days).w(f", not {days} days")


def _evaluate(fx: dict, led, days: int) -> Result:
    events = sorted(load_ledger.as_events(led), key=lambda e: e["created_at"])
    lines = load_ledger.per_load(led)
    total = len(events)
    typed = _Typed(_as_of(fx))
    t_total = typed.fact("imports.evaluated", total)
    t_days = typed.fact("window.days", days, metric="window_days")

    if total == 0:
        s = _S(typed).w("No data file came in during the last ").n("window.days", days, metric="window_days")
        s.w(" days, so there was nothing to look at (").n("imports.evaluated", 0).w(" of ").cite(t_total).w("0 imports).")
        return _finish(Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, s.text), typed, [("sentence", [s.claim()])], [])

    approved = {(a["file_type"], a["pattern"]) for a in fx.get("approved", [])}
    files_of_type: dict[str, int] = {}
    loads_of_type: dict[str, list] = {}
    groups: dict[tuple, dict] = {}
    owned_rows, owned_types = 0, set()
    for e in events:
        ts = parse_ts(e["created_at"])
        for sec in e.get("sections", []):
            ft = sec["file_type"]
            files_of_type[ft] = files_of_type.get(ft, 0) + 1
            loads_of_type.setdefault(ft, []).append(ts)
            if sec.get("rejected_whole"):
                continue  # A2's alert, not a review item
            for issue in sec.get("issues", []):
                if issue["severity"] not in SEVERITIES:
                    continue
                if confirm_once.owns(ft, issue["pattern"]):  # v0.3: CO1 sorts these (LOCKED 39); counted, not raised
                    owned_rows += issue["rows"]
                    owned_types.add(ft)
                    continue
                key = (ft, issue["severity"], load_ledger.mask(issue["pattern"]))
                g = groups.setdefault(key, {"files": 0, "rows": 0, "first": ts, "last": ts, "pattern": issue["pattern"],
                                            "skips": issue["severity"] == "warning" and bool(
                                                issue.get("skips_line") or load_ledger.is_reader_skip(issue["pattern"])),
                                            "series": []})
                g["files"] += 1
                g["rows"] += issue["rows"]
                g["series"].append((ts, issue.get("named") or issue["rows"]))
                g["first"], g["last"] = min(g["first"], ts), max(g["last"], ts)

    items, approved_rows = [], 0
    for (ft, sev, key), g in groups.items():
        if (ft, g["pattern"]) in approved:
            approved_rows += g["rows"]
            continue
        items.append({"file_type": ft, "severity": sev, "pattern": g["pattern"], "key": key, "files": g["files"],
                      "rows": g["rows"], "repeating": g["files"] >= RECURRING_FILES, "skips_line": g["skips"],
                      "every_load": g["files"] == files_of_type[ft] and g["files"] >= RECURRING_FILES,
                      "series": g["series"], "first": g["first"].isoformat(), "last": g["last"].isoformat(),
                      "status": "needs review"})

    note = _note(lines, typed)
    t_appr = typed.fact("rows.approved", approved_rows, metric="refused_lines", scope="approved")
    t_owned = typed.fact("rows.outside_catalog", owned_rows, metric="refused_lines", scope="outside_catalog")

    def owned_clause(x: _S) -> None:
        if owned_rows:
            x.w(" ").cite(t_owned).w(f"{owned_rows} {'line' if owned_rows == 1 else 'lines'} for items that aren't the "
                                     f"client's products in eCat ({', '.join(sorted(owned_types))}) "
                                     f"{'is' if owned_rows == 1 else 'are'} counted on their own, not here.")
    if not items:
        s = _S(typed).w("No file came in with a line eCat skipped or warned on that needs a look: ").cite(t_total)
        s.w(f"{total} of ").w(f"{total}")
        _span_words(s, led, days, t_days).w(".")
        if approved_rows:
            s.cite(t_appr).w(f" {approved_rows} rows matched issues the client already called expected.")
        owned_clause(s)
        res = Result(RULE_ID, VERSION, NOTHING, total, total, s.text)
        return _finish(res, typed, [("sentence", [s.claim()])], note)

    parts = []
    # review item from the live run (round 1): tied types sort by name, so a rerun prints the same order every time
    by_type = sorted({i["file_type"] for i in items}, key=lambda ft: (-sum(i["rows"] for i in items if i["file_type"] == ft), ft))
    for ft in by_type:
        mine = sorted((i for i in items if i["file_type"] == ft), key=lambda i: (-i["files"], -i["rows"]))
        for i in mine:  # counted per load (items each load names), so its line total stays out of the answer
            i["per_load"] = bool(ITEM_LABELS.get(label(i["pattern"]))) and i["every_load"]
        totalled = [i for i in mine if not i["per_load"]]
        refused = sum(i["rows"] for i in totalled if i["severity"] == "error")
        skipped = sum(i["rows"] for i in totalled if i["skips_line"])
        warned = sum(i["rows"] for i in totalled if i["severity"] == "warning" and not i["skips_line"])
        flagged = _files_flagged(events, ft, approved)
        s = _S(typed).w(f"{ft}: ").n(f"{ft}.files_flagged", flagged).w(" of ").n(f"{ft}.files", files_of_type[ft]).w(" files")
        counts = []
        if refused:
            counts.append(("rows_refused", refused, " row skipped" if refused == 1 else " rows skipped", "refused_lines",
                           "refused"))
        if skipped:
            why = _skip_reason(mine)
            counts.append(("lines_skipped", skipped, (" line skipped" if skipped == 1 else " lines skipped") +
                           f" ({why}: {'its row' if skipped == 1 else 'their rows'} didn't come in)", "refused_lines",
                           "reader_skipped"))
        if warned:
            counts.append(("warnings", warned, " warnings", "warning_lines", "warned"))
        for k, (name, value, words, metric, scope) in enumerate(counts):
            s.w(", ").n(f"{ft}.{name}", value, metric=metric, scope=scope).w(words)
        s.w(". Most frequent: ")
        for k, i in enumerate(mine[:SHOWN_PER_TYPE]):
            lab = label(i["pattern"])
            unit = ("lines skipped" if i["rows"] != 1 else "line skipped") if i["skips_line"] else (
                ("rows" if i["rows"] != 1 else "row") if i["severity"] == "error" else
                ("warnings" if i["rows"] != 1 else "warning"))
            s.w("; " if k else "").w(f"\"{lab}\" ").cite(typed.fact(f"{ft}.{i['key']}.label", lab, kind="feed",
                metric="refusal_line" if i["severity"] == "error" else "warning_line"))
            s.w("in ").n(f"{ft}.{i['key']}.files", i["files"]).w(" files" if i["repeating"] else " file")
            if i["per_load"]:
                _per_load_clause(s, ft, i["key"], ITEM_LABELS[lab], sorted(i["series"]))
                continue
            s.w(" (").n(f"{ft}.{i['key']}.lines", i["rows"], metric="refused_lines" if i["severity"] == "error" or i["skips_line"]
                       else "warning_lines", scope="reader_skipped" if i["skips_line"] else i["severity"]).w(f" {unit})")
        if len(mine) > SHOWN_PER_TYPE:
            s.w(", and ").n(f"{ft}.patterns_more", len(mine) - SHOWN_PER_TYPE, kind="feed").w(" more")
        s.w(".")
        claims = [s.claim()]
        unknown = [UNKNOWN_FIELD.match(label(i["pattern"]) + ".") for i in mine]
        names = [m.group(1) for m in unknown if m]
        if names:
            u = _S(typed).w("A column eCat doesn't know is skipped in every row: ")
            u.cite(typed.fact("code.unknown_header", "an unknown header is kept and set on no field (importer.rb:128-131, "
                              "transformer.rb:262-270)", kind="feed", metric="code_behavior", source="server_code"))
            shown = []
            for nm in names:
                # follow-ups item 13: a field name is the log's own code ("Territory2"), cited as one
                u.cite(typed.fact(f"{ft}.unknown_field.{nm}", nm, kind="feed", metric="code"))
                col = IMPORTER_COLUMN.get(nm.strip().lower())
                if col:
                    u.cite(typed.fact(f"code.importer_column.{col}", col, kind="feed", metric="code", source="server_code"))
                shown.append(f"\"{nm}\" (eCat's name for it is \"{col}\")" if col else f"\"{nm}\"")
            u.w(", ".join(shown) + ".")
            claims.append(u.claim())
        parts.append((f"type.{ft}", claims))

    flagged_all = [i for i in items]
    first_ts = min(parse_ts(i["first"]) for i in flagged_all)
    last_ts = max(parse_ts(i["last"]) for i in flagged_all)
    first, last = day_range(first_ts, last_ts)
    n_files = sum(_files_flagged(events, ft, approved) for ft in {i["file_type"] for i in items})
    h = _S(typed).n("files.flagged", n_files).w(" file" if n_files == 1 else " files")
    if first == last:
        h.w(" on ").date(first, first_ts)
    else:
        h.w(" from ").date(first, first_ts).w(" to ").date(last, last_ts)
    h.w(" came in with lines eCat skipped or warned on")
    checked = _S(typed).w("What we checked: ").cite(t_total).w(f"{total} of {total}")
    _span_words(checked, led, days, t_days)
    close = _S(typed).w("eCat didn't skip any of these files whole.")
    if approved_rows:
        close.cite(t_appr).w(f" {approved_rows} rows matched issues the client already called expected.")
    owned_clause(close)
    # v0.4 (step 5, LOCKED 40): what it means and what to change at the source, from server code; support only
    means = _S(typed).w("Each skipped line didn't come into eCat, and the rest of each file did; a warning is on a row "
                        "that was saved. If the client asks why a product or a customer is missing, look here first.")
    # v0.5 (follow-ups item 4, LOCKED 40): whose side each flagged file is on comes from the client data map; a
    # file SuperCat's own job or build makes is corrected on SuperCat's side, never sent again by the client
    data_in = (fx.get("context") or {}).get("data_in") or {}
    ours = [ft for ft in by_type if re.match(r"(?i)supercat", (data_in.get(ft) or {}).get("mover", ""))]
    theirs = [ft for ft in by_type if ft not in ours]
    src_parts = []
    if theirs:
        source = _S(typed).w(("The client corrects each" if not ours else f"{', '.join(theirs)}: the client corrects each")
                             + " skipped row in the file where it is made, then sends the file again. A file that "
                               "replaces the whole list (customers, inventory) leaves the same rows out again until then.")
        src_parts.append(("source", [source.claim()]))
    if ours:
        o = _S(typed)
        for k, ft in enumerate(ours):
            d = data_in[ft]
            o.w(", " if k else "").w(ft).cite(
                typed.fact(f"map.{ft}.mover", d["mover"], kind="feed", metric="code", source="context_record"),
                typed.fact(f"map.{ft}.line", d["line"], kind="feed", metric="code", source="context_record"))
        o.w(": SuperCat makes " + ("this file" if len(ours) == 1 else "these files")
            + ", so support corrects the skipped rows where SuperCat builds " + ("it" if len(ours) == 1 else "them")
            + "; nothing for the client to send again.")
        src_parts.append(("ours", [o.claim()]))
    all_parts = [("headline", [h.claim()]), *parts, ("close", [close.claim()]), ("means", [means.claim()]),
                 *src_parts, ("checked", [checked.claim()])]
    res = Result(RULE_ID, VERSION, ALERT, total, total, "",
                 [f"{len(items)} review items, {sum(i['repeating'] for i in items)} repeating"],
                 [{k: v for k, v in i.items() if k != "series"} for i in items])
    return _finish(res, typed, all_parts, note)


def _skip_reason(mine: list[dict]) -> str:
    kinds = {"bad quoting" if label(i["pattern"]).startswith("Illegal quoting") else
             "bad encoding" if label(i["pattern"]).startswith("Invalid character encoding") else "a line the reader couldn't parse"
             for i in mine if i["skips_line"]}
    return " or ".join(sorted(kinds))


def _note(lines: list[dict], typed: _Typed) -> list[tuple[str, claim_check.Claim]]:
    """One line per load, every feed (fix queue row 2), for SuperCat support only."""
    if not lines:
        return []
    out = []
    first, last = parse_ts(lines[0]["loaded_at"]), parse_ts(lines[-1]["loaded_at"])
    s = _S(typed).w("One line per load: ").n("note.loads", len(lines)).w(" of ").cite("note.loads").w(f"{len(lines)} loads, ")
    s.date(_when(first), first).w(" to ").date(_when(last), last).w(". Rows sent in each file: NOT CHECKED (no row count is logged).")
    out.append(("loads", s.claim()))
    next_clean: dict[int, object] = {}
    for k, x in enumerate(lines):
        if x["outcome"] == "refused_whole":
            later = [y for y in lines[k + 1:] if y["feed"] == x["feed"] and y["outcome"] != "refused_whole"]
            next_clean[k] = parse_ts(later[0]["loaded_at"]) if later else None
    for k, x in enumerate(lines):
        ts = parse_ts(x["loaded_at"])
        fid = f"load{k}"
        s = _S(typed).date(_when(ts), ts).w(f" {x['feed']}: ")
        if x["outcome"] == "clean":
            s.w("loaded clean")
        elif x["outcome"] == "refused_whole":
            s.w("refused whole (").n(f"{fid}.fatal", x["fatal"], metric="fatal_lines").w(" fatal lines")
            if x["fatal_messages"]:
                msg = re.sub(r"^Line \d+:\s*", "", x["fatal_messages"][0])
                s.w(", first: \"").cite(typed.fact(f"{fid}.fatal_message", msg, kind="feed", metric="refusal_line")).w(f"{msg}\"")
            s.w("); nothing changed")
            nxt = next_clean.get(k)
            s.w("; no later load of this feed in the read" if nxt is None else "; the next load of this feed that wasn't refused: ")
            if nxt is not None:
                s.date(_when(nxt), nxt)
        else:
            s.w("loaded")
            if x["refused_lines"]:
                s.w("; ").n(f"{fid}.refused", x["refused_lines"], metric="refused_lines", scope="refused").w(" rows refused")
            if x["reader_skipped"]:
                s.w("; ").n(f"{fid}.skipped", x["reader_skipped"], metric="refused_lines", scope="reader_skipped")
                s.w(" lines skipped by the file reader (their rows didn't load)")
            if x["reader_skipped"] is None:
                s.w("; lines the file reader skipped: NOT CHECKED (no message text in this read)")
            if x["warnings"]:
                s.w("; ").n(f"{fid}.warnings", x["warnings"], metric="warning_lines", scope="warned").w(" warnings on rows that were saved")
        for p in x["patterns"][:SHOWN_PER_TYPE]:
            seen = parse_ts(p["first_seen"])
            s.w(f"; \"{label(p['pattern'])}\" ").cite(typed.fact(f"{x['feed']}.{p['key']}.label", label(p["pattern"]), kind="feed",
                                                                metric="refusal_line" if p["severity"] in ("error", "fatal") else "warning_line"))
            if p["new"]:
                s.w("new in this load")
            elif p["before_window"] and p.get("in_every_load"):
                s.w("in every load of this feed in the read")
            elif p["before_window"]:
                s.w("first seen when the read began")
            else:
                s.w("recurring since ").date(_when(seen), seen)
        s.w(".")
        out.append((f"load{k}", s.claim()))
    return out


def _finish(res: Result, typed: _Typed, parts: list[tuple], note: list[tuple]) -> Result:
    """The claim check over the answer and the note; a dropped part is left out of what is shown and counted."""
    card = claim_check.Card(CONTRACT, "internal", typed.as_of,
                            [claim_check.Part(n, c, n in ("headline", "sentence")) for n, c in parts])
    out = claim_check.check(card, typed.reg)
    # PLAIN_OUTPUT (LOCKED 45b): three parts for support; the counts behind them go under Proof
    txt = {p.name: [c.text for c in p.claims] for p in out.kept}
    kind = {ALERT: "alert", NOTHING: "nothing"}.get(res.outcome, "not_checked")
    if "headline" in txt:
        res.answer = shape(kind, " ".join(txt["headline"]),
                           wrong=[x for n, xs in txt.items() if n.startswith("type.") or n == "close" for x in xs],
                           matters=txt.get("means"), steps=[*txt.get("source", []), *txt.get("ours", [])],
                           proof=txt.get("checked"))
    else:
        sent = " ".join(txt.get("sentence", []))
        head, _, rest = sent.partition(": ")
        res.answer = shape(kind, head if rest else sent.rstrip("."), wrong=[rest] if rest else [])
    res.audience = AUDIENCE
    res.cards = {"card": (card, typed.reg)}
    res.claims = {"card": out.record()}
    if note:
        ncard = claim_check.Card(CONTRACT, "internal", typed.as_of,
                                 [claim_check.Part(n, [c], n == "loads") for n, c in note])
        nout = claim_check.check(ncard, typed.reg)
        res.note = internal_note(CONTRACT, [c.text for p in nout.kept for c in p.claims])
        res.cards["note"] = (ncard, typed.reg)
        res.claims["note"] = nout.record()
    return res


def _files_flagged(events: list[dict], file_type: str, approved: set) -> int:
    n = 0
    for e in events:
        for s in e.get("sections", []):
            if s["file_type"] != file_type or s.get("rejected_whole"):
                continue
            if any(i["severity"] in SEVERITIES and (file_type, i["pattern"]) not in approved
                   and not confirm_once.owns(file_type, i["pattern"]) for i in s.get("issues", [])):
                n += 1
    return n
