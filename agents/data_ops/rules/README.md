# Detection rules (L1, not started)

One file per detectable case. Each rule is a read-only query with three parts:

- a denominator: how many records it checked ("evaluated N of M");
- a threshold;
- one fixed alert sentence.

A rule that reads a column nothing maintains says NOT CHECKED, never pass.

L1 is done when rules, not hand-written answers, produce the answers in `../evals/golden_set.json`
and the set still passes.
