"""The graded rerun's private page (main track step 5; plan/tasks/RERUN.md section 3; plan/GRADING_RUBRIC.md).

Reads the run records rules/run_live.py wrote for the six clients and writes one private HTML page for Kylor to grade.
Real names come from the private key at run time (~/scratch/dataops/private/fixture_orgs.md); this file holds none,
and it refuses to write inside the repo.

- A top table: per client, checks that ran, client cards, support notes, NOT CHECKED lines, and what changed against
  a baseline run (--baseline: the dry run's records; none on the dry run itself).
- One section per client: the run record's lines first (every check, clean or not); then each client card as the
  client would read it (headline, the five parts of LOCKED 40 as the card has them, its one question and its reply,
  the details behind a toggle); then each support note. Under every output, the rubric to fill in
  (rules/rubric.json; a run-record line by questions 3 and 5, a support note by question 1's support form).
- The proof under each output, folded: the reads with their receipts (rows against LIMIT, dates covered), the
  per-load lines and counts the note carries, the NOT CHECKED lines.

    python3 -I agents/data_ops/rules/grading_page.py --runs DIR --out FILE [--baseline DIR] [--title TEXT]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
PRIVATE = Path("~/scratch/dataops/private").expanduser()
RUBRIC = json.loads((HERE / "rubric.json").read_text(encoding="utf-8"))
ORDER = ["L1", "L2", "L3", "L4", "L5", "L6"]
PARTS = [("What happened", re.compile(r"(?im)^(what happened|\[needs (action|a yes)\])")),
         ("What it means for you", re.compile(r"(?im)^what it means")),
         ("Fix it yourself", re.compile(r"(?im)(can (you|your team)|ask your|i'll do it myself)")),
         ("Or approve and we fix it", re.compile(r"(?i)do it for me")),
         ("At the source / on SuperCat's side", re.compile(r"(?im)^(at the source|on supercat's side)"))]
REPLIES = ("Done", "This is expected", "These are tests", "Do it for me", "I'll do it myself")


def names() -> dict:
    """Live code -> 'Name (shortname, org id)', from the private key; codes only when the key isn't there."""
    out = {}
    key = PRIVATE / "fixture_orgs.md"
    if key.exists():
        for m in re.finditer(r"(L[1-6]) = (\w+) = ([^(\n]+?) (?:= )?\((?:id )?(\d+)?", key.read_text(encoding="utf-8")):
            out[m.group(1)] = f"{m.group(3).strip()} ({m.group(2)}, org {m.group(4) or '?'})"
        for m in re.finditer(r"(L[1-6]) = (\w+) = ([^=\n]+?) = org (\d+)", key.read_text(encoding="utf-8")):
            out[m.group(1)] = f"{m.group(3).strip()} ({m.group(2)}, org {m.group(4)})"
    return out


def esc(s) -> str:
    return html.escape(str(s or ""))


def lines_html(text: str) -> str:
    out = []
    for ln in (text or "").split("\n"):
        e = esc(ln)
        e = re.sub(r"^(What&#x27;s wrong:|What happened:|Why it matters:|How to fix it:|On our side:|We couldn&#x27;t check:|"
                   r"If you reply &quot;Do it for me&quot;:|Proof:|What it means( for you| for the client)?:|At the source:|"
                   r"On SuperCat&#x27;s side:|What we checked:|Details:|For SuperCat support \(not shown to the client\):)",
                   r"<b>\1</b>", e)
        e = e.replace("NOT CHECKED", "<mark>NOT CHECKED</mark>")
        out.append(e)
    return "<br>".join(out)


def rubric(kind: str) -> str:
    """LOCKED 45(c): three questions; correctness is the verifier's, set as each output's checked mark."""
    rows = []
    for i, q in enumerate(RUBRIC["questions"], 1):
        ask = q["ask"]
        if kind == "note" and q["id"] == "understand":
            ask = "Would support understand it and know what to do, without a new query?"
        rows.append(f"<tr><td>{i}. {esc(ask)}</td><td>{esc(q['scale'])}</td><td contenteditable></td></tr>")
    return (f"<table class=rubric><caption>Grade it (rubric v{RUBRIC['version']}; your words go into the run record's "
            f"rubric field)</caption><tr><th>Question</th><th>Answer with</th><th>Kylor</th></tr>{''.join(rows)}</table>")


