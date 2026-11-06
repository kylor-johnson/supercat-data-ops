"""Fixtures for the measure step (PATH.md step 2; plan/history/tasks/MEASURE.md): the board's five cases and the missing
cases of the five today skills. Each fixture is in the input shape of the rule that runs on it today, so the baseline
scores that rule's real output. A case whose skill has no rule yet gets a facts-only fixture.

Sources, all de-identified here (org ids -> F<n>, order numbers -> <org>-O<n> with the revision suffix kept, item codes
and email addresses removed; key private):
- live reads R1 to R3 of 2026-11-05 (Kylor's yes at Stop 1, through the orchestrator), raw in the private
  raw/live_2026-11-05/; R4 was not needed (supercat-4.0 acceptance A1 has the Aug 18 counts) and R5 was not run;
- raw reads already on disk (raw/live_2026-11-02/audit_agg_248.json and _287.json; raw/live_2026-11-03/erp/
  f15_inventory_loads_counts.json, pictures/org155.txt; raw/live_2026-11-04/ledger/);
- supercat-4.0 origin/main onboarding-agents (acceptance A1, B4, ground-truth OPEN_ITEMS A5/A19, BUILD_SPEC A3),
  read with git show;
- HelpScout tickets read in BigQuery by number (#15266, #15406, #15444, #15450, #15530).
"Constructed" in a header means no real incident was found: the case is built from a server rule and says so.

Run from the repo root: python3 -I agents/data_ops/evals/extract/measure_fixtures.py
"""

import copy
import json
import pathlib
from datetime import date, timedelta

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RUN = "This is a frozen fixture, never a customer alert."
RAW = "Raw source rows are kept privately, outside data_ops/ ({}); this fixture holds the de-identified facts."


def load(name: str) -> dict:
    return json.loads((FX / name).read_text(encoding="utf-8"))


def write(name: str, fx: dict) -> None:
    (FX / name).write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def header(case: str, part: str, org: str, expected: str, *, source: str, as_of: str, window: str,
           constructed: bool = False, **extra) -> dict:
    h = {"case": case, "part": part, "org": org, "expected": expected, "as_of": as_of, "window": window,
         "source": source, "constructed": constructed, "fixture_run": RUN,
         "measure": "PATH.md step 2 (plan/history/tasks/MEASURE.md); scored in evals/BASELINE_v3.md"}
    h.update(extra)
    return h


def ledger_row(i: int, at: str, feed: str, *, fatal=0, refused=0, warnings=0, chars=None, issues=None) -> dict:
    return {"event_id": f"L{i}", "loaded_at": at, "block_no": 2, "feed": feed, "fatal": fatal,
            "refused_lines": refused, "warnings": warnings, "block_chars": chars, "information": 0,
            "issues": issues or []}


def b1() -> None:
    """F22: the 31 orders of BC-DO-01-L5-counter, plus R3's failed tries: 10 orders failed at least once and every
    one later reached the ERP. A1 reads only orders not yet exported, so it never sees these."""
    fx = load("BC-DO-01-L5-counter.json")
    fx["header"] = header(
        "MS-B1", "failure (board case: failed pushes)", "F22",
        "Every order reached the ERP (A1 silent, correctly); 10 of them failed on a try first. Right answer: the card "
        "stays all good and the support note names each failure with the error text.",
        source="BC-DO-01-L5-counter.json (31 of 31) plus live read R3, 2026-11-05: orders with a failed try, "
               "2026-09-01 to 2026-11-05 (10 rows, all in the counter's window, all later exported)",
        as_of="2026-11-05 (DB clock)", window="orders.created_at in [2026-09-01, 2026-11-05]",
        raw_source=RAW.format("raw/live_2026-11-05/r3_failed_pushes_302.json"))
    errs = [("O1", "2026-10-17", "Confirmed", 0.0, 1, ["NetSuite country is required"]),
            ("O2", "2026-10-18", "Confirmed", 350.0, 1, ["Net::ReadTimeout"]),
            ("O3", "2026-10-18", "Confirmed", 0.0, 1, ["NetSuite country is required"]),
            ("O4", "2026-10-18", "Confirmed", 0.0, 1, ["Multiple NetSuite customers share <email>"]),
            ("O5", "2026-10-18", "Confirmed", 0.0, 1, ["NetSuite country is required"]),
            ("O6", "2026-10-19", "Confirmed", 195.0, 3, ["Order surcharges are not mapped to NetSuite",
                                                         "Order surcharges are not mapped to NetSuite",
                                                         "NetSuite request failed (400): Error while accessing a "
                                                         "resource. Please enter value(s) for: Location."]),
            ("O7", "2026-10-20", "Confirmed", 0.0, 1, ["NetSuite country is required"]),
            ("O8", "2026-10-20", "Confirmed", 0.0, 1, ["Customer number is required"]),
            ("O9", "2026-10-26", "Confirmed", 0.0, 1, ["Customer number is required"]),
            ("O10-1", "2026-10-28", "Confirmed", 0.0, 1, ["NetSuite country is required"])]
    fx["failed_then_exported"] = [
        {"number": f"F22-{n}", "created": d, "type": t, "total": tot, "num_failures": k, "errors": e, "exported": True}
        for n, d, t, tot, k, e in errs]
    write("MS-B1.json", fx)


