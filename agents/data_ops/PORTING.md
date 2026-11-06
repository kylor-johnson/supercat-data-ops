# Moving the data ops agent into agent-factory

The goal is that porting is a copy of this folder plus the few changes below, with nothing left behind
in a personal repo. This file lists what is ready, what blocks a clean copy, and the steps. Update it
whenever a dependency is added.

Target: `SuperCatSolutionsLLC/agent-factory`, `agents/data_ops/` (beside `agents/sales_assistant/`).

## Already in the factory's shape

| Here | Factory equivalent | Ready? |
|---|---|---|
| `CHARTER.md`, `READ_FIRST.md` (the pre-charter `OVERVIEW.md` and `CONTRACT.md` are in `plan/history/` and are not ported) | `CONTRACT.md` and its overview in `agents/sales_assistant/` | Yes, after Kylor says |
| `evals/golden_set.json`, fixtures, extractors | `agents/<agent>/evals/`, scored by `standards/evals/run_golden_set.py` | Yes; already run with the factory runner |
| `releases/data-ops-v0.yaml` | `agents/sales_assistant/releases/felix-v0.json` (R1-R6, C1-C3) | Yes; same parts, ADR 006 |
| `schemas/release_manifest.schema.yaml` | `agents/sales_assistant/schemas/` | Yes; a local copy with documented changes at its top |
| `rules/` (A1, A2, A3, RV1) | agent code in the agent folder | Yes; stdlib Python, no client data |
| `plan/` | `agents/sales_assistant/plan/` | Yes; historical files are marked in `plan/README.md` |

## Blocks a clean copy

1. **Upstream code in a personal repo.** DO-14 adopts supercat-4.0's A1, B6 and B7 checks, pinned under
   `upstreams` in the release record. The factory cannot depend on `kylor-johnson/supercat-4.0`. Before
   the port, copy those files into `agents/data_ops/file_landing/` with their source commit in a header,
   drop the `upstreams` entry, and pin them as ordinary `sources`. Pinned at supercat-4.0 `db8affc`,
   which includes B7's code-or-name taxonomy comparison and its test (`test_b7_taxonomy.py`).
2. **Paths that assume this repo's root.** Fixture and contract paths are written relative to the repo
   root (`agents/data_ops/...`), which matches the factory layout, so they need no change. The test
   command's runner path changes from `~/scratch/dataops/agent-factory/standards/...` to
   `standards/...`.
3. **Private folder.** Nothing in `~/scratch/dataops/private/` moves. Extractors read raw data from
   `$DATAOPS_RAW`; in the factory that stays outside the repo.
4. **Name scan.** Run the name scan over the whole folder once more before the copy (the factory is
   shared more widely than this repo).

## Steps, in order

1. Resolve block 1 (vendor the file-landing checks) and re-run both tests.
2. Regenerate the release record and check every pin (`releases/data-ops-v0.notes.md`).
3. Name scan over the whole folder.
4. Open a PR on agent-factory adding `agents/data_ops/` as one commit, with the test output in the PR
   body. The acting CTO gives feedback on placement and ADR 006 fit (it covers conversational agents; this one
   is scheduled).
5. After it merges, this repo becomes an archive: leave a README pointing to the factory path.
