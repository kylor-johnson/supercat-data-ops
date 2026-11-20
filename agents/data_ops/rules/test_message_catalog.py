"""Tests for the message catalog (plan/LOCKED.md item 56(a); plan/tasks/PLUMBING.md, "A"). run_rules.py runs them; a
failure fails the suite.

    python3 -I agents/data_ops/rules/test_message_catalog.py

1. Every entry is whole: its fields take only their allowed values, it cites code (path:line under app/), and where the
   supercat_server checkout is on this machine each cited file exists at CODE_AT and each cited line is inside it.
2. Every say uses every named group of its match, and no slot that isn't a group or {file}.
3. Words: no "retired", "main picture", "Not written yet", "in your account" or "Needs attention" in any say or matters.
4. File names: every feed has a page name; those rules/import_account.py names agree.
5. The reader: messages() reads quoted, folded and |- block messages from a feed block.
6. FIXTURE: one pseudonymised message per real shape collected from the fourteen clients' reads (saved reads of
   2026-11-11 and 2026-11-19, live reads of 2026-11-20; private raw/live_2026-11-19/catalog/). No real customer
   number, name, email, picture name or item code: values are ITEM-1, CUST-1, PIC-1 style tokens. Each must match
   exactly one entry, the one named, and render with every value in it.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import message_catalog as MC  # noqa: E402
import patterns as P  # noqa: E402

SERVER = Path("~/scratch/dataops/supercat_server").expanduser()
BANNED = ("retired", "main picture", "not written yet", "in your account", "needs attention")
FIELDS = ("id", "feeds", "severity", "match", "effect", "fixer", "line_trust", "matters", "row", "say", "code")

# (feed, severity, stored message, entry id). Shapes from the real reads, values replaced.
FIXTURE = [
    # the file as it arrives
    ("Customers", "warning", 'Error running cleancsv: 2026/10/05 10:01:09 parse error on line 900, column 39: extraneous or '
                             'missing " in quoted-field', "cleancsv_stray_quote"),
    ("Portal Invoices", "warning", 'Error running cleancsv: 2026/10/20 10:05:51 record on line 110; parse error on line 111, '
                                   'column 10: extraneous or missing " in quoted-field', "cleancsv_stray_quote"),
    ("Portal Orders", "warning", 'Error running cleancsv: 2026/10/20 10:05:18 parse error on line 5752, column 554: '
                                 'extraneous or missing " in quoted-field', "cleancsv_stray_quote"),
    ("Portal Invoice Tracking Data", "warning", 'Error running cleancsv: 2026/10/20 10:06:32 parse error on line 16087, '
                                                'column 14: extraneous or missing " in quoted-field', "cleancsv_stray_quote"),
    ("Inventory", "warning", 'Error running cleancsv: 2026/11/06 16:08:09 parse error on line 1, column 610: bare " in '
                             'non-quoted-field', "cleancsv_bare_quote"),
    ("Customers", "warning", "Error running cleancsv: 2026/11/18 02:32:07 EOF", "cleancsv_empty"),
    ("Products", "warning", "Error running cleancsv: 2026/11/17 02:13:08 EOF", "cleancsv_empty"),
    ("Customers", "warning", "Line 900: Any value after quoted field isn't allowed in line 1.", "line_value_after_quote"),
    ("Portal Orders", "warning", "Line 5752: Any value after quoted field isn't allowed in line 1.", "line_value_after_quote"),
    ("Portal Invoice Tracking Data", "warning", "Line 16087: Any value after quoted field isn't allowed in line 1.",
     "line_value_after_quote"),
    ("Products", "warning", "Line 349: Any value after quoted field isn't allowed in line 1.", "line_value_after_quote"),
    ("Portal Invoices", "warning", "Line 110: Unclosed quoted field in line 1.", "line_unclosed_quote"),
    ("Products", "warning", "Line 1507: Unclosed quoted field in line 1.", "line_unclosed_quote"),
    ("Products", "warning", 'Line 1509: Illegal quoting, probably in the following text: HAS STOPS" ..OR.. "PIC-1.jpg',
     "line_illegal_quoting"),
    ("Products", "warning", "Line 1510: Illegal quoting, probably in the following text:", "line_illegal_quoting"),
    ("Inventory", "fatal", "Illegal quoting in line 1. e5b95e45-1c3b-4dca-93b0-68c59464682f", "file_bad_header"),
    ("Inventory", "fatal", "Line 3119: Too many errors, exception=Too many errors", "too_many_errors"),
    ("Portal Orders", "fatal", "Line 9647: Too many errors, exception=Too many errors", "too_many_errors"),
    ("Products", "error", "Line 1: Header field 2 is blank.", "header_blank"),
    ("Inventory", "error", "Line 1: Header field 2 is blank.", "header_blank"),
    ("Portal Orders", "error", "Line 1: Header field 63 is blank.", "header_blank"),
    ("Customers", "warning", "Line 1: Field name Territory2 is unknown.", "column_unknown"),
    ("Products", "warning", "Line 1: Field name null is unknown.", "column_unknown"),
    ("Products", "warning", "Line 1: Field name i.qty_available is unknown.", "column_unknown"),
    ("Portal Orders", "warning", "Line 1: Field name Rep Notes is unknown.", "column_unknown"),
    ("Portal Orders", "warning", "Line 1: Field name 0 is unknown.", "column_unknown"),
    ("Customers", "fatal", "Line 1: Column billtoaddress1 is missing and is required", "column_missing"),
    ("Products", "fatal", "Line 1: Column collectioncodes is missing and is required since your import method is "
                          "Auto-Create.", "column_missing"),
    ("Products", "fatal", "Line 1: Column TradeNameCode is missing and is required since your import method is "
                          "Auto-Create.", "column_missing"),
    ("Products", "fatal", "Line 1: BaseItemCode field is missing", "column_missing"),
    ("Inventory", "fatal", "No import rows found", "no_rows"),
    ("Inventory", "error", "Line 2291: Number of fields different than header", "fields_count"),
    ("Products", "error", "Line 5370: Number of fields different than header", "fields_count"),
    ("Products", "error", "Line 1183 BaseItemCode=ITEM-1: error=undefined method `empty?' for nil:NilClass if "
                          "!product_is_suite? && collection_codes.empty? ^^^^^^^", "crash_on_line"),
    ("Products", "fatal", "Line 1: undefined method `downcase' for nil:NilClass many_fields.keys.find { |attr| "
                          "field_name.downcase }", "crash_stopped_file"),
    # customers
    ("Customers", "error", "Line 1733: Default price code 't' must be a valid price level code", "customer_price_level_unknown"),
    ("Customers", "error", "Line 652: error=Validation failed: Code has already been taken: Customer # = CUST-1",
     "customer_code_taken"),
    ("Customers", "error", "Line 129: error=Validation failed: Buyer email is invalid: Customer # = CUST-2", "customer_invalid"),
    ("Customers", "error", "Line 590: error=Validation failed: Billing state can't be blank: Customer # = CUST-3",
     "customer_invalid"),
    ("Customers", "error", "Line 37: error=Validation failed: Billing city can't be blank, Billing state can't be blank: "
                           "Customer # = CUST-4", "customer_invalid"),
    ("Customers", "error", "Line 12: error=Validation failed: Billing address1 can't be blank: Customer # = CUST-5",
     "customer_invalid"),
    ("Customers", "error", "Line 16: error=Validation failed: Billing address2 is too long (maximum is 60 characters): "
                           "Customer # = CUST-6", "customer_invalid"),
    ("Customers", "error", "Line 9: error=Validation failed: Billing post code can't be blank: Customer # = CUST-7",
     "customer_invalid"),
    ("Customers", "error", "Line 3482: error=Validation failed: Default price code can't be blank: Customer # = CUST-8",
     "customer_invalid"),
    ("Customers", "error", "Line 25: error=Validation failed: Buyer last name is too long (maximum is 25 characters): "
                           "Customer # = CUST-9", "customer_invalid"),
    ("Customers", "error", "Line 40: error=Validation failed: Code is too long (maximum is 20 characters): Customer # = "
                           "CUST-10", "customer_invalid"),
    ("Customers", "error", "Line 41: error=Validation failed: City can't be blank: Customer # = CUST-11",
     "customer_shipto_invalid"),
    ("Customers", "error", "Line 5421: error=Missing BillToCode field", "customer_no_code"),
    ("Customers", "error", "Customer CUST-12 does not have at least 1 shipping location - failed to import",
     "customer_no_shipto"),
    # values that don't read
    ("Products", "error", "Line 2444: error=Parse exception: field=netprice, value='74x41x38', error=invalid floating point "
                          "value, BaseItemCode=ITEM-2", "value_unreadable_refused"),
    ("Products", "error", "Line 2445: error=Parse exception: field=newitem, value='39.75', error=invalid boolean value, "
                          "BaseItemCode=ITEM-3", "value_unreadable_refused"),
    ("Portal Orders", "error", "Line 295: error=Parse exception: field=lastmodifiedat, value='2.02609E+12', error=invalid "
                               "integer value", "value_unreadable_blanked"),
    ("Portal Orders", "error", "Line 296: error=Parse exception: field=shipcomplete, value='M', error=invalid boolean value",
     "value_unreadable_blanked"),
    ("Inventory", "error", "Line 12: error=Invalid value: field=nextavaildate3, value='0', error=unknown date format",
     "value_unreadable_ari"),
    ("Options", "error", "Line 683: Code can't be blank", "model_invalid_ari"),
    ("Options", "error", "Line 684: Name can't be blank", "model_invalid_ari"),
    ("Option Groups", "error", "Line 65: options is required", "option_group_no_options"),
    # inventory
    ("Inventory", "warning", "Line 2757: Product not found, record ignored., BaseItemCode=ITEM-4", "inventory_item_not_in_catalog"),
    ("Inventory", "warning", "Line 5952: Product not found, record ignored., BaseItemCode=ITEM-5 ( 21 )",
     "inventory_item_not_in_catalog"),
    ("Inventory", "warning", "Line 1180: Product not found, record ignored., BaseItemCode=ITEM 33",
     "inventory_item_not_in_catalog"),
    ("Inventory", "warning", "Line 52: Duplicate Line: This may break inventory display.", "inventory_duplicate_line"),
    ("Inventory", "warning", "Line 333: Invalid next scheduled receipt date", "inventory_arrival_date_unread"),
    # stories
    ("Product Stories", "warning", "Line 386: Product not found, record ignored, BaseItemCode=ITEM-6", "story_item_not_in_catalog"),
    # products, original path
    ("Products", "error", "Line 1438: BaseItemCode: ITEM-7: Invalid category code: 'CAT-1'", "product_code_unknown"),
    ("Products", "error", "Line 1439: BaseItemCode: ITEM-8: Invalid collection code: 'COLL-1'", "product_code_unknown"),
    ("Products", "error", "Line 1440: BaseItemCode: ITEM-9: Invalid suite group: 'GROUP-1'", "product_code_unknown"),
    ("Products", "warning", "Line 100: BaseItemCode: ITEM-10: Category code is missing. This may lead to unexpected results.",
     "product_no_category"),
    ("Products", "information", "The following items were missing category codes and asssigned to 'Other' category: ITEM-11, "
                                "ITEM-12", "products_put_in_other"),
    ("Products", "warning", "Line 663: BaseItemCode ITEM-13 listed more than once. Only last record updated.",
     "product_listed_twice"),
    ("Products", "warning", "Line 2150: Related item: 'ITEM-14' not found, BaseItemCode=ITEM-15", "product_related_not_in_catalog"),
    ("Products", "warning", "Line 677: ImageFileName: is not valid and will not be imported", "picture_name_blank"),
    ("Products", "warning", "Line 3641: ImageFileName: PIC-1 (1) SAMPLE.jpg is not valid and will not be imported",
     "picture_name_refused"),
    ("Products", "warning", "Line 3642: ImageFileName: PIC-2/X/3.jpg is not valid and will not be imported",
     "picture_name_refused"),
    ("Products", "warning", "Line 30: 6 image limit exceeded, image(s) (PIC-3.jpg) not imported., BaseItemCode=ITEM-16",
     "picture_limit"),
    ("Products", "warning", "Line 31: field materials truncated to 50 characters, BaseItemCode=ITEM-17", "product_text_cut"),
    ("Products", "warning", "Line 938: Missing item number, record ignored", "product_no_item_number"),
    ("Products", "warning", "Line 1: Custom field 'FIELD-1' is missing.", "product_custom_field_absent"),
    ("Products", "warning", "Line 272: Option group code is undefined, code=GRP-1", "product_option_group_unknown"),
    ("Products", "warning", "Line 80: BaseItemCode: ITEM-18: The following scan group codes are already used as an item "
                            "number: ITEM-19", "product_scan_code_taken"),
    ("Products", "error", "Line 81: error=Item number is too long (maximum is 40 characters) , BaseItemCode=ITEM-20",
     "product_invalid"),
    # products, new path
    ("Products", "warning", "Line 100 baseitemcode=ITEM-21: materials truncated to 50 characters.", "product_text_cut"),
    ("Products", "warning", "Line 1025 baseitemcode=ITEM-22: 12 image limit exceeded. imagefilename [PIC-4.jpg and "
                            "PIC-5.jpg] not imported.", "picture_limit"),
    ("Products", "warning", "Line 3471 baseitemcode=ITEM-23: Missing upcvalue.", "product_no_upc"),
    ("Products", "warning", "Line 3664 baseitemcode=ITEM-24: Collection code is missing. This may lead to unexpected "
                            "results.", "product_no_collection"),
    ("Products", "warning", "Line 4687 baseitemcode=ITEM-25: imagefilename https:/ is not valid and will not be imported",
     "picture_name_refused"),
    ("Products", "error", "Line 3666 baseitemcode=ITEM-26: Invalid collectioncodes code: 'COLL-2'", "product_code_unknown"),
    ("Products", "error", "Line 1183 BaseItemCode=ITEM-27: Missing TradeNameCode", "product_brand_missing_autocreate"),
    # products in several files
    ("Products", "error", " Item not found: ITEM-28 File: products_1.csv Line no: 285", "part_file_item_not_in_main"),
    ("Products", "error", " Item not found: ITEM-29 - File: products_1.csv Line no: 5850", "part_file_item_not_in_main"),
    # sales history
    ("Sales Data", "error", "Line 101: Base item code ITEM-30 does not match an active product", "sale_item_not_in_catalog"),
    ("Sales Data", "error", "Line 111: Base item code ITEM 34 does not match an active product", "sale_item_not_in_catalog"),
    ("Sales Data", "error", "Line 112: BillToCode (CUST-13) is invalid.", "sale_customer_unknown"),
    ("Sales Data", "warning", "-31769 more rows with invalid products", "sale_more_refused"),
    # options, option groups, risers
    ("Option Groups", "warning", "Line 338: Invalid option codes: OPT-1, OPT-2, OPT-3", "option_group_codes_unknown"),
    ("Option Groups", "warning", "Line 277: Invalid option codes: 94", "option_group_codes_unknown"),
    ("Riser Prices", "error", "Line 1726: Item number ITEM-31 is invalid, line skipped", "riser_item_unknown"),
    # categories
    ("Taxonomies", "error", "Line 1032: Code: GROUP-2 for Type: Group has already been used in an earlier line",
     "taxonomy_code_twice"),
    # Sales Portal
    ("Portal Orders", "fatal", "Line 119: Your order_data.csv file must be sorted by the OrderNumber column. For example, "
                               "in the current file you have records for order 100200 that are not sorted together.",
     "portal_not_sorted"),
    ("Portal Orders", "error", "Line 2: Value for column orderdate is missing and is required", "portal_value_blank"),
    ("Portal Orders", "warning", "Line 2: Column complete is required for the sales portal to work", "portal_column_needed"),
    ("Portal Orders", "information", "Line 2: Column orderorigin is not required, but enables more function in the sales "
                                     "portal", "portal_column_optional"),
    # pictures
    ("Images", "information", "The following images were imported: PIC-6.jpg, PIC-7.jpg", "pictures_loaded"),
    ("Images", "information", "The following images were imported: PIC-8.jpg and 12 more images", "pictures_loaded"),
    ("Option Images", "information", "The following option images were imported: PIC-9.jpg", "option_pictures_loaded"),
    ("Images", "information", "Image import halted early to let other jobs through. It will resume next chance available",
     "pictures_paused"),
    ("Images", "warning", "The image PIC-10_linedrawing.jpg is not in the sRGB colorspace. This may lead to colors appearing "
                          "incorrect on the iPad. Please upload an image in the sRGB colorspace.", "picture_not_srgb"),
    ("Images", "error", "No such file or directory @ apply2files - /home/app/releases/1/import/org/images/preprocessed-PIC-11 "
                        "off White.tif", "picture_prep_failed"),
    ("Images", "error", "There was an error processing the thumbnail for 60e634117: Command 'convert' returned 1",
     "picture_resize_failed"),
]


def check_entries() -> list[str]:
    bad = []
    ids = [e["id"] for e in MC.CATALOG]
    if len(ids) != len(set(ids)):
        bad.append("duplicate entry ids")
    for e in MC.CATALOG:
        i = e["id"]
        for f in FIELDS:
            if f not in e:
                bad.append(f"{i}: no {f}")
        if e["effect"] not in MC.EFFECTS:
            bad.append(f"{i}: effect {e['effect']!r}")
        if e["fixer"] not in MC.FIXERS:
            bad.append(f"{i}: fixer {e['fixer']!r}")
        if e["line_trust"] not in MC.LINE_TRUST:
            bad.append(f"{i}: line_trust {e['line_trust']!r}")
        if not e["severity"] or any(s not in MC.SEVERITIES for s in e["severity"]):
            bad.append(f"{i}: severity {e['severity']!r}")
        rows = e["row"].values() if isinstance(e["row"], dict) else [e["row"]]
        if any(r not in MC.ROWS for r in rows) or (isinstance(e["row"], dict) and "*" not in e["row"]):
            bad.append(f"{i}: row {e['row']!r}")
        for feed in e["feeds"] or ():
            if feed not in MC.FILE_NAMES:
                bad.append(f"{i}: feed {feed!r} has no page name")
        if not e["code"]:
            bad.append(f"{i}: cites no code")
        for c in e["code"]:
            if not re.match(r"^app/[\w/]+\.rb:\d+(?:-\d+)?(?:, \d+(?:-\d+)?)*$", c):
                bad.append(f"{i}: cite {c!r} is not path:line")
        groups = set(e["rx"].groupindex)
        slots = set(P.slots_of(e["say"]))
        if groups - slots:
            bad.append(f"{i}: say leaves out {sorted(groups - slots)}")
        if slots - groups - {"file"}:
            bad.append(f"{i}: say names {sorted(slots - groups - {'file'})}, which the match doesn't carry")
        if "{" in e["matters"]:
            bad.append(f"{i}: matters has a slot; it is one fixed sentence")
        for w in BANNED:
            if w in e["say"].lower() or w in e["matters"].lower():
                bad.append(f"{i}: banned words {w!r}")
    return bad


def check_code_cites() -> tuple[list[str], int]:
    """Each cited file exists at CODE_AT and each cited line is inside it. NOT CHECKED (0 evaluated) without the checkout."""
    if not (SERVER / ".git").exists():
        print("NOT CHECKED: code cites against supercat_server (no checkout on this machine)")
        return [], 0
    bad, lengths, n = [], {}, 0
    for e in MC.CATALOG:
        for c in e["code"]:
            path, _, lines = c.partition(":")
            if path not in lengths:
                r = subprocess.run(["git", "-C", str(SERVER), "show", f"{MC.CODE_AT}:{path}"], capture_output=True,
                                   text=True)
                lengths[path] = len(r.stdout.splitlines()) if r.returncode == 0 else None
            n += 1
            if lengths[path] is None:
                bad.append(f"{e['id']}: {path} not at {MC.CODE_AT}")
                continue
            top = max(int(x) for x in re.findall(r"\d+", lines))
            if top > lengths[path]:
                bad.append(f"{e['id']}: {c} is past the end of the file ({lengths[path]} lines)")
    return bad, n


def check_names() -> list[str]:
    import import_account as ia
    return [f"FILE_NAMES[{k!r}] is {MC.FILE_NAMES.get(k)!r}, import_account says {v!r}"
            for k, v in ia.FILE_NAMES.items() if MC.FILE_NAMES.get(k) != v]


def check_reader() -> list[str]:
    block = ("Products\n  - - - :warning\n      - 'Line 2: Related item: ''A-1'' not found, BaseItemCode=B-2'\n"
             "    - - :error\n      - |-\n        Line 3 BaseItemCode=C-3: error=undefined method `empty?' for nil:NilClass\n\n"
             "                if x.empty?\n    - - :warning\n      - 'Error running cleancsv: 2026/10/05 10:01:09 parse "
             "error on line 9, column\n        39: extraneous or missing \" in quoted-field\n\n        '\n"
             "    - - :fatal\n      - No import rows found\n")
    got = MC.messages(block)
    want = [("warning", "Line 2: Related item: 'A-1' not found, BaseItemCode=B-2"),
            ("error", "Line 3 BaseItemCode=C-3: error=undefined method `empty?' for nil:NilClass if x.empty?"),
            ("warning", 'Error running cleancsv: 2026/10/05 10:01:09 parse error on line 9, column 39: extraneous or '
                        'missing " in quoted-field'),
            ("fatal", "No import rows found")]
    return [] if got == want else [f"messages(): got {got}"]


def check_fixture() -> list[str]:
    bad = []
    for feed, sev, text, want in FIXTURE:
        hits = MC.matches(feed, sev, text)
        if [h["id"] for h in hits] != [want]:
            bad.append(f"fixture {want}: matched {[h['id'] for h in hits]} for {text!r}")
            continue
        c = MC.classify(feed, sev, text)
        if "None" in c["say"] or "{" in c["say"]:
            bad.append(f"fixture {want}: said {c['say']!r}")
        for g, v in c["groups"].items():
            if v and g not in ("count",) + tuple(c["entry"].get("wording_only", ())) and P.render("{x}", {"x": v}) not in c["say"] and MC.plain(v) not in c["say"]:
                bad.append(f"fixture {want}: the value of {g} ({v!r}) is not in {c['say']!r}")
        if c["groups"].get("customer") and not re.fullmatch(r"CUST-\d+", c["groups"]["customer"]):
            bad.append(f"fixture {want}: customer {c['groups']['customer']!r} is not a CUST-n token")
    return bad


HEDGES = re.compile(r"\b(?:may|might|probably|likely|unless)\b", re.I)


def check_row_text(catalog=None) -> list[str]:
    """Each entry that can be a row carries its own words (PLUMBING E, A to C): a why that names what a rep or the
    office sees, on every file it can be on; a yes of its own where it can be Confirm, which never says nothing changes
    on an entry that loses a line or a file; a fix (or SuperCat's to-do where SuperCat fixes it); no hedge in its say,
    matters or yes (eCat's own words quoted aside)."""
    bad = []
    for e in catalog or MC.CATALOG:
        rows = set(e["row"].values()) if isinstance(e["row"], dict) else {e["row"]}
        if rows == {"support_only"}:
            continue
        g = {k: "X1" for k in re.compile(e["match"]).groupindex}
        for feed in e["feeds"] or ("Products", "Portal Orders", "Customers", "Images", "Option Groups"):
            if MC.row_of(e, feed) == "support_only":
                continue
            w = MC.why(e, feed, g)
            if not MC.SEES_WORDS.search(w):
                bad.append(f"{e['id']} on {feed}: the why names nothing a rep or the office sees: {w!r}")
        if "confirm" in rows:
            if not e.get("yes"):
                bad.append(f"{e['id']}: can be Confirm and has no yes of its own")
            elif e["effect"] in MC.LOST_EFFECTS and re.search(r"(?i)nothing changes|right as it is", e["yes"]):
                bad.append(f"{e['id']}: loses a line and its yes says nothing changes")
            elif not e["yes"].startswith("Yes, "):
                bad.append(f"{e['id']}: its yes doesn't start \"Yes, \"")
        if not (e.get("fix") or e.get("todo")):
            bad.append(f"{e['id']}: no fix of its own")
        if e["fixer"] == "supercat" and not e.get("todo"):
            bad.append(f"{e['id']}: SuperCat fixes it and it has no to-do")
        for k in ("say", "matters", "yes"):
            if HEDGES.search(re.sub(r"\"[^\"]*\"", "", e.get(k) or "")):
                bad.append(f"{e['id']}: its {k} hedges: {e[k]!r}")
        if re.search(r"\b(?:pictures|option pictures) file\b", " ".join(str(e.get(k) or "") for k in ("fix", "say"))):
            bad.append(f"{e['id']}: names a pictures file (pictures are a folder)")
    return bad


def seeded_row_text() -> list[str]:
    """Each rule of check_row_text catches its seeded wrong case."""
    e = dict(MC.BY_ID["line_value_after_quote"])
    cases = {"no yes": dict(e, yes=""), "nothing changes": dict(e, yes="Yes, this is right as it is. Nothing changes."),
             "hedge": dict(e, matters="The line may be gone, so reps can't see it."),
             "no rep": dict(e, matters="That code is in the file twice.", effect="loaded_with_change"),
             "no fix": dict(e, fix="", todo=""), "pictures file": dict(e, fix="Correct it in the pictures file.")}
    return [f"seeded case not caught: {k}" for k, c in cases.items() if not check_row_text([c])]


BULKS = ("value", "placeholder", "remove", "right")


def check_reply(reply=None, settings=None, catalog=None) -> list[str]:
    """The answers drawn under a row (Kylor, 2026-11-20, rules 3, 8 and 9): every REPLY line names a catalog entry, its
    bulk answers are known ones, a prefilled box takes its value from a group the entry's message carries, and every
    option-group entry that can be a client row draws a codes box and says what an option group is on the iPad; every
    SETTINGS line names an entry, a group of its message, and server lines to cite."""
    bad = []
    reply = MC.REPLY if reply is None else reply
    settings = MC.SETTINGS if settings is None else settings
    by_id = {e["id"]: e for e in (catalog or MC.CATALOG)}
    for k, v in reply.items():
        e = by_id.get(k)
        if not e:
            bad.append(f"REPLY {k}: no such entry")
            continue
        groups = set(re.compile(e["match"]).groupindex)
        if any(b not in BULKS for b in v.get("bulk", ())):
            bad.append(f"REPLY {k}: an unknown bulk answer in {v.get('bulk')}")
        if v.get("prefill") and v["prefill"] not in groups:
            bad.append(f"REPLY {k}: prefills from {v['prefill']!r}, which its message doesn't carry")
        for slot in P.slots_of(v.get("value") or ""):
            if slot not in groups:
                bad.append(f"REPLY {k}: its box names {{{slot}}}, which its message doesn't carry")
    for e in (catalog or MC.CATALOG):
        rows = set(e["row"].values()) if isinstance(e["row"], dict) else {e["row"]}
        if e["id"].startswith("option_group") and rows - {"support_only"}:
            if not dict(MC.REPLY_DEFAULT, **reply.get(e["id"], {})).get("codes"):
                bad.append(f"{e['id']}: an option group row with no codes box (rule 9)")
            if "An option group is the list of choices" not in (e.get("matters") or "") or "iPad" not in e["matters"]:
                bad.append(f"{e['id']}: doesn't say what an option group is on the iPad (rule 9)")
    for k, setting_ in settings.items():
        e = by_id.get(k)
        if not e:
            bad.append(f"SETTINGS {k}: no such entry")
            continue
        if setting_["when"][0] not in re.compile(e["match"]).groupindex:
            bad.append(f"SETTINGS {k}: its condition reads {setting_['when'][0]!r}, which the message doesn't carry")
        if not setting_.get("code") or not all(re.match(r"^app/[\w/]+\.rb:\d+(?:-\d+)?$", c) for c in setting_["code"]):
            bad.append(f"SETTINGS {k}: no server lines to cite")
        if not setting_.get("setting") or not setting_.get("offer"):
            bad.append(f"SETTINGS {k}: no setting or no offer")
    return bad


def seeded_reply() -> list[str]:
    """Each rule of check_reply catches its seeded wrong case."""
    og = dict(MC.BY_ID["option_group_no_options"])
    cases = {"unknown entry": dict(reply={"no_such_entry": {}}),
             "unknown bulk": dict(reply={"customer_invalid": dict(bulk=("everything",))}),
             "prefill from nothing": dict(reply={"customer_invalid": dict(prefill="email")}),
             "codes box missing": dict(reply={"option_group_no_options": dict(codes=False)}),
             "option group not explained": dict(reply={}, catalog=[dict(og, matters="It came in empty.")]),
             "setting without lines": dict(reply={}, settings={"picture_limit": dict(MC.SETTINGS["picture_limit"],
                                                                                      code=[])}),
             "setting on a group the message lacks": dict(reply={}, settings={"picture_limit": dict(
                 MC.SETTINGS["picture_limit"], when=("width", "6"))})}
    out = []
    for k, c in cases.items():
        cat = c.get("catalog")
        if cat:
            cat = cat + [e for e in MC.CATALOG if e["id"] != cat[0]["id"]]
        if not check_reply(c.get("reply"), c.get("settings", {}), cat):
            out.append(f"seeded case not caught: {k}")
    return out


def check_setting_cites() -> tuple[list[str], int]:
    """Each SETTINGS line's server cite is a file at CODE_AT that reads the setting at the cited lines."""
    if not (SERVER / ".git").exists():
        print("NOT CHECKED: setting cites against supercat_server (no checkout on this machine)")
        return [], 0
    bad, n = [], 0
    for k, setting_ in MC.SETTINGS.items():
        for c in setting_["code"]:
            path, _, lines = c.partition(":")
            r = subprocess.run(["git", "-C", str(SERVER), "show", f"{MC.CODE_AT}:{path}"], capture_output=True,
                               text=True)
            n += 1
            if r.returncode:
                bad.append(f"SETTINGS {k}: {path} not at {MC.CODE_AT}")
                continue
            lo, hi = (int(x) for x in (lines.split("-") + [lines])[:2])
            body = "\n".join(r.stdout.splitlines()[lo - 1:hi])
            if setting_["setting"] not in body and "max_product_images" not in body:
                bad.append(f"SETTINGS {k}: {c} doesn't read {setting_['setting']}")
    return bad, n


def run() -> list[str]:
    bad = check_entries() + check_names() + check_reader() + check_fixture() + check_row_text() + seeded_row_text() + \
        check_reply() + seeded_reply()
    set_bad, sn = check_setting_cites()
    if sn:
        print(f"setting cites: evaluated {sn} of {sum(len(setting_['code']) for setting_ in MC.SETTINGS.values())}")
    bad += set_bad
    code_bad, n = check_code_cites()
    if n:
        print(f"code cites: evaluated {n} of {sum(len(e['code']) for e in MC.CATALOG)}")
    return bad + code_bad


def main() -> int:
    bad = run()
    for b in bad:
        print("FAIL", b)
    print(f"message catalog: {len(MC.CATALOG)} entries, {len(FIXTURE)} fixture messages, "
          f"{'all pass' if not bad else f'{len(bad)} failures'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
