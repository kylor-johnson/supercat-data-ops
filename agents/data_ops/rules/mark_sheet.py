"""Kylor's marking sheet for a frozen candidate (Felix's human-test note, F12; FELIX_PARTS_MAP gap 1).

One card per written row, shown as the client sees it (face, then Details folded), with four pass/fail questions,
a failure tag and a note. No model verdict is shown: his read comes first. Marks autosave in the browser and are
saved as a JSON file he downloads; `--import` copies that file into the private marks folder, where it becomes the
judge's calibration set. A row he has marked is never brought back to him unless its words change (row_key).

    python3 -I agents/data_ops/rules/mark_sheet.py --build <frozen run folder> --candidate <name>
    python3 -I agents/data_ops/rules/mark_sheet.py --import <downloaded marks.json>

The sheet carries real names, so it is written only into the private folder, never the repo.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import client_voice as CV  # noqa: E402

PRIVATE = CV.PRIVATE_ROOT
MARKS = PRIVATE / "marks"

QUESTIONS = [  # (key, the question, what a pass means)
    ("right", "Right", "The problem and every value on it are true."),
    ("clear", "Clear", "The ten-year admin gets it from the face alone."),
    ("fix", "Right fix", "The fix fits how this file arrives, and says who does it."),
    ("send", "Would send", "You'd send this row to the client as it is."),
]
TAGS = ["Wrong fact", "Unclear word", "Wrong fix", "Wrong who", "Shouldn't be flagged", "Too long", "Missing value",
        "Other"]


def rows_of(folder: Path, names: dict) -> list[dict]:
    """Every row that carries written words, in page order, with what the card shows."""
    out = []
    for f in sorted(folder.glob("L*.json"), key=lambda p: int(p.stem[1:])):
        acc = json.loads(f.read_text(encoding="utf-8"))
        fix = (lambda t: __import__("import_account").real_names(t, names))
        for line in acc["lines"]:
            for r in line["rows"]:
                v = r.get("voice")
                if not v:
                    continue
                out.append({
                    "id": f"{acc['code']}:{CV.row_key(line, r)}",
                    "client": names.get(acc["code"], acc["code"]),
                    "code": acc["code"],
                    "file": ("Coming in: " if line["direction"] == "in" else "Going out: ") + fix(line["file"]),
                    "head": fix(v.get("head") or ""),
                    "source": fix(v.get("source") or ""),
                    "steps": [fix(s) for s in v.get("steps") or []],
                    "choices": [fix(c.get("text") or "") for c in v.get("choices") or []],
                    "details": CV.details_of(r, fix),
                    "flag": flag_of(v),
                    "as_of": acc.get("as_of") or "",
                })
    return out


def flag_of(v: dict) -> str:
    """One plain line when the checks didn't pass a row, so Kylor knows where to read hard (12-02: he chose to mark a
    candidate whose checks still fail some rows, rather than another full run). Empty when they passed."""
    f = v.get("failed") or []
    if not f:
        return ""
    if v.get("refreshed"):
        return "Checks: these words came from a code fix after the checks ran; they haven't read them."
    first = re.sub(r"^cold reader \((ten_year|technical)\) couldn't act on it: ", lambda m: (
        "the ten-year admin" if m.group(1) == "ten_year" else "the technical admin") + " stuck on: ", f[0])
    return "Checks failed it: " + first[:220] + ("…" if len(first) > 220 else "")


def _face(r: dict) -> tuple:
    return (r["head"], r["source"], tuple(r["steps"]), tuple(r["choices"]))


def only_new(rows: list[dict], names: dict) -> list[dict]:
    """Leave out every row Kylor already marked whose words are the same as when he marked it; tag the rest "Changed
    since you marked it" or "Not read yet" (Felix: the next candidate is retested only on what changed or is new)."""
    seen = {}
    for f in sorted(MARKS.glob("candidate*.json")) if MARKS.is_dir() else []:
        d = json.loads(f.read_text(encoding="utf-8"))
        marked = {k for k, m in (d.get("rows") or {}).items() if any(v for v in m.values())}  # a note alone counts as read
        for r in rows_of(PRIVATE / "reports" / d["candidate"], names):
            if r["id"] in marked:
                seen[r["id"]] = _face(r)
    out = []
    for r in rows:
        if r["id"] in seen and seen[r["id"]] == _face(r):
            continue
        out.append(dict(r, why_here="Changed since you marked it" if r["id"] in seen else "Not read yet"))
    return out


