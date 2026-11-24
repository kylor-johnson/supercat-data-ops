"""The message catalog (plan/LOCKED.md item 56(a); plan/tasks/PLUMBING.md, "A. The message catalog").

Every warning, error, information and fatal line eCat's importers and the model validations an import can hit write
into import_events.data, once, derived from supercat_server's own code (origin/master at CODE_AT, read with git show
and git grep only). One entry per message shape:

    id          a short key, stable across builds
    feeds       the import-log block labels the message is written under (None: any file); the page's file name is
                FILE_NAMES[label]
    severity    the severities the code writes it with ("information", "warning", "error", "fatal")
    match       a regex over the stored message text, "Line N: " prefix included where eCat writes one, with a named
                group for every value it carries (line, customer number, item, field, value, picture name, code ...)
    effect      what eCat did, from the code path: line_refused | value_dropped | file_skipped | loaded_with_change |
                info
    fixer       client (the file's builder: the client's ERP or file; where the context record says SuperCat builds
                that file, read it as supercat) | supercat (eCat's own code or a SuperCat process) | nobody
    line_trust  whether eCat's line number is the file's real line (LINE_TRUST below)
    matters     one plain sentence for an admin: what a rep or the office sees because of it
    row         attention | confirm | support_only, or {page file name: row, "*": default} where it depends on the file.
                Kylor's rule: a warning on a line that still came in is support_only unless a rep sees a difference;
                inventory's "Product not found, record ignored." is support_only (LOCKED 44)
    say         the row sentence, rendered with rules/patterns.render(): every named group is a slot, an optional one
                written {x??...|...}; {file} is the page's file name (not a group)
    wording_only  (optional) groups that only pick the wording, so their value is not quoted in the sentence
    code        path:line at CODE_AT for the message and for the effect

Words (Kylor, 2026-11-19; COMMUNICATION.md "Kylor's wording calls"): plain admin words, verdict first, the value and
where it is (file line, customer number, item, picture); never "retired" (say "no longer in your catalog"), never
"main picture" (say "no picture"), no admin-console jargon, no "Not written yet". test_message_catalog.py checks the
words, the regexes, every cite and every slot, and runs a pseudonymised fixture of the real message shapes from the
fourteen clients' reads: each must match exactly one entry.

Use (Builder B):

    import message_catalog as MC
    for sev, text in MC.messages(block_text):          # one feed block of import_events.data, as the ledger reads it
        hit = MC.classify(feed, sev, text)              # None when no entry matches: list it for Kylor, never a row
        hit["row"], hit["say"], hit["groups"], hit["entry"]["effect"], ...

    python3 -I agents/data_ops/rules/message_catalog.py --check DIR [DIR ...]   # every ledger_text_*.json under the
        dirs: messages that match no entry, by feed and shape (private folders only; prints no values)
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import patterns as P  # noqa: E402

CODE_AT = "2989a5e11"  # supercat_server origin/master, read 2026-11-19

EFFECTS = ("line_refused", "value_dropped", "file_skipped", "loaded_with_change", "info")
FIXERS = ("client", "supercat", "nobody")
ROWS = ("attention", "confirm", "support_only")
SEVERITIES = ("information", "warning", "error", "fatal")
LINE_TRUST = {
    "file_line": "eCat's line is the line of the file as it arrived, the header being line 1 (FileReader counts physical "
                 "lines, app/models/file_reader.rb:59-89). One caveat: cleancsv turns a line break inside a quoted "
                 "field into a space before reading (app/models/utility.rb:205-213), so after such a field the count "
                 "runs one short of the client's own file",
    "file_line_not_inner": "the 'Line N:' prefix is the real line; the 'in line 1' inside the text is Ruby parsing that "
                           "one line alone (app/models/file_reader.rb:66-77) and is never the file's line",
    "cleancsv_line": "cleancsv's own line number, counted on the file as it arrived (cleancsv failed, so nothing was "
                     "rewritten; app/models/utility.rb:205-219): the real line",
    "part_file_line": "the line of the named part file of a multi-file products drop (app/models/join_csv.rb:102-140)",
    "header": "line 1, the header row",
    "none": "the message names no line",
}

# The import log's block label -> the file's name on the page. The labels rules/import_account.py already names keep
# its words (test_message_catalog checks they agree); the rest are named the way the file is (FUNDAMENTALS.md 1).
FILE_NAMES = {
    "Customers": "Customers", "Inventory": "Inventory", "Products": "Products", "Images": "Pictures",
    "Product Stories": "Product stories", "Portal Invoices": "Sales Portal invoices",
    "Portal Orders": "Sales Portal orders", "Sales Data": "Sales history", "Customer Favorites": "Sales history",
    "Taxonomies": "Categories", "Options": "Options", "Option Groups": "Option groups",
    "Matrix Options": "Matrix options", "Option Images": "Option pictures", "Product Image Downloads": "Picture sync",
    "Portal Invoice Tracking Data": "Shipment tracking", "Contract Prices": "Contract prices",
    "Kit Items": "Kits", "Riser Prices": "Riser prices", "Territories": "Territories", "Sales Quotas": "Sales quotas",
    "Customer Payment Information": "Saved cards", "Product Supplements": "Product supplements", "Users": "Users",
    "Import File Processing": "File conversion", "pricing file (org setting)": "Price list",
}

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
PFX = r"^(?:Line (?P<line>\d+):? )?"
HPFX = r"^(?:Line \d+:? )?"  # a header-level or once-per-file message: its line is always the header, or none  # "Line N: " (most importers); optional where a message can come without it
# The new products path writes "Line N <BaseItemCode header>=<item>: " (product_importer_lib/helpers.rb:115-130);
# the original path writes "Line N: " and, on taxonomy messages, "BaseItemCode: <item>: " (importer.rb:386-388).
PPFX = r"^(?:Line (?P<line>\d+)(?: [A-Za-z]+=(?P<row_item>[^:]*))?:? )?"
PPFX_NC = r"^(?:Line (?P<line>\d+)(?: [A-Za-z]+=[^:]*)?:? )?"  # the same, where the message names its item itself
BIC = r"(?:, BaseItemCode=(?P<item>.+?))?"  # the original path's ", BaseItemCode=<item>" suffix (importer.rb:147-157)
ORIG_ITEM = r"(?:BaseItemCode: (?P<item>.+?): )?"
PRODUCTS = ("Products", "Product Supplements")
PORTAL = ("Portal Orders", "Portal Invoices")
GENERIC_FEEDS = ("Option Groups", "Kit Items", "Territories", "Portal Invoice Tracking Data")
# a refused line, by the file it is in: costs the client data where reps use it; confirm elsewhere
REFUSED_ROW = {"Customers": "attention", "Products": "attention", "Inventory": "attention",
               "Sales Portal orders": "confirm", "Sales Portal invoices": "confirm", "Shipment tracking": "confirm",
               "Sales history": "support_only", "*": "confirm"}

L_ = "{line??Line {line} of the {file} file|The {file} file}"  # the opener most rows share
ITEM_ = "{item??item {item}|{row_item??item {row_item}|an item}}"

CATALOG: list[dict] = [
    # ---------------------------------------------------------------- the file as it arrives (cleancsv, the reader)
    dict(id="cleancsv_stray_quote", feeds=None, severity=("warning",),
         match=r"^Error running cleancsv: \S+ \S+ (?:record on line (?P<record>\d+); )?parse error on line (?P<line>\d+), "
               r"column (?P<column>\d+): extraneous or missing \" in quoted-field\s*$",
         effect="info", fixer="client", line_trust="cleancsv_line",
         matters="A quote mark is out of place on that line; eCat read the file as it was sent, and the next message "
                 "says which line it skipped because of it.",
         row="support_only",
         say="The {file} file has a stray quote mark on line {line}{record??, in the record that starts on line {record}|}"
             " (character {column}); eCat read the file as sent.",
         code=["app/models/utility.rb:205-219", "app/models/file_reader.rb:66-80"]),
    dict(id="cleancsv_bare_quote", feeds=None, severity=("warning",),
         match=r"^Error running cleancsv: \S+ \S+ (?:record on line (?P<record>\d+); )?parse error on line (?P<line>\d+), "
               r"column (?P<column>\d+): bare \" in non-quoted-field\s*$",
         effect="info", fixer="client", line_trust="cleancsv_line",
         matters="A value on that line has a quote mark in the middle of it; eCat read the file as it was sent, and "
                 "the next message says which line it skipped because of it.",
         row="support_only",
         say="The {file} file has a quote mark inside a value on line {line}{record??, in the record that starts on line "
             "{record}|} (character {column}); eCat read the file as sent.",
         code=["app/models/utility.rb:205-219", "app/models/file_reader.rb:66-80"]),
    dict(id="cleancsv_empty", feeds=None, severity=("warning",),
         match=r"^Error running cleancsv: \S+ \S+ EOF\s*$",
         effect="info", fixer="client", line_trust="none",
         matters="The file arrived empty; the message after it says what eCat did with it.",
         row="support_only",
         say="The {file} file arrived empty.",
         code=["app/models/utility.rb:205-219"]),
    dict(id="cleancsv_other", feeds=None, severity=("warning",),
         match=r"^Error running cleancsv: (?!\S+ \S+ EOF\s*$)(?!\S+ \S+ (?:record on line \d+; )?parse error on line \d+, "
               r"column \d+: (?:extraneous or missing \" in quoted-field|bare \" in non-quoted-field)\s*$)(?P<detail>.+)$",
         effect="info", fixer="client", line_trust="none",
         matters="eCat could not tidy the file before reading it and read it as it was sent; its other messages say "
                 "what that cost.",
         row="support_only",
         say="eCat could not tidy the {file} file before reading it ({detail}) and read it as sent.",
         code=["app/models/utility.rb:205-219"]),
    dict(id="line_value_after_quote", feeds=None, severity=("warning",),
         match=PFX + r"Any value after quoted field isn't allowed in line 1\.$",
         effect="line_refused", fixer="client", line_trust="file_line_not_inner",
         matters="That line's record did not come in from this file: a quote mark on it is followed by more text, so "
                 "eCat could not read the line.",
         row=REFUSED_ROW,
         say=L_ + " was skipped: a quote mark on it is followed by more text, so eCat could not read the line.",
         code=["app/models/file_reader.rb:66-80"]),
    dict(id="line_unclosed_quote", feeds=None, severity=("warning",),
         match=PFX + r"Unclosed quoted field in line 1\.$",
         effect="line_refused", fixer="client", line_trust="file_line_not_inner",
         matters="That line's record did not come in from this file: a quote mark on it is never closed, and the "
                 "line after it is read as a line of its own.",
         row=REFUSED_ROW,
         say=L_ + " was skipped: a quote mark on it is never closed, so eCat could not read the line.",
         code=["app/models/file_reader.rb:66-80"]),
    dict(id="line_illegal_quoting", feeds=None, severity=("warning",),
         match=PFX + r"Illegal quoting, probably in the following text:(?: (?P<text>.+))?$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in from this file: quote marks inside its values broke the line.",
         row=REFUSED_ROW,
         say=L_ + " was skipped: quote marks in it broke the line{text??, near: {text}|}.",
         code=["app/models/file_reader.rb:66-80"]),
    dict(id="line_csv_other", feeds=None, severity=("warning",),
         match=r"^(?!.*(?:Any value after quoted field|Unclosed quoted field))" + PFX[1:] + r"(?P<detail>[^,]+?) (?:in line 1\.|\(line 1\)\.)$",
         effect="line_refused", fixer="client", line_trust="file_line_not_inner",
         matters="That line's record did not come in from this file: eCat could not read the line.",
         row=REFUSED_ROW,
         say=L_ + " was skipped: eCat could not read it ({detail}).",
         code=["app/models/file_reader.rb:66-80"]),
    dict(id="line_bad_characters", feeds=None, severity=("warning",),
         match=PFX + r"Invalid character encoding$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in from this file: it holds characters eCat can't read.",
         row=REFUSED_ROW,
         say=L_ + " was skipped: it holds characters eCat can't read.",
         code=["app/models/file_reader.rb:23-48, 81-83"]),
    dict(id="file_bad_header", feeds=None, severity=("fatal",),
         match=PFX + r"(?P<detail>Invalid character encoding|Invalid line ending|Illegal quoting in line 1\.|"
                     r"Unclosed quoted field in line 1\.|Any value after quoted field isn't allowed in line 1\.)"
                     r"(?: (?P<ref>" + UUID + r"))?(?:, exception=.*)?$",
         effect="file_skipped", fixer="client", line_trust="file_line_not_inner",
         matters="Nothing in the file was loaded: its first line (the column names) or one very long line could not "
                 "be read, so what eCat had before stays as it was.",
         row="attention",
         say="The {file} file was not loaded: {line??line {line}|its first line} could not be read ({detail}"
             "{ref??, eCat reference {ref}|}).",
         code=["app/models/file_reader.rb:23-30, 82, 92-94", "app/services/importer/active_record_importer.rb:49, 93",
               "app/models/importer/customer_importer.rb:169"]),
    dict(id="too_many_errors", feeds=None, severity=("fatal",),
         match=PFX + r"Too many errors(?:, exception=Too many errors)?(?: (?P<ref>" + UUID + r"))?$",
         effect="file_skipped", fixer="client", line_trust="file_line",
         matters="Nothing in the file was loaded: eCat stops after 1,000 refused lines and keeps what it had before.",
         row="attention",
         say="The {file} file was not loaded: eCat stopped {line??at line {line} |}after more than 1,000 refused lines"
             "{ref??, eCat reference {ref}|}.",
         code=["app/models/file_reader.rb:5, 86, 92-94", "app/services/importer/active_record_importer.rb:74"]),
    dict(id="header_blank", feeds=None, severity=("error",),
         match=HPFX + r"Header field (?P<column>\d+) is blank\.$",
         effect="value_dropped", fixer="client", line_trust="header",
         matters="A column has no name, so nothing in that column was loaded; usually an empty column at the "
                 "end of the file.",
         row="support_only",
         say="Column {column} of the {file} file has no name, so its values were not loaded.",
         code=["app/models/importer.rb:120-127", "app/services/importer/transformer.rb:262-270"]),
    dict(id="column_unknown", feeds=None, severity=("warning",),
         match=HPFX + r"Field name (?P<column>.+) is unknown\.$",
         effect="value_dropped", fixer="client", line_trust="header",
         matters="eCat doesn't read a column by that name, so its values were not loaded; nothing a rep sees changes "
                 "when the column wasn't meant for eCat.",
         row="support_only",
         say="The {file} file's column \"{column}\" isn't one eCat reads, so its values were not loaded.",
         code=["app/models/importer.rb:128-131", "app/services/importer/transformer.rb:262-270"]),
    dict(id="column_missing", feeds=None, severity=("fatal",),
         match=HPFX + r"(?:Column (?P<column>\w+) is missing and is required(?: since your import method is Auto-Create)?\.?"
                     r"|(?P<column2>BaseItemCode) field is missing|(?P<column3>\w+) is missing and is required)$",
         effect="file_skipped", fixer="client", line_trust="header",
         matters="Nothing in the file was loaded because a column eCat needs isn't in it; what eCat had before stays "
                 "as it was.",
         row="attention",
         say="The {file} file was not loaded: it has no {column??{column}|{column2??{column2}|{column3}}} column, "
             "which eCat needs.",
         code=["app/services/importer/line_data_validator.rb:6-11, 45-72",
               "app/services/importer/product_importer_lib/validators.rb:10-39",
               "app/models/importer/product_importer_orig.rb:931-975",
               "app/models/importer/hierarchical_csv_copyable_csvs_creator.rb:36-38",
               "app/models/importer/customer_importer.rb:169"]),
    dict(id="column_required_fatal", feeds=None, severity=("fatal",),
         match=HPFX + r"(?P<column>[a-z]\w*) is required$",
         effect="file_skipped", fixer="client", line_trust="header",
         matters="Nothing in the file was loaded because a column eCat needs isn't in it; what eCat had before stays "
                 "as it was.",
         row="attention",
         say="The {file} file was not loaded: it has no {column} column, which eCat needs.",
         code=["app/models/importer/generic_importer.rb:93-101", "app/models/importer/sales_data_importer.rb:37-46",
               "app/models/importer/contract_price_importer.rb:103", "app/models/importer/user_importer.rb:105"]),
    dict(id="no_rows", feeds=None, severity=("fatal",),
         match=HPFX + r"(?:No import rows found|No import records found|(?P<no_header>Missing header record|Missing header row))"
                     r"(?: (?P<ref>" + UUID + r"))?$",
         effect="file_skipped", fixer="client", line_trust="none",
         matters="The file had nothing in it after the column names (or no column names at all), so eCat kept what "
                 "it had before.",
         row="attention",
         say="The {file} file was not loaded: {no_header??it has no column names|it had no lines to load}"
             "{ref??, eCat reference {ref}|}.",
         code=["app/services/importer/active_record_importer.rb:73-74", "app/models/importer.rb:322-328",
               "app/services/importer/line_data_validator.rb:48"]),
    dict(id="fields_count", feeds=None, severity=("error",),
         match=PFX + r"Number of fields different than header$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in: it has more or fewer values than the file has columns, usually "
                 "a comma inside a value.",
         row=REFUSED_ROW,
         say=L_ + " was refused: it has a different number of values than the file has columns.",
         code=["app/services/importer/active_record_importer.rb:104-107", "app/models/importer/customer_importer.rb:77-79",
               "app/models/importer/generic_importer.rb:60-62", "app/models/importer/product_importer_orig.rb:413-417",
               "app/models/importer/contract_price_importer.rb:114", "app/models/importer/user_importer.rb:38"]),
    dict(id="import_crashed", feeds=None, severity=("fatal",),
         match=PFX + r"(?!Too many errors)(?!No import r)(?!Missing header)(?!Invalid character encoding)"
                     r"(?!Invalid line ending)(?!Illegal quoting in line 1)(?!Unclosed quoted field in line 1)"
                     r"(?!Any value after quoted field)(?P<detail>.*?) (?P<ref>" + UUID + r")$",
         effect="file_skipped", fixer="supercat", line_trust="file_line",
         matters="eCat stopped on an error of its own and kept what it had before.",
         row="attention",
         say="The {file} file was not loaded: eCat hit an error of its own{line?? at line {line}|} "
             "(\"{detail}\", eCat reference {ref}).",
         code=["app/services/importer/active_record_importer.rb:83-93", "app/models/importer/customer_importer.rb:338-352",
               "app/models/importer/generic_importer.rb:26-39", "app/models/importer/csv_importer.rb:30-37",
               "app/models/importer/hierarchical_csv_importer.rb:58", "app/models/importer/sales_data_importer.rb:131-145",
               "app/models/importer.rb:258-271", "app/models/importer/product_importer_orig.rb:137-157"]),
    dict(id="crash_on_line", feeds=None, severity=("error",),
         match=PPFX + r"(?:error=)?(?P<detail>undefined method `[^']+' for nil:NilClass)(?: .*)?$",
         effect="line_refused", fixer="supercat", line_trust="file_line",
         matters="eCat hit an error of its own on that line and left the record out; often a value the importer "
                 "expected is blank.",
         row=REFUSED_ROW,
         say=L_ + "{row_item?? (item {row_item})|} was refused by an error in eCat itself (\"{detail}\").",
         code=["app/services/importer/active_record_importer.rb:120-125",
               "app/models/importer/product_importer_orig.rb:225-230",
               "app/services/importer/product_importer_lib/transforms.rb:42-51"]),

    dict(id="crash_stopped_file", feeds=None, severity=("fatal",),
         match=r"^Line (?P<line>\d+):? (?P<detail>undefined method `[^']+' for nil:NilClass)(?: .*)?$",
         effect="file_skipped", fixer="supercat", line_trust="file_line",
         matters="eCat stopped reading the file on an error of its own at that line and kept what it had before.",
         row="attention",
         say="The {file} file was not loaded: eCat stopped at line {line} on an error of its own (\"{detail}\").",
         code=["app/models/file_reader.rb:59-95", "app/services/importer/active_record_importer.rb:83-93"]),

    # ---------------------------------------------------------------- customers (and their ship-to addresses)
    dict(id="customer_price_level_unknown", feeds=("Customers",), severity=("error",),
         match=PFX + r"Default price code '(?P<code>[^']*)' must be a valid price level code$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That customer (or ship-to address) is not on the iPads: reps can't find it or order for it.",
         row="attention",
         say=L_ + " was refused: its price level \"{code}\" isn't one of your price levels.",
         code=["app/models/importer/customer_importer.rb:95-106"]),
    dict(id="customer_code_taken", feeds=("Customers",), severity=("error",),
         match=PFX + r"error=Validation failed: Code has already been taken: Customer # = (?P<customer>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="The customer appears twice, apart: the first copy came in, and the address on this line is "
                 "missing from it.",
         row="confirm",
         say="Customer {customer} is in the customers file twice, on lines that aren't together; line {line} was "
             "refused, so the address on it is missing.",
         code=["app/models/customer.rb:66", "app/models/importer/customer_importer.rb:65-69, 110-141"]),
    dict(id="customer_shipto_invalid", feeds=("Customers",), severity=("error",),
         match=PFX + r"error=Validation failed: (?P<problems>(?:Address[123]|City|State|Post code|Country|Carrier|Ship "
                     r"instructions|Email|Phone|Ship to name|Showroom location code|Mapped code|Territory codes) .+): "
                     r"Customer # = (?P<customer>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That ship-to address isn't on the iPads; the customer is, if another address of theirs came in.",
         row="confirm",
         say="A ship-to address of customer {customer} (line {line} of the customers file) was refused: {problems}.",
         code=["app/models/shipping_location.rb:42-53, 128-132", "app/models/importer/shipping_location_importer.rb:49-85",
               "app/models/importer/customer_importer.rb:296-306"]),
    dict(id="customer_invalid", feeds=("Customers",), severity=("error",),
         match=PFX + r"error=Validation failed: (?P<problems>(?:Billing|Buyer|Code (?!has already)|Name|Default price code|"
                     r"Credit card auth|Shortname|Terms|Distribution source).+?): Customer # = (?P<customer>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That customer is not on the iPads: reps can't find it or order for it.",
         row="attention",
         say="Customer {customer} (line {line} of the customers file) was refused: {problems}.",
         code=["app/models/customer.rb:7-82", "app/models/importer/customer_importer.rb:110-141"]),
    dict(id="customer_no_code", feeds=("Customers",), severity=("error",),
         match=PFX + r"error=Missing BillToCode field$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That customer is not on the iPads: the line has no customer number.",
         row="attention",
         say=L_ + " was refused: it has no customer number.",
         code=["app/models/importer/customer_importer.rb:65-69, 135-141"]),
    dict(id="customer_line_error", feeds=("Customers",), severity=("error",),
         match=PFX + r"error=(?!Validation failed: )(?!Missing BillToCode field$)(?!Parse exception)(?!undefined method)"
                     r"(?P<detail>.+?)(?:: Customer # = (?P<customer>.+))?$",
         effect="line_refused", fixer="supercat", line_trust="file_line",
         matters="That customer (or ship-to address) is not on the iPads; eCat's message doesn't say what in the line "
                 "it disliked.",
         row="attention",
         say=L_ + "{customer?? (customer {customer})|} was refused: \"{detail}\".",
         code=["app/models/importer/customer_importer.rb:135-141", "app/models/importer/shipping_location_importer.rb:49-85"]),
    dict(id="customer_no_shipto", feeds=("Customers",), severity=("error",),
         match=HPFX + r"Customer (?P<customer>.+) does not have at least 1 shipping location - failed to import$",
         effect="line_refused", fixer="client", line_trust="none",
         matters="The customer is not on the iPads: every ship-to address of theirs was refused.",
         row="attention",
         say="Customer {customer} did not come in: every ship-to address of theirs in the customers file was refused.",
         code=["app/models/importer/customer_importer.rb:296-306"]),
    dict(id="customer_brand_unknown", feeds=("Customers",), severity=("warning",),
         match=HPFX + r"Customer (?P<customer>.+) has invalid trade name codes?: (?P<codes>.+)$",
         effect="loaded_with_change", fixer="client", line_trust="none",
         matters="The customer came in, but the brand codes they are limited to aren't brands in eCat, so the "
                 "limit doesn't work as meant.",
         row="confirm",
         say="Customer {customer} came in limited to brand codes eCat doesn't have: {codes}.",
         code=["app/models/importer/customer_importer.rb:316-328"]),
    dict(id="customer_code_long", feeds=("Customers",), severity=("warning",),
         match=HPFX + r"BillToCode (?P<customer>.+) is greater than 15 characters$",
         effect="info", fixer="nobody", line_trust="none",
         matters="The customer came in; the number is longer than some order systems take.",
         row="support_only",
         say="Customer number {customer} is longer than 15 characters; the customer came in.",
         code=["app/models/importer/customer_importer.rb:311-314, 363-372"]),
    dict(id="customer_code_long_more", feeds=("Customers",), severity=("warning",),
         match=HPFX + r"Too many BillToCode length warnings, the remaining (?P<count>-?\d+) warnings are not displayed$",
         effect="info", fixer="nobody", line_trust="none",
         matters="More customer numbers are longer than 15 characters; those customers came in.",
         row="support_only",
         say="{count} more customer numbers are longer than 15 characters; those customers came in.",
         code=["app/models/importer/customer_importer.rb:330-335"]),

    # ---------------------------------------------------------------- values that don't read (by family)
    dict(id="value_unreadable_refused", feeds=("Products", "Product Supplements", "Customers", "Contract Prices", "Users"),
         severity=("error",),
         match=PFX + r"error=Parse exception: field=(?P<field>[^,]+), value='(?P<value>.*)', error=(?P<reason>[^,]+)" + BIC + "$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in because one of its values isn't the kind eCat expects there.",
         row=REFUSED_ROW,
         say=L_ + "{item?? (item {item})|} was refused: its {field} \"{value}\" {reason}.",
         code=["app/models/importer.rb:38-79, 288-293", "app/models/importer/product_importer_orig.rb:258-265, 225",
               "app/models/importer/customer_importer.rb:86-93, 135-141"]),
    dict(id="value_unreadable_blanked", feeds=("Portal Orders", "Portal Invoices", "Sales Data", "Customer Favorites")
         + GENERIC_FEEDS, severity=("error",),
         match=PFX + r"error=Parse exception: field=(?P<field>[^,]+), value='(?P<value>.*)', error=(?P<reason>[^,]+)" + BIC + "$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The line came in with that one value left empty, because it isn't the kind eCat expects there.",
         row="support_only",
         say=L_ + "{item?? (item {item})|} came in with its {field} left empty: \"{value}\" {reason}.",
         code=["app/models/importer/generic_importer.rb:57-79", "app/models/importer/hierarchical_csv_copyable_csvs_creator.rb:33-60",
               "app/models/importer/sales_data_importer.rb:92-100"]),
    dict(id="value_unreadable_ari", feeds=None, severity=("error",),
         match=PPFX + r"error=Invalid value: field=(?P<field>[^,]+), value='(?P<value>.*)', error=(?P<reason>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in because one of its values isn't the kind eCat expects there.",
         row=REFUSED_ROW,
         say=L_ + "{row_item?? (item {row_item})|} was refused: its {field} \"{value}\" {reason}.",
         code=["app/services/importer/transformer.rb:241-246", "app/services/importer/field_parsers.rb:5-60",
               "app/services/importer/active_record_importer.rb:120-125"]),
    dict(id="model_invalid_ari", feeds=None, severity=("error",),
         match=PPFX + r"(?!error=)(?P<field>[A-Z][A-Za-z_ ]*?|[a-z_]+) (?P<problem>can't be blank|is too long \(maximum is "
                      r"\d+ characters?\)|is invalid|has already been taken|is not included in the list|is not a number)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line's record did not come in: one of its values is blank or not allowed.",
         row=REFUSED_ROW,
         say=L_ + "{row_item?? (item {row_item})|} was refused: its {field:lower} {problem}.",
         code=["app/services/importer/active_record_importer.rb:115-121, 142-146", "app/models/option.rb:30-48",
               "app/models/product.rb:73"]),
    dict(id="required_value_blank_kept", feeds=GENERIC_FEEDS, severity=("error",),
         match=PFX + r"(?!options is required)(?P<column>[a-z]\w*) is required$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="eCat logs the blank value as an error but still loads the line with it empty, unless the record "
                 "can't be saved without it (then a second message refuses it).",
         row="confirm",
         say=L_ + " has no {column}; eCat still loaded the line with it empty.",
         code=["app/models/importer.rb:305-316", "app/models/importer/generic_importer.rb:15-20, 75-91"]),
    dict(id="option_group_no_options", feeds=("Option Groups",), severity=("error",),
         match=PFX + r"options is required$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="That option group came in with no choices in it, so items that use it offer nothing to pick on the "
                 "iPad.",
         row="confirm",
         say="Line {line} of the option groups file names no options, so that group came in with no choices.",
         code=["app/models/importer.rb:305-316", "app/models/importer/generic_importer.rb:75-91",
               "app/models/importer/option_group_importer.rb:27-50", "app/models/option_group.rb:17-28"]),

    # ---------------------------------------------------------------- inventory
    dict(id="inventory_item_not_in_catalog", feeds=("Inventory",), severity=("warning",),
         match=PFX + r"Product not found, record ignored\., BaseItemCode=(?P<item>.*)$",
         effect="info", fixer="nobody", line_trust="file_line",
         matters="The stock line is for an item that is no longer in your catalog or never was; reps see nothing "
                 "different.",
         row="support_only",
         say="Line {line} of the inventory file is for item {item}, which isn't in your catalog.",
         code=["app/services/importer/inventory_importer.rb:113-118", "app/services/importer/active_record_importer.rb:115-121"]),
    dict(id="inventory_duplicate_line", feeds=("Inventory",), severity=("warning",),
         match=PFX + r"Duplicate Line: This may break inventory display\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The same item and warehouse are listed twice; both came in, so a rep can see that item's stock "
                 "twice or the wrong number.",
         row="confirm",
         say="Line {line} of the inventory file repeats an item and warehouse already listed; both came in.",
         code=["app/services/importer/inventory_importer.rb:48-53, 127-131"]),
    dict(id="inventory_warehouse_unknown", feeds=("Inventory",), severity=("error",),
         match=PFX + r"Invalid distribution center code(?:, DistributionCenter=(?P<code>.*))?$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That stock line did not come in, so reps see no stock for that item in that warehouse.",
         row="attention",
         say="Line {line} of the inventory file was refused: warehouse \"{code??{code}|}\" isn't one set up in eCat.",
         code=["app/services/importer/inventory_importer.rb:67-81"]),
    dict(id="inventory_option_unknown", feeds=("Inventory",), severity=("error",),
         match=PFX + r"Invalid option code: '(?P<code>[^']*)'$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That stock line did not come in, so reps see no stock for that item in that option.",
         row="attention",
         say="Line {line} of the inventory file was refused: option \"{code}\" isn't in your options file.",
         code=["app/services/importer/inventory_importer.rb:120-125"]),
    dict(id="inventory_arrival_date_unread", feeds=("Inventory",), severity=("warning",),
         match=PFX + r"Invalid next scheduled receipt date$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The stock came in without its next arrival date, so reps see no date for it.",
         row="confirm",
         say="Line {line} of the inventory file came in without its next arrival date: the date isn't one eCat can "
             "read.",
         code=["app/services/importer/inventory_importer.rb:83-90"]),

    # ---------------------------------------------------------------- product stories
    dict(id="story_item_not_in_catalog", feeds=("Product Stories",), severity=("warning",),
         match=PFX + r"Product not found, record ignored, BaseItemCode=(?P<item>.*)$",
         effect="line_refused", fixer="nobody", line_trust="file_line",
         matters="The story is for an item that isn't in your catalog, so there is nothing to show it on.",
         row="support_only",
         say="Line {line} of the product stories file is for item {item}, which isn't in your catalog.",
         code=["app/models/importer.rb:353-362"]),
    dict(id="story_line_error", feeds=("Product Stories",), severity=("error",),
         match=PFX + r"error=(?P<detail>.+)$",
         effect="line_refused", fixer="supercat", line_trust="file_line",
         matters="That item's story did not change; eCat hit an error on the line.",
         row="confirm",
         say="Line {line} of the product stories file was refused: \"{detail}\".",
         code=["app/models/importer.rb:353-375"]),

    # ---------------------------------------------------------------- products
    dict(id="product_code_unknown", feeds=PRODUCTS, severity=("error",),
         match=PPFX + ORIG_ITEM + r"Invalid (?P<kind>category|collection|trade name|categorycodes|collectioncodes|"
                                  r"tradenamecode|suite group|suitegroup)(?: code)?: '(?P<code>[^']*)'\.?$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: it names a category, collection, brand or suite group "
                 "eCat doesn't have, so a new item is missing and a changed one keeps its old details.",
         row="attention",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was refused: its {kind} code \"{code}\" isn't "
             "one in your categories file{line?? (line {line} of the products file)|}.",
         code=["app/models/importer/product_importer_orig.rb:797-838", "app/models/importer.rb:386-388",
               "app/services/importer/product_importer_lib/validators.rb:84-126, 229-247",
               "app/services/importer/active_record_importer.rb:115-121"]),
    dict(id="product_discount_level_unknown", feeds=PRODUCTS, severity=("error",),
         match=PPFX + r"(?:BaseItemCode: (?P<item>\S+) )?Invalid DiscountPriceLevelCode (?P<code>.*)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: its discount price level isn't one of your price levels.",
         row="attention",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was refused: discount price level \"{code}\" "
             "isn't one of your price levels.",
         code=["app/models/importer/product_importer_orig.rb:880-886",
               "app/services/importer/product_importer_lib/validators.rb:128-133"]),
    dict(id="product_brand_missing_autocreate", feeds=PRODUCTS, severity=("error",),
         match=PPFX + r"Missing (?P<column>TradeNameCode|tradenamecode)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: it has no brand, which eCat needs to file it under a "
                 "collection.",
         row="attention",
         say="Item {row_item??{row_item}|without a number}{line?? (line {line} of the products file)|} was refused: it has no {column}.",
         code=["app/services/importer/product_importer_lib/transforms.rb:42-51"]),
    dict(id="product_no_category", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + ORIG_ITEM + r"(?:Category code|CategoryCodes|categorycodes) is missing\. This may lead to unexpected results\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in under no category, so reps browsing by category won't find it.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with no category, so reps browsing by "
             "category won't find it.",
         code=["app/models/importer/product_importer_orig.rb:800-803", "app/services/importer/product_importer_lib/validators.rb:84-89"]),
    dict(id="product_no_collection", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + ORIG_ITEM + r"Collection code is missing\. This may lead to unexpected results\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in under no collection, so reps browsing by collection won't find it.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with no collection, so reps browsing "
             "by collection won't find it.",
         code=["app/models/importer/product_importer_orig.rb:805-809", "app/services/importer/product_importer_lib/validators.rb:116-119"]),
    dict(id="product_no_brand", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + ORIG_ITEM + r"(?:Tradename code|TradeNameCode|tradenamecode) is missing\. This may lead to unexpected results\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in with no brand, so reps browsing by brand won't find it.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with no brand, so reps browsing by "
             "brand won't find it.",
         code=["app/models/importer/product_importer_orig.rb:810-814", "app/services/importer/product_importer_lib/validators.rb:241-244"]),
    dict(id="products_put_in_other", feeds=PRODUCTS, severity=("information",),
         match=HPFX + r"The following items were missing category codes and as+igned to 'Other' category: (?P<items>.+?)"
                     r"(?: and (?P<more>\d+) more products)?$",
         effect="loaded_with_change", fixer="client", line_trust="none",
         matters="Those products came in under the category Other, because the file gives them none.",
         row="confirm",
         say="These items came in under the category Other because the products file gives them no category: "
             "{items}{more?? and {more} more|}.",
         code=["app/models/importer/product_importer_orig.rb:127-133", "app/services/importer/product_importer_lib/helpers.rb:92-97"]),
    dict(id="product_listed_twice", feeds=PRODUCTS, severity=("warning",),
         match=PPFX_NC + r"(?:BaseItemCode|baseitemcode|\w+) (?P<item>.+) listed more than once\. Only last record updated\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The item is in the products file more than once; only its last line counts, so anything "
                 "different on its earlier lines is lost.",
         row="confirm",
         say="Item {item} is in the products file more than once (again on line {line}); only its last line was used.",
         code=["app/models/importer/product_importer_orig.rb:448-458", "app/services/importer/product_importer_lib/validators.rb:135-140"]),
    dict(id="product_related_not_in_catalog", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"Related item: '(?P<related>[^']*)' not found" + BIC + "$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The product came in without that one related item, which isn't in your catalog.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in without its related item {related}, "
             "which isn't in your catalog.",
         code=["app/models/importer/product_importer_orig.rb:460-476", "app/services/importer/product_importer_lib/transforms.rb:15-29",
               "app/services/importer/product_importer_lib/validators.rb:170-192"]),
    dict(id="picture_name_blank", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?i:imagefilename):?  ?is not valid and will not be imported$",
         effect="info", fixer="client", line_trust="file_line",
         matters="The picture list on that line has an empty name (an extra comma); any other picture named there "
                 "still counts, and with none the product has no picture named for it.",
         row="support_only",
         say="Line {line} of the products file{row_item?? (item {row_item})|} has an empty picture name, an extra comma "
             "in its picture list.",
         code=["app/models/importer/product_importer_orig.rb:488-500", "app/services/importer/product_importer_lib/transforms.rb:90-99"]),
    dict(id="picture_name_refused", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?i:imagefilename):? (?!is not valid)(?P<image>\S.*?) is not valid and will not be imported$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="That picture won't show for the product: eCat refuses picture names with a slash or brackets in "
                 "them.",
         row="confirm",
         say="Picture \"{image}\" (line {line} of the products file{row_item??, item {row_item}|}) was not used: eCat "
             "refuses picture names with a slash or brackets.",
         code=["app/models/product.rb:73", "app/models/importer/product_importer_orig.rb:488-500",
               "app/services/importer/product_importer_lib/transforms.rb:90-99"]),
    dict(id="picture_limit", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?P<max>\d+) image limit exceeded(?:, image\(s\) \((?P<images>.*)\) not imported\.|\. \w+ \[(?P<images2>.*)\] "
                      r"not imported\.)" + BIC + "$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="Reps see the product's first pictures, as many as eCat takes; the rest named on its line are not shown.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} names more than {max} pictures; these were "
             "left off: {images??{images}|{images2}}.",
         code=["app/models/importer.rb:82-88", "app/models/importer/product_importer_orig.rb:502-507",
               "app/services/importer/product_importer_lib/transforms.rb:111-118"]),
    dict(id="product_text_cut", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?:field )?(?P<field>\w+) truncated to (?P<max>\d+) characters\.?" + BIC + "$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in with that text cut short, so reps see only the start of it.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with its {field} cut to {max} "
             "characters.",
         code=["app/models/importer/product_importer_orig.rb:432-445", "app/services/importer/product_importer_lib/transforms.rb:159-164"]),
    dict(id="product_no_item_number", feeds=PRODUCTS, severity=("warning",),
         match=PFX + r"Missing item number, record ignored$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line has no item number, so nothing on it came in; often a blank or leftover line.",
         row="support_only",
         say="Line {line} of the products file has no item number, so nothing on it came in.",
         code=["app/models/importer/product_importer_orig.rb:448-451, 189"]),
    dict(id="product_custom_field_absent", feeds=PRODUCTS, severity=("warning",),
         match=HPFX + r"Custom field '(?P<column>[^']*)' is missing\.$",
         effect="info", fixer="nobody", line_trust="header",
         matters="The products file has no column for that custom field, so it stayed as it was on every product.",
         row="support_only",
         say="The products file has no \"{column}\" column, so that field stayed as it was.",
         code=["app/models/importer/product_importer_orig.rb:389-394", "app/services/importer/product_importer_lib/validators.rb:41-47"]),
    dict(id="product_option_type_unknown", feeds=PRODUCTS, severity=("warning",),
         match=HPFX + r"Option type (?P<column>.+) is undefined$",
         effect="value_dropped", fixer="client", line_trust="header",
         matters="eCat has no option type by that name, so that option column was not used on any product.",
         row="confirm",
         say="The products file has option column \"{column}\", which isn't an option type in eCat, so it was not used.",
         code=["app/services/importer/product_importer_lib/validators.rb:50-66"]),
    dict(id="product_option_group_unknown", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"Option group code is undefined, code=(?P<code>.*)$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in naming an option group eCat doesn't have, so reps see no choices for it.",
         row="confirm",
         say="Item {row_item??{row_item}|without a number}{line?? (line {line} of the products file)|} came in naming option group \"{code}\", which isn't in your "
             "option groups file.",
         code=["app/models/importer/product_importer_orig.rb:710-728", "app/services/importer/product_importer_lib/builders.rb:120-134"]),
    dict(id="product_option_flag_unread", feeds=PRODUCTS, severity=("error",),
         match=PFX + r"field=(?P<field>\w+), error=(?P<reason>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: one of its option columns can't be read.",
         row="attention",
         say="Line {line} of the products file was refused: its {field} column {reason}.",
         code=["app/models/importer/product_importer_orig.rb:725-728, 225"]),
    dict(id="product_scan_code_taken", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + ORIG_ITEM + r"The following scan group codes are already used as (?P<what>an item number|a UPC code): "
                                  r"(?P<codes>.+?)\.?$",
         effect="info", fixer="client", line_trust="file_line",
         matters="The product came in, and another item has the same code, so a rep scanning that code on the iPad can get the other item.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with scan codes already used as "
             "{what}: {codes}.",
         code=["app/models/importer/product_importer_orig.rb:609-638", "app/services/importer/product_importer_lib/validators.rb:142-168"]),
    dict(id="product_no_upc", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"Missing (?:UPC value: BaseItemCode=(?P<item>.+)|(?:upcvalue|UPCValue|UpcValue|\w+)\.)$",
         effect="info", fixer="nobody", line_trust="file_line",
         matters="The product came in with no barcode number; scanning won't find it.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with no barcode (UPC) number.",
         code=["app/models/importer/product_importer_orig.rb:565-569", "app/services/importer/product_importer_lib/validators.rb:249-255"]),
    dict(id="product_upc_length", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"Invalid (?:UPC value|\w+) length (?P<length>\d+)\. We only support values of length 11 or 12[.:]"
                      r"(?: BaseItemCode=(?P<item>.+))?$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The product came in without its barcode number, so scanning won't find it.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in without its barcode: it is {length} "
             "digits, and eCat takes 11 or 12.",
         code=["app/models/importer/product_importer_orig.rb:590-595", "app/services/importer/product_importer_lib/validators.rb:257-278"]),
    dict(id="product_upc_check_digit", feeds=PRODUCTS, severity=("error",),
         match=PPFX + r"Invalid (?:UPC|\w+) check digit(?:\. Expected (?P<expected>\d), found (?P<found>\d): BaseItemCode=(?P<item>.+)|: "
                      r"(?P<found2>\d) \(expected (?P<expected2>\d)\)\.)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: its barcode number's last digit is wrong.",
         row="attention",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was refused: its barcode's last digit is "
             "{found??{found}|{found2}}, and should be {expected??{expected}|{expected2}}.",
         code=["app/models/importer/product_importer_orig.rb:586-590, 225",
               "app/services/importer/product_importer_lib/validators.rb:262-270"]),
    dict(id="product_upc_twice", feeds=PRODUCTS, severity=("error",),
         match=PFX + r"UPC value matches product on line (?P<other_line>\d+): BaseItemCode=(?P<item>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: another product in the file has the same barcode number.",
         row="attention",
         say="Item {item} (line {line}) was refused: its barcode is the same as the product's on line {other_line}.",
         code=["app/models/importer/product_importer_orig.rb:596-601, 225"]),
    dict(id="product_upc_other", feeds=PRODUCTS, severity=("warning",),
         match=PFX + r"(?P<detail>Invalid upc type)$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The product came in without its barcode number.",
         row="confirm",
         say="Line {line} of the products file came in without its barcode ({detail}).",
         code=["app/models/importer/product_importer_orig.rb:574-580, 603-607"]),
    dict(id="product_quantity_set_to_one", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?:BaseItemCode: '(?P<item>[^']*)': )?(?P<field>\w+) must be greater than zero\. Value changed to 1\.$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The product came in with that quantity set to 1, because the file's value was zero or less.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with its {field} set to 1 (the file "
             "has zero or less).",
         code=["app/models/importer/product_importer_orig.rb:842-875", "app/services/importer/product_importer_lib/callbacks.rb:77-97"]),
    dict(id="product_break_quantity_blank", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"Quantity is missing(?: for item (?P<item>.*) column (?P<column>\w+)\.)? ?It is assumed to be 0\. To "
                      r"remove this warning, please specify a value$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="A quantity-break column on that line is blank and was taken as 0.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with a blank quantity break"
             "{column?? ({column})|} taken as 0.",
         code=["app/models/importer/product_importer_orig.rb:247-256", "app/services/importer/product_importer_lib/builders.rb:29-34"]),
    dict(id="product_start_date_conflict", feeds=PRODUCTS, severity=("warning",),
         match=PPFX + r"(?P<detail>(?:StartsAt|startsat)\w* (?:and \w+ are populated|populated without \w+))[.,]?"
                      r"(?: BaseItemCode=(?P<item>.+))?$",
         effect="info", fixer="client", line_trust="file_line",
         matters="The product came in; its future price date sits beside a price that doesn't go with it.",
         row="support_only",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} came in with a future price date that doesn't "
             "fit its prices ({detail}).",
         code=["app/models/importer/product_importer_orig.rb:888-924", "app/services/importer/product_importer_lib/validators.rb:195-227"]),
    dict(id="product_both_columns", feeds=PRODUCTS, severity=("warning",),
         match=PPFX_NC + r"(?P<column>CategoryCode|CollectionCode|categorycode|collectioncode) field ignored since \w+ field provided$",
         effect="info", fixer="client", line_trust="file_line",
         matters="The file has both the single and the list column; eCat used the list.",
         row="support_only",
         say="Line {line} of the products file has both {column} and its list column; eCat used the list.",
         code=["app/models/importer/product_importer_orig.rb:529-551", "app/services/importer/product_importer_lib/validators.rb:68-74, 98-104"]),
    dict(id="product_old_column", feeds=PRODUCTS, severity=("warning",),
         match=HPFX + r"(?P<column>CategoryCode|CollectionCode) has been deprecated, please use \w+$",
         effect="info", fixer="client", line_trust="header",
         matters="The file uses an older column name eCat still reads.",
         row="support_only",
         say="The products file uses the older {column} column; eCat still reads it.",
         code=["app/models/importer.rb:330-337"]),
    dict(id="product_invalid", feeds=PRODUCTS, severity=("error",),
         match=PPFX + r"error=(?!Parse exception)(?!undefined method)(?P<problem>(?:Invalid ProductType: .+|[A-Z][a-z]+(?: [a-z]+)* "
                      r"(?:is too long \(maximum is \d+ characters\)|can't be blank|is invalid|has already been taken|"
                      r"is not included in the list|is not a number)))(?: ?, BaseItemCode=(?P<item>.*))?$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That product did not come in or change: one of its values breaks eCat's rules for products.",
         row="attention",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was refused: {problem}.",
         code=["app/models/importer/product_importer_orig.rb:843-853, 225"]),
    dict(id="product_line_error", feeds=PRODUCTS, severity=("error",),
         match=PPFX + r"error=(?!Parse exception)(?!undefined method)(?!Invalid ProductType)(?![A-Z][a-z]+(?: [a-z]+)* "
                      r"(?:is too long \(maximum|can't be blank|is invalid|has already been taken|is not included in the list|"
                      r"is not a number))(?P<detail>.+?)(?: ?, BaseItemCode=(?P<item>.*))?$",
         effect="line_refused", fixer="supercat", line_trust="file_line",
         matters="That product did not come in or change; eCat's message doesn't say which value it disliked.",
         row="attention",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was refused: \"{detail}\".",
         code=["app/models/importer/product_importer_orig.rb:225-230, 774-781"]),
    dict(id="supplement_has_prices", feeds=("Product Supplements",), severity=("error",),
         match=PPFX + r"Price fields are invalid in supplemental import files" + BIC + "$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That supplement line did not change the product: a supplement file can't carry prices.",
         row="confirm",
         say="Item {item??{item}|{row_item??{row_item}|without a number}}{line?? (line {line} of the products file)|} was not updated: the product supplements file "
             "can't carry prices.",
         code=["app/models/importer/product_importer_orig.rb:181-188", "app/services/importer/product_supplement_importer.rb:37-41"]),
    dict(id="supplement_item_not_in_catalog", feeds=("Product Supplements",), severity=("error",),
         match=PPFX_NC + r"(?:Item|BaseItemCode|baseitemcode) (?P<item>.+) not found$",
         effect="line_refused", fixer="nobody", line_trust="file_line",
         matters="The supplement line is for an item that isn't in your catalog, so there is nothing to update.",
         row="support_only",
         say="Line {line} of the product supplements file is for item {item}, which isn't in your catalog.",
         code=["app/models/importer/product_importer_orig.rb:193-199", "app/services/importer/product_supplement_importer.rb:17-23"]),

    # ---------------------------------------------------------------- products in several files (multi-file drop)
    dict(id="part_file_item_not_in_main", feeds=("Products",), severity=("error",),
         match=r"^ ?Item not found: (?P<item>.+?)(?: -)? File: (?P<part_file>\S+) Line no: (?P<part_line>\d+)$",
         effect="line_refused", fixer="client", line_trust="part_file_line",
         matters="That line adds details to an item that isn't in the main products file, so it was skipped.",
         row="support_only",
         say="Line {part_line} of {part_file} adds details to item {item}, which isn't in the main products file, so "
             "it was skipped.",
         code=["app/models/join_csv.rb:81-99, 130-142", "app/models/importer/org_importer.rb:1395-1410"]),
    dict(id="part_file_fields_count", feeds=("Products",), severity=("error",),
         match=r"^ ?wrong no of fields: header fields=(?P<columns>\d+), line fields=(?P<values>\d+) File: (?P<part_file>\S+) "
               r"Line no: (?P<part_line>\d+)$",
         effect="line_refused", fixer="client", line_trust="part_file_line",
         matters="That line of a products part file was skipped: it has a different number of values than columns.",
         row="attention",
         say="Line {part_line} of {part_file} was skipped: it has {values} values for {columns} columns.",
         code=["app/models/join_csv.rb:81-86, 130-142"]),
    dict(id="part_file_column_twice", feeds=("Products",), severity=("warning",),
         match=r"^ ?Duplicate columns? defined: (?P<columns>.+?) File: (?P<part_file>\S+) Line no: (?P<part_line>\d+)$",
         effect="loaded_with_change", fixer="client", line_trust="part_file_line",
         matters="Two part files carry the same column; the later file's values are the ones used.",
         row="support_only",
         say="{part_file} repeats column {columns} from an earlier part file (line {part_line}); its values are the "
             "ones used.",
         code=["app/models/join_csv.rb:112-118, 93-96"]),
    dict(id="part_files_failed", feeds=("Products",), severity=("fatal",),
         match=r"^ ?(?:Fatal error: )?(?P<detail>.+?)(?: File: (?P<part_file>\S+))? Line no: (?P<part_line>\d+)$|"
               r"^ ?Fatal error: (?P<detail2>.+)$",
         effect="file_skipped", fixer="supercat", line_trust="part_file_line",
         matters="The products part files could not be joined, so no products file was loaded this time.",
         row="attention",
         say="The products part files were not joined{part_file?? ({part_file}, line {part_line})|"
             "{part_line?? (line {part_line})|}}: \"{detail??{detail}|{detail2}}\".",
         code=["app/models/join_csv.rb:66-68, 125-127", "app/models/importer/org_importer.rb:1395-1410"]),

    # ---------------------------------------------------------------- sales history
    dict(id="sale_item_not_in_catalog", feeds=("Sales Data", "Customer Favorites"), severity=("error",),
         match=PFX + r"Base item code (?P<item>.+) does not match an active product$",
         effect="line_refused", fixer="nobody", line_trust="file_line",
         matters="The sale is for an item that is no longer in your catalog or never was, so it isn't in the sales "
                 "history reps see.",
         row="support_only",
         say="Line {line} of the sales history file is a sale of item {item}, which isn't in your catalog.",
         code=["app/models/importer/sales_data_importer.rb:193-205"]),
    dict(id="sale_customer_unknown", feeds=("Sales Data", "Customer Favorites"), severity=("error",),
         match=PFX + r"BillToCode \((?P<customer>.*)\) is invalid\.$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="The sale is for a customer number that isn't in your customers file, so it isn't in the sales "
                 "history reps see.",
         row="support_only",
         say="Line {line} of the sales history file is a sale to customer {customer}, who isn't in your customers file.",
         code=["app/models/importer/sales_data_importer.rb:207-225"]),
    dict(id="sale_more_refused", feeds=("Sales Data", "Customer Favorites"), severity=("warning",),
         match=HPFX + r"(?P<count>-?\d+) more rows with invalid products$",
         effect="line_refused", fixer="nobody", line_trust="none",
         matters="eCat lists the first 50 refused sales and only counts the rest; it prints the count with a minus "
                 "sign.",
         row="support_only",
         say="{count} more sales lines were refused for an item not in your catalog or a customer not in your "
             "customers file; eCat doesn't list them.",
         code=["app/models/importer/sales_data_importer.rb:10, 125-128, 196-199, 215-221"]),
    dict(id="sale_no_quantity", feeds=("Sales Data", "Customer Favorites"), severity=("error",),
         match=PFX + r"Either quantity invoiced or quantity on order is required$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="The sale has neither an invoiced nor an ordered quantity, so it isn't in the sales history.",
         row="support_only",
         say="Line {line} of the sales history file was refused: it has no quantity invoiced or on order.",
         code=["app/models/importer/sales_data_importer.rb:185-191"]),
    dict(id="sale_params_unknown", feeds=("Sales Data", "Customer Favorites"), severity=("warning",),
         match=HPFX + r"Invalid :params (?P<key>.*)$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The file's settings line has a setting eCat doesn't know; it was ignored.",
         row="support_only",
         say="The sales history file's settings line has \"{key}\", which eCat doesn't know; it was ignored.",
         code=["app/models/importer/sales_data_importer.rb:155-169"]),
    dict(id="sale_settings_not_saved", feeds=("Sales Data", "Customer Favorites"), severity=("error",),
         match=r"^(?!Line \d)(?!Base item code)(?!BillToCode)(?!Either quantity)(?!-?\d+ more rows)(?!Invalid :params)"
               r"(?!error=)(?!Error running cleancsv)(?!\w+ is required$)(?P<detail>.+)$",
         effect="info", fixer="supercat", line_trust="none",
         matters="The sales history loaded, but the description on its settings line was not saved.",
         row="support_only",
         say="The sales history loaded, but its settings line was not saved: \"{detail}\".",
         code=["app/models/importer/sales_data_importer.rb:110-119"]),

    # ---------------------------------------------------------------- options, option groups, matrix, risers, kits
    dict(id="option_custom_field_absent", feeds=("Options",), severity=("warning",),
         match=HPFX + r"Option custom field '(?P<column>[^']*)' is defined but missing in the options file\.?$",
         effect="info", fixer="nobody", line_trust="header",
         matters="The options file has no column for that option field, so it stayed blank.",
         row="support_only",
         say="The options file has no \"{column}\" column, so that field is blank on every option.",
         code=["app/services/importer/option_importer.rb:53-72", "app/services/importer/line_data_validator.rb:59-75"]),
    dict(id="option_group_codes_unknown", feeds=("Option Groups",), severity=("warning",),
         match=PFX + r"Invalid option codes: (?P<codes>.+)$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="The option group came in without those choices, which aren't in your options file, so reps can't "
                 "pick them.",
         row="confirm",
         say="The option group on line {line} came in without these options, which aren't in your options file: "
             "{codes}.",
         code=["app/models/importer/option_group_importer.rb:39-50, 72-78, 100-109"]),
    dict(id="option_group_twice", feeds=("Option Groups",), severity=("error",),
         match=PFX + r"Duplicate OptionGroup code \((?P<code>.*)\) is not allowed$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="The option group is in the file twice; the first came in and this line was refused.",
         row="confirm",
         say="Option group {code} is in the option groups file twice; line {line} was refused and the first one kept.",
         code=["app/models/importer/option_group_importer.rb:52-59", "app/models/importer/generic_importer.rb:81-85"]),
    dict(id="generic_line_error", feeds=GENERIC_FEEDS + ("Matrix Options", "Riser Prices", "Sales Quotas",
                                                         "Customer Payment Information", "Users", "Options", "Inventory",
                                                         "Contract Prices", "Taxonomies"),
         severity=("error",),
         match=PFX + r"error=(?!Parse exception)(?!Invalid value: )(?!undefined method)(?P<detail>.+)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line did not come in: eCat could not save it.",
         row=REFUSED_ROW,
         say=L_ + " was refused: \"{detail}\".",
         code=["app/models/importer/generic_importer.rb:81-91", "app/services/importer/active_record_importer.rb:120-125",
               "app/models/importer/user_importer.rb:95"]),
    dict(id="matrix_combination_missing", feeds=("Matrix Options",), severity=("warning",),
         match=HPFX + r"Missing matrix option record for item (?P<item>.+?) for option sets: (?P<groups>.+)$",
         effect="info", fixer="client", line_trust="none",
         matters="The matrix has no price line for some choices of the item, so those choices show no matrix price.",
         row="confirm",
         say="Item {item} has no matrix line for option sets {groups}.",
         code=["app/models/importer/matrix_options_importer.rb:143-170"]),
    dict(id="matrix_combination_missing_more", feeds=("Matrix Options",), severity=("warning",),
         match=HPFX + r"Too many missing matrix option record warnings, the remaining (?P<count>-?\d+) warnings are not displayed$",
         effect="info", fixer="client", line_trust="none",
         matters="More matrix lines are missing than eCat lists.",
         row="support_only",
         say="{count} more missing matrix lines that eCat doesn't list.",
         code=["app/models/importer/matrix_options_importer.rb:160-169"]),
    dict(id="matrix_group_unknown", feeds=("Matrix Options",), severity=("warning",),
         match=PFX + r"Option group (?P<code>.+) is undefined$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The matrix line came in naming an option group eCat doesn't have, so it never prices a choice.",
         row="confirm",
         say="Line {line} of the matrix options file names option group \"{code}\", which isn't in your option groups "
             "file.",
         code=["app/models/importer/matrix_options_importer.rb:173-180"]),
    dict(id="matrix_product_not_matrixed", feeds=("Matrix Options",), severity=("warning",),
         match=PFX + r"Product (?P<item>.+): does not contain (?P<what>any OptionSet marked as matrixed for option group|"
                     r"option group) (?P<code>.+)$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The matrix line came in, but the item doesn't use that option group as a matrix, so it never "
                 "prices a choice.",
         row="confirm",
         say="Line {line} of the matrix options file prices item {item} by option group {code}, but the item "
             "{what?does not use it as a matrix|does not use it}.",
         wording_only=("what",),
         code=["app/models/importer/matrix_options_importer.rb:183-206"]),
    dict(id="riser_item_unknown", feeds=("Riser Prices",), severity=("error",),
         match=PFX + r"Item number (?P<item>.+) is invalid, line skipped$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That riser price did not come in: the item isn't in your catalog.",
         row="support_only",
         say="Line {line} of the riser prices file is for item {item}, which isn't in your catalog.",
         code=["app/models/importer/riser_prices_importer.rb:124-131"]),
    dict(id="riser_group_unknown", feeds=("Riser Prices",), severity=("error",),
         match=PFX + r"Option group (?P<code>.+) is invalid, line skipped$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That riser price did not come in: it names an option group eCat doesn't have.",
         row="confirm",
         say="Line {line} of the riser prices file was refused: option group \"{code}\" isn't in your option groups file.",
         code=["app/models/importer/riser_prices_importer.rb:133-140"]),

    # ---------------------------------------------------------------- categories (taxonomies)
    dict(id="taxonomy_type_unknown", feeds=("Taxonomies",), severity=("error",),
         match=PFX + r"Type: (?P<type>.*) is invalid$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That line did not come in: its type isn't brand, collection, group or category.",
         row="confirm",
         say="Line {line} of the categories file was refused: type \"{type}\" isn't brand, collection, group or "
             "category.",
         code=["app/models/importer/taxonomy_importer/validator.rb:29-35"]),
    dict(id="taxonomy_parent_not_used", feeds=("Taxonomies",), severity=("information",),
         match=PFX + r"Parent code: (?P<code>.*) will not be populated for Type: (?P<type>.*)$",
         effect="info", fixer="nobody", line_trust="file_line",
         matters="A brand or group doesn't take a parent; the line came in without one.",
         row="support_only",
         say="Line {line} of the categories file gives the {type} a parent ({code}), which it doesn't take; it came in "
             "without one.",
         code=["app/models/importer/taxonomy_importer/validator.rb:38-44"]),
    dict(id="taxonomy_code_twice", feeds=("Taxonomies",), severity=("error",),
         match=PFX + r"Code: (?P<code>.*) for Type: (?P<type>.*) has already been used in an earlier line$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That code is in the file twice; the first line came in and this one was refused.",
         row="confirm",
         say="{type} {code} is in the categories file twice; line {line} was refused and the earlier one kept.",
         code=["app/models/importer/taxonomy_importer/validator.rb:46-52"]),
    dict(id="taxonomy_parent_unknown", feeds=("Taxonomies",), severity=("error",),
         match=PFX + r"We could not find a Parent with Code: (?P<code>.*) of expected Type: (?P<type>.*)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That collection or category did not come in: its parent isn't in the file.",
         row="confirm",
         say="Line {line} of the categories file was refused: its parent {type} \"{code}\" isn't in the file.",
         code=["app/models/importer/taxonomy_importer/transactional_importer.rb:64-74"]),

    # ---------------------------------------------------------------- contract prices
    dict(id="contract_value_blank", feeds=("Contract Prices",), severity=("error",),
         match=PPFX_NC + r"(?P<column>\w+) is required" + BIC + "$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That contract price did not come in: a value it needs is blank.",
         row="attention",
         say=L_ + " was refused: it has no {column}{item?? (item {item})|}.",
         code=["app/services/importer/contract_price_importer.rb:70-91", "app/models/importer.rb:305-316"]),
    dict(id="contract_customer_unknown", feeds=("Contract Prices",), severity=("warning",),
         match=PPFX_NC + r"Invalid (?:BillToCode|billtocode|\w+) code: '(?P<customer>[^']*)'$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The contract price came in for a customer who isn't in your customers file, so no rep "
                 "sees it.",
         row="support_only",
         say="Line {line} of the contract prices file is for customer {customer}, who isn't in your customers file; "
             "it came in anyway.",
         code=["app/services/importer/contract_price_importer.rb:76-85, 93-98"]),
    dict(id="contract_break_blank", feeds=("Contract Prices",), severity=("warning",),
         match=PPFX_NC + r"Missing (?P<what>quantity|price) for quantity breaks tier (?P<tier>.+)$",
         effect="value_dropped", fixer="client", line_trust="file_line",
         matters="That quantity break was left off the contract price because a value is blank.",
         row="support_only",
         say="Line {line} of the contract prices file came in without quantity break {tier}: its {what} is blank.",
         code=["app/services/importer/contract_price_importer.rb:47-66"]),

    # ---------------------------------------------------------------- Sales Portal orders, invoices, tracking
    dict(id="portal_not_sorted", feeds=PORTAL, severity=("fatal",),
         match=PFX + r"Your (?P<csv>\S+) file must be sorted by the (?P<column>\w+) column\. For example, in the current "
                     r"file you have records for (?:order|invoice) (?P<number>.+) that are not sorted together\.$",
         effect="file_skipped", fixer="client", line_trust="file_line",
         matters="Nothing in the file was loaded: the lines of one order or invoice aren't together, so the Sales "
                 "Portal keeps what it had.",
         row="attention",
         say="The {file} file was not loaded: the lines of {number} are not together (it must be sorted by {column}; "
             "line {line}, {csv}).",
         code=["app/models/importer/portal_order_importer.rb:192-206", "app/models/importer/portal_invoice_importer.rb:213-227"]),
    dict(id="portal_value_blank", feeds=PORTAL, severity=("error",),
         match=PFX + r"Value for column (?P<column>\w+) is missing and is required$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That order or invoice is not in the Sales Portal: a value it needs is blank. Its item lines still "
                 "came in.",
         row="confirm",
         say=L_ + " was refused: it has no {column}.",
         code=["app/services/importer/line_data_validator.rb:8, 77-91", "app/models/importer/hierarchical_csv_copyable_csvs_creator.rb:43-60"]),
    dict(id="portal_column_needed", feeds=PORTAL, severity=("warning",),
         match=HPFX + r"Column (?P<column>\w+) is required for the sales portal to work$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="A column it needs is missing, so the Sales Portal shows nothing for it.",
         row="support_only",
         say="The {file} file has no {column} column, so the Sales Portal has nothing for it.",
         code=["app/services/importer/line_data_validator.rb:9, 59-75", "app/models/importer/portal_order_importer.rb:152-168",
               "app/models/importer/portal_invoice_importer.rb:135-147"]),
    dict(id="portal_column_optional", feeds=PORTAL, severity=("information",),
         match=HPFX + r"Column (?P<column>\w+) is not required, but enables more function in the sales portal$",
         effect="info", fixer="nobody", line_trust="file_line",
         matters="An optional column the Sales Portal can use is not in the file.",
         row="support_only",
         say="The {file} file has no {column} column; the Sales Portal can use it but doesn't need it.",
         code=["app/services/importer/line_data_validator.rb:10, 59-75", "app/models/importer/portal_order_importer.rb:163-167"]),
    dict(id="invoice_carrier", feeds=("Portal Invoices",), severity=("warning",),
         match=PFX + r"(?:Missing (?P<column>\w+Carrier)|Invalid (?P<column2>\w+Carrier)\((?P<code>.*)\))$",
         effect="loaded_with_change", fixer="client", line_trust="file_line",
         matters="The invoice came in; its tracking number shows without a link to the carrier.",
         row="support_only",
         say="Line {line} of the Sales Portal invoices file {code??names carrier \"{code}\", which eCat doesn't know|"
             "has a tracking number and no {column}}{column2??|}; it came in without a carrier link.",
         code=["app/models/importer/portal_invoice_importer.rb:153-164", "app/models/tracking.rb:17-45"]),
    dict(id="invoice_return_quantity", feeds=("Portal Invoices",), severity=("error",),
         match=PFX + r"Quantity (?P<problem>invoiced must be present when quantity returned is present|returned must be "
                     r"greater than or equal to 0|returned must be less than or equal to quantity invoiced)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That invoice item line is not in the Sales Portal: its returned quantity doesn't fit.",
         row="confirm",
         say="Line {line} of the Sales Portal invoices file was refused: quantity {problem}.",
         code=["app/models/importer/portal_invoice_importer.rb:149-185"]),

    # ---------------------------------------------------------------- saved cards, users
    dict(id="card_value_wrong", feeds=("Customer Payment Information",), severity=("error",),
         match=PFX + r"Credit card (?P<problem>last four must be \d+ digits|expiration year must be \d+ digits|expiration month "
                     r"must be \d+ digits|type .+|nickname cannot contain more than \d+ characters)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That saved card did not come in, so it isn't offered for that customer.",
         row="confirm",
         say="Line {line} of the saved cards file was refused: credit card {problem}.",
         code=["app/models/importer/customer_payment_information_importer.rb:108-158"]),
    dict(id="user_group_unknown", feeds=("Users",), severity=("error",),
         match=PFX + r"UserGroup not found: (?P<group>.*)$",
         effect="line_refused", fixer="client", line_trust="file_line",
         matters="That user was not added: the user group named isn't one in eCat.",
         row="confirm",
         say="Line {line} of the users file was refused: user group \"{group}\" isn't one in eCat.",
         code=["app/models/importer/user_importer.rb:70-76"]),

    # ---------------------------------------------------------------- pictures
    dict(id="pictures_loaded", feeds=("Images",), severity=("information",),
         match=r"^The following images were imported: (?P<images>.+?)(?: and (?P<more>\d+) more images)?$",
         effect="info", fixer="nobody", line_trust="none",
         matters="These pictures came in.",
         row="support_only",
         say="Pictures that came in: {images}{more?? and {more} more|}.",
         code=["app/models/importer/org_importer.rb:955-961"]),
    dict(id="option_pictures_loaded", feeds=("Option Images",), severity=("information",),
         match=r"^The following option images were imported: (?P<images>.+?)(?: and (?P<more>\d+) more images)?$",
         effect="info", fixer="nobody", line_trust="none",
         matters="These option pictures came in.",
         row="support_only",
         say="Option pictures that came in: {images}{more?? and {more} more|}.",
         code=["app/models/importer/org_importer.rb:1027-1033"]),
    dict(id="pictures_paused", feeds=("Images", "Option Images"), severity=("information",),
         match=r"^(?P<kind>Image|Option Image) import halted early to let other jobs through\. It will resume next chance "
               r"available$",
         effect="info", fixer="nobody", line_trust="none",
         matters="eCat paused the pictures to let other work run; the rest come in on its next pass.",
         row="support_only",
         say="eCat paused loading {kind?pictures|option pictures} and picks the rest up on its next pass.",
         wording_only=("kind",),
         code=["app/models/importer/org_importer.rb:8, 936-939, 1008-1011"]),
    dict(id="picture_not_srgb", feeds=("Images", "Option Images"), severity=("warning",),
         match=r"^The image (?P<image>.+) is not in the sRGB colorspace\. This may lead to colors appearing incorrect on "
               r"the iPad\. Please upload an image in the sRGB colorspace\.?$",
         effect="loaded_with_change", fixer="client", line_trust="none",
         matters="The picture came in, but its colours are saved for print, so they can look wrong on the iPad.",
         row="confirm",
         say="Picture {image} came in, but its colours are saved for print, so they can look wrong on the iPad.",
         code=["app/models/importer/org_importer.rb:785, 874, 1042-1054"]),
    dict(id="picture_failed", feeds=("Images", "Option Images"), severity=("error",),
         match=r"^Error processing image (?P<image>.+?): (?P<detail>.*)$",
         effect="line_refused", fixer="client", line_trust="none",
         matters="That picture won't show: eCat could not resize it, set it aside and won't try it again.",
         row="confirm",
         say="Picture {image} did not come in: eCat could not resize it (\"{detail}\").",
         code=["app/models/importer/org_importer.rb:565-580"]),
    dict(id="picture_prep_failed", feeds=("Images",), severity=("error",),
         match=r"^No such file or directory @ apply2files - (?:.*/)?preprocessed-(?P<image>.+)$",
         effect="line_refused", fixer="supercat", line_trust="none",
         matters="That picture won't show: eCat's preparing step for TIFF pictures fails on a name with a space, and "
                 "it tries again on every pass.",
         row="confirm",
         say="Picture {image} did not come in: eCat fails to prepare a TIFF picture whose name has a space, and "
             "retries it on every pass.",
         code=["app/models/product_image.rb:79-94", "app/models/importer/org_importer.rb:776-821, 1164-1168"]),
    dict(id="picture_resize_failed", feeds=("Images", "Option Images"), severity=("error",),
         match=r"^There was an error processing the thumbnail for \S+?:?(?: (?P<detail>.+))?$",
         effect="line_refused", fixer="supercat", line_trust="none",
         matters="One picture could not be made into a small copy and didn't come in; eCat's message doesn't name it "
                 "(it names a temporary copy), and it retries on every pass.",
         row="support_only",
         say="One picture did not come in: eCat could not make its small copy{detail?? (\"{detail}\")|}, and its "
             "message doesn't say which picture.",
         code=["app/models/importer/org_importer.rb:801-803, 817-818, 1164-1168"]),
    dict(id="picture_folder_missing", feeds=("Images", "Option Images"), severity=("error",),
         match=r"^(?P<kind>Image|Option image) directory does not exist: (?P<path>.+)$|"
               r"^Error accessing (?P<kind2>image|option image) directory: (?P<detail>.+)$",
         effect="file_skipped", fixer="supercat", line_trust="none",
         matters="No pictures were loaded on that pass: eCat could not open its picture folder.",
         row="attention",
         say="No {kind??{kind:lower}|{kind2}} pictures were loaded: eCat could not open the folder"
             "{path?? {path}|}{detail?? (\"{detail}\")|}.",
         code=["app/models/importer/org_importer.rb:934-953, 1006-1025"]),

    # ---------------------------------------------------------------- the run itself
    dict(id="run_retrying", feeds=None, severity=("warning",),
         match=r"^Handling a retriable error\. Retrying\.$",
         effect="info", fixer="nobody", line_trust="none",
         matters="eCat hit a passing error and tried the file again.",
         row="support_only",
         say="eCat hit a passing error on the {file} file and tried it again.",
         code=["app/models/importer/org_importer.rb:1182-1194"]),
    dict(id="run_gave_up", feeds=None, severity=("error",),
         match=r"^Too many retries$",
         effect="file_skipped", fixer="supercat", line_trust="none",
         matters="eCat tried the file three times and gave up; what it had before stays.",
         row="attention",
         say="eCat tried the {file} file three times and gave up; it was not loaded.",
         code=["app/models/importer/org_importer.rb:1182-1194"]),
    dict(id="file_not_converted", feeds=("Import File Processing",), severity=("error",),
         match=r"^(?P<name>\S+) cannot be converted to CSV (?P<detail>.*)$",
         effect="file_skipped", fixer="client", line_trust="none",
         matters="The file was sent as JSON and could not be turned into a file eCat reads, so it was not loaded.",
         row="attention",
         say="{name} was not loaded: it could not be turned from JSON into a file eCat reads (\"{detail}\").",
         code=["app/models/importer/org_importer.rb:399-409"]),
    dict(id="sales_history_not_built", feeds=("Sales Data", "Customer Favorites"), severity=("error",),
         match=r"^Error generating sales data file: (?P<detail>.+)$",
         effect="file_skipped", fixer="supercat", line_trust="none",
         matters="SuperCat's job that builds the sales history file from your invoices failed, so it was not updated.",
         row="attention",
         say="The sales history was not updated: SuperCat's job that builds it failed (\"{detail}\").",
         code=["app/models/importer/org_importer.rb:1260-1268"]),
]


# ------------------------------------------------------------------------------------------------ each entry's own row
# (plan/tasks/PLUMBING.md, the orchestrator's read of Builder D's pages, A to C). Every entry that can be a row carries
# its own words: `yes` (the Confirm row's yes box, whole), `fix` (the correction itself, one step, said for whoever
# builds the file; the step that gets it to eCat follows from the file's sender, FIX_SENT), `todo` (SuperCat's own
# to-do where the fixer is SuperCat, for the support file) and a `matters` line that names what a rep or the office
# sees (SEES; rules/test_message_catalog.py and rules/test_page_gates.py hold every entry to it). A yes may never say
# nothing changes on an entry whose effect loses a line or a file (LOST_EFFECTS). Folders are not files: a picture is
# fixed in the picture and uploaded again, never "in the pictures file" (FOLDERS).
LOST_EFFECTS = ("line_refused", "file_skipped")
FOLDERS = {"Images": "the FTP pictures folder", "Option Images": "the FTP option pictures folder",
           "Product Image Downloads": "the picture links in the products file"}
SEES_WORDS = re.compile(r"\b(?:[Rr]eps?|iPads?|Sales Portal|office)\b")
# what a rep or the office sees when a line of this file is lost, or the whole file isn't used (the file's page name)
SEES = {
    "line_refused": {
        "Customers": "Reps can't find that customer on the iPad or order for it.",
        "Products": "Reps don't see that product on the iPad, or see it with its old details.",
        "Product supplements": "Reps see that product with its old details on the iPad.",
        "Inventory": "Reps see no stock for that line's item on the iPad.",
        "Sales Portal orders": "Reps see that customer's order history in the Sales Portal without what that line holds.",
        "Sales Portal invoices": "Reps see that customer's invoice history in the Sales Portal without what that line "
                                 "holds.",
        "Shipment tracking": "Reps see that invoice in the Sales Portal without the tracking that line holds.",
        "Categories": "Reps browsing on the iPad don't see what that line adds.",
        "Option groups": "Reps don't get that option group's choices on the iPad.",
        "Contract prices": "Reps don't see that contract price on the iPad.",
        "Product stories": "Reps see that product's old story on the iPad.",
        "Pictures": "Reps don't see that picture on the iPad.",
        "Option pictures": "Reps don't see that option picture on the iPad.",
        "Saved cards": "Reps aren't offered that card when they order for that customer.",
        "Users": "That person can't use eCat as a rep until the line comes in.",
        "*": "Reps don't see what that line holds on the iPad.",
    },
    "file_skipped": {
        "Sales Portal orders": "Reps see the Sales Portal's order history as the last file left it.",
        "Sales Portal invoices": "Reps see the Sales Portal's invoice history as the last file left it.",
        "Shipment tracking": "Reps see the Sales Portal's tracking as the last file left it.",
        "Sales history": "Reps see sales history on the iPad as the last update left it.",
        "*": "Reps see what the last {file:lower} file brought on the iPad until one comes in.",
    },
}
_L = "{line??line {line}|that line}"
ROW_TEXT = {
    # the file as it arrives: a lost line, by the file it is in
    "line_value_after_quote": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                   fix="On " + _L + ", put the closing quote mark right before the comma, or take the "
                                       "quote marks out."),
    "line_unclosed_quote": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                fix="On " + _L + ", close the quote mark that is left open, or take it out."),
    "line_illegal_quoting": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                 fix="On " + _L + ", take out the quote marks inside the values."),
    "line_csv_other": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                           fix="Correct " + _L + " so each value is plain text between commas."),
    "line_bad_characters": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                fix="Save the file as UTF-8 text, or take out the odd characters on " + _L + "."),
    "fields_count": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                         fix="Give " + _L + " one value per column: a comma inside a value needs quote marks around "
                             "that value."),
    "value_unreadable_refused": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                     fix="Correct the {field} on " + _L + " to the kind of value eCat expects there."),
    "value_unreadable_ari": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                                 fix="Correct the {field} on " + _L + " to the kind of value eCat expects there."),
    "model_invalid_ari": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                              fix="Fill in or correct the {field:lower} on " + _L + "."),
    "generic_line_error": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                               fix="Correct " + _L + " as eCat's message says."),
    "crash_on_line": dict(yes="Yes, " + _L + " can stay out: nothing on it is needed in eCat.",
                          fix="", todo="Find why eCat errs on " + _L + " of the {file:lower} file and fix it.",
                          matters="eCat hit an error of its own on that line and left the record out."),
    # whole files
    "file_bad_header": dict(fix="Make the file's first line its column names, saved as plain UTF-8 text."),
    "too_many_errors": dict(fix="Correct the lines that didn't come in (the first ones are the same problem most "
                                "times)."),
    "column_missing": dict(fix="Add the missing column to the file."),
    "column_required_fatal": dict(fix="Add the {column} column to the file."),
    "no_rows": dict(fix="Check the export that makes the file: it sent no lines."),
    "import_crashed": dict(fix="", todo="Find eCat's error on the {file:lower} file and fix it, then run the file "
                                        "again."),
    "crash_stopped_file": dict(fix="", todo="Find eCat's error at line {line} of the {file:lower} file and fix it, then "
                                            "run the file again."),
    "run_gave_up": dict(fix="", todo="Find why eCat gave up on the {file:lower} file and run it again."),
    "part_files_failed": dict(fix="", todo="Find why the products part files didn't join and run them again."),
    "sales_history_not_built": dict(fix="", todo="Find why the sales history job failed and run it again."),
    "picture_folder_missing": dict(fix="", todo="Find why eCat couldn't open the picture folder and run it again."),
    "file_not_converted": dict(fix="Correct the JSON eCat couldn't turn into a file, then send it again.",
                               matters="The file was sent as JSON and could not be turned into a file eCat reads, so "
                                       "reps see what the last good file brought."),
    "part_file_fields_count": dict(fix="Give line {part_line} of {part_file} one value per column."),
    "portal_not_sorted": dict(fix="Sort the file by {column}, so each {number}'s lines are together."),
    # customers
    "customer_price_level_unknown": dict(fix="Give that customer a default price code that is one of your price "
                                             "levels."),
    "customer_code_taken": dict(yes="Yes, customer {customer} doesn't need the address on line {line}.",
                                fix="Put customer {customer}'s lines together in the file, one after another.",
                                matters="The first copy of the customer came in; the address on this line isn't "
                                        "offered to reps on the iPad."),
    "customer_shipto_invalid": dict(yes="Yes, customer {customer} doesn't need that ship-to address.",
                                    fix="Correct that ship-to address of customer {customer}: {problems}."),
    "customer_invalid": dict(fix="Correct customer {customer}: {problems}."),
    "customer_no_code": dict(fix="Give " + _L + " a customer number."),
    "customer_line_error": dict(fix="", todo="Find why eCat turned down " + _L + " of the customers file and fix "
                                             "it."),
    "customer_no_shipto": dict(fix="Correct customer {customer}'s ship-to addresses (each one's line says what is "
                                   "wrong)."),
    "customer_brand_unknown": dict(yes="Yes, those brand codes are meant for brands eCat doesn't carry.",
                                   fix="Change customer {customer}'s brand codes to brands eCat has.",
                                   matters="The customer came in, but the brands it is limited to aren't in eCat, so "
                                           "reps don't see the limit work as meant."),
    # products
    "required_value_blank_kept": dict(yes="Yes, " + _L + " is right with no {column}.",
                                      fix="Fill in the {column} on " + _L + ".",
                                      matters="eCat took that line in with that value empty, so reps see it without "
                                              "one on the iPad."),
    # option groups in plain words (Kylor, 2026-11-20, rule 9: "by far one of the most confusing things we do"): what
    # the group is for a rep, what a missing option means on the iPad, and a box for the missing codes (REPLY)
    "option_group_no_options": dict(yes="Yes, that group is meant to have no choices.",
                                    fix="List that group's option codes on line {line}.",
                                    say="The option group on line {line} of the option groups file lists no options, "
                                        "so it came in empty.",
                                    matters="An option group is the list of choices a rep picks from on the iPad, "
                                            "such as a fabric or a finish; while it is empty, a product that uses it "
                                            "shows reps that choice with nothing to pick."),
    "option_group_codes_unknown": dict(yes="Yes, the group is right without those options.",
                                       fix="Add those options to the options file, or take them off line {line}.",
                                       say="The option group on line {line} of the option groups file lists options "
                                           "{codes}, which aren't in your options file, so it came in without them.",
                                       matters="An option group is the list of choices a rep picks from on the "
                                               "iPad, such as a fabric or a finish; reps can't pick the options eCat "
                                               "left out of it for a product that uses this group."),
    "inventory_duplicate_line": dict(yes="Yes, both lines for that item and warehouse are meant.",
                                     fix="Keep one line per item and warehouse."),
    "inventory_warehouse_unknown": dict(fix="Use a warehouse code set up in eCat on line {line}."),
    "inventory_option_unknown": dict(fix="Use an option code that is in your options file on line {line}."),
    "inventory_arrival_date_unread": dict(yes="Yes, that stock doesn't need a next arrival date.",
                                          fix="Write the date on line {line} as month/day/year."),
    "story_line_error": dict(yes="Yes, that product's old story is right.",
                             fix="", todo="Find why eCat errs on line {line} of the product stories file and fix it."),
    "product_code_unknown": dict(fix="Add {kind} code \"{code}\" to your categories, or use one you have."),
    "product_discount_level_unknown": dict(fix="Use one of your price levels as that item's discount price level."),
    "product_brand_missing_autocreate": dict(fix="Fill in that item's {column}."),
    "product_no_category": dict(yes="Yes, that item is meant to be in no category.",
                                fix="Give that item a category."),
    "product_no_collection": dict(yes="Yes, that item is meant to be in no collection.",
                                  fix="Give that item a collection."),
    "product_no_brand": dict(yes="Yes, that item is meant to have no brand.", fix="Give that item a brand."),
    "products_put_in_other": dict(yes="Yes, those items belong under Other.", fix="Give those items a category.",
                                  matters="Reps find those products only under the category Other on the iPad."),
    "product_listed_twice": dict(yes="Yes, the last line for item {item} is the one to use.",
                                 fix="Keep one line for item {item}.",
                                 matters="The item is in the file more than once and only its last line counts, so "
                                         "reps don't see anything different on its earlier lines."),
    "picture_name_refused": dict(yes="Yes, that picture isn't needed.",
                                 fix="Rename picture \"{image}\" without slashes or brackets, in the file and on the "
                                     "FTP pictures folder.",
                                 matters="Reps don't see that picture on the iPad: eCat won't take picture names with "
                                         "a slash or brackets in them."),
    "picture_limit": dict(yes="Yes, the first {max} pictures are enough for that item.",
                          fix="Name at most {max} pictures on that item's line.",
                          matters="Reps see the product's first pictures on the iPad, as many as eCat takes; the rest "
                                  "named on its line don't show."),
    "product_text_cut": dict(yes="Yes, the cut-short {field} text is enough.",
                             fix="Shorten that item's {field} to {max} characters."),
    "product_option_type_unknown": dict(yes="Yes, column \"{column}\" isn't meant for eCat.",
                                        fix="Rename column \"{column}\" to an option type eCat has, or take it out.",
                                        matters="eCat has no option type by that name, so reps see no choices from "
                                                "that column on any product."),
    "product_option_group_unknown": dict(yes="Yes, that item needs no option group {code}.",
                                         fix="Add option group {code} to the option groups file, or take it off that "
                                             "item."),
    "product_option_flag_unread": dict(fix="Correct the {field} column on line {line}."),
    "product_upc_length": dict(yes="Yes, that item doesn't need its barcode in eCat.",
                               fix="Correct that item's barcode to 11 or 12 digits.",
                               matters="The product came in without its barcode, so a rep scanning it on the iPad "
                                       "doesn't find it."),
    "product_upc_check_digit": dict(fix="Correct that item's barcode."),
    "product_upc_twice": dict(fix="Give item {item} its own barcode."),
    "product_upc_other": dict(yes="Yes, that item doesn't need its barcode in eCat.",
                              fix="Correct the barcode on line {line}.",
                              matters="The product came in without its barcode, so a rep scanning it on the iPad "
                                      "doesn't find it."),
    "product_invalid": dict(fix="Correct that item: {problem}."),
    "product_line_error": dict(fix="", todo="Find why eCat turned down that item and fix it."),
    "supplement_has_prices": dict(yes="Yes, that line's prices aren't meant to change the product.",
                                  fix="Take the prices off that line of the product supplements file."),
    # options, matrix, categories and the rest
    "matrix_combination_missing": dict(yes="Yes, those choices of item {item} need no matrix price.",
                                       fix="Add matrix lines for item {item}'s option sets {groups}.",
                                       matters="Reps see no matrix price for some choices of that item on the iPad."),
    "matrix_group_unknown": dict(yes="Yes, that matrix line isn't needed.",
                                 fix="Use an option group from your option groups file on line {line}.",
                                 matters="That matrix line names an option group eCat doesn't have, so reps never see "
                                         "it price a choice."),
    "matrix_product_not_matrixed": dict(yes="Yes, that matrix line isn't needed.",
                                        fix="Set item {item} to use option group {code} as a matrix, or take line "
                                            "{line} out.",
                                        matters="The item doesn't use that option group as a matrix, so reps never see "
                                                "that line price a choice."),
    "riser_group_unknown": dict(yes="Yes, that riser price isn't needed.",
                                fix="Use an option group from your option groups file on line {line}."),
    "taxonomy_type_unknown": dict(yes="Yes, line {line} isn't meant to be in your categories.",
                                  fix="Make line {line}'s type brand, collection, group or category."),
    "taxonomy_parent_unknown": dict(yes="Yes, line {line} can stay out of your categories.",
                                    fix="Add its parent {type} \"{code}\" to the file, above line {line}."),
    "contract_value_blank": dict(fix="Fill in the {column} on " + _L + "."),
    "portal_value_blank": dict(yes="Yes, " + _L + " can stay out of the Sales Portal.",
                               fix="Fill in the {column} on " + _L + ".",
                               matters="Reps see that order or invoice in the Sales Portal without what that line "
                                       "holds; its item lines still came in."),
    "invoice_return_quantity": dict(yes="Yes, line {line} can stay out of the Sales Portal.",
                                    fix="Correct the quantity on line {line}."),
    "card_value_wrong": dict(yes="Yes, that card isn't needed.", fix="Correct the card on line {line}.",
                             matters="That saved card did not come in, so reps aren't offered it when they order for "
                                     "that customer."),
    "user_group_unknown": dict(yes="Yes, that user isn't needed.",
                               fix="Use a user group set up in eCat on line {line}."),
    # pictures (a folder, not a file)
    "picture_not_srgb": dict(yes="Yes, the colours of {image} look right on the iPad.",
                             fix="Open {image}, save it in the sRGB colour profile, and upload it again to the FTP "
                                 "pictures folder under the same name.",
                             say="Picture {image} came in, but it was saved in a print colour profile (CMYK) instead "
                                 "of the screen one (sRGB), so its colours can look off on the iPad.",
                             matters="Reps see that picture's colours off on the iPad: it is saved for print (CMYK), "
                                     "not for screens (sRGB)."),
    "picture_failed": dict(yes="Yes, picture {image} isn't needed.",
                           fix="Save {image} again as a plain JPEG or PNG and upload it to the FTP pictures folder "
                               "under the same name.",
                           matters="Reps don't see that picture on the iPad: eCat could not resize it, set it aside "
                                   "and won't try it again."),
    "picture_prep_failed": dict(yes="Yes, picture {image} isn't needed.", fix="",
                                todo="Fix eCat's TIFF step for names with a space, or rename {image} without spaces.",
                                matters="Reps don't see that picture on the iPad: eCat's step for TIFF pictures fails "
                                        "on a name with a space and tries again each time it runs."),
}
# The answer drawn under a client's row (Kylor, 2026-11-20, rules 3 and 8; COMMUNICATION.md "Reply forms"), by entry:
#   value      what the "fix it for me" box asks for (a manual file only: a file that comes on a schedule is fixed in
#              the client's system, so no box is drawn there; rule 2); "" for no box
#   bulk       the one answer for a list (a row about more than one record): "value" (one value for all),
#              "placeholder" (a placeholder for all, with what it stands in for), "remove" (old records: take them
#              out), "right" (the entry's own yes for all of them)
#   noun       what the records are, for the list's answers and the toggle
#   prefill    the slot whose value fills the box, where the message itself carries SuperCat's suggestion (never a
#              value the reads don't carry)
#   codes      True: the box is the option codes to add (rule 9)
# An entry not listed gets REPLY_DEFAULT. Every entry's yes is its own (ROW_TEXT).
REPLY_DEFAULT = dict(value="the corrected value", bulk=("value",), noun="lines")
REPLY = {
    "customer_invalid": dict(value="the right value for customer {customer}, where {problems}", bulk=("value", "remove"),
                             noun="customers"),
    "customer_shipto_invalid": dict(value="the corrected ship-to address", bulk=("value",), noun="customers"),
    "customer_no_shipto": dict(value="the corrected ship-to address", bulk=("value", "remove"), noun="customers"),
    "customer_code_taken": dict(value="", bulk=("right",), noun="customers"),
    "customer_price_level_unknown": dict(value="the price level code to use", bulk=("value",), noun="customers"),
    "product_text_cut": dict(value="the {field} text, {max} characters at most", bulk=("right",), noun="items"),
    "picture_limit": dict(value="", bulk=("right",), noun="items"),
    "required_value_blank_kept": dict(value="the {column} to use", bulk=("value", "placeholder"), noun="lines"),
    "option_group_no_options": dict(value="", bulk=(), noun="option groups", codes=True),
    "option_group_codes_unknown": dict(value="", bulk=(), noun="option groups", codes=True, prefill="codes"),
    "product_no_category": dict(value="the category to use", bulk=("value",), noun="items"),
    "product_upc_length": dict(value="the barcode, 11 or 12 digits", bulk=("right",), noun="items"),
    "inventory_arrival_date_unread": dict(value="the date, as month/day/year", bulk=("right",), noun="items"),
    "line_value_after_quote": dict(value="", bulk=("right",), noun="lines"),
    "line_unclosed_quote": dict(value="", bulk=("right",), noun="lines"),
}
# A setting eCat's own code reads for that message, offered as a box on the row (Kylor, 2026-11-20, rule 8). Offered
# only when the message shows the setting is off (`when`: the group and the value it has with the setting off), and
# cited by the server lines that read it (CODE_AT).
SETTINGS = {
    "picture_limit": dict(setting="enable_twelve_product_images", when=("max", "6"),
                          offer="Turn on 12 pictures per product for me (eCat then shows up to 12 for each item).",
                          limit=12,
                          code=["app/models/importer.rb:81-87", "app/models/importer/product_importer_orig.rb:503",
                                "app/models/product.rb:940"]),
}


def reply_of(entry: dict) -> dict:
    """The entry's answer: its REPLY line over REPLY_DEFAULT."""
    return dict(REPLY_DEFAULT, **REPLY.get(entry["id"], {}))


