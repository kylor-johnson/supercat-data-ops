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
- **Six communication measures,** scored by people in the WP03 review: directness, significance, coherence,
  actionability, professional writing, proportionate depth; 1 / 0.5 / 0; pass = average 0.8 or more, no zeros
  (`EXPERIENCE_SPEC.md` §15). `communication_v1` in `standards/evals/judge.py` is only the rubric profile that lets a
  model judge score prose quality, calibrated against those human scores; it does not name the six (corrected
  2026-11-30 on re-check).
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

## Kylor's second read of the gold rows (2026-11-30): "so much better", two more rules

- **Every row says where its file comes from, and the fix follows from it** ("are they doing one-off manual customer
  file imports or are we getting it from them daily, which changes the fix"). Five sources: uploaded by hand (fix it
  once, it holds); sent on its own by the client's system (fix it there; eCat-only changes are undone by the next
  file; SuperCat offers to find out what sends it); pulled by SuperCat from their system (fix it there); made by
  SuperCat from their spreadsheet (fix the spreadsheet or send the values); orders going out (fix the order, send it
  again). The source comes from the file's own history, never guessed; who sends it is named only when known.
- **Two admins read every row:** one who has used eCat for ten years and never touched the setup ("its just been
  working"), and one who built their own feed and is technical. Plain words on the face; the exact file, column and
  folder in Details. The cold reader runs as both; a row fails if either can't say what's wrong, what to do and who
  does it.
- Gold rows v2: private `runs/gold_rows_2026-11-30/gold_rows_2026-11-30_v2.html` (source `gold_rows_src/rows_v2.py`).

## Voice (decided here, from Felix's open X11 and Kylor's 11-30 note)

No self-reference: never "this page", "we", "I". A dismissal is "No change: ... Stop flagging it." Who acts is
"SuperCat" or "Your team". The client's systems are "your".

## Review of the gold rows and the Felix read (2026-11-30, late, fresh orchestrator; Kylor's "review this work yourself")

Every fact on the 21 gold rows re-checked against the 11-25b data (`runs/import_account_2026-11-25b/L*.json`, its
support file, the context records) and supercat_server `all/master` (git show only). Fixed in private `rows_v2.py`:
- L2 customers: "Your team uploads it by hand" named a sender the record doesn't know (L2-D6 "how: unknown"); now
  "uploaded by hand, not on a schedule".
- L2's four order rows: "through the connection your team set up" was wrong; the record says SuperCat engineering built
  and runs it (L2-P3, Inferred). Dropped.
- L4 picture: "damaged" was a guess; eCat only says it couldn't read it. Now "eCat couldn't open its picture file."
- L7, two "same shape" lines: its products don't "come in on their own" from X3; SuperCat's X3 job pulls them (L7-D1).
  Fixed; the fix is still in X3.
- L9 invoices: "came in on its own from your system ... someone set that up" is not on record (L9-D6, Inferred; its
  sister files were uploads while the portal was set up). Now says what sent it isn't on record; choices cover both.
- L14 empty files: "every day since November 10" claimed more than the read (the last 10 files); now "the last 10
  files (November 10 to 19)".
- Checked and right: amounts, dates, counts, order numbers and reps on all 21; QuickBooks's needs; Bill to code, Resend
  order, Order Recovery, Error email recipients, 12 pictures and Skip Non-Confirmed Orders (staff only); "the Admin
  Console shows the warehouse / promo code on the order but can't change it" (`_form_order_info1_v2.html.erb:120-127`
  shows additional fields read-only; no edit field). I first marked that one wrong from the old layout's views and
  reverted it. L2's promo reason is right (the raw reply holds "Invalid Promo Code").
- Felix: one correction, above (the six measures are §15's, scored by people; `communication_v1` is only the judge's
  rubric profile). ADR 007 item 5, `compose_prompt.rb:37`, the slot repair prompt, R01 to R11 with `avoid`, §14 pass 3,
  X11, X13 and CONTRACT "Never emit to the rep" hold; branch counts 328 and 279 hold.

## Step 2, built (2026-11-30, late, the orchestrator)

