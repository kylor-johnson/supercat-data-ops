# Build-to-defect map: which iPad builds can lose or duplicate orders

Step 2 of `plan/history/ORDER_TRUTH.md` §6 (R1). Written 2026-10-30. Input to BC-DO-07 (reps on a build that can lose
or duplicate orders). Every cell is **Verified** with its source, **Inferred**, or **Unknown**. Orgs are
pseudonyms; staff by role.

**Status: draft, awaiting engineering feedback** (`../evals/QUESTIONS_for_Brent.md`, "Order truth").
The "ends when" of step 2 also needs the builds seen in `login_events` at the ticket orgs over the last
30 days; that read has not been run (see "Not yet checked").

Sources:

- **Repo**: the iOS app repo release branches, read 2026-10-30 (`release/2026.2.3` to `release/2026.4.1`,
  `master` at `5b8d712e`). The build number is `CFBundleVersion` in `eCatalog/eCatalog-Info.plist`; that
  is what the iPad reports as `login_events.ipad_release` (Inferred; support reads the same number in the
  Admin "eCat" column, HelpScout #14908).
- **Jira**: SERV-2394, -2435, -2464, -2466, -2467, -2478 and comments.
- **HelpScout** (BigQuery mirror, `helpscout.conversations`): every thread since 1 Jun 2026 that names a
  build or version.
- **Server**: supercat_server `origin/master` `1ee67b861`, `app/services/orders/create.rb`.

## How to read a build number

The App Store version and the build number are different series. Support has had to explain this to
clients more than once (#14908, #15233).

| Build (`ipad_release`) | App Store version | Branch | Source |
|---|---|---|---|
| `2026522` (seven digits) | 2026.2.3 | `release/2026.2.3` | Verified, plist |
| 20260604 | none known | `master` before `45cb358f` | Verified, plist; shipped: Unknown |
| 20260609 | 2026.2.4 | `master` `45cb358f` | Verified, plist; support calls it "the previous safe version" (#14908) |
| 20260714 | 2026.2.5 (interim) | `release/2026.2.5` `27dce0a5` | Verified, plist; shipped: Unknown |
| 20260717 | 2026.2.5 (interim) | `release/2026.2.5` `291ba85c` | Verified, plist; shipped per SERV-2435 |
| 20260727 | none known | none | Named once by support as a rolled-back build (#15113). Not in any plist. Unknown; may be 20260728 |
| 20260728 | 2026.2.5 | `release/2026.2.5` `129242b0` | Verified, plist; support: "the buggy one" (#14908, #14953) |
| 20260805 | "2025.2.6" (a typo for 2026.2.6, per support) | none in the repo | Verified, support (#14908, #14953). No branch or plist carries it. Contents Unknown |
| 20260808 | 2026.2.7 | `release/2026.2.7` (cut from `master`) | Verified, plist and support (#14890) |
| 20260818 | 2026.2.8 | `release/2026.2.8` | Verified, plist |
| Unknown | 2026.2.9 (live 23 Aug, #15181, #15195) | `release/2026.2.9`, same commit as 2.8 (`b3621696`) | The plist says 20260818; whether 2.9 shipped under another number is Unknown |
| 20260828 | 2026.2.10 | `release/2026.2.10`; its plist still says 20260818 | Inferred, a client's admin (#15233: "most people are on 20260828 … the App Store shows 2026.2.10"). The number was set outside the repo |
| 20260909 | 2026.3.1 | `release/2026.3.1` | Verified, plist and support (#15233, #15322) |
| (not released) | 2026.4.1 | `release/2026.4.1`, plist still 20260909 | Verified, plist |
| Anything below 20260609, e.g. 20251107 | 2025.x and early 2026 | older branches | Verified: none of the fixes below is on `release/2026.2.3` or older |

## The fixes and where each one is

| Fix | Commit(s) | Ticket | First build | Later builds without it |
|---|---|---|---|---|
| **Identity guard**: blocks `0-` orders when the rep's local profile is missing | `142fcce8`, `932a712f` (PR #904) | SERV-2394 | 20260609 | None after 20260609 (Verified, ancestor of `release/2026.2.7` and every later branch) |
| **Failure notice**: on a server error, unmark the order as submitted and tell the rep | `27dce0a5` (2.5); re-applied as `48a0a81c`, `e1826b38`, `13911275` | SERV-2435 | 20260714 | **20260808** (Verified, `48a0a81c` not an ancestor of `release/2026.2.7`). Back from 20260818 |
| **Stuck-order re-queue**: re-send submitted orders the server never confirmed, flag them "Pending Confirmation", swipe to resubmit | `291ba85c`, `c3be3b1e` (`StuckOrderRecovery.swift`) | SERV-2435 | 20260717 | **Every build after 20260728** (Verified: `StuckOrderRecovery` files absent from 2.8, 3.1 and 4.1). Pulled with the rollback (#15113). Whether equivalent logic exists elsewhere: Unknown |
| **Replay queue migration**: removes replayed orders from the device queue | `5b8d712e`; fix `cc1a5894` (some migrations did not fire) | SERV-2429 family | 20260808; complete from 20260818 | None after 20260808 |
| **Preview crash fix**: order preview crash on notes after Submit | `4ca06962` (PR #911 never merged; same change on the branches) | SERV-2467 | 20260909 (Verified, support #15233) | **Conflicting for 20260828**; see below |
| Coredata order fix: "missing moc from non-hydrated coredata order" | `f2e9877b` | none found | 20260909 | n/a |

## Defects by build

**Exposure** means the build has the defect's cause; it does not mean an order was lost.

| Build | L1 never reached SuperCat (no identity guard) | L2 emailed, background submit failed silently | L3 server replay guard drops new orders | D1 replay storm | D2 preview crash after Submit, reps resubmit |
|---|---|---|---|---|---|
| Below 20260609 | **Exposed** (Verified, guard absent) | **Exposed** (Verified, no failure notice) | **Exposed** (Verified, `create.rb`: build < "20260808") | No | No (Inferred: the pinning change below is absent) |
| `2026522` | **Exposed** | **Exposed** | **Not suppressed, by accident.** The guard compares strings: `"2026522" >= "20260808"` is true (Verified, `create.rb` `suppression_bypassed?`). Harmless today; wrong for any 7-digit build | No | No |
| 20260609 | Fixed | **Exposed** | **Exposed**; SERV-2464 is this build (F24: two new orders dropped) | No | No |
| 20260714, 20260717 | Fixed | Fixed (20260717 also re-queues) | **Exposed** | Inferred: the re-queue is the storm's likely cause; first seen on 20260728. Unknown for these two | No |
| 20260728 | Fixed | Fixed | Exposed | **Yes** (Verified, support #14908, #14953) | Inferred exposed (has `ab13d059`, the pinning change) |
| 20260805 | Unknown | Unknown | **Exposed** (below "20260808") | Fixed, per support | Unknown |
| 20260808 | Fixed | **Exposed again.** No failure notice, no re-queue (Verified, branch). SERV-2466 (F30): an order on this build is in neither `orders` nor drafts; engineering: "for background submissions [the iPad] immediately treats the order as queued and opens the email composer" | Bypassed (Verified, `create.rb`) | Fixed | No (Verified, the pinning change `ad44f3e6` is not on 2.7) |
| 20260818 (and 2.9) | Fixed | Fixed (failure notice; no re-queue) | Bypassed | Fixed | **Exposed** (Verified: has `ad44f3e6`; SERV-2467 says the crash "surfaced in the latest build" on 26 Aug and that pinning made it more frequent) |
| 20260828 | Fixed (SERV-2478: the guard blocked a rep's submit on this build, as designed) | Fixed | Bypassed | Fixed | **Conflicting.** The branch carries `4ca06962` (Verified), but field reports say it still crashes: SERV-2467 (F26, 9 Sep: an order emailed and never stored, "adds urgency to getting PR #911 … into the next release"), #15233 (11 Sep), #15397 (29 Sep, a duplicate after a crash). Treat as exposed until engineering says what 20260828 was built from |
| 20260909 | Fixed | Fixed (no re-queue) | Bypassed | Fixed | Fixed (Verified, support #15233; QA passed 31 Aug in SERV-2467) |

L4 (held from the ERP) and L5 (push failed) are server-side and do not depend on the build. L6 (missing from
the rep's own iPad) is not mapped.

## What changes in `plan/history/ORDER_TRUTH.md`

1. "iPad build 20260717 surfaces failures and flags orders unconfirmed after an hour" is true of 20260717
   and 20260728 only. The flag and re-queue were pulled with the rollback and are not on any later branch.
   Current builds notify on a server error, but an order whose send never completes (SERV-2466's case) has no
   flag. **L2 is still open on every build** for that path (Inferred). Order Recovery covers it only when a
   draft reached the server.
2. "3 on 20260828 (without the fix)" is right on field evidence and wrong on branch evidence. Keep it as
   exposed, labelled Conflicting.
3. "The repo's plist is not bumped per branch" (`QUESTIONS_for_Brent.md`): it is bumped on 2.3, 2.5, 2.7,
   2.8 and 3.1. It is not bumped on 2.9, 2.10 and 4.1, and 20260805 has no branch at all.

## What BC-DO-07 can say from this

- Safe to name as exposed: below 20260609 (L1, L2, L3); 20260609 and 20260805 (L3); 20260808 (L2);
  20260728 (storm build, should have been forced off); 20260818 and 20260828 (D2 crash).
- 20260909 is the only build with every listed fix. No build has the stuck-order re-queue.
- Unknown builds (20260604, 20260714, 20260727, anything not in the table): **NOT CHECKED**, never "safe".

## Not yet checked

- **Builds seen in `login_events`, last 30 days, at the ticket orgs** (F24, F26, F27, F28, F29, F30, F31,
  F33, F34). Needs one read per org. Only F26 is known (`plan/history/ORDER_TRUTH.md` §1).
- Whether the forced-update gate (#14890, #14908) has a minimum build, and which. Not found in
  supercat_server; it may live in the app or App Store settings.

## Builds seen in `login_events`, last 30 days, 2026-11-02 (three of the nine ticket orgs)

| Build | F26 (34 reps) | F31 (100 reps) | F37 (40 reps) | In the map |
|---|---|---|---|---|
| 20260909 | 30 | 77 | 30 | every listed fix |
| 20260828 | 1 | 11 | 2 | Conflicting (D2) |
| 20260822 | 0 | 5 | 1 | **Unknown.** Not in any plist or ticket; probably 2026.2.9 (question 1h) |
| 20260818 | 0 | 1 | 0 | Exposed (D2) |
| 20260808 | 2 | 4 | 3 | Exposed (L2). F37 is on the replay-guard bypass list as "all reps updated" (question 1i) |
| 20260420 | 0 | 1 | 0 | Below 20260609: exposed (L1, L2, L3) |
| 20251107 | 1 | 1 | 1 | Below 20260609: exposed |
| `2024.4.1.1` | 0 | 0 | 1 | **Unknown.** A version string, not a build number |

The map is now also data: `../rules/build_defect_map.json` (v0.1-draft), read by BC-DO-07. The other six
ticket orgs (F24, F27, F28, F29, F30, F33, F34) are not read yet (one query each; needs Kylor's OK on the
count). Engineering feedback: still pending.

## Answers from code and data, 2026-11-03 (questions 1a to 1i, 2 and 6 of `../evals/QUESTIONS_for_Brent.md`)

Kylor's call, 2026-11-02: engineering questions are parked; answer what the code and data can, do not guess.
Sources: the iOS app repo (fresh read-only clone, release branches 2.5 to 4.1), supercat_server `origin/master`
`1ee67b8`, `login_events` and `organizations` on 2026-11-03. Map as data: `../rules/build_defect_map.json` v0.2.

| Q | Answer | Status |
|---|---|---|
| 1a, 20260828 | The notes-crash fix (`4ca06962`, 26 Aug 13:19) is the head of `release/2026.2.10`; nothing was committed to any branch between 26 and 28 Aug; the build first appears in `login_events` on 28 Aug. A build cut from that branch on 28 Aug carries the fix. The crashes reported on 20260828 afterwards (F26 9 Sep; #15397 29 Sep) fit the second post-submit crash, fixed by `f2e9877b` on 9 Sep and shipped only in 20260909. The plist on the branch still says 20260818, so which commit CI built is not in the repo | Inferred (dates); exposure unchanged (D2 until 20260909) |
| 1b, 20260805 | The only commits dated 4 to 5 Aug are `4b9437b0` "Only recover orders from the last 10 months" and `28706287` "Recover only orders the server says it does not have", on `fix/recover-only-what-the-server-denies`, parented on the 2.5 head `129242b0` (20260728). So 20260805 = 20260728 plus a re-queue restricted to orders the server denies: identity guard and failure notice present, L3 exposed (below 20260808). First seen 5 Aug; 1,100 users through September | Verified (ancestry) |
| 1c, 20260808 | `release/2026.2.7` was cut from `master` (June state) plus the replay migration `5b8d712e`. The July failure notice (`27dce0a5`) lived only on the 2.5 branch; `master` never had it; it was re-applied on the 2.8 line on 14 Aug (`48a0a81c`). 20260808 lacks it because of where the branch was cut, not because a cherry-pick was dropped. Whether that was intended is not in the repo | Verified (effect); intent not visible |
| 1d, stuck re-queue | No build after 20260805 re-sends a stuck order. From 20260818 on, `UpdatesOrderSubmittedness.flagPotentiallyStuckOrders` runs after each sync: an order the iPad marked submitted whose uuid is not in the server's `submitted_orders` list, and older than one hour, gets the status text "Submission may have failed. This order was marked submitted on the iPad but has not been confirmed by the server." The user alert for it was replaced by a log line on 14 Aug (`13911275`). Where that status text appears in the rep's screens was not found by code search. Effect: a "nothing stored" order is flagged on the iPad after an hour; a swallowed revision is not (its base uuid is on the server's list) | Verified (code); UI display NOT CHECKED |
| 1e and 1h, 2026.2.9 and 20260822 | 20260822 first appears on 22 Aug and reached 1,195 users by the end of September; it sits between 2.8 (20260818) and 2.10 (20260828); `release/2026.2.9`'s only own commit is dated 22 Aug 18:49; support said 2.9 went live 23 Aug. 20260822 = 2026.2.9 = 2.8 plus "Removes local customer code number": same exposures as 20260818. Added to the map as inferred | Inferred |
| 1f, forced update | The gate is per org: `organizations.properties->>'minimum_ecat_version'`, sent to the iPad in the org hash and compared at login against the app's version string (`HandlesMinimumEcatVersion`, "Your eCat version is too old"). It is shown only to orgs with the `minimum_ecat_version` feature on (nine orgs in `config/initializers/enabled_features.rb`). It was set during the storm and cleared by the rake task `replay:remove_version_gate`. On 2026-11-03 no org has a value (251 null, 9 empty). There is no forced update in force today | Verified |
| 1g, string compare | Fact stands; a suggestion for engineering, not a question | Parked |
| 1i, bypass list | On 2026-11-03 the one org on the list still has 3 reps on 20260808 and 2 on 20260828 in the last 30 days. Whether the list stays is engineering's | Parked, fact attached |
| 2, lift the guard | For the decision: 66 of 1,949 reps seen fleet-wide in the last 30 days are on builds below 20260808 (the only builds the guard affects); 44 of them below 20260609; 82 on 20260808; 1,675 on 20260909 | Parked, fact attached |
| 6, revision counter | By design. The iPad increments its own last number (`GeneratesOrderNumber.getResubmissionNumber`), including revisions the server never stored, so it proposes `-2`; the server proposes from its newest stored copy (`-1`), answers 422 `invalid_order_number_sequence` with `suggested_order_number`, and the iPad adopts it and resends (`OrderTransmitManager`). Harmless; after the resend the iPad shows the server's number | Verified (code and data) |

**Builds seen at all twelve ticket-family orgs, last 30 days, 2026-11-03** (reps on each build; F26, F31, F37 from
the 2 Nov read):

| Build | F24 | F26 | F27 | F28 | F29 | F30 | F31 | F33 | F34 | F37 | F38 | F39 | Map |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20260909 | 46 | 30 | 28 | 44 | 13 | 61 | 77 | 37 | 17 | 30 | 34 | 21 | every listed fix |
| 20260828 | 1 | 1 | 0 | 1 | 0 | 1 | 11 | 0 | 0 | 2 | 2 | 1 | exposed (D2) |
| 20260822 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 1 | 1 | 3 | exposed (D2), inferred 2.9 |
| 20260818 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | exposed (D2) |
| 20260808 | 4 | 2 | 3 | 5 | 0 | 6 | 4 | 4 | 1 | 3 | 3 | 1 | exposed (L2) |
| 20260805 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | exposed (L3) |
| 20260609 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | exposed (L2, L3) |
| below 20260609 | 0 | 1 | 0 | 3 | 0 | 0 | 2 | 2 | 2 | 1 | 1 | 0 | exposed (L1, L2, L3) |
| version strings | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 1 | 0 | not checked |

F29 is the one org with every rep on 20260909 (the BC-DO-07 silent counterexample). Step 2's "ends when" (every
build seen at the ticket orgs mapped or marked unknown) is met for builds; engineering feedback is parked.
