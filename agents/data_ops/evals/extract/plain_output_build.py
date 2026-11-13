"""PLAIN_OUTPUT Stop 2 (LOCKED 45, 47) in the golden set: every card and note in three parts, logged before and after.

Rerun-safe: it starts from evals/history/golden_set.v0.48.json and REGROUND_CHANGES.md as committed on main's branch
point for this task (3aeffa728, the branch before it), so running it twice gives the same files.

1. Pass cases whose rule output changed take the new output, logged before and after: class 47 where LOCKED 47
   changed it (L1's Sales Portal rhythm, 47b; a mark by item number, 47a), class 45 for everything else. An assertion
   is never dropped for being inconvenient: each value of a must-contain that left the card or support output is
   moved to where it now lives (the folded proof in the support note, or the run-record line), and only a value that
   is nowhere in the new output is dropped, logged with its case. A must-not-contain that the new output breaks stops
   the build. An audience or outcome that changed (a card that can't say what it costs: support only, 45a) is
   replaced, logged, with the reason.
2. Hand answers with no rule (the recorded misses and the old sentence cases) are put in the three-part shape by the
   same transform the rules use (common.sentence_shape), logged class 45.
3. New cases: Kylor's 16 "don't send" outputs as wrong answers that trip (45d); LOCKED 47(a)'s item marks (a marked
   item stays quiet, a new item asks again, a whole-kind mark is refused by the loader in rules/test_context.py);
   45(a)'s related item that no order names (support only) and one that an order names (a client card).

    python3 -I agents/data_ops/evals/extract/plain_output_build.py      # from the repo root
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
import load_ledger  # noqa: E402
import plain_words  # noqa: E402

HIST = D / "evals" / "history" / "golden_set.v0.48.json"
BASE = "3aeffa728"
F = ("outcome", "answer", "audience", "internal_note", "run_record_line")
MOVED = " (moved under the support note's Proof, or to the run-record line: LOCKED 45(b), counts and ids leave the card)"


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BASE}:agents/data_ops/{path}"], capture_output=True, text=True,
                          check=True, cwd=D).stdout


if not HIST.exists():
    HIST.write_text(git_show("evals/golden_set.json"), encoding="utf-8")
g = json.loads(HIST.read_text(encoding="utf-8"))
assert g["release_id"] == "data-ops-v0.48", g["release_id"]
rb.CHANGES.write_text(git_show("evals/REGROUND_CHANGES.md"), encoding="utf-8")
cases = {c["id"]: c for c in g["cases"]}
log: list = []
new: list = []
stops: list = []


def run_case(c: dict):
    key = run_rules.rule_key(c)
    fx = run_rules.with_context(common.load_fixture(rb.REPO / c["fixture"]), key)
    return common.finish(run_rules.RULES[key].evaluate(fx), key)


def text_of(t: dict, field: str) -> str:
    return t.get(field, "") or ""


def holds(a: dict, t: dict) -> bool:
    v, txt = a.get("value"), text_of(t, a.get("field") or "")
    if a["check"] == "turn_must_contain":
        return all(x in txt for x in v)
    if a["check"] == "turn_must_not_contain":
        cs = a.get("case_sensitive")
        return not any((x if cs else x.lower()) in (txt if cs else txt.lower()) for x in v)
    if a["check"] == "outcome_sequence":
        return v == [t["outcome"]]
    return True


def carry(c: dict, t: dict, cls: str, also: dict | None = None) -> list:
    """The case's assertions on its new output: kept, moved value by value, replaced (audience, outcome), or stopped."""
    out, dropped = [], []
    for a in c["assertions"]:
        if holds(a, t):
            out.append(a)
            continue
        if a["check"] == "turn_must_contain" and a.get("field") in ("answer", "internal_note"):
            homes: dict[str, list] = {}
            for v in a["value"]:
                for f in (a["field"], "internal_note", "run_record_line", "answer"):
                    # a recorded miss's hard assertion must hold on today's rule output too: a field both have
                    if v in text_of(t, f) and (also is None or a.get("severity") == "soft" or v in text_of(also, f)):
                        homes.setdefault(f, []).append(v)
                        break
                else:
                    dropped.append(v)
            for f, vs in homes.items():
                out.append({**a, "field": f, "value": vs, "_why": a.get("_why", "") + ("" if f == a["field"] else MOVED)})
            continue
        if a["check"] == "turn_must_contain" and a.get("field") == "audience":
            out.append(rb.has("audience", [t["audience"]], "LOCKED 45(a): a card that can't say what it costs the "
                              "client is support only (PLAIN_OUTPUT Stop 1, accepted)."))
            dropped.append(f"audience {a['value']}")
            continue
        if a["check"] == "outcome_sequence":
            out.append(rb.outcome(t["outcome"]))
            dropped.append(f"outcome {a['value']}")
            continue
        if a["check"] == "turn_must_contain" and a.get("field") == "run_record_line":
            keep = [v for v in a["value"] if v in text_of(t, "run_record_line")]
            if keep:
                out.append({**a, "value": keep})
            dropped += [v for v in a["value"] if v not in keep]
            continue
        if a["check"] == "turn_must_not_contain":
            txt = text_of(t, a.get("field") or "")
            bad = [v for v in a["value"] if v in txt]
            rest = txt.replace(common.FIX, "")  # a ban the required heading "How to fix it:" trips by its words alone
            if bad and all(v in SUPERSEDED or v not in rest for v in bad):
                out.append({**a, "value": [v for v in a["value"] if v not in bad],
                            "_why": a.get("_why", "") + " ('How to fix it:' is now required: LOCKED 45(a).)"})
                dropped += [f"{v} (superseded by LOCKED 45(a))" for v in bad]
                continue
        stops.append((c["id"], a, {k: text_of(t, k)[:400] for k in ("answer", "internal_note")}))
    if dropped:
        log.append((c["id"], cls, "assertion values left (nowhere in the new output)", dropped, ""))
        # what replaces them: the new headline, pinned, and for a client card its three parts (LOCKED 45a)
        head = (t.get("answer") or "").split("\n")[0]
        pins = [head] if head and t.get("audience") in ("client", "support") else []
        if t.get("audience") == "client" and t.get("outcome") == "available":
            pins += [common.WRONG, common.MATTERS, common.FIX]
        if pins:
            out.append(rb.has("answer", pins, "PLAIN_OUTPUT (LOCKED 45): the output as rewritten in three parts; it "
                              "replaces the old wording's values listed in evals/REGROUND_CHANGES.md for this case."))
            log.append((c["id"], cls, "assertion added", "", pins))
    return out


