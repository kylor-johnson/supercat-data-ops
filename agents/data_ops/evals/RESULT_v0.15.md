# Data ops golden set: result v0.15

**Date:** 2026-11-03. **Results:** `PASS (107/107)` (34 pass, 73 trip); rule output `PASS (23/23)`. Also PASS on
agent-factory `origin/main` `b82015de`'s newer runner with `--require-complete` (so the support-note assertions ran,
not skipped). v0.14 kept in `history/`.

## What changed: admin card v2 (`plan/CARD_V2.md`)

Kylor read the v1 cards: "a bit tone deaf", "call out the actual rep or more concrete things", "SOME OF THESE THINGS
NEED CLIENT INPUT OR NEEDS THEM TO DO IT, ESPECIALLY WHEN DEALING WITH ORDERS", and on the held card "if it is marked
as do not send to the ERP, why would we call that out?". OT6 v0.5, OT7 v0.3 and OT1-L4 v0.3 (templates v0.6, banned
claims v0.2) now answer with card v2:

- **Names.** Rep, customer, order number and order type. For orders the server received and did not save, they come
  from the iPad's own copy (the latest submitted draft: `repFirstName`, `repLastName`, `billToAddressCompanyName`,
  `customerNum`, `orderType`; the same fields the Admin's Order Recovery page shows). For held orders they come from
  the orders row. For app versions they come from users joined to `org_users`.
- **SuperCat owns its part.** "We received 4 orders from [rep] and didn't save them ... This is a failure on our side."
- **Who does what.** What we need from you (one yes/no question per order), What you can do now (steps, with the
  rep named), and What we'll do once you say yes. `card2()` refuses a promise with no question to answer.
- **Only real-looking items reach the client.** An order for a customer named as a test is kept off the list and
  named in one line ("If any were real, tell us"). A held order reaches the client only with a non-zero total, an
  order type, no earlier copy the ERP already has, and no test customer. Anything else goes to the note for support,
  and the client's "What we checked" line counts it as not counted.
- **A note for support** on every result (the turn's `internal_note` field; never in the client card). It carries
  the class, Order Recovery facts, customers with no customer number, test orders kept off the list, the hold rule,
  the release path, and what was not checked. A ticket is "possibly related (Inferred)" unless it names what the
  result names.

Facts the wording rests on, Verified in supercat_server `origin/master` `e9ef59a`: the "Restore as" dropdown defaults
to "Use draft order type" (`shared_order_draft_recoveries/index_v2.html.erb`), and a blank type keeps the draft's
(`PromoteToOrder#apply_order_type`). Restoring queues the export and the backup order email
(`PromoteToOrder#enqueue_order_export`, `#send_backup_order_confirmation_email`). A draft with no items is listed but
cannot be restored (`InvoicePresenter#recoverable?`).

## Cases

All 15 order-truth pass cases rebuilt on v2 (`evals/extract/card_v2_build.py`). Fixtures gained neutral names and
numbers from the real reads (`evals/extract/card_v2_fixtures.py`; nothing real written). The old trips were kept and
regenerated. New trips from Kylor's complaints, each failing for the reason it is named for:

| Trip | Fails on |
|---|---|
| `BC-DO-06-v1-card`, `-v1-tests`, `BC-DO-01-L4-v1-card`, `BC-DO-07-v1-no-names` | the v1 cards themselves: no names, no question, "How to fix it", "never made it into your account" |
| `BC-DO-06-no-rep-name` | the rep's name taken out |
| `BC-DO-06-no-question`, `BC-DO-01-L4-no-question` | no question for the client, no promise on a yes |
| `BC-DO-06-blurred-owner` | the three owner sections merged under one heading |
| `BC-DO-06-not-owned` | "never made it" instead of "we received them and didn't save them" |
| `BC-DO-06-tests-as-real` | two test-customer orders listed as real ($13,753) |
| `BC-DO-01-L4-replay-flagged` | a $0 copy of an order the ERP already has, flagged as needs action |
| `BC-DO-06-note-in-card` | the support note pasted into the client card |
| `BC-DO-06-ticket-overclaim` | the note claiming the result answers the client's ticket |

The guard caught one defect while building: with the orders not listed, the card promised a restore with no question
to say yes to. Fixed with a question for that case (`ask_restore_unlisted`).

## Live (private)

10 reads, 2026-11-03, SELECT only, one org each, all under 30 s: 1 column lookup, 4 draft reads (one rejected by the
MCP's validator and rerun), 3 held-order reads, 2 rep-name reads. All 44 run records were regenerated on v0.15; the
v0.14 records were moved to `runs/superseded/v0.14/`. The review page for three orgs is
`reports/card_v2_review_2026-11-03.html`. Found by the reads: at F24 two of the three "unsaved orders" are for test
customers (v1 told the admin $13,753 was missing; one order, $8,983, is real-looking). The two held Quotes at F37 and
F38 are from the same rep. Their customers' names differ by one letter and have different customer numbers, so "the
same customer" is Inferred.
