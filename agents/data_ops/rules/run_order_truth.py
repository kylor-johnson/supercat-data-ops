"""Run the order-truth rules (BC-DO-06, BC-DO-07, BC-DO-01 L4) on live reads of the ticket orgs and write one
run record per run to the private folder (HC-DO-01 obligation 1; Kylor's call 2026-10-30: run records
stay private until there is a capture policy).

The reads were run through the Postgres MCP by hand (one org per query) and saved under
$DATAOPS_RAW/live_<date> with real org ids. This script maps them to the fixture shape, runs
evaluate(), and writes $DATAOPS_RAW/../runs/<run_id>.json. Card v2 (2026-11-03): the cards name real reps,
customers and order numbers from the private card v2 reads, so what it prints is private too: never paste it into
the repo.

    python3 -I agents/data_ops/rules/run_order_truth.py            # from the repo root
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import a1_push_not_resent as r5  # noqa: E402
import bc_do_01_l4_held as r4  # noqa: E402
import bc_do_06_sent_not_stored as r6  # noqa: E402
import bc_do_07_exposed_builds as r7  # noqa: E402
from common import finish, run_record  # noqa: E402

RUN = "live_2026-11-02"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RAW = PRIVATE / RUN
RUNS = PRIVATE.parent / "runs"
RELEASE = "data-ops-v0.15"
# Card v2 reads (2026-11-03): rep, customer and type per open or held order; rep names per exposed rep; tickets.
V2 = PRIVATE / "live_2026-11-03"
# Pseudonym key is private (fixture_orgs.md); only the codes appear here.
PSEUDONYMS = {164: "F26", 69: "F31", 87: "F37", 76: "F24", 107: "F27", 287: "F28", 90: "F29", 248: "F30", 161: "F33", 22: "F34", 55: "F38", 88: "F39"}
# The push orgs read for L4 that are not ticket orgs (BC-DO-01 L4 runs only).
L4_ONLY = {11: "F40", 34: "F41", 89: "F42", 94: "F43", 120: "F44", 124: "F45", 136: "F46", 168: "F47", 227: "F48", 232: "F49", 250: "F50"}
CODES = {**PSEUDONYMS, **L4_ONLY}


def load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def load_v2(name: str) -> dict:
    """Card v2 reads, when present (private). Without them the cards name no one and say so."""
    path = V2 / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


NAMES = load_v2("card_v2_names")
SKIP = load_v2("l4_skip")
REP_NAMES = load_v2("card_v2_reps")
TICKETS = json.loads((PRIVATE.parent / "briefing" / "tickets.json").read_text(encoding="utf-8")) \
    if (PRIVATE.parent / "briefing" / "tickets.json").exists() else {}


def base_number(n: str) -> str:
    return n.rsplit("-", 1)[0] if n.count("-") >= 3 else n


def login_input(raw: dict) -> dict:
    code = PSEUDONYMS[raw["org_id"]]
    names = REP_NAMES.get(str(raw["org_id"]), {})
    if "rows" in raw:
        reps = [{"id": f"{code}-R{i + 1}", "last_login": r["last_login"][:10], "latest_build": r["latest_build"],
                 "devices": r.get("devices"), "name": names.get(str(r.get("user_id")))} for i, r in enumerate(raw["rows"])]
    else:  # per-build counts plus rows for reps not on the current build
        reps = [{"id": f"{code}-R{i + 1}", "last_login": r["last_login"], "latest_build": r["latest_build"],
                 "devices": r.get("devices"), "name": names.get(str(r.get("user_id")))} for i, r in enumerate(raw["reps_not_current"])]
        n = len(reps)
        for build, count in raw["builds"].items():
            if build == "20260909":
                reps += [{"id": f"{code}-R{n + k + 1}", "last_login": None, "latest_build": build, "devices": None} for k in range(count)]
    return {"org": code, "window_days": 30, "reps": reps}


def audit_input(org_id: int, window: dict, c: dict, read_status: str = "ok") -> dict:
    """c: orders (by uuid), stored, repeats, changed, nothing, with_draft, restorable."""
    return {"org": PSEUDONYMS[org_id], "window": window, "read_status": read_status,
            "sent": {"orders": c.get("orders", 0)}, "stored": c.get("stored"), "repeats_same_total": c.get("repeats", 0),
            "open": {"changed_revisions": c.get("changed", 0), "nothing_stored": c.get("nothing", 0),
                     "with_draft": c.get("with_draft", 0), "restorable_from_admin": c.get("restorable", 0)}}


def l4_input(org_id: int, counts: dict, rows: list[dict]) -> dict:
    """One push org's L4 read: counts plus the held rows, with order numbers replaced by pseudonyms."""
    code = CODES[org_id]
    held = []
    for i, r in enumerate(rows):
        suffix = r["n"].rsplit("-", 1)[-1] if r["n"].count("-") >= 3 else ""
        sent = next((c["created"] for c in r.get("same_uuid", []) if c.get("is_exported")), None)
        v2 = NAMES.get("l4", {}).get(str(org_id), {})
        earlier = next(({"number": c["n"], "type": c.get("type"), "total": c.get("total")}
                        for c in r.get("same_uuid", []) if c.get("is_exported")), None)
        held.append({"number": r["n"], "submitted": r["submit"], "stored": r.get("created"),
                     "total": r["total"], "type": r["type"], "earlier_copy_sent": sent, "earlier_copy": earlier,
                     "rep_name": v2.get("rep") if v2.get("number") == r["n"] else None,
                     "customer": v2.get("customer") if v2.get("number") == r["n"] else None})
    return {"org": code, "window": {"from": "2026-08-13", "to": "2026-11-02", "days": 81}, "read_status": "ok",
            "export": {"push": True, **({"skip_nonconfirmed": SKIP[str(org_id)]} if str(org_id) in SKIP else {})},
            "orders": {"submitted": counts["submitted"], "exported": counts["exported"]},
            "held": held}


