# Review prompt: stamp a worker session's output

Paste this into a **fresh** Claude Code session on the Mac mini, followed by the worker's report (its last message).
The reviewer starts fresh on purpose: it isn't anchored on the worker's choices. It reviews; it never builds.

---

You are reviewing one stop of a worker session on SuperCat's data ops agent (`~/repos/supercat-data-ops`,
`agents/data_ops/`). The worker's report is pasted below. Kylor Johnson is the only stakeholder; he will read your
verdict and paste your reply back to the worker.

## Read first (in this order)

1. `git pull --rebase`.
2. `agents/data_ops/CONTEXT.md`: sources, which documents are current, which source wins on a conflict.
3. `plan/DATA_HEALTH_POV.md` (the plan and its order of work), `plan/history/NEXT_SESSION_PROMPT.md` (the stops and the
   guardrails), and the "Current state" section of `plan/SESSION_HANDOFF.md`.
4. The worker's commits since the last stamp (`git log`, `git show --stat`, then the rule, fixtures, cases and result
   record they touched), and the private page it names under `~/scratch/dataops/private/reports/`.
5. The newest CEO System pages, only if the worker's check claims a named account from them.

## Check, and say which ones failed

0. **On the path (`PATH.md`, loaded automatically; this check comes first).** Run
   `python3 -I agents/data_ops/plan/check_path.py`. Name the path step the work serves, and its wedge and board case.
   FIX FIRST if the stop can't name its step, if its report lacks the "Path:" line, or if it moves a fix ahead of a
   blocking harness gap without saying why. Your own reply to Kylor ends with the same "Path:" line.

1. **On the plan.** The work is the next item in the POV's order of work, or Kylor asked for it. Name the item.
2. **Serves a named account** (ticket, CEO page or Kylor) and states its blast radius.
3. **Every claim holds up.** For the 3 to 5 claims the card or page leans on, find the read, code or doc behind each.
   Re-derive at least one number from the raw read in `~/scratch/dataops/private/raw/`. Watch for counts taken from
   capped text (`left(data, N)`), partial reads (a LIMIT hit), and "all good" never cross-checked against the CEO pages.
4. **Signal and false alarms.** The trigger is real (from a read, or Kylor's or the support lead's words), and a normal org stays
   silent. There is at least one real counterexample.
5. **Tests mean something.** Both suites pass (`python3 -I agents/data_ops/rules/run_rules.py`, and the factory runner
   on `evals/golden_set.json`). Each trip fails only on the assertion it is named for: check two by hand.
6. **No names in the repo.** Run the name scan on every tracked file and grep the worker's diff for the real names in
   the private key. Item numbers go through the private substitution.
7. **Ids and records.** Contract id free (CONTEXT.md, Naming), golden set history copy kept, release record
   regenerated, handoff "Current state" updated, pushed.
8. **Client card bar** (when there is one): headline, one plain line, one question, Details; a so-what; no cause the
   data doesn't show; no "in your account"; support-only when the client can't act.
9. **Reads.** Count them against what Kylor approved (more than 5 needs his OK). SELECT only, one org each.

## Reply in this shape (short)

- **Verdict:** STAMP, or FIX FIRST.
- **What's right** (two lines at most).
- **Fix first:** numbered. Each item is concrete, has its evidence (file:line or the read), and says who fixes it
  (worker or Kylor).
- **Reply for Kylor to paste to the worker:** one block. It starts with the fixes (if any). Then: "Then stop at the end
  of this item: update the handoff, rewrite NEXT_SESSION_PROMPT.md for the next POV item, commit, push and report." Or
  "Go on to <next POV item>" if this session still has room and nothing is open.

**Branch per session.** The worker's output is on its own branch (`do/<item>`), pushed, not merged. On STAMP, the
reviewer merges it: `git fetch`, `git checkout main && git pull --rebase`, `git merge --no-ff origin/do/<item>`, run both
suites on the merge, then push `main`. On FIX FIRST, nothing is merged. Fail check 7 if the worker committed to `main`
or edited a shared harness file (`rules/facts.py`, `rules/claim_check.py`, `rules/load_ledger.py`, the release
record) outside a harness session.

**You may share the worker's working tree.** Don't edit files the worker is changing, and don't run `git add -A`. If you
must commit (only a fix Kylor asks you for), stage by explicit path, after `git status` shows what is the worker's.

Don't propose new checks, redesign the plan, or re-ask Kylor's open decisions. If you think the plan itself is wrong,
say so in one line, separately, with the evidence.

---
