# Harness inventory: order truth (BC-DO-06, BC-DO-07)

Step 3 of `plan/history/ORDER_TRUTH.md` §6, first part, written 2026-11-02 before the checks were built (Felix skills
doc, 30 Oct, via `FELIX_PARTS_MAP.md`, Take): for each contract and each part, what is ready, what is
missing, and whether the gap **blocks** the contract or only **improves** it. Then the test lines in three
columns, then what the checks found when run on the ticket orgs. Orgs are pseudonyms (key in the private
folder). Claims are **Verified** (source given) or **Inferred**.

## Facts learned on the way (R1 field meanings; these travel with every result)

| Fact | Status | Source |
|---|---|---|
| "Sent" has one record on the server: `audit_log_entries`, event `order submission`, written before the order is created, including for submissions later refused or suppressed | Verified | `Orders::Create#call` (`create_audit_log_entry` runs first); SERV-2466 comment ("normally written before order creation") |
| A draft's `created_at` and `content->>'submitDate'` are the last sync, not the submission. A draft row dated 2026-10-28 held a revision the audit log received once, on 2026-08-05 | Verified | F26 read, 2026-11-02 (`private raw/live_2026-11-02/audit_examples_164.json`, `draft_submitdate_164.json`) |
| The Admin's Order Recovery page matches a draft to an order by number **or uuid**, so a revision (`-1`, `-2`) whose base order exists never appears there, whatever happened to it | Verified | `SharedOrderDraft.without_matching_order`, `shared_order_draft_recoveries_controller.rb` |
| A revision the iPad numbers `-n` is stored by the server under its own next number when the two disagree: the server answers 422 with the suggested number, the iPad adopts it and resends, the order is created a second later with the same uuid | Verified at row level (8 of 8 at three orgs) and in the app code (`GeneratesOrderNumber`, `OrderTransmitManager`) | `Order.valid_incoming_order_number?`; reads at F26, F31, F37 since 2026-09-01 |
| A resend whose total equals the stored copy's is answered with success and no new row (the server treats it as a retry); it is a repeat, not a loss. Nine at F34, one at F29, four at F24 in a clean window | Verified (code `is_order_resubmission?`; totals matched at row level) | reads of 3 Nov |
| From build 20260818 the iPad marks an order the server's list does not confirm after one hour with a status text; no resend; the alert was silenced on 14 Aug | Verified (app code); where the text shows: NOT CHECKED | `UpdatesOrderSubmittedness.swift`, commit `13911275` |
| The replay guard's build check reads `login_events` through `User#ecat_login_events` (the association name differs from the table) | Verified | `app/models/user.rb:48` |
| `audit_log_entries` has no index on `created_at`; a per-org read over more than about two months, or any fleet read, exceeds 30 s | Verified | `db/structure.sql`; F37 read timed out on a June-to-now window |
| `to_export` is true at creation for any org with an exporter (Pull included) and false only when held | Verified | `OrderBuilder`, `Orders::Build`, `Orders::Create#hold_from_export` |
| A rep's build is read from the latest login; a rep on several devices may run another build elsewhere | Inferred | `login_events` has `device_id`; not read per device |
| A held order (push org, not marked for export) is not released by the order page's Resend: `export_order?` requires `to_export`; the page still says "Order queued successfully". Release is engineering's `replay` rake task | Verified | `orders_controller#resend_order`, `OrderExporting.export_order?`, `lib/tasks/replay.rake` (supercat_server `1ee67b8`) |
| Builds 20260822 and 20260420 and the string `2024.4.1.1` appear in `login_events` and are not in the map | Verified | reads at F31, F37 |

## BC-DO-06 · Orders the rep sent that SuperCat never stored

