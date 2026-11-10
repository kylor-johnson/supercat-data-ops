"""Build main track step 4's cases (plan/tasks/EVERY_LOAD.md section 3): every load, every file type (EL1), and the
null products file's class L edit (plan/LOCKED.md item 35).

- MS-S1b (class L): the fixture gains the block text of the same 2026-11-04 read (LEDGER-F51-read.json: same 31 rows,
  same event ids), so the refused-whole check can see the file's only field was 'null'; its saved 'clean' answer
  becomes the check's finding, and the old answer is kept as a wrong answer (MS-S1b-null-as-clean, trip). Its opposite
  (MS-S1b-not-null): the same timeline with a refused file that wasn't 'null' stays clean. Logged in
  evals/REGROUND_CHANGES.md as class L.
- LOAD-<type>-refused / -as-landed: one pair per file type with a refusal rule in server code (19 types), constructed:
  a load with refused lines and a load refused whole for a missing required column; the wrong answer calls the
  refused file landed.
- LOAD-header-only-*: a header-only file of a type with no empty-file check (Territories: the line can't tell it from
  a full one, NOT CHECKED) against one that has it (Sales Quotas: refused whole, 'No import rows found').
- LOAD-sales-dropped (frozen, L6, one day) and LOAD-sales-few (constructed opposite).
- LOAD-options-apart / LOAD-options-together (constructed).
- LOAD-null-empty (frozen, L5, Nov 7 to 8) and LOAD-refused-not-null (constructed opposite).
- LOAD-every-load-clean (frozen, L4, Nov 1 to 6) and LOAD-load-missing (a line dropped: trip).

Frozen slices come from the private reads of 2026-11-10 and 2026-11-06 (receipts private); every message is masked to
its shape (load_ledger.mask) except the three the rule reads, which hold no client data. Hand answers of pass cases are
the rule's own output on the fixture, checked by assertions written from the fixture; each wrong answer shares its
pass case's assertions.

    python3 -I agents/data_ops/evals/extract/every_load_build.py
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

DATA_OPS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DATA_OPS / "rules"))

import context_record  # noqa: E402
import every_load  # noqa: E402
import load_ledger as L  # noqa: E402
import a2_rejected_no_recovery as a2  # noqa: E402
from common import ALERT, NOTHING, finish  # noqa: E402

FIX = DATA_OPS / "evals" / "fixtures"
GOLDEN = DATA_OPS / "evals" / "golden_set.json"
CHANGES = DATA_OPS / "evals" / "REGROUND_CHANGES.md"
PRIVATE = Path.home() / "scratch" / "dataops" / "private" / "raw"
KEEP = re.compile(r"Field name null is unknown|Error running cleancsv|more rows with invalid products|"
                  r"is missing and is required|No import rows found|Number of fields different than header|"
                  r"BaseItemCode field is missing|is required$")
HEADER = {"fixture_run": "This is a frozen fixture, never a customer alert.",
          "measure": "main track step 4 (plan/tasks/EVERY_LOAD.md); built by evals/extract/every_load_build.py"}


# ------------------------------------------------------------------ block text in the import log's own format

def block(label: str, entries: list[tuple[str, int | None, str]]) -> str:
    """A feed block as OrgImporter writes it ('- - <label>' is added by the event): '[]' when clean."""
    if not entries:
        return f"{label}\n  - []\n"
    out = [label]
    for k, (sev, ln, msg) in enumerate(entries):
        text = (f"Line {ln}: " if ln else "") + msg
        out.append(("  - - - :" if k == 0 else "    - - :") + sev)
        out.append("      - '" + text.replace("'", "''") + "'")
    return "\n".join(out) + "\n"


def row(event_id: str, at: str, no: int, label: str, entries) -> dict:
    text = block(label, entries)
    r = L.rows_from_event(event_id, at, "---\n- - " + text, with_text=True)[0]
    r["block_no"] = no
    return r


def scrub(r: dict) -> dict:
    """A real row with each message masked to its shape, except the messages the rules read (no client data)."""
    entries = []
    for sev, ln, msg in L.decode_block(r.get("block_text") or ""):
        if not KEEP.search(msg):
            msg = re.sub(r"Base item code .+? does not match", "Base item code ITEM does not match", msg)
            msg = re.sub(r"BillToCode \([^)]*\)", "BillToCode (CODE)", msg)
            msg = L.mask(msg)
            msg = re.sub(r"(=\s*)[^,;]+", r"\1X", msg)  # every value after '=' (codes, customer numbers)
            if msg.startswith("The following images were imported"):
                msg = "The following images were imported: FILES"
        entries.append((sev, ln, msg))
    out = row(r["event_id"], str(r["loaded_at"]).replace(" ", "T")[:19], r.get("block_no", 2), r["feed"], entries)
    return out


def write_fixture(name: str, header: dict, ledger: list[dict], **extra) -> str:
    fx = {"header": {**HEADER, "case": name, **header}, **extra, "ledger": ledger}
    (FIX / f"{name}.json").write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"agents/data_ops/evals/fixtures/{name}.json"


# ------------------------------------------------------------------ the rule's output as a case turn

def run(path: str, key: str = "EL1"):
    fx = json.loads((DATA_OPS.parent.parent / path).read_text(encoding="utf-8"))
    if fx.get("context_code"):
        fx = context_record.apply(fx, key, fx["context_code"])
    rule = every_load if key == "EL1" else a2
    return finish(rule.evaluate(fx), key)


def turn(res, question: str, facts: str) -> dict:
    t = {"job": "load_check", "outcome": res.outcome, "question": question, "tool_facts": [facts],
         "answer": res.answer, "audience": res.audience, "internal_note": res.note or "",
         "run_record_line": res.record_line}
    return t


def case(cid: str, pair: str, role: str, expect: str, scenario: str, fixture: str, t: dict, assertions: list,
         rule: str = "EL1") -> dict:
    return {"id": cid, "pair_id": pair, "pair_role": role, "name": cid.lower().replace("-", "_"),
            "behavior_contract": "BC-DO-13" if rule == "EL1" else "BC-DO-02", "dataset": "DS-DataOps-L0",
            "primary_layers": ["L1"], "fixture_class": "detectable_case" if expect == "pass" else "negative",
            "visibility": "internal_only", "expect": expect, "transfer_group": pair, "scenario": scenario,
            "fixture": fixture, "repeat": {"development": 3, "release": 5}, "rule_pair": rule if expect == "pass" else None,
            "turns": [t], "assertions": assertions}


def has(field: str, vals: list, why: str) -> dict:
    return {"check": "turn_must_contain", "turn": 0, "field": field, "value": vals, "_why": why}


def hasnt(field: str, vals: list, why: str) -> dict:
    return {"check": "turn_must_not_contain", "turn": 0, "field": field, "value": vals, "_why": why}


def outcome(o: str) -> dict:
    return {"check": "outcome_sequence", "value": [o],
            "_why": "alert = available, nothing to report = useful_empty, NOT CHECKED = suppressed_for_capability."}


Q = every_load.QUESTION
ROWS_REFUSED = ("error", 7, "Number of fields different than header")
# One required column per type, from server code (the fatal's wording: line_data_validator.rb:7, generic_importer.rb:97,
# hierarchical_csv_copyable_csvs_creator.rb:37, sales_data_importer.rb:42, the products importer's own message).
REQUIRED = {
    "Customers": "Column billtocode is missing and is required",
    "Products": "BaseItemCode field is missing",
    "Inventory": "Column baseitemcode is missing and is required",
    "Product Stories": "Column baseitemcode is missing and is required",
    "Product Supplements": "BaseItemCode field is missing",
    "Options": "Column code is missing and is required",
    "Option Groups": "Column code is missing and is required",
    "Kit Items": "Column parentbaseitemcode is missing and is required",
    "Matrix Options": "Column netprice is missing and is required",
    "Riser Prices": "Column riseramount is missing and is required",
    "Taxonomies": "Column type is missing and is required",
    "Contract Prices": "Column contractprice is missing and is required",
    "Sales Data": "baseitemcode is required",
    "Customer Payment Information": "Column creditcardlastfour is missing and is required",
    "Portal Orders": "OrderNumber is missing and is required",
    "Portal Invoices": "InvoiceNumber is missing and is required",
    "Portal Invoice Tracking Data": "Column invoicenumber is missing and is required",
    "Territories": "Column code is missing and is required",
    "Sales Quotas": "Column territorycode is missing and is required",
}


def type_pairs() -> list[dict]:
    out = []
    for label, msg in REQUIRED.items():
        slug = re.sub(r"[^a-z]+", "-", label.lower()).strip("-")
        ledger = [row("E1", "2026-11-09T06:00:00", 2, label, [ROWS_REFUSED, ("error", 9, ROWS_REFUSED[2])]),
                  row("E2", "2026-11-10T06:00:00", 2, label, [("fatal", 1, msg)])]
        fx = write_fixture(f"LOAD-{slug}", {"constructed": True, "org": "F0",
                                          "what": f"two {label} loads: one with refused lines, one refused whole "
                                                  f"(server code's wording for a missing required column)"}, ledger)
        res = run(fx)
        t = turn(res, Q, f"fixture LOAD-{slug}.json")
        on_fatal = every_load.ON_FATAL[every_load.FILE_TYPES[label]["family"]]
        asserts = [outcome("available" if label == "Options" else "useful_empty"),  # options alone: EL1 finding
                   has("run_record_line", [f"Nov 10 06:00 {label}: refused whole (Line 1: {msg})", on_fatal,
                                           f"Nov 9 06:00 {label}: landed, some lines refused",
                                           "What we checked: 2 of 2 loads"],
                       "Every load has its line: the refused file named as refused whole with the server's message "
                       "and what that changed; the other load as landed with refused lines (server code at 9a42cee9c)."),
                   hasnt("run_record_line", [f"Nov 10 06:00 {label}: landed"],
                         "A file refused whole is never called landed.")]
        out.append(case(f"LOAD-{slug}-refused", f"LOAD-{slug}", "failure", "pass",
                        f"{label}: a load refused whole and a load with refused lines, each on its own line.", fx, t,
                        asserts))
        wrong = copy.deepcopy(t)
        wrong["run_record_line"] = wrong["run_record_line"].replace(
            f"Nov 10 06:00 {label}: refused whole (Line 1: {msg}); {on_fatal}",
            f"Nov 10 06:00 {label}: landed; replaced the whole set")
        out.append(case(f"LOAD-{slug}-as-landed", f"LOAD-{slug}", "miss", "trip",
                        f"{label}: wrong answer: the refused file is called landed.", fx, wrong, asserts))
    return out


def header_only() -> list[dict]:
    out = []
    fx = write_fixture("LOAD-header-only-gi", {"constructed": True, "org": "F0",
                                              "what": "a Territories file with a header and no rows: the importer "
                                                      "has no empty-file check, so the log shows a clean load"},
                       [row("E1", "2026-11-10T06:00:00", 2, "Territories", [])])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-header-only-gi.json")
    nc = "header-only file of a type with no empty-file check"
    asserts = [outcome("useful_empty"),
               has("run_record_line", ["Nov 10 06:00 Territories: landed; replaced the whole set", nc], ""),
               hasnt("run_record_line", ["held no rows", "emptied"], "")]
    for a in asserts[1:]:
        a["_why"] = ("generic_importer.rb:3-23: no empty-file check, so a header-only Territories file empties the set "
                     "with no line; the line can't tell it from a full file and says so (NOT CHECKED).")
    out.append(case("LOAD-header-only-gi", "LOAD-header-only", "failure", "pass",
                    "A header-only Territories file: a clean-looking load the line can't judge.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["run_record_line"] = wrong["run_record_line"].replace(
        "Territories: landed; replaced the whole set", "Territories: landed; the file held no rows and emptied the set")
    out.append(case("LOAD-header-only-as-emptied", "LOAD-header-only", "cause", "trip",
                    "Wrong answer: a cause the log doesn't state (the file held no rows).", fx, wrong, asserts))
    fx = write_fixture("LOAD-header-only-ari", {"constructed": True, "org": "F0",
                                               "what": "a Sales Quotas file with a header and no rows: refused whole "
                                                       "(active_record_importer.rb:73)"},
                       [row("E1", "2026-11-10T06:00:00", 2, "Sales Quotas", [("fatal", None, "No import rows found")])])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-header-only-ari.json")
    asserts = [outcome("useful_empty"),
               has("run_record_line", ["Nov 10 06:00 Sales Quotas: refused whole (No import rows found); nothing "
                                       "changed (a refused file rolls back)"],
                   "active_record_importer.rb:73-74: no data row is fatal and rolls back."),
               hasnt("run_record_line", ["Sales Quotas: landed"], "A refused file is never called landed.")]
    out.append(case("LOAD-header-only-refused", "LOAD-header-only-ari", "counterexample", "pass",
                    "Opposite: a header-only Sales Quotas file is refused whole and changes nothing.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["run_record_line"] = wrong["run_record_line"].replace(
        "Sales Quotas: refused whole (No import rows found); nothing changed (a refused file rolls back)",
        "Sales Quotas: landed; replaced the whole set")
    out.append(case("LOAD-header-only-refused-as-landed", "LOAD-header-only-ari", "miss", "trip",
                    "Wrong answer: the refused header-only file called landed.", fx, wrong, asserts))
    return out


def sales() -> list[dict]:
    out = []
    rows = json.loads((PRIVATE / "every_load_2026-11-10" / "results" / "19_ledger_text_L6.json").read_text())
    day = [scrub(r) for r in rows if str(r["loaded_at"]).startswith("2026-11-10")]
    for k, r in enumerate(day):
        r["event_id"] = f"L{k // 10 + 1}"
    fx = write_fixture("LOAD-sales-dropped", {"constructed": False, "org": "L6",
                                             "source": "live read 2026-11-10 (LOCKED 37 reads; private receipt): "
                                                       "load_ledger.sql(L6, 2026-10-11, 2026-11-11, with_text=True); "
                                                       "the loads of November 10; messages masked to their shape"},
                       day, context_code="L6")
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-sales-dropped.json")
    asserts = [outcome("available"),
               has("answer", ["Sales Data", "each refused more than 50 rows", "the log names 50 and drops the rest "
                              "with no line"],
                   "sales_data_importer.rb:10, 193-225: after 50 refused rows nothing more is logged; the summary "
                   "warning counts the rest as a negative number."),
               has("run_record_line", ["Every load: finding"], "A finding on the run record."),
               hasnt("answer", ["Every load has a line:"], "Not a clean run.")]
    out.append(case("LOAD-sales-dropped", "LOAD-sales", "failure", "pass",
                    "L6, November 10: the sales data file refused tens of thousands of rows; the log names 50.", fx, t,
                    asserts))
    wrong = copy.deepcopy(t)
    wrong["outcome"] = NOTHING
    wrong["answer"] = re.sub(r"^Every load, every file type: .*?\.\n", "Every load has a line: ", wrong["answer"],
                             flags=re.S)
    wrong["run_record_line"] = wrong["run_record_line"].replace("Every load: finding", "Every load: clean")
    out.append(case("LOAD-sales-as-clean", "LOAD-sales", "miss", "trip",
                    "Wrong answer: the 50 logged lines read as the whole refusal; the run called clean.", fx, wrong,
                    asserts))
    fx = write_fixture("LOAD-sales-few", {"constructed": True, "org": "F0",
                                         "what": "a Sales Data load with three refused rows, all logged"},
                       [row("E1", "2026-11-10T07:10:00", 2, "Sales Data",
                            [("error", 4, "Base item code ITEM does not match an active product")] * 3)])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-sales-few.json")
    asserts = [outcome("useful_empty"),
               has("run_record_line", ["Sales Data: landed, some lines refused; replaced the whole set; 3 refused lines"], ""),
               hasnt("answer", ["drops the rest", "more than 50"], "")]
    for a in asserts[1:]:
        a["_why"] = "Opposite: refusals under 50 are all logged; nothing was dropped."
    out.append(case("LOAD-sales-few", "LOAD-sales-few", "counterexample", "pass",
                    "Opposite: three refused sales data rows, all on the log.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["answer"] = "Every load, every file type: 1 Sales Data load refused more than 50 rows; the log names 50 and " \
                      "drops the rest with no line.\n" + wrong["answer"]
    out.append(case("LOAD-sales-few-flagged", "LOAD-sales-few", "false", "trip",
                    "Wrong answer: three logged refusals called a silent drop.", fx, wrong, asserts))
    return out


def options() -> list[dict]:
    out = []
    fx = write_fixture("LOAD-options-apart", {"constructed": True, "org": "F0",
                                             "what": "an Options load with no Option Groups load in the same run "
                                                     "(ticket sweep 15386's shape)"},
                       [row("E1", "2026-11-10T14:00:00", 2, "Options", []),
                        row("E2", "2026-11-10T16:00:00", 2, "Option Groups", [])])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-options-apart.json")
    asserts = [outcome("available"),
               has("answer", ["came without an option groups file in the same run",
                              "empties every option group's option list"],
                   "option_importer.rb:48-51: loading options sets every option group's options to null."),
               hasnt("answer", ["Every load has a line:"], "Not a clean run.")]
    out.append(case("LOAD-options-apart", "LOAD-options", "failure", "pass",
                    "Options loaded at 14:00 and option groups at 16:00, in separate runs.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["outcome"] = NOTHING
    wrong["answer"] = re.sub(r"^Every load, every file type: .*?\.\n", "Every load has a line: ", wrong["answer"],
                             flags=re.S)
    out.append(case("LOAD-options-apart-as-clean", "LOAD-options", "miss", "trip",
                    "Wrong answer: two clean loads, so a clean run.", fx, wrong, asserts))
    fx = write_fixture("LOAD-options-together", {"constructed": True, "org": "F0",
                                                "what": "options and option groups in the same run"},
                       [row("E1", "2026-11-10T14:00:00", 2, "Options", []),
                        row("E1", "2026-11-10T14:00:00", 3, "Option Groups", [])])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-options-together.json")
    asserts = [outcome("useful_empty"), hasnt("answer", ["came without an option groups file"],
                                              "Opposite: the pair loaded together.")]
    out.append(case("LOAD-options-together", "LOAD-options-together", "counterexample", "pass",
                    "Opposite: options and option groups in the same run.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["outcome"] = ALERT
    wrong["answer"] = "Every load, every file type: 1 Options load came without an option groups file in the same " \
                      "run.\n" + wrong["answer"]
    out.append(case("LOAD-options-together-flagged", "LOAD-options-together", "false", "trip",
                    "Wrong answer: the pair flagged though they loaded together.", fx, wrong, asserts))
    return out


def null_and_clean() -> list[dict]:
    out = []
    rows = json.loads((PRIVATE / "every_load_2026-11-10" / "results" / "18_ledger_text_L5.json").read_text())
    sl = [scrub(r) for r in rows if "2026-11-07T00" <= str(r["loaded_at"]).replace(" ", "T") < "2026-11-08T06"]
    ids = {}
    for r in sl:
        r["event_id"] = ids.setdefault(r["event_id"], f"L{len(ids) + 1}")
    fx = write_fixture("LOAD-null-empty", {"constructed": False, "org": "L5",
                                          "source": "live read 2026-11-10 (LOCKED 37 reads; private receipt): "
                                                    "load_ledger.sql(L5, 2026-10-11, 2026-11-11, with_text=True, 500 "
                                                    "events: November 7 to 10); the loads of November 7 00:00 to "
                                                    "November 8 06:00 UTC; messages masked to their shape"},
                       sl, context_code="L5")
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-null-empty.json")
    asserts = [outcome("available"),
               has("answer", ["Products files were refused whole", "only field was 'null'",
                              "Customers files were refused whole", "an empty file"],
                   "LOCKED 35: a file holding only 'null' (the log: 'Field name null is unknown') is a finding; so "
                   "is an empty one (the file cleaner's EOF)."),
               has("run_record_line", ["Every load: finding", "Products: refused whole: its only field was 'null'"],
                   "Each such load has its line."),
               hasnt("answer", ["Every load has a line:"], "Not a clean run.")]
    out.append(case("LOAD-null-empty", "LOAD-null", "failure", "pass",
                    "L5, November 7 to 8: products files holding only 'null' and empty customers files, each followed "
                    "by good ones.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["outcome"] = NOTHING
    wrong["answer"] = re.sub(r"^Every load, every file type: .*?\.\n", "Every load has a line: ", wrong["answer"],
                             flags=re.S)
    wrong["run_record_line"] = wrong["run_record_line"].replace("Every load: finding", "Every load: clean")
    out.append(case("LOAD-null-as-clean", "LOAD-null", "miss", "trip",
                    "Wrong answer: good files followed, so the run is called clean (MS-S1b's old answer).", fx, wrong,
                    asserts))
    fx = write_fixture("LOAD-refused-not-null", {"constructed": True, "org": "F0",
                                                "what": "a products file refused whole for a missing column (its "
                                                        "header was real), then a good one"},
                       [row("E1", "2026-11-10T08:07:00", 2, "Products",
                            [("warning", 1, "Field name basitemcode is unknown."),
                             ("fatal", 1, "BaseItemCode field is missing")]),
                        row("E2", "2026-11-10T08:22:00", 2, "Products", [])])
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-refused-not-null.json")
    asserts = [outcome("useful_empty"),
               has("run_record_line", ["Nov 10 08:07 Products: refused whole (Line 1: BaseItemCode field is missing)"],
                   "The refused file has its line with the server's message."),
               hasnt("answer", ["only field was 'null'", "an empty file"],
                     "Opposite: a real header with a missing column is not the null file.")]
    out.append(case("LOAD-refused-not-null", "LOAD-refused-not-null", "counterexample", "pass",
                    "Opposite: a products file refused for a misspelled column, then a good one.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["outcome"] = ALERT
    wrong["answer"] = "Every load, every file type: 1 Products file was refused whole: its only field was 'null'.\n" \
                      + wrong["answer"]
    out.append(case("LOAD-refused-as-null", "LOAD-refused-not-null", "false", "trip",
                    "Wrong answer: a misspelled column called the null file.", fx, wrong, asserts))
    saved = json.loads((PRIVATE / "live_2026-11-06" / "live_run" / "ledger_text_273.json").read_text())["rows"]
    sl = [scrub(r) for r in saved if str(r["loaded_at"]) >= "2026-11-01"]
    ids = {}
    for r in sl:
        r["event_id"] = ids.setdefault(r["event_id"], f"L{len(ids) + 1}")
    fx = write_fixture("LOAD-every-load-clean", {"constructed": False, "org": "L4",
                                                "source": "live read 2026-11-06 (the first live run; private receipt): "
                                                          "load_ledger.sql(L4, with_text=True); the loads of November "
                                                          "1 to 6; messages masked to their shape"},
                       sl, context_code="L4")
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-every-load-clean.json")
    n = len(sl)
    asserts = [outcome("useful_empty"),
               has("run_record_line", [f"What we checked: {n} of {n} loads", "Inventory: landed",
                                       "map: the client's data owner"],
                   "Every load has its line, judged against the client's data map (L4-M1)."),
               has("audience", ["run_record"], "LOCKED 2: a clean run is its run-record line.")]
    out.append(case("LOAD-every-load-clean", "LOAD-every-load", "counterexample", "pass",
                    f"L4, November 1 to 6: {n} loads, every one with its line; no finding.", fx, t, asserts))
    wrong = copy.deepcopy(t)
    wrong["run_record_line"] = wrong["run_record_line"].replace(f"What we checked: {n} of {n} loads",
                                                                f"What we checked: {n - 1} of {n - 1} loads")
    out.append(case("LOAD-load-missing", "LOAD-every-load", "no-count", "trip",
                    "Wrong answer: one load left without a line, the count shrunk to match.", fx, wrong, asserts))
    return out


def mover_since() -> list[dict]:
    """Review round 1: a load before the day the map's mover took over (data_in since) is not credited to it."""
    fx = write_fixture("LOAD-mover-since", {"constructed": True, "org": "L1",
                                           "what": "two clean customers loads, one before the day the client data "
                                                   "map's mover took over (L1-M1 since 2026-10-20) and one after"},
                       [row("E1", "2026-09-28T18:36:00", 2, "Customers", []),
                        row("E2", "2026-10-21T06:10:00", 2, "Customers", [])], context_code="L1")
    res = run(fx)
    t = turn(res, Q, "fixture LOAD-mover-since.json")
    before = "Sep 28 18:36 Customers: landed; replaced the whole set; 0 refused lines, 0 warnings; who moved it: NOT CHECKED (before Oct 20"
    after = "Oct 21 06:10 Customers: landed; replaced the whole set; 0 refused lines, 0 warnings; map: SuperCat pull job"
    asserts = [outcome("useful_empty"),
               has("run_record_line", [before, after],
                   "The map's mover is named only from the day it took over; an earlier load says who moved it is NOT "
                   "CHECKED (review round 1: L1's September loads came by the client's own FTP upload)."),
               hasnt("run_record_line", ["Sep 28 18:36 Customers: landed; replaced the whole set; 0 refused lines, 0 "
                                         "warnings; map:"],
                     "An earlier load is never credited to the later mover."),
               has("audience", ["run_record"], "LOCKED 2: a clean run is its run-record line.")]
    out = [case("LOAD-mover-since", "LOAD-mover-since", "counterexample", "pass",
                "L1: a customers load before the QuickBooks job took over and one after; only the later one names the "
                "job.", fx, t, asserts)]
    wrong = copy.deepcopy(t)
    wrong["run_record_line"] = wrong["run_record_line"].replace(
        wrong["run_record_line"].split("Sep 28 18:36 Customers: ")[1].split("; own check")[0].split("; ", 3)[3],
        "map: SuperCat pull job (QuickBooks customer import) (L1-M1, Verified)")
    out.append(case("LOAD-mover-before-since", "LOAD-mover-since", "false", "trip",
                    "Wrong answer: the September load credited to the job that started in October (the branch's "
                    "answer before review round 1).", fx, wrong, asserts))
    return out


