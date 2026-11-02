"""Run the order-truth rules (BC-DO-06, BC-DO-07) on live reads of the ticket orgs and write one
run record per run to the private folder (HC-DO-01 obligation 1; Kylor's call 2026-10-30: run records
stay private until there is a capture policy).

The reads were run through the Postgres MCP by hand (one org per query) and saved under
$DATAOPS_RAW/live_<date> with real org ids. This script maps them to the fixture shape, runs
evaluate(), prints the answers under pseudonyms only, and writes $DATAOPS_RAW/../runs/<run_id>.json.

    python3 -I agents/data_ops/rules/run_order_truth.py            # from the repo root
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bc_do_06_sent_not_stored as r6  # noqa: E402
import bc_do_07_exposed_builds as r7  # noqa: E402
from common import run_record  # noqa: E402

RUN = "live_2026-11-02"
PRIVATE = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
RAW = PRIVATE / RUN
RUNS = PRIVATE.parent / "runs"
RELEASE = "data-ops-v0.9"
# Pseudonym key is private (fixture_orgs.md); only the codes appear here.
PSEUDONYMS = {164: "F26", 69: "F31", 87: "F37"}


def load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def login_input(raw: dict) -> dict:
    code = PSEUDONYMS[raw["org_id"]]
    return {"org": code, "window_days": 30,
            "reps": [{"id": f"{code}-R{i + 1}", "last_login": r["last_login"][:10], "latest_build": r["latest_build"],
                      "devices": r.get("devices")} for i, r in enumerate(raw["rows"])]}


def audit_input(org_id: int, window: dict, counts: dict, read_status: str = "ok") -> dict:
    return {"org": PSEUDONYMS[org_id], "window": window, "read_status": read_status,
            "sent": {"numbers": counts.get("numbers_sent", 0), "sends": counts.get("sends", 0)},
            "stored": counts.get("stored"),
            "not_stored": {k: counts.get(k, 0) for k in ("total", "renumbered_later", "copy_of_stored_order",
                                                         "revision_not_stored", "nothing_stored",
                                                         "revision_not_stored_with_draft", "nothing_stored_with_draft")}}


def main() -> int:
    RUNS.mkdir(parents=True, exist_ok=True)
    runs = []
    for org_id in (164, 69, 87):
        runs.append((r7, "BC-DO-07", org_id, login_input(load(f"login_{org_id}")), {"window_days": 30, "as_of": "2026-11-02T23:05Z"}, []))
    # BC-DO-06, Sep 1 to Nov 2, from the audit reads (row level verified: every not-stored number was renumbered)
    sep = {"from": "2026-09-01", "to": "2026-11-02", "days": 63}
    audit = {
        164: {"numbers_sent": 837, "sends": 837, "stored": 836, "total": 1, "renumbered_later": 1},
        69: {"numbers_sent": 3198, "sends": 3200, "stored": 3194, "total": 4, "renumbered_later": 4},
        87: {"numbers_sent": 1596, "sends": 1599, "stored": 1593, "total": 3, "renumbered_later": 3},
    }
    for org_id, counts in audit.items():
        runs.append((r6, "BC-DO-06", org_id, audit_input(org_id, sep, counts), {"window": sep, "as_of": "2026-11-02T23:30Z"},
                     ["LIMIT 20000 not hit", "drafts used as presence only"]))
    # BC-DO-06, August, F26 only (the storm month; support reviewed Aug 4-12 with this org)
    aug = {"from": "2026-08-01", "to": "2026-08-31", "days": 31}
    runs.append((r6, "BC-DO-06", 164, audit_input(164, aug, {"numbers_sent": 8629, "sends": 19163, "stored": 5456, "total": 3173,
                 "renumbered_later": 3, "copy_of_stored_order": 1742, "revision_not_stored": 1428, "revision_not_stored_with_draft": 1428}),
                 {"window": aug, "as_of": "2026-11-02T23:30Z"}, ["reviewed window Aug 4-12 not split per item"]))

    for rule, contract, org_id, fx, inputs, gaps in runs:
        result = rule.evaluate(fx)
        org = PSEUDONYMS[org_id]
        facts_used = next((f for f in result.facts if f.startswith("facts used")), "")
        record = run_record(result, contract=contract, org=org, inputs=inputs, facts_used=[facts_used], facts=fx,
                            release_id=RELEASE, gaps=gaps)
        path = RUNS / f"{record['run_id']}.json"
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{org} {contract} {result.rule_id} v{result.rule_version} -> {result.outcome} "
              f"(evaluated {result.evaluated} of {result.in_scope}); record {path.name}")
        print(f"  {result.answer}")
        if record["banned_hits"]:
            print(f"  BANNED: {record['banned_hits']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
