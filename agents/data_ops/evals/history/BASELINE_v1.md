# Baseline: did anything SuperCat already has warn anyone before the customer noticed?

Run 2026-10-26. Read-only. Code basis: supercat_server master 69181e6 (matches GitHub). agent-factory origin/main 762c84c.
The agent must beat the last line.

Surface definitions:
- **notified**: something was actively sent.
- **visible only**: shown on a screen nobody is told to check.
- **nothing**: no surface shows it as a problem.

Two senders exist, and both go to `organizations.properties->'error_email_recipients'`:
- **Order export error email.** `OrderExporting.notify_errors` (app/services/order_exporting.rb:50) fires only when `orders.num_failures >= 3` and the ERP returned errors. The exception path (lines 57-64) never emails.
- **Import error email.** `Importer.notify_errors` (app/models/importer.rb:280-286, called from importer/org_importer.rb:1800) fires on any ImportEvent with non-information messages.

## Results (failure fixtures)

| Case | Surface | Proving column / table | Incident → first matching ticket | Queries used |
|---|---|---|---|---|
| DO-01 | visible only | `orders.num_failures` = 1 on all 12, which is below the 3 the export error email needs. `orders.export_errors` shows on the Admin order page (orders/show.html.erb:38-65). F1 has 1 error recipient, but the email never triggers. | no ticket | P1 (failed, json/jsonb type error, no data), P2, B1 |
| DO-02 | notified | `orders.num_failures` = 4, 4, 3 on 3 of 4 orders (≥ 3), and the errors are ERP responses, so `notify_errors` ran. `organizations.properties->'error_email_recipients'` = 5 for F3. The 4th order (num_failures 1) sent nothing. | unclear | P3, B2 |
| DO-04 | visible only | `shared_order_drafts` (submitted on device, order number, no matching `orders` row) is listed on the Admin draft-recovery page (`SharedOrderDraftRecoveriesController#index`, scope `stuck_since`, from 2026-01-01). No mailer. | no ticket | P4, B3 |
| DO-06 | notified | `import_events.data` holds fatal entries, so `ImportEvent#import_errors` is present. `organizations.properties->'error_email_recipients'` = 4 for F5. The import error email went out for each of the 6 rejected files and the 2 files with row errors. | no ticket (22 days elapsed) | P5, B4 |
| DO-10 | nothing | `organizations.order_email_recipient` and `user_types.order_email_recipient` are blank. `OrderBuilder` skips the email silently when the recipient is blank (order_builder.rb:166-168). No log row, no mailer, no Admin warning. | not searched: fixture has no incident date | none (fixture plus code) |
| DO-11 | nothing | `orders.uuid` is the same as the base order's. The replay shows as an ordinary order; no screen or mailer compares uuids. | no ticket | B5 (org lookup shared with P4) |
| DO-12 | nothing | `customers.default_price_code` resolves to no `price_levels.code`. The importer check (customer_importer.rb:100-103) never ran on these rows. Nothing reports unresolved codes. | no ticket | P6, B6 |
| DO-13 | nothing | `products.prices_json` has no entry for visible level '98' while 8 customers default to it. No screen or mailer compares levels with prices. | not searched: fixture has no incident date | none (fixture plus code) |

DO-12 has a failure fixture but no counter. It is scored because both questions are about the failure fixture only. Without it, the line below reads 2 of 7.

### Queries (org ids replaced by F-codes; name-match regexes replaced by `<Fn tokens>`)

Postgres, `mcp__supercat-postgres-vpn__execute_sql`. Addresses never selected.
- P1: `SELECT id, shortname, name, jsonb_array_length(COALESCE(properties->'error_email_recipients','[]'::jsonb)) FROM organizations WHERE id = <F1>`. Errored: properties is json, not jsonb.
- P2, P3, P5: `SELECT id, shortname, name, json_array_length(COALESCE(properties->'error_email_recipients','[]'::json)) AS n_error_recipients FROM organizations WHERE id = <F1 | F3 | F5>`
- P4, P6: `SELECT id, shortname, name FROM organizations WHERE id = <F7 | F11>`

BigQuery, `mcp__bigquery-admin__query`, SELECT only:
```sql
SELECT c.number, c.mailbox_id, c.created_at, c.subject, SUBSTR(c.preview,1,200) AS preview, cu.organization
FROM `supercat-data-pipeline.WELD_RAW.helpscout__conversation` c
LEFT JOIN `supercat-data-pipeline.WELD_RAW.helpscout__customer` cu ON cu.id = c.primary_customer_id
WHERE c.created_at BETWEEN <incident> AND <incident + 30 d>
  AND REGEXP_CONTAINS(CONCAT(IFNULL(c.subject,''),' ',IFNULL(c.preview,''),' ',IFNULL(cu.organization,'')), r'(?i)<Fn tokens>')
ORDER BY c.created_at
```
- B1: F1, from 2026-06-24 14:42
- B2: F3, from 2026-09-16 18:57
- B3: F7, from 2026-08-06 15:55, plus a second window from 2026-10-22 20:07 to now
- B4: F5, from 2026-10-04 11:31
- B5: F7, from 2026-08-21 21:40
- B6: F11, from 2026-07-20 18:13

Totals: 12 queries (6 Postgres, 6 BigQuery). No timeouts. DO-01 used 3 because P1 errored, which is over the 2-per-case rule. That rule was broken once.

### Caveats

- `error_email_recipients` is read as it stands today. No history was read, so "notified" assumes the recipients were set at the incident. The recipients are the client's own addresses, so the warning reached the client, not necessarily SuperCat.
- DO-02: attempt times are not stored, so when the third failure happened, and with it the email, is unknown. One ticket in the window is order-related but cannot be matched to this problem from its subject and preview, so it is marked unclear. If that ticket is about this problem and came before the third failure, DO-02 drops out and the line reads 1 of 8.
- The ticket match uses names only. HelpScout customer rows carry no email, and the `org_domains` table covers 6 orgs, none of them these. A ticket that names neither the brand nor the shortname would be missed.
- DO-12: the fixture flags that F11 may be mid-onboarding.

## NOT CHECKED (no fixture)

DO-03, DO-05, DO-07, DO-08, DO-09 (09a / 09b).

Flagged before the customer noticed: 2 of 8 cases with a fixture.
