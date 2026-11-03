"""BC-DO-09 · A feed that loads every day stopped (rule FS1). Plan: plan/CONNECTOR_HEALTH.md.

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

from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, check_banned, day, fill, internal_note, parse_ts, plural,
                    template)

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
LIVE_SQL = """
WITH b AS (SELECT ie.created_at, split_part(x, chr(10), 1) AS label, position(':fatal' in x) > 0 AS fatal
           FROM import_events ie CROSS JOIN unnest(regexp_split_to_array(ie.data, chr(10) || '- - ')) AS x
           WHERE ie.organization_id = :org_id AND ie.created_at >= :from AND ie.created_at < :to AND x <> '---'),
d AS (SELECT label, created_at::date AS day, min(created_at) AS first_at FROM b WHERE NOT fatal GROUP BY 1, 2)
SELECT label, count(*) AS days, string_agg(to_char(first_at, 'YYYY-MM-DD"T"HH24:MI'), ',' ORDER BY first_at) AS firsts
FROM d GROUP BY label LIMIT 50
"""


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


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
    feeds = fx.get("firsts") or {}
    judged = {k: judge(v, as_of) for k, v in feeds.items()}
    watched = {k: j for k, j in judged.items() if j["watched"]}
    stopped = {k: j for k, j in watched.items() if j["missed"] >= MISSED_TO_FLAG}
    others = sorted(k for k in judged if k not in watched)
    facts: dict = {"feeds": {"watched": len(watched), "total": len(judged), "names": _and(sorted(watched)) if watched else "",
                             "others_note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    if others:
        facts["feeds"].update({"others": len(others), "others_names": _and(others),
                               "others_is": plural(len(others), "loads", "load"),
                               "others_watch": plural(len(others), "isn't watched", "aren't watched")})
        facts["feeds"]["others_note"] = " " + F("others_note")
    base = [f"watched {len(watched)} of {len(judged)} file types; stopped {len(stopped)}"]
    if not watched:
        answer = card2("not_checked", T("headline_none"), happened=[T("happened_none")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, len(judged), answer, base, audience="support")
    checked = F("checked")
    if not stopped:
        late = {k: j for k, j in watched.items() if j["missed"] == 1}
        if late:
            facts["late"] = {"names": _and(sorted(late)), "is": plural(len(late), "is", "are"),
                             "last": day(min(j["last"] for j in late.values()))}
        answer = card2("nothing", T("headline_late" if late else "headline_nothing"),
                       happened=[F("happened_late") if late else F("happened_nothing")],
                       checked=checked)
        return Result(RULE_ID, VERSION, NOTHING, len(watched), len(judged), answer, base, audience="support")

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
    return Result(RULE_ID, VERSION, ALERT, len(watched), len(judged), answer, base, [], note, "support")
