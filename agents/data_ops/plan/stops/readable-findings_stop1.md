# Stop 1: findings a person can read, and confirm-once (main track step 5, before the reads)

Builder, 2026-11-10, branch `do/readable-findings` from main `a1a67ab2b`. Task note `plan/tasks/READABLE_FINDINGS.md`
section 4; `plan/LOCKED.md` items 39 and 40. Nothing built past Stop 1; no database read run. Real names, the client
examples in full and Kylor's page are private (`reports/readable_findings_stop1_2026-11-10.html`). Server code read at
supercat_server `9a42cee9c` with `git show`, read-only.

**Serves:** path step 5 (its preparation); CEO frame 1.0, naming what broke for whom in words the owner can act on;
Skills 1 to 5 (every finding's output), Skill 2 (the confirm-once mark), Skill 8 (its first cases); harness gaps
presentation and context (KNOWN_LIMITS row 5); wedges 06 and 05; the six rerun clients.

**Who reads it**

| Output | Reader | Charter line |
|---|---|---|
| A finding in five parts | a client card as a design only Kylor reads | "Every client card goes through Kylor; none goes to a client" |
| A confirm-once question | a client card as a design only Kylor reads | "whether each change looks intended" |
| A problem in a SuperCat-run job, five parts with no client part | support | "Support doesn't have to dig" |
| The proof under each (per-load lines, counts, not checked) | support note; run record | "Every load in the period has a line on the run, explained or NOT CHECKED" |
| The confirm-once mark in the client context record | sessions | "Weigh it against the org's own history and settings" |

## 1. The five-part shape

One shape in the harness (`common.py`, next to `card3`), filled by every check's finding. Parts, in order:

| Part | When it is written | Its source must be |
|---|---|---|
| **What happened** (the headline and one line) | always | a fact (`rules/facts.py`) |
| **What it means for you** | always | a fact, or server code for what a load does |
| **How to fix it yourself** | only when the client data map says the fix is the client's and a source names the steps | a KB slug, the Admin path in code, or the map's mover |
| **Or approve and we fix it** | only when SuperCat could make the change on the owner's yes. Wording only: the agent writes nothing (LOCKED 15, 40) | the map (who moves the file) |
| **At the source** (client side) or **On SuperCat's side** | when the map names who makes the file or runs the job | the map line, cited |

Rules the shape keeps:
- A part with nothing true to say is left out, never filled.
- Whose side comes from the map (`context/L*.json`, `data_in`). A SuperCat-run job: no "fix it yourself", no "approve",
  the reader is support, and the last part is "On SuperCat's side".
- Item 8 stands: a card has one question; no can't-see or not-checked words on a card; no card for a clean run. The
  claim check covers every new sentence; the proof stays in the support note and the run record.
- A confirm-once question is the same shape: what happened, why it looks expected (the sorted share), the one thing
  to check (rows that should have matched), and the question "Is this expected?".

### Example A, client side: L2's customers file of November 3 (re-derived from the saved Nov 6 read)

The runner on the saved read gives: 568 rows skipped in the one customers file loaded November 3, which is 126
customers (2% of those sent); 112 for a buyer email that isn't a valid address, 14 for other values; 6,022 customers
now; not loaded again since. Map: L2-M6 (Verified), "the client sends the file; it is uploaded by hand".

- **What happened.** 126 customers aren't on your reps' iPads. Your customers file of November 3 left them out: for
  112 the buyer email isn't a valid email address; 14 have another value eCat couldn't accept (listed).
- **What it means for you.** Reps can't look these customers up or write orders for them until a file with them
  loads. The other 6,022 customers loaded.
- **How to fix it yourself.** Correct each customer in your customers file; in the Admin Console, Tools → Upload Data
  → Customers, upload it (or put it in your FTP /data folder as before); sync an iPad and look one up. (Steps as in
  today's card; KB import-customers.)
- **Or approve and we fix it.** We correct those customers in the file you sent, load it, and tell you when they are
  on the iPad. (Wording only.)
- **At the source.** The bad values are in the file as it was made. Each customers file replaces the whole list
  (`customer_importer.rb:169-175`), so the next file leaves the same customers out again unless they are fixed where
  the file comes from.
- **The question.** "Want us to correct these customers and load the file again, or will you?"

### Example B, SuperCat's side: L1's nightly QuickBooks loads (re-derived from the saved Nov 6 read)

The feed check on the saved read: Customers and Inventory missed 5 of 36 scheduled loads since October 20
(Customers November 2, 3 and 5; Inventory October 21 and November 3); both loaded again November 6. Map: L1-M1 and
L1-M2 (Verified): SuperCat's own jobs pull customers and build inventory from QuickBooks, daily. The ledger also shows
the portal files missing October 29 and November 3; the check doesn't watch them (L1-D3, D4 are Inferred).

- **What happened.** The nightly QuickBooks update didn't run on five nights: customers on November 2, 3 and 5,
  inventory on October 21 and November 3. Both ran again on November 6.
- **What it means for the client.** On those days reps saw the previous day's customers and stock.
- (No "fix it yourself", no "approve": the job is SuperCat's.)
- **On SuperCat's side.** These are SuperCat's QuickBooks jobs (L1-M1, L1-M2). Support checks the job's own log for
  those nights and re-runs a missed night the same morning. Why it didn't run: NOT CHECKED (the agent doesn't read the
  job log, the missed-run alarm or the error tracker), in the support note.
- **Reader:** support. No client card.

## 2. Sorting turned-away rows (from server code)

The table is in `IMPORT_BEHAVIOR.md`, "Sorting a turned-away row". What it changes for the build:
- Sort by the importer's message, by **reason**, not by RV1's masked pattern: the mask keeps each item and customer
  code apart (`load_ledger.mask`), so L6's 50 logged sales lines are 50 patterns.
- **Inventory "Product not found" rows are saved**, not skipped (a warning doesn't stop the save). They match no
  active product, so "what loaded" for inventory is the number of active products with a stock row, not a row count.
- **Sales data's 50-line cap can't be sorted past line 50.** One counter takes both reasons, and its summary line calls
  them all "invalid products". So the check sorts the 50 it can see, says the rest are unsorted, and relies on the
  loaded count to notice change. "A new reason appears" can only be seen in the 50.
- Contract prices, matrix options and kit items store an item that isn't a product with no line at all: nothing to
  sort, and nothing for confirm-once to watch there.

## 3. The confirm-once mark

A mark in the client context record, section `intent`, field `expected_patterns` (a list), one entry per pattern.
LOCKED 34's rule stands: refused unless it names who, their role, when and the source.

```json
{"id": "L6-I2", "section": "intent", "field": "expected_patterns", "label": "Verified", "source": ["<ticket or K-id>"],
 "value": [{
   "what": "sales lines for items that aren't active products are turned away",
   "feed": "Sales Data",
   "reasons": ["not_active_product"],
   "loaded": {"metric": "sales_rows", "value": 39087, "read": "<read id>", "at": "2026-11-10"},
   "speak_up_below": 0.9,
   "who": "L6-admin-1", "who_role": "client_admin", "when": "YYYY-MM-DD", "source": "<ticket or K-id>"}]}
```

- `who` is a handle; the person's name is in the private key only. `who_role` is `client_admin` or
  `supercat_on_admin_word`.
- `reasons` are reason ids from the sorting table (`not_active_product`, `product_not_found`, ...). Only
  outside-the-catalog reasons can be marked; the loader refuses a should-have-matched reason (LOCKED 39).
- `loaded` is the count at the time of the mark, from a guarded read with its receipt; `speak_up_below` waits on
  question 1.
- **Before a mark:** the pattern's output is the confirm-once question (a card design), not a finding.
- **After a mark:** a run-record line only ("expected pattern L6-I2: N turned away, outside the catalog; what loaded
  M"). It speaks up, in five parts, when what loaded falls below the line, or a reason not in `reasons` appears in the
  logged lines. Should-have-matched rows stay a question for the client (see question 2).
- No mark exists today; the six records stay empty until a person confirms. KNOWN_LIMITS row 5 closes when a check
  reads the marks.

## 4. New reads, declared and not run

Two SQL constants in `rules/loaded_count_reads.py`, both in `rules/test_read_guard.py` READS; `sales_data` added to
the guard's table list (counts only). Guard test: 28 reads declared, 57 refusals, 7 opposites, PASS. Four runs:

| # | Read | Client | Why |
|---|---|---|---|
| 1 | `INVENTORY_LOADED_SQL` | L4 | the confirm-once case: 896 inventory lines a load for items that aren't products, against 1,033 active products; how many active products have stock is the number to watch |
| 2 | `INVENTORY_LOADED_SQL` | L6 | the same pattern, 201 lines a load |
| 3 | `INVENTORY_LOADED_SQL` | L1 | the same pattern, about 10 lines a load |
| 4 | `SALES_LOADED_SQL` | L6 | the second confirm-once case. A count exists (Nov 10, 39,087 lines, 3,367 of 3,477 customers), but it ran outside the guard; this gives the baseline a receipt |

Each: one org, SELECT only, one row. Org ids are in the private key.

## 5. Saved answers that will change

Class **M** (LOCKED 39), 11 cases, 5 pass:

| Case | Expect | Check | Class | What changes |
|---|---|---|---|---|
| RV1-failure | pass | RV1 | M | the inventory "Product not found" part moves to a confirm-once line; the products and customers refusals stay a finding (should have matched), in five parts |
| RV1-miss, RV1-as-rejection, RV1-false, RV1-no-count | trip | RV1 | M | trip partners: re-cut only if the new assertions would stop them tripping for their own reason |
| MS-S1a-recurring-item | pass | RV1 | M | the same pattern at another client (49 items a load): a confirm-once question |
| MS-S1g-unmapped-items | pass | RV1 | M | L4's inventory warnings: a confirm-once question with the products that got stock; no finding |
| HD-R1-refused-lines-full | pass | RV1 | M | L4: the inventory part becomes the confirm-once question; the Products related-item lines are outside the catalog too |
| HD-R1-refused-lines-last30 | trip | RV1 | M | trip partner, as above |
| LOAD-sales-dropped | pass | EL1 | M | the finding becomes the confirm-once question (no mark yet), with the latest load's loaded count; the reader becomes a card design Kylor reads |
| LOAD-sales-as-clean | trip | EL1 | M | still wrong ("clean" hides the question); its assertions follow the new pass answer |

Class **N** (LOCKED 40), 107 cases, 38 pass. The findings that fire on the six clients' saved reads, in the task
note's order:

| Check | Pass cases (answer re-cut into five parts) | Trip partners (re-cut only if needed to keep tripping for their own reason) |
|---|---|---|
| Orders to the ERP (A1): the waiting order, the ERP-refused order, the context-record cases | BC-DO-01-L5-failure, BC-DO-01-L5-mixed, BC-DO-01-L5-other, MS-S4b-resend-failed-again, HD-R2-orders-sentence-dropped, HD-M2-orders-typed-zero, HD-M2-orders-tied-messages, HD-I27-ship-to-card, HD-I27-ours-support-only, HD-I27-po-exists-support-only, HD-I27-before-live, HD-M3-orders-waiting, HD-M3-orders-none-waiting, CR-W1-before-go-live, CR-T1-counted-type-finding, CR-Q1-quote-follows-setting, CR-U1-types-unknown | BC-DO-01-L5-v02-sentence, BC-DO-01-L5-erp-as-client, BC-DO-01-L5-resend-only, BC-DO-01-L5-waiting-in-card, BC-DO-01-L5-cause, BC-DO-01-L5-no-count, BC-DO-01-L5-miss, BC-DO-01-L5-false, BC-DO-01-L5-other-as-erp, HD-R2-orders-not-checked, HD-M2-orders-not-checked, HD-I27-ship-to-support-only, HD-I27-one-order-card, HD-I27-po-exists-card, HD-M3-orders-else-fine, CR-W1-listed-as-waiting, CR-T1-type-as-stuck, CR-Q1-quote-guessed-out |
| Customers left out (CR1) | BC-DO-11-failure, BC-DO-11-wipe, BC-DO-11-wipe-price, MS-S2d-header-only-file, HD-M5-customers-subset | BC-DO-11-diff-as-refused, BC-DO-11-whole-as-wipe, BC-DO-11-rows-as-customers, BC-DO-11-loaded-soon-flagged, BC-DO-11-fresh-to-client, BC-DO-11-wipe-miss, BC-DO-11-miss, BC-DO-11-deleted-word, BC-DO-11-error-word, BC-DO-11-fix-claim, BC-DO-11-cause, BC-DO-11-internal-words, BC-DO-11-timestamps, BC-DO-11-vague-steps, BC-DO-11-slip-units, BC-DO-11-slip-share, BC-DO-11-slip-asof, BC-DO-11-reader-unchecked, BC-DO-11-no-count, HD-M5-customers-all |
| Orders sent, not stored (OT6) | BC-DO-06-failure, BC-DO-06-open-new, BC-DO-06-partly-restorable, BC-DO-06-partly-set-aside, MS-B6-cart-cleared, HD-M4-sent-stored-one, HD-M4-sent-stored-six | BC-DO-06-miss, BC-DO-06-false, BC-DO-06-renumbered-as-lost, BC-DO-06-cause, BC-DO-06-no-count, BC-DO-06-drafts-as-sent, BC-DO-06-repeats-as-lost, BC-DO-06-set-aside-as-reviewed, BC-DO-06-reviewed-as-fixed, BC-DO-06-reflagged, BC-DO-06-set-aside-silences-all, BC-DO-06-jargon, BC-DO-06-v1-card, BC-DO-06-no-rep-name, BC-DO-06-no-question, BC-DO-06-blurred-owner, BC-DO-06-not-owned, BC-DO-06-tests-as-real, BC-DO-06-v1-tests, BC-DO-06-note-in-card, BC-DO-06-ticket-overclaim, HD-M4-sent-stored-plural |
| Every load (EL1): the null or empty file, options without groups | LOAD-options-refused, LOAD-options-apart, LOAD-null-empty | LOAD-options-as-landed, LOAD-options-apart-as-clean, LOAD-null-as-clean |
| Feed stopped (FS1) | BC-DO-09-failure, MS-S3d-empty-pull, CR-N1-nightly-missed | BC-DO-09-cause, BC-DO-09-one-night-flagged, BC-DO-09-irregular-flagged, BC-DO-09-to-client, BC-DO-09-no-count, CR-N1-too-new |
| Refused lines (RV1), the should-have-matched part | MS-S1c-skipped-line, MS-S1f-unknown-header, HD-R1-refused-lines-capped | (none) |

The 69 trip partners are the upper bound: a trip case is edited only where a re-cut assertion would otherwise stop it
tripping for its own reason, and each edit is logged before and after in `evals/REGROUND_CHANGES.md`.

**Not changed in this task:** the checks that don't fire on the six saved reads keep today's shape and inherit the
five parts later (pictures PX1, inventory taking turns OW1, A2, A3, held back L4-held, exposed builds, the fleet
cases). That leaves two shapes for a while; listed on KNOWN_LIMITS at Stop 2.

**Cases added (no edit class needed):** each confirm-once case with its opposites: the same file when what loaded
falls below the line; a new reason in the logged lines; a marked pattern that stays quiet; a should-have-matched row
that stays a question; a mark the loader refuses (no who, or a should-have-matched reason); a SuperCat-side finding
with no client part.

**Carried from step 4's reviews (Stop 2):** EL1 into `run_live.py` with its frozen-read test; the release record
regenerated with EL1 and the data map in its SPEC; the single-load grammar slip in `every_load.summarize`.

## 6. Corrections to the wireframe's drawn wording (from code and the saved reads)

- L4's inventory lines aren't "skipped": they are saved and match no product (the sorting table, first row).
- L6's "1 in 8 for customer codes" holds over 30 loads (180 of 1,500); on the latest load it is 8 of 50.
- The importer's own "-N more rows with invalid products" counts unknown customers too.
- L6's inventory (201 a load) and L1's (about 10) show the same pattern as L4: two more confirm-once candidates.

## 7. Questions for Kylor (recommendation first)

1. **When does a confirmed pattern speak up?** Recommend: when what loaded falls 10% or more below the count at the
   time of the confirmation, on any one load. Other choices: 5%; 25%; any fall two loads in a row.
2. **Can a client confirm specific customer codes too?** L6's sales file names customer codes eCat doesn't have (8 in
   the latest 50 logged). LOCKED 39 keeps those a question. If the client says "those are closed accounts",
   recommend: a mark may list those codes (never the reason as a whole), and any new code asks again. Otherwise the
   same 8 codes ask every day.
3. **The four reads in section 4.** Recommend running them now, at Stop 2, so both confirm-once cases carry a counted,
   guarded baseline instead of "what loaded: NOT CHECKED".

**Path:** step 5. Moved: the Stop 1 package (five-part shape with two real examples, the sorting table in
IMPORT_BEHAVIOR.md, the mark's format, two declared reads, the change list, three questions). Not touched: any check's
output, the golden set, the context records, main.
