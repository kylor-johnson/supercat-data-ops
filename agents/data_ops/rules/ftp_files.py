"""The saved FTP set, read-only, and the failing value a row names (Kylor's read of the 11-20d pages, rule 4; plan/tasks/
PLUMBING.md, last section). eCat's messages name the record but not the value (customer.rb:51 validates the buyer email;
its message names only the customer number), so the value is read from the file the message came from:

1. the file: the saved copy of that file type whose name stamp is closest to the load's time (eCat renames a file
   <name>.<YYYYMMDD-HHMM>.bak or .failed when it has read it, app/models/importer/org_importer.rb:1418), within
   MATCH_MINUTES; none: the source file isn't in the saved set, which the support file says (never the face);
2. the line: eCat's line number is the file's physical line, the header line 1 (FileReader, app/models/file_reader.rb:
   59-89); the record on it is checked against the message's own key (customer number, item code) before a value is
   taken, and where they differ the key is looked up instead;
3. the value: the column the message names (a buyer email, an address, a text eCat cut, an option group's code), or
   for a line eCat couldn't read, the line itself with its record (order or invoice number, customer, date).

A pre-filled correction only where the fix is mechanical and certain (an email with a space, a doubled @, a trailing
dot): suggest_email. A text over its limit gets a shortened suggestion that fits: shorten.

No network: the files were fetched by the orchestrator into PRIVATE/raw/ftp_<day>/<shortname>/data/, with listings/
<shortname>.raw beside them. The code-to-shortname key is private (codes.json in that folder).
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path

# A NUL byte in a client file (L12's sales file has them on its :PARAMS line): Python 3.11+ reads it as an ordinary
# character; 3.9 (this Mac mini's /usr/bin/python3) raises "line contains NUL", which `records` used to swallow, so the
# whole file read as empty (2026-12-01). Swap it for a private-use character around the reader, the same on every Python.
NUL = "\ue000"

MATCH_MINUTES = 20
# The import log's block label -> the file's name on the FTP (FUNDAMENTALS.md 1; the org's own file names)
FEED_FILE = {"Customers": "customers.csv", "Products": "products.csv", "Inventory": "inventory.csv",
             "Option Groups": "option_groups.csv", "Options": "options.csv", "Portal Orders": "order_data.csv",
             "Portal Invoices": "invoice_data.csv", "Portal Invoice Tracking Data": "invoice_tracking_data.csv",
             "Product Stories": "stories.csv", "Sales Data": "sales_data.csv", "Territories": "territories.csv",
             "Kit Items": "kit_items.csv", "Matrix Options": "matrix_options.csv",
             "Contract Prices": "contract_prices.csv", "Taxonomies": "taxonomies.csv"}
STAMP = re.compile(r"^(?P<base>.+?\.csv)\.(?P<d>\d{8})-(?P<t>\d{4})\.(?P<kind>bak|failed)$")
CODE_FILE_STAMP = "app/models/importer/org_importer.rb:1418"
CODE_LINE = "app/models/file_reader.rb:59-89"


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9]", "", h.lower())


class SavedSet:
    """One client's saved FTP files and listing."""

    def __init__(self, root: Path, shortname: str):
        self.root, self.short = Path(root), shortname
        self.dir = self.root / shortname / "data"
        self.files = []
        for p in sorted(self.dir.glob("*")) if self.dir.is_dir() else []:
            m = STAMP.match(p.name)
            if m:
                self.files.append({"base": m.group("base").lower(), "path": p, "kind": m.group("kind"),
                                   "at": datetime.strptime(m.group("d") + m.group("t"), "%Y%m%d%H%M")})
        self._cache: dict = {}

    def for_load(self, feed: str, at: str) -> dict | None:
        """The saved file a load read: same file type, its stamp within MATCH_MINUTES of the load, the closest."""
        base = FEED_FILE.get(feed)
        if not base:
            return None
        t = datetime.fromisoformat(str(at)[:19].replace("T", " "))
        best = None
        for f in self.files:
            if f["base"] != base:
                continue
            gap = abs((f["at"] - t).total_seconds()) / 60
            if gap <= MATCH_MINUTES and (best is None or gap < best[0]):
                best = (gap, f)
        return best[1] if best else None

    def latest(self, base: str, as_of: str) -> dict | None:
        """The newest saved file of a type on or before the as-of day (the latest-file rule)."""
        fs = [f for f in self.files if f["base"] == base and f["at"].date().isoformat() <= as_of]
        return max(fs, key=lambda f: f["at"]) if fs else None

    def lines(self, f: dict) -> list[str]:
        """The file's physical lines, as eCat counts them (line 1 is the header)."""
        k = ("lines", str(f["path"]))
        if k not in self._cache:
            raw = f["path"].read_bytes().decode("utf-8", errors="replace")
            self._cache[k] = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        return self._cache[k]

    def records(self, f: dict) -> tuple[list[str], dict[int, list[str]]]:
        """The header (normalised) and every record by the physical line it starts on."""
        k = ("records", str(f["path"]))
        if k not in self._cache:
            text = "\n".join(self.lines(f)).replace("\x00", NUL)
            rd = csv.reader(io.StringIO(text))
            header, rows, start = None, {}, 1
            try:
                for row in rd:
                    row = [x.replace(NUL, "\x00") for x in row]
                    if header is None:
                        header = [_norm(h) for h in row]
                    else:
                        rows[start] = row
                    start = rd.line_num + 1
            except csv.Error:
                pass
            self._cache[k] = (header or [], rows)
        return self._cache[k]

    def leftovers(self, folder: str = "images") -> list[dict]:
        """The files left in an FTP pictures folder, from the saved listing: name, size, date as listed."""
        p = self.root / "listings" / f"{self.short}.raw"
        if not p.is_file():
            return []
        out, on = [], False
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("sftp>"):
                on = ln.strip() == f"sftp> ls -l {folder}"
                continue
            m = re.match(r"^-\S+\s+\d+\s+\S+\s+\S+\s+(\d+)\s+(\w{3}\s+\d+\s+[\d:]+)\s+(.+)$", ln) if on else None
            if m:
                out.append({"name": m.group(3), "size": int(m.group(1)), "listed": m.group(2)})
        return out


