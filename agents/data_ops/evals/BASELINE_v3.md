# Baseline v3: today's agent on the board's five cases and the today skills' missing cases

Measured 2026-11-05 on `do/measure` (PATH.md step 2; task note `plan/history/tasks/MEASURE.md`). Golden set `data-ops-v0.28`
(history copy of v0.27: `history/golden_set.v0.27.json`). No rule logic changed: every line below is the rule as it
stands on main `c4d53a2`. Codes only; the key is private.

**Updated 2026-11-05 by fix queue row 2 (every load accounted for, branch `do/every-load`, RV1 v0.2, golden set
`data-ops-v0.29`; history copy `history/golden_set.v0.28.json`).** Four lines turned ok and went back to gate in the
same commit: MS-S1a, S1c, S1f, S1g. No other line changed; the "Before/After" columns below are the measure's, the
bold additions are this fix's.

## How a miss is recorded

- Each case holds the right answer (the hand answer). Its assertions check that answer.
- Each case names the rule that runs on it today (`rule_pair`). `null` means no rule exists yet. Those cases are
  recorded misses and stay out of the rules subset.
- When today's rule misses an assertion, that one assertion is soft (`"severity": "soft", "threshold": 1`). It carries
  a `baseline` tag such as `miss · OT6 v0.5 · 2026-11-05`. Every other assertion is a gate.
- The factory runner (agent-factory `b1be64d8`, read with `git show` and not changed) records a missed soft assertion
  as **scored**: a recorded miss that doesn't block. The contract line stays `PASS (N/N) · k soft below threshold`.
- The hand answers pass every assertion, soft ones included. The golden suite also runs with `--strict`, which turns
  every soft miss into a failure: 219/219 there too.
- `rules/run_rules.py` (runner code only) prints every soft assertion on rule output as `missed` or `now caught`.
  A `now caught` line means "make it a gate". It also writes an absent field (a support note the rule never writes)
  as empty, so a check on it is scored, not skipped.
- **Step 3 rule:** a fix counts only when its scored line turns ok and the assertion goes back to gate in the same
  commit. An expectation is never edited to make a case pass.

## Totals

| Suite | Before | After |
|---|---|---|
| `rules/run_rules.py` (rule output) | PASS (49/49) | PASS (68/68) · 17 soft below threshold. The 49 earlier results are line-for-line the same. **After every load (2026-11-05, RV1 v0.2, golden set v0.29): PASS (68/68) · 13 soft below threshold** |
| Golden set (hand answers) | PASS (194/194) | PASS (219/219); after every load: PASS (219/219) |
| Golden set `--strict` | — | PASS (219/219); after every load: PASS (219/219) |
| Claim check | 89 outputs, 0 dropped | 117 outputs over 85 pass cases, 0 dropped, 0 failed; after every load: 123 outputs (30 typed), 996 parts, 0 dropped, 0 failed |
| Baseline line | — | 26 soft assertions missed, 0 now caught, 6 cases with no rule today; **after every load: 22 missed, 0 now caught (4 back to gate), 6 with no rule** |

## The board's five cases (F22 split three ways)

Results: **caught**; **missed** (the rule speaks and is wrong or incomplete); **not visible** (no read of ours can
see it, and the test is whether the agent *says* so); **no rule**.

| Case | Org | Skill · stage | Rule today | Result | What today's output misses |
|---|---|---|---|---|---|
| MS-B1-failed-pushes | F22 | Did every order reach the ERP? · today | A1 v0.3 | **missed** | All 31 reached the ERP, so the card is right. A1 reads only orders not yet exported, so it never names the 10 orders that failed first (country required 5, customer number 2, duplicate customer email 1, timeout 1, one order failed 3 times before it landed) |
| MS-B2-landed-correctly | F22 | Reconcile eCat with the ERP · next | A1 v0.3 | **missed** | "Reached your ERP" with no "landed correctly: NOT CHECKED" line |
| MS-B3-payment-token | F22 | Did every order reach the ERP? · today | A1 v0.3 | **not visible, not said** | Never says it can't see the payment token |
| MS-B4-never-reached-us | F30 | Did every order reach the ERP? · today | OT6 v0.5 | **not visible, not said** | "Every order your reps sent from the iPad is in your Orders list": a silent pass over an order that never reached us |
| MS-B5-stored-after-resend | F26 | Did every order reach the ERP? · today | OT6 v0.5 | **half caught** | Stored: right. No line for the order's two days on the iPad, and the ticket's order isn't named |
| MS-B6-cart-cleared | F28 | Did every order reach the ERP? · today | OT6 v0.5 | **half caught** | The 2 sent, unsaved orders are named. No line saying a cart that was never sent can't be seen |
| MS-B7-account-status | F33 | Reconcile eCat with the ERP · next | none | **no rule** | Right answer: NOT CHECKED with the reason. Nothing answers today |