def _day(iso: str) -> str:
    """Kylor 12-02 found a row the client had fixed a week earlier: the card says how old its data is."""
    from datetime import date
    try:
        return date.fromisoformat(iso[:10]).strftime("%B %-d")
    except ValueError:
        return iso


def card(i: int, r: dict) -> str:
    e = html.escape
    steps = "".join(f"<li>{e(s)}</li>" for s in r["steps"])
    choices = "".join(f"<li>{e(c)}</li>" for c in r["choices"])
    det = "".join(f"<li>{e(d)}</li>" for d in r["details"])
    qs = "".join(
        f'<div class="q"><span class="ql" title="{e(why)}">{e(label)}</span>'
        f'<label><input type="radio" name="{e(r["id"])}|{k}" value="pass"> Pass</label>'
        f'<label><input type="radio" name="{e(r["id"])}|{k}" value="fail"> Fail</label>'
        f'<span class="why">{e(why)}</span></div>' for k, label, why in QUESTIONS)
    tags = "".join(f'<option>{e(t)}</option>' for t in TAGS)
    return f"""<section class="card" data-id="{e(r['id'])}">
<div class="meta"><b>{i}. {e(r['client'])}</b> · {e(r['file'])}{(" · data as of " + e(_day(r["as_of"]))) if r.get("as_of") else ""}{(" · " + e(r["why_here"])) if r.get("why_here") else ""}</div>
{f'<div class="flag">{e(r["flag"])}</div>' if r.get("flag") else ""}<div class="face"><p class="head">{e(r['head'])}</p><p class="src">{e(r['source'])}</p>
<ol>{steps}</ol><p class="cl">Choices</p><ul class="ch">{choices}</ul>
<details><summary>Details</summary><ul>{det}</ul></details></div>
<div class="marks">{qs}
<div class="q"><span class="ql">If it fails, mostly</span><select name="{e(r['id'])}|tag"><option value=""></option>{tags}</select></div>
<div class="q"><textarea name="{e(r['id'])}|note" rows="2" placeholder="One line: what's wrong, in your words"></textarea></div>
</div></section>"""


