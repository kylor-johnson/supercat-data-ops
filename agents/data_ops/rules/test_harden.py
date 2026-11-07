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
        (repo / "notes.txt").write_text("an untracked note\n")
        expect(common.code_version(repo)["tree_changed"] is False, "rule 3: an untracked non-code file marked the tree")
        common._CODE.clear()
        (repo / "agents" / "data_ops" / "rules").mkdir(parents=True)
        (repo / "agents" / "data_ops" / "rules" / "extra.py").write_text("X = 1\n")
        expect(common.code_version(repo)["tree_changed"] is True,
               "rule 3 (review round 1): an untracked .py under the agent reads as an unchanged tree")
        common._CODE.clear()
        (repo / "agents" / "data_ops" / "rules" / "extra.py").unlink()
        (repo / "a.txt").write_text("two\n")
        changed = common.code_version(repo)
        expect(changed["tree_changed"] is True and changed["commit"] == clean["commit"],
               f"rule 3 opposite: a tree with an uncommitted change reads as clean: {changed}")
        common._CODE.clear()
    with tempfile.TemporaryDirectory() as d:
        expect(common.code_version(Path(d))["commit"] == "unknown", "rule 3: a folder outside git got a commit")
        common._CODE.clear()


def test_lookup_shape() -> None:
    """Review item: the approved org-id lookup names `shortname` and LIMIT 2; the guard still refuses it today."""
    import re

    import read_guard

    q = read_guard.ORG_ID_LOOKUP_SQL
    expect(re.search(r"\bshortname\b", q) is not None and "short_name" not in q, f"lookup column: {q}")
    expect(re.search(r"\bLIMIT 2\s*$", q) is not None, f"lookup must be LIMIT 2 so a duplicate shows: {q}")
    try:
        read_guard.check(q.replace(":shortname", "'x'"), 1)
        expect(False, "opposite: the guard ran a name lookup")
    except read_guard.ReadRefused:
        pass


def test_tie_order() -> None:
    """Review item: RV1 sorts tied file types by name, the same on every run, whatever the hash seed."""
    code = ("import sys; sys.path.insert(0, %r); import rv1_accepted_with_issues as r, common as c; "
            "fx = {'header': {'org': 'X', 'as_of': '2026-11-06', 'window_days': 30}, 'ledger': ["
            "{'event_id': 1, 'loaded_at': '2026-11-01 01:00:00', 'feed': 'Taxonomies', 'fatal': 0, 'refused_lines': 0,"
            " 'warnings': 6, 'block_chars': 1, 'issues': [{'severity': 'warning', 'pattern': 'Line N: tax', 'rows': 6,"
            " 'named': None, 'skips_line': False}]},"
            "{'event_id': 1, 'loaded_at': '2026-11-01 01:00:00', 'feed': 'Product Stories', 'fatal': 0,"
            " 'refused_lines': 0, 'warnings': 6, 'block_chars': 1, 'issues': [{'severity': 'warning',"
            " 'pattern': 'Line N: story', 'rows': 6, 'named': None, 'skips_line': False}]},"
            "{'event_id': 2, 'loaded_at': '2026-11-02 01:00:00', 'feed': 'Products', 'fatal': 0, 'refused_lines': 9,"
            " 'warnings': 0, 'block_chars': 1, 'issues': [{'severity': 'error', 'pattern': 'Line N: bad', 'rows': 9,"
            " 'named': None, 'skips_line': False}]}]}; "
            "print(c.finish(r.evaluate(fx), 'RV1').answer)") % str(HERE)
    outs = set()
    for seed in ("0", "1", "2", "3", "4", "5"):
        env = {"PYTHONHASHSEED": seed, "PATH": "/usr/bin:/bin"}
        outs.add(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env).stdout)
    expect(len(outs) == 1, f"tied file types change order across hash seeds: {len(outs)} different outputs")
    out = next(iter(outs))
    a, b, c = out.find("Products:"), out.find("Product Stories:"), out.find("Taxonomies:")
    expect(-1 < a < b < c, f"order: Products (9) first, then the tie by name (Product Stories, Taxonomies): {out[:400]}")


def test_kept_quantifiers_recorded() -> None:
    """Review round 2: a typed check that doesn't enforce the every/only/none rule keeps those sentences, and its run
    record lists them (L2's refused-lines note: the 'in every load of this feed in the read' lines). Opposite: a check
    that enforces the rule (orders to the ERP, L3) lists none, since it drops instead of keeping."""
    import rv1_accepted_with_issues as rv1
    import a1_push_not_resent as a1

    fx = common.load_fixture(HERE.parent / "evals" / "fixtures" / "HD-L2-RV1.json")
    res = common.finish(rv1.evaluate(fx), "RV1")
    q = common.run_record(res, contract="RV1", org="L2", inputs={}, facts_used=[], facts={}, release_id="r")["quantifiers"]
    every = [x for x in q["sentences"] if "in every load of this feed in the read" in x and x.startswith("not covered")]
    expect(len(every) >= 18 and "kept, not passed" in q["rule"],
           f"review round 2: the kept 'every load' lines aren't on the run record ({len(every)} listed; {q['rule']})")
    fx = common.load_fixture(HERE.parent / "evals" / "fixtures" / "HD-L1-A1.json")
    res = common.finish(a1.evaluate(fx), "BC-DO-01-L5")
    q = common.run_record(res, contract="BC-DO-01-L5", org="L1", inputs={}, facts_used=[], facts={},
                          release_id="r")["quantifiers"]
    expect(q["sentences"] == [], f"opposite: an enforcing check lists kept sentences: {q['sentences'][:2]}")


TESTS = [test_code_version, test_lookup_shape, test_tie_order, test_kept_quantifiers_recorded]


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
