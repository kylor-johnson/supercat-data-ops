"""Re-word a built run's fixed-wording rows from today's code, with no model call (Kylor, 2026-12-02: "yes" to fixing
the picture and Details causes in code and freezing for his marks instead of another 500k run).

A fixed row's words come from fixed_wording.py, so a code fix applies to a built run without the writer; a row the
model wrote whose kind has since moved into fixed_wording.py takes the fixed words too. The checks
(cold reader, judge) ran on the old words, so a row whose words change here is marked unread by the checks, never passed; a
fixed row the run's budget didn't reach gets its words and the same mark. Model-written rows are left as they are.
Since LOCKED 58 (Kylor, 2026-12-03) the model checks gate nothing: the mark is kept as a plain flag on the row
("model_unread") for support, not as a failed check on the page; the orchestrator's row-by-row review is the gate.
The pages are written again from the updated accounts.

    python3 -I agents/data_ops/rules/refresh_fixed.py <run folder> --day <day>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import client_voice as CV  # noqa: E402
import fixed_wording as FW  # noqa: E402
import import_account as IA  # noqa: E402

CHANGED = "the words changed in code after the reader and judge ran; they haven't read these"
UNREACHED = "the run's budget ran out before the reader and judge reached this row"


def backfill(acc: dict) -> None:
    """Values a newer build puts on a row that this run was built before (no new read: the same saved reads, as the
    repo's scrubbed fixtures keep them). 12-02 (Kylor's Candidate 3 marks): the quotes row's count of quotes the ERP
    took ("sent"), from the orders read's by-type counts."""
    f = IA.FIXTURES / f"{acc['code']}.json"
    if not f.is_file():
        return
    o = (json.loads(f.read_text(encoding="utf-8")).get("orders") or {})
    if o.get("by_type") is None:
        return
    sent = sum(int(bt.get("exported") or 0) for bt in o["by_type"] if IA._noun(bt) == "quote")
    for line in acc["lines"]:
        for r in line["rows"]:
            sl = (r.get("yes_src") or {}).get("slots")
            if r.get("pattern") == "row.quotes_waiting" and isinstance(sl, dict) and "sent" not in sl:
                sl["sent"] = sent


def refresh(acc: dict, names: dict) -> tuple[int, int]:
    """Re-word the account's fixed rows; returns (changed, filled)."""
    backfill(acc)
    fx = (lambda t: IA.real_names(t, names))
    g = CV.gold()
    changed = filled = 0
    for line in acc["lines"]:
        for r in line["rows"]:
            v = r.get("voice")
            src = CV.source_of(line, acc, fx)
            acts = CV.actions(line, r, src)
            w = FW.face(acc, line, r, src, acts, fx)
            if not w:
                continue
            by = {a["key"]: a for a in acts}
            new = {"head": w["head"], "source": w["source"], "steps": w["steps"],
                   "choices": [{"key": k, "kind": by[k]["kind"], "text": t, "value": by[k].get("value")}
                               for k, t in w["choices"].items() if k in by]}
            if v and all(v.get(k) == new[k] for k in new):
                if v.get("failed") in ([CHANGED], [UNREACHED]):  # an earlier refresh's mark (before LOCKED 58)
                    r["voice"] = dict(v, failed=[], model_unread=v["failed"][0])
                continue
            if v:  # a model-written row whose kind now has fixed wording takes it too (12-02 second wave)
                r["voice"] = dict(v, **new, fixed=True, failed=[], model_unread=CHANGED, refreshed=True)
                changed += 1
            else:
                r["voice"] = dict(new, kind=g["rows"][CV.gold_kind(line, r, src, acts)]["kind"],
                                  source_kind=src["kind"], fixed=True, version=CV.VERSION, failed=[], model_unread=UNREACHED,
                                  refreshed=True, cited=[])
                filled += 1
    return changed, filled


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--day", required=True)
    a = ap.parse_args()
    out = Path(a.run).expanduser()
    names = json.loads((CV.PRIVATE_ROOT / "import_account_names.json").read_text(encoding="utf-8"))
    accounts = [json.loads(f.read_text(encoding="utf-8"))
                for f in sorted(out.glob("L*.json"), key=lambda p: int(p.stem[1:]))]
    for acc in accounts:
        c, f = refresh(acc, names)
        (out / f"{acc['code']}.json").write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
        print(f"{acc['code']}: {c} fixed rows re-worded, {f} unreached fixed rows filled")
    page = IA.page_html(accounts, names, "Import accounts",
                        "Private: one page per client, only what each client's admin reads and acts on. Built by "
                        f"rules/import_account.py v{IA.VERSION}, fixed rows re-worded by rules/refresh_fixed.py. "
                        f"Everything for support is in import_account_{a.day}_support.html beside this page.")
    sup = IA.support_html(accounts, names, "Import accounts: for support")
    page = IA.client_words(IA.real_names(page, names))
    sup = IA.real_names(sup, names)
    (out / f"import_account_{a.day}.html").write_text(page, encoding="utf-8")
    (out / f"import_account_{a.day}_support.html").write_text(sup, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
