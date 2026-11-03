# Data ops golden set: result v0.18

**Date:** 2026-11-03. **Results:** `PASS (133/133)` (43 pass, 90 trip); rule output `PASS (32/32)`. v0.17 kept in `history/`.

## What changed: the feed stopped (BC-DO-09, rule FS1 v0.1, `rules/bc_do_09_feed_stopped.py`)

From `plan/CONNECTOR_HEALTH.md`: a connector's only trace in Postgres is the `import_events` row of each file it
produces, so a stopped connector, a stopped FTP feed and a stopped scheduled upload are one check.

- A file type is watched when it loaded (no fatal line) on at least 24 of the 28 days before its last run; its usual
  time is the median first run of those days. A day is missed once that time plus 3 hours passes with no run. Flagged
  at **two missed days in a row**; one missed day is "a day late, nothing to do yet".
- Irregular file types (by-hand uploads, occasional files) are never called stopped; they are named as not watched.
  No daily file type: NOT CHECKED.
- **Support only**: a missed connector run is SuperCat's to chase. The card names what did not arrive and since when,
  never a cause ("down", "expired"); the support note lists what was not checked (crontab, snitch, Rollbar, FTP).
- It reads only the first clean run per day per file type; runs after `as_of` are ignored, so one real fixture is
  judged at several times.

## Cases (real reads, 2026-11-03)

| Case | Judged at | Shows |
|---|---|---|
| `BC-DO-09-failure` | F28, Oct 2 10:00 | Products and Images (daily for 28 of 28 days) last loaded Sep 30; Oct 1 and Oct 2 missed; Customers loaded Oct 1, so imports ran |
| `BC-DO-09-one-night` | F28, Oct 1 10:00 | one missed night: silent, "a day late" |
| `BC-DO-09-counterexample` | F28, Nov 3 | every daily file loaded: silent |
| `BC-DO-09-no-daily` | F22, Nov 3 | files uploaded by hand on irregular days: NOT CHECKED |

Trips: a cause ("credentials expired"), one night flagged, an irregular file flagged, shown to the client, no count.
Found while building: the case's ban on "down" matched "Product Image Downloads" (the substring trap); anchored.

Live: two run records (F28 silent, F22 not checked). One read (F28's first run per day, 90 days).
