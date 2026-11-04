# Fleet count of L2 to L4 across active orgs, 2026-11-02

The one approved read across orgs (Kylor, 2026-10-30; `plan/history/ORDER_TRUTH.md` §6, call 2). Counts only.
Nothing here names an org; the per-org rows were not kept. Classes are from `plan/history/ORDER_TRUTH.md` §1.
Every number is **Verified** from the query named unless marked Inferred.

**Queries run: 2**, both read-only, each under 30 seconds, each with a LIMIT and a date window, over the
93 org ids in supercat-4.0 `ttfv/active_orgs.csv` (the one extra active customer the list lacks is not on
this machine's private folder, so it is not included). Q1 hit its LIMIT; see the caveat.

## Q1: drafts (L2 by the Admin's own Order Recovery rule, plus the revision signal)

Read: latest `shared_order_drafts` (`latest_draft_id IS NULL`) that the iPad marked submitted and that
carry an order number, created since 2026-06-01, newest first, LIMIT 150,000; each matched to `orders` by
number and by uuid. The stuck rule is the one the Admin's Order Recovery page uses
(`SharedOrderDraft.stuck_since`: submitted, has a number, no order by number or uuid).

| Measure | Count |
|---|---|
| Submitted drafts scanned (LIMIT hit) | 150,000 |
| Orgs reached by the scan | 58 of 93 |
| Oldest draft reached | 2026-08-06 |
| **L2 by the Order Recovery rule** (submitted, numbered, no order by number or uuid) | **137**, in 26 orgs |
| of which with items (restorable from the Admin page) | 133 |
| L2 by the rule, draft synced since 2026-08-13 (after the storm fixes) | 87, in 20 orgs |
| L2 by the rule, draft synced since 2026-10-01 | 29 |
| Revision drafts not stored (number extends a stored order's number; uuid matches it; no order with the draft's number) | 14,711, in 52 orgs |
| of which synced since 2026-09-01 | 165 |
| Submitted drafts whose uuid matches a different order number (other shapes) | 6,503 |

Caveats:

- **Partial.** The LIMIT cut the scan at 2026-08-06, and 35 active orgs did not appear at all (no
  submitted draft in the newest 150,000, or none since June). The L2 count is a floor for 58 orgs, not a
  fleet total.
- **Draft timestamps are the last sync, not the submission** (Verified at F26: a draft row dated
  2026-10-28 carries an order the server's audit log received on 2026-08-05 and never again;
  `content->>'submitDate'` tracks the row's `created_at` to the second). "Synced since" is therefore not
  "sent since". The revision-draft counts are dominated by August storm artefacts and are **not** a lost
  count; they are listed because the Admin page cannot show them (its uuid match hides every revision).
- Whether an L2 draft is a lost order or a refused one (duplicate PO, order type) is **Inferred** either
  way from this read; the audit log says which (see `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`).

## Q2: orders held from the ERP (L4) since 2026-08-13

Read: active, submitted, not-deleted `orders` with `submit_date` from 2026-08-13 (the day after the last
guard change), joined to `organizations.export_type`; push = an export type other than blank and Pull.
`to_export` is set true at creation when the org has any exporter (including Pull) and set false only by
`hold_from_export` (`Orders::Create`), so in a push org a false value is a held order; in an org with no
exporter every order is false and nothing can be read from it (ORDER_TRUTH §3.5).

| Export class | Orgs with orders | Orders | Orgs with none held | Orgs with some held | Orgs with every order `to_export = false` | **Held and unexported** |
|---|---|---|---|---|---|---|
| Push | 16 | 20,443 | 13 | 3 | 0 | **3** |
| Not push (blank or Pull) | 38 | 15,853 | 11 | 10 | 17 | n/a (not readable) |

39 of the 93 active orgs had no submitted order in the window (or are not on the list's ids).

## L3 (received, not stored) fleet-wide: NOT CHECKED

The honest measure of L3 is the server's own submission record (`audit_log_entries`, event
`order submission`, written before the order is created) joined to `orders`. That table has no index on
`created_at` (Verified, supercat_server `db/structure.sql`: only `(parent_type, parent_id, event)`), so a
read across the fleet, or across one large org for more than about two months, exceeds the 30-second
limit (one org timed out on a June-to-now window). It was run per org at the three ticket orgs instead
(`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, "What the checks found"): from 2026-09-01 to 2026-11-02 not one
submission the server received at those three orgs is unstored; every candidate was a revision stored a
second later under the server's own next number. An engineering question asks for the index or a
server-side count (`QUESTIONS_for_Brent.md`, Order truth 4).

## What this says

1. **L2 is still happening after the fixes**: 87 submitted drafts with no order synced since 2026-08-13
   in 20 orgs, 29 since October, all visible on the Admin's Order Recovery page and most restorable
   from it. Nobody is told they are there.
2. **L4 is rare**: 3 held orders in 3 of 16 push orgs since 2026-08-13. A1 cannot see them (it counts
   only `to_export` orders); a per-org BC-DO-01 L4 read is cheap.
3. **The storm left a pile the Admin cannot see**: 14,711 revision drafts across 52 orgs that look
   submitted and match a stored order by uuid. They are not lost orders in general (at F26 the three
   checked by hand were received once in August and suppressed; what they were is Inferred), but any
   draft-based check will trip over them, and so will any admin who finds them. The org briefing (R2)
   must carry the reviewed storm window so the agent never re-flags them.
