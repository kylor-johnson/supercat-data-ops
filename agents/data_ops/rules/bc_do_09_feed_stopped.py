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

import re

from datetime import datetime, timedelta
from statistics import median

import load_ledger
from common import (ALERT, NOT_CHECKED, NOTHING, Result, card2, card5, check_banned, day, day_range, fill, internal_note,
                    parse_ts, plural, shape, template)

RULE_ID = "FS1"
VERSION = "0.5"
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


RHYTHM_WORDS = {"nightly": "loads nightly", "daily": "loads daily", "hourly": "loads about hourly",
                "every_2_hours": "loads about every two hours", "every_15_minutes": "loads about every 15 minutes",
                "by_hand": "loads by hand", "irregular": "loads irregularly", "none": "no live feed"}


def scheduled_misses(firsts: list[str], watch_from: str, usual: str | None, as_of: datetime) -> dict:
    """A feed the client context record says loads every day (Verified), judged day by day from the day the record
    says the schedule started: each day with no accepted load, once its usual time plus SLACK_HOURS has passed."""
    runs = sorted(parse_ts(x) for x in firsts if parse_ts(x) <= as_of)
    have = {r.date() for r in runs}
    if usual:
        hh, mm = (int(x) for x in usual.split(":"))
        minutes = hh * 60 + mm
    else:
        firsts_after = [r for r in runs if r.date() >= parse_ts(watch_from).date()]
        minutes = median(r.hour * 60 + r.minute for r in firsts_after) if firsts_after else 0
    d0, missed, due_days = parse_ts(watch_from).date(), [], 0
    while True:
        due = datetime(d0.year, d0.month, d0.day) + timedelta(minutes=minutes, hours=SLACK_HOURS)
        if due > as_of:
            break
        due_days += 1
        if d0 not in have:
            missed.append(d0)
        d0 += timedelta(days=1)
    return {"missed": missed, "due": due_days, "last": runs[-1] if runs else None,
            "usual": f"{int(minutes) // 60:02d}:{int(minutes) % 60:02d}"}


def all_ok_runs(led) -> dict[str, list[datetime]]:
    """Every load with no fatal line, per feed (the gaps a missed day left: the last update before, the first after)."""
    out: dict[str, list[datetime]] = {}
    for r in led.rows:
        if not r.get("fatal"):
            out.setdefault(r["feed"], []).append(parse_ts(str(r["loaded_at"]).replace(" ", "T")[:19]))
    return {k: sorted(v) for k, v in out.items()}


def _at(t: datetime) -> str:
    return f"{day(t, year=False)} at {t:%H:%M} UTC"


NAME_WORDS = {"Customers": "customers", "Inventory": "inventory", "Portal Invoices": "Sales Portal invoices",
              "Portal Orders": "Sales Portal orders"}


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


GAP_WORDS = {  # PLAIN_OUTPUT (Stop 1 review item 1): what each missed day cost, per file, in support's words
    "Customers": "A customer added or changed after {prev} wasn't on reps' iPads until {next}.",
    "Inventory": "The iPad showed the stock from {prev} until {next}.",
    "Portal Invoices": "The Sales Portal's invoices stayed as of {prev} until {next}.",
    "Portal Orders": "The Sales Portal's order history stayed as of {prev} until {next}.",
}
GAP_OPEN = {"Customers": "No customer added or changed after {prev} has reached reps' iPads yet.",
            "Inventory": "The iPad still shows the stock from {prev}.",
            "Portal Invoices": "The Sales Portal's invoices are still as of {prev}.",
            "Portal Orders": "The Sales Portal's order history is still as of {prev}."}


def gaps(runs: list[datetime], missed: list, as_of: datetime) -> list[dict]:
    """Each stretch of missed days as one gap: the last update before it and the first after it (None if none yet)."""
    out = []
    for d0 in missed:
        start = datetime(d0.year, d0.month, d0.day)
        prev = max((r for r in runs if r < start), default=None)
        nxt = min((r for r in runs if r >= start and r <= as_of), default=None)
        if out and out[-1]["prev"] == prev and out[-1]["next"] == nxt:
            out[-1]["days"].append(d0)
        else:
            out.append({"prev": prev, "next": nxt, "days": [d0]})
    return out