**Where the model runs (step 2c, decided):** the build calls the `claude` command on Kylor's Mac (`claude -p`: his own
login, no key in any file; no tools, settings or MCP; about 600 tokens of overhead a call). Not an API script (no key
here, and a key may never be in a file); not subagents (every page would pass through the orchestrator's context, and a
later session couldn't rerun it). Every call's tokens go to the run's `voice_log.jsonl`; a cap in code
(`DATAOPS_VOICE_CAP`, 550k) stops the build; answers are cached by input under private `runs/voice_cache/`, so a
rebuild of unchanged rows costs nothing and `--voice-offline` rebuilds from the cache alone.

`rules/client_voice.py`, `--voice` on `rules/import_account.py`, tests `rules/test_client_voice.py` (no model call):
- **Facts** (`sheet`): each row's cited facts with their printed value; the build now exports every fact's value
  (`fact_values`) and a row's "again" facts (`again_cites`).
- **Where it comes from** (`source_of`): by hand (the client named only where the record says so), on its own from
  their system, pulled by SuperCat, made by SuperCat from their spreadsheet, pictures, orders going out, stopped
  (unknown sender); from the line's sender and rhythm, never guessed.
- **What each actor can do** (`actions`), for every client: one "No change"; no "your team" choice for an order field
  the Admin Console can't change (warehouse, promo code); "SuperCat removes it" where blank clears it; "SuperCat finds
  out what sends this file" where a file comes on its own and no one knows what sends it; a picture SuperCat uploads
  comes to SuperCat as a file; "send SuperCat a file" kept; at most four.
- **Writer:** one call per page with the gold rows of the kinds on that page; cites `{f12}` only; each choice keyed.
- **Code checks:** every id exists; no digit, code or name typed; every action worded, by its actor; "Stop flagging
  it."; the never-say list; Admin Console places from the link table only; word budgets.
- **Cold reader** (two admins) and **the six measures** against the gold row of the same kind; one rewrite; a row still
  failing fails the build by name and shows "Writer check failed" on the private page.
- Rendered: head, how the file arrives, steps, choices with their action keys; Details keep the build's records plus
  today's exact steps (file, column, folder) for the technical admin.

**First full run (2026-11-30, late):** private `runs/import_account_2026-11-30v/` (page, support file, `L*.json` with
each row's written face, cold reader answers and scores, `voice_log.jsonl`). 77 model calls, 503k tokens, plus one
calibration call (15k): 518k of the 550k cap. Stopped there (LOCKED 55(c)).
- 51 rows: 17 pass every gate; 25 fail (23 of them the ten-year admin's cold read, 9 also the six measures); 9 were
  stopped by my own over-strict code checks (a place followed by more words, a setting row with no file, a field word
  as a fact) before the cold reader ran: checks fixed, those rows wait on the next run. Six-measure average 0.89 over
  the 42 rows scored; 8 under 0.8.
- **The cold reader, calibrated on the gold rows:** it passes 18 of 21. The three it fails (the warehouse groups, picture
  links from a catalog system, empty choice lists) are the same kinds that fail on the pages. It is also noisy: L13's
  three history rows use the gold row's own source wording and fail, while the gold row passes. One read is not a
  stable gate.
- **The orchestrator's read of all 51 rows:** plain, problem first, how the file arrives, who acts; far closer to the
  gold than 11-25b. Faults, fixed in `actions` for every client (take effect at the next run): a value box on a rename
  SuperCat does ("type the correct names"); a customer-number box before the ERP has the customer; a box per empty
  choice list where one attachment does. Not fixed: picture rows run long (two steps, four choices); L12's picture
  source line is hard to follow; L11's 12-picture setting lost its number (the limit fact isn't on the sheet).
- **Next (Kylor's call, over budget):** rerun only the rows that didn't pass, with the cold reader as a majority of
  three reads and the gold rows shown to it as calibration; about 200k to 250k tokens.

**Rerun of the rows that didn't pass (2026-11-30, night; Kylor: "do it", about 200k to 250k):** private
`runs/import_account_2026-11-30w/`. New: `--voice-keep` (rows that passed and are unchanged keep their face); the cold
reader as a majority (a row either admin fails gets two more reads, passes on two of three) and shown two gold rows as
the bar; boxes the client can't fill removed. 297k tokens, at the 280k cap plus a partial page lost when Claude Code
updated itself mid-run (the `claude` command vanished for a moment; the build now waits and retries).
- 29 of 51 rows pass every gate (17 kept, 12 of 18 rewritten on L1 to L9). 6 rewritten rows fail, rightly on the
  orchestrator's read (L5's picture choices overlap; L3's "nothing upstream changes"; L2's warehouse row; three long
  picture rows). L10 to L14 (16 rows) keep the first run's words: the cap was reached during L10's third cold read.
- Found and fixed for every row: the writer copied the gold rows' `<a>` link marker onto one face (L2); `fill` strips
  it and the never-say list refuses markup.

## The reader's view fixed before any rerun (2026-12-01, the orchestrator, Mac mini)

The 22 rows that didn't pass on 11-30w were read first (and the 29 that did). Most failures were the reader's setup,
not the writing: the cold reader saw only a row's face, while LOCKED 57(e) puts the item list and the exact file,
column and folder in Details. So it failed rows for "Details lists each", "and 3 more", a folder with no path, and
not knowing what picking a choice does. Changed in `rules/client_voice.py` (every client, every row):
- **The reader sees what the page shows:** each row's Details (`details_of`, now the one source for
  `import_account.voice_details` too), and how the page works (choices are replies SuperCat acts on; "Stop flagging it"
  means the row won't come back). The ten-year admin still judges the face and may rely on Details only for the list
  of items; the technical admin may use Details for the exact file, column and folder. The judge (six measures) still
  scores the face alone.
- **The majority read is one function** (`_cold_votes`), used by the pages and by the new gate.
- **A gate before any page:** `calibrate` runs the reader on every gold row as both admins, by majority; if any gold
  row fails, the build writes no page (`--voice`). Cached by input: free until the gold rows or the reader prompt
  change. `python3 -I rules/client_voice.py --calibrate` runs it alone.
- Tests 16/16 (two new: what Details holds; gold rows shown without markup).

**Result on the gold rows:** 20 of 21 with the new view (34k tokens). The three that failed on 11-30 (warehouse groups,
picture links from a catalog system, empty choice lists) all pass. Two gold rows then fixed in private `rows_v2.py`
(copy before: `rows_v2.before-2026-12-01.py`): the promo-code row had a "[code]" placeholder on its face (the code isn't
in the saved reads), now the same ending its live row passed with; the choice-lists row said "This file" without naming
it, now "your file of product choices", with what a list is ("such as a fabric or a finish"). The reader is still noisy:
that row passed one run and failed 0 of 3 the next. Final: **21 of 21** (34k). This step: about 108k tokens in three runs
(`runs/voice_calibration_log.jsonl`).

**Also found:** the Mac mini's check said iCloud was fully downloaded while ~4,100 files were placeholders (the
`.icloud` test finds nothing on this macOS); the check now counts dataless files. Separately, the import account test
failed on L12: its sales file has NUL bytes, which this Mac's Python (3.9) refuses where the MacBook's read them, and
`ftp_files.records` swallowed the error, so the whole file read as empty. Fixed for every Python (NULs swapped around the
csv reader), with a test; L12 matches its frozen copy again. The disk is 97% full with Optimize Mac Storage on, so iCloud keeps
removing files: the private folder needs "Keep Downloaded" (Kylor, in Finder).

**Faults in the passing rows, for Kylor's read:** the quote rows offer two choices that both leave it be (the setting
change and "No change"); one single-order row says "Details lists each"; L6's customer row guesses the email's ending
on the face. The L7 category row is scored against the "more pictures" gold row (`gold_kind` sends "category" there).

