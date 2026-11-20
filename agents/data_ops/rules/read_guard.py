"""One org per read, in code (fix queue row 12, PATH step 3; CHARTER.md, the bar, condition 4).

Every live SQL string this repo defines goes through this guard before it runs. bind() puts one org id (an int) and the
other typed binds in place and returns the SQL plus a receipt; check() verifies SQL whose binds are already in place
(load_ledger.sql() fills its own). Either raises ReadRefused, naming the rule, when:

  1. the statement isn't one SELECT (or WITH ... SELECT): a write keyword, SELECT ... INTO, or a second statement;
  2. it reads a table not on TABLES, including any table in a comma-separated FROM list (CTE names, unnest and
     json_array_elements aren't tables);
  3. an org table isn't filtered to the one org by its own alias (alias.organization_id = <org>; organizations by
     id = <org>), as a plain top-level AND condition of its WHERE or ON (not under NOT, CASE, a function, or
     parentheses holding anything but AND); the two tables with no org column must be reached by their one declared
     path (PATHS), each clause a plain AND condition too;
  4. it names an org column any other way: another number, IN, ANY, BETWEEN, a range, a subquery, an OR beside it;
  5. a LIMIT isn't a number up to MAX_LIMIT (50,000), or rows aren't bounded: no top-level LIMIT, not a one-row aggregate, not organizations by id, and not every org
     table inside a scope with its own LIMIT;
  6. the read declares a window (table, date column) and has no lower bound on it;
  7. a bind or format placeholder is left unfilled, or a bind has the wrong type.

This is a text guard, not a SQL parser: it refuses every shape in test_read_guard.py and passes every read the repo
has. It is not proof against someone deliberately trying to get past it. The binding that is, is a read service
holding one org's connection: engineering's, PATH step 4. Until then the MCP path is guarded by habit plus this
module's command:

    python3 -I agents/data_ops/rules/read_guard.py --org <id> [--from ISO --to ISO] [--window table.col]
        [--bind name=a,b] [--bind-int name=1,2] <file.sql>

It prints the receipt line, then the bound SQL to run, and exits 2 on a refusal (printing no SQL). Fleet reads (many
orgs) have no mode here: they need Kylor's yes (MS-S1d).
"""

from __future__ import annotations

import hashlib
import re
import sys
from datetime import datetime, timezone

VERSION = "0.2"
# The one approved shape for looking up an org's id by its shortname (review of the live run, round 1). The guard
# refuses it today (rule 4: no name lookups; it ran once, outside the guard, on Kylor's yes). Written down so that if
# a lookup is ever allowed it is this text: the column is `shortname` (not `short_name`), and LIMIT 2, so a duplicate
# shortname shows as two rows instead of hiding behind the first. rules/test_harden.py pins it.
ORG_ID_LOOKUP_SQL = "SELECT id, shortname FROM organizations WHERE shortname = :shortname LIMIT 2"
MAX_LIMIT = 50_000  # the largest LIMIT in the repo is 40,000 (PX1's file list)

