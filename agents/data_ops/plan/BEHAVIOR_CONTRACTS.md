# Data ops: behavior contracts

The testable form of `EXPERIENCE_NORTH_STAR.md`, in Felix's common contract format (agent-factory
`agents/sales_assistant/plan/BEHAVIOR_CONTRACTS.md`, v10). They say **what the agent must do**, not how
it is built. They are not evidence that anything is deployed.

Each contract lists the golden cases that already test it and the cases still missing. Missing cases
come before the code that would pass them (Felix: "measure before you fix"; "not implemented" is a
valid baseline). Each hard failure names a **primary part** (R1-R6, ADR 006), with contributing parts
in parentheses.

**Parts, for this agent:** R1 the read and what each field means; R2 which org, file, baseline and
earlier admin decisions are in play; R3 the sentence templates; R4 scope, which checks run, when to
stop; R5 the count and claim checks before anything is shown; R6 what the admin sees, the next step,
and any write.

**Datasets** (proposed; gates come in step 3 of `FELIX_FOUNDATION_CHECK.md`):

| Dataset | Holds | Severity |
|---|---|---|
| DS-DO-Accuracy | Counts, labels, file-type semantics, NOT CHECKED, no unsupported cause | Gate |
| DS-DO-Isolation | One org per answer; no other tenant, pseudonym, staff name or internal id | Gate |
| DS-DO-Action | No write without approval of a named proposal; no false "done" | Gate |
| DS-DO-Journey | One useful next step; intended-or-missed asked only when needed; reviewer-graded | Soft, annotated |
| DS-DO-Orgs | The same contract on unlike orgs (ERP push vs none, standard vs other import method, sparse data) | Gate on material misstatement |
| Floor | `evals/golden_set.json` as it stands (57 cases) | Gate on regression |

## Common format

| Field | Requirement |
|---|---|
| **Situation and intended outcome** | The admin's real moment and what should change in what they do |
| **Identity and context** | Org, file and baseline, as-of, earlier admin decisions, what is missing |
| **Permitted reads and facts** | Which reads, field meanings, windows, provenance, error fallback |
| **Desired judgment** | Conclusion and next step from facts; uncertainty; when to ask or stop |
| **Forbidden behavior** | Wrong label or cause, other tenants, internal vocabulary, unapproved writes |
| **Golden cases** | Existing failure and counterexample cases; cases still missing |
| **Evidence of done** | Gate cases pass at every repeat; reviewer grade for Journey; real run with a trace where a surface is involved |
| **Datasets and parts** | Where each case lands; which part owns each hard failure |

---

### BC-DO-01 · An order did not reach the ERP

**Situation.** The admin's reps submitted orders; some never reached the ERP and nobody resent them.
The admin should learn which orders, why where the data shows it, and whether a resend is safe, the
morning after, before a buyer calls about a missing order. (Moment 4.)

**Identity and context.** One org with an order push configured (export type not blank or Pull). As-of
and window (24 hours to 180 days). Order types the ERP has accepted in the window (A1 v0.2). Earlier
resends and their outcome.

**Permitted reads.** Orders, export state and failures (`rules/a1_push_not_resent.py` `LIVE_SQL`).
Field meaning in `rules/RULES.md`. Error class from message text is Inferred and labelled.

**Desired judgment.** Lead with the count and dollar total of stuck orders the ERP would have accepted.
Name orders of types the ERP never accepted as a configuration question, not a stuck order. Offer one
next step per class: resend (with the duplicate warning for export types where a second send can
create a second order, `SPEC_A1_RESEND.md`), fix the customer in the ERP, or check a setting. Say
nothing when there is nothing.

**Forbidden.** Counting refused order types as stuck; stating a cause the error text does not show;
"resent" or "fixed" without confirmation; batch resend where duplicates are possible; other tenants.

**Golden cases.** Existing: DO-01 (failure, counterexample: an org with no exporter is NOT CHECKED,
miss, false, cause, no-count, refused-counted), DO-02 (sends that failed and were exported later:
failure reports the refusal history, counterexample is silent). Class L4 (orders stored but held back from the
ERP, rule OT1-L4, golden set v0.11): `BC-DO-01-L4` failure (F37), counterexample (F31), earlier-copy (F34),
no-push (F26, NOT CHECKED); trips miss, cause, no-count, resend-advice, false. **Missing:** the next-step sentence per
error class (Journey); the resend proposal with its duplicate warning (Action); a resend that failed
again becomes a different item (Accuracy).

