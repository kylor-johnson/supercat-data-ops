"""Write the six rerun clients' data maps into their context records (main track step 4; plan/LOCKED.md items 37, 38).

Adds the sources the maps cite to context/SOURCES.json and the data_in / data_out lines to context/L1..L6.json,
replacing any data_in / data_out lines already there (idempotent). Codes only: every client is its L-code; the cron
files are cited by repo, path and line, whose per-client names stay in the private key.

    python3 -I agents/data_ops/evals/extract/data_map_build.py
"""

from __future__ import annotations

import json
from pathlib import Path

CTX = Path(__file__).resolve().parents[2] / "context"
KB = "https://supercatsolutions.com/knowledgebase/"

SOURCES = {
    "CODE-SRV-0910": ("code", "supercat_server origin/master 9a42cee9c (read 2026-11-10): the importer dispatcher "
                              "app/models/importer/org_importer.rb:1727-1752 and each importer named in IMPORT_BEHAVIOR.md"),
    "CODE-QBO-JOBS": ("code", "supercat_server 9a42cee9c app/models/cron_task.rb:505-517 and app/services/quickbooks/ "
                              "(customer, catalog and sales imports; inventory exporter)"),
    "CODE-X1-JOB": ("code", "supercat_server 9a42cee9c, exporter X1 catalog importer (its folder under app/services/ names the client: private key), lines 45-50, 102, 124-147: "
                                 "one job queues products, taxonomies, stories and inventory; the org's pricing file "
                                 "setting is merged into products"),
    "CODE-X5-JOB": ("code", "supercat_server 9a42cee9c, exporter X5 importer under app/models/importer/ (its file name: private key), lines 43-123, and cron_task.rb:433-452: "
                                "the product and inventory update queues products.csv and inventory.csv; the full "
                                "process also queues customers.csv"),
    "CODE-PULL": ("code", "supercat_server 9a42cee9c app/services/order_exporting/pull.rb and "
                          "app/controllers/ext_controller.rb:12-73: a Pull org's orders wait for the client's system to "
                          "fetch them and mark them sent"),
    "CODE-ERRMAIL": ("code", "supercat_server 9a42cee9c app/models/importer.rb:280-286 and "
                             "app/services/order_exporting.rb:124-128: import errors and order export errors go to the "
                             "same error-email recipients"),
    "CODE-CDN": ("code", "supercat_server 9a42cee9c app/services/cdn_image_sync.rb:78: a picture sync writes "
                         "'<Model> Downloads' to the import log; not a file type"),
    "CODE-ORDERS-OUT": ("code", "supercat_server 9a42cee9c app/services/order_exporting.rb:30-52, 110-114, 124-128 (a "
                                "push is one try per submit or Re-send; nothing retries on its own; from the third "
                                "failure each failed try emails the error recipients; held orders are skipped), "
                                "app/models/order.rb:47, 86 and app/controllers/ext_controller.rb:12-82 (a pull returns "
                                "at most 100 unexported orders, oldest first, held orders included; the client marks "
                                "what it took); FUNDAMENTALS.md section 4"),
    "DEPLOY-ANSIBLE": ("code", "supercat_deploy master 6dff73b config-cron.yml (read 2026-11-10, read-only): lines 13-19 "
                               "data import every minute; 36-43 one client's X5 product and inventory update at "
                               "minute 0 of hours 0-16, 19-21 and 23; 44-51 that client's X5 full process commented "
                               "out; 52-59 one client's X1 full import at 04:00; 116-123 image import every 3 "
                               "minutes (which client each entry names: private key)"),
    "DEPLOY-HELM": ("code", "infrastructure_helm main 9ef88cf applications/supercat-server/values-prod.yaml:1263-1385 "
                            "(read 2026-11-10, read-only): one client's QuickBooks customer import 06:00 UTC, catalog "
                            "import 06:30, inventory export 07:00, sales import 07:30, each suspend: false"),
    "DEPLOY-SYNC": ("code", "supercat_deploy 6dff73b roles/import_file_staging/templates/loop_sync_import_files.sh:29 "
                            "(FTP to S3 every 10 seconds) and config-cron.yml:6-12 (file catalog every 3 minutes)"),
    "DOC-PIPE": ("doc", "supercat_server 9a42cee9c docs/IMPORT_PIPELINE_INFRASTRUCTURE.md: FTP-based and API-pull imports"),
        "KB-FTP": ("doc", KB + "ecat-ftp-site (updated Jan 27, 2026)"),
    "KB-MULTI": ("doc", KB + "multi-file-product-update"),
    "KB-BATCH": ("doc", KB + "batch-order-transfer-api (pull)"),
    "KB-PUSH": ("doc", KB + "json-order-export-push"),
    "KB-PORTAL": ("doc", KB + "sales-portal-file-specifications"),
    "R-1110-settings": ("read", "step 4 read, 2026-11-10: the org's import and export settings and error-recipient "
                                "count (rules/data_map_reads.py SETTINGS_SQL; private receipts)"),
    "R-1110-census": ("read", "step 4 read, 2026-11-10: every import-log label, 2026-05-10 to 2026-11-10, with loads, "
                              "days, first and last load (data_map_reads.py CENSUS_SQL)"),
    "R-1110-intsettings": ("read", "step 4 read, 2026-11-10: integration settings by key whitelist "
                                   "(data_map_reads.py INT_SETTINGS_SQL)"),
    "R-1110-ledger": ("read", "step 4 read, 2026-11-10: load ledger with text, last 30 days (L5: Nov 7 to 10, the "
                              "500-event limit; L6: Oct 11 to Nov 10)"),
    "T-L4-1009": ("transcript", "L4 admin training call transcript, 2026-10-09 (private ref)"),
}
for t in ("12941", "13270", "13847", "13910", "13946", "13985", "14067", "14226", "14294", "14318", "14833", "14949",
          "15231", "15268", "15282", "15326", "15447", "15468", "15492", "15583", "15591", "15596"):
    SOURCES[f"HS-{t}"] = ("ticket", f"HelpScout {t}, read 2026-11-10 through BigQuery (private excerpt)")


