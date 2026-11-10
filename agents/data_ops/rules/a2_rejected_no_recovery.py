"""A2 · Rejected file, no recovery (case DO-06). Meaning lines: RULES.md, A2.

import_events.data is serialized, so the live read fetches raw rows and this module
decodes them (extractor: evals/extract/do06_extract.rb). Fixtures hold the decoded
sections: one per file type in each import event.
"""

from __future__ import annotations

from datetime import timedelta

import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, day, day_range, parse_ts, times

RULE_ID = "A2"
VERSION = "0.2"
QUESTION = "Did the data files I sent load?"
RECOVERY = timedelta(hours=24)

# The live read, one org per run. Bind :org_id. Decoding happens in evaluate().
# v0.2: window 30 days (was 8), the same read RV1 uses. Accepted files with refused rows or
# warnings are RV1 review items, never A2 alerts (Kylor's decision 1, 2026-10-27).
# Foundation item 6 (2026-11-04): the import-log read is the shared load ledger (rules/load_ledger.py, one SQL shape).
# Window 30 days; the decoded fatal lines need the block text. Was: SELECT id, created_at, data (the whole text).
LIVE_SQL_WINDOW_DAYS = 30
LIVE_SQL = load_ledger.LEDGER_SQL  # load_ledger.sql(org_id, now-30d, now, with_text=True)


def evaluate(fx: dict) -> Result:
    led = load_ledger.from_fixture(fx)
    res = _evaluate(fx, led)
    res.cover = load_ledger.coverage(led, LIVE_SQL_WINDOW_DAYS)  # hardening rule 1: a capped read names its dates
    return res


def _evaluate(fx: dict, led) -> Result:
    events = sorted(load_ledger.as_events(led), key=lambda e: e["created_at"])
    as_of = parse_ts(fx["header"]["as_of"].split(" ")[0].rstrip("Z"))
    total = len(events)
    if total == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            "NOT CHECKED: no data file was imported in the window, so there was nothing to "
            "check (evaluated 0 of 0).",
        )

    by_type: dict[str, list[tuple]] = {}
    for e in events:
        ts = parse_ts(e["created_at"])
        for s in e.get("sections", []):
            by_type.setdefault(s["file_type"], []).append((ts, s))

    alerts, quiet = [], []
    for file_type, rows in by_type.items():
        rejections = [ts for ts, s in rows if s["rejected_whole"]]
        if not rejections:
            continue
        unrecovered = [
            ts for ts in rejections
            if as_of - ts >= RECOVERY
            and not any(s["clean"] and ts < t <= ts + RECOVERY for t, s in rows)
        ]
        n = len({t for t, _ in rows})
        dates = [t for t, _ in rows]
        (alerts if unrecovered else quiet).append((file_type, n, unrecovered, min(dates), max(dates)))

    if alerts:
        sentences = []
        for file_type, n, unrecovered, d1, d2 in alerts:
            first, last = day_range(min(unrecovered), max(unrecovered))
            when = f"on {day(unrecovered[0])}" if len(unrecovered) == 1 else f"from {first} to {last}"
            sentences.append(
                f"Your {file_type} file was rejected in full {times(len(unrecovered))} {when}, and no "
                f"clean {file_type} file arrived within 24 hours of any of them (evaluated {n} of "
                f"{total} imports, the {file_type} ones, from {day(d1, year=False)} to {day(d2, year=False)})."
            )
        n_eval = sum(a[1] for a in alerts)
        return Result(RULE_ID, VERSION, ALERT, n_eval, total, " ".join(sentences))

    if quiet:
        file_type, n, _, _, _ = quiet[0]
        others = "" if len(quiet) == 1 else f" and {len(quiet) - 1} other file types"
        return Result(
            RULE_ID, VERSION, NOTHING, n, total,
            f"Nothing to report for {file_type} files{others}: evaluated {n} of {total} imports "
            f"(the {file_type} ones), none found without a clean file within 24 hours.",
        )

    return Result(
        RULE_ID, VERSION, NOTHING, total, total,
        f"Nothing to report: evaluated {total} of {total} imports, none refused whole.",
    )
