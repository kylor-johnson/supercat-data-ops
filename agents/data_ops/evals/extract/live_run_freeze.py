"""Freeze one client's live-run reads for the runner's test (plan/tasks/LIVE_RUN.md: "a test that runs it on a frozen
copy of one client's reads"). Reads the private raw/live_2026-11-06/live_run/<read>_<org>.json and writes
evals/fixtures/live_run_L3/<read>_1.json with nothing real left in it:

- the org id becomes 1 (the runner is called with --org 1=L3);
- every item-number-like token (two to four letters, then digits: product numbers and picture names) becomes IT<nnnn>,
  the same token every time, so a picture still matches its product; the "-S" suffix and the extension are kept;
- every email address becomes buyer<n>@example.com; order numbers keep their shape with the rep prefix replaced;
- the SQL text is dropped (it names the real org id); the receipt line is kept with the org id replaced.

Counts, dates, feed labels, severities and the import log's wording are kept: they are what the checks read. Run from
the repo root: python3 -I agents/data_ops/evals/extract/live_run_freeze.py [org_id] [code]
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ORG = int(sys.argv[1]) if len(sys.argv) > 1 else 302
CODE = sys.argv[2] if len(sys.argv) > 2 else "L3"
RAW = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-06" / "live_run"
OUT = Path(__file__).resolve().parents[1] / "fixtures" / f"live_run_{CODE}"
ITEM = re.compile(r"\b([A-Za-z]{2,4})(\d{3,4})\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ORDER = re.compile(r"\b\d{6}(-\d{6,8}-)")
_items: dict[str, str] = {}
_mails: dict[str, str] = {}


def scrub(s: str) -> str:
    s = EMAIL.sub(lambda m: _mails.setdefault(m.group(0).lower(), f"buyer{len(_mails) + 1}@example.com"), s)
    s = ORDER.sub(lambda m: "100001" + m.group(1), s)

    def item(m: re.Match) -> str:
        key = m.group(0).lower()
        out = _items.setdefault(key, f"it{len(_items) + 1:04d}")
        return out.upper() if m.group(0)[0].isupper() else out
    return ITEM.sub(item, s)


def walk(x):
    if isinstance(x, str):
        return scrub(x)
    if isinstance(x, list):
        return [walk(v) for v in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(RAW.glob(f"*_{ORG}.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        frozen = {"receipt": str(d.get("receipt", "")).replace(f"org {ORG}", "org 1"), "org_id": 1,
                  "as_of": d.get("as_of"), "read": d.get("read") or p.stem.rsplit("_", 1)[0],
                  "frozen": f"live run 2026-11-06, client {CODE}; scrubbed by evals/extract/live_run_freeze.py",
                  "rows": walk(d["rows"])}
        (OUT / f"{p.stem.rsplit('_', 1)[0]}_1.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n",
                                                                encoding="utf-8")
        n += 1
    print(f"froze {n} reads of {CODE} into {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
