# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-11-30, late: gold rows v2 accepted; next, review this work, then build the writer)

1. **Date and title.** 2026-11-30. Kylor read the 11-25b pages ("still too confusing and nuanced"); the orchestrator
   compared Felix on every branch, he said yes to a model writing rows with a cold reader (LOCKED 57), gold rows were
   written, he read them ("so much better") with one gap (where the file comes from decides the fix) and one audit
   (two admins), v2 was built, and he said "cool". Treat v2 as the reference; any later marks of his update it.
2. **Where.** Branch `do/client-voice` (pushed), on `do/sender-wording` (pushed, unmerged), on main `d225d55`. Gates:
   rule output and charter lint pass, golden set 533/533, path gate pass. No generator code changed this session.
3. **The frozen page.** None. Reference: private `runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html`, source
   `private/gold_rows_src/rows_v2.py` (21 rows, one per kind of problem, with "Today" beside it and an avoid list;
   `build_gold_rows.py` renders it: run with plain `python3`, not `-I`, it imports rows_v2).
4. **What he last said (2026-11-30).** "cool", after v2; then: a fresh orchestrator reviews this work and continues.
5. **Next action (one).** Review, then build step 2 of `plan/tasks/CLIENT_VOICE.md`:
   a. **Review first** (you, not a subagent): re-check every fact on the 21 gold rows against the 11-25b data
      (`runs/import_account_2026-11-25b/L*.json` and its support file): amounts, dates, counts, each row's source line
      (the `sender` and `rhythm` fields), and every Admin Console claim against supercat_server (git show only).
      Re-read the Felix comparison in CLIENT_VOICE against agent-factory main and the server's Felix branches (all
      branches are fetched into `refs/remotes/all/*` in `~/scratch/dataops/agent-factory` and
      `~/scratch/dataops/supercat_server`; `git fetch origin '+refs/heads/*:refs/remotes/all/*'` refreshes them,
      config untouched). Fix what's wrong in rows_v2.py and say so in one line each.
   b. **Then the writer, generator-wide:** the build already makes each row's facts, values, links and choice actions;
      add a model pass that writes the face (head, source line, steps, choices) from those facts in the gold rows'
      voice, citing fact keys only (no typed figure, name or code), each choice keeping its action key. Checks in
      order: facts; never-say list; cold reader as both admins; Felix's six measures against the gold row of the same
      kind (average 0.8 or more, no zeros); one rewrite, then the build fails and names the row.
   c. **Open design call, decide it yourself and say why:** where the model runs. The repo has no model calls today.
      Options: an API script (needs a key; never in a file) or subagents in the session as writer and cold reader.
      Subagents need the cost stated to Kylor first (READ_FIRST "Bounds"); his budget for the whole build is about 0.6M.
   d. Rebuild the 14 pages, read them yourself as both admins, then give Kylor the path.
6. **LOCKED items it touched.** 57 (a) to (e), new with his yes; amends 54(c).
7. **The round's one review question.** Could a ten-year admin who never touched the setup, and a technical admin with
   their own feed, each say what's wrong, where it comes from, what to do and who does it, from each row's face?
8. **Reads he allowed and run.** None new against client orgs. Felix read on every branch (git show only).
9. **Rounds and tokens.** Orchestrator only; no subagents.
10. **Still open, carried.** The 11-25 block's list (history log). Plus: the promo code value isn't in the saved reads
    (a read to add); the 11-25b promo and warehouse rows offer a "your team" choice the Admin Console can't do (the
    writer's choices must come from what each actor can actually do); `check_this_mac.sh` hung past two minutes on
    11-30 (stopped, not diagnosed); our Felix copies in `review/felix/` predate Felix's Nov 12 to 17 rebuild (read
    from the repos, not those copies).
11. **His open decisions.** Merge `do/sender-wording` (fold into `do/client-voice` is fine); L14's portal; whether the
    old red-team rerun is still wanted (the cold reader covers it).
