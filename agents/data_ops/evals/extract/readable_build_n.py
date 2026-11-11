"""Class N (plan/LOCKED.md item 40): the findings that fire on the six rerun clients' saved reads, in five parts.

    python3 -I agents/data_ops/evals/extract/readable_build.py n

Checks re-cut (rules): A1 v0.8 (BC-DO-01-L5), CR1 v0.4 (BC-DO-11), OT6 v0.6 (BC-DO-06), FS1 v0.4 (BC-DO-09),
EL1 v0.3's findings, RV1 v0.4's findings. The shape is common.card5: what happened; what it means for you; how to fix it
yourself; or approve and we fix it (wording only, LOCKED 15); at the source, or on SuperCat's side. A part with
nothing true to say is left out.

- A pass case whose saved answer was the rule's own output (SAME) takes the new output.
- A pass case written by hand (HAND: its saved answer differed from the rule's before this step) is re-cut by hand:
  the old section titles become the five-part titles (TITLES) and the new parts are taken from the rule's output on
  the same fixture and put where card5 puts them. Nothing else in it changes.
- A wrong answer in the same pair gets the title renames only, so it stays wrong for its own reason.
- Assertions that name an old section title are renamed the same way.
Every changed field is logged before and after, in full.
"""

from __future__ import annotations

import copy
import json
import re

import readable_build as rb
import run_rules

rb.RULES.update(run_rules.RULES)  # every check's rule, by its run_rules key

SAME = ["BC-DO-01-L5-failure", "BC-DO-01-L5-mixed", "BC-DO-01-L5-other", "MS-S4b-resend-failed-again",
        "HD-R2-orders-sentence-dropped", "HD-M2-orders-typed-zero", "HD-M2-orders-tied-messages", "HD-I27-ship-to-card",
        "HD-I27-ours-support-only", "HD-I27-po-exists-support-only", "HD-I27-before-live", "HD-M3-orders-waiting",
        "HD-M3-orders-none-waiting", "CR-W1-before-go-live", "CR-T1-counted-type-finding", "CR-Q1-quote-follows-setting",
        "CR-U1-types-unknown", "BC-DO-11-failure", "BC-DO-11-wipe", "BC-DO-11-wipe-price", "HD-M5-customers-subset",
        "BC-DO-06-failure", "BC-DO-06-open-new", "BC-DO-06-partly-restorable", "BC-DO-06-partly-set-aside",
        "HD-M4-sent-stored-one", "HD-M4-sent-stored-six", "BC-DO-09-failure", "CR-N1-nightly-missed",
        "LOAD-options-refused", "LOAD-options-apart", "LOAD-null-empty", "HD-R1-refused-lines-capped",
        "RV1-failure"]
HAND = ["MS-B6-cart-cleared", "MS-S1c-skipped-line", "MS-S1f-unknown-header", "MS-S2d-header-only-file",
        "MS-S3d-empty-pull"]
KEY = {"BC-DO-01-L5": "BC-DO-01-L5", "BC-DO-11": "BC-DO-11", "BC-DO-06": "BC-DO-06", "BC-DO-09": "BC-DO-09",
       "EL1": "EL1", "RV1": "RV1"}
TITLES = [("\nThe orders:\n", "\nWhat happened:\n"), ("\nThe order:\n", "\nWhat happened:\n"),
          ("\nThe customers\n", "\nWhat happened:\n"), ("\nWhat we found:\n", "\nWhat happened:\n"),
          ("\nTo do it yourself:\n", "\nHow to fix it yourself:\n"),
          ('\nIf you reply "Do it for me":\n', '\nOr approve and we fix it (reply "Do it for me"):\n')]
A_TITLES = [("The orders:", "What happened:"), ("The order:", "What happened:"), ("To do it yourself:",
            "How to fix it yourself:"), ('If you reply "Do it for me":', 'Or approve and we fix it (reply "Do it for me"):'),
            ("What we found:", "What happened:")]
NEW_PARTS = re.compile(r"\n(What it means for (?:you|the client):\n(?:- .*\n?)+|(?:At the source|On SuperCat's side):\n(?:- .*\n?)+)")


def rename(text: str) -> str:
    for a, b in TITLES:
        text = text.replace(a, b)
    return text


