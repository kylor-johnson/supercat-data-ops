# Client voice: gold rows, a model that writes, a cold reader that fails the build (LOCKED 57)

Kylor read the 11-25b pages on 2026-11-30: "wording is still too confusing and nuanced ... you are taking into account
they understand all of this terminology when i am still confused myself". His examples: "default price code is blank"
with five choices; "this page" (each client will have its own assistant, as with Felix); "SuperCat puts this promo
code (blank to clear it)". Root cause: every sentence comes from hand-written patterns by the orchestrator (LOCKED 54),
with no reader test, so each note became one more rule and the voice stayed an insider's.

**Serves**
- North star stage: 1.0 Identify, its lead output: one page per client that reads "as is" to a client admin.
- Path step: 5b, the per-client import account (LOCKED 49); its wording layer (amends LOCKED 54(c)).
- Skill or job: Skill 1 (account for every load) as the frame; Skills 2 to 5 as rows; Skill 8's wording later.
- Harness gap: a writer for the client reader and a gate that tests understanding, not word lists.
- Wedge: 06 catalog QA and governance; 08 order integrity.
- Board case or account: the fourteen clients L1 to L14; Kylor's 11-30 read as the first regression cases.

**Who reads it** (`plan/LOCKED.md` item 8)
| Output this task changes | Reader | Charter line |
|---|---|---|
| The per-client import account rows, written by the model from facts | kylor | "Every client card goes through Kylor; none goes to a client" |
| The gold rows page with real names | private page | "Private page: Kylor and the support lead" |
| The cold reader's scores per row | support | "Support doesn't have to dig" (Four results) |

## Felix, compared (read 2026-11-30, every branch: agent-factory 328, supercat_server 279; git show only)

Felix's communication layer was rebuilt Nov 12 to 17; our copies in `review/felix/` are from Nov 3 to 6 and our parts
map took "wording templates, no model" (`FELIX_PARTS_MAP.md` R3). What Felix does now:
- **The model writes; code fills figures.** "Never type a bare number: cite facts as {f.fact_id}"; claim check, one
  repair, then drop (ADR 007; `compose_prompt.rb`, `slot_repair_prompt.rb` on `felix/SFS-96-candidate-1-staging-reviewers`).
- **Reference answers first.** R01 to R11, each with blocks and an `avoid` list, scored against live output
  (`design/reference/`).
- **A communication judge.** `communication_v1` (`standards/evals/judge.py`), six measures: directness, significance,
  coherence, actionability, professional writing, proportionate depth; 1 / 0.5 / 0; pass = average 0.8 or more, no
  zeros (`EXPERIENCE_SPEC.md` §15).
- **"Turn the phone":** an outsider reads it; anything internal fails (§14 pass 3). The first line answers the
  question (X13).
- **A never-say list** (`CONTRACT.md`, "Never emit to the rep"), and voice (named? first person?) left open (X11).
Not taken: Felix's runtime, Langfuse, slots schema (company repos; ours is a read-only Python build).

## The build, in Felix's order (budget about 0.6M tokens; stop at each line)

1. **Gold rows** (done 2026-11-30): one per kind of problem on the 11-25b pages, 21 rows, beside today's wording, each
   with its avoid list. Private: `runs/gold_rows_2026-11-30/gold_rows_2026-11-30.html` (source
   `private/gold_rows_src/build_gold_rows.py`). **Stop: Kylor marks them up.** His marks become the reference.
2. **The writer.** For each row the build already makes (facts, values, choices' actions, links), a model writes the
   face: head, steps, choices, in the gold rows' voice. It never types a figure, name or code: it cites the row's fact
   keys and the build fills them. Each choice keeps its action key, so wording can't change what a choice does.
3. **The checks, in order:** facts (every cited key exists, no bare figure); the never-say list (ours plus Felix's
   kind: field names, line numbers on the face, "this page", "eCat" field words); the cold reader, a model with no
   eCat background that must state what's wrong, what to do and who does it from the face alone; the six measures
   against the gold row of the same kind. A failing row gets one rewrite, then the build fails and names the row.
4. **Rebuild the fourteen pages**, read them myself first, then Kylor reads.

## Voice (decided here, from Felix's open X11 and Kylor's 11-30 note)

No self-reference: never "this page", "we", "I". A dismissal is "No change: ... Stop flagging it." Who acts is
"SuperCat" or "Your team". The client's systems are "your".