Also seen in OT6 v0.5's output on MS-B6 (recorded, not fixed): the card offers "the list of changed orders" and points
to Order Recovery for 2 *new* orders, and its note says 0 of 2 are restorable. Restorable wasn't read for this org.
The hand answer leaves both out; no assertion depends on them.

## The today skills' missing cases

| Case | Org | Skill | Rule today | Result | What today's output misses |
|---|---|---|---|---|---|
| MS-S1a-recurring-item | F21 | Account for every load | RV1 v0.2 | **caught** (was half caught under v0.1; gate since 2026-11-05) | v0.1 counted 833 warnings; v0.2 says 49 items in every one of the 17 loads and leaves the line total out of the answer (review fix, 2026-11-05). Read 2026-11-05: 49 distinct codes = 49 lines in the latest two loads |
| MS-S1b-refused-then-clean | F51 | Account for every load | A2 v0.2 | **caught** | Silent: refused at 08:07, clean 15 minutes later |
| MS-S1c-skipped-line (constructed) | — | Account for every load | RV1 v0.2 | **caught** (was missed under v0.1; gate since 2026-11-05) | v0.2 counts the line skipped for bad quoting apart, as a row that didn't load. The fixture's message is now the server's (`file_reader.rb:69-77`, Kylor's yes); its answer is unchanged |
| MS-S1d-one-failure-three-orgs (constructed) | — | Account for every load (fleet pass) | none | **no rule** | No pass across orgs |
| MS-S1f-unknown-header | F54 | Account for every load | RV1 v0.2 | **caught** (was half caught under v0.1; gate since 2026-11-05) | v0.2 says the whole column was skipped in every row and names upc_value for UPC only; Barcode is named as skipped with no column guessed (Kylor, Stop 1) |
| MS-S1g-unmapped-items | F15 | Account for every load | RV1 v0.2 | **caught** (was half caught under v0.1; gate since 2026-11-05) | v0.1 counted 20,460 warnings; v0.2 says 897 items in each daily load since October 29 (932 to 936 a day, October 15 to 28), with no line total in the answer. Read 2026-11-05: 897 distinct codes = 897 lines (Nov 4), 896 = 896 (Nov 5) |
| MS-S2a-wrong-org-products | F22 | Catch a load that took data away | none | **no rule** | The products guard (A1 org fingerprint, upstream) isn't wired |
| MS-S2b-marked-intended (constructed intent) | F21 | Catch a load that took data away | none | **no rule** | No intent record |
| MS-S2c-drift (constructed) | — | Catch a load that took data away | OW1 v0.3 | **caught** | Silent: one drifting file isn't two files taking turns |
| MS-S2d-header-only-file (constructed) | — | Catch a load that took data away | CR1 v0.3 | **missed** | "[All good] Every customer in the last customers file loaded" over a file that emptied the list |
| MS-S3a-irregular-image-feed | F28 | Is every feed still arriving? | FS1 v0.2 | **half caught** | Calls the feed irregular and doesn't call it stopped (right); doesn't name its last run (Sep 29) |
| MS-S3b-15-minute-feed | F51 | Is every feed still arriving? | FS1 v0.2 | **missed** | NOT CHECKED: a 15-minute feed is read as "irregular, not watched" |
| MS-S3c-weekday-feed | F21 | Is every feed still arriving? | FS1 v0.2 | **missed** | NOT CHECKED: a weekday feed (no weekend loads) is read as irregular |
| MS-S3d-empty-pull (constructed) | — | Is every feed still arriving? | FS1 v0.2 | **missed** | "[All good]": on-time arrival with 0 rows is not seen |
| MS-S4b-resend-failed-again | F44 | Did every order reach the ERP? | A1 v0.3 | **half caught** | The order is listed and the error email is counted; it isn't named as tried 3 times and failed each time |
| MS-S5a-doubled-extension (derived) | F20 | Catch what a load left broken | PX1 v0.1 | **missed** | `.jpg.jpg` is filed as never uploaded, so the card says all good |
| MS-S5b-dead-filter-chips | F21 | Catch what a load left broken | none | **no rule** | — |
| MS-S5c-deleted-price-level | F57 | Catch what a load left broken | none | **no rule** | — |

Already in the set and kept as they are; each is scored by the earlier suite:

| Test line | Cases | Rule | Result |
|---|---|---|---|
| S1e: an approved pattern stays silent | RV1-counterexample | RV1 v0.1 | **caught** for approval. Who, when and the source of an approval aren't recorded yet (see MS-S2b) |
| S1h: historical import events with errors | DO-06-*, RV1-* | A2 v0.2, RV1 v0.1 | **caught** |
| S2e: F15's two-brand inventory overwrite | BC-DO-08-* (19) | OW1 v0.3 | **caught** |
| S4c: F44's 20 stuck orders | BC-DO-01-L5-failure | A1 v0.3 | **caught** |

