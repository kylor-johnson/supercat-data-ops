"""Review round 2 fix on do/readable-findings (plan/reviews/do-readable-findings_round2.md, "Fix now").

CO1's support note gives the reason for asking by state: with no mark, the confirm-once question (CO-L6-question
gains an assertion on that line); with a mark (the follow-up codes card), the pattern is already confirmed and only
the codes in the latest load that the mark doesn't list are asked about. CO-L6-new-code takes the rule output and
gains assertions on the note. New: CO-L6-first-yes (a mark with no codes, what a client's first yes looks like) and
its wrong answer CO-L6-first-yes-no-mark (the old "no mark" line), which must fail on the note. CO-* cases are new on
this branch: no edit class; every changed field is logged before and after.
"""
import copy, json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb
import run_rules
rb.RULES.update(run_rules.RULES)

g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
if g["release_id"] != "data-ops-v0.43":
    raise SystemExit(f"round 2 builds on v0.43, found {g['release_id']}")
hist = rb.DATA_OPS / "evals" / "history" / "golden_set.v0.43.json"
if not hist.exists():
    hist.write_text(rb.GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log = []
NO_MARK = "no mark in the client context record for Sales Data"
CONFIRMED = "the pattern is already confirmed"
WHY = ("Review round 2: the support note gives the reason for asking by state. A follow-up codes card has a mark, so "
       "support mustn't read 'no mark' and ask the client to confirm the pattern again.")

# No mark: the pattern card's note says so.
c = cases["CO-L6-question"]
before = copy.deepcopy(c)
c["assertions"].append(rb.has("internal_note", ["Confirm-once question (plan/LOCKED.md item 39): " + NO_MARK],
                              "Review round 2: with no mark, the note says the confirm-once question is open."))
rb.log_fields(log, "new case revised (round 2)", before, c)

# A mark that lists two codes; the file names a third.
c = cases["CO-L6-new-code"]
before = copy.deepcopy(c)
res = rb.run(c["fixture"], "CO1")
c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience, internal_note=res.note or "",
                     run_record_line=res.record_line)
c["assertions"] += [rb.has("internal_note", [CONFIRMED, "(the mark lists OLD1, OLD2)"], WHY),
                    rb.hasnt("internal_note", [NO_MARK], WHY)]
rb.log_fields(log, "new case revised (round 2)", before, c)

# A client's first yes: a mark with no codes. Every code in the file is then new.
first = {k: v for k, v in rb.SALES_MARK.items() if k != "codes"}
fx = rb.l6_with("CO-L6-first-yes", [first, rb.INV_MARK], 39087,
                "the client said 'This is expected' (a mark with no codes); the file names customer codes")
res = rb.run(fx, "CO1")
t = rb.turn(res, rb.Q, "fixture CO-L6-first-yes.json")
asserts = [rb.outcome("available"),
           rb.has("audience", ["client"], "Should have matched: a question for the client."),
           rb.has("answer", ["Are these customers closed accounts?"], "One question: the codes only."),
           rb.hasnt("answer", ["Is this expected?"], "The pattern is confirmed; it isn't asked again."),
           rb.has("internal_note", [CONFIRMED, "(the mark lists no codes)"], WHY),
           rb.hasnt("internal_note", [NO_MARK], WHY)]
new = [rb.case("CO-L6-first-yes", "CO-L6-first-yes", "failure", "pass",
               "Constructed: the client's first yes (a mark with no codes); the next load names customer codes eCat "
               "doesn't have: the codes card, and the note says the pattern is already confirmed.", fx, t, asserts)]
w = copy.deepcopy(t)
lines = w["internal_note"].split("\n")
lines = [("- Confirm-once question (plan/LOCKED.md item 39): " + NO_MARK + ". A yes from the client's admin, or from "
          "SuperCat on the admin's word, is recorded with who, when and source (LOCKED 34).") if CONFIRMED in x else x
         for x in lines]
w["internal_note"] = "\n".join(lines)
new.append(rb.case("CO-L6-first-yes-no-mark", "CO-L6-first-yes", "false", "trip",
                   "Wrong answer (the branch before review round 2): the codes card's note says there is no mark, so "
                   "support could ask the client to confirm the pattern again.", fx, w, asserts))
g["cases"] += new
for c in new:
    log.append((c["id"], "new case (round 2)", c["expect"], "(none)", c["scenario"]))
y = (D / "checks" / "BC-DO-15" / "check.yml").read_text(encoding="utf-8")
if "- CO-L6-first-yes\n" not in y:
    y = y.replace("- CO-L6-two-questions\n", "- CO-L6-two-questions\n- CO-L6-first-yes\n- CO-L6-first-yes-no-mark\n")
    (D / "checks" / "BC-DO-15" / "check.yml").write_text(y, encoding="utf-8")
g["release_id"] = "data-ops-v0.44"
g["description"] += (" v0.44 (review round 2): CO1's support note gives the reason for asking by state (no mark: the "
                     "confirm-once question; a mark: the pattern is confirmed, only codes the mark doesn't list are "
                     "asked about). CO-L6-new-code takes the rule output; new CO-L6-first-yes and its wrong answer "
                     "CO-L6-first-yes-no-mark. History copy golden_set.v0.43.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Step 5 review round 2 fix, 2026-11-11",
             "plan/reviews/do-readable-findings_round2.md, Fix now 1. Built by evals/extract/readable_build_round2.py.")
print(len(log), "log rows")
