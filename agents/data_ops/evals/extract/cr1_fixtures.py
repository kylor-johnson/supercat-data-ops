"""CR1 v0.2 fixtures (BC-DO-11, customers the client sent that did not load) from the reads of 2026-11-03 (private
raw/live_2026-11-03/wipe_guard/: f51_customers_loads_30d.txt for F51; cr1_loads_small_orgs.json for F53, F54, F22,
F21; f53_customers_2026-04-18_1048.txt for F53's refused lines; F54's refused lines are 389 copies of one message,
lines 2 to 390, read 19).

Every load is real: [time, fatal lines, refused-row lines, warning lines] counted server-side on the customers block.
Customer numbers are replaced by K0001.. per org (key private). "as_of" moves a real timeline back to the moment the
case is about; where the customer count at that moment was not read, the header says what was used (derived).

Run from the repo root: python3 -I agents/data_ops/evals/extract/cr1_fixtures.py
"""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import re

FX = pathlib.Path("agents/data_ops/evals/fixtures")
RAW = pathlib.Path(os.environ.get("DATAOPS_RAW", "~/scratch/dataops/private/raw")).expanduser() / "live_2026-11-03/wipe_guard"

small = json.loads((RAW / "cr1_loads_small_orgs.json").read_text())
raw51 = (RAW / "f51_customers_loads_30d.txt").read_text()
rows51 = eval(raw51[raw51.find("["):raw51.rfind("]") + 1], {"datetime": datetime})  # the MCP's printed rows, as saved
F51 = [[r["at"].isoformat()[:19], r["cust_fatal"], r["cust_error"], r["cust_warning"]] for r in rows51]


def refused_lines(path: pathlib.Path) -> list[str]:
    flat = path.read_text().replace("\\n", "\n")
    return [re.sub(r"\s+", " ", m) for m in re.findall(r":error\n\s+- '(.*?)'\n(?=\s+- - |\")", flat, re.S)]


KEY: dict[str, dict[str, str]] = {}  # org -> real customer number -> pseudonym; written to the private folder only


def pseudo_customers(org: str, lines: list[str]) -> list[str]:
    key = KEY.setdefault(org, {})

    def sub(m):
        key.setdefault(m.group(1), f"K{len(key) + 1:04d}")
        return f"Customer # = {key[m.group(1)]}"
    return [re.sub(r"Customer #\s*=\s*(\S+)", sub, x) for x in lines]


HEADER = {
    "tables_read": {"import_events": ["created_at", "data (customers block: fatal, refused-row and warning lines)"],
                    "customers": ["count"]},
    "sql": "rules/bc_do_11_customers_refused.py LIVE_SQL_LOADS, LIVE_SQL_LATEST, LIVE_SQL_COUNT, one org per read, 2026-11-03",
    "window": "customers loads in the 90 days before as_of",
    "pseudonyms": "Customer numbers replaced by K0001.. per org; counts, times and messages otherwise real.",
    "fixture_run": "This is a frozen fixture, never a customer alert.",
    "raw_source": "Private raw/live_2026-11-03/wipe_guard/.",
}
LAST51 = "Line 3034: error=Validation failed: Buyer last name is too long (maximum is 25 characters): Customer # = K0001"
PRIVATE = json.loads((RAW / "cr1_private_inputs.json").read_text())  # real customer numbers: private only
KEY["F51"] = dict(PRIVATE["F51_key"])
# What a client card needs beyond the counts (real, from reads 22 to 24 of 2026-11-03/04; names pseudonymized, key private):
# the system the file comes from, customer names, the columns a whole-file refusal named, the org's price levels.
F51_CTX = {"source": "Business Central", "schedule": "every 2 hours", "customers": {"K0001": "Customer A"},
           "whole_missing": ["BillToAddress1", "BillToCity", "BillToPostCode", "BillToState"]}
CASE51 = "F51 (Business Central, customers every 2 hours): one customer refused Oct 23 to 26; the wipe guard (POV item 1)"


def upto(loads, as_of):
    return [x for x in loads if x[0] <= as_of]


def write(name: str, d: dict) -> None:
    (FX / name).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


write("BC-DO-11-refused.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "failure", "org": "F51",
               "derived": "The real loads up to 2026-10-26 12:40; the customer count read on Nov 3 (3,839) stands in for "
                          "the count at that moment (not read).",
               "expected": "ALERT (client): 1 customer refused on every load since 2026-10-23 22:33 (buyer last name over 25 "
                           "characters), more than 24 hours."},
    **F51_CTX, "case": CASE51, "as_of": "2026-10-26T12:40:00", "loads": upto(F51, "2026-10-26T12:40:00"), "customers_now": 3839,
    "latest_refused": [LAST51]})

write("BC-DO-11-fresh.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "counterexample", "org": "F51",
               "derived": "The real loads up to 2026-10-24 00:40 (the first two refused loads); Nov 3 count stands in.",
               "expected": "NOT CHECKED (support only): the refusal began 2 hours before; client card only after 24 hours."},
    **F51_CTX, "case": CASE51, "as_of": "2026-10-24T00:40:00", "loads": upto(F51, "2026-10-24T00:40:00"), "customers_now": 3839,
    "latest_refused": [LAST51]})