## Summary

| Result | Board (7) | Today skills (18) |
|---|---|---|
| caught | 0 | 2 (S1b, S2c); **after every load: 6 (S1a, S1b, S1c, S1f, S1g, S2c)** |
| half caught | 2 (B5, B6) | 5 (S1a, S1f, S1g, S3a, S4b); **after every load: 2 (S3a, S4b)** |
| missed | 2 (B1, B2) | 6 (S1c, S2d, S3b, S3c, S3d, S5a); **after every load: 5 (S2d, S3b, S3c, S3d, S5a)** |
| not visible, not said | 2 (B3, B4) | 0 |
| no rule | 1 (B7) | 5 (S1d, S2a, S2b, S5b, S5c) |

Today's agent catches none of the board's five outright. Every can't-see case is missed in the same way: **the agent
never says what it can't see**. That is one harness rule (a required not-checked part on every card), not five fixes.

## Next- and later-stage skills: specs only (no fixtures; no rule to run yet)

Copied from `plan/SKILLS.md` section 3; each becomes cases once its rule exists.

| Skill · stage | Scenario | Must | Must not | Opposite that must still pass |
|---|---|---|---|---|
| 6 Check a file before it loads · next | the wrong org's products file (F15's file into F22, Aug 18; MS-S2a after the load) | the wrong-org file is stopped | a pass on 96% overlap that deletes 2,997 | the right org's file passes |
| 6 · next | an empty org | a WARN | a pass | — |
| 6 · next | a lower-case price code matching no level; a column blanked against the previous file | caught | — | a price code matching a live level passes |
| 7 Reconcile eCat with the ERP · next | F22's four landed-wrong cases (HFC as a Sales Order, freight, duplicate customers, PO field); F33 (MS-B7); F32's August duplicates | with no ERP-side counts: NOT CHECKED; an HFC landing as a Sales Order is named | "landed correctly"; a cause beyond the mapping the code shows; a guess | a Confirmed order landing as a Sales Order is silent |
| 8 Propose the fix · next | an ask per owner (client, integrator, SuperCat) | a cause only from a log line or code; the ask goes to the owner the record names | "probably a mapping issue"; a client asked to fix SuperCat's failure | "no cause is recorded"; a client asked to fix their own file |
| 8 · later | a change on the owner's yes | a change only after the yes | a change without it | the change is made after the yes and verified |
| 9 Follow a change to every surface · later | a discontinued item still on a SmartList | named | saying a price is wrong | a surface that carries the change is silent |
| 10 Map a client's export · later | the upstream mapper under mutation | a mutated mapping goes red; a score states N of M | a pass under mutation; a score over an empty intersection | the real mapping is byte-identical; a real overlap is scored |
| 11 Run the client's integration · later | a load after a dry run | a load only after a passing dry run and the client's yes | a load on a NOT CHECKED check | a confirmed load runs and is verified |

## Sources and reads

- Live reads, 2026-11-05 (Kylor's yes at Stop 1, through the orchestrator; SELECT only, one org each, under 30 s):
  - R1: F21 inventory events, 2026-10-10 to 11-05.
  - R2: F54, by exact shortname. The first window (Sep 28 to Oct 2) was empty, so a second query widened it to
    Sep 15 to Oct 15.
  - R3: F22 orders with a failed try, Sep 1 to Nov 5. It found 10, so condition 3's widening wasn't needed.
  - That's 4 queries. R4 wasn't needed: upstream acceptance A1 has the Aug 18 counts. R5 wasn't run.
- Raw on disk: the 2026-11-02 audit aggregates (F30, F28), the 2026-11-03 load counts (F15) and picture list (F20), and
  the 2026-11-04 ledger read (F51).
- supercat-4.0 `origin/main` (acceptance A1 and B4; ground-truth A3 and A5/A19), read with `git show`.
- HelpScout in BigQuery by number: #15266, #15406, #15444, #15450 and #15530.
- Constructed cases (S1c, S1d, S2b's intent record, S2c, S2d, S3d) and the derived one (S5a) say so in their fixture
  header. Each gets swapped for a real case once one turns up.

## Proposed, not done (other owners)

- **agent-factory runner:** an assertion on a field the candidate lacks is *skipped*, not failed. A miss there reads
  as ok (MS-B1 showed it). Propose: fail or score it. Worked around here in `run_rules.py` for MS cases only.
- **Release record:** pin `evals/BASELINE_v3.md` in `releases/build_record.py`'s SPEC. That's the orchestrator's file.
  The record was regenerated as it stands.
