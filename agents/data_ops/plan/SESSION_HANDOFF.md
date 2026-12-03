# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-03: SELF_REVIEW step 3 redone on fresh reads; every row read; no model spend)

- **Fresh live reads, Dec 2 to 3** (private `raw/live_2026-12-02/plumbing_d`): pictures now (11 orgs: a product that
  has a picture now, or is deleted, is no picture gap), the follows read for all but L4 and L14 (re-run; L1's 500-row
  list is the first 500 of 4,848, counts whole), L8's dimensions (all 20 stored at exactly 50 characters on Dec 3).
- **Fixed in code for every client, with tests:** story rows on files the client uploads by hand say "long
  description", fix in that file via Admin Console → Tools → Import Data → Product Stories (route from server code),
  name the 4th item, say "has none" only where the saved files agree; unnamed-picture fixes add the name where the
  products file is made (server code: no item-code default), never "named by item code" unless SuperCat adds names;
  six shared placeholder pictures explained; "product list" gone from Details; error emails count a client's
  scheduled files when over 3; .tif and bare-item-code picture matches no longer proposed (golden cases
  IA-K7a, IA-R2-pictures-by-where updated, logged in `evals/REGROUND_CHANGES.md`); an ERP-reply variant picked in code.
- **Pages:** private `runs/import_account_2026-12-03n/` (offline, 0 tokens). Every row of all 14 read against the ten
  rules. Suites: golden set 533/533 plain and --strict, rules 246/246, path gate, fixed wording 21, client voice 24.
- **Next:** show Kylor the pages I'd send (step 4), then PATH step 6.

## Earlier state (2026-12-02, late: SELF_REVIEW steps 1 to 3 done; no page sendable yet; no model spend)

- **Step 1 (effd33e6e):** fresh live reads for all 14 clients (6 reads each plus pictures), private
  `raw/live_2026-12-02/`; FTP set of Dec 2 (Nov 20 set plus 9 newest refused/cut files fetched by SFTP with Kylor's
  passwords, env only), private `raw/ftp_2026-12-02/`.
- **Step 2 (db7934548):** Candidate 5 built offline, private `runs/import_account_2026-12-02c6/` (then
  refresh_fixed.py). Four fixes for every client: singular counts, by-hand files never fixed "in your system", one
  answer for a whole list on a scheduled file, group_sets file names. Tests 17/17 fixed wording, every suite green.
- **Step 3:** every row read on the rendered page; sheet private `reports/self_review_2026-12-02c6.md` (15 open
  findings, each with its rule). The gold rows changed after the last model run, so every row's reader/judge check is
  stale: re-reading needs model tokens (estimate ~300k: gold 33k + ~45 rows), only on Kylor's yes and cap.
- **Next:** fix the sheet's open findings in code (non-catalog charge items on picture rows, the email row and the
  Infor ship-to row into fixed wording, duplicate unsaved orders as one row, full Details lists), rebuild offline,
  then ask Kylor for the reader/judge cap, then show only pages that pass.
- **iCloud:** build inputs and `runs/voice_cache` go dataless; force them down by reading each file before a build.

