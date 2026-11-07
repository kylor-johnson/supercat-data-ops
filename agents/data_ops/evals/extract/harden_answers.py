"""Run checks on hardening fixtures with a given copy of rules/ and print what each wrote (evals/extract/harden_build.py
calls it twice: once on this tree, once on main before the hardening, for the trip cases' wrong answers).

    python3 -I harden_answers.py <rules_dir> < [{"id": ..., "fixture": path, "key": rule key}, ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RULES = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(RULES))

import run_rules  # noqa: E402
from common import finish, load_fixture  # noqa: E402

TITLES = __import__("common").RECORD_TITLES


def main() -> int:
    out = {}
    for job in json.load(sys.stdin):
        rule = run_rules.RULES[job["key"]]
        try:
            res = finish(rule.evaluate(load_fixture(Path(job["fixture"]))), job["key"])
            out[job["id"]] = {"outcome": res.outcome, "audience": res.audience, "answer": res.answer,
                              "internal_note": res.note, "run_record_line": res.record_line}
        except Exception as e:  # noqa: BLE001 - before the hardening, a failed card raised: the runner wrote NOT CHECKED
            line = (f"{TITLES.get(job['key'], job['key'])}: NOT CHECKED: the check ran but its output failed its own "
                    f"claim check ({e}).")
            out[job["id"]] = {"outcome": "suppressed_for_capability", "audience": "run_record", "answer": line,
                              "internal_note": "", "run_record_line": line, "raised": type(e).__name__}
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
