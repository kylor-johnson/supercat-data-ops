# Data ops agent

Tells a customer's admin whether data they sent actually landed, and proposes fixes the admin
approves. It is modelled on Felix (`agents/sales_assistant/` in agent-factory), and its runtime is
Rails (supercat_server). Current state and next step: `plan/SESSION_HANDOFF.md`. Moving it into
agent-factory: `PORTING.md`.

**Current state:** checks built and run by hand on live data (read-only, private run records); no scheduler, no client surface. Details: `plan/SESSION_HANDOFF.md`.

| What | Where | State |
| --- | --- | --- |
| Job definition (the eight-slot lock, two objectives, scope) | `OVERVIEW.md` | Written |
| What it may and may never say | `CONTRACT.md` | Written; open questions listed inside |
| Test set | `evals/golden_set.json` | PASS 190/190 (60 pass, 130 trip), exit 0 (`evals/RESULT_v0.25.md`) |
| Frozen test data, de-identified | `evals/fixtures/`, built by `evals/extract/` | 15 cases built from active customers (order truth added 2 and 3 Nov 2026); 5 NOT CHECKED |
| Incidents and decision tests | `evals/incidents/` | F14 file landing (#15487), decision 1 tested |
| Baseline (what existing warnings catch today) | `evals/BASELINE.md` | 2 of 7 |
| Open facts and access items | `evals/QUESTIONS_for_Brent.md` | Leftovers only |
| Release record | `releases/data-ops-v0.yaml` | R1-R6 and C1-C3 (ADR 006); pins supercat_server 66c0651, agent-factory 2c175d8, 42 files, and supercat-4.0 db8affc under `upstreams` |
| Map onto Felix's parts | `plan/FELIX_PARTS_MAP.md` | Applied |
| Detection rules | `rules/`, `rules/RULES.md` | A1 v0.3, A2 v0.2, A3 v0.1, RV1 v0.1, OT6 v0.5, OT7 v0.4, OT1-L4 v0.4, FS1 v0.2, PX1 v0.1, OW1 v0.3, CR1 v0.2 (client cards in the wireframe layout, support-only cards, a note for support on each); PASS 49/49 on fixtures. OT6, OT7 and OT1-L4 run on `rules/templates.json` with `rules/banned_claims.json` checked on every sentence |
| Order truth (current work) | `plan/history/ORDER_TRUTH.md`, `plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`, `evals/FLEET_COUNT_2026-11-02.md` | Step 3 run on all twelve ticket-family orgs: harness inventory, test lines, two rules, six fixtures, 26 run records (private), fleet count done; engineering questions parked with answers from code and data |
| Update for the exec team | `plan/history/ORDER_LANDING_MEMO.md`, `plan/history/TEAM_UPDATE.md` | Draft |
| Specs | `plan/history/SPEC_FILE_LANDING.md`, `plan/history/SPEC_A1_RESEND.md` | Draft |
| File-landing check DO-14 (a file that shrinks the catalog) | `rules/RULES.md`, `evals/incidents/F14_DECISION1_TEST.md` | Review item with context; test pair built; not wired |

Direction: a fixer under approval. The agent observes, proposes a fix, the person whose data it is
(the customer's admin; Kylor for now) approves, then it acts and verifies. One agent, two jobs.

Monitor core (read-only checks):
1. A1: an order that failed to reach the ERP and nobody resent it within 24 hours.
2. A2: a data file rejected whole, with no clean file within 24 hours.
3. RV1: files accepted with refused rows or warnings, as review items.

Order email with no recipient (A3) is an internal go-live check. File landing is the next capability;
its first check is DO-14, a review item for the admin ("intended or missed?"), never an alert or a fix.
DO-04, DO-11 and DO-13 are parked.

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
