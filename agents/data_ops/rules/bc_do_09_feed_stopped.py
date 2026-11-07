"""BC-DO-09 · A feed that loads every day stopped (rule FS1). Plan: plan/history/CONNECTOR_HEALTH.md.

A connector's only trace in Postgres is the import_events row of each file it produces (supercat_server e9ef59a:
connectors download, build the standard files and publish them into the normal import; success pings an external
snitch, failure goes to Rollbar). So a stopped connector, a stopped FTP feed and a stopped scheduled upload all look
the same: a file type that arrived every day and has not. v0.1 watches daily rhythms only:

- A file type is watched when it ran (with no fatal line) on at least 24 of the 28 days before its last run.
- Its usual time is the median first-run time of those days (UTC). A day counts as missed once that time plus
  SLACK_HOURS has passed with no run. Flag at MISSED_TO_FLAG missed days in a row (one missed night is silent).
- Irregular file types (uploads by hand, occasional files) are never called stopped; they are named as not watched.
- No watched file type: NOT CHECKED. Runs after as_of are ignored, so one fixture can be judged at several times.

Support only in v0.1 (Kylor 2026-11-03: a card reaches the client only when they can act): a missed connector run is
SuperCat's to chase. Never a cause: the card says what did not arrive and since when, never "down" or "expired".
"""

from __future__ import annotations

from datetime import datetime, timedelta
from statistics import median

import load_ledger
from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, check_banned, day, day_range, fill, internal_note,
                    parse_ts, plural, template)

RULE_ID = "FS1"
VERSION = "0.2"
CONTRACT = "BC-DO-09"
QUESTION = "Are the files that load every day still arriving?"
RHYTHM_DAYS, RHYTHM_MIN = 28, 24
SLACK_HOURS = 3
MISSED_TO_FLAG = 2

# One org per run; bind :org_id, :from (as_of minus 90 days), :to (as_of). v0.2: one import_events row holds several
# files (one '- - <Label>' block each), and a ':fatal' line stops only its own block's file (importer). So every
# block is read, and a block is a clean load unless it has a fatal line. v0.1 read only the first label of a row
# and undercounted (F28: five daily files seen as two; F44: eight as one).
# Foundation item 6 (2026-11-04): the import-log read is the shared load ledger (rules/load_ledger.py, one SQL shape).
# FS1 reads counts only (no text): load_ledger.sql(org_id, as_of-90d, as_of), then load_ledger.first_ok_per_day().
# The v0.2 read (regexp_split_to_array) is in git history.
LIVE_SQL = load_ledger.LEDGER_SQL


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


READ_DAYS = 90  # the import-log read's window (rules/run_live.py, as_of minus 90 days)


