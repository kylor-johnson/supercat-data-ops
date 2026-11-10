"""Class M follow-up: four pass cases whose rule output class M changed (RV1 v0.3's outside-the-catalog clause; EL1
v0.3's Sales Data own-check label) get the rule's output as their saved answer, logged before and after in full."""
import copy, json, sys
from pathlib import Path
ROOT = Path.cwd()
D = ROOT / "agents/data_ops"
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(D / "evals/extract"))
import readable_build as rb
g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
cases = {c["id"]: c for c in g["cases"]}
log = []
for cid, key in (("RV1-counterexample", "RV1"), ("HD-R1-refused-lines-capped", "RV1"),
                 ("LOAD-sales-data-refused", "EL1"), ("LOAD-sales-few", "EL1")):
    c = cases[cid]; before = copy.deepcopy(c)
    res = rb.run(c["fixture"], key)
    c["turns"][0].update(outcome=res.outcome, answer=res.answer, audience=res.audience,
                         internal_note=res.note or "", run_record_line=res.record_line)
    rb.log_fields(log, "M", before, c)
g["description"] += (" v0.40 follow-up: four pass cases whose rule output class M changed (RV1-counterexample, "
                     "HD-R1-refused-lines-capped, LOAD-sales-data-refused, LOAD-sales-few) carry the rule's output; logged.")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Step 5, class M follow-up, 2026-11-10: four saved answers class M changed (plan/LOCKED.md item 39)",
             "The class M commit changed these four cases' rule output (RV1 v0.3 counts lines outside the catalog; EL1 v0.3 "
             "names CO1 as the Sales Data check) but left their saved answers; their assertions held. Each now carries "
             "the rule's output, before and after in full.")
print(len(log), "log rows")