# Every table our reads use, and its org column. None: no org column; reached only by its PATHS entry.
TABLES: dict[str, str | None] = {
    "organizations": "id",
    "import_events": "organization_id",
    "orders": "organization_id",
    "products": "organization_id",
    "product_images": "organization_id",
    "inventories": "organization_id",
    "customers": "organization_id",
    "mobile_sites": "organization_id",
    "user_types": "organization_id",
    "login_events": "organization_id",
    "org_users": "organization_id",
    "shared_order_drafts": "organization_id",
    "org_setting_values": "organization_id",  # step 4 (LOCKED 37): integration settings, by key whitelist only
    "org_setting_definitions": "organization_id",
    "inbound_emails": "organization_id",  # step 4: counts by status and dates only; never bodies or senders
    "sales_data": "organization_id",  # step 5 (LOCKED 39): counts of what loaded only (loaded_count_reads.py)
    # the import account v0.6 (LOCKED 52; Kylor's yes to read 1, 2026-11-17): an org's order custom fields (key, label,
    # required) and the user groups each is assigned to (import_account_reads.ORDER_FIELDS_SQL)
    "order_custom_fields": "organization_id",
    "order_custom_fields_user_types": None,
    # the import account v0.7 (Kylor's yes, 2026-11-18): which products a client subscribes to, so no file line is
    # written for a product it doesn't have (import_account_reads.SUBSCRIPTIONS_SQL). Plan names only: no prices, no
    # payment ids.
    "subscriptions": "organization_id",
    "subscription_plans": None,
    # PLUMBING B (LOCKED 56(d)): whether an org uses options, counted only (import_account_reads.SETUP_SQL)
    "options": "organization_id",
    "option_groups": "organization_id",
    "audit_log_entries": None,
    "users": None,
    # round 2, rule 7a: the pictures eCat already has, by upload name (import_account_reads.PICTURE_CANDIDATES_SQL); names,
    # type and day only
    "image_digests": "organization_id",
}
# The one path for each table with no org column (every pattern must be present). {a}: the table's alias; {org}: the org id. Matched on the normalized
# text (lower case, one space, comments gone, string literals kept).
PATHS = {
    "audit_log_entries": [r"\b{a}\.parent_type = 'orguser'",
                          r"\b{a}\.parent_id in \(select id from org_users where organization_id = {org}\)"],
    "users": [r"exists \(select 1 from org_users ou where ou\.user_id = {a}\.id and ou\.organization_id = {org}\)"],
    "order_custom_fields_user_types": [
        r"\b{a}\.order_custom_field_id in \(select id from order_custom_fields where organization_id = {org}\)"],
    "subscription_plans": [
        r"\b{a}\.id in \(select subscription_plan_id from subscriptions where organization_id = {org}\)"],
}
FUNCTIONS = {"unnest", "json_array_elements", "jsonb_array_elements"}
AGGREGATES = ("count(", "sum(", "min(", "max(", "avg(", "bool_and(", "bool_or(", "string_agg(", "array_agg(",
              "json_agg(")
WRITES = ("insert", "update", "delete", "merge", "truncate", "drop", "alter", "create", "grant", "revoke", "copy",
          "call", "do", "set", "into", "lock", "vacuum", "reindex", "cluster", "listen", "notify", "execute",
          "prepare", "dblink")
NOT_ALIAS = {"where", "on", "join", "left", "right", "inner", "outer", "full", "cross", "group", "order", "limit",
             "union", "natural", "using", "lateral", "with", "having", "window", "offset", "fetch", "for", "and",
             "or", "select", "then", "except", "intersect"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?)?$")
SAFE_STR = re.compile(r"^[A-Za-z0-9 _.\-/]+$")


class ReadRefused(ValueError):
    def __init__(self, rule: int, why: str):
        self.rule = rule
        super().__init__(f"read refused (rule {rule}): {why}")


def _scan(sql: str) -> tuple[str, str]:
    """(code, full): comments removed; whitespace collapsed; lower case. code also blanks every string literal to ''."""
    code, full, i, n = [], [], 0, len(sql)
    while i < n:
        c = sql[i]
        if sql.startswith("--", i):
            j = sql.find("\n", i)
            i = n if j < 0 else j
            code.append(" "), full.append(" ")
        elif sql.startswith("/*", i):
            j = sql.find("*/", i + 2)
            if j < 0:
                raise ReadRefused(1, "an unclosed /* comment")
            i = j + 2
            code.append(" "), full.append(" ")
        elif c == "'":
            j = i + 1
            while True:
                j = sql.find("'", j)
                if j < 0:
                    raise ReadRefused(1, "an unclosed string literal")
                if sql.startswith("''", j):
                    j += 2
                    continue
                break
            code.append("''"), full.append(sql[i:j + 1])
            i = j + 1
        else:
            code.append(c), full.append(c)
            i += 1
    norm = lambda s: re.sub(r"\s+", " ", "".join(s)).strip().lower()  # noqa: E731
    return norm(code), norm(full)


