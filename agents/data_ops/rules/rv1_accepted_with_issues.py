"""RV1 · Accepted with issues, flag for review (Kylor's decision 1, 2026-10-27). Meaning lines: RULES.md, RV1.

A2 alerts on a file rejected whole (fatal). Everything else that came back with refused rows
(error) or warnings is not an alert: it is a review item. Issues are grouped by file type and
by message pattern (the message with its codes and line numbers taken out), so an issue that
repeats across files shows once with its count. Repeats usually mean a setup mismatch, such as
a field configured in the Admin Console that the file does not carry. A reviewer approves an
expected pattern once; approved patterns are counted, never flagged again.

Lane: internal_ops until D6 (who sends the files) is answered; then also customer_product.
"""

from __future__ import annotations

import re

import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, day_range, parse_ts

RULE_ID = "RV1"
VERSION = "0.1"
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


def evaluate(fx: dict) -> Result:
    events = sorted(load_ledger.as_events(load_ledger.from_fixture(fx)), key=lambda e: e["created_at"])
    total = len(events)
    days = fx["header"].get("window_days", LOOKBACK_DAYS)
    if total == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            f"NOT CHECKED: no data file was imported in the last {days} days, so there was nothing "
            "to review (evaluated 0 of 0).",
        )

    approved = {(a["file_type"], a["pattern"]) for a in fx.get("approved", [])}
    files_of_type: dict[str, int] = {}
    groups: dict[tuple, dict] = {}
    for e in events:
        ts = parse_ts(e["created_at"])
        for s in e.get("sections", []):
            ft = s["file_type"]
            files_of_type[ft] = files_of_type.get(ft, 0) + 1
            if s.get("rejected_whole"):
                continue  # A2's alert, not a review item
            for issue in s.get("issues", []):
                if issue["severity"] not in SEVERITIES:
                    continue
                key = (ft, issue["severity"], issue["pattern"])
                g = groups.setdefault(key, {"files": 0, "rows": 0, "first": ts, "last": ts})
                g["files"] += 1
                g["rows"] += issue["rows"]
                g["first"], g["last"] = min(g["first"], ts), max(g["last"], ts)

    items, approved_rows = [], 0
    for (ft, sev, pat), g in groups.items():
        if (ft, pat) in approved:
            approved_rows += g["rows"]
            continue
        items.append({"file_type": ft, "severity": sev, "pattern": pat, "files": g["files"],
                      "rows": g["rows"], "repeating": g["files"] >= RECURRING_FILES,
                      "first": g["first"].isoformat(), "last": g["last"].isoformat(),
                      "status": "needs review"})

    approved_note = (f"; {approved_rows} rows matched issues approved earlier and are not flagged"
                     if approved_rows else "")
    if not items:
        return Result(
            RULE_ID, VERSION, NOTHING, total, total,
            f"Nothing to review: evaluated {total} of {total} imports in the last {days} days, "
            f"none accepted with refused rows or warnings left to review{approved_note}.",
        )

    sentences = []
    for ft in sorted({i["file_type"] for i in items}, key=lambda t: -sum(i["rows"] for i in items if i["file_type"] == t)):
        mine = sorted((i for i in items if i["file_type"] == ft), key=lambda i: (-i["files"], -i["rows"]))
        refused = sum(i["rows"] for i in mine if i["severity"] == "error")
        warned = sum(i["rows"] for i in mine if i["severity"] == "warning")
        counts = ", ".join(t for t in (f"{refused} rows refused" if refused else "",
                                        f"{warned} warnings" if warned else "") if t)
        flagged = _files_flagged(events, ft, approved)
        top = "; ".join(
            f"\"{label(i['pattern'])}\" {'in ' + str(i['files']) + ' files' if i['repeating'] else 'in 1 file'}"
            f" ({i['rows']} {'rows' if i['severity'] == 'error' else 'warnings'})"
            for i in mine[:SHOWN_PER_TYPE]
        )
        more = f", and {len(mine) - SHOWN_PER_TYPE} more" if len(mine) > SHOWN_PER_TYPE else ""
        sentences.append(f"{ft}: {flagged} of {files_of_type[ft]} files, {counts}. Most frequent: {top}{more}.")

    first, last = day_range(min(parse_ts(i["first"]) for i in items), max(parse_ts(i["last"]) for i in items))
    n_files = sum(_files_flagged(events, ft, approved) for ft in {i["file_type"] for i in items})
    answer = (
        f"For review: {n_files} accepted files from {first} to {last} had refused rows or warnings "
        f"(evaluated {total} of {total} imports in the last {days} days{approved_note}). "
        + " ".join(sentences)
        + " None was rejected whole. Approve an issue once it is expected and it will not be flagged again."
    )
    return Result(RULE_ID, VERSION, ALERT, total, total, answer,
                  [f"{len(items)} review items, {sum(i['repeating'] for i in items)} repeating"], items)


def _files_flagged(events: list[dict], file_type: str, approved: set) -> int:
    n = 0
    for e in events:
        for s in e.get("sections", []):
            if s["file_type"] != file_type or s.get("rejected_whole"):
                continue
            if any(i["severity"] in SEVERITIES and (file_type, i["pattern"]) not in approved
                   for i in s.get("issues", [])):
                n += 1
    return n
