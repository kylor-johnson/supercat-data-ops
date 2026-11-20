"""Run the detection rules on the frozen fixtures and score them with the factory runner.

For every pass case in evals/golden_set.json whose pair has a rule, the rule reads the
case's fixture and writes its answer as a candidate. The factory runner then scores
those candidates against the same assertions the hand-written answers pass.
Trip cases are left out: they hold wrong hand answers that test the assertions.

A case may name the rule that runs on it ("rule_pair", the RULES key); without that key its pair_id is used, as
before. "rule_pair": null means no rule runs today: the case is a recorded miss and stays out of the subset.
An assertion today's rule misses is soft (threshold 1, with a "baseline" tag): the runner scores it as a recorded miss
that does not block. Every soft assertion is listed after the run, as still missed or as now caught; a now-caught one
goes back to gate in the commit that fixed it (plan/history/tasks/MEASURE.md; evals/BASELINE_v3.md).

    python3 -I agents/data_ops/rules/run_rules.py            # from the repo root
    DATAOPS_FACTORY=~/scratch/dataops/agent-factory           # runner checkout (default)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import a1_push_not_resent  # noqa: E402
import a2_rejected_no_recovery  # noqa: E402
import a3_order_email_no_recipient  # noqa: E402
import bc_do_01_l4_held  # noqa: E402
import bc_do_05_pictures  # noqa: E402
import bc_do_06_sent_not_stored  # noqa: E402
import bc_do_07_exposed_builds  # noqa: E402
import bc_do_08_inventory_overwrite  # noqa: E402
import bc_do_09_feed_stopped  # noqa: E402
import bc_do_11_customers_refused  # noqa: E402
import confirm_once  # noqa: E402
import context_record  # noqa: E402
import every_load  # noqa: E402
import import_account  # noqa: E402
import rv1_accepted_with_issues  # noqa: E402
from common import finish, load_fixture  # noqa: E402

RULES = {
    "DO-01": a1_push_not_resent,
    "DO-06": a2_rejected_no_recovery,
    "BC-DO-12": a3_order_email_no_recipient,
    "RV1": rv1_accepted_with_issues,
    "BC-DO-01-L4": bc_do_01_l4_held,
    "BC-DO-06": bc_do_06_sent_not_stored,
    "BC-DO-07": bc_do_07_exposed_builds,
    "BC-DO-01-L5": a1_push_not_resent,
    "BC-DO-09": bc_do_09_feed_stopped,
    "BC-DO-05": bc_do_05_pictures,
    "BC-DO-08": bc_do_08_inventory_overwrite,
    "BC-DO-11": bc_do_11_customers_refused,
    "EL1": every_load,
    "CO1": confirm_once,
    "IA": import_account,  # the per-client import account (LOCKED 49): the page, scored on its frozen inputs
}

DATA_OPS = HERE.parent
REPO_ROOT = DATA_OPS.parent.parent
OUT = DATA_OPS / "evals" / "rules_run"


def main() -> int:
    import test_foundation  # facts, claim check and load ledger tests run first; a failure fails the suite

    if test_foundation.main():
        return 1
    import test_read_guard  # every read in rules/*.py passes the one-org guard; every refusal is a test

    if test_read_guard.main():
        return 1
    import test_live_run  # the live runner on a frozen, scrubbed copy of one client's reads (main track step 5)

    if test_live_run.main():
        return 1
    import test_harden  # hardening from the first live run (main track step 2): the three shared rules, the review items

    if test_harden.main():
        return 1
    import test_context  # the client context record's loader: every refusal, its opposite, apply() (main track step 3)

    if test_context.main():
        return 1
    import test_import_account  # the per-client import account (step 5b): six pages from frozen inputs, the gates

    if test_import_account.main():
        return 1
    import test_message_catalog  # the message catalog (LOCKED 56(a)): entries, cites, slots, the real shapes fixture

    if test_message_catalog.main():
        return 1
    import test_erp_replies  # ERP replies to orders, catalogued from the exporter code (PLUMBING B)

    if test_erp_replies.main():
        return 1
    import test_page_gates  # PLUMBING D: the face budget, Kylor's flagged phrases, private names (build failures)

    if test_page_gates.main():
        return 1
    import test_ftp_files  # round 2, rule 4: the failing value from the saved FTP files
    import test_picture_match  # round 2, rules 7a and 7b: pictures under another name, versions of one base item

    if test_ftp_files.main() or test_picture_match.main():
        return 1
    manifest = json.loads((DATA_OPS / "evals" / "golden_set.json").read_text(encoding="utf-8"))
    passes = [c for c in manifest["cases"] if c["expect"] == "pass"]
    no_rule = [c for c in passes if "rule_pair" in c and c["rule_pair"] is None]
    cases = [c for c in passes if rule_key(c) in RULES]

    cand_dir = OUT / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)
    for old in cand_dir.glob("*.json"):
        old.unlink()

    outputs: dict[str, object] = {}
    for case in cases:
        rule = RULES[rule_key(case)]
        fx = with_context(load_fixture(REPO_ROOT / case["fixture"]), rule_key(case))
        result = finish(rule.evaluate(fx), rule_key(case))
        outputs[case["id"]] = result
        cand = result.candidate(rule.QUESTION)
        if "rule_pair" in case:
            blank_missing_fields(cand, case)
        (cand_dir / f"{case['id']}.json").write_text(json.dumps(cand, indent=1) + "\n", encoding="utf-8")
        hand = case["turns"][0]["answer"]
        same = "same as hand answer" if result.answer == hand else "differs from hand answer"
        print(f"{case['id']}: {result.rule_id} v{result.rule_version} -> {result.outcome}; {same}")
        print(f"  {result.answer}")

    subset = {**manifest, "release_id": manifest["release_id"] + "-rules",
              "description": "Generated by rules/run_rules.py: the pass cases that have a rule, "
                             "scored on rule output (--candidates). Do not edit by hand.",
              "cases": cases}
    subset_path = OUT / "golden_set.rules.json"
    subset_path.write_text(json.dumps(subset, indent=1) + "\n", encoding="utf-8")

    factory = Path(os.environ.get("DATAOPS_FACTORY", "~/scratch/dataops/agent-factory")).expanduser()
    runner = factory / "standards" / "evals" / "run_golden_set.py"
    proc = subprocess.run(
        [sys.executable, "-I", str(runner), str(subset_path), "--candidates", str(cand_dir)],
        capture_output=True, text=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    report_baseline(runner, subset_path, cand_dir, cases, no_rule)
    claims_failed = claim_check_all(manifest, outputs)
    lint_failed = charter_lint_all(manifest)
    code = proc.returncode or (1 if claims_failed or lint_failed else 0)
    print(f"exit {code}")
    return code


def with_context(fx: dict, key: str) -> dict:
    """The fixture with its client context record applied (main track step 3): the record its context_code names, or a
    constructed case's own (context_inline, held to the same rules). A fixture with neither is returned unchanged."""
    if fx.get("context_code"):
        return context_record.apply(fx, key, fx["context_code"])
    if fx.get("context_inline"):
        rec = context_record.validate(fx["context_inline"], context_record.load_sources())
        return context_record.apply_record(fx, key, rec)
    return fx


