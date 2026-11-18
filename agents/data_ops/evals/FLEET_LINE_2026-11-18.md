# The fleet line, 2026-11-18: counts and method

Run by the import-account builder on Kylor's yes of 2026-11-18 (`evals/FLEET_LINE_DESIGN.md`). Counts only. Nothing
here names a client or an org id; the per-client lines and the proposed pages are private
(`reports/fleet_line_2026-11-18.md`, `reports/fleet_lines_2026-11-18.json`; reads under `raw/live_2026-11-18/fleet/`).
Every number is **Verified** from the saved reads unless marked Inferred. A fleet line is a pointer, never a finding:
nothing on it is "Known", since most clients have no context record.

## The reads

- **93 reads, one per active client** (supercat-4.0 `ttfv/active_orgs.csv`), each through `rules/read_guard.py`
  (one org, SELECT only, a LIMIT, a date window), saved with its receipt. `rules/fleet_line.py` holds the SQL.
- **One statement per client, not three.** The design's three reads (the import log's counts per file kind over 90
  days; orders over 30 days with the client's settings; orders sent from an iPad over 10 days against what eCat saved)
  ran as three parts of one statement. 279 calls would have spent most of the builder's token budget on SQL text. What
  each part counts is unchanged; the cost is that a timeout takes the whole line. One client timed out once and came back
  on the second try; none is NOT CHECKED. Five clients were also read the three-read way while the SQL was tested; those
  results are not used.
- Export type is read as a class only (push, pull or blank), never its name.

## The lines

| Status | Clients |
|---|---|
| All flowing | 31 |
| Needs a look | 32 |
| Nothing came in for 90 days (no import, no order) | 30 |
| Not checked | 0 |
| **Total** | **93** |

What the 32 "needs a look" lines name (a client can have several): customers left out in the latest update, 17; orders
stuck after a failed try, 8; a file kind turned down whole with no good one within a day (products, stories, sales,
territories, riser prices, portal orders), 9; orders sent from an iPad not saved in eCat, 3; error emails to no one
while a file comes in daily, 3; a daily file with nothing in the last 2 days, 1.

## Platform lines (the same file kind refused whole at 3 or more clients on one day)

- **Portal invoices refused whole on September 11, 12 and 13** (18, 29 and 23 clients; 34 clients in all). Said once
  here and taken off each client's line.
- **Products refused whole on September 10** at 3 clients.
No daily file kind was missing at 3 or more clients on the read day.

## Limits

- "Daily" is a file kind that came in on 80% or more of the last 90 days (the design). A client live for less than 72
  days reads as by hand, and a daily feed that stopped a few days ago at just under 80% isn't raised (one client).
- Dates are the server's (UTC). Products shrinking, pictures, message text and anything inside an ERP are not read.
- A customers count is refused lines (a customer or one of its ship-tos), never customers.
- "FTP-only" for the proposed pages is Inferred from the export class and the counts and is confirmed on each client's
  own page first.

## What it picked

About eight clients unlike the six, for full pages on Kylor's yes (none read): spread across push, pull and blank export,
three of them FTP-only (Inferred), with nightly, by-hand, picture-heavy and irregular rhythms. Named privately.
