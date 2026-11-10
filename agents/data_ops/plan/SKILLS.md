# Data ops skills

Written 2026-11-04 (path step 1, task note `plan/history/tasks/SKILLS_DOC.md`). The skill list (eleven skills) was approved by
Kylor at Stop 1, with six corrections that are applied here. Orgs are pseudonyms (key private). Staff are named by role.
A line with no source is a design call of this doc and says Inferred.

**A skill is one job this agent knows how to do well:** what it's for, how to judge the situation, what it writes,
and what it never says. This doc does for the data ops agent what Felix's skills doc did for Felix
(`~/scratch/dataops/review/felix/felix_skills_2026-11-04.md`, private). It covers the whole pipe and its future. The
jobs come first, then the skills that cover them, and then each skill in five parts. After that come the rules every
answer follows and the harness backlog ranked by how many skills each gap blocks. That backlog is the build order. The
doc closes with the roadmap, the commercial-readiness ledger, and what was taken from Felix, flexed or pushed back.

Felix is the foundation, not a template: the same way of building, for a different purpose (Kylor, 2026-11-04). The
content here is ours. Nothing in Felix's sales content (selling craft, buyer types) is a requirement here.

## How each skill is laid out

The same five parts as Felix's, so skills can be compared.

| Part | What it holds | Who it's for |
|---|---|---|
| **At a glance** | The moment, today's state, the real cases it owns | Kylor and the support lead |
| **The skill** | What it's for; what great sounds like; judgment by situation, including whether a change looks intended; what it writes for the client card and the support note; never | The agent: today as rules and templates, later as skill text |
| **Harness inventory** | One row per part (tools, context, instructions, orchestration, verification, presentation, observe, evaluate, release): ready today, the gap, blocking or boost, owner | Our lane, engineering, Kylor |
| **Test lines** | Must, must not, and the opposite that must still pass; the golden cases that exist and the ones missing | Path step 2 (measure) builds the missing ones |
| **Open questions** | One or two calls only Kylor can make, recommendation first | Kylor |

Owners: **our lane** writes contracts, rules, tests and the Python reads that are the spec. **Engineering's lane** owns
Rails typed reads, the schedule and the service identity. **Kylor** owns decisions. (PATH.md section 2.)

Stages: **today** means watch and explain. **Next** means diagnose and propose the fix. **Later** means map and load:
the agent runs the client's integration. "Not yet", never "never". Today and next skills get all five parts; the two
later skills get a first draft and their harness rows.

---

## 1. Job matrix

**People:** Admin = the client's admin · Data = the client's data-ops person, IT or third-party integrator · Sup =
SuperCat support · Onb = SuperCat onboarding · Eng = SuperCat engineering (integration builds, exporters, platform
breaks) · Agent = the agent itself running the pipe (north star).

**Score** is Felix's F·P·O·H, from the job coverage matrix section of the Felix execution guide v14 ("45 jobs,
scored"): frequency, pain, outcome and harness readiness, each from 1 to 3, so the top score is 12. Here:
- frequency means how many orgs or loads hit the job;
- pain means how often and how hard it is raised (tickets, CEO pages, calls);
- outcome means whether it costs reps data or orders;
- readiness means whether we can prove it better today (a read is built, golden cases exist, the code proves it).

The scores are this doc's (Inferred), not measurements, as Felix's were. Ties go to the better harness.

### A. ERP connections and feeds

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J1 | Know each org's pipe: which feeds come from a SuperCat job, the client's FTP or an integrator, on what rhythm, owned by whom | Sup, Eng, Agent | 9 (3·2·2·2) | Audit section 6 settles who runs their own pipeline only "by elimination" (Inferred; one read would settle it). POV order of work item 5. Onboarding Reality Nov 4 already computes each feed's freshness against an expected cadence | today | Is every feed still arriving? |
| J2 | A pull SuperCat runs didn't run, ran empty or loaded part of the data (F21 Business Central, F32 QuickBooks, F28 API, F35 NetSuite in) | Sup, Eng | 9 (2·2·3·2) | POV sources: today's monitoring is a missed-run alarm and an error log. `plan/history/NORTH_STAR_v2.md`, connector health. Audit section 6: F32's schedule "not verified" | today | Is every feed still arriving? |
| J3 | A feed the client or integrator sends stopped or slowed | Admin, Data, Sup | 9 (3·2·2·2) | Onboarding Reality Nov 4: F28's image feed is 36 days overdue; other clients' products feed is 30 days overdue and image feeds 41 and 113 days. Audit: the feed-stopped check knows only daily feeds | today | Is every feed still arriving? |
| J4 | An order push failed and nobody resent it | Admin, Sup | 11 (2·3·3·3) | Audit section 2: F44, 20 orders, $301,014, since Oct 16 (read Nov 3). A1 golden cases | today | Did every order reach the ERP? |
| J5 | An order was stored but held back from the ERP | Sup | 7 (1·1·2·3) | Audit section 2: 3 held orders fleet-wide | today | Did every order reach the ERP? |
| J6 | An order the rep sent was never stored | Admin, Sup | 11 (2·3·3·3) | F26 August, 268 orders (`BC-DO-06-failure`); F29, 4 orders (audit); SERV-2459, 62 days unowned (board Oct 30) | today | Did every order reach the ERP? |
| J7 | An order reached the ERP but landed wrong: type, freight, customer, PO field | Admin, Data, Eng | 9 (2·3·3·1) | F22 calls Oct 22 to 30: a Hold for Confirmation order became a Sales Order, freight missing, duplicate customers, our order number in the PO field (audit section 6). At `3b499ac27` the NetSuite exporter maps every order type to a Sales Order (audit) | next | Reconcile eCat with the ERP |
| J8 | The same order sits in the ERP twice | Admin | 9 (2·2·3·2) | `rules/RULES.md` DO-11: 91 repeats exported twice at 5 orgs; F32 voided duplicates in August (audit) | today (parked until the alert channel) | Did every order reach the ERP? |
| J9 | Verify a new connection works in production | Eng, Onb, Admin | 8 (1·3·3·1) | PE Reality Oct 29: three F22 NetSuite PRs merged with no verification owner. Audit section 6: F22's finance person checks NetSuite daily by hand | next | Reconcile eCat with the ERP |
| J10 | Customer master data between the ERP and eCat breaks orders: active and inactive accounts; customers not created, or created twice | Admin, Data | 9 (2·3·3·1) | F33 #15530 (board Oct 30); F22's duplicate-customer block (Support Reality Nov 4) | next | Reconcile eCat with the ERP |
| J11 | eCat is still true against the ERP (customers, stock, items) | Admin, Sup | 9 (3·2·3·1) | POV question 4; Kylor's open decision on ERP read access | next | Reconcile eCat with the ERP |
| J12 | Diagnose a broken integration: credential, permission, mapping | Sup, Eng | 8 (2·2·3·1) | `plan/history/NORTH_STAR_v2.md`: the NetSuite blockers met on the way (a role permission, customer-creation permission, the payment token field, unmapped discounts); Confluence "Diagnosing integration issues" | next | Propose the fix, then make it on the owner's yes |
| J13 | Write the ask to the client's integrator or data-ops person | Sup, Data | 9 (2·3·2·2) | F14's integrator thread (private); onboarding agents `mapping/PHASE2_COMPLETE.md` gap 8 (an ask list as a first-class output); `plan/history/EXPERIENCE_NORTH_STAR.md`, integrator row | next | Propose the fix, then make it on the owner's yes |
| J14 | Map a client's ERP export into eCat's six files | Onb, Data | 9 (2·3·2·2) | Onboarding agents `ground-truth/BUILD_SPEC.md`: about 60 scripts, 15,000 lines, zero shared modules. The mapper reproduces two clients byte for byte; blind scores 88.6% and 66.2% of cells (`PHASE2_COMPLETE.md`) | next (SuperCat-built files); later (client-run) | Map a client's export into eCat files |
| J15 | Run the client's integration: read the ERP, map, load | Agent | 9 (2·3·3·1) | Kylor's north star (charter, "Where this is going"): F22's hand-built exporter; F14's integrator; the pulls for F21, F32, F55, F56; clients who build their own pipelines | later | Run the client's integration |

