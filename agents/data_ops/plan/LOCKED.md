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
    - F22's failed tries are named for support;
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
    F22's NetSuite export; whether to tell engineering that Hold for Confirmation orders and Quotes land as Sales
    Orders; whether to tell support or F22 that nobody receives F22's NetSuite error emails today (step 1's live
    read, 2026-11-06).
15. **Cards that offer "Do it for me"** are left as they are in existing designs. No new case asserts an offer to
    change an org (that's the next and later stages).

## Added 2026-11-06 (orchestrator, on Kylor's "figure it out"; closes the next task's two Stop 1 questions)

16. **A clean run's not-checked lines go on its run-record line, not into a note.** A clean run gets a support note
    only when there is something to explain: an open ticket about this very check, an earlier problem now recovered,
    a removal marked intended, or a check that couldn't run. "The note mentions a ticket" alone is not enough; the
    ticket must be about what this run checked. A clean run with nothing else to explain is one run-record line,
    carrying N of M and its not-checked lines. (Items 1 to 3; the re-grounding reviewer's concern.)
17. **The two order headlines are reworded to what we counted:** "Every order your reps sent … reached your ERP"
    becomes "Every order that reached SuperCat from your reps … reached your ERP", and "Every order your reps sent
    from the iPad is in your Orders list" becomes "Every order that reached SuperCat from your reps' iPads is in your
    Orders list", one for one in every case that carries them. This is an approved edit class (call it **F**), logged
    like the others. (Kylor said "sure" to it on 2026-11-05; the quantifier rule needs it.)
18. **The real-name slip in history stays.** One client name reached two commits on 2026-11-05 (`1fa5fe4`, removed in
    `abbc24c`). The repo is private with one collaborator, and porting copies the folder, never the history
    (`PORTING.md`). No rewrite or force-push; the name scan runs over every orchestrator commit too, not only workers'.

## Added 2026-11-06 (Kylor's yes, at the step 1 worker's Stop 1)

19. **The order checks' "What we checked" count lines are reworded to what we counted**, the same way as item 17:
    "N of N orders your reps sent …" becomes "N of N orders that reached SuperCat from your reps …", only where the
    count is of orders that reached SuperCat. Where "sent" comes from the iPad's own record, it stays. One for one in
    every case and test that carries it, logged as edit class **G**. (Kylor chose "Yes, reword them" on 2026-11-06.)
20. **Adding a check's declared not-checked lines where a support note or run-record line had none** is an approved
    edit class, **H** (the worker's "B add"). Each added line must be one of that check's declared `not_checked`
    lines, only in support notes and run-record lines, never on a client card; every wrong answer must still trip.
    (Kylor chose "Yes, approve them" on 2026-11-06, at the step 1 worker's Stop 2, for the 74 additions.)
21. **Item 19 extends to the "Everything else is fine: N of M orders your reps sent …" tails** on the order cards:
    reworded to "orders that reached SuperCat from your reps" only where the count is of orders that reached
    SuperCat; where "sent" comes from the iPad's own record, it stays. Logged as class **G**. (Kylor chose "Yes,
    reword them" on 2026-11-06.)
22. **The six "case lines"** (DO-02, DO-13, DO-14, MS-S1d, MS-S2b, MS-S5c: cases with no check file yet) keep the
    not-checked lines the step 1 worker wrote, as edit class **I**, support notes and run-record lines only. When each
    check is built, its declared `not_checked` list must contain the line, or the line is rewritten then and logged.
    (Kylor chose "Yes, approve them" on 2026-11-06.)
23. **Two charter lines added** (Kylor: "add the lines", 2026-11-06): the CEO's frame under "Why this matters", and in
    "Next": data readiness and repetitive admin work (updating product details, marking items discontinued), each
    change only on the owner's yes. Jobs J44 and J45 added to `plan/SKILLS.md` for them. Writes still wait on Kylor.
24. **The week's order** (Kylor's yes, 2026-11-06; goal: hand the agent to the CEO in about a week, ready the way a
    Felix skill is): (1) the live run of Skills 1 to 5 on four clients, read-only, pulled forward from main track
    step 5; this un-parks item 13; (2) the second track's first item, Skill 10; (3) the handoff package in Felix's
    shape; (4) the intent and health records if time allows, else first on the package's build list. One worker at a
    time.
25. **The week's order, revised** (Kylor: "yes to both, go ahead", 2026-11-06): one **client context record** per
    client replaces the intent record and the health record: integration go-live dates and rules (which order types
    go, what each order needs), who is building it and whether it's in progress, changes marked intended, each feed's
    rhythm. Sources: the server's docs and code history (read-only), call transcripts, HelpScout via BigQuery, Kylor.
    Order: hardening from the live run; the context record; rerun the four clients and Kylor grades; the handoff
    package; the second track (Skill 10) only if the week allows, else first on the package's build list.
26. **Failures before an integration's go-live are build noise, not findings** (Kylor, 2026-11-06: "any errors flagged
    before that integration was wrapped up are null"). F22's 10 failed tries (Oct 17 to 28; go-live Oct 30) are not a
    catch; the step 1 claim is withdrawn. Changing MS-B1's expectation to "during the build, not counted" is approved
    as edit class **J**: a finding dated before the context record's go-live date becomes a run-record line saying
    so, logged. Orders of a type the client's rules don't send (F22: Quotes, and Hold for Confirmation as a sales
    order) are never "stuck".

## Added 2026-11-10 (Kylor, closing the hardening reviews' two open questions before the move to the Mac mini)

27. **An order the ERP rejected gets a client card design** (Kylor: "if an order was rejected, we should be calling
    that out to the client"). An order your ERP refused on the client's own data (for example L2's ship-to rejection,
    $31,219.00) is something the client expected and can act on, so it gets a card design that Kylor reads, plus its
    support note. Still bound by the charter: the card is a design only Kylor reads and nothing goes to a client;
    item 26 still applies (a rejection before the integration's go-live is a run-record line, not a card). A rejection
    on SuperCat's own side (our check, our export) stays support-only.
28. **The four order tests' saved expected answers are updated** (Kylor: "sure, if that is the elite path"): drop
    "Everything else is fine" from F48; add the "Not in your ERP" line to the F44 failed-order case, F48 and MS-S4b.
    Approved edit, logged in `evals/REGROUND_CHANGES.md` the same way as items 17 to 22.

## Added 2026-11-10, later (Kylor, after the Mac mini re-orientation)

29. **Reviews sort findings three ways** (Kylor: "yes", to the three-way review, 2026-11-10; Felix's Phase A gate
    classes "must fix / address during / defer"). **Fix now** blocks the stamp and covers only: a wrong number, date,
    name or cause on an output; a charter or LOCKED breach (item 8 included); a failing suite or gate; a real name in
    the repo; an expectation edit outside item 9's classes without Kylor's yes. **Fix in the next step** doesn't block;
    it goes into the next task note by name. **Defer** doesn't block; it goes on `plan/KNOWN_LIMITS.md` with its
    evidence, and the handoff package carries that list. The verdict is STAMP when "fix now" is empty. A reviewer may
    not hold a stamp over wording that is not wrong.
30. **The path to the CEO handoff, in gated steps** (Kylor: "i need the path that is the most elite and isnt skipping
    steps ... i cannot be getting stuck in rabbit holes"; "yes" to steps 1 and 2, 2026-11-10). Replaces item 25's
    order: (1) finish hardening under item 29; (2) a 90-day HelpScout sweep of pipe tickets (imports, feeds, orders
    reaching the ERP, pictures), read-only through BigQuery, private, by the orchestrator: each ticket tagged covered,
    should-have-caught (becomes a case) or not covered (missing list), and up to two more clients for the rerun;
    (3) the client context record; (4) a fresh live rerun that Kylor grades with `plan/GRADING_RUBRIC.md` (reads need
    his yes); (5) the orders skill taken to accepted first, as the template the other skills follow; (6) the onboarding
    mapper adopted read-only (data readiness), not rebuilt; (7) the handoff package in Felix's shape. Each step has a
    "done when" line and doesn't start until the one before it is done.
31. **Scope is all of a client's data and setup, not only the iPad pipe** (Kylor, 2026-11-10: "yes all data, admin,
    config, etc is all part of this scope, not just ipad or admin work"). Sales Portal imports (orders, invoices),
    Admin Console configuration and every other client data load are in scope for the agent's checks, under the same
    bounds (read-only, one org per read, nothing to a client). Evidence: the ticket sweep (private,
    `reports/ticket_sweep/TICKET_SWEEP_2026-11-10.md`): portal invoice imports were 8 of about 45 pipe tickets in 90
    days, from one platform event.
32. **The rerun adds two clients** (Kylor: "yes", 2026-11-10): F51 (Business Central; nine pipe tickets across
    orders, imports and pictures) and F24 (the open never-reached-SuperCat order ticket), as L5 and L6. Reads still
    need his yes at step 4.
33. **The CEO's frame sets the theme** (Kjael, Friday 2026-11-06, through Kylor): the data ops agent is the
    Q1/next-phase opportunity, giving admins agentic help with operational work, starting from "this error" and "this
    thing isn't working". **1.0 identifies issues; 2.0 resolves them.** Longer term, data readiness is a blocker to new
    business that the agent removes, then routine admin ops, then agents that do data work for teams a client doesn't
    have. Every step of item 30 is judged against 1.0 first: does it make the agent better at naming what broke, for
    whom and why, across all of a client's data (item 31). 2.0 (fixes) stays behind Kylor's decision on writes.

## Added 2026-11-10, step 3 Stop 1 (Kylor's answers; the orchestrator settled the rest from sources)

34. **Step 3's Stop 1 calls.**
    - **Edit class K** (Kylor: "Yes to both", 2026-11-10): the order checks' "between May 10 and November 6" lines
      state the real window they counted (orders submitted at least a day before the run). Logged before and after
      like the other classes.
    - **The one-way case** (same answer): when a file's warnings grew once and never went back, the support note adds
      "whether the file grew or a different file replaced it: NOT CHECKED". Support note only, never a card.
    - **Who may mark a change intended** (Kylor chose it, 2026-11-10): the client's admin, or SuperCat staff on the
      admin's word. Every mark names who, when and its source, or the loader refuses it.
    - **Onboarding inventory is not a feed** (Kylor, 2026-11-10: "that was a one-off import as they are a brand new
      firm and dont have a live inventory feed yet"): for nearly every new client, inventory during onboarding is a
      one-off import SuperCat makes from a raw export. Such a load has no rhythm; a gap after it is never "stopped".
      A live inventory feed exists only where the record says so with a source.
    - **Quotes follow the org's setting, not a guess** (orchestrator, from server code at `9a42cee9c`,
      `OrderExporting.export_order?`): any non-Confirmed order, Quotes included, is held back only when the org's
      "skip non-confirmed orders" setting is on. Where a saved read shows it off, Quotes are meant to reach the ERP and
      a refused Quote is judged like any refused order (item 27). Kylor: research a client fact in code, saved reads,
      calls and tickets before asking him.

## Added 2026-11-10, later (Kylor)

35. **A products file holding only "null" is a finding, never clean** (Kylor: "sure yes", 2026-11-10). MS-S1b's saved
    "clean" answer changes to a finding; approved as edit class **L**, logged. Built in step 4 with the check that
    gives every file type its line (KNOWN_LIMITS row 4 until then).
36. **Every file type the importer takes is in scope, not only orders and invoices** (Kylor, 2026-11-10: "this cannot
    just be narrowed to erp data ... needs to include all of the files we get"). The demo org's import log
    (one read, 2026-11-10, org 143, 2024-01-01 to 2026-11-10) holds 17 file types: Images, Products, Option Images,
    Portal Orders, Portal Invoices, Sales Quotas, Product Stories, Option Groups, Kit Items, Options, Sales Data,
    Customer Payment Information, Inventory, Matrix Options, Territories, Customers, Customer Favorites; plus Contract
    Prices in server code (`app/services/importer/`). Step 4 gives every one a run-record line (what landed, what was
    refused, whether it replaced or added), writes each one's behaviour into `IMPORT_BEHAVIOR.md` from server code,
    and names which types have their own check and which are line-only, as the missing list.
37. **Data moves both ways, every file type, mapped per client, before any load is judged** (Kylor, 2026-11-10:
    "we cannot miss on this fundamental context"; "we get erp data from our clients on some scheduled basis ... we also
    send data or MOSTLY pull data from erp to update things like products or customers or inventory"). Step 4 starts
    with a **client data map** for each rerun client: every file type SuperCat receives (products, customers,
    inventory, stories, options, option groups, matrix options, prices and contract prices, sales data, portal orders
    and invoices, pictures, territories, and anything else in the org's log), its source system, who moves it (the
    client's FTP drop, a SuperCat pull job named from server code, an integrator, or SuperCat by hand), its schedule
    (from the job's code or setting where one states it), whether a load replaces or adds; and everything that goes
    out (the order push, and anything else). Every line sourced like the context record; unknowns NOT CHECKED. Kylor's
    yes to reads for it: Postgres read-only, one org per read through the read guard, up to about 30 reads across the
    six clients (stated at Stop 1 before running), plus HelpScout (BigQuery, read-only) and Fathom transcripts.
38. **The fundamentals are known; never ask Kylor what code or the knowledge base says** (Kylor, 2026-11-10: "each load
    replaces each file it replaces ... this is absolute basics ... you need to review supercat-server ... also we have
    countless kb articles on all of this work"). Binding facts (KB "eCat FTP site", updated Jan 27, 2026, and
    `IMPORT_BEHAVIOR.md`): files go in the org's FTP `/data` folder under fixed names (products, stories, options,
    option_groups, inventory, customers, sales_data .csv), are processed within minutes, then renamed `.bak` (or
    `.failed`, with an import status email to the org's error recipients on any warning or worse); Admin uploads land in the same folder under the
    same name and get the same `.bak` / `.failed` (code check 2026-11-10, supercat_server `9a42cee9c`: the KB's `.ibak` /
    `.ifailed` is stale; `.ibak` only marks products.csv after a multi-part products merge, `org_importer.rb:1848`);
    pictures go in `/images` and option pictures in `/option_images`, picked up every 15 minutes and added; `/reports`
    is where SuperCat leaves files for a client to fetch. **Every new file of a type takes the last one's place and
    is the whole set**: customers and inventory are deleted and reloaded, products missing from the file are marked
    deleted, portal orders and invoices are replaced unless delta imports are on; pictures are the one additive type.
    The public knowledge base (163 articles, saved privately at `~/scratch/dataops/review/kb/`, cited by URL) is a
    required source for every task note, with server code, alongside the KB's file specs, custom-field and order
    export/API articles.

## Added 2026-11-10 (night; Kylor: "yes to both", after step 4's merge)

39. **A turned-away row isn't always a problem: confirm once, then watch what loaded** (Kylor, 2026-11-10: "maybe
    it's like a one-time confirmation that it's fine these 32k rows arent coming in and the core data is"; the same
    for L4's daily inventory file, which covers every product while eCat carries two collections; "yes" to the
    recommendation). When a file's turned-away rows or warnings are for things outside the client's catalog (an item
    that isn't an active product, a product eCat doesn't carry) and the rest loads, the output is a **confirm-once
    question**, never a finding on every run. Once confirmed (a mark in the client context record, by LOCKED 34's
    rule: the client's admin, or SuperCat staff on the admin's word, with who, when and source), the agent stays quiet
    on that pattern and speaks up only when it changes: what loaded drops, or a new reason appears. So the check
    counts **what loaded**, not only what was turned away. Rows that should have matched (a customer code eCat doesn't
    have) are sorted apart and stay a question for the client. Evidence (private reads, 2026-11-10): L6's sales data
    loads 39,087 lines for 3,367 of 3,477 customers while about 32,600 are turned away each day; L4's inventory file
    has about 896 lines a day for products eCat doesn't carry, against 1,033 products. This changes saved answers
    (LOAD-sales-dropped and its pair; RV1's warnings findings on L4): **edit class M**, logged before and after like
    the other classes.
40. **Every finding is written so a person can read it, in five parts** (Kylor, 2026-11-10, on a page of run-record
    lines and support notes: "reads like only a robot can understand ... wouldnt be sensible to a client"; he wants
    to see "surface data issues to a client, suggest fixes, tell them how to do it, or tell us if they approve, the
    agent fixes it, tells what to fix on their data pipeline, how we could fix it for them on the pipeline side";
    "yes" to the recommendation). The parts: **what happened; what it means for you; how to fix it yourself; or
    approve and we fix it; what to change at the source, or what SuperCat changes on its side.** A part with nothing
    true to say is left out, never filled. The client data map (item 37) says whose side a problem is on: a problem
    in a SuperCat-run job goes to SuperCat, not to the client. The proof (the per-load lines, the counts, what wasn't
    checked) stays underneath for support. What does **not** change: every card is still a design only Kylor reads
    and nothing reaches a client (charter; item 8's card rules stand); the agent writes nothing to an org, so "approve
    and we fix it" is wording only and item 15 holds for anything beyond wording (2.0 stays behind Kylor's decision on
    writes). Changing a saved card or note into this shape is **edit class N**, logged before and after. His page:
    private `reports/wireframe_today_2026-11-10.html`.
41. **Confirm-once: Kylor's three Stop 1 answers** (2026-11-10, on the builder's Stop 1 questions,
    `plan/stops/readable-findings_stop1.md` section 7). (a) A confirmed pattern speaks up when what loaded falls 10%
    or more below the count at confirmation, on any one load. (b) A confirmation may list specific customer codes,
    never the reason as a whole, and any new code asks again; the card says that only the codes in the lines the log
    shows can be seen. That one sentence is allowed on a confirm-once card as a plain fact, as a named exception to
    item 3 (what we can't see goes in the support note and the run record, never on a client card). (c) Yes to the four declared count reads (inventory for L4, L6
    and L1; sales data for L6), through the read guard, one org each, saved privately with receipts.

## Added 2026-11-11 (Kylor, the two calls carried since step 5's Stop 2)

42. **Two calls before the graded rerun** (Kylor, 2026-11-11, in chat).
    (a) **No confirm-once question about inventory lines outside eCat for L1, L2 and L4.** Kylor: "no unless they fail
    in relation to their product file, as they are sending us source raw inventory data (needs to be validated) and
    not all of their entire product line is in ecat, so unless it's a warning or failure, safe to assume we dont need
    to flag". For those three clients, an inventory line naming an item that isn't an active product in eCat is
    expected without a mark: no question, no card; its count stays on the run record and in the support note as proof.
    A line for a product that **is** in the client's eCat products file (should have matched), and any other warning
    or failure, keeps its finding. The other outside-the-catalog lines on those clients (L2's Product Stories, L4's
    hand-built Products file) are not inventory: where the data map says SuperCat makes the file, they go to support
    "On SuperCat's side" (item 40), never as a client question. L6's sales and inventory question is not covered by
    this call. Changing those saved answers is **edit class O**, logged before and after.
    (b) **L5's empty files are a client card** (Kylor: "yes this is a client call out"). The null and empty files EL1
    names on L5 become a client card design in five parts (item 40), read only by Kylor like every card; its "at the
    source" part names which of the two senders (L5-M1) sent them, or says that is NOT CHECKED in the support note.
    Changing EL1's reader on that finding from support to client is **edit class P**, logged before and after
    (KNOWN_LIMITS row 17 closes when it merges).

## Added 2026-11-11 (Kylor, at the follow-ups' Stop 1)

43. **One question and one fixed reply on every client card** (Kylor, 2026-11-11, on the cards the one-question lint
    tripped). (a) "If only some, tell us which" is folded into the one reply instruction ("fold into one reply
    instruction"). (b) The "If any were real, tell us" line about orders that look like tests leaves the card; those
    orders become a confirm-once question of their own, held until the main card is answered, and the client's yes is
    a mark in the client context record (item 34's who, when and source) naming those customers only (Kylor: "useful
    to call out for a one time confirmation ... the thing is how we injest their answer and make sure its not flagged
    moving forward"). "Because" is banned on client cards, so the card reads "...off your Orders list: they look like
    test orders." (c) A repeated reply instruction is dropped ("approved"). (d) Every client card has exactly one
    reply instruction from a fixed set ("Done", "This is expected", "These are tests", "Do it for me", "I'll do it
    myself"), each with its next step in the support note; the agent still checks the data rather than trusting a
    "Done" (Kylor asked for "the most elite path for this being a headless agent and commercially sellable"; the
    orchestrator's recommendation, taken). The charter lint enforces it. These edits are **edit class 43**, logged
    before and after.

## Added 2026-11-11 (Kylor, at the rerun's Stop 2)

44. **Inventory lines outside eCat are quiet for every client, L6 included** (Kylor, 2026-11-11, in chat: "yes [L6]
    inventory goes quiet, if you think there is a determanistic way to include that in the ops agent"). Item 42(a)'s
    rule becomes the rule for every client, not a list of three: an inventory line naming an item that isn't an active
    product in eCat is expected without a mark, with no question and no card; its count stays on the run record and in
    the support note. It is deterministic: the import log names the item, and the client's eCat products decide whether
    it is carried. No model judges it. What still speaks up, unchanged: a line for an item that **is** an active product
    in eCat, or that the same run's products file turned away; any other warning or failure; and the what-loaded count
    (item 41) falling by 10% or more. L6's sales question stays: this call covers inventory only. The rerun's read list
    (63 of 76, `do/rerun` `95f2a15f9`) had Kylor's yes, with two task-note corrections accepted: L6's no-export line
    is L6-T1, and the held-orders read is off L4 and L6. Changing a saved answer for this is **edit class 44**, logged
    before and after.

## Added 2026-11-11 (Kylor, grading the rerun)

45. **Plain output in three parts; correctness is ours, not Kylor's** (Kylor, 2026-11-11, grading the rerun page;
    private grades file `rerun_grades_2026-11-11.md`). He graded 16 of 23 and stopped. All 16 were "don't send": "this
    reads like only me and the agent could understand, i wouldnt even send this internally". On anything wrong: "no
    idea this is for you to uncover and figure out, not me". On the shape: "the whole thing around this is to be:
    -what is wrong -why it is wrong -how we can fix it or what you need to do to fix it or apporval we need to fix it
    for you". On the so-what: "some admins would have no idea what the 'so what' even means".
    (a) **Every client card has three parts, in this order:** what is wrong (the thing by name, in the client's words);
    why it matters (what it costs them, said for this finding, not in general); how to fix it (their steps, or the one
    reply that has us do it, and what we then do). This replaces item 40's five parts on client cards; "at the source"
    becomes a step under how to fix it. Item 43's one question and one fixed reply stand. A finding that can't say
    why it matters to the client isn't a card: support only.
    (b) **Every support note has the same three parts, written for support**, then one plain line on what couldn't be
    checked. Internal vocabulary never appears on a card or a note: check names and ids, context-record ids, "Verified" or
    "Inferred", "evaluated N of M", "finding", "for review", "the X check sorts these". Sources, receipts and counts go
    in the proof underneath, folded.
    (c) **Correctness is verified before Kylor sees a page.** A fresh session re-derives every number, name, date, cause
    and step on every output from the saved reads and server code, and the page marks each output checked. Kylor is
    asked only: would the reader understand it and know what to do; send or don't send; what would you change. The
    rubric's "is anything wrong" question leaves his page.
    (d) Every "don't send" here becomes a trip case through the plain-words gate in (b), not one case per item.
    Changing a saved answer for this is **edit class 45**, logged before and after.

46. **The wording page, the ticket census, and the orchestrator's calls** (Kylor, 2026-11-11, in chat: "just do
    whatver you believe is the most ELITE", on the open asks; and "this will need to be a probalistic (potentually)
    agent following this determanstic work"; and on scope: "90% of the helpscout support and onboarding questions are
    data-related and these just solve for a few order examples and like a few customer nuanced questions").
    (a) `COMMUNICATION.md` is adopted: the shape, the reader, the word list, and the rules for a model that rewords.
    The charter lint enforces its word list on every card and support note. It changes only through a LOCKED item.
    (b) **A full ticket census runs** (`plan/tasks/TICKET_CENSUS.md`): every HelpScout ticket in the window, not a
    keyword sample, sorted by the question asked and by whether the agent could answer it. The Nov 10 sweep counted
    about 45 of 439 tickets as "pipe" and the built skills cover about half of those; the census decides whether 1.0
    grows from "watch every import" to "answer a data question" (the charter's second way in), and re-scores the job
    matrix with counts. Read-only BigQuery; ticket text stays private.
    (c) Shapes and wording at a builder's Stop 1 are the orchestrator's call against `COMMUNICATION.md`; Kylor sees
    output only after the verifier (item 45(c)), and grades only readability and send.

## Added 2026-11-12 (orchestrator, at PLAIN_OUTPUT's and TICKET_CENSUS's Stop 1; LOCKED 46(c))

47. **Four calls from the two Stop 1 reviews** (the orchestrator, under 46(c) and Kylor's "just do whatver you believe
    is the most ELITE"; not open questions).
    (a) **A "This is expected" on a line that names items marks those items only.** When the line names specific item
    numbers (a related item eCat doesn't have, an item outside the catalog), the mark in the client context record
    names those item numbers, with who, when and source (item 34); a line naming a new item asks again. This narrows
    item 39's one mark per file type for these lines, as 43(b) did for test-order customers: a mark for a whole kind of
    line would silence a product the client meant to sell. Changing a saved answer for this is **edit class 47**,
    logged before and after.
    (b) **L1's Sales Portal invoice and order rhythm is Verified.** The context record's data map already has both
    schedules Verified from the deploy config (L1-M3, L1-M4); the rhythm lines (L1-D3, L1-D4) said Inferred on fewer
    sources. They become Verified with the deploy config added, so the missed-loads check watches both from October
    20. Built on `do/rerun`; any new missed day it finds goes through the verifier like every other line.
    (c) **L6's sales confirm-once question stays in the support note.** The sales line is support only under 45(a)
    (no cost to the client can be said), so item 39's question has no card. Nobody asks it now (nothing goes to a
    client). Until a mark exists the agent stays quiet on that line and speaks up only on item 44's rule: what loaded
    falls by 10% or more, or a new reason appears.
    (d) **How the census counts a data question.** A ticket is a data question when the answer is in the client's
    data, files or settings, including a how-to whose answer is about their data ("prices come from your products
    file"). Account records (logins, users) and requests to change data or settings ("copy this user group") are
    counted as their own two bands, never folded in or dropped, so the census shows the share three ways: pipe,
    catalog, orders and settings; plus account records; plus change requests (the charter's "Next" admin work).
    Tickets from SuperCat's own staff with no client question are set aside and counted.

48. **Two lines added to `COMMUNICATION.md`** (the orchestrator, at PLAIN_OUTPUT's Stop 2, under 46(a) and (c)): a
    support note talks about the client in the third person, with the ERP by name; counts that show how we checked
    ("855 of 857 orders") go in the proof, not on a card or in a note's three parts. Changing a saved answer for this
    is **edit class 45**. Also: a real order number in `plan/reviews/do-context-record_round2.md` was masked on main
    (it stays in git history; nothing outside the repo copies it).

## Added 2026-11-13 (Kylor's north star; the orchestrator re-grounds)

49. **The lead output is the per-client import account; cards are rows under it; the census picks the next checks**
    (Kylor, 2026-11-13: "this still seems to be down the rabbit hole of just some very nuanced orders and random
    customer one off things"; his north star, now the top of `CHARTER.md`, with his yes).
    (a) **One page per client per period accounts for every import, both ways:** each file and ERP feed coming in
    (customers, products, inventory, prices, pictures, Sales Portal sales) and orders going out. One plain line per
    file: did it arrive on schedule, what came in, what didn't and why, whether a change looks intended. "All flowing"
    when it is. This page is the run record made readable, and it is what Kylor grades first.
    (b) **Exceptions sit under their file's line as rows**, never as the page's headline: the order and customer cards
    (items 27, 40, 43, 45) keep their three parts and one reply, but a reader meets them only inside the line they
    belong to.
    (c) **Before anything is flagged, the client's recent HelpScout tickets and recorded calls are read for context**
    (the saved census pull, Fathom). A row that tickets or calls already explain says so in one line ("known: being
    built", "known: fixed Nov 4") and is not raised as new.
    (d) **Products by name or description, item number second.** Where the saved reads have no name, the row says so
    and the read that would add it is listed for Kylor's yes.
    (e) **The census decides which checks get built next** (ranked by issue, band 1; item 50). No check is built
    because one client card asked for it.
    (f) A fresh verifier re-derives every page before Kylor sees it (item 45(c)); Kylor grades readability and send
    only.
    *2026-11-18, night (Kylor, through the orchestrator): the client page carries no support section; support file
    instead.* No "For SuperCat support", no "What we couldn't check", no code conditions with file and line, and no
    "More on this file" unless a line tells the client something they act on: each client page keeps only the issue,
    what it means and what to do. Those lines go to a separate private support file per run, one section per client
    (`import_account_<day>_support.html`, beside the page), so the LOCKED lines that send what wasn't checked to
    support still hold: support gets them there. His words: "so why are there support subsections? like isnt this meant
    to be client facing". The same night, the orchestrator's measures for his "still so ungodly long" (the number is
    ours, not his): a fix step prints only the conditions that fail or aren't known for its order, and a client's
    headline plus visible rows hold at most 250 words (`rules/test_face_budget.py`; COMMUNICATION.md, "The client page
    is short"). *Attribution corrected 2026-11-19 by the orchestrator's audit.*

50. **Three branch and census calls** (the orchestrator, 2026-11-13, on Kylor's "Decide what happens" and "You make
    the census's two counting calls").
    (a) `do/rerun` and `do/rerun-verify` are squash-merged into main as one commit (`877a96f6f`), so the commits that
    held a real customer code stay off main; both branches are deleted. No separate reviewer round: Kylor's
    re-grounding supersedes the rerun's grading step, and the orchestrator re-ran every suite and the name scan.
    (b) The census is finished (905 of 905) and squash-merged (`7923d1189`). Call 1: the 59 automated feed emails stay
    out of the question count and belong on that client's import account as inbound signals. Call 2: band 1 counted by
    issue (51.4%) ranks 1.0 work; bands 2 and 3 rank nothing in 1.0. The census does not change the charter.
    (c) Step 5 of item 30 is done as a step (reads ran; outputs graded twice, none sendable); the next step is the
    per-client import account (`plan/tasks/IMPORT_ACCOUNT.md`), before step 6.

51. **The north star's stages run the plan, and a gate holds it** (Kylor, 2026-11-13: "does the charter reflect this
    thinking ... as we keep keep keep getting caught up in this same loop"; with the CEO's commentary he relayed).
    (a) `CHARTER.md` "Where this is going" is the north star's table: 1.0 Identify (NOW), 2.0a show and reply (gate: the
    alert channel), 2.0b fix (gate: writes), 3.0 data readiness then running the integration (after 2.0 unless Kylor
    moves it). Its "Who reads what" table leads with the import account.
    (b) `PATH.md`'s main track follows it: 5b the import account (NOW), 6 "1.0 done" (rows ranked by the census, on a
    schedule), 7 the CEO package; 2.0 and 3.0 are gated, not scheduled. The old step 7 (adopt the mapper) is 3.0.
    (c) `plan/check_path.py` fails unless the NOW task note carries "North star stage: 1.0|2.0a|2.0b|3.0", and the drift
    check's first question is which import-account line the work moves.

## Added 2026-11-17 (Kylor's first read of the six import account pages)

52. **A file is judged against its own rhythm; the page leads with what needs the reader** (Kylor, 2026-11-17, on the
    v0.5 pages after five verifier passes: "why does it say things like 'this period'"; "not all of our clients have an
    automated pipeline ... WHY?"; "if they had a successful import on the last one, then who cares?"; "what does 'cant
    see' even mean?"; "wouldnt the fix be to suggest requiring order fields"; "it still reads like only a supercat admin
    could understand").
    (a) **Rhythm.** Every file gets one: automated (daily, twice daily, weekly or monthly, from its load history and the
    context record), by hand, set at setup, or follows products (stories, pictures, option files, and any file the
    context record ties to new products). An automated file needs attention only when its latest expected load is
    missing or failed now, or more than one of its last seven expected loads was missed; a missed night followed by a
    good whole file is a detail, never the line. A by-hand file shows its last update and is never "missed". A set-at-
    setup file says so with its month. A follows-products file needs attention only when products added since its last
    update lack it. "This period", "since at least" and "as far back as we read" leave the page; the read window is
    said once, in the footer.
    (b) **Status words**, replacing the set in the Stop 1 ruling: Up to date, Needs attention, Confirm (a yes or no the
    client can answer, with what happens on yes), Set at setup, Not set up. "Can't see" is never a status: a file that
    landed is judged by what landed, and what couldn't be read goes in a "What we couldn't check" section for support.
    (c) **Layout.** The page leads with Needs attention and Confirm rows, each saying whether it is coming in or going
    out; everything Up to date collapses into one list below. Files keep a fixed order by kind, not by status.
    (d) **Rows are written for the client.** What's wrong in one plain sentence (customer, amount, date); order numbers,
    reps and import messages in the details. Where a setting would stop it happening again, the row has two fixes:
    this one, and the setting. A Known line shows only where it changes what the reader does; internal facts (a retry
    change still open, what we can't count) go to the support section.
    (e) The finer layout of coming in and going out is parked (Kylor: "no need to focus on niche little ui/ux things
    for now").
    *Amended by item 53 (2026-11-18): where Kylor's words of that day differ from this item's, item 53 wins.*

## Added 2026-11-18 (Kylor's read of the import account pages; added by the builder on the orchestrator's instruction)

53. **Where Kylor's words of 2026-11-18 differ from item 52's, his words win** (`plan/tasks/IMPORT_ACCOUNT.md`, "v0.7:
    Kylor's read of 2026-11-18", which holds his nine calls in full). What changes against 52:
    (a) 52(a)'s rhythm words for the reader: "sent by hand" is "Manual import; last updated <day>"; "Set at setup" is
    "Live", with when it was loaded; "follows products" is not said, the line says when it last updated.
    (b) 52(a)'s "a follows-products file needs attention ... when products added since its last update lack it":
    products without a main picture or a story are Confirm, never Needs attention; "these are right as they are" stops
    the flag for those products. Needs attention is kept for what costs the client an order or data.
    (c) 52(d): a row opens with the issue itself in one plain sentence, then why it matters, then the fix as numbered
    steps that say where to click; a count that names no issue is a detail. An open ticket on the issue is named on
    the row; otherwise "nothing on record". Changed 2026-11-19 (Kylor, "overall so much
    better", naming an "On record" line among the "client-facing things" clients won't follow; COMMUNICATION.md "Plain
    words"): the "On record" line goes to the support file. The exception (it stays where the record changes what the
    client does) is the builder's, not his words.
    (d) Item 44 for the reader: an inventory file that lists items eCat doesn't have is never flagged and never called
    skipped; at most one neutral line in the details.
    (e) A Confirm row draws its reply choices (yes and stop flagging; no and fix it; notes). Drawn only: nothing is
    wired and nothing is sent, so bar condition 6 and the charter's "nothing reaches a client" are unchanged.
    (f) A file is listed only for a product the client subscribes to; tickets and HubSpot activity are read before
    anything is flagged.
    Built one page first (L1, `rules/import_account.py` `V07_PAGES`); the other five keep item 52's words until Kylor
    has read the sample. Changing a saved answer for this is edit class 49.
    *2026-11-18, evening (the orchestrator, under `plan/PROCESS_REVIEW_PLAN.md` §14 A and D): Kylor read the L1 sample
    that day ("it looks fine", "too in the weeds"), so "the other five keep item 52's words until Kylor has read the
    sample" is retired: the next round builds L2 to L6 to this item. No freeze is required first; he is asked to freeze
    a page each time he reads, never waited on. This item also authorises adding his wording calls of 2026-11-17 and
    2026-11-18 to `COMMUNICATION.md` ("Kylor's wording calls"), which the builder and the check read from now on.*

54. **Sentences come from one pattern list, not composed in place** (Kylor, 2026-11-18, evening, on an approach he
    proposed: "we could implement this approach (similar to felix) instead of relying on a communications standards
    doc (this will likely need to be tuned based on future edits and feedback i have)"; then "should we wait to apply
    the above until the builder finishes and i provide feedback so you can encorporate that"). Measured then: the six
    v0.7 pages held 313 distinct sentence shapes.
    (a) `rules/import_account.py` stops composing sentences on a v0.7 page. Each situation has one pattern with
    named slots for its facts (date, count, amount, ERP name, customer, file), in one table; the status words and
    rhythm labels of the wording table are part of it. A v0.7 sentence not rendered from a pattern fails the build.
    (b) A situation with no pattern fails the build and is listed for Kylor with the facts it would use; it is never
    moved to "What we couldn't check" (that section means a read we couldn't make).
    (c) `COMMUNICATION.md` carries the readable copy of the pattern list, generated from the table; a test fails if
    the two differ. Its section "When a model writes or rewords" comes out: no model rewords a page. "Kylor's wording
    calls" stays as the record of his calls the patterns cite.
    (d) A change to a pattern's words alone is a wording change (the fast path, `plan/PROCESS_REVIEW_PLAN.md` §14 B).
    A change to a slot's fact or a status rule is not.
    (e) Left alone: `plain_words.py`, `banned_claims.json`, the old card statuses in `templates.json` and their golden
    cases. Changing a saved answer for this is edit class 49.

55. **A step ends by count, not by feel** (Kylor, 2026-11-18, late: "feel like we're doing the same thing again where
    we loop and loop and loop without using the charter ... we've been reviewing these same things for like 5 days
    straight now"; "yes agreed, last round on the six then fleet line"; "yes" to the four rules below).
    (a) **Each sample gets one build, one check and one read by Kylor; then the work moves on.** Step 5b ends when the
    pattern list exists, the six pages are checked once and Kylor has read them once. "Reads as is" is judged at the
    end of 1.0, across the fleet, on the pattern list, not on one sample.
    (b) **Feedback builds up instead of being re-litigated:** each note of Kylor's becomes a line in the pattern list
    (item 54) and applies to every client from then on; nothing is fixed page by page.
    (c) **Every step states its budget up front** in sessions and tokens; reaching it means stop and bring Kylor the
    choice, never "one more round".
    (d) **The drift check asks at every start: "Is this the same sample being reviewed again?"** If yes, stop and say
    so. No step reopens the six pages after this round; wording goes to the pattern list, facts through one check.


56. **Fix the plumbing, not the page** (Kylor, 2026-11-19, evening, after reading the fourteen pages: "i want you to
    fix the plumbing before you fix one off wireframes, why were all of these so wromg amd how do we fix them . we
    keep getting in this rabbit hole of fixing one off stuff versus fixing root causes"; "go" to the plan below).
    The five root causes and their fixes are in `plan/tasks/PLUMBING.md`. Binding:
    (a) **One message catalog, from eCat's own code.** Every warning and error the importer and its model validations
        can write is listed once, from `supercat_server` (git show only): what eCat did (line refused, one value
        dropped, file skipped), who fixes it, and the values to pull out. Rows are rendered from the catalog; item
        54's situation patterns stay only for what is not an import message (orders, rhythm, status words). A row that
        cannot show its value (the bad email's line, the picture name, the customer number, the full ERP reply) fails
        the build. eCat's own line number is checked before it is repeated.
    (b) **Live at build time, judged on the latest file.** This amends 49's "built from the saved reads": a build
        reads live through `rules/read_guard.py` (SELECT only, one org per read, LIMIT, window), and a problem is open
        only if the latest file of that kind still has it. Earlier ones are history in the support file.
    (c) **Context closes rows.** Anything a ticket, an email or a later file shows handled goes to the support file
        only; no pattern turns a handled thing into a question.
    (d) **Each check names the setups it applies to**, read from the org's own settings (orders sent to an ERP or by
        email, Sales Portal on, options used, an order item number script); outside them it does not run.
    (e) **Two new gates fail the build:** "still true on the latest file" (a live re-read of every Needs attention
        row) and "names the real value". No placeholder row ("Not written yet") is ever rendered; 'Draft' allows none.
    (f) **Kylor's notes of 2026-11-19 are regression cases** (`plan/tasks/PLUMBING.md`, "Regression cases"): if any comes
        back, the build fails.
    (g) No page is edited by hand. If a page is wrong, the fix is in the catalog, a read, a gate or a rule.

57. **A model writes the client's words; a cold reader fails the build** (Kylor, 2026-11-30, after reading the 11-25b
    pages: "wording is still too confusing and nuanced ... you are doing a horrible job of wording it as if i were a
    client of supercat"; "yes" to a model writing rows and a cold reader that fails the build; "make sure ... in
    contrast with felix"). Plan: `plan/tasks/CLIENT_VOICE.md`.
    (a) **Amends 54(c):** a model now writes each row's face from the row's facts. Facts, values and what each choice
        does stay in code; the model never types a figure, name or code (Felix ADR 007).
    (b) **Gold rows first:** one per kind of problem, marked up by Kylor, are the reference every row is scored against.
    (c) **A cold reader gates every row:** no eCat background, must say what's wrong, what to do and who does it from
        the face; with Felix's six measures, average 0.8 or more and no zeros. One rewrite, then the build fails.
    (d) **No self-reference** on a client row ("this page", "we", "I"); dismissals say "Stop flagging it".
    (e) **Where the file comes from leads the fix, and two admins read every row** (Kylor, 2026-11-30, second read:
        "are they doing one-off manual customer file imports or are we getting it from them daily, which changes the
        fix"; "this needs to land for both", a ten-year admin for whom "its just been working" and a technical one
        with their own API). Every row's second line says how its file arrives; the cold reader runs as both admins.

58. **My row-by-row self-review gates a page, not the model checks** (Kylor, 2026-12-03: "yes" to "should a page be
    ready to send once I've checked every row against your ten rules and live data, instead of once the model checks
    pass?", after the capped c8 run spent 200,519 tokens and checked no row because the marks gate compared today's
    code with frozen old rows). Amends 57(c): the cold reader and the marks gate stop gating pages; they spend no
    tokens unless Kylor asks. A page is shown to Kylor only when every row passes his ten rules (`plan/tasks/
    SELF_REVIEW.md`) with each claim checked live; fixes stay in code for every client, with tests.
