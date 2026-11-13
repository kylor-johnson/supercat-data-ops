"""checks/<id>/check.yml: one file per check, in the shape of Felix's skills/prep.yml (supercat_server felix/local
bc649401d, config/rep_assistant/skills/prep.yml). The harness reads it: what the check may cite, which card parts it
writes and which are required, which claim rules it runs, which golden cases it owns, which server commit its
judgment depends on, and what it needs from the shared foundation (each blocking or boost, built or not).

The YAML is a small subset (no PyYAML in this environment): top-level `key: value`, lists of scalars (`- x`), and
lists of flat mappings (`- name: x` then indented `key: value`). load() reads it; validate() refuses a file that
names an unknown claim rule, a case that isn't in the golden set, or a need without a mark.

Every check also declares what it can't see (main track step 1): a `not_checked` list of lines, each with an optional
`when:` (conditions the rule sets on its Result, all of which must hold), or `none_because: <reason>` when it can see
everything it claims. An empty list without a reason is refused. Each line says NOT CHECKED or "can't see", holds no
digit (the claim check's no_bare_numbers runs on typed notes) and goes in the support note and on the run-record line,
never on a client card (plan/LOCKED.md items 3 and 16; common.finish writes them).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DATA_OPS = Path(__file__).resolve().parent.parent
CHECKS = DATA_OPS / "checks"
FIELDS = ("check", "title", "rules", "audience", "typed", "fact_ids", "card_parts", "claim_rules", "owns_cases",
          "server_commit", "needs")
MARKS = ("blocking", "boost")
STATES = ("built", "not_built")
# The check folder for each rule key (run_rules.RULES) or pair id: whose not_checked lines a run writes.
CHECK_OF_KEY = {"DO-01": "BC-DO-01", "BC-DO-01-L5": "BC-DO-01", "BC-DO-01-L4": "BC-DO-01", "DO-06": "BC-DO-02",
                "RV1": "BC-DO-03", "BC-DO-12": "BC-DO-12", "BC-DO-05": "BC-DO-05", "BC-DO-06": "BC-DO-06",
                "BC-DO-07": "BC-DO-07", "BC-DO-08": "BC-DO-08", "BC-DO-09": "BC-DO-09", "BC-DO-11": "BC-DO-11",
                "EL1": "BC-DO-13", "CO1": "BC-DO-15"}
SAYS_NOT_CHECKED = re.compile(r"NOT CHECKED|\bcan't see\b")


def _scalar(v: str):
    v = v.strip()
    if v in ("true", "false"):
        return v == "true"
    if v in ("", "[]"):
        return [] if v == "[]" else ""
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    return v


def load(path: Path) -> dict:
    out: dict = {}
    key = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split(" #", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        if not line.startswith(" ") and not line.startswith("-"):
            k, _, v = line.partition(":")
            key = k.strip()
            out[key] = _scalar(v) if v.strip() else []
        elif line.lstrip().startswith("- "):
            item = line.lstrip()[2:]
            m = re.match(r"([a-z_]+):\s*(.*)$", item)
            if m and not item.startswith(("'", '"')):
                out[key].append({m.group(1): _scalar(m.group(2))})
            else:
                out[key].append(_scalar(item))
        else:
            k, _, v = line.strip().partition(":")
            out[key][-1][k.strip()] = _scalar(v)
    return out


def required_parts(check: dict, reader: str) -> set:
    """The card parts that must survive the claim check for this reader. `required` is true, false, or a reader
    ('client' or 'support'): a part required only when the card goes to that reader (BC-DO-11's question: required on
    a client card, optional on a support-only card)."""
    out = set()
    for p in check["card_parts"]:
        r = p.get("required")
        if r is True or r == reader:
            out.add(p["name"])
    return out


_ALL: dict | None = None


def all_checks() -> dict[str, dict]:
    return {p.parent.name: load(p) for p in sorted(CHECKS.glob("*/check.yml"))}


def check_of(key: str | None) -> str | None:
    return CHECK_OF_KEY.get(key or "")


def declared_lines(check_id: str | None) -> list[str]:
    """Every not-checked line the check declares, whatever its condition (the claim check matches against these)."""
    global _ALL
    if _ALL is None:
        _ALL = all_checks()
    c = _ALL.get(check_id or "")
    return [x["line"] for x in (c or {}).get("not_checked") or [] if isinstance(x, dict)]


def not_checked_lines(check_id: str | None, conditions=()) -> list[str]:
    """The lines that apply to this run: every line whose `when:` conditions all hold (a line without one always does)."""
    global _ALL
    if _ALL is None:
        _ALL = all_checks()
    c = _ALL.get(check_id or "")
    held = set(conditions)
    out = []
    for x in (c or {}).get("not_checked") or []:
        if isinstance(x, dict) and set(str(x.get("when") or "").split()) <= held:
            out.append(x["line"])
    return out


def plain_lines(check_id: str | None, conditions=()) -> list[str]:
    """LOCKED 45(b): the same lines as not_checked_lines(), each in plain words for support (its `plain:`), in order,
    without repeats. The support note's one "We couldn't check" line is made of these; the lines as declared go in the
    proof."""
    global _ALL
    if _ALL is None:
        _ALL = all_checks()
    c = _ALL.get(check_id or "")
    held = set(conditions)
    out = []
    for x in (c or {}).get("not_checked") or []:
        if isinstance(x, dict) and set(str(x.get("when") or "").split()) <= held and x.get("plain") not in out:
            out.append(x["plain"])
    return out


def validate(golden: dict) -> list[str]:
    import claim_check

    case_ids = {c["id"] for c in golden["cases"]}
    bad = []
    for name, c in all_checks().items():
        missing = [f for f in FIELDS if f not in c]
        if missing:
            bad.append(f"{name}: check.yml lacks {missing}")
            continue
        if c["check"] != name:
            bad.append(f"{name}: check id {c['check']} doesn't match its folder")
        for r in c["claim_rules"]:
            if r not in claim_check.RULES:
                bad.append(f"{name}: unknown claim rule {r}")
        for case in c["owns_cases"]:
            if case not in case_ids:
                bad.append(f"{name}: owns case {case}, which is not in the golden set")
        for n in c["needs"]:
            if n.get("mark") not in MARKS or n.get("state") not in STATES:
                bad.append(f"{name}: need {n.get('need')} must be marked blocking or boost, built or not_built")
        for p in c["card_parts"]:
            if p.get("required") not in (True, False, "client", "support"):
                bad.append(f"{name}: part {p.get('name')} required must be true, false, client or support")
        if not any(p.get("required") is True for p in c["card_parts"]):
            bad.append(f"{name}: no part required for every reader")
        nc = c.get("not_checked")
        if not nc and not c.get("none_because"):
            bad.append(f"{name}: no not_checked lines and no none_because reason")
        for x in nc or []:
            line = x.get("line") if isinstance(x, dict) else None
            if not line:
                bad.append(f"{name}: a not_checked entry without a line: {x!r}")
            elif not SAYS_NOT_CHECKED.search(line):
                bad.append(f"{name}: not_checked line says neither NOT CHECKED nor can't see: {line!r}")
            elif re.search(r"\d", line):
                bad.append(f"{name}: not_checked line holds a digit (typed notes would drop it): {line!r}")
            elif not x.get("plain"):
                bad.append(f"{name}: not_checked line has no plain words for support (LOCKED 45b): {line!r}")
        if not any(not str((x or {}).get("when") or "") for x in nc or [] if isinstance(x, dict)) and nc:
            bad.append(f"{name}: every not_checked line has a condition; one must always apply")
        if not (CHECKS / name / "contract.md").is_file():
            bad.append(f"{name}: no contract.md")
    owned = [x for c in all_checks().values() for x in c.get("owns_cases", [])]
    dup = sorted({x for x in owned if owned.count(x) > 1})
    if dup:
        bad.append(f"cases owned by two checks: {dup}")
    return bad


def gap_ranking() -> list[dict]:
    """Each shared need not yet built, ranked by how many checks it blocks (then boosts)."""
    tally: dict[str, dict] = {}
    for name, c in all_checks().items():
        for n in c.get("needs", []):
            if n.get("state") == "built":
                continue
            t = tally.setdefault(n["need"], {"need": n["need"], "blocks": [], "boosts": []})
            t["blocks" if n["mark"] == "blocking" else "boosts"].append(name)
    return sorted(tally.values(), key=lambda t: (-len(t["blocks"]), -len(t["boosts"]), t["need"]))


if __name__ == "__main__":
    g = json.loads((DATA_OPS / "evals" / "golden_set.json").read_text(encoding="utf-8"))
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    print("\n".join(validate(g)) or "check.yml files: valid")
    for t in gap_ranking():
        print(f"{t['need']}: blocks {len(t['blocks'])} ({', '.join(t['blocks'])}); boosts {len(t['boosts'])}")
