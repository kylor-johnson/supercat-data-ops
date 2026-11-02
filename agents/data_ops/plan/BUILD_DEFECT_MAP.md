# Build-to-defect map: which iPad builds can lose or duplicate orders

Step 2 of `ORDER_TRUTH.md` §6 (R1). Written 2026-10-30. Input to BC-DO-07 (reps on a build that can lose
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

## What changes in `ORDER_TRUTH.md`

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
  F33, F34). Needs one read per org. Only F26 is known (`ORDER_TRUTH.md` §1).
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