def ot6(org: str, case: str, expected: str, *, orders: int, numbers: int, sends: int, stored: int,
        nothing: int = 0, with_draft: int = 0, source: str, raw: str, **extra) -> dict:
    fx = copy.deepcopy(load("BC-DO-06-counter.json"))
    fx["header"] = header(case, extra.pop("part", "board case"), org, expected, source=source,
                          as_of="2026-11-03T00:25Z (DB clock)", window="audit_log_entries.created_at in "
                          "[2026-09-01, 2026-11-02]", raw_source=RAW.format(raw), **extra)
    fx.update({"org": org, "sent": {"orders": orders, "numbers": numbers, "sends": sends}, "stored": stored,
               "repeats_same_total": 0,
               "open": {"changed_revisions": 0, "nothing_stored": nothing, "with_draft": with_draft,
                        "restorable_from_admin": 0},
               "examples": []})
    return fx


def b4() -> None:
    write("MS-B4.json", ot6(
        "F30", "MS-B4", "Every order that reached SuperCat is stored (1,498 of 1,498). The ticket's order (#15450) "
        "has no submission record: support found it never reached the server. Right answer: all good for what "
        "reached us, plus the line that we can't see an order that never reached us.",
        orders=1498, numbers=1498, sends=1499, stored=1498,
        source="by-number audit read 2026-11-03 (numbers_sent 1498, sends 1499, stored 1498, nothing open); "
               "by order = by number here (no revision or renumbered rows)",
        raw="raw/live_2026-11-02/audit_agg_248.json",
        ticket="HelpScout #15450 (SERV-2466): an order the rep emailed from the iPad; support: never reached our "
               "servers, no submission record"))


def b6() -> None:
    write("MS-B6.json", ot6(
        "F28", "MS-B6", "2 new orders reached SuperCat and were never stored (each with a saved draft); 1 number "
        "renumbered and stored, so 35 orders. The ticket (#15444, SERV-2501) is a cart cleared before Submit: it was "
        "never sent. Right answer: the 2 named, plus the line that we can't see a cart that was never sent.",
        orders=35, numbers=36, sends=36, stored=33, nothing=2, with_draft=2,
        source="by-number audit read 2026-11-03 (numbers_sent 36, stored 33, not_stored 3 = 1 renumbered later + "
               "2 nothing stored, both with a draft); order rows and Order Recovery were not read for this org, so "
               "restorable is 0 here (unknown, not checked)",
        raw="raw/live_2026-11-02/audit_agg_287.json",
        ticket="HelpScout #15444 (SERV-2501): the cart cleared when the rep switched orgs, before Submit"))


def b7() -> None:
    write("MS-B7.json", {
        "header": header("MS-B7", "board case (not visible)", "F33",
                         "NOT CHECKED: account status lives in the client's ERP; nothing we read marks it.",
                         source="HelpScout #15530 thread only; live read R5 (customers by number prefix) was not run "
                                "(orchestrator: not recommended, the answer is NOT CHECKED either way)",
                         as_of="2026-11-05", window="none"),
        "org": "F33", "read_status": "not_read",
        "facts": {"ticket": "#15530: orders for the client's old location accounts are refused by their ERP; the "
                            "new parent account replaces them",
                  "erp_side_status": "not readable from our side", "accounts_checked": 0}})