write("BC-DO-11-recovered.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "counterexample", "org": "F51",
               "expected": "NOTHING (support only): the last load refused no row; the Oct 23 to 26 refusals and the 12 files "
                           "refused whole are in the note."},
    **F51_CTX, "case": CASE51, "as_of": "2026-11-03T23:00:00", "loads": F51, "customers_now": 3839, "latest_refused": []})

write("BC-DO-11-whole.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "counterexample", "org": "F51",
               "derived": "The real loads up to 2026-11-02 00:40: the last load (00:32) was refused whole (address columns "
                          "missing); Nov 3 count stands in.",
               "expected": "NOTHING (support only): a file refused whole changes nothing; the load before it refused no row."},
    **F51_CTX, "case": CASE51, "as_of": "2026-11-02T00:40:00", "loads": upto(F51, "2026-11-02T00:40:00"), "customers_now": 3839,
    "latest_refused": []})

f53_lines = pseudo_customers("F53", refused_lines(RAW / "f53_customers_2026-04-18_1048.txt"))
SHORT53 = PRIVATE["F53_short_names"]  # read 24: 6 of the 7 are in the list now (numbers private)
F53_CTX = {"source": "", "schedule": "", "customers": {KEY["F53"][k]: v for k, v in SHORT53.items()}}
write("BC-DO-11-wipe.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "failure", "org": "F53",
               "derived": "The real loads up to 2026-04-18 10:50. Customers at that moment: 0 (Inferred from the code: every "
                          "accepted load since the first refused every row, and a load keeps only the rows that pass).",
               "expected": "ALERT (client, wipe): 508 of 508 customers in the last file did not load; country 'USA' needs the "
                           "2-letter code; 11 also have a short name over 25 characters."},
    **F53_CTX, "case": "F53 onboarding (customers file, April 2026): every row refused, no fatal; the wipe guard (POV item 1)",
    "as_of": "2026-04-18T10:50:00", "loads": upto(small["loads"]["f53"], "2026-04-18T10:50:00"), "customers_now": 0,
    "latest_refused": f53_lines})

write("BC-DO-11-wipe-price.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "failure", "org": "F54",
               "derived": "The real load of 2026-04-27 18:45 alone. Customers at that moment: 0 (Inferred from the code; the "
                          "first load of the org). The 389 refused lines are one message (read 19).",
               "expected": "ALERT (client, wipe): 389 of 389 customers did not load; price code 'net' is not a price level."},
    "source": "", "schedule": "", "customers": {},
    "price_levels": [["c2clist", "C2C List Price"], ["c2clow", "C2C Lowest Price"], ["calist", "Canadian List Price"],
                     ["calow", "Canadian Lowest Price"], ["foblist", "FOB List Price"], ["foblow", "FOB Lowest Price"],
                     ["list", "List Price"], ["mfr", "MFR List Price"], ["retail", "Suggested Retail"],
                     ["whs", "WHS Lowest Sell Price"]],
    "price_levels_note": "Levels on Nov 3 minus 'net' (Net), which the 18:59 reload needed: added after the 18:45 load (Inferred: the same file then loaded).",
    "case": "F54 onboarding (customers file, April 2026): every row refused for one price code; the wipe guard",
    "as_of": "2026-04-27T18:50:00", "loads": upto(small["loads"]["f54"], "2026-04-27T18:50:00"), "customers_now": 0,
    "latest_refused": [f"Line {n}: Default price code ''net'' must be a valid price level code" for n in range(2, 391)]})

write("BC-DO-11-loaded-soon.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "counterexample", "org": "F22",
               "expected": "NOTHING (support only): 4 rows refused on Sep 16 (buyer email), loaded 2 minutes later; every load "
                           "since is clean."},
    "source": "", "schedule": "", "customers": {},
    "case": "F22 onboarding (customers, NetSuite build): 4 refused rows corrected at once",
    "as_of": "2026-11-03T23:00:00", "loads": small["loads"]["f22"], "customers_now": small["customers_now"]["f22"],
    "latest_refused": []})

write("BC-DO-11-clean.json", {
    "header": {**HEADER, "case": "BC-DO-11", "part": "counterexample", "org": "F21",
               "expected": "NOTHING (support only): two clean loads in 90 days; the 11 live accounts the ERP export lacks are "
                           "kept by hand, a diff, never this check's signal."},
    "source": "", "schedule": "", "customers": {},
    "case": "F21 (Business Central; HelpScout #15344, missing customers reported 2026-10-14; runbook 'flag missing customers')",
    "as_of": "2026-11-03T23:00:00", "loads": small["loads"]["f21"], "customers_now": small["customers_now"]["f21"],
    "latest_refused": []})
(RAW / "cr1_customer_key.json").write_text(json.dumps(KEY, indent=1))  # private: real number -> pseudonym
print("CR1 v0.2 fixtures written: F51", len(F51), "loads; F53 refused lines", len(f53_lines))
