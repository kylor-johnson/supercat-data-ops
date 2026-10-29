# Spec: A1 resend on admin approval

One page. Labels: Confirmed (read in supercat_server `origin/master` 69181e6, file and line), Inferred, Not accessible.

**What it does.** A1 finds orders that failed to reach the ERP and were never resent. This spec adds the next steps: classify the error, propose a fix, the person whose data it is approves, the agent acts through the existing resend, then verifies. The approver is the customer's admin; Kylor stands in until the Admin page exists.

## The loop

| Step | What happens | Exists today? |
|---|---|---|
| **Observe** | A1 v0.2 lists orders: submitted 24 hours to 180 days ago, failed send, still unexported, of a type the org's ERP has accepted before. | Yes (`rules/a1_push_not_resent.py`) |
| **Classify** | Read the last error text and put each order in one class (table below). Fixed keyword rules, no model. | No. Needs a new classifier module; the error texts come from `orders.export_errors`. This is a classifier on A1's output, not a new detection rule. |
| **Propose** | One line per class. Resendable: "3 orders failed on a connection error; resend them?" Not resendable: name the thing to fix first and propose nothing. | No |
| **Approve** | The admin clicks yes on the named orders. Kylor does this for now. | No |
| **Act** | The existing admin action: `POST resend_order` (`config/routes.rb:540`). It sets `is_exported` false and queues `OrderExporting.export_order` (`orders_controller.rb:221-236`). Sandbox orgs are refused. It ignores `num_failures`. | Yes |
| **Verify** | Re-run A1 for that org after the export job. Reached the ERP: say so. Failed again: say so and stop. One try per approval. | Partly: A1 re-runs; no record of the action yet |

## Which orders may be proposed for resend

| Class (from the error text) | Examples in code | Resend? |
|---|---|---|
| **Needs a fix first** | "Customer number is required"; "NetSuite credentials are incomplete" (`netsuite/order_exporter.rb`, `validate_order`); customer not in the ERP; a 4xx refusal | No. Propose the fix text, not a resend. |
| **Delivery failed, nothing reached the ERP** | Connection refused, DNS failure | Yes |
| **Ambiguous** | Timeout; a 5xx after send (`std_json.rb:50-51` raises on any non-2xx) | Only with the duplicate warning below |
| **Refused by a SuperCat setting** | "must be Confirmed" (`skip_nonconfirmed_orders`, `order_exporting.rb:110-114`) | Never. Internal config check. |

## The uuid-duplicate question, answered from code

| Export type | Does a second send create a second order? | Source |
|---|---|---|
| NetSuite | **No.** It sends `externalId` `sc-order-<id>` and skips the create if it exists. | `netsuite/sales_order_payload.rb:29`, `api_client.rb:32-34` (Confirmed) |
| QuickBooks, X4, X1 | **Probably yes.** No existence check or idempotency key in the exporter. Depends on the ERP's own uniqueness setting. | keyword search of each `order_exporter.rb` (Inferred) |
| StdJSON, StdJSONv2, X2, X3, X6, X5 | **Not visible.** The payload goes to the customer's endpoint (StdJSON carries `uuid`, `std_json.rb:165`). What the receiver does is on their side. | Not accessible |

So: batch resend only for NetSuite orders. For every other type, propose one order at a time, with the sentence "Check your ERP for an existing copy of order N before approving." Postgres cannot see the ERP side, so I did not query for it. The 91 repeat orders that reached the ERP twice are iPad uuid repeats, not resends.

## What the 36 confirmed orders look like (query, 2026-10-27)

36 confirmed orders at 8 active customers (about $151,000) are stuck. None uses NetSuite, QuickBooks or X4, so the batch-safe case covers none of them today. By export type: StdJSONv2 11, X1 9, X3 8, StdJSON 4, X2 3, X5 1. By error text (keyword classes, Inferred):

| Class | Orders | Example text | Proposal |
|---|---|---|---|
| Needs a fix first | 18 | "Invalid ECAT order"; "customer_num is required"; "Customer number is blank ... iPad-created customer"; "Warehouse custom field is required"; ShipTo not found | Name the fix; no resend |
| Receiver error, cause unclear | 10 | "couldn't capture the order"; SAP 500 | Read the cause first; resend with duplicate warning |
| Delivery failed | 3 | 503 upstream connect error | Resend |
| Ambiguous transport | 4 | timeout; non-2xx status | Resend one at a time, duplicate warning |
| Skipped on purpose | 1 | "Order is a resubmission. Will not be sent" | Never |

So resend alone fixes at most 3 to 7 of 36. The first fix for most is upstream (a customer missing from the ERP, a required field), then resend. The oldest is 146 days, the newest 6 days. There is no failure timestamp, so time-to-fix cannot be measured for orders.

## Guardrails

- Only orders A1 already flagged. Quotes, hold-for-confirmation orders, pull orgs and refused types are never proposed.
- Cap of 25 orders per approval. No resend of anything older than 180 days.
- The proposal says what was checked: "evaluated N of M". A proposal never names a cause the error text does not show.
- Every proposal, approval and result is logged by the agent. The resend action writes no audit entry itself (`orders_controller.rb` logs only order deletion), so the log is new.

## What is missing

1. The error classifier and its test cases (golden pairs: a resendable order and a needs-a-fix order that must not be proposed).
2. The agent's own action log (a table on Rails; a private file until then).
3. The Admin page with the approve button (needs a deploy path).
4. The size of the opportunity by class and export type for the 36 confirmed orders at 8 orgs. One read-only count each; not yet run.

X1 to X6 are custom order exporters; their names can identify a client, so the key is in the private folder only.
