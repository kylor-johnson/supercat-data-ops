"""The load ledger: one shared read of the import log, one row per org, load and feed.

Six checks each wrote their own read of import_events (A2, RV1, PX1, OW1, FS1, CR1), and OW1's cut-text error came
from one of them (counts taken from left(data, 6000)). This is the one read they share now, and the start of the
per-integration health record (POV order of work, item 5). How the log is written: IMPORT_BEHAVIOR.md, "What is
the same for every feed" (supercat_server 3b499ac27: one YAML block per feed, '- - <label>', lines as
[severity, "Line N: ..."], no row counts anywhere).

Columns (one row per import_events row and feed block):
    org, event_id, loaded_at, feed, fatal, refused_lines, warnings, block_chars, [block_text]
- feed: the block label ('Customers', 'Inventory', 'Portal Orders', ...).
- fatal / refused_lines / warnings: counts of ':fatal', ':error' and ':warning' lines in the block, counted
  server-side on the full text, never from cut text. refused_lines are LINES: rows, not customers or items. A check
  turns lines into customers only from a fact that names them (CR1, F53: 508 lines = 363 customers).
- block_chars: the block's full length (OW1 tells two inventory files apart by it).
- block_text: only when the check asks for it (with_text=True), uncut. Never fetched otherwise.

Limits (NEXT_SESSION_PROMPT guardrail 5): SELECT only, one org, a date window, a LIMIT on events, under 30 s. When
the LIMIT is hit, the read is partial: `Ledger.limit_hit` is set and a gap is recorded, so a check can say NOT CHECKED
for what fell outside. The SQL avoids the shapes the MCP validator rejects (CONTEXT.md, Traps): concat() and chr(10),
no '||', no '%', no regexp, no LATERAL.

Every load accounted for (fix queue row 2, 2026-11-05; plan/history/tasks/EVERY_LOAD.md): the block text, when a check asks
for it, is decoded in Python (decode_block), each message masked to its shape (mask, from the onboarding agents) and
classed as a reader skip or not (is_reader_skip), and per_load() gives one line per load. The SQL is unchanged: the
MCP validator rejects regexp, so all of this runs over the text with_text=True already fetches.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import read_guard
from facts import Registry

MAX_EVENTS = 500
SEP = "\n- - "

# One shape. Bind :org_id, :from, :to (ISO timestamps); {max_events} and {text} are filled by sql().
LEDGER_SQL = """
WITH e AS (SELECT id, created_at, data FROM import_events
           WHERE organization_id = :org_id AND created_at >= :from AND created_at < :to
           ORDER BY created_at DESC LIMIT {max_events}),
b AS (SELECT e.id AS event_id, e.created_at AS loaded_at, x.n AS block_no, x.blk
      FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n))
SELECT event_id, loaded_at, block_no, split_part(blk, chr(10), 1) AS feed,
       (length(blk) - length(replace(blk, ':fatal', ''))) / 6 AS fatal,
       (length(blk) - length(replace(blk, ':error', ''))) / 6 AS refused_lines,
       (length(blk) - length(replace(blk, ':warning', ''))) / 8 AS warnings,
       length(blk) AS block_chars{text}
