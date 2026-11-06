<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-11 · Customers the client sent that did not load

**Serves.** The wipe guard (POV order of work, item 1); F21's open "flag missing customers" (Confluence runbook) and
HelpScout #15344 (F21, 2026-10-14: "I have also noticed that there are missing customers in the system"). Kylor
2026-11-03: start from loads that refused rows at orgs whose imports fail, not from a diff. **Blast radius:** every
refused customer is off every rep's iPad, and orders for it cannot be written or pushed, until a file loads it; a file
whose every row is refused leaves the org with no customers.

**Situation.** A customers load skips each row that fails a check and, unless the file is refused whole (a required
column missing, more than 1,000 refused rows, an over-long line, or any exception), deletes the org's customers and copies in what got through: a full replace with no floor (Verified, supercat_server
`314cafcf0`, `Importer::CustomerImporter.import`). Nobody is told unless they read the import log. F51 (Business
Central, every 2 hours) had one customer off the iPad for 2.6 days; F53 and F54 loaded onboarding files that kept zero
customers with no fatal.

**Identity and context.** One org; customers loads in 90 days (fatal, refused-row and warning lines per load, counted
server-side on the customers block); the refused lines of the latest accepted load; customers now. A file may carry
several rows per customer (ship-tos): count customers when the lines name them (F53: 508 rows, 363 customers), else rows.

**Permitted reads.** `rules/bc_do_11_customers_refused.py` LIVE_SQL_LOADS, LIVE_SQL_LATEST, LIVE_SQL_COUNT, one org each.

**Desired judgment.** The latest accepted load decides. Refused customers half or more of those sent (refused plus
customers now): client card at once. Fewer: client card once the refusals have held 24 hours across loads; before that
NOT CHECKED, support only. Each refusal in plain words with what to correct. No refused row: nothing to report, support
only, with earlier refusal runs and files refused whole in the note. A file refused whole changes nothing (A2's case).

**Forbidden.** Flagging a customer left out of a file (a diff; can be on purpose); calling a whole-file refusal a wipe;
counting rows as customers when the lines name customers; "deleted", "wiped", "error", "fatal", "rejected"; a fix
claimed; a cause; internal names.

**Golden cases.** BC-DO-11-failure (F51 real, as of Oct 26: one customer refused since Oct 23 22:33), BC-DO-11-wipe
(F53 real: every row refused, 363 customers), BC-DO-11-wipe-price (F54 real: 389 rows, one price code),
BC-DO-11-fresh (F51 real, under 24 hours: NOT CHECKED), BC-DO-11-recovered (F51 real, Nov 3), BC-DO-11-counterexample
(F51 real: last file refused whole), BC-DO-11-loaded-soon (F22 real: refused, loaded 2 minutes later),
BC-DO-11-clean (F21 real); 15 trips (UTC timestamps on the card and vague steps, from Kylor's read of v0.1; a diff flagged, a whole-file refusal as a wipe, rows as customers, a refusal
corrected at once flagged, a fresh refusal to the client, two misses, "deleted", "error", a fix claimed, cause,
internal words, no count). **Missing:** each load's row count (the health record); customer counts at past moments
(the as-of fixtures use the Nov 3 count or 0 from the code, and say so); products (next: an upsert that retires every product the file leaves out, not a full replace;
`product_importer.rb:81, 112` at `3b499ac27`).

**Hard failures.** A diff flagged as refused (R1; R5). Every row refused called all good (R5). A whole-file refusal
called a wipe (R3).

**Datasets.** Accuracy, Journey, Orgs (feeds that load many times a day; onboarding loads).
