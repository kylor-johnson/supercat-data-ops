"""The fleet line: one line per active client, in the import account's words (evals/FLEET_LINE_DESIGN.md; Kylor's yes of
2026-11-18 cleared its gate). Counts only. No client is named here: the 93 org ids come from supercat-4.0's
`ttfv/active_orgs.csv` (read at run time, never copied into the repo), and every per-client row stays in the private
folder. The repo holds the method and the counts of lines by status (evals/FLEET_LINE_2026-11-18.md).

Designed as three reads per client; run (2026-11-18) as one statement per client holding all three parts (FLEET_ALL_SQL;
evals/FLEET_LINE_2026-11-18.md says why), each one org, through rules/read_guard.py, with a LIMIT and a date window:
  1. fleet_loads    the import log's counts per file kind over 90 days (no message text);
  2. fleet_orders   orders over 30 days (submitted, sent, stuck after a failed try and over a day old) plus the client's
                    settings on the same organizations row (export type as a class only: push, pull or blank; error-email
                    recipients counted; skip non-confirmed orders). The design's read 3 (settings) is folded in here
                    because it is one row of the organizations table the orders read already joins; 2b keeps its own
                    read, so a client is still three reads;
  2b. fleet_unsaved orders sent from an iPad over 10 days and how many aren't saved in eCat (the audit log against
                    orders), split out so a timeout costs one count and not the line.

    python3 -I agents/data_ops/rules/fleet_line.py --bind-dir DIR        # writes bound_<read>_<org>.sql (receipt on top)
    python3 -I agents/data_ops/rules/fleet_line.py --build DIR --out F    # the lines, from the saved <read>_<org>.json

Neither runs a read: the reads go through the Postgres MCP one at a time (SELECT only), saved privately with their
receipts. The line rules (FLEET_LINE_DESIGN.md, "How each line is judged"):
  - a file kind is automated (daily) when it came in on 80% or more of the last 90 days; it needs a look when neither of
    the last 2 days has it. A file kind under 80% is by hand: never a look on rhythm alone;
  - a whole-file refusal with no good update of the same kind within a day needs a look;
  - customers: refused lines in its latest update need a look;
  - orders (push clients): an order stuck after a failed try, more than a day old, needs a look;
  - orders (all): an order sent from an iPad and not saved in eCat needs a look;
  - error emails: none set while a file kind is daily needs a look.
A platform line: the same file kind missing (a daily kind with neither of the last 2 days) or refused whole on one day at
3 or more clients. Nothing on a fleet line is "Known": no context record exists for most clients, so a line is a pointer,
never a finding about a client. Warnings are counted, never raised. Products shrinking is not read (a gap).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import read_guard  # noqa: E402

AS_OF = "2026-11-18"
TO = "2026-11-19"  # the window ends the day after the reads (the whole of the read day)
DAILY_SHARE = 0.80
PLATFORM_AT = 3
SUPERCAT40 = Path("~/repos/supercat-4.0").expanduser()

FLEET_LOADS_SQL = """WITH e AS (SELECT e.id, e.created_at, e.data FROM import_events e WHERE e.organization_id = :org_id
AND e.created_at >= :from AND e.created_at < :to ORDER BY e.created_at DESC LIMIT 20000),
b AS (SELECT e.created_at AS at, x.n, x.blk FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - ')))
WITH ORDINALITY AS x(blk, n)),
f AS (SELECT split_part(b.blk, chr(10), 1) AS feed, b.at, (b.blk LIKE '%:fatal%') AS fatal,
(length(b.blk) - length(replace(b.blk, ':error', ''))) / 6 AS errs,
(length(b.blk) - length(replace(b.blk, ':warning', ''))) / 8 AS warns FROM b WHERE b.n > 1)
SELECT f.feed, count(*) AS updates, count(DISTINCT f.at::date) AS days, max(f.at)::date::text AS last_day,
(SELECT count(*) FROM e) AS events,
count(*) FILTER (WHERE f.fatal) AS refused_whole,
string_agg(DISTINCT f.at::date::text, ' ') FILTER (WHERE f.fatal AND NOT EXISTS (SELECT 1 FROM f g WHERE g.feed = f.feed
AND NOT g.fatal AND g.at > f.at AND g.at <= f.at + interval '1 day')) AS refused_not_recovered,
sum(f.errs) AS refused_lines, sum(f.warns) AS warnings, (array_agg(f.errs ORDER BY f.at DESC))[1] AS latest_refused_lines,
count(DISTINCT f.at::date) FILTER (WHERE f.at >= :last2) AS in_last2
FROM f GROUP BY f.feed ORDER BY f.feed LIMIT 300"""

FLEET_ORDERS_SQL = """SELECT CASE WHEN COALESCE(g.export_type, '') = '' THEN 'blank' WHEN g.export_type = 'Pull' THEN 'pull'
ELSE 'push' END AS export_class, COALESCE(g.skip_nonconfirmed_orders, false) AS skip_nonconfirmed,
COALESCE(json_array_length(g.properties -> 'error_email_recipients'), 0) AS error_email_recipients,
count(o.id) AS submitted, count(o.id) FILTER (WHERE o.is_exported) AS sent,
count(o.id) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported AND o.submit_date < :day_ago) AS stuck,
(min(o.submit_date) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported AND o.submit_date < :day_ago))::date::text
AS first_stuck
FROM organizations g LEFT JOIN orders o ON o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
AND NOT COALESCE(o.is_marked_deleted, false) AND o.submit_date >= :from AND o.submit_date < :to
WHERE g.id = :org_id GROUP BY 1, 2, 3 LIMIT 5"""

FLEET_UNSAVED_SQL = """WITH a AS (SELECT a.created_at, substring(a.data from '"order_number" *: *"([^"]*)"') AS onum,
substring(a.data from '"uuid" *: *"([^"]*)"') AS uuid FROM audit_log_entries a
WHERE a.parent_type = 'OrgUser' AND a.event = 'order submission'
AND a.parent_id IN (SELECT id FROM org_users WHERE organization_id = :org_id)
AND a.created_at >= :from AND a.created_at < :to ORDER BY a.created_at DESC LIMIT 20000),
l AS (SELECT DISTINCT ON (uuid) uuid, onum, created_at AS last_sent FROM a WHERE uuid IS NOT NULL ORDER BY uuid, created_at DESC)
SELECT count(*) AS orders_sent, count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = :org_id
AND (o.order_number = l.onum OR o.uuid = l.uuid))) AS not_saved FROM l"""

# The three read kinds in one statement per client (one org, one receipt), returning one compact row. Run this way on
# 2026-11-18 after the first four clients ran as three separate reads: 279 MCP calls would have spent most of the
# builder's token budget on SQL text. The three parts are the three reads above, unchanged in what they count; the
# loads part returns each file kind as "kind:days:days in the last 2:refused whole and not recovered (days, ';'):refused
# lines in the latest update". A timeout now costs the client's whole line (NOT CHECKED), not one count.
FLEET_ALL_SQL = """WITH e AS (SELECT e.id, e.created_at, e.data FROM import_events e WHERE e.organization_id = :org_id
AND e.created_at >= :from AND e.created_at < :to ORDER BY e.created_at DESC LIMIT 20000),
b AS (SELECT e.created_at AS at, x.n, x.blk FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - ')))
WITH ORDINALITY AS x(blk, n)),
f AS (SELECT split_part(b.blk, chr(10), 1) AS feed, b.at, (b.blk LIKE '%:fatal%') AS fatal,
(length(b.blk) - length(replace(b.blk, ':error', ''))) / 6 AS errs FROM b WHERE b.n > 1),
k AS (SELECT f.feed, count(DISTINCT f.at::date) AS days, count(DISTINCT f.at::date) FILTER (WHERE f.at >= :last2) AS l2,
string_agg(DISTINCT f.at::date::text, ';') FILTER (WHERE f.fatal AND NOT EXISTS (SELECT 1 FROM f g WHERE g.feed = f.feed
AND NOT g.fatal AND g.at > f.at AND g.at <= f.at + interval '1 day')) AS nr, (array_agg(f.errs ORDER BY f.at DESC))[1] AS lr
FROM f GROUP BY f.feed),
a AS (SELECT a.created_at, substring(a.data from '"order_number" *: *"([^"]*)"') AS onum,
substring(a.data from '"uuid" *: *"([^"]*)"') AS uuid FROM audit_log_entries a
WHERE a.parent_type = 'OrgUser' AND a.event = 'order submission'
AND a.parent_id IN (SELECT id FROM org_users WHERE organization_id = :org_id)
AND a.created_at >= :from10 AND a.created_at < :to ORDER BY a.created_at DESC LIMIT 20000),
l AS (SELECT DISTINCT ON (uuid) uuid, onum FROM a WHERE uuid IS NOT NULL ORDER BY uuid, created_at DESC),
o AS (SELECT count(o.id) AS sub, count(o.id) FILTER (WHERE o.is_exported) AS sent,
count(o.id) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported AND o.submit_date < :day_ago) AS stuck,
(min(o.submit_date) FILTER (WHERE o.num_failures >= 1 AND o.to_export AND NOT o.is_exported AND o.submit_date < :day_ago))::date::text AS fs
FROM orders o WHERE o.organization_id = :org_id AND o.is_submitted AND o.order_state = 'active'
AND NOT COALESCE(o.is_marked_deleted, false) AND o.submit_date >= :from30 AND o.submit_date < :to)
SELECT CASE WHEN COALESCE(g.export_type, '') = '' THEN 'blank' WHEN g.export_type = 'Pull' THEN 'pull' ELSE 'push' END AS x,
COALESCE(json_array_length(g.properties -> 'error_email_recipients'), 0) AS em, COALESCE(g.skip_nonconfirmed_orders, false) AS sk,
(SELECT count(*) FROM e) AS ev, (SELECT string_agg(concat_ws(':', k.feed, k.days, k.l2, COALESCE(k.nr, ''), k.lr), '|' ORDER BY k.feed) FROM k) AS kinds,
(SELECT concat_ws(':', o.sub, o.sent, o.stuck, o.fs) FROM o) AS ord,
(SELECT concat_ws(':', count(*), count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM orders q WHERE q.organization_id = :org_id
AND (q.order_number = l.onum OR q.uuid = l.uuid)))) FROM l) AS ipad
FROM organizations g WHERE g.id = :org_id LIMIT 1"""

READS = ("fleet_loads", "fleet_orders", "fleet_unsaved")


def active_orgs() -> list[dict]:
    """The 93 active orgs (id, name, shortname), read from supercat-4.0 origin/main at run time: private use only."""
    out = subprocess.run(["git", "show", "origin/main:ttfv/active_orgs.csv"], cwd=SUPERCAT40, capture_output=True,
                         text=True, check=True).stdout
    return [dict(r, id=int(r["id"])) for r in csv.DictReader(io.StringIO(out))]


def bound(read: str, org: int) -> tuple[str, dict]:
    to = date.fromisoformat(TO)
    if read == "fleet_all":
        return read_guard.bind(FLEET_ALL_SQL, org, window=("import_events", "created_at"),
                               binds={"from": str(to - timedelta(days=90)), "to": TO, "last2": str(to - timedelta(days=2)),
                                      "from10": str(to - timedelta(days=10)), "from30": str(to - timedelta(days=30)),
                                      "day_ago": AS_OF})
    if read == "fleet_loads":
        return read_guard.bind(FLEET_LOADS_SQL, org, window=("import_events", "created_at"),
                               binds={"from": str(to - timedelta(days=90)), "to": TO, "last2": str(to - timedelta(days=2))})
    if read == "fleet_orders":
        return read_guard.bind(FLEET_ORDERS_SQL, org, window=("orders", "submit_date"),
                               binds={"from": str(to - timedelta(days=30)), "to": TO, "day_ago": AS_OF})
    return read_guard.bind(FLEET_UNSAVED_SQL, org, window=("audit_log_entries", "created_at"),
                           binds={"from": str(to - timedelta(days=10)), "to": TO})


# ------------------------------------------------------------------------------------------------ the line rules

def parse(row: dict) -> dict:
    """The fleet_all row as numbers: each file kind (days in 90, days in the last 2, refused whole and not recovered,
    refused lines in its latest update), the orders (submitted, sent, stuck, first stuck) and the iPad count (sent,
    not saved)."""
    kinds = {}
    for part in (row.get("kinds") or "").split("|"):
        if not part:
            continue
        bits = part.rsplit(":", 4)
        name, days, l2, nr, lr = bits
        kinds[name] = {"days": int(days), "l2": int(l2), "nr": [d for d in nr.split(";") if d], "lr": int(lr or 0)}
    o = (row.get("ord") or "0:0:0").split(":")
    i = (row.get("ipad") or "0:0").split(":")
    return {"export": row["x"], "emails": int(row["em"]), "skip": bool(row["sk"]), "events": int(row["ev"] or 0),
            "kinds": kinds, "submitted": int(o[0]), "sent": int(o[1]), "stuck": int(o[2]),
            "first_stuck": o[3] if len(o) > 3 else None, "ipad_sent": int(i[0]), "not_saved": int(i[1])}


def judge(org: int, row: dict | None, covered: set = frozenset()) -> dict:
    """One client's fleet line from its saved read (None: the read failed: NOT CHECKED)."""
    if row is None:
        return {"org": org, "status": "Not checked", "look": [], "platform": [], "facts": None}
    f = parse(row)
    look, platform = [], []
    daily_any = False
    for feed, k in f["kinds"].items():
        daily = k["days"] >= DAILY_SHARE * 90
        daily_any |= daily
        bits = []
        if daily and not k["l2"]:
            bits.append("nothing in the last 2 days")
            platform.append(("missed", feed, AS_OF))
        for day in k["nr"]:
            platform.append(("refused", feed, day))
        own = [d for d in k["nr"] if (feed.lower(), d) not in covered]
        if own:
            bits.append(f"turned down whole on {len(own)} day(s) with no good one within a day, the last {own[-1]}")
        if feed.lower().startswith("customer") and k["lr"]:
            bits.append(f"{k['lr']} left out in the latest update")
        if bits:
            look.append(f"{feed.lower()}: {'; '.join(bits)}")
    if f["export"] == "push" and f["stuck"]:
        look.append(f"orders: {f['stuck']} stuck after a failed try, the first from {f['first_stuck']}")
    if daily_any and f["emails"] == 0:
        look.append("error emails: no one set while a file comes in daily")
    if f["not_saved"]:
        look.append(f"orders sent from an iPad: {f['not_saved']} of {f['ipad_sent']} not saved in eCat")
    if not f["kinds"] and not f["submitted"] and not f["ipad_sent"]:
        status = "Nothing came in"
    else:
        status = "Needs a look" if look else "All flowing"
    return {"org": org, "status": status, "look": look, "platform": platform, "facts": f}


