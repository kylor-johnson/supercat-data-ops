"""checks/<id>/check.yml: one file per check, in the shape of Felix's skills/prep.yml (supercat_server felix/local
bc649401d, config/rep_assistant/skills/prep.yml). The harness reads it: what the check may cite, which card parts it
writes and which are required, which claim rules it runs, which golden cases it owns, which server commit its
judgment depends on, and what it needs from the shared foundation (each blocking or boost, built or not).

The YAML is a small subset (no PyYAML in this environment): top-level `key: value`, lists of scalars (`- x`), and
lists of flat mappings (`- name: x` then indented `key: value`). load() reads it; validate() refuses a file that
names an unknown claim rule, a case that isn't in the golden set, or a need without a mark.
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


def all_checks() -> dict[str, dict]:
    return {p.parent.name: load(p) for p in sorted(CHECKS.glob("*/check.yml"))}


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
