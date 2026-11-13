# The fleet line: one line per active client (design, step 5b item 7)

Written 2026-11-13 by the import-account builder (`plan/tasks/IMPORT_ACCOUNT.md` section 1 item 7). Kylor, 2026-11-13:
"are we too narrow in only using a few clients". The six full pages lean toward messy integrations because they were
picked from tickets and the research board. The fleet line looks at every active client and picks which ones get a
full page next. **No read below has run.** Each waits on Kylor's yes. Counts only. No client is named here, and the
per-client rows stay in the private folder, as the Nov 2 fleet count did (`evals/FLEET_COUNT_2026-11-02.md`).

## What one line says

One line per active client (93 in supercat-4.0 `ttfv/active_orgs.csv`), in the import account's words:

- **All flowing:** every file kind it sends came in on its usual days, and none was turned down whole without a good
  one following within a day. No customers file left customers out in its latest update. No order since go-live is
  stuck, and every order sent from an iPad is saved.
- **Otherwise, how many files need a look and which:** for example, "2 files need a look: customers (12 left out in the
  latest file), orders (3 stuck)". The words and status set are the import account's (`rules/import_account.py`).
- **A platform line instead of many:** when the same file kind misses a day, or is turned down whole, at 3 or more
  clients on the same day, that is one line about the platform. It is not one line per client (charter, steps for any
  finding, step 3). The board's Nov 2 stuck-job outage would have shown this way.

What stays quiet, exactly as on the full pages: inventory lines for items that aren't products in eCat (LOCKED 44);
sales-history lines for codes eCat doesn't have (LOCKED 47(c)); columns eCat doesn't use.

The line picks the next full pages: clients ranked by files needing a look, then two plain FTP-only clients. The task
note asks for those two because none of the six is one. "FTP-only" here means no order push (export type blank or
Pull) and no SuperCat pull job in the import messages. That second part is Inferred from the counts and is confirmed
on the client's own page before any line about it is trusted.

## How each line is judged (counts only; no context record exists for most clients)

| File or order kind | Usual rhythm (from the counts) | Needs a look when |
|---|---|---|
| Any file kind | Daily if it came in on 80% or more of the last 90 days; otherwise by hand | Daily: the last 2 days missed. By hand: never a look on rhythm alone |
| Any file kind | — | A whole-file refusal (a fatal message) with no good update of that kind within a day |
| Customers | — | Refused lines in its latest update (each refused line is a customer, or a ship-to of one, left out) |
| Products | — | A fall of a tenth or more in products after an update (needs the products count per day: NOT CHECKED in these reads; listed as a gap) |
| Orders (push clients) | — | Any order since the client's first push in the window that is still unsent after a failed try, more than a day old |
| Orders (all) | — | Orders sent from an iPad that aren't saved in eCat (the audit log against orders) |
| Error emails | — | No one set while a file kind is daily (the orchestrator's Stop 1 ruling 3) |

Without a context record, nothing is "Known" on a fleet line. A client that gets a full page gets its record and its
tickets read first (LOCKED 49(c)). So the fleet line is a pointer, never a finding about a client.

## The reads (for Kylor's yes; none run)

**Recommended: three counts-only reads per client, each through `rules/read_guard.py`, one org per read.** That keeps
bar condition 4 ("one org per read, enforced in code"). It is 279 reads over the 93 ids. Each is SELECT only, with a
LIMIT and a date window, and each returns counts, never a name, item or customer. Run in one approved batch and saved
privately (`raw/fleet_<date>/<read>_<org id>.json`).

1. **fleet_loads** (per client, per file kind, per day, 90 days): updates, whole-file refusals, refused lines,
   warnings. The import log's counts, the same split as the saved `ledger_counts` read, with no text:
   ```sql
   WITH e AS (SELECT id, created_at, data FROM import_events
              WHERE organization_id = :org AND created_at >= :from AND created_at < :to
              ORDER BY created_at DESC LIMIT 20000),
   b AS (SELECT e.created_at::date AS day, x.n AS block_no, x.blk
         FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n))
   SELECT day, split_part(blk, chr(10), 1) AS feed, count(*) AS updates,
          count(*) FILTER (WHERE blk LIKE '%:fatal%') AS whole_refused,
          sum((length(blk) - length(replace(blk, ':error', ''))) / 6) AS refused_lines,
          sum((length(blk) - length(replace(blk, ':warning', ''))) / 8) AS warnings
   FROM b WHERE block_no > 1 GROUP BY day, feed ORDER BY day, feed LIMIT 5000
   ```
   The warnings column can't tell a quiet line from a loud one without the text. Only refused lines and whole
   refusals raise a fleet line; warnings are listed, never raised.
2. **fleet_orders** (per client, 30 days): submitted, sent to the ERP, failed and still unsent (over a day old), and
   orders the iPads sent that aren't saved. It is the saved `a1_orders` and `ot6_sent` reads with counts only, and
   they are the reads the rerun already ran on six clients. On the busiest client the "sent and not saved" part timed
   out at 30 seconds (L5, Nov 11). It is split out as read 2b with a 10-day window, so a timeout costs one count and
   not the line.
3. **fleet_settings** (per client, now): export type class (push, Pull, blank: never its name), the number of
   error-email recipients and whether skip non-confirmed orders is on. This is the saved `recipients` read without
   the order email counts.

**The alternative, for comparison: one read across all 93 ids per kind (3 reads), as on Nov 2.** It is faster and
fewer approvals. But it is a read across clients. The Nov 2 count had Kylor's explicit yes as "the one approved read
across orgs", and it hit its LIMIT and missed 35 clients. Not recommended: it breaks bar condition 4, and a
partial scan can't say "all flowing" for a client it didn't reach.

## What it costs and what it leaves out

- **Cost:** 279 read calls. Every saved read on the six took under 30 seconds except the one timeout. The
  builder adds `collect_fleet()` to `rules/import_account.py`; the line rules above are about 150 lines and tests.
- **Left out:** products count per day (a catalog shrinking isn't seen; the products read per day would make it 372
  reads), pictures, the text of any message (so no "why" on a fleet line), orders still on an iPad, and anything
  inside an ERP.
- **Where it shows:** a private page with the 93 lines, ranked, plus the platform lines. In the repo, only the counts
  of lines by status, as in `FLEET_COUNT_2026-11-02.md`.
