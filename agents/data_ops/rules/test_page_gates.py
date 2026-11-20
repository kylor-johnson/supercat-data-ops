"""The page gates of PLUMBING D (plan/tasks/PLUMBING.md, the orchestrator's read of Builder C's pages), each a build
failure, run on the fourteen frozen, scrubbed inputs (fixture evidence, not real-output validation):

- the face budget: each client's headline plus what its rows show unfolded is at most patterns.FACE_WORDS words
  (rules/test_face_budget.py);
- Kylor's words: no client page says any phrase of patterns.BANNED, and no row says "unless" in its reason;
- private names: the private render puts the real export type back for every exporter pseudonym, and a private page
  with a pseudonym left fails (import_account.page_gate);
- PLUMBING E's row gates (import_account.row_gate and page_gate): a Confirm row's yes is its own entry's words, never a
  generic "nothing changes" on a lost line; no empty toggle and no Notes box; a fix names only a file the client sends
  (pictures are a folder); a row SuperCat fixes asks nothing and gives no steps; every why names what a rep or the
  office sees; no hedge on the face or the why; every "N <noun>" agrees and a "same for N more" adds up.
Each rule has a seeded wrong case that must fail.

    python3 -I agents/data_ops/rules/test_page_gates.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import import_account as ia  # noqa: E402
import patterns as P  # noqa: E402
import test_face_budget  # noqa: E402


def main() -> int:
    fails, accs = [], {}
    if test_face_budget.main():
        fails.append("face budget")
    for code in ia.SIX + ia.DRAFTS:
        acc = ia.build(json.loads((ia.FIXTURES / f"{code}.json").read_text(encoding="utf-8")), ia.load_record(code))
        page = ia.page_html([acc], {}, "x", "")
        hits = ia.page_gate(page, private=False)
        if hits:
            fails.append(f"{code}: {hits}")
        for ln in acc["lines"]:
            for r in ln["rows"]:
                if " unless " in ia.face_lines(r)[0]:
                    fails.append(f"{code} {ln['file']}: a row hedges with 'unless': {r['text'][:80]!r}")
                if "drawing of the reply" in ia._row7_html(r):
                    fails.append(f"{code}: the drawing note is back")
        fails += [f"row gate: {h}" for h in ia.row_gate(acc)]
        if code == "L13":
            seeded_rows(acc, fails)
        accs[code] = acc
    seeded_replies(accs, fails)
    # seeded wrong cases: each must fail its gate
    for b in P.BANNED:
        if not ia.page_gate(f"<p>Something {b} here.</p>", private=False):
            fails.append(f"banned phrase not caught: {b!r}")
    if ia.page_gate("<p>The order didn't reach Exporter X3.</p>", private=True) == []:
        fails.append("pseudonym on a private page not caught")
    key = {"_export_types": {"X3": "Pseudoerp"}}
    fixed = ia.real_names("Orders to Exporter X3: exporter X3 answered; X3 is down.", key)
    if fixed != "Orders to Pseudoerp: Pseudoerp answered; Pseudoerp is down." or ia.page_gate(fixed, private=True):
        fails.append(f"real_names: {fixed!r}")
    over = {"headline": [{"text": "word " * (P.FACE_WORDS + 1)}], "lines": []}
    if ia.face_words(over)[0] <= P.FACE_WORDS:
        fails.append("an over-budget face is not caught")
    for page, what in (("<details><summary>Why</summary></details>", "an empty toggle"),
                       ("<p>Notes: ________</p>", "a Notes box")):
        if not ia.page_gate(page, private=False):
            fails.append(f"{what} not caught")
    for text, what in (("Reps sent 1 orders from their iPads.", "1 orders"), ("and all 2 are saved", "all 2"),
                       ("The same for 23 more lines: Q-1, Q-2 and 2 more.", "a same-for that doesn't add up"),
                       ("9 order and 2 quote", "a plural count in the singular")):
        if not ia.count_hits(text):
            fails.append(f"count gate: {what} not caught")
    for f in fails:
        print("PAGE GATES FAIL: " + f)
    print(f"PAGE GATES: {'FAIL' if fails else 'PASS'} (face budget {P.FACE_WORDS}, {len(P.BANNED)} flagged phrases, "
          f"private names, PLUMBING E row gates, Kylor's Nov 20 rules 1 to 9 and one answer per row with {SEEDED} seeded "
          f"wrong cases)")
    return 1 if fails else 0


def seeded_rows(acc: dict, fails: list) -> None:
    """Seed one wrong row per PLUMBING E rule into a copy of a real page; each must fail row_gate."""
    import copy
    ln = next(x for x in acc["lines"] if any(r["kind"] == "confirm" and r.get("entry") for r in x["rows"]))
    good = next(r for r in ln["rows"] if r["kind"] == "confirm" and r.get("entry"))
    seeds = {
        "a hedge on the face": good["text"].replace("\n", " It may be fine.\n", 1),
        "a why with no rep": "\n".join(x if not x.startswith("Why it matters:") else "Why it matters: The code is in "
                                        "the file twice." for x in good["text"].split("\n")),
        "a file the client doesn't send": good["text"] + "\n1. Correct it in the pictures file.",
        "a count that disagrees": good["text"] + "\nThe same for 23 more lines: Q-1, Q-2 and 2 more.",
    }
    for what, text in seeds.items():
        bad = copy.deepcopy(acc)
        row = next(r for x in bad["lines"] for r in x["rows"] if r["text"] == good["text"])
        row["text"] = text
        row["face"] = list(range(len(text.split("\n"))))
        if not ia.row_gate(bad):
            fails.append(f"row gate: {what} not caught")
    bad = copy.deepcopy(acc)  # a generic yes: the row's one answer list starts with words that aren't its own
    row = next(r for x in bad["lines"] for r in x["rows"] if r["text"] == good["text"])
    row["yes"] = "Yes, this is right as it is. Nothing changes on the iPads."
    row["reply"][0]["text"] = row["yes"]
    if not ia.row_gate(bad):
        fails.append("row gate: a generic yes not caught")
    bad = copy.deepcopy(acc)
    row = next(r for x in bad["lines"] for r in x["rows"] if r["text"] == good["text"])
    row["kind"] = "supercat"
    if not ia.row_gate(bad):
        fails.append("row gate: a SuperCat row with yes and no boxes not caught")


SEEDED = 0


def _row(accs, code, pred):
    """The (line, row) of a fixture page whose row passes pred."""
    codes = [code] if code else sorted(accs)  # None: the first fixture page that has such a row
    return next((ln, r) for c in codes for ln in accs[c]["lines"] for r in ln["rows"] if pred(ln, r))


def seeded_replies(accs: dict, fails: list) -> None:
    """Kylor's rules of 2026-11-20 (rounds 1 and 2), each with seeded wrong cases cut from a real fixture row: each must
    fail import_account.reply_gate, and the real row must pass it."""
    import copy
    global SEEDED
    cases = []

    def case(what, code, pred, bend):
        ln, r = _row(accs, code, pred)
        if ia.reply_gate(ln, r):
            fails.append(f"seeded {what}: the real row already fails: {ia.reply_gate(ln, r)}")
            return
        ln2, r2 = copy.deepcopy(ln), copy.deepcopy(r)
        bend(ln2, r2)
        cases.append(what)
        if not ia.reply_gate(ln2, r2):
            fails.append(f"seeded wrong case not caught: {what}")

    pic = lambda ln, r: r.get("pattern") in ("row.no_picture", "row.pic_unnamed", "row.pic_named")  # noqa: E731
    # rule 1: a description on the face
    case("rule 1: a product's description on the face", "L7", pic,
         lambda ln, r: r.update(text=r["text"].replace(r["records"]["all"][0], '"Aspen End Table" (' +
                                                         r["records"]["all"][0] + ")", 1)))
    case("rule 1: a description read for the toggle shown on the face", "L4",
         lambda ln, r: r.get("pattern") == "row.no_story" and (r.get("records") or {}).get("names"),
         lambda ln, r: r.update(text=r["text"].split("\n")[0] + " " + next(iter(r["records"]["names"].values())) +
                                "\n" + "\n".join(r["text"].split("\n")[1:])))
    # rule 2: the fix against the file's own history
    auto = lambda ln, r: r.get("fix_mode") == "auto"  # noqa: E731
    manual = lambda ln, r: r.get("fix_mode") == "manual"  # noqa: E731
    case("rule 2: a scheduled file told to send the file again", "L6", auto,
         lambda ln, r: r.update(fix_mode="manual"))
    case("rule 2: a manual file told its system overwrites it", "L9", manual,
         lambda ln, r: r.update(fix_mode="auto"))
    case("rule 2: a scheduled file's fix that isn't in the client's system", "L6", auto,
         lambda ln, r: r.update(text=r["text"].replace("overwritten by the next file", "brought in")))
    case("rule 2: a value box on a scheduled file", "L6", auto,
         lambda ln, r: r["reply"].append({"kind": "value", "text": "Fix it for me:", "value": "", "key": "value"}))
    # rule 3: every row can be answered
    case("rule 3: a row with no answer", "L2", lambda ln, r: r["kind"] == "attention", lambda ln, r: r.update(reply=[]))
    case("rule 3: an attention row nothing stops flagging", "L1", lambda ln, r: r["kind"] == "attention",
         lambda ln, r: r.update(reply=[o for o in r["reply"] if o["key"] != "right" and not
                                       o["key"].startswith(("check:", "bulk:remove"))]))
    case("rule 3: a check step with no box", "L5", lambda ln, r: any(o["key"] == "check:in" for o in r["reply"]),
         lambda ln, r: r.update(reply=[o for o in r["reply"] if not o["key"].startswith("check:")]))
    case("rule 3: a list with no answer for all of it", "L2",
         lambda ln, r: r["kind"] == "attention" and (r.get("records") or {}).get("n", 0) > 1,
         lambda ln, r: r.update(reply=[o for o in r["reply"] if not o["key"].startswith("bulk:")]))
    case("rule 3: a SuperCat row with an answer", "L7", lambda ln, r: r["kind"] == "supercat",
         lambda ln, r: r.update(reply=[{"kind": "radio", "text": "x", "value": None, "key": "self"}]))
    case("rule 3: no 'I'll fix it in my system' on a scheduled file", "L13", auto,
         lambda ln, r: r.update(reply=[o for o in r["reply"] if o["key"] != "self"]))
    # rule 5: every record in the toggle
    case("rule 5: 'and N more' with no list", "L11", pic,
         lambda ln, r: r.update(details=[d for d in r["details"] if not d.get("pattern", "").startswith("rec.")]))
    case("rule 5: a list that is short of its count", "L5", pic,
         lambda ln, r: [d.update(items=d["items"] - 1) for d in r["details"] if d.get("pattern") == "rec.all"])
    some = next(c for c in accs if any(d.get("pattern") == "rec.some" for ln in accs[c]["lines"] for r in ln["rows"]
                                           for d in r.get("details") or []))
    case("rule 5: a part list that doesn't say so", some,
         lambda ln, r: any(d.get("pattern") == "rec.some" for d in r.get("details") or []),
         lambda ln, r: [d.update(short=0) for d in r["details"] if d.get("pattern") == "rec.some"])
    # rule 6: the backlog table
    roll = lambda ln, r: r.get("pattern") == "row.rollup"  # noqa: E731
    case("rule 6: a backlog with no table", "L2", roll,
         lambda ln, r: r.update(text="\n".join(x for x in r["text"].split("\n") if not x.startswith("| "))))
    case("rule 6: a table row with no what-to-do", "L7", roll,
         lambda ln, r: r.update(text=re.sub(r"(?m)^(\| [^|]+ \| [^|]+ \| ).*$", r"\1 ", r["text"], count=1)))
    case("rule 6: table counts that don't add up", "L2", roll,
         lambda ln, r: r.update(text=r["text"].replace("| 5 orders |", "| 6 orders |", 1)))
    # rule 8: the setting that solves it
    lim = lambda ln, r: r.get("entry") == "picture_limit"  # noqa: E731
    case("rule 8: the picture setting not offered", "L11", lim,
         lambda ln, r: r.update(reply=[o for o in r["reply"] if not o["key"].startswith("setting:")]))
    # rule 9: option groups in plain words
    grp = lambda ln, r: str(r.get("entry") or "").startswith("option_group")  # noqa: E731
    case("rule 9: an option group row with no codes box", "L10", grp,
         lambda ln, r: r.update(reply=[o for o in r["reply"] if not o["key"].startswith("codes:")]))
    case("rule 9: an option group row that doesn't say what one is", "L13", grp,
         lambda ln, r: r.update(text=r["text"].replace(ia.OPTION_GROUP_WHAT, "The group")))
    # round 2 (2026-11-20): rules 4, 7a and 7b, and the orchestrator's read of the 11-20e pages
    conf = lambda ln, r: r["kind"] == "confirm"  # noqa: E731
    case("one answer: a second answer group drawn in the row", "L13", conf,
         lambda ln, r: r.update(text=r["text"] + "\n[ ] No, fix it:"))
    case("one answer: a refused record offered as right as it is", "L2",
         lambda ln, r: r.get("entry") == "customer_invalid",
         lambda ln, r: [o.update(text=ia.P.text("reply.right_default")) for o in r["reply"] if o["key"] == "right"])
    case("no admin terms: an option set on the face", "L10", grp,
         lambda ln, r: r.update(text=r["text"].replace("\n", " It is in OptionSet13.\n", 1)))
    case("no admin terms: the item number script on the face", "L10", grp,
         lambda ln, r: r["reply"].append({"kind": "radio", "text": "The item number script reads it.", "value": None,
                                          "key": "x"}))
    val4 = lambda ln, r: (r.get("value") or {}).get("found") and r["kind"] != "supercat"  # noqa: E731
    case("rule 4: the failing value read but not on the face", "L6", val4,
         lambda ln, r: r.update(face=[i for i, x in enumerate(r["text"].split("\n"))
                                     if i in r["face"] and r["value"]["shown"] not in x]))
    cut = lambda ln, r: r.get("entry") == "product_text_cut" and any(o["key"] == "value" and o.get("value")  # noqa
                                                                     for o in r.get("reply") or [])
    case("rule 4: a box filled with a guess, not the mechanical fix", "L11", cut,
         lambda ln, r: [o.update(value="Something shorter") for o in r["reply"] if o["key"] == "value"])
    case("rule 4: a box filled past the limit", "L11", cut,
         lambda ln, r: [o.update(value=r["value"]["full"]) for o in r["reply"] if o["key"] == "value"])
    un = lambda ln, r: r.get("pattern") == "row.pic_unnamed"  # noqa: E731
    case("rule 7a: name the pictures the way a file that names none names them", "L12", un,
         lambda ln, r: r.update(text=r["text"] + "\n4. Upload them, each named the way the products file names it."))
    ren = lambda ln, r: r.get("pattern") == "row.pic_named" and (r.get("pictures") or {}).get("proposals")  # noqa
    case("rule 7a: renames proposed with an empty box", "L11", ren,
         lambda ln, r: [o.update(value="") for o in r["reply"] if o["key"] == "rename"])
    lk = lambda ln, r: r.get("pattern") == "row.pic_unnamed" and not (r.get("reply_src") or {}).get("link")  # noqa
    case("rule 7a: a link-named products file told to upload to the FTP folder", None, lk,
         lambda ln, r: (r["reply_src"].update(link=True),
                        r.update(text=r["text"] + "\n4. Upload a picture for each to the FTP pictures folder.")))
    lf = lambda ln, r: r.get("pattern", "").startswith("row.pic")  # noqa: E731
    case("rule 7a: upload a .failed file again", None, lf,
         lambda ln, r: r.update(text=r["text"] + "\n2. Upload 33729-015_L2.jpg.failed again."))
    anyrow = lambda ln, r: r.get("fix_mode") == "auto"  # noqa: E731
    case("rule 2: the client's system named with its trailing clause", None, anyrow,
         lambda ln, r: r.update(text=r["text"] + "\nMake the change in your catalog API, with the price list merged in."))
    fam_ = lambda ln, r: (r.get("pictures") or {}).get("families")  # noqa: E731
    case("rule 7b: versions found and not said", "L10", fam_,
         lambda ln, r: r.update(text="\n".join(x for x in r["text"].split("\n") if " version" not in x)))
    # the drawing sends nothing: a form, a button or a live control fails the page
    for page, what in (("<form action='x'><input type='text' disabled></form>", "a form"),
                       ("<input type='checkbox'>", "a live control"), ("<button>Send</button>", "a button")):
        cases.append(what)
        if not ia.page_gate(page, private=False):
            fails.append(f"seeded wrong case not caught: {what}")
    SEEDED = len(cases)


if __name__ == "__main__":
    sys.exit(main())
