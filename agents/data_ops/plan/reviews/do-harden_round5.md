# Review: do/harden, round 5 (hardening, main track step 2, with LOCKED 27 and 28 folded in)

Reviewed 2026-11-10 by a fresh reviewer from `plan/REVIEW_PROMPT.md` (main at `a3c94a0`). Branch `do/harden` at
`18f387b` (round 4 was at `2d285f5`; its fixes and LOCKED 27 and 28 came after), checked out in a throwaway worktree.
Task note `plan/tasks/HARDEN.md`. No database reads. I reran `rules/run_live.py` on the saved 2026-11-06 reads into a
scratch folder (deleted after) and re-derived every number on the four clients' outputs from the reads themselves.

## Verdict: FIX FIRST

Round 4's fixes hold, every suite is green, the item 28 edits are exactly what Kylor approved, and the repo diff is
clean of names. But two live outputs state something the saved reads contradict. L2's new card says "Your ERP refused
1 order", when the ERP refused 8 of the 9 orders, and at least 2 more of them were refused on the client's own data,
which LOCKED 27 says get the card. And L4's clean inventory line says "the same file each time" over 34 loads, when
two different files took turns on October 7 to 14. Separately, a real client name sits in a review file on main, and
the name scan can't see it.

## What's right

Every other number on L1 to L4 (about 120 of them, table below) re-derives from its saved read. My rerun matches the
worker's code version and outputs. The L2 waiting-orders read matches the session log row for row. The three changed
cases are exactly LOCKED 28's edits, and their wrong answers still trip.

## Fix now