def setting_for(entry: dict, groups: dict) -> dict | None:
    """The setting that solves this message, when the message shows it off (SETTINGS)."""
    setting_ = SETTINGS.get(entry["id"])
    if not setting_:
        return None
    g, off = setting_["when"]
    return setting_ if str(groups.get(g) or "") == off else None


# Entries whose row is support-only: no rep or office sees a difference (Kylor: a warning on a line that still came in
# is support-only unless a rep sees a difference). A code in the file twice keeps its first copy.
SUPPORT_ONLY = ("taxonomy_code_twice", "option_group_twice")
for _e in CATALOG:
    _t = ROW_TEXT.get(_e["id"], {})
    for _k in ("yes", "fix", "todo", "matters", "say"):
        if _k in _t:
            _e[_k] = _t[_k]
    if _e["id"] in SUPPORT_ONLY:
        _e["row"] = "support_only"

# The read that collected the real message shapes (2026-11-20, L1 to L6 and L13; the eight's saved Nov 19 reads hold the
# rest): one org, a window, one example per masked shape. Bind with read_guard.bind(MESSAGE_SHAPES_SQL, org,
# window=("import_events", "created_at"), binds={"from": ..., "to": ...}). Raw results stay private
# (raw/live_2026-11-19/catalog/).
MESSAGE_SHAPES_SQL = """
WITH e AS (SELECT id, data FROM import_events
           WHERE organization_id = :org_id AND created_at >= :from AND created_at < :to
           ORDER BY created_at DESC LIMIT 400),
b AS (SELECT x.blk FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n)
      WHERE x.n > 1),
m AS (SELECT split_part(b.blk, chr(10), 1) AS feed, y.piece
      FROM b CROSS JOIN unnest(regexp_split_to_array(b.blk, '- :(?=(information|warning|error|fatal)\n)')) WITH ORDINALITY AS y(piece, k)
      WHERE y.k > 1),
t AS (SELECT feed, split_part(piece, chr(10), 1) AS sev,
             btrim(regexp_replace(substr(piece, strpos(piece, chr(10)) + 1), '\s+', ' ', 'g')) AS msg
      FROM m),
s AS (SELECT feed, sev, msg,
             left(regexp_replace(regexp_replace(regexp_replace(regexp_replace(regexp_replace(msg,
               '^- [|>]?-? ?''?', ''), '^Line [0-9]+[: ]', ''), '''''[^'']*''''', 'Q', 'g'),
               '[A-Za-z0-9_.#/()+-]*[0-9][A-Za-z0-9_.#/()+-]*', 'N', 'g'), '[A-Z][A-Z0-9_-]+', 'U', 'g'), 60) AS shape
      FROM t)
SELECT feed, sev, shape, count(*) AS n, left(min(msg), 260) AS example
FROM s GROUP BY feed, sev, shape ORDER BY feed, n DESC LIMIT 400
"""