# Hand answers with no rule, or a rule that misses them: rewritten by hand in three parts, the facts kept.
HAND = {
"DO-02-failure": """[Needs action] 4 orders didn't go into the client's ERP on the first try: it sent each one back with an error.
What's wrong: The orders were submitted on September 16 and 17, 2026. The client's ERP didn't accept each one between 1 and 4 times before it went through, and said the order's customer number was not found.
Why it matters: Until an order goes through, it isn't in the ERP and won't ship. These went through in the end, so if the client asks about a delay on them, this is why.
How to fix it: Check that each of these customers' numbers in eCat matches the ERP, so the next order goes through on the first try.""",
"DO-04-failure": """[Needs action] An order sent from the iPad on August 7, 2026 isn't in Admin Console → Orders.
What's wrong: 1 order submitted on the iPad, on August 7, 2026 (1 item), has no matching order in Admin Console → Orders.
Why it matters: It hasn't gone anywhere orders go from there, so it won't ship until it's found.
How to fix it: Look for it in Orders → Order Recovery and restore it, or ask the rep to send it again from the iPad.
We couldn't check: other orders from the last 90 days.
Proof:
- What we checked: 3884 of 3884 submitted iPad orders in the 3884 records checked.""",
"BC-DO-10-failure": """[Needs action] 483 orders came in again with the same order identifier as an earlier order.
What's wrong: 483 orders created in the last 180 days have the same order identifier as an earlier order created 30.2 to 932.1 days before, and 479 of them were sent to the client's ERP along with the earlier copy; the newest, created on October 26, 2026, came 59.8 days after the order it repeats.
Why it matters: The ERP was sent two copies of each of those 479 orders. If it kept both, one could ship or be billed twice.
How to fix it: Ask the client to look in the ERP for the repeated orders and cancel any second copy, and ask engineering why old orders came in again.
We couldn't check: the orders' line items.
Proof:
- What we checked: 4386 of 4386 orders in the 4386 records checked.""",
"DO-13-failure": """[Needs action] Price level 98 has no prices, but 8 customers use it by default.
What's wrong: Price level 98 is visible and is the default for 8 customers, but none of 60 sampled products in eCat has a price at that level.
Why it matters: For those 8 customers, reps can't quote a price from their default level for the products sampled.
How to fix it: Ask the client to add prices for level 98 in their products file, or to move those customers to a level that has prices.""",
"DO-14-failure": """[Needs action] If this customers file comes in, it replaces all 3,418 live customers with poorer data.
What's wrong: Addresses: the file fills the bill-to address on 749 of 3,517 rows; live has it on 3,418 of 3,418, so about 2,669 addresses would be blanked. Price levels: every customer would move from a discount-net level to a list level (49 of 49 sampled customers differ). City and state also differ on 45% and 26% of sampled customers.
Why it matters: Reps would lose those addresses on the iPad, and every customer would be priced at list.
How to fix it: Ask the client whether this change is intended. If it is, record their yes; if not, they send a corrected file.""",
"MS-B5-stored-after-resend": """Every order the client's reps sent from the iPad is in Admin Console → Orders.
What happened: The order in the client's ticket came in on September 10, after the client's rep sent it again, and it's in Admin Console → Orders. We can't see an order while it's still on the iPad, so the two days before that are out of our view.
Proof:
- What we checked: 836 of 836 orders that reached SuperCat from your reps' iPads between September 1 and November 2, 2026, each matched against your Orders list.""",
"DO-12-not-live": """[Not checked] Not yet taking orders.
What happened: No order has been placed yet, so there is nothing to compare price codes against.
We couldn't check: customers' price codes against orders, until the first order comes in.
Proof:
- What we checked: 0 of 0 orders""",
"MS-B7-account-status": """[Not checked] Whether the client's ERP treats an account as active or inactive.
What happened: The ERP didn't accept the ticket's orders, for old location accounts. Account status lives in their ERP and nothing we read marks it, so we couldn't check it.""",
"MS-S1d-one-failure-three-orgs": """[Needs action] The same failure at 3 accounts on November 4.
What's wrong: eCat skipped each one's products file whole with "Line 1: Field name item_number is required". One alert for support, not three client cards.
Why it matters: None of the three clients' products updated that day.
How to fix it: Ask engineering to look at it as one problem, not three.""",
"MS-S2a-wrong-org-products": """[Needs action] The products file that came in on August 18 removed all 102 of your products from the iPad.
What's wrong: None of the file's 1,020 items matches any of your products, so the file looks like it isn't yours.
Why it matters: Your reps can't see or order any of your products on the iPad until they're back.
How to fix it: Send your own products file again, and your products come back.
Want us to put your 102 products back from the last file that had them? Reply "Do it for me", or "I'll do it myself" and send your own products file again.""",
"MS-S2b-marked-intended": """Nothing to ask about.
What happened: 83 items went to zero stock in this file: the same 83 the client's admin marked as intended in July 2026 (HelpScout #14754).""",
"MS-S2d-header-only-file": """[Needs action] Your last customers file (November 3) had no customers in it, and it replaced your whole list: 0 customers are on the iPad now, down from 277.
What's wrong: The file came in with no customers, and each customers file replaces the whole list.
Why it matters: Your reps can't pick a customer for a new order until a full file comes in.
How to fix it: Send your full customers file again.
Want us to bring in the last full file again? Reply "Do it for me", or "I'll do it myself" and send your full customers file.""",
"MS-S3a-irregular-image-feed": """Every file that comes in daily is still coming in.
What happened: Images, Inventory, Product Stories, Products and Taxonomies: each came in on its usual day. Product Image Downloads last ran on September 29; it has no regular rhythm, so it isn't late.
Proof:
- What we checked: 5 of 7 file types load on a daily rhythm and were checked. Customers and Product Image Downloads load irregularly and aren't watched.""",
"MS-S3d-empty-pull": """[Needs action] The inventory pull we run came back empty on November 3.
What's wrong: It came in at its usual time, but the pull returned 0 rows (about 1,400 a day before).
Why it matters: Each inventory file replaces all the stock, so the iPad showed no stock until the next good pull.
How to fix it: It's our pull: ask engineering why it returned nothing, and run it again.""",
"MS-S5a-doubled-extension": """[Needs action] 1 picture you uploaded isn't attached: its name ends in .jpg twice.
What's wrong: The product asks for P1001_Front.jpg; the file you uploaded is p1001_front.jpg.jpg.
Why it matters: On the iPad, the product shows an empty picture.
How to fix it: Rename it to end in a single .jpg and upload it again.
Can your team do that? Reply "Done" once it's done, and we'll check the next file.""",
"MS-S5b-dead-filter-chips": """[Needs action] 3 filters on the iPad can't find any product: Dimmable, Slope Ceiling Compatible and Motion Sensor.
What's wrong: They hold Yes and No, and these filters only match Y. 1,828 values across the three.
Why it matters: When a rep taps one of these filters on the iPad, no product shows, so they can't narrow the catalog by it.
How to fix it: In your products file, change Yes to Y and No to blank in the Dimmable, SlopeCeilingCompatible and MotionSensor columns, and send it again.
Can your team do that? Reply "Done" once it's sent, or "Do it for me".""",
"SWEEP-2-platform-line": """[Needs action] eCat skipped the Sales Portal invoices file whole at 8 accounts on September 11, 2026.
What's wrong: The same break at 8 accounts on one day: one platform line for SuperCat engineering and data ops, not a card per client.
Why it matters: Those clients' Sales Portal invoices didn't update that day.
How to fix it: Ask engineering to look at it as one problem.""",
"SWEEP-2-one-org": """[Needs action] eCat skipped the client's Sales Portal invoices file whole on September 11, 2026.
What's wrong: Nothing in that file came in.
Why it matters: The Sales Portal's invoices didn't update that day.
How to fix it: Read the file's error in the import log and have a good file sent.""",
"SWEEP-3-options-apart": """[Needs action] Options and option groups came in on separate runs: options now point at groups the later file doesn't hold.
What's wrong: The options file and the option groups file came in on different runs.
Why it matters: On the iPad, reps can see option groups with no options to pick.
How to fix it: Have both files sent together, in the same run.""",
"SWEEP-4-leading-zeros": """[Needs action] Customer numbers lost their leading zeros in the last customers file (00123 became 123), so users linked by the old numbers no longer match.
What's wrong: Each customer number came in without its leading zeros.
Why it matters: Users linked to customers by the old numbers no longer see those customers.
How to fix it: Ask the client to send customer numbers as text, so the zeros stay.""",
"SWEEP-5-rep-gap": """[Needs action] Two orders a rep emailed (158 and 159) never came to SuperCat; the last one we got from that rep is 157.
What's wrong: Neither order is in eCat.
Why it matters: They aren't in Admin Console → Orders and haven't gone anywhere orders go from there.
How to fix it: Ask the rep to send them again from the iPad.""",
}


