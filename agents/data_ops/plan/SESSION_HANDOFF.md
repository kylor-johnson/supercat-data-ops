# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-02, late: Kylor's Candidate 2 marks applied in code; Candidate 3 frozen; no model spend)

1. **Date and title.** 2026-12-02, Mac mini. Kylor marked Candidate 2 (32 rows, 25 notes; private
   `marks/candidate2_2026-12-02c3_2026-12-02.json`) and said: push back where needed; every fix wholesale, never one row.
2. **Where.** Branch `do/client-voice`, pushed, not merged. Tests: client voice 24/24, fixed wording 11/11; suites
   below. Name scan of the diff: no client names (one real item code in a docstring replaced).
3. **Orders: drafts or real? Verified live (read-only, 5 orders, 3 orgs).** Every "not saved" order was submitted: the
   server logged the Submit, the iPad's copy says submitted, no order exists in eCat under its number, its internal id or
   as a re-entered order for the customer. Renumbered edits (001 to 001-1) are followed by the internal id already
   (BC-DO-06). The warehouse order is saved, so submitted; Warehouse is required but assigned to 12 of 14 rep groups, and
   the rep's group is one of the 2 without it. Order Recovery is open to client admins (server `SharedOrderDraftRecoveries
   Controller`, `require_admin`; sidebar permission `org_admin`).
4. **Fixed in code for every client** (`fixed_wording.py`, `client_voice.actions`, `patterns.FACE_BANNED`): order heads
   say who stopped the order (the ERP turned it down / eCat held it back); not-saved orders name Order Recovery and the
   order number, no guessed cause; warehouse names the groups the iPad doesn't ask; quotes reworded (fixed now); the
   customer rows say eCat's rule (price list, full address, email, 60 characters); a hand file's fix warns that a
   re-sent file brings the old value back; "change it there, not in eCat" replaces "would be undone by it"; pictures say
   the images folder and what "already has" means, with an example; the unreadable picture drops "damaged"; refused
   picture names say renaming needs the pictures too; text cut short shows what reps see and miss; empty option lists
   and missing long descriptions (no "story", no "choices file"); a stopped Sales Portal file says Sales Portal, not the
   iPad (invoice_data.csv is "Portal Invoices"); "SuperCat finds out what sends this file" only for a file that stopped.
   Gold rows regenerated (private `make_v3.py`: 19 fixed, 2 by hand). The marking sheet shows each page's data date.
5. **Candidate 3 frozen** (no model): private `reports/candidate3_2026-12-02c4/`, sheet
   `mark_candidate3_2026-12-02c4.html` (`--only-new`): 42 rows, 32 changed since he marked them, 10 not read; 41
   re-worded in code since the checks ran (flagged). **Stale data:** every page is built from the November 19 reads.
   Two of his rows are already fixed by the client (L7's customer came in from November 25; L9's 3 customers on
   November 24). **Next action:** Kylor's call on fresh live reads before the next build (by hand through the Postgres
   MCP, about 12 reads a client, no model tokens), then the checks recalibrated on his marks before any model spend.
6-7. Unchanged (LOCKED 57 note; the round's question: would Kylor send it on one read).
8. **Reads.** 14 read-only Postgres reads (orgs 287, 302, 120, 76, 121: orders, drafts, customers, image names, order
   fields, import events); supercat_server read with `git show origin/master` only.
9. **Tokens today.** Marks gate 221k (of 300k); Candidate 2 969k (482k + 487k, each under its 500k cap); this wave 0.
10-11. Unchanged, plus field 5.
