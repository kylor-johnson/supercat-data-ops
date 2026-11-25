# Fix the plumbing, not the page (LOCKED 56)

Kylor read the fourteen import account pages on 2026-11-19 and found rows that were stale, handled, irrelevant to the
client or unreadable. Each traced to the build, not to one sentence. This note holds the causes, the fix in order,
the budgets and the cases that must never come back. No page is edited by hand (56(g)).

**Serves**
- North star stage: 1.0 Identify, its lead output: every client's imports accounted for, both ways, one page each.
- Path step: 5b, the per-client import account (LOCKED 49), its build pipeline (LOCKED 56).
- Skill or job: Skill 1 (account for every load) as the frame; Skills 2 to 5 as rows.
- Harness gap: the message-to-row step, live reads at build time, and gates that test truth today.
- Wedge: 01 product ingestion and normalization; 06 catalog QA and governance; 08 order integrity.
- Board case or account: the fourteen clients L1 to L14; Kylor's Nov 19 notes as regression cases.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The per-client import account, rebuilt from the catalog | run record | "Every load accounted for" (Four results); LOCKED 49(a) |
| Rows under a file's line | kylor | "Every client card goes through Kylor; none goes to a client" |
| History and handled things moved out of rows | support | "Support doesn't have to dig" (Four results) |
| The fourteen pages with real names | private page | "Private page: Kylor and the support lead" |

## The five root causes (Verified, 2026-11-19, live reads and the code)

1. **Old data, a 30-day idea of "open".** `rules/import_account_reads.py:50` fixes the window at Oct 12 to Nov 12; pages
   dated Nov 19 used Nov 11 reads, and a problem anywhere in the window was open even if the next file had fixed it.
2. **The message-to-sentence step drops the evidence.** An eCat message is sorted into a situation and filled into
   one of 333 hand-written patterns (`rules/patterns.py`). The value (the bad email's line, the picture name, the full
   ERP reply) is dropped, and eCat's own misleading line number is repeated. Each new client brings situations with no
   pattern, so the table only grows: the loop Kylor named.
3. **Context adds rows instead of closing them.** `row.done_by_hand` renders an order the client finished by hand as a
   Confirm question.
4. **No "does this matter for this client" gate.** Every check runs on every org; the unsaved-order check fired on a
   client whose iPads email every order themselves.
5. **The gates test the wrong things.** Citations against the same saved reads, word count, names, pattern coverage.
   Nothing fails a row for being false today or for not naming its value; the verifier read the builder's reads.
   Drafts were allowed placeholder rows.

## The fix, in order (each a builder, one at a time)

**A. The message catalog** (about 400k tokens). From `supercat_server` origin/master (git show / git grep only; never
its working tree): every message the importers write (`app/models/importer.rb`, `app/models/importer/`,
`app/services/importer/`, about 220 call sites in 15 files at this writing) and the model validations an import can
fail on (customers, products, options, option groups, inventory, the portal files). One entry per message:
- `match`: a regex over the message text as `import_events.data` stores it, with named groups for every value it
  carries (customer number, field, value, file name, line).
- `file`: which import (Kylor's file table, `plan/tasks/IMPORT_ACCOUNT.md`).
- `effect`: `line_refused`, `value_dropped`, `file_skipped`, `loaded_with_change` or `info`, from the code path, cited
  `path:line`.
- `fixer`: client's ERP or file, SuperCat (the exporter or a file SuperCat builds), or nobody.
- `line_trust`: whether eCat's line number is the real line (cleancsv messages say "line 1" when it isn't).
- `matters`: one plain sentence for an admin: what a rep or the office sees because of it.
- `row`: `attention`, `confirm` or `support_only`; Kylor's rule: a warning on a line that still came in is
  `support_only` unless a rep sees a difference.
