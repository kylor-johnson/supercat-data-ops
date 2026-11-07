"""Freeze one client's live-run reads for the runner's test (plan/tasks/LIVE_RUN.md: "a test that runs it on a frozen
copy of one client's reads"). Reads the private raw/live_2026-11-06/live_run/<read>_<org>.json and writes
evals/fixtures/live_run_L3/<read>_1.json with nothing real left in it:

- the org id becomes 1 (the runner is called with --org 1=L3);
- every item-number-like token (two to four letters, then digits: product numbers and picture names) becomes IT<nnnn>,
  the same token every time, so a picture still matches its product; the "-S" suffix and the extension are kept;
- every email address becomes buyer<n>@example.com; order numbers keep their shape with the rep prefix replaced;
- the SQL text is dropped (it names the real org id); the receipt line is kept with the org id replaced.

Counts, dates, feed labels, severities and the import log's wording are kept: they are what the checks read. Run from
the repo root: python3 -I agents/data_ops/evals/extract/live_run_freeze.py [org_id] [code]

Hardening (plan/tasks/HARDEN.md, main track step 2) adds freeze_fx(): one check's input, built by the live runner's
own builder (rules/run_live.py) from the saved reads and then scrubbed, for a golden case. On top of the scrub above:
- rep and customer names become "Rep <word>" and "Customer <word>" (Anvil, Basalt, ...; the order reads carry both;
  no digit, since the claim check reads a digit as a number);
- a custom export type (a client's name; private export_types.txt) becomes "X<n>" (a digit, so the ERP is unnamed);
- customer numbers in the log's or the ERP's words ("Customer # = 1407", "customerid for 1738C") become C<nnnn>; a
  4+ digit number in parentheses (a PO number) becomes (N); a QuickBooks DocNumber (it can hold a rep's name) and
  TxnId are replaced;
- a long list in a picture input is cut to a sample (SAMPLE) after its counts are taken, and the read's size and
  LIMIT are kept (files_read), so the check sees the read was at its limit;
- an import-log row with more issue patterns than ISSUES_CAP keeps its largest ones (said in the fixture's "frozen").
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

_CLI = __name__ == "__main__"  # imported by harden_build.py: no command-line arguments read
ORG = int(sys.argv[1]) if _CLI and len(sys.argv) > 1 else 302
CODE = sys.argv[2] if _CLI and len(sys.argv) > 2 else "L3"
RAW = Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-06" / "live_run"
OUT = Path(__file__).resolve().parents[1] / "fixtures" / f"live_run_{CODE}"
ITEM = re.compile(r"\b([A-Za-z]{2,4})(\d{3,4})\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ORDER = re.compile(r"\b\d{6}(-\d{6,8}-)")
_items: dict[str, str] = {}
_mails: dict[str, str] = {}


def scrub(s: str) -> str:
    s = EMAIL.sub(lambda m: _mails.setdefault(m.group(0).lower(), f"buyer{len(_mails) + 1}@example.com"), s)
    s = ORDER.sub(lambda m: "100001" + m.group(1), s)

    def item(m: re.Match) -> str:
        key = m.group(0).lower()
        out = _items.setdefault(key, f"it{len(_items) + 1:04d}")
        return out.upper() if m.group(0)[0].isupper() else out
    return ITEM.sub(item, s)


def walk(x):
    if isinstance(x, str):
        return scrub(x)
    if isinstance(x, list):
        return [walk(v) for v in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


# ------------------------------------------------------------------ per-check inputs (hardening, main track step 2)

SAMPLE = 20
ISSUES_CAP = 40
_names: dict[str, str] = {}
_custnums: dict[str, str] = {}
_exporters: dict[str, str] = {}
CUSTNUM = re.compile(r"(Customer # = |customerid for |Customer number: )(\w+)")
DOCNUM = re.compile(r"DocNumber=.*? is assigned")
TXNID = re.compile(r"TxnId=\d+")
PARENS_NUM = re.compile(r"\((\d{4,})\)")
NAME_KEYS = {"customer": "Customer", "rep_name": "Rep", "bill_to_company_name": "Customer"}


def _export_types() -> set[str]:
    p = Path(os.environ.get("DATAOPS_EXPORT_TYPES", "~/scratch/dataops/private/export_types.txt")).expanduser()
    return {x.strip().lower() for x in p.read_text(encoding="utf-8").splitlines() if x.strip()} if p.exists() else set()


def scrub_text(s: str) -> str:
    s = scrub(s)
    s = CUSTNUM.sub(lambda m: m.group(1) + _custnums.setdefault(m.group(2), f"C{len(_custnums) + 1:04d}"), s)
    s = DOCNUM.sub(lambda m: f"DocNumber=D{len(_custnums) % 97 + 1} is assigned", s)  # a QuickBooks document name
    s = TXNID.sub("TxnId=N", s)
    return PARENS_NUM.sub("(N)", s)


WORDS = ("Anvil", "Basalt", "Cobalt", "Dune", "Ember", "Fern", "Granite", "Harbor", "Indigo", "Jute", "Kelp", "Lichen",
         "Moss", "Nickel", "Onyx", "Pewter", "Quartz", "Reed", "Slate", "Topaz", "Umber", "Vellum", "Walnut", "Xenon",
         "Yarrow", "Zinc")  # plain words, none a first name


def _letters(n: int) -> str:
    """1 -> Anvil, 26 -> Zinc, 27 -> Anvil Anvil: a pseudonym with no digit (the claim check reads a digit as a number
    to cite) and no bare letters (two letters can be a client's shortname)."""
    out = []
    while n:
        n, r = divmod(n - 1, 26)
        out.insert(0, WORDS[r])
    return " ".join(out)


def _name(kind: str, v):
    if not v:
        return v
    n = sum(1 for k in _names if k.startswith(kind + ":")) + 1
    return _names.setdefault(f"{kind}:{str(v).strip().lower()}", f"{kind} {_letters(n)}")


def walk_fx(x, key: str = ""):
    if key in NAME_KEYS:
        return _name(NAME_KEYS[key], x)
    if isinstance(x, str):
        return scrub_text(x)
    if isinstance(x, list):
        return [walk_fx(v) for v in x]
    if isinstance(x, dict):
        return {k: walk_fx(v, k) for k, v in x.items()}
    return x


def freeze_fx(org: int, code: str, key: str) -> dict:
    """One check's input from the saved reads, scrubbed (see the module doc). Imports the live runner's builders."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "rules"))
    import run_live

    r = run_live.Reads(RAW, org)
    r.code = code
    fx, _gaps = run_live.BUILD[key](r)
    notes = [f"live run 2026-11-06, client {code}, check {key}; built by rules/run_live.py and scrubbed by "
             f"evals/extract/live_run_freeze.py freeze_fx"]
    exporters = _export_types()
    org_ = fx.get("org")
    if isinstance(org_, dict) and str(org_.get("code") or "").lower() in exporters:
        org_["code"] = _exporters.setdefault(org_["code"].lower(), f"X{len(_exporters) + 1}")
        notes.append("custom export type replaced by an X-code")
    for row in fx.get("ledger") or []:
        if len(row.get("issues") or []) > ISSUES_CAP:
            row["issues"] = sorted(row["issues"], key=lambda i: -int(i["rows"]))[:ISSUES_CAP]
            notes.append(f"import-log rows keep their {ISSUES_CAP} largest issue patterns")
    for k in ("missing", "no_name", "candidate_files", "refused_names"):
        if isinstance(fx.get(k), list) and len(fx[k]) > SAMPLE:
            notes.append(f"{k}: {len(fx[k])} entries, a sample of {SAMPLE} kept")
            fx[k] = fx[k][:SAMPLE]
    out = walk_fx(fx)
    out["frozen"] = "; ".join(dict.fromkeys(notes))
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(RAW.glob(f"*_{ORG}.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        frozen = {"receipt": str(d.get("receipt", "")).replace(f"org {ORG}", "org 1"), "org_id": 1,
                  "as_of": d.get("as_of"), "read": d.get("read") or p.stem.rsplit("_", 1)[0],
                  "frozen": f"live run 2026-11-06, client {CODE}; scrubbed by evals/extract/live_run_freeze.py",
                  "rows": walk(d["rows"])}
        (OUT / f"{p.stem.rsplit('_', 1)[0]}_1.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n",
                                                                encoding="utf-8")
        n += 1
    print(f"froze {n} reads of {CODE} into {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