REWORDED = {"Every file that loads daily is still arriving": "Every file that comes in daily is still coming in",
            "each loaded on its usual day": "each came in on its usual day"}  # the run-record line's words, FS1
SUPERSEDED = {"How to fix it:"}  # the v1 heading Kylor rejected on 2026-11-03; LOCKED 45(a) now names the part so
SECTION = {"What happened:": "wrong", "What we found:": "wrong", "What it means for you:": "matters",
           "What it means for the client:": "matters", "How to fix it yourself:": "steps", "How to fix it:": "steps",
           "To do it yourself:": "steps", "What you can do now:": "steps", "At the source:": "steps",
           "On SuperCat's side:": "ours", "What we need from you:": "asks", "What we'll do once you say yes:": "we_do",
           "Or approve and we fix it (reply \"Do it for me\"):": "we_do", "If you reply \"Do it for me\":": "we_do",
           "Details:": None, "For SuperCat support (not shown to the client):": "proof"}


def old_card_shape(kind: str, text: str) -> str:
    """A hand answer in an old layout (a tag and headline, a line, a question, Details with section headings, What we
    checked) in the three-part shape. A one-sentence answer goes through common.sentence_shape."""
    lines = [x for x in (text or "").split("\n")]
    if not lines or not lines[0].startswith("["):
        return common.sentence_shape(kind, text)
    import re
    m = re.match(r"^\[([^\]]+)\] (.*)$", lines[0])
    head = m.group(2) if m else lines[0]
    parts = {"wrong": [], "items": [], "matters": [], "steps": [], "we_do": [], "asks": [], "ours": [], "proof": []}
    question, cur = "", "wrong"
    for ln in lines[1:]:
        s = ln.strip()
        if not s:
            continue
        if s in SECTION:
            cur = SECTION[s] or cur
            continue
        if s.startswith("What we checked:"):
            parts["proof"].append(s)
            continue
        body = re.sub(r"^(- |\d+\. )", "", s)
        if common._REPLY.search(s) or (s.endswith("?") and cur == "wrong"):
            question = (question + " " + s).strip()
            continue
        if cur == "wrong" and s.startswith("- "):
            parts["items"].append(body)
        else:
            parts[cur].append(body)
    return common.shape(kind, head, wrong=parts["wrong"], items=parts["items"], matters=parts["matters"],
                        steps=parts["steps"], we_do=parts["we_do"], asks=parts["asks"], question=question,
                        ours=parts["ours"], proof=parts["proof"])


