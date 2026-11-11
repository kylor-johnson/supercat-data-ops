"""Step 5 Stop 2 fixes found on the saved live reads (after class N): CO1 calls a file SuperCat's own job makes "the
<feed> SuperCat loads for you", never "your file", and the speak-up headline's grammar. Only CO1's own new case
CO-L1-ours (SuperCat's job) changes; its saved answer takes the rule output; logged before and after in full."""
import copy, json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D / "rules")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import readable_build as rb
g = json.loads(rb.GOLDEN.read_text(encoding="utf-8"))
log = []
for c in g["cases"]:
    if c["id"] not in ("CO-L1-ours", "CO-L1-ours-to-client"):
        continue
    before = copy.deepcopy(c)
    res = rb.run(c["fixture"], "CO1")
    t = c["turns"][0]
    if c["expect"] == "pass":
        t.update(outcome=res.outcome, answer=res.answer, audience=res.audience, internal_note=res.note or "",
                 run_record_line=res.record_line)
    else:  # the wrong answer stays the same mistake: SuperCat's own job sent to the client to fix
        t["answer"] = res.answer.replace("Details:", "Can your team check the file being sent?\nDetails:")
    rb.log_fields(log, "new case revised (Stop 2)", before, c)
g["release_id"] = "data-ops-v0.42"
g["description"] += (" v0.42 (Stop 2 fixes): CO1 names a file SuperCat's own job makes as 'the <feed> SuperCat loads "
                     "for you'; CO-L1-ours and its wrong answer follow. History copy golden_set.v0.41.json.")
hist = rb.DATA_OPS / "evals" / "history" / "golden_set.v0.41.json"
if not hist.exists():
    hist.write_text(rb.GOLDEN.read_text(encoding="utf-8"), encoding="utf-8")
rb.GOLDEN.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
rb.write_log(log, "## Step 5 Stop 2 fixes, 2026-11-10: CO1's own case for a SuperCat-made file",
             "Found by running the live runner on the six clients' saved reads: CO1 called a file SuperCat's own job "
             "makes 'your file'. Only CO1's new case CO-L1-ours and its wrong answer change.")
print(len(log), "log rows")
