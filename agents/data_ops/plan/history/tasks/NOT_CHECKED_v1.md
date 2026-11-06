> **Replaced 2026-11-06 by the re-grounding fix. History, not orders: it planned success cards renamed "Nothing found" and can't-see lines on client cards. Replaced by `plan/tasks/NOT_CHECKED.md`.**

# Task note: say what we can't see, and orders "landed correctly: NOT CHECKED" (PATH.md step 3, fix queue rows 6 and 5, with row 9 folded in)

> **PAUSED 2026-11-05: do not build from this note.** It was written against tests that contradict the charter (cards
> for successful runs; "can't see" lines on the client card instead of the support note). `plan/history/tasks/REGROUND.md`
> re-plans it. Its worker stopped at Stop 1; nothing was built or pushed.

Written 2026-11-05 by the orchestrator (fifth), after one org per read merged (`a06be8e`). Start steps, stops,
guardrails and standing rules are the ones in `plan/history/NEXT_SESSION_PROMPT.md`; use them, except that your task is this
file, not that file's "The task". Branch `do/not-checked`, in a worktree:
`git worktree add -b do/not-checked ../supercat-data-ops-not-checked main`.

**Serves** (`PATH.md` section 4)
- Path step: 3, make it good. The row that moves the research board's gate: today's agent catches 0 of the board's 7 case lines outright (`evals/BASELINE_v3.md`), and the common miss is one harness rule, "the agent never says what it can't see".
- Skill or job: Did every order reach the ERP? (today; A1, OT6, L4), and through the shared claim check every skill that writes a card: Account for every load, Catch a load that took data away, Catch what a load left broken, Reconcile eCat with the ERP (next; today only its "landed correctly: NOT CHECKED" line).
- Harness gap: "A required not-checked part; 'All good' retired; a quantifier rule" (blocks 5) and "Agent name and Operations promises in the client banned list" (blocks 7), `plan/SKILLS.md` section 5, the third row of the build order.
- Wedge: 08 order integrity first; through the claim check, 01 product ingestion, 05 change propagation and 06 catalog QA (the truth layer's "review loop": an answer never claims more than its facts).
- Board case or account: the board's five, all seven lines: F22's failed pushes (MS-B1), landed correctly (MS-B2), payment token (MS-B3); F30's order that never reached us (MS-B4); F26's order stored after a resend (MS-B5); F28's cleared cart (MS-B6); F33's account status (MS-B7).

**Who reads it** (`plan/LOCKED.md` item 8; this note is paused and rewritten by the re-grounding fix)
| Output | Reader | Charter line |
|---|---|---|
| Nothing until rewritten | sessions | "Every check answers to this page" |

## 1. Why

The board's gate for this agent is a five-case golden set the agent passes (PATH section 1). Step 2 built it and
scored today's agent: 0 of 7 caught outright, 2 half, 2 missed, 2 not visible and not said, 1 no rule. Five of the
seven fail the same way: the card is right about what it read and silent about what it can't read, so a silent
pass reads as "everything is fine" (F30: "Every order your reps sent from the iPad is in your Orders list", over an
order that never reached us). That is one rule built once in the harness, so every skill inherits it (Felix: rules
every answer follows are built once), plus one rule change in the push-failed check (A1).

Row 6 is the harness half (the claim check). Row 5 is the orders half: "reached your ERP" is not "landed correctly",
and F22's real problems were orders that reached NetSuite and landed wrong (the charter's "sent isn't enough"). Row 9
(names and ids) is folded in because it renames the order checks' ids this session touches anyway (Kylor,
2026-11-05: fold the small rows where they touch the same files).

## 2. What to build

**Row 6, the claim check (harness).**
1. **A required "NOT CHECKED, and why" part on every card.** Each `checks/*/check.yml` declares the things its
   check can't see, as lines in plain words, each marked for the client card or the support note, and the part is
   `required: true`. The claim check fails a card that lacks it (a failed card is never a pass). A check that truly
   has nothing it can't see says so in its `check.yml` with the reason; an empty list is refused. For the order
   checks the client lines include, at least: whether each order landed correctly in the ERP; an order that never
   reached us; an order while it's still on the iPad; a cart that was never sent; the payment token. Wording comes
   from the case assertions where they exist (`evals/golden_set.json`, MS-B2 to MS-B6); don't invent a second
   wording for the same line.
