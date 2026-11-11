# Review: do/mixed-state-card, round 1 (main track step 5, the mixed-state confirm-once card)

Reviewed 2026-11-11 from `plan/REVIEW_PROMPT.md` in a fresh session. Branch `do/mixed-state-card` at `ca38ba3db`, one
commit on main (`b98cf8a78`). It answers round 3's first "fix in the next step" item
(`plan/reviews/do-readable-findings_round3.md`), under `plan/tasks/READABLE_FINDINGS.md` section 2 and LOCKED 39 and
41. This is the first independent check; the orchestrator's session made the fix. No database reads. Company repos not
touched.

## Verdict: STAMP

## What's right

A card that covers a confirmed and an unconfirmed file type now asks only about the unconfirmed one. It lists the
confirmed one as already confirmed and holds that type's new codes for their own card, which fires once the first
question is answered. No saved answer, rule output, candidate or claim-check entry on main changed.

## Fix now

None.

## The five checks asked for

1. **The card in every mix of states.** I ran scratch copies of `evals/fixtures/CO-L6-mixed.json` through
   `run_rules.with_context` and CO1 (`common.finish`), once with this branch's rules and once with main's. The script
   is `states.py` in my scratch folder, outside the repo. For a third file type I added three "Related item: X not
   found" warnings to the copy's Products load.

   | State | Headline and the one question | "Already confirmed as expected" | Support note | Main's card |
   |---|---|---|---|---|
   | a. Inventory unconfirmed; Sales Data confirmed with a new code (the saved case) | Inventory only; "Is this expected?" | Sales Data | No mark for Inventory; Sales Data's pattern is confirmed, code CODE is held for its own card, don't ask again | Asked again about sales ("About 45% of your daily sales file is left out") |
   | b. Inventory and Products unconfirmed; Sales Data confirmed with a new code | Inventory headline; both files described; one question | Sales Data | No mark for Inventory, Products; Sales Data held line | Asked again about sales |
   | c. Inventory unconfirmed; Sales Data confirmed, CODE already on the mark | Inventory only | Sales Data | No mark for Inventory; no held line (nothing held) | Same as the branch |
   | d. Both confirmed; Sales Data has a new code | Codes card: "Your sales data file names customer codes eCat doesn't have"; "Are these customers closed accounts?" | Inventory | Sales Data's pattern is confirmed; this card asks only about CODE (the mark lists no codes) | Same as the branch |
   | e. Nothing confirmed | Sales headline, "Is this expected?", codes as "the one thing to check" | none | No mark for Sales Data, Inventory | Same as the branch |
   | f. Sales Data and Inventory confirmed; Products unconfirmed; Sales Data has a new code | Products only | Sales Data, Inventory | No mark for Products; Sales Data held line | Asked again about sales |

   - In every state, the headline and the question are about unconfirmed types only, or about the new codes only when
     every type is confirmed. No confirmed pattern is asked about again.
   - Main and the branch differ only in states a, b and f, the three that hold codes.
   - The run-record line follows the headline in each state.

