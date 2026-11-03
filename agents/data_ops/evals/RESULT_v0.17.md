# Data ops golden set: result v0.17

**Date:** 2026-11-03. **Results:** `PASS (124/124)` (39 pass, 85 trip); rule output `PASS (28/28)`. v0.16 kept in `history/`.

## What changed: push failed, not resent (BC-DO-01 class L5, A1 v0.3) on card v2

From `plan/CONNECTOR_HEALTH.md`. The check now lists every order that has not reached the ERP and groups them by the
exporter's own error text:

- **No customer number** (the client's to fix): the orders named (number, date, customer, type, total, rep); one
  question ("Do you want these orders in your ERP once their customers have a customer number?"); the steps that
  work: set the customer up in the ERP, put its number in the order's "Bill to code" (Admin order edit,
  `orders_controller#update` permits `customer_num`), then Resend. Resend alone fails again: no code copies a customer
  number onto an existing order (Verified, supercat_server `e9ef59a`). What we do on a yes. Who was emailed: the error
  email goes only after 3 failed tries (`Order::MAX_EXPORT_ERRORS`), to the org's error recipients.
- **The ERP's server returned an error**, and **anything else** (quoted, e.g. "Warehouse custom field is required"):
  support only; on a client card they are counted in one line, not listed.
- **Waiting more than a day with no failure recorded** (A1 could never see these): support note only.
- Orders of a type the ERP took none of in the window, or non-Confirmed orders where the org sends only Confirmed,
  are not counted (the v0.2 rule, kept).

The v0.2 sentence path stays for the two older fixtures (DO-01) that carry counts only.

## Cases (real reads, 2026-11-03; private `raw/live_2026-11-03/connectors_2026-11-03.json`)

| Case | Org | What it shows |
|---|---|---|
| `BC-DO-01-L5-failure` | F44 | 18 orders, $272,712.42, no customer number (Oct 16 to 21; 1 emailed after 3 tries, 17 not); 2 more ($28,301.92) on the ERP's server, counted not listed; 372 of 392 reached the ERP |
| `BC-DO-01-L5-mixed` | F48 | 1 order, $8,800, "Customer number is required"; 1 more ($284.50) waiting since Oct 8 with no failure: support note only |
| `BC-DO-01-L5-other` | F28 | 1 order, $495, "Warehouse custom field is required": support only, quoted, not called an ERP error |
| `BC-DO-01-L5-counterexample` | F22 | 31 of 31 reached the ERP: silent |

Trips: the v0.2 sentence (no orders, nothing to do), ERP errors handed to the client as customers, Resend-only advice,
the waiting order put on the client card, a missing field called an ERP error (**found in the live run**: the first
version said "its server returned an error" for F28; it became this case before the rule changed), cause, no count,
miss, false.

## Live (private)

Four run records (F22, F28, F44, F48). Queries for this step: 2 error-recipient counts, 1 detail read (F28); the rest
were the connector reads already listed in `plan/CONNECTOR_HEALTH.md`.