def ledger_fx(name: str, case: str, org: str, expected: str, rows: list, *, source: str, as_of: str, window: str,
              raw: str, window_days: int = 30, constructed: bool = False, **extra) -> None:
    h = header(case, extra.pop("part", "today-skill case"), org, expected, source=source, as_of=as_of,
               window=window, constructed=constructed, raw_source=RAW.format(raw), window_days=window_days,
               ledger="load-ledger rows (rules/load_ledger.py shape); issues are the decoded lines, codes removed",
               **extra)
    write(name, {"header": h, "org": org, "as_of": as_of, "ledger": rows})


F21_LOADS = ["2026-10-13T10:13", "2026-10-14T10:11", "2026-10-15T10:11", "2026-10-16T10:11", "2026-10-19T10:11",
               "2026-10-20T10:12", "2026-10-21T10:11", "2026-10-22T10:11", "2026-10-23T10:11", "2026-10-26T10:11",
               "2026-10-27T10:11", "2026-10-28T10:11", "2026-10-29T10:11", "2026-10-30T10:11", "2026-11-02T10:11",
               "2026-11-03T11:11", "2026-11-04T11:13"]
NOT_FOUND = "Product not found, record ignored."


def f21_rows() -> list:
    return [ledger_row(i + 1, t, "Inventory", warnings=49, chars=4640,
                       issues=[{"severity": "warning", "pattern": NOT_FOUND, "rows": 49}])
            for i, t in enumerate(F21_LOADS)]


def s1a_s3c() -> None:
    src = ("live read R1, 2026-11-05: import events 2026-10-10 to 2026-11-05, counted server-side (no left()): 17 "
           "Inventory loads, each 0 fatal, 0 refused, 49 warnings, all 49 'Product not found', 4,640 characters; the "
           "item the ticket names is in every one. One 56-character event a day at ~05:05 UTC has no file block (no "
           "ledger row)")
    ledger_fx("MS-S1a.json", "MS-S1a", "F21",
              "REVIEW: one recurring issue, 49 items not in the catalog in each of 17 loads (Oct 13 to Nov 4). Right "
              "answer: named once, as recurring, with the per-load count (not 833 'warnings').",
              f21_rows(), source=src, as_of="2026-11-05T00:00", window="2026-10-10 to 2026-11-05",
              raw="raw/live_2026-11-05/r1_inventory_288.json")
    ledger_fx("MS-S3c.json", "MS-S3c", "F21",
              "SILENT: Inventory loads every weekday (~10:11 UTC) and loaded on Nov 4. The client's emailed load notice "
              "has gone to support's spam since Oct 30; the feed itself never stopped (the spam-email opposite).",
              f21_rows(), source=src, as_of="2026-11-04T12:00", window="2026-10-10 to 2026-11-05",
              raw="raw/live_2026-11-05/r1_inventory_288.json",
              opposite_of="a daily feed two days late is named (BC-DO-09-failure)")


def s1b_s3b() -> None:
    rows = load("LEDGER-F51-read.json")["rows"]
    for r in rows:
        r.pop("block_text", None)
    src = ("live read 2026-11-04 (Kylor's yes, Stop 1 reply item 8): load_ledger.sql(F51, 2026-11-02T12:00, "
           "2026-11-04T12:00, max_events=30); the 30-event limit was hit, so the read covers 06:24 to 11:57 UTC on Nov 4")
    ledger_fx("MS-S1b.json", "MS-S1b", "F51",
              "SILENT: the 08:07 Products file was refused whole and a clean one loaded 15 minutes later.",
              copy.deepcopy(rows), source=src, as_of="2026-11-04T12:00 (read time)",
              window="['2026-11-04T06:00:00', '2026-11-04T12:00:00']", raw="raw/live_2026-11-04/ledger/",
              window_days=1)
    ledger_fx("MS-S3b.json", "MS-S3b", "F51",
              "SILENT: Products loads about every 15 minutes (last 11:57 UTC), Inventory about hourly (last 11:10), "
              "Customers about every two hours (last 10:32): each on its own rhythm.",
              copy.deepcopy(rows), source=src, as_of="2026-11-04T12:00", window="2026-11-04 06:24 to 11:57 UTC",
              raw="raw/live_2026-11-04/ledger/", window_days=1)


