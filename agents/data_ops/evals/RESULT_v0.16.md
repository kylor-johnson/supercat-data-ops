# Data ops golden set: result v0.16

**Date:** 2026-11-03. **Results:** `PASS (111/111)` (35 pass, 76 trip); rule output `PASS (24/24)`. v0.15 kept in `history/`.

## What changed (Kylor's read of card v2)

- **Every card says who may see it** (turn field `audience`: client or support). The bar (Kylor): a card reaches the
  client only when something they expected did not happen and there is a concrete thing to do.
- **Held orders (OT1-L4 v0.4) are support only.** The org setting `skip_nonconfirmed_orders` is the only per-org
  order-type rule for export (`OrderExporting.export_order?`, supercat_server `e9ef59a`; the NetSuite exporter has no
  type filter). It is now read, and a held order of a type the org does not send is never flagged. At F37 and F38 it is
  off and the ERPs took 749 of 750 and 646 of 647 Quotes since 13 Aug, so the two held Quotes are real exceptions. They
  were made by one batch on 14 Aug, not by the submit path, so they stay with support until someone knows what made them.
- **App versions (OT7 v0.4) are support only.** The data shows no client consequence: F29's four unsaved orders came
  from a rep on the current build.
- New counterexample `BC-DO-01-L4-skips-quotes` (constructed from the F37 read with the setting on; no push org with it
  on has been read). New trips: `BC-DO-01-L4-to-client`, `BC-DO-07-to-client`, `BC-DO-01-L4-quote-skipped-flagged`.

Live: 1 read (the setting and exported counts by type at F37 and F38, in one query). Records regenerated; the client
sees only BC-DO-06 cards now (F24, F28, F29, F31 August). Wireframe for the next card layout (headline, one question,
details under a toggle): private `reports/card_v3_wireframe_sca.html`.
