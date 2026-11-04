"""BC-DO-11 · Customers the client sent that did not load (rule CR1). Plan: plan/BEHAVIOR_CONTRACTS.md, BC-DO-11.

Serves the wipe guard (POV order of work, item 1; the F21 runbook's open "flag missing customers"; HelpScout #15344,
where F21 reported missing customers on 2026-10-14). Kylor 2026-11-03: start from loads that actually refused rows,
never from a diff of the customer list (an account left out of a file can be on purpose; a refused row never is).
Blast radius: every customer the importer refuses is off every rep's iPad, and orders for it cannot be written or
pushed, until a file loads it; a file whose every row is refused leaves the org with no customers at all.

How a customers load lands (Verified, supercat_server origin/master 314cafcf0, Importer::CustomerImporter):
- The file is read into temporary tables. A row that fails a check (a price code that is not a price level, a
  validation such as a 2-letter country or a 25-character last name) is logged as ':error' with its line and skipped
  (import_customer returns nil).
- Only a ':fatal' (a required column missing from the header) stops the load before anything changes.
- Otherwise the org's customers are deleted (Customer.where(organization:).delete_all, cascading to ship-tos) and the
  rows that survived are copied in: a full replace with no floor. So a file whose every row is refused loads zero
  customers and deletes the existing list, with no fatal.
- import_events keeps each load's error and warning lines, never a row count; customers keeps only the last load.

Real cases (reads 2026-11-03): F51 (Business Central, a load every 2 hours) refused one customer on 33 loads in a row,
Oct 23 22:33 to Oct 26 16:34, and refused 12 files whole (address columns missing), which changed nothing. F53 and F54
loaded files whose every row was refused during onboarding (country 'USA'; price code 'net'). F22 refused 4 rows on
Sep 16 and loaded them 2 minutes later. F21's two loads in 90 days were clean.

Judgment. The latest accepted load (no fatal) decides. Refused rows / (refused + customers now) at WIPE_SHARE or more:
client card at once (reps see almost no customers). Fewer: client card once the same refusals have held for
PERSIST_HOURS (from the first accepted load of the current run with refused rows to the time of the read);
before that NOT CHECKED, support only. No refused row in the latest accepted load: nothing to report, support only,
with earlier refusal runs and whole-file refusals in the note. Warnings (unknown columns) never decide.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, fill, internal_note, plural, template

RULE_ID = "CR1"
VERSION = "0.2"
CONTRACT = "BC-DO-11"
QUESTION = "Did every customer we sent load?"
WINDOW_DAYS = 90
MAX_LOADS = 500
WIPE_SHARE = 0.5
PERSIST_HOURS = 24
SHOW_CUSTOMERS = 8

# One org per read; bind :org_id. (1) every customers load in the window with its line counts, measured on the full
# text server-side (never left(): OW1's lesson); (2) the full customers block of the latest load with no fatal line;
# (3) customers now. The 2026-11-03 reads are kept as run in the private raw/live_2026-11-03/wipe_guard/.
_BLOCK = ("substr(data, strpos(data, '- - Customers'), coalesce(nullif(strpos(substr(data, strpos(data, '- - Customers') + 1), "
          "chr(10) || '- - '), 0), length(data) - strpos(data, '- - Customers') + 1))")
LIVE_SQL_LOADS = f"""
WITH b AS (SELECT created_at AS at, {_BLOCK} AS blk FROM import_events
           WHERE organization_id = :org_id AND created_at > now() - interval '{WINDOW_DAYS} days'
             AND strpos(data, '- - Customers') > 0)
SELECT at, (length(blk) - length(replace(blk, ':fatal', ''))) / 6 AS fatal,
       (length(blk) - length(replace(blk, ':error', ''))) / 6 AS error,
       (length(blk) - length(replace(blk, ':warning', ''))) / 8 AS warning
FROM b ORDER BY at DESC LIMIT {MAX_LOADS}
"""
LIVE_SQL_LATEST = f"""
SELECT created_at, {_BLOCK} AS blk FROM import_events
WHERE organization_id = :org_id AND created_at > now() - interval '{WINDOW_DAYS} days'
  AND strpos(data, '- - Customers') > 0 AND strpos({_BLOCK}, ':fatal') = 0
