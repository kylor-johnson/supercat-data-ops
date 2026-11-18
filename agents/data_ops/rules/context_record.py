"""The client context record (main track step 3; plan/tasks/CONTEXT_RECORD.md; plan/LOCKED.md items 25, 26, 34).

One JSON file per client in agents/data_ops/context/<code>.json (live codes only, never a name), plus
context/SOURCES.json, which names every source id and its kind. Each file is a list of lines:

    {"id", "section", "field", "value", "label", "source": [ids], "note"?}

- section: order_push | order_rule | feed | intent | error_email | known_pattern | open_ticket | data_in |
  data_out
- label: Verified | Inferred | Unknown. A Verified line needs at least one source whose kind can back it (kylor, read,
  code, doc, transcript, ticket); a summary or the board backs Inferred only. An Unknown line has no value.
- order_push live_since: "YYYY-MM-DD" (a date a check may use) or "before YYYY-MM-DD" (Inferred: every order in the
  window is after it; nothing is cleared by it).
- order_rule types: {"follows_skip_setting": bool, "skip_nonconfirmed": bool, "never_sent": [...],
  "never_as_sales_order": [...]}.
- feed: the field is the import log's label; the value {"how", "rhythm", "watch_from"?, "usual_time_utc"?}, rhythm one
  of RHYTHMS. "none" means no live feed (an onboarding import is not a feed: LOCKED 34).
- intent: a list of marks, each {"what", "who", "who_role", "when", "source"}; who_role is the client's admin or
  SuperCat staff on the admin's word (LOCKED 34). A mark missing any of them is refused.

load() refuses a file that breaks any of these, loudly. A check never reads the JSON: apply() turns the record into
plain fields on the fixture (fx["context"], and org fields A1 already reads), each with the line id and label it came
from, so the support note can cite it. Only a Verified line can clear or change a finding; an Inferred line can only
make a check say less. A judgment that needs an Unknown line is NOT CHECKED (the check's declared not_checked lines).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DATA_OPS = Path(__file__).resolve().parent.parent
CONTEXT = DATA_OPS / "context"
LABELS = ("Verified", "Inferred", "Unknown")
SECTIONS = ("order_push", "order_rule", "feed", "intent", "error_email", "known_pattern", "open_ticket", "data_in",
            "data_out", "known")
# known (the import account, LOCKED 49(c)): what a client's tickets and calls already explain, one line each. Its value
# is {"file": a data_in or data_out field (or "orders", "orders_never_reached"), "says": one plain sentence, pseudonymous,
# dated, "explains": {kind: ...}}; kind is one of KNOWN_EXPLAINS. A line it explains says "Known: ..." and raises no row.
KNOWN_EXPLAINS = ("missed", "message", "order_type", "unsaved", "note", "resubmissions", "lead", "related_item",
                  "order_written", "on_record", "done_after", "done_by_hand", "removed_asked")
# A data_in line's rhythm in the import account (LOCKED 52(a)): {"kind": one of ACCOUNT_RHYTHMS, "rests_on": what it
# rests on, in plain words}; an automated file also says "every" (ACCOUNT_EVERY); a set-at-setup file its
# "setup_month" (YYYY-MM); "last" (YYYY-MM-DD) dates a file the import history can't show (a price list kept as a
# setting). Not the feed section's rhythm, which the stopped-file check reads.
ACCOUNT_RHYTHMS = ("automated", "by_hand", "set_at_setup", "follows_products")
ACCOUNT_EVERY = ("day", "twice_a_day", "week", "month", "hour")
# "lead": {"lead": "<what it may bear on>"} is a ticket worth knowing that no saved read shows; it goes in the details,
# never as "Known", and never removes a row or becomes its cause (fourth-pass ruling 5).
# The client data map (main track step 4, LOCKED 37 and 38): every file type in, with who moves it, when and what a
# load of it does; everything out. A data_in line's field is the import log's label (or a named input outside the log,
# such as an org setting file); its value names source, mover, schedule and effect (rules/every_load.py EFFECT_WORDS).
DATA_IN_KEYS = ("source", "mover", "schedule", "effect")
EFFECTS = ("replace", "delta", "delta_if_clean", "replace_unless_delta", "delta_numbers", "add", "update_only",
           "joined", "rides_products", "not_a_feed")
VERIFIES = ("kylor", "read", "code", "doc", "transcript", "ticket")
KINDS = VERIFIES + ("summary", "board")
RHYTHMS = ("nightly", "daily", "hourly", "every_2_hours", "every_15_minutes", "by_hand", "irregular", "none")
WATCHED = ("nightly", "daily")  # the rhythms the feed check judges day by day
ROLES = ("client_admin", "supercat_on_admin_word")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BEFORE = re.compile(r"^before \d{4}-\d{2}-\d{2}$")


class RecordError(ValueError):
    pass


def load_sources(path: Path | None = None) -> dict:
    d = json.loads((path or CONTEXT / "SOURCES.json").read_text(encoding="utf-8"))
    for sid, s in d["sources"].items():
        if s.get("kind") not in KINDS:
            raise RecordError(f"source {sid}: unknown kind {s.get('kind')!r}")
    return d["sources"]


def validate(rec: dict, sources: dict) -> dict:
    """The record, or RecordError naming the first line that breaks a rule."""
    code = rec.get("org")
    if not code or not re.fullmatch(r"L\d+", str(code)):
        raise RecordError(f"record org must be a live code (L<n>), got {code!r}")
    seen = set()
    for ln in rec.get("lines") or []:
        lid = ln.get("id")
        where = f"{code} line {lid}"
        if not lid or lid in seen:
            raise RecordError(f"{where}: missing or repeated id")
        seen.add(lid)
        if ln.get("section") not in SECTIONS:
            raise RecordError(f"{where}: unknown section {ln.get('section')!r}")
        label = ln.get("label")
        if label not in LABELS:
            raise RecordError(f"{where}: label must be one of {LABELS}, got {label!r}")
        src = ln.get("source") or []
        if label == "Unknown":
            if ln.get("value") is not None:
                raise RecordError(f"{where}: an Unknown line has no value")
        else:
            if not src:
                raise RecordError(f"{where}: a {label} line needs a source")
            for s in src:
                if s not in sources:
                    raise RecordError(f"{where}: source {s!r} is not in SOURCES.json")
            if label == "Verified" and not any(sources[s]["kind"] in VERIFIES for s in src):
                raise RecordError(f"{where}: Verified needs a source of kind {VERIFIES}; a summary or the board backs "
                                  "Inferred only")
        _check_value(where, ln)
    return rec


def _check_value(where: str, ln: dict) -> None:
    sec, field, val = ln["section"], ln.get("field"), ln.get("value")
    if val is None:
        return
    if sec == "order_push" and field == "live_since":
        if BEFORE.match(str(val)) and ln["label"] == "Verified":
            raise RecordError(f"{where}: 'before' a date is never Verified")
        if DATE.match(str(val)) or BEFORE.match(str(val)):
            return
        raise RecordError(f"{where}: live_since is YYYY-MM-DD or 'before YYYY-MM-DD', got {val!r}")
    if sec == "order_rule" and field == "types":
        if not isinstance(val, dict):
            raise RecordError(f"{where}: types is an object")
        for k in ("never_sent", "never_as_sales_order"):
            if not isinstance(val.get(k, []), list):
                raise RecordError(f"{where}: {k} is a list")
    if sec == "feed":
        if not isinstance(val, dict) or val.get("rhythm") not in RHYTHMS:
            raise RecordError(f"{where}: a feed's rhythm is one of {RHYTHMS}")
        if val.get("watch_from") is not None and not DATE.match(str(val["watch_from"])):
            raise RecordError(f"{where}: watch_from is YYYY-MM-DD")
    if sec == "data_in":
        if not isinstance(val, dict):
            raise RecordError(f"{where}: a data_in line's value is an object")
        missing = [k for k in DATA_IN_KEYS if not val.get(k)]
        if missing:
            raise RecordError(f"{where}: a data_in line without {', '.join(missing)} is refused")
        if val["effect"] not in EFFECTS:
            raise RecordError(f"{where}: effect must be one of {EFFECTS}")
        if val.get("since") is not None and not DATE.match(str(val["since"])):
            raise RecordError(f"{where}: since (the day this mover took over) is YYYY-MM-DD")
        if val.get("rhythm") is not None:
            _check_rhythm(where, val["rhythm"])
    if sec == "data_out":
        if not isinstance(val, dict) or not val.get("what") or not val.get("how"):
            raise RecordError(f"{where}: a data_out line names what goes out and how")
    if sec == "intent" and field == "expected_patterns":
        _check_expected(where, val)
        return
    if sec == "intent" and field == "test_customers":
        _check_tests(where, val)
        return
    if sec == "known":
        _check_known(where, ln)
        return
    if sec == "known_pattern" and field == "outside_catalog":
        _check_outside(where, ln)
        return
    if sec == "known_pattern" and field == "empty_file_sender":
        _check_sender(where, ln)
        return
    if sec == "intent":
        if not isinstance(val, list):
            raise RecordError(f"{where}: intent is a list of marks")
        for m in val:
            missing = [k for k in ("what", "who", "who_role", "when", "source") if not m.get(k)]
            if missing:
                raise RecordError(f"{where}: an intent mark without {', '.join(missing)} is refused")
            if m["who_role"] not in ROLES:
                raise RecordError(f"{where}: who_role must be one of {ROLES} (LOCKED 34)")
            if not DATE.match(str(m["when"])):
                raise RecordError(f"{where}: an intent mark's when is YYYY-MM-DD")


# The reasons a confirm-once mark may name: only outside-the-catalog reasons (LOCKED 39; rules/confirm_once.py REASONS).
# Customer codes are marked one by one, never the reason as a whole (Kylor, step 5 Stop 1 answer 2).
MARK_REASONS = ("product_not_found", "not_active_product", "related_item", "supplement_not_found")
CODE_REASONS = ("bill_to_unknown",)
ITEM_REASONS = ("related_item", "supplement_not_found")  # LOCKED 47(a)
LOADED_METRICS = ("active_products_with_stock_row", "sales_rows")


def _check_expected(where: str, val) -> None:
    if not isinstance(val, list):
        raise RecordError(f"{where}: expected_patterns is a list of marks")
    for m in val:
        missing = [k for k in ("what", "feed", "reasons", "who", "who_role", "when", "source") if not m.get(k)]
        if missing:
            raise RecordError(f"{where}: a confirm-once mark without {', '.join(missing)} is refused")
        if m["who_role"] not in ROLES:
            raise RecordError(f"{where}: who_role must be one of {ROLES} (LOCKED 34)")
        if not DATE.match(str(m["when"])):
            raise RecordError(f"{where}: a mark's when is YYYY-MM-DD")
        bad = [r for r in m["reasons"] if r not in MARK_REASONS]
        if bad:
            raise RecordError(f"{where}: {bad} can't be marked as a whole: only outside-the-catalog reasons "
                              f"{MARK_REASONS}; customer codes are listed one by one under codes (LOCKED 39)")
        for r, codes in (m.get("codes") or {}).items():
            if r not in CODE_REASONS or not isinstance(codes, list) or not codes:
                raise RecordError(f"{where}: codes lists named customer codes under {CODE_REASONS}")
        # LOCKED 47(a): a line that names one item is marked by its item numbers, never as a whole kind of line
        items = m.get("items") or {}
        for r, its in items.items():
            if r not in ITEM_REASONS or not isinstance(its, list) or not its or not all(isinstance(i, str) and i
                                                                                          for i in its):
                raise RecordError(f"{where}: items lists named item numbers under {ITEM_REASONS} (LOCKED 47a)")
        whole = [r for r in m["reasons"] if r in ITEM_REASONS and r not in items]
        if whole:
            raise RecordError(f"{where}: {whole} names items, so the mark lists the item numbers it confirms under "
                              "items; a whole kind of line can't be marked (LOCKED 47a)")
        ld = m.get("loaded")
        # follow-ups item 10 (round 1, next step): a mark with no count can never be watched for the 10% fall
        # (LOCKED 41a), so it is refused; a file with no count read can't be confirmed until one is read
        if ld is None:
            raise RecordError(f"{where}: a confirm-once mark without loaded (the count at confirmation) is refused: "
                              "without it a fall of 10% or more can't be seen (LOCKED 41a)")
        if (ld.get("metric") not in LOADED_METRICS or not isinstance(ld.get("value"), int)
                or not ld.get("read") or not DATE.match(str(ld.get("at", "")))):
            raise RecordError(f"{where}: loaded names a metric {LOADED_METRICS}, an integer value, its read and date")


def _check_tests(where: str, val) -> None:
    """Test-order marks (LOCKED 43b): the client's yes to "These are tests", naming the customers it covers, with
    LOCKED 34's who, role, when and source. An order for any customer not named is still reported."""
    if not isinstance(val, list):
        raise RecordError(f"{where}: test_customers is a list of marks")
    for m in val:
        missing = [k for k in ("what", "customers", "who", "who_role", "when", "source") if not m.get(k)]
        if missing:
            raise RecordError(f"{where}: a test-order mark without {', '.join(missing)} is refused")
        if not isinstance(m["customers"], list) or not all(isinstance(c, str) and c for c in m["customers"]):
            raise RecordError(f"{where}: a test-order mark names its customers one by one (LOCKED 43b)")
        if m["who_role"] not in ROLES:
            raise RecordError(f"{where}: who_role must be one of {ROLES} (LOCKED 34)")
        if not DATE.match(str(m["when"])):
            raise RecordError(f"{where}: a mark's when is YYYY-MM-DD")