1. **L2's card and run-record line undercount the orders the ERP refused, against LOCKED 27.** Who: the worker.
   - **The output.** "Your ERP refused 1 order ($31,219.00) from your reps", on both the card and the run-record
     line (A1 v0.5, `rules/a1_push_not_resent.py` `refused_on_client_data`).
   - **The read.** `a1_waiting_287.json` matches the session log row for row. On their latest try, 8 of the 9
     counted orders carry the ERP's own 400 ("Hard Error(s) Found - No Order Created"). The 9th has only SuperCat's
     check ("Warehouse custom field is required", $495.00). The 8 split like this:
     - ship-to not on file: 1 order, $31,219.00 (on the card);
     - customer on credit hold: 1 order, $6,985.00;
     - invalid promo code: 1 order, $28,392.00;
     - customer PO# already exists: 5 orders, $29,173.23.
   - **Why it's a LOCKED breach.**
     - LOCKED 27: "An order your ERP refused on the client's own data … gets a card design … A rejection on
       SuperCat's own side (our check, our export) stays support-only."
     - The credit hold is the customer's own state in the client's ERP.
     - The promo code is the order's own `promocode` field. The exporter at supercat_server `438ddbbd3`
       (the X1 exporter's order hash) sends `'PromoCode' => order.get_additional_field('promocode')`,
       next to `'ShipTo' => external_ship_to_code(order)`, which the worker already accepted as the client's data.
     - Neither refusal is SuperCat's side, so the match is narrower than the item.
     - The evidence record (section 5) calls the credit hold and the promo code "Kylor's call". The item already
       made that call.
   - **What may stay support-only.** The 5 "PO# already exists" orders. The worker's reason holds under the
     charter: the ERP may already hold the order ("Flag what may not be a problem"). Say that on their note line.
   - **Fix:**
     - Count the ERP's own 4xx refusals that name the client's data: no record on file, credit hold, invalid promo.
       L2's card then reads 3 orders ($66,596.00), with each answer in the ERP's words under Details.
     - Keep "PO# already exists" and SuperCat's own checks off the card, with the reason in the note.
     - Rebuild HD-I27-ship-to-card. It's new on this branch and pins "refused 1 order" and bans "PO# Already Exists".
       Keep a wrong answer that is the 1-order card.

2. **L4's clean inventory line says one file loaded every time; the read shows two files taking turns.** Who: the
   worker.
   - **The output.** "Inventory files: clean. One inventory file is loading. 34 inventory loads from 2026-10-07 to
     2026-11-06 07:01 UTC, the same file each time." (`templates.json` BC-DO-08 `happened_one_shape`).
   - **The read.** `ledger_counts_273.json`, Inventory feed since October 7. The inventory warning block comes in
     three sizes, more than OW1's 2x apart (`SIZE_RATIO`), which is its own sign of different files:
     - 3,334 characters (34 warnings): October 7, 8, 10, 11 and 12;
     - 25,066 characters (257 warnings): October 8, 9, 10, 12, 13 and 14;
     - about 86,600 to 90,600 characters (896 to 936 warnings): every day from October 15.
   - **Same mornings.** On October 8, 10 and 12, the first two loaded a minute apart. Every inventory load replaces
     the whole inventory, so only the second file's stock stood on those days. This is F15's real incident (two
     collection files replacing each other; the check's own docstring cites it).
   - **Why the line says clean.** The window holds only 2 returns, under `RETURNS_MIN` 4, and every non-alternating
     case falls through to "the same file each time" (`bc_do_08_inventory_overwrite.py`, the final `else`).
   - **Fix:**
     - Say "the same file each time" only when the window holds one file shape.
     - Otherwise name the shapes and dates. The existing `happened_stopped` ("Two different inventory files took
       turns until October 14. The same file has loaded every time since October 15.") already fits.
     - Freeze L4's loads as a golden case with its opposite.

3. **A real client name is in the repo, and the name scan misses it.** Who: the orchestrator (the line), the worker
   (the scan).
   - **Where.** `plan/reviews/do-harden_round2.md:53` on main (`eddf63b`, not this branch). It quotes a supercat_server
     path whose folder is L2's client name, in lower case. The private key lists it (`private/export_types.txt`,
     `fixture_orgs.md`).
   - **Why the scan misses it.** `evals/extract/name_scan.py` matches export types case-sensitively
     (`re.compile(re.escape(x))`, no `re.I`). The scan over all 441 tracked files says "0 hits".
   - **Fix:**
     - Scrub the path to its X-code (`app/services/<X1>/order_exporter.rb`), as `a1_push_not_resent.py` already
       does.
     - Make the export-type match case-insensitive.
     - Rerun the scan over every tracked file.

## Fix in the next step

- **Release record says A1 v0.3; the code is v0.5.** Also in `RULES.md:14`, `build_record.py:49` and
  `data-ops-v0.yaml:623` and `:1354`. Regenerate after fix 1.
- **The private records are stale.** The run records under `private/runs/harden_2026-11-06/` and the private page
  name `90890a8` and v0.32, and L2's order check there is still support-only. Rerun them after the fixes.
- **The handoff still lists both "Open for Kylor" items.** `SESSION_HANDOFF.md` "Current state" says LOCKED 27 and 28
  close them, then lists both as still open.
- **The order checks' window end date.** "Between May 10 and November 6" (A1 on L1 to L3): `a1_orders` counts
  `submit_date` up to 24 hours before the run (`now() - interval '24 hours'`). So no order from late November 5 or
  November 6 is in the count. Name the cutoff the way RULES.md does ("submitted 24 hours to 180 days ago").
- **"Not in your ERP" on the 5 "PO# already exists" orders.** The ERP says it has the PO number already, so some may
  be in it. The line counts what SuperCat marked sent. Say so for that class.
- **A1's NOT CHECKED line says "configured for your account".** `a1_push_not_resent.py:684`, on a run-record line,
  not a card. It isn't wrong, and it's not the banned phrase. Reword it when the file is next touched.

## Defer (added to `plan/KNOWN_LIMITS.md` in this commit)

- **RV1's "most frequent" pattern splits one importer message by item-code shape.** L2: "materials truncated" is
  30,788 warnings; the line shows 12,966 (digit-only codes). "Missing upcvalue" is 5,712; the line shows 3,357.
- **Two quote escapes in the claim check** (rounds 3 and 4). Neither has occurred on real output.
- **F44's and MS-S4b's hand-answer notes paraphrase one older line** that the rule quotes from the log. It's outside
  item 28's edits.

## Number by number: L1 to L4 from the saved 2026-11-06 reads

Reads are the saved files under `private/raw/live_2026-11-06/live_run/` (suffix = org id: L1 227, L2 287, L3 302,
L4 273). "Holds" means I recomputed it from the read's rows, not from the rule's code.

| Client · check | Number on the output | Read | Re-derived | Holds |
|---|---|---|---|---|
| L1 · refused lines (RV1) | 110 imports in 30 days; 133 loads | `ledger_text_227` (events and blocks since Oct 7) | 110; 133 | yes |
| L1 · RV1 | 16 files with refused rows or warnings | same | 16 (5 Products, 2 Customers, 9 Inventory) | yes |
| L1 · RV1 | Inventory 9 of 26 files, 273 warnings (272 + 1) | same | 9 of 26; 273 | yes |
| L1 · RV1 | Products 5 of 12, 79 refused, 16 warnings | same | 5 of 12; 79; 16 | yes |
| L1 · RV1 | Customers 2 of 31, 49 refused | same | 2 of 31; 49 | yes |
| L1 · files refused whole (DO-06) | 110 of 110, none refused | `ledger_counts_227` | 110; 0 fatal | yes |
| L1 · customers (CR1) | 39 files, Aug 11 to Nov 6, none turned away | `ledger_counts_227` | 39; Aug 11 12:45 to Nov 6 06:10; 0 fatal | yes |
| L1 · CR1 | Sep 28: 1 row; Oct 7 to 8: 2 files, up to 47 | same | Sep 28 18:31: 1; Oct 7 19:15: 47; Oct 8 14:41: 2 | yes |
| L1 · CR1 | 865 customers now | `cr1_count_227` | 865 | yes |
| L1 · inventory (OW1) | NOT CHECKED, 26 loads in window | `ledger_counts_227` | 26 | yes |
| L1 · feeds (FS1) | 0 of 6 daily; Customers missed Nov 2, 3, 5; Inventory missed Nov 3; both Portal feeds missed Oct 29 and Nov 3 | `ledger_counts_227` (days per feed) | 6 feeds; the same missed days; the same daily runs | yes |
| L1 · orders to ERP (A1) | 905 of 905; 881 reached; 24 not | `a1_orders_227` | 905; 881; 24 | yes |
| L1 · A1 | 1 for a customer number, $8,800.00, Oct 27 | `a1_waiting_227` | 1, $8,800.00, Oct 27 | yes |
| L1 · A1 | 22 waiting, no failure, $110,995.69; 23 listed $119,795.69; 1 not listed | `a1_waiting_227` vs `a1_orders_227` | 22, $110,995.69; 23, $119,795.69; 24 − 23 = 1 | yes |
| L1 · A1 note | 24 failed then reached, Oct 1 to Nov 4 | `a1_failed_227` | 24 of 25 exported; Oct 1 to Nov 4 | yes |
| L1 · A1 note | message groups 5 / 2 / 2 / 1 / 1 / 1 / 1 / 6 singles; 6 multi-try with tries and totals | same | the same groups (18 single-try, 6 multi-try with 2, 3, 2, 2, 2, 5 tries) | yes |
| L1 · A1 note | error email to 1 recipient; 0 reached 3 tries | `recipients_227`, `a1_waiting_227` | 1; most tries 1 | yes |
| L1 · held back (L4) | 487 of 487, none held | `l4_held_227` | 487; held 0 | yes |
| L1 · sent and stored (OT6) | 127 of 127 | `ot6_sent_227` | 127 sent, 127 stored | yes |
| L1 · pictures (PX1) | 6,152 active; 6,146 show | `px1_files_227` | 6,152; 6,146 (6 name a file never uploaded) | yes |
| L2 · RV1 | 500 imports, 527 loads, Oct 30 to Nov 6 | `ledger_text_287` | 500 events (the LIMIT); 527 blocks; Oct 30 05:24 to Nov 6 07:49 | yes |
| L2 · RV1 | 27 files with issues, first Oct 31 | same | 27 blocks; first Oct 31 04:04 | yes |
| L2 · RV1 | Products 9 of 9, 344 refused, 63,933 warnings | same | 9; 344; 63,933 | yes |
| L2 · RV1 | "materials truncated" 12,966; "Missing upcvalue" 3,357 | same, decoded | 12,966 and 3,357 for the digit-code shape; 30,788 and 5,712 in all | true of its shape (defer) |
| L2 · RV1 | Customers 1 of 1, 568 (547 + 18 + 3); Inventory 9 of 9, 105; Stories 2 of 9, 6; Taxonomies 6 of 9, 6 | same | the same | yes |
| L2 · DO-06 | 500 of 500, none refused | `ledger_counts_287` | 500; 0 fatal | yes |
| L2 · CR1 card | 126 customers; 112 buyer email + 8 named + 6 more | `ledger_text_287` (Nov 3 block, decoded) | 568 lines; 126 distinct customers; 112 email-only; 14 others | yes |
| L2 · CR1 | 6,022 now; 2 percent | `cr1_count_287` | 6,022; 126 / 6,148 = 2.0% | yes |
| L2 · OW1 | NOT CHECKED, 9 loads | `ledger_counts_287` | 9 | yes |
| L2 · FS1 | 0 of 6 judged (read covers Oct 30 to Nov 6) | `ledger_counts_287` | 6 feeds; Oct 30 to Nov 6 | yes |
| L2 · A1 | 117 of 117; 107 reached; 10 not, $113,205.23 | `a1_orders_287`, `a1_waiting_287` | 106 + 10 + 1 = 117; 98 + 9 = 107; 10; $113,205.23 | yes |
| L2 · A1 | Quote left out $16,941.00; other 8 $65,045.23 | `a1_waiting_287` | yes; $96,264.23 − $31,219.00 = $65,045.23 | yes |
| L2 · A1 card and line | "Your ERP refused 1 order ($31,219.00)", Aug 7 | `a1_waiting_287` (= session log) | the ERP refused 8 on their latest try; 3 on the client's own data ($66,596.00) | **no (fix 1)** |
| L2 · A1 note | 5 failed then reached, May 12 to Aug 5; groups 2 / 1 / 1 + one 2-try ($24,267.00) | `a1_failed_287` | 5 of 15 exported; May 12 to Aug 5; the same groups | yes |
| L2 · A1 note | 1 recipient; 0 reached 3 tries | `recipients_287`, `a1_waiting_287` | 1; most tries 2 | yes |
| L2 · L4 | 38 of 38, none held | `l4_held_287` | 38; 0 | yes |
| L2 · OT6 card | 1 of 29 not stored, restorable; other 28 | `ot6_sent_287` | 29 sent, 28 stored, 1 nothing stored, 1 restorable | yes |
| L2 · PX1 | NOT CHECKED, 40,000 rows read | `px1_files_287` | 40,000 rows (the LIMIT), 0 product rows | yes |
| L3 · RV1 | 12 imports; 1 file, 1 warning | `ledger_text_302` | 12; 1; 1 | yes |
| L3 · DO-06 | 12 of 12, none refused | `ledger_counts_302` | 12; 0 | yes |
| L3 · CR1 | 6 files Sep 16 to Nov 4; Sep 16: 4 rows; 103 now | `ledger_counts_302`, `cr1_count_302` | 6; 4; 103 | yes |
| L3 · OW1 | not applicable, last load Aug 12 | `ledger_counts_302` | 0 in window; last Aug 12 | yes |
| L3 · FS1 | 0 of 4 daily | `ledger_counts_302` | 4 feeds, none daily | yes |
| L3 · A1 | 32 of 32; 10 failed then reached, Oct 17 to 28; groups 5 / 2 / 1 / 1 + one 3-try ($195.00); 0 recipients | `a1_orders_302`, `a1_failed_302`, `recipients_302` | the same | yes (go-live: step 3) |
| L3 · L4 | 33 of 33 | `l4_held_302` | 33; 0 held | yes |
| L3 · OT6 card | 6 of 39 not stored, 6 restorable; other 33 | `ot6_sent_302` | 39 sent, 33 stored, 6, 6 | yes |
| L3 · PX1 | 154 of 154 show | `px1_files_302` | 154; 154 | yes |
| L4 · RV1 | 41 imports; 39 with issues; Inventory 34 of 34, 22,858; Products 5 of 5, 45 | `ledger_text_273` | 41; 39; 34, 22,858; 5, 45 | yes |
| L4 · DO-06 | 41 of 41 | `ledger_counts_273` | 41; 0 fatal | yes |
| L4 · CR1 | 1 file Aug 28; 1,133 now | `ledger_counts_273`, `cr1_count_273` | 1; 1,133 | yes |
| L4 · OW1 | 34 loads, 34 with warnings; 15 collections, 987 of 1,030 | `ledger_counts_273`, `ow1_collections_273` | 34; 34; 15; 987 of 1,030 | yes |
| L4 · OW1 | "the same file each time" | `ledger_counts_273` (block sizes) | three sizes; two took turns Oct 7 to 14 | **no (fix 2)** |
| L4 · FS1 | 1 of 5 daily; Inventory on its usual day | `ledger_counts_273` | 5 feeds; Inventory 91 of 91 days | yes |
| L4 · A1 and L4 | not applicable: Pull | `recipients_273` | export type Pull | yes |
| L4 · OT6 | 0 of 0 | `ot6_sent_273` | 0 | yes |
| L4 · PX1 | 1,033 active; 1,026 show | `px1_files_273` | 1,033; 1,026 (6 no name, 1 never uploaded) | yes |

## Checks, one by one

0. **Who reads it.** Charter lint PASS as a gate (0 hits; client_card_without_note 2). The new card has a headline,
   one line and one question. It has no can't-see wording, no "in your account" and no new offer to change an org.
   The go-live NOT CHECKED line is on the run record and the note only. No item 8 breach.
1. **On the path.** `check_path.py` PASS. Step 2 (LOCKED 30 step 1, finish hardening); Skills 1 to 5; wedge 08 order
   integrity; board cases L1 to L4.
2. **Locked items.** Item 27 is narrower than its text (fix 1). Item 28 is held exactly. Items 26 and 15 are held.
3. **Claims.** Re-derived above. Two are wrong (fixes 1 and 2).
4. **Tests.**
   - Rule output PASS 90/90 (7 soft below threshold; 27 soft missed, 0 caught, 6 no rule).
   - Golden set PASS 253/253 plain and 253/253 `--strict`.
   - Claim check: 177 outputs, 1,726 parts, 0 dropped, 0 cards failed.
   - Foundation PASS (66 claim cases). Read guard PASS (21 reads, 50 refusals, 5 opposites). Live run PASS.
     Harden PASS (6). Path gate PASS. The tree was clean after the run.
   - Two wrong answers, run by hand:
     - F48 with main's old answer FAILs on "Everything else is fine" and both missing "Not in your ERP" lines.
     - HD-I27-ship-to-card with a changed headline FAILs on its card and its run-record line.
5. **Expectation edits.** Against main: 219 unchanged, 34 added (HD-*), 3 changed: F44's failed case, F48 and MS-S4b.
   Each is exactly LOCKED 28's edit (one deletion of "Everything else is fine: ", six added "Not in your ERP" lines,
   each pinned). They're logged as "item 28" in `REGROUND_CHANGES.md`. History copy `golden_set.v0.32.json` is the
   branch's set at `25ca476`, byte for byte. A Kylor yes quoted in LOCKED needs no class letter.
6. **Evidence kept apart.** Built yes, validated no, accepted no. Fixture results and the saved-read rerun are kept
   apart. The two go-live fixtures say they're derived.
7. **Names.** `name_scan.py` over the branch diff: 88 files, 0 hits. My grep of the identifiers I saw in the private
   outputs (customer and order numbers, rep and customer names, an email domain) finds none in the repo. One real name
   is on main in a lower-case path (fix 3).
8. **Records.** History copy kept. The release record was regenerated, but names A1 v0.3 (next step). The handoff was
   updated, with one stale paragraph (next step). Pushed, not merged.
9. **Reads.** None new: nothing under `private/raw/` is newer than round 4.

## Path

Step 2 (LOCKED 30 step 1: finish hardening). Moved: LOCKED 27's card (too narrow, fix 1), LOCKED 28's four saved
answers, round 4's fixes. Not touched: the client context record (step 3), MS-B1, the ticket sweep, the second track,
any alert channel.
