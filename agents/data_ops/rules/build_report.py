#!/usr/bin/env python3
"""Build the data ops run report: one HTML page from the run records in the private folder.

    python3 -I agents/data_ops/rules/build_report.py            # from the repo root

Reads $DATAOPS_PRIVATE/runs/*.json (default ~/scratch/dataops/private), writes
$DATAOPS_PRIVATE/reports/data-ops-report-<date>.html and prints its path. Real org names come
from $DATAOPS_PRIVATE/org_names.json when present (pseudonym -> name); otherwise pseudonyms only.
The report never leaves the private folder: it names orgs and carries order counts.
"""

from __future__ import annotations

import html
import json
import os
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

PRIVATE = Path(os.environ.get("DATAOPS_PRIVATE", "~/scratch/dataops/private")).expanduser()
OUTCOME = {"available": ("Needs attention", "attn"), "useful_empty": ("Nothing to report", "ok"),
           "suppressed_for_capability": ("Not checked", "nc")}
CONTRACT_TITLE = {"BC-DO-01-L4": "Orders stored but held back from the ERP",
                  "BC-DO-06": "Orders sent from the iPad that were never stored",
                  "BC-DO-07": "Reps on an app build that can lose an order or send one twice"}

CSS = """
:root{--bg:#f7f6f2;--fg:#1d1c1a;--muted:#6b675f;--line:#dedbd3;--card:#ffffff;--attn:#b4531a;--ok:#2f6b3a;--nc:#8a7f6a;--accent:#1f4e79}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#171614;--fg:#ece9e2;--muted:#a39d91;--line:#33302b;--card:#1f1e1b;--attn:#e8824a;--ok:#7fc48a;--nc:#b5a98f;--accent:#8fb8e0;color-scheme:dark}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:960px;margin:0 auto}h1{font-size:1.5rem;margin:0 0 4px}h2{font-size:1.1rem;margin:28px 0 8px}
.meta{color:var(--muted);font-size:.9rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600;font-size:.85rem}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:.8rem;font-weight:600;color:#fff}.attn{background:var(--attn)}.ok{background:var(--ok)}.nc{background:var(--nc)}
.sent{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px;margin:6px 0}.facts{color:var(--muted);font-size:.85rem}
.wrap{overflow-x:auto}
"""


def render_card(text: str) -> str:
    """Draw an admin card (rules/common.py card()) as HTML: tag, headline, body, steps, rows, checked line."""
    lines = text.split("\n")
    out, mode = [], None
    first = lines[0]
    if first.startswith("[") and "] " in first:
        tag, head = first[1:].split("] ", 1)
        cls = {"Needs action": "attn", "All good": "ok"}.get(tag, "nc")
        out.append(f"<span class='pill {cls}'>{html.escape(tag)}</span><h3>{html.escape(head)}</h3>")
    else:
        out.append(f"<p>{html.escape(first)}</p>")
    for line in lines[1:]:
        if line == "How to fix it:":
            out.append("<h4>How to fix it</h4><ol>"); mode = "ol"; continue
        if line in ("The orders:", "The order:"):
            if mode: out.append(f"</{mode}>")
            out.append(f"<h4>{html.escape(line[:-1])}</h4><ul>"); mode = "ul"; continue
        if mode == "ol" and line[:1].isdigit() and ". " in line:
            out.append(f"<li>{html.escape(line.split('. ', 1)[1])}</li>"); continue
        if mode == "ul" and line.startswith("- "):
            out.append(f"<li>{html.escape(line[2:])}</li>"); continue
        if mode:
            out.append(f"</{mode}>"); mode = None
        cls = " class='facts'" if line.startswith("What we checked:") else ""
        out.append(f"<p{cls}>{html.escape(line)}</p>")
    if mode:
        out.append(f"</{mode}>")
    return "".join(out)


def main() -> int:
    runs_dir = PRIVATE / "runs"
    names = {}
    np = PRIVATE / "org_names.json"
    if np.is_file():
        names = json.loads(np.read_text(encoding="utf-8"))
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(runs_dir.glob("*.json"))]
    if not records:
        print("no run records", file=sys.stderr)
        return 2
    by_contract: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_contract[r["contract"]].append(r)
    release = records[0].get("release_id", "")
    today = date.today().isoformat()
    parts = [f"<title>Data Ops Run Report</title><style>{CSS}</style><main>",
             f"<h1>Data ops run report</h1><div class='meta'>Built {today} from {len(records)} run records; release {html.escape(release)}. "
             "Read-only checks; nothing was changed on any org. Orgs are named from the private key; this page stays in the private folder.</div>"]
    attn = [r for r in records if r["outcome"] == "available"]
    parts.append(f"<h2>Summary</h2><p>{len(attn)} of {len(records)} runs need attention; "
                 f"{sum(1 for r in records if r['outcome']=='useful_empty')} found nothing; "
                 f"{sum(1 for r in records if r['outcome']=='suppressed_for_capability')} could not run.</p>")
    for contract, recs in by_contract.items():
        parts.append(f"<h2>{html.escape(CONTRACT_TITLE.get(contract, contract))}</h2>")
        parts.append("<div class='wrap'><table><tr><th>Org</th><th>Window</th><th>Result</th><th>Evaluated</th><th>Record</th></tr>")
        for r in sorted(recs, key=lambda x: (x["outcome"] != "available", x["org"])):
            label, cls = OUTCOME.get(r["outcome"], (r["outcome"], "nc"))
            win = r["inputs"].get("window")
            win_s = f"{win['from']} to {win['to']}" if isinstance(win, dict) else f"last {r['inputs'].get('window_days', '?')} days"
            org = names.get(r["org"], r["org"])
            parts.append(f"<tr><td>{html.escape(org)}</td><td>{html.escape(win_s)}</td><td><span class='pill {cls}'>{label}</span></td>"
                         f"<td>{r['evaluated']} of {r['in_scope']}</td><td class='facts'>{html.escape(r['run_id'])}</td></tr>")
        parts.append("</table></div>")
        for r in sorted(recs, key=lambda x: (x["outcome"] != "available", x["org"])):
            if r["outcome"] != "available":
                continue
            org = names.get(r["org"], r["org"])
            parts.append(f"<div class='sent'><div class='facts'>{html.escape(org)}</div>{render_card(r['sentence'])}"
                         f"<div class='facts'>{html.escape(r['contract_version'])}; {html.escape(r['rule'])}; "
                         f"banned claims: {'none' if not r['banned_hits'] else html.escape(str(r['banned_hits']))}"
                         + (f"; gaps: {html.escape('; '.join(r['gaps']))}" if r.get("gaps") else "") + "</div></div>")
    parts.append("<h2>How to read this</h2><p>Every card is produced by a fixed rule from templates that name their facts; "
                 "no number is typed by hand. 'What we checked: N of M' is what the check actually covered. 'Not checked' is never a pass. "
                 "A sentence that needs attention is a review item for the org's admin; in phase 1 SuperCat support is the reader.</p></main>")
    out_dir = PRIVATE / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"data-ops-report-{today}.html"
    out.write_text("\n".join(parts), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