def _capped(led, cov: dict) -> Result:
    """The read hit its LIMIT: no feed is judged, none is called irregular; the dates read are named."""
    first, last = day_range(parse_ts(cov["from"]), parse_ts(cov["to"]))
    n = len(led.feeds())
    facts = {"cover": {"from": first, "to": last, "limit": f"{int(cov['limit']):,}", "days": READ_DAYS},
             "feeds": {"total": n}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    answer = card2("not_checked", F("headline_capped"), happened=[F("happened_capped")], checked=F("checked_capped"))
    base = [f"read capped at {cov['limit']} loads: {cov['from']} to {cov['to']}; judged 0 of {n} file types"]
    return Result(RULE_ID, VERSION, NOT_CHECKED, 0, n, answer, base, audience="support")


NEW_DAILY_MIN = 7  # mistake 7 (hardening): a run of daily loads this long, too short for the 24-of-28 rhythm


def _days_words(ds: list) -> str:
    """'November 2, 3 and 5'; the month is named again when it changes."""
    out, month = [], None
    for d0 in ds:
        out.append(f"{d0:%B} {d0.day}" if d0.month != month else str(d0.day))
        month = d0.month
    return _and(out)


def too_new(firsts: list[str], as_of: datetime) -> dict | None:
    """Mistake 7 (hardening): a feed the rhythm rule can't watch yet (fewer than RHYTHM_MIN days of 28) that started
    loading every day within the last RHYTHM_DAYS, kept it up for at least NEW_DAILY_MIN days, and then missed a day. Until the client context record gives each feed's
    rhythm, the support note names it as NOT CHECKED with its missed days and last load: never silence."""
    days = sorted({parse_ts(x).date() for x in firsts if parse_ts(x) <= as_of})
    if not days:
        return None
    runs, start = [], days[0]
    for a, b in zip(days, days[1:] + [None]):
        if b is None or (b - a).days != 1:
            runs.append((start, a))
            start = b
    have = set(days)
    recent = (as_of - timedelta(days=RHYTHM_DAYS)).date()
    for first, last in reversed(runs):
        if (last - first).days + 1 < NEW_DAILY_MIN:
            continue
        if first < recent:  # an old daily stretch is not a new feed: the rhythm rule had its chance at it
            return None
        missed, d0 = [], last + timedelta(days=1)
        while d0 < as_of.date():
            if d0 not in have:
                missed.append(d0)
            d0 += timedelta(days=1)
        if missed:
            return {"from": first, "to": last, "missed": missed, "last": days[-1]}
        return None
    return None


def judge(firsts: list[str], as_of: datetime) -> dict:
    runs = sorted(parse_ts(x) for x in firsts if parse_ts(x) <= as_of)
    if not runs:
        return {"watched": False}
    last = runs[-1]
    start = (last - timedelta(days=RHYTHM_DAYS - 1)).date()
    days = sorted({r.date() for r in runs if start <= r.date() <= last.date()})
    if len(days) < RHYTHM_MIN:
        return {"watched": False, "last": last}
    first_of_day = [min(r for r in runs if r.date() == d0) for d0 in days]
    usual = median(r.hour * 60 + r.minute for r in first_of_day)
    missed, d0 = 0, last.date() + timedelta(days=1)
    while True:
        due = datetime(d0.year, d0.month, d0.day) + timedelta(minutes=usual, hours=SLACK_HOURS)
        if due > as_of:
            break
        missed += 1
        d0 += timedelta(days=1)
    return {"watched": True, "last": last, "days": len(days), "usual": f"{int(usual) // 60:02d}:{int(usual) % 60:02d}",
            "missed": missed}


def evaluate(fx: dict) -> Result:
    as_of = parse_ts(fx["as_of"])
    led = load_ledger.from_fixture(fx)
    cov = load_ledger.coverage(led, READ_DAYS)
    if cov:  # hardening rule 1: a rhythm needs the whole window; a capped read judges no feed, and calls none irregular
        return _capped(led, cov)
    feeds = load_ledger.first_ok_per_day(led)
    judged = {k: judge(v, as_of) for k, v in feeds.items()}
    watched = {k: j for k, j in judged.items() if j["watched"]}
    stopped = {k: j for k, j in watched.items() if j["missed"] >= MISSED_TO_FLAG}
    others = sorted(k for k in judged if k not in watched)
    extra, new_feeds = [], set()
    for k in others:
        t = too_new(feeds[k], as_of)
        if t:
            new_feeds.add(k)
            first, last = day_range(datetime.combine(t["from"], datetime.min.time()),
                                    datetime.combine(t["to"], datetime.min.time()))
            extra.append(f"{k}: NOT CHECKED: too new to watch (loaded daily {first} to {last}, then missed "
                         f"{_days_words(t['missed'])}), last load {day(datetime.combine(t['last'], datetime.min.time()))}.")
    facts: dict = {"feeds": {"watched": len(watched), "total": len(judged), "names": _and(sorted(watched)) if watched else "",
                             "others_note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    irregular = [k for k in others if k not in new_feeds]  # a too-new daily feed is named apart, never as irregular
    if irregular:
        facts["feeds"].update({"others": len(irregular), "others_names": _and(irregular),
                               "others_is": plural(len(irregular), "loads", "load"),
                               "others_watch": plural(len(irregular), "isn't watched", "aren't watched")})
        facts["feeds"]["others_note"] = " " + F("others_note")
    base = [f"watched {len(watched)} of {len(judged)} file types; stopped {len(stopped)}"]
    if not watched:
        answer = card2("not_checked", T("headline_none"), happened=[T("happened_none")], checked=F("checked_none"))
        res = Result(RULE_ID, VERSION, NOT_CHECKED, 0, len(judged), answer, base, audience="support")
        res.record_extra = extra
        return res
    checked = F("checked")
    if not stopped:
        late = {k: j for k, j in watched.items() if j["missed"] == 1}
        if late:
            facts["late"] = {"names": _and(sorted(late)), "is": plural(len(late), "is", "are"),
                             "last": day(min(j["last"] for j in late.values()))}
        answer = card2("nothing", T("headline_late" if late else "headline_nothing"),
                       happened=[F("happened_late") if late else F("happened_nothing")],
                       checked=checked)
        res = Result(RULE_ID, VERSION, NOTHING, len(watched), len(judged), answer, base, audience="support")
        res.record_extra = extra
        return res

    found, lines = [], []
    for k, j in sorted(stopped.items()):
        facts["feed"] = {"name": k, "last": day(j["last"]), "days": j["days"], "rhythm": RHYTHM_DAYS, "usual": j["usual"],
                         "missed": j["missed"], "missed_noun": plural(j["missed"], "day", "days")}
        found.append(F("found"))
    first_stop = min(j["last"] for j in stopped.values())
    still = sorted(k for k, j in watched.items() if k not in stopped)
    later = sorted(k for k in others if any(parse_ts(x) > first_stop and parse_ts(x) <= as_of for x in feeds[k]))
    n = len(stopped)
    facts["stop"] = {"count": n, "noun": plural(n, "file type", "file types"), "names": _and(sorted(stopped)),
                     "since": day(first_stop), "have": plural(n, "has", "have")}
    happened = [F("happened")]
    if still or later:
        facts["stop"]["running"] = _and(still + later)
        happened.append(F("happened_running"))
    answer = card2("alert", F("headline"), happened=happened, found=found, checked=checked)
    lines = [T("note_trace"), T("note_check")]
    if still or later:
        lines.append(F("note_running"))
    note = internal_note(CONTRACT, lines)
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    res = Result(RULE_ID, VERSION, ALERT, len(watched), len(judged), answer, base, [], note, "support")
    res.record_extra = extra
    return res