# LOCKED 42(a): for the clients it names, inventory lines for items outside the catalog are expected without a mark,
# and the outside-the-catalog lines of a file SuperCat makes go to support. Only Inventory can be quiet this way.
QUIET_FEEDS = ("Inventory",)


def _check_rhythm(where: str, r) -> None:
    if not isinstance(r, dict) or r.get("kind") not in ACCOUNT_RHYTHMS or not r.get("rests_on"):
        raise RecordError(f"{where}: a rhythm is {{kind: one of {ACCOUNT_RHYTHMS}, rests_on: what it rests on}}")
    if (r["kind"] == "automated") != ("every" in r) or r.get("every", "day") not in ACCOUNT_EVERY:
        raise RecordError(f"{where}: an automated file, and only one, says every: one of {ACCOUNT_EVERY}")
    if (r["kind"] == "set_at_setup") != ("setup_month" in r) or not re.match(r"^\d{4}-\d{2}$", r.get("setup_month", "2026-01")):
        raise RecordError(f"{where}: a set-at-setup file, and only one, says its setup_month (YYYY-MM)")
    if r.get("last") is not None and not DATE.match(str(r["last"])):
        raise RecordError(f"{where}: a rhythm's last is YYYY-MM-DD")


def _check_known(where: str, ln: dict) -> None:
    val = ln.get("value")
    if not isinstance(val, dict) or not val.get("file") or not val.get("says") or not isinstance(val.get("explains"), dict):
        raise RecordError(f"{where}: a known line names its file, says one sentence and what it explains")
    bad = [k for k in val["explains"] if k not in KNOWN_EXPLAINS]
    if bad or not val["explains"]:
        raise RecordError(f"{where}: explains must use {KNOWN_EXPLAINS}, got {bad or 'nothing'}")
    for d in val["explains"].get("missed", []):
        if not DATE.match(str(d)):
            raise RecordError(f"{where}: a missed date is YYYY-MM-DD")
    if "lead" in val["explains"] and len(val["explains"]) != 1:
        raise RecordError(f"{where}: a lead explains nothing else")
    if "resubmissions" in val["explains"]:  # resubmitted orders written inside a dated window (third-pass ruling 6)
        w = val["explains"]["resubmissions"]
        if not isinstance(w, dict) or not all(DATE.match(str(w.get(k, ""))) for k in ("from", "to")):
            raise RecordError(f"{where}: a resubmissions window is {{from, to}}, each YYYY-MM-DD")
    # the day a rep wrote an order eCat got later (order_written), an order a ticket says reached the ERP after the
    # saved reads (done_after), or one the client finished by hand in its ERP (done_by_hand): each named by its amount
    # and day, from a ticket or an email (Kylor, 2026-11-18 late, notes 2 and 8)
    for kind in ("order_written", "done_after", "done_by_hand"):
        if kind in val["explains"]:
            ow = val["explains"][kind]
            if not isinstance(ow, dict) or not isinstance(ow.get("total"), (int, float)) or \
                    not DATE.match(str(ow.get("date", ""))):
                raise RecordError(f"{where}: {kind} is {{total: the order's amount, date: YYYY-MM-DD}}")
    if "related_item" in val["explains"]:  # what SuperCat's notes hold about a missing related item, and its question
        q = val["explains"]["related_item"]
        if not isinstance(q, dict) or not all(isinstance(q.get(k), str) and q.get(k) for k in ("ask", "yes", "no")):
            raise RecordError(f"{where}: a related_item line gives its question and what happens on yes and on no")
    if ln["label"] != "Verified":
        raise RecordError(f"{where}: a known line clears a row, so it must be Verified (LOCKED 49(c))")