def main() -> int:
    RUNS.mkdir(parents=True, exist_ok=True)
    runs = []
    for org_id in PSEUDONYMS:
        runs.append((r7, "BC-DO-07", org_id, login_input(load(f"login_{org_id}")), {"window_days": 30, "as_of": "2026-11-03T00:20Z"}, []))
    # BC-DO-06, Sep 1 to Nov 2 (Oct 1 for F24: the Sep read timed out). By order; derived from the by-number
    # reads plus row-level detail where no direct by-order read was run (fixture headers say which).
    sep = {"from": "2026-09-01", "to": "2026-11-02", "days": 63}
    oct1 = {"from": "2026-10-01", "to": "2026-11-02", "days": 33}
    audit = {
        164: (sep, {"orders": 836, "stored": 836}),
        69: (sep, {"orders": 3194, "stored": 3194}),
        87: (sep, {"orders": 1593, "stored": 1593}),
        107: (sep, {"orders": 499, "stored": 499}),
        287: (sep, {"orders": 34, "stored": 33, "nothing": 1, "with_draft": 1, "restorable": 1}),
        90: (sep, {"orders": 115, "stored": 110, "repeats": 1, "nothing": 4, "with_draft": 4, "restorable": 4}),
        248: (sep, {"orders": 1459, "stored": 1459}),
        161: (sep, {"orders": 677, "stored": 677}),
        22: (sep, {"orders": 995, "stored": 986, "repeats": 9}),
        55: (sep, {"orders": 1630, "stored": 1630}),
        88: (sep, {"orders": 949, "stored": 949}),
        76: (oct1, {"orders": 437, "stored": 430, "repeats": 4, "nothing": 3, "with_draft": 3, "restorable": 2}),
    }
    # The open new orders' rows (read 2026-11-02/03, private), so the card can list them with totals. A row is an
    # open new order when it is not a revision; items from the draft; restorable needs items (Order Recovery's rule).
    import re
    open_rows = load("audit_open_rows")["rows"]

    def examples(org_id: int) -> list[dict]:
        out = []
        for row in open_rows.get(str(org_id), []):
            if row[5] is not False:
                continue
            m = re.search(r"items=(\d+)", str(row[7]))
            items = int(m.group(1)) if m else None
            v2 = next((x for x in NAMES.get("ot6", {}).get(str(org_id), [])
                       if base_number(x["number"]) == base_number(row[0]) or x["number"] == row[0]), {})
            out.append({"number": row[0], "sent": row[1][:10], "rep": row[4], "total": row[3], "items": items,
                        "restorable": bool(items), "stored_as": None, "rep_name": v2.get("rep"),
                        "customer": v2.get("customer"), "type": v2.get("type"),
                        "has_customer_number": bool(v2.get("customer_num")) if v2 else None})
        return out

    for org_id, (win, counts) in audit.items():
        direct = org_id not in (164, 69, 87)  # the other nine were re-read directly by order on 2026-11-03
        fx6 = audit_input(org_id, win, counts)
        if examples(org_id):
            fx6["examples"] = examples(org_id)
        if TICKETS.get(str(org_id)):
            fx6["briefing"] = {"tickets": TICKETS[str(org_id)]}
        runs.append((r6, "BC-DO-06", org_id, fx6,
                     {"window": win, "as_of": "2026-11-03T18:00Z" if direct else "2026-11-03T00:30Z"},
                     ["LIMIT not hit", "drafts used as presence only",
                      "direct by-order read (F24 in two halves)" if direct else "direct by-order read"]))
    # BC-DO-06, August, direct by-order reads at F26 and F31 (the storm month; support reviewed Aug 4-12 with these orgs)
    aug = {"from": "2026-08-01", "to": "2026-08-31", "days": 31}
    # With the org briefing (R2, OT6 v0.3): private briefing/reviewed.json and the per-day groups read 2026-11-03.
    brief = json.loads((PRIVATE.parent / "briefing" / "reviewed.json").read_text(encoding="utf-8"))
    groups = load("groups_aug_2026-11-03")
    for org_id, counts in ((164, {"orders": 5438, "stored": 4001, "repeats": 1169, "changed": 268, "with_draft": 268}),
                           (69, {"orders": 7270, "stored": 6525, "repeats": 518, "changed": 227, "with_draft": 227})):
        fx = audit_input(org_id, aug, counts)
        org_brief = brief["orgs"].get(str(org_id), {})
        fx["briefing"] = {"reviewed": org_brief.get("reviewed", []), "set_aside": brief["default_set_aside"]}
        fx["open_groups"] = [{"day": d, "class": "changed", "reviewed": r, "n": n, "with_draft": n, "restorable": 0}
                             for d, n, r in groups[str(org_id)]]
        runs.append((r6, "BC-DO-06", org_id, fx, {"window": aug, "as_of": "2026-11-03T17:30Z", "briefing": "private briefing/reviewed.json"},
                     ["reviewed matched by base number", "set-aside period by decision, not a review"]))

    # BC-DO-01 L4, every active push org, 13 Aug to 2 Nov (one read per org; held rows from per-order reads)
    l4 = load("l4_push_orgs")
    for org_id_s, counts in l4["orgs"].items():
        org_id = int(org_id_s)
        runs.append((r4, "BC-DO-01-L4", org_id, l4_input(org_id, counts, l4["held_rows"].get(org_id_s, [])),
                     {"window": {"from": "2026-08-13", "to": "2026-11-02", "days": 81}, "as_of": "2026-11-03T01:00Z"},
                     ["held rows LIMIT 20 not hit", "hold reason not stored on the order (Rollbar only): not read"]))

    # BC-DO-01 L5 (A1 v0.3), the four connector orgs read 2026-11-03 (private connectors_2026-11-03.json)
    conn = load_v2("connectors_2026-11-03")
    codes5 = {287: "F28", 227: "F48", 120: "F44", 302: "F22"}
    for org_id, code in codes5.items():
        o = (conn.get("orgs") or {}).get(str(org_id))
        if not o:
            continue
        rows = [r for r in o.get("stuck", []) if r.get("num_failures")]
        waiting = [r for r in o.get("stuck", []) if not r.get("num_failures")]
        conv = lambda r: {"number": r["number"], "type": r["type"], "total": r["total"], "created": r["created"],  # noqa: E731
                          "num_failures": r.get("num_failures", 0), "error_text": r.get("error_text") or r.get("error"),
                          "customer": r.get("customer"), "rep_name": r.get("rep"),
                          "has_customer_number": r.get("customer_num") is not None if "customer_num" in r else None}
        CODES.setdefault(org_id, code)
        fx5 = {"org": {"code": code, "push": True, "skip_nonconfirmed": False,
                       **({"error_recipients": o["error_recipients"]} if "error_recipients" in o else {})},
               "window": {"from": "2026-10-04", "to": "2026-11-03", "days": 30}, "read_status": "ok",
               "orders": {"submitted": o["orders_30d"]["submitted"], "exported": o["orders_30d"]["exported"]},
               "types_taken": o.get("types_taken") or [], "stuck": [conv(r) for r in rows],
               "waiting_no_failure": [conv(r) for r in waiting]}
        runs.append((r5, "BC-DO-01-L5", org_id, fx5, {"window": fx5["window"], "as_of": "2026-11-03T20:00Z"},
                     ["orders by created_at, 30 days", "skip_nonconfirmed read for these orgs: false"]))

    # BC-DO-09 (FS1 v0.1), the feed reads of 2026-11-03 (F28 first runs per day; F22 days only)
    import bc_do_09_feed_stopped as r9
    f28 = load_v2("feed_287_firsts")
    if f28:
        runs.append((r9, "BC-DO-09", 287, {"org": "F28", "as_of": "2026-11-03T08:20:00", "firsts": f28["firsts"]},
                     {"as_of": "2026-11-03T08:20Z", "window_days": 90}, ["every file block read; fatal blocks are failed loads"]))
    f22 = load_v2("feed_302_firsts")
    if f22:
        CODES.setdefault(302, "F22")
        runs.append((r9, "BC-DO-09", 302, {"org": "F22", "as_of": "2026-11-03T08:20:00", "firsts": f22["firsts"]},
                     {"as_of": "2026-11-03T08:20Z", "window_days": 90}, ["every file block read"]))

    for rule, contract, org_id, fx, inputs, gaps in runs:
        result = finish(rule.evaluate(fx), contract)
        org = CODES[org_id]
        facts_used = next((f for f in result.facts if f.startswith("facts used")), "")
        record = run_record(result, contract=contract, org=org, inputs=inputs, facts_used=[facts_used], facts=fx,
                            release_id=RELEASE, gaps=gaps)
        path = RUNS / f"{record['run_id']}.json"
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{org} {contract} {result.rule_id} v{result.rule_version} -> {result.outcome} "
              f"(evaluated {result.evaluated} of {result.in_scope}); record {path.name}")
        print(f"  run record: {result.record_line}")
        print(f"  {result.answer}")
        if record["banned_hits"]:
            print(f"  BANNED: {record['banned_hits']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