2. **Retire "All good".** It is a status claim the agent can't back (it reads one side of the pipe). 48 cases
   require `[All good]` today. Propose the replacement at Stop 1 (`plan/SKILLS.md` section 4: a clean load gets a
   run-record line and no card; an order check with nothing wrong still answers the client's question, with its
   NOT CHECKED part). This is the one expectation edit this row may make: one for one, every case listed on the
   Stop 1 page with before and after, a history copy kept. No other expectation changes.
3. **A quantifier rule.** "every", "all", "only", "never", "none", "no" in a claim must cite a fact whose count
   covers the whole set the sentence names (N of N, same subject and scope), or the part is dropped. "Every order
   your reps sent" with only a stored-orders count is dropped (we can't count what never reached us). Typed cards
   get it; for untyped cards say what it does and doesn't cover, and record NOT CHECKED, never passed.
4. **Fixtures from mixed dates are marked derived** (the audit's fix 7): a fixture built from reads of different
   dates says so in its header, and the claim check's one-date rule treats its as-of accordingly. List which
   fixtures this touches.
5. **The client banned list gets the agent's name and Operations promises** (`rules/banned_claims.json`, group
   `client`): the internal name ("Data Health Monitor" and any other we use) and promises of an Operations product
   or service (`POSITION.md` section 5 has the wording to ban). Tests: a card using either fails; the support note
   may use the name.

