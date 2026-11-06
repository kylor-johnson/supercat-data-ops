# Read this first

Every session loads three files: `CHARTER.md` (the goal; it wins), `PATH.md` (where we are) and this page. The fenced
decisions are in `plan/LOCKED.md`: build to them, don't reopen them. Then read only the section of `plan/SKILLS.md`
your task touches, with `IMPORT_BEHAVIOR.md` as reference.

## Who reads what, today

| Output | Reader | When it exists |
|---|---|---|
| **Run record** | Kylor and support | Always: one line per load and per order run, clean or not, with "N of M checked". The main product |
| **Support note** | Support | Only when there is something to explain: a finding, a check that couldn't run, an earlier problem now recovered, a removal marked intended. It carries the trail, the ticket and what wasn't checked |
| **Client card** | Kylor only, as a design | Only when something the client expected didn't happen and they can act: headline, one line, one question |

Nothing goes to any client. There is no alert channel of any kind (email, Slack, internal or client) until the very
end, once the agent is hardened (Kylor, 2026-11-05). A clean run is a run-record line: no card, no note, no tag.
What we can't see goes in the support note and the run record, never on a client card.

Result 2 of the charter ("the client hears before their reps notice") is measured on paper today: was the agent's
finding dated before the first ticket about the same thing? We can answer that without sending anything.

## Now and next

- **Second track (NOW):** Skill 10 (map a client's export, adopting the onboarding mapper read-only, no ERP access),
  then Skill 6. Task note `plan/tasks/MAP_EXPORT.md` (to be written). One worker at a time (`plan/LOCKED.md` item 11).
- **Main track (next):** step 2, the intent record (Skills 1 and 2). Step 1 (support notes and run records for
  Skills 1 to 5) merged on 2026-11-06 (`78da933`).

## Bounds

- Read-only everywhere. Postgres SELECT only, one org per read, through `rules/read_guard.py`.
- Never touch the company repos (agent-factory, supercat_server): `git show` only.
- No client contact; no pricing; no org changes.
- No real client names in the repo (pseudonyms; the key is private).
- No subagents or workflows without stating the cost and getting Kylor's yes.

## The evidence rule

Keep three states apart: **built**, **validated on real output**, **accepted** (Felix). A result on fixtures we wrote
is fixture evidence, never real-output validation. "Says what it can't see" is never counted as a catch. Nothing is
"validated" until it ran on live data and a person read the output.

## History is not orders

`plan/history/` and `evals/history/` hold what earlier sessions wrote. Older plan files are evidence of how the work
drifted, not instructions. Read one only when a task note names it.
