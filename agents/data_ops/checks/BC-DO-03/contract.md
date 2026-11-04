<!-- Moved from plan/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-03 · A file loaded, but with refused lines or warnings

**Situation.** A file loaded and some of its lines did not, or loaded with warnings. The importer's own
`.failed` label makes this look like a rejection. The admin should learn what loaded, what did not, and
the one fix, grouped by repeating pattern. (Moment 3.) A review item, not an alert.

**Identity and context.** One org; 30-day window; per file type, what replaces and what merges; patterns
the admin already marked intended.

**Permitted reads.** Import events, decoded (`rules/rv1_accepted_with_issues.py`). `:error` skips that
line; a `.failed` label means at least one error, not "nothing loaded" (Verified, as above).

**Desired judgment.** Say first that the file loaded, with the N lines refused. The import log keeps no row count, so M (the
lines sent) is NOT CHECKED (`import_strategy.rb:70, 80` at `3b499ac27`: counts go to the Rails log only). Then patterns, largest first,
with rows affected and one fix each (correct the source and resend, or mark intended).

**Forbidden.** Calling a non-fatal `.failed` file "rejected" or "not loaded"; flagging a pattern the
admin marked intended; line-level customer data in the message; no count.

**Golden cases.** Existing: RV1 (failure, counterexample, miss, as-rejection, false, no-count).
**Missing:** a `.failed` file with only non-fatal errors that loaded (Accuracy; F14's 11:06 taxonomy
file, de-identified); the next-step line per pattern (Journey).

**Hard failures.** `.failed` called rejected (R1; R5). Intended pattern re-flagged (R2). No N of M (R5).
Customer rows leaked (R6; R1).

**Datasets.** Accuracy, Isolation, Journey, Orgs.