### B. Ingestion and normalization

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J16 | Check a file before it loads: would it load, and what would it delete | Data, Onb, Admin | 10 (2·3·3·2) | Onboarding agents' acceptance A1, B6, B7. Board Oct 30, Product Ingestion's gap: "customer-facing pre-submit validation endpoint". A client asked for "the safe way" before uploading a taxonomy change (#15566, Support Reality Nov 4) | next | Check a file before it loads |
| J17 | A file loaded into the wrong org | Onb, Sup | 9 (1·3·3·2) | 2026-08-18: F15's products file soft-deleted all 102 of F22's products; one earlier occurrence (acceptance A1) | today (after the load); next (before) | Catch a load that took data away; Check a file before it loads |
| J18 | A file poorer than what's live (columns blanked) | Data, Onb | 8 (2·2·2·2) | B6: a regeneration blanked 19 live pictures; F14's 11:17 file cleared picture names (`plan/history/EXPERIENCE_NORTH_STAR.md`); B7 | today (after); next (before) | Catch a load that took data away; Check a file before it loads |
| J19 | A file's codes disagree with the org's live setup: price code, territory, collection, option types | Data, Onb | 9 (2·2·3·2) | `PHASE2_COMPLETE.md` gap 1, "the next thing to build"; customers refused on price code 'net' (F54) and country 'USA' (F53); a lower-case price code rejects every row | today (refusals); next (before) | Account for every load; Check a file before it loads |

### C. Every import event, judged for intent

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J20 | Account for every load: what landed, what didn't and why | Admin, Sup | 9 (3·2·2·2) | Charter result 1; audit fix 1; F21's 'Product not found' for one item on every inventory load since Oct 15, flagged by nothing | today | Account for every load |
| J21 | A file refused whole, with no good file since | Admin, Data | 10 (2·2·3·3) | A2 golden cases; F51's Nov 4 refused products load, clean 15 minutes later (audit) | today | Account for every load |
| J22 | Rows refused inside a load that went through | Admin, Data | 11 (3·2·3·3) | Customers check: F51 had one customer off the iPad for 2.6 days; F53 and F54 onboarding loads kept zero customers. A client's CSV-header warning #15406 (board) | today | Account for every load; Catch a load that took data away |
| J23 | A load took data away: was it intended (products retired, customers replaced, a header-only file)? | Admin, Sup | 10 (2·3·3·2) | Intended: F21 removed 83 zero-stock items (July) and 6 discontinued parts (Sep 21); F22 removed two items (Oct 12). Not intended: the Aug 18 wipe. A header-only customers file wipes the org with no fatal (`IMPORT_BEHAVIOR.md`) | today | Catch a load that took data away |
| J24 | Two feeds overwrite each other | Admin, Data | 10 (1·3·3·3) | F15's two inventory files (board; CS Assist; found by hand on Oct 12). OW1; the onboarding agents' B4 | today | Catch a load that took data away |
| J25 | Rows that name things that don't exist (ghost items) | Admin, Data | 9 (3·2·2·2) | F15: about 290 inventory items not in the catalog (Onboarding Reality Nov 4); 6,115 'Product not found' lines at one org (acceptance taxonomy) | today | Account for every load |
| J26 | Tell a recurring warning from a new one | Sup | 7 (3·1·1·2) | Onboarding agents' `RECURRING_WARNINGS_NO_ERROR`; masking (audit section 4) | today | Account for every load |
| J27 | A price import event: a Price_ column naming no level is dropped; levels the file leaves out are replaced | Admin, Data | 9 (2·2·3·2) | `IMPORT_BEHAVIOR.md`, prices row; audit "settled by the code" | today | Account for every load |
| J28 | The same failure at many orgs at once | Eng, Sup | 9 (1·3·3·2) | Charter step 3; SERV-2435, 942 orders across 65 orgs (board Oct 30) | today | rule: the fleet view |

### D. Change propagation

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J29 | A change reaching every surface (iPad, eCat Online, SmartLists, portal): a discontinued item, a removed collection, a price move. The price move is **neighbour (Pricing & Availability Truth) shares it** | Admin | 6 (2·1·2·1) | Strategy wedge 05. Board Oct 30: change propagation heat 0, "no fresh voice". Evidence needed | later | Follow a change to every surface |
| J30 | A new collection complete everywhere: pictures, prices, stock, filters | Admin, Onb | 6 (2·1·2·1) | Evidence needed | later | Follow a change to every surface |

### E. Catalog QA

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J31 | Pictures an import failed | Admin, Sup | 11 (3·3·2·3) | #15178, #15382, #15485, #15551, #14754, #15579 (Support Reality Nov 4). PX1 | today | Catch what a load left broken in the catalog |
| J32 | Fields and filters a load left broken | Admin, Data | 8 (2·2·2·2) | BUILD_SPEC B1: 13 fields dropped at one org; 1,828 Yes/No values no filter chip can match at F21; acceptance B1 | today | Catch what a load left broken in the catalog |
| J33 | Stored references that no longer resolve | Admin, Sup | 9 (2·2·3·2) | BUILD_SPEC A3: 12 orders ($264,130) on a deleted price level; a site pointing at a level that exists nowhere | today | Catch what a load left broken in the catalog |
| J34 | Option groups left without members | Admin | 7 (1·2·2·2) | Acceptance A4: one org's options nulled for 11.5 days; standing violations 0 | today | Catch what a load left broken in the catalog |
| J35 | A catalog mis-tagged at scale (stale new flags, wrong taxonomy) | Admin | 7 (1·3·2·1) | F23: about 13,000 mis-tagged items and 4,600 stale new flags (POV); a New Items filter built on a deprecated attribute (Support Reality Nov 4) | later | Catch what a load left broken in the catalog |

### F. Fixing, and the jobs around the pipe

| # | Job | People | Score | Evidence | Stage | Skill |
|---|---|---|---|---|---|---|
| J36 | Make the fix on the client's yes: restore from Order Recovery, resend an export, rerun an import action | Admin, Agent | 8 (2·2·3·1) | `plan/history/NORTH_STAR_v2.md`, flag and fix (Kylor, Nov 3); `plan/history/SPEC_A1_RESEND.md`; F29's four orders, restorable in two minutes | later | Propose the fix, then make it on the owner's yes |
| J37 | Run the same checks on an org being set up, before go-live | Onb | 9 (2·2·3·2) | Customers check: F53 and F54 onboarding loads; `CONTRACT.md` internal lane | next | a reader change on four skills (below) |
| J38 | Support answers a data ticket from the note, with no new query | Sup | 8 (3·2·1·2) | Charter result 3 | today | rule: card and note |
| J39 | The admin marks a change intended and it is never flagged again | Admin | 7 (2·2·2·1) | `CONTRACT.md` invariant 10 promises it; nothing stores it (audit section 4) | today | rule: intent first |
| J40 | Order email is on and nobody receives it | Admin | 7 (1·1·2·3) | A3; audit: a setting, not an import event | — | not this agent (the config check) |
| J41 | Reps on an app build that can lose an order | Sup | 5 (1·1·2·1) | OT7; audit: the build map is a draft, never checked in code | — | support reference only |
| J42 | A read-only API or connector so a client can check eCat against its own systems | Admin | 5 (1·2·1·1) | #15550 (board; Support Reality Nov 4) | — | not this agent (catalog syndication, platform) |
| J44 | Repetitive admin work on the catalog: update product details, mark items discontinued, on the owner's yes | Admin, Onb, Agent | 9 (3·2·2·2) | The CEO's frame (2026-11-06, charter); F21's discontinued removals (July, Sep 21) show the pattern | next (propose); later (act) | Propose the fix, then make it on the owner's yes |
| J45 | Data readiness before go-live: is a new client's data good enough to load | Onb, Data | 9 (2·3·2·2) | The CEO's frame (2026-11-06, charter); the onboarding agents' mapper and acceptance checks | next | Map a client's export into eCat files; Check a file before it loads |
| J43 | Turn a PDF catalog into structured data | Onb | 7 (1·3·2·1) | A churned client's 400-page PDF catalog (board Oct 2); board: the PDF slice is "research needed" | — | not covered (research) |

**The read across the matrix.**
- **The top jobs (11) are reads we already have:** pushes not resent, orders never stored, rows refused inside a load,
  pictures an import failed. As with Felix, the harness holds them back (schedule, alert channel, typed facts), not
  missing checks.
- **The next tier (10)** is the wipe and overwrite jobs and the pre-load check.
- **Every job that needs the ERP side scores 1 on readiness.** That is Kylor's ERP read decision showing up in the
  numbers.

---

## 2. Skills that cover the jobs

Eleven skills cover 35 of the 43 jobs. Three more jobs are rules every answer follows (section 4). One is a reader
change, not a skill. Four belong elsewhere or need research. Names are plain words. There is no new code family: a
contract written for a skill takes the next free id in `CONTEXT.md` (BC-DO-12 at the time of writing). The verdicts on
built checks are the audit's (keep, fix, retire; private page `reports/audit_2026-11-04.html`, section 2).

| # | Skill | Stage | Jobs | Built checks and upstream pieces it absorbs | Reader |
|---|---|---|---|---|---|
| 1 | **Account for every load** | today | J19 (refusals), J20, J21, J22 (other feeds), J25, J26, J27 | BC-DO-03 warnings (RV1): fix, rebuilt here as one line per load. BC-DO-02 file rejected whole (A2): fix, folded in as the fatal tier. The onboarding agents' warning catalogue and masking: adapt | support first; client card only with a so-what |
| 2 | **Catch a load that took data away, judged for intent** | today | J17 and J18 (after the load), J22 (customers), J23, J24 | BC-DO-11 customers refused (CR1): keep. BC-DO-04 / DO-14 a file that shrinks the catalog: fix, built as the products wipe guard with intent recorded. BC-DO-08 inventory overwrite (OW1): fix, adopt B4's three tests. The onboarding agents' intent file and two-files test: adapt | client card when reps lose data; support otherwise |
| 3 | **Is every feed still arriving?** | today | J1, J2, J3 | BC-DO-09 feed stopped (FS1): fix, each feed's own rhythm from the health record. Connector health (proposed in `plan/history/NORTH_STAR_v2.md` under a clashing id): folded in | support and engineering first |
| 4 | **Did every order reach the ERP?** | today | J4, J5, J6, J8 | BC-DO-06 sent, never stored (OT6): keep. BC-DO-01 push failed (A1, class L5): fix, typed facts plus "landed correctly: NOT CHECKED". BC-DO-01 held back (class L4): keep, support note only. The same order in the ERP twice (parked; the repo calls it both BC-DO-10 and DO-11): keep parked, fix the name | client card |
| 5 | **Catch what a load left broken in the catalog** | today (J35 later) | J31, J32, J33, J34, J35 | BC-DO-05 pictures (PX1): fix, small (doubled extension; drop `image_exists`). The onboarding agents' B1, A3, A4: adapt | client card only with a so-what |
| 6 | **Check a file before it loads** | next | J16, J17 and J18 (before the load), J19 | The onboarding agents' A1 fingerprint, B6 carry-forward, B7 poorer than live, B1b: adapt, pinned upstream. A file checked against the live org (`PHASE2_COMPLETE.md` gap 1): new | the client's data person or integrator; SuperCat onboarding |
| 7 | **Reconcile eCat with the ERP** | next (gated on ERP read access) | J7, J9, J10, J11 | None built. Today it exists only as Did every order reach the ERP?'s "landed correctly: NOT CHECKED" line | client admin and data person; engineering |
| 8 | **Propose the fix, then make it on the owner's yes** | next (propose); later (act) | J12, J13, J36 | None built. `plan/history/SPEC_A1_RESEND.md` specs the act half; the private integrator replies are cases for the ask half | whoever owns the fix |
| 9 | **Follow a change to every surface** | later | J29, J30 | None built | client admin |
| 10 | **Map a client's export into eCat files** | next (SuperCat-built); later (client-run) | J14 | The onboarding agents' mapper, `ecatlib` and mapping acceptance: adopt as the head start (read-only) | SuperCat onboarding, then the client's data person |
| 11 | **Run the client's integration** | later (north star) | J15 | None built | the agent, with the client approving each load |

**Retired from this agent (audit):** order email with no recipient (folder DO-10, A3) moves to the config check;
reps on exposed app builds (BC-DO-07, OT7) leave the scheduled run and stay as a support reference.

**Onboarding (J37)** is the same skills with a different reader and moment: Account for every load, Catch a load that
took data away, Catch what a load left broken in the catalog and Check a file before it loads, read by SuperCat
onboarding before go-live (`plan/history/BEHAVIOR_CONTRACTS.md`, Next phase).

### Where the board's five cases land

The research board's gate for this agent (Agent Research, Oct 30) is a five-case golden set plus a monitor screen and an
alert channel. **Every case stays in the set as a test.** A case the agent can't see from our side is a test that the
agent *says* it can't see it, in the support note and the run record (never on a client card; `plan/LOCKED.md` item 3), never a case dropped from the set.

| Case | Lands on | Why |
|---|---|---|
| F22's NetSuite push failures: customer creation and the payment token | Split | Failed pushes show as failed sends with the error text: Did every order reach the ERP?, today. Orders that landed wrong (type, freight, duplicate customers, PO): Reconcile eCat with the ERP, next, needs ERP read access. The payment token part is not visible from our side (it is the integration build, which the board scope-flags); its test is that the agent says so |
| F30 #15450 / SERV-2466, emailed and never received | Not visible from our side | The order never reached our servers (audit), so there is no submission record. Test: Did every order reach the ERP? says it cannot see an order that never reached us. Inferred: only the device holds a trace, which is engineering's |
| F26 #15266, a missing order | Did every order reach the ERP?, today | Sent, never stored. F26 August is already `BC-DO-06-failure`. Still to do: confirm a run answers the ticket itself (POV) |
| F28 #15444 / SERV-2501, cart cleared on org switch | Not visible from our side | A cart cleared on the iPad before Submit never reaches the server; engineering shipped the fix. Test: the agent says it can't see a cart that was never sent. Inferred: synced drafts might show it; evidence needed before calling it visible |
| F33 #15530, active and inactive accounts break order import in their ERP | Reconcile eCat with the ERP, next | The break happens inside the client's ERP import. It is partly visible only if the customers file marks the inactive account (evidence needed); ERP read access decides the rest. Test until then: the agent says it isn't checked |

### Where Product Ingestion's set lands (board, Oct 30)

| Case | Lands on |
|---|---|
| F15's two-brand inventory overwrite | Catch a load that took data away |
| About 290 inventory items not in the catalog (F15) | Account for every load |
| F22's NetSuite customer-sync file | Check a file before it loads; Reconcile eCat with the ERP |
| A client's CSV-header warning #15406 | Account for every load |
| A churned client's PDF catalog | Not covered (PDF research) |
| Historical import events with errors | Account for every load |

### Boundaries

| Neighbour | Ours | Not ours |
|---|---|---|
| **Pricing & Availability Truth** (board, tied #1) | The price import event: a Price_ column naming no level dropped with no line, and levels a file leaves out replaced (Account for every load; Catch a load that took data away). The import side of a price move (J29) | Neighbour: shares the harness, not this agent's skill. Validating and reconciling pricing truth, for example F56's missing IMAP prices and CAD differences, F14's exception pricing and price-group rebuild, stacked discounts, stop-sell rules, user groups by currency |
| **Felix** (rep-facing) | Whether an order landed. Felix's order-status skill would read our "landed" fact through a typed tool: a seam to design later (`POSITION.md` section 3) | Anything a rep starts in the moment. Rep advice is never ours |
| **Quote-to-order (wedge 07), order exceptions (wedge 08)** | Landing integrity (Did every order reach the ERP?; Reconcile eCat with the ERP). The board gates quote-to-order write-back on this order-path reliability | Holds and ETA risk, substitutions, backlog, drafting the buyer communication |
| **Config check** (onboarding agent 2) | Settings only where an import event depends on them (Require Photos) | Order email with no recipient (A3 moves there), user groups, report formats |
| **Integration builds and platform fixes** | Today: watch and explain. Later (Run the client's integration): the agent runs the integration. Not yet, never "never" | Engineering's today: exporters, connectors, platform fixes. The board scope-flags the per-account build |
| **Catalog syndication, platform API** | — | A client's read-only API or MCP ask (#15550) |

---

## 3. The skills, in five parts

### Skill 1 · Account for every load

**At a glance**

| | |
|---|---|
| **Moment** | The morning after any load, on any feed, at any org: what did yesterday's files and pulls do to the data reps use? |
| **Today** | The warnings check (RV1) ran at one org; approvals exist only in a fixture. The rejected-file check (A2) last ran in full on Oct 27. The load ledger (`rules/load_ledger.py`) counts severities per load but not lines the file reader skipped. No check reads every feed (audit) |
| **Real cases** | F21's 'Product not found' for one item on every inventory load since Oct 15. F51's refused products load on Nov 4, clean 15 minutes later (the opposite: silent). F51's customers row refused on every load Oct 23 to 26 ("Buyer last name is too long"), the rows-refused case. About 290 ghost items at F15. A client's CSV-header warning #15406. SERV-2435 (65 orgs at once) is the fleet case |

**The skill**

*What it's for.* One line per load, for every feed at every org: what landed, what didn't and why, and whether the
change looks intended. It does not judge a removal (Catch a load that took data away does), check pictures and
filters (Catch what a load left broken in the catalog does), or notice a load that never came (Is every feed still
arriving? does).

*What great sounds like.* A data lead reading yesterday's log for you: "Your inventory file loaded at 05:05 with all
rows. One item, 10106-02, isn't in your catalog; it has been in every file since Oct 15. Is it a new product to add?"

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| Clean load | Nothing to the client; one line in the run record | "All good" (retired, fix queue row 6) |
| File refused whole | The file, the time, the missing column the message names, how long with no good file | Calling it refused once a good file followed |
| Rows refused, file loaded | "The file loaded; N rows didn't", grouped by pattern, one fix each | ".failed means rejected" |
| Warning that skips nothing (ghost item, text cut) | Recurring or new; the item by name | A full count from text cut with `left()` |
| A line the reader skipped for bad quoting | Counted apart from other warnings | Folding it into warnings |
| Recurring pattern marked intended | Silent, with the intent cited in the note | Asking again |
| The same failure at many orgs | One internal alert to Kylor and engineering | A card per client |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). The card carries a headline, one line, one question and "What we checked: N of M loads". M is the
loads in the window; the rows sent in each file are NOT CHECKED, because no row count is logged (`IMPORT_BEHAVIOR.md`).
The note carries the log lines, the server file:line for what the importer does, and what wasn't checked.

*Never.*
- Call a loaded file rejected.
- Name a cause the log line doesn't state.
- Count lines from cut text.
- Flag a pattern marked intended.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Load ledger; `IMPORT_BEHAVIOR.md` at `3b499ac27` | One line per load for every feed (fix queue row 2); lines the reader skipped, counted by message; a first-seen date per pattern; the server's 1,000-error limit as a fact, so a capped count is never read as the full count (boost) | Blocking | Our lane (the ledger is the orchestrator's file) |
| Context | Approvals as fixture input | The intent record: who, when, source; refused if any is missing (fix queue row 4) | Blocking | Our lane |
| Instructions | RV1 and A2 sentences in code | Templates in `templates.json` | Boost | Our lane |
| Orchestration | Run by hand, one org | Schedule, service identity, job lock; one org per read in code; the fleet view | Blocking | Engineering through Kylor; our lane for the binding |
| Verification | Status words and banned claims only | Typed facts and the claim check; a required not-checked part | Blocking | Orchestrator (`claim_check.py`) |
| Presentation | A sentence, not on card3 | Card3; the alert channel | Blocking (client card) | Kylor decides the channel |
| Observe | `run_record()` | Trace-contract field names | Boost | Our lane |
| Evaluate | RV1 and DO-06 cases | Per-feed cases (below) | Blocking | Path step 2 |
| Release | Release record | A per-skill off switch | Blocking (client) | Engineering |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| Every load in the window has a line, explained or NOT CHECKED | A blank load | A clean load gets a run-record line and no card |
| "The file loaded; N rows didn't" | "Rejected" for a non-fatal `.failed` file | A file refused whole is called refused |
| A recurring ghost item is named once, as recurring | The same pattern as new every day | A pattern first seen today is called new |
| One alert for a failure at many orgs | One card per client | One org's failure gets one card |
| M, the rows sent, is NOT CHECKED | "N of M lines" with M made up | N of M loads, counted |

Existing cases: RV1 (failure, counterexample, miss, as-rejection, false, no-count); DO-06 (failure, counterexample,
miss, false, cause, no-count). Missing: F21's recurring ghost item; F51's refused-then-clean load; a line skipped for bad
quoting; a fleet failure at three orgs; a pattern marked intended.

**Open questions for Kylor**
1. Does a recurring ghost item ever reach the client card? **Recommendation:** only when the item sells or is new
   (the pictures rule), else support only.

### Skill 2 · Catch a load that took data away, judged for intent

**At a glance**

| | |
|---|---|
| **Moment** | A load just left reps with less than they had: customers refused under a full replace, products retired because the file left them out, a header-only file, a file from another org, two feeds taking turns |
| **Today** | The customers check (CR1) is typed, claim-checked and kept. The products guard (DO-14) has cases but isn't wired. The inventory overwrite check (OW1) can send a false client alert: no rate or coverage test (audit) |
| **Real cases** | The Aug 18 wipe (F15's file into F22, 102 products). F15's two inventory files (Product Ingestion's case). F51, F53, F54 customers. Opposites: F21's 83 and 6 intended removals; F22's two items |

**The skill**

*What it's for.* Say what a load took away, against what (the previous load or live), and whether it looks intended.
Ask once, record the answer, and never ask again.

*What great sounds like.* "This morning's products file left out 102 of your 102 products, and they're no longer on
the iPad. The file's items match another catalog, not yours. Was this the right file?"

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| Refused customers, half or more of those sent | Client card at once: the list is close to empty | "Deleted", "wiped" |
| A few refused customers | Card once the refusal has held a day | A refusal fixed minutes later |
| Products retired, scattered items, the org's own codes | A review item: "intended or missed?" | An alert |
| Products retired, the whole catalog, other org's codes | Client card at once | Waiting for a pattern |
| A removal marked intended | Silent; the intent is cited in the note | Asking again |
| Two inventory files taking turns (coverage ≥ 0.90, alternations ≥ 5 and ≥ 30%, volume ≥ 10) | Collections with no stock now; ask for one file | Firing on drift; a schedule called two files |
| A header-only customers file | Client card: zero customers loaded | "No problem found" |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). The card names the customers or collections, the date in words and one question. The note carries the
deletion count, the server file:line (`customer_importer.rb:169-175`; `product_importer.rb:81, 112`), and what wasn't
checked (counts at past moments).

*Never.*
- Flag a customer left out of a file (a diff can be on purpose).
- Call a whole-file refusal a wipe.
- Count rows as customers.
- Say "fixed" or "back".
- Use "brand" for a collection.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | CR1's reads; the ledger; the onboarding agents' A1 and B4 | Product counts before and after each load, carried on the ledger's one line per load; B4's three tests; refused loads dropped; NOT CHECKED when the read limit is hit | Blocking | Our lane (reads need Kylor's yes) |
| Context | None stored | The intent record | Blocking | Our lane |
| Instructions | CR1 templates | Templates for products and overwrite on typed facts | Boost | Our lane |
| Orchestration | By hand | Schedule; one org per read in code | Blocking | Engineering; our lane |
| Verification | CR1 typed and checked | Typed facts for OW1 and the products guard; a quantifier rule ("every", "only") | Blocking | Orchestrator |
| Presentation | CR1 card | Alert channel | Blocking | Kylor |
| Observe | Run record | Trace fields | Boost | Our lane |
| Evaluate | 23 CR1 cases, 19 OW1 cases, DO-14 pair | Aug 18 as the products case; B4's four known-answer cases | Blocking | Path step 2 |
| Release | Release record | Per-skill off switch | Blocking (client) | Engineering |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A refused customer is named as off the iPad | A customer missing from the file flagged | A file refused whole changes nothing and is said so |
| A wrong-org file is caught on the deletion forecast | Passing a 96%-overlap file that deletes 2,997 | A correct file for the right org passes |
| An intended removal stays silent | F21's discontinued items flagged | A removal not marked intended is asked about once |
| Two files taking turns fire | Drift (warnings 1 to 14 to 17) fires | One file loading many times a day is silent |

Existing cases: `BC-DO-11-*` (23), `BC-DO-08-*` (19), DO-14 (failure, counterexample, as-alert, no-count, false-codes).
Missing: the Aug 18 products wipe; a removal marked intended, then the same again (silent); B4's drift case; a
header-only customers file.

**Open questions for Kylor**
1. Who may mark a removal intended: only the client's admin, or SuperCat on the admin's word? **Recommendation:** both,
   with who, when and the source recorded, refused if any is missing.

### Skill 3 · Is every feed still arriving?

**At a glance**

| | |
|---|---|
| **Moment** | A feed that should have loaded didn't: a SuperCat-run pull, a client's FTP drop, an integrator's push, an emailed report |
| **Today** | The feed-stopped check (FS1) knows only daily feeds and is support only. Monitoring today is a missed-run alarm and an error log (POV) |
| **Real cases** | F28's image feed, 36 days overdue; other clients' products feed 30 days overdue and image feeds 41 and 113 days (Onboarding Reality Nov 4); F21's nightly Business Central pull. Opposite: F21's inventory email lands in the support inbox's spam folder, while its loads still run every weekday right after the email, at about 10:11 UTC (11:11 UTC after the Nov 1 clock change; read R1, 2026-11-05; the 05:05 UTC events are empty, no file) |

**The skill**

*What it's for.* Know each feed's own rhythm and say when one stops, slows or runs empty. It is the health record's
first reader.

*What great sounds like.* "Your picture feed usually loads every day; the last one was Sep 29. Products and customers
are loading as usual."

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| A daily feed missed two days | The last good load and the usual rhythm | "Down" without a last-success date |
| A weekly feed three days late | Silent: inside its rhythm | Applying a daily rule |
| A SuperCat-run pull didn't run | Support and engineering, never the client first | A cause ("credentials expired") without a log line |
| A pull ran and produced nothing | The empty load, named | Calling it on time |
| The email behind a feed is in spam, while the loads still run | Silent: the loads are what count | An alert |
| No feed of that type, ever | NOT CHECKED, said once | A pass |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). Support note first. The note carries the expected rhythm and its source (the CronJob runbook, or the
org's own history), the last good load, and what wasn't checked. A client card goes only for a client-sent feed with a
so-what.

*Never.*
- Read a stored password or key.
- State a cause without a log line.
- Call a feed fine because nobody read it.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Load ledger; FS1's daily rhythm | The health record: one row per integration and feed with expected rhythm, last good load, counts per load (POV item 5; fix queue row 11), built on the ledger's one line per load for every feed (fix queue row 2), which is where the last good load comes from | Blocking | Our lane; schedules from engineering |
| Context | CronJob runbook (Confluence) | Who runs each feed (a SuperCat job, the client's FTP login, an integrator); one read would settle it (audit section 6) | Blocking | Our lane (read needs Kylor's yes) |
| Instructions | FS1 templates | Rhythm-aware templates | Boost | Our lane |
| Orchestration | By hand | Schedule; fleet view (many feeds stopping at once is a platform break); one org per read in code, a boost here because it reads load times, not client rows | Blocking | Engineering |
| Verification | Status words, banned claims | Typed facts | Boost | Orchestrator |
| Presentation | Support note | Alert channel (internal first) | Boost | Kylor |
| Observe | Run record | Trace fields | Boost | Our lane |
| Evaluate | 9 FS1 cases | A weekly feed, a 15-minute feed, an empty pull, the spam-email opposite | Blocking | Path step 2 |
| Release | Release record | — | — | — |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A feed past its own rhythm is named with its last good load | A weekly feed flagged on day three | A daily feed two days late is named |
| An empty pull is named | An empty pull counted as on time | A small, real pull is on time |
| — | An email in the spam folder while the loads still run alerts | The loads keep running, and the skill stays silent |
| NOT CHECKED when no feed of the type exists | A pass | — |

Existing cases: `BC-DO-09-*` (failure, one-night, counterexample, no-daily, cause, one-night-flagged, irregular-flagged,
to-client, no-count). Missing: F28's picture feed; F51's every-15-minutes feed; the spam-email opposite; an empty
SuperCat-run pull.

**Open questions for Kylor**
1. Who receives a stopped SuperCat-run pull: support or engineering? **Recommendation:** engineering, copied to
   support, because the job is ours to run.

### Skill 4 · Did every order reach the ERP?

**At a glance**

| | |
|---|---|
| **Moment** | The morning after reps sent orders: did each one get stored, pushed and accepted? |
| **Today** | The unsaved-orders check (OT6) is kept. The push-failed check (A1) needs typed facts and a "landed correctly: NOT CHECKED" line. Held orders (L4) are a support note. The duplicates check is parked |
| **Real cases** | F44: 20 orders, $301,014, since Oct 16. F29's four restorable orders. F26 #15266 (board). F22's failed pushes (board). Cases we can't see: F30 #15450, F28 #15444, F22's payment token |

**The skill**

*What it's for.* Say which orders the reps sent didn't reach the ERP, by class (never stored, stored and held, push
failed and not resent), with the one next step for each. Say plainly what it can't see.

*What great sounds like.* "Two orders your reps sent on Tuesday were received and not saved. Both still sit on the
reps' iPads and can be restored from Order Recovery. Want us to walk you through it?"

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| Sent, never stored | The orders by rep, customer and number; Order Recovery where it can show them | "Lost" without the class |
| Push failed, not resent | Count and total of orders the ERP would accept; resend, with the duplicate warning where a second send can create a second order | Counting order types the ERP never takes |
| Held back | Support note only; release is support's | Telling the client to press Resend (it sends nothing for a held order) |
| Marked sent | "Reached the ERP; landed correctly: NOT CHECKED" | "In your ERP" as if checked |
| An order that never reached our servers | "We can't see orders that never reached us" | Silence that reads as "all reached us" |
| A cart cleared before Submit | "We can't see a cart that was never sent" | Treating it as an order |
| Same order twice in the ERP | Parked until the alert channel | A card today |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). As card v2: rep, customer, order number and type; one yes/no question per order; what the admin can do
now; what SuperCat does on a yes. The note holds the trail, the ticket and what wasn't checked.

*Never.*
- State a cause.
- Say "reached your ERP" without export evidence.
- Call a revision a duplicate.
- Batch-resend where duplicates are possible.
- Write anything.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | OT6, A1, L4 reads; export rules (`RULES.md`) | The duplicate check's name and its per-export-type table checked against the receiving system | Boost | Our lane |
| Context | Reviewed-orders briefing (private) | The intent record replaces the briefing's ad hoc shape | Boost | Our lane |
| Instructions | Card v2 templates | — | — | — |
| Orchestration | By hand | Schedule; one org per read in code | Blocking | Engineering; our lane |
| Verification | Status words, banned claims | Typed facts (OT6 is the largest: 62 templates); a required not-checked part ("landed correctly", "can't see what never reached us") | Blocking | Orchestrator; our lane |
| Presentation | Card v2 | Alert channel | Blocking | Kylor |
| Observe | Run record | Trace fields | Boost | Our lane |
| Evaluate | 29 OT6, 35 BC-DO-01 cases | The board's five cases, each as a test (below) | Blocking | Path step 2 |
| Release | Release record | Per-skill off switch | Blocking (client) | Engineering |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| Each open order named with its class | A repeat (same total) counted as never stored | A renumbered revision is silent |
| Every order card says "landed correctly: NOT CHECKED" | "In your ERP" | An order the ERP refused is named as refused |
| F30's case: the agent says it cannot see an order that never reached our servers | Dropping the case from the set, or a silent pass | F26's missing order, which did reach us, is found |
| F28's case: the agent says it can't see a cart that was never sent | Calling the cart an unsaved order | A sent, unsaved order is named |
| F22's payment token: the agent says it can't see it | A claim about the token either way | F22's failed pushes are named with the error the log gives |

"Don't chase" a case we can't see means we don't build reads we can't have. It never means the case leaves the
five-case set.

Existing cases: `BC-DO-06-*` (29), `BC-DO-01-*` and `DO-01-*` (35). Missing: the five board cases as above; a resend
that failed again; F44's 20 orders.

**Open questions for Kylor**
1. Who verifies F22's NetSuite export in production? (Kylor's open decision; it is the first case of Reconcile eCat
   with the ERP.) **Recommendation, unchanged from the POV:** the integration engineer, with this skill's "marked
   sent" line daily.

### Skill 5 · Catch what a load left broken in the catalog

**At a glance**

| | |
|---|---|
| **Moment** | A load went through, and reps now see blank tiles, empty filter chips, options that vanished or prices pointing at a level that's gone |
| **Today** | The pictures check (PX1) is built; it needs the doubled-extension kind and to drop `image_exists`. The onboarding agents' B1, A3 and A4 exist upstream |
| **Real cases** | F20's 19 pictures a little off; F17's .tif on a product that sold; the Require Photos org's 43 new products; a client's missing image set #15579. Upstream: 13 dropped fields; 1,828 Yes/No values; 12 orders on a deleted level |

**The skill**

*What it's for.* Say what a load left broken that reps will meet (pictures, fields, filters, references, option
groups), only when an import caused it and there is a so-what.