def _check_outside(where: str, ln: dict) -> None:
    val = ln["value"]
    if ln["label"] != "Verified":
        raise RecordError(f"{where}: outside_catalog is Kylor's call (LOCKED 42a): Verified only")
    if not isinstance(val, dict) or not isinstance(val.get("quiet_feeds"), list):
        raise RecordError(f"{where}: outside_catalog names its quiet_feeds")
    bad = [f for f in val["quiet_feeds"] if f not in QUIET_FEEDS]
    if bad:
        raise RecordError(f"{where}: only {QUIET_FEEDS} can be quiet without a mark (LOCKED 42a), not {bad}")
    if not isinstance(val.get("ours_to_support"), bool):
        raise RecordError(f"{where}: outside_catalog says whether a SuperCat-made file's lines go to support")


def _check_sender(where: str, ln: dict) -> None:
    """Who sent a client's null or empty files (LOCKED 42b): a sender only from sources, with what wasn't checked."""
    val = ln["value"]
    if not isinstance(val, dict) or not val.get("sender") or val.get("side") not in ("client", "supercat"):
        raise RecordError(f"{where}: empty_file_sender names the sender and its side (client or supercat)")
    if not isinstance(val.get("feeds"), list) or not val["feeds"] or not val.get("not_checked"):
        raise RecordError(f"{where}: empty_file_sender names its feeds and what wasn't checked")


