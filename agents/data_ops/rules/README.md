# Detection rules (L1, started)

One module per detectable case. Each rule is a read-only query with three parts:

- a denominator: how many records it checked ("evaluated N of M");
- a threshold;
- one fixed alert sentence.

A rule that reads a column nothing maintains says NOT CHECKED, never pass.

L1 is done when rules, not hand-written answers, produce the answers in `../evals/golden_set.json`
and the set still passes.

State: A1 at v0.2, A2 and A3 at v0.1, produce the answers for their six pass cases; the factory runner scores
them PASS 6/6, exit 0 (`run_rules.py`). What each rule means and what is open: `RULES.md`.