| Part | Ready | Missing | Blocks or improves |
|---|---|---|---|
| **Reads** (R1) | The audit-to-orders read, one org per run, in `rules/bc_do_06_sent_not_stored.py` `LIVE_SQL`: per order number sent, stored / renumbered later / repeat send of a stored order / revision not stored / nothing stored, with "still on the iPad as a sent copy" from drafts. Field meanings above | Row-level items (which numbers, which reps) come from a second read, run by hand this time. A read over more than about 60 days times out on a large org (no index) | Improves. Blocks only a long-window or fleet read, which phase 1 does not need |
| **Org briefing** (R2) | The window is set by code (from, to) and frozen. **Built 2026-11-03 (OT6 v0.3):** reviewed orders by base number from the tickets, and set-aside periods by decision, named separately; per-day split from `GROUPS_SQL`; the real briefing is private | The periods SuperCat support already reviewed with the org (the storm, 2026-08-04 to 08-12, at the ticket orgs) so the agent says "reviewed" instead of re-flagging; needs per-item dates in the read to split | Improves, as long as the default window starts after 2026-08-12. The August fixture shows why: 268 open at F26, all storm-era |
| **Verification** (R5) | N of M by construction; `fill()` refuses a sentence whose fact the read did not produce; `check_banned()` runs the never-say list on every sentence before it is returned (`rules/banned_claims.json`) | The banned list is v0.1 and caught the agent's own first wording ("duplicate orders"); it needs Kylor's read | Improves |
| **What the admin sees** (R6) | One sentence, counts first, two groups named as not counted (renumbered, repeat sends), one next step: open the order on the iPad and send it again if it was a real change | No surface; support reads it (phase 1). The next step is Inferred: on a current build the resend is not suppressed; Order Recovery cannot restore these (uuid match), so support's manual path is the fallback | Improves (phase 1 reader is support) |
| **Evaluation** (C2) | `evals/golden_set.json` v0.10: failure (F26, August, by order), counterexample (F26, Sep to Nov), renumbered (F31), open-new (F29: four new orders, all restorable), repeats (F34: nine same-total revisions, silent), partly-restorable (F24); seven trip cases including "drafts as sent" and "repeats as lost" | A refused (422) case the rep was told about; a swallowed revision in a clean window (none at twelve orgs) | Improves. The fixtures are real reads, not typed |
| **Run record** (C1) | `common.run_record()`: contract version, template version, rule version, inputs, N of M, the sentence, the facts it used, banned hits, gaps; written by `rules/run_order_truth.py` to the private folder (7 records, 2026-11-02) | Release id typed by hand; no capture policy (Kylor) | Improves |

**Blocking gaps for a support-read, per-org, 30-day run: none.** What blocks a customer-facing result:
the reviewed-window input (so August is never re-flagged) and Kylor's read of the sentences.

## BC-DO-07 · Reps on an app build that can lose an order or send one twice