def load(code: str, folder: Path | None = None) -> dict | None:
    """The validated record for a live code, or None when the client has none."""
    folder = folder or CONTEXT
    path = folder / f"{code}.json"
    if not path.exists():
        return None
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("org") != code:
        raise RecordError(f"{path.name}: org {rec.get('org')!r} does not match the file name")
    return validate(rec, load_sources(folder / "SOURCES.json"))


def load_all(folder: Path | None = None) -> dict:
    folder = folder or CONTEXT
    return {p.stem: load(p.stem, folder) for p in sorted(folder.glob("L*.json"))}


def _line(rec: dict, section: str, field: str) -> dict | None:
    for ln in rec["lines"]:
        if ln["section"] == section and ln.get("field") == field:
            return ln
    return None


def cite(ln: dict) -> str:
    """How a note names a line: 'client context record L1-P2, Verified'."""
    return f"client context record {ln['id']}, {ln['label']}"


def order_context(rec: dict) -> dict:
    """What the order check reads: the push's go-live (a usable date only when Verified), the order-type rule, and
    which of them is unknown."""
    out: dict = {"code": rec["org"], "unknown": []}
    live = _line(rec, "order_push", "live_since")
    if live and live["label"] == "Verified" and DATE.match(str(live["value"])):
        out["live_since"] = live["value"]
        out["live_line"] = cite(live)
    elif live and live["label"] != "Unknown" and BEFORE.match(str(live["value"])):
        out["live_before"] = str(live["value"]).split()[-1]  # Inferred: every order on or after it is after go-live
        out["live_line"] = cite(live)
        out["live_sources"] = ", ".join(live.get("source") or [])
    elif not live or live["label"] == "Unknown":
        out["unknown"].append("live_unknown")
    types = _line(rec, "order_rule", "types")
    if types and types["label"] == "Verified":
        out["types"] = dict(types["value"])
        out["types_line"] = cite(types)
    else:
        out["unknown"].append("types_unknown")
    return out