LOAD_LINE = re.compile(r"^-?\s*(\w{3} \d{1,2} \d{1,2}:\d\d|\d{4}-\d\d-\d\d[ T]\d\d:\d\d)")


def not_checked(c: dict) -> list[str]:
    """The check's NOT CHECKED statements, each once (its per-load lines are counted apart, in the proof)."""
    seen = []
    for ln in (c.get("record_line", "") + "\n" + c.get("note", "")).split("\n"):
        if LOAD_LINE.match(ln.strip()):
            continue
        for sent in re.split(r"(?<=\.)\s+(?=[A-Z])", ln):
            sent = sent.strip(" -")
            if "NOT CHECKED" in sent and sent not in seen:
                seen.append(sent)
    return seen


def proof(c: dict) -> str:
    rec = c.get("record") or {}
    reads = rec.get("reads") or []
    rr = "".join(f"<li>{esc(x['read'])}: {x['rows']} {esc(x['unit'])} (LIMIT {esc(x.get('limit') or 'none')}"
                 f"{', AT LIMIT' if x.get('at_limit') else ''}); {esc((x.get('from') or '')[:16])} to "
                 f"{esc((x.get('to') or '')[:16])}<br><code>{esc(x.get('receipt') or 'no receipt on the saved file')}</code>"
                 "</li>" for x in reads) or "<li>no read used (see the line)</li>"
    nc = not_checked(c)
    loads = [ln for ln in (c.get("note") or "").split("\n") if re.match(r"^- (\w{3} \d+ \d\d:\d\d|\d{4}-\d\d-\d\d)", ln)]
    gaps = "".join(f"<li>{esc(g)}</li>" for g in c.get("gaps") or [])
    return ("<details class=proof><summary>Proof (reads, receipts, per-load lines, what wasn't checked)</summary>"
            f"<p><b>Reads</b></p><ul>{rr}</ul>"
            + (f"<p><b>Per-load lines</b> ({len(loads)})</p><ul>" + "".join(f"<li>{esc(x[2:])}</li>" for x in loads[:80])
               + ("<li>…</li>" if len(loads) > 80 else "") + "</ul>" if loads else "")
            + (f"<p><b>Gaps the runner noted</b></p><ul>{gaps}</ul>" if gaps else "")
            + f"<p><b>NOT CHECKED lines</b> ({len(nc)})</p><ul>"
            + "".join(f"<li>{esc(x.strip(' -'))}</li>" for x in nc) + "</ul>"
            + f"<p><b>Evaluated</b> {c.get('evaluated')} of {c.get('in_scope')}; rule "
              f"{esc(rec.get('rule', ''))}; release {esc(rec.get('release_id', ''))}; code "
              f"{esc(((rec.get('code') or {}).get('commit') or '')[:9])}"
              f"{' (tree changed)' if (rec.get('code') or {}).get('tree_changed') else ''}</p></details>")


def card(c: dict) -> str:
    text = c["card"]
    head, _, details = text.partition("\nDetails:\n")
    first, *body = head.split("\n")
    first = re.sub(r"^\[Needs (action|a yes)\] ", "", first)
    question = [s for s in re.split(r"(?<=[.?])\s+", head) if s.strip().endswith("?")]
    reply = [r for r in REPLIES if f'"{r}"' in head]
    have = [name for name, rx in PARTS if rx.search(text)]
    return ("<div class=card><div class=tag>Client card: a design only Kylor reads</div>"
            f"<h4>{esc(first)}</h4>"
            f"<p>{lines_html(chr(10).join(body))}</p>"
            + (f"<details><summary>Details (the client's toggle)</summary><p>{lines_html(details)}</p></details>"
               if details else "")
            + f"<p class=meta>Its question: {esc(' '.join(question) or 'none found')} · its reply: "
              f"{esc(', '.join(reply) or 'none found')} · parts it has: {esc('; '.join(have))}</p></div>")


LONG = 260
HEADER = re.compile(r"^(What happened|What it means|At the source|On SuperCat's side|What we checked|Details|How to fix|Or approve|Why it looks)")
NOTE_HEAD = "For SuperCat support (not shown to the client):"