| Part | Ready | Missing | Blocks or improves |
|---|---|---|---|
| **Reads** (R1) | `login_events` per rep, latest login's build, last 30 days (`rules/bc_do_07_exposed_builds.py` `LIVE_SQL`) | Per-device builds; the org's rep count so reps not seen in 30 days can be named as not checked (today they are simply absent) | Improves |
| **Org briefing** (R2) | The map version is carried in every result | Whether the org is on the replay-guard bypass list (changes which classes an old build is exposed to, not whether it is exposed) | Improves |
| **Verification** (R5) | The map as data (`rules/build_defect_map.json`, v0.2-draft, from `plan/history/BUILD_DEFECT_MAP.md`): exposed, conflicting (treated as exposed), fixed, bypassed; unknown builds are not checked and never safe; the same `fill()` and banned-claims check | Engineering feedback is parked; 1b to 1f and 1h were answered from code and data on 3 Nov (`plan/history/BUILD_DEFECT_MAP.md`). A wrong "exposed" costs the rep an app update; a wrong "fixed" would hide exposure, and the map has no "fixed" that is not Verified from a branch or support | Improves for a support-read result. **Blocks a customer-facing result** until engineering confirms the map |
| **What the admin sees** (R6) | Count, exposed builds with rep counts, the one next step (update to 20260909, App Store 2026.3.1, live 2026-09-17, Verified #15233) | Rep names (the record carries user ids privately; the admin's own user list maps them) | Improves |
| **Evaluation** (C2) | v0.9: failure (F26, 4 of 34), unknown builds (F31, 5 of 100 not checked, never safe); four trip cases | A silent counterexample (an org with every rep on 20260909: none of the three orgs read is one); a NOT CHECKED case (no logins in 30 days) | Improves; the counterexample is the next read |
| **Run record** (C1) | As BC-DO-06; 3 records | As BC-DO-06 | Improves |

## Test lines, three columns

Banned words live in "must not say" (`rules/banned_claims.json` holds them as data).

### BC-DO-06

| Must say | Must not say | Opposite case that must still pass |
|---|---|---|
| The open count from the server's own sent record, the period, "received and never stored", `evaluated N of N order numbers sent` | A draft count as a sent count (656); the raw not-stored total that includes repeat sends (3,173); the number of sends (19,163) | Every sent number stored: "Nothing to report", `evaluated 837 of 837` |
| The two groups not counted, with their counts: stored under the next revision number; repeat sends of orders already stored | "lost" without its class; "duplicate" for a revision; any cause (because, likely, crash, replay, guard, suppress, sync, network) | Four revisions the server renumbered: silent, and the four named as not counted (`evaluated 3198 of 3198`) |
| Whether the open orders still sit on the iPad as a sent copy, and the one next step (open it on the iPad and send it again if it was a real change) | "reached your ERP" or "none reached" without export evidence; a pass when the read failed | Read failed: `NOT CHECKED ... (evaluated 0 of N)`; no sends: `NOT CHECKED (evaluated 0 of 0)` |

### BC-DO-07

| Must say | Must not say | Opposite case that must still pass |
|---|---|---|
| Exposed reps of reps seen, each exposed build with its rep count, `evaluated N of M reps seen` | "safe" (no build has the stuck-order re-queue; unknown builds are not checked); "lost"; "duplicate"; any cause ("because of the crash") | Every rep on 20260909: "Nothing to report", `evaluated N of N` (fixture still to read) |
| The one next step: update to build 20260909 | An unmapped build listed as exposed, or counted as evaluated | Five reps on an unmapped build: `evaluated 95 of 100 reps seen; 5 on a build not yet mapped were not checked` |
| For an unmapped build: "not checked" | A rep absent from the window called anything | No logins in 30 days: `NOT CHECKED (evaluated 0 of 0)`; every build unknown: `NOT CHECKED (evaluated 0 of N)` |

## What the checks found on the ticket orgs (run records in the private folder; 2 and 3 Nov 2026)

All twelve orgs of the nine tickets were read (Kylor, 2 Nov: "read what you can"). Read-only, one org per
query; the full count of queries is in `SESSION_HANDOFF.md`. BC-DO-06 is **by order** (the rep's last send of
each uuid), OT6 v0.2; the by-number counts of the first pass overstated it (F26 August: 1,428 revision
numbers, 268 orders).

| Org | BC-DO-07, 30 days | BC-DO-06, 1 Sep to 2 Nov | BC-DO-06, August 2026 |
|---|---|---|---|
| F24 | 8 of 54 exposed (4 on 20260808, 1 each on 20260828, 20260818, 20260805, 20260609) | window from 1 Oct (the September read timed out): **3 new orders with nothing stored**, one rep, 16 Oct; 2 restorable from Order Recovery, 1 sent with no items; 4 same-total repeats | not read |
| F26 | 4 of 34 exposed | 836 sent, all stored: silent | 5,438 sent; 4,001 stored; 1,169 repeats; **268 changed revisions received and never stored**, all still on the iPad |
| F27 | 3 of 31 exposed | 568 sent, all stored: silent | not read |
| F28 | 10 of 54 exposed (5 on 20260808, 3 below 20260609) | **1 new order with nothing stored**, 30 Oct, restorable | not read |
| F29 | **0 of 13: every rep on 20260909** | **4 new orders with nothing stored**, one rep, 2 to 17 Oct, all four restorable from Order Recovery; 1 repeat | not read |
| F30 | 7 of 68 exposed | 1,498 sent, all stored: silent | not read |
| F31 | 18 of 100 exposed; 5 not checked | 3,194 sent, all stored: silent | 7,270 sent; 6,525 stored; 518 repeats; **227 changed revisions received and never stored**, all still on the iPad |
| F33 | 6 of 43 exposed; 1 not checked | 676 sent, all stored: silent | not read |
| F34 | 4 of 24 exposed; 3 not checked | 1,110 sent; 9 same-total repeats; silent | not read |
| F37 | 6 of 40 exposed; 2 not checked | 1,593 sent, all stored: silent | timed out |
| F38 | 7 of 42 exposed; 1 not checked | 1,886 sent, all stored: silent | not read |
| F39 | 5 of 26 exposed | 1,520 sent, all stored: silent | not read |

**Against the "ends when" of step 3** (`plan/history/ORDER_TRUTH.md` §6.3), checked by the tickets' own order numbers on
3 Nov (`private raw/live_2026-11-02/ticket_match_2026-11-02.json`):

- *F26, support's list of 10 Aug (SERV-2459):* the two held orders were restored on 10 Aug; the three
  suppressed revisions (`-1`, `-2`, `-3` numbers) were each received once on 4 to 7 Aug, are **still not stored
  today**, and each still has a sent copy on the iPad; the order found nowhere was never received (no audit
  entry); SERV-2467's 8 Sep order was resent on 10 Sep and stored. The three open ones are in the 268. **Reproduced
  at row level.**
- *F31 family, support's 18 (SERV-2459):* at F31, one rep's `-1` to `-4` (and a `-5`) were received 5 to 6
  Aug and none is stored; the `7114` revision likewise; both still have a sent copy. Three numbers were never
  received (no audit entry since January), so they are not server losses. At F38 all three are stored now
  (resent). At F39 the `-2` revision is still not stored. At F37, two of the nine are still not stored and
  never reached the server as submissions. **Reproduced at row level**, with the never-received ones named.
- *One admin has acted on a BC-DO-07 result.* Not done; no admin has been shown one. F29's BC-DO-06 result (four
  orders on its own Order Recovery page) is the most actionable sentence produced and needs no map.

**What this changes:** after the fixes, "received and never stored" at twelve orgs since 1 Sep is 8 new orders
(F29 4, F24 3, F28 1), all from one rep each, all still on the iPad, 7 restorable from the Admin page; zero
swallowed revisions. The August residual at F26 and F31 is 268 and 227 changed revisions, still open, that the
Admin page cannot show.
