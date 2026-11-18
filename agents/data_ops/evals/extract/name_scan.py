#!/usr/bin/env python3
"""Name scan: fail if any changed file names an active customer (full name or shortname).

    python3 -I agents/data_ops/evals/extract/name_scan.py [paths...]      # default: git-changed files
    python3 -I agents/data_ops/evals/extract/name_scan.py --all          # every tracked file

The customer list never enters this repo: it is read from $DATAOPS_ACTIVE_ORGS (default
~/repos/supercat-4.0/ttfv/active_orgs.csv, columns id,name,shortname). Custom export_type values are
also client names (SESSION_HANDOFF.md, Traps), so they are read from $DATAOPS_EXPORT_TYPES (default
~/scratch/dataops/private/export_types.txt, one per line; skipped if absent). Shortnames match only as
a whole word; names match case-insensitively as substrings. ALLOWED_CONTEXTS lists the few phrases
where a shortname is an ordinary word (the GitHub CLI); they are blanked before the scan.

Review round 5: a client's export type sat in lower case inside a server-code path in a review file, and the scan
matched export types case-sensitively, so it said 0 hits. Every name now matches case-insensitively, and a name of
several words (or a CamelCase export type) matches with any separator or none between its words, so it is caught
inside paths and identifiers too ("Acme Home" also as "acme_home", "acme-home", "AcmeHome", "acme/home"). A shortname
of 4 or more characters is a whole word between any non-letters, "_" included (inside a snake_case path); a shorter one
keeps the stricter boundary, since 2- and 3-letter shortnames are ordinary words inside identifiers. Hits print the
file, the line and the kind of name, never the name. Its test: evals/extract/test_name_scan.py.
"""

from __future__ import annotations

import csv
import hashlib
import json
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


SEP = r"[\s_\-./]?"  # between a name's words in a path or identifier: one separator, or none
MIN_WORD = 3  # a name with a shorter word ("The M T ...") matches only as written, or "them t" would hit


def words(name: str, camel: bool = False) -> list[str]:
    """A name's words: split on anything not a letter or digit (and, for an export type, at a CamelCase step)."""
    split = r"[\W_]+|(?<=[a-z0-9])(?=[A-Z])" if camel else r"[\W_]+"
    return [w for w in re.split(split, name) if w]


def name_patterns(name: str, camel: bool = False) -> list[re.Pattern]:
    """A name matched case-insensitively as written, and, when every word has MIN_WORD letters or more, with one
    separator or none between its words ("Acme Home" as "acme_home", "acme-home", "AcmeHome", "acme/home")."""
    pats = [re.compile(re.escape(name), re.I)]
    ws = words(name, camel)
    if len(ws) > 1 and all(len(w) >= MIN_WORD for w in ws):
        pats.append(re.compile(SEP.join(re.escape(w) for w in ws), re.I))
    return pats


def shortname_pattern(short: str) -> re.Pattern:
    edge = (r"(?<![A-Za-z0-9])", r"(?![A-Za-z0-9])") if len(short) >= 4 else \
        (r"(?<![A-Za-z0-9_])", r"(?![A-Za-z0-9_])")
    return re.compile(edge[0] + re.escape(short) + edge[1], re.I)


def load_names() -> list[tuple[str, re.Pattern]]:
    path = Path(os.environ.get("DATAOPS_ACTIVE_ORGS", "~/repos/supercat-4.0/ttfv/active_orgs.csv")).expanduser()
    pats: list[tuple[str, re.Pattern]] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            name = row["name"].strip()
            short = row["shortname"].strip()
            core = re.sub(r"[,.]?\s*(inc|llc|ltd|co|company|corp)\.?$", "", name, flags=re.I).strip()
            if len(core) >= 4:
                pats += [("an active customer's name", x) for x in name_patterns(core)]
            if short:
                pats.append(("an active customer's shortname", shortname_pattern(short)))
    xt = Path(os.environ.get("DATAOPS_EXPORT_TYPES", "~/scratch/dataops/private/export_types.txt")).expanduser()
    if xt.is_file():
        for x in xt.read_text(encoding="utf-8").split():
            pats += [("export type (private list)", y) for y in name_patterns(x, camel=True)]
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


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout
    return sorted(Path(p) for p in out.splitlines() if p)


CACHE = Path(os.environ.get("DATAOPS_NAME_SCAN_CACHE", "~/scratch/dataops/private/.name_scan_cache.json")).expanduser()


def fingerprint(pats: list[tuple[str, re.Pattern]]) -> str:
    """One hash over every name pattern and allowed context: a change to the private name list empties the cache."""
    h = hashlib.sha256()
    for label, pat in pats:
        h.update(f"{label}\0{pat.pattern}\0{pat.flags}\n".encode())
    for ctx in ALLOWED_CONTEXTS:
        h.update(f"ctx\0{ctx.pattern}\n".encode())
    return h.hexdigest()


def load_cache(fp: str) -> set[str]:
    try:
        d = json.loads(CACHE.read_text(encoding="utf-8"))
        return set(d["clean"]) if d.get("fingerprint") == fp else set()
    except (OSError, ValueError, KeyError):
        return set()


def save_cache(fp: str, clean: set[str]) -> None:
    try:
        CACHE.write_text(json.dumps({"fingerprint": fp, "clean": sorted(clean)}), encoding="utf-8")
    except OSError:
        pass


def main(argv: list[str]) -> int:
    no_cache = "--no-cache" in argv
    argv = [a for a in argv if a != "--no-cache"]
    files = tracked_files() if argv == ["--all"] else [Path(a) for a in argv] or changed_files()
    pats = load_names()
    fp = fingerprint(pats)
    clean = set() if no_cache else load_cache(fp)
    # One pass first: a file no pattern matches is clean; only a file with some match is scanned pattern by pattern,
    # so every hit is still reported with its label and line.
    groups: dict[int, list[str]] = {}
    for _, pat in pats:
        groups.setdefault(pat.flags, []).append(f"(?:{pat.pattern})")
    combined = [re.compile("|".join(v), flags) for flags, v in groups.items()]
    hits = 0
    for f in files:
        if not f.is_file() or f.suffix in SKIP_SUFFIXES:
            continue
        raw = f.read_bytes()
        key = hashlib.sha256(raw).hexdigest()
        if key in clean:
            continue
        text = raw.decode("utf-8", errors="replace")
        for ctx in ALLOWED_CONTEXTS:
            text = ctx.sub(lambda m: " " * len(m.group(0)), text)
        if not any(c.search(text) for c in combined):
            clean.add(key)
            continue
        found = 0
        for label, pat in pats:
            m = pat.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                print(f"{f}:{line}: {label}")
                found += 1
        hits += found
        if not found:
            clean.add(key)
    if not no_cache:
        save_cache(fp, clean)
    print(f"name scan: {len(files)} files, {hits} hits -> {'FAIL' if hits else 'clean'}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