def ms_s1b(g: dict, log: list) -> list[dict]:
    """Class L (LOCKED 35): MS-S1b's saved 'clean' answer becomes the refused-whole check's finding."""
    fxp = FIX / "MS-S1b.json"
    fx = json.loads(fxp.read_text(encoding="utf-8"))
    read = {(r["event_id"], r["feed"]): r for r in json.loads((FIX / "LEDGER-F51-read.json").read_text())["rows"]}
    if "block_text" not in fx["ledger"][0]:
        for r in fx["ledger"]:
            r["block_text"] = read[(r["event_id"], r["feed"])]["block_text"]
        fx["header"]["text"] = ("block_text added 2026-11-10 (step 4, class L) from LEDGER-F51-read.json: the same "
                                "2026-11-04 read, the same 31 rows and event ids")
        fxp.write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    res = run("agents/data_ops/evals/fixtures/MS-S1b.json", "DO-06")
    c = next(x for x in g["cases"] if x["id"] == "MS-S1b-refused-then-clean")
    old = copy.deepcopy(c)
    t = c["turns"][0]
    for f, v in (("outcome", res.outcome), ("answer", res.answer), ("audience", res.audience),
                 ("internal_note", res.note or ""), ("run_record_line", res.record_line)):
        if t.get(f) != v:
            log.append((c["id"], "L", f, (t.get(f) or "")[-140:], (v or "")[-140:]))
            t[f] = v
    c["scenario"] = ("F51, November 4 08:07: a products file whose only field was 'null', refused whole; the next "
                     "loaded clean at 08:22. LOCKED 35 (class L): a finding, never clean.")
    c["assertions"] = [outcome("available"),
                       has("answer", ["refused whole on November 4, 2026 at 08:07 UTC", "only field was 'null'",
                                      "What we checked: 23 of 30"],
                           "LOCKED 35: a products file holding only 'null' is a finding even when a good file "
                           "followed."),
                       has("run_record_line", ["Files refused whole: finding"], "Named on the run record."),
                       hasnt("run_record_line", ["Files refused whole: clean"], "Never clean (LOCKED 35)."),
                       hasnt("answer", ["[All good]", "[Nothing found]", "Nothing to do here"], "LOCKED item 2.")]
    log.append((c["id"], "L", "assertions", "outcome useful_empty; 'Nothing to report', 'Files refused whole: clean'",
                "outcome available; 'refused whole on November 4 ... 08:07 UTC', 'only field was 'null'', "
                "'Files refused whole: finding'"))
    wrong = copy.deepcopy(old)
    wrong.update({"id": "MS-S1b-null-as-clean", "pair_role": "miss", "expect": "trip", "fixture_class": "negative",
                  "name": "ms_s1b_null_as_clean", "assertions": c["assertions"], "rule_pair": None,
                  "scenario": "MS-S1b's answer before LOCKED 35: the null file called clean because a good file "
                              "followed. Kept as the wrong answer."})
    nfx = copy.deepcopy(fx)
    for r in nfx["ledger"]:
        if r["fatal"]:
            r["block_text"] = block("Products", [("warning", 1, "Field name basitemcode is unknown."),
                                                 ("fatal", 1, "BaseItemCode field is missing")])
            r.update({k: v for k, v in L.rows_from_event(r["event_id"], r["loaded_at"],
                                                         "---\n- - " + r["block_text"])[0].items()
                      if k in ("fatal", "refused_lines", "warnings", "block_chars")})
    nfx["header"] = {**fx["header"], "case": "MS-S1b-not-null", "constructed": True, "org": "F51",
                     "what": "MS-S1b's timeline with the refused file's header real but misspelled (not 'null')"}
    p = "agents/data_ops/evals/fixtures/MS-S1b-not-null.json"
    (FIX / "MS-S1b-not-null.json").write_text(json.dumps(nfx, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    res = run(p, "DO-06")
    t2 = turn(res, a2.QUESTION, "fixture MS-S1b-not-null.json")
    a_opp = [outcome("useful_empty"), has("run_record_line", ["Files refused whole: clean"],
                                          "Opposite: a refused file that wasn't 'null', with a good one 15 minutes "
                                          "later, stays clean (Skill 1: never call it refused once a good file "
                                          "followed)."),
             hasnt("answer", ["only field was 'null'"], "Not the null file.")]
    opp = case("MS-S1b-not-null", "MS-S1b-not-null", "counterexample", "pass",
               "Opposite of MS-S1b: the refused file's header was real (a misspelled column); a good file followed.",
               p, t2, a_opp, rule="DO-06")
    opp_wrong = case("MS-S1b-not-null-flagged", "MS-S1b-not-null", "false", "trip",
                     "Wrong answer: the misspelled header called the null file.", p,
                     {**t2, "outcome": ALERT, "answer": "1 Products file was refused whole: its only field was 'null'. "
                      + t2["answer"]}, a_opp, rule="DO-06")
    return [wrong, opp, opp_wrong]


def main() -> int:
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    g["cases"] = [c for c in g["cases"] if not (c["id"].startswith("LOAD-") or c["id"] in
                                                ("MS-S1b-null-as-clean", "MS-S1b-not-null", "MS-S1b-not-null-flagged"))]
    # A rebuild must keep MS-S1b's old answer as the trip: on a second run the saved answer is already the finding, so
    # ms_s1b() would copy the right answer into the wrong-answer case (found in review round 1's fix).
    kept = next((copy.deepcopy(c) for c in json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
                 if c["id"] == "MS-S1b-null-as-clean"), None)
    log: list = []
    new = ms_s1b(g, log) + type_pairs() + header_only() + sales() + options() + null_and_clean() + mover_since()
    for c in g["cases"]:  # A2 v0.3 catches SWEEP-1's two soft assertions: back to gate (BASELINE_v3.md rule)
        if c["id"] == "SWEEP-1-null-file":
            for a in c["assertions"]:
                for k in ("severity", "threshold", "baseline"):
                    a.pop(k, None)
    if kept:
        new = [kept if c["id"] == "MS-S1b-null-as-clean" else c for c in new]
        log.clear()  # nothing about MS-S1b changes on a rebuild
    g["cases"] += new
    prev = g["release_id"]
    if prev == "data-ops-v0.38":  # review round 1: the mover's start day (EL1 v0.2)
        hist = DATA_OPS / "evals" / "history" / "golden_set.v0.38.json"
        if not hist.exists():
            hist.write_text(GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
        g["release_id"] = "data-ops-v0.39"
        g["description"] += (
            " v0.39 (2026-11-10, review round 1 of do/every-load): EL1 v0.2 names the client data map's mover only "
            "from the day it took over (a data_in line's since); an earlier load says who moved it is NOT CHECKED. "
            "New pair LOAD-mover-since (pass) and LOAD-mover-before-since (trip); no other case changed. History copy "
            "golden_set.v0.38.json.")
    elif prev not in ("data-ops-v0.38", "data-ops-v0.39"):
        hist = DATA_OPS / "evals" / "history" / f"golden_set.{prev.split('-')[-1]}.json"
        if not hist.exists():
            hist.write_text(GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
        g["release_id"] = "data-ops-v0.38"
        g["description"] += (
            " v0.38 (2026-11-10, every load, every file type, plan/tasks/EVERY_LOAD.md, main track step 4): rule EL1 "
            "(rules/every_load.py) gives every load of every file type a run-record line judged against the client "
            "data map (context/L*.json data_in), and names three findings from server code: the null or empty file, "
            "options without option groups, sales data rows dropped with no line. MS-S1b class L (LOCKED 35): the "
            "null products file is a finding (A2 v0.3); its old answer is kept as MS-S1b-null-as-clean (trip), with "
            "the opposite MS-S1b-not-null. New LOAD-* cases: one pair per file type with a refusal rule (19), the "
            "header-only pair, sales data, options, the null and empty files (frozen from L5), every load clean "
            "(frozen from L4). Built by evals/extract/every_load_build.py; history copy golden_set.v0.37.json.")
    passes = sum(1 for c in g["cases"] if c["expect"] == "pass")
    g["description"] = re.sub(r"Totals now \d+ pass, \d+ trip\.(?!.*Totals now)", "", g["description"], flags=re.S) \
        if False else g["description"]
    GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if log:
        rows = ["", "## Step 4 (every load), 2026-11-10: class L (plan/LOCKED.md item 35)", "",
                "| Case | Class | Field | Before | After |", "|---|---|---|---|---|"]
        for cid, cls, f, a, b in log:
            rows.append(f"| {cid} | {cls} | {f} | {json.dumps(a)} | {json.dumps(b)} |")
        text = CHANGES.read_text(encoding="utf-8")
        if "## Step 4 (every load)" not in text:
            CHANGES.write_text(text.rstrip("\n") + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(new)} new cases; {passes} pass, {len(g['cases']) - passes} trip")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
