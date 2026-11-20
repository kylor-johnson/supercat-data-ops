# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-11-19: the six are done; handed to a new orchestrator to widen to new clients)

1. **Date and title.** 2026-11-19. The six sample pages are closed under LOCKED 55 (one build, one check, one read,
   plus Kylor's Nov 19 notes applied as pattern-list lines). The work now widens to new clients. A new orchestrator
   takes over from here.
2. **Where.** Branch `do/import-account`, worktree `~/repos/supercat-data-ops-import-account`, at the commit that carries
   this block (pushed, not merged). Main is `f86be8ada`, untouched until a merge Kylor has seen. Today's commits, oldest
   first: `570971446` Step A, `c2d9ef4ff` v0.7 builder, `3f4df5a5a`, `c20d54ee5` pattern round, `bd09bc5c1` LOCKED 55 and
   name-scan cache, `ede3828f8` check 1, `e5207e9c6` fix pass, `825f19176` check 2, `f933f613b`, `c8ff16d72` length pass
   (client page split from a private support file), `107aeda36` fleet line, `5bdc2ebf7` plain-words pass.
3. **The frozen page.** None. Not a gate. Reference: "Kylor's wording calls" in `COMMUNICATION.md` (with "Plain words",
   Nov 19). Ask "Freeze any of these as the reference? (name the page, or no)" at the end of a page report; never wait
   on it.
4. **What he last said (2026-11-19).** "overall so much better"; "we HAVE to move on to other clients as we have been
   stuck testing these 5 clients for like a week"; the client page is client-facing only (no support sections); clients
   don't know admin terms; "On record" is for support; an iPad-created customer's order can't be stopped, so the agent
   flags it; related items ask one question; a lost order is confirm, check the ERP, recover.
5. **Next action (one).** (2026-11-20, orchestrator.) PLUMBING B to E done and Kylor read the pages: "in a really good spot". Head `5138aaccd` on do/import-account, pushed, not merged. Pages: private `runs/import_account_2026-11-20d/` (built `python3 -I rules/import_account.py --as-of 2026-11-19 --live ~/scratch/dataops/private/raw/live_2026-11-19/plumbing_b --codes L1,...,L14 --day <day> --out <dir>`). All gates pass (run_rules, golden 497/497 plain and --strict, path, name scan). Next: Kylor's nine rules in `tasks/PLUMBING.md`, last section, in three rounds, one builder at a time, the orchestrator reading every page before Kylor: (1) reply forms and wording, offline from saved reads (rules 1, 2, 3, 5, 6, 8, 9), about 300k; (2) the failing value and the FTP pictures folder, read-only (rules 4, 7a, 7b), about 250k; (3) website cross-check spike on L12, L13 and L10 (rule 7c), about 100k. Kylor said yes to going over budget for work that is right; the loop is what he will not accept (memory dataops-loop-not-spend). Known gaps: L6 email value and L13 option-group codes not shown yet (both in round 2/1). *2026-11-20, builder: round 1 (rules 1, 2, 3, 5, 6, 8, 9) built on do/import-account, pages `runs/import_account_2026-11-20e/`, not merged; what each rule does is in `tasks/PLUMBING.md`, "Round 1 built". L13's missing option codes now fill the codes box; L6's email value waits on round 2.* *2026-11-20, builder: round 2 (rules 4, 7a, 7b, with the orchestrator's nine items on the 11-20e pages) built on do/import-account, pages `runs/import_account_2026-11-20f/` (the round 1 command plus `--ftp` and `--pictures`), not merged; what each rule does is in `tasks/PLUMBING.md`, "Round 2 built". L6's email value and L13's option-group codes are on the face; L7's and L13's pictures rows no longer say the products file names none (it names every one). Next: the orchestrator reads the 11-20f pages, then round 3 (rule 7c) on Kylor's yes.* *2026-11-20, orchestrator: read the 11-20f pages, four general fixes with gates (PLUMBING, "Orchestrator read of the 11-20f pages"), pages `runs/import_account_2026-11-20g/`, merged to main on Kylor's word. Next: Kylor reads the 11-20g pages; rule 7c waits on his yes to reading L13's storefront data and a client site whose picture names follow item codes.*
6. **LOCKED items it may touch.** 44, 45, 47, 49 (dated line 2026-11-18: the client page carries no support section),
   52, 53 (53(c) amended 2026-11-19), 54, 55. No new item without Kylor's yes.
7. **The round's one review question.** On each new client's draft page: can the client's admin act on every visible
   line without an admin term, within the 250-word face budget, with every support-only line in the support file?
8. **Reads he allowed and not yet run.** The page reads for his eight clients (2026-11-19, private
   `reports/eight_clients_2026-11-19.md`), one org per read through `rules/read_guard.py`. Proposed, waiting on his yes: who
   L1's one error-email recipient is (decides whether eCat's export error email reaches the client).
9. **Rounds and tokens.** Step 5b about 1.81M (over the 1.4M to 1.65M stated). Length pass and fleet line about 470k
   (450k stated). Plain-words pass about 230k (250k stated). Budget for the eight drafts: state it before the builder
   starts; one build, no check; stop at the cap.
10. **Still open, carried (not another round on the six).** The 250-word face test fails on L1 (508), L2 (614), L4
    (433) and L5 (426); L3 and L6 pass. The cuts come from the pattern list as the new clients are built (the long fix
    steps and setting lines), not from a pass on the six. Also carried: L1's error-email line rests on code and a
    saved count, recipient unread; L2's Warehouse step rests on the edit screen's code; KNOWN_LIMITS 21, 24 to 26;
    lead-ins not patterns. Future agent actions (after the writes decision): clean up a removed product's related
    items for the client.
11. **His open decisions.** `PATH.md` §3. His eight clients are chosen (field 8). The fleet line (private
    `reports/fleet_line_2026-11-18.md`): 31 all flowing, 32 need a look, 30
    quiet in 90 days; platform lines: portal invoices refused at 34 clients on Sept 11 to 13, products at 3 on Sept 10).
    Merge of `do/import-account` to main after he has seen the pages.
