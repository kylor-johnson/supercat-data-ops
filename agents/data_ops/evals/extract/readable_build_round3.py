"""Review round 3's first next-step item (plan/reviews/do-readable-findings_round3.md, "Fix in the next step" 1).

When one confirm-once card would cover a file type the client already confirmed and one they haven't, CO1 now asks
only about the unconfirmed type. The confirmed type is listed as already confirmed; its new customer codes are held
for their own card. New: CO-L6-mixed (Sales Data confirmed with no codes, Inventory unconfirmed, the sales file names
a customer code) and its wrong answer CO-L6-mixed-asks-again (the card before this fix: the sales headline, asking
about a pattern the client already confirmed). No existing saved answer changes. Rerun-safe: builds on v0.44 only.
"""
import copy, json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb
import run_rules
rb.RULES.update(run_rules.RULES)

g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
if g["release_id"] != "data-ops-v0.44":
    raise SystemExit(f"this build starts from v0.44, found {g['release_id']}")
hist = rb.DATA_OPS / "evals" / "history" / "golden_set.v0.44.json"
if not hist.exists():
    hist.write_text(rb.GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")

WHY = ("LOCKED 39: the agent stays quiet on a pattern the client confirmed. A card that also covers an unconfirmed "
       "file type asks only about that one; the confirmed type's new codes get their own card.")
SALES_HEAD = "of your daily sales file is left out"
first = {k: v for k, v in rb.SALES_MARK.items() if k != "codes"}
fx = rb.l6_with("CO-L6-mixed", [first], 39087,
                "Sales Data confirmed (a mark with no codes), Inventory not confirmed; the sales file names customer "
                "codes")
res = rb.run(fx, "CO1")
t = rb.turn(res, rb.Q, "fixture CO-L6-mixed.json")
asserts = [rb.outcome("available"),
           rb.has("audience", ["client"], "Should have matched: a question for the client."),
           rb.has("answer", ["Is this expected?", "Already confirmed as expected: Sales Data."],
                  "One question, about the unconfirmed inventory pattern; the sales pattern is named as confirmed."),
           rb.hasnt("answer", [SALES_HEAD, "Your sales file of", "Once you've answered the question above",
                               "Are these customers closed accounts?"], WHY),
           rb.has("internal_note", ["Sales Data: the pattern is already confirmed", "held for their own card",
                                    "no mark in the client context record for Inventory"], WHY),
           rb.hasnt("internal_note", ["no mark in the client context record for Sales Data"], WHY)]
new = [rb.case("CO-L6-mixed", "CO-L6-mixed", "failure", "pass",
               "Constructed: the client confirmed the sales pattern but not the inventory one, and the next sales "
               "load names customer codes eCat doesn't have: the card asks only about inventory.", fx, t, asserts)]

# The card before this fix: headline and codes line taken from the sales file, the largest on the card.
w = copy.deepcopy(t)
lines = w["answer"].split("\n")
lines[0] = "[Needs a yes] About 45% " + SALES_HEAD + ". It looks expected. Confirm once and we stop asking."
lines = [x for x in lines if x != "Already confirmed as expected: Sales Data."]
w["answer"] = "\n".join(lines)
new.append(rb.case("CO-L6-mixed-asks-again", "CO-L6-mixed", "false", "trip",
                   "Wrong answer (main before this fix): the card's headline asks the client to confirm the sales "
                   "pattern they already confirmed.", fx, w, asserts))
g["cases"] += new
log = [(c["id"], "new case (round 3 next-step item 1)", c["expect"], "(none)", c["scenario"]) for c in new]
y = (D / "checks" / "BC-DO-15" / "check.yml").read_text(encoding="utf-8")
if "- CO-L6-mixed\n" not in y:
    y = y.replace("- CO-L6-first-yes-no-mark\n", "- CO-L6-first-yes-no-mark\n- CO-L6-mixed\n- CO-L6-mixed-asks-again\n")
    (D / "checks" / "BC-DO-15" / "check.yml").write_text(y, encoding="utf-8")
g["release_id"] = "data-ops-v0.45"
g["description"] += (" v0.45 (round 3's first next-step item): a confirm-once card covering a confirmed and an "
                     "unconfirmed file type asks only about the unconfirmed one. New CO-L6-mixed and its wrong answer "
                     "CO-L6-mixed-asks-again; no saved answer changed. History copy golden_set.v0.44.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Mixed-state confirm-once card, 2026-11-11",
             "plan/reviews/do-readable-findings_round3.md, Fix in the next step 1. Built by "
             "evals/extract/readable_build_round3.py.")
print(len(log), "log rows")
print(res.answer)
print("----")
print(res.note)
