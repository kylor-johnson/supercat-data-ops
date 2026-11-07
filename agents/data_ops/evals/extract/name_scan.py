#!/usr/bin/env python3
"""Name scan: fail if any changed file names an active customer (full name or shortname).

    python3 -I agents/data_ops/evals/extract/name_scan.py [paths...]      # default: git-changed files

The customer list never enters this repo: it is read from $DATAOPS_ACTIVE_ORGS (default
~/repos/supercat-4.0/ttfv/active_orgs.csv, columns id,name,shortname). Custom export_type values are
also client names (SESSION_HANDOFF.md, Traps), so they are read from $DATAOPS_EXPORT_TYPES (default
~/scratch/dataops/private/export_types.txt, one per line; skipped if absent). Shortnames match only as
a whole word; names match case-insensitively as substrings. ALLOWED_CONTEXTS lists the few phrases
where a shortname is an ordinary word (the GitHub CLI); they are blanked before the scan.
"""

from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_CONTEXTS = [re.compile(r"`gh` CLI"), re.compile(r"\bgh CLI\b"), re.compile(r"`g[h] pr (view|diff) "), re.compile(r"sc-order-")]  # GitHub CLI; a SuperCat id prefix in server code
SKIP_SUFFIXES = (".png", ".jpg", ".pdf")


def changed_files() -> list[Path]:
    out = subprocess.run(["git", "diff", "--name-only", "HEAD"], capture_output=True, text=True).stdout
    out += subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True).stdout
    out += subprocess.run(["git", "diff", "--name-only", "--cached"], capture_output=True, text=True).stdout
    return sorted({Path(p) for p in out.split() if p})


def load_names() -> list[tuple[str, re.Pattern]]:
    path = Path(os.environ.get("DATAOPS_ACTIVE_ORGS", "~/repos/supercat-4.0/ttfv/active_orgs.csv")).expanduser()
    pats: list[tuple[str, re.Pattern]] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            name = row["name"].strip()
            short = row["shortname"].strip()
            core = re.sub(r"[,.]?\s*(inc|llc|ltd|co|company|corp)\.?$", "", name, flags=re.I).strip()
            if len(core) >= 4:
                pats.append((name, re.compile(re.escape(core), re.I)))
            if short:
                flags = re.I
                pats.append((f"shortname {short}", re.compile(r"(?<![A-Za-z0-9_])" + re.escape(short) + r"(?![A-Za-z0-9_])", flags)))
    xt = Path(os.environ.get("DATAOPS_EXPORT_TYPES", "~/scratch/dataops/private/export_types.txt")).expanduser()
    if xt.is_file():
        for x in xt.read_text(encoding="utf-8").split():
            pats.append(("export type (private list)", re.compile(re.escape(x))))
    pats += customer_numbers()
    return pats


CUSTNUM_IN_TEXT = re.compile(r"(?:Customer # = |customerid for |Customer number: )(\w+)")


def customer_numbers() -> list[tuple[str, re.Pattern]]:
    """Review round 3: real customer numbers from the saved order reads (a column, or named inside an ERP message),
    5 characters or more so a count can't collide. Read from $DATAOPS_RAW (default ~/scratch/dataops/private/raw);
    skipped if absent. Labels never print the number."""
    import json

    raw = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser()
    found: set[str] = set()
    reads = ("a1_*.json", "l4_*.json", "ledger_text_*.json")  # round 4: the customer-import errors name numbers too
    for f in [x for g in reads for x in raw.glob(f"live_*/live_run/{g}")]:
        try:
            rows = json.loads(f.read_text(encoding="utf-8")).get("rows") or []
        except (OSError, ValueError):
            continue
        for r in rows:
            if not isinstance(r, dict):
                continue
            for v in (r.get("customer_num"), r.get("bill_to_code")):
                if v:
                    found.add(str(v).strip())
            found.update(CUSTNUM_IN_TEXT.findall(str(r.get("export_errors") or "") + " " + str(r.get("block_text") or "")))
    return [("customer number from a saved order read", re.compile(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])"))
            for n in sorted(found) if len(n) >= 5]


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or changed_files()
    pats = load_names()
    hits = 0
    for f in files:
        if not f.is_file() or f.suffix in SKIP_SUFFIXES:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        for ctx in ALLOWED_CONTEXTS:
            text = ctx.sub(lambda m: " " * len(m.group(0)), text)
        for label, pat in pats:
            m = pat.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                print(f"{f}:{line}: {label}")
                hits += 1
    print(f"name scan: {len(files)} files, {hits} hits -> {'FAIL' if hits else 'clean'}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
