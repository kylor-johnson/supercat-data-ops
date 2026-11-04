# What "lost orders" and "duplicate orders" actually mean, and the plan forward

Written 2026-10-30 after Kylor flagged that "lost orders" was being conflated with the summer incident.
Every claim is **Verified** with its source or marked **Inferred**. Orgs are pseudonyms (key in private
`fixture_orgs.md`). Staff are named by role.

Sources read in full: Jira SERV-2394 family (SERV-2428, -2429, -2434, -2435, -2459, -2461, -2462, -2464,
-2466, -2467, -2472, -2482, -2498, -2501) with all comments; HelpScout threads for F26, F28 and F29
(#14777, #14871, #14877, #14919, #14942, #14946, #15082, #15100, #15111, #15233, #15266, #15394, #15444,
#15498); supercat_server `origin/master` `66c0651` (`app/services/orders/create.rb`, Order Recovery
controller and sidebar); the iOS app repo PR #911 and release branches 2026.2.9 to 2026.4.1; read-only
Postgres for one org (F26).

## 1. "Lost order" is at least six different failures

An order passes through four places: the rep's iPad, SuperCat's draft copy (`shared_order_drafts`),
SuperCat's order (`orders`), and the customer's ERP. "Lost" has been used for a break at every one of
them.

| # | What happened | Where it broke | What SuperCat's data shows | Evidence | State now |
|---|---|---|---|---|---|
| L1 | **Never reached SuperCat.** The iPad lost the rep's identity, numbered the order `0-…`, emailed the confirmation and never sent it | iPad | Nothing. At most a gap in the rep's order sequence | SERV-2394, SERV-2429 (F30: one order, gap at 645 in 495 to 651) | App fix shipped (blocks `0-` orders, atomic writes); engineering: "already solved at the app layer". Only reps still on old builds are exposed |
| L2 | **Reached SuperCat as a draft, never became an order.** Background submit was fire-and-forget; a 422 or dropped connection left the iPad saying "submitted" | iPad to server | `shared_order_drafts` with `isSubmitted = 1` and no `orders` row | SERV-2435: 942 drafts, 65 orgs, Jan to Jul 2026. Support restored 20 of 23 on first test; 3 failed on duplicate PO | iPad build 20260717 surfaces failures and flags orders unconfirmed after an hour. **Correction (`plan/history/BUILD_DEFECT_MAP.md`): the flag and re-queue were pulled with the July rollback and are on no later build; 20260808 also lacks the failure notice.** Admin **Order Recovery** page lists and restores these (`shared_order_draft_recoveries`, visible to org admins in the new Admin UI) |
| L3 | **Suppressed by the replay guard.** After the August replay storm, the server answers "success" for an order whose id it saw more than 30 days ago, without storing it, unless the rep is on build 20260808 or newer | Server | A draft, and no order | `create.rb` (`uuid_already_received?`, `PROBABLE_REPLAY_AGE = 30.days`, `QUEUE_MIGRATION_BUILD = "20260808"`); SERV-2464 (F24: two new orders silently dropped); SERV-2459 (revisions dropped at F31, F30, F34, F27) | **Still in production code.** Engineering chose not to change the guard; the workaround is to lift it per org (only one org is on the bypass list) |
| L4 | **Stored, but held from the ERP.** The server keeps a submission it cannot verify and sets `to_export = false` | Server to ERP | An order with `to_export = false`, never exported. Only a Rollbar info line says why | `create.rb` `hold_from_export`; F26 #15082 ("held because you think they might be duplicates") | Still in production code. **Our A1 cannot see these**: it counts only `to_export` orders with a failed push |
| L5 | **Stored, push to the ERP failed, not resent** | Server to ERP | `to_export`, `num_failures >= 1`, not exported | A1, BC-DO-01 (13 golden cases) | Built as a rule |
| L6 | **In SuperCat, missing from the rep's own iPad** | iPad display | Server copy intact | SERV-2434 (swipe-delete most plausible), SERV-2498 | A QR recovery path exists; not a data problem |

