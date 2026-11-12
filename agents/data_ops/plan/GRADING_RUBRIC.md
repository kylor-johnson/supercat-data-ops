# Grading rubric: how Kylor and the support lead grade an output

**Aimed first at support notes and run records (re-grounding fix, 2026-11-06).** Under the charter those are today's
outputs; a client card is a design Kylor reads. This rubric is the judgment step of Felix's loop: Kylor grades real
support notes when he chooses (`plan/LOCKED.md` item 7). Where a question below says "card", read "the output"; for a
support note, question 1 becomes "Could support answer the ticket from this note without a new query?" (charter
result 3).

Five questions, printed under every card on each private page (`common.rubric_html()`) and recorded with every run
(`common.run_record()`, field `rubric`, scores empty until a person fills them). The questions are data:
`rules/rubric.json`.

The rubric is **scored apart from the tests.** The golden set and the claim check are hard gates: a wrong number, a
banned word or a missing "What we checked" fails them. The rubric asks what no test can: would a person act on this,
and would we send it. A passing suite never fills a score, and a good score never excuses a failing test. Felix keeps
its commercial rubric apart from its hard gates the same way (agent-factory `skills/prep/RUBRIC.md`, "Layer split").

| # | Question | Answer with |
|---|---|---|
| 1 | Would the client act on this card? | yes / not sure / no |
| 2 | Is the so-what right: does it say what it costs them, in their words? | right / partly / wrong |
| 3 | Is anything wrong: a number, a name, a date, a cause, a step? | nothing / name what |
| 4 | Would you send it as it is? | send / send with changes / don't send |
| 5 | What would you change? | free text |

**What a score changes.** A "no" or "don't send" from Kylor or the support lead becomes a trip case in the golden set (HC-DO-01
obligation 4: a failure becomes a case). Anything named under 3 is checked against the read before the card changes.
No wording round starts from a score alone (NEXT_SESSION_PROMPT guardrail 2): it needs the named change in 5.

## The graded rerun (step 5, `plan/tasks/RERUN.md`)

Added 2026-11-11. What Kylor grades, and how:

- **Every output on the six clients:** each run-record line, each support note and each client card. A client card is
  graded as the client would read it (the five parts of LOCKED 40, one question and one fixed reply, LOCKED 43); a
  support note by question 1's support form; a run-record line by questions 3 and 5 only.
- **The proof sits underneath, folded,** so a grade can point at a read, a count or a NOT CHECKED line.
- **Grades are his words.** They go into the run record's `rubric` field and a private grades file; nothing is
  paraphrased into a score he didn't give.
- **A saved answer changed from a grade** is logged with his words quoted, class "grading". A "don't send" becomes a
  trip case first; the right answer changes only from what he names under question 5.
- **What a grade proves:** an output Kylor read on fresh data is "validated on real output" for that check on that
  client; nothing is "accepted" until step 6's bar ("send as is", and a reviewer stamps).

**Changed by LOCKED 45 (2026-11-11).** Kylor's page asks three questions only: would the reader understand it and know
what to do; send or don't send; what would you change. Question 3 ("is anything wrong") is answered before the page
reaches him: a fresh session re-derives every number, name, date, cause and step from the saved reads and server code,
and the page marks each output checked. Client cards and support notes have three parts: what is wrong, why it matters,
how to fix it.