def page(rows: list[dict], candidate: str) -> str:
    cards = "\n".join(card(i + 1, r) for i, r in enumerate(rows))
    ids = json.dumps([r["id"] for r in rows])
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mark {html.escape(candidate)}</title><style>
:root{{--bg:#fafaf8;--fg:#1d1d1b;--mute:#6b6b66;--line:#e2e1dc;--card:#fff;--pass:#1f7a3f;--fail:#b3261e}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161615;--fg:#ecebe6;--mute:#a3a29c;--line:#33322f;--card:#1e1e1c}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;margin:0;padding:0 16px 80px}}
header{{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 0;z-index:2}}
h1{{font-size:18px;margin:0 0 4px}} .bar{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;color:var(--mute)}}
button{{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}}
main{{max-width:860px;margin:0 auto}} .card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:16px 0}}
.card.done{{border-left:4px solid var(--pass)}} .card.failed{{border-left:4px solid var(--fail)}}
.meta{{color:var(--mute);font-size:13px;margin-bottom:8px}} .head{{font-weight:600;margin:0 0 6px}} .src{{color:var(--mute);margin:0 0 6px}}
.cl{{margin:8px 0 2px;font-size:13px;color:var(--mute)}} details{{margin-top:8px;color:var(--mute);font-size:13px}}
.marks{{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}} .q{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:4px 0}}
.ql{{width:110px;font-weight:600}} .why{{color:var(--mute);font-size:13px}} textarea,select{{font:inherit;width:100%;max-width:560px;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:6px}}
select{{width:auto}} .flag{{font-size:13px;color:var(--fail);margin:0 0 6px}}
</style></head><body><header><main><h1>Mark {html.escape(candidate)}</h1>
<div class="bar"><span id="count"></span><button id="save">Save marks file</button>
<span>Marks keep in this browser as you go. Save the file when done (or any time).</span></div></main></header>
<main><p>Read each row as the client would, before anything else. Four pass/fail questions; a fail gets a tag and one line. Hover a question for what a pass means.</p>
{cards}</main>
<script>
const IDS={ids}, KEY="marks:{html.escape(candidate)}", Q={json.dumps([q[0] for q in QUESTIONS])};
let m={{}}; try{{m=JSON.parse(localStorage.getItem(KEY)||"{{}}")}}catch(e){{m={{}}}}
function put(){{try{{localStorage.setItem(KEY,JSON.stringify(m))}}catch(e){{}}; paint()}}
function paint(){{let done=0;document.querySelectorAll(".card").forEach(c=>{{const r=m[c.dataset.id]||{{}};
 const all=Q.every(k=>r[k]);if(all)done++;c.classList.toggle("done",all&&Q.every(k=>r[k]==="pass"));
 c.classList.toggle("failed",Q.some(k=>r[k]==="fail"))}});document.getElementById("count").textContent=done+" of "+IDS.length+" rows marked"}}
document.querySelectorAll("input,select,textarea").forEach(el=>{{const [id,k]=el.name.split("|");const r=m[id]||{{}};
 if(el.type==="radio"){{el.checked=r[k]===el.value}}else if(r[k])el.value=r[k];
 el.addEventListener(el.tagName==="TEXTAREA"?"input":"change",()=>{{(m[id]=m[id]||{{}})[k]=el.value;put()}})}});
document.getElementById("save").onclick=()=>{{const b=new Blob([JSON.stringify({{candidate:"{html.escape(candidate)}",saved:new Date().toISOString(),rows:m}},null,1)],{{type:"application/json"}});
 const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="marks_{html.escape(candidate)}.json";a.click()}};
paint();
</script></body></html>"""


def freeze(run: Path, candidate: str) -> Path:
    """Copy the run folder into private reports/ with a sha256 list; the copy is the candidate, never edited."""
    dest = PRIVATE / "reports" / candidate
    if dest.exists():
        raise SystemExit(f"{dest} exists: a frozen candidate is never overwritten")
    shutil.copytree(run, dest, ignore=shutil.ignore_patterns("voice_log.jsonl"))
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in sorted(dest.iterdir()) if p.is_file()]
    (dest / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build")
    ap.add_argument("--candidate", default="candidate1")
    ap.add_argument("--freeze", action="store_true", help="copy the run into private reports/<candidate> first")
    ap.add_argument("--import", dest="imp")
    ap.add_argument("--only-new", action="store_true", help="only rows that changed since he marked them, or he hasn't read")
    a = ap.parse_args()
    if a.imp:
        src = Path(a.imp).expanduser()
        d = json.loads(src.read_text(encoding="utf-8"))
        MARKS.mkdir(parents=True, exist_ok=True)
        dest = MARKS / f"{d['candidate']}_{d['saved'][:10]}.json"
        shutil.copy(src, dest)
        n = sum(1 for r in d["rows"].values() if all(r.get(k) for k, _, _ in QUESTIONS))
        print(f"imported {n} fully marked rows to {dest}")
        return 0
    run = Path(a.build).expanduser()
    if a.freeze:
        run = freeze(run, a.candidate)
    names = json.loads((PRIVATE / "import_account_names.json").read_text(encoding="utf-8"))
    rows = rows_of(run, names)
    if a.only_new:
        rows = only_new(rows, names)
    out = run / f"mark_{a.candidate}.html"
    out.write_text(page(rows, a.candidate), encoding="utf-8")
    print(f"{len(rows)} rows on {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
