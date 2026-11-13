# Evidence record: the graded rerun on six clients (main track step 5, Stop 2)

```
Skill: 1 to 5 (Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every
order reach the ERP?; Catch what a load left broken in the catalog)
Increment: the rerun's fresh reads on L1 to L6, run records, and the grading page        Branch / merge: do/rerun (not merged)

1. What was built
   - Section 1 (Stop 1, 95f2a15f9): CO1 v0.3 (`asked` / `unasked` / `held`), OT6 v0.8 (what releases the held
     test-order question), the X5 header write cited at line 394; golden set v0.47.
   - rules/rerun_reads.py: the 63-read list (ceiling 76), the count-only recipients read, the per-client event caps.
   - rules/run_live.py --rerun DATE: windows end on DATE; each read's receipt on its run record; a read that ran and
     failed says so (never "was not run"); a ledger read's own event cap reaches the check (was always 500).
   - Three faults the fresh reads exposed, fixed before the page (no saved answer changed; each pinned in
     rules/test_harden.py, and each test fails on the code before the fix):
     a. CR1 v0.6 crashed when the import-log text read was missing (no refused-line wording; L2).
     b. CR1 crashed on one unnamed refused customer whose number has a digit (L6): the label is now a cited fact.
     c. The feeds check called L2's and L5's 90-day reads "capped" because the fixture carried the default 500-event
        cap, not the 8,000 and 15,000 the reads were bound with. With the right cap both feeds are judged (clean).
   - The count dates on CO1's what-loaded line come from the saved read's `as_of` when it has no `ran` field.
   - rules/grading_page.py, rebuilt to Kylor's Stop 1 note on the dry run: the count to grade at the top; one line per
     client; the 9 client cards, then the 14 support notes, each with its five questions; every per-load line, receipt,
     long ERP answer and NOT CHECKED list folded.

2. Hard gates (tests)
   - Suites on the branch: rule output 155/155 (7 soft below threshold); golden set 397/397 plain and --strict;
     claim check 286 outputs, 0 dropped; charter lint PASS (0 hits); read guard PASS (29 reads, the rerun plan pinned);
     path gate PASS; live run, context, harden (8 tests), outputs, ledger tests PASS.
   - Wrong answers that still trip: the 3 added at Stop 1 (CO-L1-quiet-old-question-line,
     CO-L2-support-old-question-line, BC-DO-06-held-on-reply).

3. Evidence kind
   - Fixture: unchanged from Stop 1.
   - Real output: this run, 2026-11-11 (windows ending that day), L1 to L6, 63 reads approved by Kylor and run once
     each through rules/read_guard.py 0.2 and the Postgres MCP, SELECT only, one org per read. 61 saved with receipts
     (private, raw/live_2026-11-11/rerun/); 2 NOT CHECKED and not run again: L2's import-log text read (the
     connection closed) and L5's sent-but-not-saved read (timed out at 30 seconds). No partial result was saved.
     Every import-log read covered its whole window under its cap (L2 5,646 of 8,000 events; L5 8,696 of 15,000 and
     5,989 of 7,000). L2's picture read came back at its 40,000-row LIMIT; the pictures check refuses a read at its
     limit and says NOT CHECKED.
   - Graded: none yet. The private page holds 23 outputs to grade: 9 client cards, 14 support notes.

4. Judgment and experience
   - Judgment: not asked yet (Kylor grades from the page).
   - Experience: run records per client (Kylor, support); support notes (support); client cards as designs only Kylor
     reads (charter, "Who reads what"). Nothing went to any client.

5. Exceptions (the builder's own read of the real output, for Kylor to confirm or overrule; not grades)
   - L6's orders card says "3 orders ... Want us to add all 2": 3 are unsaved, 2 can be restored from the Admin. A
     wrong number on a card.
   - L6's customers card says "these customers" for one customer.
   - L1's confirm-once card: "1 line that link a related item"; the headline ("Your products file covers items that
     aren't in eCat") rests on one line. LOCKED 42(a) covers inventory only, so the question is asked as built.
   - L5's orders note: the ERP's answers carry newlines that split note lines, and the claim check dropped 5 lines
     because the ERP's own message contains the word "because" (the quoted-text limit, KNOWN_LIMITS row 2's kind).
   - L3's orders note flags a $5,300.00 order sent on the run day after one read timeout; the runner passes only the
     day an order was created, so the 24-hour grace may not apply (to verify in step 6).
   - L2's pictures: NOT CHECKED (40,000-row LIMIT reached). A larger LIMIT needs Kylor's yes; never retried here.
   - L5 (Kylor's condition at the yes): 0 of 2,013 inventory loads in 90 days fell in hours the X5 job doesn't run
     (17, 18, 22); no second inventory read is proposed.

6. State after this increment
   - Built: yes. Validated on real output: not yet; the outputs ran on live data and wait for Kylor's grades.
     Accepted: no.

7. What's next
   - Kylor's grades into each run record's `rubric` field and a private grades file, in his words; every "no" or
     "don't send" a trip case; anything under question 3 a fix now (plan/GRADING_RUBRIC.md); then a fresh reviewer.
```