**Next:** Kylor reads 11-30w. Then, on his yes, one `--voice` run with `--voice-keep runs/import_account_2026-11-30w`
for the 22 rows. The gold-row change alters the writer's prompt, so every one of the 22 is written fresh. Cost about
150k (writer, reader by majority, judge, one rewrite); the gate itself is cached.

## The 22-row run and the product record (2026-12-01, later; Kylor: "do it all")

- **Run 12-01a** (cap 160k; 172k spent, since the cap was checked before a call): the failed rows on L1 to L9
  rewritten under the fixed reader. 32 of those 35 rows pass (29 on 11-30w); six-measure average 0.91. Now passing:
  L2's warehouse row, L3's samples, L7's pictures. Still failing, all pictures: L5 and L4 (the fix has two parts, a
  rename and an upload, offered as choices the client picks one of) and L2 (its Details speak of the FTP folder where
  the fix is the catalog system's picture link). The cap ran out at L10.
- **Fixed for every client, no model call:** a two-part picture fix rides on each upload choice (`actions`, as the
  gold row does); rows a capped run doesn't reach keep their latest written face instead of the pattern wording
  (`fill_unreached`; `--voice-keep` takes several folders, newest first); the cap stops a call that could cross it.
  Tests 18/18.
- **Page 12-01b** (assembled at no model cost): every row with its newest written face. 33 of 51 pass. The 18 left: 3
  picture rows from 12-01a (two now fixed in code) and 15 on L10 to L14, never rerun under the fixed reader.
- **Product record** (Kylor: "tracked in a way that can be a legit product like felix"): `evals/voice/runs.jsonl` (a
  scorecard per run, no names: commit, model, prompt and gold hashes, tokens, pass by gate and by kind),
  `evals/voice/reference_manifest.json` (the gold rows' kinds, avoid lists and rules, and the private file's hash),
  `evals/EVIDENCE_2026-12-01_CLIENT_VOICE.md`, and `plan/FELIX_PARTS_MAP.md` "Since 2026-11-30" (each Felix model part
  and ours, with the gaps in order).
- **Next:** Kylor reads 12-01b. On his yes, one run for the 18 rows: `--voice-keep runs/import_account_2026-12-01b`,
  about 150k to 200k (L10's writer and first read are cached). Then `rules/voice_scorecard.py` on the run folder.

**Run 12-01c (Kylor: "yes run the 18 rows, cap 200k"):** 191k spent, under the cap (the new rule stopped before L11's
cold read). Page: private `runs/import_account_2026-12-01c/`. **35 of 51 pass** (33 on 12-01b). Passing now: L10's
missing-pictures row and its empty choice lists. Still failing: every picture row rewritten today (L2, L4, L5, L10),
mostly the ten-year admin: "your SuperCat FTP site" isn't explained and the admin wouldn't know how to put files there.
That is a gold-row decision, not a rerun: Kylor decides how picture rows speak of the FTP site (the orchestrator's
recommendation: lead with "send SuperCat the pictures"; the FTP folder, its address and login stay in Details for the
technical admin). Not reached: 12 rows on L11 to L14 (about 120k to 150k; picture rows cost most: L10's three rows
took 89k).

## Candidate 1 and the marking sheet (2026-12-01, late; Kylor: "yes freeze 12-01c and build the marking page")

Kylor asked where the work goes from here after a week of re-reading the same 14 clients. The orchestrator read the whole
Felix working doc (private copy) and opened its 141 links (four readers, about 535k tokens with the doc; findings in the
session scratchpad, not kept). The finding: Felix left this same loop by changing the round, not the words: freeze one
candidate, a person marks it once on a fixed sheet (pass/fail per question, a tag, a line), failures grouped into one
bounded fix wave, the next candidate retested only on what failed or changed, then fresh cases nobody tuned against.
A person's marks are what the model judge is measured on before it is trusted (Felix's own calibration is still planned,
not done). Felix's checks also carry a known-bad twin per good case; ours check good rows only.

Done: picture rows lead with "send SuperCat the pictures" (his call) and L2's link Details (af3a0106a; Candidate 2);
12-01c frozen as Candidate 1; `rules/mark_sheet.py` builds his sheet (51 rows, four questions: Right, Clear, Right fix,
Would send) and imports his saved marks to private `marks/`. The 16-row writer run is dropped. Next: handoff field 5.

## Kylor's first marks and the root fix (2026-12-02; Kylor: "make sure these fixes arent just one-off fixes")

He marked 25 rows of Candidate 1 and stopped: of 20 with "Would send", 13 fail, all "Unclear word"; the cold reader
passed all 13 and the judge 12. Three causes, each fixed where it starts, not row by row:
1. **Wording drifted per client and per run.** `rules/fixed_wording.py` words 37 of 51 rows in code (pictures,
   customers refused, no category, picture names, every order kind, error emails), one set of sentences per kind, in
   his shape: what's wrong and the so-what; why; one "Fix:" line saying who. Felix's fallback rule for a kind that keeps
   failing. The model keeps the rarer kinds under the same shape (one "Fix:" step, checked in code).
2. **The checks weren't his standard.** The gold rows held the phrases he rejected (v3 rewrites them; the fixed kinds
   are the code's own output); `patterns.FACE_BANNED` fails his rejected phrases on every face; the reader and judge
   prompts carry his bar as hard zeros; `calibrate_marks` makes the checks agree with every row he marked before any
   page is written.
3. **Rejected words came back.** `kept_from` keeps only the current writer version and never a row he marked failing.
Tests: `test_fixed_wording.py` (made-up rows of every kind, and a sweep of the frozen candidate when private files are
here), `test_client_voice.py` (one "Fix:" step, his phrases, kept rows, a reason said once). Next: handoff field 5.

## The marks gate, run (2026-12-02, later; 221k of the 300k cap)

Try 1: the checks disagreed with 7 of his 20 marks (too strict on 5 he'd send, too loose on 2 he wouldn't), and the
reader failed 8 of 21 gold rows on words still in the fixed wording. Root fixes (be8468d5d): the gate judges the Details
he saw; the reader's fails and not-fails are listed (his business words and SuperCat's own actions are fine; a fix must
name what to change; Details that repeat or name one of many fail); fixed wording drops "your ERP", "product feed",
"picture link", says what a lost order is and that it's a one-off, names the category field and who stops the warehouse
row recurring; Details steps cover every record. Try 2: 5 disagree. Four are the checks being stricter than him, each
on a real point (Details missing the promo code or quote number; no so-what, as his own note says; "never arrived",
which he rejected on another row); one he rejected passes (no category, now worded in code). His marks disagree with
each other on "never arrived", so 20 of 20 can't be reached without dropping one of them. Next: handoff field 5.