def with_context(ctx: dict, feeds: dict, as_of: datetime, runs: dict | None = None) -> Result | None:
    """FS1 with the client context record: a feed the record confirms (Verified) as nightly or daily, with the day its
    schedule started, is judged on every scheduled day, so a missed night is named even when the feed loaded again
    since (L1's customers, November 2, 3 and 5). A feed the record says loads by hand, irregularly or not at all is
    never called stopped; an Inferred rhythm is not judged (NOT CHECKED). With no such feed in the record, None:
    today's rhythm rule runs. Support only; never a cause."""
    sched = {k: c for k, c in ctx.items() if c["label"] == "Verified" and c["rhythm"] in ("nightly", "daily")
             and c.get("watch_from") and k in feeds}
    if not sched:
        return None
    judged = {k: scheduled_misses(feeds[k], c["watch_from"], c.get("usual_time_utc"), as_of) for k, c in sched.items()}
    hit = {k: j for k, j in judged.items() if j["missed"]}
    others, inferred = [], False
    for k in sorted(set(feeds) | {k for k, c in ctx.items() if c["rhythm"] == "none"}):
        if k in sched:
            continue
        c = ctx.get(k)
        if c is None:
            others.append(f"{k} (not in the client context record)")
        elif c["label"] != "Verified" and c["rhythm"] in ("nightly", "daily"):
            inferred = True
            others.append(f"{k} ({RHYTHM_WORDS[c['rhythm']]} by the record, {c['label']}: NOT CHECKED)")
        else:
            others.append(f"{k} ({RHYTHM_WORDS[c['rhythm']]}, {c['line']})")
    start = min(parse_ts(c["watch_from"]) for c in sched.values())
    facts: dict = {"ctx": {"watched": len(sched), "total": len(set(feeds) | set(sched)), "from": day(start),
                           "others_note": "", "others": _and(others) if others else ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    if others:
        facts["ctx"]["others_note"] = " " + F("others_ctx").strip()
    checked = F("checked_ctx")
    base = [f"scheduled by the record {len(sched)}; with missed days {len(hit)}; "
            f"missed {sum(len(j['missed']) for j in judged.values())} of {sum(j['due'] for j in judged.values())}"]
    if not hit:
        facts["ctx"]["names"] = _and(sorted(sched))
        answer = card2("nothing", T("headline_ctx_nothing"), happened=[F("happened_ctx_nothing")], checked=checked)
        res = Result(RULE_ID, VERSION, NOTHING, len(sched), facts["ctx"]["total"], answer, base, audience="support")
        res.conditions = {"rhythm_inferred"} if inferred else set()
        return res
    runs = runs or {}
    found, matters = [], []
    for k, j in sorted(hit.items()):
        c = sched[k]
        days = [datetime.combine(d0, datetime.min.time()) for d0 in j["missed"]]
        facts["feed"] = {"name": k, "rhythm": RHYTHM_WORDS[c["rhythm"]], "line": c["line"],
                         "missed_days": _days_words([d.date() for d in days]), "last": day(j["last"]) if j["last"]
                         else "none in the read", "usual": j["usual"]}
        found.append(F("found_ctx"))
        latest = max((r for r in runs.get(k, []) if r <= as_of), default=None)
        how = (c.get("how") or "").strip()
        wrong_line = (f"{_cap(NAME_WORDS.get(k, k.lower()))}: {c['rhythm']}" + (f" ({how})" if how else "") + f", usually in by {j['usual']} UTC; "
                      f"no file came in on {_days_words(j['missed'])}."
                      + (f" The latest came in {_at(latest)}." if latest else " None has come in since."))
        hit[k]["wrong"] = wrong_line
        for g in gaps(runs.get(k, []), j["missed"], as_of):
            if g["prev"] is None:
                continue
            nm = _cap(NAME_WORDS.get(k, k.lower()))
            w = GAP_WORDS.get(k, nm + " in eCat stayed as of {prev} until {next}.")
            if g["next"] is None:
                w = GAP_OPEN.get(k, nm + " in eCat is still as of {prev}.")
            matters.append(w.format(prev=_at(g["prev"]), next=_at(g["next"]) if g["next"] else ""))
    reopened = all(j["last"] and j["last"].date() > j["missed"][-1] for j in hit.values())
    nights = sum(len(j["missed"]) for j in hit.values())
    facts["ctx"].update({"names": _and(sorted(hit)), "nights": nights,
                         "due": sum(j["due"] for k, j in judged.items() if k in hit),
                         "load": plural(len(hit), "loads", "load"),
                         "last": day(min(j["last"] for j in hit.values())) if reopened else ""})
    hows = {k: (sched[k].get("mover") or sched[k].get("how") or "") for k in hit}
    ours = bool(hows) and all(re.match(r"(?i)supercat", h) for h in hows.values())
    names = _and([NAME_WORDS.get(x, x.lower()) for x in sorted(hit)])
    n_days = len({d0 for j in hit.values() for d0 in j["missed"]})
    head = (f"{nights} nightly {'update' if nights == 1 else 'updates'} didn't come in on {n_days} "
            f"{'day' if n_days == 1 else 'days'} since {facts['ctx']['from']} ({names})"
            + (". " + ("It is" if len(hit) == 1 else "Both are" if len(hit) == 2 else "All are")
               + " coming in again" if reopened else ""))
    replace = all((sched[k].get("effect") or "") == "replace" for k in hit)
    if ours:
        fix = ["Nothing for the client to do: these are SuperCat's own jobs. Ask engineering why no file came on "
               "those days: each job's missed-run alarm and Rollbar say why."
               + (" Each run replaces the whole list, so the next run already put it right; nothing needs reloading."
                  if replace and reopened else " Check that the next run brought everything up to date.")]
    else:
        fix = ["Ask the client whether their file was sent on those days, and send it again if it wasn't."]
    matters.append(f"If the client asks about missing or old {names} on those days, start here.")
    answer = shape("alert", head, wrong=[hit[k]["wrong"] for k in sorted(hit)], matters=matters, steps=fix,
                   proof=[*found, f"What we checked: {checked}"])
    note = internal_note(CONTRACT, [T("note_trace"), T("note_ctx_cause"), T("note_check")])
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    res = Result(RULE_ID, VERSION, ALERT, len(sched), facts["ctx"]["total"], answer, base, [], note, "support")
    res.conditions = {"rhythm_inferred"} if inferred else set()
    return res


def evaluate(fx: dict) -> Result:
    """Review round 1, item 3: LOCKED 25 replaced the health record with the client context record. A run that read
    a record carries the condition 'context' (its not-checked line names the record); a run without one keeps the
    line its saved cases carry ('no_context')."""
    res = _evaluate(fx)
    res.conditions = set(res.conditions) | {"context" if fx.get("context") else "no_context"}
    if res.outcome == ALERT:  # step 4 (FUNDAMENTALS.md section 7, Skill 3): causes that leave no log row
        res.conditions.add("missed")
    return res


def _evaluate(fx: dict) -> Result:
    as_of = parse_ts(fx["as_of"])
    led = load_ledger.from_fixture(fx)
    cov = load_ledger.coverage(led, READ_DAYS)
    if cov:  # hardening rule 1: a rhythm needs the whole window; a capped read judges no feed, and calls none irregular
        return _capped(led, cov)
    feeds = load_ledger.first_ok_per_day(led)
    ctx = (fx.get("context") or {}).get("feeds")
    if ctx:  # the client context record gives each feed's rhythm (main track step 3)
        res = with_context(ctx, feeds, as_of, all_ok_runs(led))
        if res is not None:
            return res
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
    # v0.4: five parts; with no client context record, whose file it is isn't known, so that part is left out
    facts["stop"]["names_lower"] = _and(sorted(x.lower() for x in stopped))
    answer = card5("alert", F("headline"), " ".join(happened), "", happened=found, means=[F("means_stop")], ours=True,
                   checked=checked)
    lines = [T("note_trace"), T("note_check"), T("note_whose")]
    if still or later:
        lines.append(F("note_running"))
    note = internal_note(CONTRACT, lines)
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    res = Result(RULE_ID, VERSION, ALERT, len(watched), len(judged), answer, base, [], note, "support")
    res.record_extra = extra
    return res
