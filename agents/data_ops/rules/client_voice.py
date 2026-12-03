"""Client voice: a model writes each row's face from the row's facts; checks in code and a cold reader fail the build
(plan/LOCKED.md item 57; plan/tasks/CLIENT_VOICE.md, step 2). Felix's shape (ADR 007; compose_prompt.rb): the model
never types a figure, name or code. It cites the row's fact ids as {f12} and the build fills them; each choice keeps
the action key the build gave it, so wording can't change what a choice does.

Order, per page (one model call each, cached by input):
1. writer: head, where the file comes from, steps, one text per action key, in the gold rows' voice;
2. code checks: every cited id exists; no digit, code or name typed; every action worded, by the right actor; the
   never-say list; Admin Console places from the link table only; word budgets;
3. cold reader, as two admins (ten years on eCat and never touched the setup; technical, runs their own feed): from
   the face alone, what's wrong, where it comes from, what to do, who does it;
4. Felix's six communication measures (EXPERIENCE_SPEC §15) against the gold row of the same kind: average 0.8 or
   more, no zeros.
A row that fails gets one rewrite with its failures; if it fails again the build fails and names it.
Before any page: the cold reader must pass every gold row (`calibrate`), or the build stops.

Where the model runs (decided 2026-11-30 by the orchestrator, CLIENT_VOICE step 2c): the `claude` command on Kylor's
Mac (`claude -p`, his own login; no key in any file), no tools, no settings, no MCP. Every call's tokens go to the run's
voice log; a hard cap stops the build before the budget Kylor set. A rebuild of unchanged rows costs nothing (cache).
The gold rows are private (real names): rows_v2.py beside the private runs, never in the repo.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys as _sys  # noqa: E402
_sys.path.insert(0, str(HERE))
import fixed_wording as FW  # noqa: E402
import patterns as PT  # noqa: E402
PRIVATE_ROOT = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser().parent
GOLD = Path(os.environ.get("DATAOPS_GOLD", str(PRIVATE_ROOT / "gold_rows_src" / "rows_v3.py")))
MARKS = PRIVATE_ROOT / "marks"  # Kylor's marks of each frozen candidate (mark_sheet.py --import)
CACHE = PRIVATE_ROOT / "runs" / "voice_cache"
MODEL = os.environ.get("DATAOPS_VOICE_MODEL", "sonnet")
CAP_TOKENS = int(os.environ.get("DATAOPS_VOICE_CAP", "550000"))  # Kylor's budget for the build is about 0.6M
VERSION = "v2"  # part of every cache key: a prompt change re-runs every row (v2, 12-02: Kylor's marks)

PASS_AVG, MEASURES = 0.8, ("directness", "significance", "coherence", "actionability", "professional_writing",
                           "proportionate_depth")
HEAD_WORDS, SOURCE_WORDS, STEP_WORDS, CHOICE_WORDS = 45, 30, 45, 30  # one "Fix:" step (12-02)

# Admin Console places a row may name, exactly as the page's link table has them (import_account.ADMIN_LINKS).
PLACES = (
    "Admin Console → Company Settings → Administrative → Error email recipients",
    "Admin Console → Orders → Custom Fields → Warehouse",
    "Admin Console → Orders → Custom Fields",
    "Admin Console → Orders → Order Recovery",
    "Admin Console → Orders → Orders",
    "Admin Console → Customers → Customers",
    "Admin Console → Admin Reports → Images Missing from Server",
    "Admin Console → Products → Options",
    "Admin Console → Tools → Import Data → Product Stories",
)

# The never-say list: Kylor's flagged phrases (patterns.BANNED, added in check_written), self-reference (LOCKED 57(d)),
# Felix's kind (field names, internal words; CONTRACT.md "Never emit to the rep") and Kylor's wording calls.
NEVER = (
    (r"\bthis page\b", "self-reference: \"this page\""),
    (r"\b(we|us|our|I|me|my|I'll)\b", "self-reference: we / I"),
    (r"\b[A-Z][a-z]+[A-Z][A-Za-z]*(?:Code|Name|Num|Id|ID)\b|ImageFileName|DefaultPriceCode|OptionSet", "a file's field name"),
    (r"\bstor(y|ies)\b", "eCat word: story"),
    # Kylor 12-02 on Candidate 3: "what are option lists??? you mean options? option groups?": "option group" is the word
    # his admins know (their file is the option groups file); "option code" stays out
    (r"\boption codes?\b", "eCat word: option code"),
    (r"Skip Non-Confirmed", "a setting's internal name"),
    (r"\.csv\b|\bcolumn heading", "file mechanics on the face"),
    (r"\bimport log\b|\bUTC\b|\bfixture\b|\bpseudonym\b", "internal word"),
    (r"\bsince at least\b|\bthis period\b|\bas far back as\b", "Kylor: never \"since at least\" / \"this period\""),
    (r"\bfollows products\b|\bcan't see\b|\bisn't something\b", "Kylor: banned wording"),
    (r"[Ee]xporter X\d|\bX\d\b", "a pseudonym"),
    (r"\bstays? unflagged\b|\bthis is right as it is\b", "old dismissal wording (say \"Stop flagging it\")"),
    (r"\bmake the change\b(?! in)", "\"make the change\" without saying which"),
    (r"<[a-z/][^>]*>", "markup on the face"),
)
OPENERS = {"supercat": ("SuperCat",), "team": ("Your team",), "none": ("No change:", "No:")}
TOKEN = re.compile(r"\{(f\d+)\}")
STOP = re.compile(r"Stop flagging (it|them|these|this)\.$")


# ------------------------------------------------------------------------------------------------ the model


class OverBudget(RuntimeError):
    pass


class Model:
    """`claude -p` with no tools, settings or MCP; a JSON answer; cached by input; tokens counted against the cap."""

    def __init__(self, log: Path | None = None, cap: int = CAP_TOKENS, offline: bool = False):
        self.log, self.cap, self.offline, self.spent, self.calls, self.cached = log, cap, offline, 0, 0, 0
        self.biggest = 0  # the largest call so far: the cap stops a call that could cross it (12-01a ran 12k over)
        CACHE.mkdir(parents=True, exist_ok=True)

    def ask(self, system: str, prompt: str, label: str) -> dict:
        key = hashlib.sha256(f"{VERSION}\n{MODEL}\n{system}\n{prompt}".encode()).hexdigest()[:24]
        hit = CACHE / f"{key}.json"
        if hit.is_file():
            self.cached += 1
            return json.loads(hit.read_text(encoding="utf-8"))["answer"]
        if self.offline:
            raise RuntimeError(f"{label}: not in the voice cache and the build is offline")
        if self.spent >= self.cap or self.spent + self.biggest > self.cap:
            raise OverBudget(f"voice budget reached ({self.spent:,} of {self.cap:,} tokens; the largest call so far "
                             f"was {self.biggest:,}) before {label}")
        cmd = ["claude", "-p", "--system-prompt", system, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
               "--no-session-persistence", "--model", MODEL, "--output-format", "json"]
        last = None
        for _try in range(3):
            try:
                out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=600)
            except FileNotFoundError:  # Claude Code updating itself removes the command for a moment (2026-11-30)
                import time
                time.sleep(60)
                last = "the claude command was missing (an update in progress?)"
                continue
            if out.returncode != 0:
                last = f"claude exited {out.returncode}: {out.stderr[-400:]}"
                continue
            env = json.loads(out.stdout)
            u = env.get("usage") or {}
            used = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                     "cache_read_input_tokens", "output_tokens"))
            self.spent += used
            self.calls += 1
            self.biggest = max(self.biggest, used)
            if self.log:
                with self.log.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"label": label, "tokens": used, "spent": self.spent,
                                         "usd": env.get("total_cost_usd")}) + "\n")
            try:
                answer = parse_json(env.get("result") or "")
            except ValueError as ex:
                last = f"{label}: answer not JSON ({ex})"
                continue
            hit.write_text(json.dumps({"label": label, "answer": answer}, indent=1), encoding="utf-8")
            return answer
        raise RuntimeError(last or f"{label}: no answer")


def parse_json(text: str):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    i = min([x for x in (t.find("{"), t.find("[")) if x >= 0], default=-1)
    if i < 0:
        raise ValueError("no JSON in the answer")
    return json.JSONDecoder().raw_decode(t[i:])[0]


# ------------------------------------------------------------------------------------------------ the row's facts

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")


def show(value, metric: str, as_of: str) -> str:
    """A fact as the page prints it: a date as "June 25" (with its year when not the page's), a count with commas, an
    amount without .00."""
    v = str(value)
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return f"{MONTHS[mo - 1]} {d}" + ("" if str(y) == as_of[:4] else f", {y}")
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    if re.fullmatch(r"\$[\d,]+\.00", v):
        return v[:-3]
    return v


def _cites(x) -> list[str]:
    return list(x.get("cites") or []) if isinstance(x, dict) else []


def sheet(acc: dict, line: dict, r: dict, fix_names=lambda s: s) -> dict:
    """The facts a row may cite: {id: {"show": printed value, "what": kind and metric}}. From the row's own cites,
    its details' and its line's (the line's last update, its rhythm)."""
    fv = acc.get("fact_values") or {}
    ids = list(dict.fromkeys(_cites(r) + list(r.get("again_cites") or []) + [c for d in r.get("details") or [] for c in _cites(d)]
                             + [c for s in line.get("said") or [] for c in _cites(s)]
                             + [c for s in line.get("details") or [] for c in _cites(s)]))
    out = {}
    for fid in ids:
        f = fv.get(fid)
        if not f or f["metric"] in ("code_behavior", "known", "rhythm") or (isinstance(f["value"], str)
                                                                             and len(f["value"]) > 120):
            continue  # server-code notes and record lines are support's, not the client's face
        out[fid] = {"show": fix_names(show(f["value"], f["metric"], acc["as_of"])),
                    "what": f"{f['kind']} {f['metric']}"}
    return out


def fill(text: str, facts: dict) -> str:
    text = re.sub(r"</?a>", "", text)  # the gold rows' link marker: the page links every place itself
    return TOKEN.sub(lambda m: facts[m.group(1)]["show"] if m.group(1) in facts else m.group(0), text)


# ------------------------------------------------------------------------------------------------ where it comes from

SYSTEMS = ["QuickBooks", "Infor", "NetSuite", "Business Central", "SAP", "Acumatica", "Sage", "Epicor"]  # plus the
# custom exporters' real names, added at run time from the private key (never in the repo)


def source_of(line: dict, acc: dict, fix_names=lambda s: s) -> dict:
    """How a row's file arrives (Kylor's second read, LOCKED 57(e)), from the file's own history and the context
    record's sender line, never guessed: by_hand, your_system, supercat_pull, supercat_built, pictures, orders,
    stopped, setting. "who_known": the client is named as the sender only where the record says so."""
    sender = fix_names(line.get("sender") or "")
    rhythm, cad = line.get("rhythm") or "", line.get("cadence") or {}
    sys_ = next((s for s in SYSTEMS if s.lower() in sender.lower()), "")
    if line["direction"] == "out":
        if line["file"] == "Error emails":
            return {"kind": "setting", "sys": "", "note": sender}
        erp = fix_names(line["file"].replace("Orders to ", "")) if line["file"].startswith("Orders to ") else ""
        return {"kind": "orders", "sys": erp, "note": sender}
    if line["file"] in ("Pictures", "Option pictures"):
        ours = "SuperCat uploads" in sender
        return {"kind": "pictures", "uploaded_by": "SuperCat" if ours else
                "your team sends them to SuperCat, or uploads them to SuperCat's FTP site itself",
                "names_from": _products_source(acc, fix_names), "note": sender}
    if rhythm == "by_hand" and re.search(r"until|stopped", sender):
        return {"kind": "stopped", "sys": "", "who_known": False, "note": sender}
    if "SuperCat builds" in sender or "SuperCat brings in" in sender:
        return {"kind": "supercat_built", "sys": "", "note": sender}
    if "SuperCat's job" in sender or "pulled from" in sender or "SuperCat pull" in sender:
        return {"kind": "supercat_pull", "sys": sys_ or ("your catalog system" if "catalog" in sender else "your system"),
                "rhythm": _rhythm(cad), "note": sender}
    if rhythm == "automated" or cad.get("kind") == "scheduled":
        return {"kind": "your_system", "sys": "your ERP" if "ERP" in sender else "your system",
                "rhythm": _rhythm(cad), "who_known": False, "note": sender}
    if rhythm == "set_at_setup":
        return {"kind": "setup", "note": sender}
    who = bool(re.search(r"the client sends|the client, by|the client, when", sender))
    return {"kind": "by_hand", "who_known": who, "note": sender}


def _rhythm(cad: dict) -> str:
    every = cad.get("every")
    return {"day": "every day", "week": "every week", "many": "several times a day"}.get(every, "on a schedule")


def _products_source(acc: dict, fix_names) -> str:
    p = next((ln for ln in acc["lines"] if ln["file"] == "Products"), None)
    if not p:
        return "the product list"
    s = source_of(p, acc, fix_names)
    return {"by_hand": "the product list, uploaded by hand", "supercat_built": "the product list SuperCat makes from "
            "your spreadsheet", "supercat_pull": f"the product list SuperCat pulls from {s.get('sys')}",
            "your_system": f"the product list that comes in on its own from {s.get('sys')}"}.get(s["kind"], "the product list")


# ------------------------------------------------------------------------------------------------ what each actor can do

# Order fields the Admin Console order page shows but can't change: its additional fields (warehouse, promo code; the
# edit form has no field for them: app/views/orders/_form_order_info1_v2.html.erb:120-127 shows them read-only).
NOT_EDITABLE = re.compile(r"\b(promo code|warehouse)\b", re.I)


def actor_of(key: str, text: str) -> str:
    if key == "right" or text.startswith("No change"):
        return "none"
    return "supercat" if text.startswith("SuperCat") else "team"


def actions(line: dict, r: dict, src: dict) -> list[dict]:
    """The row's choices, from the build's answer list (what each choice does stays the build's), made doable and short
    by rules that hold for every client (Kylor, 2026-11-30): one "No change" (already done, not real or not needed are
    one choice); no "your team" choice the Admin Console can't do; "SuperCat finds out what sends it" where a file comes
    on its own and no one knows what sends it; pictures SuperCat uploads come to SuperCat as a file; at most four."""
    out, nones = [], []
    for o in r.get("reply") or []:
        key, text = o["key"], o["text"]
        if key in ("check:in", "check:real", "right", "bulk:right", "bulk:remove") or text.startswith("No change"):
            nones.append(text)
            continue
        if key == "self" and line["direction"] == "out" and (r.get("pattern") == "row.warehouse" or NOT_EDITABLE.search(
                " ".join(str(x.get("value") or "") for x in (r.get("reply_src") or {}).get("replies") or []))):
            continue  # the Admin Console shows that field on the order but can't change it
        if key == "self" and src.get("kind") == "pictures" and src.get("uploaded_by") == "SuperCat" \
                and r.get("pattern") == "row.pic_left":
            out.append({"key": "send", "kind": "file", "actor": "team", "value": None,
                        "does": "Your team sends SuperCat a fresh copy of the picture; SuperCat uploads it."})
            continue
        if key == "bulk:value" or (key == "value" and any(x["key"] == "send" for x in r.get("reply") or [])
                                   and (r.get("records") or {}).get("n", 1) > 1):
            continue  # a list's values come as one file, not one box for many values
        kind = o["kind"]
        if key == "rename":  # SuperCat renames what Details lists: nothing for the client to type
            kind = "radio"
        if key == "value" and r.get("pattern") in ("row.no_customer_number", "row.rollup") \
                and "customer number" in (r.get("text") or ""):  # the ERP has no number yet: no box to fill
            kind, text = "radio", "SuperCat puts the customer number on the order and sends it again, once the " \
                "customer is set up in the ERP and has come into eCat."
        if key.startswith("codes:") and key != "codes:add" and any(x["key"] == "send" for x in r.get("reply") or []):
            continue  # one attachment for all the lists, not a box per list
        out.append({"key": key, "kind": kind, "actor": actor_of(key, text), "value": o.get("value") if kind != "radio"
                    else None, "does": text})
    # a picture row whose fix has two parts (rename or name the ones eCat has, upload the rest): the part every answer
    # needs rides on each upload choice, not a choice of its own the client would have to pick instead (L5 and
    # L3, 2026-12-01; the gold row joins them: "SuperCat renames the 3 and uploads the 14 you send")
    part = [a for a in out if a["key"] in ("rename", "name")]
    ups = [a for a in out if a["key"] in ("self", "send")]
    if part and ups and r.get("pattern") in ("row.pic_named", "row.pic_unnamed"):
        for a in ups:
            a["does"] = a["does"].rstrip(". ") + ". Also: " + " ".join(x["does"] for x in part)
        out = [a for a in out if a not in part]
    if out and r.get("pattern") == "row.stuck" and any("blank to clear" in str(x.get("value") or "")
                                                       for x in (r.get("reply_src") or {}).get("replies") or []):
        out.append({"key": "clear", "kind": "radio", "actor": "supercat", "value": None,
                    "does": "SuperCat removes the value from the order and sends it again."})
    # only for a file that stopped: who sends a working feed doesn't matter, fixing the value at the source fixes it
    # (Kylor, 12-02, on L6 and L8: "if the integration works and they just fix the email in their source data, that
    # will fix it moving forward")
    if src.get("kind") == "stopped" and not src.get("who_known") and line["direction"] == "in":
        out.append({"key": "find_out", "kind": "radio", "actor": "supercat", "value": None,
                    "does": "SuperCat finds out what sends this file and tells your team where to change it."})
    if True:  # every row ends with one "No change" (the gold rows; Kylor's dismissal wording, LOCKED 57(d))
        out.append({"key": "right", "kind": "radio", "actor": "none", "value": None, "does": " / ".join(nones) or
                    "No change: it is right as it is."})
    # at most four: up to two SuperCat choices, then "send SuperCat a file" (Kylor's round 2 rule), then one more of
    # the team's, and the one "No change"
    sup = [a for a in out if a["actor"] == "supercat"][:2]
    team = [a for a in out if a["actor"] == "team"]
    team = ([a for a in team if a["key"] == "send"] + [a for a in team if a["key"] != "send"])[:max(1, 3 - len(sup))]
    keep = sup + team + [a for a in out if a["actor"] == "none"][:1]
    return sorted(keep, key=lambda a: out.index(a))


# ------------------------------------------------------------------------------------------------ gold rows


def gold() -> dict:
    spec = importlib.util.spec_from_file_location("rows_gold", GOLD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {"rows": mod.ROWS, "rules": mod.RULES, "by_source": mod.FIX_BY_SOURCE}


def gold_kind(line: dict, r: dict, src: dict, acts: list[dict]) -> int:
    """The gold row of the same kind of problem (rows_v2.ROWS, in its order)."""
    p, t = r.get("pattern"), r.get("text") or ""
    if p == "row.message":
        if line["file"] == "Customers":
            return 1 if src["kind"] in ("your_system", "supercat_pull") else 0
        if "cut to" in t:
            return 14
        if "category" in t or ("more than" in t and "picture" in t):
            return 15
        if t.startswith("Picture") or "picture names" in t:
            return 13
        if "Option group" in t:
            return 17
        if "skipped" in t:
            return 18
        return 0
    if p == "row.catalog":
        return 4 if "$0.00" in t.split("\n")[0] or "samples" in t else 3
    if p == "row.stuck":
        return 6 if not any(a["actor"] == "team" for a in acts) else 5
    if p == "row.rollup":
        return 7 if "PO number" in t else (9 if "didn't keep" in t else 2)
    return {"row.no_customer_number": 2, "row.warehouse": 8, "row.quotes_waiting": 10, "row.pic_named": 11,
            "row.pic_unnamed": 12 if src.get("names_from", "").startswith(("the product list SuperCat pulls",
                                                                           "the product list that comes")) else 11,
            "row.pic_left": 13, "row.no_story": 16, "row.empty_file": 19, "row.stopped_file": 19,
            "row.no_error_emails": 20}.get(p, 0)


def gold_face(g: dict) -> dict:
    return {k: g.get(k) for k in ("kind", "head", "source", "steps", "choices")}


# ------------------------------------------------------------------------------------------------ prompts

WRITER = """You write rows on a client's import account: one page per client of SuperCat, the company behind eCat (the \
iPad catalog and ordering app reps use). Each row is one problem with a file coming in or orders going out. Two admins \
read every row: one who has used eCat for ten years and never touched the setup ("it's just been working"), and a \
technical one who built their own feed. Plain words on the face; exact file, column and folder stay in Details (the \
build adds Details under each row: every record the row is about, each item, order, link or line, and the exact file, \
column and folder; you don't write them, but a step may say "Details lists each").

Every row has the same three parts (Kylor's bar: "what is wrong, why, how to fix (them or us)"; a busy admin gets it \
in one read):
- "head": what's wrong in their world and why they should care, in one or two sentences: who or what, the amount, the \
date, and what a rep or the office can't do because of it.
- "source": why it happened, in one plain sentence; where the file comes from when that sets the fix, from the row's \
"source" (never guess who sends it; name the client's team only when who_known is true). The fix follows from it: \
{by_source}
- "steps": exactly one step, starting "Fix: ", saying who does it (your team, or SuperCat) and what. Fixed in their \
system means saying why: a change made only in eCat is undone by the next file. A one-off fix (one order, one file sent \
by hand) says it is one-off. An Admin Console place, if any, is written exactly as one of: {places}.
- "choices": one text per action key you are given, for every key and no other. Keep what each action does (its \
"does"), in plain words. A "supercat" action starts with "SuperCat", a "team" action with "Your team", the "none" action \
with "No change:" and ends with "Stop flagging it." (or "them."). A value or file action ends with what goes in the box \
or the attachment. Never promise a date.

- Pictures the client holds: lead with sending them to SuperCat. "SuperCat's FTP site" appears only in an \
upload-it-yourself choice (Details has the folder and login), never in the head, source or steps. Where pictures come \
by web link from the client's system, the fix is the link there: never the FTP site or a picture file.
- Name what the reader needs to find: if the row is about a few named things (groups, lists, codes), cite them or \
their count; never "the ones still missing it".
- Words a busy admin needs a second read for fail the row: never eCat's internal words, an ERP's raw message, "catalog \
system", "never arrived", "pictures folder", "under another name". Say the plain thing ("the picture name has a \
bracket", "SuperCat already has the picture").

Hard rules:
- Never type a digit, an amount, a date, a count, an item code, an order number, a customer's or a person's name. Cite \
the row's facts as {{f12}} (the id in braces, no spaces); the build fills them. Every digit on the face comes from a \
fact. You may type system names ({systems}) and "eCat", "iPad", \
"SuperCat", "Admin Console", "FTP site".
- Never: "this page", "we", "I", "us", "our"; field names (ImageFileName, DefaultPriceCode); "story" (say \
description), "option code" (say choice; "option group" is fine); line numbers; setting names; "since at \
least"; "this period"; "make the change" without saying which; "stays unflagged".
- The client's systems are "your" (your ERP, your catalog system). Who acts is "SuperCat" or "your team".
- Short: head at most {head} words, source at most {source}, all steps together at most {steps}, each choice at most \
{choice}.

The reference rows below are the voice to match (real rows Kylor accepted; "avoid" lists what each kind got wrong \
before). Rules: {rules}

Reference rows:
{gold}

Answer with JSON only: {{"rows": [{{"id": "...", "head": "...", "source": "...", "steps": ["..."], "choices": \
{{"<action key>": "..."}}}}]}}"""

COLD = """You are two people reading rows on a page from SuperCat, the company behind eCat (an iPad catalog and ordering \
app). You have no SuperCat or eCat background beyond being the client's admin.

Admin A, "ten_year": has used eCat for ten years and never touched the setup. Files and feeds have "just been working"; \
you don't know what a feed, an import or a column is unless the row says it plainly.
Admin B, "technical": built your company's own feed into eCat and is comfortable with files, but doesn't know \
SuperCat's internal words.

How the page works (both admins know this, as every reader of the page does): each row is one problem. Under the \
choices sits a "Details" toggle; "details" below is what it holds: every item the row is about (each product, order or \
list by its code) and the exact file, column, folder and place for whoever does the work. The choices are replies: \
the admin picks one and SuperCat acts on it; a box or an attachment goes with the pick. "Stop flagging it" means the \
row won't come back. Each row also gets one admin-facing link per Admin Console place it names.

Admin A judges the face (head, source, steps, choices) and may rely on Details only for the full list of items. \
Admin B may also use Details for the exact file, column and folder.

For each row, each admin answers: what is wrong; where it comes from (how the file or order gets there); what to do; \
who does it. Then "pass": true only if that admin could act on the row without asking anyone what it means, AND got \
what's wrong, why it matters and who fixes it on one read. These are fails; name each in stuck_on:
- a sentence you had to read twice;
- a word you would have to ask about: IT or SuperCat words ("catalog system", "pictures folder", "product feed", \
"ERP", "upstream") or an error message quoted from a system;
- a so-what you had to work out yourself;
- a fix that doesn't let you find what to change: it must name the thing the way you would find it (the field, the \
value or the file), not just the idea;
- a fix that leaves you unsure whether it will hold, or be undone the next time the same file comes in;
- for Admin B only: Details that say the same words again for every item, or whose steps name one item when the row \
is about many, so you can't see how and where to fix them all.
These are NOT fails: words from your own business (ship-to, promo code, quote, credit hold, customer number, \
warehouse, price list, category); your own system called by its name; SuperCat's FTP site when the row says \
SuperCat gives the login; plain words for what SuperCat does on its side (restores, brings back, sends again, \
uploads, a fresh copy), since you don't need to know how SuperCat does its part; a cause the row doesn't give, when it \
says what to do and who does it; a list of items or an exact folder that Details holds.
List in "stuck_on" any word or sentence that stopped or misled that admin (empty if none). Be a strict, honest \
reader: a guess is a fail.

Answer with JSON only: {"rows": [{"id": "...", "ten_year": {"wrong": "...", "from": "...", "todo": "...", "who": \
"...", "stuck_on": [], "pass": true}, "technical": {...}}]}"""

JUDGE = """You score rows written for a client's admin against a reference row of the same kind of problem (a row the \
product owner accepted). Score each of six measures 1, 0.5 or 0 (EXPERIENCE_SPEC §15):
- directness: the first line says what's wrong in the reader's world, no warm-up;
- significance: it says why it matters (what a rep or the office can't do) and no more;
- coherence: head, where it comes from, steps and choices fit together; the fix follows from how the file arrives;
- actionability: each step and choice is something the named actor can actually do, and says who acts;
- professional_writing: plain, correct, no internal words, no self-reference ("this page", "we");
- proportionate_depth: as short as the reference or shorter for the same facts; nothing the reader doesn't need.
Hard zeros (the product owner's own marks): significance is 0 when the head doesn't say what a rep or the office can't \
do; professional_writing is 0 when any sentence needs a second read or uses a word the admin would have to ask about; \
actionability is 0 when the fix doesn't say who does it or leaves unclear whether it is one-off. A row that is right \
but wordy for a simple fix gets 0.5 or less on proportionate_depth.
eCat (the iPad app) and the Admin Console are the client's own tools, not internal words. Where the fix is in the \
client's system, saying that a change made only in eCat is undone by the next file is required: never mark it down. \
Judge the written row on its own merits; the reference shows the bar, not the exact words. Names and numbers differ \
between rows; that is expected.

Answer with JSON only: {"rows": [{"id": "...", "scores": {"directness": 1, "significance": 1, "coherence": 1, \
"actionability": 1, "professional_writing": 1, "proportionate_depth": 1}, "note": "<what lost a point, or empty>"}]}"""


SYSTEMS_EXAMPLE = "QuickBooks, Infor, NetSuite, Business Central"  # the private key's "_voice_systems" replaces it


def cold_system(g: dict) -> str:
    """The cold reader, shown two rows the product owner accepted as the bar a reader of their kind can act on."""
    ex = [dict(gold_face(g["rows"][k]), details=g["rows"][k].get("details")) for k in (0, 18)]
    return COLD.replace("Answer with JSON only:", "Two rows the client's own admins could act on, for the bar (not "
                        "to copy): " + json.dumps(ex) + "\n\nAnswer with JSON only:")


def writer_system(g: dict, kinds: list[int]) -> str:
    rows = [dict(gold_face(g["rows"][k]), avoid=g["rows"][k].get("avoid")) for k in sorted(set(kinds))]
    return WRITER.format(by_source="; ".join(f"{a}: {b}" for a, b in g["by_source"]), places="; ".join(PLACES),
                         rules=" ".join(f"{a}: {b}." for a, b in g["rules"]), gold=json.dumps(rows, indent=1),
                         systems=SYSTEMS_EXAMPLE, head=HEAD_WORDS, source=SOURCE_WORDS, steps=STEP_WORDS, choice=CHOICE_WORDS)


# ------------------------------------------------------------------------------------------------ the code checks


def _words(x: str) -> int:
    return sum(1 for w in (x or "").split() if re.search(r"\w", w))


def face_text(w: dict) -> str:
    return "\n".join([w.get("head") or "", w.get("source") or ""] + list(w.get("steps") or [])
                     + list((w.get("choices") or {}).values()))


def check_written(w: dict, facts: dict, acts: list[dict], banned=lambda t: []) -> list[str]:
    """The code checks on a written row, in order: facts, typed values, choices, the never-say list, places, length."""
    bad = []
    if not (w.get("head") and isinstance(w.get("steps"), list) and w["steps"]) or ("source" not in w):
        bad.append("missing head, source or steps")  # a setting row (who gets error emails) has no file: source ""
    text = face_text(w)
    for fid in TOKEN.findall(text):
        if fid not in facts:
            bad.append(f"cites {fid}, which isn't one of the row's facts")
    bare = TOKEN.sub(" ", text)
    if re.search(r"\d", bare):
        bad.append("typed a digit: " + ", ".join(sorted(set(re.findall(r"\S*\d\S*", bare)))[:4]))
    for fid, f in facts.items():
        v = f["show"]
        if f["what"].endswith(" code") and len(v) >= 3 and not v.isdigit() and not re.fullmatch(r"[a-z ]+", v) \
                and re.search(
                r"(?<![\w-])" + re.escape(v) + r"(?![\w-])", bare, re.I) and v.lower() not in ("ecat", "ipad", "supercat"):
            bad.append(f"typed a value instead of citing it: {v!r} ({{{fid}}})")
    ch = w.get("choices") or {}
    want = {a["key"]: a for a in acts}
    if set(ch) != set(want):
        bad.append(f"choices {sorted(ch)} are not the action keys {sorted(want)}")
    for k, t in ch.items():
        a = want.get(k)
        if a and not t.startswith(OPENERS[a["actor"]]):
            bad.append(f"choice {k} doesn't start with who acts ({OPENERS[a['actor']][0]})")
        if a and a["actor"] == "none" and not STOP.search(t.strip()):
            bad.append(f"choice {k} doesn't end \"Stop flagging it.\"")
        if _words(t) > CHOICE_WORDS:
            bad.append(f"choice {k} is over {CHOICE_WORDS} words")
    for rx, why in NEVER:
        hit = re.search(rx, bare, 0 if "[A-Z]" in rx or "X" in rx else re.I)
        if hit:
            bad.append(f"never-say: {why} ({hit.group(0)!r})")
    bad += [f"never-say: Kylor's flagged phrase {b!r}" for b in banned(bare)]
    bad += [f"never-say: a phrase Kylor's marks rejected {b!r}" for b in PT.face_banned_hits(bare)]
    for m in re.finditer(r"Admin Console(?: → [A-Za-z][A-Za-z ]*[A-Za-z])+", bare):
        if not any(m.group(0).startswith(p) for p in PLACES):  # the place, then the sentence may go on
            bad.append(f"an Admin Console place that isn't in the link table: {m.group(0)!r}")
    if _words(w.get("head")) > HEAD_WORDS:
        bad.append(f"head over {HEAD_WORDS} words")
    if _words(w.get("source")) > SOURCE_WORDS:
        bad.append(f"source line over {SOURCE_WORDS} words")
    if sum(_words(s) for s in w.get("steps") or []) > STEP_WORDS:
        bad.append(f"steps over {STEP_WORDS} words")
    if not (len(w.get("steps") or []) == 1 and str(w["steps"][0]).startswith("Fix: ")):
        bad.append("the fix is not one step starting \"Fix: \"")
    return bad


def check_fixed(w: dict, acts: list[dict], banned=lambda t: []) -> list[str]:
    """The code checks on a fixed-wording row (fixed_wording.py): the same as a written row's, less the ones about
    citing facts (code types the build's own values). A failure here is a bug in fixed_wording.py, fixed there once
    for every client, never by a rewrite."""
    bad = []
    text = face_text(w)
    ch, want = w.get("choices") or {}, {a["key"]: a for a in acts}
    if set(ch) != set(want):
        bad.append(f"choices {sorted(ch)} are not the action keys {sorted(want)}")
    for k, t in ch.items():
        a = want.get(k)
        if a and not t.startswith(OPENERS[a["actor"]]):
            bad.append(f"choice {k} doesn't start with who acts ({OPENERS[a['actor']][0]})")
        if a and a["actor"] == "none" and not STOP.search(t.strip()):
            bad.append(f"choice {k} doesn't end \"Stop flagging it.\"")
    said = text
    for pl in PLACES:  # 12-03: a link-table place is the admin's own menu label ("Product Stories"), said as eCat says it
        said = said.replace(pl, " ")
    for rx, why in NEVER:
        if "digit" in why or "field name" in why:
            continue
        hit = re.search(rx, said, 0 if "[A-Z]" in rx or "X" in rx else re.I)
        if hit:
            bad.append(f"never-say: {why} ({hit.group(0)!r})")
    bad += [f"never-say: Kylor's flagged phrase {b!r}" for b in banned(text)]
    bad += [f"never-say: a phrase Kylor's marks rejected {b!r}" for b in PT.face_banned_hits(text)]
    for m in re.finditer(r"Admin Console(?: → [A-Za-z][A-Za-z ]*[A-Za-z])+", text):
        if not any(m.group(0).startswith(pl) for pl in PLACES):
            bad.append(f"an Admin Console place that isn't in the link table: {m.group(0)!r}")
    if not (w.get("steps") and w["steps"][0].startswith("Fix:")):
        bad.append("no \"Fix:\" line")
    # the same budgets as a written row (item lists and values count, so a little more room for the head)
    for part, n, cap in (("head", _words(w.get("head")), HEAD_WORDS + 10), ("why line", _words(w.get("source")), SOURCE_WORDS),
                         ("fix", sum(_words(x) for x in w.get("steps") or []), STEP_WORDS)):
        if n > cap:
            bad.append(f"{part} over {cap} words ({n})")
    for k, t in ch.items():
        if _words(t) > CHOICE_WORDS:
            bad.append(f"choice {k} is over {CHOICE_WORDS} words")
    return bad


def measures_pass(scores: dict) -> tuple[bool, float]:
    vals = [float(scores.get(m, 0)) for m in MEASURES]
    avg = sum(vals) / len(vals)
    return avg >= PASS_AVG and min(vals) > 0, round(avg, 2)


# ------------------------------------------------------------------------------------------------ one page


def row_key(line: dict, r: dict) -> str:
    """A row's identity across runs: its file, its pattern and its text (the build's facts); a passed row whose key is
    unchanged keeps its written face, so a rerun pays only for the rest."""
    return hashlib.sha256(f"{line['file']}|{r.get('pattern')}|{r.get('text')}".encode()).hexdigest()[:16]


def marked_fail() -> set[str]:
    """Row keys Kylor marked as failing on any question, in any candidate: their words never come back."""
    out = set()
    for f in sorted(MARKS.glob("candidate*.json")) if MARKS.is_dir() else []:
        for rid, m in (json.loads(f.read_text(encoding="utf-8")).get("rows") or {}).items():
            if any(m.get(q) == "fail" for q in ("right", "clear", "fix", "send")):
                out.add(rid.split(":", 1)[-1])
    return out


def kept_from(folder, failed_too: bool = False) -> dict:
    """Rows of earlier runs (their L*.json), by row_key: passed rows only, or with failed_too every written row.
    `folder` is one run folder or several, comma-separated; the first one listed wins (newest first). Only rows the
    current writer version wrote are kept, and never a row Kylor marked as failing (12-02: kept rows carried his
    rejected words from run to run, because the checks had passed them)."""
    out, rejected = {}, marked_fail()
    for one in reversed([x.strip() for x in str(folder).split(",") if x.strip()]):
        for f in sorted(Path(one).expanduser().glob("L*.json")):
            acc = json.loads(f.read_text(encoding="utf-8"))
            for line in acc["lines"]:
                for r in line["rows"]:
                    v, k = r.get("voice"), row_key(line, r)
                    if not v or v.get("version") != VERSION or k in rejected:
                        continue
                    if failed_too or (not v.get("failed") and v.get("cold")):
                        out[k] = v
    return out


def fill_unreached(acc: dict, earlier: dict) -> int:
    """Rows a run didn't reach (its budget ran out) keep their latest written face from an earlier run, failed or not,
    rather than falling back to the pattern wording (2026-12-01: L10 to L14 lost their model words when the cap stopped
    the run). Marked so the page and the scorecard can tell. Returns how many."""
    n = 0
    for line in acc["lines"]:
        for r in line["rows"]:
            if not r.get("voice") and row_key(line, r) in earlier:
                r["voice"] = dict(earlier[row_key(line, r)], kept=True, unreached=True)
                n += 1
    return n


# Where a team that uploads its own pictures puts them (Kylor, 2026-12-01: the ten-year admin doesn't know "your SuperCat
# FTP site"; picture rows lead with sending SuperCat the pictures, and the folder is in Details for the technical admin).
# The build doesn't read the FTP address or the org's login, so neither is named here.
PIC_FOLDER = ("To upload pictures yourself: the /images folder on SuperCat's FTP site, with the FTP login SuperCat set "
              "up for your team. Each picture named as your products file names it; capitals don't matter.")


_ITEM = re.compile(r"\s*([^,()]+?) \(([^()]*)\)(?:,|\.?$)")


def same_reason_once(text: str) -> str:
    """"The 17 customers: A (default price code blank), B (default price code blank), ..." says the reason once:
    "The 17 customers, each with default price code blank: A, B, ..." (Kylor, 12-01: the same words 17 times is noise).
    Left as it is unless every item parses and every reason is the same."""
    m = re.match(r"^((?:The |All )?[\d,]+ [a-z ]+?): (.+)$", text)
    if not m:
        return text
    body, items, pos = m.group(2), [], 0
    for x in _ITEM.finditer(m.group(2)):
        if x.start() != pos:
            return text
        items.append((x.group(1).strip(), x.group(2)))
        pos = x.end()
    if pos != len(body) or len(items) < 2 or len({why for _, why in items}) != 1:
        return text
    return f"{m.group(1)}, each with {items[0][1]}: " + ", ".join(code for code, _ in items) + "."


PIC_ITEM = (  # a picture row's per-item reason, as the build words it -> what the item needs, said once per item
    (re.compile(r'\(named "([^"]+)", the same name as (\d+) of these products, not in eCat\)'),
     r'needs "\1" (the name \2 of these products give)'),
    (re.compile(r'\(named "([^"]+)", not in eCat\)'), r'needs "\1"'),
    (re.compile(r'\(named "([^"]+)", only as "([^"]+)" at SuperCat, which the iPad can\'t show\)'),
     r"""needs "\1" (SuperCat has it only as "\2", which the iPad can't show)"""),
    (re.compile(r'\(rename "([^"]+)" to "([^"]+)"\)'), r'SuperCat renames "\1" to "\2"'),
    (re.compile(r'\(no picture in the FTP pictures folder or in eCat\)'), "no picture yet"),
    (re.compile(r'\(\S+ → "([^"]+)"\)'), r'already at SuperCat as "\1"'),
    (re.compile(r'\(name "([^"]+)" in the products file\)'), r'in eCat as "\1": that name goes in the products file'),
)


def picture_items(text: str) -> str:
    """"31-2170 (named "31-2170-1.jpg", not in eCat)" says what the product needs: 31-2170 needs "31-2170-1.jpg"
    (12-02 run: the reader stuck on "not in eCat" said 50 times and on a face/Details clash about names)."""
    for rx, to in PIC_ITEM:
        text = rx.sub(to, text)
    return text


def details_of(r: dict, fix_names=lambda s: s, fixed: bool | None = None) -> list[str]:
    """What a row's Details toggle holds on the page (import_account.voice_details renders the same): first the short
    lines (where to upload, who does what, how to stop it recurring), then the build's own lists (records, files,
    lines), so a clipped read never loses the short ones (12-02: "no folder named" where the folder sat after 50
    items); for a row the model writes, today's exact steps last (LOCKED 57(e)). A fixed row's Fix line is its steps:
    the build's old steps contradicted it (12-02: 4 of 7 failing rows)."""
    src, p = r.get("reply_src") or {}, r.get("pattern")
    groups = src.get("groups") or {}
    if fixed is None:
        fixed = bool((r.get("voice") or {}).get("fixed"))
    pic = p in ("row.pic_named", "row.pic_unnamed")
    lists = [same_reason_once(fix_names(picture_items(d["text"]) if pic else d["text"])) for d in r.get("details") or []]
    short = []
    if (pic and not src.get("link") and groups.get("nowhere")) or p == "row.pic_left":  # 12-02: "which folder?"
        # 12-03 self-review (server code: no item-code default): "by item code" only where SuperCat adds the names
        by_code = "named by item code" in " ".join((r.get("voice") or {}).get("steps") or [])
        short.append(PIC_FOLDER.replace("named as your products file names it", "named by its item code") if by_code
                     else PIC_FOLDER.replace("Each picture named as your products file names it", "Any picture name "
                                             "works once the product is given the same name") if p == "row.pic_unnamed"
                     else PIC_FOLDER)  # the face leads with "send SuperCat the pictures"; the folder lives here (Kylor, 12-01)
    if p == "row.pic_unnamed" and not src.get("link"):  # 12-02 gold gate: "which field is empty?" (a web-link
        # row's head already names the empty field in the client's system; 12-03: no column of a file they never see)
        what = "picture web address" if src.get("link") else "picture name"  # the face's own word
        short.append(f"For each one, the {what} (the ImageFileName column of your products file) is empty.")
    lines = (r.get("text") or "").split("\n")
    if fixed:
        if pic and _num(groups.get("rename")):  # 12-03: who puts a name in the products file is the face's to say
            short.append("SuperCat does the renames listed here; your team only sends or uploads the pictures marked "
                         "\"no picture yet\" or \"needs\".")
        if p == "row.stuck" and "promo code" in (r.get("text") or ""):
            short.append("To see the promo code on it: Admin Console → Orders → Orders, open the order. The Admin "
                         "Console can't change it, so SuperCat does.")
        said = any("To stop" in x for x in ((r.get("voice") or {}).get("steps") or []))  # 12-03: the face says it
        short += [fix_names(x) for x in lines if x.startswith("To stop it happening again") and not said]
        if p == "row.quotes_waiting":  # 12-03 self-review (rule 10): the row is about quotes, so is its list
            lists = [re.sub(r"^The (\d[\d,]*) orders:", r"The \1 quotes:", x) for x in lists]
        return short + one_line_per_order(lists)
    exact = [x for x in lines if re.match(r"^\d+\. ", x) or x.startswith("To stop it happening again")]
    exact = [fix_names(many_steps(x, r)) for x in exact if "this page" not in x]
    return short + lists + (["Exact steps: " + " ".join(exact)] if exact else [])


def one_line_per_order(lists: list) -> list:
    """12-03 self-review (rule 10): an order's match line ("Order X: its bill-to has the same ...") joins that order's
    own line, so each order is said once in Details."""
    match = {m.group(1): m.group(2) for x in lists for m in [re.match(r"^Order (\S+): (its bill-to .+?)\.?$", x)] if m}
    own = {m.group(1) for x in lists for m in [re.match(r"^Order (\S+): (?!its bill-to)", x)] if m}
    out = []
    for x in lists:
        m = re.match(r"^Order (\S+): (.+?)\.?$", x)
        if m and m.group(1) in match and m.group(1) in own:
            if m.group(2).startswith("its bill-to"):
                continue
            x = f"Order {m.group(1)}: {m.group(2)}; {match[m.group(1)]}."
        out.append(x)
    return out


def _num(x) -> int:
    try:
        return int(str(x or 0).replace(",", ""))
    except ValueError:
        return 0


def many_steps(step: str, r: dict) -> str:
    """A row about many records keeps the steps the build wrote for its first one ("Correct customer C100", "correct
    line 12"); said of all of them instead (Kylor, 12-02, on a row of many customers: Details told him to fix one)."""
    rec = r.get("records") or {}
    n, ids, noun = rec.get("n") or 0, rec.get("all") or [], rec.get("noun") or ""
    if n < 2 or not ids:
        return step
    one = noun[:-1] if noun.endswith("s") else noun
    first = re.escape(str(ids[0]))
    step = re.sub(rf"\b{re.escape(one)} {first}(?![\w-])", f"each of the {n} {noun} listed", step) if one else step
    step = re.sub(rf"(?<![\w-]){first}(?![\w-])", "each one", step)
    return re.sub(r"\bline \d+ (?=in |of )", "each one's line ", step)


def _clip(lines: list[str], n: int = 1200) -> str:
    t = " | ".join(lines)
    return t if len(t) <= n else t[:n] + " …"


def _cold_votes(model: Model, system: str, rows: list[dict], label: str) -> dict:
    """The cold reader as a majority: one read of every row; a row either admin fails gets two more reads and passes
    on two of three (one read is noisy: the gold rows' own wording passed on one row and failed on another,
    2026-11-30). Returns {id: answer} with each admin's "pass_" and "pass_votes"."""
    first = {x.get("id"): x for x in model.ask(system, json.dumps({"rows": rows}, indent=1), label).get("rows") or []}
    unsure = [x for x in rows if not all(((first.get(x["id"]) or {}).get(w) or {}).get("pass")
                                         for w in ("ten_year", "technical"))]
    votes = {x["id"]: [first.get(x["id"]) or {}] for x in rows}
    for k in (2, 3):
        if not unsure:
            break
        more = model.ask(system, json.dumps({"read": k, "rows": unsure}, indent=1), f"{label}, read {k}")
        more = {x.get("id"): x for x in more.get("rows") or []}
        for x in unsure:
            votes[x["id"]].append(more.get(x["id"]) or {})
    out = {}
    for x in rows:
        v = votes[x["id"]]
        c = dict(v[0])
        for w in ("ten_year", "technical"):
            yes = sum(bool((y.get(w) or {}).get("pass")) for y in v)
            first_no = next((y.get(w) for y in v if not (y.get(w) or {}).get("pass")), None)
            c[w] = dict((c.get(w) or {}), pass_votes=f"{yes} of {len(v)}",
                        pass_=yes * 2 > len(v) if len(v) > 1 else bool((c.get(w) or {}).get("pass")))
            if not c[w]["pass_"] and first_no:
                c[w]["stuck_on"] = first_no.get("stuck_on") or []
        out[x["id"]] = c
    return out


def _judge_votes(model: Model, rows: list[dict], label: str) -> dict:
    """The six measures as a majority, like the cold reader: one read of every row; a row that fails gets two more
    reads and passes on two of three (12-02: one read gave a row significance 0 while its own note called it
    acceptable). Returns {id: answer}; a passing row keeps a passing read's scores."""
    first = {x.get("id"): x for x in model.ask(JUDGE, json.dumps({"rows": rows}, indent=1), label).get("rows") or []}
    out = dict(first)
    unsure = [x for x in rows if not measures_pass((first.get(x["id"]) or {}).get("scores") or {})[0]]
    votes = {x["id"]: [first.get(x["id"]) or {}] for x in unsure}
    for k in (2, 3):
        if not unsure:
            break
        more = model.ask(JUDGE, json.dumps({"read": k, "rows": unsure}, indent=1), f"{label}, read {k}")
        more = {x.get("id"): x for x in more.get("rows") or []}
        for x in unsure:
            votes[x["id"]].append(more.get(x["id"]) or {})
    for rid, v in votes.items():
        ok = [y for y in v if measures_pass(y.get("scores") or {})[0]]
        out[rid] = dict(ok[0] if len(ok) * 2 > len(v) else v[0], votes=f"{len(ok)} of {len(v)}")
    return out


def gold_reader_rows(g: dict) -> list[dict]:
    """Every gold row as the cold reader sees a page row: its face, and its Details."""
    out = []
    for i, row in enumerate(g["rows"]):
        f = gold_face(row)
        face = "\n".join([f.get("head") or "", f.get("source") or ""] + list(f.get("steps") or [])
                         + list(f.get("choices") or []))
        out.append({"id": f"G{i}", "face": re.sub(r"</?a>", "", face),
                    "details": re.sub(r"</?a>", "", row.get("details") or "")})
    return out


def calibrate(model: Model) -> list[str]:
    """The gate before any page is written (2026-12-01): the cold reader must pass every gold row (Kylor's accepted
    voice) as both admins, by majority. A reader that fails the reference would fail the pages for the reader's
    sake, not the writing's (18 of 21 on 2026-11-30, the same three kinds as 9 of the 22 failing page rows). Cached
    by input: free once it passes, until the gold rows or the reader prompt change. Returns the failing gold rows."""
    g = gold()
    system = cold_system(g)
    memo_file = CACHE / "gold_passed.json"  # a gold row that passed keeps its pass until its words or the reader change
    memo = json.loads(memo_file.read_text(encoding="utf-8")) if memo_file.is_file() else {}
    key = (lambda x: hashlib.sha256(f"{VERSION}\n{MODEL}\n{system}\n{x['face']}\n{x['details']}".encode()).hexdigest()[:24])
    rows = [x for x in gold_reader_rows(g) if key(x) not in memo]  # 12-02: re-reading unchanged rows failed new ones
    votes = _cold_votes(model, system, rows, "gold calibration cold reader") if rows else {}
    for x in rows:
        c = votes.get(x["id"]) or {}
        if all((c.get(w) or {}).get("pass_") for w in ("ten_year", "technical")):
            memo[key(x)] = x["id"]
    if rows and not model.offline:
        memo_file.write_text(json.dumps(memo, indent=1), encoding="utf-8")
    bad = []
    for x in rows:
        c = votes.get(x["id"]) or {}
        for w in ("ten_year", "technical"):
            if not (c.get(w) or {}).get("pass_"):
                bad.append(f"{x['id']} {g['rows'][int(x['id'][1:])]['kind']} ({w}, {(c.get(w) or {}).get('pass_votes')}): "
                           + "; ".join((c.get(w) or {}).get("stuck_on") or ["no answer"]))
    return bad


def sheet_details(run: Path) -> dict:
    """The Details each card showed on the frozen marking sheet, by row id: what Kylor read, not what today's code
    would put there (12-02: the gate showed the reader today's tidier Details, so it passed a row he failed for its
    Details)."""
    import html as H
    out = {}
    for sh in run.glob("mark_*.html"):
        t = sh.read_text(encoding="utf-8")
        for m in re.finditer(r'<section class="card" data-id="([^"]+)">(.*?)</section>', t, re.S):
            det = re.search(r"<details><summary>Details</summary><ul>(.*?)</ul></details>", m.group(2), re.S)
            if det:
                out[H.unescape(m.group(1))] = [H.unescape(x) for x in re.findall(r"<li>(.*?)</li>", det.group(1), re.S)]
    return out


def marked_rows(fix_names=lambda s: s) -> list[dict]:
    """Every row Kylor marked "Would send" pass or fail, as he saw it (the frozen candidate's words and the sheet's
    Details): the calibration set for the cold reader and the judge (Felix: the judge is calibrated against a person's
    marks)."""
    out = []
    for f in sorted(MARKS.glob("candidate*.json")) if MARKS.is_dir() else []:
        d = json.loads(f.read_text(encoding="utf-8"))
        run, marks = PRIVATE_ROOT / "reports" / d["candidate"], d.get("rows") or {}
        seen = sheet_details(run)
        for lf in sorted(run.glob("L*.json")):
            acc = json.loads(lf.read_text(encoding="utf-8"))
            for line in acc["lines"]:
                for r in line["rows"]:
                    v, rid = r.get("voice"), f"{acc['code']}:{row_key(line, r)}"
                    m = marks.get(rid) or {}
                    if not v or m.get("send") not in ("pass", "fail"):
                        continue
                    face = "\n".join([v.get("head") or "", v.get("source") or ""] + list(v.get("steps") or [])
                                     + [c.get("text") or "" for c in v.get("choices") or []])
                    det = seen.get(rid) or details_of(r, fix_names)
                    out.append({"id": rid, "face": fix_names(face), "details": _clip(det),
                                "kind": v.get("kind"), "want": m["send"], "note": m.get("note") or ""})
    return out


def gate_accepted() -> set[str]:
    """Rows where Kylor accepted the checks disagreeing with his mark (private marks/gate_accepted.json: ids, his words,
    the date). Only those rows; any other disagreement still stops the build (12-02: "run a")."""
    f = MARKS / "gate_accepted.json"
    return set(json.loads(f.read_text(encoding="utf-8")).get("rows") or []) if f.is_file() else set()


def calibrate_marks(model: Model, fix_names=lambda s: s) -> list[str]:
    """The second gate before any page is written (2026-12-02): on every row Kylor marked, the checks must agree with
    him: a row he would not send fails the cold reader or the judge; a row he would send passes both. On his first
    marks they passed 12 of his 13 rejects, which is why the same rounds of edits kept coming back. Returns the rows
    where the checks and Kylor disagree (empty = the checks are his standard)."""
    rows = marked_rows(fix_names)
    if not rows:
        return []
    accepted = gate_accepted()
    g = gold()
    by_kind = {row["kind"]: i for i, row in enumerate(g["rows"])}
    seen = [{"id": x["id"], "face": x["face"], "details": x["details"]} for x in rows]
    cold = _cold_votes(model, cold_system(g), seen, "marks calibration cold reader")
    judged = _judge_votes(model, [dict(id=x["id"], face=x["face"], reference=gold_face(
        g["rows"][by_kind.get(x["kind"], 0)])) for x in rows], "marks calibration measures")
    bad = []
    for x in rows:
        c = cold.get(x["id"]) or {}
        reader_ok = all((c.get(w) or {}).get("pass_") for w in ("ten_year", "technical"))
        judge_ok, avg = measures_pass((judged.get(x["id"]) or {}).get("scores") or {})
        # the code's phrase checks run first in the build, so they count here too (12-02: the gate left them out)
        code_ok = not (PT.face_banned_hits(x["face"]) or PT.banned_hits(x["face"]))
        checks = "pass" if reader_ok and judge_ok and code_ok else "fail"
        if checks != x["want"] and x["id"] not in accepted:
            bad.append(f"{x['id']}: Kylor {'would' if x['want'] == 'pass' else 'would not'} send it; the checks "
                       f"{'passed' if checks == 'pass' else 'failed'} it (code {'pass' if code_ok else 'fail'}, reader "
                       f"{'pass' if reader_ok else 'fail'}, measures {avg}). His note: {x['note'][:160] or '(none)'}")
    return bad


def voice_page(acc: dict, model: Model, fix_names=lambda s: s, banned=lambda t: [], keep: dict | None = None) -> list[str]:
    """Write every row of one client's page; returns the rows that failed after their one rewrite (empty = pass).
    Each row gets r["voice"] = {head, source, steps, choices: [{key, kind, text, value}], cold, scores, avg, tries}."""
    g = gold()
    items = []
    for li, line in enumerate(acc["lines"]):
        for ri, r in enumerate(line["rows"]):
            if keep and row_key(line, r) in keep and not keep[row_key(line, r)].get("fixed"):
                r["voice"] = dict(keep[row_key(line, r)], kept=True)
                continue
            src = source_of(line, acc, fix_names)
            acts = actions(line, r, src)
            facts = sheet(acc, line, r, fix_names)
            k = gold_kind(line, r, src, acts)
            items.append({"id": f"{acc['code']}-{li}-{ri}", "line": line, "r": r, "src": src, "acts": acts,
                          "facts": facts, "kind": k, "fixed": FW.face(acc, line, r, src, acts, fix_names)})
    if not items:
        return []
    code = acc["code"]

    def ask_writer(batch, problems=None):
        payload = []
        for it in batch:
            ln, r = it["line"], it["r"]
            payload.append({"id": it["id"], "file": ln["file"], "direction": "coming in" if ln["direction"] == "in"
                            else "going out", "today": fix_names(r["text"]),
                            "details_today": [fix_names(d["text"]) for d in r.get("details") or []][:3],
                            "facts": {fid: f"{f['show']} ({f['what']})" for fid, f in it["facts"].items()},
                            "source": it["src"], "actions": [{k: a[k] for k in ("key", "actor", "kind", "does")}
                                                             for a in it["acts"]],
                            **({"fix_these": problems[it["id"]]} if problems else {})})
        sys_ = writer_system(g, [it["kind"] for it in batch])
        ans = model.ask(sys_, json.dumps({"rows": payload}, indent=1), f"{code} writer" + (" rewrite" if problems else ""))
        return {x.get("id"): x for x in ans.get("rows") or []}

    def faces(batch):
        return [{"id": it["id"], "face": fill(face_text(it["w"]), it["facts"]),
                 "details": _clip(details_of(it["r"], fix_names, fixed=bool(it.get("fixed"))))} for it in batch]

    def check(batch, tries):
        for it in batch:
            it.setdefault("w", {})
            it["bad"] = (check_fixed(it["w"], it["acts"], banned) if it.get("fixed")
                         else check_written(it["w"], it["facts"], it["acts"], banned))
        ok = [it for it in batch if not it["bad"]]
        if ok:
            cold = _cold_votes(model, cold_system(g), faces(ok), f"{code} cold reader")
            judged = _judge_votes(model, [dict(id=f["id"], face=f["face"], reference=gold_face(g["rows"][it["kind"]]))
                                          for f, it in zip(faces(ok), ok)], f"{code} measures")
            for it in ok:
                c = cold.get(it["id"]) or {}
                it["cold"] = c
                for who in ("ten_year", "technical"):
                    if not (c.get(who) or {}).get("pass_"):
                        it["bad"].append(f"cold reader ({who}) couldn't act on it: "
                                         + "; ".join((c.get(who) or {}).get("stuck_on") or ["no answer"]))
                j = judged.get(it["id"]) or {}
                it["scores"], it["note"] = j.get("scores") or {}, j.get("note") or ""
                passed, it["avg"] = measures_pass(it["scores"])
                if not passed:
                    it["bad"].append(f"six measures average {it['avg']} (needs {PASS_AVG}, no zeros): {it['note']}")
            for it in batch:
                it["tries"] = tries

    to_write = [it for it in items if not it.get("fixed")]
    written = ask_writer(to_write) if to_write else {}
    for it in items:
        it["w"] = it["fixed"] or written.get(it["id"]) or {}
    check(items, 1)
    again = [it for it in items if it["bad"] and not it.get("fixed")]  # fixed wording is fixed in code, not rewritten
    if again:
        rewritten = ask_writer(again, {it["id"]: it["bad"] for it in again})
        for it in again:
            it["first"] = {"w": it["w"], "bad": it["bad"]}
            it["w"] = rewritten.get(it["id"]) or {}
        check(again, 2)
    failed = []
    for it in items:
        w, by = it["w"], {a["key"]: a for a in it["acts"]}
        it["r"]["voice"] = {
            "head": fill(w.get("head") or "", it["facts"]), "source": fill(w.get("source") or "", it["facts"]),
            "steps": [fill(s, it["facts"]) for s in w.get("steps") or []],
            "choices": [{"key": k, "kind": by[k]["kind"], "text": fill(t, it["facts"]), "value": by[k].get("value")}
                        for k, t in (w.get("choices") or {}).items() if k in by],
            "cited": sorted(set(TOKEN.findall(face_text(w)))), "kind": g["rows"][it["kind"]]["kind"],
            "source_kind": it["src"]["kind"], "cold": it.get("cold"), "scores": it.get("scores"),
            "avg": it.get("avg"), "note": it.get("note"), "tries": it.get("tries"), "failed": it["bad"],
            "first": it.get("first"), "fixed": bool(it.get("fixed")), "version": VERSION,
        }
        if it["bad"]:
            failed.append(f"{code} | {it['line']['file']} | {it['r'].get('pattern')} | " + "; ".join(it["bad"]))
    return failed


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="The cold reader's gate on the gold rows (no page is written).")
    ap.add_argument("--calibrate", action="store_true", required=True)
    ap.add_argument("--marks", action="store_true", help="also the marks gate: the checks must agree with Kylor's marks")
    ap.add_argument("--cap", type=int, default=CAP_TOKENS, help="token cap for this run")
    ap.add_argument("--log", help="a voice log file for the calls' tokens")
    a = ap.parse_args()
    m = Model(log=Path(a.log).expanduser() if a.log else None, cap=a.cap)
    if a.marks:
        names = json.loads((PRIVATE_ROOT / "import_account_names.json").read_text(encoding="utf-8"))
        import import_account as IA
        off = calibrate_marks(m, lambda t: IA.real_names(t, names))
        print(f"checks against Kylor's marks: {len(marked_rows())} rows marked, {len(off)} disagree; "
              f"{m.spent:,} tokens, {m.calls} calls, {m.cached} cached")
        for b in off:
            print("DISAGREE", b)
        if off:  # the gold gate only matters once the checks are his standard; don't spend on it before (12-02)
            sys.exit(1)
    failing = calibrate(m)
    print(f"cold reader on the gold rows: {len(gold()['rows']) - len({b.split()[0] for b in failing})} of "
          f"{len(gold()['rows'])} pass; {m.spent:,} tokens, {m.calls} calls, {m.cached} cached")
    for b in failing:
        print("FAIL", b)
    sys.exit(1 if failing else 0)
