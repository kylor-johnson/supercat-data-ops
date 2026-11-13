# Task note: the ticket census (what share of data questions could the agent answer?)

**Status (2026-11-13): Done: squash-merged `7923d1189` (LOCKED 50).** History, not orders.

Written 2026-11-11 by the orchestrator, from LOCKED 46(b). Not started. It runs alongside `PLAIN_OUTPUT.md`
(different session, no shared files). **No Postgres reads.** HelpScout in BigQuery, read-only.

Why: Kylor says about 90% of support and onboarding questions are data questions; the agent answers a few kinds of
order and customer question. The Nov 10 sweep (private `reports/ticket_sweep/TICKET_SWEEP_2026-11-10.md`) read only
the 70 tickets that matched pipe keywords, called about 45 of 439 "pipe", and set aside inventory display, settings,
carts and drafts, category codes and Sales Portal data as "not pipe". That narrow line is the question here.

Branch `do/ticket-census`, own worktree. Read `CHARTER.md` (the two ways in; "Where this is going"), `plan/LOCKED.md`
items 1 to 3, 5, 7, 30, 45, 46, `READ_FIRST.md`, `PATH.md`, `plan/SKILLS.md` sections 1 and 2 (the job matrix J1 to
J45 and the skills), `IMPORT_BEHAVIOR.md`, `CONTEXT.md` (the HelpScout row), `evals/BASELINE.md` (the query shape and
the connector's gaps), and the Nov 10 sweep above.

**Serves**
- Path step: the plan's input after LOCKED 30 step 5: which jobs the agent should do next, by real ticket counts.
- Skill or job: every job in `plan/SKILLS.md` section 1 (re-scored), and new jobs the tickets show.
- Harness gap: context (what clients actually ask) and the second way in (someone brings the error; the note answers it).
- Wedge: 06 catalog QA and governance; 05 change propagation; 08 order integrity; data readiness.
- Board case or account: every client with a ticket in the window.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The census page: every ticket sorted, with real names and quotes | private page (Kylor) | "Private page: Kylor and the support lead" |
| `evals/TICKET_CENSUS_<date>.md`: counts by question type, no names | sessions | "Support doesn't have to dig" (Four results) |
| Proposed job-matrix changes (counts, new jobs) | sessions (orchestrator decides) | "Each check is a skill: the unit of work" |

## 1. What to do

1. **Every ticket, not a sample:** all HelpScout conversations in the last 180 days (about 900 by the Nov 10 rate),
   minus spam and automated mail (say how many and why). Read each one's first customer message and the staff reply
   that settled it. Batch the reads; record each query and its row count.
2. **Sort each ticket on four questions:**
   - What was asked, in one line, and its type. Build the types from the tickets, not from our skills; expect
     things like: missing or wrong on the iPad (product, picture, price, stock, customer); an import or file problem;
     an order that didn't arrive or arrived wrong; a setting (user group, price level, territory, SmartList, options);
     Sales Portal data; onboarding data build; how-to; login or app; billing; other.
   - Is it a data question: the answer is in the client's data or settings, not in how to use the app?
   - **Could the agent answer it**, and from what: (a) a read the agent has today; (b) a read we could add from
     Postgres or the import log (name the table or log); (c) only from the client's ERP or files we don't have;
     (d) not a data question. Say Verified (a read or server code names it) or Inferred.
   - Who fixes it: the client, SuperCat support, or engineering.
3. **A desk test of the second way in:** for 15 data tickets across the top types, write what the agent's support note
   would have said, from server code and the saved reads only (`raw/live_*`), in `COMMUNICATION.md`'s three parts.
   Where it would need a live read, name the read and stop: list those reads for Kylor's yes; run none.
4. **The numbers:** share of tickets that are data questions; of those, the share answerable from (a), (b), (c);
   the top ten types by count, each with its job in `plan/SKILLS.md` (or "new job") and the read it needs.
5. Check onboarding questions too: tickets from orgs in onboarding during the window (the CEO Onboarding Reality page
   names them), counted apart.

## 2. Stops

- **Stop 1:** the query plan and the types, tried on 50 tickets; report in 5 lines. The orchestrator checks the types
  against the tickets.
- **Stop 2:** the full census, the private page, the repo summary without names, the desk test, the proposed
  job-matrix changes. Every number on the page re-derivable from the saved query results.
- Read-only; BigQuery SELECT only; no ticket touched or replied to; nothing to any client; no Postgres. Ticket text,
  names and emails stay under `~/scratch/dataops/private/`; name scan `--all` (not piped) and every commit message.
  End every report with "Path: step 5. Moved: … Not touched: …".