# The page's plain-words gate (rules/plain_words.py) bars "refused", "loaded" and "because" on a row a client's admin
# reads; the catalogs keep eCat's sense in the page's words (PLUMBING B: the rows are rendered from the catalog, and
# every row passes the same gate). Applied once, here, to every entry's say and matters, in both catalogs.
PAGE_WORDS = [
    (r"\bconnection was refused\b", "connection was turned down"),
    (r"\b(?:was|were) refused\b", "didn't come in"),
    (r"\brefused lines\b", "lines that didn't come in"),
    (r"\brefused sales\b", "sales lines that didn't come in"),
    (r"\brefused (the|eCat's|a|it|to)\b", r"turned down \1"),
    (r"\brefuses picture names\b", "won't take picture names"),
    (r"\brefuses it\b", "turns it down"),
    (r"\bwould refuse\b", "would turn down"),
    (r"\bwould be refused\b", "would be turned down"),
    (r"\b(was|were) not loaded\b", r"\1 not used"),
    (r"\bwas loaded\b", "was taken in"),
    (r"\bwere loaded\b", "came in"),
    (r"\bstill loaded the line\b", "still took the line in"),
    (r"\bstill loads\b", "still takes"),
    (r"\b(sales history|customers) loaded\b", r"\1 brought in"),
    (r"\bcustomer load run\b", "customer update"),
    (r"\blines to load\b", "lines to take in"),
    (r"\bpaused loading\b", "paused taking in"),
    (r"\bbecause of it\b", "for it"),
    (r"\bbecause\b", "as"),
    (r"\bsorted by\b", "in the order of"),
    (r"\bis never closed\b", "isn't closed"),
    (r"\bprobably here: ", "eCat points here: "),
    (r"\bonly its last line was used\b", "its last line is the one used"),
    (r"\bsee only the start\b", "see just the start"),
    (r"\bon (?:every|each) pass\b", "each time it runs"),
    (r"\bnext pass\b", "next run"),
    (r"\bwith no lines\b", "without its lines"),
    (r"\bhad no lines to take in\b", "had nothing to take in"),
]