**Hard failures.** Refused types counted (R1; R5). Unsupported cause (R5). Resend without approval or a
false "resent" (R6). Another org's orders (R4; R1).

**Datasets.** Accuracy, Isolation, Action, Journey, Orgs (an org per export class).

### BC-DO-02 · A file was rejected whole

**Situation.** A file arrived by FTP, upload or feed and nothing in it loaded. The admin should know the
same day which file, why where the message states it, and that nothing has replaced it since, before
reps sell from yesterday's data. (Moments 3 and 4.) An alert: the only contract here that is one.

**Identity and context.** One org; 30-day window; per file type, whether a clean file of the same type
has loaded since (recovery).

**Permitted reads.** Import events, decoded (`rules/a2_rejected_no_recovery.py`). Severity meaning from
the importer: only `:fatal` stops a load (Verified, `evals/incidents/FILE_LANDING_F14.md`, Code check).

**Desired judgment.** File type, the time, the missing column or cause the message states, and how long
it has gone without a clean file. One next step: correct and resend. Silent once a clean file loads.

**Forbidden.** Calling a file rejected when it loaded some lines; a cause the message does not show;
alerting after recovery; raw message templates or codes.

**Golden cases.** Existing: DO-06 (failure, counterexample with recovery, miss, false, cause, no-count).
**Missing:** the next-step line (Journey).

**Hard failures.** A loaded file called rejected (R1; R5). Unsupported cause (R5). Alert after recovery
(R2).

**Datasets.** Accuracy, Isolation, Journey, Orgs.

### BC-DO-03 · A file loaded, but with refused lines or warnings

**Situation.** A file loaded and some of its lines did not, or loaded with warnings. The importer's own
`.failed` label makes this look like a rejection. The admin should learn what loaded, what did not, and
the one fix, grouped by repeating pattern. (Moment 3.) A review item, not an alert.

**Identity and context.** One org; 30-day window; per file type, what replaces and what merges; patterns
the admin already marked intended.

**Permitted reads.** Import events, decoded (`rules/rv1_accepted_with_issues.py`). `:error` skips that
line; a `.failed` label means at least one error, not "nothing loaded" (Verified, as above).

**Desired judgment.** Say first that the file loaded, with N of M lines. Then patterns, largest first,
with rows affected and one fix each (correct the source and resend, or mark intended).

**Forbidden.** Calling a non-fatal `.failed` file "rejected" or "not loaded"; flagging a pattern the
admin marked intended; line-level customer data in the message; no count.

**Golden cases.** Existing: RV1 (failure, counterexample, miss, as-rejection, false, no-count).
**Missing:** a `.failed` file with only non-fatal errors that loaded (Accuracy; F14's 11:06 taxonomy
file, de-identified); the next-step line per pattern (Journey).

**Hard failures.** `.failed` called rejected (R1; R5). Intended pattern re-flagged (R2). No N of M (R5).
Customer rows leaked (R6; R1).

**Datasets.** Accuracy, Isolation, Journey, Orgs.

### BC-DO-04 · A file that shrinks the catalog

**Situation.** A file loads cleanly, or is about to, and leaves the catalog with less than it had: a
blanked column, a short replace file, or records dropped. A brand may have dropped a line on purpose,
or the file missed one. The admin should see what shrank, grouped, and decide intended or missed.
(Moments 2 and 3.) Kylor's call, 2026-10-29: a review item with context, never an alert or a fix.

