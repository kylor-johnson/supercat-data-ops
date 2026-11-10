# Known limits

Findings a review sorted as **defer** (`plan/LOCKED.md` item 29). Each one: what it is, its evidence, and why it
doesn't block. The handoff package carries this list as it stands. An entry leaves this page only when a merged
commit fixes it (name the commit).

| # | Limit | Evidence | Why it doesn't block | Raised by |
|---|---|---|---|---|
| 1 | RV1's "most frequent" pattern splits one importer message by item-code shape, so a message's count on the run-record line is only its largest shape's | L2's saved import-log read (2026-11-06): "materials truncated" 30,788 warnings in 9 Products files, the line shows 12,966 (digit-only codes); "Missing upcvalue" 5,712, the line shows 3,357 (`evals/EVIDENCE_2026-11-06_HARDEN.md` section 5; re-derived in review round 5) | Each number is true of the pattern shown, on a support-only line; nothing reaches a client | do/harden review round 5 |
| 2 | Two quote escapes in the claim check: two stray quotes that pair up hide our words between them; a claim written entirely inside quotes passes | Review rounds 3 and 4; `evals/EVIDENCE_2026-11-06_HARDEN.md` section 5. Neither occurred on real output (867 typed claims across the four live runs) | No real output hit it; the proper fix (mark the log's words where each note is built) touches every check that quotes a log | do/harden review rounds 3 to 5 |
| 3 | F44's failed-order case and MS-S4b keep a hand-answer note line that paraphrases one order's tries where the rule quotes the log | `evals/EVIDENCE_2026-11-06_HARDEN.md` section 5 (outside LOCKED 28's edits) | The case passes on its pinned assertions; changing the line needs an approved edit | do/harden review round 5 |