FROM b WHERE block_no > 1
ORDER BY loaded_at, block_no
"""


def sql(org_id: int, date_from: str, date_to: str, *, max_events: int = MAX_EVENTS, with_text: bool = False) -> str:
    """The ledger SQL with its literals in place (the MCP takes no binds). One org; ints and ISO dates only."""
    if not isinstance(org_id, int):
        raise ValueError("org_id must be an int")
    for d in (date_from, date_to):
        if not all(c.isdigit() or c in "-:T " for c in d):
            raise ValueError(f"not an ISO timestamp: {d!r}")
    text = ",\n       blk AS block_text" if with_text else ""
    q = LEDGER_SQL.replace(":org_id", str(org_id)).replace(":from", f"'{date_from}'").replace(":to", f"'{date_to}'")
    out = q.format(max_events=int(max_events), text=text)
    read_guard.check(out, org_id, window=("import_events", "created_at"))  # one org per read, in code (row 12)
    return out


@dataclass
class Ledger:
    org: str
    rows: list[dict]
    events: int
    max_events: int = MAX_EVENTS
    window: tuple[str, str] = ("", "")
    gaps: list[str] = field(default_factory=list)

    @property
    def limit_hit(self) -> bool:
        return self.events >= self.max_events

    def feed(self, label: str) -> list[dict]:
        return sorted((r for r in self.rows if r["feed"] == label), key=lambda r: r["loaded_at"])

    def feeds(self) -> list[str]:
        return sorted({r["feed"] for r in self.rows})


def build(org: str, rows: list[dict], *, max_events: int = MAX_EVENTS, window: tuple[str, str] = ("", "")) -> Ledger:
    """A Ledger from rows (live: the SQL's rows; frozen: a fixture's 'ledger' list). Records the LIMIT gap."""
    for r in rows:
        for col in ("event_id", "loaded_at", "feed"):
            if col not in r:
                raise ValueError(f"ledger row without {col}: {r}")
    events = len({r["event_id"] for r in rows})
    led = Ledger(org, rows, events, max_events, window)
    if led.limit_hit:
        led.gaps.append(f"LIMIT hit: {events} import events read, the limit is {max_events}; loads before "
                        f"{min(r['loaded_at'] for r in rows)} are not in this read")
    return led


def coverage(led: Ledger, days: int | None = None) -> dict | None:
    """Hardening rule 1: None when the read held everything in its window; else the dates it actually covered (the
    newest events, since the SQL orders DESC before its LIMIT), its LIMIT and the window it was meant to cover. The
    check sets it on its Result (Result.cover) and common.finish() writes the line."""
    if not led.limit_hit or not led.rows:
        return None
    stamps = sorted(str(r["loaded_at"]) for r in led.rows)
    return {"read": "import-log", "from": stamps[0], "to": stamps[-1], "days": days, "limit": led.max_events,
            "rows": led.events, "unit": "loads"}


def rows_from_event(event_id, loaded_at: str, data: str, *, with_text: bool = False) -> list[dict]:
    """The SQL's rows computed in Python from one event's full text: the same split and the same counts. Used for
    frozen full-text events and to test the SQL against Python on a real read."""
    out = []
    for n, blk in enumerate(data.split(SEP), 1):
        if n == 1:
            continue
        row = {"event_id": event_id, "loaded_at": loaded_at, "feed": blk.split("\n", 1)[0],
               "fatal": blk.count(":fatal"), "refused_lines": blk.count(":error"), "warnings": blk.count(":warning"),
               "block_chars": len(blk)}
        if with_text:
            row["block_text"] = blk
            row["issues"] = issues_from_text(blk)
            row["reader_skipped"] = sum(i["rows"] for i in row["issues"] if i["skips_line"])
        out.append(row)
    return out


def first_ok_per_day(led: Ledger) -> dict[str, list[str]]:
    """FS1's view: per feed, the first load each day that had no fatal line, as 'YYYY-MM-DDTHH:MM'."""
    out: dict[str, dict[str, str]] = {}
    for r in sorted(led.rows, key=lambda r: r["loaded_at"]):
        if r.get("fatal"):
            continue
        at = str(r["loaded_at"]).replace(" ", "T")[:16]
        out.setdefault(r["feed"], {}).setdefault(at[:10], at)
    return {feed: sorted(days.values()) for feed, days in out.items()}


def summary(led: Ledger, label: str) -> dict:
    """Per-feed totals over the read: loads, accepted (no fatal), refused whole, refused lines, warnings."""
    rows = led.feed(label)
    return {"feed": label, "loads": len(rows), "accepted": sum(1 for r in rows if not r.get("fatal")),
            "refused_whole": sum(1 for r in rows if r.get("fatal")),
            "refused_lines": sum(int(r.get("refused_lines") or 0) for r in rows),
            "warnings": sum(int(r.get("warnings") or 0) for r in rows)}


def register_facts(reg: Registry, led: Ledger, label: str, *, as_of: str, prefix: str = "ledger") -> None:
    """The ledger's own facts for one feed, for a check on typed facts (source import_log, subject load)."""
    s = summary(led, label)
    period = {"as_of": as_of, **({"from": led.window[0]} if led.window[0] else {})}
    for metric, scope, value in (("total", "all", s["loads"]), ("count", "accepted", s["accepted"]),
                                 ("count", "refused_whole", s["refused_whole"])):
        reg.register(id=f"{prefix}.{scope}", value=value, subject_kind="load", subject_name=label, metric=metric,
                     scope=scope, period=period, source="import_log")


# ------------------------------------------------------------------------- views the six checks read (item 6)

def from_fixture(fx: dict) -> Ledger:
    """A frozen fixture's ledger (evals/extract/to_ledger.py wrote it)."""
    # the rerun (Stop 2): a read bound with a larger event cap says so in the header; the default is the old 500
    return build(fx.get("header", {}).get("org", "") or fx.get("org", ""), fx.get("ledger") or [],
                 max_events=int(fx.get("header", {}).get("max_events") or MAX_EVENTS))


