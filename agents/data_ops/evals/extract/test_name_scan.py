#!/usr/bin/env python3
"""Test for evals/extract/name_scan.py (review round 5): names are matched case-insensitively and inside paths and
identifiers, and a hit never prints the name. Every name here is made up; the scan's real lists are not read.

    python3 -I agents/data_ops/evals/extract/test_name_scan.py
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

ORGS = "id,name,shortname\n1,Harbor Home Furnishings LLC,hbrx\n2,The Q R Group,qz\n"
EXPORT_TYPES = "ZentoLink\nQuillar\n"

# (text, should hit, why)
CASES = [
    ("see app/services/zentolink/order_exporter.rb:27", True, "a CamelCase export type in lower case in a path "
                                                            "(the round 5 miss)"),
    ("the zento_link exporter", True, "an export type in snake case"),
    ("QUILLAR sends a ShipTo", True, "an export type in another case"),
    ("Quillar", True, "an export type as written"),
    ("rules for harbor_home_furnishings/", True, "a several-word name in snake case"),
    ("HarborHomeFurnishings.csv", True, "a several-word name run together"),
    ("harbor home furnishings", True, "a name in lower case"),
    ("the hbrx_orders table", True, "a shortname of 4+ letters inside a snake_case identifier"),
    ("HBRX's feed", True, "a shortname in upper case"),
    ("tell them right away", False, "a name with a short word doesn't match across ordinary words ('them r')"),
    ("the qz_thing helper", False, "a 2-letter shortname inside an identifier is an ordinary fragment"),
    ("ask qz today", True, "a 2-letter shortname as a word"),
    ("zentolinked", True, "a name inside a longer word (names match as substrings, as before)"),
    ("nothing here at all", False, "clean text"),
]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "orgs.csv").write_text(ORGS, encoding="utf-8")
        (t / "types.txt").write_text(EXPORT_TYPES, encoding="utf-8")
        (t / "raw").mkdir()
        os.environ.update(DATAOPS_ACTIVE_ORGS=str(t / "orgs.csv"), DATAOPS_EXPORT_TYPES=str(t / "types.txt"),
                          DATAOPS_RAW=str(t / "raw"))
        sys.path.insert(0, str(HERE))
        import name_scan

        fails = []
        for i, (text, hit, why) in enumerate(CASES):
            f = t / f"case{i}.md"
            f.write_text(f"line one\n{text}\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = name_scan.main([str(f)])
            printed = out.getvalue()
            if bool(code) != hit:
                fails.append(f"{'missed' if hit else 'false hit'}: {why}")
            if hit and f"{f}:2:" not in printed:
                fails.append(f"no file:line on the hit: {why}")
            for name in ("Harbor", "harbor", "ZentoLink", "zento", "Quillar", "hbrx", "qz "):
                if name in printed.replace(str(t), ""):
                    fails.append(f"the hit printed the name: {why}")
                    break
    for x in fails:
        print("FAIL", x)
    print(f"NAME SCAN TEST: {'FAIL' if fails else 'PASS'} ({len(CASES)} cases)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