- **Model check run c8 (Kylor's yes, cap 300k):** spent 200,519; checked no page row. The gate before any row failed
  20 ways: 2 gold rows (G8 warehouse, G19 stopped file) and 18 of Kylor's old marks where the checks now disagree
  with him (10 rows he'd send that today's code bans a phrase in, or the reader fails; 8 he wouldn't that pass).
  The marks gate re-reads frozen old rows against code that has moved on, so it can't pass. **Kylor 2026-12-03:
  "yes", pages are gated by my row-by-row self-review instead (LOCKED 58).** No more model spend unless he asks.
- **Fixes since step 3 (6413c0cd9):** customer_match read (existing customers behind "no customer number" orders),
  charge items out of picture rows, twin unsaved orders as one row, cut emails for all, "should work" banned.
  Offline pages with these: private `runs/import_account_2026-12-02c7/`.

## Earlier state (2026-12-02, night: Kylor's Candidate 3 marks applied in code; Candidate 4 frozen; no model spend)

1. **Date and title.** 2026-12-02, Mac mini. Kylor marked Candidate 3 (37 rows, 29 fully marked; private
   `marks/candidate3_2026-12-02c4_2026-12-02.json`): "way better", but the head must say what is broken AND why ("you
   bury why it's being turned down below"). Push back where needed; every fix for every client.
2. **Where.** Branch `do/client-voice`, pushed, not merged. Tests: fixed wording 15/15, client voice 24/24, page gates,
   golden set 533/533, path gate, charter lint. Name scan of the diff: client names removed from comments; the 3 hits
   left are two short variable names that match client codes, there before this wave.
3. **Verified live today (read-only, orgs one at a time).** Warehouse: the order field is still unticked for 2 of 14
   groups; what Kylor saw on the group page is its Distribution Center setting (All), a different thing. The 4
   "reason lost" L7 orders: eCat kept only "non-200 status code"; 3 are $0 orders from Aug 5, one with no items; the
   4th first failed for a blank customer number. Option groups A-RUF, A-RUF2, N-RUF2: still empty (reloaded today),
   used by about 17, 17 and 9 products. The L1 $8,800 order is Confirmed, not a quote. Quotes: L7's ERP took 95 quotes
   since May (so quotes belong there); L2 had 1 quote, never sent. L2's customers file is uploaded by hand (Nov 3,
   Nov 24, today), not the product pull; today's file still has the 17 with no price list. L4's .failed picture is
   512 KB (not empty); eCat records no reason.
4. **Fixed in code for every client** (`fixed_wording.py`, `import_account.py`, `refresh_fixed.py`, `client_voice.NEVER`,
   `patterns.FACE_BANNED`): every order head ends "because <reason>" (ERP turned down / eCat didn't send); the why line
   is the so-what ("no record of it in <ERP>"); not-saved orders say "so <ERP> has no record of it"; held orders say when
   the customer reaches eCat from the customers file's own rhythm (next file, or upload again), then the number goes on
   the order; warehouse names the order field's page, not the group's Distribution Center setting; "reason lost" says
   the ERP sent back an error code and counts the $0 orders; quotes name each reason and say whether the ERP has taken
   this client's quotes (new `sent` slot from the orders read's by-type counts; backfilled for built runs); customers
   say the cause in the head and, when the gaps differ, what each customer is missing; pictures say why in the head
   (no picture name / no picture under that name), what "almost the same name" means, "products file" not "product
   list"; the unreadable picture asks for a new copy; option groups use the eCat word ("option group" allowed; "option
   code" stays out); the picture limit is fixed wording (turn on 12 and load the latest file again); "not in eCat: the
   next ..." dropped; "Reps' iPads don't use this file" dropped. A bug fixed on the way: the ship-to quote reason kept
   a trailing comma on the customer number. Gold rows regenerated (private `make_v3.py`: 20 fixed, 1 by hand).
5. **Candidate 4 frozen** (no model): private `reports/candidate4_2026-12-02c5/`, sheet
   `mark_candidate4_2026-12-02c5.html` (`--only-new`): 39 rows. Still built on the November 19 reads.
   **Pushed back, not changed:** L10's two picture rows stay separate (different cause, different fix; the heads now
   say which); L1 is a confirmed order; L2's customers are a hand upload, not the API.
   **Next action (Kylor, 12-02 night: "get out of these endless loops"; a fresh orchestrator takes over):**
   `plan/tasks/SELF_REVIEW.md`, in order: fresh live reads (no model tokens), Candidate 5 rebuilt on them, the
   orchestrator marks every row against Kylor's ten rules and live data and fixes failures in code for every client,
   then Kylor reads whole pages, one per client ("would I send this page as it is?"). Candidate 4 is not for his marks
   unless he asks: it is still on November 19 data.
6-7. Unchanged (LOCKED 57 note; the round's question: would Kylor send it on one read).
8. **Reads.** About 14 read-only Postgres reads today for this wave (L1, L2, L7, L10: order fields and groups,
   orders and export errors, option groups and products, order types by export, customers import events);
   supercat_server read with `git show origin/master` only.
9. **Tokens today.** Marks gate 221k (of 300k); Candidate 2 969k (each run under its 500k cap); this wave 0.
10-11. Unchanged, plus field 5.