def page_words(catalog: list[dict]) -> None:
    for e in catalog:
        for k in ("say", "matters"):
            for rx, to in PAGE_WORDS:
                e[k] = re.sub(rx, to, e[k])


page_words(CATALOG)
BY_ID = {e["id"]: e for e in CATALOG}
for _e in CATALOG:
    _e["rx"] = re.compile(_e["match"])

# Plain words for eCat's validation phrases, used on the problems/reason groups when a row is said (Kylor: plain admin
# words, the value and where it is). The group keeps eCat's words; only the sentence changes.
_PLAIN = [
    (r"(?i)^buyer ", "buyer's "),
    (r"can't be blank", "is blank"), (r"is invalid$", "is not valid"),
    (r"is too long \(maximum is (\d+) characters?\)", r"is longer than \1 characters"),
    (r"is not a valid ISO-3166 2-character country code\.?", "is not a two-letter country code"),
    (r"is required because country validation is enabled for your company", "is blank, and your setup requires one"),
    (r"must be a valid price level code", "isn't one of your price levels"),
    (r"^invalid floating point value$", "is not a number"), (r"^invalid integer value$", "is not a whole number"),
    (r"^invalid boolean value$", "is not a yes or no"), (r"^unknown date format$", "is not a date eCat can read"),
]


