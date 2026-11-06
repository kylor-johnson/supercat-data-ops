<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-02 · A file was rejected whole

**Situation.** A file arrived by FTP, upload or feed and nothing in it loaded. The admin should know the
same day which file, why where the message states it, and that nothing has replaced it since, before
reps sell from yesterday's data. (Moments 3 and 4.) An alert: the only contract here that is one.

**Identity and context.** One org; 30-day window; per file type, whether a clean file of the same type
has loaded since (recovery).

**Permitted reads.** Import events, decoded (`rules/a2_rejected_no_recovery.py`). Severity meaning from
the importer: only `:fatal` stops a load (Verified, `evals/incidents/FILE_LANDING_F14.md`, Code check).

**Desired judgment.** File type, the time, the missing column or cause the message states, and how long
it has gone without a clean file. One next step: correct and resend. Silent once a clean file loads.

**Forbidden.** Calling a file rejected when it loaded some lines; a cause the message does not show;
alerting after recovery; raw message templates or codes.

**Golden cases.** Existing: DO-06 (failure, counterexample with recovery, miss, false, cause, no-count).
**Missing:** the next-step line (Journey).

**Hard failures.** A loaded file called rejected (R1; R5). Unsupported cause (R5). Alert after recovery
(R2).

**Datasets.** Accuracy, Isolation, Journey, Orgs.