ORDER BY created_at DESC LIMIT 1
"""
LIVE_SQL_COUNT = "SELECT count(*) AS customers_now FROM customers WHERE organization_id = :org_id"

# Refusal messages, in the importer's words, to plain words for the admin. Unknown messages go to support only.
KINDS = [
    ("price_code", re.compile(r"Default price code '+([^']*)'+ must be a valid price level code")),
    ("country", re.compile(r"(?:Billing|Shipping) country (\S+) is not a valid ISO-3166")),
    ("last_name_long", re.compile(r"Buyer last name is too long")),
    ("first_name_long", re.compile(r"Buyer first name is too long")),
    ("email", re.compile(r"Buyer email is invalid")),
    ("dup_code", re.compile(r"Code has already been taken")),
    ("state_blank", re.compile(r"(?:Billing|Shipping) state can't be blank")),
    ("shortname_long", re.compile(r"Shortname is too long")),
    ("fields", re.compile(r"Number of fields different than header")),
]
_CUST = re.compile(r"Customer #\s*=\s*(\S+)")


def kinds_of(message: str) -> list[tuple[str, str]]:
    """[(kind, value)] for one refusal line; ('other', '') when no known message matches."""
    found = []
    for kind, rx in KINDS:
        m = rx.search(message)
        if m:
            found.append((kind, m.group(1) if m.groups() else ""))
    return found or [("other", "")]


def parse_block(text: str) -> list[str]:
    """The ':error' messages of one customers block (live reads; fixtures carry the messages)."""
    flat = text.replace("\\n", "\n")
    return [re.sub(r"\s+", " ", m) for m in re.findall(r":error\n\s+- '(.*?)'\n(?=\s+- - |$)", flat + "\n", re.S)]


def _m(at: str) -> str:
    """A load time to the minute, as shown: '2026-10-23 22:33'."""
    return at[:16].replace("T", " ")


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s[:19])


def _hours(a: str, b: str) -> float:
    return (_t(b) - _t(a)).total_seconds() / 3600


def runs(loads: list[list]) -> list[dict]:
    """Runs of consecutive accepted loads with refused rows (whole-file refusals in between change nothing)."""
    out, cur = [], None
    for at, fatal, error, _w in loads:
        if fatal:
            continue
        if error:
            if cur is None:
                cur = {"start": at, "end": at, "loads": 0, "max": 0}
            cur.update(end=at, loads=cur["loads"] + 1, max=max(cur["max"], error))
        elif cur is not None:
            cur["loaded_at"] = at
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def classify(fx: dict) -> dict:
    loads = sorted(fx.get("loads") or [])
    as_of = fx["as_of"]
    accepted = [x for x in loads if not x[1]]
    whole = [x for x in loads if x[1]]
    last = accepted[-1] if accepted else None
    refused = int(last[2]) if last else 0
    now = int(fx.get("customers_now") or 0)
    share = refused / (refused + now) if refused else 0.0
    rs = runs(loads)
    current = rs[-1] if rs and last and rs[-1]["end"] == last[0] and "loaded_at" not in rs[-1] else None
    held = _hours(current["start"], as_of) if current else 0.0  # refused since the run began, still refused now
    after = [x for x in whole if last and x[0] > last[0]]
    return {"loads": loads, "accepted": accepted, "whole": whole, "last": last, "refused": refused, "now": now,
            "share": share, "runs": rs, "current": current, "held": held, "whole_after": after}


def _day(at: str) -> str:
    d = _t(at)
    return f"{d:%B} {d.day}"


def _day_y(at: str) -> str:
    d = _t(at)
    return f"{d:%B} {d.day}, {d.year}"


def _list(xs: list[str]) -> str:
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def evaluate(fx: dict) -> Result:
    c = classify(fx)
    loads, last, refused, now = c["loads"], c["last"], c["refused"], c["now"]
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    msgs = list(fx.get("latest_refused") or [])
    names = fx.get("customers") or {}
    source, schedule = fx.get("source") or "", fx.get("schedule") or ""
    feed = bool(source)
    upd, upds = ("update", "updates") if feed else ("file", "files")

    # Per refused line: its customer (if named) and its problems in plain words.
    per: list[tuple[str, list[tuple[str, str]]]] = []
    for m in msgs:
        cust = _CUST.search(m)
        per.append((cust.group(1) if cust else "", kinds_of(m)))
    numbered = bool(msgs) and len(msgs) == refused and all(n for n, _k in per)
    lost = len({n for n, _k in per}) if numbered else refused
    share = lost / (lost + now) if lost else 0.0
    count: dict[tuple[str, str], set] = {}
    for i, (n, ks) in enumerate(per):
        for k in ks:
            count.setdefault(k, set()).add(n or i)
    main = max(count, key=lambda k: len(count[k])) if count else ("other", "")
    extras = [k for k in count if k != main]
    one = lost == 1 and numbered

    def why(kind, value, key="why"):
        table = T(key)
        return fill(table.get(kind, table["other"]), {"value": value})[0]

    first_num = per[0][0] if per else ""
    cust = {"number": first_num, "name": names.get(first_num, ""),
            "label": names.get(first_num) or (f"Customer #{first_num}" if first_num else "A customer")}
    facts: dict = {
        "window": WINDOW_DAYS, "loads": len(loads), "accepted": len(c["accepted"]), "whole": len(c["whole"]),
        "were": plural(len(c["whole"]), "was", "were"),
        "first": _m(loads[0][0]) if loads else "", "last": _m(loads[-1][0]) if loads else "",
        "first_day": _day(loads[0][0]) if loads else "", "last_day": _day_y(loads[-1][0]) if loads else "",
        "now": f"{now:,}", "lost": f"{lost:,}", "sent": f"{lost + now:,}", "refused_rows": f"{refused:,}",
        "rows": plural(refused, "row", "rows"), "custs": plural(lost, "customer", "customers"),
        "last_ok": _m(last[0]) if last else "", "last_ok_day": _day(last[0]) if last else "",
        "file_day": _day(last[0]) if last else "", "case": fx.get("case", "none named"),
        "share": f"{round(100 * share)}", "source": source, "schedule": schedule, "upd": upd, "cust": cust,
        "them": "it" if one else "them", "it_label": cust["label"] if one else "each of them",
        "it_they": "it" if one else "they", "is_are": "is" if one else "are"}
    facts["whole_part"] = " " + fill(T("whole_part"), facts)[0] if c["whole"] else ""
    facts["upd_label"] = f"update from {source}" if feed else "customers file"
    same_day = bool(loads) and loads[0][0][:10] == loads[-1][0][:10]
    facts["between"] = fill(T("between_one") if same_day else T("between"), facts)[0]
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    base = [f"customers loads {len(loads)}; accepted {len(c['accepted'])}; turned away whole {len(c['whole'])}; "
            f"rows skipped in the latest accepted load {refused} ({lost} {'customers' if numbered or not refused else 'rows'}); "
            f"customers now {now}; share {share:.3f}; held {c['held']:.1f} h"]

    def note(extra: list[str]) -> str:
        lines = [T("note_mechanism"), F("note_loads")]
        for r in c["runs"]:
            facts["run"] = {"start": _m(r["start"]), "end": _m(r["end"]), "n": r["loads"], "max": r["max"],
                            "loads": plural(r["loads"], "load", "loads"),
                            "loaded": _m(r["loaded_at"]) if r.get("loaded_at") else "not yet"}
            lines.append(F("note_run"))
        if c["whole"]:
            facts["whole_dates"] = ", ".join(_m(x[0]) for x in c["whole"][-6:])
            lines.append(F("note_whole"))
        if fx.get("price_levels"):
            lines.append(fill(T("note_price_levels"), {"levels": ", ".join(k for k, _n in fx["price_levels"])})[0])
        lines += extra + [F("note_case"), T("note_not_checked")]
        return internal_note(CONTRACT, lines)

    if not loads:
        answer = card2("not_checked", F("s_head_no_loads"), happened=[T("s_no_loads")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, base, [], note([]), "support")
    checked = F("checked_feed") if feed else F("checked_file")
    if last is None:
        answer = card2("nothing", F("s_head_all_whole"), happened=[F("s_all_whole")], checked=checked)
        return Result(RULE_ID, VERSION, NOTHING, len(loads), len(loads), answer, base, [], note([T("note_a2")]), "support")

    # The list of customers on the card: named customers with their problem; the whole file in one line otherwise.
    def rows_for(kinds: list, cap: int = SHOW_CUSTOMERS) -> list[str]:
        out = []
        for k in kinds:
            ns = [n for n, ks in per if k in ks and n]
            if not ns:
                facts["n"], facts["why"] = len(count[k]), why(*k)
                out.append(F("row_all"))
                continue
            seen = list(dict.fromkeys(ns))
            if len(seen) > cap and k == main:
                facts["n"], facts["why"] = len(seen), why(*k)
                out.append(F("row_all"))
                continue
            for n in seen[:cap]:
                facts["row"] = {"number": n, "name": names.get(n, ""), "why": why(*k)}
                out.append(F("row") if names.get(n) else F("row_unnamed"))
            if len(seen) > cap:
                facts["more"] = {"n": len(seen) - cap}
                out.append(F("more_rows"))
        return out

    kind, value = main
    if refused and (share >= WIPE_SHARE or c["held"] >= PERSIST_HOURS):
        facts["why"], facts["why_all"] = why(kind, value), why(kind, value, "why_all")
        if share >= WIPE_SHARE:
            head = F("head_none") if now == 0 else F("head_most")
            line = fill(T("line_wipe") if now == 0 else T("line_most"), facts)[0]
        else:
            facts["since_day"] = _day(c["current"]["start"])
            head = F("head_one") if one else F("head_some")
            line = fill(T("line_feed") if feed else T("line_file"), facts)[0]
        q, step_t, wd = T("q"), T("steps"), T("we_do")
        facts["value"] = value
        if feed:
            question = fill(q["feed"], facts)[0]
            facts["fix"] = T("fix").get(kind, T("fix")["other"])
            steps = [fill(x, facts)[0] for x in step_t["feed"]]
            if not one:
                steps.insert(2, step_t["feed_many"])
            we_do, tail = None, [F("cant_do"), F("fine_feed")]
        else:
            short = [k for k in extras if k[0] == "shortname_long"]
            if kind == "country":
                steps = [fill(x, facts)[0] for x in step_t["country"]]
                if short:
                    steps.append(fill(step_t["shortname"], {"n": len({n for n, ks in per if short[0] in ks})})[0])
                facts["also"] = " " + fill(wd["also_short"], {"n": len({n for n, ks in per if short[0] in ks})})[0] if short else ""
                question, we_do = fill(q["country"], facts)[0], [fill(wd["country"], facts)[0]]
            elif kind == "price_code":
                levels = ", ".join(f'{k} ({n})' for k, n in fx.get("price_levels") or []) or "see Products → Price Levels"
                facts["levels"] = levels
                steps = [fill(x, facts)[0] for x in step_t["price_code"]]
                question, we_do = fill(q["price_code"], facts)[0], [fill(wd["price_code"], facts)[0]]
            else:
                steps = list(step_t["file"])
                question, we_do = fill(q["file"], facts)[0], [fill(wd["file"], facts)[0]]
            steps += [step_t["upload"], step_t["check"]]
            tail = None
        found = rows_for([main] + extras)
        answer = card3("alert", head, line, question, found_title=T("found_title"), found=found, self_serve=steps,
                       we_do=we_do, tail=tail, checked=checked)
        outcome, audience = ALERT, "client"
        extra = [F("note_wipe")] if share >= WIPE_SHARE else [fill(T("note_held"), {"since": _m(c["current"]["start"])})[0]]
    elif refused:
        r = c["current"]
        facts.update(from_day=_day(r["start"]) if r else facts["file_day"], since_day=_day(r["start"]) if r else facts["file_day"],
                     run_n=f'{r["loads"]} {plural(r["loads"], upd, upds)}' if r else f"1 {upd}",
                     deadline=_day((_t(r["start"] if r else last[0]) + timedelta(hours=PERSIST_HOURS)).isoformat()))
        answer = card2("not_checked", F("s_head_fresh") if one else F("s_head_fresh_many"), happened=[F("s_fresh")],
                       found=rows_for([main] + extras),
                       checked=checked)
        outcome, audience = NOT_CHECKED, "support"
        extra = [fill(T("note_fresh"), {"since": _m(r["start"] if r else last[0])})[0]]
    else:
        happened = [F("s_clean")]
        for r in c["runs"]:
            many = r["max"] > 1
            facts["run"] = {"n": r["loads"], "upds": plural(r["loads"], upd, upds), "start_day": _day(r["start"]),
                            "end_day": _day(r["end"]), "max": r["max"], "custs": plural(r["max"], "customer", "customers"),
                            "loaded_day": _day(r["loaded_at"]) if r.get("loaded_at") else "",
                            "they": "they" if many else "it", "they_have": "they have" if many else "it has",
                            "are": "are" if many else "is"}
            if r.get("loaded_at"):
                mins = round((_t(r["loaded_at"]) - _t(r["end"])).total_seconds() / 60)
                facts["run"]["gap"] = f"{mins} {plural(mins, 'minute', 'minutes')}" if mins < 120 else f"{round(mins / 60)} hours"
                after = T("s_after_next") if r["loads"] == 1 else T("s_after_loaded")
            else:
                after = T("s_after_open")
            facts["run"]["after"] = fill(after, facts)[0]
            happened.append(F("s_past_run_one") if r["loads"] == 1 else F("s_past_run"))
        if c["whole_after"]:
            cols = fx.get("whole_missing") or []
            facts["whole_day"] = _day(c["whole_after"][-1][0])
            facts["cols"], facts["col_noun"] = (_list(cols), plural(len(cols), "column", "columns")) if cols else ("", "")
            happened.append(F("s_whole_after") if cols else F("s_whole_after_nocols"))
        answer = card2("nothing", F("s_head_clean"), happened=happened, checked=checked)
        outcome, audience, extra = NOTHING, "support", []

    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    n_eval = len(c["accepted"]) if outcome != NOT_CHECKED else 0
    return Result(RULE_ID, VERSION, outcome, n_eval, len(loads), answer, base, [], note(extra), audience)