def feed_context(rec: dict) -> dict:
    """What the feed check reads: each feed label's rhythm with its line, label and the day judging starts."""
    feeds = {}
    for ln in rec["lines"]:
        if ln["section"] != "feed" or ln["label"] == "Unknown" or not isinstance(ln.get("value"), dict):
            continue
        v = ln["value"]
        feeds[ln["field"]] = {"rhythm": v["rhythm"], "watch_from": v.get("watch_from"), "label": ln["label"],
                              "line": cite(ln), "how": v.get("how")}
    # PLAIN_OUTPUT: what a load of that file does, from the data map (a full replace means the next run put it right)
    for ln in rec["lines"]:
        if (ln["section"] == "data_in" and ln.get("field") in feeds and ln["label"] == "Verified"
                and isinstance(ln.get("value"), dict)):
            feeds[ln["field"]]["effect"] = ln["value"].get("effect")
            feeds[ln["field"]]["mover"] = ln["value"].get("mover")
    return {"code": rec["org"], "feeds": feeds}


def data_map_context(rec: dict) -> dict:
    """What the every-load check reads: per import-log label, who moves the file and what a load of it does, with the
    line it came from and, when the mover changed, the day it took over (since). An Unknown line gives nothing; an Inferred line is cited as Inferred."""
    out = {}
    for ln in rec["lines"]:
        if ln["section"] != "data_in" or ln["label"] == "Unknown" or not isinstance(ln.get("value"), dict):
            continue
        v = ln["value"]
        out[ln["field"]] = {"mover": v["mover"], "effect": v["effect"], "schedule": v["schedule"],
                            "line": f"{ln['id']}, {ln['label']}"}
        if v.get("since"):  # the day this mover took over: an earlier load is not the map's to explain
            out[ln["field"]]["since"] = v["since"]
    return {"code": rec["org"], "data_in": out}