2. **Byte-identical to main.** I compared main (`b98cf8a78`, in its own worktree) with the branch, using the script
   below, also in my scratch folder:
   - Golden set: 365 cases on main, 367 on the branch. None removed or changed; the two new ones are `CO-L6-mixed` and
     `CO-L6-mixed-asks-again`. Only `release_id` and `description` changed at the top.
   - Rule output: 144 to 145. None changed; the new one is `CO-L6-mixed`.
   - Candidates: 144 to 145 files. No file's bytes changed; the new one is `CO-L6-mixed.json`.
   - Claim check: 264 to 266 entries. Every entry on main is on the branch unchanged; the two new ones are
     `CO-L6-mixed`'s card and note.
   - `evals/history/golden_set.v0.44.json` is byte-identical to main's golden set (`cmp`). The only new fixture is
     `CO-L6-mixed.json`.
   - The saved right turn equals the rule's output (`candidates/CO-L6-mixed.json`) on all five fields.

   ```python
   # identical.py <main-root> <branch-root>
   import json, sys
   from pathlib import Path
   M, B = (Path(a) / "agents/data_ops/evals" for a in sys.argv[1:3])
   def j(p): return json.loads(p.read_text(encoding="utf-8"))
   def cmp_list(name, m, b, key):
       mi = {key(x): x for x in m}; bi = {key(x): x for x in b}
       diff = [k for k in mi if k in bi and json.dumps(mi[k], sort_keys=True) != json.dumps(bi[k], sort_keys=True)]
       print(f"{name}: main {len(mi)}, branch {len(bi)}; removed {sorted(set(mi)-set(bi))}; "
             f"new {sorted(set(bi)-set(mi))}; changed {diff}")
   main_g, branch_g = j(M / "golden_set.json"), j(B / "golden_set.json")
   cmp_list("golden_set cases", main_g["cases"], branch_g["cases"], lambda c: c["id"])
   main_r, branch_r = j(M / "rules_run/golden_set.rules.json"), j(B / "rules_run/golden_set.rules.json")
   cmp_list("rule output cases", main_r["cases"], branch_r["cases"], lambda c: c["id"])
   cm = {p.name: p.read_bytes() for p in (M / "rules_run/candidates").glob("*")}
   cb = {p.name: p.read_bytes() for p in (B / "rules_run/candidates").glob("*")}
   print("candidates changed:", [n for n in cm if n in cb and cm[n] != cb[n]], "new:", sorted(set(cb) - set(cm)))
   main_k, branch_k = j(M / "rules_run/claim_check.json"), j(B / "rules_run/claim_check.json")
   ms, bs = [json.dumps(x, sort_keys=True) for x in main_k], {json.dumps(x, sort_keys=True) for x in branch_k}
   print("claim check: every main entry unchanged:", all(s in bs for s in ms), len(main_k), "->", len(branch_k))
   ```

3. **The held codes get their own card.** I added an Inventory mark to my copy (state d): a codes card for Sales
   Data's CODE, with one question ("Are these customers closed accounts?"). It doesn't ask about the pattern again. I
   then added CODE to the Sales Data mark (state d2): `useful_empty` and a run-record line only, with no card and no
   note. Right.

4. **The wrong answer trips on its own assertions.** I ran the factory runner with `--json` on a scratch manifest
   holding the right case, the wrong answer, and the right case's assertions run on the card main's CO1 makes from
   the same fixture (that is, the fix reverted).
   - `CO-L6-mixed-asks-again` differs from the right answer in `answer` only: the headline line and the removed
     "Already confirmed as expected: Sales Data." line.
   - It fails exactly two of its 11 assertions:
     - the answer must contain "Already confirmed as expected: Sales Data.";
     - the answer must not contain "of your daily sales file is left out".
   - The 5 shared assertions and the other 4 case assertions pass.
   - It is saved text, so reverting the fix can't make it pass. It can't fail for another reason either: it is the
     right answer with only those two lines changed.
   - With the fix reverted, the rule's real output for `CO-L6-mixed` fails three assertions:
     - the same two;
     - "Your sales file of" and "Once you've answered the question above" in the same must-not list;
     - the note's "held for their own card".
   - So the rule-output suite would fail `CO-L6-mixed` on a revert.
   - The wrong answer's scenario says "main before this fix". It is a two-line cut of that card, not main's whole card,
     which also carried the sales lines and the codes line. That isn't wrong enough to matter: it trips on the
     headline, which is the fault.

5. **Name scan.** `--all`, not piped: 615 files, 0 hits. The commit message, scanned as a file: 0 hits.
   - I also grepped the commit's added lines and message against `private/org_names.json` and
     `private/fixture_orgs.md`, and for staff names.
   - Every hit was either a generic word (Note, Name) or text already on main's golden set: its description, which
     the commit extends, and the v0.44 history copy, which is byte-identical to main.
   - No new name.