def plain(text: str | None) -> str | None:
    """eCat's validation words, plainer: each comma-separated part on its own ("Billing state can't be blank" ->
    "state is blank")."""
    if not text:
        return text
    parts = []
    for part in re.split(r", (?=[A-Z])", text):
        s = part.strip()
        for rx, to in _PLAIN:
            s = re.sub(rx, to, s)
        parts.append(s[:1].lower() + s[1:] if not re.match(r"[A-Z]{2}", s) else s)
    return P.join(parts) if len(parts) > 1 else parts[0]


PLAIN_GROUPS = ("problems", "reason", "problem")


def file_name(feed: str) -> str:
    return FILE_NAMES.get(feed, feed)


# The page's own name for a file where it differs by client (rules/import_account.py sets it per page: a Sales Portal
# file named by what it brings, PORTAL_BY_USE). Sentences use it, so a row names its file one way (orchestrator's read
# of the 11-23a pages, 2026-11-24: one row said "order history file" and "Sales Portal orders file").
PAGE_NAMES: dict[str, str] = {}


def _sentence_file(feed: str) -> str:
    n = PAGE_NAMES.get(feed) or file_name(feed)
    return n if n.startswith("Sales Portal") else n.lower()


def row_of(entry: dict, feed: str) -> str:
    r = entry["row"]
    if isinstance(r, dict):
        return r.get(file_name(feed), r.get("*"))
    return r