def platform_lines(lines: list[dict]) -> list[dict]:
    """The same file kind missing, or refused whole, on one day at PLATFORM_AT or more clients: one line about the
    platform, not one per client (charter, steps for any finding, step 3)."""
    at = defaultdict(set)
    for ln in lines:
        for kind, feed, day in ln["platform"]:
            at[(kind, feed.lower(), day)].add(ln["org"])
    return [{"kind": k, "feed": f, "day": day, "orgs": sorted(v)} for (k, f, day), v in sorted(at.items())
            if len(v) >= PLATFORM_AT]


def _row(path: Path):
    if not path.is_file():
        return None
    j = json.loads(path.read_text(encoding="utf-8"))
    rows = None if j.get("error") else j.get("rows")
    return rows[0] if rows else None


def build(folder: Path, orgs: list[dict]) -> tuple[list[dict], list[dict]]:
    """Every client's line, then the platform lines; a refusal that is part of a platform line is said once there and
    taken off each client's line (charter, steps for any finding, step 3: one alert, never a line per client)."""
    rows = {o["id"]: _row(folder / f"fleet_all_{o['id']}.json") for o in orgs}
    lines = [judge(o["id"], rows[o["id"]]) for o in orgs]
    plat = platform_lines(lines)
    covered = {(p["feed"], p["day"]) for p in plat if p["kind"] == "refused"}
    if covered:
        lines = [judge(o["id"], rows[o["id"]], covered) for o in orgs]
    return lines, plat


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--bind-dir", type=Path)
    p.add_argument("--build", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    repo = HERE.parent.parent.parent
    for f in (a.bind_dir, a.build, a.out):
        if f and repo in f.expanduser().resolve().parents:
            print("refused: fleet rows go to the private folder, never the repo")
            return 2
    orgs = active_orgs()
    if a.bind_dir:
        a.bind_dir.mkdir(parents=True, exist_ok=True)
        for o in orgs:
            for r in ("fleet_all",):
                sql, rc = bound(r, o["id"])
                (a.bind_dir / f"bound_{r}_{o['id']}.sql").write_text(read_guard.receipt_line(rc) + "\n" + sql.strip() + "\n",
                                                                     encoding="utf-8")
        print(f"TOTAL {len(orgs)} reads bound for {len(orgs)} orgs")
    if a.build:
        lines, plat = build(a.build, orgs)
        c = Counter(ln["status"] for ln in lines)
        print(dict(c), f"platform lines: {len(plat)}")
        if a.out:
            a.out.write_text(json.dumps({"lines": lines, "platform": plat}, indent=1, default=str) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
