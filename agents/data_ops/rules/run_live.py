"""The live run of Skills 1 to 5 on real reads (main track step 5, plan/tasks/LIVE_RUN.md).

Every read was run by hand through rules/read_guard.py and the Postgres MCP, one org per read, and saved privately
under $DATAOPS_RAW/live_<date>/live_run/<read>_<org id>.json (receipt on top, rows as returned). This script maps
each saved read to its check's fixture shape, runs evaluate() and common.finish(), and writes one run record per
client per run to the private runs folder: every check's run-record line, clean or not, with N of M; the support
note where there is something to explain; any client card as a design only Kylor reads. It prints live codes (L<n>)
only. Nothing here is sent anywhere.

    python3 -I agents/data_ops/rules/run_live.py                  # from the repo root; the 2026-11-06 run
    python3 -I agents/data_ops/rules/run_live.py --raw DIR --out DIR --org 302=L3     # a frozen copy (the test)
    python3 -I agents/data_ops/rules/run_live.py --saved-only --out DIR              # the six, saved reads only
    python3 -I agents/data_ops/rules/run_live.py --rerun 2026-11-12 --out DIR       # the graded rerun's fresh reads
    python3 -I agents/data_ops/rules/run_live.py --saved-only --rerun-plan --out DIR # the rerun's dry run (Stop 1)

--rerun DATE (plan/tasks/RERUN.md section 3): the six clients from $DATAOPS_RAW/live_<DATE>/rerun/<read>_<org id>.json,
each window ending on DATE; the count reads behind CO1 from the same folder (inv_<org id>.json, sales_<org id>.json).
--rerun-plan: a read rules/rerun_reads.py takes off a client's list is "not applicable" with the context record's line
that says so, not "not run" (the dry run on the saved November 6 and 10 reads uses it, so its shape is the rerun's).

--saved-only (follow-ups item 8, for a reviewer): runs the six rerun clients (L1 to L4 on the 2026-11-06 reads; L5 and
L6 on their 2026-11-10 import-log reads) from saved files alone. It opens no database connection: it refuses to start
with a database driver or MCP client loaded, blocks every network socket while it runs, and checks again at the end.
Its output is byte for byte what the plain runner writes from the same saved reads.

The nine checks (plan/SKILLS.md section 3): Skill 1 refused lines (RV1) and file refused whole (DO-06); Skill 2
customers refused (BC-DO-11) and inventory files taking turns (BC-DO-08); Skill 3 feed stopped (BC-DO-09); Skill 4
push failed (BC-DO-01-L5), held back (BC-DO-01-L4) and sent never stored (BC-DO-06); Skill 5 pictures (BC-DO-05).
A check whose read is missing is NOT CHECKED with the reason; a check that doesn't apply says which setting says so.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import a1_push_not_resent as a1  # noqa: E402
import a2_rejected_no_recovery as a2  # noqa: E402
import bc_do_01_l4_held as l4  # noqa: E402
import bc_do_05_pictures as px1  # noqa: E402
import bc_do_06_sent_not_stored as ot6  # noqa: E402
import bc_do_08_inventory_overwrite as ow1  # noqa: E402
import bc_do_09_feed_stopped as fs1  # noqa: E402
import bc_do_11_customers_refused as cr1  # noqa: E402
import confirm_once as co1  # noqa: E402
import context_record  # noqa: E402
import every_load as el1  # noqa: E402
import load_ledger  # noqa: E402
import rerun_reads  # noqa: E402
import rv1_accepted_with_issues as rv1  # noqa: E402
from typed import CardFailed  # noqa: E402
import common  # noqa: E402
from common import NOT_CHECKED, RECORD_TITLES, Result, finish, run_record  # noqa: E402

# Two of the nine checks (RV1, DO-06) write sentences, not templates: common.template_version() says so.

AS_OF = "2026-11-06"
RUN = f"live_{AS_OF}"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RAW = PRIVATE / RUN / "live_run"
RUNS = PRIVATE.parent / "runs"
RELEASE = json.loads((HERE.parent / "evals" / "golden_set.json").read_text(encoding="utf-8"))["release_id"]  # the set it ran against
# Org id -> live code. The key to names is private (fixture_orgs.md). 227 kept its Oct 27 code (L1); 287 is L2.
CODES = {302: "L3", 287: "L2", 273: "L4", 227: "L1"}
# L5 and L6 (LOCKED 32) have one saved read each, the step 4 import-log read of 2026-11-10 (private, every_load_2026-11-10;
# its file name and row shape differ). Org id -> (code, as_of, saved file name per read).
SAVED_TOO = {124: ("L5", "2026-11-10", {"ledger_text": "18_ledger_text_L5.json"}),
             76: ("L6", "2026-11-10", {"ledger_text": "19_ledger_text_L6.json"})}
RAW_STEP4 = PRIVATE / "every_load_2026-11-10" / "results"
DB_MODULES = ("psycopg", "psycopg2", "pg8000", "asyncpg", "sqlalchemy", "mcp")
RERUN_OFF: dict = {}  # --rerun / --rerun-plan: live code -> {read: why it is off the list} (rerun_reads.OFF)
LOADED_BY_ORG = False  # --rerun: the count reads are saved as <prefix>_<org id>.json beside the others
USE_CONTEXT = True  # --no-context: the run as it was before the client context record (the private before/after page)

# Each check's window, as its module declares it, ending on the run day (plan/tasks/LIVE_RUN.md section 1).
WINDOWS = {"BC-DO-01-L5": ("2026-05-10", a1.LOOKBACK_DAYS), "BC-DO-01-L4": ("2026-08-13", None),
           "BC-DO-06": ("2026-10-07", ot6.WINDOW_DAYS), "DO-06": (None, a2.LIVE_SQL_WINDOW_DAYS),
           "RV1": (None, rv1.LOOKBACK_DAYS), "BC-DO-09": (None, 90), "BC-DO-11": (None, cr1.WINDOW_DAYS),
           "BC-DO-08": (None, ow1.WINDOW_DAYS), "BC-DO-05": (None, 45),
           "EL1": (None, el1.LIVE_SQL_WINDOW_DAYS), "CO1": (None, el1.LIVE_SQL_WINDOW_DAYS)}
_WINDOWS_1106 = dict(WINDOWS)
SKILLS = [("Skill 1: Account for every load", ["EL1", "RV1", "CO1", "DO-06"]),
          ("Skill 2: Catch a load that took data away", ["BC-DO-11", "BC-DO-08"]),
          ("Skill 3: Is every feed still arriving?", ["BC-DO-09"]),
          ("Skill 4: Did every order reach the ERP?", ["BC-DO-01-L5", "BC-DO-01-L4", "BC-DO-06"]),
          ("Skill 5: Catch what a load left broken in the catalog", ["BC-DO-05"])]
MODULES = {"RV1": rv1, "DO-06": a2, "BC-DO-11": cr1, "BC-DO-08": ow1, "BC-DO-09": fs1, "BC-DO-01-L5": a1,
           "BC-DO-01-L4": l4, "BC-DO-06": ot6, "BC-DO-05": px1, "EL1": el1, "CO1": co1}
# Step 5 (LOCKED 39): the count reads behind CO1, saved privately as <read>_<live code>.json (rules/loaded_count_reads.py)
LOADED = PRIVATE / "readable_findings_2026-11-10"
LOADED_READS = {"inv": ("Inventory", "active_products_with_stock_row"), "sales": ("Sales Data", "sales_rows")}


TEXT_KEYS = {"RV1", "EL1", "CO1", "BC-DO-05"}  # their fixture's ledger comes from the import-log text read


class Skip(Exception):
    """A check that can't run on this client: kind 'not applicable' (a setting says so) or 'NOT CHECKED' (no read)."""

    def __init__(self, kind: str, why: str):
        super().__init__(why)
        self.kind, self.why = kind, why