def _depths(code: str) -> list[int]:
    d, out = 0, []
    for c in code:
        if c == ")":
            d -= 1
        out.append(d)
        if c == "(":
            d += 1
        if d < 0:
            raise ReadRefused(1, "unbalanced parentheses")
    if d:
        raise ReadRefused(1, "unbalanced parentheses")
    return out


def _scope(code: str, depth: list[int], pos: int) -> tuple[int, int]:
    """The innermost parenthesized scope around pos (the whole statement at depth 0)."""
    d = depth[pos]
    if d == 0:
        return 0, len(code)
    s = pos
    while not (code[s] == "(" and depth[s] == d - 1):
        s -= 1
    e = pos
    while not (code[e] == ")" and depth[e] == d - 1):
        e += 1
    return s, e


def _close(code: str, open_at: int) -> int:
    """Index of the ')' matching the '(' at open_at."""
    d = 0
    for i in range(open_at, len(code)):
        if code[i] == "(":
            d += 1
        elif code[i] == ")":
            d -= 1
            if d == 0:
                return i
    raise ReadRefused(1, "unbalanced parentheses")


TOKEN = re.compile(r"''|[a-z_][\w.]*|\d+(?:\.\d+)?|[(),]|[^\s\w(),']+")
CLAUSE_START = {"where", "on"}
CLAUSE_END = {"where", "group", "order", "limit", "having", "union", "except", "intersect", "window", "offset", "fetch",
              "join", "left", "right", "inner", "full", "cross", "natural", "returning"}
NOT_BEFORE = {"or", "not", "when", "then", "else", "case", "between", ",", "select", "from", "by", "having", "limit",
              "end", "in", "is", "like", "distinct", "filter"}


def _plain_and(body: str, depth: list[int], toks: list[tuple[int, int, str]], s: int, e: int) -> bool:
    """True when body[s:e] is a plain top-level AND condition of its WHERE or ON clause: reached from WHERE/ON
    through AND only, followed by AND or the clause's end, with no OR beside it at its level; parentheses around it
    count only when they hold nothing but AND and are themselves such a condition. Not under NOT, CASE, a function."""
    i0 = next(i for i, t in enumerate(toks) if t[0] >= s)
    i1 = max(i for i, t in enumerate(toks) if t[1] <= e)
    d = depth[s]
    prev = toks[i0 - 1][2] if i0 > 0 else None
    if prev not in ("where", "on", "and", "("):
        return False
    # forward, at this level: AND or the end of the clause; no OR
    j = i1 + 1
    if j < len(toks) and toks[j][2] not in ("and", ")") and toks[j][2] not in CLAUSE_END:
        return False
    while j < len(toks):
        ts, _, tk = toks[j]
        if depth[ts] < d or (depth[ts] == d and tk in CLAUSE_END):
            break
        if depth[ts] == d and tk == "or":
            return False
        j += 1
    # backward, at this level, to WHERE/ON (or the '(' of a wrapping group)
    j = i0 - 1
    while j >= 0:
        ts, _, tk = toks[j]
        if depth[ts] == d - 1 and tk == "(":  # wrapped in parentheses that aren't a subquery
            close = _close(body, ts)
            return _plain_and(body, depth, toks, ts, close + 1)
        if depth[ts] == d:
            if tk in CLAUSE_START:
                return True
            if tk in NOT_BEFORE and not (tk == "not" and j != i0 - 1):
                return False
        j -= 1
    return False


