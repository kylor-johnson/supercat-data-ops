# Session handoff: current state only

The old handoff (its log, links, setup, standing rules and traps) is `plan/history/SESSION_HANDOFF_LOG.md`: history,
not orders. Standing rules are in `AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-11-18: paused for a process review; a fresh orchestrator takes over after it)

**Kylor's decisions today:** pause the page work; run a process review in a fresh session (it writes
`plan/PROCESS_REVIEW_PLAN.md`, plan only); this orchestrator reviews that plan and writes the prompt for a fresh
orchestrator, who applies it and then finishes the pages. Yes to HelpScout, HubSpot and subscription reads for the six
clients (read-only, one client at a time); only L1's have been run. One page first (L1), which he read: "it looks
fine", but "too in the weeds". He has not frozen it as a page he would send.

**Where the work is:** branch `do/import-account` at this commit's parent `4b7b26629` (pushed, not merged), worktree
`~/repos/supercat-data-ops-import-account`. Main is untouched since `f86be8ada`.
- **v0.6, three builder and verifier rounds** (verifier branches `do/import-account-verify-6`, `-7`, `-8`, pushed and
  folded in): 0 of 6, then 3 of 6, then 4 of 6 (L3 to L6). Stopped at three rounds as ruled. Each pass found a new,
  deeper condition (L1's stuck-order fix was wrong three times, one step further each time), and a verified page was
  still not readable to Kylor. Every ruling is in `plan/tasks/IMPORT_ACCOUNT.md`.
- **v0.7, L1 only** (`f826612ed`, `4b7b26629`): Kylor's calls of 2026-11-18 (task note, "v0.7"; LOCKED 53): issue
  first, numbered fix, Confirm for pictures and stories with drawn reply boxes, "Manual import" and "Live" for "sent
  by hand" and "set at setup", inventory extras never flagged, an open ticket named on its row. L2 to L6 still render
  as v0.6 (`V07_PAGES = ("L1",)`). Not verified: a reading sample.
- **Open on the pages:** L2 has no Sales Portal (its line comes off; check subscriptions before listing a file, but
  plans are named by tier, so a tier-to-product table is needed); L2's picture sync is started by the products
  import, not by hand; "Live" is not built (first needed on L3); the five other clients' ticket, HubSpot and
  subscription reads; the eighth pass's nine notes (`evals/VERIFY_2026-11-18a.md`).
- **Cost, against the 150k to 350k a round stated on 2026-11-17:** the builder about 900k tokens in all, each
  verifier 370k to 480k.

**Next, in order:** (1) the process review's plan; (2) Kylor freezes the page he would send; (3) a fresh orchestrator
applies the plan and rolls the L1 pattern to the other five. Not updated by this session: `PATH.md`.

## Current state (2026-11-17, end of day: a fresh orchestrator takes over)

**Kylor's decisions today:** a fresh orchestrator takes over from here and runs the builder and verifier rounds
itself (his answer, 2026-11-17, to "should I start and manage the builder and verifier sessions myself": "spin up a
fresh orchestrator ... to take over from here"); Kylor sees a step only when it is finished, with a list of every
ruling made, which he can overrule. Cost stated to him: about 150k to 350k tokens per builder-plus-verifier round.
Yes to the 7 reads in `IMPORT_ACCOUNT.md` (v0.6 section). Yes to the 93-client fleet line (279 count-only reads, design
in `evals/FLEET_LINE_DESIGN.md` on the branch) **after** v0.6 passes a verifier and he has re-graded.

**Where the work is:** branch `do/import-account` at `723856d66` (v0.5, not merged), worktree
`~/repos/supercat-data-ops-import-account`. The fifth verifier found all six pages right
(`do/import-account-verify-5` at `b22a448df`, not merged; private `reports/VERIFY_2026-11-17d_private.md`). Kylor read
the pages and they are not sendable: **LOCKED 52** (files judged against their own rhythm; status words Up to date,
Needs attention, Confirm, Set at setup, Not set up; attention first; rows in the client's words with a stop-it-again
fix) and the task note's "Kylor on the six pages (2026-11-17), and v0.6" section, where the orchestrator settled L1's
customer, L2's Warehouse setting and L4's related item from saved reads, server code and SuperCat's build notes.

**Next, in order:**
1. Start a builder (a subagent with its own worktree, or the existing worktree) on v0.6: the task note section and
   LOCKED 52; it folds `do/import-account-verify-5` in first, runs the 7 reads through `rules/read_guard.py`, rebuilds
   the private page, runs every gate. The orchestrator re-runs the gates itself (rule output, golden set plain and
   `--strict`, path gate, name scan `--all` with pipefail reading its last line, and a hand grep of the diff for client,
   customer, rep and staff names: the name scan misses customer names and exporter paths).
2. A fresh verifier (`plan/VERIFIER_PROMPT.md`) on all six pages; builder fixes; repeat until six of six. Rule on
   what verifiers leave open, in the task note, without asking Kylor anything the repo, saved reads or server code
   can settle (`git show` only on company repos; client build notes are in the iCloud `SuperCat_Simple_Final`
   implementation folders).
3. Kylor re-grades the private page on two questions (would the reader understand and know what to do; send or not).
4. Reviewer, squash-merge, delete every branch and worktree, update PATH, this file and LOCKED.
5. The fleet line (item 7), then full pages for the clients it picks, including two FTP-only clients.

Watch for drift: every round must move a line on the import account (ORCHESTRATOR_PROMPT 4b, question 0). Five
verifier rounds on wording is the limit of what more rounds on the same six buys; after v0.6, breadth comes next.

## Current state (2026-11-13, end of day: audit fine per Kylor; the builder is next)

**Nothing is in progress.** Main at the commit that adds this line is the whole state: one branch (`main`), one
worktree, no builder or verifier session open. Every task note carries a dated status line; only `IMPORT_ACCOUNT.md` is
open, and it is not started (held until the audit reports). LOCKED ends at 51.

Waiting on Kylor, not started by anyone: his word on the L1 dry run (private
`reports/import_account_dryrun_L1_2026-11-13.html`, a design, not built output); yes or no to the product-names read;
whether to rewrite history to drop two client names in `ee964533e` (masked on main in `dec9f37dd`); the builder paste,
held. After the audit: fold its findings into `IMPORT_ACCOUNT.md`, then the builder.

## Current state (2026-11-13: re-grounded on Kylor's north star)

Kylor's north star is the top of `CHARTER.md` (his words). LOCKED 49: the lead output is one page per client that
accounts for every import both ways; cards are rows under it; the census picks the next checks. LOCKED 50: `do/rerun`
plus `do/rerun-verify` squash-merged (`877a96f6f`; the commits holding a real customer code stay off main); the census
finished and squash-merged (`7923d1189`) with the two counting calls; all three branches and worktrees deleted.
**NOW:** `plan/tasks/IMPORT_ACCOUNT.md`, waiting on Kylor's word on the L1 dry run (private
`reports/import_account_dryrun_L1_2026-11-13.html`) and his yes or no on the product-names read.

## Current state (2026-11-12: both Stop 2s in; verifier next)

**PLAIN_OUTPUT Stop 2** (`do/rerun` `f065cf9ec`, pushed, not merged): every card and note in three parts; the
plain-words gate; LOCKED 47(a)(b) built. Orchestrator re-ran every suite in a throwaway worktree: rule output 162/162,
golden set 428/428 plain and `--strict`, claim check 0 dropped, lint 0, path pass (`rules/test_ledger.py` fails to
import standalone under `-I` on main too: carried, not this branch). Orchestrator's wording findings sent back
(LOCKED 48: coverage counts to the proof, support notes in the third person, ERP by name; "Nobody was notified"
and the 855/857 vs 1 order count flagged for the verifier). **Next:** the builder's small fix and a "Rebuild" section
in the evidence record, then a fresh verifier from `plan/VERIFIER_PROMPT.md`, then Kylor grades on three questions.

**TICKET_CENSUS Stop 2** (`do/ticket-census` `ec0554aec`, pushed, not merged): 905 conversations, 224 set aside, 681
questions; data share 52.1% / 61.2% / 67.0% by LOCKED 47(d)'s bands (counts reconcile with
`census_counts.json`; the report's "21 voicemails" is 7 in the file, the total holds). Proposed J46 to J50. Held:
it needs its own verifier pass (LOCKED 45(c)) before Kylor sees the page; then the one question for him is whether
1.0 grows toward answering data questions (a charter change).

## Current state (2026-11-11, late: the rerun's reads done; Kylor's grades; two sessions next)

**The rerun's reads ran** on Kylor's yes (63 listed, `do/rerun` at `830023f6f`, not merged): 61 saved privately with
receipts, 2 NOT CHECKED (L2's import-log text read: connection closed; L5's sent-but-not-saved read: timed out), L2's
pictures read at its 40,000-row LIMIT. LOCKED 44 (inventory lines outside eCat quiet for every client) and three card
defects are built on the branch. **Kylor graded 16 of 23 and stopped: all "don't send"** ("this reads like only me and
the agent could understand"); his words are in the private `reports/rerun_grades_2026-11-11.md`. LOCKED 45: three
parts (what is wrong, why it matters, how to fix it), no internal words on cards or notes, correctness verified by a
fresh session before he grades. LOCKED 46: `COMMUNICATION.md` adopted; a full ticket census.

**NOW, two sessions in parallel:** a builder on `plan/tasks/PLAIN_OUTPUT.md` (on `do/rerun`), and a worker on
`plan/tasks/TICKET_CENSUS.md` (its own branch). **Then:** a fresh verifier on the rewritten output, Kylor's grades on
three questions, a fresh reviewer, merge `do/rerun` **squashed** (an earlier commit, `9198fc756`, holds one real
customer number in a test; it must not reach main), delete the branch.

**Carried:** compare inventory's what-loaded count against the previous run (LOCKED 44's 10% drop has nothing to compare
to without a mark); Kylor's idea on L1's related-item line (did the item used to be a product? needs a read); the two
failed reads and L2's pictures were not re-run (a re-run needs his yes).

## Earlier state (2026-11-11: the follow-ups merged at `f58df36a4`; the rerun task note written)

**The follow-ups are stamped and merged** (`f58df36a4`, `plan/reviews/do-readable-followups_round1.md`): LOCKED 42 and 43 hold on the six clients' saved reads; 9 client cards became 7, each with one question and one fixed reply. On main: golden set 394/394 plain and `--strict`, rule output 155/155, claim check 286 / 0 dropped. Branch and worktree deleted. KNOWN_LIMITS rows 20 and 21 added by the reviewer.

**NOW:** `plan/tasks/RERUN.md`: three small fixes from the review first, then the reads on six clients (ceiling 76) **only on Kylor's yes**, then the grading page and his grades (`plan/GRADING_RUBRIC.md`, section for step 5). Nothing is graded; nothing has been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: the readable follow-ups at Stop 2, branch `do/readable-followups`, not reviewed)

**The follow-ups are built** on `do/readable-followups` (pushed, not merged, not reviewed): LOCKED 42 (no question about
L1, L2, L4 inventory lines outside eCat; L5's empty files a client card naming the client's Business Central partner)
and LOCKED 43 (one question and one reply from a fixed set on every client card, the next step for each reply in the
note; test orders their own held question), plus the task note's items 3 to 13. Golden set 394/394 plain and
`--strict` (v0.46), rule output 155/155, claim check 0 dropped, charter lint PASS with the one-question gate. 41 saved
answers changed, all logged (`evals/REGROUND_CHANGES.md`); 27 new cases. Evidence: `evals/EVIDENCE_2026-11-11_FOLLOWUPS.md`.
A reviewer can see the six clients' real output with `rules/run_live.py --saved-only` (`plan/REVIEW_PROMPT.md` check 4).

**NOW:** a fresh reviewer from `plan/REVIEW_PROMPT.md`. **Then:** the rerun's task note and reads, on Kylor's yes.

## Earlier state (2026-11-11: the mixed-state fix merged at `3f906beb1`; the follow-ups task note written)

**Step 5's first part is merged** (`b98cf8a78`, review rounds 1 to 3), and **the mixed-state confirm-once fix** (round 3's first next-step item) is stamped and merged at `3f906beb1` (`plan/reviews/do-mixed-state-card_round1.md`); the branch is deleted. On main: golden set 367/367 plain and `--strict`, rule output 145/145, claim check 266 outputs / 0 dropped.

**Kylor's two calls are LOCKED 42** (2026-11-11): no confirm-once question about inventory lines outside eCat for L1, L2 and L4 (edit class O); L5's empty files become a client card design (class P).

**LOCKED 43** (Kylor at the follow-ups' Stop 1): one question and one fixed reply on every client card; test orders become their own confirm-once question. **NOW:** the follow-ups are at Stop 2 on `do/readable-followups` (`eed9dc186`), waiting on a fresh reviewer; earlier: a fresh builder on `plan/tasks/READABLE_FOLLOWUPS.md` (branch `do/readable-followups`; seven items before the rerun, five that may wait). **Then:** the rerun's task note and `plan/GRADING_RUBRIC.md`, with the exact reads per client, on Kylor's yes. Nothing is graded; nothing has been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: step 5's readable findings merged at `b98cf8a78`; one follow-up fix on a branch, not reviewed)

**Step 5's first part, findings a person can read and confirm-once (`plan/tasks/READABLE_FINDINGS.md`, LOCKED 39 to
41), is merged at `b98cf8a78`** after three review rounds (`plan/reviews/do-readable-findings_round1.md` to
`_round3.md`; round 3 STAMP). On main at the merge: golden set 365/365 plain and `--strict`, rule output 144/144,
claim check 264 outputs / 0 dropped.

**On branch `do/mixed-state-card`, pushed, not reviewed, not merged:** round 3's first "fix in the next step" item,
made in the orchestrator's session on Kylor's word ("lets fix what the reviewer found now in this session"). When one
confirm-once card would cover a file type the client confirmed and one they haven't, CO1 asks only about the
unconfirmed one, lists the confirmed one as already confirmed, and holds its new customer codes for their own card
(`rules/confirm_once.py` `_decide`, `_question`). Two new cases, CO-L6-mixed and its wrong answer
CO-L6-mixed-asks-again (`evals/extract/readable_build_round3.py`); no saved answer changed. On the branch: golden set
367/367 plain and `--strict`, claim check 266 outputs / 0 dropped. It needs a fresh reviewer before merge.

**NOW:** a fresh reviewer for `do/mixed-state-card`; then a task note for the seven other items round 3's review
lists (plus known limits row 19 and a saved-reads-only entry point for the live runner); Kylor's two open calls
(whether a confirm-once question about a SuperCat-made file reaches L1, L2 and L4; whether L5's empty-files finding
becomes a client card); then the graded rerun's reads on six clients, on Kylor's yes. Nothing is graded; nothing has
been confirmed by a client; nothing reaches a client.

## Earlier state (2026-11-11: step 5's readable findings at review round 3, not merged)

**Step 5's first part, findings a person can read and confirm-once (`plan/tasks/READABLE_FINDINGS.md`, LOCKED 39 to
41), is built on `do/readable-findings` and waits on review round 3.** Not merged. Stop 1 (`plan/stops/readable-findings_stop1.md`)
was approved with Kylor's three answers (LOCKED 41). Stop 2 built confirm-once (CO1, `rules/confirm_once.py`, check
BC-DO-15; class M) and the five parts (`common.card5`; A1, CR1, OT6, FS1, EL1 and RV1; class N); ran the four count
reads LOCKED 41(c) allows (saved privately with receipts); put EL1 and CO1 in the live run; regenerated the release
record. Evidence: `evals/EVIDENCE_2026-11-10_READABLE.md`; private page `reports/readable_findings_stop2_2026-11-10.html`.
Review round 1 (FIX FIRST, `plan/reviews/do-readable-findings_round1.md`): one question per confirm-once card, and
L2's customers card gives the main reason only for the 112 it covers; fixed at `0339b3f19`. Review round 2 (FIX
FIRST, `_round2.md`): the follow-up codes card's support note said "no mark" when the pattern is confirmed; fixed in
the commit carrying this line. On the branch: golden set 365/365 plain and `--strict`. Every changed saved answer is
logged before and after in `evals/REGROUND_CHANGES.md`. **NOW:** a fresh reviewer, round 3. **Then:** merge, and the
graded rerun's reads (step 5) on Kylor's yes. Carried, not this round's: the "fix in the next step" items of rounds 1
and 2, known limits rows 14 to 19, and Kylor's two calls (whether confirm-once questions about files SuperCat's jobs
make reach those clients; whether L5's empty files become a client card).

## Earlier state (2026-11-10, night: step 4 merged at `046a38c79`)

**Step 4, every load of every file type, is done.** Review round 1 was FIX FIRST on one finding (ten of L1's per-load
lines credited SuperCat's pull job for loads before the job ran); the fix (EL1 v0.2, a `since` day on a data map line)
and round 2 were made in the orchestrator's session on Kylor's word, so round 2 is not an independent review
(`plan/reviews/do-every-load_round1.md`, `_round2.md`). On main: golden set 343/343 plain and `--strict`, rule output
133/133 (27 soft missed, 0 caught, 14 no rule), claim check 249 outputs / 0 dropped, context test 17 refusals, charter
lint 0, name scan clean. **NOW:** step 5. Before its reads: wire the every-load check into `rules/run_live.py`;
regenerate the release record (its SPEC doesn't list EL1). Two calls from Kylor on 2026-11-10 are now LOCKED 39 and 40 ("yes to both"), with
the task note `plan/tasks/READABLE_FINDINGS.md` written and not started: (1) a turned-away row isn't always a problem: an expected pattern is confirmed once, then the
agent watches what loaded (L6's sales data: about 55% of each file loads, for 3,367 of 3,477 customers; L4's daily
inventory warnings); (2) every finding written so a person can read it: what happened, what it means, fix it
yourself, or approve and we fix it, and what to change at the source or on our side. His page for (2) is private:
`reports/wireframe_today_2026-11-10.html`. Known limits row 13 added.

## Earlier state (2026-11-10, late: step 4 at Stop 2, not reviewed)

**Step 4 is built and pushed, not reviewed or merged:** branch `do/every-load` (`be80b12b1`, with the knowledge-base
fundamentals merged in at `9de810d78`). The orchestrator re-ran the suites on a local merge with main: golden set
341/341 plain and `--strict`, rule output 132/132 (27 soft missed), claim check 248 / 0 dropped, read guard 26 reads
declared, path gate and charter lint pass, name scan 563 files and the branch's commit messages clean. Live reads
for step 4: 26 of the 30 Kylor allowed (LOCKED 37); three inbound-email reads were refused by the database
("permission denied"). New: every client's data map (both ways, schedules from the deploy repos), EL1 one line per
load of every file type, `FUNDAMENTALS.md` and `evals/KB_CLAIMS.md` (138 knowledge-base claims checked against code),
IMPORT_BEHAVIOR for every type, the null file as a finding (LOCKED 35). **Next:** a fresh orchestrator audits the
whole day's work, then sends a fresh reviewer from `plan/REVIEW_PROMPT.md` on `do/every-load`. Private addendum:
`ORCHESTRATOR_ADDENDUM_2026-11-10b.md`.

## Earlier state (2026-11-10, step 3 merged at `5611595`)

**Step 3, the client context record, is done.** Stamped in review round 3 and merged `--no-ff` at `5611595` (rounds in
`plan/reviews/do-context-record_round1..3.md`). Six records (L1 to L6), 62 sourced lines, loader `rules/context_record.py`;
A1 v0.7, FS1 v0.3 and OW1 v0.5 read it. On the saved Nov 6 reads it clears the three known false alarms and adds none
(built and checked, not validated: nobody has graded). On main: golden set 282/282 plain and `--strict`, rule output
103/103 (29 soft missed, 0 caught, 14 no rule), claim check 214 outputs / 0 dropped, charter lint 0, name scan clean.
LOCKED 34 to 36 added today (Kylor's Stop 1 answers; the null products file; every importer file type in scope).
Charter and PATH re-led by the CEO's four stages (`5cc9cec`). Known limits rows 4 to 7 added. **NOW:** step 4,
`plan/tasks/EVERY_LOAD.md` (written ahead; carries every open "fix in the next step" item from the step 3 reviews by
reference). The Notion working doc is being rebuilt from a private prompt (`notion_rebuild_prompt_2026-11-10.md`).

## Earlier state (2026-11-10, hardening merged at `818cd04`)

**Hardening is done.** Stamped in review round 7 and merged `--no-ff` at `818cd04` after seven rounds (rounds 5 to 7
under the three-way review, LOCKED 29). On main: golden set 259/259 plain and `--strict`, rule output 93/93 (27 soft
missed, 0 caught, 6 no rule), claim check 183 outputs / 0 dropped, charter lint 0 hits, name scan `--all` 0 hits. The
live run (`do/live-run`) was merged earlier (`40f4223`). Known limits: `plan/KNOWN_LIMITS.md`. With Kylor's yes, one
commit subject on the branch was rewritten before the merge to drop a client name (old tip `db2bad9`, new `c1738b0`,
trees identical). The ticket sweep (step 2) is done, private. **NOW:** step 3, `plan/tasks/CONTEXT_RECORD.md`, under
LOCKED 30 to 33. A fresh orchestrator picks up from the private addendum `ORCHESTRATOR_ADDENDUM_2026-11-10.md`.

## Earlier state (2026-11-10, before the merge)
 (2026-11-10, review round 5's fixes, branch `do/harden`, not merged)

**Review round 5's fixes (2026-11-10).** L2's refusal card counts every order the ERP refused on the client's own data
on its latest try: ship-to not on file, customer on credit hold, invalid promo code: 3 orders, $66,596.00, each ERP
answer under Details (A1 v0.6). The 5 "PO# Already Exists" orders ($29,173.23) stay support-only, and the run record
and note say the ERP may already hold them. L4's clean inventory line says two files took turns until October 14 and
one file has loaded since October 15, not "the same file each time" (OW1 v0.4). The name scan is case-insensitive,
catches names inside paths, scans every tracked file with `--all`, and has its own test. Golden set v0.34 (HD cases
rebuilt, 40 in all; edits in `evals/REGROUND_CHANGES.md`); the release record names A1 v0.6.

**LOCKED 27 and 28 (2026-11-10).** An order the client's ERP refused on the client's own data is a client card design
that only Kylor reads, plus its support note; SuperCat's own check before sending and a refusal before go-live are not
(go-live is NOT CHECKED until the context record gives the date). The three order cases' saved answers (F44 failed,
F48, MS-S4b) carry the "Not in your ERP" line, and F48's drops "Everything else is fine" (golden set v0.33, class
"item 28"). They closed the two questions raised at Stop 2 (BC-DO-01-L5-mixed's hand answer, and the three cases' rule
output gaining the "Not in your ERP" line); nothing is open for Kylor from this step.

**Hardening from the first live run (main track step 2), built.** Three shared rules: a capped read names the dates it
covered (`load_ledger.coverage`, `common.cover_line`; FS1 and the pictures check say NOT CHECKED on a capped read); a
failed sentence drops only itself (A1 and CR1 keep the finding for support; `common.finish` names each dropped
sentence and its rule; the order check's line and note account for every order not in the ERP, each class with
count and dollars and any gap between the reads named; the log's own quoted words are not judged as our claims, one
quoted span at a time, and an unpaired quote blanks nothing; kept every/only/none sentences are listed on the run
record; a run-record line is never cut inside a quoted log message, and several messages are counted, not called
"that message": each single message counts once per order, and a tie at the top is said); every run record names
its commit
and whether the tree had changed, untracked .py included (`common.code_version`). The eight mistakes are fixed, each a golden case with its
opposite (golden set v0.32, then 34 HD-* cases with LOCKED 27, `evals/extract/harden_build.py`; no existing expectation changed).
Review items: RV1's tie sort is stable; the org-id lookup's shape is `read_guard.ORG_ID_LOOKUP_SQL` (shortname, LIMIT 2).
Evidence record: `evals/EVIDENCE_2026-11-06_HARDEN.md`. Private page: `reports/harden_2026-11-06.html` (each client's
run record before and after, from the saved reads; no new reads).

**Suites:** rule output 93/93 (27 soft misses, unchanged); golden set 259/259 plain and --strict (40 HD-* cases);
claim check 183 outputs, 0 dropped; 66 claim cases; charter lint 0 hits; read guard, foundation, live run, harden,
outputs, path gate, name scan test PASS. Name scan over every tracked file: 1 hit, in an orchestrator review file on
main (reported to the orchestrator).

**Deferred, written down (review rounds 3 and 4):** two quote escapes remain in the claim check: two stray quotes
that pair up hide our words between them, and a claim written entirely inside quotes passes. Neither occurred on real
output (867 typed claims in the four live runs). The proper fix is to mark the log's words where each note is built
instead of guessing from quote marks; it waits for its own item.

**Next:** review round 6; then step 3, the client context record (`plan/tasks/CONTEXT_RECORD.md`).

## Earlier state (2026-11-06, the live run at Stop 2, branch `do/live-run`, not merged)

**The live run of Skills 1 to 5 ran on four clients (L1 to L4), read-only, 40 of 40 database reads.** The runner
(`rules/run_live.py`) covers all nine checks and writes one run record per client to the private runs folder; its test
(`rules/test_live_run.py`) runs on a scrubbed frozen copy of L3's reads and is part of `run_rules.py`. Evidence record:
`evals/EVIDENCE_2026-11-06_LIVE_RUN.md` (Graded: none yet). The private page is `reports/live_run_2026-11-06.html`.
Suites unchanged plus the live-run test: rule output 68/68, golden set 219/219 (and --strict), path gate PASS.

**Next:** Kylor grades on the private page; Stop 3 freezes each "wrong" or "useless" into a golden case with its
opposite (eight proposed tests are listed in the evidence record), then a fresh reviewer.

## Earlier state (2026-11-06, after main track step 1 merged)

**Main track step 1 is merged** (`78da933`, stamped in review round 2; reviews in `plan/reviews/`). Every support note and
run-record line carries its check's not-checked lines (21 notes without one went to 0; the lint gates it); the
every/only/none rule blocks on the order-push check, and 75 sentences on other typed checks are recorded, never passed;
F22's failed tries are named for support on typed facts; the agent's name and Operations promises are banned on
client cards; the order headlines, count lines and tails say "orders that reached SuperCat" (LOCKED 17, 19, 21); two ids
renamed (order email = BC-DO-12, same order twice = BC-DO-10). Edit classes F to I added (LOCKED 17 to 22). One live
read: nobody is set to receive F22's NetSuite error emails today (telling anyone is Kylor's open call).

**Suites on `main`:** rule output 68/68, 27 soft misses, 0 caught, 6 no rule; golden set 219/219 plain and --strict;
claim check 138 outputs, 879 parts, 0 dropped; charter lint 0 hits; guard (21 reads), foundation, outputs, path gate PASS.

**Next:** the second track, Skill 10 (task note `plan/tasks/MAP_EXPORT.md`, to be written by the orchestrator); then main
track step 2, the intent record.

## Earlier state (2026-11-06, after the re-grounding fix)

**The re-grounding fix is merged** (`8568e5a`, stamped by a fresh reviewer in round 2; task note `plan/tasks/REGROUND_FIX.md`,
built to `plan/LOCKED.md`). What it did:
- **Loop checks:** `plan/check_path.py` refuses a task note without a "Who reads it" table; the charter lint
  (`evals/charter_lint.py`) runs in `rules/run_rules.py` and in the Mac check: 201 hits on the old set, 0 now, a gate.
- **The run record is the product:** `rules/common.py` `finish()` gives every run its line, clean or not, and writes
  only that line for a clean run; all three runners call it; the golden set asserts it on every right answer.
- **Golden set v0.30:** reclassified under LOCKED item 9's classes only, every edit in `evals/REGROUND_CHANGES.md`;
  every wrong answer still trips on its own assertions. Re-scored in `evals/BASELINE_v4.md` (board's five: 1 caught,
  1 partly, 0 can't-see lines built, 5 not built; all fixture evidence).
- **Docs:** `READ_FIRST.md` new; `CLAUDE.md` loads the charter, the path and it; the pre-charter docs moved to
  `plan/history/` with a line each; `PATH.md` section 3 rewritten by skill with one NOW.

**Next:** the main track's next worker: `plan/tasks/NOT_CHECKED.md` (not started). The Mac check expects the numbers
below. The private engineering ticket drafts are written (`plan/LOCKED.md` item 12); when they go is Kylor's call.

**Suites on `main`:** rule output PASS 68/68 with 40 soft misses over 15 cases, 0 now caught, 6 cases with no
rule; golden set 219/219 and 219/219 under `--strict`; claim check 124 outputs, 0 dropped; charter lint 0 hits; read
guard, foundation and output tests, path gate PASS.

**Kylor's open decisions (tracked; never asked):** ERP read access; when the engineering drafts go; who verifies
F22's NetSuite export; whether to tell engineering that Hold for Confirmation orders and Quotes land in NetSuite
as Sales Orders.