def start(key: str) -> str:
    """A check's window start: its fixed date on the 2026-11-06 run, else its days back from the run day."""
    frm, days = WINDOWS[key]
    return frm or since(days)


def since(days: int) -> str:
    return (datetime.fromisoformat(AS_OF) - timedelta(days=days)).strftime("%Y-%m-%d")


_LIMIT = re.compile(r"\bLIMIT\s+(\d+)", re.I)
_STAMPS = ("loaded_at", "created_at", "submit_date", "created")


def read_summary(name: str, d: dict) -> dict:
    """Hardening rule 1: what a saved read returned against its LIMIT and the dates it covered. The import-log reads
    count events (their LIMIT is on events; a row is one file block); every other read counts rows."""
    rows = d.get("rows") or []
    limits = [int(x) for x in _LIMIT.findall(d.get("sql") or "")]
    ledger = name.startswith("ledger_")
    limit = (limits[0] if ledger else limits[-1]) if limits else d.get("limit")
    got = len({r.get("event_id") for r in rows}) if ledger else len(rows)
    stamps = sorted(str(r[k])[:19] for r in rows for k in _STAMPS if isinstance(r, dict) and r.get(k))
    out = {"read": name, "rows": got, "unit": "events" if ledger else "rows", "limit": limit,
           "at_limit": bool(limit) and got >= int(limit), "from": stamps[0] if stamps else None,
           "to": stamps[-1] if stamps else None}
    if RERUN_OFF and d.get("receipt"):  # the rerun's run record carries each read's guard receipt
        out["receipt"] = d["receipt"]
    return out


