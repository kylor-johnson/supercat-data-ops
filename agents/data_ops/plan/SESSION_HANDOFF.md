# Session handoff: current state only

One block, the fields of `plan/PROCESS_REVIEW_PLAN.md` §10. Older blocks go to `plan/history/SESSION_HANDOFF_LOG.md`
word for word, the same day (the 19 blocks up to this one moved there on 2026-11-18). Standing rules are in
`AGENTS.md`, `READ_FIRST.md` and `plan/ORCHESTRATOR_PROMPT.md`.

## Current state (2026-12-02: Kylor's first marks; the fix wave is in code, not in rows)

1. **Date and title.** 2026-12-02, Mac mini. Kylor marked 25 of Candidate 1's 51 rows and stopped on my call: 20 have
   "Would send"; he would not send 13, every one "Unclear word". The cold reader passed all 13, the judge 12; the 7 he
   would send all passed. The checks were not his standard, which is why the same round of edits kept coming back: the
   gold rows (`rows_v2.py`) held the very phrases he rejected, and `--voice-keep` carried passed rows' words forward.
2. **Where.** Branch `do/client-voice` at the commit carrying this block, pushed, not merged. Gates: client voice
   22/22, fixed wording 7/7 (sweeps the frozen candidate when private files are present), page gates PASS, patterns in
   sync; rule output, golden set, import account and the rest as listed in the commit.
3. **The root fix (Kylor, 12-02: "make sure these fixes arent just one-off fixes").**
   (a) `rules/fixed_wording.py`: one set of sentences per row kind, in code, from the build's own values: pictures,
   customers refused, product with no category, picture names with brackets, every order kind, error emails. 37 of the
   51 rows. Shape for every row: head = what's wrong + the so-what; why = one plain line; one "Fix:" line saying who.
   The model writes only the other kinds (quotes, text cut, broken lines, option groups, picture limit, empty/stopped
   files, descriptions), now held to the same shape (one "Fix:" step) and the same banned phrases. A fixed row that fails
   is fixed in that file, for every client, never by a rewrite.
   (b) `patterns.FACE_BANNED`: the phrases his marks rejected fail every row's face, coded or written. Each new mark's
   note adds here.
   (c) Gold rows v3 (private `gold_rows_src/rows_v3.py`, made by `make_v3.py`): the fixed kinds are fixed_wording's own
   output; the rest rewritten by hand to the three parts; his notes added to "avoid".
   (d) The marks gate (`client_voice.calibrate_marks`, run before any page with the gold gate): on every row he marked,
   the cold reader and judge must agree with him. Their prompts now carry his bar (one read; so-what in the head; who
   fixes it; one-off or not) as hard zeros.
   (e) Kept rows: only from the current writer version (`VERSION` v2), never a row he marked failing.
   (f) Details say a repeated reason once ("The 17 customers, each with ...").
4. **What he last said (2026-12-02).** "yes go, stop marking and start the fixes"; "make sure these fixes arent just
   one-off fixes and the fixes are at the actual root of the agent and wont come up over and over again as they have
   been". His marks: private `marks/candidate1_2026-12-01c_2026-12-01.json`; his notes with each row's face:
   private `marks/c1_noted_rows.txt`.
5. **Next action (one).** Budget set 2026-12-02 (Kylor: "you tell me... this needs to be right"): **300k cap** for this
   gate step, then **500k cap** for Candidate 2; never above either. Run: `python3 -I agents/data_ops/rules/client_voice.py --calibrate --marks
   --cap <his number>` (estimate about 220k: the gold gate reruns because the reader prompt changed, about 108k as on
   11-30; his 20 rows about the same).
   If the checks agree with all 20 of his marks, build Candidate 2 (the 14 model-written rows cost the writer; the 37
   fixed rows cost only the reader and judge), freeze it, and give him a sheet with only the rows that changed plus the
   26 he hasn't read. If they disagree, the prompts change until they agree; no page is written before that.
6. **LOCKED items it touched.** 57: the model writes the face is now "the model writes the kinds code can't word the
   same every time" (Felix's fallback rule, on his marks). Say so to Kylor if he asks; not re-asked.
7. **The round's one review question.** Would Kylor send it: what's wrong, why it matters, who fixes it, on one read?
8. **Reads he allowed and run.** None. L3's samples check (did either order reach eCat later under another
   number) and L4's inventory question (his note on its error-emails row: their daily inventory carries the
   whole catalog, not just two brands) are NOT CHECKED: the Postgres MCP returned "Could not find session" (VPN).
   L4's 156 descriptions are not checked against their website (website check parked).
9. **Rounds and tokens.** No model call this session after the marks. Earlier runs: field 9 of the 12-01 block
   (history log).
10. **Still open, carried.** The 11-25 list (history log); the promo code value isn't in the saved reads; disk 99% full
    and 2,979 private iCloud files dataless (needs about 10 to 15 GB free; nothing deleted without his yes).
11. **His open decisions.** Merge `do/sender-wording`; L14's portal.
    Decided 12-02: stop marking at 25; fixes go in the generator, not per row.