Path: step 5. Moved: the 63 approved reads run (61 saved, 2 NOT CHECKED), run records for six clients, the grading
page on fresh reads, three runner and check faults fixed with tests. Not touched: main, the company repos (git show
only), any org (SELECT only), any client.

## After Stop 2: LOCKED 44 and the three card defects (before Kylor grades)

- **LOCKED 44 (class 44):** CO1 v0.4 treats inventory lines outside eCat as quiet for every client, with or without a
  record line; L6's confirm-once card is now about sales data only, and its inventory count stays on the run record
  and in the support note. The quiet line now reads "expected for this client without a question (LOCKED 44)" instead
  of "this client's record expects". 40 log rows in evals/REGROUND_CHANGES.md; 5 old answers that asked about
  inventory became wrong answers that trip. rules/test_live_run.py's live-shaped CO1 read now uses a products pattern
  (an inventory one is quiet by design) and checks the inventory case stays quiet.
- **The three card defects (class N), each a new pass case and a wrong answer with the old wording that trips:**
  - L6's orders card (OT6 v0.9): it names 3 and asks about "the 2 that can be restored". What the read shows for the
    third goes on the card: SuperCat has its sent copy, but the copy has no order number or no items. Which order, and
    which of the two is missing, is NOT CHECKED in the note (the by-order read wasn't on the list).
    (BC-DO-06-unlisted-restorable)
  - L6's customers card (CR1 v0.7): one customer is singular all the way through: headline, line, question, steps,
    offer, source. (BC-DO-11-one-unnamed; BC-DO-11-failure's saved answer moved with it, class N.)
  - L1's products card (CO1 v0.4): "1 line in your products file links a related item that isn't a product in eCat"
    instead of "Your products file covers items that aren't in eCat"; "1 line that links". Whether it should be a card
    at all is left to Kylor's grade. (CO-one-related-line)
- No new reads. Golden set v0.48: 408/408 plain and --strict; rule output 158/158; claim check 290 outputs, 0 dropped;
  charter lint PASS; path gate PASS; every other suite PASS. Name scan --all: 648 files, 0 hits.
- The grading page is rebuilt on the same fresh reads: still 23 to grade (9 client cards, 14 support notes).
- LOCKED 44 says a fall of 10% or more in what loaded still speaks up. For inventory with no mark, CO1 has no count at
  confirmation to compare against, so it can't judge a fall yet (as for L1, L2 and L4 under 42a since the follow-ups).

## PLAIN_OUTPUT, Stop 2 (2026-11-12): every card and note in three parts (LOCKED 45, 47)

Task note `plan/tasks/PLAIN_OUTPUT.md`; Stop 1 reviewed by the orchestrator (go, with eight fixes). No new reads: the
rerun's saved reads of 2026-11-11. Nothing went to any client; no org was written.

```
1. What was built
   - One renderer (rules/common.py shape()): every client card and support output is what's wrong, why it matters,
     how to fix it, then the one question and reply; counts, ids, sources and "What we checked" go under "Proof:",
     which finish() moves into the support note, folded. A card's support note opens with the same three parts written
     for support (the client named, not addressed), what support does on each reply, and one plain "We couldn't check"
     line made from each check.yml line's new `plain:` words.
   - The plain-words gate (rules/plain_words.py, COMMUNICATION.md's word list) in the charter lint, over every client
     card, support output and the visible part of every support note; plus a three-parts kind and Kylor's 16 "don't
     send" outputs (evals/fixtures/rerun_dont_send.json, names and ids scrubbed by evals/extract/dont_send_build.py),
     each of which must trip.
   - Every check's wording to COMMUNICATION.md (CO1 v0.5, EL1 v0.5, FS1 v0.5, A1 v0.10, OT6 v0.10 and the templates);
     the ERP by name from the client context record (QuickBooks, NetSuite, Business Central; "your ERP" when unknown).
   - LOCKED 45(a), a card only where a cost can be said: L1's related item is a card (the item is on submitted
     orders in the last year, from the pictures check's saved read); L6's sales lines and L6's unsaved orders are
     support only (accepted at Stop 1); a related item no order names, a story or supplement line, or a file SuperCat
     makes go to support. 7 client cards, 16 support notes on the six clients.
   - LOCKED 47(a): a confirm-once mark on a related-item or supplement line lists its item numbers (the loader refuses
     a whole-kind mark); a new item asks again. 47(b): L1-D3 and L1-D4 Verified with DEPLOY-HELM; FS1 now watches L1's
     Sales Portal invoices and orders and finds October 29 and November 3 missed (checked against ledger_counts_227).
   - Stop 1 review fixes: L1's missed-loads note gives the latest update of the day (customers 13:19, inventory 15:15)
     and covers every missed day (five gaps, each with the update before and after); L2's card gives June 25 to
     August 7 and says the 4 orders are still not in the ERP as of November 11 (a1_failed_287: is_exported false,
     one try each); L5's card gives "within about 4 hours for customers and 33 minutes for products"; no saved read
     holds the related item's name, so the card uses the number.
   - rules/rubric.json v0.2: three questions (LOCKED 45c). rules/grading_page.py: each output as its reader sees it, a
     verifier's checked mark per output (unset: "Not yet checked by the verifier"), proof folded.

2. Hard gates
   - Rule output 162/162 (7 soft below threshold; 27 recorded misses, unchanged); golden set v0.49 428/428 plain and
     --strict; claim check 300 outputs, 0 dropped, 0 cards failed; charter lint PASS (0 hits, with plain_words,
     three_parts and dont_send_passes); foundation, read guard, live run, harden, context (35 refusals) PASS; path gate
     PASS.
   - Saved answers: 172 changed, logged before and after in evals/REGROUND_CHANGES.md (classes 45 and 47, 706 rows).
     An assertion value that left a card was moved to where it now lives (the note's proof or the run-record line);
     a value nowhere in the new output is listed on its own row, and its case pins the new headline instead. Two
     values were superseded by LOCKED 45(a) (the old ban on the heading "How to fix it:"). 20 new cases: the 16
     don't-send trips, and four for 45(a) and 47(a) (CO-related-no-orders, CO-related-ordered, CO-item-mark-new-item,
     CO-item-mark-quiet).

3. Evidence kind
   - Fixture: the golden set as above.
   - Real output: the six clients re-run on the saved reads (private runs/rerun_2026-11-11_plain/); every one of the 23
     outputs passes the gate. Not validated: no person has read them, and no verifier has checked them.

4. State after this increment
   - Built: yes. Validated on real output: no. Accepted: no.

5. What's next
   - A fresh verifier re-derives every number, name, date, cause and step from the saved reads and server code and sets
     each output's checked mark; then Kylor grades on the three questions (private
     reports/rerun_grading_plain_2026-11-12.html); then a fresh reviewer; merge squashed.
```

Known limits of this increment (for the orchestrator to sort): the support voice is a word map (it may read stiffly in
a sentence it wasn't written for); the sentence-style checks (A2, A3, the older A1 path) get one generic why and fix
each; the hand answers of recorded misses were rewritten by hand, facts kept; the CO1 cost test reuses the pictures
check's "ordered" read (365 days, submitted orders), so a client with no pictures read gets no related-item card.

## Rebuild (for the verifier; no read runs, nothing reaches a client)

From the repo root, on `do/rerun`. Every input is a saved read; the runner opens no database connection for these.

```
# 1. The run records, one per client, from the rerun's saved reads of 2026-11-11 (private)
python3 -I agents/data_ops/rules/run_live.py --rerun 2026-11-11 --out ~/scratch/dataops/private/runs/rerun_2026-11-11_plain
#    reads:   ~/scratch/dataops/private/raw/live_2026-11-11/rerun/<read>_<org id>.json (61 saved, each with its receipt)
#    writes:  ~/scratch/dataops/private/runs/rerun_2026-11-11_plain/live-run-L1-2026-11-11.json ... L6
#    in each: skills[].checks[] with card (a client card), support (a support output), note (the support note; its
#    folded proof is everything under "Proof:"), record_line, record (reads, receipts, rule, code commit)

# 2. Each output's hash, which a mark must carry
python3 -I agents/data_ops/rules/grading_page.py --hashes ~/scratch/dataops/private/runs/rerun_2026-11-11_plain

# 3. The private grading page (three questions, a checked mark per output)
python3 -I agents/data_ops/rules/grading_page.py --runs ~/scratch/dataops/private/runs/rerun_2026-11-11_plain \
  --out ~/scratch/dataops/private/reports/rerun_grading_plain_2026-11-12.html \
  --baseline ~/scratch/dataops/private/runs/rerun_2026-11-11 --title "The graded rerun, plain output (LOCKED 45)"
```

Where a `verified` mark lives: not in the run records (step 1 rewrites them), but in
`~/scratch/dataops/private/runs/rerun_2026-11-11_plain/verified.json`, one entry per output, keyed `<live code>:<check
key>` as step 2 prints them:

```
{"L1:CO1": {"by": "verifier session <id>", "at": "2026-11-12", "sha256": "<from step 2>", "notes": "what was re-derived"}}
```

The page (step 3) shows an output as checked only when its entry's `sha256` matches the output as it now stands; an
output that changed after it was checked shows "checked an earlier version: check it again". The builder never writes
this file. Suites: `python3 -I agents/data_ops/rules/run_rules.py`, the golden set plain and `--strict`
(`~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json`), and
`python3 -I agents/data_ops/plan/check_path.py`.

## The verifier's ten fixes (2026-11-12)

From `evals/VERIFY_2026-11-12.md` on `do/rerun-verify` (`c853c2f11`), with the orchestrator's calls. No new reads.
- A1: the QuickBooks exporter, X1 (client context record L2-X2, source CODE-X1-EXPORT) and NetSuite email the error
  recipients on every failed try; the 3-try line stays only for the others (X5). The card no longer says who was told.
  An order under a day old when the read ran is left out (the read's own time, from its receipt). L1's counted total
  stays in the proof; the note says the 857 and one unidentified order couldn't be checked. L2's card says the ERP
  sent each order back and eCat hasn't sent it again, not that it isn't in the ERP; the note says we can't see
  whether it was entered by hand. "Submitted" replaces "sent from the iPad" (no read has the order's source).
- OT6: no cause, no "on us", no "iPads show it as sent"; the Order Recovery step says which days (the page lists
  older ones too); the rest is "has an order saved", and deleted or hidden orders are a not-checked line.
- Pictures: a read at its row limit says the look couldn't finish and nothing was counted.
- CO1: one item missing on several products says how many, the list in the proof; "add it to", not "add it back".
- CR1: Tools → Import Data → Customers (`layouts/_navigation.html.erb:224-231` at `d7ba05930`).
- Each wrong claim is a trip case (VERIFY-01 to VERIFY-10, two with constructed pass cases); golden set 440/440.
- Outputs changed: L1 A1, L1 CO1, L2 A1, L2 OT6, L2 pictures, L3 A1, L3 OT6, L4 CO1, L6 CR1, L6 OT6; and two the
  verifier had marked, through lines every run of their check now carries: L4 OT6 (the deleted-orders line) and
  L5 A1. Their marks no longer match and the page shows them as to be checked again.

## The verifier's re-check: six fixes (2026-11-12)

From the re-check rows in `evals/VERIFY_2026-11-12.md` on `do/rerun-verify` (`eb4cf68b6`), with the orchestrator's
calls. No new reads.

- The order proofs state the counts as the read gives them: "855 of the 879 orders submitted in the window were sent to
  QuickBooks" (L1), "98 of the 108 orders submitted in the window were sent to your ERP" (L2). "From the iPad" is gone
  (no read gives an order's source), and so is the counted total stated as fact: the "Not in your ERP" tail now ends
  "855 of the 879 orders submitted in the window were sent to your ERP; the 22 above are left out." L3's run-record
  line now reads "Every order submitted in this period was sent to NetSuite".
- `checks/BC-DO-06/check.yml:98` and the sent-not-saved notes (L2, L3, L4, L6): "the read matches an order by its number
  or the id the iPad gave it".
- L2 and L3 sent-not-saved cards, "Why it matters": "It isn't in Admin Console → Orders and wasn't sent to <ERP> from
  eCat. The iPad emailed it, so if nobody entered it from that email, it won't ship." Both stay client cards.
- Trip cases: VERIFY-11-counted-in-proof, VERIFY-12-number-only, VERIFY-13-wont-ship-until-then, with
  VERIFY-13-sent-not-saved-push as their pass case (constructed: HD-L2-OT6's reads with L3's context record, whose
  orders go to NetSuite on submit). Class 45 log rows in `REGROUND_CHANGES.md`. Golden set 444/444 plain and `--strict`.
- Outputs changed: L1 A1, L2 A1, L2 OT6, L3 OT6, L4 OT6, L6 OT6; and two the verifier had marked: L3 A1 (its
  run-record line) and L5 A1 (its proof tail). Their marks no longer match.

## The verifier's last fix (2026-11-12)

L2 and L3 sent-not-saved cards, "Why it matters": "The iPad emailed it" is gone (no read covers the org's Email Orders
setting). Now: "It isn't in Admin Console → Orders and wasn't sent to <ERP> from eCat, so unless someone entered it in
<ERP> another way, it won't ship." Trip case VERIFY-14-ipad-emailed; class 45 logged; golden set 445/445 plain and
`--strict`. Outputs changed: L2 OT6, L3 OT6.
