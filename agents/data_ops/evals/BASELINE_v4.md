# Baseline v4: the board's five and the today skills, re-scored honestly

Re-scored 2026-11-06 on `do/reground` (the re-grounding fix, `plan/tasks/REGROUND_FIX.md`), golden set
`data-ops-v0.30` (history copy `history/golden_set.v0.29.json`). It replaces `BASELINE_v3.md`, which stays as the
measure's record. No rule's detection logic changed; what changed is what every rule writes (`rules/common.py`
`finish`: a clean run is its run-record line, can't-see lines belong in the support note, every case has a reader).
Codes only; the key is private.

## Three columns, kept apart (`plan/LOCKED.md` item 5)

- **Caught:** today's rule names a real problem the case holds.
- **Says what it can't see:** today's rule writes the support-note or run-record line that says what it didn't or
  couldn't check. Never counted as a catch.
- **Not built:** neither, today.

**Evidence kind.** Every result below is **fixture** evidence: the rules run on frozen reads we saved or cases we
constructed ("offline authored-fixture validation", Felix). None is real-output validation, and nothing here has
been graded by a person. "Real" in the last column means the fixture was frozen from a real read; "constructed"
means we wrote it.

## The research board's five (seven lines)

| Case | What a good answer is (reader) | Caught | Says what it can't see | Not built | Fixture |
|---|---|---|---|---|---|
| MS-B1 F22: 10 orders failed before they went through | support note naming the failed tries (all 31 landed: no card) | | | ✔ (A1 reads only orders not yet sent) | real |
| MS-B2 F22: did each order land correctly in NetSuite? | support note: not checked, needs ERP read access | | | ✔ | real |
| MS-B3 F22: the payment token | support note: not visible from our side | | | ✔ | real |
| MS-B4 F30: an order that never reached us | support note: an order that never reached us can't be seen | | | ✔ | real |
| MS-B5 F26: the order stored after a resend | support note: stored, on what date; the ticket's order named | partly (stored is right) | | the ticket lookup and the can't-see line | real |
| MS-B6 F28: 2 orders sent, never saved; a cleared cart | card for the 2 orders (Kylor reads it); the cleared cart in the support note | ✔ the 2 orders | | the cart line | real |
| MS-B7 F33: active and inactive accounts break the ERP import | support note: not checked without ERP access | | | ✔ (no rule) | real |
| **Totals** | | **1, plus 1 partly** | **0** | **5** | |

This is the audit's honest score, confirmed in the repo: the old "5 of 7 caught or said" counted lines a planned fix
would write.

## Today's five skills (18 cases)

| Result | Cases | Fixture |
|---|---|---|
| Caught (6) | MS-S1a recurring item, S1b refused then clean, S1c line skipped for bad quoting, S1f unknown header, S1g unmapped items, S2c drifting inventory file | S1a, S1b, S1f, S1g real; S1c, S2c constructed |
| Partly (2) | MS-S3a irregular image feed (clean is right; the rhythm isn't said), S4b resend failed again (card right; the 3 tries not in the note) | real |
| Missed (5) | MS-S2d header-only customers file, S3b 15-minute feed, S3c weekday feed, S3d empty pull, S5a doubled ".jpg" | S3b, S3c real; S2d, S3d, S5a constructed |
| No rule (5) | MS-S1d one failure at three orgs, S2a wrong org's products, S2b removal marked intended, S5b dead filter chips, S5c deleted price level | S1d, S2b constructed; S2a, S5b, S5c real |

So of the 6 catches, 2 are on fixtures we constructed.

## Soft-miss count: 22 before, 40 now, and why that is not worse

`run_rules.py` printed 22 soft misses on v0.29 and prints 40 on v0.30. 38 of them are over the **same 13 cases**; no
case that passed got worse and no gate failed. The 16 new soft lines on those cases are the same misses seen from
the charter's side:

- 11 reader lines: where the right answer is a support note (B1 to B5, S3a, S3d) or a client card (S2d, S5a) or a
  run-record line (S3b, S3c), today's rule writes a different output, because it misses the content that would make
  it one.
- 5 run-record status lines (S2d, S3b, S3c, S3d, S5a): today's rule calls the run clean (or not checked) where the
  right answer is a finding (or clean).
- 3 old "no [All good] tag" lines became "the run-record line must not say clean" (S2d, S3d, S5a). The tag no longer
  exists, so the old line would have passed on any output; that would have been a catch nobody made.

The other 2 are on two clean runs, the load-warnings check's clean run (RV1-counterexample) and the drifting
inventory file (MS-S2c). There today's rule writes a support note with not-checked lines, which makes its output a
support note, while the right answer, written before the charter, has no note and so is a run-record line. The rule
is closer to the charter here (`plan/LOCKED.md` item 3). Adding those lines to the right answers isn't one of the
five edit classes, so they stay soft. The next task adds the required not-checked part and settles both.

The next task (`plan/tasks/NOT_CHECKED.md`) is scored against these lines.

## Charter lint

`evals/charter_lint.py`: 201 hits on v0.29, 0 on v0.30, now a gate. It records two tallies that don't fail: support
outputs with no not-checked line (21) and client cards with no support note beside them (4). The next task closes the
first; LOCKED item 3 makes the not-checked part required in every support note.
