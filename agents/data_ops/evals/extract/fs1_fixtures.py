"""FS1 fixtures (BC-DO-09, the feed stopped) from the reads of 2026-11-03 (private raw/live_2026-11-03/feed_287_firsts.json,
feed_302_days.json). The timestamps are real (first clean run of each day per file type, UTC); file-type labels are the
importer's own. No names. One fixture per org; the cases judge it at different as_of times.

Run from the repo root: python3 -I agents/data_ops/evals/extract/fs1_fixtures.py
"""

import json
import os
import pathlib

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-03"
HEADER = {"case": "BC-DO-09", "sql": "rules/bc_do_09_feed_stopped.py LIVE_SQL v0.1, one org, 90 days, rows with no ':fatal'",
          "tables_read": {"import_events": ["organization_id", "created_at", "data (first '- - <label>' and ':fatal' only)"]},
          "fixture_run": "This is a frozen fixture, never a customer alert.", "as_of_read": "2026-11-03"}
x1 = json.loads((RAW / "feed_287_firsts.json").read_text())
for part, as_of, expected in (
        ("failure", "2026-10-02T10:00:00", "ALERT (support): Products and Images, daily, last loaded Sep 30; Oct 1 and Oct 2 missed. Customers loaded Oct 1, so imports ran."),
        ("one-night", "2026-10-01T10:00:00", "SILENT: one missed night (Oct 1) is not flagged."),
        ("counterexample", "2026-11-03T08:20:00", "SILENT: Products and Images loaded on Nov 3.")):
    fname = "counter" if part == "counterexample" else part
    (FX / f"BC-DO-09-{fname}.json").write_text(json.dumps({
        "header": {**HEADER, "part": part, "org": "F28", "expected": expected, "window": "90 days to the read",
                   "judged_at": as_of + " (runs after it are ignored)"},
        "org": "F28", "as_of": as_of, "firsts": x1["firsts"]}, indent=2, ensure_ascii=False) + "\n")
f22 = json.loads((RAW / "feed_302_days.json").read_text())
firsts = {k: [f"2026-{d[:2]}-{d[2:]}" for d in v.split(",")] for k, v in f22["days"].items()}
(FX / "BC-DO-09-no-daily.json").write_text(json.dumps({
    "header": {**HEADER, "part": "no-daily", "org": "F22", "expected": "NOT CHECKED: no file type loads daily (uploads by hand).",
               "note": "Days only (the read grouped by day); a day stands for midnight UTC."},
    "org": "F22", "as_of": "2026-11-03T08:20:00", "firsts": firsts}, indent=2, ensure_ascii=False) + "\n")
print("FS1 fixtures written")