def _refs(code: str) -> tuple[list[tuple[str, str | None, int]], set[str]]:
    ctes = set(re.findall(r"(?:\bwith|,) ?([a-z_]\w*) as ?\(", code))
    for c in ctes:
        if c in TABLES:
            raise ReadRefused(2, f"a CTE named like a table: {c}")
    refs = []
    item = re.compile(r"([a-z_][\w.]*)( ?\()?(?: (?:as )?([a-z_]\w*))?")
    sources = []  # every FROM/JOIN item, and every item after a comma in a FROM list (a comma join is a join)
    for m in re.finditer(r"\b(?:from|join) ", code):
        pos = m.end()
        while True:
            it = item.match(code, pos)
            if not it:
                break
            sources.append(it)
            end = it.end()
            if it.group(2):  # a function: skip its arguments, then any alias
                end = _close(code, it.end() - 1) + 1
                al = re.compile(r" (?:as )?[a-z_]\w*(?: ?\([^()]*\))?").match(code, end)
                if al and al.group(0).split()[-1].split("(")[0] not in NOT_ALIAS:
                    end = al.end()
            nxt = re.compile(r" ?, ?").match(code, end)
            if not nxt:
                break
            pos = nxt.end()
    for m in sources:
        name, call, alias = m.group(1), m.group(2), m.group(3)
        if call:
            if name not in FUNCTIONS:
                raise ReadRefused(2, f"reads from a function not on the list: {name}()")
            continue
        if name.startswith("public."):
            name = name[len("public."):]
        if "." in name:
            raise ReadRefused(2, f"a table in another schema: {name}")
        if name in ctes:
            continue
        if name not in TABLES:
            raise ReadRefused(2, f"a table not on the allowlist: {name} (add it to TABLES with its org column)")
        if alias in NOT_ALIAS:
            alias = None
        refs.append((name, alias, m.start(1)))
    return refs, ctes


def _filter_re(alias: str | None, col: str, org: int) -> str:
    left = rf"\b{re.escape(alias)}\.{col}" if alias else rf"(?<![.\w]){col}"
    return rf"{left} = {org}(?!\w)"


def _no_or(code: str, m: re.Match) -> None:
    before = re.sub(r"[\s(]+$", "", code[:m.start()])
    after = re.sub(r"^[\s)]+", "", code[m.end():])
    if before.endswith(" or") or after.startswith("or "):
        raise ReadRefused(4, f"an OR beside the org filter: '{m.group(0)}'")