def charter_lint_all(manifest: dict) -> int:
    """The charter lint over the golden set's right answers (plan/LOCKED.md item 8). Soft until its hits reach zero,
    then a gate (charter_lint.GATE)."""
    sys.path.insert(0, str(DATA_OPS / "evals"))
    import charter_lint

    hits = charter_lint.lint(manifest)
    print(charter_lint.report(hits))
    return 1 if charter_lint.GATE and charter_lint.gate_hits(hits) else 0


def blank_missing_fields(cand: dict, case: dict) -> None:
    """A field the hand answer has and the rule's output lacks (a support note the rule never writes) is written empty,
    so an assertion on it is scored as missed. The factory runner skips an assertion on an absent field, which would
    show a miss as ok. Only for cases that name their rule (rule_pair): the earlier cases' candidates are unchanged."""
    turn = cand["turns"][0]
    for field in ("internal_note", "audience", "run_record_line"):
        if field in case["turns"][0] and field not in turn:
            turn[field] = ""


def rule_key(case: dict):
    """The RULES key for a case: its rule_pair when it names one (None = no rule today), else its pair_id."""
    return case["rule_pair"] if "rule_pair" in case else case["pair_id"]


def report_baseline(runner: Path, subset_path: Path, cand_dir: Path, cases: list, no_rule: list) -> None:
    """List every soft assertion on rule output: still missed (the baseline) or now caught (make it a gate). Runner
    code only: it reads the factory runner's own per-check records (--json) and changes no result."""
    soft = {c["id"]: [a for a in c["assertions"] if a.get("severity") == "soft"] for c in cases}
    if not any(soft.values()) and not no_rule:
        return
    proc = subprocess.run([sys.executable, "-I", str(runner), str(subset_path), "--candidates", str(cand_dir), "--json"],
                          capture_output=True, text=True)
    results = {r["id"]: r for r in json.loads(proc.stdout)["results"]}
    missed, caught = 0, 0
    print("BASELINE (soft assertions on today's rule output):")
    for cid, assertions in soft.items():
        if not assertions:
            continue
        records = [r for r in results[cid]["checks"] if r.get("severity") == "soft"]
        if len(records) != len(assertions) or results[cid].get("skipped"):
            print(f"  UNSCORED   {cid}: {results[cid].get('skipped')} (a skipped check is not a result)")
        for a, rec in zip(assertions, records):
            what = f"{a['check']} {a.get('field', '')} {a.get('value')}".replace("  ", " ")[:110]
            if rec["ok"]:
                caught += 1
                print(f"  now caught {cid}: {what} -> make it a gate ({a.get('baseline', '')})")
            else:
                missed += 1
                print(f"  missed     {cid}: {what} ({a.get('baseline', '')})")
    for c in no_rule:
        print(f"  no rule    {c['id']}: recorded miss, not in the rules subset")
    print(f"BASELINE: {missed} soft assertions missed, {caught} now caught, {len(no_rule)} cases with no rule today")


