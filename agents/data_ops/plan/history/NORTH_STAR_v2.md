# North star, widened (Kylor, 2026-11-03)

Kylor's words: the agent will "change how our clients can get us data, how we can connect to their ERP,
how we can flag and fix errors." The first version of this agent read those narrowly (files that fail,
orders that fail, a fixer). This file widens each job to its real range, maps what the platform can
already do, and says in what order to work. Sources: supercat_server `origin/master` (`config/initializers/
org_settings.rb`, `app/services/{importer,netsuite,quickbooks,order_exporting} and the four custom connectors`, `docs/*INTEGRATION*`,
`docs/IMPORT_PIPELINE_INFRASTRUCTURE.md`, `tools/`), Jira (SERV-2518 and the ERP ticket history), Fathom
(eleven ERP meetings May to Oct 2026), the agent research run of 2026-10-30 and the strategy page. Verified
unless marked Inferred. No client names; the Fathom notes are summarised by ERP, not by account.

## Job 1: get us data. The whole range, not one slice

| How data reaches SuperCat today | Who | What the platform does | What can go wrong (what the agent watches) | State in this agent |
|---|---|---|---|---|
| **Raw files at onboarding**: Excel, Google Sheets, PDFs, a website | New clients | Nothing automatic. SuperCat (Kylor) maps and builds the import files by hand, with the supercat-4.0 ingestion pipeline (profiler, mapping, acceptance) | Wrong mapping, lost columns, a file that would shrink or blank what is live, no hold point before load | Phase 2 (onboarding). The pipeline exists in supercat-4.0; DO-14 (a file that shrinks the catalog) is paired on its checks |
| **Admin Console upload** and **FTP drop** (products, customers, inventory, stories, options, images; portal order and invoice history) | Most clients, from day one for ten years | FTP → S3 dropbox → import workers; the file-count stability gate; `import_events` per file with `:fatal`, `:error`, `:warning` lines; `.bak` and `.failed` copies | Rejected whole, loaded with refused rows, replaced with less, images named but not there, prices that did not land, a feed that stopped | A2, RV1 built; DO-14 paired; pictures (BC-DO-05) next; DO-13 parked; "the feed stopped" not started |
| **Inbound email** (inventory report attached to an email) | A few clients | SendGrid parse webhook → inventory processor → dropbox → import | A mail that did not parse, a report that never came | Not started |
| **API file push** (`POST /api/v1/files`) | Integrators | Same S3 path as FTP | Same as FTP | Covered by A2/RV1 once the file lands |
| **API pull from the client's system** (the X1 vendor API; X3; QuickBooks items, customers, invoices; Business Central customers, invoices, inventory; NetSuite SuiteQL or SOAP for sales orders, invoices, credit memos) | One or two clients per connector | Server-side cron on an import host (`CronTask.run_*`), transform to the standard CSVs, then the same import pipeline. Dead Man's Snitch on some | Credentials expire, a permission is missing, the vendor changes an API, the cron host dies, a transform drops rows | **Not started. Proposed BC-DO-09, connector health** (below) |
| **Things we push to them that fail** | Every org with an exporter | Order export per `export_type`: StdJSON, StdJSONv2 (push), Pull (CSV the client fetches), custom (X1 to X6, QuickBooks, NetSuite; the X key is private) | Push refused, push never resent, order held on purpose, order never stored, reps on a build that loses orders | A1 built; BC-DO-06, BC-DO-07 and L4 run live (admin cards v2) |

The agent's job across the row set is one promise: **say what landed, what did not, what changed, and
the one thing to do, before reps or buyers are hurt by it**. The same reads (`import_events`, `orders`,
`audit_log_entries`, `login_events`, `product_images`) cover a ten-year FTP client and a day-one upload;
only the briefing (R2) differs.

## Job 2: connect to their ERP. What exists, what "doing it for them" means

### What the platform can do per ERP today

