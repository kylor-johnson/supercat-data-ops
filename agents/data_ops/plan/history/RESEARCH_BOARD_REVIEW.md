# Data ops against the agent research board

> **Superseded in part by `plan/history/ORDER_TRUTH.md` (2026-10-30)** for everything about lost and duplicate
> orders, and for the plan forward.

A read of every Agent Research POV page (16 weekly pages, 17 Jul to 30 Oct 2026, ceosystem.io) for what
should change in this agent, what to push back on, and the plan forward. A map and a recommendation:
nothing below has been applied to the contracts or rules yet.

Method: each page's embedded raw JSON was parsed; every evidence line for every candidate was collected
and de-duplicated (268 lines); the Data Health Monitor (DHM) candidate, the board's name for this agent,
and its neighbours were read in full. Client names are pseudonyms (key in private `fixture_orgs.md`).
Labels: **Verified** (source given), **Inferred**.

## Bottom line

- **The board's DHM is this agent**: post-live, read-only, the customer's catalog or operations admin
  as the reader. That matches phase 1 (`plan/history/EXPERIENCE_NORTH_STAR.md`). It ranked #1 for nine straight weeks
  (17 Jul to 18 Sep) and scores highest on the 30 Oct board (52.31). **Verified**, page JSON.
- **Its best evidence is from July and August** and maps to checks we have or parked: lost orders,
  duplicate resubmissions, a fleet-wide import break. Since mid-September its "evidence" has mostly been
  the Jira status of engineering bugs, which is not data health.
- **Three things to take**: the duplicate-order evidence (unpark DO-11 after pictures), a SuperCat-only
  view of the same failure at many orgs at once, and BC-DO-05 (already taken).
- **Most of the rest is not for this agent now**: ERP field mapping, customer dedup, agency catalogs,
  territory, pricing labels, quotes, voicemail.

## What the board gets right, and where it lands here

| Board evidence | When | Here | Change |
|---|---|---|---|
| SERV-2435: 942 lost orders across 65 orgs | 17 Jul | **Corrected 2026-10-30:** not BC-DO-01. These orders reached SuperCat only as drafts and never became orders (class L2 in `plan/history/ORDER_TRUTH.md`) | New BC-DO-06, see `plan/history/ORDER_TRUTH.md` |
| Aug 4: 208 duplicate orders at 31 orgs, 42 exported to the ERP; one org's 8 duplicate POs (F24, Oct) | 7 Aug, 2 Oct | **Corrected 2026-10-30:** the storm (D1) and DO-11 (D4) are different things; they do not corroborate each other | See `plan/history/ORDER_TRUTH.md` §2. DO-11 stays parked as BC-DO-10 (renumbered 2026-11-03; BC-DO-08 is the inventory overwrite check) |
| SERV-2482: one code change broke Portal Invoice imports at 8+ orgs on 11 Sep; support reprocessed by hand | 18 Sep | A2/RV1 check one org at a time, so each org looks like its own problem | **New internal-only read**: the same file type failing at many orgs on the same day is a platform break, for engineering, never shown to a customer |
| Image-to-SKU mismatches | 30 Oct (theme card) | BC-DO-05 | Done (`931440c`). The theme card is not on the POV pages; its source page was not found |
| Wrong identical prices on 3 SKUs within 2 hours of go-live (F21) | 25 Sep | DO-13 (imported prices did not land) is a different shape | Watch; n=1 |
| Order re-uploads with receipt dates moved (F25, 40+ orders; F19 same day) | 31 Jul | Nothing | Watch; ERP-side, not visible in SuperCat data without the ERP |

## Push back

Where the board is tone deaf, wrong, or not relevant to this agent now.

1. **Its own ranking contradicts its scores.** On 30 Oct it puts Product Ingestion & Normalization #1
   at 42.0, above Variant/Config (49.0) and DHM (52.31), and says the change was "on evidence, not by
   fiat". The Slack summary then gives different numbers again (DHM 44.0 to 48.5). **Verified**, page JSON
   and text. Ranks this week should not be quoted to anyone.
2. **DHM's evidence drifted into ticket-watching.** From 18 Sep to 30 Oct its weekly evidence is whether
   SERV-2482 moved in Jira, then SERV-2502/2503, a search-speed bug from a missing database index. An
   agent cannot detect a missing index, and a fixed bug lowers the need for a monitor rather than proving
   one. "Zero reopen activity" is also read as "independently verifying the fix was real"; it is not.
