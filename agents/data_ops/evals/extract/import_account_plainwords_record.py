#!/usr/bin/env python3
"""Records the plain-words pass (5bdc2ebf7) as its own golden-set version, after the fact.

The pass changed 2 expectations and 20 right answers (class 49, logged in REGROUND_CHANGES.md) but left the version at
data-ops-v0.59 with no history copy and the release record unregenerated (orchestrator audit, 2026-11-19). This keeps
the v0.59 set as committed at 107aeda36 as the history copy and bumps the current set to v0.60; no case changes.
Rerun-safe: it reads v0.59 from git, never from the working file.
"""
import json, subprocess
from pathlib import Path

D = Path(__file__).resolve().parents[2]
GOLDEN = D / "evals" / "golden_set.json"
HIST = D / "evals" / "history" / "golden_set.v0.59.json"
BASE = "107aeda36"

old = subprocess.run(["git", "show", f"{BASE}:agents/data_ops/evals/golden_set.json"], capture_output=True,
                     text=True, check=True, cwd=D).stdout
assert json.loads(old)["release_id"] == "data-ops-v0.59"
HIST.write_text(old, encoding="utf-8")
g = json.loads(GOLDEN.read_text(encoding="utf-8"))
assert g["release_id"] in ("data-ops-v0.59", "data-ops-v0.60"), g["release_id"]
g["release_id"] = "data-ops-v0.60"
GOLDEN.write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"history copy {HIST.name}; golden set {g['release_id']}: {len(g['cases'])} cases")
