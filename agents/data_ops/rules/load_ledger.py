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
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    return q.format(max_events=int(max_events), text=text)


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
    return build(fx.get("header", {}).get("org", "") or fx.get("org", ""), fx.get("ledger") or [])


def as_events(led: Ledger) -> list[dict]:
    """A2's and RV1's view: one entry per import event with its feed blocks as sections. A block with a fatal line
    was refused whole; a block with no fatal and no refused line is clean (warnings allowed)."""
    events: dict = {}
    for r in led.rows:
        e = events.setdefault(r["event_id"], {"event": r["event_id"], "created_at": r["loaded_at"], "sections": []})
        fatal, refused, warn = int(r["fatal"] or 0), int(r["refused_lines"] or 0), int(r["warnings"] or 0)
        e["sections"].append({"file_type": r["feed"], "fatal": fatal, "error": refused, "warning": warn,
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