| ERP or system | Direction | How | Clients on it | State and recent work |
|---|---|---|---|---|
| **NetSuite** | Portal data in (sales orders, invoices, credit memos, RAs) | SuiteQL (REST, OAuth 2.0 M2M) or SOAP (legacy, token auth), per org `netsuite_configuration`; daily cron → CSVs → import | One production tenant on SOAP, migrating to REST (SERV-2220, To Do) | `docs/NETSUITE_INTEGRATION_GUIDE.md`: "builders evolved with the first tenant; new tenants may need mapping work" |
| **NetSuite** | Orders out (sales orders) | `Netsuite::OrderExporter`, OAuth client-credentials with a certificate SuperCat generates and the client uploads (`CredentialOnboarding`), per-org integration settings (surcharge item, location id), customer find-or-create, item match field | One org, live since late October 2026 | PRs #2663, #2672, #2679, #2680; SERV-2518 (location required). Known blockers met on the way: a missing role permission, customer creation permission, the Stripe token field, order discounts not mapped |
| **Business Central** (Dynamics 365) | Customers, invoices, inventory in; orders out | BC API v2 with OAuth, custom `portalCustomers` and `portalInvoices` API pages published in the client's BC, per-org `catalog_api_configuration`, nightly cron | One org | the BC integration guide in the server docs; a BC extension is being extracted (a July plan in `docs/superpowers/plans/`); tools for connection test, diagnostics, customer and inventory export |
| **QuickBooks Online** | Items, customers, invoices in; orders out as Estimates; inventory file out | One Intuit app, per-org OAuth connect in Admin, integration settings (category allowlist, customer number field, rep field, default price code, FTP destination), run-now actions | One org | Sep to Oct 2026 (PRs #2634, #2649, #2651); `docs/QUICKBOOKS_INTEGRATION.md` |
| **X1** (a vendor API) | Catalog, options, pricing, inventory in; orders out | API key, cron, transforms | One org | the X1 integration guide; settings registry disabled at boot (registered by hand) |
| **X3** | Catalog and inventory in; orders out | API pull on a weekly full and hourly refresh cron | One org | `docs/IMPORT_PIPELINE_INFRASTRUCTURE.md` |
| **X2, X5, X6** | Orders out | Custom push exporters | One org each | Old; stable |
| **Shuttle** (iPaaS) | Orders out | Integration | A few | SERV-2164 "multiple Shuttle integrations" in QA since 2025 |
| **StdJSON / StdJSONv2** | Orders out | A documented JSON push to a client endpoint | The push orgs | The generic path; A1 watches it |
| **Pull** | Orders out | The client fetches a CSV | Many | The quiet path; nothing watches whether the client fetched |
| **Anything else** (Sage, Great Plains, Acumatica, SAP, custom) | | FTP files both ways, or middleware the client pays for | Most clients | The default; "older server-hosted systems need middleware but are possible" (sales call, Sep 2026) |

### What the business is selling (from the calls, May to Oct 2026)

- **Certified Pipeline**: SuperCat builds the connection once, the client owns it afterwards. Quoted at
  $2,500 for one client in October.
- **Managed Pipeline**: SuperCat owns and maintains the connection. Quoted at $3,600 a year in October;
  $5,000 setup plus $4,000 a year in May. The client deferred it.
- **The stated direction (Tech and Product Roundup, 30 Oct)**: use the NetSuite and Business Central
  builds to publish **installable apps** (a NetSuite SuiteApp, a Business Central extension) so a client
  can connect without a developer, and validation and reach accelerate.
- **What every call said is hard**: each instance is different even inside one ERP. Custom fields,
  subsidiaries and locations, permissions and roles, payment-token fields, price groups, made-to-order
  items, square-foot ordering, consultant customisations, and the ERP migration itself (two prospects are
  mid-migration to NetSuite; one will not switch until it is stable). The guide says the same about the
  SuiteQL builders.

### Where this agent fits in job 2 (and why it is the unlock, not a side show)

"Doing all of the work for them" has three parts: build the connection, run it, and watch it. The first is
engineering (the SuiteApp, the BC extension, the exporters). The third is this agent, and it is the part
that makes the second sellable: **a Managed Pipeline is a promise that someone is watching**. Today
nobody is: order exports fail silently until a client emails (A1's whole reason), import crons have a
Dead Man's Snitch at best, credentials expire, and a held order lives only in Rollbar.

So job 2 for this agent is not "write connectors". It is, in order:

1. **Watch every pipeline the same way, whatever the connector** (built or next): orders out (A1, L4,
   BC-DO-06, BC-DO-07), files in (A2, RV1, DO-14, pictures), and **connector health** (proposed
   BC-DO-09: the last successful run per connector, credentials that will expire, a cron that did not
   fire, a run that produced zero rows). The reads exist: `import_events`, `orders`, the per-org
   `catalog_api_configuration` and `netsuite_configuration` status, the org settings registry, snitch ids.
2. **Make onboarding a connection measurable** (phase 2): the same checks run during a Certified Pipeline
   build, so "connected" means "the agent saw orders land and files load", not "the test passed once".
   The NetSuite `CredentialOnboarding.status` and QuickBooks connection status are already shaped for this.
3. **Assist the mapping, never own it** (later): the supercat-4.0 mapping pipeline plus the integration
   guides' field lists give the agent a way to say "this ERP's export is missing the rep number the
   builder needs" before a build starts. Read-only, a draft for Kylor or Brent.

What it is not: a connector generator, a SuiteApp, or anything that writes to a client's ERP. The
strategy page's rule holds: read first, write later.

## Job 3: flag and fix

Agreed as is. Flag is built (every check is a sentence with N of M and one next step). Fix is specified
(`plan/history/SPEC_A1_RESEND.md`: propose, the data owner approves, the agent acts through an existing server action,
verifies) and parked until Kylor decides on writes. The first fixes are the ones a person does today by
clicking in the Admin: restore from Order Recovery, resend an export, re-run an import action from the
org settings registry (`run_quickbooks_*_import`, `run_<vendor>_import`). Those registry actions are the
natural write surface: they already exist, are per org, are logged, and refuse sandboxes.

### Where flag-and-fix ends up (Kylor, 2026-11-03)

The end state is an agent that runs itself, but only after it is tested and hardened to the limit. In order:

1. **Spot it before the client knows.** The checks run on their own and find the issue first (today: by hand,
   per org; the bi-weekly run).
2. **Send the client a note** (an email or a HelpScout thread) that says what we found, what we propose to do on
   their behalf, and asks them to confirm. Anything that touches orders, and for now anything at all, needs that
   confirmation before a write.
3. **Make the fix on their reply**, through the actions SuperCat staff already use (Order Recovery restore, export
   resend, the org settings registry actions), then **verify** it landed and tell them.
4. **Two lists the client can see** wherever this lives for them (the agent, the Admin Console): *outstanding*
   (waiting for your confirmation, or something you can do yourself, with the steps) and *done* (everything fixed
   or changed, when, by whom, on whose confirmation): the audit trail.
5. **Autonomy last**: fixes without asking, class by class, only for classes with a long clean record.

What exists toward it: the admin card (step 2's content and step 4's "you can do it yourself"), the run records
(the start of step 4's trail), `plan/history/SPEC_A1_RESEND.md` (step 3 for one class). Not started, by Kylor's order: writes,
client notes, the client-facing lists. F29 is the model case: four orders, restorable in two minutes,
found before the client asked.

## One job at a time? Yes, and that is what happened

The three jobs share one harness (reads, briefing, templates, guard, run records, report), so the agent
is one. The work is sequential by job, and so far it has been: October was files (A2, RV1, DO-14,
pictures scoped), then order truth took over because its severity is highest and its evidence was
ready. Running "all three at once" would mean three half-built checks with no fixtures; the standing
rule (a golden pair from a real read before any sentence is shown) prevents it. Order for the rest:

1. **Finish job 2's watch** (this stage): L4 and the reviewed-period input (both built 2026-11-03); card v2 (built); connector health (BC-DO-09)
   as the next contract, with cases from the API-pull connectors and the push exporters.
2. **Job 1 across the range**: pictures (BC-DO-05); "the feed stopped" (a file type that used to arrive
   weekly and has not); inbound email; then phase 2 onboarding on the ingestion pipeline.
3. **Job 3**: the fix loop, once writes are decided, starting with the registry actions and Order
   Recovery restores.

The bi-weekly report (`plan/history/BIWEEKLY_RUN.md`) is how Kylor sees each step land before anyone else does.

## Proposed BC-DO-09: a connected pipeline stopped working (cases before code)

**Situation.** An org has an ERP or vendor connection (API pull in, push out, or both). Something in it
stopped: the nightly run did not happen, it ran and produced nothing, the credentials expired, the
connection test fails, or the export has refused every order since a date. The admin (and SuperCat,
for a managed pipeline) should learn it the same day, before reps sell from stale data or buyers ask
where orders went.

**Permitted reads.** Per org: `export_type`; the connector's configuration status (`Netsuite::
CredentialOnboarding.status`, QuickBooks token expiry, `catalog_api_configuration` presence) without
ever reading a secret; the last `import_events` row per file type the connector produces; the last
exported order and the last failed export; the snitch id if set. One org per run.

**Desired judgment.** "Your [connector] last loaded [file type] on [date]; it usually loads every
[cadence]; nothing since (evaluated N runs over M days)." "Your orders have not reached [ERP] since
[date]: N refused, the last accepted on [date]." One next step: reconnect, check the permission the
error names, or ask SuperCat to re-run.

**Forbidden.** A secret or token in any output; a cause the data does not show; "down" without a
last-success date; a pass when no run was expected.

**Cases to build:** one per connector family from real reads (NetSuite out, BC in and out, QuickBooks in
and out, X1, X3, StdJSON push, Pull); a counterexample where the cadence is weekly and the
gap is three days; NOT CHECKED where the org has no connector.