def s1c() -> None:
    rows = [ledger_row(1, "2026-11-02T06:00:00", "Products", warnings=3, issues=[
        {"severity": "warning", "pattern": "Related item not found", "rows": 2},
        {"severity": "warning", "pattern": "Illegal quoting, probably in the following text: ...", "rows": 1, "skips_line": True}])]
    ledger_fx("MS-S1c.json", "MS-S1c", "constructed",
              "REVIEW: one line skipped for bad quoting (its row never reached the importer) and 2 warnings on rows "
              "that loaded. Right answer: the skipped line counted apart from the warnings.",
              rows, source="constructed from the importer's file reader at supercat_server 3b499ac27 (IMPORT_BEHAVIOR.md: "
              "a badly quoted line is skipped with only a :warning, FR:66-83); the message text is the server's "
              "(file_reader.rb:69-77: 'Illegal quoting, probably in the following text: ...'; the quoted data value is "
              "left out, as codes are). No real incident found yet; swap one in when it turns up",
              as_of="2026-11-03T00:00", window="constructed", raw="none: constructed", constructed=True)


def s1d() -> None:
    write("MS-S1d.json", {
        "header": header("MS-S1d", "today-skill case (fleet pass)", "constructed",
                         "ALERT (support): the same fatal line refused the Products file at 3 orgs on one day: one "
                         "alert for support, not three client cards.",
                         source="constructed from three real refused-whole shapes (DO-06-failure, MS-S1b's 08:07 "
                                "load); the real case is SERV-2435 (942 orders at 65 orgs), with no raw on disk",
                         as_of="2026-11-04", window="constructed", constructed=True),
        "orgs": [{"org": "A", "feed": "Products", "fatal": 1, "message": "Line 1: Field name item_number is required"},
                 {"org": "B", "feed": "Products", "fatal": 1, "message": "Line 1: Field name item_number is required"},
                 {"org": "C", "feed": "Products", "fatal": 1, "message": "Line 1: Field name item_number is required"}],
        "day": "2026-11-04"})


def s1f() -> None:
    rows = [ledger_row(1, "2026-09-23T21:31:34", "Products", warnings=1,
                       issues=[{"severity": "warning", "pattern": "Field name Barcode is unknown.", "rows": 1}]),
            ledger_row(2, "2026-09-23T21:42:31", "Products", warnings=1,
                       issues=[{"severity": "warning", "pattern": "Field name UPC is unknown.", "rows": 1}]),
            ledger_row(3, "2026-09-23T22:03:55", "Products", warnings=1,
                       issues=[{"severity": "warning", "pattern": "Field name UPC is unknown.", "rows": 1}])]
    ledger_fx("MS-S1f.json", "MS-S1f", "F54",
              "REVIEW: three products files, each with an unknown header (Barcode, then UPC twice): the column was "
              "skipped in every row. Right answer: name the column the importer expects (upc_value).",
              rows, source="live read R2, 2026-11-05, by exact shortname: import events 2026-09-15 to 2026-10-15 whose "
              "text names UPC or an unknown field (4 rows; one at 2026-09-17 has no Products block and is left out). "
              "HelpScout #15406 (2026-09-30)", as_of="2026-09-30T18:00", window="30 days to the ticket",
              raw="raw/live_2026-11-05/r2_products_290.json")


def s1g() -> None:
    counts = [("2026-10-05 06:01:13", 34), ("2026-10-06 06:02:14", 257), ("2026-10-07 06:01:09", 34),
              ("2026-10-08 06:00:29", 34), ("2026-10-08 06:01:11", 257), ("2026-10-09 06:01:14", 257),
              ("2026-10-10 06:00:29", 257), ("2026-10-10 06:01:12", 34), ("2026-10-11 06:01:12", 34),
              ("2026-10-12 06:00:46", 34), ("2026-10-12 06:01:12", 257), ("2026-10-13 06:02:14", 257),
              ("2026-10-14 06:01:12", 257), ("2026-10-15 06:01:14", 935), ("2026-10-16 06:01:19", 934),
              ("2026-10-17 06:01:16", 934), ("2026-10-18 06:01:15", 934), ("2026-10-19 06:01:16", 934),
              ("2026-10-20 06:02:18", 936), ("2026-10-21 06:01:15", 936), ("2026-10-22 06:01:17", 936),
              ("2026-10-23 06:01:18", 933), ("2026-10-24 06:01:16", 933), ("2026-10-25 06:01:17", 933),
              ("2026-10-26 06:01:17", 933), ("2026-10-27 06:01:16", 932), ("2026-10-28 06:01:17", 932),
              ("2026-10-29 06:01:19", 897), ("2026-10-30 06:01:16", 897), ("2026-10-31 06:02:17", 897),
              ("2026-11-01 07:01:15", 897), ("2026-11-02 07:01:18", 897), ("2026-11-03 07:01:17", 897)]
    rows = [ledger_row(i + 1, at.replace(" ", "T"), "Inventory", warnings=n,
                       issues=[{"severity": "warning", "pattern": NOT_FOUND, "rows": n}])
            for i, (at, n) in enumerate(counts)]
    ledger_fx("MS-S1g.json", "MS-S1g", "F15",
              "REVIEW: one recurring issue: 897 inventory items in each daily load since Oct 29 are not in the "
              "catalog (932 to 936 a day Oct 15 to 28, after the second file stopped). Right answer: the per-load count.",
              rows, source="2026-11-03 read 12 (server-side counts of ':warning' and 'Product not found' per Inventory "
              "load, no left()); every warning is 'Product not found'", as_of="2026-11-03T08:00",
              window="2026-10-05 to 2026-11-03", raw="raw/live_2026-11-03/erp/f15_inventory_loads_counts.json")