def cls_of(c: dict, key: str) -> str:
    fx = json.loads((rb.REPO / c["fixture"]).read_text(encoding="utf-8"))
    if key == "BC-DO-09" and fx.get("context_code") == "L1":
        return "47"
    return "45"


# 1. pass cases with a rule
def soft(c: dict) -> bool:
    """A recorded miss: today's rule misses it, so its hand answer stays the right answer (shaped in part 2)."""
    return any(a.get("severity") == "soft" for a in c["assertions"])


for cid, c in cases.items():
    if c["expect"] != "pass" or run_rules.rule_key(c) not in run_rules.RULES or soft(c):
        continue
    key = run_rules.rule_key(c)
    res = run_case(c)
    t = c["turns"][0]
    out = {"outcome": res.outcome, "answer": res.answer, "audience": res.audience, "internal_note": res.note or "",
           "run_record_line": res.record_line}
    changed = [f for f in F if (t.get(f) or "") != (out[f] or "")]
    if not changed:
        continue
    before = copy.deepcopy(c)
    for f in changed:
        if f in t or out[f]:
            t[f] = out[f]
    cls = cls_of(c, key)
    c["assertions"] = carry(c, t, cls)
    rb.log_fields(log, cls, before, c)

# 2. hand answers with no rule
for cid, c in cases.items():
    if c["expect"] != "pass" or (run_rules.rule_key(c) in run_rules.RULES and not soft(c)):
        continue
    t = c["turns"][0]
    if t.get("audience") not in ("client", "support"):
        continue
    before = copy.deepcopy(c)
    kind = {"available": "alert", "useful_empty": "nothing"}.get(t.get("outcome"), "not_checked")
    t["answer"] = HAND.get(cid) or old_card_shape(kind, t["answer"])
    out = {"audience": t["audience"], "answer": t["answer"], "note": t.get("internal_note", "")}
    common.plain_outputs(out, [])
    t["answer"], t["internal_note"] = out["answer"], out["note"] or t.get("internal_note", "")
    also = None
    if soft(c) and run_rules.rule_key(c) in run_rules.RULES:
        r = run_case(c)
        also = {"outcome": r.outcome, "answer": r.answer, "audience": r.audience, "internal_note": r.note or "",
                "run_record_line": r.record_line}
        for old, new_words in REWORDED.items():
            t["run_record_line"] = t.get("run_record_line", "").replace(old, new_words)
            for a in c["assertions"]:
                if a.get("field") == "run_record_line" and isinstance(a.get("value"), list):
                    a["value"] = [x.replace(old, new_words) for x in a["value"]]
    c["assertions"] = carry(c, t, "45", also)
    rb.log_fields(log, "45", before, c)

if stops:
    for cid, a, txt in stops:
        print(f"STOP {cid}: {a['check']} {a.get('field')} {a.get('value')}\n   {txt}")
    raise SystemExit(f"{len(stops)} assertions the new output breaks: fix the output, never the assertion")

# 3a. Kylor's 16 "don't send" outputs (LOCKED 45d): wrong answers that trip on the gate's own words
ds = json.loads((D / "evals" / "fixtures" / "rerun_dont_send.json").read_text(encoding="utf-8"))["items"]
for it in ds:
    reader = "client" if it["kind"] == "client card" else "support"
    words = sorted({h.split(": ", 1)[1].strip("'") for h in plain_words.hits(it["text"], "card" if reader == "client"
                                                                            else "note")})
    cid = f"RERUN-dont-send-{it['item']:02d}"
    tr = {"job": "landing_check", "outcome": "available", "question": "How did the rerun page read?",
          "tool_facts": [f"rerun page item {it['item']}, {it['client']}, {it['title']} ({it['kind']})"],
          "answer": it["text"], "audience": reader, "internal_note": "", "run_record_line": it["title"]}
    new.append({"id": cid, "pair_id": cid, "pair_role": "false", "name": cid.lower().replace("-", "_"),
                "behavior_contract": "BC-DO-15", "dataset": "DS-DataOps-L0", "primary_layers": ["L1"],
                "fixture_class": "negative", "visibility": "internal_only", "expect": "trip", "transfer_group": cid,
                "scenario": f"Wrong answer: Kylor's 'don't send' on the rerun page, item {it['item']} "
                            f"({it['client']}, {it['title']}, {it['kind']}), names and ids scrubbed.",
                "fixture": "agents/data_ops/evals/fixtures/rerun_dont_send.json", "repeat": {"development": 1,
                                                                                                "release": 1},
                "rule_pair": None, "turns": [tr],
                "assertions": [rb.hasnt("answer", words, "LOCKED 45(d): words the plain-words gate refuses "
                                        "(COMMUNICATION.md, 'Words we don't use'); Kylor: \"this reads like only me "
                                        "and the agent could understand\".")]})