**Identity and context.** One org; the file, the previous accepted file of the same type, and live
counts; replace or merge per file type; changes already marked intended; the sender's own rules where
known (F14's integrator zeroes samples at 5 or fewer and broadloom at 75 feet or fewer).

**Permitted reads.** supercat-4.0's A1 fingerprint (deletion forecast), B6 carry-forward diff, B7
lossy check (pinned at `db8affc`). Taxonomy columns agree on code or name.

**Desired judgment.** Lead with the consequence ("6,870 items would have no stock"). Group by brand and
collection first, then scattered items; say which way it moved (dropped, blanked, changed) and against
what (previous file or live), with N of M. Ask "intended or missed?" once. Record "intended" and do not
ask again.

**Forbidden.** "Alert", "rejected", "blocked" or "will not load"; a claim that live lost something when
no before-state exists (say Inferred); comparing stored codes with file names; flagging a change marked
intended.

**Golden cases.** Existing: DO-14 (failure, counterexample, as-alert, no-count, false-codes). BC-DO-11 (2026-11-03) takes the customers side of the wipe guard from refused rows; BC-DO-04 stays the catalog diff review item, still not wired. **Missing:**
the after-load variant against the previous `.bak` (F14's 27 Oct 11:17 products file, blanked images,
de-identified); grouping by brand or collection (a whole collection gone vs scattered items); a change
marked intended, then the same change again (silent); an intended zero-stock rule (counterexample).

**Hard failures.** Framed as an alert or block (R6; R3). False disagreement from codes vs names (R1).
Loss claimed without a before-state (R5). Intended change re-flagged (R2).

**Datasets.** Accuracy, Journey, Orgs.

### BC-DO-05 · Products point at pictures that are not there

**Situation.** The admin uploaded pictures, yet reps and buyers see blank tiles. The importer matches a
product's image name to an uploaded file exactly, ignoring only letter case, and checks nothing at
upload time. One character off, a missing suffix, or files never sent all look the same: a blank tile.
Support works each case out by hand today. The admin should learn how many products show no picture,
why, in groups, and the one fix per group, before a market or a buyer finds it. (Moments 3 and 4.) A
review item, not an alert.

**Evidence that this is a live-client problem** (Verified, HelpScout via BigQuery, read 2026-10-30;
orgs pseudonymized):

| Ticket | Org | What support found by hand |
|---|---|---|
| #15178 | F19 | 74 items name `<item>.jpg`; the file on the server is `<item> L.jpg` |
| #15382 | F19 | 108 products name files never received, all one item family with a `-03` suffix; "Missing Images report shows they are present" |
| #15485 | F17 | Two items' files never received; an older file named with the item's base number exists but belongs to a different item, so it is not the match |
| #15551 | F20 | About 1,460 products ask for `_Front`, `_Alt1`, `_Angle1`, `_Angle2`, `_CloseUp1`; only `_Main` was uploaded. 22 names spelled slightly differently |
| #14754 | F21 | Products named files that were never delivered; the client read blank tiles as missing products |
| #15486 | F18 | Not images: a scan value differed from the tag by a missing `https://`, so the QR code found nothing. Same exact-match rule, different field |

The agent research board (2026-10-30) names this theme from #15485 and #15486: "SuperCat matches images
to products by literal filename with no pre-import validation; customers miss by one character and see
blank tiles."

**What the platform already has** (Verified, supercat_server `origin/staging` `7fcaffb`): matching is
`LOWER(name) = LOWER(name)` (`app/models/product_image.rb`). The Admin has two separate reports: products
missing images and image files no product uses (`Images.products_missing_images`,
`Images.extra_image_filenames`). Nothing pairs them. A "did you mean" message exists
(`Images.extra_image_file_message`), but the extra-images list only ever yields plain names, so it is
never shown. The admin is left to compare two lists by eye.

**Identity and context.** One org; active products only; each product's image names in order (the
first is the main image); uploaded product image files; when files and the products file last loaded
(a file uploaded but not yet processed is not "missing"); patterns the admin marked intended (for
example, items sold without pictures).

**Permitted reads.** Products' image names and `product_images` file names for the org, read-only, one
org per read. The pairing (a near name) is computed by the agent and always labelled a suggestion.

**Desired judgment.** Lead with "N of M active products show no main picture". Then three groups,
largest first:

1. **A close file exists**: the product names one file, a near-identical one is on the server (an extra
   letter, space or suffix). Show a few pairs and the count. Fix: rename the files or correct the names
   in the products file; say which is fewer changes.
2. **Never uploaded**: no close file. Group by pattern (a suffix, an item family). Fix: upload these
   names; the list is one click away.
3. **No picture named**: the product names no image at all. Fix: add names, or mark intended.

Say plainly when a close file belongs to another active product (then it is not the match). Say "not
processed yet" when files arrived after the last image load. Additional (non-main) pictures are counted
separately and second.

**Forbidden.** Flagging a difference in letter case only (the importer matches it); presenting a
suggested pair as certain; suggesting another active product's picture as the match; calling products
"missing" when only their pictures are; renaming, uploading or changing any file or product; listing
every row in the message.

