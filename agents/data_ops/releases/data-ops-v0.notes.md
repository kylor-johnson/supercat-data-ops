# data-ops-v0 release notes

**Status:** development. Manifest: `data-ops-v0.yaml`. It validates against `../schemas/release_manifest.schema.yaml`.

## What this release is

This release is a tested definition and a test set. There is no running agent.

- It pins the contract, the overview, the golden set, every fixture and every extractor (24 files) by
  `git hash-object` and sha256.
- It pins supercat_server at `69181e6` and agent-factory at `762c84c`.
- The golden set passes on the factory runner: `DATA_OPS GOLDEN SET: PASS (45/45)`, exit 0 (`../evals/RESULT_v0.5.md`).
- No model is used (`model: null`).
- Every runtime layer is `not_implemented`: rules, scheduled job, Admin page, daily email and tracing.
- Nothing reads a customer org on a schedule. Nothing reaches an admin.

## Rollback, once it runs

Disable the scheduled read. The job is read-only, so turning it off stops every alert and changes no customer
data. There is no earlier release to fall back to (`previous_release_id` would be null). Owner: Kylor.

## Open

- **Rules.** The alerts exist only as prose and fixtures. No rule is in code, and the meaning-line review is open
  (CONTRACT Q10).
- **Trace.** No trace contract or trace is written. Every alert must trace to a row and a window before L2.
- **Rails page.** There is no Admin page, no daily email and no scheduled job. Access items: a deploy path and a read-only credential. Specs: `../plan/SPEC_A1_RESEND.md`, `../plan/SPEC_FILE_LANDING.md`.
- **Design partner.** None is named. L2 exit needs one partner admin who gets a true alert on their own org, with at
  most 1 false alert in 14 days.
