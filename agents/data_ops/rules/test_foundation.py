"""Tests for the shared foundation (facts, claim check, load ledger). run_rules.py runs these first; any failure
fails the suite. Each trip sits beside its opposite: a correct claim that must still pass.

    python3 -I agents/data_ops/rules/test_foundation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from facts import Fact, Registry  # noqa: E402

CASES = HERE.parent / "evals" / "claim_cases.json"


def _raises(fn, *a, **k) -> bool:
    try:
        fn(*a, **k)
    except (ValueError, KeyError, TypeError):
        return True
    return False


def test_facts() -> list[str]:
    bad = []
    p = {"as_of": "2026-10-26T12:40"}
    base = dict(id="x", value=1, subject_kind="customer", subject_name="F0", metric="count", scope="loaded",
                period=p, source="live_table")
    if not isinstance(Fact(**base), Fact):
        bad.append("a valid fact did not build")
    for field, val in (("subject_kind", "account"), ("source", "notes"), ("period", {}), ("period", {"from": "2026-10-01"}),
                       ("id", ""), ("metric", ""), ("period", {"as_of": "soon"})):
        if not _raises(Fact, **{**base, field: val}):
            bad.append(f"fact accepted {field}={val!r}")
    reg = Registry()
    reg.register(**base)
    if not _raises(reg.register, **base):
        bad.append("registry accepted a duplicate id")
    if not _raises(reg.register, **{**base, "id": "y", "source": "comparison"}):
        bad.append("registry accepted an unknown source")
    if len(reg) != 1 or "x" not in reg or reg["y"] is not None:
        bad.append("registry contents wrong after refusals")
    return bad


def registry_from(rows: list[dict]) -> Registry:
    reg = Registry()
    for r in rows:
        reg.register(**r)
    return reg


def card_from(c: dict):
    import claim_check as checker

    req = None
    if c.get("required_from"):  # {"check": id, "reader": client|support}: required parts come from that check.yml
        import checks

        rf = c["required_from"]
        req = checks.required_parts(checks.load(checks.CHECKS / rf["check"] / "check.yml"), rf["reader"])
    parts = [checker.Part(p["name"], [checker.Claim(x["text"], x.get("about", {}), x.get("cites", [])) for x in p["claims"]],
                     (p["name"] in req) if req is not None else p.get("required", False)) for p in c["parts"]]
    return checker.Card(c.get("check", "TEST"), c.get("audience", "internal"), c["as_of"], parts, c.get("typed", True))


def test_claim_cases() -> list[str]:
    """evals/claim_cases.json: each case is a card and what the check must do (drop which part by which rule, or
    keep everything), with facts. Trips name their opposite."""
    if not CASES.is_file():
        return []
    import claim_check as checker

    data = json.loads(CASES.read_text(encoding="utf-8"))
    bad = []
    ids = {c["id"] for c in data["cases"]}
    for case in data["cases"]:
        reg = registry_from(data["facts"].get(case.get("facts", "default"), []) + case.get("extra_facts", []))
        out = checker.check(card_from(case["card"]), reg)
        want = case["expect"]
        got = {"dropped": sorted((d["part"], d["rule"]) for d in out.dropped), "failed": out.failed}
        exp = {"dropped": sorted(tuple(x) for x in want.get("dropped", [])), "failed": want.get("failed", False)}
        if got != exp:
            bad.append(f"{case['id']}: expected {exp}, got {got} ({[d['detail'] for d in out.dropped]})")
        if want.get("dropped") and case.get("opposite") not in ids:
            bad.append(f"{case['id']}: a trip without its opposite in the file")
    return bad


def main() -> int:
    bad = test_facts() + test_claim_cases()
    if (HERE.parent / "checks").is_dir():  # item 7: every check.yml is valid against the golden set
        import checks

        bad += checks.validate(json.loads((HERE.parent / "evals" / "golden_set.json").read_text(encoding="utf-8")))
    if (HERE / "test_ledger.py").is_file():  # item 6
        import test_ledger

        bad += test_ledger.run()
    if (HERE / "test_outputs.py").is_file():  # re-grounding fix: the charter's outputs, the lint, the path gate
        import test_outputs

        bad += test_outputs.run()
    n = len(json.loads(CASES.read_text(encoding="utf-8"))["cases"]) if CASES.is_file() else 0
    print(f"FOUNDATION TESTS: {'PASS' if not bad else 'FAIL'} (facts; {n} claim cases"
          f"{'; ledger' if 'test_ledger' in sys.modules else ''}{'; check.yml' if 'checks' in sys.modules else ''}"
          f"{'; outputs' if 'test_outputs' in sys.modules else ''})")
    for b in bad:
        print(f"  FAIL {b}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