def matches(feed: str, severity: str | None, text: str) -> list[dict]:
    """Every entry whose feed, severity and regex fit the message (the test wants exactly one)."""
    out = []
    for e in CATALOG:
        if e["feeds"] is not None and feed not in e["feeds"]:
            continue
        if severity is not None and severity not in e["severity"]:
            continue
        if e["rx"].search(text):
            out.append(e)
    return out


def classify(feed: str, severity: str | None, text: str) -> dict | None:
    """The message's entry and its row: {"entry", "groups", "row", "file", "say", "fixer", "effect"}. None when no
    entry matches (the message is listed for Kylor, never rendered). More than one match raises: the catalog is wrong."""
    hits = matches(feed, severity, text)
    if not hits:
        return None
    if len(hits) > 1:
        raise ValueError(f"message matches {len(hits)} entries: {[h['id'] for h in hits]}")
    e = hits[0]
    groups = e["rx"].search(text).groupdict()
    return {"entry": e, "groups": groups, "row": row_of(e, feed), "file": file_name(feed),
            "effect": e["effect"], "fixer": e["fixer"], "say": say(e, feed, groups)}


def say(entry: dict, feed: str, groups: dict) -> str:
    slots = {k: (plain(v) if k in PLAIN_GROUPS else v) for k, v in groups.items()}
    if slots.get("count"):  # eCat prints the sales count as 50 minus the refused rows (sales_data_importer.rb:126)
        slots["count"] = f"{abs(int(slots['count'])):,}"
    slots["file"] = _sentence_file(feed)
    return P.render(entry["say"], slots)



