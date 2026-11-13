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


def _line_problems(line: str) -> list[str]:
    head, *loads = line.split("\n")
    out = []
    if "What we checked" not in head:
        out.append("first line has no 'What we checked' (cut off)")
    out += [f"unbalanced quotes: {x[:120]}" for x in [head, *loads] if x.count('"') % 2]
    return out


def test_record_lines_whole() -> None:
    """Review round 3: every run-record line is whole: its first line carries What we checked, and no line (the
    headline or a per-load line) leaves a quote open. Over every golden pass case a rule runs on (the HD-* cases are
    frozen from all four live-run clients); the private reruns are checked the same way at each stop."""
    import json

    import run_rules

    golden = json.loads((HERE.parent / "evals" / "golden_set.json").read_text(encoding="utf-8"))
    bad = []
    for c in golden["cases"]:
        key = run_rules.rule_key(c)
        if c["expect"] != "pass" or key not in run_rules.RULES:
            continue
        res = common.finish(run_rules.RULES[key].evaluate(common.load_fixture(HERE.parent.parent.parent / c["fixture"])), key)
        bad += [f"{c['id']}: {p}" for p in _line_problems(res.record_line)]
    expect(not bad, "record lines not whole: " + "; ".join(bad[:4]))
    expect(_line_problems('Orders: finding. 9 orders couldn\'t be sent: "400 Bad Request What we checked: 9 of 9.'),
           "opposite: an open quote on the line isn't caught")
    expect(_line_problems("Orders: finding. 9 orders couldn't be sent: \"400 Bad Request"),
           "opposite: a line cut before What we checked isn't caught")


def test_record_line_quote_guard() -> None:
    """Review round 4: common.record_line's own guard. A headline whose quoted text runs onto the next line of the
    answer is joined, never cut inside the quote. Opposite: a headline with closed quotes keeps only its first line."""
    answer = '[Needs action] 2 orders couldn\'t be sent: "400 Bad Request\n{x}" and more.\nSecond line.\nWhat we checked: 2 of 2.'
    line = common.record_line("BC-DO-01-L5", common.ALERT, answer, 2, 2)
    expect(not _line_problems(line) and '"400 Bad Request {x}" and more.' in line,
           f"record_line cut a headline inside an open quote: {line[:160]}")
    closed = '[Needs action] 2 orders couldn\'t be sent: "x".\nSecond line.\nWhat we checked: 2 of 2.'
    line = common.record_line("BC-DO-01-L5", common.ALERT, closed, 2, 2)
    expect("Second line" not in line, f"opposite: a closed headline pulled in its next line: {line[:160]}")


def test_customers_fresh_shapes() -> None:
    """The graded rerun's Stop 2 (2026-11-11): two shapes the fresh reads gave crashed CR1. (a) The import-log text read
    failed, so no refused line's wording was read: it must still run and not put a client card out. (b) One refused
    customer with no name, labelled by a number with a digit: the label is a cited fact, not a plain word."""
    import copy
    import json
    import bc_do_11_customers_refused as cr1
    import common
    fx = json.loads((HERE.parent / "evals" / "fixtures" / "BC-DO-11-refused.json").read_text(encoding="utf-8"))
    a = copy.deepcopy(fx)
    a["latest_refused"] = []
    try:
        r = common.finish(cr1.evaluate(a), "BC-DO-11")
        expect(r.audience != "client", f"CR1 with no refused wording read put out a client card: {r.answer[:80]}")
    except Exception as e:  # noqa: BLE001
        expect(False, f"CR1 crashed with no refused wording read: {e!r}")
    b = copy.deepcopy(fx)
    b["latest_refused"] = ["Line 5: error=Validation failed: Buyer email is invalid: Customer # = ZX42"]
    b["customers"] = {}
    try:
        r = common.finish(cr1.evaluate(b), "BC-DO-11")
        expect("#ZX42" in r.answer, f"CR1 didn't name the unnamed customer by number: {r.answer[:80]}")
    except Exception as e:  # noqa: BLE001
        expect(False, f"CR1 crashed on one unnamed customer whose number has a digit: {e!r}")


def test_rerun_read_plumbing() -> None:
    """The graded rerun's Stop 2: (a) a ledger read bound with a larger event cap isn't called capped at 500 (L2's and
    L5's feeds were wrongly 'covers only' before); (b) a read that ran and failed says so, never 'was not run'."""
    import tempfile
    import load_ledger
    import run_live
    rows = [{"event_id": i, "loaded_at": f"2026-11-{1 + i % 10:02d} 06:00:00", "feed": "Inventory", "fatal": 0,
             "refused_lines": 0, "warnings": 0, "block_chars": 17} for i in range(600)]
    expect(load_ledger.coverage(load_ledger.from_fixture({"header": {"org": "X"}, "ledger": rows})) is not None,
           "600 events with no cap in the header should read as capped at the old 500")
    expect(load_ledger.coverage(load_ledger.from_fixture({"header": {"org": "X", "max_events": 8000},
                                                          "ledger": rows})) is None,
           "600 events read under a cap of 8,000 were called capped")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "NOT_CHECKED_ot6_sent_9.txt").write_text("-- receipt\nNOT CHECKED: the read failed: Error: Query "
                                                            "execution timed out after 30 seconds. Consider it.\n")
        r = run_live.Reads(Path(d), 9)
        r.code = "L9"
        try:
            r.get("ot6_sent")
            expect(False, "a failed read was treated as present")
        except run_live.Skip as e:
            expect("failed" in e.why and "not run again" in e.why and "was not run for" not in e.why,
                   f"a failed read's reason is wrong: {e.why}")


TESTS = [test_code_version, test_rerun_read_plumbing, test_customers_fresh_shapes, test_lookup_shape, test_tie_order, test_kept_quantifiers_recorded, test_record_lines_whole,
         test_record_line_quote_guard]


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