def as_events(led: Ledger) -> list[dict]:
    """A2's and RV1's view: one entry per import event with its feed blocks as sections. A block with a fatal line
    was refused whole; a block with no fatal and no refused line is clean (warnings allowed)."""
    events: dict = {}
    for r in led.rows:
        e = events.setdefault(r["event_id"], {"event": r["event_id"], "created_at": r["loaded_at"], "sections": []})
        fatal, refused, warn = int(r["fatal"] or 0), int(r["refused_lines"] or 0), int(r["warnings"] or 0)
        e["sections"].append({"file_type": r["feed"], "fatal": fatal, "error": refused, "warning": warn,
                              "reader_skipped": reader_skipped(r),
                              "information": r.get("information", 0), "rejected_whole": fatal > 0,
                              "clean": fatal == 0 and refused == 0, "issues": r.get("issues", []),
                              "fatal_messages": r.get("fatal_messages", [])})
    return list(events.values())


def as_counts(led: Ledger, label: str) -> list[list]:
    """CR1's view: [loaded_at, fatal, refused_lines, warnings] per load of one feed."""
    return [[r["loaded_at"], r["fatal"], r["refused_lines"], r["warnings"]] for r in led.feed(label)]


def as_sizes(led: Ledger, label: str) -> list[list]:
    """OW1's view: [loaded_at, block_chars] per load of one feed."""
    return [[r["loaded_at"], r["block_chars"]] for r in led.feed(label)]


# ------------------------------------------------------------------------- every load accounted for (fix queue row 2)

SEVERITY_NAMES = ("information", "warning", "error", "fatal")
_ENTRY = re.compile(r"- :(information|warning|error|fatal)\n[ \t]+- (.*?)(?=\n[ \t]*- - (?:- )?:[a-z]+\n|\s*\Z)", re.S)
_LINE = re.compile(r"^Line (\d+):\s*")
_CODE = re.compile(r"(?:BaseItemCode|Code|SKU|ItemNumber)=([^,'\s]+)")


def _unquote(raw: str) -> str:
    """One YAML scalar as the import log writes it: 'single' ('' is a quote), "double" or plain; folded to one line."""
    s = raw.strip()
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        s = s[1:-1].replace("''", "'")
    elif len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return re.sub(r"\s+", " ", s).strip()


def decode_block(text: str) -> list[tuple[str, int | None, str]]:
    """A feed block's lines as (severity, line number or None, message without its 'Line N: ' prefix). The format:
    IMPORT_BEHAVIOR.md, 'Where it is logged' (OI:476, 489, 1729-1751). A block that is only '[]' is clean."""
    out = []
    for m in _ENTRY.finditer(text or ""):
        msg = _unquote(m.group(2))
        ln = _LINE.match(msg)
        out.append((m.group(1), int(ln.group(1)) if ln else None, msg[ln.end():] if ln else msg))
    return out


# Ported from supercat-4.0 onboarding-agents/1-ingestion/acceptance/import_log.py TEMPLATE_EXPR (origin/main 65571d8;
# the file last changed at 317eb67), Postgres regex to Python, same order: line numbers, identifiers, text after a
# data-value colon, quoted values, bare numbers, whitespace. Our messages arrive without 'Line N: ' (decode_block), so
# the first rule only matters for a message quoting another line.
_MASK = [
    (re.compile(r"Line [0-9]+"), "Line N"),
    (re.compile(r"(BaseItemCode|Code|SKU|ItemNumber)=[^,'\s]+"), r"\1=X"),
    (re.compile(r"(following text|unknown|not found|for product):.*$"), r"\1: ..."),
    (re.compile(r"'[^']*'"), "Q"),
    (re.compile(r"\b[0-9]+([.][0-9]+)?\b"), "N"),
    (re.compile(r"\s+"), " "),
]


def mask(message: str) -> str:
    """The message's shape, so the same issue on different lines, items or values counts as one pattern."""
    text = message
    for rx, repl in _MASK:
        text = rx.sub(repl, text)
    return text.strip()


# The file reader skips a line with only a :warning, and the row never reaches the importer (file_reader.rb:62-83 at
# 3b499ac27): a CSV parse error ("Illegal quoting, probably in the following text: ...", file_reader.rb:69-72; any
# other CSV error keeps Ruby's message, which ends "in line 1." because each line is parsed alone, file_reader.rb:67,
# 74; the message wording of other CSV errors is Ruby's and Inferred) or "Invalid character encoding" after line 1
# (file_reader.rb:48, 80-82).
_SKIP = [re.compile(r"^Illegal quoting\b"), re.compile(r"^Invalid character encoding$"),
         re.compile(r"(?:in line 1|\(line 1\))\.$")]