def check(sql: str, org_id: int, *, window: tuple[str, str] | None = None) -> None:
    """Verify a read whose binds are already in place. Raises ReadRefused; returns None when it passes."""
    if not isinstance(org_id, int) or isinstance(org_id, bool) or org_id <= 0:
        raise ReadRefused(4, f"org_id must be one positive int, got {org_id!r}")
    code, full = _scan(sql)
    # rule 7 first: an unfilled placeholder
    left = re.findall(r"(?<![:\w]):([a-z_]\w*)", code)
    if left:
        raise ReadRefused(7, f"unfilled bind(s): {', '.join(sorted(set(':' + x for x in left)))}")
    if "{" in code or "}" in code:
        raise ReadRefused(7, "an unfilled format placeholder ({...})")
    # rule 1: one SELECT
    if '"' in code or "$" in code:
        raise ReadRefused(1, "quoted identifiers and dollar quoting are not allowed")
    body = code[:-1].rstrip() if code.endswith(";") else code
    if ";" in body:
        raise ReadRefused(1, "more than one statement")
    if not re.match(r"^\(*\s*(select|with)\b", body):
        raise ReadRefused(1, "not a SELECT")
    for w in WRITES:
        if re.search(rf"\b{w}\b", body):
            raise ReadRefused(1, f"a write or session keyword: {w}")
    if re.search(r"\bpg_\w+", body):
        raise ReadRefused(1, "a pg_ system function or table")
    depth = _depths(body)
    # rule 2: tables
    refs, _ = _refs(body)
    if not refs:
        raise ReadRefused(3, "reads no org table")
    # rule 4: every mention of an org column is '= <org>', nothing else
    org_aliases = {a or "organizations" for t, a, _ in refs if t == "organizations"}
    for m in re.finditer(r"(?<![.\w])(?:([a-z_]\w*)\.)?organization_id\b", body):
        tail = body[m.end():]
        if not re.match(rf" = {org_id}(?!\w)", tail):
            raise ReadRefused(4, f"org column not compared to the one org: '{body[m.start():m.end() + 24]}'")
    for a in org_aliases:
        pat = rf"\b{re.escape(a)}\.id\b" if a != "organizations" else r"(?<![.\w])id\b"
        for m in re.finditer(pat, body):
            if not re.match(rf" = {org_id}(?!\w)", body[m.end():]):
                raise ReadRefused(4, f"organizations id not compared to the one org: '{body[m.start():m.end() + 24]}'")
    toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN.finditer(body)]
    for m in re.finditer(rf"(?:\b[a-z_]\w*\.)?(?:organization_id|id) = {org_id}(?!\w)", body):
        _no_or(body, m)
        if not _plain_and(body, depth, toks, m.start(), m.end()):
            raise ReadRefused(3, f"the org filter is not a plain AND condition of its WHERE or ON: '{m.group(0)}'")
    # rule 3: each org table filtered by its own alias (counted: n refs need n filters)
    need: dict[tuple[str | None, str], int] = {}
    for t, a, _ in refs:
        col = TABLES[t]
        if col is None:
            for p in PATHS[t]:
                pat = p.format(a=re.escape(a or t), org=org_id)
                bm = re.search(pat.replace("'orguser'", "''"), body)
                if not re.search(pat, full) or not bm or not _plain_and(body, depth, toks, bm.start(), bm.end()):
                    raise ReadRefused(3, f"{t} reached other than by its one declared path, as a plain AND condition")
            continue
        need[(a, col)] = need.get((a, col), 0) + 1
    for (a, col), k in need.items():
        have = len(re.findall(_filter_re(a, col, org_id), body))
        if have < k:
            who = f"{a}.{col}" if a else col
            raise ReadRefused(3, f"{k} read(s) of a table by '{a or '(no alias)'}' but {have} filter(s) "
                                 f"'{who} = {org_id}'")
    # rule 5: rows bounded, by a number no larger than MAX_LIMIT
    for m in re.finditer(r"\blimit (\w+)", body):
        if not m.group(1).isdigit():
            raise ReadRefused(5, f"LIMIT must be a number: 'limit {m.group(1)}'")
        if int(m.group(1)) > MAX_LIMIT:
            raise ReadRefused(5, f"LIMIT {m.group(1)} is above {MAX_LIMIT:,}")
    top_limit = any(depth[m.start()] == 0 for m in re.finditer(r"\blimit \d+\b", body))
    outer = [m.start() for m in re.finditer(r"\bselect\b", body) if depth[m.start()] == 0][-1]
    outer_from = next((m.start() for m in re.finditer(r"\bfrom\b", body) if m.start() > outer and depth[m.start()] == 0),
                      len(body))
    items, cur, d0 = [], "", depth[outer]
    for i in range(outer + 7, outer_from):
        if body[i] == "," and depth[i] == d0:
            items.append(cur.strip())
            cur = ""
        else:
            cur += body[i]
    items.append(cur.strip())
    has_group = any(depth[m.start()] == 0 and m.start() > outer for m in re.finditer(r"\bgroup by\b", body))
    one_agg = not has_group and all(x.startswith(AGGREGATES) for x in items if x)
    top_refs = [r for r in refs if depth[r[2]] == 0 and r[2] > outer]
    org_by_id = (len(top_refs) == 1 and top_refs[0][0] == "organizations" and not has_group
                 and not any(depth[m.start()] == 0 and m.start() > outer for m in re.finditer(r"\bjoin\b", body)))

    def limited(pos: int) -> bool:
        s, e = _scope(body, depth, pos)
        return any(depth[s + m.start()] == depth[pos] for m in re.finditer(r"\blimit \d+\b", body[s:e]))

    all_limited = all(limited(p) for _, _, p in refs)
    if not (top_limit or one_agg or org_by_id or all_limited):
        raise ReadRefused(5, "rows not bounded: no LIMIT, not a one-row aggregate, not organizations by id")
    # rule 6: the declared window
    if window:
        wt, wc = window
        aliases = [a for t, a, _ in refs if t == wt]
        if not aliases:
            raise ReadRefused(6, f"declares a window on {wt}, which it doesn't read")
        ok = any(re.search((rf"\b{re.escape(a)}\.{wc}" if a else rf"(?<![.\w]){wc}") + r" >=? ", body) for a in aliases)
        if not ok:
            raise ReadRefused(6, f"no lower date bound on {wt}.{wc}")


