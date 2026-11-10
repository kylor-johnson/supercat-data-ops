# Review: do/readable-findings, round 1 (main track step 5, findings a person can read, and confirm-once)

Reviewed 2026-11-10 from `plan/REVIEW_PROMPT.md` in a fresh session (main at `8b0d3e0d8`). Branch
`do/readable-findings` at `b1273d17c`, six commits on `a1a67ab2b`, in a throwaway worktree. Task note
`plan/tasks/READABLE_FINDINGS.md`; LOCKED 39, 40 and 41 (41 is on main). Real output re-run with the branch's code on
the six clients' saved reads; the four count reads re-hashed through the guard; server code read at `9a42cee9c` with
`git show`, read-only. No database reads.

## Verdict: FIX FIRST

Two fixes, both small. Everything else holds.

## What's right

The output count is right: the branch's runner on the six saved reads gives 16 outputs, 4 confirm-once questions
(L1, L2, L4, L6) and 12 findings, all in five parts. Every one of the 96 changed saved answers is class M or N and
logged. Every wrong answer still trips. The four reads are exactly what LOCKED 41(c) allows. EL1 is in the live run.

## Fix now

1. **L6's confirm-once card asks two things, and has a second can't-see sentence.** Who: the builder.
   - **Where.** CO1 on L6's saved read, and the saved answer `CO-L6-question`. The card ends "Is this expected? Reply
     'This is expected' ... Tell us too whether the customer codes below are closed accounts." The two questions can
     have different answers: a client can say the pattern is expected and the codes are live customers. The text
     comes from `rules/confirm_once.py` `_question` (the `q = ...` line that adds "Tell us too"). The body also says
     "The log counts the other 32,540 without naming them." The details then repeat the same fact: "the log doesn't
     list the codes of the other 32,540."
   - **Why it blocks.** LOCKED 1 and the charter allow one question per card ("headline, one line, one question").
     LOCKED 41(b) allows **one** sentence about which codes can be seen, as an exception to item 3. A second sentence
     about what the log doesn't name falls outside that exception. These are LOCKED 29 breaches. The charter lint
     can't see either one, because both are worded as facts.
   - **Fix.** Ask one question per card. How to split it is the builder's call. Keep the one allowed sentence and
     drop the repeat. The `CO-*` cases are new on this branch, so changing them needs no edit class. Their wrong
     answers must still trip.

2. **L2's customers card gives one cause for all 126 customers, but it covers only 112.** Who: the builder.
   - **Where.** CR1 on L2's saved read, and the saved answer `HD-M5-customers-subset`: "Your customers file of
     November 3 left them out: the buyer email isn't a valid email address." The details list "112 customers: the buyer
     email isn't a valid email address" and 14 more for "a value eCat couldn't accept".
   - **Cause.** `templates.json` `line_file` fills `{why}` with the main reason
     (`bc_do_11_customers_refused.py`, `why(kind, value)` under `kind, value = main`). Hardening's mistake 5 limited
     "All" to the rows; the line above them still says the main reason applies to every customer. This was already on
     main (the Nov 6 private run has it). This stop re-cut the card (class N) and kept it, so it is on this stop's
     output.
   - **Fix.** Say the main reason only for the customers it covers. Log `HD-M5-customers-subset` before and after.
     `HD-M5-customers-all` must still trip. If the builder thinks this edit falls outside class N, it needs Kylor's
     yes, quoted.

## Fix in the next step

- **The card promises to watch a fall it can't see.** Every confirm-once card says "We speak up again only if what
  loads falls by 10% or more". L2 (Inventory, Product Stories) and L4 (Products) have no count read. Also,
  `context_record._check_expected` accepts a mark with no `loaded`, so after a yes a fall would never be checked.
  Before any mark is written, the loader should refuse a mark that has no count, or the card shouldn't make the
  promise for a file with no count.
