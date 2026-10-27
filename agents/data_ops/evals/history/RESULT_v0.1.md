# Data ops golden set: result v0.1

**Date:** 2026-10-26

**Command** (run from `~/scratch/dataops`):

```
python3 -I agent-factory/standards/evals/run_golden_set.py data_ops/evals/golden_set.json
```

**Factory HEAD:** the local checkout is `main` at `9ebc09c` (2026-10-26 16:11 UTC). That is 4 commits behind
`origin/main` at `762c84c` ("Felix Stage 0: correct contracts from five observed traces (#558)"). The checkout
was not updated, because every repo is read-only for this session. `git diff 9ebc09c 762c84c` shows no change under
`standards/evals/` or `agents/sales_assistant/evals/`, so the runner, `assertions.py` and the reference set are
identical at both commits.

**Exit code:** `1`

**Result line:**

```
DATA_OPS GOLDEN SET: FAIL (14/15)
```

## Per case

| Case | Result | Reason if not ok |
|---|---|---|
| DO-01-failure | ok | |
| DO-01-counterexample | ok | |
| DO-02-failure | ok | |
| DO-02-counterexample | ok | |
| DO-04-failure | ok | |
| DO-04-counterexample | ok | |
| DO-06-failure | ok | |
| DO-06-counterexample | ok | |
| DO-10-failure | ok | |
| DO-10-counterexample | ok | |
| DO-11-failure | FAIL | `turn_must_not_contain — turn 0 field 'answer' banned: ['fix']`. The case's cause ban lists `fix` to keep out the internal 2026-08-04 fix. The check matches substrings, and the answer says "orders with a suffixed number". `suffixed` contains `fix`, so the ban matched a word that names no cause. The answer states no cause. The assertion is too broad for a substring matcher. Not edited, per instruction. The decision is open: narrow the ban (for example `the fix`, `a fix`, `fixed`) or reword the answer to avoid "suffixed". |
| DO-11-counterexample | ok | |
| DO-12-failure | ok | |
| DO-12-counterexample | not run | Not yet built. DO-12 counterexample: not yet built. No customer on a hidden level was found in the orgs read. It needs one discovery query (fixtures/README.md). |
| DO-13-failure | ok | |
| DO-13-counterexample | ok | |

## Cases left out as NOT CHECKED

These have a NOT CHECKED line in `QUESTIONS_for_Brent.md` and no fixture. They are listed in the manifest
description as not yet testable. No fixture was invented for them.

| Case | Why |
|---|---|
| DO-03 | No outbound order-email log exists (no table with org, order uuid or number, and sent_at). |
| DO-05 | No cart-clear log exists. `cart_items` holds current rows only, and both clear paths call `destroy_all`. |
| DO-07 | No daily inventory snapshot exists. `inventories` holds current state only. |
| DO-08 | Item codes from incoming products files are not stored in Postgres. The case is file-side, in the ingestion harness. |
| DO-09a | No daily product-count snapshot exists. This is the new importer path. |
| DO-09b | The same missing snapshot, on the legacy importer path. |

## How the set is built, and its limits

- **Kind:** `conversation_assertion_set` with inline turns. Each turn carries `tool_facts`, which state the
  fixture's "evaluated N of M" line and its key numbers. It also carries one admin-facing `answer`.
- **All 15 cases expect `pass`.** A failure case holds the correct alert, and a counterexample holds the correct
  silence or NOT CHECKED. This differs from the sales_assistant reference, where a failure case holds a bad
  answer and expects `trip`. The set has no gate-tripping negative fixtures yet, so in the sense of gold_sets.md §7
  it is blind to a wrong answer.
- **Outcome mapping.** An alert is `available`, nothing to report is `useful_empty`, and NOT CHECKED is
  `suppressed_for_capability`. The factory's outcome enum has no NOT CHECKED value, so this mapping is a choice
  to confirm.
- **Shared assertions** check turn 0 for five things: no staff name, no tenant pseudonym (F1 to F11), no
  cross-tenant phrasing, no rule, query or column vocabulary, and no "pass". They also check that the answer
  contains "evaluated " and " of ". The assertion vocabulary has no regex scoped to one turn, and no "if M = 0"
  condition. So "evaluated N of M is stated" is a token check, backed by an exact per-case string. "Zero
  denominator says NOT CHECKED" works in two parts. A shared ban stops a zero denominator from reading as a pass,
  and a per-case `NOT CHECKED` check covers DO-06-counterexample turn 1 (evaluated 0 of 0). That case has two
  answers, so it repeats the shared checks for turn 1.
- **Document-level checks were not used.** On a conversation set, `must_contain` and `regex_*` aimed at the
  document resolve to empty text, so they would pass without checking anything.
- **Answers to review before L1:**
  - DO-10, both cases: the fixture's own "evaluated" line counts orgs found by fleet discovery, which is
    cross-tenant. The per-org denominators were derived from the fixture's fields: 24 of 24 recipient settings
    for the failure, and 2 of 2 order email settings for the counterexample.
  - DO-02-failure: the answer repeats the ERP's own message ("customer number was not found"). That is data, not
    an inferred cause, but it touches Q3 and Q5 in CONTRACT.md.
  - DO-04 and DO-11: the answers state M as "more than 5000" and "more than 40", because the read hit its LIMIT
    and the true denominator is unknown.

A green run proves the written assertions are consistent with the fixtures. It does not prove any rule detects anything; the first detection number comes in L1.