def expected(rec: dict) -> list:
    """The confirm-once marks (LOCKED 39): each with the line id it came from."""
    out = []
    for ln in rec["lines"]:
        if ln["section"] == "intent" and ln.get("field") == "expected_patterns" and ln["label"] != "Unknown":
            out += [{**m, "line": f"{ln['id']}, {ln['label']}"} for m in (ln.get("value") or [])]
    return out


def known(rec: dict, field: str) -> dict | None:
    """A known_pattern line's value, with the line it came from (LOCKED 42: outside_catalog, empty_file_sender)."""
    ln = _line(rec, "known_pattern", field)
    if not ln or ln["label"] == "Unknown":
        return None
    return {**ln["value"], "line": f"{ln['id']}, {ln['label']}", "sources": list(ln.get("source") or [])}


def test_marks(rec: dict) -> list:
    """The test-order marks (LOCKED 43b): each with the line id it came from."""
    out = []
    for ln in rec["lines"]:
        if ln["section"] == "intent" and ln.get("field") == "test_customers" and ln["label"] != "Unknown":
            out += [{**m, "line": f"{ln['id']}, {ln['label']}"} for m in (ln.get("value") or [])]
    return out


def intended(rec: dict) -> list:
    out = []
    for ln in rec["lines"]:
        if (ln["section"] == "intent" and ln["label"] != "Unknown"
                and ln.get("field") not in ("expected_patterns", "test_customers")):
            out += list(ln.get("value") or [])
    return out