def _slots(feed: str, groups: dict) -> dict:
    slots = {k: (plain(v) if k in PLAIN_GROUPS else v) for k, v in groups.items()}
    slots["file"] = _sentence_file(feed)
    return slots


def why(entry: dict, feed: str, groups: dict | None = None) -> str:
    """The entry's why line: its own matters line, followed, where that names nothing a rep or the office sees, by what
    a rep sees when a line of this file is lost or the file isn't used (SEES)."""
    m = P.render(entry["matters"], _slots(feed, groups or {})) if "{" in entry["matters"] else entry["matters"]
    if SEES_WORDS.search(m) or entry["effect"] not in SEES:
        return m
    by = SEES[entry["effect"]]
    return m + " " + P.render(by.get(file_name(feed), by["*"]), {"file": file_name(feed)})


def yes_text(entry: dict, feed: str, groups: dict) -> str:
    """The Confirm row's yes box, whole: the entry's own words (choice_in_options checks the row says exactly this)."""
    if not entry.get("yes"):
        raise KeyError(f"{entry['id']}: a Confirm row with no yes text of its own")
    return P.render(entry["yes"], _slots(feed, groups))


def fix_text(entry: dict, feed: str, groups: dict) -> str:
    """The correction itself, from the entry (empty when the fixer is SuperCat)."""
    return P.render(entry.get("fix") or "", _slots(feed, groups))


