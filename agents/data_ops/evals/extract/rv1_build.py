"""Builds the RV1 fixtures from the privately decoded L1 imports (extract/rv1_decode.rb).

The fixtures keep only message patterns (codes and line numbers taken out by the rule's own
pattern()) and their row counts; raw messages, which carry customer and item codes, stay private.
Org 227 -> F13; event ids -> E29 onward. Key: private fixture_orgs.md.

    python3 -I agents/data_ops/evals/extract/rv1_build.py   # from the repo root
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "rules"))

from rv1_accepted_with_issues import LIVE_SQL, pattern  # noqa: E402

RAW = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
DECODED = RAW / "live_2026-10-27" / "a2_227_decoded.json"
OUT = ROOT / "evals" / "fixtures"
SEV = ("fatal", "error", "warning", "information")


def section(s: dict) -> dict:
    sev = Counter(t for t, _ in s["messages"])
    issues = Counter((t, pattern(m)) for t, m in s["messages"] if t in ("error", "warning"))
    return {
        "file_type": s["file_type"],
        **{k: sev.get(k, 0) for k in SEV},
        "rejected_whole": sev.get("fatal", 0) > 0,
        "clean": sev.get("fatal", 0) == 0 and sev.get("error", 0) == 0,
        "issues": [{"severity": t, "pattern": p, "rows": n} for (t, p), n in sorted(issues.items())],
    }


def main() -> None:
    d = json.loads(DECODED.read_text(encoding="utf-8"))
    events = [
        {"event": f"E{29 + i}", "created_at": e["created_at"], "input_complete": e["input_complete"],
         "sections": [section(s) for s in e["sections"]]}
        for i, e in enumerate(d["events"])
    ]
    patterns = sorted({(s["file_type"], i["pattern"]) for e in events for s in e["sections"] for i in s["issues"]})
    header = {
        "case": "RV1", "as_of": f"{d['as_of']}Z (DB now())", "org": "F13",
        "tables_read": {"import_events": ["id", "organization_id", "created_at", "data"]},
        "sql": LIVE_SQL.strip(), "window_days": d["window_days"], "row_count": len(events),
        "decoding": "Rails serialized YAML, decoded with Ruby Psych YAML.safe_load(permitted_classes: [Symbol]) "
                    "(extract/rv1_decode.rb). Messages reduced to patterns by rules/rv1_accepted_with_issues.pattern().",
        "pseudonyms": "Org ids -> F<n>, import_event ids -> E<n>. Customer and item codes removed from messages.",
        "fixture_run": "This is a frozen fixture, never a customer alert.",
        "raw_source": "Raw import_events.data and decoded messages are kept privately ($DATAOPS_RAW/live_2026-10-27).",
    }
    failure = {"header": {**header, "part": "failure",
                          "expected": "REVIEW: 5 accepted files with refused rows (Customers 3, Products 2) and "
                                      "6 Inventory and 2 Products files with warnings; nothing rejected whole."},
               "events": events}
    counter = {"header": {**header, "part": "counter",
                          "expected": "SILENT: same imports, every issue pattern approved earlier by a reviewer.",
                          "note": "Same 73 events as RV1-failure; the approved list holds all "
                                  f"{len(patterns)} file type and pattern pairs found in them."},
               "approved": [{"file_type": ft, "pattern": p, "approved_by": "reviewer"} for ft, p in patterns],
               "events": events}
    for name, fx in (("RV1-failure", failure), ("RV1-counter", counter)):
        (OUT / f"{name}.json").write_text(json.dumps(fx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote RV1-failure.json, RV1-counter.json ({len(events)} events, {len(patterns)} patterns)")


if __name__ == "__main__":
    main()