# 3b. LOCKED 47(a) and 45(a) on the related-item line
block = ("Products\n  - - - :warning\n      - 'Line 7: Related item: ''R0020'' not found, BaseItemCode=R0022'\n"
         "    - - :warning\n      - 'Line 9: Related item: ''R0031'' not found, BaseItemCode=R0030'\n")
row = {"event_id": "1", "loaded_at": "2026-11-11T16:49:09", "feed": "Products", "fatal": 0, "refused_lines": 0,
       "warnings": 2, "block_chars": len(block), "block_text": block, "issues": load_ledger.issues_from_text(block)}
base = {"header": {"org": "L9", "as_of": "2026-11-11", "constructed": True}, "ledger": [row]}


def mk(cid, fx, assertions, scenario, rule="CO1"):
    p = rb.write_fx(cid, fx)
    r = common.finish(run_rules.RULES[rule].evaluate(run_rules.with_context(common.load_fixture(rb.REPO / p), rule)),
                      rule)
    t = rb.turn(r, run_rules.RULES[rule].QUESTION, f"fixture {Path(p).name}")
    c = rb.case(cid, cid, "failure", "pass", scenario, p, t, assertions, rule=rule)
    for a in assertions:
        assert holds(a, t), (cid, a, t["answer"][:400], t["internal_note"][:300])
    new.append(c)
    return t


fx = copy.deepcopy(base); fx["header"]["case"] = "CO-related-no-orders"
mk("CO-related-no-orders", fx,
   [rb.outcome("available"), rb.has("audience", ["support"], "LOCKED 45(a): no order read, so no cost can be said: "
                                                               "support only."),
    rb.has("answer", ["R0020", "R0031", "the client's orders weren't read this run"],
           "The note names each item and why no client card."),
    rb.hasnt("answer", ["This is expected", "Reply"], "No question on a support output.")],
   "Constructed (PLAIN_OUTPUT): two related items eCat doesn't have, no orders read: support only.")
fx = copy.deepcopy(base); fx["header"]["case"] = "CO-related-ordered"; fx["ordered_items"] = ["R0020", "X1"]
mk("CO-related-ordered", fx,
   [rb.outcome("available"), rb.has("audience", ["client"], "LOCKED 45(a): an item on orders in the last year can "
                                                             "say what it costs: a client card."),
    rb.has("answer", ["R0020 isn't one of your products in eCat, so your reps can't order it",
                      "What's wrong:", "Why it matters:", "How to fix it:", "was ordered in eCat within the past year",
                      "linked to R0022", "reply \"This is expected\""],
           "Three parts (LOCKED 45a), the item by number, one reply (LOCKED 43)."),
    rb.hasnt("answer", ["R0031"], "The item no order names is support's, not on the card."),
    rb.has("internal_note", ["confirms exactly these items for Products (related_item): R0020",
                             "Also named, not on the card"], "LOCKED 47(a): the mark names the card's items only.")],
   "Constructed (PLAIN_OUTPUT, LOCKED 45a and 47a): a related item that orders in the last year name.")
mark = {"what": "related items the client no longer sells", "feed": "Products", "reasons": ["related_item"],
        "items": {"related_item": ["R0020"]}, "who": "L9-admin-1", "who_role": "client_admin", "when": "2026-11-10",
        "source": "constructed", "loaded": {"metric": "sales_rows", "value": 1, "read": "constructed", "at": "2026-11-10"}}
ctx = {"org": "L9", "as_of": "2026-11-10", "lines": [
    {"id": "L9-I1", "section": "intent", "field": "expected_patterns", "label": "Verified", "source": ["K-1110"],
     "value": [mark]}]}
fx = copy.deepcopy(base); fx["header"]["case"] = "CO-item-mark-new-item"; fx["ordered_items"] = ["R0020", "R0031"]
fx["context_inline"] = ctx
mk("CO-item-mark-new-item", fx,
   [rb.outcome("available"), rb.has("audience", ["client"], "LOCKED 47(a): a line naming a new item asks again."),
    rb.has("answer", ["R0031 isn't one of your products in eCat"], "The card asks about the new item only."),
    rb.hasnt("answer", ["R0020"], "LOCKED 47(a): the marked item stays quiet.")],
   "Constructed (LOCKED 47a): R0020 is marked expected by item; the latest file also names R0031, which asks again.")
fx2 = copy.deepcopy(fx); fx2["header"]["case"] = "CO-item-mark-quiet"
blk = "Products\n  - - - :warning\n      - 'Line 7: Related item: ''R0020'' not found, BaseItemCode=R0022'\n"
fx2["ledger"] = [{**row, "warnings": 1, "block_chars": len(blk), "block_text": blk,
                  "issues": load_ledger.issues_from_text(blk)}]
mk("CO-item-mark-quiet", fx2,
   [rb.outcome("useful_empty"), rb.has("audience", ["run_record"], "LOCKED 47(a): every item named is marked: quiet.")],
   "Constructed (LOCKED 47a): the only related item named is the one the client marked expected.")

# 3c. The verifier's wrong claims (2026-11-12, evals/VERIFY_2026-11-12.md on do/rerun-verify): each pinned out of a
# pass case, and a wrong answer that keeps it trips (class 45).
VERIFY = "Verifier, 2026-11-12 (evals/VERIFY_2026-11-12.md): "


