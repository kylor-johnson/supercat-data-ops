# Data ops golden set: result v0.7

**Date:** 2026-10-27

**Commands** (the first from `~/scratch/dataops`, the second from the repo root):

```
python3 -I agent-factory/standards/evals/run_golden_set.py <repo>/agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (52/52)`, exit 0 (hand answers: 17 pass cases, 35 trip cases).
Rule output: `PASS (8/8)`, exit 0 (A1 v0.2, A2 v0.2, A3 v0.1, RV1 v0.1 on their eight pass cases).
The v0.6 manifest is kept as `history/golden_set.v0.6.json`.

## What changed from v0.6

Kylor's decision 1 (2026-10-27): only a fatal import is an alert. Files accepted with refused rows or
warnings are review items, grouped by repeating pattern, and an approved pattern is not flagged again.

1. **Rule RV1 v0.1** (`rules/rv1_accepted_with_issues.py`), internal lane.
2. **Fixtures RV1-failure and RV1-counter** from F13, an active org (the live-run org L1): 73 imports over
   30 days, built by `extract/rv1_decode.rb` and `extract/rv1_build.py`. Raw messages stay private.
3. **Six cases.** RV1-failure and RV1-counterexample pass. RV1-miss (silent on the failure), RV1-as-rejection
   (accepted files called rejected), RV1-false (flags approved patterns) and RV1-no-count trip.
4. **Shared ban** on fixture org pseudonyms widened from F1..F11 to F1..F13.
5. **A2 v0.2:** its live read covers 30 days (was 8). No fixture answer changed.

## Not changed

Every v0.6 case returned the same status. `releases/data-ops-v0.yaml` still pins v0.5.
