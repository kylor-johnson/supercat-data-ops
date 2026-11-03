# Data ops golden set: result v0.12

**Date:** 2026-11-03

**Commands** (from the repo root):

```
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json
python3 -I agents/data_ops/rules/run_rules.py
```

**Results:** `DATA_OPS GOLDEN SET: PASS (93/93)`, exit 0 (hand answers: 34 pass cases, 59 trip cases). Rule output:
`PASS (23/23)`, exit 0; the two new sentences are the same as the hand answers. The v0.11 manifest is kept as
`history/golden_set.v0.11.json`.

## What changed from v0.11

1. **The org briefing for BC-DO-06 (R2), OT6 v0.3**, templates v0.4. Two kinds of entry, named apart:
   - *Reviewed orders*: what support went through with the org, by base number, from the tickets (SERV-2459
     comments of 6, 7 and 10 Aug). Named "already reviewed with you by SuperCat support on <date>" and not counted
     again. Never "fixed": those orders are still not stored.
   - *A set-aside period*: 4 to 12 Aug, by Kylor's call of 2 Nov (the August leftover is not fixed and not raised
     with clients). Named "a period this check leaves out", never "reviewed".
   Without a briefing the rule behaves exactly as v0.2 (every earlier case unchanged).
2. **Per-item dates:** `GROUPS_SQL` (same CTEs as `LIVE_SQL`) returns the open orders by day last sent, class,
   and whether the base is on the reviewed list. One read each at F26 and F31 for August; totals match v0.10.
3. **Six cases.** Pass: `BC-DO-06-reviewed` (F26 August: 1 reviewed, 267 set aside, silent with both named),
   `-partly-set-aside` (F31 August: 1 reviewed, 221 set aside, 5 on 13 Aug still flagged). Trip:
   `-set-aside-as-reviewed` (the whole window called reviewed), `-reviewed-as-fixed`, `-reflagged` (briefing
   ignored), `-set-aside-silences-all` (the 13 Aug five silenced too).
4. **Run records:** the two August runs re-run with the briefing; the old two moved to private `runs/superseded/`.

## What the read showed

Support reviewed orders, not a period: 1 of 268 open at F26 and 1 of 227 at F31 are on support's lists. 266 of 268
and 209 of 227 are revisions of an order more than 30 days older than the send (Inferred: storm-era replays of old
orders, not reps' edits).