## REVIEW_PROMPT.md checks 0 to 9

- **0. Who reads it.** The card stays a design only Kylor reads, with one question and no can't-see wording. The
  held-codes line goes in the support note. Charter lint PASS, 0 hits.
- **1. On the path.** Path gate PASS. Step 5 (LOCKED 30), the confirm-once part of `READABLE_FINDINGS.md`. It serves
  Skill 2's intent marks and the output shape for Skills 1 to 5, wedges 06 and 05, and L6's sales data as the board
  case. The report has no "Path:" line; under LOCKED 29 that is "next step", as in readable-findings round 1.
- **2. Locked items held.** This restores LOCKED 39 (quiet on a confirmed pattern) and keeps 41(b) (a new code asks
  again, on its own card). Nothing reopened.
- **3. Claims.** "No saved answer changed": check 2. "367/367 plain and `--strict`": re-run. "Claim check 266 / 0
  dropped": re-run. "Release record regenerated": re-running `releases/build_record.py` leaves the worktree clean.
  Re-derived: 45% = 32,590 turned away ÷ (32,590 + 39,087 loaded).
- **4. Tests mean something.** Numbers below. I checked two wrong answers by hand: the one in check 4 above, and
  round 3's `CO-L6-first-yes-no-mark`, which still trips on its two note assertions (its saved case is unchanged).
- **5. Expectation edits.** None. The golden-set diff against main is two new cases, both logged in
  `evals/REGROUND_CHANGES.md` (before "(none)").
- **6. Evidence kept apart.** Every new case is marked constructed, and nothing claims real-output validation. No
  client context record has a mark yet.
- **7. Names.** None (check 5 above).
- **8. Records.** The history copy is kept. The release record regenerates byte-identical. The handoff's "Current
  state" is true: on a branch, not reviewed, not merged. Pushed; not merged by the author.
- **9. Reads.** None in the commit, none by me.

## Fix in the next step

1. **The report has no "Path:" line** (the commit message and the handoff). Step 5; see check 1.
2. **A finding card says nothing about what it holds back.** In state g (Inventory confirmed, and what loaded fell
   20%; Sales Data unconfirmed), CO1 sends the five-part finding for Inventory. Sales Data's confirm-once question
   doesn't appear on the card, and the support note has no line saying it is held. The same goes for held codes.
   Main does the same, so this commit didn't cause it. The fix is a "held" line like this commit's
   (`confirm_once._speak`).
3. **Two unconfirmed types share one headline.** In state b, the headline names the inventory file only, but the
   question covers the products file too, and one "This is expected" would confirm both. Main did the same with the
   sales headline. Either name every unconfirmed file in the headline, or ask about one type per card.
4. Round 3's items 2 to 8 carry over unchanged. Item 2, the 10% promise for a file with no count, shows here too:
   states b and f promise it for Products.

## Defer

Nothing new. KNOWN_LIMITS row 19 stands: one question per card is held by phrase, on the CO-L6 cases.

## Suite numbers (on `ca38ba3db`)

- Charter lint: PASS, 0 hits.
- Path gate: PASS.
- Golden set: 367/367, plain and `--strict` (factory runner).
- Rule output: 145/145 (7 soft below threshold).
- Claim check: 266 outputs over 170 pass cases, 2350 parts, 0 dropped, 0 cards failed.
- Other tests:
  - read guard: 28 reads, 57 refusals, 7 opposites
  - context record: 23 refusals
  - live run: 11 checks
  - foundation, harden and outputs: PASS
  - `test_ledger.py`: exits 0 from `rules/` without `-I`. With `-I` it can't import `load_ledger`, on main too.
- Release record: regenerates byte-identical.
- Name scan `--all`: 615 files, 0 hits. The commit message: 0 hits.
- Reads: none.

**Path:** step 5. Moved: round 3's first next-step item is reviewed and stamped. Not touched: the company repos, any
org.