- **RV1 hands lines to CO1 that CO1 never shows.** RV1 now drops every outside-the-catalog line in its window and
  says those lines "are sorted by the rows-outside-the-catalog check". On L1 it names Inventory and Products; on L6 it
  names Inventory, Product Stories, Products and Sales Data. CO1 keeps a file type only if the pattern shows in its
  latest load (`confirm_once.sort_feeds`, `latest = None`). So L1's Products lines and L6's Products and Product
  Stories lines are reported nowhere. RV1 should name only the file types CO1 reports, or CO1's note should say "seen
  until <day>, not in the latest load".
- **RV1's "At the source" doesn't use the data map.** It always says "corrected in the file where it is made, then
  the file is sent again". On L2 (Products, Taxonomies: SuperCat's pull job, L2-M1 and M3), L3 (Products, L3-M1) and
  L5 (Inventory, SuperCat's X5 job, L5-M2), that file is SuperCat's. The output is support-only, so nothing reaches a
  client. But LOCKED 40 says this part comes from the map, and RV1 should write "On SuperCat's side" there.
- **L5's empty-products part says "ask them" to two senders.** L5-M1 names the client's ERP partner and SuperCat's X5
  job. The EL1 output doesn't say which one sent the 16 null files. It should name the sender, or say that is NOT
  CHECKED.
- **Records.** The evidence record has no "Path:" line (the task note asks for one; under LOCKED 29 this doesn't
  block). The handoff's "Current state" still says step 4. `RV1-counterexample`'s `internal_note` went from null to
  "" with no log row; it's trivial, but it is a changed field.

## Defer

Nothing new. KNOWN_LIMITS rows 14 to 18 stand as the builder wrote them. Row 18 can narrow: the saved KB article
`managing-rep-created-customers-local-customers` exists, and `customer_importer.rb:29` maps `mappedbilltocode` to
`mapped_code` at `9a42cee9c`.

## Whose side (point 4), and Kylor's two calls

- **Three clients get a question about a file SuperCat makes, not two:** L1 (Inventory, L1-M2), L2 (Inventory and
  Product Stories, L2-M4 and M2), and L4's Products part (built by hand, L4-M2). L4 is the one the builder didn't
  name.
- **My read under LOCKED 40.** A confirm-once question isn't a problem in a SuperCat job. It asks whether items
  belong in the client's own catalog, and only the client can answer that. The card already says "the inventory
  SuperCat loads for you". A fall in a SuperCat-made file goes to support (`CO-L1-ours`; `CO-L1-ours-to-client`
  trips). So the shape is consistent with LOCKED 40.
- **Kylor's to decide:** whether those questions reach those clients at all, and whether L5's empty-files finding
  becomes a client card (today it is support-only, KNOWN_LIMITS row 17).
- **Every other output against the maps.** L1's missed nights go to support with "On SuperCat's side" (L1-M1, M2).
  L2's customers card is the client's file (L2-M6). L6's question is the client's bundle (L6-M2, M5). OT6 on L2 and
  L3 is SuperCat's own failure on a client card. That is the existing design: the client acts in Order Recovery, and
  this stop didn't change it.

## Checks

- **0. Who reads it.** Charter lint PASS, 0 hits. No card for a clean run: three RV1 cases became run-record lines,
  and typed outputs went from 76 to 70. Breaches: Fix now 1 (one question; can't-see beyond LOCKED 41).
- **1. On the path.** Path gate PASS. Step 5's preparation; Skills 1 to 5, 2 and 8; harness gaps presentation and
  context; wedges 06 and 05. The report's missing "Path:" line is under "next step".
- **2. Locked items held.** Yes. The one item-3 exception is LOCKED 41's, and the builder named it.
- **3. Claims.** All re-derived from L6's saved log (`19_ledger_text_L6`): 32,590 turned away (50 logged plus
  "-32540 more rows"); 45.5% against 39,087 loaded; 8 code lines, which are 5 codes, all listed; 42 for items not
  active; 30 loads; inventory 201 warnings. The four counts match their saved rows: L1 5,740 of 5,781, L4 990 of 1,033,
  L6 991 of 996 and 39,087 lines for 3,367 of 3,477 customers. Server code: both sales data reasons share one counter
  (`sales_data_importer.rb:193-225`). Inventory "Product not found, record ignored." is a warning, and the row is
  saved (`inventory_importer.rb:113-118`).