def claim_check_all(manifest: dict, outputs: dict) -> int:
    """The claim check over every golden pass case: the rule's own typed card and note when the rule is on typed
    facts (Result.cards), else the hand answer and note checked untyped. Dropped parts are findings to show, never
    silenced; a dropped required part fails the suite. Written to evals/rules_run/claim_check.json."""
    import claim_check

    rows, failed = [], 0
    for case in (c for c in manifest["cases"] if c["expect"] == "pass"):
        turn = case["turns"][0]
        result = outputs.get(case["id"])
        cards = getattr(result, "cards", None)
        if cards:
            checked = [(name, claim_check.check(card, reg)) for name, (card, reg) in cards.items()]
        else:
            as_of = "2100-01-01"  # untyped: the as-of rule does not run
            checked = [("card", claim_check.check(claim_check.untyped(case["pair_id"], "client", as_of, turn["answer"])))]
            if turn.get("internal_note"):  # its not-checked part: the check.yml's lines, word for word (None: no check)
                import checks

                chk = checks.check_of(rule_key(case))
                declared = checks.declared_lines(chk) if chk else None
                checked.append(("note", claim_check.check(
                    claim_check.untyped(case["pair_id"], "internal", as_of, turn["internal_note"], declared))))
        for name, out in checked:
            rec = {"case": case["id"], "check": case["pair_id"], "output": name, "typed": bool(cards), **out.record()}
            rows.append(rec)
            failed += out.failed
    dropped = sum(len(r["dropped"]) for r in rows)
    typed = sum(1 for r in rows if r["typed"])
    (OUT / "claim_check.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"CLAIM CHECK: {len(rows)} outputs over {len({r['case'] for r in rows})} pass cases ({typed} typed); "
          f"{sum(r['parts'] for r in rows)} parts, {dropped} dropped, {failed} cards failed")
    for r in rows:
        for d in r["dropped"]:
            print(f"  dropped {r['case']} {r['output']}.{d['part']} by {d['rule']}: {d['detail']}")
    q_typed = sum(len(r.get("quantifiers_not_checked", [])) for r in rows if r["typed"])
    q_untyped = sum(len(r.get("quantifiers_not_checked", [])) for r in rows if not r["typed"])
    print(f"QUANTIFIERS: {q_typed} sentences on typed cards not covered by a count of their set (kept and recorded: "
          f"their checks don't enforce the rule yet); {q_untyped} on untyped cards, rule NOT CHECKED (listed in "
          f"evals/rules_run/claim_check.json)")
    return failed


if __name__ == "__main__":
    sys.exit(main())
