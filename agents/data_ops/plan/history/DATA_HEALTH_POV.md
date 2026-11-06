> **Moved to history 2026-11-06 (re-grounding fix). History, not orders: it called the whole agent the Data Health Monitor with the client first. The Data Health Monitor is Skills 1 to 5 of `plan/SKILLS.md`, not the agent. Replaced by `CHARTER.md`, `PATH.md` section 3 and `plan/LOCKED.md`.**

# Data Health Monitor: point of view (2026-11-03)

The plan this agent follows from here. Written after Kylor asked whether the work was grounded in the CEO System
pages "or are you guessing?" (it was partly guessing; this version reads them). Orgs are pseudonyms; the key and a
real-name copy of this page are private (`reports/data_health_monitor_pov_2026-11-03.html`). Every claim is Verified
(source named) or Inferred.

## Verdict

**The data ops agent is the Data Health Monitor.** Its job is the health of each client's data pipe in both
directions: ERP or FTP into eCat, and eCat orders out into the ERP. The client cards were the right test of the output;
they are the surface, not the product. The core is a health record per integration and per feed that answers four
questions: (1) did the feed run, (2) did what arrived land intact (no wipe, no overwrite, no ghost items), (3) did
every order reach the ERP, (4) is what is in eCat still true against the ERP. (1) to (3) are readable today; (4)
needs Kylor's decision on ERP read access.

The research board's own build gate is closer than it thinks: it wants "a customer-self-monitorable order-landing
golden set + customer-facing alerting channel". The test set is mostly built (BC-DO-06, BC-DO-01 L4 and L5); the alert
channel is not.

## Sources (fetched 2026-11-03; copies in the private `~/scratch/dataops/review/`)

| Source | What matters here |
|---|---|
| Strategy thesis (`/projects/agentic-commercial-truth-layer-strategy`, Apr 10, unchanged) | Product truth is the root wedge; W06 Catalog QA: "Prevent silent data rot"; "read first, write later"; **"The connector is necessary. It is not the thesis."** |
| Agent research, Oct 30 | Data Health Monitor tied #1 (52.0): "monitors post-live ERP<>eCat order-and-catalog-sync integrity on the customer's instance and alerts their own admin"; the rep-to-ERP pipe is the trust test for a 5th cycle; gate unmet 14 weeks; integration builds and fix delivery are engineering's, not the sellable slice |
| Support Reality and Customer Success Assist, Oct 28 | The CEO's top accounts are data problems (F23 catalog data; F15 inventory overwrite and health tracking); NetSuite work "progressing outside the ticket system"; one person owns 23 of 29 open tickets |
| Onboarding Reality, Oct 28 | F22 NetSuite build: customer creation, freight, Stripe tokens open; imports paused by Kylor; 24 orders held Oct 22. Hypothesis: a client-operated sync screen (order status to ERP document, customer matching, push schedule) **plus a sync-status view** |
| Product Engineering Reality, Oct 29 | Three F22 NetSuite PRs merged Oct 28 with no production-verification owner; PR #2667 previews F21's full-replace customer import (a manual tool) |
| Confluence: ERP Integrations, Diagnosing integration issues, the F21 runbook, CronJob & ETL runbook | 7 per-org integrations, the rest FTP or upload; ingress always ends in standard CSVs and the shared import, egress always through `OrderExporting`; monitoring today is Dead Man's Snitch and Rollbar; Confluence says "nothing in the importer refuses a short or empty file" (corrected by code at `3b499ac27`: an empty file is refused for inventory, contract prices, options and products, `active_record_importer.rb:73`, `product_importer_orig.rb:99`; a header-only customers file deletes every customer with no fatal, `customer_importer.rb:169-175, 277-286`; a short file is refused by none); job schedules are listed per host |

## What the monitor watches

| Direction | Question | Signal readable today | State |
|---|---|---|---|
| In | Did the feed run? | `import_events` per file type against its rhythm (real schedules in the CronJob runbook) | Built: BC-DO-09 FS1 (support only) |
| In | Rejected file, or loaded with refused rows? | fatal and warning lines | A2, RV1: sentences in code, not on card3 |
| In | Did a load wipe or shrink data? | counts before and after loads that delete (customers: full replace; products: retire what the file left out) | DO-14 cases only, not wired; engineering has a manual preview for F21 |
| In | Did one feed overwrite another? (F15 two collection files) | inventory loads that take turns (warning-block size), collections from the product file as context | Built 2026-11-03: BC-DO-08 OW1 v0.3 (client card); clean feeds need the health record |
| In | Does a feed name things that do not exist? | "Product not found, record ignored", "Related item not found"; pictures | Pictures built (BC-DO-05 PX1); ghost items **not built** |
| Out | Every order the rep sent saved? | audit log vs orders | Built: BC-DO-06 (client card) |
| Out | Every saved order reached the ERP? | export state and errors by class | Built: BC-DO-01 L5 (client card for no customer number) |
| Out | Waiting with no try recorded? | to_export, not exported, no failures | Support note only |
| Out | Landed *correctly* in the ERP (customer, freight line, location)? | not visible from our side | Needs ERP read access |
| Truth | eCat still true against the ERP? | engineering's read-only diagnostic tools per integration | Needs Kylor's decision |

Two audiences on every check: the client's admin (only with a so-what and a concrete action) and SuperCat (support,
engineering, and the fleet view: the same failure at many orgs at once is a platform break, never 36 client alerts).

## The named accounts