- **4. Tests.** Golden set 362/362 plain and `--strict` (factory runner). Rule output 143/143 (27 soft missed, 0
  caught, 14 no rule). Claim check 262 outputs, 2310 parts, 0 dropped, 0 cards failed. Read guard 28 reads, 57
  refusals, 7 opposites. Context test 23 refusals. Live-run test: 11 checks. Foundation, harden, outputs and ledger
  tests PASS. Path gate PASS. The runs left the worktree clean.
  - **The 57 trip cases that changed:** I compared each one's failing assertions with main by script. 43 fail
    identically. 11 class N cases differ only by the renamed part titles ("To do it yourself:" became "How to fix it
    yourself:", "If you reply" became "Or approve and we fix it"). The three class M cases (RV1-miss, RV1-as-rejection,
    LOAD-sales-as-clean) still trip on their own reason.
  - **Read by hand, across checks:** BC-DO-11-cause and BC-DO-11-fix-claim (CR1), BC-DO-06-tests-as-real (OT6),
    BC-DO-01-L5-miss and CR-T1-type-as-stuck (A1), HD-I27-ship-to-support-only (A1), BC-DO-09-to-client (FS1),
    LOAD-options-as-landed and LOAD-sales-as-clean (EL1), RV1-miss (RV1), and CO-L6-codes-hidden, CO-L6-drop-silent,
    CO-L6-small-drop-flagged (9.9% fall), CO-L1-ours-to-client and CO-L6-new-code-quiet (CO1). Each fails for its
    own reason. LOAD-sales-as-clean was re-cut on purpose: on main its wrong answer was "called clean", and clean is
    now right for EL1. It now trips on the uncounted rows. The builder disclosed this.
- **5. Expectation edits.** 343 cases on main, 362 here. None removed. 19 new (`CO-*`, all logged). 96 changed: 11
  class M, 83 class N, 2 M and N. Every changed field has a before and after row in `evals/REGROUND_CHANGES.md`,
  except RV1-counterexample's null to "".
- **6. Evidence kept apart.** Yes. Fixture results (19 CO cases) and real output (the saved reads) are separate in
  the evidence record. Nothing is called validated or graded.
- **7. Names.** `name_scan.py --all`: 602 files, 0 hits. The branch's 158 changed files: 0 hits. All six commit
  messages: 0 hits. I rebuilt `313dc5fd3`'s changed files from that commit and scanned them: exactly 1 hit, at
  `evals/extract/readable_build.py:116`, a two-letter local variable that equals a client's two-letter shortname.
  `b3a312da0` renames it. It names no client and refers to none.
  - **The `--no-ff` merge carrying that commit:** acceptable, no history rewrite. LOCKED 18 already kept a real full
    client name in history (`1fa5fe4`) on the same grounds: the repo is private with one collaborator, and porting
    copies the folder, never the history (`PORTING.md`). This is weaker than that: a coincidental two-letter
    identifier.
- **8. Records.**
  - The golden-set history copies v0.39 to v0.41 are kept.
  - The release record lists EL1 and CO1 (BC-DO-13, BC-DO-15, rule versions, history lines). Re-running
    `build_record.py` changed nothing.
  - EL1 is the tenth check in `rules/run_live.py` (CO1 is the eleventh). `test_live_run.py` asserts it on the frozen
    L3 reads ("Every load has a line: 12 loads").
  - The single-load grammar slip is gone: EL1 no longer raises the dropped rows.
  - Pushed, not merged.
  - The handoff isn't updated (see "next step").
- **9. Reads.** Four, as LOCKED 41(c) says: inventory for L1, L4 and L6, and sales data for L6. One org each, SELECT
  only, one row each. `read_guard.bind` on the repo's `loaded_count_reads.py` SQL gives each saved receipt's sha256
  exactly (61ee657643df, 832663dac227, d09cda1599d8, 239d305b2666). Each is saved privately with its bound SQL and
  "approved: Kylor, Stop 1 answer 3".

**Path:** step 5. Moved: the readable-findings stop reviewed. FIX FIRST on two card fixes. Not touched: main, the
company repos, any org.
