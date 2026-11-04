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
from datetime import datetime

from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, check_banned, fill, internal_note, plural, template

RULE_ID = "CR1"
VERSION = "0.1"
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


def evaluate(fx: dict) -> Result:
    c = classify(fx)
    loads, last, refused, now = c["loads"], c["last"], c["refused"], c["now"]
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    msgs = list(fx.get("latest_refused") or [])
    tally: dict[tuple[str, str], list[str]] = {}
    for m in msgs:
        cust = _CUST.search(m)
        for k in kinds_of(m):
            tally.setdefault(k, []).append(cust.group(1) if cust else "")
    # A customers file can hold several rows (ship-tos) per customer. Count customers when every refused line names
    # one (F53: 508 rows, 363 customers); otherwise count rows and say rows (F54's price-code lines name no customer).
    numbered = bool(msgs) and len(msgs) == refused and all(_CUST.search(m) for m in msgs)
    lost = len({_CUST.search(m).group(1) for m in msgs}) if numbered else refused
    unit = ("customer", "customers") if numbered or not refused else ("customer row", "customer rows")
    share = lost / (lost + now) if lost else 0.0
    facts: dict = {
        "window": WINDOW_DAYS, "loads": len(loads), "accepted": len(c["accepted"]), "whole": len(c["whole"]),
        "first": _m(loads[0][0]) if loads else "", "last": _m(loads[-1][0]) if loads else "",
        "now": f"{now:,}", "refused": f"{lost:,}", "sent": f"{lost + now:,}", "hours": PERSIST_HOURS,
        "refused_rows": f"{refused:,}", "last_ok": _m(last[0]) if last else "", "case": fx.get("case", "none named"),
        "share": f"{round(100 * share)}", "noun": plural(lost, *unit), "unit_many": unit[1],
        "has": plural(lost, "has", "have"), "rows": plural(refused, "row", "rows")}
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731
    base = [f"customers loads {len(loads)}; accepted {len(c['accepted'])}; refused whole {len(c['whole'])}; "
            f"refused rows in the latest accepted load {refused} ({lost} {unit[1]}); customers now {now}; share {share:.3f}; "
            f"held {c['held']:.1f} h"]

    rows, other = [], 0
    for (kind, value), custs in sorted(tally.items(), key=lambda kv: -len(kv[1])):
        if kind == "other":
            other = len(custs)
            continue
        named = list(dict.fromkeys(x for x in custs if x))
        n = len(named) if numbered else len(custs)
        facts["row"] = {"n": f"{n:,}", "noun": plural(n, *unit),
                        "what": fill(T("kinds")[kind], {"value": value})[0],
                        "which": (" (" + ", ".join(named[:SHOW_CUSTOMERS]) + (", ..." if len(named) > SHOW_CUSTOMERS else "") + ")")
                        if named else ""}
        rows.append(F("row"))
    if other:
        facts["other"] = {"n": other, "noun": plural(other, *unit)}
        rows.append(F("row_other"))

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
        if msgs and len(msgs) != refused:
            lines.append(f"Refusal lines read for the latest accepted load: {len(msgs)} of {refused}.")
        lines += extra + [F("note_case"), T("note_not_checked")]
        return internal_note(CONTRACT, lines)

    if not loads:
        answer = card2("not_checked", F("headline_no_loads"), happened=[T("happened_no_loads")], checked=F("checked_none"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, base, [], note([]), "support")
    checked = F("checked")
    if last is None:
        answer = card2("nothing", F("headline_all_whole"), happened=[F("happened_all_whole")], checked=checked)
        return Result(RULE_ID, VERSION, NOTHING, len(loads), len(loads), answer, base, [], note([T("note_a2")]), "support")

    if refused and share >= WIPE_SHARE:
        answer = card3("alert", F("v3_head_wipe"), F("v3_line_wipe"), T("v3_q"), found_title=T("found_title"), found=rows,
                       self_serve=list(T("steps")), checked=checked)
        outcome, audience, extra = ALERT, "client", [F("note_wipe")]
    elif refused and c["held"] >= PERSIST_HOURS:
        facts["since"] = _m(c["current"]["start"])
        answer = card3("alert", F("v3_head_refused"), F("v3_line_refused"), T("v3_q"), found_title=T("found_title"),
                       found=rows, self_serve=list(T("steps")), checked=checked)
        outcome, audience, extra = ALERT, "client", [F("note_held")]
    elif refused:
        facts["since"] = _m(c["current"]["start"] if c["current"] else last[0])
        answer = card2("not_checked", F("headline_fresh"), happened=[F("happened_fresh")], found=rows, checked=checked)
        outcome, audience, extra = NOT_CHECKED, "support", [F("note_fresh")]
    else:
        happened = [F("happened_clean")]
        if c["whole_after"]:
            facts["whole_after"] = _m(c["whole_after"][-1][0])
            happened.append(F("happened_whole_after"))
        answer = card2("nothing", T("headline_clean"), happened=happened, checked=checked)
        outcome, audience, extra = NOTHING, "support", []

    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    n_eval = len(c["accepted"]) if outcome != NOT_CHECKED else 0
    return Result(RULE_ID, VERSION, outcome, n_eval, len(loads), answer, base, [], note(extra), audience)
