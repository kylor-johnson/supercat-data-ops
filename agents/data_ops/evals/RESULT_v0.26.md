# Data ops golden set: result v0.26

**Date:** 2026-11-04 (the foundation session, branch `do/foundation`). **Results:** `PASS (194/194)` (60 pass, 134
trip); rule output `PASS (49/49)`; foundation tests PASS (facts, 43 claim cases, ledger, check.yml). v0.25 kept in
`history/`.

## What changed

**CR1 v0.3 (BC-DO-11) on the foundation.** Every value a CR1 card or note states is a typed fact (`rules/facts.py`,
Felix's fields), every part is a list of claims citing them, and the claim check (`rules/claim_check.py`) runs over the
card and the note before they're returned. A dropped optional part is left out and counted; a dropped required part
(`checks/BC-DO-11/check.yml`) fails the card.

**The three slips the task named are fixed, each a trip beside its pass case:**

| Slip (v0.2) | Where | Caught by | Fixed (v0.3) | Golden trip / claim case |
|---|---|---|---|---|
| "259 customers loads" | support note | `subject_matches` (unit word) | "259 loads of the customers file" | `BC-DO-11-slip-units` / `cr1-slip1-*` |
| "3,839 customers now (0 percent of those sent)" beside "1 customer" | support note | `subject_matches` (a share beside a count of another scope) | "3,839 customers now." in its own line; the share goes with the refused count: "(363 customers, 100 percent of those sent)" | `BC-DO-11-slip-share` / `cr1-slip2-*` |
| The Oct 26 replay quoting the Nov 3 count ("the other 3,839 customers") | client card | `one_as_of` | "Everything else is fine: every other customer in each update loaded." The note says the count wasn't read at this as-of | `BC-DO-11-slip-asof` / `cr1-slip3-*` |

**The claim check found three more of the same kind (findings, shown here, fixed the smallest way):**
1. "What we checked: 3 of 4 **customers files**" on every file-based client card: the same shape as slip 1. Now "customer
   files" (feeds already said "customer updates"). Claim case `cr1-files-*`.
2. F54's card said "None of the **389 customers**" and "All 389 customers", but its 389 refused lines name no customer:
   they are rows (CR1's own rule: customers only when the lines name them). Now "None of the customers in your last
   customers file ..." and "All 389 rows: ...". The `sent` total and the share are typed the same way. Claim case
   `cr1-rows-*`.
3. An earlier run's count is refused lines per load, not customers: "left out 1 customer" is now "left out 1 customer
   row"; F22's "4 customers" is now "4 customer rows". Claim case `cr1-run-*`.

**Wording that changed because a number had no fact behind it:** "24 hours" is now "a day" (the rule's threshold isn't
a fact about the client's data); "Kylor 2026-11-03" is now "Kylor's call"; the note's "A2" is now "the check for files
rejected whole"; the server commit in the note is `3b499ac27`, re-read for `IMPORT_BEHAVIOR.md`; an inferred count
(F53, F54 at the load) says "Inferred from the import code, not read". "1 loads" is now "1 load".

**Kept the same:** every judgment (outcome, audience, N of M) on all eight CR1 cases; every other check's output is
byte-identical to v0.25.

## The claim check on today's cases

89 outputs over the 60 pass cases (16 typed: CR1's card and note on 8 cases; 73 untyped, checked with `status_words`
and `banned_claims` only, the rest recorded NOT CHECKED): 614 parts, **0 dropped, 0 cards failed** after the fixes. On
the first run (before item 8) it dropped one PX1 line, "can't be **fixed** by renaming": the status rule was too broad
and now matches status forms only ("is fixed", "fixed now"), with that line kept as a must-pass case.

## Not checked

- The other nine checks are not on typed facts yet; their cards get the two untyped rules only (`checks/*/check.yml`,
  need `typed_facts_and_claim_check`).
- A customer name with a digit in it would drop its row on a live run (names are facts with metric `name`, which
  `no_bare_numbers` doesn't excuse; only `code` is). None in today's fixtures.

## Review fixes (orchestrator, Stop 2)

1. `IMPORT_BEHAVIOR.md` said "Only `:error` skips a row" beside a bullet saying bad quoting skips a row with a warning.
   At `3b499ac27` (`app/models/file_reader.rb` 66-93) both hold for different paths: a row the model rejects is skipped
   with `:error`; a line the file reader can't parse is skipped with only a `:warning`. Reworded. CR1's support note now
   says NOT CHECKED: "customers on lines skipped with a warning (bad quoting or an over-long line); a full replace
   deletes them too", asserted on every CR1 pass case, with the trip `BC-DO-11-reader-unchecked`. Counting them is an
   audit item in the handoff.
2. `checks/BC-DO-11/check.yml`: the question is `required: client`. `rules/checks.py` reads `required` as true, false or
   a reader, and CR1 passes the card's reader. Claim cases `question-client-trip` (a client card that drops its question
   fails) and `question-support-ok` (the same drop on a support-only card is counted and the card stands).

