# Connector health (BC-DO-09): what the code and the first reads say

Written 2026-11-03, after Kylor's read of card v2 ("we're focusing on the wrong things"; "all of this needs to be
validated before we keep making assumptions"). Orgs are pseudonyms (key private). Every claim is Verified (source) or
Inferred. Built since: A1 v0.3 (`../evals/RESULT_v0.17.md`) and FS1 v0.1 (`../evals/RESULT_v0.18.md`).

## What a connector leaves in the database (Verified, supercat_server `e9ef59a`)

- **In.** A connector run (QuickBooks, X1, X3, and the others under `CronTask.run_*`) downloads from the client's
  system, builds the standard import files and publishes them into the normal import. Success pings Dead Man's Snitch
  (`Snitcher.snitch`, external); failure goes to Rollbar and raises. The schedule is the import host's crontab, not in
  the repo. **The only trace in Postgres is the `import_events` row for each file the run produced.** So "the connector
  stopped" and "the feed stopped" are the same check: a file type that arrived on a rhythm and has not. No secret is
  needed, and none is read. (Connector settings are encrypted inside `organizations.properties`; a read may test that a
  key exists, never select it.)
- **Out.** The exporter sets `is_exported` and `num_failures`/`export_errors`; there is no export timestamp. A1 counts
  orders with a failed send. **A1 cannot see an order that sits unsent with no failure recorded**; one exists (below).
- **Which order types go out.** One per-org setting, `skip_nonconfirmed_orders` (`OrderExporting.export_order?`); no
  per-type list, and the NetSuite exporter has no type filter. 5 of 18 active push orgs have it on.

## First reads (one org each, 2026-11-03; private `raw/live_2026-11-03/feed_287.json`, `connectors_2026-11-03.json`)

**Correction (same day, `../evals/RESULT_v0.19.md`):** the "files in" column below read only the first file of each
import row and undercounts. Every block re-read: F28 has five daily files, all missing Oct 1 and 2; F44 has eight daily
files, and its Sep 12 to 14 fatal lines were in Portal Invoices (the SERV-2482 wave, recovered Sep 15), not Products.

| Org | Connector | Files in (90 days) | Orders out (30 days) |
|---|---|---|---|
| F28 | X1 | Products nightly at about 04:04; **no files at all on Oct 1 and Oct 2** (Sep 30 04:04 to Oct 3 04:05, 72 h), then back; no fatal runs | 28 sent, 27 reached the ERP, 1 failed |
| F48 | QuickBooks | Customers, Inventory, Portal Orders near daily since about Oct 20 (live mid-October); Portal Orders missed Oct 29 | 176 sent, 174 reached the ERP; 1 failed ("Customer number is required", $8,800); **1 waiting since Oct 8 with no failure recorded** ($284.50, no customer number) |
| F44 | X3 | Products about 9 runs a day, 91 of 91 days; fatal runs on Aug 17 and Sep 12 to 14 | 392 sent, 372 reached the ERP; **20 failed, $301,014**: 18 ($272,712) "Customer number is blank. This means the customer is an iPad-created customer."; 2 ($28,302) an HTTP error from the ERP. 19 of 20 are Quotes written Oct 16 to 21 (a trade-show week, Inferred from dates); the ERP takes Quotes (others were exported) |
| F22 | NetSuite | No files since Oct 12; none from the connector (it is orders out only) | 31 sent, 31 reached the ERP |

## What this changes

1. **The highest-value connector check is orders out, by error class**, not credential or cron state. At F44 one class
   (customers created on the iPad) holds $272,712 of market orders; the fix is the client's (create or match the
   customer in their ERP), then a resend. This is the kind of card Kylor asked for: concrete, a decision or action only
   the client can take, and what we do after. It extends A1 (sentence in code today) rather than adding a contract.
   Related: SERV-2489 (iPad-created customers are promoted by the server; the gap is admin visibility).
2. **A new class A1 misses:** an order waiting more than a day with no failure recorded (F48, since Oct 8). Why the
   exporter did not try or did not record it is not visible (Inferred either way); support note only until explained.
3. **"The feed stopped"** is measurable per file type from history: F28's two missing nights are a real golden pair
   (frozen at Oct 2 mid-morning: alert; today: silent). The rhythm must be learned per file type (nightly, many a day,
   occasional); occasional types (manual uploads) are never "stopped". F22's quiet feed is NOT CHECKED, not stopped.
4. Fatal runs at F44 (Sep 12 to 14): read; Portal Invoices in the SERV-2482 wave, recovered Sep 15. Nothing new.

## Proposed order (cases first)

1. **A1 v0.3 on card v2:** classes by error text (customer created on the iPad; customer number required; ERP
   unreachable; other), one card per class with the orders named, the client's action, and what SuperCat does after
   (resend). Pair: F44 (failure, real read), F22 (silent counterexample), F48 (both classes, plus the waiting-no-failure
   order to the support note). Audience: client for the customer classes; support for ERP errors until they repeat.
2. **Feed stopped:** pair from F28 (Oct 2 frozen alert, today silent); counterexample on an occasional file type.
3. Business Central's org is not identified yet (not among the push orgs); one read when it is needed.

Pseudonym note: the private key gives this org both F17 (images, 2026-10-30) and F44 (L4 list); this file uses F44.