## Candidate 2, first build (2026-12-02, night; Kylor: "run a"; 482k of 500k, reached L1 to L6)

Five tries stopped at the gold gate, each on a different row: real "where" gaps, found one per run because all 21 gold
rows were re-read together and a fresh read is a fresh roll. Fixes: gold rows keep a pass until their words change; the
judge takes 2 of 3 like the reader; gold and fixed wording name the column, field, folder or place. Try 6 passed gold and
wrote L1 to L6 before the cap; 7 rows failed, 5 of them because Details kept the build's old steps under a new fixed face.
Fixed for every client: a fixed row's Details are its lists plus who does what, never the old steps. Next: handoff field 5.


## Candidate 2 frozen for his marks (2026-12-02, late; Kylor: "yes" to code fixes and a freeze instead of another run)

The full run (487k) passed 19 of 43 written rows; the reader, tightened on 12-02, found real face/Details clashes in
the picture rows and thin Details. Those were fixed in code for every client and applied to the run without the model
(`rules/refresh_fixed.py`); rows changed that way are flagged on the sheet as unread by the checks. The sheet shows every
row he hasn't read or that changed (45), with a red line where the checks failed or didn't read it. His marks decide
whether the reader is now stricter than he is.


## Kylor's Candidate 2 marks, applied in code (2026-12-02, late; no model spend)