# ------------------------------------------------------------------------------------------------ the value

# A field the customer validations name -> the customers file's column(s) (customer.rb:7-82; customer_importer.rb).
CUSTOMER_FIELDS = [
    ("buyer email", ("buyeremail",)), ("buyer phone", ("buyerphone",)), ("billing address1", ("billtoaddress1",)),
    ("billing address2", ("billtoaddress2",)), ("billing address3", ("billtoaddress3",)),
    ("billing city", ("billtocity",)), ("billing state", ("billtostate",)),
    ("billing post code", ("billtopostcode", "billtozip")), ("billing country", ("billtocountry",)),
    ("default price code", ("defaultpricecode",)), ("terms", ("terms",)), ("shortname", ("billtoshortname",)),
    ("name", ("billtoname",)),
]
SHIPTO_FIELDS = [
    ("address1", ("shiptoaddress1",)), ("address2", ("shiptoaddress2",)), ("address3", ("shiptoaddress3",)),
    ("city", ("shiptocity",)), ("state", ("shiptostate",)), ("post code", ("shiptopostcode", "shiptozip")),
    ("country", ("shiptocountry",)), ("email", ("shiptoemail",)), ("phone", ("shiptophone",)),
    ("ship to name", ("shiptoname",)),
]
# A product field eCat cuts (product_importer_orig.rb:432-445; transforms.rb:159-164) -> the products file's column
PRODUCT_FIELDS = {"dimensions": ("dimensions",), "materials": ("materials",), "longdesc": ("longdesc",),
                  "shortdesc": ("shortdesc",), "mediumdesc": ("mediumdesc",), "features": ("features",),
                  "long_description": ("longdesc",), "short_description": ("shortdesc",),
                  "plist_description": ("mediumdesc",), "materials_description": ("materials",),
                  "product_dimensions_in": ("dimensions",)}
KEY_COLS = {"Customers": ("billtocode",), "Products": ("baseitemcode",), "Inventory": ("baseitemcode", "itemnumber"),
            "Option Groups": ("code",), "Options": ("code",)}
# a line eCat couldn't read: the record it holds, by the columns a Sales Portal file names it with
RECORD_COLS = (("order", ("ordernumber",)), ("invoice", ("invoicenumber",)), ("customer", ("customerbilltonumber",
               "billtocode", "customernumber")), ("name", ("customerbilltoname",)), ("date", ("orderdate", "invoicedate")),
               ("tracking", ("number",)))