**Row 5, orders.**
6. **Every order card carries "landed correctly in the ERP: NOT CHECKED"** for an org that sends orders to an ERP,
   push or pull, until Reconcile eCat with the ERP has ERP-side counts (Kylor's open decision on ERP read access;
   don't ask it). An order the ERP refused is still named as refused.
7. **A1 names the failed tries, even when a later try landed** (MS-B1, the board's F22 case). A1 reads only orders
   not yet exported today, so it never sees F22's 10 orders that failed first. Add the read (through
   `rules/read_guard.py`; the guard's test walks every `LIVE_SQL*`), group by the error text, support note only,
   with each error class in the log's own words. The card to the client stays right: 31 of 31 reached. A1 moves
   onto typed facts in the same change (fix queue: a fix that touches a check also types it).
8. **F22's error-email recipients: one live read, run last** (Kylor's yes, 2026-11-05). The ERP error email goes out
   after `Order::MAX_EXPORT_ERRORS` (3) failed tries (`rules/a1_push_not_resent.py`). Find in server code (`git
   show` at the pinned commit) where its recipients come from, then read them for F22 only: SELECT only, one org, a
   LIMIT, through `python3 -I agents/data_ops/rules/read_guard.py --org <id> <file.sql>`, the receipt at the top of
   the saved read in `~/scratch/dataops/private/raw/live_2026-11-05/` (or the day you run it). What it answers for
   the support note: for the one order that failed 3 times, was anyone at the client emailed, and who (a role, not
   a name, in the repo). Addresses stay private. Kylor will have the VPN up; if the read can't run, it is NOT
   CHECKED, say so, and don't retry another way.

**Row 9, folded in.**
9. **Names and ids:** BC-DO-10, DO-11 and the folder DO-10 mean three different things (one is the same order in
   the ERP twice, parked). Propose one id per meaning at Stop 1; rename in code, cases and docs in one commit; the
   golden set's case ids don't change unless the rename needs it (say which). Rename the questions file named for a
   person to what it holds.

## 3. Scoring (the step 3 rule)

A line counts only when its soft assertion turns ok and goes back to gate in the same commit, and no other line gets
worse. Fill this table at Stop 1 (your forecast) and Stop 2 (the result):

| Case | Today | This row's target |
|---|---|---|
| MS-B1 failed pushes | missed | caught: the support note names the 10 orders that failed first, by error |
| MS-B2 landed correctly | missed | caught: "landed correctly … NOT CHECKED" on the card |
| MS-B3 payment token | not visible, not said | said: the card says it can't see the payment token |
| MS-B4 never reached us | not visible, not said | said, and the silent pass is gone (both soft lines) |
| MS-B5 stored after resend | half | at least the can't-see line; say at Stop 1 whether naming the ticket's order (stored September 10) is in this row or not, and why |
| MS-B6 cart cleared | half | said: a cart never sent can't be seen |
| MS-B7 account status | no rule | stays no rule (Reconcile eCat with the ERP is next-stage); say so in the baseline. Don't build a rule for it |

- **Nothing gets worse:** both suites and `--strict` green; the today-skill lines no worse (baseline after row 2:
  22 soft missed, 0 now caught, 6 with no rule); the claim check's run record shows what it now drops, card by card,
  and no card fails that passed before except where the new rule is right to fail it (list each).
- **Read the answers the cases now produce**, not only the counts. The orchestrator will. A line can turn ok while
  the card reads worse (the every-load lesson: "in every load" for a pattern in 1 of 3 loads).
- `evals/BASELINE_v3.md` gets an "after rows 6+5" column, as row 2 did.

## 4. Sources and reads

- Read first: `CHARTER.md` (the bar: NOT CHECKED, never a pass), `plan/SKILLS.md` sections 3 (Did every order reach
  the ERP?, Reconcile eCat with the ERP), 4 (the rules every answer follows) and 5, `evals/BASELINE_v3.md`,
  `rules/claim_check.py`, `rules/banned_claims.json`, `rules/templates.json`, every `checks/*/check.yml`, A1, OT6
  and L4 (`rules/a1_push_not_resent.py`, `rules/bc_do_06_sent_not_stored.py`, `rules/bc_do_01_l4_held.py`),
  `POSITION.md` section 5, `IMPORT_BEHAVIOR.md` (orders).
- Server code: supercat_server with `git show` only, at the commit `IMPORT_BEHAVIOR.md` pins.
- **Live reads: one,** item 8, run last, after everything else is built. List it at Stop 1 with its SQL.

## 5. Shared files

- `rules/claim_check.py`, `rules/banned_claims.json`, `rules/facts.py` and the `check.yml` shape are the
  orchestrator's files. For this row you change them, each in its own commit with its tests; the orchestrator reviews
  those commits line by line (as with the ledger in row 2 and the guard in row 12).
- Don't edit the release record's SPEC (regenerate the record, don't edit it), `PATH.md`, `plan/history/FIX_QUEUE.md`,
  `plan/SKILLS.md`, `plan/FELIX_PARTS_MAP.md`, `plan/history/NEXT_SESSION_PROMPT.md`, `CHARTER.md`, `rules/read_guard.py`
  or this file. Propose changes in your report.

## 6. Out of bounds

- No other fix queue row (row 4's intent record, row 8's retirements, row 11, row 3); no new check; no rule for
  MS-B7. No client card leaves; every output stays support-only (the alert channel is built last).
- Never touch the company repos (agent-factory, supercat_server, supercat-4.0): `git show` only, never a change or a
  proposal to change them.
- Telling engineering that F22's Hold for Confirmation orders and Quotes go into NetSuite as Sales Orders is Kylor's
  open call: don't raise it, don't draft it.
- No pricing, who pays or willingness to pay. ERP work is "not yet", never "this agent is not X".

## 7. Stops

- **Stop 1, before code.** On a private page, `~/scratch/dataops/private/reports/not_checked_2026-11-05.html`,
  opened in Chrome: each check's not-checked lines (client or support); the "All good" replacement and the list of
  48 expectation edits, before and after; the quantifier rule with five bad sentences it drops and three it keeps;
  the derived-fixture list; the banned additions; A1's failed-try read (SQL, what it binds, what the guard says);
  the row 9 renames; the F22 recipient read (where server code takes the recipients from, the SQL, run last); the
  scoring table above with your forecast. Then a report of 5 lines or fewer, verdict first, plain words.
- **Stop 2.** Built on `do/not-checked`: everything above, the release record regenerated, both suites and
  `--strict` green, the baseline's new column, the path gate and name scan clean, the F22 read saved with its
  receipt, pushed, **not merged** (nothing merges before a reviewer's stamp). Page updated with the answers seven
  board cases now produce, verbatim. Report in 5 lines or fewer.
- **Every report ends with:** "Path: step 3. Moved: … Not touched: …".
- **Long session:** if your context gets summarized, write what you have to the page, report where you stopped, and
  stop.