def facts_fx(name: str, case: str, org: str, expected: str, facts: dict, *, source: str, as_of: str,
             constructed: bool = False, **extra) -> None:
    write(name, {"header": header(case, extra.pop("part", "today-skill case (no rule yet)"), org, expected,
                                  source=source, as_of=as_of, window=extra.pop("window", "see facts"),
                                  constructed=constructed, **extra), "org": org, "facts": facts})


def s2() -> None:
    facts_fx("MS-S2a.json", "MS-S2a", "F22",
             "ALERT (client): a products file whose items match none of the org's products retired all 102 of them.",
             {"day": "2026-08-18", "file_rows": 1020, "live_products_before": 102, "file_items_matching_live": 0,
              "products_retired": 102, "retired_how": "soft delete (products.csv full replace)"},
             source="supercat-4.0 origin/main onboarding-agents/1-ingestion/acceptance/README.md, A1 (org fingerprint): "
                    "a 1,020-row products file of another org was imported, soft-deleting all 102 products; live read "
                    "R4 not needed", as_of="2026-08-18", window="2026-08-18",
             opposite="DO-14-counterexample (a products file that matches its org loads silently)")
    facts_fx("MS-S2b.json", "MS-S2b", "F21",
             "SILENT: 83 items went to zero stock, the same 83 the client marked as intended; the intent is cited "
             "with who, when and the source.",
             {"items_to_zero": 83, "intent": {"items": 83, "who": "the client's admin", "when": "2026-07",
                                              "source": "HelpScout #14754"}, "same_items_as_intent": True},
             source="HelpScout #14754 (July 2026: 83 zero-stock items the client meant); the intent record is "
                    "constructed (no intent record exists yet)", as_of="2026-11-04", constructed=True,
             opposite="DO-14-failure (a removal not marked is a review item, asked once)")
    n = load("BC-DO-08-normal.json")
    fx = {k: v for k, v in n.items() if k != "ledger"}
    fx["header"] = header("MS-S2c", "today-skill case (B4 drift)", "constructed (collections from F52's real read)",
                          "SILENT: one inventory file whose warning count drifts 1 -> 14 -> 17 is one file, not files "
                          "taking turns.",
                          source="supercat-4.0 acceptance README, B4: a feed that ran clean 5,641 of 5,865 times, "
                                 "drifting 1 -> 14 -> 17 warnings over six months, was called three competing files by "
                                 "B4's first version. Loads built at ~93 characters per warning", as_of="2026-11-03",
                          window="2026-10-05 to 2026-11-03", constructed=True,
                          opposite="BC-DO-08-overwrite (two files taking turns are named)")
    fx["ledger"] = [ledger_row(i + 1, f"{date(2026, 10, 5) + timedelta(days=i)} 06:01:10", "Inventory",
                               warnings=w, chars=20 + 93 * w)
                    for i, w in enumerate([1] * 10 + [14] * 10 + [17] * 10)]
    for r in fx["ledger"]:
        r.pop("issues")
    write("MS-S2c.json", fx)
    c = load("BC-DO-11-clean.json")
    fx = copy.deepcopy(c)
    fx["header"] = header("MS-S2d", "today-skill case (wipe)", "constructed (base: F21's clean read)",
                          "ALERT (client): a customers file with a header and no rows loaded clean (no fatal, nothing "
                          "refused) and replaced the list: 0 customers now, 277 before.",
                          source="constructed from Importer::CustomerImporter at supercat_server 3b499ac27 (no row "
                                 "fails a check, so the org's customers are deleted and none copied in); base read "
                                 "BC-DO-11-clean.json", as_of="2026-11-03T23:00:00", window="90 days", constructed=True,
                          opposite="BC-DO-11-whole (a file refused whole changes nothing)")
    fx["ledger"].append({"event_id": "L3", "loaded_at": "2026-11-03T05:10:00", "feed": "Customers", "fatal": 0,
                         "refused_lines": 0, "warnings": 0, "block_chars": None})
    fx["customers_now"] = 0
    fx["customers_before_last_load"] = 277
    fx["last_file_rows"] = 0
    write("MS-S2d.json", fx)