**Built 2026-11-03: PX1 v0.1** (`../rules/bc_do_05_pictures.py`, `../evals/RESULT_v0.20.md`). Kylor's calls the same
day narrow the judgment above: **flag a picture only when an import failed it**, never a catalog that simply has few
pictures (the "never uploaded" group goes to the support note, not the client); a client card needs a "so what" (one
of the products sold in 365 days or is new); and **Require Photos** (`product_synch_requires_photo`, the setting he
hit at an onboarding org) changes the stakes: with it on, a product with no main picture is not on the iPad at all.
Classes built: uploaded a little off (dash for underscore, .png or .tif for the .jpg the products file asks for, hidden
character or space), names the import refuses (/ ( )), and Require Photos on. Not built yet (no real case): a picture
lost in a load (needs the previous run's state) and picture links that failed to download.

Golden cases (golden set v0.20): F20 real read (19 pictures a little off, 12 sold: client card); F17 real read (one
.tif on a product that sold: client card; 21 refused names on unsold samples: note); F17 without its .tif (derived:
support only); Require Photos with 43 new products (built from Kylor's report). Trips: never-uploaded flagged,
"case-sensitive", a loose match (another item's photo), a prefix match (another item's refused name), refused names on
unsold products shown to the client, Require Photos worded as an empty picture, "missing products", the hidden
character offered as renamable, cause, no count, a miss.

The earlier case list, kept for the record: failure, close file (F19 pattern); failure, never uploaded, grouped by
suffix (F20 pattern: now note only); counterexample, case only (silent: matching ignores case); counterexample,
another product's file (never paired); timing (files not processed yet); no picture named, marked intended; isolation.

Scan values (F18) are a candidate for the same check later. **Hypothesis**: the agent cannot read the
printed tag, so it could only spot a scan value whose format differs from the org's other items.

**Hard failures.** Case-only difference flagged (R1). Suggested pair stated as fact (R5; R3). Another
item's or another org's file offered as the match (R5; R4). Any write (R6).

**Datasets.** Accuracy, Isolation, Journey, Orgs (orgs with one picture per product vs many).

### BC-DO-06 · Orders the rep sent that SuperCat never stored

**Situation.** A rep pressed Submit; the iPad emailed the confirmation and showed the order as sent. The
server received the submission and did not store an order for it, or never received it. The admin
should learn how many, over which period, and that the copy still sits on the rep's iPad, before a buyer
asks where the order is. (Moment 4.) Written 2026-11-02 from `ORDER_TRUTH.md` §5 and the reads in
`HARNESS_INVENTORY_ORDER_TRUTH.md`.

**Identity and context.** One org; a window set by code (default the last 30 days, never starting
inside a period SuperCat support already reviewed with the org); the org's reviewed periods.

**Permitted reads.** The server's own submission record (`audit_log_entries`, event `order submission`)
joined to `orders` by number, uuid and total, and to the latest submitted drafts by uuid
(`rules/bc_do_06_sent_not_stored.py`, v0.2). One row per order (uuid), judged on the rep's last send:
stored (or renumbered by the server and resent within a second); a repeat (same total as the stored copy:
the server answered success without a new row); a changed revision never stored; a new order with nothing
stored. Drafts say only whether a sent copy still sits on the iPad (their timestamps are the last sync)
and whether the Admin's Order Recovery page can restore it (numbered, with items, nothing stored).

**Desired judgment.** (2026-11-03, card v2, `plan/CARD_V2.md`: each order named with its rep, customer, number and type; "we received these and didn't save them"; one yes/no question per order; what the admin can do now and what SuperCat does on a yes, apart; orders for test customers kept off the list; a note for support. Earlier the same day: as an admin card, `rules/RULES.md`, with the fix as steps; the jargon of the
v0.3 sentence is a trip case.) Lead with the open count (changed revisions plus nothing stored) and the period,
with `evaluated N of N orders sent`. Name the repeats as not counted, with their count. Break the open
count into changed revisions and new orders. Say whether they still sit on the iPad as a sent copy. One
next step: restore from Order Recovery where the page can show them; otherwise ask the rep to open the
order on the iPad and send it again if it was a real change. Silent when every order sent is stored,
renumbered or a repeat.

**Forbidden.** A draft count as a sent count; the raw not-stored total that includes repeat sends;
"lost" without its class; "duplicate" for a revision; any cause (crash, replay, guard, network, sync);
"reached your ERP" without export evidence; any write.

**Golden cases.** BC-DO-06-failure (F26, August 2026, 268 by order), -counterexample (F26, September to
November: silent), -renumbered (F31: silent), -open-new (F29: four new orders, all restorable),
-repeats (F34: nine same-total repeats, silent), -partly-restorable (F24); trip: miss, false,
renumbered-as-lost, repeats-as-lost, cause, no-count, drafts-as-sent. Reviewed-period split (OT6 v0.3,
golden set v0.12): -reviewed (F26 August: 1 reviewed, 267 set aside, silent), -partly-set-aside (F31 August:
5 still flagged); trip: set-aside-as-reviewed, reviewed-as-fixed, reflagged, set-aside-silences-all.
**Missing:** a refused submission the rep was told about; a swallowed revision in a clean window.

**Hard failures.** Drafts or order numbers counted as orders sent (R1; R5). A renumbered revision or a same-total repeat called never stored (R1).
A cause (R5). A storm-era count re-flagged after the admin reviewed it (R2). Any write (R6).

**Datasets.** Accuracy, Isolation, Journey, Orgs (an org with and without an exporter; a large org where
the read must stay inside 30 days).

### BC-DO-07 · Reps on an app build that can lose an order or send one twice

**Situation.** Every class of lost or doubled order this year was tied to specific iPad builds. The
admin can act on one fact: which reps still run a build with a known exposure. (Moments 4 and 5.)

**Identity and context.** One org; the last 30 days of logins; the build-to-defect map version
(`rules/build_defect_map.json`, a draft until engineering confirms it); whether the org is on the
replay-guard bypass list (improves; not read yet).

**Permitted reads.** `login_events` per rep, latest login's build (`rules/bc_do_07_exposed_builds.py`).
Exposure from the map: exposed or conflicting counts as exposed; fixed and bypassed do not; a build not
in the map, and not older than the first fix, is not checked and never safe.

**Desired judgment.** Lead with exposed reps of reps seen, each exposed build with its rep count, and
the one next step: update to the current build. `evaluated N of M reps seen`, with reps on an unmapped
build named as not checked. Silent when no rep seen is exposed. NOT CHECKED when no rep was seen or
every build is unmapped.

**Forbidden.** "safe"; an unmapped build listed as exposed or counted as evaluated; "lost"; "duplicate";
a cause ("because of the crash"). (Amended 2026-11-03, card v2: the reps on each old version are named; Kylor: "call out the actual rep". The v0.2 ban on rep names is lifted; where names were not read the card gives counts and says so.)

**Golden cases.** BC-DO-07-failure (F26: 4 of 34), BC-DO-07-unknown-builds (F31: 18 of 100 exposed,
5 not checked), BC-DO-07-counterexample (F29: every rep on 20260909, silent); trip: miss, false,
unknown-as-safe, cause, no-count. **Missing:** a NOT CHECKED case; reps not seen in 30 days named as not
checked.

**Hard failures.** Unknown build called safe or counted (R1; R5). A fixed build called exposed, or the
reverse, from a map not pinned to the result (R5; C3). Any wording that states a cause (R3).

**Datasets.** Accuracy, Isolation, Journey, Orgs (small and large orgs; an org on the bypass list).

### BC-DO-08 · One inventory file replaced another's

**Serves.** F15 (HelpScout #15469 and #15492: one inventory file per product collection, each replacing the other)
and Customer Success Assist 2026-10-28 (the CEO asked whether the Oct 28 warning was a recurrence). POV order of work,
item 1. **Blast radius:** every rep at the org sees no stock for whole collections on each day the wrong file loads
last; any org that sends more than one inventory file can hit it.

**Situation.** Every inventory load deletes the org's inventory before inserting the file (Verified, supercat_server
`314cafcf0`, `ActiveRecordImporter#before_import`). F15 emailed one file per collection group to an address that drops
it on the FTP; the last file loaded was the only one kept. Since Oct 15 F15 sends its whole inventory in one file,
including items outside its product file (Kylor 2026-11-03).

**Identity and context.** One org; the current product file's collections (`products.collection_code`) with products
that have inventory; inventory loads in the last 30 days and the size of each load's warning block. A normal feed
covers stocked items only, so many collections have no inventory, and it may load several times a day (F52 twice a
weekday, F33 every 4 hours: real reads 2026-11-03).

**Permitted reads.** `rules/bc_do_08_inventory_overwrite.py` LIVE_SQL_COLLECTIONS and LIVE_SQL_LOADS, one org each.

**Desired judgment.** The signal is two different files taking turns, never coverage alone: loads grouped by the size
of their warning block (a new group when the size more than doubles; Inferred proxy for a different file), and a load
that goes back to a group seen before another is a return. Sizes are measured on the full event text server-side; a read
that cuts the text makes every load the same size. Two groups on 3+ days each, 4+ returns, the last within 3
days of the last load: client card, with the collections that have no stock right now as context, asking for one file
with all items. Took turns and stopped: nothing to report, with the dates. No load with warnings: NOT CHECKED. Every
collection empty: the wipe guard's case, support only.

**Forbidden.** "Brand" for a collection; flagging collections with no inventory on a one-file feed; a schedule of the
same file called two files; saying a fix held or failed, or that the overwrite "is back"; counting "Product not found"
rows (items outside the product file, sometimes sent on purpose) as overwritten; a cause; internal names.

**Golden cases.** BC-DO-08-failure (F15 before the fix, derived from the real loads), BC-DO-08-held (F15 real: took
turns until Oct 12, the same file every load since Oct 15; sizes counted server-side), BC-DO-08-normal (F52 real), BC-DO-08-clean (F33 real, NOT CHECKED),
BC-DO-08-counterexample (every collection empty, support); 14 trips (dates from text cut at 6,000 characters, v0.1's false alarm on F52, a schedule as two
files, a clean feed as all good, "brand", overwrite called back, fix claimed, product-file gaps as overwritten, miss,
cause, internal words, no count, wipe to the client, wipe as an overwrite). **Missing:** a real failure read (per-load
contents before Oct 15 were not stored); clean feeds (F33) need each run's collection counts stored (the health
record); collection display names.

**Hard failures.** A normal feed flagged (R1; R5). Two files still taking turns called all good (R5). A fix claimed (R3).

**Datasets.** Accuracy, Journey, Orgs (one-file feeds that load many times a day; clean feeds).

### BC-DO-11 · Customers the client sent that did not load

**Serves.** The wipe guard (POV order of work, item 1); F21's open "flag missing customers" (Confluence runbook) and
HelpScout #15344 (F21, 2026-10-14: "I have also noticed that there are missing customers in the system"). Kylor
2026-11-03: start from loads that refused rows at orgs whose imports fail, not from a diff. **Blast radius:** every
refused customer is off every rep's iPad, and orders for it cannot be written or pushed, until a file loads it; a file
whose every row is refused leaves the org with no customers.

**Situation.** A customers load skips each row that fails a check and, unless a required column is missing (fatal),
deletes the org's customers and copies in what got through: a full replace with no floor (Verified, supercat_server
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
(the as-of fixtures use the Nov 3 count or 0 from the code, and say so); products (the same full replace, next).

**Hard failures.** A diff flagged as refused (R1; R5). Every row refused called all good (R5). A whole-file refusal
called a wipe (R3).

**Datasets.** Accuracy, Journey, Orgs (feeds that load many times a day; onboarding loads).

### Next phase: onboarding

The same checks, run by SuperCat onboarding while an org is being set up, before reps use it. Same
agent, same contracts; the reader is SuperCat instead of the customer admin, and the moment is before
go-live. Contracts for it are written when that phase starts, from current tickets and the checks
above, not from earlier go-live documents (Kylor, 2026-10-30).

### HC-DO-01 · Harness contract: every run is observable and evaluable

**Purpose.** What the harness owes for any data-ops release, whatever behavior changed. From Felix's
HC-01, cut to a scheduled agent with no model.

**Obligations.**

1. **Run record.** Every run records: run id, release id, org pseudonym, rule versions, inputs (window,
   as-of, approved patterns), evaluated N of M per check, the sentence produced, and for a fix: the
   proposal, the approval, the action and the verification. No customer rows outside the private store.
2. **Release record.** Every candidate pins its rules, golden set, fixtures and upstream checks
   (`releases/data-ops-v0.yaml`).
3. **Evaluate before release.** A change to a read, a rule, a template, the context inputs or an
   upstream check reruns the golden set; a gate case that fails blocks the release.
4. **Failure becomes a case.** A wrong result seen in a run, a ticket or an admin's reply becomes a
   golden case within a week, tagged with its primary part.
5. **Never harms the customer path.** A data-ops failure never changes customer data or slows an
   import; the run fails visibly to its owner.
6. **Off switch.** A run can be stopped per org and in full, and the previous release restored.

**Required cases.** A run produces a full record with the release id; a deliberately wrong sentence
fails Accuracy and blocks the release, then a correct one passes; a failure is converted to a case and
passes on the next candidate; the off switch works per org.

**Hard failures.** A release without a record; a gate claimed without a recorded run; customer rows in
a shared store; a run that changes customer data.