His 25 notes, and the same note carried to every row of its kind. Verified live first: the flagged orders are real
submits, not drafts (the server's submit log, the iPad's submitted flag, nothing saved under any number). Pushed back:
the ship-to order had a ship-to; Infor lacks it for that customer, so a required field wouldn't have stopped it; the
option lists are option groups, not SmartLists; whether L7's ERP takes quotes as quotes is a question for the client and
the connection. Fixed for every client in `fixed_wording.py` (orders, customers, pictures, text cut short, option lists,
long descriptions, stopped Sales Portal files, quotes), in `client_voice.actions` (the find-out choice only for a
stopped file) and `patterns.FACE_BANNED`. Found on the way: every page is from the November 19 reads, so two of his rows
were already fixed by the client; the sheet now shows each page's data date. Candidate 3 frozen from Candidate 2 by
`refresh_fixed.py`. Next: his call on fresh reads before the next build.

## Kylor's Candidate 3 marks, applied in code (2026-12-02, night; no model spend)

His rule: the head says what is broken and why; the why line holds the so-what. Applied by kind in `fixed_wording.py`
for every client (orders, quotes, customers, pictures, option groups, the unreadable picture, the picture limit), with
tests per note in `test_fixed_wording.py` and his rejected phrases in `patterns.FACE_BANNED`. New data on the quotes
row: how many quotes the ERP has taken (`sent`, from the orders read's by-type counts), so the row answers "should
quotes go there?" from the data. Pushed back: the two picture rows stay separate (different cause and fix); L1 is a
confirmed order; L2's customers file is a hand upload. Candidate 4 frozen for his marks
(`reports/candidate4_2026-12-02c5/`).