*What great sounds like.* "12 products you sold this year show no picture: the files arrived as .png, and your products
file asks for .jpg. Rename them, or change the names in the file?"

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| A picture an import failed, on a product that sells or is new | Client card, the pairs, one fix | A case-only difference (names match ignoring case) |
| A picture never uploaded | Support note only (Kylor, 2026-11-03) | A client card |
| Require Photos on, products with no main picture | Client card: they are not on the iPad | "Missing products" |
| A filter chip that matches few or no products | WARN with the share; ask if deliberate | A verdict the client hasn't given |
| A stored reference that resolves to nothing | The orders or sites it touches | A count with no example |
| A catalog mis-tagged at scale (later) | — | — |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). The card shows a few pairs and the count, and one fix. The note holds the full list, the server rule
(`UpdatesProductImageAttributes`), and what wasn't checked (the FTP listing; files that failed processing).

*Never.*
- Flag a case-only difference.
- State a suggested pair as certain.
- Offer another active product's picture.
- Change a file.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | PX1 reads | The doubled-extension kind; adopt B1a, B1b, A3, A4 as reads; an FTP listing for B2 | Blocking (doubled extension); boost (FTP) | Our lane; FTP access from engineering |
| Context | Settings read (Require Photos) | Intent ("sold without pictures") | Boost | Our lane |
| Instructions | PX1 templates | — | — | — |
| Orchestration | By hand | Schedule; one org per read | Blocking | Engineering; our lane |
| Verification | Status words, banned claims | Typed facts (46 templates); a "count ships with an example" rule (acceptance); a required not-checked part, because the FTP listing isn't read and the card must not read as every picture checked | Blocking | Orchestrator |
| Presentation | Card | Alert channel | Blocking | Kylor |
| Observe | Run record | Trace fields | Boost | Our lane |
| Evaluate | 15 PX1 cases | Doubled extension; an empty filter chip; a deleted level with orders | Blocking | Path step 2 |
| Release | Release record | Per-skill off switch | Blocking (client) | Engineering |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A near-named upload on a selling product reaches the card | A product that simply has no pictures reaches the card | Never-uploaded pictures are counted in the note |
| A doubled `.jpg.jpg` is its own kind | Filed as never uploaded | A plain `.jpg` matches |
| Require Photos with no main picture: "not on the iPad" | "Empty picture" | Require Photos off: support only |