Not lost orders, though they get reported as such:

- **Showroom carts clearing** (F28 #15444; F29 #15498, SERV-2501): unsubmitted carts in a feature still
  on trial. No order existed.
- **Portal invoices not loading** (SERV-2482): a fatal import at 36 orgs from one code change on 11 Sep.
  A file problem, not an order problem.
- **Open orders hidden from a location's users** (SERV-2472): a visibility design gap for chain accounts.

### The readout you shared, claim by claim

> Order/cart data vanishing theme (F26, F28, F29) traced to SERV-2467,
> which is Done in Jira but whose historical iOS pull request 911 remains open; remaining step is
> confirming the fix against the still-open tickets.

| Claim | Verdict |
|---|---|
| One theme across the three orgs | **No.** F26: the app crashed after Submit; most orders landed, and reps resubmitted, creating real duplicates (#15233). F28: showroom carts clearing, a trial feature (#15444). F29: "continue order" gone in showroom mode (#15498). Three causes |
| Traced to SERV-2467 | **Only F26, and only partly.** SERV-2467 is a crash drawing order notes after Submit. At F33 orders landed despite the crash (Jira comment, 27 Aug). One F26 order (8 Sep) never reached the server; support's note says "I think this one is actually related to SERV-2467". That is Inferred, not traced |
| Done in Jira | True, but Done does not mean verified. SERV-2435, -2443, -2420, -2429, -2431, -2434 and -2467 were all resolved between 13:49 and 13:50 on 26 Oct, a bulk close |
| PR #911 remains open | True and misleading. The same fix is commit `4ca06962e` on `release/2026.2.10`, `2026.3.1` and `2026.4.1`; PR #911 targets 2.9 and was never merged. Support told F26 the fix shipped in 2026.3.1 (build 20260909) on 17 Sep (#15233). `master` does not carry it, and is not the release line |
| Still-open tickets | **False.** All 14 HelpScout threads for these orgs are closed |
| Remaining step: confirm against tickets | **Wrong test.** Tickets cannot confirm a crash fix. The test is who is still on a build without it. F26 today: 31 reps on 20260909, 3 on 20260828 (without the fix, last seen 18 Oct), 2 on 20260808, 1 on 20251107, which predates the July silent-loss fix too (Verified, `login_events`, last 30 days) |

## 2. "Duplicate order" is five different things

| # | What | Evidence | Is it a data-ops finding? |
|---|---|---|---|
| D1 | **The August replay storm.** Build 20260728 re-sent historical orders on every sync, 4 to 8 Aug | #14919, #14946, #15100, #15111 (F26 alone: 423 duplicates deleted from the console) | No. A platform incident, cleaned by deleting rows; the rows no longer exist to measure. Clients were told no duplicates reached their ERP. Research pages cite "42 ERP-exported" and support notes cite a "Tier 1 list" with duplicate dollar values for F30 and F34. **Conflicting sources, not resolved here** |
| D2 | **Reps resubmitting after the crash** | F26 #15233: "multiple reps submit duplicate orders thinking the first one did not go through" | Yes: two real orders, same customer and lines, minutes apart, different order numbers |
| D3 | **Revisions** (`-1`, `-2` suffix, same id) | `order.rb` resubmission numbering; DO-11 analysis: 297 of 404 post-fix repeats changed total | No. Normal edits |
| D4 | **Same order, same total and customer, sent to the ERP twice, 30+ days apart** | DO-11 analysis after the final guard change (12 Aug): 91 at 5 orgs, 66 in one (`evals/QUESTIONS_for_Brent.md`) | **Maybe.** Whether the ERP connector treats a second payload with the same id as an update or a new order is not visible from our side. Still open |
| D5 | **Same PO twice** | SERV-2435 restore failures; F28 #14877 ("Customer PO# Already Exists") | It is the refusal reason, not a duplicate; already in A1's error classes |

**Correction to `plan/history/RESEARCH_BOARD_REVIEW.md`:** it cited SERV-2435's 942 orders as BC-DO-01's scale case.
That is wrong: those orders never became SuperCat orders (L2); BC-DO-01 covers L5. It also called DO-11
evidence "independent agreement" with the storm; the storm (D1) and DO-11 (D4) are different things.

## 3. What this means

1. **Order truth is the core of this agent, and the platform has no one watching what is left after
   the fixes.** Engineering fixed each mechanism (app identity guard, failure surfacing, Order Recovery,
   replay guard, crash fix) and closed the tickets in bulk. Nobody measures whether any order still falls
   into L1 to L5. That residual watch is exactly a data-ops job, and the evidence is real: 942 orders in
   L2 before anyone looked.
2. **The guards that stopped the storm now create their own silent cases (L3, L4).** They are working
   as designed and still invisible to the admin. A1 misses L4 entirely.
3. **The single best leading signal is the app build each rep runs.** L1, L2, the replay storm and the
   crash were each tied to specific builds. `login_events.ipad_release` tells, per org and per rep, who
   is still exposed. It is read-only, per org, and the admin can act on it ("ask these 4 reps to
   update").
4. **"Lost" must never be said without the class.** "Your rep's order never reached SuperCat" and
   "SuperCat has it, the ERP push failed" need different fixes from different people.
5. **`to_export = false` means different things by org.** At F26, 1,593 of 1,630 orders since July have it
   and none is marked exported: the org does not use push export (Verified, `orders`, F26, 2026-10-30). A held order is only
   detectable in an org that pushes.

## 4. The plan, on Felix's parts

The same parts Felix is graded on (ADR 006), filled in for this agent, using only the Felix plumbing that
fits a read-only data agent with no model (`FELIX_PARTS_MAP.md`, "Take and skip"). Owner today is Kylor
for every part; step 5 below writes who can hold each.

| Part | What it decides here | Work to do |
|---|---|---|
| **R1 Tools** | Which facts exist and what each field means | A field legend for the order chain: `isSubmitted = 1` means the iPad marked it, not that SuperCat stored it; `to_export = false` means held only in push orgs; `num_failures`; `ipad_release` builds mapped to known defects; Done in Jira is not fixed. The meaning travels with every result, not only in this table. Reads: `orders`, `shared_order_drafts`, `login_events`, `import_events`, `product_images` |
| **R2 Context** | What the agent is told about each org before it speaks | An org briefing: export method (push, pull, none), builds in use, open tickets the admin already knows about, guard bypass on or off, patterns marked intended |
| **R3 Instructions** | How it says it | One sentence template per class (L1 to L5, D2, D4, pictures, files). Banned words: "lost" without a class, "duplicate" for a revision, "none reached your ERP" without export evidence |
| **R4 Orchestration** | Which checks run, for whom, when to stop | One org per run, set by code when the run starts and passed to every read; never a value a check picks. Checks chosen by org type (push vs pull). Fleet reads only for SuperCat, never shown to a customer. Stop and say NOT CHECKED when a read fails |
| **R5 Verification** | Is each claim backed | N of M on every result; class named; build-to-defect mapping cited; no cause the data does not show. Banned words checked on every output before it is shown |
| **R6 Actions and presentation** | What the admin sees and may do | Lead with the count and the one next step (update these reps; open Order Recovery; resend). Read-only; drafts only; the admin acts |
| **C1 Observe** | Every run recorded | HC-DO-01 run record, one JSON file per run, gaps marked on purpose. Kept in the private folder only: it holds client order data |
| **C2 Evaluate** | Cases and the runner | New golden pairs from these tickets (below); the factory runner, unchanged |
| **C3 Release** | What ships together | Release record pins rules, golden set, build-to-defect map, upstream checks |

## 5. Contracts this adds or changes (cases before code)

| Contract | Change | First cases |
|---|---|---|
| **BC-DO-01** order did not reach the ERP | Scope stated as L5 only; add L4 (held, push orgs only) as its own class | Held order in a push org (failure); `to_export = false` in a pull org (counterexample: silent) |
| **BC-DO-06** (new) orders the rep sent that SuperCat never stored | L2 from drafts with no order (DO-04's fixtures); L3 named as the guard when a matching older id exists | F9 (DO-04 failure); a recovered draft (silent); a draft whose older id is 30+ days old (says "held back by the replay guard", not "lost") |
| **BC-DO-07** (new) reps on an app build that can lose or duplicate orders | `login_events.ipad_release` per rep against a pinned build-to-defect map | F26 as of today (4 reps exposed); an org all on 20260909 (silent); a rep with no login in 30 days (NOT CHECKED, not "safe") |
| **BC-DO-10** (parked; was BC-DO-08 until 2026-11-03, when that id went to the inventory overwrite check) same order in the ERP twice | D4. Waits on the ERP-connector question | Existing DO-11 fixtures |
| BC-DO-02 to 05 | Unchanged | — |

## 6. Sequence

Each step ends on evidence. No dates.

1. **Kylor reviews this and step 1.** Done 2026-10-30; see "Kylor's calls" below.
2. **Build-to-defect map** (R1). From the Jira tickets and release branches: which builds carry the
   identity fix, the failure-surfacing fix, the replay migration, the crash fix. *Ends when:* every build
   seen in `login_events` in the last 30 days at the ticket orgs is mapped or marked unknown, and
   engineering has given feedback on the map.
3. **Order truth, first real use** (BC-DO-06 and BC-DO-07, then BC-DO-01's L4). Golden pairs first, then
   read-only checks, run org by org on the ticket orgs. *Ends when:* the checks reproduce what support
   found by hand at F26 and F31 for the summer (from audit logs and drafts), and one admin has acted on a
   BC-DO-07 result.
4. **Pictures** (BC-DO-05). As planned. *Ends when:* it reproduces support's answers and one ticket is
   answered from it.
5. **Owners and gates** written honestly; **Gate 3**; **first observable run**
   (`plan/history/FELIX_FOUNDATION_CHECK.md` steps 3 to 5).

Order truth moves ahead of pictures: higher severity (orders and revenue), fixtures already exist
(DO-04), and the platform fixes have never been measured as a whole.

### Kylor's calls, 2026-10-30

1. **Order truth before pictures.** Yes.
2. **One fleet count of L2 to L4 across active orgs,** read-only, once. Yes. It is the one allowed
   exception to one org at a time; say how many queries before running them.
3. **No model in phase 1.** The checks are fixed rules with sentence templates.
4. **Read-only in phase 1.** The A1 resend fixer (`plan/history/SPEC_A1_RESEND.md`) is parked until a decision on
   writes. The admin resends; the agent says what to resend.
5. **Run records stay in the private folder** until there is a capture policy.
6. **Engineering questions** go in `../evals/QUESTIONS_for_Brent.md` for Kylor to send. Assume Kylor
   alone holds every part in phase 1 until he says otherwise.
7. **Felix is the foundation, not the template.** Take its plumbing where it fits a data agent; skip
   and do not cite what is about a sales assistant (`FELIX_PARTS_MAP.md`, "Take and skip").

## 7. Open, for feedback or access

- **Fleet counts.** Every number above for F26 came from one org. A one-time count of L2 to L4 across
  active orgs is approved (Kylor, 2026-10-30); not yet run.
- **Engineering** (in `../evals/QUESTIONS_for_Brent.md`, for Kylor to send): the build-to-defect map; whether the replay guard can now be lifted fleet-wide (it
  creates L3); whether a hold reason can be stored on the order rather than only in Rollbar (L4).
- **Support:** whether the August duplicates reached any ERP (D1 sources conflict).
- **ERP connectors:** whether a second payload with the same order id updates or duplicates (D4).

## 8. Measured 2 and 3 November 2026 (step 3 run on all twelve ticket-family orgs; details in `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, `plan/history/BUILD_DEFECT_MAP.md` and `../evals/FLEET_COUNT_2026-11-02.md`)

Corrections to §1 to §3, read-only, one org per query, plus the one approved fleet count.

1. **"Sent" has one record: the server's audit log** (`order submission`, written before the order is
   created). Drafts cannot date a submission: a draft's `created_at` and `submitDate` are its last sync
   (a draft dated 28 Oct held a revision the server received once, on 5 Aug). DO-04's read is a presence
   signal; BC-DO-06 reads the audit log, **by order, on the rep's last send**.
2. **A same-content resend is a repeat, not a loss.** The server answers success without a new row when the
   header and lines match (`is_order_resubmission?`); the iPad numbers it `-1`. Nine at F34, four at F24, one
   at F29 since September. Counting by order number calls them lost; counting by order does not.
3. **After the fixes, "received and never stored" is small and concrete.** Twelve orgs, 1 Sep to 2 Nov:
   8 orders (F29 4, F24 3, F28 1), each a new order from one rep, each still on the iPad, 7 of them on the
   org's own Order Recovery page right now. Zero swallowed revisions. L3 by the guard needs a rep on a build
   below 20260808 sending an old-uuid revision; none did in the window.
4. **The storm's residual is still open.** August by order: F26 5,438 sent, 268 changed revisions received
   and never stored; F31 7,270 sent, 227. Every one still has a sent copy on the iPad and none is on Order
   Recovery (the page matches by uuid, so a revision of a stored order never shows). Support's own August
   cases are among them: three at F26, one rep's `-1` to `-5` at F31, one at F39, all still not stored on
   3 Nov. Whether each was a real change or a replay with a wrong total is Inferred either way.
5. **L2 continues after the fixes fleet-wide**: by the Admin's rule, 87 submitted drafts with no order synced
   since 13 Aug in 20 orgs, 29 since October (a floor). Restorable from the Admin page; nobody is told.
6. **L4 is rare**: 3 held orders in 3 of 16 push orgs since 13 Aug. A1 cannot see them. Read per org on
   2 Nov (18 active push orgs; rule OT1-L4): two are Quotes ($506.00 at F38, $10,029.00 at F37) never sent to
   an ERP that took every other Quote; the third (F34) is a $0, typeless revision of an order the ERP took in
   2018. The two Quotes do not meet the submit path's hold rule (no older uuid copy, one day old) and were
   created 15 ms apart in two orgs, so a batch made them, not the iPad (Inferred). The order page's Resend
   sends nothing for a held order (Verified, code).
7. **Builds**: at twelve orgs, 78 of 526 reps seen in 30 days are on an exposed build; 12 on builds the map
   does not know. F29 is the one org fully on 20260909. Fleet-wide, 66 of 1,949 reps are still on builds
   the replay guard affects. **No forced update is in force**: the per-org gate was cleared after the storm
   and is empty everywhere. 20260822 is 2.9 (inferred); 20260805 is 2.5 plus the restricted re-queue
   (verified). From 20260818 the iPad marks an unconfirmed order with a status text after an hour; nothing
   resends.
8. **Jira:** SERV-2459 and SERV-2466 are still To Do; not part of the 26 Oct bulk close.
9a. **What support reviewed is orders, not a period** (SERV-2459, read 3 Nov). Support went through the orders each
   org named (F26: six, F31 family: 18, F34: nine, F30 and F27: one each). Of August's open orders, 1 of 268 at
   F26 and 1 of 227 at F31 match those lists by base number. All 268 at F26 and 222 at F31 were last sent 4 to 12
   Aug; 5 at F31 on 13 Aug. 266 of 268 and 209 of 227 are revisions of an order more than 30 days older than the
   send (the shape the replay guard was built for; what each was is Inferred). The reviewed-period input names the
   reviewed ones as reviewed and the rest of the storm window as set aside by decision (OT6 v0.3).
9. **The audit log has no date index.** Three reads timed out at 30 s. L3 fleet-wide is NOT CHECKED.