def din(i, field, label, source, mover, schedule, effect, src, note=None, since=None):
    ln = {"id": i, "section": "data_in", "field": field,
          "value": {"source": source, "mover": mover, "schedule": schedule, "effect": effect},
          "label": label, "source": src}
    if since:  # the day this mover took over; EL1 doesn't credit it with an earlier load (review round 1)
        ln["value"]["since"] = since
    if note:
        ln["note"] = note
    return ln


def dout(i, field, label, what, how, src, note=None):
    ln = {"id": i, "section": "data_out", "field": field, "value": {"what": what, "how": how}, "label": label,
          "source": src}
    if note:
        ln["note"] = note
    return ln


V, I = "Verified", "Inferred"
FTP = "a file in the client's FTP data folder"
PICS = "a picture in the FTP images folder; who puts it there: NOT CHECKED"
PICS_WHEN = "picked up every 3 minutes by the image import (the KB says within 15)"

# L1's QuickBooks jobs: go-live 2026-10-13 (L1-P2); the first scheduled load in the saved read is 2026-10-20 (L1-D1 to
# D4's watch_from). Before that day the client's own FTP upload and build-time test loads share the label.
QB_SINCE = "2026-10-20"

MAPS = {
    "L1": [
        din("L1-M1", "Customers", V, "QuickBooks Online", "SuperCat pull job (QuickBooks customer import)",
            "daily 06:00 UTC", "replace", ["DEPLOY-HELM", "CODE-QBO-JOBS", "DOC-QBO", "R-1110-census",
                                           "R-1106-ledger_counts"],
            "before October 2026 the client uploaded this file by FTP (HS-14294); since is the first scheduled load "
            "in the saved read (L1-D1)", since=QB_SINCE),
        din("L1-M2", "Inventory", V, "QuickBooks on-hand quantities",
            "SuperCat job builds inventory.csv from QuickBooks", "daily 07:00 UTC", "replace",
            ["DEPLOY-HELM", "DOC-QBO", "R-1110-census", "R-1106-ledger_counts"],
            "the run-inventory-export setting is not set on the read, yet the scheduled job calls the exporter "
            "directly; since is the first scheduled load in the saved read (L1-D2)", since=QB_SINCE),
        din("L1-M3", "Portal Invoices", V, "QuickBooks invoices", "SuperCat pull job (QuickBooks sales import)",
            "daily 07:30 UTC", "replace_unless_delta", ["DEPLOY-HELM", "DOC-QBO", "R-1110-settings", "R-1110-census",
                                                        "R-1106-ledger_counts"],
            "since is the first scheduled load in the saved read (L1-D3)", since=QB_SINCE),
        din("L1-M4", "Portal Orders", V, "QuickBooks invoices, one order made per invoice",
            "SuperCat pull job (QuickBooks sales import)", "daily 07:30 UTC", "replace_unless_delta",
            ["DEPLOY-HELM", "DOC-QBO", "R-1110-settings", "R-1106-ledger_counts"],
            "since is the first scheduled load in the saved read (L1-D4)", since=QB_SINCE),
        din("L1-M5", "Products", V, "the client's products file plus its sentinel file (multifile)",
            "the client by FTP; a QuickBooks catalog file goes to the reports folder for a person to move",
            "by hand (the QuickBooks catalog job runs daily 06:30 UTC; its file waits in reports)", "delta_if_clean",
            ["R-1110-settings", "R-1110-intsettings", "DEPLOY-HELM", "DOC-QBO", "KB-MULTI", "HS-14294"],
            "the new products importer is off, so products left out are marked deleted only on a load with no refused line"),
        din("L1-M6", "Images", I, "pictures", PICS, PICS_WHEN, "add", ["KB-FTP", "DEPLOY-ANSIBLE", "R-1110-census"]),
        din("L1-M7", "Product Stories", I, "stories file", "by hand (one load in six months)", "by hand", "replace",
            ["R-1110-census"]),
        dout("L1-T1", "orders", V, "each order as a QuickBooks Estimate; document number from the customer PO",
             "pushed on submit, one try per submit or Re-send (nothing retries on its own); from the third failure each failed try emails the error recipients; held orders are not pushed", ["DOC-QBO", "R-1110-intsettings", "R-1110-settings", "CODE-ORDERS-OUT"]),
        dout("L1-T2", "error emails", V, "import errors and order export errors", "to 1 recipient",
             ["R-1110-settings", "CODE-ERRMAIL"]),
        dout("L1-T3", "reports folder", V, "the QuickBooks catalog file", "left in the client's FTP reports folder daily",
             ["R-1110-intsettings", "DEPLOY-HELM", "KB-FTP"]),
    ],
    "L2": [
        din("L2-M1", "Products", V, "the client's catalog API, with the client's pricing file merged in",
            "SuperCat pull job (X1 catalog import, flat items on)", "daily 04:00 on the job host's clock",
            "delta", ["DEPLOY-ANSIBLE", "CODE-X1-JOB", "R-1110-intsettings", "R-1110-settings", "R-1110-census"],
            "the log shows these loads at about 04:04 UTC every day"),
        din("L2-M2", "Product Stories", V, "the client's catalog API", "SuperCat pull job (X1 catalog import)",
            "daily 04:00 on the job host's clock", "replace", ["DEPLOY-ANSIBLE", "CODE-X1-JOB", "R-1110-census"]),
        din("L2-M3", "Taxonomies", V, "the client's catalog API", "SuperCat pull job (X1 catalog import)",
            "daily 04:00 on the job host's clock", "replace", ["DEPLOY-ANSIBLE", "CODE-X1-JOB", "R-1110-settings"]),
        din("L2-M4", "Inventory", V, "the client's catalog API", "SuperCat pull job (X1 catalog import)",
            "daily 04:00 on the job host's clock", "replace", ["DEPLOY-ANSIBLE", "CODE-X1-JOB", "R-1110-census"]),
        din("L2-M5", "pricing file (org setting)", V, "the client's price list",
            "uploaded by hand as an org setting (by the client's admin or SuperCat); merged into each day's products file",
            "by hand (last upload 2026-11-02)", "rides_products",
            ["R-1110-intsettings", "CODE-X1-JOB", "HS-13985", "HS-14226", "HS-14318"]),
        din("L2-M6", "Customers", V, "the client's customer file", "the client sends the file; it is uploaded by hand",
            "by hand (18 loads in six months)", "replace", ["HS-13910", "HS-13985", "R-1110-census"]),
        din("L2-M7", "Images", I, "pictures", PICS, PICS_WHEN, "add", ["KB-FTP", "DEPLOY-ANSIBLE", "R-1110-census"]),
        din("L2-M8", "Product Image Downloads", V, "a picture sync", "SuperCat (not a file type)",
            "irregular; last on 2026-09-29", "not_a_feed", ["CODE-CDN", "R-1110-census"]),
        dout("L2-T1", "orders", V, "each order to the client's order API", "pushed on submit, one try per submit or Re-send (nothing retries on its own); from the third failure each failed try emails the error recipients; held orders are not pushed", ["DOC-X1", "R-1106-a1_orders", "CODE-ORDERS-OUT"]),
        dout("L2-T2", "error emails", V, "import errors and order export errors", "to 1 recipient",
             ["R-1110-settings", "CODE-ERRMAIL"]),
        dout("L2-T3", "portal history", V, "none yet: order and invoice history was asked for on 2026-11-06",
             "not built", ["HS-15596", "R-1110-census"]),
    ],
    "L3": [
        din("L3-M1", "Products", V, "the client's spreadsheets", "SuperCat builds and loads the file by hand", "by hand",
            "delta", ["HS-15268", "HS-15447", "R-1110-settings", "R-1110-census"]),
        din("L3-M2", "Customers", V, "the client's customer list", "SuperCat loads it by hand", "by hand", "replace",
            ["HS-15282", "HS-15231", "R-1110-census"]),
        din("L3-M3", "Images", V, "the client's shared picture folder", "SuperCat loads them by hand", "by hand", "add",
            ["HS-15447", "R-1110-census"]),
        din("L3-M4", "Inventory", V, "one onboarding export", "SuperCat, once (2026-08-12)", "none (no live feed)",
            "replace", ["K-1110b", "HS-15468", "R-1110-census"]),
        dout("L3-T1", "orders", V, "sales orders to NetSuite", "pushed on submit, one try per submit or Re-send (nothing retries on its own); from the third failure each failed try emails the error recipients; held orders are not pushed; the client's order-type rules apply",
             ["PR-2672", "K-1106", "CODE-ORDERS-OUT"]),
        dout("L3-T2", "error emails", V, "import errors and order export errors", "to nobody (0 recipients)",
             ["R-1110-settings", "CODE-ERRMAIL"]),
    ],
    "L4": [
        din("L4-M1", "Inventory", V, "the client's own system", "the client's data owner (how the file reaches us: NOT "
            "CHECKED; the inbound-email read was refused)", "daily (119 loads on 99 days since 2026-07-14)", "replace",
            ["T-L4-1009", "HS-15492", "R-1110-census"]),
        din("L4-M2", "Products", V, "the client's data and price spreadsheet", "SuperCat builds and loads the file by hand",
            "by hand", "delta_if_clean", ["HS-15583", "HS-14833", "R-1110-settings", "R-1110-census"],
            "the new products importer is off"),
        din("L4-M3", "Product Stories", I, "the client's spreadsheet", "SuperCat by hand", "by hand", "replace",
            ["HS-14833", "R-1110-census"]),
        din("L4-M4", "Customers", I, "the client's customer list", "by hand (3 loads in six months)", "by hand",
            "replace", ["R-1110-census"]),
        din("L4-M5", "Images", V, "the client's picture links", "SuperCat loads them by hand", "by hand", "add",
            ["HS-14833", "R-1110-census"]),
        dout("L4-T1", "orders", V, "orders wait for the client's system to fetch them (Pull); reps don't place orders",
             "the client's pull through the batch order API, if any: at most 100 unexported orders per call, oldest first, "
             "held orders included; the client marks what it took",
             ["R-1110-settings", "CODE-PULL", "KB-BATCH", "T-L4-1009", "CODE-ORDERS-OUT"]),
        dout("L4-T2", "error emails", V, "import errors", "to nobody (0 recipients)", ["R-1110-settings", "CODE-ERRMAIL"]),
    ],
    "L5": [
        din("L5-M1", "Products", V, "Business Central, two ways",
            "two senders of the same file: the client's ERP partner pushes products.csv by SFTP, and SuperCat's X5 "
            "job pulls products and inventory from Business Central",
            "the partner every 2 hours (its words); SuperCat's job at minute 0 of hours 0-16, 19-21 and 23",
            "delta_if_clean", ["HS-14949", "DEPLOY-ANSIBLE", "CODE-X5-JOB", "R-1110-settings", "R-1110-census"],
            "each new file replaces the last (LOCKED 38), so which sender's file is current depends on which loaded last"),
        din("L5-M2", "Inventory", V, "Business Central", "SuperCat's X5 job (whether the partner also sends one: "
            "NOT CHECKED)", "minute 0 of hours 0-16, 19-21 and 23", "replace",
            ["DEPLOY-ANSIBLE", "CODE-X5-JOB", "R-1110-census"]),
        din("L5-M3", "Customers", V, "Business Central", "the client's ERP partner by SFTP; SuperCat's own customer "
            "load is off (its full process is commented out of the schedule)", "about 12 loads a day (2,233 in six months)",
            "replace", ["HS-12941", "HS-13946", "DEPLOY-ANSIBLE", "R-1110-census"]),
        din("L5-M4", "Options", I, "option files", "by hand during setup (May 26 to June 4)", "none since June 4",
            "replace", ["R-1110-census", "R-1110-settings"]),
        din("L5-M5", "Option Groups", I, "option files", "by hand during setup", "none since June 4", "replace",
            ["R-1110-census"]),
        din("L5-M6", "Matrix Options", I, "option files", "by hand during setup", "none since June 4", "replace",
            ["R-1110-census"]),
        din("L5-M7", "Option Images", I, "option pictures", "by hand, once (May 29)", "none since", "add",
            ["R-1110-census"]),
        din("L5-M8", "Images", I, "pictures", PICS, PICS_WHEN, "add", ["KB-FTP", "DEPLOY-ANSIBLE", "R-1110-census"]),
        dout("L5-T1", "orders", V, "each order to Business Central through exporter X5's API", "pushed on submit, one try per submit or Re-send (nothing retries on its own); from the third failure each failed try emails the error recipients; held orders are not pushed",
             ["R-1110-settings", "HS-15293", "CODE-ORDERS-OUT"]),
        dout("L5-T2", "error emails", V, "import errors and order export errors, the ERP partner among them",
             "to 5 recipients", ["R-1110-settings", "CODE-ERRMAIL", "HS-13270"]),
    ],
    "L6": [
        din("L6-M1", "Customers", V, "the client's ERP", "the client's system, one daily bundle of files",
            "daily, about 07:10 UTC (184 of 184 days)", "replace", ["HS-15326", "HS-15591", "R-1110-census"]),
        din("L6-M2", "Inventory", V, "the client's ERP", "the client's system, the same daily bundle",
            "daily, about 07:10 UTC", "replace", ["HS-14067", "R-1110-census"]),
        din("L6-M3", "Portal Orders", V, "the client's ERP", "the client's system, the same daily bundle",
            "daily, about 07:10 UTC", "replace_unless_delta", ["R-1110-settings", "R-1110-census"]),
        din("L6-M4", "Portal Invoices", V, "the client's ERP", "the client's system, the same daily bundle",
            "daily, about 07:10 UTC", "replace_unless_delta", ["R-1110-settings", "R-1110-census"]),
        din("L6-M5", "Sales Data", V, "the client's ERP", "the client's system, the same daily bundle",
            "daily, about 07:10 UTC", "replace", ["R-1110-census", "R-1110-ledger"]),
        din("L6-M6", "Products", V, "the client's products file", "the client", "225 loads on 88 days in six months",
            "delta_if_clean", ["HS-14067", "R-1110-settings", "R-1110-census"]),
        din("L6-M7", "Product Stories", I, "stories file", "the client", "irregular", "replace", ["R-1110-census"]),
        din("L6-M8", "Images", I, "pictures", PICS, PICS_WHEN, "add", ["KB-FTP", "R-1110-census"]),
        dout("L6-T1", "orders", V, "no order export of any kind (export type blank: neither push nor pull)",
             "orders reach the client only as order emails (Inferred from the setting)", ["R-1110-settings", "HS-15595"]),
        dout("L6-T2", "error emails", V, "import errors", "to 4 recipients", ["R-1110-settings", "CODE-ERRMAIL", "HS-14067"]),
    ],
}


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def write_sources(srcs: dict) -> str:
    rows = [f"    {_j(k)}: {_j(v)}" for k, v in srcs["sources"].items()]
    return "{\n  \"rule\": " + _j(srcs["rule"]) + ",\n  \"sources\": {\n" + ",\n".join(rows) + "\n  }\n}\n"


def write_record(rec: dict) -> str:
    head = [f"  {_j(k)}: {_j(v)}" for k, v in rec.items() if k != "lines"]
    lines = ",\n".join(f"    {_j(x)}" for x in rec["lines"])
    return "{\n" + ",\n".join(head) + ",\n  \"lines\": [\n" + lines + "\n  ]\n}\n"


def main() -> int:
    sp = CTX / "SOURCES.json"
    srcs = json.loads(sp.read_text(encoding="utf-8"))
    for sid, (kind, what) in SOURCES.items():
        srcs["sources"][sid] = {"kind": kind, "what": what}
    sp.write_text(write_sources(srcs), encoding="utf-8")
    for code, lines in MAPS.items():
        p = CTX / f"{code}.json"
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec["lines"] = [x for x in rec["lines"] if x["section"] not in ("data_in", "data_out")] + lines
        p.write_text(write_record(rec), encoding="utf-8")
        print(code, len(lines), "map lines")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