3. **It polices named people.** Five weeks in a row the board notes that an engineer "shipped
   substantial unrelated work with zero reference to this ticket" and that its "escalation authority was
   exhausted". During the launch crunch, with engineering fully committed, that is out of lane for a
   research board and reads as a performance note. Tone deaf.
4. **It counts correct human judgment as labor to automate.** Declining to add an unlicensed agency,
   choosing which colorways show in search, building agency groups: these are judgment calls the customer
   asked SuperCat to make. They are not evidence that an agent should make them.
5. **It calls an intended state "unexplained".** One org's visible-products ratio (F15, 345 of 1,029) is
   "flat for 11 snapshots, unexplained at root-cause level". The board itself records Kylor's diagnosis (a
   deliberate hero-product display strategy). A flat ratio after a deliberate choice is what intended
   looks like. This is the exact failure our "intended or missed" principle exists to prevent.
   **Inferred**; not re-queried.
6. **The moat claim doesn't hold.** "Cross-instance anomaly detection across 118 orgs": the active
   list has 93 (supercat-4.0 `ttfv/active_orgs.csv`), and cross-org comparisons cannot be shown to a
   customer (BC isolation). The cross-org view is real value, but only inside SuperCat (row 3 above).
7. **The #1 pick is integration engineering, not ingestion the customer runs.** Product Ingestion's rise
   rests on one org's NetSuite build (F22: freight, payment tokens, PO numbers, dedup). The same page
   scope-flags that build as professional services. Not this agent; not now.
8. **"5-7 days to prototype" skips the foundation.** The board grades readiness on data access and
   guardrail clarity. Felix took about two months of foundation before its first observable turn; this
   agent is before Felix's M0 (`plan/history/FELIX_FOUNDATION_CHECK.md`). The board's readiness is not our gate.
9. **Carried counters inflate.** "16th consecutive week", "4th consecutive week no new evidence": the
   counts grow on weeks with no new facts, and a quiet week reads like a worsening one.

## Updates to make (none applied yet)

| File | Change |
|---|---|
| `BEHAVIOR_CONTRACTS.md` | BC-DO-01: cite SERV-2435 as the scale case. Add BC-DO-06 (same order again under a new order number) from DO-11, with board and post-fix evidence; cases before code |
| `plan/history/EXPERIENCE_NORTH_STAR.md` | Moment 4: add the SuperCat-only fleet read (one file type failing at many orgs at once means a platform break, for engineering). Out of scope: cross-org comparisons shown to a customer |
| `rules/RULES.md` | DO-11: note the board evidence and the new order (after BC-DO-05) |
| `OVERVIEW.md` | Note that the board's DHM is this agent; its one-liner says "alerts", ours are review items except a file rejected whole |
| No change | Product Ingestion, Field Mapper, Customer Dedup, Catalog Syndication, Territory, Pricing labels, Quote-to-Order, Voicemail, Integration Health Dashboard |

## Plan forward

In order; each ends on evidence.

1. **Step 1 review** of the north star and contracts, with the updates above folded in. *Ends when:*
   Kylor has reviewed it.
2. **Pictures (BC-DO-05) as the first real use.** Golden cases from de-identified active orgs, then a
   read-only check with N of M, run on the ticket orgs and compared with support's hand answers. *Ends
   when:* it reproduces those answers and one ticket has been answered from its output.
3. **Duplicates (BC-DO-06).** Contract and cases from DO-11's fixtures and the post-fix data; internal
   lane first. *Ends when:* its gate cases pass and a live run on the 5 orgs matches the post-fix counts.
4. **Fleet read, internal only.** The same file type failing at many orgs in a day. *Ends when:* it finds
   the 11 Sep Portal Invoice break in history without being told the date.
5. **Owners and gates; Gate 3; first observable run** (`plan/history/FELIX_FOUNDATION_CHECK.md` steps 3 to 5).

Then onboarding (phase 2).

**Feedback to the board's owner** (a draft for Kylor to send, if wanted): fix the rank/score mismatch;
keep engineering-ticket status out of agent evidence; drop per-person delivery notes; stop counting
carried weeks as new signal; treat a recorded human diagnosis as resolving an "unexplained" flag.
