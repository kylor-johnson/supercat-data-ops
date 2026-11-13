# Ticket census, May 15 to Nov 11, 2026: what share of tickets are data questions, and what could answer them

Task: `plan/tasks/TICKET_CENSUS.md` (LOCKED 46(b), counted under LOCKED 47(d)). Counts only: no client, person or
ticket text here. The sorted list with names and quotes, the desk test and every query result are private
(`~/scratch/dataops/private/reports/ticket_census/`); every number below re-derives from there with `bin/count.py`.
Read-only BigQuery `helpscout.conversations` (synced 2026-11-11 23:21 UTC); no Postgres; no ticket touched.

## The answer

Of **681 client questions**, the share that are data questions, three ways (LOCKED 47(d)):

| Counted as data | Tickets | Share |
|---|---|---|
| Band 1: pipe, catalog, orders and settings (incl. how-to about their own data) | 355 | **52.1%** |
| Bands 1 + 2: plus account records (logins, users, notification emails) | 417 | **61.2%** |
| Bands 1 + 2 + 3: plus requests to change data or settings | 456 | **67.0%** |

Counted by issue instead of by ticket (one row per thread chain or platform event; 551 issues): 51.4%, 61.5%, 67.9%.

Of the **355 band-1 tickets**, what could answer them:

| Answer from | Tickets | Share of band 1 |
|---|---|---|
| (a) a read the agent has today (a table one of `rules/*.py` reads) | 132 | 37.2% |
| (b) a read we could add (a named table at supercat_server `d7ba05930`) | 127 | 35.8% |
| From the file spec or server code alone, no client read (how-to about their data) | 49 | 13.8% |
| (c) only from the client's ERP or files we don't have | 47 | 13.2% |

Across bands 1 to 3 (456): (a) 28.9%, (b) 50.0%, spec only 10.7%, (c) 10.3%.

Labels: of the 456 data tickets, 358 have a Verified source and 98 Inferred. **Verified here means the named table
exists at `d7ba05930`, or a rule file reads it; it does not mean today's output answers the ticket.** (a) is generous
in the same way: the table is read, but no check turns that read into an answer for most of these questions (see the
desk test). Spec-only and (c) are all Inferred.

Who fixes it (data tickets): the client 220, SuperCat support 149, engineering 87.

## Support and onboarding, counted apart

Onboarding = the onboarding inbox, or a client named on any Onboarding Reality page Jul 17 to Nov 11 (8 clients;
Inferred: the pages start Jul 17, and naming covers early-life clients too).

| | Questions | Band 1 | Bands 1+2 | Bands 1+2+3 | Band 1 from (a) / (b) / spec / (c) |
|---|---|---|---|---|---|
| Support | 547 | 50.1% | 60.9% | 66.7% | 44.5% / 38.7% / 13.5% / 3.3% |
| Onboarding | 134 | 60.4% | 62.7% | 67.9% | 12.3% / 25.9% / 14.8% / 46.9% |

Onboarding data questions mostly need the client's own files (the data-readiness bet, Skills 6 and 10).

## What was counted, and what was set aside

905 conversations in the window (created May 15 to Nov 11; 2 mailboxes). Set aside before the count, 224:

| Set aside | Count | How |
|---|---|---|
| Staff-sent notices with no customer reply (duplicate-order cleanup, update-your-app) | 82 | rule: created by staff, no customer thread |
| Automated daily inventory feed emails, one client | 59 | rule: subject "Inventory Feed" / "automated email" |
| Acknowledgements of a staff notice with no question ("done", "thanks") | 33 | read |
| SuperCat staff writing with no client reply, or to themselves | 29 | read: staff-started thread with one message and no staff reply (27), plus 2 by the orchestrator's ruling |
| Empty voicemails | 7 | read |
| Spam and solicitations | 5 | 2 by status, 3 on read |
| Client helpdesk auto-replies | 4 | read |
| Automated forms (questionnaire done, file uploaded, report ready) | 3 | read |
| Newsletters | 2 | read |