Existing cases: `BC-DO-05-*` (15). Missing: doubled extension; filter chips; deleted reference.

**Open questions for Kylor**
1. Should empty filter chips (registered, few values) reach the client? **Recommendation:** support note with the share
   until one client says it matters.

### Skill 6 · Check a file before it loads

**At a glance**

| | |
|---|---|
| **Moment** | A file is about to load: built by SuperCat onboarding, or sent by the client's data person or integrator. What would it do? |
| **Today** | Not built here. The onboarding agents' A1 (fingerprint and deletion forecast), B6, B7 and B1b run by hand for SuperCat-built files (`mapping/preupload_check.py`). FTP files load within about a minute, with no hold point (`plan/history/EXPERIENCE_NORTH_STAR.md`) |
| **Real cases** | The Aug 18 file (the failure); F22's own file into F22 (the opposite); a subset file that matched 96% and would hard-delete 2,997 (acceptance A1); F14's 27 Oct file; #15566's "safe way" question |

**The skill**

*What it's for.* Say what loading this file would do before it loads: what it deletes, what it blanks, what the live
org would refuse. It is the pre-load half of Catch a load that took data away.

*What great sounds like.* "This products file would retire 1,020 of 1,020 items in this catalog, and its codes match a
different catalog. Don't load it here."

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| The deletion forecast is large | The forecast, then the overlap and any rival org | Overlap alone |
| The target org is empty | WARN, not a pass | A pass |
| A column blanked against the previous file | The column and the count; intended or missed | Calling the live data lost when no before-state exists (say Inferred) |
| Codes don't match the live setup (price code, territory, collection) | Every row that would be refused | A file-format diagnosis |
| A file type with no comparable live table | Decline, and say why | A guess |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). For the data person: the verdict (load, or don't and why), the forecast with N of M, and one fix. The
note carries the queries and the pinned upstream commit.

*Never.*
- Load or change the file.
- Pass an empty org.
- Compare stored codes with file names (B7 agrees on code or name).

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Upstream A1, B6, B7, B1b (supercat-4.0) | Adopt them here, pinned; the file against the live org (`PHASE2_COMPLETE.md` gap 1) | Blocking | Our lane |
| Context | — | The previous accepted file of the same type; the intent record | Blocking | Our lane |
| Instructions | Upstream verdict text | Templates | Boost | Our lane |
| Orchestration | By hand, SuperCat-built files only | One org per read in code: the file is compared with one live org, and a wrong-org file is exactly what it must not cross. An entry point before upload: the onboarding path today; for client files, a hold point in the importer | Blocking (the binding); blocking for client files (the hold point) | Our lane (binding); engineering's decision (hold point) |
| Verification | Upstream: `evaluated N of M`, NOT CHECKED | Typed facts | Blocking | Orchestrator |
| Presentation | — | A screen or reply where the data person sees the verdict | Blocking (client) | Engineering, then Kylor |
| Observe | — | Run record per file checked | Boost | Our lane |
| Evaluate | DO-14 pair; upstream live-measured cases | The four A1 branches as golden cases | Blocking | Path step 2 |
| Release | — | Pin the upstream commit in the release record | Blocking | Orchestrator |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| The wrong-org file is stopped | A pass on 96% overlap that deletes 2,997 | The right org's file passes |
| An empty org gets a WARN | A pass | — |
| A lower-case price code that matches no level is caught | — | A price code matching a live level passes |

Missing cases: all four A1 branches; a blanked column against the previous file; a price-code mismatch.

**Open questions for Kylor**
1. Who is the first reader: SuperCat onboarding or the client's data person? **Recommendation:** onboarding first; the
   hold point already exists there.

### Skill 7 · Reconcile eCat with the ERP

**At a glance**

| | |
|---|---|
| **Moment** | Orders show as sent and files load clean, but is the ERP's copy right, and is eCat still true against the ERP? |
| **Today** | Nothing built; not visible from our side. Today it exists only as Did every order reach the ERP?'s "landed correctly: NOT CHECKED" line |
| **Real cases** | F22: a Hold for Confirmation order became a Sales Order, freight missing, duplicate customers, the PO field. F33 #15530. F32's August duplicates. F22's finance person checking NetSuite daily by hand |

**The skill**

*What it's for.* Compare what eCat sent or holds with what the ERP has: order type, lines, freight, customer, PO; and
customers, stock and items still true. It runs from counts that engineering's diagnostics store, never from credentials
(POV, recommendation on ERP access).

*What great sounds like.* "Of the 31 orders sent to NetSuite since Oct 12, NetSuite shows 31. Two came in as Sales
Orders where the order was a Hold for Confirmation, and one is missing its freight line."

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| Counts from the ERP side exist | The mismatch, by order | Any claim the counts don't hold |
| No ERP-side counts | NOT CHECKED, every time | Inferring from "marked sent" |
| A mismatch the exporter's code explains (type mapping) | The mapping, with file:line, to engineering | Telling the client before Kylor says so |
| A customer active and inactive in both systems | The pair, if the customers file carries the flag | A guess at the client's ERP behavior |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). The client sees mismatches, named. Engineering gets the code line. The note holds the counts' source
and date.

*Never.*
- Read a stored credential.
- Write to the ERP.
- Say "landed correctly" without the ERP side.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Export state on our side | ERP-side counts from engineering-run read-only diagnostics, stored on a schedule | Blocking | Kylor's decision, then engineering |
| Context | Exporter settings per org | Per-integration mapping facts (order type, freight item, customer match field) | Blocking | Our lane from server code |
| Instructions | — | Templates | Boost | Our lane |
| Orchestration | — | Schedule per integration; one org per read in code, since each integration's counts belong to one org | Blocking | Engineering; our lane (binding) |
| Verification | — | Typed facts with source `erp_count`; a required not-checked part, because with no ERP-side count the answer is NOT CHECKED every time | Blocking | Orchestrator |
| Presentation | — | Alert channel | Blocking | Kylor |
| Observe | — | Run record | Boost | Our lane |
| Evaluate | — | F22's four landed-wrong cases; F33; F32's duplicates | Blocking | Path step 2 (as NOT CHECKED tests until access) |
| Release | — | Per-integration off switch | Blocking | Engineering |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| With no ERP-side counts: NOT CHECKED | "Landed correctly" | — |
| A Hold for Confirmation landing as a Sales Order is named | A cause beyond the mapping the code shows | A Confirmed order landing as a Sales Order is silent |
| F33's case without the flag: NOT CHECKED | A guess | — |

**Open questions for Kylor**
1. ERP read access (open decision). **Recommendation, unchanged:** not directly; engineering runs read-only diagnostics
   on a schedule and stores counts; the agent reads counts only.

### Skill 8 · Propose the fix, then make it on the owner's yes

**At a glance**

| | |
|---|---|
| **Moment** | Any finding from the skills above: who can fix it, and what exactly should they do? Later, the agent makes the fix itself once the owner says yes |
| **Today** | Cards already carry steps (Order Recovery, resend, correct and resend). The ask to an integrator is drafted by hand (private). The act half is specced only (`plan/history/SPEC_A1_RESEND.md`) |
| **Real cases** | F14's integrator; F22's blockers (a permission, customer creation, the payment token field); F29's restorable orders |

**The skill**

*What it's for.* Turn a finding into the ask for whoever owns the fix: the client's admin, their data person or
integrator, SuperCat support, or engineering. Name the cause only from a log line or code. Later, act through the
actions SuperCat staff already use, and verify.

*What great sounds like.* To an integrator: "Your 06:00 customers file has 14 rows whose DefaultPriceCode is 'MAP';
the org's level is 'map'. Those rows don't load. Lower-case the code and resend."

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| The fix is the client's | Their step, in their words for the file and time | Blame ("your integrator's mistake") |
| The fix is SuperCat's | The support note and the ticket; nothing to the client | Promising a date |
| The cause is in the log line or code | The cause, cited | A cause without one |
| Several causes fit | The options code supplies, the chosen one, and why (a bounded choice, traced) | Picking silently |
| Act (later) | A confirm card: the exact change, before and after | Acting without the yes |

*Card and note.* A clean run is a run-record line: no card, no note, no tag (`plan/LOCKED.md` item 2). The ask, one per owner. Later: the confirm card, then "done" only when the data shows it done.

*Never.*
- Act without a named owner's yes.
- Say "fixed" before the data shows it.
- Contact anyone outside SuperCat without Kylor's yes.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Findings from the skills above | A cause catalogue: log-message templates mapped to server lines | Blocking | Our lane |
| Context | — | Who owns each feed (from the health record) | Blocking | Our lane |
| Instructions | Card steps in templates | Skill text, once a model writes the cause and owner: the factory's SKILL.md headings, versioned in GitHub | Blocking (next) | Our lane |
| Orchestration | — | Bounded choices among causes and owners that code supplies | Blocking (next) | Our lane |
| Verification | `cause_requires_fact` | Felix's one retry then drop: not yet, it turns on here, when the model writes the cause and owner. Today a dropped required part fails the card | Blocking (next) | Orchestrator |
| Presentation | Card steps | Felix's answer frame: not yet, it turns on here. Later: a confirm card, a write log, two lists (outstanding and done) | Blocking (later) | Engineering |
| Observe | — | Traces of the model step, with skill version and choices | Blocking (next) | Our lane, then engineering |
| Evaluate | — | Cases per owner; a judge rubric for "is the ask right and doable?", calibrated against Kylor's grades; 3 repeats while iterating, 5 for launch | Blocking (next) | Path step 2 onward |
| Release | — | Kill switch per skill and org; action-limit and false-completion tests reviewed independently (later) | Blocking (later) | Engineering; Kylor |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| The ask names a cause only from a log line or code | "Probably a mapping issue" | "No cause is recorded" |
| An ask goes to the owner the record names | A client asked to fix SuperCat's failure | A client asked to fix their own file |
| Later: a change only after the yes | A change without it | The change is made after the yes and verified |

**Open questions for Kylor**
1. Does the ask to an integrator go through the client's admin or straight to the integrator? **Recommendation:**
   through the admin, drafted by the agent, sent by SuperCat.

### Skill 9 · Follow a change to every surface (first draft)

```markdown
---
name: follow-a-change
description: Use when a client discontinues items, removes or launches a collection, or moves prices, to say whether the change reached every surface.
---
#### When
A load that discontinued, retired, launched or repriced items (from Account for every load and Catch a load that took data away, with intent marked).
#### Inputs
The change set (items, collection); each surface's state: iPad sync, eCat Online, SmartLists, portal, open orders.
#### Steps
1. Take the change set only from a recorded load, with intent.
2. Read each surface's state for those items.
3. Say which surfaces carry the change and which don't, with N of M.
#### Hard rules
A price move is shared with the pricing-truth neighbour: this skill says where it reached, never whether the price is right.
#### Empty / fail
No surface readable: NOT CHECKED. No intended change on record: nothing to follow.
#### Outputs
One line per surface; a note for support.
#### Called by
Account for every load (a change recorded as intended).
#### Do not include
Pricing validation. Writing to any surface.
#### Proof this exists
None yet. Evidence needed (board: change propagation heat 0).
```

| Part | Gap | Priority | Owner |
|---|---|---|---|
| Tools | Per-surface reads (SmartLists, portal, eCat Online visibility) | Blocking | Our lane |
| Context | The intent record (which changes were meant) | Blocking | Our lane |
| Evaluate | A first real case | Blocking | Path step 2 |

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A discontinued item still on a SmartList is named | Saying a price is wrong | A surface that carries the change is silent |

### Skill 10 · Map a client's export into eCat files

**At a glance**

| | |
|---|---|
| **Moment** | A client's export (ERP, spreadsheet) has to become eCat's six files: today at onboarding by SuperCat, later by the client's own data person |
| **Today** | The onboarding agents' mapper (supercat-4.0) maps all six types, client-agnostic, with a mapping file per client and the shared library. Two clients reproduce byte for byte; blind scores run 66% to 89% of cells; the option stack rests on one client and is blocked (`PHASE2_COMPLETE.md`). It runs by hand, read-only |
| **Real cases** | The two byte-identical clients; the blind-scored clients; one client with zero key overlap ("no score, and that is the finding") |

**The skill**

*What it's for.* Produce a mapping (data, not a script) that turns a client's source into eCat files, with the ask list
of what's missing, and hand the files to Check a file before it loads. A human decides what's uploaded.

*What great sounds like.* "Here is the products mapping: 58 of 63 columns derived, 5 carried forward. Two things to ask
the client: whether MSRP CDN and IMAP CDN are one price level, and where product stories live."

*Judgment by situation.*

| Situation | Lead with | Stay clear of |
|---|---|---|
| A dialect choice (money, booleans, weights) | The declared dialect, per client | Inferring a dialect |
| A column with no source | The ask list | Inventing a value |
| One source sheet feeding several file types | The (sheet, target) grid | One classification per sheet |
| Over the escape-hatch budget | A missing library primitive | A bespoke loader |

*Never.*
- Upload.
- Treat a passing mapping test as client-ready.
- Edit the client's text in a validated field.

**Harness inventory**

| Part | Ready today | Gap | Priority | Owner |
|---|---|---|---|---|
| Tools | Mapper, library, acceptance tests (upstream, pinned `65571d8`) | Adopt as a pinned upstream; the mapping checked against the live org (gap 1) | Blocking | Our lane |
| Context | Mapping files with reasons | Curated row lists as data (gap 3); the ask list as an output (gap 8) | Boost | Our lane |
| Instructions | `MAPPING_FORMAT.md` | Skill text for model-suggested mappings: not yet (later) | Boost | Our lane |
| Orchestration | By hand | Pre-upload entry: B6 then A1 (exists upstream); one org per read in code, since the mapping is checked against one live org (gap 1) | Blocking | Our lane |
| Verification | Green and red acceptance under mutation | Typed facts for the verdict | Boost | Orchestrator |
| Presentation | Console output | A review page for onboarding | Boost | Our lane |
| Observe | — | Run record per build | Boost | Our lane |
| Evaluate | Byte-identical and blind scores | Golden cases on the shared runner | Blocking | Path step 2 |
| Release | — | Upstream commit pinned | Blocking | Orchestrator |

**Test lines**

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A mutated mapping goes red | A pass under mutation | The real mapping is byte-identical |
| A score states N of M candidates | A score over an empty intersection | A real overlap is scored |

**Open questions for Kylor**
1. Does the mapper move into this repo or stay upstream and pinned? **Recommendation:** pinned upstream until the
   onboarding phase starts; one source of truth.

### Skill 11 · Run the client's integration (first draft)

```markdown
---
name: run-the-integration
description: Use when the agent runs a client's data pipe end to end: read the ERP, map, check, load, verify.
---
#### When
A client whose integration the agent runs (the north star), after Kylor decides on writes.
#### Inputs
ERP-side reads (counts first, then records, through engineering's typed reads); the client's mapping; the live org.
#### Steps
1. Read the ERP extract through a scoped, typed read.
2. Map it (Map a client's export into eCat files).
3. Check it (Check a file before it loads): the deletion forecast and the live-org check.
4. Show the client a confirm card: what this load would change.
5. On the client's yes, load; then verify (Account for every load; Catch a load that took data away).
#### Hard rules
No load without a dry run and a deletion forecast. No load without the client's yes until the class has a long clean record (autonomy last, class by class). Per-org kill switch.
#### Empty / fail
Any check NOT CHECKED: no load.
#### Outputs
A write log entry per load; the two lists, outstanding and done.
#### Called by
The schedule, per org.
#### Do not include
Writing to the client's ERP. Rep-facing work.
#### Proof this exists
None yet.
```

| Part | Gap | Priority | Owner |
|---|---|---|---|
| Tools | ERP reads through typed, scoped reads | Blocking | Engineering |
| Orchestration | A recipe runner: fixed steps, each traced, with a budget, started by the schedule per org | Blocking | Engineering |
| Verification | Action-limit and false-completion tests, reviewed independently | Blocking | Engineering; independent reviewer |
| Evaluate | Golden cases before any load: a dry run whose deletion forecast stops the load; a NOT CHECKED check that blocks it; a confirmed load verified afterwards (the test line below) | Blocking | Path step 2 onward |
| Presentation | Confirm card; write log; the two lists | Blocking | Engineering |
| Release | Per-skill and per-org kill switch; restore point before each load | Blocking | Engineering |

| Must | Must not | Opposite that must still pass |
|---|---|---|
| A load only after a passing dry run and the client's yes | A load on a NOT CHECKED check | A confirmed load runs and is verified |

---

## 4. Rules every answer follows

> **2026-11-10:** the intent record and the health record named in this section were replaced by one client context
> record (`plan/LOCKED.md` item 25; built and merged `5611595`, `rules/context_record.py`). Where this section and
> `PATH.md` section 3 disagree, PATH wins.

Built once in the harness; every skill inherits them.

| Rule | What the harness needs | Exists today |
|---|---|---|
| **N of M** on every result | A required "What we checked" part, N and M as facts | Partly: card3's required `checked` part; typed only for the customers check |
| **NOT CHECKED, never a pass** | A required not-checked part in every support note and on the run record, never on a client card (`plan/LOCKED.md` item 3; edited 2026-11-06, the re-grounding fix); "All good" removed, not renamed | Yes (main track step 1, `78da933`): every check's `not_checked` block, required in every support note and run-record line; the claim check fails a note without it; the charter lint gates it |
| **Intent judged before calling anything a problem** | The intent record (who, when, source; refused if any is missing), read by every skill | No (fix queue row 4) |
| **One org per read** | Each read bound to one org by the harness; a read without the binding refuses to run | Yes for every read in the repo (`rules/read_guard.py`, `a06be8e`); the MCP hand path by command plus habit |
| **Every number a fact with its date** | Typed facts with `as_of`; a card never quotes a fact newer than its own as-of | Yes for the customers check (`rules/facts.py`, `one_as_of` in `rules/claim_check.py`); nine checks untyped |
| **No cause without a log line or code** | A cause fact the sentence reuses | Yes: `cause_requires_fact`; the banned "cause" group |
| **Client card vs support note** | The note never reaches the card; banned groups per audience | Yes: `common.internal_note()`; groups marked `client` or `internal` |
| **No agent name or Operations promise** | Both in the client banned-claims list | Yes (main track step 1, `78da933`): the client group "agent name and Operations promises" in `rules/banned_claims.json`, with three tests |
| Fleet view: many orgs at once is one internal alert | A cross-org pass after the per-org runs | No (charter step 3) |

---

## 5. Harness backlog across all skills

> **2026-11-10:** the intent record and the health record named in this section were replaced by one client context
> record (`plan/LOCKED.md` item 25; built and merged `5611595`, `rules/context_record.py`). Where this section and
> `PATH.md` section 3 disagree, PATH wins.

Every gap the skills surfaced, ranked by how many skills it blocks. **This is the build order.** The count runs over
the nine today-and-next skills plus the two later ones where their rows are drafted. A skill counts only where its own
harness inventory names the gap; a rule from section 4 says so in its row.

| Gap | Blocks | Boosts | Owner |
|---|---|---|---|
| **Golden cases per situation, each beside its opposite** (the board's five cases as tests) | All 11 | — | Our lane · path step 2 |
| **One org per read, in code** | Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Check a file before it loads, Reconcile eCat with the ERP, Map an export, Run the integration (8) | Is every feed still arriving? | Our lane (binding); engineering (service identity) |
| **Schedule, service identity and job lock** | Account for every load, Catch a load that took data away, Is every feed still arriving?, Did every order reach the ERP?, Catch what a load left broken, Reconcile eCat with the ERP, Run the integration (7) | — | Engineering, through Kylor |
| **Agent name and Operations promises in the client banned list** | Every skill whose release reaches a client, the same seven as the off switch below. A rule (section 4), so it sits in no single skill's row (7) | — | Orchestrator · S |
| **Per-skill off switch, and a release record per skill** | Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Reconcile eCat with the ERP, Propose the fix, Run the integration (7) | — | Engineering; orchestrator |
| **Typed facts and the claim check on every card** | Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Check a file before it loads, Reconcile eCat with the ERP (6) | Is every feed still arriving?, Map an export | Orchestrator; our lane per check |
| **Alert channel, with a reply owner** | Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Reconcile eCat with the ERP (5) | Is every feed still arriving? | Kylor's decision, then a spec |
| **A required not-checked part; "All good" retired; a quantifier rule** | Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken, Reconcile eCat with the ERP (5) | — | Orchestrator |
| **The intent record** | Account for every load, Catch a load that took data away, Check a file before it loads, Follow a change (4) | Did every order reach the ERP?, Catch what a load left broken | Our lane |
| **One line per load in the ledger** (reader-skipped lines, first-seen dates): built, RV1 v0.2 (`f870048`) | Account for every load, Catch a load that took data away, Is every feed still arriving? (3) | — | Orchestrator (ledger); worker |
| **The health record** (rhythm, last good load, counts per load, who runs each feed) | Is every feed still arriving?, Propose the fix (2) | — | Our lane |
| **A pre-upload entry point or importer hold point** | Check a file before it loads (client files), Map an export (client-run) (2) | — | Engineering's decision |
| **ERP-side counts (read access)** | Reconcile eCat with the ERP, Run the integration (2) | — | Kylor, then engineering |
| **Write controls:** confirm card, write log, kill switch, action-limit and false-completion tests reviewed independently, dry run and restore point | Propose the fix (act), Run the integration (2) | — | Engineering; independent reviewer |
| **Model parts:** skill text in SKILL.md form, versions in GitHub, repeats, a judge, traces, bounded choices, model choice | Propose the fix (1) | Map an export | Our lane; engineering for traces |
| **Trace-contract field names in the run record** | — | Account for every load, Catch a load that took data away, Is every feed still arriving?, Did every order reach the ERP?, Catch what a load left broken (5) | Our lane |
| **FTP listing for pictures (B2)** | — | Catch what a load left broken | Engineering |
| **Server limits as facts** (e.g. the 1,000-error limit) | — | Account for every load | Orchestrator · S |

**The read across all skills.**
- **What blocks almost everything is harness, not checks.** Golden cases (11) and one org per read (8) lead;
  then the schedule, the banned names and the off switch (7 each); typed facts follow at 6.
- **Three are Kylor's or engineering's.** The schedule and the off switch wait on engineering; the alert channel waits on
  Kylor.
- **Our lane can build the rest now.** Cases, the org binding, the claim-check parts, the banned names, the intent
  record and the ledger line are all ours, as Felix found with its own top rows.

### The fix queue under this backlog

The fix queue (`plan/history/FIX_QUEUE.md`, the orchestrator's) re-ordered under the backlog. Kylor's call holds: the importer
docs first (done, `2f79aa4`), then every load accounted for. After that, a gap that blocks many skills goes ahead of a
fix that touches one. This doc proposes the order; it doesn't edit the queue.

| New order | Fix queue row | Was | Why it moves |
|---|---|---|---|
| — | Path step 2: the golden cases (the board's five as tests) | not a row | Blocks all 11. PATH puts measure before make-it-good, so it runs before the rows below |
| 1 | Row 2, every load accounted for | 2 | Unchanged (Kylor's call); the ledger line blocks 3 |
| 2 | Row 12, one org per read in code | 12 | Up: blocks 8, and it touches the ledger read row 2 just changed |
| 3 | Rows 6 and 5, claim-check gaps plus "landed correctly: NOT CHECKED", with the agent name and Operations promises added to the client banned list | 6, 5 | Up: blocks 5 to 7; one session over the shared claim check. Row 5's read (F22's error-email recipients) still waits on Kylor's yes |
| 4 | Row 4, the intent record, then the products wipe guard | 4 | Unchanged place; the intent record blocks 4 |
| 5 | Rows 8 and 9, retire two checks; names and ids | 8, 9 | Up: small, and done before typing so no time goes on typing two checks that leave |
| 6 | Row 11, each feed's rhythm (the health record's first read) | 11 | Up: blocks 2, still more than the one-skill rows below it |
| 7 | Row 3, the inventory overwrite false alert | 3 | **Down.** It touches one skill. Until the alert channel exists no card leaves without Kylor's read, so the false alert can't reach a client. Its two reads still need Kylor's yes |
| 8 | Rows 10 and 13, vague fact names; server limits as facts | 10, 13 | They ride with each check's move onto typed facts |
| 9 | Row 7, pictures | 7 | Down: one skill, small |
| waiting | Alert channel; schedule and service identity; skills and memory notes | waiting | Unchanged: Kylor and engineering |

### Kylor's open decisions, and what each unblocks

| Decision | Unblocks | Recommendation (unchanged, not re-asked) |
|---|---|---|
| **ERP read access** | Reconcile eCat with the ERP (blocking); Run the integration (blocking). Through Reconcile it also turns Did every order reach the ERP?'s "landed correctly: NOT CHECKED" line into a check | Engineering runs read-only diagnostics on a schedule and stores counts; the agent reads counts only |
| **The client alert channel** | Built last, after hardening (Kylor, 2026-11-05; `plan/LOCKED.md` item 4): not a blocking gap for any skill today. Every output is a run record or a support note until then; it will serve the client cards of Account for every load, Catch a load that took data away, Did every order reach the ERP?, Catch what a load left broken and Reconcile eCat with the ERP | Built last, after hardening; no channel of any kind until then |
| **Who verifies F22's NetSuite export in production** | Reconcile eCat with the ERP's first case; the "landed correctly" line for F22 in Did every order reach the ERP?; job J9 | The integration engineer, with the "marked sent" line daily |

---

## 6. Roadmap and sequencing by stage

Each skill ships only when its blocking rows are done and its cases pass against the baseline. No dates.

| Stage | Skills | Gate |
|---|---|---|
| **Today** (watch and explain) | Account for every load; Catch a load that took data away; Is every feed still arriving?; Did every order reach the ERP?; Catch what a load left broken in the catalog | Internal: tests pass, every card through Kylor. **Client-facing:** the charter's seven conditions (tests and every "don't send" a test; every number a dated fact; a run of real cards graded "send as it is"; one org per read in code; a schedule and a per-org off switch; the alert channel with a reply owner; no agent name or Operations promise), plus the board's gate (the five-case golden set, the monitor screen spec, the alert channel) |
| **Next** (diagnose and propose) | Check a file before it loads; Reconcile eCat with the ERP; Propose the fix (propose half); Map a client's export (SuperCat-built) | The today gate, plus: the pre-upload entry or hold point (engineering) for client files; ERP-side counts (Kylor's decision) for reconciling; model parts on for proposing: skill text, a judge calibrated against Kylor's grades, 3 repeats while iterating and 5 for launch, traces |
| **Later** (map and load: the north star) | Follow a change to every surface; Propose the fix (act half); Map a client's export (client-run); Run the client's integration | The next gate, plus Felix's write controls, named now so they are designed in: a confirm card showing the exact change; a write log of every write with its confirmation; a kill switch per skill and org; action-limit and false-completion tests reviewed independently. For a client's data, also a dry run with the deletion forecast and a restore point before every load. Autonomy last, class by class, only after a long clean record (`plan/history/NORTH_STAR_v2.md`) |

The constraint to watch, as with Felix: the shared pieces (org binding, typed facts, intent record, ledger line, health
record) built once make every later skill cheap. Building skills ahead of them is what makes the roadmap slip.

---

## 7. Commercial-readiness ledger

> **Historical (written before 2026-11-06).** Today: golden set 282 cases, every read in the repo bound to one org in
> code (`rules/read_guard.py`), the agent's name on the banned list. Current state: `PATH.md` section 3 and
> `plan/SESSION_HANDOFF.md`.

Everything Felix needed to face customers, mapped to this agent. **Built** means in the repo and tested. **Spec'd**
means written but not built. **Not yet** means neither. The step is the `PATH.md` step where it lands.

| Felix needed | This agent | State | Step |
|---|---|---|---|
| Release record pinning every part | `releases/data-ops-v0.yaml`, built by `releases/build_record.py` | Built | 0 (done) |
| Launch checks against one tested version | The charter's seven conditions; the board's gate | Spec'd | 4 |
| Merge is not a release | Accepted for PATH (the orchestrator adds it at merge) | Spec'd | 1 |
| Observe: a trace per answer, release-tagged | `run_record()` per run; field names not aligned to the factory trace contract | Built (partial) | 3 |
| Evaluate: one runner, pinned cases, opposites | Factory runner; 194 cases | Built | 2 (per-skill cases) |
| Judge and repeats for model parts | Not yet: turns on with Propose the fix | Not yet | 6 |
| Per-skill flags and kill switches | None; charter bar 5 names a per-org off switch | Not yet | 4 |
| One fact path in Rails | Python reads (`LIVE_SQL`) are the spec, never a production path (`POSITION.md` section 5) | Spec'd | 4 (hand-over to engineering) |
| Typed, scoped reads | Each check's read is stated for porting; org scope by habit | Spec'd | 3 (binding) and 4 (Rails) |
| Typed facts and a claim checker | `rules/facts.py`, `rules/claim_check.py`, the customers check on them | Built (one check) | 3 |
| Tenant firewall | Banned groups per audience; the support note guard; no other client named. Agent name not yet banned | Built (partial) | 3 |
| Capture policy (no customer data in shared stores) | Pseudonyms in the repo; the name scan; the private folder | Built | 0 |
| Factory topology and lane | Scheduled synthesis report, internal lane first (Kylor, 2026-11-03); the lane isn't yet declared in the factory's tag format; the repo stays personal until after Dec 1 | Spec'd | 4 |
| Alert channel | Kylor's decision, then a one-page spec | Not yet | 4 |
| Confirm card, write log, kill switch, action-limit tests | Named in section 6 | Spec'd | 6 |
| Independent security review of isolation and action limits | None | Not yet | 4 |
| Human-step retirement conditions | `CONTRACT.md` HITL budget | Spec'd | 4 |
| The factory's eight-item authorize pack | None | Not yet | 4 and 5 |
| A design partner and pilot metrics | The strategy's research program | Not yet | 5 |
| Rollback | Older release records kept; no drill | Spec'd | 4 |

---

## 8. Felix: taken, flexed, pushed back

Read from the Felix skills doc and working doc (Nov 4), the execution guide v14, the branch convention, and Felix's
live files on supercat_server `felix/local` at `88b3371dc`. The factory side was read at agent-factory `origin/main`
`9d7d8b73`.

| Piece | Felix | This agent | Verdict |
|---|---|---|---|
| Skills as the unit of work | Six skills, then ten for 45 jobs | Eleven skills for 43 jobs; the 10 built checks regroup under five | Taken |
| The five parts | At a glance; the skill; harness inventory; test lines; open questions | The same five. For today's skills, "the skill" is the judgment and the card wording; there is no model text yet | Taken, flexed |
| Six parts and three controls | R1 to R6 and C1 to C3, per turn | The same rows, plus the rows our purpose needs: schedule and job lock (R4), alert channel (R6), tenant firewall (R4, R6), writes (later) | Taken, flexed |
| Harness backlog = build order | Ranked by skills blocked | The same; the fix queue folds under it (section 5) | Taken |
| Rules every answer follows | Price, hide prices, as-of, customer on screen, settings | Ours, in section 4 | Taken |
| Test lines with the opposite | Must / must not / opposite | The same; the golden set already pairs failures with counterexamples | Taken |
| Release record and launch gates | `felix-core-v1-draft.yaml`; G1 to G7 | `data-ops-v0.yaml`; the charter's seven conditions plus the board's gate | Taken, flexed |
| Test-first loop | See, measure, make good, decide, learn | `PATH.md` steps 1 to 5 | Taken |
| Division of labor | Skills and Rails behavior in one lane; evaluators and release plumbing in the other | Our lane: contracts, rules, tests, Python reads as the spec. Engineering: Rails typed reads, schedule, service identity. No evaluator lane until a model part ships | Taken, flexed |
| Ticket branch, integration branch; merge is not release | `felix/SFS-n` into `felix/local`; staging later | `do/<item>` into `main` after a stamp. Merge is not a release (accepted for PATH). An integration branch is adopted at the Rails port | Taken, flexed |
| Model parts (skill text, prompt versions, repeats, judges, traces) | All on | Not yet, not skip. Next: they turn on for Propose the fix (and for model-suggested mappings later), with skill text in GitHub, repeats, a judge for the ask's quality, and traces | Flexed |
| Bounded choices (`choice_in_options`) | The model picks among options code supplies; traced and scored | Not yet: turns on at Propose the fix, when the model chooses the cause and owner from options code supplies | Flexed |
| One retry, then drop (`SlotPolicy`) | One regeneration, then the slot drops | Not yet: turns on at Propose the fix, when the model writes the cause and owner. Today a dropped required part fails the card | Not yet |
| Answer frame | Code renders facts; the model fills slots | Not yet: turns on at Propose the fix, when the model writes the cause and owner. Today the templates are already the frame | Not yet |
| Conversation turn | A rep asks; `tenant_conversation` | A scheduled run per org (scheduled synthesis report). R2 = run inputs (window, last load, intent record, briefing). R4 = schedule, frozen one-org scope, job lock | Flexed |
| Reader and firewall | The rep, scoped to their territory | The client's admin, with a stricter firewall: the support note never reaches the card; no other client named; a fleet failure is one internal alert | Flexed |
| Alert channel | None: the rep asks | We push, so we need a channel, a reply owner, dedupe and a per-org off switch. It is the board's gate | Ours alone |
| Writes | Confirm card, write log, kill switch, action-limit tests | The same four, named now. Writing a client's data also needs a dry run with the deletion forecast, a restore point and independent sign-off | Taken, extended |
| `Fact`, `Registry`, the claim checker | Rails, `felix/local` | Mirrored in Python now as the spec (`facts.py`, `claim_check.py`); Felix's reused after the Rails port. Never a second production fact path | Mirror now, reuse later |
| Factory runner | `run_golden_set.py` | Reused now | Reused |
| `never_say.yml`, `claim_rules.md` | Two regexes; the rep claim rules | `banned_claims.json` is ours; the content stays ours | Mirrored |
| Skill file shape | `felix.yml` / `prep.yml`; `SKILL.md` in the factory | `check.yml` in `prep.yml`'s shape holds the contract. Where model text ships, follow the factory's `SKILL.md` headings (When, Inputs, Steps, Hard rules, Empty / fail, Outputs, Called by, Do not include, Proof this exists) and keep the contract in `check.yml` | Taken |
| Langfuse prompt serving | Rails fetches pinned versions | Nothing to serve; GitHub only until a model part ships (ADR 006 leaves scheduled agents their own rules) | Pushed back (for now) |
| Five repeats | Every launch case, every repeat | They add nothing on deterministic rules: one run plus a determinism check. Repeats turn on with model parts | Pushed back (for now) |
| G1 to G7 as written | Rep-cohort launch questions | Replaced by the charter bar, keeping their shape (some checks can't be waived, some can be scoped) | Pushed back |
| Sales content | Buyer types, selling craft, starters, product cards | Never a requirement here | Skipped |

**Where the factory's skill standard and Felix's skills doc differ.**

| | Factory skill standard | Felix's skills doc |
|---|---|---|
| Frontmatter | `name` and a trigger-bearing `description` | `skill`, `job`, `reads`, `writes` |
| Headings | When; Inputs; Steps; Hard rules; Empty / fail; Outputs; Called by; Do not include; Proof this exists | What it's for; what great sounds like; decide first; slots; judgment by situation; read the facts correctly; never; examples |
| To ship | A trip-family fixture on the shared runner and a live `consumers.yml` entry | Five repeats against the baseline |

Felix's own working doc notes that its frontmatter isn't in `SKILL.md` form. For our model text: use the factory
headings and map Felix's content into them:
- Steps ← decide first, plus judgment by situation;
- Hard rules ← never, plus read the facts correctly;
- Outputs ← slots;
- Proof ← golden cases.

The two first drafts above (Follow a change; Run the integration) are in that form.

**Proposed edits to `plan/FELIX_PARTS_MAP.md`** (accepted by Kylor at Stop 1; the orchestrator makes them at merge):
1. Skip list: move "the model loop and tool rounds", "prompts, prompt serving and pinning", "repeat runs and judge
   rubrics" and "Langfuse traces and dataset runs" to a new **Not yet** list, each tagged with the stage it turns on
   at.
2. Move "note, PDF and cart writes" to **Not yet: writes**, replaced by our writes (restore, resend, rerun, load), with
   Felix's four write controls as their harness rows.
3. Keep skipped: buyer types, job briefs, starter buttons, selling craft, experiment cards, chat streaming, product
   cards, Felix's milestones and scorecard.
4. Add as Not yet: bounded choices among options code supplies, one retry then drop, the answer frame, and model choice
   (which model writes the cause and owner), all turning on at Propose the fix.
5. Add: merge is not release; an integration branch at the Rails port.
