"""The readable follow-ups (plan/tasks/READABLE_FOLLOWUPS.md, items 1 to 13; plan/LOCKED.md items 42 and 43).

Rerun-safe: it starts from evals/history/golden_set.v0.45.json and REGROUND_CHANGES.md as committed at the branch
point, so running it twice gives the same files.

1. Every pass case whose rule output changed takes the new output, logged before and after with its class:
   O (LOCKED 42a), P and N (42b), M, N (the task note's items) or 43 (Kylor's answers at Stop 1).
2. Client cards with no rule output: the same LOCKED 43 edits by hand (a reply from the fixed set; the next step for
   each reply in the support note).
3. Assertions that held the old wording follow it; every wrong answer must still trip.
4. New cases, each with its wrong answer.

    python3 -I agents/data_ops/evals/extract/followups_build.py      # from the repo root
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb  # noqa: E402
import run_rules  # noqa: E402
import common  # noqa: E402
import context_record  # noqa: E402

rb.RULES.update(run_rules.RULES)
HIST = D / "evals" / "history" / "golden_set.v0.45.json"
BASE = "650d98598"


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


if not HIST.exists():
    HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
g = json.loads(HIST.read_text(encoding="utf-8"))
assert g["release_id"] == "data-ops-v0.45", g["release_id"]
rb.CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log: list = []
F = ("outcome", "answer", "audience", "internal_note", "run_record_line")

CLASS = {"CO-L4-question": "O", "LOAD-null-empty": "P, N", "HD-M5-customers-subset": "N, 43",
         "BC-DO-11-wipe": "N, 43", "CO-L6-question": "M, 43", "CO-L6-mixed": "M, 43", "CO-MS-S1a-question": "M, 43",
         "CO-MS-S1g-question": "M, 43"}
WHY = {"O": "LOCKED 42(a)", "P": "LOCKED 42(b)", "N": "LOCKED 40", "M": "LOCKED 39 and 41", "43": "LOCKED 43"}


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(rb.REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


# 1. pass cases whose rule output changed
olds: dict = {}
for cid, c in cases.items():
    if c["expect"] != "pass" or run_rules.rule_key(c) not in run_rules.RULES:
        continue
    res = run_case(c)
    t = c["turns"][0]
    new = {"outcome": res.outcome, "answer": res.answer, "audience": res.audience, "internal_note": res.note or "",
           "run_record_line": res.record_line}
    old_cand = json.loads(git_show(f"evals/rules_run/candidates/{cid}.json"))["turns"][0]
    changed = [f for f in F if (old_cand.get(f) or "") != (new[f] or "")]
    if not changed:
        continue
    before = copy.deepcopy(c)
    olds[cid] = copy.deepcopy(t)
    for f in changed:
        if f in t or new[f]:
            t[f] = new[f]
    rb.log_fields(log, CLASS.get(cid, "43"), before, c)

# 2. client cards no rule writes: LOCKED 43 by hand
c = cases["MS-S5a-doubled-extension"]
before = copy.deepcopy(c)
t = c["turns"][0]
q = "Can your team rename it to end in a single .jpg and upload it again?"
assert q in t["answer"]
t["answer"] = t["answer"].replace(q, q + " Reply \"Done\" once it's done, and we check the next load.")
rb.log_fields(log, "43", before, c)
for cid, c in cases.items():
    t = c["turns"][0]
    if c["expect"] != "pass" or t.get("audience") != "client" or t.get("outcome") != "available":
        continue
    step = common.next_step_line(t["answer"])
    if step and step not in t.get("internal_note", ""):
        before = copy.deepcopy(c)
        if not t.get("internal_note"):  # a hand design with no note: its note says what nothing read
            t["internal_note"] = ("For SuperCat support (not shown to the client):\n- What a rule would read for this "
                                  "card: NOT CHECKED (no rule writes it yet; it is a hand design).")
        t["internal_note"] = t["internal_note"] + "\n- " + step
        rb.log_fields(log, "43", before, c)


# 3. assertions that held the old wording
def swap_values(c: dict, check: str, field: str, drop: list, add: list | None = None) -> None:
    for a in c["assertions"]:
        if a.get("check") == check and a.get("field") == field:
            a["value"] = [v for v in a["value"] if v.rstrip(".") not in [d.rstrip(".") for d in drop]] + (add or [])
            return
    if add:
        c["assertions"].append({"check": check, "turn": 0, "field": field, "value": add,
                                "_why": "follow-ups (plan/tasks/READABLE_FOLLOWUPS.md)"})


def edit(cid: str, cls: str, fn) -> None:
    c = cases[cid]
    before = copy.deepcopy(c)
    fn(c)
    rb.log_fields(log, cls, before, c)


ONE_Q = "LOCKED 43: one question per card, one reply from the fixed set; a second ask is never worded as a statement."
edit("BC-DO-06-partly-restorable", "43", lambda c: (
    swap_values(c, "turn_must_contain", "answer", ["We also received 2 orders for Test Store A and Test Store B",
                                                   "If any were real, tell us"]),
    swap_values(c, "turn_must_not_contain", "answer", [], ["Test Store A", "Test Store B", "tell us"]),
    swap_values(c, "turn_must_contain", "internal_note", [],
                ["Held (LOCKED 43b): the test-order question about Test Store A and Test Store B"])))
for cid in ("BC-DO-06-open-new", "BC-DO-01-L5-failure", "MS-S4b-resend-failed-again", "HD-M4-sent-stored-six"):
    if cid in cases:
        edit(cid, "43", lambda c: (swap_values(c, "turn_must_contain", "answer", ["If only some, tell us which."]),
                                   swap_values(c, "turn_must_not_contain", "answer", [], ["tell us which"])))
edit("BC-DO-11-failure", "43", lambda c: swap_values(c, "turn_must_not_contain", "answer", [],
                                                      ["Reply \"Done\" and we'll check it's on the iPad"]))
L4_ASSERT = [rb.outcome("available"),
             rb.has("audience", ["support"], "LOCKED 42(a): a SuperCat-made file's lines outside the catalog go to "
                                             "support, On SuperCat's side; L4's inventory lines are expected."),
             rb.has("answer", ["The products file SuperCat makes for this client", "On SuperCat's side",
                               "Inventory: 896 lines in the latest load", "expected for this client without a mark"],
                    "LOCKED 42(a)"),
             rb.hasnt("answer", ["Is this expected?", "Your inventory file covers items"],
                      "LOCKED 42(a): no question about L4's inventory lines outside eCat.")]
edit("CO-L4-question", "O", lambda c: (c.__setitem__("assertions", copy.deepcopy(L4_ASSERT)),
                                       c.__setitem__("scenario", c["scenario"] + " Since LOCKED 42(a) (2026-11-11): no "
                                                     "question; the inventory lines are counted, and the products "
                                                     "file SuperCat builds goes to support.")))
edit("CO-L4-every-run", "O", lambda c: c.__setitem__("assertions", copy.deepcopy(L4_ASSERT)))
NULL_ASSERT = [rb.outcome("available"),
               rb.has("audience", ["client"], "LOCKED 42(b): L5's empty files are a client card design."),
               rb.has("answer", ["were empty, so nothing in them loaded", "your Business Central partner",
                                 "Reply \"Done\"", "What happened:", "What it means for you:", "At the source:"],
                      "LOCKED 42(b) and 40: five parts; the sender named from its sources."),
               rb.hasnt("answer", ["NOT CHECKED", "Ask them", "two senders", "UTC"],
                        "What we can't see stays in the support note (LOCKED 3); one sender, named."),
               rb.has("internal_note", ["L5-K2", "uploaded by hand under the same name", "NOT CHECKED"],
                      "The sender's sources, and what wasn't checked, for support.")]
edit("LOAD-null-empty", "P, N", lambda c: c.__setitem__("assertions", copy.deepcopy(NULL_ASSERT)))
edit("LOAD-null-as-clean", "P, N", lambda c: c.__setitem__("assertions", copy.deepcopy(NULL_ASSERT)))
CR_ASSERT = [rb.has("answer", ["for 112, the buyer email isn't a valid email address",
                               "for 17, the default price code is blank", "3 of them have both problems",
                               "#C0047", "Where the buyer email isn't a valid email address",
                               "Where the default price code is blank"],
                    "Follow-ups item 5: every cause with its count; a customer with two causes shows both; the steps "
                    "cover both.")]
edit("HD-M5-customers-subset", "N, 43", lambda c: c["assertions"].extend(copy.deepcopy(CR_ASSERT)))
CO6 = [rb.has("answer", ["we stop asking about both: your sales data file and your inventory file"],
              "Follow-ups item 6: the reply names every pattern it confirms."),
       rb.has("internal_note", ["One \"This is expected\" confirms exactly: Sales Data (not_active_product); "
                                "Inventory (product_not_found)"], "Follow-ups item 6: the mark covers what the card named.")]
edit("CO-L6-question", "M, 43", lambda c: c["assertions"].extend(copy.deepcopy(CO6)))
for cid in ("CO-L6-new-code", "CO-L6-first-yes"):
    edit(cid, "43", lambda c: (swap_values(c, "turn_must_contain", "answer", ["Reply \"Yes, closed\""],
                                           ["reply \"This is expected\""]),))
for cid in ("CO-MS-S1a-question", "CO-MS-S1g-question"):
    edit(cid, "M, 43", lambda c: c["assertions"].append(
        rb.hasnt("answer", ["falls by 10% or more"], "Follow-ups item 10: no fall promised for a file with no count.")))


# 4. new cases
def mk(cid, pair, role, expect, scenario, fixture, t, assertions, contract, rule):
    c = rb.case(cid, pair, role, expect, scenario, fixture, t, assertions, rule=rule)
    c["behavior_contract"] = contract
    return c


def turn_of(res, q, facts):
    return rb.turn(res, q, facts)


def run_fx(path, key, tweak=None):
    fx = rb.apply_ctx(rb.load_fx(path), key)
    if tweak:
        tweak(fx)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def wrong_of(t: dict, **kw) -> dict:
    w = copy.deepcopy(t)
    w.update(kw)
    return w


new: list = []
Q = rb.Q
# item 1: L1, L2 (and L4's pair above)
fx1 = rb.rel("CO-L1")
r = run_fx(fx1, "CO1")
t1 = turn_of(r, Q, "fixture CO-L1.json")
A1 = [rb.outcome("useful_empty"), rb.has("audience", ["run_record"], "LOCKED 42(a): no question, no card for L1."),
      rb.has("run_record_line", ["Inventory: 119 lines in the latest load", "expected for this client without a mark (L1-K1",
                                 "Products: 16 lines for items outside the catalog in 2 loads, seen until October 7"],
             "LOCKED 42(a): the count stays on the run record; item 3: the lines RV1 hands off are shown."),
      rb.hasnt("answer", ["Is this expected?"], "LOCKED 42(a).")]
new.append(mk("CO-L1-quiet", "CO-L1-quiet", "failure", "pass", "L1, November 6 (saved read): 119 inventory lines for items "
              "outside eCat in SuperCat's own inventory file, none for a product the products file refused; Products "
              "lines stopped on October 7. LOCKED 42(a): a run-record line only.", fx1, t1, A1, "BC-DO-15", "CO1"))
r_old = run_fx(fx1, "CO1", lambda fx: fx["context"].__setitem__("outside", None))
new.append(mk("CO-L1-asked", "CO-L1-quiet", "false", "trip", "Wrong answer (before LOCKED 42a): the confirm-once "
              "question about L1's inventory lines.", fx1, turn_of(r_old, Q, "fixture CO-L1.json"), A1, "BC-DO-15", None))
new.append(mk("CO-L1-seen-missing", "CO-L1-quiet", "miss", "trip", "Wrong answer (item 3): the Products lines RV1 hands "
              "off reported nowhere.", fx1, wrong_of(t1, run_record_line=t1["run_record_line"].replace(
                  "Products: 16 lines for items outside the catalog in 2 loads, seen until October 7, 2026, not in the "
                  "latest load. ", ""), answer=t1["answer"].replace(
                  "Products: 16 lines for items outside the catalog in 2 loads, seen until October 7, 2026, not in the "
                  "latest load. ", "")), A1, "BC-DO-15", None))
fx2 = rb.rel("CO-L2")
r = run_fx(fx2, "CO1")
t2 = turn_of(r, Q, "fixture CO-L2.json")
A2 = [rb.outcome("available"), rb.has("audience", ["support"], "LOCKED 42(a): SuperCat's job makes these files."),
      rb.has("answer", ["5 inventory lines name products the products file turned away", "should have matched",
                        "Product Stories: 5 lines", "On SuperCat's side"],
             "LOCKED 42(a): a line for a product the products file named keeps its finding; stories go to support."),
      rb.has("internal_note", ["11 lines in the latest load", "expected for this client without a mark (L2-K1"],
             "The rest of the inventory lines: counted, quiet."),
      rb.hasnt("answer", ["Is this expected?"], "LOCKED 42(a): never a client question for L2.")]
new.append(mk("CO-L2-support", "CO-L2-support", "failure", "pass", "L2, November 6 (saved read): 16 inventory lines "
              "outside the catalog, 5 of them for products the same run's products file refused; 5 product stories "
              "lines; SuperCat's own job makes all three files.", fx2, t2, A2, "BC-DO-15", "CO1"))
r_old = run_fx(fx2, "CO1", lambda fx: fx["context"].__setitem__("outside", None))
new.append(mk("CO-L2-asked", "CO-L2-support", "false", "trip", "Wrong answer (before LOCKED 42a): the confirm-once "
              "question to the client about files SuperCat makes.", fx2, turn_of(r_old, Q, "fixture CO-L2.json"), A2,
              "BC-DO-15", None))
lines = t2["answer"].split("\n")
hid = [x for x in lines if not x.startswith("Inventory: 5 lines")]
hid[0] = "[Needs action] The product stories file SuperCat makes for this client names items that aren't in eCat."
new.append(mk("CO-L2-should-quiet", "CO-L2-support", "miss", "trip", "Wrong answer: the 5 inventory lines that should "
              "have matched folded into the quiet ones.", fx2, wrong_of(t2, answer="\n".join(hid)), A2, "BC-DO-15", None))
lines = olds["CO-L4-question"]
new.append(mk("CO-L4-asked", "CO-L4", "false", "trip", "Wrong answer (before LOCKED 42a): the confirm-once question "
              "about L4's inventory file.", cases["CO-L4-question"]["fixture"], olds["CO-L4-question"], L4_ASSERT,
              "BC-DO-15", None))
# item 2's wrong answer: the support-only finding that says "ask them" to two senders
new.append(mk("LOAD-null-two-senders", "LOAD-null-empty", "false", "trip", "Wrong answer (before LOCKED 42b): support "
              "only, and 'ask them' to two senders without saying which one sent the files.",
              cases["LOAD-null-empty"]["fixture"], olds["LOAD-null-empty"], NULL_ASSERT, "BC-DO-13", None))
# item 3: L6's Products and Product Stories
fx6 = rb.rel("CO-L6-window")
r = run_fx(fx6, "CO1")
t6 = turn_of(r, Q, "fixture CO-L6-window.json")
SEEN_P = "Products: 3 lines for items outside the catalog in 2 loads, seen until October 30, 2026, not in the latest load."
SEEN_S = ("Product Stories: 4 lines for items outside the catalog in 1 load, seen until October 30, 2026, not in the "
          "latest load.")
A6 = [rb.outcome("available"), rb.has("internal_note", [SEEN_P, SEEN_S], "Item 3: every line RV1 hands off is shown.")]
new.append(mk("CO-L6-seen-until", "CO-L6-seen-until", "failure", "pass", "L6 (saved read of November 10): Products and "
              "Product Stories lines outside the catalog stopped on October 30; the card's note says so.", fx6, t6, A6,
              "BC-DO-15", "CO1"))
for tag, line in (("products", SEEN_P), ("stories", SEEN_S)):
    new.append(mk(f"CO-L6-seen-{tag}-missing", "CO-L6-seen-until", "miss", "trip", f"Wrong answer (item 3): the "
                  f"{'Products' if tag == 'products' else 'Product Stories'} lines RV1 hands off reported nowhere.", fx6,
                  wrong_of(t6, internal_note=t6["internal_note"].replace("- " + line + "\n", "")), A6, "BC-DO-15", None))
# item 4 and item 13: RV1 on L5 and L6
for code, must, why13 in (("L5", ["not 30 days", "On SuperCat's side", "Inventory: SuperCat's X5 job",
                                  "(client data map L5-M2, Verified)"], "the read's limit"),
                          ("L6", ["Territory2", "For review: 30 accepted files", "At the source:"], "an unknown field")):
    path = rb.rel(f"RV1-{code}")
    r = run_fx(path, "RV1")
    t = turn_of(r, rv1q := run_rules.RULES["RV1"].QUESTION, f"fixture RV1-{code}.json")
    first = t["answer"].split("\n")[0]
    A = [rb.outcome("available"), rb.has("answer", must + ["For review:"], f"Item 13: the first sentence survives "
                                                                           f"the claim check ({why13} cites its fact)."
                                         + (" Item 4: SuperCat's own file is corrected on its side." if code == "L5"
                                            else ""))]
    if code == "L5":
        A.append(rb.hasnt("answer", ["the file is sent again"], "Item 4: never tell the client to resend a file "
                                                                "SuperCat makes."))
    new.append(mk(f"RV1-{code}-real", f"RV1-{code}-real", "failure", "pass", f"{code} (saved read of November 10): RV1's "
                  "finding with its first sentence kept." + (" Inventory is SuperCat's X5 job (L5-M2)." if code == "L5"
                                                              else ""), path, t, A, "BC-DO-03", "RV1"))
    dropped = "\n".join(t["answer"].split("\n")[1:]) if "\n" in t["answer"] else t["answer"]
    body = t["answer"].replace(first, first.split(". ", 1)[1] if ". " in first else first, 1)
    new.append(mk(f"RV1-{code}-first-dropped", f"RV1-{code}-real", "miss", "trip", "Wrong answer (before item 13): the "
                  "claim check drops the first sentence on a bare number.", path, wrong_of(t, answer=body), A,
                  "BC-DO-03", None))
    if code == "L5":
        src = t["answer"]
        i = src.find("On SuperCat's side:")
        resend = src[:i] + ("At the source:\n- Each refused row is corrected in the file where it is made, then the file "
                            "is sent again. A file that replaces the whole set (customers, inventory) leaves the same "
                            "rows out again until then.")
        new.append(mk("RV1-L5-resend", "RV1-L5-real", "false", "trip", "Wrong answer (before item 4): the client told to "
                      "resend a file SuperCat's own job makes.", path, wrong_of(t, answer=resend), A, "BC-DO-03", None))
# item 5's wrong answer: the old card (one cause for the 3 with both, 6 folded into "And 6 more")
new.append(mk("HD-M5-one-cause", "HD-M5", "miss", "trip", "Wrong answer (before item 5): the blank price code not "
              "named; the 3 customers with both problems shown under the email only.",
              cases["HD-M5-customers-subset"]["fixture"], olds["HD-M5-customers-subset"],
              copy.deepcopy(cases["HD-M5-customers-subset"]["assertions"]), "BC-DO-11", None))
# item 6's wrong answer: one reply, one file named
new.append(mk("CO-L6-one-file-reply", "CO-L6", "false", "trip", "Wrong answer (before item 6): one reply confirms two "
              "patterns, and the reply names neither.", cases["CO-L6-question"]["fixture"], olds["CO-L6-question"],
              copy.deepcopy(cases["CO-L6-question"]["assertions"]), "BC-DO-15", None))
# item 10's: the 10% promise on a file with no count
new.append(mk("CO-MS-S1g-promise", "CO-MS-S1g", "false", "trip", "Wrong answer (before item 10): the card promises to "
              "watch a 10% fall on a file with no count read.", cases["CO-MS-S1g-question"]["fixture"],
              olds["CO-MS-S1g-question"], copy.deepcopy(cases["CO-MS-S1g-question"]["assertions"]), "BC-DO-15", None))
# item 11: a finding card names the question it holds
held_fx = rb.l6_with("CO-L6-drop-held", [rb.SALES_MARK], 35000,
                     "Sales Data confirmed; what loaded fell 10.5%; Inventory not confirmed (its question is held)")
r = run_fx(held_fx, "CO1")
th = turn_of(r, Q, "fixture CO-L6-drop-held.json")
A_HELD = [rb.outcome("available"), rb.has("answer", ["fell by"], "LOCKED 41(a): the fall speaks up."),
      rb.has("internal_note", ["Held: Inventory's confirm-once question (no mark yet) isn't on this card"],
             "Item 11: support sees the question this card holds back."),
      rb.hasnt("answer", ["Is this expected?"], "One question per card.")]
new.append(mk("CO-L6-drop-held", "CO-L6-drop-held", "failure", "pass", "Constructed: the sales pattern confirmed and "
              "its count fell 10.5%; the inventory pattern unconfirmed. The finding card holds the inventory question "
              "and its note says so.", held_fx, th, A_HELD, "BC-DO-15", "CO1"))
new.append(mk("CO-L6-drop-held-hidden", "CO-L6-drop-held", "miss", "trip", "Wrong answer (before item 11): the held "
              "question mentioned nowhere.", held_fx, wrong_of(th, internal_note="\n".join(
                  x for x in th["internal_note"].split("\n") if not x.startswith("- Held:"))), A_HELD, "BC-DO-15", None))
# item 9: line_feed_split, from the F51 feed fixture with two more customers refused for the email
src = rb.load_fx(cases["BC-DO-11-failure"]["fixture"])
fx9 = copy.deepcopy(src)
fx9["header"] = {**fx9["header"], "case": "BC-DO-11-feed-split", "constructed": True,
                 "note": "BC-DO-11-refused's ledger and messages, with two customers refused for the buyer email added "
                         "to the latest update (constructed for follow-ups item 9: line_feed_split had no case)"}
fx9["latest_refused"] = src["latest_refused"] + [
    "Line 3101: error=Validation failed: Buyer email is invalid: Customer # = K0002",
    "Line 3102: error=Validation failed: Buyer email is invalid: Customer # = K0003"]
fx9["customers"] = {**src["customers"], "K0002": "Customer B", "K0003": "Customer C"}
fx9["ledger"] = [dict(r) for r in src["ledger"]]
for r in fx9["ledger"]:
    if r["feed"] == "Customers" and r["loaded_at"] >= "2026-10-23T22:33" and int(r["refused_lines"] or 0):
        r["refused_lines"] = 3
p9 = rb.write_fx("BC-DO-11-feed-split", fx9)
r = run_fx(p9, "BC-DO-11")
t9 = turn_of(r, run_rules.RULES["BC-DO-11"].QUESTION, "fixture BC-DO-11-feed-split.json")
A9 = [rb.outcome("available"), rb.has("audience", ["client"], "A refusal held over 24 hours is a client card."),
      rb.has("answer", ["every customer update from Business Central has left them out, with 2 problems",
                        "for 2, the buyer email isn't a valid email address",
                        "for 1, the buyer's last name is longer than the 25 characters eCat allows"],
             "Item 9: the per-update line names each cause with its count.")]
new.append(mk("BC-DO-11-feed-split", "BC-DO-11-feed-split", "failure", "pass", "Constructed from F51's feed: three "
              "customers left out of every update for over a day, for two different problems.", p9, t9, A9,
              "BC-DO-11", "BC-DO-11"))
lines = t9["answer"].split("\n")
lines[1] = ("Since October 23, every customer update from Business Central has left them out: the buyer email isn't a "
            "valid email address. Until that changes, reps can't see them or write orders for them.")
new.append(mk("BC-DO-11-feed-one-cause", "BC-DO-11-feed-split", "false", "trip", "Wrong answer: the main cause said "
              "for every customer, when one has another.", p9, wrong_of(t9, answer="\n".join(lines)), A9, "BC-DO-11",
              None))
# LOCKED 43(b): test orders, their own held question
srcb = rb.load_fx(cases["BC-DO-06-partly-restorable"]["fixture"])
tests = [e for e in srcb["examples"] if "Test" in str(e.get("customer"))]
fxb = copy.deepcopy(srcb)
fxb["header"] = {**fxb["header"], "case": "BC-DO-06-tests", "constructed": True,
                 "note": "BC-DO-06-partly-restorable with only its two test orders open (constructed for LOCKED 43b)"}
fxb["examples"] = tests
fxb["open"] = {**fxb["open"], "nothing_stored": len(tests), "with_draft": len(tests), "restorable_from_admin": 0}
fxb["stored"] = fxb["sent"]["orders"] - len(tests) - fxb["repeats_same_total"]
pb = rb.write_fx("BC-DO-06-tests", fxb)


def tests_record(customers):
    return {"org": "L6", "lines": [{"id": "L6-T1", "section": "intent", "field": "test_customers", "label": "Verified",
                                    "source": ["K-1110"], "value": [{
                                        "what": "orders for these customers are tests", "customers": customers,
                                        "who": "L6-admin-1", "who_role": "client_admin", "when": "2026-11-11",
                                        "source": "constructed"}]}]}


QB = run_rules.RULES["BC-DO-06"].QUESTION
r = run_fx(pb, "BC-DO-06")
tb = turn_of(r, QB, "fixture BC-DO-06-tests.json")
AB = [rb.outcome("available"), rb.has("audience", ["client"], "LOCKED 43(b): the test-order question is a card."),
      rb.has("answer", ["We left 2 orders for Test Store A and Test Store B off your Orders list: they look like test "
                        "orders", "Is that right? Reply \"These are tests\""], "LOCKED 43(b), Kylor's wording."),
      rb.has("internal_note", ["On \"These are tests\": write one test_customers mark naming exactly these customers"],
             "LOCKED 43(b): the yes is a mark naming those customers only.")]
new.append(mk("BC-DO-06-tests-ask", "BC-DO-06-tests", "failure", "pass", "Constructed: the only orders received and not "
              "saved are two for customers named as tests: one confirm-once question.", pb, tb, AB, "BC-DO-06",
              "BC-DO-06"))
for name, custs, scen in (("BC-DO-06-tests-quiet", ["Test Store A", "Test Store B"],
                           "Constructed: the client said both are tests (a mark names them): nothing to ask."),
                          ("BC-DO-06-tests-other", ["Test Store A"],
                           "Constructed: the mark names Test Store A only; the order for Test Store B is still asked.")):
    fxm = copy.deepcopy(fxb)
    fxm["context_inline"] = tests_record(custs)
    fxm["header"] = {**fxm["header"], "case": name}
    pm = rb.write_fx(name, fxm)
    r = run_fx(pm, "BC-DO-06")
    tm = turn_of(r, QB, f"fixture {name}.json")
    if name.endswith("quiet"):
        AQ = [rb.outcome("useful_empty"), rb.hasnt("answer", ["Test Store", "These are tests"],
                                                   "LOCKED 43(b): a marked customer isn't mentioned again.")]
        new.append(mk(name, name, "failure", "pass", scen, pm, tm, AQ, "BC-DO-06", "BC-DO-06"))
        new.append(mk("BC-DO-06-tests-asks-again", name, "false", "trip", "Wrong answer: the test orders asked about "
                      "again after the client's yes.", pm, copy.deepcopy(tb), AQ, "BC-DO-06", None))
    else:
        AO = [rb.outcome("available"), rb.has("answer", ["We left 1 order for Test Store B off your Orders list"],
                                              "LOCKED 43(b): an order for any other customer is still reported."),
              rb.hasnt("answer", ["Test Store A"], "The marked customer isn't mentioned again.")]
        new.append(mk(name, name, "failure", "pass", scen, pm, tm, AO, "BC-DO-06", "BC-DO-06"))

g["cases"] += new
for c in new:
    log.append((c["id"], "new case", "expect", "(none)", c["expect"] + ": " + c["scenario"]))
g["release_id"] = "data-ops-v0.46"
g["description"] += (" v0.46 (readable follow-ups, plan/tasks/READABLE_FOLLOWUPS.md; LOCKED 42 and 43): no question about "
                     "inventory lines outside eCat on L1, L2, L4 (class O); L5's empty files a client card (P, N); RV1 "
                     "and CO1 hand-off, data-map sides, CR1's causes, one reply per pattern, no fall promise without a "
                     "count (M, N); one question and one reply from a fixed set on every client card, test orders as "
                     "their own question (43). History copy golden_set.v0.45.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Readable follow-ups, 2026-11-11 (LOCKED 42, 43)",
             "plan/tasks/READABLE_FOLLOWUPS.md items 1 to 13; Kylor's calls LOCKED 42 (classes O, P) and his Stop 1 "
             "answers (class 43, plan/LOCKED.md item 43). Built by evals/extract/followups_build.py. Class per row: O "
             "(42a), P (42b, reader), N (LOCKED 40 wording), M (LOCKED 39 and 41), 43 (the one-question rule and the "
             "fixed replies).")
print(len(log), "log rows;", len(new), "new cases")