**The 59 feed emails are import signals, not questions.** All 59 come from one client (an F-code client whose
inventory SuperCat pulls), Jun 30 to Oct 22, 52 in the onboarding inbox, none after Oct 22 and a 27-day gap
Sep 22 to Oct 19. Whether the run record shows a load for each day: **NOT CHECKED**. That client is not among the six
saved reads, and this task reads no Postgres. The read it needs: `import_events` Inventory for that org Jun 30 to
Oct 22, and `inbound_emails` for the same days (one org; Kylor's yes).

## Top ten question types

Built from the tickets (types and Stop 1 trial, orchestrator-checked). Count = tickets; issues in brackets.

| # | Type | Tickets [issues] | Band | Answer from | Job in `plan/SKILLS.md` | Read it needs |
|---|---|---|---|---|---|---|
| 1 | Account record: login, user, notification email | 71 [63] (62 in band 2; 9 browser or device, band 0) | 2 | (b) | **new job** | `users`, `org_users`, `email_suppressions`, `login_events` |
| 2 | How-to about their own data (files, prices, fields, imports) | 62 [55] | 1 | spec 49, (b) 10, (a) 2, (c) 1 | **new job** | none for most: `IMPORT_BEHAVIOR.md`, the file spec; `products`, `price_levels` for the rest |
| 3 | Onboarding coordination (meetings, recaps) | 62 [50] | 0 | — | not this agent | — |
| 4 | A setting: user group, price level on a group, SmartList, options, eOL site | 48 [46] | 1 | (b) 42, (a) 6 | **new job** (J40 today: "not this agent") | `user_types`, `price_levels_user_types`, `mobile_sites`, `smart_stacks`, `org_setting_values` |
| 5 | How-to about using the app | 46 [46] | 0 | — | not this agent | — |
| 6 | Request to change data or settings | 39 [36] | 3 | (b) then a write | J44 (Skill 8) | `users`, `org_users`, `user_types` |
| 7 | Onboarding data build | 37 [35] | 1 | (c) | J45, J14 (Skills 10, 6) | the client's files |
| 8 | Duplicate orders (one platform event, Aug 4 to 14) | 36 [2] | 1 | (a) | J8, J28 (Skill 4; fleet view) | `orders` |
| 9 | App version or device | 31 [10] | 0 | — | not this agent | — |
| 10 | Import or file problem | 30 [23] | 1 | (a) | J20, J21, J22 (Skill 1) | `import_events` |

Next: Sales Portal data 26 [23] (b) **new job** (`portal_invoices`, `portal_orders`, `customers`, territories);
app bug 25; order didn't arrive in eCat 21 [16] (a) J6 (`orders`, `shared_order_drafts`, `audit_log_entries`);
feed or integration arriving 20 (16 data) J1 to J3; find an order, quote or list on the server 15 (b) **new job**;
pictures 14 (a) J31; product or field wrong 14 (b) J32; customer missing or wrong 12 (b) J22; price 11 (b) J27/J33;
ERP rejected or landed wrong 9 (a) J4/J7.

## Desk test of the second way in (15 data tickets, server code and saved reads only)

Written privately in `COMMUNICATION.md`'s three parts. **3 of 15** answered whole (an empty products file, a
Business Central busy-retry on two orders, "prices come from your products file"); **7** have the why from server
code but need one live read for names and numbers; **4** need a read and the cause isn't provable from our side (two
orders that never left an iPad, option pictures on the iPad, a platform portal fatal); **1** is a change request (a
write). 12 reads are listed for Kylor's yes; none ran. Tables they need: `import_events` (5), `orders` and
`shared_order_drafts` (2), `products` (1), `org_setting_values`/`portal_orders` (1), `price_levels_user_types` (1),
`customers` (1), `email_suppressions` (1), `user_types` (1).

## Limits

- One reader sorted every ticket from excerpts (first customer message and longest staff reply, each cut at 900
  characters). Types were checked by the orchestrator on the 50-ticket trial only; a second reader on a sample would
  test them.
- Answer source and fixer are the reader's call, labelled Verified only by table name. 15 tickets moved from a data
  band to "not data" because no read would answer them (browser, client FTP or certificate, an iPad offline); logged
  in the private change log.
- "Onboarding" is a heuristic (inbox plus a name on a CEO page), Inferred.
- Kylor's 90% may count differently: the window, the onboarding inbox, and how-to about the app all move the share.
  This census counts how-to about using the app (46) and app versions (31) as not data, under LOCKED 47(d).

## Proposed job-matrix changes (for the orchestrator; `plan/SKILLS.md` not edited)

1. **Add five jobs** the tickets show and the matrix lacks:
   - J46 answer a how-to about the client's own data from the file spec and server code (62 tickets, mostly no
     client read);
   - J47 explain why a setting makes reps or customers see what they see: user group, price level on a group,
     SmartList, eOL site (48). This narrows J40's "not this agent" to "order email recipients only";
   - J48 explain a Sales Portal number: delta vs full replace, territory vs invoice rep, LY vs LYTD (26);
   - J49 answer an account-record question: login, linked catalogs, suppressed notification email (band 2, 62);
   - J50 find an order, quote or list on the server, or say it never arrived (15).
2. **Re-score with counts:** J6 (order never stored) 21 tickets, 16 issues, the most common order type, and the
   Nov 10 sweep's top gap: add "never left the iPad" (a gap in a rep's order numbers) to it; J44 (change requests) 39;
   J31 pictures 14; J20 to J22 imports 30; J8 and J28 one Aug platform event (36 tickets, 61 conversations with notices);
   J4/J7 ERP side 9; J1 to J3 feeds 16.
3. **The charter's second way in is the larger share.** About half of client questions are band-1 data questions;
   reads the agent has touch about a third of those, and adding settings, portal and account reads covers most of the
   rest. The census supports growing 1.0 from "watch every import" toward "answer a data question" (LOCKED 46(b)'s
   question). Kylor decides.

## The orchestrator's two counting calls (2026-11-13, LOCKED 50; the count is finished: 905 of 905)

1. **The 59 automated inventory feed emails stay out of the question count.** They are import signals, not
   questions: they belong on that client's per-client import account (LOCKED 49) as the inbound side, where a feed
   email with no matching load is a line. Their 27-day gap (Sep 22 to Oct 19) stays NOT CHECKED until that client is
   on the account list and Kylor says yes to its read.
2. **The share that ranks 1.0 work is band 1, counted by issue: 51.4%.** One platform event counted 36 times (the
   August duplicate orders) must not rank a check. Bands 2 and 3 stay reported but rank nothing in 1.0: account
   records are not imports, and change requests are 2.0 (writes). The census does not change the charter: under
   Kylor's north star (2026-11-13) 1.0 stays "account for every import, both ways"; the second way in (answer a
   ticket) reads the same account.

**What the census ranks next** (import-account rows only, by issue): orders that never reached eCat (16 issues; the
top order complaint, and the main track's step 6); import or file problems (23); Sales Portal loads (23; a read we
don't have yet); feeds arriving (16); pictures (14); a product or field wrong after a load (14); customers missing
(12); prices (11); the ERP turning an order away (9).