QUOTE_ENTRIES = ("line_value_after_quote", "line_unclosed_quote", "line_illegal_quoting", "line_csv_other")
EMAIL = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def _col(header: list[str], names: tuple[str, ...]) -> int | None:
    return next((header.index(n) for n in names if n in header), None)


def _row_for(ss: SavedSet, f: dict, line: int | None, feed: str, key: str | None):
    header, rows = ss.records(f)
    kc = _col(header, KEY_COLS.get(feed, ()))
    row = rows.get(line) if line else None
    how = "line"
    if key and kc is not None and (row is None or kc >= len(row) or row[kc].strip() != key.strip()):
        hit = next((ln for ln, r in rows.items() if kc < len(r) and r[kc].strip() == key.strip()), None)
        row, line, how = (rows[hit], hit, "key") if hit else (None, line, "none")
    return header, row, line, how


def read_line(raw: str) -> tuple[list[str], tuple[int, int] | None]:
    """One CSV line read the strict way (RFC 4180): its fields up to the first fault, and the fault's field as a span
    of the line, or None. A fault is a quote mark inside an unquoted field, text after a closing quote, or a quoted
    field that never closes."""
    fields, i, n = [], 0, len(raw)
    while i <= n:
        if i < n and raw[i] == '"':
            j, val = i + 1, []
            while True:
                k = raw.find('"', j)
                if k == -1:
                    return fields, (i, n)
                if k + 1 < n and raw[k + 1] == '"':
                    val.append(raw[j:k] + '"')
                    j = k + 2
                    continue
                val.append(raw[j:k])
                break
            if k + 1 < n and raw[k + 1] != ",":
                e = raw.find(",", k + 1)
                return fields, (i, e if e != -1 else n)
            fields.append("".join(val))
            i = k + 2
        else:
            e = raw.find(",", i)
            e = n if e == -1 else e
            if '"' in raw[i:e]:
                return fields, (i, e)
            fields.append(raw[i:e])
            i = e + 1
            if e == n:
                break
    return fields, None


def suggest_email(v: str) -> str | None:
    """A corrected buyer email only where the fix is mechanical and certain: spaces around it or next to its @ or a dot
    taken out, a doubled @ or dot made
    one, a trailing dot or comma dropped, a "mailto:" taken off. A space inside the address (between two words) isn't
    mechanical: None. None when the result still isn't an email, or when the
    value is more than one address."""
    if not v or re.search(r"[;,]\s*\S+@", v):
        return None
    s = re.sub(r"^mailto:", "", v.strip(), flags=re.I)
    s = re.sub(r"\s*([@.])\s*", r"\1", s)
    if re.search(r"\s", s):  # a space between two words of it: which is meant isn't certain
        return None
    s = re.sub(r"@{2,}", "@", s)
    s = re.sub(r"\.{2,}", ".", s)
    s = s.rstrip(".,;")
    return s if s != v and EMAIL.match(s) else None


def guess_email(v: str, text: str = "") -> tuple[str, str] | None:
    """A buyer email missing only its ending ("name@company" with no ".com"): the address with the ending the file's
    other addresses at that domain use, else ".com", and which ("file" or "usual"). Not a mechanical fix: the page
    asks the admin to confirm it. None for anything else."""
    s = (v or "").strip()
    m = re.fullmatch(r"[A-Za-z0-9._%+'-]+@([A-Za-z0-9-]+)", s)
    if not m:
        return None
    ends = {x.lower() for x in re.findall(r"(?i)@" + re.escape(m.group(1)) + r"(\.[a-z]{2,}(?:\.[a-z]{2,})?)\b", text)}
    if len(ends) == 1:
        return s + ends.pop(), "file"
    return s + ".com", "usual"


def shorten(text: str, limit: int) -> str:
    """A shortened text that fits eCat's limit: spaces made single, then cut at the last whole word that fits, any
    trailing comma or dash dropped."""
    s = re.sub(r"\s+", " ", text).strip()
    if len(s) <= limit:
        return s
    head = s[:limit + 1]
    for seps in (";|", ",", " /"):  # a list's last whole entry first, then the last whole word
        k = max(head.rfind(c) for c in seps)
        if k >= limit * 0.6:
            return s[:k].rstrip(" ,;:-/|")
    return s[:limit].rstrip(" ,;:-/|")