def _plain(note: str, trim: bool = True) -> tuple[str, list[str], list[str]]:
    """A note as support reads it, without its per-load lines and NOT CHECKED lines (those go in folds)."""
    keep, loads, nc, dropped = [], [], [], []
    for ln in (note or "").split("\n"):
        if LOAD_LINE.match(ln.strip(" -")) or LOAD_LINE.match(ln.strip()):
            loads.append(ln)
        elif trim and "NOT CHECKED" in ln and ln.strip().startswith("-"):  # a finding's own text is never cut
            nc.append(ln)
        elif ln.startswith("- Dropped from the note by the claim check"):
            dropped.append(ln)
        elif (keep and ln and not ln.lstrip().startswith(("-", "For SuperCat", "[")) and not ln.rstrip().endswith(":")
              and not HEADER.match(ln)):  # a line broken inside quoted text (an ERP's answer with a newline in it)
            loads.append("[continued] " + ln)
        elif trim and len(ln) > LONG:  # an ERP's raw answer and the like: the start shows, the whole line is in a fold
            keep.append(ln[:LONG - 40].rstrip() + " … (whole line in the fold below)")
            loads.append("[long line] " + ln)
        else:
            keep.append(ln)
    if dropped:
        keep.append(f"- {len(dropped)} line(s) dropped by the claim check (the text is in the fold below).")
        loads += ["[dropped by the claim check] " + x for x in dropped]
    return "\n".join(keep), loads, nc


def _fold(title: str, lines: list[str]) -> str:
    if not lines:
        return ""
    return (f"<details class=proof><summary>{esc(title)} ({len(lines)})</summary><ul>"
            + "".join(f"<li>{esc(x.strip(' -'))}</li>" for x in lines[:200])
            + ("<li>…</li>" if len(lines) > 200 else "") + "</ul></details>")


def summary_line(code: str, rec: dict) -> str:
    """One line per client: its loads, and every check that isn't clean, by name."""
    checks = [c for s in rec["skills"] for c in s["checks"]]
    el1 = next((c for c in checks if c["key"] == "EL1"), None)
    loads = (f"{el1['in_scope']:,} loads in the last 30 days" if el1 and el1["outcome"] not in ("NOT CHECKED",)
             else "loads: NOT CHECKED (the import-log text read failed)")
    bad = [c["title"] + (" (card)" if c["card"] else " (support)") for c in checks if c["outcome"] == "available"]
    nc = [c["title"] for c in checks if c["outcome"] in ("NOT CHECKED", "suppressed_for_capability")]
    na = [c["title"] for c in checks if c["outcome"] == "not applicable"]
    out = f"{loads}; {rec['checks_run']}; " + ("all clean except: " + "; ".join(bad) if bad else "all clean")
    if nc:
        out += ". Couldn't check: " + "; ".join(nc)
    if na:
        out += ". Doesn't apply: " + "; ".join(na)
    return out + "."


MARKS: dict = {}  # <runs dir>/verified.json, loaded in main(): {"L1:CO1": {"by", "at", "sha256", "notes"}}


def output_hash(c: dict) -> str:
    """What a verifier's mark vouches for: the card or support output and the whole support note, as written."""
    import hashlib

    text = "\n".join([c.get("card") or "", c.get("support") or "", c.get("note") or ""])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def verified(c: dict) -> dict | None:
    """The verifier's mark (LOCKED 45c): set by a fresh session that re-derived the output, never by the builder.
    It lives apart from the run records (a rebuild rewrites those) and holds when the output's hash still matches."""
    m = MARKS.get(c.get("_tag", ""))
    if not m:
        return None
    if m.get("sha256") != output_hash(c):
        return {**m, "stale": True}
    return m


def checked_badge(c: dict) -> str:
    v = verified(c)
    if v and v.get("stale"):
        return ("<p class=wait>The verifier checked an earlier version of this output; it changed since: check it "
                "again before grading.</p>")
    if v:
        return (f"<p class=ok>Checked by the verifier ({esc(v.get('by', ''))}, {esc(v.get('at', ''))})"
                + (f": {esc(v.get('notes'))}" if v.get("notes") else "") + "</p>")
    return "<p class=wait>Not yet checked by the verifier: don't grade this one yet.</p>"


def _split_note(note: str) -> tuple[str, list[str]]:
    """The support note's visible part (above "Proof:") and its proof lines."""
    head, sep, tail = (note or "").partition("\nProof:\n")
    return head, [x for x in tail.split("\n") if x.strip()] if sep else []