def todo_text(entry: dict, feed: str, groups: dict) -> str:
    """SuperCat's to-do for the support file: the entry's own, or its correction where SuperCat builds the file."""
    t = entry.get("todo") or entry.get("fix") or ""
    return P.render(t, _slots(feed, groups))

# ------------------------------------------------------------------------------------------------ rows (Builder B)
# A Confirm row's reply choices, as pattern ids (rules/patterns.py): every Confirm row draws these and only these
# (run_rules' choice_in_options check).
CHOICES = ("part.yes", "box.no")
# Groups that place a message (its line, a record or character position, a count, eCat's reference) but don't say what
# the problem is about: two messages that differ only in these are the same problem on a later file.
PLACE_GROUPS = ("line", "record", "part_line", "other_line", "count", "more", "ref", "max", "length")
# Groups whose value is the client's own (a customer number, an item, a picture name, a code): quoted exactly as the
# message holds it (run_rules' codes_verbatim check), listed first in this order when a row names several.
VALUE_GROUPS = ("customer", "item", "row_item", "image", "images", "images2", "code", "codes", "items", "related",
                "value", "values", "name", "group", "groups", "key", "part_file", "field", "column", "columns",
                "column2", "column3")
# What a row's short words say, by effect (the headline names each row by these)
SHORT = {"line_refused": "lines that didn't come in", "value_dropped": "values eCat left out",
         "file_skipped": "a file eCat didn't use", "loaded_with_change": "lines that came in changed",
         "info": "what eCat said"}


def identity(hit: dict) -> tuple:
    """The problem a message names, whatever line it was on: its entry and every value but the place."""
    return (hit["entry"]["id"],) + tuple(sorted((k, v) for k, v in hit["groups"].items()
                                                if v is not None and k not in PLACE_GROUPS))


def values(hit: dict) -> list[str]:
    """The client's own values the message carries, in VALUE_GROUPS order (each exactly as stored)."""
    g = hit["groups"]
    return [g[k] for k in VALUE_GROUPS if g.get(k)]


# ------------------------------------------------------------------------------------------------ reading a block
_ENTRY = re.compile(r"(?m)^[ \t]*(?:- )+:(information|warning|error|fatal)[ \t]*\n")


def _value(raw: str) -> str:
    """One YAML scalar as the import log writes it: '...' (with '' for a quote), "...", a |- or > block, or plain;
    folded to one line."""
    s = raw.strip("\n")
    s = re.sub(r"^[ \t]*- ", "", s, count=1)
    head = s.split("\n", 1)[0].strip()
    if head in ("|-", "|", ">-", ">", "|+"):
        body = s.split("\n", 1)[1] if "\n" in s else ""
        s = " ".join(x.strip() for x in body.split("\n"))
    else:
        s = s.strip()
        if len(s) >= 2 and s[0] == "'" and s.rstrip().endswith("'"):
            s = s.rstrip()[1:-1].replace("''", "'")
        elif len(s) >= 2 and s[0] == '"' and s.rstrip().endswith('"'):
            s = s.rstrip()[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return re.sub(r"\s+", " ", s).strip()


def messages(block_text: str) -> list[tuple[str, str]]:
    """A feed block's lines as (severity, message text as stored, "Line N: " included). Handles the |- blocks
    load_ledger.decode_block misses (an error whose text spans lines)."""
    text = block_text or ""
    marks = list(_ENTRY.finditer(text))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        chunk = text[m.end():end]
        chunk = re.sub(r"\n[ \t]*- (?:- )*-?\s*$", "", chunk)  # a trailing list marker of the next entry
        out.append((m.group(1), _value(chunk)))
    return out


# ------------------------------------------------------------------------------------------------ the check
_SHAPE = [(re.compile(r"'[^']*'"), "Q"), (re.compile(r"\"[^\"]*\""), "Q"),
          (re.compile(r"[A-Za-z0-9_.#/()+%-]*\d[A-Za-z0-9_.#/()+%-]*"), "N"), (re.compile(r"\b[A-Z][A-Z0-9_-]+\b"), "U"),
          (re.compile(UUID), "UUID"), (re.compile(r"\s+"), " ")]


def shape(text: str) -> str:
    s = text
    for rx, to in _SHAPE:
        s = rx.sub(to, s)
    return s[:90]


def check(paths: list[Path]) -> dict:
    """Every message in the saved ledger_text reads under paths, classified: counts by entry, and the unmatched by feed
    and shape (no values). For the private folders only."""
    by_entry, unmatched, shapes = Counter(), defaultdict(lambda: {"n": 0, "orgs": set()}), set()
    for path in paths:
        for f in sorted(Path(path).rglob("ledger_text*.json")):
            d = json.loads(f.read_text())
            org = d.get("org_id")
            for r in d.get("rows", []):
                for sev, msg in messages(r.get("block_text") or ""):
                    shapes.add((r["feed"], sev, shape(msg)))
                    hit = matches(r["feed"], sev, msg)
                    if len(hit) == 1:
                        by_entry[hit[0]["id"]] += 1
                    else:
                        k = (r["feed"], sev, shape(msg), len(hit))
                        unmatched[k]["n"] += 1
                        unmatched[k]["orgs"].add(org)
    return {"by_entry": by_entry, "unmatched": unmatched, "shapes": shapes}


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "--check":
        print(__doc__)
        return 2
    res = check([Path(p).expanduser() for p in argv[1:]])
    print(f"{len(res['shapes'])} message shapes; {sum(res['by_entry'].values())} messages matched one entry")
    for (feed, sev, shp, n_hits), v in sorted(res["unmatched"].items(), key=lambda kv: -kv[1]["n"]):
        print(f"UNMATCHED ({n_hits} hits) {feed} | {sev} | {v['n']} | orgs {sorted(v['orgs'])} | {shp}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