def is_reader_skip(message: str) -> bool:
    msg = _LINE.sub("", message.strip())
    return any(rx.search(msg) for rx in _SKIP)


def issues_from_text(text: str) -> list[dict]:
    """The block's warning, error and fatal lines grouped by masked pattern: rows (lines), named (distinct codes the
    lines name, when they name one), skips_line (a reader skip: the row didn't load)."""
    groups: dict[tuple, dict] = {}
    for sev, _ln, msg in decode_block(text):
        if sev == "information":
            continue
        g = groups.setdefault((sev, mask(msg)), {"severity": sev, "pattern": mask(msg), "rows": 0, "codes": set(),
                                                 "skips_line": sev == "warning" and is_reader_skip(msg)})
        g["rows"] += 1
        g["codes"] |= set(_CODE.findall(msg))
    return [{"severity": g["severity"], "pattern": g["pattern"], "rows": g["rows"],
             "named": len(g["codes"]) or None, "skips_line": g["skips_line"]} for g in groups.values()]


def reader_skipped(row: dict) -> int | None:
    """Lines the file reader skipped in this block: from the row, else from its decoded issues; None when the block
    has warnings and nothing says which they were (NOT CHECKED)."""
    if row.get("reader_skipped") is not None:
        return int(row["reader_skipped"])
    issues = row.get("issues")
    if issues is not None and (issues or not int(row.get("warnings") or 0)):
        return sum(int(i["rows"]) for i in issues if i.get("skips_line") or is_reader_skip(i["pattern"]))
    return None if int(row.get("warnings") or 0) else 0


OUTCOMES = ("clean", "warnings", "rows_refused", "refused_whole")


def outcome(row: dict) -> str:
    """One load's outcome from its own log lines. Refused whole: any fatal (file_reader.rb:30, 86-94; ARI:52-53,
    81-94). Rows refused: error lines (ARI:103-120) or lines the reader skipped. Warnings: rows saved with a warning
    (ARI:116). Clean: no warning, error or fatal line."""
    if int(row.get("fatal") or 0):
        return "refused_whole"
    if int(row.get("refused_lines") or 0) or (reader_skipped(row) or 0):
        return "rows_refused"
    if int(row.get("warnings") or 0):
        return "warnings"
    return "clean"


def per_load(led: Ledger) -> list[dict]:
    """One line per load, every feed: the outcome, its counts, and per pattern whether it is new or recurring. A
    pattern's first_seen is its first load in this read; 'new' only when the feed has an earlier load in the read
    without it (a pattern in the read's first load may be older: before_window). in_every_load: the pattern's final
    count of loads equals the feed's loads in the read, and that is more than one (review of Stop 2, 2026-11-05)."""
    rows = sorted(led.rows, key=lambda r: (str(r["loaded_at"]), r.get("block_no", 0)))
    by_feed: dict[str, list[dict]] = {}
    for r in rows:
        by_feed.setdefault(r["feed"], []).append(r)
    out = []
    for feed, loads in by_feed.items():
        seen: dict[str, dict] = {}
        for k, r in enumerate(loads):
            patterns = []
            for i in r.get("issues") or []:
                key = mask(i["pattern"])
                s = seen.setdefault(key, {"first_seen": r["loaded_at"], "first_index": k, "loads_with": 0})
                s["loads_with"] += 1
                patterns.append({"severity": i["severity"], "pattern": i["pattern"], "key": key, "lines": i["rows"],
                                 "named": i.get("named"), "skips_line": bool(i.get("skips_line") or
                                                                             is_reader_skip(i["pattern"])),
                                 "first_seen": s["first_seen"], "loads_with": s["loads_with"],
                                 "new": s["first_index"] == k and k > 0, "before_window": s["first_index"] == 0})
            skipped = reader_skipped(r)
            out.append({"event_id": r["event_id"], "loaded_at": r["loaded_at"], "feed": feed, "outcome": outcome(r),
                        "fatal": int(r.get("fatal") or 0), "refused_lines": int(r.get("refused_lines") or 0),
                        "reader_skipped": skipped,
                        "warnings": (int(r.get("warnings") or 0) - skipped) if skipped is not None else None,
                        "fatal_messages": r.get("fatal_messages", []), "patterns": patterns,
                        "loads_of_feed": len(loads), "load_index": k})
        for x in out:  # in_every_load: the pattern is in every load of this feed in the read, and the read has more than one
            if x["feed"] != feed:
                continue
            for p in x["patterns"]:
                p["in_every_load"] = len(loads) > 1 and seen[p["key"]]["loads_with"] == len(loads)
    return sorted(out, key=lambda x: (str(x["loaded_at"]), x["feed"]))
