# Evidence record: one per skill increment

Every task note ends with one of these, filled in, at its Stop 2 (`plan/LOCKED.md` item 7). It follows Felix's Friday
package (the "Thursday Execution & Evaluation Ownership" doc, sections 4 and 7; private copy in
`~/scratch/dataops/review/felix/`), cut to our parts. Copy the block into the stop's private page and its summary into
`PATH.md` section 3 (the skill's row). Keep the three states apart: a skill is **built**, then **validated on real
output**, then **accepted**, and nothing skips a state.

```
Skill: <number and name, plan/SKILLS.md>        Increment: <what this task added>        Branch / merge: <commit>

1. What was built
   - <file or rule, one line each; the harness pieces it used or added>

2. Hard gates (tests)
   - Suites: rule output <N/N, soft misses k>; golden set <N/N, --strict N/N>; claim check <dropped>; charter lint
     <hits>; read guard; path gate
   - Lines that turned ok and went back to gate: <case, assertion>
   - Wrong answers that still trip: <count; two checked by hand: case, why>

3. Evidence kind (say which, never mix)
   - Fixture: <cases; frozen from a real read on <date>, or constructed>
   - Real output: <live run, date, orgs by code, reads counted, through the read guard> or "none"
   - Graded: <who, how many outputs, rubric scores> or "none"

4. Judgment and experience
   - Judgment: is each output useful for its job? <Kylor's or the support lead's words, or "not asked">
   - Experience: should this output exist, and for whom? <reader per output, the charter line>

5. Exceptions
   - <what this increment doesn't do, what it can't see, any LOCKED item it argued with and the evidence>

6. State after this increment
   - Built: <yes / in part>   Validated on real output: <yes / no>   Accepted: <yes / no; by whom>

7. What's next
   - <the skill's next item; the harness gap it waits on>
```