class Reads:
    def __init__(self, raw: Path, org: int, files: dict | None = None):
        self.raw, self.org, self.files = raw, org, files or {}
        self.used: dict[str, dict] = {}

    def get(self, name: str, *, required: bool = True):
        p = self.raw / (self.files.get(name) or f"{name}_{self.org}.json")
        if not p.exists():
            off = RERUN_OFF.get(getattr(self, "code", ""), {})
            failed = self.raw / f"NOT_CHECKED_{name}_{self.org}.txt"  # the rerun: a read that ran and failed
            if failed.exists():
                why = failed.read_text(encoding="utf-8").splitlines()[-1].replace("NOT CHECKED: ", "")
                why = why.split(" Consider")[0].rstrip(".")
                if required:
                    raise Skip("NOT CHECKED", f"the {name.replace('_', ' ')} read ran on the run day and failed "
                                              f"({why}); it was not run again")
                return None
            if name in off:
                raise Skip("not applicable", f"the {name.replace('_', ' ')} read is off this client's list: {off[name]}")
            if required:
                raise Skip("NOT CHECKED", f"the {name.replace('_', ' ')} read was not run for this client")
            return None
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, list):  # the step 4 reads were saved as a bare list of rows
            d = {"sql": "", "rows": d}
        self.used[name] = read_summary(name, d)
        return d

    def rows(self, name: str, *, required: bool = True):
        d = self.get(name, required=required)
        return None if d is None else d["rows"]


def _ts(v) -> str:
    return str(v).replace("T", " ")[:19]


def _errors(v) -> str:
    """export_errors as stored (a JSON list in text) -> the tries' messages joined by ' | ' (a1.errors_of splits)."""
    if not v:
        return ""
    try:
        items = json.loads(v)
    except (TypeError, ValueError):
        return str(v)
    return " | ".join(str(x) for x in items) if isinstance(items, list) else str(items)


def _ledger(rows: list[dict], frm: str) -> list[dict]:
    out = []
    for r in rows:
        if _ts(r["loaded_at"]) < frm:
            continue
        row = {k: r[k] for k in ("event_id", "loaded_at", "feed", "fatal", "refused_lines", "warnings", "block_chars")}
        row["loaded_at"] = _ts(r["loaded_at"])
        if "block_text" in r:
            row["issues"] = load_ledger.issues_from_text(r["block_text"])
        out.append(row)
    return out


def _gaps(rows: list[dict], what: str, used: dict | None = None) -> list[str]:
    lim = int((used or {}).get("limit") or load_ledger.MAX_EVENTS)  # the event cap the read was bound with
    led = load_ledger.build("", [{**r, "loaded_at": _ts(r["loaded_at"])} for r in rows], max_events=lim)
    return [f"{what}: {g}" for g in led.gaps]


# ------------------------------------------------------------------ one builder per check: reads -> fixture shape

def settings(r: Reads) -> dict:
    row = r.rows("recipients")[0]
    et = row.get("export_type") or ""
    n = (int(row["error_email_recipient_count"] or 0) if "error_email_recipient_count" in row  # the rerun: a count only
         else len(row.get("error_email_recipients") or []))
    return {"export_type": et, "push": et not in ("", "Pull"), "recipients": n}


