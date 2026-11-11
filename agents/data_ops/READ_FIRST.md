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

- **NOW: the follow-ups before the graded rerun** (`plan/tasks/READABLE_FOLLOWUPS.md`, at Stop 2, waiting on a fresh reviewer), the last preparation
  for step 5 of the eight gated steps in `plan/LOCKED.md` item 30. Step 5's readable findings and confirm-once are
  merged (`b98cf8a78`), and so is the mixed-state fix (`3f906beb1`). Kylor's two calls of 2026-11-11 are LOCKED 42.
  **Next:** the graded rerun's reads on six clients (on Kylor's yes), the orders skill to accepted, adopting
  the mapper and config audit, then the CEO package. Theme: the CEO's 1.0 (identify) frame, item 33.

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
