"""BC-DO-11 · Customers the client sent that did not load (rule CR1). Plan: plan/history/BEHAVIOR_CONTRACTS.md, BC-DO-11.

Serves the wipe guard (POV order of work, item 1; the F21 runbook's open "flag missing customers"; HelpScout #15344,
where F21 reported missing customers on 2026-10-14). Kylor 2026-11-03: start from loads that actually refused rows,
never from a diff of the customer list (an account left out of a file can be on purpose; a refused row never is).
Blast radius: every customer the importer refuses is off every rep's iPad, and orders for it cannot be written or
pushed, until a file loads it; a file whose every row is refused leaves the org with no customers at all.

How a customers load lands (Verified, supercat_server origin/master 314cafcf0, Importer::CustomerImporter):
- The file is read into temporary tables. A row that fails a check (a price code that is not a price level, a
  validation such as a 2-letter country or a 25-character last name) is logged as ':error' with its line and skipped
  (import_customer returns nil).
- A ':fatal' stops the load before anything changes: a required column missing from the header, more than 1,000
  errors, an over-long line, or any exception (re-read at 3b499ac27).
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

import checks
import claim_check
import load_ledger
from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, card3, card5, check_banned, fill, internal_note, plural, template
from facts import Registry
from typed import Book, CardFailed, Said, said  # noqa: F401 (moved to rules/typed.py, main track step 1)

RULE_ID = "CR1"
VERSION = "0.7"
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
# Foundation item 6 (2026-11-04): the import-log read is the shared load ledger (rules/load_ledger.py, one SQL shape).
# CR1: load_ledger.sql(org_id, now-WINDOW_DAYS, now) for every load's counts (as_counts(..., "Customers")), and the
# latest accepted Customers block's text (with_text=True) for the refused lines. MAX_LOADS is the ledger's LIMIT.
LIVE_SQL_LOADS = load_ledger.LEDGER_SQL
LIVE_SQL_LATEST = load_ledger.LEDGER_SQL  # with_text=True; parse_block() on the latest Customers row with fatal 0
LIVE_SQL_COUNT = "SELECT count(*) AS customers_now FROM customers WHERE organization_id = :org_id"

# Refusal messages, in the importer's words, to plain words for the admin. Unknown messages go to support only.
KINDS = [
    ("price_code", re.compile(r"Default price code '+([^']*)'+ must be a valid price level code")),
    ("price_code_blank", re.compile(r"Default price code can't be blank")),  # follow-ups item 5 (L2's saved read)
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
    loads = sorted(load_ledger.as_counts(load_ledger.from_fixture(fx), "Customers"))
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


# ------------------------------------------------------------------------- typed facts (foundation item 8, v0.3)
# Every value a card or note states is a typed fact (rules/facts.py); every part is a list of claims citing them, and
# the claim check (rules/claim_check.py) runs over both before anything is returned. A dropped optional part is left
# out and counted; a dropped required part (checks/BC-DO-11/check.yml) means no card: the finding goes to support
# with the dropped sentence named (hardening rule 2), never a pass.
COMMIT = "3b499ac27"  # supercat_server origin/master where the customers import was re-read (IMPORT_BEHAVIOR.md)
NAME_LIMIT, COUNTRY_LETTERS = 25, 2  # customer.rb length limit (short and last name); ISO-3166 2-letter code
# Template entries whose own words carry a number, and the server-code fact behind it.
STATIC = {"last_name_long": ["code.name_limit"], "shortname_long": ["code.name_limit"],
          "country": ["code.country_letters"], "steps.shortname": ["code.name_limit"],
          "we_do.also_short": ["code.name_limit"]}


def _claims(xs, kind: str, scope: str | None = None) -> list:
    about = {"kind": kind, **({"scope": scope} if scope else {})}
    return [claim_check.Claim(str(x), about, list(getattr(x, "cites", ()))) for x in xs if x]


_CHECK = None


def required_parts(reader: str) -> set:
    """Required parts for this reader ('client' or 'support'), from checks/BC-DO-11/check.yml."""
    global _CHECK
    if _CHECK is None:
        _CHECK = checks.load(checks.CHECKS / CONTRACT / "check.yml")
    return checks.required_parts(_CHECK, reader)


def checked_card(audience: str, as_of: str, parts: list[tuple], reg: Registry, reader: str = "support"):
    """Run the claim check over named parts [(name, [claims])]; drop failing parts. A dropped required part no longer
    fails the run (hardening rule 2): the returned card holds the kept parts and the caller writes for support."""
    req = required_parts(reader)
    card = claim_check.Card(CONTRACT, audience, as_of, [claim_check.Part(n, c, n in req) for n, c in parts if c])
    out = claim_check.check(card, reg)
    if out.failed:  # hardening rule 2: no raise; the caller writes the finding for support, finish() names the sentence
        card = out.kept_card(card)
    kept = {p.name: [c.text for c in p.claims] for p in out.kept}
    return card, out, kept


def evaluate(fx: dict) -> Result:
    res = _evaluate(fx)
    res.cover = load_ledger.coverage(load_ledger.from_fixture(fx), WINDOW_DAYS)  # hardening rule 1
    return res


def _evaluate(fx: dict) -> Result:
    c = classify(fx)
    loads, last, refused, now = c["loads"], c["last"], c["refused"], c["now"]
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    as_of = fx["as_of"]
    org = (fx.get("header") or {}).get("org", "")
    now_as_of = fx.get("customers_now_as_of") or as_of
    now_readable = now_as_of[:10] <= as_of[:10]  # Kylor 2026-11-04: a fact newer than the card's as-of is never quoted
    msgs = list(fx.get("latest_refused") or [])
    names = fx.get("customers") or {}
    source, schedule = fx.get("source") or "", fx.get("schedule") or ""
    feed = bool(source)
    upd, upds = ("update", "updates") if feed else ("file", "files")

    per: list[tuple[str, list[tuple[str, str]]]] = []
    for m in msgs:
        cm = _CUST.search(m)
        per.append((cm.group(1) if cm else "", kinds_of(m)))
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

    b = Book(as_of, org)
    frm = loads[0][0] if loads else None
    L = dict(kind="load", source="import_log", frm=frm)
    b.put("code.name_limit", NAME_LIMIT, kind="customer", metric="max_length", scope="validation", source="server_code",
          as_of=as_of, name="Customer")
    b.put("code.country_letters", COUNTRY_LETTERS, kind="customer", metric="code_length", scope="validation",
          source="server_code", as_of=as_of, name="Customer")
    b.put("commit", COMMIT, kind="org", metric="code", scope="server", source="server_code", name="supercat_server")
    b.put("window", WINDOW_DAYS, metric="window_days", scope="read", **{**L, "frm": None})
    b.put("loads", len(loads), metric="total", scope="all", **L)
    b.put("accepted", len(c["accepted"]), metric="count", scope="accepted", **L)
    b.put("whole", len(c["whole"]), metric="count", scope="refused_whole", **L)
    b.word("load_noun", plural(len(loads), "load", "loads"))
    b.word("were", plural(len(c["whole"]), "was", "were"))
    if loads:
        b.put("first", _m(loads[0][0]), raw=loads[0][0], fid="first_at", metric="loaded_at", scope="first", **L)
        b.put("first_day", _day(loads[0][0]), raw=loads[0][0], fid="first_at", metric="loaded_at", scope="first", **L)
        b.put("last", _m(loads[-1][0]), raw=loads[-1][0], fid="last_at", metric="loaded_at", scope="last", **L)
        b.put("last_day", _day_y(loads[-1][0]), raw=loads[-1][0], fid="last_at", metric="loaded_at", scope="last", **L)
    if last:
        for path, shown in (("last_ok", _m(last[0])), ("last_ok_day", _day(last[0])), ("file_day", _day(last[0]))):
            b.put(path, shown, raw=last[0], fid="last_ok_at", metric="loaded_at", scope="accepted_latest", **L)
    b.put("refused_rows", f"{refused:,}", raw=refused, metric="refused_lines", scope="refused", **L)
    b.word("rows", plural(refused, "row", "rows"))
    # Lines become customers only from lines that name them (Kylor 2026-11-04; F53: 508 lines = 363 customers).
    b.put("lost", f"{lost:,}", raw=lost, metric="count" if numbered else "refused_lines", scope="refused",
          kind="customer" if numbered else "load", source="import_log", frm=frm)
    b.word("custs", plural(lost, "customer", "customers"))
    now_src = fx.get("customers_now_source") or "live_table"
    b.put("now", f"{now:,}", raw=now, kind="customer", metric="count", scope="loaded", source=now_src, as_of=now_as_of)
    sent_as_of = max(now_as_of, as_of)
    # 'sent' and 'share' are built from 'lost', so they count customers only when the lines name them.
    unit = dict(kind="customer") if numbered or not refused else dict(kind="load")
    b.put("sent", f"{lost + now:,}", raw=lost + now, metric="count" if numbered or not refused else "refused_lines",
          scope="sent", source=now_src, as_of=sent_as_of, **unit)
    b.put("share", f"{round(100 * share)}", raw=share, metric="share", scope="refused", source="import_log",
          as_of=sent_as_of, **unit)
    b.word("share_words", b.say(T("share_pct") if share >= 0.005 or share == 0 else T("share_small")))
    if source:
        b.put("source", source, kind="feed", metric="system", scope="feed", source="ticket", name="Customers")
    if schedule:
        b.put("schedule", schedule, kind="feed", metric="schedule", scope="feed", source="ticket", name="Customers")
    b.put("case", fx.get("case", "none named"), kind="org", metric="code", scope="case", source="ticket")
    b.word("upd", upd)
    first_num = per[0][0] if per else ""
    label = names.get(first_num) or (f"Customer #{first_num}" if first_num else "A customer")
    if first_num:
        b.put("cust.number", first_num, kind="customer", metric="code", scope="refused", source="import_log",
              name=first_num)
        b.put("cust.name", names.get(first_num, ""), kind="customer", metric="name", scope="refused",
              source="live_table", name=first_num)
        b.put("cust.label", label, raw=f"#{first_num}" if not names.get(first_num) else label, kind="customer",
              metric="code" if not names.get(first_num) else "name", scope="refused", source="import_log", name=first_num)
    else:
        b.word("cust", {"label": label, "number": "", "name": ""})
    for k, v in (("them", "it" if one else "them"), ("it_they", "it" if one else "they"), ("is_are", "is" if one else "are")):
        b.word(k, v)
    # rerun, class N (L6): one customer affected is singular all the way through (line, question, steps, offer, source)
    b.word("cw", {"these": "this customer" if one else "these customers", "it_them": "it" if one else "them",
                  "same": "the same customer" if one else "the same customers",
                  "its_corrected": "it's corrected" if one else "they're corrected",
                  "each": "the customer" if one else "each customer",
                  "one_of": "this customer" if one else "one of these customers",
                  "named": "the customer named above" if one else "the customers named above",
                  "they_are": "it is" if one else "they are",
                  "blank": "the customer" if one else "the customers with a blank price code"})
    # rerun Stop 2 (L6): one refused customer with no name is labelled by its number, a fact; it keeps its cite
    b.word("it_label", said(b.get("cust.label"), [b.alias.get("cust.label", "cust.label")]) if one else "each of them")
    b.word("whole_part", said(" " + b.say(T("whole_part")), b.say(T("whole_part")).cites) if c["whole"] else "")
    b.word("upd_label", f"update from {source}" if feed else "customers file")
    same_day = bool(loads) and loads[0][0][:10] == loads[-1][0][:10]
    b.word("between", b.say(T("between_one") if same_day else T("between")))
    F = lambda name, extra=(): b.say(T(name), extra)  # noqa: E731

    def why(kind, value, key="why"):
        table = T(key)
        if value:
            b.put("value", value, kind="customer", metric="code", scope="refused", source="import_log", name="value")
        return b.say(table.get(kind, table["other"]), STATIC.get(kind, []))

    base = [f"customers loads {len(loads)}; accepted {len(c['accepted'])}; turned away whole {len(c['whole'])}; "
            f"rows skipped in the latest accepted load {refused} ({lost} {'customers' if numbered or not refused else 'rows'}); "
            f"customers now {now} (read {now_as_of[:10]}); share {share:.3f}; held {c['held']:.1f} h"]

    def note(extra: list) -> tuple[str, object]:
        parts = [("mechanism", _claims([F("note_mechanism")], "load")),
                 ("loads", _claims([F("note_loads")], "load"))]
        if last:
            b.word("share_part", b.say(T("share_part")) if now_readable else "")
            lp = b.say(T("lost_part")) if numbered and refused else ""
            b.word("lost_part", said(" " + lp, lp.cites) if lp else "")
            parts.append(("latest", _claims([F("note_latest")], "customer")))
        now_line = (F("note_now_unread") if not now_readable else
                    F("note_now_inferred") if fx.get("customers_now_source") == "server_code" else F("note_now"))
        parts.append(("now", _claims([now_line], "customer", "loaded")))
        for i, r in enumerate(c["runs"], 1):
            for path, raw in (("run.start", r["start"]), ("run.end", r["end"])):
                b.put(path, _m(raw), raw=raw, fid=f"run{i}.{path[4:]}", metric="loaded_at", scope=f"run{i}", **L)
            b.put("run.n", r["loads"], fid=f"run{i}.n", metric="count", scope=f"run{i}", **L)
            b.put("run.max", r["max"], fid=f"run{i}.max", metric="refused_lines", scope=f"run{i}", **L)
            b.word("run.loads", plural(r["loads"], "load", "loads"))
            if r.get("loaded_at"):
                b.put("run.loaded", _m(r["loaded_at"]), raw=r["loaded_at"], fid=f"run{i}.loaded", metric="loaded_at",
                      scope=f"run{i}", **L)
            else:
                b.word("run.loaded", "not yet")
            parts.append((f"run{i}", _claims([F("note_run")], "load")))
        if c["whole"]:
            ws = c["whole"][-6:]
            b.put("whole_dates", ", ".join(_m(x[0]) for x in ws), raw=", ".join(x[0] for x in ws), metric="loaded_at_list",
                  scope="refused_whole", **L)
            parts.append(("whole", _claims([F("note_whole")], "load")))
        if fx.get("price_levels"):
            for code, nm in fx["price_levels"]:
                b.put(f"level.{code}", code, kind="customer", metric="code", scope="price_level", source="live_table",
                      name=code)
            levels = said(", ".join(k for k, _n in fx["price_levels"]), [f"level.{k}" for k, _n in fx["price_levels"]])
            b.word("levels", levels)
            parts.append(("price_levels", _claims([F("note_price_levels")], "customer")))
        parts += [(f"extra{i}", _claims([x], "customer")) for i, x in enumerate(extra, 1)]
        parts += [("case", _claims([F("note_case")], "org")), ("not_checked", _claims([said(T("note_not_checked"), [])], "org")),
                  ("not_checked_reader", _claims([said(T("note_not_checked_reader"), [])], "org"))]
        card, out, kept = checked_card("internal", as_of, parts, b.reg)
        lines = [t for n, _c in parts if n in kept for t in [" ".join(kept[n])]]
        return internal_note(CONTRACT, lines), (card, out)

    def result(outcome, n_eval, answer_parts, kind, layout, audience, extra):
        card, out, kept = checked_card("client", as_of, answer_parts, b.reg, reader=audience)
        g = lambda n: kept.get(n, [])  # noqa: E731
        if out.failed:  # hardening rule 2: the card isn't shown; the finding goes to support with its N of M
            audience = "support"
            head = g("headline")[0].split("] ", 1)[1].rstrip(".") if g("headline") else T("head_kept")
            checked = g("checked")[0].split(": ", 1)[1] if g("checked") else f"{n_eval:,} of {len(loads):,} customer files."
            answer = card2(kind, head, happened=(g("line") + g("happened")) or [T("happened_kept")],
                           found=g("found") or None, checked=checked,
                           means=(g("means") or [T("means_kept")]) if kind == "alert" else None,
                           self_serve=[T("fix_kept")] if kind == "alert" else None)
        elif layout == "card5":
            head = g("headline")[0].split("] ", 1)[1].rstrip(".")
            answer = card5(kind, head, g("line")[0], (g("question") or [""])[0], happened=g("found"),
                           means=g("means") or None, self_serve=g("self_serve"), we_do=g("we_do") or None,
                           source=g("source") or None, tail=g("tail") or None,
                           checked=g("checked")[0].split(": ", 1)[1])
        elif layout == "card3":
            head = g("headline")[0].split("] ", 1)[1].rstrip(".")
            answer = card3(kind, head, g("line")[0], (g("question") or [""])[0], found_title=T("found_title"),
                           found=g("found"), self_serve=g("self_serve"), we_do=g("we_do") or None,
                           tail=g("tail") or None, checked=g("checked")[0].split(": ", 1)[1])
        else:
            head = g("headline")[0].split("] ", 1)[1].rstrip(".")
            answer = card2(kind, head, happened=g("happened"), found=g("found") or None,
                           checked=g("checked")[0].split(": ", 1)[1])
        hits = check_banned(answer, CONTRACT)
        if hits:
            raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
        note_text, (ncard, nout) = note(extra)
        res = Result(RULE_ID, VERSION, outcome, n_eval, len(loads), answer, base, [], note_text, audience)
        res.cards = {"card": (card, b.reg), "note": (ncard, b.reg)}
        res.claims = {"card": out.record(), "note": nout.record()}
        return res

    status = lambda kind: f"[{template('status', kind)}] "  # noqa: E731
    checked_line = lambda: F("checked_feed") if feed else F("checked_file")  # noqa: E731

    if not loads:
        parts = [("headline", _claims([said(status("not_checked") + F("s_head_no_loads") + ".", F("s_head_no_loads").cites)], "load")),
                 ("happened", _claims([said(T("s_no_loads"), [])], "load")),
                 ("checked", _claims([said("What we checked: " + F("checked_none"), F("checked_none").cites)], "load"))]
        return result(NOT_CHECKED, 0, parts, "not_checked", "card2", "support", [])

    def head_part(kind, text):
        return ("headline", _claims([said(status(kind) + text + ".", text.cites)], "customer"))

    def checked_part():
        x = checked_line()
        return ("checked", _claims([said("What we checked: " + x, x.cites)], "load"))

    if last is None:
        parts = [head_part("nothing", F("s_head_all_whole")), ("happened", _claims([F("s_all_whole") if now_readable else said(T("s_all_whole_unread"), [])], "customer")),
                 checked_part()]
        return result(NOTHING, len(loads), parts, "nothing", "card2", "support", [said(T("note_a2"), [])])

    def rows_for(kinds: list, cap: int = SHOW_CUSTOMERS) -> list:
        out = []
        for k in kinds:
            ns = [n for n, ks in per if k in ks and n]
            # follow-ups item 5: any cause with more customers than the list shows is given with its count
            if not ns or len(list(dict.fromkeys(ns))) > cap:
                # rerun Stop 2: no refused-line wording read (text read NOT CHECKED): the count read's refused lines
                n_ = (len(count[k]) if k in count else refused) if not ns else len(list(dict.fromkeys(ns)))
                named = bool(ns)
                b.put("n", n_, fid=f"n.{k[0]}", kind="customer" if named else "load",
                      metric="count" if named else "refused_lines", scope="refused", source="import_log", frm=frm)
                b.word("why", why(*k))
                # mistake 5 (hardening): "All" only when this one reason covers every refused customer (or line)
                whole = n_ >= (lost if named else refused)
                out.append(F(("row_all" if whole else "row_some") if named else ("row_all_rows" if whole else "row_some_rows")))
                continue
            seen = list(dict.fromkeys(ns))
            for n in seen[:cap]:
                b.put("row.number", n, fid=f"row.{n}.number", kind="customer", metric="code", scope="refused",
                      source="import_log", name=n)
                if names.get(n):
                    b.put("row.name", names[n], fid=f"row.{n}.name", kind="customer", metric="name", scope="refused",
                          source="live_table", name=n)
                else:
                    b.word("row.name", "")
                b.word("row.why", why(*k))
                out.append(F("row") if names.get(n) else F("row_unnamed"))
            if len(seen) > cap:
                b.put("more.n", len(seen) - cap, fid=f"more.{k[0]}", kind="customer", metric="count", scope="refused",
                      source="import_log", frm=frm)
                out.append(F("more_rows"))
        # follow-ups item 5: a customer refused for two reasons is named with both, so fixing one alone isn't enough
        both = [n for n in dict.fromkeys(n for n, ks in per if n and len({x for x in ks if x in kinds}) > 1)]
        if both:
            for n in both[:cap]:
                b.put("both.number", n, fid=f"both.{n}", kind="customer", metric="code", scope="refused",
                      source="import_log", name=n)
            b.put("n", len(both), fid="n.both", kind="customer", metric="count", scope="refused", source="import_log",
                  frm=frm)
            b.word("both_list", said(", ".join(f"#{n}" for n in both[:cap]) + (f" and {len(both) - cap} more" if
                                     len(both) > cap else ""), [f"both.{n}" for n in both[:cap]]))
            out.append(F("row_both"))
        return out

    kind, value = main
    if refused and (share >= WIPE_SHARE or c["held"] >= PERSIST_HOURS):
        b.word("why", why(kind, value))
        b.word("why_all", why(kind, value, "why_all"))
        if share >= WIPE_SHARE:
            if now == 0:
                head = F("head_none") if numbered else F("head_none_rows")
                line = F("line_wipe")
            else:
                head = F("head_most") if numbered else F("head_most_rows")
                line = F("line_most") if numbered else F("line_most_rows")
        else:
            start_at = c["current"]["start"]
            b.put("since_day", _day(start_at), raw=start_at, fid="run.current.start", metric="first_refused_at", scope="refused", **L)
            head = b.say(T("head_one")) if one else F("head_some")
            # review round 1 (step 5): the main reason is said only for the customers it covers; when other reasons
            # cover the rest, the line counts both and the list below gives each one
            main_n = len(count.get(main) or ())  # rerun Stop 2: no refused-line wording read (text read NOT CHECKED)
            if numbered and extras and main_n < lost:
                # follow-ups item 5: every cause with its count, and how many have more than one
                ks = [main] + sorted(extras, key=lambda k: -len(count[k]))
                texts, cites = [], []
                for i, k in enumerate(ks):
                    fid = f"n.cause.{k[0]}.{i}"
                    b.put(f"cause{i}.n", len(count[k]), fid=fid, kind="customer", metric="count", scope="refused",
                          source="import_log", frm=frm)
                    w = why(*k)
                    texts.append(f"for {len(count[k]):,}, {w}")
                    cites += [fid, *getattr(w, "cites", [])]
                n_both = len({n for n, kk in per if n and len(set(kk) & set(ks)) > 1})
                if n_both:
                    b.put("both_n", n_both, fid="n.both_line", kind="customer", metric="count", scope="refused",
                          source="import_log", frm=frm)
                    texts[-1] += f" ({n_both} have both)" if len(ks) == 2 else f" ({n_both} have more than one)"
                    cites.append("n.both_line")
                b.put("n_causes", len(ks), fid="n.causes", kind="customer", metric="count", scope="refusal_reasons",
                      source="import_log", frm=frm)
                b.word("causes", said("; ".join(texts), cites))
                line = F("line_feed_split") if feed else F("line_file_split")
            else:
                line = F("line_feed") if feed else F("line_file")
        q, step_t, wd = T("q"), T("steps"), T("we_do")
        if feed:
            question = b.say(q["feed"])
            b.word("fix", said(T("fix").get(kind, T("fix")["other"]), STATIC.get(kind, [])))
            steps = [b.say(x) for x in step_t["feed"]]
            if not one:
                steps.insert(2, said(step_t["feed_many"], []))
            we_do = None
            # v0.4 (step 5, LOCKED 40): five parts; "we can't change this one" says what to change at the source
            means = [b.say(T("means"))]
            source = [F("cant_do")]
            tail = [F("fine_feed") if now_readable else said(T("fine_feed_unread"), [])]  # LOCKED 48: to the proof
        else:
            short = [k for k in extras if k[0] == "shortname_long"]
            n_short = len({n for n, ks in per if short and short[0] in ks})
            if short:
                b.put("n", n_short, fid="n.short", kind="customer", metric="count", scope="refused", source="import_log", frm=frm)
            if kind == "country":
                steps = [b.say(x) for x in step_t["country"]]
                if short:
                    steps.append(b.say(step_t["shortname"], STATIC["steps.shortname"]))
                b.word("also", said(" " + b.say(wd["also_short"], STATIC["we_do.also_short"]),
                                    b.say(wd["also_short"], STATIC["we_do.also_short"]).cites) if short else "")
                question, we_do = b.say(q["country"]), [b.say(wd["country"])]
            elif kind == "price_code":
                lv = fx.get("price_levels") or []
                for code, nm in lv:
                    b.put(f"level.{code}", code, kind="customer", metric="code", scope="price_level", source="live_table", name=code)
                    b.put(f"levelname.{code}", nm, kind="customer", metric="code", scope="price_level", source="live_table", name=code)
                b.word("levels", said(", ".join(f"{k} ({n})" for k, n in lv) or "see Products → Price Levels",
                                      [x for k, _n in lv for x in (f"level.{k}", f"levelname.{k}")]))
                steps = [b.say(x) for x in step_t["price_code"]]
                question, we_do = b.say(q["price_code"]), [b.say(wd["price_code"])]
            elif len(count) > 1 and all(k[0] in T("fix") and k[0] != "other" for k in count):
                # follow-ups item 5: the steps cover every cause the card names
                steps = []
                for k in [main] + extras:
                    w, fx_ = why(*k), T("fix")[k[0]]
                    steps.append(said(f"Where {w}: {fx_[:1].lower()}{fx_[1:]}",
                                      [*getattr(w, "cites", []), *STATIC.get(k[0], [])]))
                blank = any(k[0] == "price_code_blank" for k in count)
                question = b.say(q["file_price_blank" if blank else "file"])
                we_do = [b.say(wd["file_price_blank" if blank else "file"])]
            else:
                steps = [b.say(x) for x in step_t["file"]]
                question, we_do = b.say(q["file"]), [b.say(wd["file"])]
            steps += [said(step_t["upload"], []), b.say(step_t["check"])]
            tail = None
            means = [b.say(T("means"))]
            source = [b.say(T("source_file"))]
        found = rows_for([main] + extras)
        parts = [head_part("alert", head), ("line", _claims([line], "customer")),
                 ("question", _claims([question], "customer")), ("found", _claims(found, "customer")),
                 ("means", _claims(means, "customer")),
                 ("self_serve", _claims(steps, "customer")), ("we_do", _claims(we_do or [], "customer")),
                 ("source", _claims(source, "customer")),
                 ("tail", _claims(tail or [], "customer")), checked_part()]
        if share >= WIPE_SHARE:
            extra = [F("note_wipe")]
        else:
            b.put("since", _m(c["current"]["start"]), raw=c["current"]["start"], fid="run.current.start",
                  metric="first_refused_at", scope="refused", **L)
            extra = [F("note_held")]
        return result(ALERT, len(c["accepted"]), parts, "alert", "card5", "client", extra)

    if refused:
        r = c["current"]
        start_at = r["start"] if r else last[0]
        b.put("from_day", _day(start_at), raw=start_at, fid="run.current.start", metric="first_refused_at", scope="refused", **L)
        b.put("since_day", _day(start_at), raw=start_at, fid="run.current.start", metric="first_refused_at", scope="refused", **L)
        b.put("run_n.n", r["loads"] if r else 1, fid="run.current.n", metric="count", scope="refused", **L)
        b.word("run_n", said(f'{r["loads"] if r else 1} {plural(r["loads"] if r else 1, upd, upds)}', ["run.current.n"]))
        due = (_t(start_at) + timedelta(hours=PERSIST_HOURS)).isoformat()
        b.put("deadline", _day(due), raw=due, fid="card_due_at", metric="card_due_at", scope="refused", **L)
        parts = [head_part("not_checked", F("s_head_fresh") if one else F("s_head_fresh_many")),
                 ("happened", _claims([F("s_fresh")], "customer")), ("found", _claims(rows_for([main] + extras), "customer")),
                 checked_part()]
        b.put("since", _m(start_at), raw=start_at, fid="run.current.start", metric="first_refused_at", scope="refused", **L)
        return result(NOT_CHECKED, 0, parts, "not_checked", "card2", "support", [F("note_fresh")])

    happened = [F("s_clean") if now_readable else F("s_clean_unread")]
    for i, r in enumerate(c["runs"], 1):
        many = r["max"] > 1
        for path, raw in (("run.start_day", r["start"]), ("run.end_day", r["end"])):
            b.put(path, _day(raw), raw=raw, fid=f"run{i}.{'start' if 'start' in path else 'end'}", metric="loaded_at",
                  scope=f"run{i}", **L)
        b.put("run.n", r["loads"], fid=f"run{i}.n", metric="count", scope=f"run{i}", **L)
        b.put("run.max", r["max"], fid=f"run{i}.max", metric="refused_lines", scope=f"run{i}", **L)
        b.word("run.upds", plural(r["loads"], upd, upds))
        b.word("run.rows", plural(r["max"], "customer row", "customer rows"))
        for k, v in (("they", "they" if many else "it"), ("they_have", "they have" if many else "it has"),
                     ("are", "are" if many else "is")):
            b.word(f"run.{k}", v)
        if r.get("loaded_at"):
            b.put("run.loaded_day", _day(r["loaded_at"]), raw=r["loaded_at"], fid=f"run{i}.loaded", metric="loaded_at",
                  scope=f"run{i}", **L)
            mins = round((_t(r["loaded_at"]) - _t(r["end"])).total_seconds() / 60)
            gap = f"{mins} {plural(mins, 'minute', 'minutes')}" if mins < 120 else f"{round(mins / 60)} hours"
            b.put("run.gap", gap, raw=mins if mins < 120 else round(mins / 60), fid=f"run{i}.gap",
                  metric="gap_minutes" if mins < 120 else "gap_hours", scope=f"run{i}", **L)
            after = T("s_after_next") if r["loads"] == 1 else T("s_after_loaded")
        else:
            after = T("s_after_open")
        b.word("run.after", b.say(after))
        happened.append(F("s_past_run_one") if r["loads"] == 1 else F("s_past_run"))
    if c["whole_after"]:
        cols = fx.get("whole_missing") or []
        whole_at = c["whole_after"][-1][0]
        b.put("whole_day", _day(whole_at), raw=whole_at, fid="whole_after_at", metric="loaded_at", scope="refused_whole", **L)
        if cols:
            b.put("cols", _list([_col_words(x) for x in cols]), raw=_list(cols), kind="load", metric="code",
                  scope="refused_whole", source="import_log")
        b.word("col_noun", plural(len(cols), "column", "columns") if cols else "")
        happened.append(F("s_whole_after") if cols else F("s_whole_after_nocols"))
    parts = [head_part("nothing", F("s_head_clean")), ("happened", _claims(happened, "customer")), checked_part()]
    return result(NOTHING, len(c["accepted"]), parts, "nothing", "card2", "support", [])


def _col_words(col: str) -> str:
    """A column's name as a person says it (PLAIN_OUTPUT): BillToPostCode -> 'bill-to post code'."""
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Za-z])(?=\d)", " ", col).lower()
    return re.sub(r"\b(bill|ship) to\b", r"\1-to", words)