def _lit(v) -> str:
    if isinstance(v, bool):
        raise ReadRefused(7, "a bool bind")
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str) and SAFE_STR.match(v):
        return f"'{v}'"
    raise ReadRefused(7, f"a bind value with characters the guard won't quote: {v!r}")


def bind(sql: str, org_id: int, *, window: tuple[str, str] | None = None, binds: dict | None = None,
         now: datetime | None = None) -> tuple[str, dict]:
    """The read with :org_id and every other bind in place, checked; and its receipt."""
    if not isinstance(org_id, int) or isinstance(org_id, bool):
        raise ReadRefused(4, f"org_id must be one int, got {org_id!r}")
    out = re.sub(r"(?<![:\w]):org_id\b", str(org_id), sql)
    for k, v in (binds or {}).items():
        if k == "org_id":
            raise ReadRefused(4, "org_id is bound by the guard only")
        if k in ("from", "to"):
            if not (isinstance(v, str) and ISO.match(v)):
                raise ReadRefused(7, f":{k} must be an ISO timestamp, got {v!r}")
            lit = f"'{v}'"
        elif isinstance(v, (list, tuple)):
            if not v:
                lit = "ARRAY[]::text[]"
            else:
                lit = "ARRAY[" + ", ".join(_lit(x) for x in v) + "]"
        else:
            lit = _lit(v)
        out = re.sub(rf"(?<![:\w]):{k}\b", lambda _m: lit, out)
    check(out, org_id, window=window)
    return out, receipt(out, org_id, now=now)


def receipt(bound_sql: str, org_id: int, *, now: datetime | None = None) -> dict:
    at = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%MZ")
    return {"guard": VERSION, "org": org_id, "sha256": hashlib.sha256(bound_sql.encode()).hexdigest()[:12], "at": at}


def receipt_line(r: dict) -> str:
    return f"-- read_guard {r['guard']} | org {r['org']} | sha256 {r['sha256']} | {r['at']}"


def main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="read_guard.py", description="Bind and check one org's read; print receipt + SQL.")
    parser.add_argument("--org", type=int, required=True)
    parser.add_argument("--from", dest="from_")
    parser.add_argument("--to")
    parser.add_argument("--window", help="table.column that needs a lower date bound")
    parser.add_argument("--bind", action="append", default=[], help="name=a,b (strings)")
    parser.add_argument("--bind-int", action="append", default=[], help="name=1,2 (ints)")
    parser.add_argument("file")
    a = parser.parse_args(argv)
    binds: dict = {}
    if a.from_:
        binds["from"] = a.from_
    if a.to:
        binds["to"] = a.to
    for spec, conv in [(s, str) for s in a.bind] + [(s, int) for s in a.bind_int]:
        k, _, v = spec.partition("=")
        binds[k] = [conv(x) for x in v.split(",") if x != ""]
    window = tuple(a.window.split(".", 1)) if a.window else None
    try:
        sql = open(a.file, encoding="utf-8").read()
        out, r = bind(sql, a.org, window=window, binds=binds)
    except ReadRefused as e:
        print(str(e), file=sys.stderr)
        return 2
    print(receipt_line(r))
    print(out.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