def fx_a1(r: Reads) -> tuple[dict, list[str]]:
    s = settings(r)
    if not s["push"]:
        raise Skip("not applicable", f"export type is {s['export_type'] or 'blank'}: no order is pushed to an ERP")
    types = r.rows("a1_orders")
    held = r.rows("l4_held", required=False) or [{}]
    submitted = sum(int(t["submitted"] or 0) for t in types)
    exported = sum(int(t["exported"] or 0) for t in types)
    waiting = r.rows("a1_waiting", required=False)
    gaps = []
    if waiting is None:
        if submitted != exported:
            raise Skip("NOT CHECKED", "orders wait for the ERP but the waiting-orders read was not run")
        waiting = []  # nothing waits: every order in the window reached the ERP (a1_orders), so the read was skipped
        gaps.append("waiting-orders read not run: a1_orders shows every order reached the ERP")

    def order(o: dict) -> dict:
        name = " ".join(x for x in (o.get("rep_first_name"), o.get("rep_last_name")) if x)
        return {"number": o["order_number"], "type": o["order_type"], "total": float(o["total"] or 0),
                "created": _ts(o["created_at"])[:10], "created_at": _ts(o["created_at"]),
                "num_failures": int(o["num_failures"] or 0),
                "error_text": _errors(o.get("export_errors")), "customer": o.get("bill_to_company_name"),
                "rep_name": name, "has_customer_number": bool(o.get("customer_num"))}

    failed = r.rows("a1_failed", required=False) or []
    fx = {"header": {"org": r.code, "as_of": AS_OF, "window": f"orders.created_at in [{start('BC-DO-01-L5')}, {AS_OF}]"},
          "org": {"code": s["export_type"], "push": True, "skip_nonconfirmed": bool(held[0].get("skip_nonconfirmed")),
                  "error_recipients": s["recipients"]},
          "window": {"from": start("BC-DO-01-L5"), "to": AS_OF, "days": a1.LOOKBACK_DAYS,
                     "grace_hours": a1.GRACE_HOURS}, "read_status": "ok",
          "orders": {"submitted": submitted, "exported": exported},
          "types_taken": sorted(t["order_type"] for t in types if int(t["exported"] or 0) and t["order_type"]),
          "type_counts": [{"type": t["order_type"], "submitted": int(t["submitted"] or 0), "exported": int(t["exported"] or 0)}
                          for t in types if t["order_type"]],
          "stuck": [order(o) for o in waiting if int(o["num_failures"] or 0) >= 1],
          "waiting_no_failure": [order(o) for o in waiting if not int(o["num_failures"] or 0)],
          "failed_then_exported": [order(o) for o in failed if o.get("is_exported")]}
    # verifier 2026-11-12: the counts read leaves out orders under a day old at the moment it ran; the order rows must
    # too, so the read's own time (its receipt) bounds them
    d = r.get("a1_waiting", required=False) or {}
    m = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)Z", str(d.get("receipt") or ""))
    if m:
        fx["read_at"] = m.group(1)
    return fx, gaps


def fx_l4(r: Reads) -> tuple[dict, list[str]]:
    s = settings(r)
    if not s["push"]:
        raise Skip("not applicable", f"export type is {s['export_type'] or 'blank'}: no order is held from an ERP")
    row = r.rows("l4_held")[0]
    held = [{"n": h["n"], "uuid": h.get("uuid"), "submit": _ts(h.get("submit")), "created": _ts(h.get("created")),
             "total": h.get("total"), "type": h.get("type")} for h in (row.get("held_rows") or [])]
    return {"header": {"org": r.code, "as_of": AS_OF}, "org": r.code,
            "window": {"from": WINDOWS["BC-DO-01-L4"][0], "to": AS_OF,
                       "days": (datetime.fromisoformat(AS_OF) - datetime.fromisoformat(WINDOWS["BC-DO-01-L4"][0])).days},
            "read_status": "ok", "export": {"push": bool(row["push"])},
            "orders": {"submitted": int(row["submitted"]), "exported": int(row["exported"])}, "held": held}, []