def _proof_html(c: dict, lines: list[str]) -> str:
    loads = [x for x in lines if LOAD_LINE.match(x.strip(" -"))]
    rest = [x for x in lines if x not in loads]
    return ("<details class=proof><summary>Proof: the support note's folded lines, the reads and receipts</summary>"
            + _fold("Folded lines", rest) + _fold("Per-load lines", loads) + proof(c) + "</details>")


def card_item(n: int, code: str, who: str, c: dict) -> str:
    text = c["card"]
    first, *body = text.split("\n")
    tag = re.match(r"^\[(Needs action|Needs a yes)\] ", first)
    first = first[tag.end():] if tag else first
    reply = [r for r in REPLIES if f'"{r}"' in text]
    top, lines = _split_note(c["note"])
    return (f"<article class=item id=g{n}><div class=num>{n}</div><p class=who>{code} · {esc(who)} · "
            f"{esc(c['title'])} · client card</p>{checked_badge(c)}<div class=card>"
            f"<div class=tag>As the client's admin would read it</div><h3>{esc(first)}</h3>"
            f"<p>{lines_html(chr(10).join(body))}</p></div>"
            f"<p class=meta>Reply it asks for: {esc(', '.join(reply) or 'none found')}</p>"
            f"<div class=note><div class=tag>Its support note</div>{lines_html(top)}</div>"
            + rubric("card") + _proof_html(c, lines) + "</article>")


def note_item(n: int, code: str, who: str, c: dict) -> str:
    answer = c.get("support") or ((c.get("record") or {}).get("sentence") or "")
    top, lines = _split_note(c["note"])
    top = "" if top.strip() == NOTE_HEAD else top
    return (f"<article class=item id=g{n}><div class=num>{n}</div><p class=who>{code} · {esc(who)} · "
            f"{esc(c['title'])} · support note</p>{checked_badge(c)}"
            f"<div class=card><div class=tag>As support would read it</div><p>{lines_html(answer)}</p>"
            + (f"<div class=behind>{lines_html(top)}</div>" if top.strip() else "") + "</div>"
            + rubric("note") + _proof_html(c, lines) + "</article>")


CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--line:#dedbd2;--card:#fff;--accent:#2f5d8a;--mark:#fde9a8}
@media (prefers-color-scheme:dark){:root{--bg:#18181a;--fg:#e9e7e2;--muted:#a3a19a;--line:#3a3a3d;--card:#222225;
--accent:#8fb5de;--mark:#6b5a1f}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:1100px;
margin:0 auto;padding:16px}
h1{font-size:22px}h2{border-top:2px solid var(--line);padding-top:16px;margin-top:32px}h3{font-size:16px;margin-top:22px}
table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid var(--line);padding:5px 8px;
vertical-align:top;text-align:left}.rubric{font-size:13px}.rubric caption{text-align:left;color:var(--muted)}
.rubric td[contenteditable]{min-width:180px;background:var(--card)}tr.skip td{color:var(--muted)}
.card{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);padding:10px 14px;
border-radius:6px}.card h4{margin:4px 0 8px;font-size:17px}.tag{font-size:12px;color:var(--muted)}
.note{background:var(--card);border:1px solid var(--line);padding:10px 14px;border-radius:6px;font-size:14px}
.meta{color:var(--muted);font-size:13px}.count{font-size:17px}.item{border-top:1px solid var(--line);
padding:14px 0 6px;position:relative}.num{position:absolute;right:0;top:12px;font-weight:700;color:var(--accent)}
.who{font-size:13px;color:var(--muted);margin:0 0 6px}.lede{font-weight:600}.behind{border-top:1px dashed var(--line);
margin-top:8px;padding-top:6px}.sum li{margin-bottom:6px}.card h3{margin:2px 0 8px;font-size:17px}.k{font-weight:600}.record li{margin-bottom:8px}
details.proof{font-size:13px;color:var(--muted);margin:4px 0}mark{background:var(--mark);color:inherit}
code{font-size:12px}summary{cursor:pointer}.ok{color:#2e7d32;font-size:13px;margin:2px 0}
.wait{color:#a15c00;font-size:13px;margin:2px 0}
"""


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--baseline", type=Path, help="earlier run records to compare against (the dry run's)")
    p.add_argument("--title", default="The graded rerun")
    p.add_argument("--intro", default="")
    a = p.parse_args(argv)
    if REPO in a.out.resolve().parents:
        print("refused: the grading page holds real names; it goes to the private reports folder, never the repo")
        return 2
    who = names()
    recs = {}
    for f in sorted(a.runs.glob("live-run-L*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        recs[r["org"]] = r
    base = {}
    if a.baseline:
        for f in sorted(a.baseline.glob("live-run-L*.json")):
            r = json.loads(f.read_text(encoding="utf-8"))
            base[r["org"]] = r
    mp = a.runs / "verified.json"
    if mp.exists():
        MARKS.update(json.loads(mp.read_text(encoding="utf-8")))
    for code_, r in recs.items():
        for s_ in r["skills"]:
            for c in s_["checks"]:
                c["_tag"] = f"{code_}:{c['key']}"
    cards, notes, rows = [], [], []
    for code in ORDER:
        if code not in recs:
            continue
        for s_ in recs[code]["skills"]:
            for c in s_["checks"]:
                if c["card"]:
                    cards.append((code, c))
                elif c["audience"] == "support" and (c.get("support") or c["note"]):
                    notes.append((code, c))
        changed = ""
        if a.baseline and code in base:
            bc = {c["key"]: c for s_ in base[code]["skills"] for c in s_["checks"]}
            ch = [f"{c['title']}: {bc[c['key']]['outcome']} → {c['outcome']}" for s_ in recs[code]["skills"]
                  for c in s_["checks"] if c["key"] in bc and bc[c["key"]]["outcome"] != c["outcome"]]
            changed = "<br><span class=meta>Since the saved reads: " + esc("; ".join(ch) or "no outcome changed") + "</span>"
        rows.append(f"<li><b>{code} · {esc(who.get(code, code))}</b>: {esc(summary_line(code, recs[code]))}{changed}</li>")
    n = 0
    card_html, note_html = [], []
    for code, c in cards:
        n += 1
        card_html.append(card_item(n, code, who.get(code, code), c))
    for code, c in notes:
        n += 1
        note_html.append(note_item(n, code, who.get(code, code), c))
    records = "".join(
        f"<details class=proof><summary>{code} run record ({esc(recs[code]['checks_run'])})</summary><ul>"
        + "".join(f"<li><b>{esc(c['title'])}</b>: {lines_html(c['record_line'])}</li>"
                  for s_ in recs[code]["skills"] for c in s_["checks"]) + "</ul></details>"
        for code in ORDER if code in recs)
    page = (f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,"
            f"initial-scale=1'><title>Rerun grading</title><style>{CSS}</style></head><body>"
            f"<h1>{esc(a.title)}</h1><p class=count><b>{n} to grade:</b> {len(cards)} client cards, then "
            f"{len(notes)} support notes. Three questions each (LOCKED 45c); whether a number, name, date, cause "
            f"or step is right is the verifier's, shown as a checked mark on each output "
            f"({sum(1 for _c, c in cards + notes if verified(c) and not verified(c).get('stale'))} of {n} checked). "
            f"Folds hold only proof.</p>"
            f"<p class=meta>Private: real names, never published or committed. {esc(a.intro)}</p>"
            f"<h2>The six clients, one line each</h2><ul class=sum>{''.join(rows)}</ul>"
            f"<h2>Client cards ({len(cards)})</h2>{''.join(card_html)}"
            f"<h2>Support notes ({len(notes)})</h2>{''.join(note_html)}"
            f"<h2>Proof</h2>{records}</body></html>")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(page, encoding="utf-8")
    print(f"wrote {a.out} ({len(recs)} clients)")
    return 0


def hashes(runs: Path) -> dict:
    """Each output's hash, for a verifier writing verified.json: python3 -I rules/grading_page.py --hashes DIR."""
    out = {}
    for f in sorted(runs.glob("live-run-L*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        for s_ in r["skills"]:
            for c in s_["checks"]:
                if c["audience"] in ("client", "support"):
                    out[f"{r['org']}:{c['key']}"] = {"audience": c["audience"], "title": c["title"],
                                                     "sha256": output_hash(c)}
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--hashes"]:
        print(json.dumps(hashes(Path(sys.argv[2]).expanduser()), indent=1))
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