- `say`: the row text with the values in it, admin words, no admin-console jargon, no "retired" ("no longer in your
  catalog"), no "main picture" ("no picture").
Lives at `rules/message_catalog.py` (data) with `rules/test_message_catalog.py`: every message seen in the saved and
live reads of all 14 orgs matches exactly one entry; every entry cites code; every `say` uses every named group.
Unmatched messages are listed for Kylor in one line each, never rendered as a placeholder.

**B. Live reads, context and setup, the gates** (about 400k tokens).
- The build reads live at build time through `read_guard` (one org per read, SELECT, LIMIT, window); the window ends
  at the build day. A problem is open only if the latest file of that kind still has it.
- A ticket, email or later file that shows a thing handled moves it to the support file. `row.done_by_hand` goes.
- Each check declares the setups it applies to, read from org settings (order export on and to what, Sales Portal,
  options, an order item number script). The order item number script is read and summarised in the context record
  where one exists.
- Gates in `run_rules`: `still_true` (live re-read of every Needs attention row) and `names_value`; the draft
  placeholder is removed.
- **Felix's core, not its rule pile** (orchestrator, 2026-11-19, after reading `supercat_server` origin/felix/local
  629acd4f1). Take, deterministic, no model:
  - Each matched message becomes a fact in Felix's shape (`app/services/rep_assistant/facts/fact.rb`: id, value,
    subject, metric, scope, period, source), with `period` the file's load time and `source` the import event id, so
    "is it still true" and "which file" are fields, not prose.
  - Four checks under Felix's names, so the port reads the same: `fact_ids_resolve` (every row cites facts that
    exist), `codes_verbatim` (every code, customer number and picture name quoted exactly as the fact holds it; this is
    `names_value`), `cause_requires_fact` (every "because" or "why it matters" cites a fact about this client's setup
    or a catalog `matters` line: the fix for rows that assumed things, and it carries the setup rule above), and
    `choice_in_options` (a Confirm row's answers come from the catalog).
  - Felix's accept-or-drop, changed: a row that fails a check is not rendered and is listed for Kylor by name; it
    never silently disappears (Felix's Nov 4 smoke dropped most slots without saying so).
  Skip: the model writing prose, and Felix's incident rules (46 rule files on Nov 16, seven for one topic): that is
  the same rule-per-incident loop LOCKED 56 ends. A new check here must be general, never named for a case.
- ERP replies to orders (Business Central, Infor and the other exporters) are not importer messages: the same catalog
  shape covers them here, from the exporter code (busy or locked, so retry; customer not in the ERP; duplicate; field
  invalid), so an ERP reply is explained, not cut at its first clause.

**C. One independent check** (about 150k tokens): live, not the builder's reads; then all 14 pages rebuilt untouched and
opened for Kylor.

## Regression cases (56(f)): each must fail the build if it comes back

Stored as golden cases (edit class 49) with pseudonymised values:
1. L5: an order a closed ticket says the client keyed into its ERP by hand is not a row.
2. L9: an inventory line refused for a date that doesn't exist, in a file followed by a clean one, is not open.
3. L6: an order an iPad sent but the server didn't save, on a client with no order export, sent by the company's own
   login beside test quotes, is not a Needs attention row.
4. L6: a customer refused for an invalid buyer email names the customer and the file line.
5. L7: pictures refused for names with slashes, spaces or brackets name the picture names; the fix is SuperCat's.
6. L7: products with no picture name in the products file say "no picture named for them", not a failed import.
7. L13: a cleancsv "extraneous or missing quote" message names the real line, not "line 1", and the build checks
   whether the rows after it loaded.
8. L5: an ERP reply is quoted in full enough to say why (a lock by another session, try again), not cut at its first
   clause.
9. L10: an option group with an empty options column loads with no choices (it is not refused: Builder A, from
   `generic_importer.rb:15-20` and `importer.rb:305-316`, line errors are kept apart from the save); the row is judged
   against the org's order item number script.
10. No page carries "Not written yet", "retired" or "main picture".

## Budget and stop

About 1M tokens across A, B and C. Reaching it means stop and bring Kylor the choice (LOCKED 55(c)).

## Orchestrator read of Builder C's pages (2026-11-19, before C, the independent check)

Gates pass (run_rules 0, golden 487/487, path, name scan). Read against Kylor's notes, five build causes remain:
1. **Order rows bypass the catalogs.** Unsaved orders, iPad-created customers and "ERP turned down" rows still render
   from the old pattern text: L7 still says "someone may have entered it from the order email" (Kylor's own flag), "Correct
   on the order in eCat what eCat's rule names", "A lead, not shown by any saved read". Only import messages and ERP replies
   go through the new catalogs.
2. **Counts are not latest-file.** "The same for N more lines" and "N files had this" add up the whole window (L7 pictures
   6,104 lines over 277 files; L8 2,480 lines; L9 "9 more lines" naming two customers). Open/closed uses the latest file; the
   numbers don't.
3. **The private render keeps export-type pseudonyms** ("Exporter X3" on L7): the name key has no export-type entries.
4. **The face budget is not a gate** (7 of 14 over 250; L7 1,491): 60 stuck quotes from May listed in full.
5. **Banned-phrase list is three phrases, not Kylor's list** (case 10 misses "entered it from the order email"); every
   Confirm row carries "A drawing of the reply to come: nothing here is sent."; L10's row names the script's option sets but
   doesn't say whether line 94's group is one of them (Kylor's actual question); L7's 5,033 products without a picture don't
   say the products file names no picture for them (case 6 half passed).

## Kylor's read of the 11-20d pages (2026-11-20): "in a really good spot". Next, as general rules

His notes are client by client; each is one of these rules (no rule is named for a client):
1. **Products by item code.** A list on the face names item codes only; the descriptions go in the toggle.
2. **The fix follows the feed's cadence.** If the file comes on a schedule from the client's system, the fix is in
   that source system: a one-off fix in eCat is overwritten by the next file, and the next file is re-checked. If the
   file is manual or one-off, the fix is either "tell us the value and we apply it" or "fix it yourself": where to find
   it and how.
3. **Every row can be answered on the page.** The reply forms come from the catalog entry:
   - a value box for "we fix it", pre-filled with our suggestion where we have one (a shortened text that fits the
     limit, a corrected email);
   - "I'll fix it in my system" (re-checked on the next file);
   - "this is right as is".
   A "check whether X" step becomes a box ("it's in Business Central: stop flagging"). For a list, a bulk answer:
   one value for all, a placeholder, or "old customers: remove them".
4. **Show the failing value**: the email, the address, the text before and after it was cut, with examples. This
   needs the file itself (FTP, read-only): eCat's messages don't carry the value (Verified: `customer.rb:51`
   validates_format_of buyer_email; the message names only the customer number).
5. **Every affected record listed in the toggle**, comma-separated.
6. **ERP backlog as a small table**: reason | orders | what to do, one plain line per reason.
7. **Pictures:**
   - Check the FTP pictures folder: picture there under another name (we propose renames, upload them, fix the products
     file and re-import, on their yes) or not there (they upload).
   - Spot products that are option combinations or accessories, which often share a base picture, and say so.
   - Spike: cross-check missing pictures and cut text against the client's public website (one example found by
     Kylor for L13).
8. **A setting that solves it is offered as a box.** Verified: `importer.rb:81` `max_product_images` is 12 with
   `enable_twelve_product_images`, else 6; L11's "more than 6 pictures" becomes "turn on 12 pictures?".
9. **Option groups in plain words**: what a group missing options means on the iPad, plus a box for the missing codes.

### Round 1 built (2026-11-20, builder): rules 1, 2, 3, 5, 6, 8 and 9

Offline from the saved reads; pages `runs/import_account_2026-11-20e/` (same command, `--day 2026-11-20e`). Each rule is
general, cited to `COMMUNICATION.md` "Reply forms", and gated in `import_account.reply_gate` (row level) with seeded wrong
cases in `rules/test_page_gates.py` (24), `rules/test_message_catalog.py` (`check_reply`, 7) and
`rules/test_erp_replies.py` (`check_backlog_and_reply`, 4). Golden set v0.65, class 49, logged in
`evals/REGROUND_CHANGES.md` (`evals/extract/import_account_reply_forms_build.py`).
1. Item codes on the face; the toggle lists `code (description)` where a description was read.
2. `feed_cadence` reads each file's last 28 days of loads: scheduled (in on 75% of days or weekdays, or weekly on one
   weekday) is fixed in the client's system ("overwritten by the next file ... checked again", no value box); manual is
   "give SuperCat the value, or correct line N and upload the file again".
3. `_attach_reply` draws the answer under each row's toggle from its catalog entry (`message_catalog.REPLY`,
   `erp_replies.KIND_REPLY`/`ENTRY_REPLY`): value box, "I'll fix it in my system", "right as it is", check steps as boxes,
   one answer for a list. Disabled controls, no form, no button (page_gate). No value is invented: the only prefills are
   the option codes eCat's own messages name.
5. Every record the row counts in its Details toggle; where the reads name fewer (L7 pictures 5,033 of 5,037; L4 stories
   from the 12-row follows read), the toggle says how many and the support file says so.
6. Every backlog rollup is a table on the face: Why | Orders | What to do (`erp_replies.do_line`, `ENTRY_WHY`); the
   counts must add up to the orders listed. "Reason" is a banned client word, so the column is "Why".
8. `message_catalog.SETTINGS`: `picture_limit` offers "turn on 12 pictures" when the message says 6, cited
   `app/models/importer.rb:81-87`, `product_importer_orig.rb:503`, `product.rb:940` (checked against `2989a5e11`).
9. Both option-group entries say what an option group is on the iPad and draw a box for the codes (one per group the
   empty_groups read names; the missing codes filled in from eCat's messages).
The face counter now counts words, not a table's "|" marks. Not done here (rounds 2 and 3): rules 4 and 7.

### Round 2 built (2026-11-20, builder): rules 4, 7a and 7b, with the orchestrator's read of the 11-20e pages

Pages `runs/import_account_2026-11-20f/` (the same command plus `--ftp ~/scratch/dataops/private/raw/ftp_2026-11-20
--pictures ~/scratch/dataops/private/raw/live_2026-11-20/pictures`). Read-only: the orchestrator's saved FTP set, and
one live read family through `rules/read_guard.py` (`image_digests` added to TABLES, seeded refusals in
`rules/test_read_guard.py`): per org a count, then the candidates (`import_account_reads.PICTURE_CANDIDATES*`). The
candidates read takes the item codes from the org's own products without a picture and returns only the digest names
that start with one of them (a superset; the matching is Python's), so no code list or full digest dump passes
through the session; L7 and L12 used the compact one-line-per-code form. Golden set v0.66, class 49, logged in
`evals/REGROUND_CHANGES.md` (`evals/extract/import_account_values_pictures_build.py`).
- Rule 4 (`rules/ftp_files.py`, `test_ftp_files.py`): the file a load read is the saved copy of that type whose
  rename stamp (org_importer.rb:1418) is closest to the load, within 20 minutes; the line is eCat's physical line, the
  record checked against the message's own key. The value is quoted on the face (a blank-only value is left to the
  message, which says blank); every record with its value in the toggle; a box is filled only with
  `suggest_email` (spaces around it, a doubled @ or dot, a trailing dot) or `shorten` (a list's last whole entry,
  else a whole word, never over the limit). A file not in the saved set is said in the support file. Option group rows
  name the group by its code (L13's line 699 is its group; L10's three groups by code), every group with its missing
  codes in the toggle. A line eCat couldn't read shows its order or invoice, customer and date and the text with the
  quote marks; whether the next line is whole is in the support file (regression case 7).
- Rule 7a (`rules/picture_match.py`, `test_picture_match.py`): eCat finds a product's picture only by the name the
  products file gives it (images.rb:46-53; force_jpg images.rb:190-194; product_image.rb:9-12, 66-72); there is no
  default by item code. So the Pictures line is read from the products file of the as-of day: a blank picture column
  (fix: name one there, following the products file's cadence, rule 2; where eCat already took a picture named for
  the item code, which one), a named picture eCat doesn't have (there under another name: rename it, or name the one
  eCat has in the products file; not there: upload it), a picture eCat took under that very name that isn't showing
  (upload again), and pictures left in the FTP folder for these products (.failed: empty, brackets, or unreadable;
  extension: .jpeg is never read, org_importer.rb:1439-1443). L7 and L13 were "the products file names no picture"
  in 11-20e; their products files name a picture for every product, so they now read "name a picture eCat doesn't
  have". Web-link picture names (L2) get the link step, not the upload step.
- Rule 7b (`picture_match.families`): from the products file only: the part before a "/", or another item code plus a
  short tail; each set's picture to share from a version that shows one (same description first). Said on the face
  in one line; the sets in the toggle.
- The orchestrator's items: one answer list per row (the yes is its first choice; no "[ ] Yes" or "No, fix it"
  drawn in the text; `row_checks.choice_in_options`); a record eCat refused offers "Leave it off the iPads", never
  "right as it is"; OptionSet and the item number script only in the support file; "Show one placeholder picture
  for these N, named" ("for all N" trips the claim check's quantifier rule); L4's stories list stays partial (the saved
  files give 158 products without a story, the read 156, so the read's list is kept and the support file says so).