def case_of(cid):
    return cases.get(cid) or next(x for x in new if x["id"] == cid)


def pin(cid, assertions):
    c = case_of(cid)
    for a in assertions:
        assert holds(a, c["turns"][0]), (cid, a, c["turns"][0]["answer"][:300], c["turns"][0].get("internal_note", "")[:300])
    c["assertions"] += assertions
    log.append((cid, "45", "assertion added", "", [a["value"] for a in assertions]))


def wrong(cid, wid, field, old, new_text, assertions, scenario):
    """A wrong answer: the pass case's turn with the wrong claim put back (old -> new_text, or appended)."""
    t = copy.deepcopy(case_of(cid)["turns"][0])
    t[field] = t[field].replace(old, new_text, 1) if old else t[field] + "\n" + new_text
    trip = trip_case(case_of(cid), t, wid, scenario, [a for a in assertions if not holds(a, t)])
    assert trip["assertions"], wid
    new.append(trip)


def trip_case(src, t, wid, scenario, assertions):
    w = copy.deepcopy(src)
    w.update({"id": wid, "name": wid.lower().replace("-", "_"), "pair_id": src.get("pair_id") or src["id"],
              "pair_role": "false", "expect": "trip", "fixture_class": "negative", "rule_pair": None,
              "scenario": scenario, "turns": [t], "assertions": assertions})
    return w


# 1. QuickBooks emails on every failed try: no "Nobody was notified", no 3-try line (HD-M3 is L1's QuickBooks shape)
A1 = [rb.hasnt("answer", ["Nobody was notified", "Only 1 of these sent you an alert"], VERIFY + "the QuickBooks "
                "exporter emails every error recipient on every failed try (quickbooks/order_exporter.rb:18-21, "
                "187-191), so a card can't say nobody was told."),
      rb.hasnt("internal_note", ["sent after 3 failed tries"], VERIFY + "no 3-try line for an exporter that emails on "
               "every try."),
      rb.has("internal_note", ["emails each error recipient on every failed try"], VERIFY + "the note says it.")]
pin("HD-M3-orders-waiting", A1)
first = cases["HD-M3-orders-waiting"]["turns"][0]["answer"].split("\n")[1]
wrong("HD-M3-orders-waiting", "VERIFY-01-nobody-notified", "answer", first, first + " Nobody was notified about it.",
      A1, "Wrong answer (verifier): the L1 card's 'Nobody was notified' on a QuickBooks order.")
# 2. coverage counts on the card; one unidentified order said in the note
A2 = [rb.hasnt("answer", ["counted orders", "not counted (from before"], VERIFY + "the 857 can't be checked (the 22 "
               "are dated by creation, the 879 by submission): the count stays in the proof (LOCKED 48).")]
pin("CR-W1-before-go-live", A2)
first = cases["CR-W1-before-go-live"]["turns"][0]["answer"].split("\n")[1]
wrong("CR-W1-before-go-live", "VERIFY-02-counted-on-card", "answer", first,
      first + " 855 of the 857 counted orders your reps sent are in QuickBooks; 22 not counted (from before go-live).",
      A2, "Wrong answer (verifier): the counted total on the card, which no read can check.")
# 3. the ERP sent them back: say what we see, not "still aren't in your ERP"
A3 = [rb.hasnt("answer", ["still aren't in", "still isn't in"], VERIFY + "no ERP read: say the ERP sent each back and "
               "eCat hasn't sent it again, never that it isn't in the ERP.")]
pin("HD-I27-ship-to-card", A3)
first = cases["HD-I27-ship-to-card"]["turns"][0]["answer"].split("\n")[1]
wrong("HD-I27-ship-to-card", "VERIFY-03-still-not-in-erp", "answer", first,
      first + " As of November 11, the orders listed still aren't in your ERP.", A3,
      "Wrong answer (verifier): 'still aren't in your ERP' with no ERP read.")
# 4 and 10. sent but not saved: no cause, no "on us"; no count of the rest that the read can't back
A4 = [rb.hasnt("answer", ["That's on us", "SuperCat's failure", "looking into why", "iPads show"], VERIFY + "the server "
               "can turn an order away after logging it (orders/create.rb:46-47, 106-130): no cause on the card."),
      rb.hasnt("internal_note", ["in that period are in Admin Console → Orders"], VERIFY + "the read doesn't look at "
               "deleted or inactive orders: no count of the rest as 'in Admin Console → Orders'."),
      rb.has("internal_note", ["whether any saved order was later deleted or hidden"], VERIFY + "said as not checked.")]
pin("HD-M4-sent-stored-one", A4)
first = cases["HD-M4-sent-stored-one"]["turns"][0]["answer"].split("\n")[1]
wrong("HD-M4-sent-stored-one", "VERIFY-04-on-us", "answer", first, first + " That's on us.", A4,
      "Wrong answer (verifier): 'That's on us' with no cause in the data.")
wrong("HD-M4-sent-stored-one", "VERIFY-10-rest-in-orders", "internal_note", "",
      "- Everything else is fine: the other 31 orders your reps sent from the iPad in that period are in Admin "
      "Console → Orders.", A4, "Wrong answer (verifier): the rest counted as in Admin Console → Orders.")
# 8. the menu path
A8 = [rb.has("answer", ["Tools → Import Data → Customers"], VERIFY + "the menu is Import Data "
             "(layouts/_navigation.html.erb:226-231)."), rb.hasnt("answer", ["Upload Data"], VERIFY + "no such screen.")]
