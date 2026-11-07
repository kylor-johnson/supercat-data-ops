"""Hardening from the first live run (plan/tasks/HARDEN.md, main track step 2): the three shared rules and the run's
two review items, each with its opposite. The eight mistakes are golden cases (evals/golden_set.json, ids HD-*), built
by evals/extract/harden_build.py from the saved 2026-11-06 reads, frozen and scrubbed; this file holds what a golden
case can't say (a record field, an order, a tree with a change in it).

Fixture evidence about the harness only, never real-output validation (READ_FIRST.md, the evidence rule).

    python3 -I agents/data_ops/rules/test_harden.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import common  # noqa: E402

FAILS: list[str] = []


def expect(ok: bool, what: str) -> None:
    if not ok:
        FAILS.append(what)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def test_code_version() -> None:
    """Rule 3: every run record names the commit and whether the tree had changes; a changed tree says yes."""
    res = common.Result("T", "0", common.NOTHING, 1, 1, "Nothing to report.")
    rec = common.run_record(res, contract="RV1", org="L0", inputs={}, facts_used=[], facts={}, release_id="r")
    code = rec.get("code") or {}
    expect(len(str(code.get("commit"))) == 40 and code.get("tree_changed") in (True, False),
           f"rule 3: run record without a code version: {code}")
    expect(list(rec)[:4] == ["run_id", "release_id", "code", "reads"], "rule 3: code version not beside the release id")
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        _git(repo, "init", "-q")
        (repo / "a.txt").write_text("one\n")
        _git(repo, "add", "a.txt")
        _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "one")
        clean = common.code_version(repo)
        expect(clean["tree_changed"] is False, f"rule 3: a clean tree reads as changed: {clean}")
        common._CODE.clear()
        (repo / "a.txt").write_text("two\n")
        changed = common.code_version(repo)
        expect(changed["tree_changed"] is True and changed["commit"] == clean["commit"],
               f"rule 3 opposite: a tree with an uncommitted change reads as clean: {changed}")
        common._CODE.clear()
    with tempfile.TemporaryDirectory() as d:
        expect(common.code_version(Path(d))["commit"] == "unknown", "rule 3: a folder outside git got a commit")
        common._CODE.clear()


TESTS = [test_code_version]


def main() -> int:
    for t in TESTS:
        t()
    if FAILS:
        print("HARDEN TESTS: FAIL")
        for f in FAILS:
            print(f"  {f}")
        return 1
    print(f"HARDEN TESTS: PASS ({len(TESTS)} tests)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