- Gates (`import_account.reply_gate`, seeded in `rules/test_page_gates.py`, 34 seeded cases in all): a value read
  and not on the face; a box filled with anything but the mechanical fix, or past the limit; "the way the products
  file names it" on a row whose file names none (the old fallback row too); renames proposed with an empty box;
  versions found and not said; a second answer group; "right as it is" on a refused record; OptionSet or "script" on
  the client page. Over the 250-word budget, a pictures row's versions line, then its other-name line, folds under
  its toggle (`_fit_face`): nothing is dropped.
- Not done: rule 7c (round 3). The picture record is eCat's digest of what it took; a picture deleted since still
  has a digest, which is why "took under that very name, isn't showing" says "upload again".

## Round 3 (website cross-check spike, 2026-11-20): later round, not round 2

Research only (private `reports/website_crosscheck_spike_2026-11-20.md`). Of the three sites, one answers a plain
lookup: L13's is a script-only page that returns the same page for any address (orchestrator re-checked: a made-up
path returns the home page's 33,891 bytes), L10's product pages sit behind a bot challenge, L12's search works (10 of 14
sampled codes found) but 0 of its 3 no-picture codes (accessories the site doesn't sell), and its picture names are
random ids, not item codes. No cut-text rows exist in the saved L10/L12/L13 data to test against. A rule that works for
one client is a one-client fix, so rule 7c waits for: Kylor's yes on reading L13's storefront data, and a client site
whose picture names follow item codes. Round 2 carries rules 4, 7a and 7b only.

## Orchestrator read of the 11-20f pages (2026-11-20), and the merge

Read all 14 against Kylor's notes. Spot-checked against live reads: L7's and L12's "no picture" products have no
picture in eCat (products.images null; no image_digests match for three L7 codes). Four general fixes, each a gate
with a seeded wrong case in `rules/test_page_gates.py` (37 now):
1. A products file that names pictures by web link (L2) is asked for a link on its blank-column row, never an FTP
   upload; the answer is "I'll put a working picture link for each in the products file myself".
2. A picture to upload again is named as it should be, never by its `.failed` copy (L12 said "Upload
   33729-015_L2.jpg.failed again").
3. The client's system is named by its name, not the sender clause after it (L2 said "your catalog API, with the
   client's pricing file merged in"): `patterns.fmt` "your" and "my" cut at the first ", ".
4. The refused-customer value box says what it wants ("the right value for customer 65787, where default price code
   is blank"), not "the corrected values".
Pages `runs/import_account_2026-11-20g/` (round 2's command, `--day 2026-11-20g`). Kylor said merge to main
(2026-11-20). Rule 7c waits (see "Round 3"). Not found: which three L1 fixture customer numbers the old pre-merge
note meant; the L1 fixture carries scrubbed tokens and the name scan, which checks real customer numbers from the
saved order reads, is clean.

## Orchestrator read of the 11-20g pages (2026-11-23), and Kylor's words on it

Kylor, on the orchestrator's pre-read notes: "i dont really care about character limit unless the characters are
useless and not helpful"; on "if either looks wrong to you, the fix goes in the picture-matching rules": "okay? so do
it"; "do NOT be lazy before i actually provide feedback on the output". So doubts are run down before he reads.

Run down, live (SELECT only, one org each, 14 reads in all, said to Kylor after the fact):
1. L12's 6,248 blank-column products: right. 2,131 of 8,380 active products carry a picture (`images_json`); the rest
   carry none (`products.images` is null for every product at L12, so it proves nothing; use `images_json` or
   `image_exists`). The 2,147 "eCat already has a picture named for" are uploaded pictures no product names.
2. L7's 5,033 products naming a picture eCat doesn't have: right (5,046 on Nov 23). 11,835 pictures are uploaded,
   none under the sample names; every one of these products is visible (no hidden flag; require-photo off).
3. Five rows said "it sends the <file> file" where the context record has who moves the file NOT CHECKED (L8
   products, L12 pictures, L13's three Sales Portal files). Fixed as wording (`fixm.client_auto`, class 49): the
   sentence now says the file comes in from that system, not who sends it. Pages `runs/import_account_2026-11-23a/`;
   only that sentence differs from 11-20g.
4. Not on any page and can't be: L8's Nov 20 ticket names two orders whose confirmation email went out from the iPad
   but which never reached the server (no order, no draft, no submit attempt in the audit log). No server read sees
   them. That is item 30 step 6's "orders that never left the iPad", not a fix here.
5. Left as is: L13's three quote-mark rows are three files, each fixed in its own export; one row per file stays.
Answered by the orchestrator (Kylor: "figure it out yourself ... if you cant figure it out with certanty let me
know"): L12's client builds and uploads its own daily bundle. Its systems admin says so on the Sep 18 call ("when we
load the data to eCat"; "we actually send the data in like an invoice upload"); supercat_server has no pull for L12;
the "pull" behind Kylor's Nov 4 list was the client pulling orders out of eCat (OrderExporting 'Pull'; engineering,
Slack, 2024). Context record L12 updated (16 lines, sources CALL-184494057 and CODE-NO-PULL-L12); the pages don't
change, so L12's pictures row stays the client's to fix. Private evidence: raw/live_2026-11-23/L12_sender_evidence.md.

## Orchestrator read of the 11-23a pages (2026-11-24)

Read all 14 faces before Kylor. The 11-23a pages differ from 11-20g by the one fix sentence only (7 rows; support file
identical). Two general defects fixed, pages `runs/import_account_2026-11-24a/` (private), built from the same saved
reads as 11-23a:
1. L2's and L7's order backlogs said "each order with its reason" while the Details list gave no reason. The list now
   goes reason by reason.
2. L13's Sales Portal rows named one file two or three ways ("Order history" / "Sales Portal orders file"; "Portal
   Invoice Tracking Data" / "shipment tracking file" / "portal invoice tracking data file"). Each row now uses one name.
Checked and right as is: L8's and L11's cut texts are exactly 50 characters; L7's $0.00 orders from August 5 carry
2018 and 2025 order numbers because they reached eCat on August 5 (the ERP refused them, no reason kept), so the
date is when eCat sent them. Also: the 11-23a run folder and four Nov 6 live-run files were readable by any user on
the Mac; now owner-only like the rest. No live reads this session.

## Kylor's read of the 11-24a pages (2026-11-24)

"Pretty damn solid for now." Five notes, all applied (evals/REGROUND_CHANGES.md, same date): the answer box is open
under each row, not inside the fold; pictures under another name say they are in the FTP folder and what the products
file calls them, and how many aren't there at all, with "Rename them for me" as the answer; versions said in plain
words; Business Central's locked record said plainly; a buyer email missing its ending proposes the full address to
confirm, fixed at the source on a scheduled file. Pages: private runs/import_account_2026-11-24b/. Next: an independent
client-eyes red-team read of those pages (prompt given to Kylor), then the merge.

## Client-eyes red team of the 11-24b pages (2026-11-24)

Findings: private `runs/import_account_2026-11-24b/REDTEAM.md`. None of the 14 pages is sendable: wrong facts, and
two prefilled answers (L10, L11) that would put the wrong picture on many products if clicked. The orchestrator
re-checked the top claims against the saved files and they hold: L10 13 products share one placeholder picture name;
L12 6,226 of 6,248 blank-picture products are eCatVisible=N (23 visible); L7 $638,237 of $650,266 is quotes ($12,029
real orders); L1 the error email goes only from the third failed try. L14, with two live reads (SELECT, one org):
delta portal imports are on, so the header-only daily files since about Oct 25 leave the portal frozen, not empty;
newest portal order and invoice date Oct 24. The page calls both files Up to date.

The eleven patterns (REDTEAM.md section 2) are the next round, by harm: (1) status from what came in, not from arrival;
(2) picture rows: only products reps can see, no renames onto shared or other-finish names, say where the match is;
(3) order backlogs without quotes and inside the page window; (4) error emails: never "each time", and no recipient is
a question at the top; then wording (the client called "the client", nightly vs the File column, line numbers, singular
on plural rows) and the client's own open issues. Budget and go from Kylor before a builder starts.

### Fix round 1 after the red team (2026-11-25)

Done, as general fixes (REGROUND_CHANGES, same date): P1 empty and stopped files, P2 hidden products, shared names,
other finishes and where the match is, P4 quotes, P5 error emails as a question, P6 "nightly", P7 "the client", the
$0 recovery step. Pages: private runs/import_account_2026-11-25a/. Red-team claim not taken: L1's error email (code
says every try). Left for the next round: P3 (fixes sent to files SuperCat builds, scheduled files called manual, L7's
"SuperCat is fixing" on client ERP data), P8 (one box for many values, L2's price codes by warehouse), P9 (line
numbers), P10 (page date), P11 (the client's own open issues, L3's Hold for Confirmation first), and the per-client
items in REDTEAM.md section 3 not covered by a pattern.

## Round 2, from Kylor's read of the 11-25a pages (2026-11-25)

Rule for this round: no fix lands for one client. Each note becomes a generator rule, a build gate that fails
the page when the mistake comes back, and a golden case. Every row type and pattern is swept for the same flaw.

1. **Choices say who acts.** No "I'll" or "for me". Each choice starts with who does it (SuperCat, your team, or
   nothing to change) and says what then happens. Gate: first-person words in a choice fail the build.
2. **Every row has a fix on the face**, whoever owns it. The "SuperCat is fixing" status goes. A row SuperCat
   owns says what SuperCat does and when. A row whose bad value comes from the client's system says where they fix
   it there. Gate: a row with no fix step fails. (The round-1 face trim dropped the fix from SuperCat rows.)
3. **Send-a-file choice.** Where the fix is data the client holds (pictures, story text, option codes, customer
   values), the answer offers "send us a file" with an attach box. Plan only: the intake path, i.e. where an
   attached file lands, the same checks as the import, then SuperCat imports it. Not built this round.
4. **Pictures, checked in three places**: the FTP pictures folder, the pictures eCat stores, and the products file.
   Each product lands in one group with one fix:
   - It's there under another name: rename it.
   - eCat has it: put its name in the products file at the source.
   - It's nowhere: either the client uploads it to the FTP and updates and re-imports the products file, or the
     client sends the files or links and SuperCat does those steps.
   Web-link pictures: fix the link at the source. The "versions of items" sentence and the placeholder choice go.
   Gate: a choice shows only when its group has products in it.
5. **One reason per row.** Orders that failed for different reasons get a row each. Each row lists its orders and
   has its own answer. The many-reasons table with one answer goes.
6. **Quotes.** Flag them only when the org is set to send quotes (skip non-confirmed orders off). Say why the quote
   didn't go. Offer "turn on send confirmed orders only" for a client that doesn't want quotes in its ERP. Never
   flag them when the org doesn't send quotes.
7. **Check against live files before flagging.**
   - $0 orders: read the items and their prices in the latest products file. Samples priced $0 are said as such.
   - Every row pattern names the live sources it must have read. The build fails when one is missing.
8. **Plain words for eCat terms.** Story, option group and option code are explained where first used, with where
   to find the codes. Gate: a listed term with no explanation fails.
9. **Links for every place.** Admin Console paths link to the page, including the order page and "Images Missing
   from Server". Knowledge base articles are linked only after they are checked against code. Gate: an Admin
   Console path with no link fails.
10. **Wording.** The "busy" ERP reply moves the table name to Details and says sending it again should work.

### Round 2, built (2026-11-25)

Built as generator rules, each with a build gate (`import_account.round2_gate`, `page_gate`, `face_over`) and a seeded
wrong case (`test_page_gates.py`, 17 new, 51 in all), and golden cases (`IA-R2-*`, 15 new; golden set v0.67, 533/533).
Pages: private `runs/import_account_2026-11-25b/`.

1. Who acts: every choice starts "SuperCat", "Your team" or "No change"; no first person; round buttons only (a value
   or attach box inside its own button); no checkbox anywhere on a page.
2. Every row carries its fix: the "SuperCat is fixing" status and kind are gone. A file SuperCat's job pulls from the
   client's system (`file_origin` "system") is fixed in that system; a file SuperCat builds from the client's
   spreadsheet ("built") is fixed in the spreadsheet; eCat's own errors are a SuperCat choice, never a promise or date.
3. Send a file: pictures, story text, option codes and many customer values offer an attach box. Intake: below.
4. Pictures by where they are: in the FTP folder under another name (SuperCat renames), in eCat under another name
   (named at the file's source), nowhere (upload, or send to SuperCat). Each group's count on the face, its own choice
   only when it has products. The versions sentence and the placeholder choice are gone. "Images Missing from Server"
   is linked on every picture row.
5. One reason per row: the many-reasons table is gone; a reason's orders are one row with their own answer.
6. Quotes: flagged only where Skip Non-Confirmed Orders is off (read live; `order_exporting.rb:113`); the row says
   the setting sends them and why these didn't go, and offers SuperCat turning it on (a superadmin setting,
   `_superadmin_fields.html.erb:229`). L2 checked: 1 quote in 180 days, sent and refused (no ship-to 1); none
   reached Infor.
7. Checked against live files: a $0 order's items (new read `unsaved_items`, one org) against the latest products
   file's Sample column; L3's two are sample orders. Pictures rows and quotes rows name the sources they read
   (`REQUIRED_CHECKED`); a row without them fails.
8. Plain words: "story" and "option code" are explained on the row, with where to find the codes (Admin Console →
   Products → Options).
9. Links: every Admin Console place on a row links to its page (host and routes from supercat_server origin/master
   46a510e38; the org's shortname from the private key). "Settings → Administrative" corrected to "Company Settings →
   Administrative". No knowledge base article linked this round: none was checked against code.
10. The busy Business Central reply in plain words; its table name in Details.
- Round 1's deferred: built: files SuperCat builds (2), scheduled files called manual (a stopped file's sender says
  "came in each day until", its answer restarts the export), one box for many values (no "one value for all"; the
  file choice instead), line numbers as the place (moved to Details where the file comes from a system or a
  spreadsheet), the page date ("As of <day>" under each client). Still deferred: the client's own open issues (P11:
  L3's Hold for Confirmation, L12's prices, L5's unused .jpeg pictures, L1's emailed orders, L4's stories age).
- The face budget is per row (55 words visible, headline 60), replacing the page cap of 250 (the orchestrator's
  number): one reason per row makes a page grow with its real problems.

### Send a file: the intake (planned, not built)

Where an attached file lands and how SuperCat uses it, for a later build. Nothing here runs today; the attach box is a
drawing.
1. **Where it lands.** The reply's attachment is stored against the row it answers (client, file, row key, the run's
   day), never in the client's FTP folders directly.
2. **What it is checked against first.** The same checks the import runs: its columns against the file type's
   (`ecat-core-files`), every item code against the latest products file, picture files against the folder's
   extensions and the products file's names, option codes against the options file. A failing check goes back to the
   client as a row on the next page, with the value quoted.
3. **What SuperCat does with it.** Per kind: pictures are uploaded to the FTP pictures folder under the names the
   products file gives (or named for the item code, with the client told to name them at the source when the file
   comes from their system); story text becomes the product stories file; option codes go into the option groups
   file; customer values correct the customers file. The corrected file is imported the normal way.
4. **Only what the next file won't undo.** On a file that comes from the client's system, SuperCat never changes the
   file's values; it uploads pictures only, and the row says what the client changes at the source.
5. **Closing the row.** The next page checks the data, not the reply: a row closes when the import shows the fix.
