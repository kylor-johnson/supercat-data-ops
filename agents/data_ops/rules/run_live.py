"""Run the detection rules on live reads of active orgs (not frozen fixtures).

Each rule's LIVE_SQL was run through the Postgres MCP (one org per query); the rows are
kept privately under $DATAOPS_RAW/live_<date> (default ~/scratch/dataops/private/raw), with
real org ids. This script maps them to the fixture shape, runs evaluate(), and prints
the answers under live pseudonyms (L<n>) only, and writes one run record per org per run to the private
runs folder (re-grounding fix, 2026-11-06: every runner writes it). Nothing here is sent to a customer.

    python3 -I agents/data_ops/rules/run_live.py            # from the repo root
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import a1_push_not_resent as a1  # noqa: E402
import a2_rejected_no_recovery as a2  # noqa: E402
import a3_order_email_no_recipient as a3  # noqa: E402
from common import finish, run_record  # noqa: E402

RUN = "live_2026-10-27"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RAW = PRIVATE / RUN
RUNS = PRIVATE.parent / "runs"  # private run records, one per org per run (plan/LOCKED.md item 1)
RELEASE = "data-ops-v0.30"
KEYS = {a1: "DO-01", a2: "DO-06", a3: "BC-DO-12"}
PSEUDONYMS = {227: "L1", 287: "L2"}  # key kept privately in fixture_orgs.md


def load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def a1_input(raw: dict) -> dict:
    first = raw["rows"][0]
    return {
        "header": {"window": f"submit_date in [now()-{a1.LOOKBACK_DAYS}d, now()-{a1.GRACE_HOURS}h]"},
        "org": {"export_type": first["export_type"], "push": first["push"]},
        "order_types": [r for r in raw["rows"] if r["order_type"] is not None],
    }


def a2_input(raw: dict) -> dict:
    events = []
    for e in raw["events"]:
        sections = [
            {**s, "rejected_whole": s["fatal"] > 0, "clean": s["fatal"] == 0 and s["error"] == 0}
            for s in e["sections"]
        ]
        events.append({"created_at": e["created_at"], "sections": sections})
    return {"header": {"as_of": raw["as_of"]}, "events": events}


def a3_input(raw: dict) -> dict:
    row = raw["row"]
    org = {
        "send_order_email_on_submit": row["device_on"],
        **{k: row[k] for k in ("org_recipient_set", "backup_recipient_set", "user_groups",
                                "user_groups_with_recipient", "orders_180d", "last_submit")},
    }
    return {"org": org, "mobile_sites": [{"flag_order_recipient": row["web_on"]}]}


def row_errors(raw: dict) -> dict[str, tuple[int, int]]:
    """Per file type: (files accepted with row errors, row errors). A2 does not alert on these."""
    out: dict[str, list[int]] = {}
    for e in raw["events"]:
        for s in e["sections"]:
            if s["fatal"] == 0 and s["error"] > 0:
                n = out.setdefault(s["file_type"], [0, 0])
                n[0] += 1
                n[1] += s["error"]
    return {k: (v[0], v[1]) for k, v in out.items()}


def main() -> int:
    runs = [
        (a1, "a1_227", a1_input),
        (a2, "a2_227", a2_input),
        (a3, "a3_227", a3_input),
        (a1, "a1_287", a1_input),
    ]
    for rule, name, build in runs:
        raw = load(name)
        result = finish(rule.evaluate(build(raw)), KEYS[rule])
        org = PSEUDONYMS[raw["org_id"]]
        record = run_record(result, contract=KEYS[rule], org=org, inputs={"as_of": raw["as_of"]},
                            facts_used=[], facts={}, release_id=RELEASE)
        RUNS.mkdir(parents=True, exist_ok=True)
        (RUNS / f"{record['run_id']}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                                                        encoding="utf-8")
        print(f"{org} {result.rule_id} v{result.rule_version} -> {result.outcome} (as of {raw['as_of']}Z)")
        print(f"  run record: {result.record_line}")
        print(f"  {result.answer}")
        for fact in result.facts:
            print(f"  fact: {fact}")
        if rule is a2:
            for file_type, (files, errors) in row_errors(raw).items():
                print(f"  not alerted: {file_type}, {files} files accepted with {errors} row errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