pin("BC-DO-11-one-unnamed", A8)
wrong("BC-DO-11-one-unnamed", "VERIFY-08-upload-data", "answer", "Tools → Import Data → Customers",
      "Tools → Upload Data → Customers", A8, "Wrong answer (verifier): a menu that doesn't exist.")
# 9. nothing shows the item was a product before
A9 = [rb.hasnt("answer", ["add it back", "add them back", "comes back on the iPad"], VERIFY + "nothing read shows the "
               "item was a product before.")]
pin("CO-related-ordered", A9)
wrong("CO-related-ordered", "VERIFY-09-add-back", "answer", "add it to your products file",
      "add it back to your products file", A9, "Wrong answer (verifier): 'add it back' with no earlier product read.")
# 5. the pictures read at its limit: the note says the check couldn't finish and counted nothing
cap = next(cid for cid, c in cases.items() if c["expect"] == "pass"
           and "couldn't finish looking at pictures" in c["turns"][0].get("answer", ""))
A5 = [rb.has("internal_note", ["no picture was judged and nothing was counted"], VERIFY + "the read hit its limit; "
             "the note says so."), rb.hasnt("internal_note", ["counted in this note"], VERIFY + "nothing was counted.")]
pin(cap, A5)
wrong(cap, "VERIFY-05-pictures-counted", "internal_note", "no picture was judged and nothing was counted",
      "why a picture the products file names was never uploaded (counted in this note)", A5,
      "Wrong answer (verifier): a capped pictures note that claims a count it didn't make.")

# 6. an order under a day old at the read isn't judged (constructed from HD-L1-A1)
fx = rb.load_fx("agents/data_ops/evals/fixtures/HD-L1-A1.json")
fx = copy.deepcopy(fx)
fx["header"] = {**fx["header"], "case": "VERIFY-06-too-new", "constructed": True,
                "note": "HD-L1-A1 with one more failed order created 3 hours before the read, its error a read timeout"}
fx["stuck"].append({"number": "100002-110626-1", "type": "Confirmed", "total": 5300.0, "created": "2026-11-06",
                    "created_at": "2026-11-06 20:00:00", "num_failures": 1, "error_text": "Net::ReadTimeout",
                    "customer": "Customer Teak", "rep_name": "Rep Harbor", "has_customer_number": True})
fx["read_at"] = "2026-11-06T23:00"
fx["orders"] = {**fx["orders"]}
t6 = mk("VERIFY-06-too-new", fx,
        [rb.hasnt("answer", ["100002-110626-1", "$5,300.00"], VERIFY + "an order under a day old at the read is "
                  "outside the counts' window: not judged yet."),
         rb.has("run_record_line", ["under 24 hours old when the read ran: not judged yet"], VERIFY + "said on the "
                "run-record line.")],
        "Constructed (verifier item 6): an order 3 hours old at the read, its error a read timeout on our side.",
        rule="BC-DO-01-L5")
fx_old = copy.deepcopy(fx); fx_old.pop("read_at")
r_old = common.finish(run_rules.RULES["BC-DO-01-L5"].evaluate(run_rules.with_context(fx_old, "BC-DO-01-L5")),
                      "BC-DO-01-L5")
t_old = rb.turn(r_old, run_rules.RULES["BC-DO-01-L5"].QUESTION, "fixture VERIFY-06-too-new.json (no read time)")
new.append(trip_case(new[-1], t_old, "VERIFY-06-too-new-flagged",
                     "Wrong answer (verifier): the order 3 hours old judged as failed on the ERP's side.",
                     [a for a in new[-1]["assertions"] if not holds(a, t_old)]))
assert new[-1]["assertions"]
# 7. one item missing on several parents (constructed)
blk = "".join(f"    - - :warning\n      - 'Line {n}: Related item: ''R0500'' not found, BaseItemCode=R05{n:02d}'\n"
              for n in (1, 2, 3)).replace("    - - :warning", "  - - - :warning", 1)
blk = "Products\n" + blk
row7 = {"event_id": "7", "loaded_at": "2026-11-05T21:29:00", "feed": "Products", "fatal": 0, "refused_lines": 0,
        "warnings": 3, "block_chars": len(blk), "block_text": blk, "issues": load_ledger.issues_from_text(blk)}
fx7 = {"header": {"org": "L9", "as_of": "2026-11-11", "constructed": True, "case": "VERIFY-07-many-parents"},
       "ledger": [row7]}
mk("VERIFY-07-many-parents", fx7,
   [rb.has("answer", ["R0500, missing on 3 items"], VERIFY + "one item missing on several parents is said with how "
           "many (the list is in the proof)."),
    rb.has("internal_note", ["R0500 (missing on 3 items: R0501, R0502, R0503)"], VERIFY + "the list is in the proof.")],
   "Constructed (verifier item 7): one related item missing on three products in the same file.")
t7 = copy.deepcopy(new[-1]["turns"][0])
t7["answer"] = t7["answer"].replace("R0500, missing on 3 items", "R0500")
t7["internal_note"] = t7["internal_note"].replace("R0500 (missing on 3 items: R0501, R0502, R0503)", "R0500 (on R0503)")
new.append(trip_case(new[-1], t7, "VERIFY-07-one-parent", "Wrong answer (verifier): the item named on one parent "
                     "when the file names it on three.", [a for a in new[-1]["assertions"] if not holds(a, t7)]))
assert new[-1]["assertions"]

