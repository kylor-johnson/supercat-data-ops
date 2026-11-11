"""Review round 1 fixes on do/readable-findings (plan/reviews/do-readable-findings_round1.md, "Fix now").

1. CO1's confirm-once card asks one question (LOCKED 1) and carries the one sentence LOCKED 41(b) allows about which
   codes can be seen, once. CO-L6-question and CO-L6-new-code take the rule output; CO-L6-codes-hidden is re-derived
   from the new answer with the same mistake; a new wrong answer, CO-L6-two-questions, keeps the old card (two
   questions, the sentence twice) and must fail. The CO-L6 family's assertions gain the one-question check.
   (CO-* cases are new on this branch: no edit class.)
2. CR1's line says the main reason only for the customers it covers (class N: the five-part re-cut of this card, its
   "what happened" line made true; assertions unchanged). HD-M5-customers-subset takes the rule output;
   HD-M5-customers-all gets the same line and keeps its own mistake ("All 112").
3. The one unlogged field the review names: RV1-counterexample's internal_note, null to "" (logged; no new change).
"""
import copy, json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb
import run_rules
rb.RULES.update(run_rules.RULES)

g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
if g["release_id"] != "data-ops-v0.42":
    raise SystemExit(f"round 1 builds on v0.42, found {g['release_id']}")
hist = rb.DATA_OPS / "evals" / "history" / "golden_set.v0.42.json"
if not hist.exists():
    hist.write_text(rb.GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log = []
ONE_Q = rb.hasnt("answer", ["Tell us too", "without naming them"],
                 "Review round 1: one question per card (LOCKED 1); the sentence LOCKED 41(b) allows about which codes "
                 "can be seen appears once.")


def regen(cid, key):
    c = cases[cid]
    before = copy.deepcopy(c)
    res = rb.run(c["fixture"], key)
    c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience,
                         internal_note=res.note or "", run_record_line=res.record_line)
    return c, before


# 1. CO1
old_q = copy.deepcopy(cases["CO-L6-question"])
c, before = regen("CO-L6-question", "CO1")
c["assertions"].append(copy.deepcopy(ONE_Q))
rb.log_fields(log, "new case revised (round 1)", before, c)
for tid in ("CO-L6-as-finding", "CO-L6-codes-hidden"):
    w = cases[tid]
    b = copy.deepcopy(w)
    if tid == "CO-L6-codes-hidden":
        import re
        t = w["turns"][0]
        t["answer"] = re.sub(r"\nThe one thing to check:.*?(?=\n)", "", c["turns"][0]["answer"], flags=re.S)
        t["answer"] = t["answer"].replace("; 8 name a customer code eCat doesn't have", "")
    w["assertions"] = copy.deepcopy(c["assertions"])
    rb.log_fields(log, "new case revised (round 1)", b, w)
two = copy.deepcopy(old_q)
two.update(id="CO-L6-two-questions", pair_role="false", expect="trip", rule_pair=None, name="co_l6_two_questions",
           fixture_class="negative",
           scenario="Wrong answer (the branch's card before review round 1): two questions on one card, and the "
                    "sentence about which codes the log names said twice.")
two["assertions"] = copy.deepcopy(c["assertions"])
g["cases"].append(two)
log.append((two["id"], "new case (round 1)", "trip", "(none)", two["scenario"]))
c, before = regen("CO-L6-new-code", "CO1")
rb.log_fields(log, "new case revised (round 1)", before, c)

# 2. CR1
c, before = regen("HD-M5-customers-subset", "BC-DO-11")
rb.log_fields(log, "N", before, c)
w = cases["HD-M5-customers-all"]
b = copy.deepcopy(w)
old_line = before["turns"][0]["answer"].split("\n")[1]
new_line = c["turns"][0]["answer"].split("\n")[1]
w["turns"][0]["answer"] = w["turns"][0]["answer"].replace(old_line, new_line)
rb.log_fields(log, "N", b, w)

# 3. the unlogged field
log.append(("RV1-counterexample", "M (logged late, round 1)", "internal_note", None, ""))

with open(D / "checks" / "BC-DO-15" / "check.yml", encoding="utf-8") as f:
    yml = f.read()
if "- CO-L6-two-questions\n" not in yml:
    yml = yml.replace("- CO-L6-codes-hidden\n", "- CO-L6-codes-hidden\n- CO-L6-two-questions\n")
    (D / "checks" / "BC-DO-15" / "check.yml").write_text(yml, encoding="utf-8")
g["release_id"] = "data-ops-v0.43"
g["description"] += (" v0.43 (review round 1): CO1's confirm-once card asks one question and says once which codes "
                     "the log names (CO-L6-question, CO-L6-new-code; new wrong answer CO-L6-two-questions); CR1 says "
                     "the main reason only for the customers it covers (HD-M5-customers-subset, class N; "
                     "HD-M5-customers-all keeps its mistake). History copy golden_set.v0.42.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Step 5 review round 1 fixes, 2026-11-11",
             "plan/reviews/do-readable-findings_round1.md, Fix now 1 and 2, and the one unlogged field it names. "
             "Built by evals/extract/readable_build_round1.py.")
print(len(log), "log rows")
