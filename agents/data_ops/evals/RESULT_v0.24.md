# Data ops golden set: result v0.24

**Date:** 2026-11-03. **Results:** `PASS (188/188)` (60 pass, 128 trip); rule output `PASS (49/49)`. v0.23 kept in
`history/`.

## What changed: CR1 v0.1, BC-DO-11 (customers the client sent that did not load)

**Where it started.** The task note named F21's full-replace customers import. Stop 1 read F21: two clean loads in 90
days, 277 customers, nothing refused. The file diff Kylor suggested showed no load dropped anyone; the 11 live accounts
F21's ERP export lacks are kept by hand. F21's ticket #15344 (2026-10-14) asks to compare the ERP list with eCat: that
is drift against the ERP, not an import failure.

**Kylor's challenge (2026-11-03):** why F21, with clean imports? Look at orgs whose imports fail, and at what a
refused, warned or fatal customers load looks like (his onboarding loads), not at a diff: a customer left out of a file
can be on purpose.

**Reads (2026-11-03, SELECT only):** a fleet count of customers and products loads with fatal, refused-row or warning
lines over 30 days (one grouped read, Kylor's yes; a 90-day version timed out); then one org each: F51's customers
loads (30 days, counted server-side on the customers block), F22, F15, F53 and F54's loads, F53's and F54's refused
lines in full, customer counts. 21 reads in all, two of them reruns after a mistake in my SQL. Raw:
private `raw/live_2026-11-03/wipe_guard/`.

**What a customers load does** (Verified, supercat_server `314cafcf0`, `Importer::CustomerImporter`):

| Load | Real example | Customers after |
|---|---|---|
| Fatal (a required column missing) | F51 x12 (address columns), F53 Apr 5 and Apr 18 | Unchanged: refused before anything is deleted |
| Every row refused, no fatal | F53 Apr 18 (508 rows, 363 customers, country 'USA'); F54 Apr 27 (389 rows, price code 'net') | **Zero**: the list is deleted and nothing is copied in |
| Some rows refused | F51 Oct 23 to 26 (one customer, last name over 25 characters, 33 loads); F22 Sep 16 (4 rows, loaded 2 minutes later) | Those customers are off the iPad until a file loads them |

**The rule (CR1 v0.1).** The latest accepted load decides. Refused customers half or more of those sent: client card
at once (the wipe guard). Fewer: client card once the refusals have held 24 hours; before that NOT CHECKED, support
only. No refused row: nothing to report, support only, with earlier refusal runs and whole-file refusals in the note.
Customers are counted as customers when the lines name them (F53: 508 rows are 363 customers), else as rows. Each
refusal is said in plain words with what to correct.

**Cases.** 8 pass (all real timelines; the as-of cases say which count stood in), 13 trips. The build caught one gap
of its own: the first "What we checked" line had counts but no "N of M"; the invariant assertion failed 5 cases until
the line said "252 of 259 customers loads ... loaded".

**Not checked.** Each load's row count (the import log keeps refused lines only; the health record will store
counts); customer counts at past moments; products, which load the same way (next, same shape).