def value_for(ss: SavedSet | None, entry: str, feed: str, groups: dict, at: str) -> dict:
    """The failing value for one message, from its file. Returns {"found": bool, "file", "line", "how", "fields":
    [{"field", "value"}], "record": {...} for a line eCat couldn't read, "kept"/"full"/"suggest" for a cut text,
    "group" for an option group, "note": why not found}."""
    if ss is None:
        return {"found": False, "note": "no saved FTP set for this client"}
    f = ss.for_load(feed, at)
    if f is None:
        return {"found": False, "note": f"the {FEED_FILE.get(feed, feed)} file of {str(at)[:16]} isn't in the saved set"}
    line = int(groups["line"]) if str(groups.get("line") or "").isdigit() else None
    out = {"found": False, "file": f["path"].name, "line": line}
    if entry in QUOTE_ENTRIES:
        lines = ss.lines(f)
        if not line or line > len(lines):
            return dict(out, note="the line is past the end of the saved file")
        header = [_norm(h.replace(NUL, "\x00")) for h in next(csv.reader([lines[0].replace("\x00", NUL)]))]
        raw = lines[line - 1]
        fields, span = read_line(raw)
        rec = {}
        for name, cols in RECORD_COLS:
            c = _col(header, cols)
            if c is not None and c < len(fields) and fields[c].strip():
                rec[name] = fields[c].strip()
        bad = raw[span[0]:span[1]] if span else None
        nxt = lines[line] if line < len(lines) else ""
        nxt_ok = bool(nxt) and read_line(nxt)[1] is None and len(read_line(nxt)[0]) == len(header)
        return dict(out, found=bool(rec or bad), record=rec, bad=bad, raw=raw, next_whole=nxt_ok, how="line")
    key = groups.get("customer") or groups.get("item") or groups.get("row_item")
    header, row, line, how = _row_for(ss, f, line, feed, key)
    out.update(line=line, how=how)
    if row is None:
        return dict(out, note="the record isn't on that line of the saved file, and its key isn't found")
    get = lambda cols: (row[_col(header, cols)] if _col(header, cols) is not None and _col(header, cols) < len(row)
                        else None)
    if entry in ("customer_invalid", "customer_shipto_invalid"):
        probs = (groups.get("problems") or "").lower()
        fields = []
        for name, cols in (CUSTOMER_FIELDS if entry == "customer_invalid" else SHIPTO_FIELDS):
            if re.search(r"\b" + re.escape(name) + r"\b", probs) and not any(name in x["field"] for x in fields):
                v = get(cols)
                if v is not None:
                    fields.append({"field": name, "value": v})
        out.update(found=bool(fields), fields=fields)
        em = next((x["value"] for x in fields if x["field"].endswith("email")), None)
        if em is not None:
            out["suggest"] = suggest_email(em)
            g = None if out["suggest"] else guess_email(em, "\n".join(ss.lines(f)))
            if g:
                out["guess"], out["guess_from"] = g
        return out
    if entry == "product_text_cut":
        cols = PRODUCT_FIELDS.get(str(groups.get("field") or "").lower(), (_norm(str(groups.get("field") or "")),))
        v = get(cols)
        mx = int(groups.get("max") or 0)
        if v is None:
            return dict(out, note=f"no {groups.get('field')} column in the saved file")
        return dict(out, found=True, full=v, kept=v[:mx], suggest=shorten(v, mx) if mx else None,
                    fields=[{"field": groups.get("field"), "value": v}])
    if entry.startswith("option_group"):
        code = get(("code",))
        return dict(out, found=bool(code), group=code, fields=[{"field": "code", "value": code}] if code else [])
    if entry == "inventory_arrival_date_unread":
        v = get(("arrivaldate", "nextarrivaldate", "duedate"))
        return dict(out, found=v is not None, fields=[{"field": "date", "value": v}] if v is not None else [])
    return dict(out, note=f"{entry}: the message carries its own value, or this build reads none for it")


def load_codes(root: Path) -> dict:
    """The private key: page code -> the client's FTP shortname (never in the repo)."""
    p = Path(root) / "codes.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