def apply(fx: dict, key: str, code: str, folder: Path | None = None) -> dict:
    """A copy of the fixture with the record's fields for the check `key` (a run_rules.RULES key). With no record the
    fixture is returned unchanged, so every check behaves as before."""
    rec = load(code, folder)
    return fx if rec is None else apply_record(fx, key, rec)


ERP_NAMES = ("Business Central", "NetSuite", "QuickBooks", "Acumatica", "Sage", "SAP", "Epicor", "Dynamics")


def orders_out(rec: dict) -> dict | None:
    """Where the client's orders go (the data_out orders line): the ERP by name when the line names one (COMMUNICATION:
    "Business Central", not "your ERP"), and how: push (sent on submit), pull (fetched by the client), or none."""
    ln = next((x for x in rec["lines"] if x["section"] == "data_out" and x.get("field") == "orders"
               and x["label"] == "Verified" and isinstance(x.get("value"), dict)), None)
    if not ln:
        return None
    text = f"{ln['value'].get('what', '')} {ln['value'].get('how', '')}"
    erp = next((n for n in ERP_NAMES if n in text), None)
    how = ("none" if re.search(r"(?i)no order export", text) else "pull" if re.search(r"(?i)\bpull\b", text)
           else "push" if re.search(r"(?i)pushed on submit", text) else "unknown")
    em = next((x for x in rec["lines"] if x["section"] == "error_email" and x.get("field") == "when"
               and x["label"] == "Verified" and "every failed try" in str(x.get("value"))), None)
    return {"erp": erp, "how": how, "line": cite(ln),
            "each_try": f"{cite(em)}; sources {', '.join(em.get('source') or [])}" if em else ""}


def apply_record(fx: dict, key: str, rec: dict) -> dict:
    """apply() for a record already validated (a constructed golden case carries its own: fixture key
    context_inline, validated against SOURCES.json by the runner)."""
    fx = json.loads(json.dumps(fx))
    if key in ("DO-01", "BC-DO-01-L5"):
        ctx = order_context(rec)
        ctx["orders_out"] = orders_out(rec)
        fx["context"] = ctx
        if ctx.get("live_since"):
            fx.setdefault("org", {})["push_live_since"] = ctx["live_since"]
    elif key == "BC-DO-09":
        fx["context"] = feed_context(rec)
    elif key == "EL1":
        fx["context"] = {**data_map_context(rec), "sender": known(rec, "empty_file_sender")}
    elif key == "CO1":  # step 5 (LOCKED 39): the confirm-once marks, and who sends each file (the data map)
        fx["context"] = {**data_map_context(rec), "expected": expected(rec), "outside": known(rec, "outside_catalog")}
    elif key == "RV1":  # follow-ups item 4 (LOCKED 40): whose side each file is on comes from the data map
        fx["context"] = data_map_context(rec)
    elif key == "BC-DO-06":  # LOCKED 43b: the client's yes to "These are tests", by customer
        fx["context"] = {"code": rec["org"], "intended": intended(rec), "tests": test_marks(rec),
                         "orders_out": orders_out(rec)}
    else:
        fx["context"] = {"code": rec["org"], "intended": intended(rec)}
    return fx