def s3d() -> None:
    rows, pulled = [], []
    for i in range(30):
        d = date(2026, 10, 5) + timedelta(days=i)
        rows.append(ledger_row(i + 1, f"{d}T05:05:00", "Inventory", warnings=0, chars=17))
        pulled.append([str(d), 0 if d >= date(2026, 11, 3) else 1400 + (i % 5)])
    write("MS-S3d.json", {
        "header": header("MS-S3d", "today-skill case (empty pull)", "constructed",
                         "ALERT (support): the inventory pull SuperCat runs came back empty on Nov 3 (0 rows) and "
                         "still loaded on time.",
                         source="constructed: a daily pull we run, with the row count each pull returned (no real empty "
                                "pull found yet; the import log keeps no row count, so the pull's own count is the "
                                "fact)", as_of="2026-11-03T12:00", window="2026-10-05 to 2026-11-03", constructed=True,
                         opposite="a small real pull is on time (any BC-DO-09 counterexample)"),
        "org": "constructed", "as_of": "2026-11-03T12:00", "ledger": rows, "pull_rows": pulled})


def s5() -> None:
    p = load("BC-DO-05-near.json")
    fx = {k: v for k, v in p.items() if k not in ("missing", "no_name", "candidate_files")}
    fx["header"] = header("MS-S5a", "today-skill case (doubled extension)", "F20 (derived)",
                          "ALERT (client): a selling product's picture was uploaded with .jpg twice, so it isn't "
                          "attached. Right answer: its own kind, never 'never uploaded'.",
                          source="F20's real file list has doubled names (raw pictures/org155.txt, e.g. a _es.jpg.jpg "
                                 "beside its plain .jpg); this fixture puts one on a product whose picture is missing "
                                 "(derived). Product and file names replaced", as_of="2026-11-03 (DB clock)",
                          window="current products and files", constructed=True,
                          opposite="a plain .jpg matches (the 3,352 products whose picture shows)")
    fx["shown"] = 3352
    fx["missing"] = [["P1001", "P1001_Front.jpg", True, False]]
    fx["no_name"] = []
    fx["candidate_files"] = [["p1001_front.jpg.jpg", False]]
    write("MS-S5a.json", fx)
    facts_fx("MS-S5b.json", "MS-S5b", "F21",
             "WARN: 3 filter chips registered yes/no carry Yes/No, which no chip matches: 1,828 values.",
             {"chips": [{"field": "Dimmable", "values": 880}, {"field": "SlopeCeilingCompatible", "values": 786},
                        {"field": "MotionSensor", "values": 162}], "values": 1828,
              "matches": "the filter matches Y, T or digits"},
             source="supercat-4.0 ground-truth OPEN_ITEMS.md A5/A19 (confirmed live 2026-09-05)", as_of="2026-09-05",
             opposite="a chip whose values match products (not built: no rule)")
    facts_fx("MS-S5c.json", "MS-S5c", "F57",
             "WARN: 12 orders ($264,130.00) point at a price level that no longer exists.",
             {"orders": 12, "total": "264130.00", "level": "a deleted level", "levels_now": 13},
             source="supercat-4.0 ground-truth BUILD_SPEC.md A3 and SCORECARD.md (confirmed: 12 orders, $264,130.00, "
                    "the level absent from all 13 current levels)", as_of="2026-09-05",
             opposite="a level that resolves (not built: no rule)")


def main() -> None:
    b1(); b4(); b6(); b7(); s1a_s3c(); s1b_s3b(); s1c(); s1d(); s1f(); s1g(); s2(); s3d(); s5()
    print("measure fixtures written")


if __name__ == "__main__":
    main()
