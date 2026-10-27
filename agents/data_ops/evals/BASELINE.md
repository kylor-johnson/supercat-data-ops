# Baseline v2: did anything SuperCat already has warn anyone before the customer noticed?

Run 2026-10-26 (DB clock 2026-10-27). Read-only. The previous version is `BASELINE_v1.md`.
Why redone: fixtures were rebuilt on active customers (see `fixtures/README.md`, 2026-10-27). Only cases whose failure fixture changed were re-worked:
- DO-04: the failure is now F9, one submitted draft from 2026-08-07 that has no order.
- DO-11: redefined. The failure is now F12, a uuid repeated more than 30 days after its earlier copy, with both copies exported.
- DO-12: dropped from the count. Its failure was not found in any active org, so the only fixture left is DO-12-not-live, whose right answer is NOT CHECKED.

Every other row is carried over from v1 unchanged.
Code basis is unchanged from v1 (supercat_server master 69181e6), plus the `rule_basis` in each fixture header. No server code was re-read for this run.

Surface definitions:
- **notified**: something was actively sent.
- **visible only**: shown on a screen nobody is told to check.
- **nothing**: no surface shows it as a problem.

As in v1, two senders exist, and both send to `organizations.properties->'error_email_recipients'`:
- **Order export error email.** `OrderExporting.notify_errors` fires only when `orders.num_failures >= 3` and the ERP returned errors.
- **Import error email.** `Importer.notify_errors` fires on any ImportEvent with non-information messages.

## Results (failure fixtures)

| Case | Surface | Proving column / table | Incident → first matching ticket | Queries used | Source |
|---|---|---|---|---|---|
| DO-01 | visible only | `orders.num_failures` = 1 on all 12, below the 3 the export error email needs. `orders.export_errors` shows on the Admin order page. | no ticket | v1: P1, P2, B1 | carried from v1 |
| DO-02 | notified | `orders.num_failures` = 4, 4, 3 on 3 of 4 orders, with ERP errors. `error_email_recipients` = 5 for F3. | unclear | v1: P3, B2 | carried from v1 |
| DO-04 | visible only | `shared_order_drafts` F9-D1: `latest_draft_id` is NULL, it was submitted on the device with an order number, and it still has no matching `orders` row by uuid or order number (re-checked, P1). The Admin draft-recovery page lists it (`SharedOrderDraftRecoveriesController#index`, scope `stuck_since` from 2026-01-01; the draft is from 2026-08-07). No mailer exists for drafts. F9 has 3 error recipients, but no sender covers this case. | no ticket | P1, B1 | new (F9) |
| DO-06 | notified | `import_events.data` holds fatal entries. `error_email_recipients` = 4 for F5. The import error email went out for each rejected file. | no ticket (22 days elapsed) | v1: P5, B4 | carried from v1 |
| DO-10 | nothing | `organizations.order_email_recipient` and `user_types.order_email_recipient` are blank. `OrderBuilder` skips the email silently. | not searched: the fixture has no incident date | none | carried from v1 |
| DO-11 | nothing | All 10 kept repeats and their earlier copies (19 `orders` rows; one earlier order is repeated twice) have `is_exported` true, `num_failures` = 0 and empty `export_errors` (P2). The ERP accepted both copies, so the export error email had nothing to fire on. The server's 30-day uuid suppression (`orders/create.rb:89-104`) did not stop them: the later rows exist. No screen or mailer compares an order's uuid with earlier orders. F12 has 2 error recipients, but no sender covers this case. | no ticket | P2, B2, B3, B4, B5 (freshness) | new (F12, redefined) |
| DO-13 | nothing | `products.prices_json` has no entry for visible level '98' while 8 customers default to it. No screen or mailer compares levels with prices. | not searched: the fixture has no incident date | none | carried from v1 |

Dropped: DO-12. The failure is not found in any active org, and DO-12-not-live is NOT CHECKED. v1 scored it as "nothing / no ticket", and that row no longer counts.

### Queries for this run (org ids replaced by F-codes; name-match regexes replaced by `<Fn tokens>`)

7 of the 8 allowed. No timeouts, no errors.

Postgres, `mcp__supercat-postgres-vpn__execute_sql`, SELECT only, one org per query. Addresses never selected.
- P1 (F9): org `shortname` and `name`, `json_array_length(properties->'error_email_recipients')`, and for draft F9-D1: `latest_draft_id`, `updated_at`, and whether an `orders` row exists by uuid or `content->>'orderNumber'`. Result: 3 recipients. The draft is unchanged since 2026-08-07, and it still has no order.
- P2 (F12): org `shortname` and `name`, the recipient count, and for the 19 orders (the 10 kept repeats plus their 9 distinct earlier copies): `num_failures`, whether `export_errors` is non-empty, and `is_exported`. Result: 2 recipients; on all 19, num_failures = 0, export_errors empty and is_exported true.

BigQuery, `mcp__bigquery-admin__query`, SELECT only, one org and one window per query. The query shape is the same as in v1 (`helpscout__conversation` LEFT JOIN `helpscout__customer`, regex over subject + preview + customer organization, all mailboxes):
- B1 (F9): from 2026-08-07 21:59 for 30 days. 0 rows.
- B2 (F12): from 2026-07-14 21:44 (first kept repeat) for 30 days. 0 rows.
- B3 (F12): from 2026-08-21 15:44 for 30 days. 0 rows.
- B4 (F12): from 2026-10-06 13:01 to now. This covers the five kept repeats from 10-06 to 10-26. 0 rows.
- B5: table freshness, `MAX(created_at)` = 2026-10-26 20:27Z, 66 conversations since 2026-10-06. The empty results are not caused by a stale table.

### Caveats

- `error_email_recipients` is read as it stands today, as in v1.
- DO-04: the draft-recovery page and its `stuck_since` scope come from the v1 code reading and were not re-read for this run. Only one draft is the failure, and the 5,000-draft scan covers 2026-08-07 to 2026-10-27, not the full 90 days.
- DO-11: the windows do not fully cover the 30 days after two July repeats (07-15 and 07-17). B2 ends on 08-13, so 08-13 to 08-16 was not searched. The fixture's open question also stands: line items and iPad build were not compared, so some repeats may be deliberate re-orders that the server allowed. "No ticket" means no one complained, not that there was no duplicate.
- The ticket match uses names only, as in v1. F12's brand name is shared with sister orgs, which would widen the match. All windows still returned 0, so this does not change the result. A ticket that names neither the brand nor the shortname would be missed.
- `closed_at` and `assignee_id` in the HelpScout tables are always NULL (connector gap). Neither was used.

## NOT CHECKED (no fixture)

DO-03, DO-05, DO-07, DO-08, DO-09 (09a / 09b), DO-12 (the failure was not found in any active org; DO-12-not-live is NOT CHECKED by definition).

Flagged before the customer noticed: 2 of 7 cases with a fixture.
