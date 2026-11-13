"""A2 · Rejected file, no recovery (case DO-06). Meaning lines: RULES.md, A2.

import_events.data is serialized, so the live read fetches raw rows and this module
decodes them (extractor: evals/extract/do06_extract.rb). Fixtures hold the decoded
sections: one per file type in each import event.
"""

from __future__ import annotations

from datetime import timedelta

import load_ledger
from common import sentence_shape, ALERT, NOT_CHECKED, NOTHING, Result, day, day_range, parse_ts, times

RULE_ID = "A2"
VERSION = "0.3"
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
    kind = {ALERT: "alert", NOTHING: "nothing"}.get(res.outcome, "not_checked")
    res.answer = sentence_shape(  # PLAIN_OUTPUT (LOCKED 45b)
        kind, res.answer,
        "Nothing in a skipped file came in, so eCat kept what it had: whatever that file changed isn't on the iPad "
        "until a good one comes. If the client asks why something didn't update, look here." if res.outcome == ALERT
        else "",
        "Ask whoever makes the file (the client, or SuperCat if it's our job) why it came through that way, and have "
        "a good file sent." if res.outcome == ALERT else "",
        head="eCat skipped a file whole and no good one followed" if res.outcome == ALERT else "")
    return res


def _null_files(led) -> list[tuple]:
    """(file type, when, the next clean load of that type or None) for each load refused whole whose header was the word
    'null' ("Field name null is unknown", the log's own words; LOCKED 35). Needs the block text: without it, none."""
    rows = sorted(led.rows, key=lambda r: str(r["loaded_at"]))
    out = []
    for r in rows:
        if int(r.get("fatal") or 0) and "Field name null is unknown" in (r.get("block_text") or ""):
            ts = parse_ts(str(r["loaded_at"])[:19])
            nxt = next((parse_ts(str(x["loaded_at"])[:19]) for x in rows if x["feed"] == r["feed"]
                        and str(x["loaded_at"]) > str(r["loaded_at"]) and not int(x.get("fatal") or 0)), None)
            out.append((r["feed"], ts, nxt))
    return out


def _evaluate(fx: dict, led) -> Result:
    events = sorted(load_ledger.as_events(led), key=lambda e: e["created_at"])
    as_of = parse_ts(fx["header"]["as_of"].split(" ")[0].rstrip("Z"))
    total = len(events)
    if total == 0:
        return Result(
            RULE_ID, VERSION, NOT_CHECKED, 0, 0,
            "NOT CHECKED: no data file came in during the period, so there was nothing to "
            "look at (evaluated 0 of 0).",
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

    nulls = _null_files(led)
    if alerts or nulls:
        sentences = []
        for file_type, n, unrecovered, d1, d2 in alerts:
            first, last = day_range(min(unrecovered), max(unrecovered))
            when = f"on {day(unrecovered[0])}" if len(unrecovered) == 1 else f"from {first} to {last}"
            sentences.append(
                f"eCat skipped your {file_type} file whole {times(len(unrecovered))} {when}, and no "
                f"good {file_type} file came within 24 hours of any of them (evaluated {n} of "
                f"{total} imports, the {file_type} ones, from {day(d1, year=False)} to {day(d2, year=False)})."
            )
        for file_type, ts, nxt in nulls:  # LOCKED 35 (class L): a file holding only 'null' is a finding, never clean
            after = (f" The next {file_type} file came in at {nxt.strftime('%H:%M')} UTC." if nxt and nxt.date() == ts.date()
                     else f" The next {file_type} file came in on {day(nxt)} at {nxt.strftime('%H:%M')} UTC." if nxt
                     else f" No {file_type} file has come in since.")
            sentences.append(f"1 {file_type} file was skipped whole by eCat on {day(ts)} at {ts.strftime('%H:%M')} "
                             f"UTC: its only field was 'null'.{after}")
        if not alerts:
            n_eval = len({t for ft, _, _ in nulls for t, _ in by_type.get(ft, [])})
            res = Result(RULE_ID, VERSION, ALERT, n_eval, total,
                         " ".join(sentences) + f" What we checked: {n_eval} of {total}.", audience="support")
            res.note = "\n".join(["For SuperCat support (not shown to the client):",
                                  *[f"- A {ft} file whose only field was 'null' was refused whole on {day(ts)} at "
                                    f"{ts.strftime('%H:%M')} UTC; nothing in it loaded. Why the file held 'null': NOT "
                                    "CHECKED (it is built on the sender's side)." for ft, ts, _ in nulls]])
            return res
        n_eval = sum(a[1] for a in alerts)
        return Result(RULE_ID, VERSION, ALERT, n_eval, total, " ".join(sentences))

    if quiet:
        file_type, n, _, _, _ = quiet[0]
        others = "" if len(quiet) == 1 else f" and {len(quiet) - 1} other kinds of file"
        return Result(
            RULE_ID, VERSION, NOTHING, n, total,
            f"Nothing to report for {file_type} files{others} (evaluated {n} of {total} imports "
            f"(the {file_type} ones)): every file eCat skipped had a good one within 24 hours.",
        )

    return Result(
        RULE_ID, VERSION, NOTHING, total, total,
        f"Nothing to report: eCat skipped no file whole (evaluated {total} of {total} imports).",
    )