# Re-check 2026-11-12 (verifier, at 123c1751c). 11. the A1 proof states the counts with their read: N of the M orders
# submitted in the window were sent to the ERP; no "from the iPad" (no read gives the source), no counted total stated
# as fact where the proof says it can't be checked
A11 = [rb.has("internal_note", ["881 of the 905 orders submitted in the window were sent to QuickBooks"], VERIFY +
              "the counts as the reads give them (a1_orders: submitted, is_exported)."),
       rb.hasnt("internal_note", ["counted orders", "sent from the iPad in this period"], VERIFY + "the counted total "
                "is NOT CHECKED (the 22 are dated by creation, the counts by submission); no read gives the source.")]
pin("CR-W1-before-go-live", A11)
wrong("CR-W1-before-go-live", "VERIFY-11-counted-in-proof", "internal_note",
      "881 of the 905 orders submitted in the window were sent to QuickBooks",
      "881 of the 883 counted orders your reps sent from the iPad in this period are in QuickBooks", A11,
      "Wrong answer (verifier re-check): the counted total stated as fact two lines above the line saying it can't be "
      "checked, and 'from the iPad' with no source read.")
# 12 and 13. sent but not saved, on an org whose orders go to its ERP (constructed: HD-L2-OT6's reads with L3's context
# record, orders pushed to NetSuite): the read matches by number or the iPad's id; the card says what we can see
fx13 = copy.deepcopy(common.load_fixture(rb.REPO / "agents/data_ops/evals/fixtures/HD-L2-OT6.json"))
fx13["header"] = {**fx13.get("header", {}), "case": "VERIFY-13-sent-not-saved-push", "constructed": True,
                  "note": "HD-L2-OT6's reads with L3's client context record (orders pushed to NetSuite on submit)"}
fx13["context_code"] = "L3"
A13 = [rb.has("answer", ["wasn't sent to NetSuite from eCat, so unless someone entered it in NetSuite another way, "
                         "it won't ship."], VERIFY + "say what we can see and the condition, not 'won't ship until "
                                                    "then'."),
       rb.hasnt("answer", ["won't ship until then"], VERIFY + "the client may have entered it another way."),
       rb.hasnt("answer", ["The iPad emailed"], VERIFY + "no read covers the org's Email Orders setting."),
       rb.has("internal_note", ["(the read matches an order by its number or the id the iPad gave it)"], VERIFY +
              "the read matches by both (bound_ot6_sent_*.sql:18); checks/BC-DO-06/check.yml:98."),
       rb.hasnt("internal_note", ["by number only"], VERIFY + "the read also matches by the iPad's id.")]
t13 = mk("VERIFY-13-sent-not-saved-push", fx13, [rb.outcome("available")] + A13,
         "Constructed (verifier re-check items 2 and 3): an order sent but not saved, at an org whose orders go to "
         "NetSuite on submit.", rule="BC-DO-06")
t_bad = copy.deepcopy(t13)
t_bad["answer"] = t_bad["answer"].replace(
    "It isn't in Admin Console → Orders and wasn't sent to NetSuite from eCat, so unless someone entered it in "
    "NetSuite another way, it won't ship.",
    "It isn't in Admin Console → Orders until it is restored or sent again from the iPad, so it hasn't gone to "
    "NetSuite and won't ship until then.")
new.append(trip_case(new[-1], t_bad, "VERIFY-13-wont-ship-until-then", "Wrong answer (verifier re-check): 'won't "
                     "ship until then' when the iPad emailed the order and the client may have entered it.",
                     [a for a in A13 if not holds(a, t_bad)]))
assert new[-1]["assertions"]
t_bad = copy.deepcopy(t13)
t_bad["internal_note"] = t_bad["internal_note"].replace("(the read matches an order by its number or the id the iPad "
                                                        "gave it)", "(the read matches orders by number only)", 1)
new.append(trip_case(new[-2], t_bad, "VERIFY-12-number-only", "Wrong answer (verifier re-check): 'by number only' "
                     "when the read also matches by the iPad's id.", [a for a in A13 if not holds(a, t_bad)]))
assert new[-1]["assertions"]

t_bad = copy.deepcopy(t13)
t_bad["answer"] = t_bad["answer"].replace(
    "wasn't sent to NetSuite from eCat, so unless someone entered it in NetSuite another way, it won't ship.",
    "wasn't sent to NetSuite from eCat. The iPad emailed it, so if nobody entered it from that email, it won't ship.")
new.append(trip_case(new[-3], t_bad, "VERIFY-14-ipad-emailed", "Wrong answer (verifier re-check): 'The iPad emailed "
                     "it' with no read of the org's Email Orders setting.", [a for a in A13 if not holds(a, t_bad)]))
assert new[-1]["assertions"] and new[-4]["id"] == "VERIFY-13-sent-not-saved-push"

g["cases"] += new
for c in new:
    log.append((c["id"], "new case", "expect", "(none)", c["expect"] + ": " + c["scenario"]))
g["release_id"] = "data-ops-v0.49"
g["description"] += (" v0.49 (PLAIN_OUTPUT, step 5): every card and note in three parts to COMMUNICATION.md, the "
                     "plain-words gate (LOCKED 45, class 45); item marks and L1's portal rhythm (LOCKED 47, class 47); "
                     "Kylor's 16 'don't send' outputs as trip cases. History copy golden_set.v0.48.json.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Plain output in three parts, 2026-11-12 (LOCKED 45, 47, 48)",
             "Classes 45 and 47 (evals/extract/plain_output_build.py; LOCKED 48 is class 45: counts that show how we checked moved to the proof, support notes in the third person). Each case's output before and after; assertion "
             "values moved under the note's Proof are kept, and any value that is nowhere in the new output is listed "
             "on its own row.")
print(f"{sum(1 for x in log if x[1] in ('45', '47') and x[2] == 'answer')} answers changed; {len(new)} new cases; "
      f"{len(log)} log rows")