| Account | Problem (source) | What the agent sees | Next |
|---|---|---|---|
| F22 (NetSuite out) | customer creation, freight, Stripe; 24 orders held Oct 22 (Onboarding) | **Read 2026-11-03:** all 31 orders since Oct 12 now marked sent, none waiting or failed. When they went is not visible (no export timestamp), nor whether NetSuite has the right customer and freight | Production verification of the Oct 28 PRs needs the NetSuite side; until then "marked sent" only |
| F15 | two-brand inventory overwrite, "fixed" Oct 19; Oct 28 warning (CS Assist; Kylor to confirm) | **Read 2026-11-03:** the Oct 28 warning is not the overwrite: 9 products point at one related item that does not exist; the daily inventory loads also warn "product not found". **Correction (same day):** the "~63 every day" count was an artifact: that read cut each event at 6,000 characters and every inventory event hit the cap, so the real counts per load are unknown until re-read server-side | **Answered 2026-11-03 (read 12, server-side counts):** the fix held. Two files took turns until Oct 12; one combined file every load since Oct 15; every collection has inventory on Nov 3. Built into OW1 (BC-DO-08) |
| F30 #15450 / SERV-2466 | order emailed, never received; unowned 34 days (Research) | covered by BC-DO-06; not yet run against this order | run order truth at F30 |
| F26/F27 #15266 | missing order, 34 business days (Support) | same check | confirm the run answers the ticket |
| F33 #15530 | active/inactive sync with the marketplace partner breaks order import in their ERP (Research) | not read; may be invisible from our side | one read to see whether it is visible |
| F21 | customers import replaces all customers, run by hand; "flag missing customers" open (Confluence runbook) | customer counts per load | wire the wipe guard; ERP comparison waits on the access decision |
| F23 #15275 | ~13,000 mis-tagged items, 4,600 stale new-flags (Support, CS Assist) | catalog QA (W06), not built | later |
| F20, F17 | pictures | built 2026-11-03 | The support lead's read pending |

## "Direct ERP connection"

- **Today (Verified, Confluence):** per-org integrations: F21 and F51 (Business Central), F28 (its own API), F35
  (NetSuite in), F22 (NetSuite out), F17 (a custom ERP exporter), QuickBooks per org; everyone else FTP or upload. A new
  integration only has to produce standard CSVs and use `OrderExporting`.
- **Direction (Onboarding Reality hypothesis; Integration Settings exist):** the client configures their sync and
  watches a **sync-status view. That view is this agent.** Engineering builds connections; the agent says whether they
  are healthy, to the client and to SuperCat, and later checks a new connection before go-live.
- **Not this agent:** building integrations, field mapping, payments, fixing orders (writes stay parked until Kylor
  decides).

## Order of work (evidence first; no dates)

1. **Wipe and overwrite guards:** loads that delete (customers' full replace, products' retire-what's-missing) and two-feed inventory. Start with the F15
   read, then F21. Highest blast radius; named in CS Assist; engineering documents that no guard exists.
2. **Ghost items:** "product not found" and "related item not found" per load and feed; client card only with a
   so-what (an item that sells).
3. **Alert channel spec:** where the admin sees it (daily email first, Admin page later) and the support side. Closes
   the research board's gate. Spec only; the build is engineering's.
4. **Order landing on the named tickets:** F30, F26/F27; the F22 "marked sent" watch.
5. **Per-integration health record:** one row per integration and feed: expected runs (cron schedule), last good
   load, counts against the last load, orders out. This is the first observable run (7 integrations plus 5 FTP feeds).
6. **ERP reconciliation,** after the access decision.
7. Later: catalog QA (F23), the pre-go-live check for new connections, fixes once writes are decided.

## Shared gaps, ranked by how many checks they block (2026-11-04)

From `checks/*/check.yml` (`python3 -I rules/checks.py`; also in the release record, `shared_gap_ranking`). It ranks
the order of work above by the checks each shared gap holds back. **The order itself is unchanged**: Kylor decides it.

| Shared gap | Blocks | Improves | Where it sits in the order of work |
|---|---|---|---|
| Schedule and service identity (R4) | 10 of 10 checks | | Not a numbered item: the topology Kylor chose (scheduled synthesis report) needs it before any check runs on its own |
| Alert channel | 7 (every check with a client card) | | Item 3 (spec only; the build is engineering's) |
| Typed facts and the claim check | 6 | 3 | Built for CR1 (this session); each later check moves onto it when its own item is built |
| Per-integration health record | 2 (OW1's clean feeds, FS1's expected runs) | 4 | Item 5; the load ledger is its first read |
| Trace-contract field names | 0 | 10 | C1, when the run record is aligned |
| ERP read access | 0 | 3 | Item 6, after Kylor's decision |

## Decisions that are Kylor's (open)

| Decision | Recommendation | Why |
|---|---|---|
| May the agent read the ERP side? | Not directly. Engineering runs its read-only diagnostics on a schedule and stores the counts; the agent reads counts, never credentials | without it, "landed correctly" and "still true" stay invisible |
| Client alert channel | daily email digest first, Admin page later | the research board's stated gate |
| Who verifies F22's NetSuite export in production | The integration engineer, with the agent's "marked sent" watch daily | nobody owns it (PE Reality) |

## Drift in the 2026-11-03 session, and the guardrails

Drift: several rounds on card wording while the pipe (feeds, wipes, ERP side) waited; pictures before higher-blast-
radius checks; priorities proposed from engineering docs without the CEO System pages; F22 called "all good" without
checking Onboarding Reality. Guardrails: `NEXT_SESSION_PROMPT.md`.
