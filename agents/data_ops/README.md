# Data ops agent

Tells a customer's admin, each morning, whether data they sent actually landed. It is modelled on
Felix (`agents/sales_assistant/` in agent-factory), and its runtime is Rails (supercat_server).

**Current state: L0, foundation.** A tested definition and test set. No running agent yet.

| What | Where | State |
| --- | --- | --- |
| Job definition (the eight-slot lock, two objectives, scope) | `OVERVIEW.md` | Written |
| What it may and may never say | `CONTRACT.md` | Written; open questions listed inside |
| Test set | `evals/golden_set.json` | PASS 52/52, exit 0 (`evals/RESULT_v0.7.md`) |
| Frozen test data, de-identified | `evals/fixtures/`, built by `evals/extract/` | 8 cases built from active customers; 5 NOT CHECKED |
| Baseline (what existing warnings catch today) | `evals/BASELINE.md` | 2 of 7 |
| Open facts and access items | `evals/QUESTIONS_for_Brent.md` | Leftovers only |
| Release record | `releases/data-ops-v0.yaml` | Valid; pins supercat_server 69181e6, agent-factory 762c84c, 24 files |
| Detection rules | `rules/`, `rules/RULES.md` | L1 started: A1 v0.2, A2 v0.2, A3 v0.1, RV1 v0.1, PASS 8/8 on fixtures |
| Update for the exec team | `plan/ORDER_LANDING_MEMO.md`, `plan/TEAM_UPDATE.md` | Draft |
| Specs | `plan/SPEC_FILE_LANDING.md`, `plan/SPEC_A1_RESEND.md` | Draft |

Direction: a fixer under approval. The agent observes, proposes a fix, the person whose data it is
(the customer's admin; Kylor for now) approves, then it acts and verifies. One agent, two jobs.

Monitor core (read-only checks):
1. A1: an order that failed to reach the ERP and nobody resent it within 24 hours.
2. A2: a data file rejected whole, with no clean file within 24 hours.
3. RV1: files accepted with refused rows or warnings, as review items.

Order email with no recipient (A3) is an internal go-live check. File landing is the next capability.
No new rules (DO-04, DO-11, DO-13 are parked).

Older test sets and results are kept in `evals/history/`.

## Decisions, 27 Oct 2026

- Alert 3 stays order email. The DO-11 repeats are mostly allowed edits (answered from code and
  Postgres, `evals/QUESTIONS_for_Brent.md`); 91 orders at 5 customers reached the ERP twice, a reach
  no wider than order email's 4. DO-11 stays a later rule.
- Alert 1 counts only order types the customer's ERP accepts. "Must be Confirmed" refusals are a
  SuperCat setting (`skip_nonconfirmed_orders`), so they go to the internal config check.
- "Import landed" was tested as alert 3 and rejected: a full count found 2 active customers with a
  customer-used price level left unpriced. Onboarding-data coverage comes later.
- Reach is counted on the 94 active customers, not all 260 orgs. Drift review and the numbers:
  https://claude.ai/artifact/UMA8ZMtV5j3wfP3Ab3C81B
- After the live run (L1 review, https://claude.ai/artifact/6Wzw7maeFmyS6BkHcoxoQP): only a fatal
  import is an alert; files accepted with refused rows or warnings are review items to approve (RV1).
  A resubmitted order matters only when its order number changed (DO-11, next rule). A1 keeps 180
  days. The meaning lines stand. Drift edit 3 is in; edit 2 waits for the DO-13 rule; 4 and 6 are held.
  Full list: `rules/RULES.md`.