def fx_ot6(r: Reads) -> tuple[dict, list[str]]:
    row = r.rows("ot6_sent")[0]
    frm = start("BC-DO-06")
    return {"header": {"org": r.code, "as_of": AS_OF}, "org": r.code,
            "window": {"from": frm, "to": AS_OF, "days": ot6.WINDOW_DAYS}, "read_status": "ok",
            "sent": {"orders": int(row["orders_sent"])}, "stored": int(row["stored"]),
            "repeats_same_total": int(row["repeats_same_total"]),
            "open": {"changed_revisions": int(row["open_changed_revisions"]), "nothing_stored": int(row["open_nothing_stored"]),
                     "with_draft": int(row["open_with_draft"]), "restorable_from_admin": int(row["open_restorable_from_admin"])},
            "examples": []}, ["per-order names (rep, customer, type) not read: the by-order read "
                         + ("is not on the rerun's read list (plan/tasks/RERUN.md section 2)" if RERUN_OFF
                            else "was not in the 40")]


def fx_a2(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_counts")
    return ({"header": {"org": r.code, "as_of": AS_OF}, "ledger": _ledger(rows, since(a2.LIVE_SQL_WINDOW_DAYS))},
            _gaps(rows, "import-log counts read", r.used.get("ledger_counts")))


def fx_rv1(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_text")
    return ({"header": {"org": r.code, "as_of": AS_OF, "window_days": rv1.LOOKBACK_DAYS},
             "ledger": _ledger(rows, since(rv1.LOOKBACK_DAYS))}, _gaps(rows, "import-log text read", r.used.get("ledger_text")))


def fx_fs1(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_counts")
    return ({"header": {"org": r.code}, "org": r.code, "as_of": f"{AS_OF}T23:59:00", "ledger": _ledger(rows, since(90))},
            _gaps(rows, "import-log counts read", r.used.get("ledger_counts")))


def fx_cr1(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_counts")
    text = r.rows("ledger_text", required=False) or []
    gaps = _gaps(rows, "import-log counts read", r.used.get("ledger_counts"))
    cust = [x for x in text if x["feed"] == "Customers" and not int(x["fatal"] or 0)]
    latest = []
    if cust:
        last = max(cust, key=lambda x: _ts(x["loaded_at"]))
        latest = [f"Line {ln}: {msg}" if ln else msg for sev, ln, msg in load_ledger.decode_block(last["block_text"])
                  if sev == "error"]
    else:
        gaps.append("no accepted Customers block in the 45-day text read: the refused lines' wording is not read")
    return ({"header": {"org": r.code}, "as_of": f"{AS_OF}T23:59:00", "ledger": _ledger(rows, since(cr1.WINDOW_DAYS)),
             "customers_now": int(r.rows("cr1_count")[0]["customers_now"]), "customers_now_as_of": AS_OF,
             "customers_now_source": "live_table", "latest_refused": latest, "customers": {}}, gaps)


def fx_ow1(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_counts")
    inv = _ledger([x for x in rows if x["feed"] == "Inventory"], since(ow1.WINDOW_DAYS))
    if not inv:
        last = max((_ts(x["loaded_at"]) for x in rows if x["feed"] == "Inventory"), default=None)
        raise Skip("not applicable", "no inventory load in the 30-day window" +
                   (f" (the last one was {last[:10]})" if last else " or in the 90-day read"))
    coll = r.rows("ow1_collections", required=False)
    off = RERUN_OFF.get(r.code, {})
    if coll is None and "ow1_collections" in off:
        raise Skip("not applicable", f"{len(inv)} inventory loads in the window; the per-collection inventory read is "
                                     f"off this client's list: {off['ow1_collections']}")
    if coll is None:
        raise Skip("NOT CHECKED", f"{len(inv)} inventory loads in the window, but the per-collection inventory read "
                                  "did not fit in the 40-read budget")
    cols = [{"code": c["coll"], "products": int(c["products"]), "with_inv": int(c["with_inv"])} for c in coll]
    text = [x for x in (r.rows("ledger_text", required=False) or []) if x["feed"] == "Inventory"]
    fx = {"header": {"org": r.code, "as_of": AS_OF}, "collections": cols,
          "inv_rows_total": int(coll[0]["inv_rows_total"]) if coll else 0, "ledger": inv}
    if text:
        last = max(text, key=lambda x: _ts(x["loaded_at"]))
        n = sum(1 for sev, _ln, msg in load_ledger.decode_block(last["block_text"]) if "not found" in msg.lower())
        if n:
            fx["last_load_not_found"] = f"{n:,}"
    return fx, _gaps(rows, "import-log counts read", r.used.get("ledger_counts"))


def fx_px1(r: Reads) -> tuple[dict, list[str]]:
    files_d = r.get("px1_files")
    ctx = r.rows("px1_context")
    full = files_d["rows"]
    # hardening rule 1: the check itself refuses a read at its LIMIT (bc_do_05_pictures.evaluate), so the runner
    # passes the read's size and limit and no longer decides for it
    summary = r.used["px1_files"]
    files_read = {"rows": len(full), "limit": summary["limit"] or px1.FILES_LIMIT}
    files = {x["v"] for x in full if x["kind"] == "file" and x["v"]}
    imgs = {x["item"]: (json.loads(x["v"]) if x["v"] else []) for x in full if x["kind"] == "prod"}
    sold = set()
    for x in ctx:
        if x["kind"] == "ordered" and x["v"]:
            sold |= set(x["v"].split("\n"))
    meta = {x["item"]: x["v"].split(" | ") for x in ctx if x["kind"] == "prod"}
    requires = next((x["v"] for x in ctx if x["kind"] == "setting"), "false") == "true"
    new = lambda it: meta.get(it, ["-"])[0] == "true"  # noqa: E731
    missing, no_name, shown = [], [], 0
    for it, lst in imgs.items():
        names = [i["file_name"] for i in lst if isinstance(i, dict) and i.get("file_name")]
        if not names:
            no_name.append([it, it in sold, new(it)])
        elif names[0].lower() in files:
            shown += 1
        else:
            missing.append([it, names[0], it in sold, new(it)])
    keys = {px1.strict_key(m[1]) for m in missing}
    refs: dict[str, set] = {}
    for it, lst in imgs.items():
        for i in lst:
            if isinstance(i, dict) and i.get("file_name"):
                refs.setdefault(i["file_name"].lower(), set()).add(it)
    cand = [[f, bool(refs.get(f))] for f in sorted(files) if px1.strict_key(f) in keys]
    text = [x for x in (r.rows("ledger_text", required=False) or []) if x["feed"] in ("Products", "Images")]
    refused = set()
    for x in text:
        for _sev, _ln, msg in load_ledger.decode_block(x["block_text"]):
            m = px1.REFUSED_LINE.search(msg)
            if m:
                refused.add(m.group(1))
    prods = [x for x in text if x["feed"] == "Products"]
    gaps = _gaps(r.rows("ledger_text", required=False) or [], "import-log text read", r.used.get("ledger_text"))
    return {"header": {"org": r.code, "as_of": AS_OF}, "files_read": files_read, "org": {"requires_photo": requires},
            "active": len(imgs),
            "shown": shown, "missing": missing, "no_name": no_name, "candidate_files": cand,
            "refused_names": sorted(refused), "ledger": _ledger(prods, since(45)),
            "ledger_summary": {"feed": "Products", "loads": len(prods),
                               "days": len({_ts(x["loaded_at"])[:10] for x in prods})}}, gaps


def _text_ledger(rows: list[dict], frm: str) -> list[dict]:
    """The import-log text read as the every-load check reads it: each block's own text kept (EL1, CO1)."""
    return [{**{k: x[k] for k in ("event_id", "feed", "fatal", "refused_lines", "warnings", "block_chars",
                                  "block_text")}, "loaded_at": _ts(x["loaded_at"]),
             "issues": load_ledger.issues_from_text(x["block_text"])}  # CO1 sorts the decoded lines
            for x in rows if _ts(x["loaded_at"]) >= frm]


def fx_el1(r: Reads) -> tuple[dict, list[str]]:
    rows = r.rows("ledger_text")
    return ({"header": {"org": r.code, "as_of": AS_OF}, "ledger": _text_ledger(rows, since(el1.LIVE_SQL_WINDOW_DAYS))},
            _gaps(rows, "import-log text read", r.used.get("ledger_text")))


def loaded_counts(code: str, folder: Path | None = None) -> dict:
    """What loaded, per file type, from the step 5 count reads for this live code (none: {}; CO1 says NOT CHECKED)."""
    out = {}
    for prefix, (feed, metric) in LOADED_READS.items():
        p = (folder or LOADED) / f"{prefix}_{rerun_reads.ORGS[code] if LOADED_BY_ORG else code}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        row = d["rows"][0]
        ld = {"metric": metric, "value": int(row[metric]),
              "read": f"R-{AS_OF[5:7]}{AS_OF[8:10]}-loaded-{prefix}-{code}" if LOADED_BY_ORG else f"R-1110-loaded-{prefix}-{code}",
              "at": str(d.get("ran") or d.get("as_of") or "")[:10]}
        if metric == "active_products_with_stock_row":
            ld["of"] = int(row["active_products"])
        else:
            ld.update(customers_with_sales=int(row["customers_with_sales"]), customers=int(row["customers"]))
        out[feed] = ld
    return out


def fx_co1(r: Reads) -> tuple[dict, list[str]]:
    fx, gaps = fx_el1(r)
    fx["loaded"] = loaded_counts(r.code, r.raw if LOADED_BY_ORG else None)
    # PLAIN_OUTPUT (LOCKED 45a): the items on submitted orders in the last year, from the pictures check's saved read
    # (px1_context, kind "ordered"); with it a related item that isn't a product can say what it costs. No read: absent.
    ctx = r.rows("px1_context", required=False)
    if ctx:
        fx["ordered_items"] = sorted({i for x in ctx if x["kind"] == "ordered" and x["v"] for i in x["v"].split("\n")})
        fx["ordered_read"] = (r.used.get("px1_context") or {}).get("receipt") or "px1_context"
    return fx, gaps


BUILD = {"EL1": fx_el1, "CO1": fx_co1, "RV1": fx_rv1, "DO-06": fx_a2, "BC-DO-11": fx_cr1, "BC-DO-08": fx_ow1, "BC-DO-09": fx_fs1,
         "BC-DO-01-L5": fx_a1, "BC-DO-01-L4": fx_l4, "BC-DO-06": fx_ot6, "BC-DO-05": fx_px1}


def run_check(key: str, r: Reads) -> dict:
    title = RECORD_TITLES.get(key, key)
    r.used = {}
    try:
        fx, gaps = BUILD[key](r)
    except Skip as s:
        line = f"{title}: {s.kind}: {s.why}."
        return {"key": key, "title": title, "outcome": s.kind, "record_line": line, "note": "", "card": "",
                "audience": "run_record", "evaluated": 0, "in_scope": 0, "gaps": [], "record": None}
    # the rerun (Stop 2): the check's ledger knows the event cap its read was bound with (L2 8,000; L5 15,000 and 7,000)
    lim = (r.used.get("ledger_text" if key in TEXT_KEYS else "ledger_counts") or {}).get("limit")
    if lim and isinstance(fx, dict) and "ledger" in fx:
        fx.setdefault("header", {})["max_events"] = int(lim)
    if USE_CONTEXT:  # the client context record (main track step 3), by live code; no record: the fixture unchanged
        fx = context_record.apply(fx, key, r.code)
    try:
        res: Result = finish(MODULES[key].evaluate(fx), key)
    except CardFailed as e:  # the check's own claim guard refused its output on this data: say so, never pass
        line = f"{title}: NOT CHECKED: the check ran but its output failed its own claim check ({e})."
        return {"key": key, "title": title, "outcome": "NOT CHECKED", "record_line": line, "note": "", "card": "",
                "audience": "run_record", "evaluated": 0, "in_scope": 0, "gaps": gaps, "record": None,
                "failed": str(e)}
    win = WINDOWS[key]
    frm = win[0] or since(win[1])
    rec = run_record(res, contract=key, org=r.code, inputs={"as_of": AS_OF, "window": {"from": frm, "to": AS_OF}},
                     facts_used=[], facts={}, release_id=RELEASE, gaps=gaps, reads=list(r.used.values()))
    return {"key": key, "title": title, "outcome": res.outcome, "record_line": res.record_line, "note": res.note or "",
            "card": res.answer if res.audience == "client" else "", "audience": res.audience,
            "support": res.answer if res.audience == "support" else "",  # LOCKED 45(b): the support output, three parts
            "evaluated": res.evaluated, "in_scope": res.in_scope, "gaps": gaps, "record": rec}


def run_client(raw: Path, org: int, code: str, files: dict | None = None) -> dict:
    r = Reads(raw, org, files)
    r.code = code
    checks = [run_check(k, r) for _skill, keys in SKILLS for k in keys]
    ran = [c for c in checks if c["outcome"] not in ("not applicable", "NOT CHECKED", NOT_CHECKED)]
    return {"run_id": f"live-run-{code}-{AS_OF}", "org": code, "as_of": AS_OF, "release_id": RELEASE,
            "code": common.code_version(), "checks_run": f"{len(ran)} of {len(checks)} checks ran",
            "skills": [{"skill": s, "checks": [c for c in checks if c["key"] in keys]} for s, keys in SKILLS]}


class SavedOnly:
    """No database connection while it holds (follow-ups item 8): no driver or MCP module may be loaded, and every
    socket is refused. A read of a saved file needs neither."""

    def __enter__(self):
        import socket
        self._loaded()
        self.socket = socket
        self._orig = (socket.socket, socket.create_connection)

        def refuse(*_a, **_k):
            raise ConnectionRefusedError("run_live --saved-only: no network or database connection")
        socket.socket, socket.create_connection = refuse, refuse
        return self

    def __exit__(self, *exc):
        self.socket.socket, self.socket.create_connection = self._orig
        self._loaded()
        return False

    @staticmethod
    def _loaded():
        bad = sorted(m for m in sys.modules if m.split(".")[0] in DB_MODULES)
        if bad:
            raise RuntimeError(f"run_live --saved-only: a database driver or MCP client is loaded: {bad}")


def write_run(rec: dict, out: Path) -> None:
    (out / f"{rec['run_id']}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str) + "\n",
                                               encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=RUNS)
    parser.add_argument("--org", action="append", default=[], help="id=code (default: the six rerun clients)")
    parser.add_argument("--no-context", action="store_true", help="run without the client context record (before)")
    parser.add_argument("--saved-only", action="store_true",
                        help="the six rerun clients from saved reads, with no database connection possible")
    parser.add_argument("--raw-step4", type=Path, default=RAW_STEP4, help="where L5's and L6's saved reads are")
    parser.add_argument("--rerun", metavar="DATE", help="the graded rerun's fresh reads for the six, as of DATE")
    parser.add_argument("--rerun-plan", action="store_true", help="reads off a client's rerun list are not applicable")
    a = parser.parse_args(argv)
    global USE_CONTEXT, AS_OF, RERUN_OFF, LOADED_BY_ORG
    USE_CONTEXT = not a.no_context
    RERUN_OFF = rerun_reads.OFF if (a.rerun or a.rerun_plan) else {}
    LOADED_BY_ORG = bool(a.rerun)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.rerun:  # the six from one fresh folder, every window ending on the run day (A1's and OT6's too)
        WINDOWS.update({"BC-DO-01-L5": (None, a1.LOOKBACK_DAYS), "BC-DO-06": (None, ot6.WINDOW_DAYS)})
        raw = PRIVATE / f"live_{a.rerun}" / "rerun" if a.raw == RAW else a.raw
        jobs = [(raw, org, code, a.rerun, None) for code, org in rerun_reads.ORGS.items()]
    elif a.org:  # named clients from one raw folder (the frozen copy in the test)
        jobs = [(a.raw, int(k), v, "2026-11-06", None) for k, v in (x.split("=", 1) for x in a.org)]
    else:  # the six rerun clients (follow-ups item 8): L1 to L4 on the Nov 6 reads, L5 and L6 on their Nov 10 read
        jobs = [(a.raw, org, code, "2026-11-06", None) for org, code in CODES.items()]
        jobs += [(a.raw_step4, org, code, as_of, files) for org, (code, as_of, files) in SAVED_TOO.items()]
    guard = SavedOnly() if a.saved_only else contextlib.nullcontext()
    try:
        with guard:
            for raw, org, code, as_of, files in jobs:
                AS_OF = as_of
                rec = run_client(raw, org, code, files)
                write_run(rec, a.out)
                print(f"{code}: {rec['checks_run']}")
                for s in rec["skills"]:
                    for c in s["checks"]:
                        print(f"  [{c['outcome']}] {c['key']} -> {c['audience']}")
    finally:
        AS_OF = "2026-11-06"
        RERUN_OFF, LOADED_BY_ORG = {}, False
        WINDOWS.update(_WINDOWS_1106)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
