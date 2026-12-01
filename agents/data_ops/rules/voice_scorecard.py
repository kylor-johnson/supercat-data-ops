"""One scorecard line per writer run (LOCKED 57; Felix's C1 observe and C2 evaluate for the model part), with no client
name in it, so the repo carries the writer's whole record: which prompts, which gold rows, which model, what it cost,
what passed which gate, by kind of problem. The pages and faces stay private; only counts and hashes come here.

    python3 -I rules/voice_scorecard.py <private run folder> [--note "..."]   # appends to evals/voice/runs.jsonl
    python3 -I rules/voice_scorecard.py --calibration [--note "..."]           # the gold-row gate's last result

Gates, in the build's order: code checks (facts, typed values, never-say, places, length), the cold reader as each
admin (majority of three where the first read fails), Felix's six measures (average 0.8, no zeros).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import client_voice as CV  # noqa: E402

OUT = HERE.parent / "evals" / "voice" / "runs.jsonl"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def versions() -> dict:
    """What the run was built with: the repo commit, the model, and a hash of each prompt and of the gold rows."""
    commit = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short=9", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    gold = CV.GOLD.read_bytes() if CV.GOLD.is_file() else b""
    return {"commit": commit, "model": CV.MODEL, "cache_version": CV.VERSION,
            "prompts": {"writer": _sha(CV.WRITER), "cold_reader": _sha(CV.COLD), "judge": _sha(CV.JUDGE)},
            "gold_rows": hashlib.sha256(gold).hexdigest()[:12], "gold_count": len(CV.gold()["rows"]) if gold else 0}


def gate_of(msg: str) -> str:
    if msg.startswith("cold reader (ten_year)"):
        return "cold_ten_year"
    if msg.startswith("cold reader (technical)"):
        return "cold_technical"
    if msg.startswith("six measures"):
        return "six_measures"
    if msg.startswith("not read by the cold reader yet"):
        return "not_read"
    return "code_checks"


def score_run(folder: Path) -> dict:
    rows, kinds, gates = [], Counter(), Counter()
    by_kind: dict = {}
    for f in sorted(folder.glob("L*.json"), key=lambda p: int(p.stem[1:])):
        acc = json.loads(f.read_text(encoding="utf-8"))
        for line in acc["lines"]:
            for r in line["rows"]:
                v = r.get("voice")
                if not v:
                    continue
                ok = not v.get("failed")
                rows.append({"code": acc["code"], "kept": bool(v.get("kept")), "ok": ok, "avg": v.get("avg")})
                k = by_kind.setdefault(v.get("kind") or "?", {"rows": 0, "pass": 0})
                k["rows"] += 1
                k["pass"] += ok
                for g in {gate_of(m) for m in v.get("failed") or []}:
                    gates[g] += 1
    tokens, calls = 0, 0
    for log in folder.glob("voice_log*.jsonl"):
        for ln in log.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                tokens += int(json.loads(ln).get("tokens") or 0)
                calls += 1
    avgs = [x["avg"] for x in rows if isinstance(x.get("avg"), (int, float))]
    return {"run": folder.name, "rows": len(rows), "pass": sum(x["ok"] for x in rows),
            "kept_from_earlier": sum(x["kept"] for x in rows), "written_this_run": sum(not x["kept"] for x in rows),
            "pages": len({x["code"] for x in rows}), "failed_by_gate": dict(sorted(gates.items())),
            "six_measures_avg": round(sum(avgs) / len(avgs), 2) if avgs else None,
            "by_kind": dict(sorted(by_kind.items())), "model_tokens": tokens, "model_calls": calls}


def score_calibration() -> dict:
    """The gold-row gate's last result, replayed from the cache (no model call): rows passed by each admin."""
    m = CV.Model(offline=True)
    bad = CV.calibrate(m)
    n = len(CV.gold()["rows"])
    failing = sorted({b.split()[0] for b in bad})
    return {"run": "gold calibration", "rows": n, "pass": n - len(failing), "failing": failing}


MANIFEST = HERE.parent / "evals" / "voice" / "reference_manifest.json"


def manifest() -> dict:
    """The reference set's shape without its words (Felix keeps reference answers in the repo; ours name real clients,
    so the rows stay private and the repo keeps each kind, its avoid list, the voice rules, the fix by source and the
    hash of the private file the gate ran on)."""
    g = CV.gold()
    return {"source": "private gold_rows_src/rows_v2.py (real names; never in the repo)",
            "sha256_12": hashlib.sha256(CV.GOLD.read_bytes()).hexdigest()[:12],
            "kinds": [{"id": f"G{i}", "group": r.get("group"), "kind": r.get("kind"), "avoid": r.get("avoid") or [],
                       "has_source_line": r.get("source") is not None, "choices": len(r.get("choices") or [])}
                      for i, r in enumerate(g["rows"])],
            "rules": [{"rule": a, "detail": b} for a, b in g["rules"]],
            "fix_by_source": [{"source": a, "fix": b} for a, b in g["by_source"]]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--calibration", action="store_true")
    ap.add_argument("--manifest", action="store_true", help="rewrite evals/voice/reference_manifest.json")
    ap.add_argument("--note", default="")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--backfill", action="store_true", help="an earlier run: its prompts and gold rows aren't today's, "
                    "so no versions are recorded")
    a = ap.parse_args()
    if a.manifest:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {MANIFEST.name}")
        return 0
    if not a.folder and not a.calibration:
        ap.error("a run folder or --calibration")
    rec = score_calibration() if a.calibration else score_run(Path(a.folder).expanduser())
    rec = {"date": a.date, **rec, **({"versions": "not recorded (backfilled)"} if a.backfill else versions()),
           "note": a.note}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({k: rec[k] for k in ("run", "rows", "pass") if k in rec}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
