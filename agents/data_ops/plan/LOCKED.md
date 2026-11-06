# Locked decisions: read before any task note, stop or review

Decided 2026-11-05 (late). Kylor read the re-grounding Stop 1 page (private, `reports/reground_2026-11-06.html`) and
said: "figure it out and produce a prompt for an audit to get this fixed (if needed) but also guide the following
steps towards the charter." The orchestrator made the calls below on that word. **They are not open questions.** A
session that thinks one is wrong says so at its stop, with evidence, and keeps building to it until Kylor changes it.
Each line names its source. `CHARTER.md` still wins over this file; this file wins over every other plan file.

## Who reads what (the charter's table, made testable)

1. **Three outputs, nothing else.** (Charter, "Who reads what"; "Today it is read-only and reports to Kylor and
   support".)
   - **Run record:** one per org per run, one line per load and per order run, clean or not. It's the main product. Every
     runner writes it, and tests check it.
   - **Support note:** only when the run record has something to explain: a finding, a check that couldn't run, an
     earlier problem now recovered, a removal marked intended. It holds the trail, the ticket and what wasn't checked.
   - **Client card:** a design that only Kylor reads. It exists only when something the client expected didn't happen
     and they can act. It has a headline, one line and one question. Nothing goes to any client.
2. **A clean run is a run-record line.** No card, no note, no tag. "All good" is removed, not renamed ("Nothing found"
   is dropped too). (Charter bar: "a so-what or it goes support-only"; Kylor: "why are we flagging things that are
   successful?")
3. **What we can't see or didn't check goes in the support note and the run record, never on a client card.** Every
   support note carries its not-checked lines as a required part. "N of M checked" is required in the run record and
   the note; a card may show it behind its details toggle. (Charter: the support note holds "what wasn't checked".)
4. **There's no alert channel of any kind** (email, Slack, internal or client) until the very end, once the agent
   is hardened. (Kylor, 2026-11-05.)
5. **"Says what it can't see" is never counted as a catch,** and fixture results are never presented as real-output
   validation. (Felix, Nov 5 execution note: "Never present one as proof of another.")

## How the work is organised

6. **The plan runs by skills, all 11.** The fix queue rows become items inside the skills they serve, and
   `FIX_QUEUE.md` moves to history. `PATH.md` section 3 lists each skill's stage and its Felix state. (Kylor: "completely
   misses all of the other work"; `REGROUND.md` Part B.)
7. **Felix's loop per skill:** specify, build, evaluate on real output, improve, then an evidence record. Three states
   are kept apart: **built**, **validated on real output** and **accepted**. Three kinds of evaluation: hard gates,
   judgment (Kylor grading real support notes when he chooses) and experience (does this output exist, and for
   whom). (Felix doc, "Thursday Execution & Evaluation Ownership", sections 4 and 7.)
8. **Two checks guard the loop.**
   - Every task note and every stop has a **"Who reads it"** table: each output, its reader and the charter line
     that allows it. `plan/check_path.py` refuses a note without one.
   - The suites include a **charter lint** that fails a client reader on a clean run, can't-see wording on a client
     card, a client card with no question, "in your account", or a case with no reader.

## Test changes Kylor's word covers (and only these)

9. A golden-set expectation may change only in one of these classes:
   - **A**: a clean-run card or tagged note becomes a run-record line;
   - **B**: can't-see or not-checked lines move from the card to the support note;
   - **C**: a reader is set on a case that has none;
   - **D**: "in your account" is reworded;
   - **E**: a client card with no question gets one, or becomes support-only.

   Every edit is logged before and after, with its class, in `evals/REGROUND_CHANGES.md`. A wrong answer must still be
   caught after its partner changes. Any other edit needs Kylor's yes, as before.

## Kept from earlier calls (not reopened)

10. From the paused rows 6+5 plan, these stay:
    - Tempaper's failed tries are named for support;
    - "every", "only", "never" and "none" only when the whole set was counted;
    - the agent's name and Operations promises are banned on client cards;
    - the row 9 renames.

    These are dropped: success cards, the "Nothing found" tag, can't-see lines on cards.
11. **Second track** (Kylor, 2026-11-05): Skill 10 (map an export, adopting the onboarding mapper read-only, no ERP
    access), then Skill 6. It starts after the re-planned rows 6+5 merge. One worker at a time, never alongside a
    main-track worker without Kylor's say.
12. **Engineering ticket drafts** (schedule, service identity, read contracts; SFS ticket shape; private): the
    orchestrator writes them after this fix merges. Kylor decides when they go; nothing is ever filed.
13. **The weekly support-only hand run** stays parked. Ask Kylor once Skills 1 to 5 have their support notes, the
    intent record and the health record, not before.
14. **Kylor's open decisions (track; never ask):** ERP read access; when the engineering drafts go; who verifies
    Tempaper's NetSuite export; whether to tell engineering that Hold for Confirmation orders and Quotes land as Sales
    Orders.
15. **Cards that offer "Do it for me"** are left as they are in existing designs. No new case asserts an offer to
    change an org (that's the next and later stages).