def key_of(c: dict, cases: dict) -> str:
    rk = c.get("rule_pair") or next((x.get("rule_pair") for x in cases.values()
                                     if x["pair_id"] == c["pair_id"] and x.get("rule_pair")), None)
    return KEY.get(rk or "", rk)


def hand_recut(answer: str, new: str) -> str:
    """The hand answer with five-part titles and the rule's new parts, placed where card5 puts them."""
    out = rename(answer)
    parts = [m.group(1).rstrip("\n") for m in NEW_PARTS.finditer(new + "\n")]
    if not parts:
        return out
    means = [p for p in parts if p.startswith("What it means")]
    source = [p for p in parts if not p.startswith("What it means")]
    lines = out.split("\n")
    if "Details:" not in lines:  # a one-paragraph support answer (RV1): the parts go under Details, after it
        return "\n".join([out, "Details:", *means, *source])
    k = next((i for i, x in enumerate(lines) if x.startswith(("How to fix it yourself:", "Or approve and we fix it",
                                                                "What we checked"))), len(lines))
    lines[k:k] = means
    k2 = next((i for i, x in enumerate(lines) if i > k and not x.startswith(("- ", "1.", "2.", "3.", "4.", "5."))
               and not x.startswith(("How to fix", "Or approve", "What it means"))), len(lines))
    lines[k2:k2] = source
    return "\n".join(lines)


def main() -> int:
    g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
    if g["release_id"] != "data-ops-v0.40":
        print(f"class N builds on v0.40, found {g['release_id']}; nothing done")
        return 0
    hist = rb.DATA_OPS / "evals" / "history" / "golden_set.v0.40.json"
    if not hist.exists():
        hist.write_text(rb.GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
    cases = {c["id"]: c for c in g["cases"]}
    log: list = []
    pairs = {cases[i]["pair_id"] for i in SAME + HAND}
    for cid in SAME + HAND:
        c = cases[cid]
        before = copy.deepcopy(c)
        key = run_rules.rule_key(c)
        res = rb.run(c["fixture"], key)
        t = c["turns"][0]
        if cid in SAME:
            t.update(outcome=res.outcome, answer=res.answer, audience=res.audience, internal_note=res.note or "",
                     run_record_line=res.record_line)
        else:
            t["answer"] = hand_recut(t["answer"], res.answer)
        for a in c["assertions"]:
            if isinstance(a.get("value"), list):
                vals = a["value"]
                for x, y in A_TITLES:
                    vals = [v.replace(x, y) if isinstance(v, str) else v for v in vals]
                a["value"] = vals
        rb.log_fields(log, "N", before, c)
    for c in g["cases"]:
        if c["expect"] != "trip" or c["pair_id"] not in pairs:
            continue
        before = copy.deepcopy(c)
        c["turns"][0]["answer"] = rename(c["turns"][0]["answer"])
        for a in c["assertions"]:
            if isinstance(a.get("value"), list):
                vals = a["value"]
                for x, y in A_TITLES:
                    vals = [v.replace(x, y) if isinstance(v, str) else v for v in vals]
                a["value"] = vals
        rb.log_fields(log, "N", before, c)
    g["release_id"] = "data-ops-v0.41"
    g["description"] += (
        " v0.41 (2026-11-10, main track step 5, class N, plan/LOCKED.md item 40): every finding that fires on the six "
        "rerun clients' saved reads is written in five parts (common.card5): A1 v0.8, CR1 v0.4, OT6 v0.6, FS1 v0.4, "
        "EL1 v0.3 and RV1 v0.4. Saved answers that were the rule's output take the new output; five hand answers are "
        "re-cut by hand; wrong answers in the same pairs get the title renames only. Built by "
        "evals/extract/readable_build_n.py; history copy golden_set.v0.40.json.")
    rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rb.write_log(log, "## Step 5 (readable findings), 2026-11-10: class N (plan/LOCKED.md item 40)",
                 "Every changed field of every case, before and after in full (JSON strings). Built by "
                 "evals/extract/readable_build.py n.")
    print(f"class N: {len(log)} log rows over {len({x[0] for x in log})} cases")
    return 0
