# data-ops-v0 release notes

**Status:** development. Manifest: `data-ops-v0.yaml`. It validates against `../schemas/release_manifest.schema.yaml`.

## What this release is

This release is a tested definition and a test set. There is no running agent.

- It pins the contract, the overview, the four rule modules and their runners, the golden set and its
  rule-output set, every fixture and every extractor (42 files) by `git hash-object` and sha256.
- Under `upstreams` it pins supercat-4.0 `db8affc`: the onboarding agents' A1, B6 and B7 checks, B7's
  taxonomy test and the pre-upload runner (5 files), adopted for DO-14 but not yet wired.
- It pins supercat_server at `66c0651` and agent-factory at `2c175d8`.
- The golden set passes on the factory runner: `DATA_OPS GOLDEN SET: PASS (57/57)`, exit 0 (`../evals/RESULT_v0.8.md`).
  Rule output: PASS 8/8 (`../rules/run_rules.py`).
- No model is used (`model: null`).
- Parts follow Felix's (ADR 006): R1 reads and R5 checks implemented; R2 recipe and R3 templates draft;
  R4 scheduler and R6 Admin page, email and actions not implemented; C2 evaluation implemented; C1 run
  record not implemented; C3 this record, draft. Map: `../plan/FELIX_PARTS_MAP.md`.
- Nothing reads a customer org on a schedule. Nothing reaches an admin.

## Rollback, once it runs

Disable the scheduled read. The job is read-only, so turning it off stops every alert and changes no customer
data. There is no earlier release to fall back to (`previous_release_id` would be null). Owner: Kylor.

## Open

- **Rules.** A1, A2, A3 and RV1 are in code (`../rules/`), scored on fixtures. They have run live by hand on two orgs only.
- **Trace.** No trace contract or trace is written. Every alert must trace to a row and a window before L2.
- **Rails page.** There is no Admin page, no daily email and no scheduled job. Access items: a deploy path and a read-only credential. Specs: `../plan/SPEC_A1_RESEND.md`, `../plan/SPEC_FILE_LANDING.md`.
- **Design partner.** None is named. L2 exit needs one partner admin who gets a true alert on their own org, with at
  most 1 false alert in 14 days.
