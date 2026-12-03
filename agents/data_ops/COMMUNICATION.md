# How the agent talks: communication standards

Adopted 2026-11-11, written by the orchestrator after Kylor's grades on the rerun (LOCKED 45, 46). Kylor: "just do
whatever you believe is the most ELITE". Change it only through a LOCKED item.
Every client card, support note and import account page answers to this page, and `evals/charter_lint.py` enforces its word list.
The cards come from templates and the import account pages from one pattern table (`rules/patterns.py`, LOCKED 54):
this page is the spec for both and the lint's word list. No model rewords a page; a change to a pattern's words is a
wording change, made in the table, and "The pattern list" below is generated from it.

## Who is reading

- **A client card:** the client's admin. They know their products, their reps and their ERP by name, and they know a
  few Admin Console pages. They don't know how eCat imports work and have never seen an import log. Their question:
  "what's wrong, does it hurt me, and what do I do?"
- **A support note:** a SuperCat support person who may be new. They know the Admin Console. They should be able to
  answer the client's ticket from the note without running a query.

| | Who we write for | Drift to avoid |
|---|---|---|
| Reader | The client's admin, or a support person | Engineers, the agent's own checks, Kylor alone |
| Words | Their products, reps, ERP and Admin Console screens | Import-log and check vocabulary |
| What they want | What's wrong, what it costs, what to do | Counts, coverage, how we checked |

The test for both: someone who has never seen this agent reads it cold and can say what happened, what it costs, and
what to do next. If they can't, it doesn't ship.

## The shape (LOCKED 45)

1. **What's wrong.** The thing by name (the order, the customer, the product, the file), when it happened, and where
   the reader would see it.
2. **Why it matters.** What it costs this client, in their world: a rep can't find a customer on the iPad; an order
   isn't in Business Central, so it won't ship; the iPad shows yesterday's stock.
3. **How to fix it.** Their steps, naming the screen and the button. Or the one reply that has us do it, and what we
   then do.

One sentence per point where possible. The headline is parts 1 and 2 in one line.

## Name things the way the client does

- **The ERP by name:** "Business Central", "NetSuite", "QuickBooks". Say "your ERP" only when we don't know the name.
- **The screen by its path:** "Admin Console → Orders", not "your Orders list".
- **The person and the date:** "an order Sam sent from their iPad on November 3", not "an order your reps sent".
- **The file by what's in it:** "your daily inventory file", not "the Inventory feed".
- **The item:** a customer by name and number, an order by number and amount, a product by item number and name.
- **A support note talks about the client, not to them:** "the client's products file", never "your file"; the ERP by
  name there too.
- **Counts that show how we checked stay in the proof:** "855 of 857 orders are in QuickBooks" is coverage, not part
  of what's wrong. A card may say "every other order this month is in QuickBooks" when that is true.

## Words we don't use, and what to say instead

| Don't say | Say |
|---|---|
| refused, rejected, turned away (by the ERP) | "Business Central didn't accept it and sent back an error", then the error in plain words |
| refused rows, refused lines, lines (in an import) | "12 customers in your file didn't come in", naming them |
| load, loaded, landed | "came in", "is now in eCat", "updated" |
| feed, file type | the file by what's in it |
| reached SuperCat | "was sent from the iPad" |
| your Orders list | "Admin Console → Orders" |
| push, export (an order) | "sent to Business Central" |
| held | "not sent to Business Central yet, because …" (the reason, in plain words) |
| outside the catalog, not an active product in eCat | "isn't one of your products in eCat" |
| pattern, finding, for review, check, evaluated N of M | nothing: say the fact |
| field or column names (Bill to code, MappedBillToCode) | only inside a step that says where to find them |
| NOT CHECKED (on a card) | never on a card; in a support note: "We couldn't check …: …" |
| ids (L1-D1, CO1, Verified, Inferred) | never; they go in the folded proof |

## Kylor's wording calls (the one home of them; added 2026-11-18 under LOCKED 53)

His calls of 2026-11-17 (LOCKED 52) and 2026-11-18 (LOCKED 53; `plan/tasks/IMPORT_ACCOUNT.md` "v0.7"), in his words
where we have them. The builder and the check read this section, not the rulings sections. Every line of the wording
table in `rules/patterns.py` cites a line here (LOCKED 54(c)). Where a call of Nov 18 differs from one of Nov 17, Nov 18 wins.

**How a row reads**
- **The issue leads.** Every row opens with the issue in one plain sentence (customer, amount, date). Then why it
  matters. Then the fix as numbered steps, each saying where to click. A count of orders sent, or any line that names
  no issue, is never the opener: it goes in the details. (Nov 18)
- **Where a setting would stop it happening again,** the row has two fixes: this one, and the setting. ("wouldnt the
  fix be to suggest requiring order fields", Nov 17)
- **Written for the client,** not a SuperCat admin: "it still reads like only a supercat admin could understand"
  (Nov 17). Order numbers, reps and import messages go in the details.
- **An open ticket on the same issue** is named on the row, with its date and where it stands. Where neither tickets
  nor HubSpot have anything, the row says **"nothing on record"**, never that nobody asked. (Nov 18) Changed Nov 19:
  see "On record is for support" below; the line now goes to the support file unless it changes what the client does.

**Status words**
- **Needs attention** only for what costs the client an order or data. **Confirm** for anything else that needs a yes
  or no, with what happens on yes. (Nov 18)
- Products without a main picture or a story are **Confirm**, never Needs attention; "these are right as they are"
  stops the flag for those products. (Nov 18)
- **Up to date** and **Not set up** stand. "Can't see" is never a status: "what does 'cant see' even mean?" (Nov 17);
  what couldn't be read goes in "What we couldn't check", in the support file.

**How a file's rhythm is said**
- Each file is judged by its own rhythm, not one window for all: "not all of our clients have an automated pipeline
  ... WHY?"; "if they had a successful import on the last one, then who cares?" (Nov 17). A missed night followed by a
  good whole file is a detail, never the line.
- **"Manual import; last updated <day>"** for a file the client edits or sends when they choose. (Nov 18)
- **"Live"** for a file loaded once, with when it was loaded and, where known, what a regular feed is waiting on.
  (Nov 18)
- Never **"sent by hand"**, **"set at setup"** or **"follows products"**; a file that moves with products says when
  it last updated. (Nov 18)
- Never **"this period"**, **"since at least"** or **"as far back as we read"**: "why does it say things like 'this
  period'" (Nov 17). The read window is said once, in the footer.

**Naming (2026-11-18, late)**
- The client's own systems are "your": "didn't reach your order system" (Nov 18). The ERP by its name wherever we know
  it; "order system" alone is "worded weird".
- A row's face never says what we can't see ("isn't something we can see", "can't be seen from eCat"); that goes to
  the support section.
- A file is named by what it does for the client, not by a surface they don't have ("Sales Portal invoices" for a
  client without the Sales Portal is "a bit misleading", Nov 18).

**Inventory**
- An inventory file that lists items eCat doesn't have is normal and is never flagged and never called **"skipped"**.
  At most one neutral line in the details: the file covers more products than are in eCat, and stock loads only for
  the ones in eCat. (Nov 18)

**What gets a line**
- A file is listed only for a product the client subscribes to (L2 has no Sales Portal). (Nov 18)

**The page**
- Needs attention and Confirm rows lead, each saying whether it is coming in or going out; everything up to date
  collapses into one list below (Nov 17). A Confirm row draws its reply choices (yes, stop flagging it; no, fix it;
  notes): drawn only, nothing is wired or sent (Nov 18).
- Too much detail on the face of the page loses the reader: the L1 sample was "too in the weeds" (Nov 18).
- **The client page is short:** the pages were "still so ungodly long" (Nov 18). Since round 2 (Nov 25: one reason
  per row makes a page grow with its real problems) each row shows at most 55 words without opening anything and the
  headline at most 60 (`rules/patterns.py` ROW_FACE_WORDS, HEAD_WORDS); before that a client's headline plus its
  visible rows held at most 250 words (`rules/patterns.py` FACE_WORDS; `rules/test_face_budget.py` fails a page over it and
  names the pattern lines that took it over; wording is never trimmed to pass). A fix step shows only the conditions
  that fail or aren't known for this order ("This only works if ..."; since Nov 19 only those the client can act on or
  check); conditions that hold are not printed. "More on
  this file" shows at most 3 lines, only lines the client acts on (`MORE_ON_FILE`). (Nov 18)
- **The client page carries no support section** (Kylor, 2026-11-18, LOCKED 49): no "For SuperCat support", no "What
  we couldn't check", no code conditions. They go to a separate private support file per run, one section per client
  (`import_account_<day>_support.html`, beside the page): support lines, what couldn't be checked, each fix step's
  full list of conditions with file and line and whether each holds for this order, the reads that would add to the
  page, the still-open list from the last check, and the line details. Each client page keeps only what the client
  reads and acts on: the issue, what it means, and what to do. (Nov 18)

**Plain words (2026-11-19: "overall so much better"; each call below is a pattern-list line, for every client)**
- **Plain words a client can act on:** clients don't know admin terms. A fix step prints a condition only when the
  client can act on it or check it ("This only works if ..."); a condition they can't (the estimate number QuickBooks
  accepts, what the copy in Order Recovery holds, what the iPad still takes as complete, what stopped eCat saving it)
  goes to the support file. His example of what confused: "Before this works: the copy in Order Recovery has at least
  one item and its rep is still in eCat, the iPad still takes the order as complete ...". (Nov 19)
- **On record is for support:** a line about what we read (tickets, emails, calls, read dates) goes to the support
  file, not the client page, unless the record changes what the client does (`client_acts` on the context record's
  line). (Nov 19)
- **A change that can't be stopped says so:** reps will keep adding new customers on the iPad, so "To stop it
  happening again" is wrong for an order with no customer number. The row says what is true: we flag every new one
  here, plus any real setting that exists (eCat's error email for QuickBooks). (Nov 19)
- **A related item asks one question:** was this product taken out of your products file on purpose? If yes, the one
  thing to do so future imports stay right. No explanation. (Nov 19)
- **A lost or unsaved order: confirm, check, recover:** 1) confirm it's a real order; 2) check whether it's already in
  the ERP, by name; if it is, nothing to do; 3) if it isn't, how to recover it. (Nov 19)
- **SuperCat is fixing:** a row whose fix is SuperCat's (SuperCat builds the file, or the cause is eCat's own) is not a
  question to the client's admin: one status, "SuperCat is fixing", the value named, no yes or no and no steps; it is
  SuperCat's to-do in the support file. A warning on a line that still came in is support-only unless a rep sees a
  difference, and every row's why names what a rep or the office sees. (Nov 20)

**Reply forms (2026-11-20, Kylor's read of the 11-20d pages: "in a really good spot"; `plan/tasks/PLUMBING.md`, last
section; each rule is general, every client gets it, none is written for one client)**
- **Products by item code.** A list on a row's face names products by item code only; the descriptions go in the
  toggle. (Nov 20, rule 1)
- **The fix follows how the file arrives.** A file that comes on a schedule from the client's system is fixed in that
  system: a fix made only in eCat is overwritten by the next file, and the next file is checked again. A manual or
  one-off file is fixed either by giving SuperCat the value, which SuperCat puts in, or by correcting the file: where
  and how. The schedule is read from the file's own history, never guessed. (Nov 20, rule 2)
- **Every row can be answered on the page.** The answer comes from the row's catalog entry: a value box for "fix it
  for me", filled with SuperCat's suggestion where the reads carry one (never an invented value); "I'll fix it in my
  system" (the next file is checked again); "this is right as it is". A "check whether" step becomes a box ("it's in
  Business Central: stop flagging"). A list gets one answer for all of it: one value, a placeholder, or "old
  customers: take them out". The answer is drawn, under the row's toggle: nothing is wired and nothing is sent.
  (Nov 20, rule 3)
- **Every affected record in the toggle.** The row's toggle lists every record it is about, comma-separated, or says
  how many of them the reads name. (Nov 20, rule 5)
- **The ERP backlog is a small table.** Reason, orders, what to do: one plain line per reason. (Nov 20, rule 6)
- **A setting that solves it is offered as a box.** Only a setting eCat's own code reads for that message, cited by
  its file and line ("more than 6 pictures": turn on 12 pictures). (Nov 20, rule 8)
- **Option groups in plain words.** "By far one of the most confusing things we do": the row says what an option
  group is, what one missing options means on the iPad, and draws a box for the missing codes. (Nov 20, rule 9)

**Values and pictures (2026-11-20, round 2 of Kylor's read: rules 4, 7a and 7b; with the orchestrator's read of the
11-20e pages, under LOCKED 46(c))**
- **Show the failing value.** A row whose message names a record shows the value itself, quoted, from the file the
  message came from: the bad email, the address, the text before and after eCat cut it, the option group's code, the
  line eCat couldn't read with its order or invoice, customer and date. Every record with its value is in the toggle.
  A corrected value is filled in only where the fix is mechanical and certain; otherwise the box is empty and the bad
  value is shown. A value the saved files don't hold is said in the support file, never guessed. (Nov 20, rule 4)
- **Pictures under another name.** A product with no picture is checked against the pictures eCat already took and
  the FTP pictures folder: there under another name (we propose the rename, upload it, fix the products file and load
  it again, on their yes), or not there (they upload it). A picture the folder holds but never used is named, with why
  where its name or size shows it, and the fix. eCat finds a product's picture only by the name the products file
  gives it: with none named there is no picture, so the fix is to name it there. (Nov 20, rule 7a)
- **Versions share a picture.** Item codes that are a base item plus an option, fabric or set suffix are grouped under
  their base: "these N codes are versions of X; they can share its picture". From the products file only: shared base
  codes and descriptions. (Nov 20, rule 7b)
- **One answer per row.** A row has one answer list, under its toggle; "this is right as it is" is one of its choices
  and the fix is plain numbered steps. A record eCat refused is never "right as it is": its choice is "leave it off
  the iPads". A placeholder is "show one placeholder picture for these N, named". (Nov 20, the orchestrator's read)
- **No admin terms for option groups.** The face names each group by its code; how the order item number script reads
  a group goes to the support file. (Nov 20, the orchestrator's read)

**Round 2 (2026-11-25, Kylor's read of the 11-25a pages: "better, but still work to do"; every rule is general, for
every client and every later run, never one client's patch; `plan/tasks/PLUMBING.md`, "Round 2")**
- **Every choice says who acts.** Each choice starts with who does it: "SuperCat ...", "Your team ..." or "No change:
  ...", then what happens next. Never "I'll", "me", "my" or "for me" ("me and I'll are confusing about who does
  what"). One kind of control per answer list: round buttons only, with a value box or an attach box inside its own
  round button; never checkboxes beside round buttons. A choice that does SuperCat's work never promises a date.
- **Every row carries its fix.** No "SuperCat is fixing" status. A row whose value comes from the client's system,
  even one SuperCat's job pulls, says where to fix it in that system. Work only SuperCat can do is a choice the
  client picks, never a promise.
- **Built files are fixed in the spreadsheet.** Where SuperCat builds a file from the client's spreadsheet, the fix is
  made in that spreadsheet, by the client or by SuperCat on their pick; never "correct the file and upload it". Where
  the file comes in on its own from the client's system, a change made only in eCat is overwritten, so a picture name
  or a value is fixed in that system, and SuperCat offers only what the next file won't undo.
- **Send us a file.** Where the fix is data the client holds (pictures, story text, option codes, customer values),
  one choice is "send SuperCat a file", with an attach box.
- **Pictures by where they are.** Each product without a picture is in one group: in the FTP pictures folder under
  another name (SuperCat renames it), in eCat under another name (its name goes in the products file at the source),
  or nowhere (the client uploads it, or sends it to SuperCat). Each group shows its count on the face and has its own
  choice, shown only when the group has products in it. No "versions of items" sentence and no placeholder picture.
- **One reason per row.** Orders that didn't reach the ERP for different reasons get a row each, with their own list
  and their own answer; no table of reasons sharing one answer.
- **Quotes follow the setting.** Quotes are flagged only where the org sends quotes (Send confirmed orders only off);
  the row says the setting sends them, says why this one didn't go, and offers turning the setting on.
- **Checked against live files.** A flag is checked against the client's live files before it shows: a $0 order's
  items against the products file's prices, a picture against the folder and eCat's own record.
- **eCat terms in plain words.** "Story", "option group" and "option code" are said in plain words where first used,
  with where to find the codes.
- **Every place is a link.** An Admin Console place on a row links to that page. A knowledge base article is linked
  only once checked against the server code.

## Two rewrites, from the rerun page

- Before: "Your ERP refused 4 orders from your reps."
  After: "4 orders from November didn't get into Business Central. We sent each one, and Business Central sent it
  back with an error, so they won't ship until they're fixed."
- Before: "1 order your reps sent isn't in your Orders list."
  After: "An order Sam sent from their iPad on November 3 didn't save in SuperCat. It isn't in Admin Console → Orders,
  and it hasn't gone to Business Central."

<!-- pattern list: generated by rules/patterns.py --write; do not edit by hand -->
## The pattern list (generated from `rules/patterns.py`; LOCKED 54)

Every sentence on a v0.7 page is one of these, its {slots} filled with facts. A situation with no pattern fails the build and is listed for Kylor. A change to a pattern's words alone is a wording change.
448 patterns: 24 row situations (opener, why it matters, numbered steps, on record), 170 sentence situations, and 254 words, headings and phrases that fill other patterns' slots.

**word**
- `word.attention`: Needs attention (rests on: **Needs attention** only for what costs the client an order or data.)
- `word.confirm`: Confirm (rests on: **Confirm** for anything else that needs a yes)
- `word.ok`: Up to date (rests on: **A status says what came in, not only that a file arrived.**)
- `word.unset`: Not set up (rests on: **A status says what came in, not only that a file arrived.**)
- `word.live`: Live (rests on: **"Live"** for a file loaded once)
- `word.supercat`: SuperCat is fixing (rests on: **SuperCat is fixing:**)
- `word.status`: {word}. (rests on: **A status says what came in, not only that a file arrived.**)

**head**
- `head.lead`: Needs attention or a yes or no (rests on: Needs attention and Confirm rows lead)
- `head.rest`: Everything else (rests on: Needs attention and Confirm rows lead)
- `head.rest_counts`: Everything else: {counts:comma} (rests on: Needs attention and Confirm rows lead)
- `head.support`: For SuperCat support (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `head.unchecked`: What we couldn't check (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `head.rest_bit`: {n} {word:lower} (rests on: Needs attention and Confirm rows lead)
- `head.fold`: Why it matters and what to do (rests on: Too much detail on the face of the page loses the reader)
- `head.steps`: What to do: (rests on: **The issue leads.**)

**part**
- `part.why`: Why it matters: {x} (rests on: **The issue leads.**)
- `part.again`: To stop it happening again: {x} (rests on: **Where a setting would stop it happening again,**)
- `part.record`: On record: {x} (rests on: **On record is for support:**)
- `part.ongoing`: From now on: {x} (rests on: **A change that can't be stopped says so:**)
- `part.yes`: {x} (rests on: A Confirm row draws its reply choices)
- `part.conds`: This only works if {conds:list}. (rests on: **Plain words a client can act on:**)

**box**
- `box.no`: No, fix it: (rests on: A Confirm row draws its reply choices)

**sender**
- `sender.manual`: manual import (rests on: **"Manual import; last updated <day>"**)
- `sender.stopped`: came in {every} until {last:day} (rests on: Each file is judged by its own rhythm)

**cond**
- `cond.qbo_estimate`: QuickBooks accepts the estimate number eCat sends (21 characters at most, and not one used before) (rests on: **The client page is short:**)
- `cond.restore_content`: the copy in Order Recovery has at least one item and its rep is still in eCat (rests on: **The client page is short:**)
- `cond.still_on_ipad`: the order is still on the rep's iPad (for a resubmit) (rests on: **The client page is short:**)
- `cond.ipad_checks`: the iPad still takes the order as complete (order type, PO number, required fields, dates) (rests on: **The client page is short:**)
- `cond.save_cause`: whatever stopped eCat saving it the first time is gone (rests on: **The client page is short:**)
- `cond.ninety`: it's done within 90 days of the order date (after that, eCat keeps the order back) (rests on: **Plain words a client can act on:**)

**open**
- `open.head`: Still open after the last check ({record}): (rests on: **The client page is short:**)
- `open.item`: {says} (rests on: **The client page is short:**)
- `open.none`: Nothing on this page is still open from the last check. (rests on: **The client page is short:**)

**headline**
- `headline.both`: Needs attention: {att:list}. To confirm: {conf:list}. (rests on: Needs attention and Confirm rows lead)
- `headline.attention`: Needs attention: {att:list}. (rests on: Needs attention and Confirm rows lead)
- `headline.confirm`: Nothing needs attention. To confirm: {conf:list}. (rests on: Needs attention and Confirm rows lead)
- `headline.fixing`: SuperCat is fixing: {fixing:list}. (rests on: **SuperCat is fixing:**)
- `headline.none`: Nothing needs attention. (rests on: Needs attention and Confirm rows lead)
- `headline.ok`: Up to date: {ok} of the {all} files. (rests on: Needs attention and Confirm rows lead)

**footer**
- `footer.window`: This page covers {start:day} to {end:day}; a file's last update can be older, from the import history back to {first:day}. (rests on: The read window is said once, in the footer.)
- `footer.reads`: Built from the saved reads of {as_of:day}{b13??, the reads of {b13_day} ({b13:list})|}{b17?? and the reads of {b17_day} ({b17:list})|}{b18??, and the reads of {b18_day} ({b18:list})|}{late??, and the reads of {late_day} ({late:list})|}. No reads since. (rests on: The read window is said once, in the footer.)

**rhythm**
- `rhythm.manual`: Manual import; last updated {day:day}. (rests on: **"Manual import; last updated <day>"**)
- `rhythm.last`: Last updated {day:day}. (rests on: a file that moves with products says when it last updated)
- `rhythm.live`: Live: it came in once, in {month}, and nothing has changed it since. (rests on: **"Live"** for a file loaded once)
- `rhythm.nightly`: Automated, daily; it came in on {got} of the last {of} days{gone?? (nothing came {gone:days}).|.} (rests on: Each file is judged by its own rhythm)
- `rhythm.every`: Automated, {every}; it came in on {got} of its last {of} {unit}s. (rests on: Each file is judged by its own rhythm)
- `rhythm.daily_last`: Automated, {every}; it came in on {got} of the last {of} days, the last on {last:day}. (rests on: Each file is judged by its own rhythm)
- `rhythm.bare`: Automated, {every}. (rests on: Each file is judged by its own rhythm)
- `rhythm.weekdays`: Automated, {every} on weekdays; it came in on {got} of the last {of} weekdays, the last on {last:day}. (rests on: Each file is judged by its own rhythm)
- `rhythm.none`: {how}. (rests on: Each file is judged by its own rhythm)

**line**
- `line.no_last`: When it was last updated isn't in the import history. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `line.unnamed_last`: Last update {day:day}. (rests on: a file that moves with products says when it last updated)
- `line.unnamed`: Not in our notes: the client's file list doesn't name this file. (rests on: **A support note talks about the client, not to them:**)

**count**
- `count.customers`: There are {n:num} customers on the iPads now. (rests on: **Counts that show how we checked stay in the proof:**)
- `count.products`: {n:n:product} {n?is|are} on the iPads. (rests on: **Counts that show how we checked stay in the proof:**)
- `count.stock`: {have:num} of the {total:n:product} {total?gets|get} a stock number, and {none:num} don't. (rests on: **Counts that show how we checked stay in the proof:**)
- `count.pictures`: {have:num} of the {total:n:product} {total?shows|show} a picture.{named?? {missing:words} don't: {named:comma}.|{missing?? {missing:num} don't.|}} (rests on: **Counts that show how we checked stay in the proof:**)
- `count.updates`: {loads:n:update} on {days:n:day} from {start:day} to {end:day}. (rests on: **Counts that show how we checked stay in the proof:**)
- `count.nights`: From {watch:day} to {end:day} it came in at its nightly hour on {got} of {of} nights.{bits?? {bits}.|} (rests on: Each file is judged by its own rhythm)
- `count.nights.nothing`: Nothing came {d:days} (rests on: Each file is judged by its own rhythm)
- `count.nights.other`: on {d:days} the nightly file didn't come, but updates came at other hours (rests on: Each file is judged by its own rhythm)
- `count.nights.later`: {d:day}'s {bundle?files|file} came in the {part} instead of overnight (rests on: Each file is judged by its own rhythm)
- `count.nights.join`: {bits:cap} (rests on: Each file is judged by its own rhythm)
- `count.next_night`: The next night's file came in after {d:days}, and each file replaces the whole set. (rests on: Each file is judged by its own rhythm)
- `count.no_gap`: No product added since then lacks {lacks}. (rests on: a file that moves with products says when it last updated)
- `count.stock_gap`: {n:num} of the {total:n:product} {total?has|have} no stock number. (rests on: **Counts that show how we checked stay in the proof:**)
- `count.stock_gap_since`: {n:n:product} added or changed since the last {file} update ({day:day}) have no stock number. (rests on: **Counts that show how we checked stay in the proof:**)

**quiet**
- `quiet.outside`: Lines for items that aren't products in eCat stay quiet (a SuperCat call, November 11). What would raise them: a product that is in eCat being skipped, or stock falling for a tenth of products. (rests on: At most one neutral line in the details)
- `quiet.harmless`: eCat ignores these lines and the rest of the file comes in. (rests on: **Written for the client,**)
- `quiet.warning_only`: eCat warns but the file comes in; what the warning changes on the Sales Portal wasn't checked. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `quiet.sales`: Sales history lines for item or customer codes eCat doesn't have stay quiet (a SuperCat call, November 12). What would raise them: a new kind of line, or the sales history shrinking by a tenth. (rests on: **A support note talks about the client, not to them:**)

**extras**
- `extras.inventory`: This file covers more products than are in eCat; stock comes in for the ones that are in eCat. (rests on: At most one neutral line in the details)

**night**
- `night.known`: Known: {cause}; this file's nightly run didn't come at its hour on {own:days} and came back on {back:day}. (rests on: **An open ticket on the same issue**)
- `night.unexplained`: Why the nightly run of {d:days} was missed isn't shown by what we read. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `night.late`: The nightly run of {d:day} didn't come at its hour; {n:n:update} came later that {daypart}, so the day counts as in. (rests on: Each file is judged by its own rhythm)
- `night.extra`: Not in our notes: since {watch:day} it also came in {n:n:time} outside the nightly run, on {d:days}. Who sends those isn't recorded. (rests on: **A support note talks about the client, not to them:**)

**known**
- `known.says`: Known: {says} (rests on: **An open ticket on the same issue**)

**record**
- `record.says`: {says} (rests on: **An open ticket on the same issue**)
- `record.cap`: {says:cap} (rests on: **An open ticket on the same issue**)
- `record.file`: {file}: {plain}. {what} (rests on: **An open ticket on the same issue**)
- `record.none`: nothing on record in tickets or emails (read {day:day}). (rests on: **An open ticket on the same issue**)
- `record.unread`: tickets and emails weren't read for this page. (rests on: **An open ticket on the same issue**)
- `record.sentence`: {says:cap}. (rests on: **An open ticket on the same issue**)

**waits**
- `waits.on`: A regular file is waiting on {what}. (rests on: **"Live"** for a file loaded once)

**subs**
- `subs.active`: Subscriptions, read {day:day}: {n:n:active plan} ({plans:list}). (rests on: A file is listed only for a product the client subscribes to)
- `subs.none`: Subscriptions, read {day:day}: 0 plans on record, so which products the client has couldn't be read from them; its files are listed as they come in. (rests on: A file is listed only for a product the client subscribes to)
- `subs.no_portal`: The Sales Portal isn't among the client's plans (read {day:day}), so {files:list} {one?isn|aren}'t listed here. (rests on: A file is listed only for a product the client subscribes to)
- `subs.portal_named`: {files:list}: eCat Online's Sales Portal pages show {one?it|them} (orders, invoices and each customer's sales) where the site has the Sales Portal turned on; the iPad's sales history comes from a separate sales history file, which this client doesn't send. No plan names the Sales Portal, so the {one?file is|files are} named by what {one?it brings|they bring}. Whether the site has the Sales Portal turned on wasn't read. (rests on: A file is named by what it does for the client)
- `subs.portal_named_sales`: The {files:list} {one?file comes|files come} in although no active plan names the Sales Portal; the sales history file comes in too. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**page**
- `page.rows`: How many rows each file held isn't something eCat keeps, so what came in is counted in customers and products, not file size. (rests on: **Counts that show how we checked stay in the proof:**)
- `page.follows_read`: eCat keeps the day a product last changed, not the day it was added, so "added or changed" is the closest this page can say; a product taken out and brought back counts as an old one. Products changed after {last:day} weren't part of that read. It ran on {read_on:day}, so a product that lacked something on {as_of:day} and got it by then reads as fine. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.unseen`: Whether there are products without {lacks:list} couldn't be checked. The one read that counts them (run {read_on:day}) looks only at products last changed by {last:day}, a products update here re-dates the whole set of products, and no saved read shows how many products that read looked at. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.whole`: The earliest last change among the products is {oldest:day}, after {one?that file's last update|those files' last updates}, so whether the products without {lacks:or} are new since then can't be told. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.never_left`: An order still on an iPad hasn't reached eCat yet, so this page can't count them. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.read_not`: Whether products added since its last update lack {lacks} wasn't read. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.early`: The products update earlier on {day:day}, before this file's last update, is counted in that number too. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.removed_asked`: Known: {says} They aren't products in eCat, so this page leaves them out, as asked. (rests on: **An open ticket on the same issue**)
- `page.refused_row`: A row on this file was held back by a check and is listed in the support file with the reason. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `page.as_of`: As of {day:day}: what the files and orders showed by the end of that day. (rests on: The read window is said once, in the footer.)

**msg**
- `msg.unread`: {bits:cap}. {why?Why isn't known|What they say isn't known}: the import messages couldn't be read. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.unread.lines`: {n:num} lines didn't come in (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.unread.whole`: {n} files weren't used at all (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.unread.warn`: eCat gave {n:num} {n?warning|warnings} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.unread.join`: {a} and {b} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.column`: A column eCat doesn't use ({cols:comma}) is skipped, and the rest of the file comes in ({lines:n:line} over {files:n:update}). (rests on: **Written for the client,**)
- `msg.quiet`: {plain} ({lines:n:line} over {files:n:update}). {quiet} (rests on: **Written for the client,**)
- `msg.stale`: {plain}{named??: {named:comma}{others?? and others|}|} ({lines:n:line} over {files:n:update}, the last on {last:day}). Not in the latest update ({latest:day}). (rests on: **Written for the client,**)
- `msg.known`: {plain}{named??: {named:comma}{others?? and others|}|} ({lines:n:line} over {files:n:update}, the last on {last:day}). (rests on: **An open ticket on the same issue**)
- `msg.count`: {files:n:file} had this, the last on {last:day} ({lines:n:line}). (rests on: **Counts that show how we checked stay in the proof:**)
- `msg.email_where`: The email itself isn't in the import message and the customer isn't in eCat, so it has to be read from the customers file. (rests on: **Written for the client,**)
- `msg.unused`: {files} {files?file|files}{when?? on {when:days}|} {empty??{many?were|was} empty|came without the columns eCat needs{cols?? ({ncols} of them: {cols:comma}{others?? and others|})|}}, so {files?it wasn|they weren}'t used and nothing changed. A good file came in within a day after {recovered} of the {files}. (rests on: **Written for the client,**)
- `msg.related_now`: {owners:list} {one?lists|list} {target} as a related item. When that file came in it wasn't a product in eCat; it is now, so the link shows. (rests on: **The item:**)
- `msg.related_stale`: {owners:list} listed {target} as a related item, and it isn't a product in eCat (the last on {last:day}). Not in the latest update ({latest:day}). (rests on: **The item:**)
- `msg.todo`: SuperCat's to-do: {todo} ({say}) (rests on: **SuperCat is fixing:**)
- `msg.history`: Gone from the latest file (of {latest:day}): {say} ({n:n:line} before, the last on {last:day}). (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.since`: {say} First seen {first:day}, in {files:n:file} since. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.handled`: Handled, by what tickets and emails say: {say} Known: {says} (rests on: **On record is for support:**)
- `msg.support`: {say}{named?? Also: {named:comma}{others?? and {others:num} others|}.|} ({n:n:line} like it.) (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.line_at`: In the {file:lower} file that came in on {day:day}, it is line {line}. (rests on: **Every row carries its fix.**)
- `msg.cut`: {n:n:line} that didn't come in from the latest file (of {day:day}) {n?wasn't|weren't} read: the read keeps the first {cap:num} characters of each file's messages. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `msg.rest_loaded`: The rest of the {file:lower} file came in. (rests on: **Written for the client,**)

**plain**
- `plain.listed_twice`: The file lists some items twice, and eCat warns this may break how stock shows (rests on: **Written for the client,**)
- `plain.wrong_columns`: Some lines had a different number of columns from the heading row, so they didn't come in (rests on: **Written for the client,**)
- `plain.null_field`: The file's heading row was just the word null (rests on: **Written for the client,**)
- `plain.ended_early`: eCat's clean-up step reported the file ended early (rests on: **Written for the client,**)
- `plain.unknown_column`: A column eCat doesn't use ({cols:comma}) is ignored (rests on: **Written for the client,**)
- `plain.code_taken`: A customer number was in the file twice, so the second copy was skipped (rests on: **Written for the client,**)
- `plain.name_too_long`: Customers whose buyer last name is longer than 25 characters didn't come in (rests on: **Written for the client,**)
- `plain.email_invalid`: Customers whose buyer email isn't a valid address didn't come in (rests on: **Written for the client,**)
- `plain.state_blank`: Customers with no billing state didn't come in (rests on: **Written for the client,**)
- `plain.story_not_a_product`: Stories for items that aren't products in eCat are skipped (rests on: **Written for the client,**)
- `plain.sale_not_a_product`: Sales history lines for item codes that aren't products in eCat are skipped (rests on: **Written for the client,**)
- `plain.sale_customer_unknown`: Sales history lines for customer codes eCat doesn't have are skipped (rests on: **Written for the client,**)
- `plain.sale_more`: Past the lines it lists one by one, eCat adds a count of more rows with invalid products to each update; the latest, on {last:day}, said "{msg}" (rests on: **Written for the client,**)
- `plain.portal_complete`: The {file} file has no column named complete, and eCat warns the Sales Portal needs it (rests on: **Written for the client,**)
- `plain.header_blank`: A products file had a blank column heading (eCat said "{msg}") (rests on: **Written for the client,**)
- `plain.no_item_number`: Lines with no item number didn't come in (rests on: **Written for the client,**)
- `plain.no_category`: Products came in with no category, so they show under Other (rests on: **Written for the client,**)
- `plain.picture_name`: Some lines had a blank or unusable picture name, and eCat skipped that picture (rests on: **Written for the client,**)
- `plain.second_file_item`: The second products file had lines for items the main file doesn't have, so those lines were skipped (rests on: **Written for the client,**)
- `plain.columns_missing`: The file came without a column eCat needs (rests on: **Written for the client,**)
- `plain.custom_field_missing`: The products file had no column for {n} of the custom fields set up in eCat (eCat warns once for each, such as "{msg}") (rests on: **Written for the client,**)
- `plain.empty_file`: The file came with no rows (rests on: **Written for the client,**)
- `plain.other_one`: eCat said "{msg}" (rests on: **Written for the client,**)
- `plain.other_many`: eCat gave {n} different messages, such as "{msg}" (rests on: **Written for the client,**)

**row**
- `row.file_missed` (rests on: **The issue leads.**)
  - opener: {latest??The latest {file:lower} file, on {latest:day}, wasn't used.|{when??The {nightly??nightly |}{file:lower} file didn't come in {unit??for the {unit}s starting|on} {when:days}.|The {file:lower} file hasn't come in.}}
  - why: {shows??The iPads show {shows} as of the last file that came in.|What eCat shows for {file:lower} is as of the last file that came in.}
  - steps 1: {ours??SuperCat runs this job: support finds why it stopped and runs it again.|Send the file again from where it comes from.}
  - steps 2: {ours??|The next good file brings everything in.}
  - short: the {file:lower} file didn't come in
- `row.file_unused` (rests on: **The issue leads.**)
  - opener: {unused}
  - why: While a file isn't used, the {file:lower} on the iPads stay as they were before it.
  - steps 1: Send the file again with its heading row and columns.
  - short: {file:lower} files that weren't used
- `row.customer` (rests on: **The issue leads.**)
  - opener: {who:cap} {many?isn|aren}'t on the iPads: {many?its|their} {wrong}.
  - why: Reps can't see or order for {many?that customer|those customers} on the iPad until {many?it comes|they come} in.
  - steps 1: {ours??SuperCat builds this file, so the fix is SuperCat's: {fix} for {who}.|{auto??{fix:cap} for {who} in {source:your}: your system sends the {file:lower} file {every}, so it has to be corrected there.|{fix:cap} for {who} in the {file:lower} file, then send the file again.}}
  - steps 2: The next {file:lower} file brings {many?it|them} in; {many?it then shows|they then show} on the iPads.
  - short: {short}
- `row.lines` (rests on: **The issue leads.**)
  - opener: {plain}{named??: {named:comma}{others?? and others|}|}.
  - why: {why}
  - steps 1: {ours??SuperCat builds this file, so the fix is SuperCat's: {fix}|{fix:cap}}
  - short: {short}
- `row.related` (rests on: **A related item asks one question:**)
  - opener: {one?A product still links|{n} products still link} to {target}, which {retired?is no longer in your catalog|isn't in eCat}: was {target} taken out of your products file on purpose?
  - more 1: {one?The product: {owners:comma}.|The products: {owners:comma}{others?? and others|}.}
  - yes: Yes, it was taken out on purpose. {right??{right}|{ours??Tell SuperCat, and SuperCat takes {target} out of {one?that product's|those products'} related items in the products file|Take {target} out of {one?that product's|those products'} related items in your products file}, so future imports stay right.}
  - steps 1: {steps??{s1}|{ours??Tell SuperCat to put {target} back in the products file; SuperCat builds this file.|Put {target} back in the products file.}}
  - steps 2: {steps??{s2}|{ours??The link shows on the iPad after that products update.|Send the products file and its go file by FTP. The link shows on the iPad after that update.}}
  - short: {short??{short}|whether a related item no longer in the catalog should come back}
- `row.no_story` (rests on: **eCat terms in plain words.**)
  - opener: {lead} on the iPad{named??: {named:comma}{more?? and {more:num} more|}|}.
  - more 1: A story is the description a rep reads on a product's page on the iPad: what it is, what it's made of, its sizes.
  - why: A rep who opens one of them on the iPad sees no description for it.
  - yes: Yes, these are right without a story; they stay unflagged.
  - steps 1: Write the story for each one (Details lists them) in a spreadsheet: the item code in one column, its story in the next.
  - steps 2: {ours??Send it to SuperCat in the answer below; SuperCat adds it to the product stories file it builds and brings it in.|Add them to the product stories file and upload it, or send the spreadsheet to SuperCat in the answer below.}
  - steps 3: The stories show on the iPad after that update.
  - short: whether the products without a story should have one
- `row.no_picture` (rests on: Products with no picture or no story are **Confirm**)
  - opener: {lead}{pn??| on the iPad}{named??: {named:comma}{more?? and {more:num} more|}|}.
  - why: A rep who opens one of them on the iPad sees it without a picture.
  - yes: Yes, these are right without a picture; they stay unflagged.
  - steps 1: {ours??Send SuperCat the pictures for these products, as files or web links, named by item number.|{un??Name a picture for each in the products file's picture column (ImageFileName), and upload those pictures to the FTP pictures folder under the same names: eCat finds a product's picture only by the name the products file gives it.|Upload their pictures to the FTP pictures folder, each named the way the products file names it (capitals don't matter).} They show on the iPad after the next pictures update.}
  - steps 2: {ours??SuperCat uploads them; they show on the iPad after the next pictures update.|}
  - short: whether the products without a picture are right as they are
- `row.no_price` (rests on: **Needs attention** only for what costs the client an order or data.)
  - opener: {lead}{named??: {named:comma}{more?? and {more:num} more|}|}.
  - why: Reps see no price for them on the iPad.
  - steps 1: Add them to the price list and upload it again.
  - steps 2: The next products update brings the prices in.
  - short: products without a price
- `row.no_customer_number` (rests on: **The issue leads.**)
  - opener: {head} isn't in {erp}: the order has no customer number, so eCat couldn't send it.
  - more 1: This happens when a rep adds a new customer on the iPad that isn't in {erp} yet: your customers file comes from {erp} each night, so eCat has the customer's number only once the customer is set up there.
  - why: {erp} has no estimate for this order, so the office can't ship or invoice it from {erp} until it is sent.
  - steps 1: In {erp}, find {customer??{customer}|the customer} or set it up as a customer: active, not a sub-customer, with its Customer # filled in (20 characters or fewer, and not a number another customer has), its name and billing address (street, city, province or state, postal code and country), a default sales tax code (GST/HST), and, if it has an email, a valid one.
  - steps 2: The next morning, after the daily customers file from {erp}, look for the customer in Admin Console → Customers → Customers. If it isn't there, something in step 1 is still missing.
  - steps 3: Admin Console → Orders → Orders, search for the order number, open it, click Edit beside Bill to, put the Customer # in Bill to code, and click Save.
  - steps 4: Click Resend order at the top of the order. The Export status box on the order then says whether it went.
  - ongoing: {ongoing}
  - short: an order that isn't in {erp}
  - many: orders that aren't in {erp}
- `row.no_answer` (rests on: **The issue leads.**)
  - opener: {head} got no answer from {erp}: eCat sent it once, no answer came back in time, and nothing tries it again on its own.
  - why: eCat can't tell whether {erp} has it; if it doesn't, the office won't ship or invoice it from there.
  - steps 1: Look for the order in {erp} first, by its order number.
  - steps 2: If it isn't there: Admin Console → Orders → Orders, search for the order number, open it, and click Resend order at the top.
  - steps 3: The Export status box on the order then says whether it went.
  - short: an order {erp} didn't answer
- `row.warehouse` (rests on: **Where a setting would stop it happening again,**)
  - opener: {head} is in eCat but wasn't sent to {erp}: it has no Warehouse, and eCat doesn't send an order to {erp} without one.
  - why: {erp} doesn't have it, so the office can't ship or invoice it from there until it's sent again.
  - steps 1: Ask SuperCat support to set the Warehouse on this order (the Admin Console shows it on the order but can't edit it) and to click Resend order on it.
  - steps 2: The Export status box on the order (Admin Console → Orders → Orders) then says whether it went.
  - again: {setting}
  - short: an order that didn't reach {erp}
  - many: orders that didn't reach {erp}
- `row.stuck` (rests on: **The issue leads.**)
  - opener: {head} isn't in {erp}: {reason}.
  - why: {erp:cap} doesn't have it, so the office can't ship or invoice it from there until it's sent again.
  - steps 1: {s1}
  - steps 2: {s2}
  - steps 3: {s3}
  - steps 4: {s4}
  - again: {again}
  - ongoing: {ongoing}
  - short: an order that didn't reach {erp}
  - many: orders that didn't reach {erp}
- `row.catalog` (rests on: **The issue leads.**)
  - opener: {opener}
  - why: {matters}
  - yes: {yes}
  - steps 1: {s1}
  - steps 2: {s2}
  - steps 3: {s3}
  - steps 4: {s4}
  - short: {short}
  - many: {many}
- `row.rollup` (rests on: **One reason per row.**)
  - opener: {money??{total:money} in {count}|{count:cap}} since {first:day} {all?isn't|aren't} in {erp}: {reason}.
  - more 1: {reasons}
  - more 2: {listed}
  - why: {matters}
  - yes: Yes, {all?it stays|they stay} out of {erp}; {all?it isn't|they aren't} wanted there.
  - steps 1: {s1}
  - steps 2: {s2}
  - steps 3: {s3}
  - steps 4: {s4}
  - short: {short}
  - many: {short}
- `row.wrong_type` (rests on: **The ERP by name:**)
  - opener: {n} {type} orders were sent to {erp} in the last six months.
  - why: {erp:cap} gets them as the wrong kind of document.
  - steps 1: Ask SuperCat support to set up how these orders go to {erp}.
  - short: {type} orders going to {erp} as the wrong kind of document
- `row.message` (rests on: **The issue leads.**)
  - opener: {say}
  - more 1: {same}
  - more 2: {m1??{m1}|}
  - more 3: {m2??{m2}|}
  - more 4: {m3??{m3}|}
  - why: {matters}
  - yes: {yes}
  - steps 1: {s1}
  - steps 2: {s2}
  - short: {short}
- `row.supercat` (rests on: **SuperCat is fixing:**)
  - opener: {say}
  - more 1: {same}
  - more 2: {val??{val}|}
  - why: {matters}
  - short: {short}
- `row.quotes_waiting` (rests on: **Quotes follow the setting.**)
  - opener: {n:n:quote} ({total:money}){one?? from {first:day}| from {first:day} to {last:day}} {n?isn't|aren't} in {erp}.
  - more 1: Your eCat is set to send quotes to {erp} as well as orders (Skip Non-Confirmed Orders is off), so it tried to send {n?this one|these}.
  - more 2: Why {n?it|they} didn't go: {why_}.
  - why: If quotes don't belong in {erp}, nothing is lost, and turning the setting on stops eCat sending them; if they do, the office can't work from {n?this quote|these quotes} in {erp} until {n?it goes|they go}.
  - yes: Yes, {n?it can|they can} stay out of {erp}; {n?it stays|they stay} unflagged.
  - steps 1: If quotes don't belong in {erp}: pick the answer below that has SuperCat turn on Skip Non-Confirmed Orders (a SuperCat staff setting), so eCat stops sending quotes to {erp}.
  - steps 2: If they do: make the fix the reason names, then click Resend order on {n?the quote|each one} in Admin Console → Orders → Orders (Details lists each by number).
  - short: quotes not in {erp}
- `row.no_error_emails` (rests on: **The issue leads.**)
  - opener: No one gets an email {cost:or}: who should?
  - why: Until someone notices on their own, the office isn't told.
  - yes: Yes, no one needs them; it stays unflagged.
  - steps 1: Add an address in Admin Console → Company Settings → Administrative → Error email recipients.
  - short: no one gets error emails
- `row.empty_file` (rests on: **A status says what came in, not only that a file arrived.**)
  - opener: The last {n:num} {file} files{atleast?? (since at least {since:day})| ({since:day} to {last:day})} came in empty, their column headings and nothing under them, so nothing new has come in from them.
  - why: An empty file brings nothing new into eCat, so what eCat shows from the {file} file is from before these files.
  - steps 1: {ours??SuperCat makes this file: SuperCat is checking why it comes out empty.|Check the export in your system that makes the {file} file: it sends the column headings and nothing under them.}
  - steps 2: The next file is checked again.
  - short: files that came in empty
- `row.stopped_file` (rests on: **A status says what came in, not only that a file arrived.**)
  - opener: {file} came in {every} until {last:day} and hasn't come in since.
  - why: Anything newer than {last:day} from this file isn't in eCat, so reps and the office don't see it.
  - yes: Yes, it stopped on purpose; it stays unflagged.
  - steps 1: Find out whether the export that sends the {file} file is still running.
  - steps 2: The next file is checked again.
  - short: a file that stopped coming
- `row.pic_unnamed` (rests on: **Pictures by where they are.**)
  - opener: {nocol??The products file is missing its picture column (ImageFileName), so {n:n:product} {n?has|have} none|{n:n:product} {n?has|have} a blank picture column in the products file}: {named:comma}{more?? and {more:num} more|}.
  - more 1: {found??{found:num} of them already {found?has|have} a picture in eCat, named for {found?its|their} item code (such as "{ex}"): the products file just doesn't name it.|}
  - more 2: {nowhere??{found??The other {nowhere:num}|{nowhere?It|They}} {nowhere?isn't|aren't} in {link??eCat|the FTP pictures folder or in eCat}, by item code or by another name.|}
  - more 3: {hid??{hid:num} more that the products file marks {how} are left out.|}
  - why: eCat finds a product's picture only by the name the products file gives it, so a rep sees these on the iPad without a picture.
  - yes: Yes, these are right without a picture; they stay unflagged.
  - steps 1: {found??Put {found?the name of the picture|the names of the {found:num} pictures} eCat already has (Details lists {found?it|them}) in the picture column (ImageFileName){fixat}.|}
  - steps 2: {nowhere??{link??Put a working web link to a picture of each of the {nowhere:num} in the picture column{fixat}.|For the {nowhere:num} not in the folder or in eCat: upload a picture for each to the FTP pictures folder and name it in the picture column{found??{fixat2}|{fixat}}; or send the pictures to SuperCat, who uploads them.}|}
  - steps 3: They show on the iPad after the next pictures update. Admin Console → Admin Reports → Images Missing from Server is the list of products still without their pictures.
  - short: products the products file names no picture for
- `row.pic_named` (rests on: **Pictures by where they are.**)
  - opener: {n:n:product} {n?names|name} a picture eCat doesn't have: {named:comma}{more?? and {more:num} more|}.
  - more 1: {renames??{renames:num} {renames?is|are} in the FTP pictures folder under another name, such as "{have}" where the products file says "{want}": eCat doesn't match {renames?it|them}.|}
  - more 2: {inecat??{inecat:num} {inecat?is|are} in eCat under another name, such as "{have2}" where the products file says "{want2}".|}
  - more 3: {miss??{split??{miss:num}|{miss?It|They}} {miss?isn't|aren't} in {link??eCat|the FTP pictures folder or in eCat}, by that name or another.|}
  - more 4: {hid??{hid:num} more that the products file marks {how} are left out.|}
  - why: A rep who opens one of them on the iPad sees it without a picture.
  - yes: Yes, these are right without a picture; they stay unflagged.
  - steps 1: {renames??Rename the {renames:num} in the FTP pictures folder to the names the products file gives (Details lists each one).|}
  - steps 2: {inecat??Put the {inecat:num} {inecat?name|names} eCat already has in the picture column (ImageFileName){fixat} (Details lists {inecat?it|them}).|}
  - steps 3: {miss??{link??Open each web link the products file gives (Details lists them) and fix the ones that don't show a picture{fixat}.|Upload the {miss:num} to the FTP pictures folder under the names the products file gives (capitals don't matter), or send them to SuperCat, who uploads them.}|}
  - steps 4: They show on the iPad after the next pictures update. Admin Console → Admin Reports → Images Missing from Server is the list of products still without their pictures.
  - short: pictures the products file names that eCat doesn't have
- `row.pic_left` (rests on: **Pictures under another name.**)
  - opener: {n:num} {n?picture|pictures} in the FTP pictures folder for products without a picture {n?wasn't|weren't} used: {left:comma}{more?? and {more:num} more|}.
  - why: eCat didn't take {n?it|them}, so the products {n?it is|they are} for show on the iPad without a picture.
  - yes: Yes, {n?it can|they can} stay as {n?it is|they are}; {n?it stays|they stay} unflagged.
  - steps 1: {empty??Upload {empty:list} again: the copy in the folder is empty.|}
  - steps 2: {renam??Rename {renam:list} without brackets or slashes, to the name the products file gives, and upload again.|}
  - steps 3: {failed??Open {failed:list}, save {nf?it|them} again as .jpg and upload {nf?it|them} under the same name.|}
  - steps 4: {ext??Rename {ext:list} to .jpg: the folder takes only .jpg, .png, .gif and .tif.|}
  - short: pictures in the FTP folder eCat didn't take

**wrong**
- `wrong.email_invalid`: buyer email in the customers file isn't a valid address (rests on: **Written for the client,**)
- `wrong.name_too_long`: buyer last name in the customers file is longer than 25 characters (rests on: **Written for the client,**)
- `wrong.state_blank`: billing state in the customers file is blank (rests on: **Written for the client,**)

**fix**
- `fix.email_invalid`: correct the buyer email (it has to be a valid address) (rests on: **Written for the client,**)
- `fix.name_too_long`: shorten the buyer last name to 25 characters or fewer (rests on: **Written for the client,**)
- `fix.state_blank`: add the billing state and postal code (rests on: **Written for the client,**)
- `fix.code_taken`: take the repeated customer number out of the customers file, or give the second line its own number. (rests on: **Written for the client,**)
- `fix.listed_twice`: take the repeated lines out of the inventory file. (rests on: **Written for the client,**)
- `fix.no_item_number`: give each line its item number in the products file. (rests on: **Written for the client,**)
- `fix.second_file_item`: add those items to the main products file, or take their lines out of the second file. (rests on: **Written for the client,**)
- `fix.wrong_columns`: correct those lines so each has the same columns as the heading row. (rests on: **Written for the client,**)
- `fix.header_blank`: give the column a heading in the file, or take it out. (rests on: **Written for the client,**)
- `fix.picture_name`: correct the picture name in the products file. (rests on: **Written for the client,**)
- `fix.no_category`: give each a category in the products file. (rests on: **Written for the client,**)
- `fix.custom_field_missing`: add the custom field columns to the products file, or ask SuperCat support to take out the custom fields no longer used. (rests on: **Written for the client,**)
- `fix.other`: ask SuperCat support to read those lines in the file. (rests on: **Written for the client,**)
- `fix.email_guess`: Change customer {customer}'s buyer email to "{guess}", if that is the right address. (rests on: **Show the failing value.**)

**short**
- `short.email_invalid`: a customer with an email that isn't valid (rests on: Needs attention and Confirm rows lead)
- `short.name_too_long`: a customer whose name is too long (rests on: Needs attention and Confirm rows lead)
- `short.state_blank`: a customer with no billing state (rests on: Needs attention and Confirm rows lead)
- `short.listed_twice`: items listed twice in the inventory file (rests on: Needs attention and Confirm rows lead)
- `short.no_item_number`: lines with no item number (rests on: Needs attention and Confirm rows lead)
- `short.second_file_item`: items the second products file names that the main file doesn't (rests on: Needs attention and Confirm rows lead)
- `short.lines`: lines in the {file:lower} file that didn't come in (rests on: Needs attention and Confirm rows lead)
- `short.empty`: files that came in empty (rests on: **A status says what came in, not only that a file arrived.**)
- `short.stopped`: a file that stopped coming (rests on: **A status says what came in, not only that a file arrived.**)

**why**
- `why.code_taken`: The second line for that customer number is skipped, so whatever it held (another ship-to) isn't on the iPad. (rests on: **Written for the client,**)
- `why.listed_twice`: eCat warns the stock shown on the iPad may be wrong for those items. (rests on: **Written for the client,**)
- `why.no_item_number`: Those lines bring nothing in. (rests on: **Written for the client,**)
- `why.second_file_item`: Those lines bring nothing in, so what they carried for those items isn't on the iPad. (rests on: **Written for the client,**)
- `why.wrong_columns`: Those lines bring nothing in. (rests on: **Written for the client,**)
- `why.header_blank`: The column under the blank heading isn't read. (rests on: **Written for the client,**)
- `why.picture_name`: Those products show without that picture on the iPad. (rests on: **Written for the client,**)
- `why.no_category`: They show under Other on the iPad, not in their own category. (rests on: **Written for the client,**)
- `why.custom_field_missing`: What eCat keeps for those custom fields on the products in that file wasn't checked. (rests on: **Written for the client,**)
- `why.other`: What this changes isn't something the import messages say. (rests on: **Written for the client,**)

**lead**
- `lead.pictures`: {un??{un:num} of the {total:n:product} {total?has|have} no picture; the products file names no picture for them|}{un??{nm??, and |}|}{nm??{nm:num} name a picture that isn't in the pictures folder|} (rests on: Products with no picture or no story are **Confirm**)
- `lead.whole`: {n:num} of the {total:n:product} {total?is|are} without {lacks} (rests on: **Counts that show how we checked stay in the proof:**)
- `lead.since`: {n:n:product} added or changed since the last {file:lower} update ({day:day}) are without {lacks} (rests on: **Counts that show how we checked stay in the proof:**)

**lacks**
- `lacks.story`: a story (rests on: **Written for the client,**)
- `lacks.picture`: a picture (rests on: **Written for the client,**)
- `lacks.stock`: a stock number (rests on: **Written for the client,**)
- `lacks.price`: a price (rests on: **Written for the client,**)

**emails**
- `emails.unread_said`: These go out when a file or an order fails. (rests on: **Written for the client,**)
- `emails.unread`: Who gets the error emails wasn't read. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `emails.none_cost`: They go to no one, so no one is told {cost:or}. (rests on: **The issue leads.**)
- `emails.cost_file`: if {auto?a daily|an automated} file fails (rests on: **The issue leads.**)
- `emails.cost_order`: when an order doesn't reach {erp} (rests on: **The issue leads.**)
- `emails.none`: They go to no one. (rests on: **The issue leads.**)
- `emails.support`: {auto??If a nightly file fails, the {daily:list} on the iPads would stop updating, and nobody would know. |}Support adds a recipient the client names. (rests on: **A support note talks about the client, not to them:**)
- `emails.some`: They go to {n} {n?person|people}. (rests on: **A status says what came in, not only that a file arrived.**)

**orders**
- `orders.none_sent`: No orders were sent from the iPads. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.unread`: Orders sent from the iPads weren't read. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.go`: Orders go to {erp} as reps send them. (rests on: **The ERP by name:**)
- `orders.saved_unread`: Whether each order sent from an iPad was saved in eCat couldn't be read on the day. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.none_stuck`: No order sent since {since:day} is stuck on its way to {erp}. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.sent_all`: Reps sent {n:n:order} from their iPads, and {n?it is|{both??both are|all {n:num} are}} saved in eCat. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.sent`: Reps sent {n:n:order} from their iPads. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.young`: {n:n:order} from {end:day} {n?is|are} still on the way and will be judged on the next run. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.before_live`: {n} orders written {first:day} to {last:day}, before {erp} went live, have not been sent to {erp}. Before {live:day} orders waited for the client to collect them. Whether they were keyed into {erp} manually isn't something we can see. (rests on: **A support note talks about the client, not to them:**)
- `orders.type_sent`: {n} {type} orders were sent to {erp} in the last six months. (rests on: **The ERP by name:**)
- `orders.went`: {n} orders failed at least once and then went through (each counted once, by its last answer).{mine?? eCat's own rules stopped some before sending: {mine}.|}{theirs?? {erp:cap} answered: {theirs}.|} (rests on: **A support note talks about the client, not to them:**)
- `orders.went.quote`: "{msg}" ({n}) (rests on: **A support note talks about the client, not to them:**)
- `orders.went.never`: {n} {n?wasn|weren}'t tried yet (rests on: **A support note talks about the client, not to them:**)
- `orders.went.code`: for {n}, eCat's own export step failed (the order has no ship-to code) (rests on: **A support note talks about the client, not to them:**)
- `orders.went.no_answer`: for {n}, no answer came back from {erp} in time (rests on: **A support note talks about the client, not to them:**)
- `orders.went.join`: {a}; {b} (rests on: **A support note talks about the client, not to them:**)
- `orders.resub`: {n:n:order}, written {first:day} to {last:day}, {n?is a resubmission|are resubmissions} (a copy of an earlier order){split??; {never} {never?wasn|weren}'t tried yet|}. eCat's own rule doesn't send a resubmission to {erp}, so Resend can't clear {n?it|them}. Whether each earlier order reached {erp} can't be seen. (rests on: **A support note talks about the client, not to them:**)
- `orders.resub_known`: {n:n:resubmitted order}, written {first:day} to {last:day}, {n?falls|fall} in that time and still {n?sits|sit} in eCat as waiting to send: {rule}. Clearing {n?it|them} is for support. (rests on: **A support note talks about the client, not to them:**)
- `orders.resub_known.both`: eCat's own rule stopped {stopped}; {untried} {untried?hasn|haven}'t been tried, and the same rule would stop {untried?it|them} (rests on: **A support note talks about the client, not to them:**)
- `orders.resub_known.stopped`: eCat's own rule stopped {n?it|them} (rests on: **A support note talks about the client, not to them:**)
- `orders.resub_known.untried`: {n?it hasn|they haven}'t been tried, and eCat's own rule would stop {n?it|them} (rests on: **A support note talks about the client, not to them:**)
- `orders.list`: {orders:list}{more?? and {more} more|} {tail}. (rests on: **The item:**)
- `orders.list.one`: {first?Order|order} {number}{customer?? for {customer}|}, {total:money}{type?? ({type})|}{rep??, sent by {rep}|} on {day:day} (rests on: **The item:**)
- `orders.list.before`: {n?was|were} sent before {erp} went live on {live:day} and {n?isn|aren}'t saved (rests on: **A support note talks about the client, not to them:**)
- `orders.list.test`: {n?is a test order|are test orders} by the customer's name and aren't saved (rests on: **A support note talks about the client, not to them:**)
- `orders.match`: Order {order}: its bill-to has the same {how} as {name}, a customer eCat already has as {code}. (rests on: **Written for the client,**)
- `orders.twin`: The same rep sent order {twin} for the same customer and the same total {mins:n:minute} later; it isn't saved either. Restore one; restore both only if both orders were meant. (rests on: **Written for the client,**)
- `orders.detail`: Order {number}{type?? ({type})|}{rep??, sent by {rep}|}.{said?? {said}|} (rests on: **Written for the client,**)
- `orders.head`: The {total:money} {noun}{customer?? for {customer}|} from {day:day} (rests on: **The item:**)
- `orders.reached`: It reached eCat on {day:day}. (rests on: **Written for the client,**)
- `orders.said.ecat`: eCat didn't send it: its own rule stopped it with "{msg}". (rests on: **Written for the client,**)
- `orders.said.code`: eCat's own step that sends the order failed on the blank ship-to code. (rests on: **Written for the client,**)
- `orders.backlog_detail`: {noun:cap} {number}: {head:low1}. {why:cap}. (rests on: **The item:**)
- `orders.older_detail`: {noun:cap} {number}: {head:low1}. {why:cap}. To fix it: {fix} (rests on: **The item:**)
- `orders.no_customer_note`: eCat stopped before it looked the customer up, so it didn't check whether this customer is in QuickBooks or in the customers file. (rests on: **Written for the client,**)
- `orders.warehouse_group`: Which user group the rep who sent the order with no Warehouse is in wasn't read, so why that order came without one isn't known. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.warehouse_again`: Whether a rep can enter the Warehouse again on the iPad for an order already sent wasn't checked. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.done_later`: {head} didn't reach {erp} at first: {why}. Known: {says} (rests on: **An open ticket on the same issue**)
- `orders.resent_open`: Order {number} has one more part on its number than a first submission, which would make it the rep's second try; no saved read shows an earlier submission of it. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.unsaved_why`: {head} reached eCat and wasn't saved. eCat keeps what the iPad sent, not why it wasn't saved: that answer goes back to the iPad alone, so support asks the rep what the iPad showed. (rests on: **A support note talks about the client, not to them:**)
- `orders.zero_unchecked`: The items on the {n:n:order} with no amount weren't read, so whether {n?it is a sample order|they are sample orders} wasn't checked against the products file. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.unsaved_lead`: Known: {says} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.erp_detail`: {x} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `orders.reply_detail`: {noun:cap} {number}: {head}. (rests on: **Counts that show how we checked stay in the proof:**)
- `orders.reason_head`: {reason} ({count}): (rests on: **The ERP backlog is a small table.**)
- `orders.unsaved_no_export`: Sent from an iPad but not saved in eCat, on a client whose iPads email each order and don't send orders to an ERP, so it goes to support: {text} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**read**
- `read.product_names`: product names: products: item number, name and short description for the items named on this page, for this client alone (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `read.resub_earlier`: the earlier order of each resubmission: for each of the {n} resubmitted orders, the earlier order it copies and whether that one was sent to {erp}, for this client alone (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `read.unsaved_by_order`: unsaved orders, by order: order number, type, customer, rep and total from the iPad's own copy, for this client alone (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**reason**
- `reason.no_customer`: the order has no customer number (rests on: **Written for the client,**)
- `reason.ship_to`: the order has no ship-to code (rests on: **Written for the client,**)
- `reason.never`: eCat hasn't tried to send it (rests on: **Written for the client,**)
- `reason.ecat`: eCat's own rule stopped it with "{msg}" (rests on: **Written for the client,**)
- `reason.no_answer`: eCat sent it once and no answer came back in time (rests on: **Written for the client,**)
- `reason.erp`: {erp} answered "{msg}" (rests on: **The ERP by name:**)
- `reason.reply`: {say} (rests on: **The ERP by name:**)

**fixd**
- `fixd.no_customer`: set the customer up in {erp} (or find it there), put its {erp} customer number in the order's Bill to code (Admin Console → Orders → Edit), then click Resend. (rests on: **Written for the client,**)
- `fixd.ship_to`: fill in the order's Ship to code (Admin Console → Orders → Edit) with a code {erp} has for that customer ({erp} answers that it can't find a code it doesn't have), then check {erp} first (eCat creates the order there before the step that failed): if part of the order is there, remove the partial order in {erp}; then click Resend. With a partial order left there, {erp} answers that the order already exists. (rests on: **Written for the client,**)
- `fixd.never`: click Resend (Admin Console → Orders). (rests on: **Written for the client,**)
- `fixd.no_answer`: look for the order in {erp} first; click Resend (Admin Console → Orders) only if it isn't there. (rests on: **Written for the client,**)
- `fixd.copy`: this order is shaped like a copy of an earlier order, so check {erp} for the earlier order first: a new PO number would send it twice. (rests on: **Written for the client,**)
- `fixd.po`: put a new PO number in the order's Customer PO (Admin Console → Orders → Edit), then click Resend. (rests on: **Written for the client,**)
- `fixd.promo`: ask SuperCat support to correct the code (the Admin Console can't edit it) and send it again. (rests on: **Written for the client,**)
- `fixd.hold`: release the hold in {erp}, then click Resend. (rests on: **Written for the client,**)
- `fixd.locked`: check {erp} for it first: if it isn't there, click Resend (Admin Console → Orders); if part of it is there, remove the partial order in {erp} first, then click Resend, or {erp} answers that the order already exists. (rests on: **Written for the client,**)

**ongoing**
- `ongoing.no_customer`: reps will keep adding new customers on the iPad, so this will come up again; this page flags each new one{emails??, and eCat emails {emails?the person|the {emails:num} people} on Admin Console → Company Settings → Administrative → Error email recipients each time|}. (rests on: **A change that can't be stopped says so:**)

**setting**
- `setting.unread`: make Warehouse a required order field and assign it to every rep user group ({where}). Whether it already is wasn't checked. (rests on: **Where a setting would stop it happening again,**)
- `setting.no_field`: there is no Warehouse order field to require; ask SuperCat support to add one ({where}). (rests on: **Where a setting would stop it happening again,**)
- `setting.done`: Warehouse is already a required order field and is assigned to every user group, so no setting is left to change. (rests on: **Where a setting would stop it happening again,**)
- `setting.groups`: {required??Warehouse is already a required order field, and it is assigned to|tick Required on the Warehouse order field ({where}); it is assigned to} {with} of the {n} user groups: assign it to the other {m:n:group} ({names:list}) in {where}, so the iPad asks {m?that group|those groups} for it too; {reps:n:user} in {m?it|them} {reps?has|have} logged in on an iPad since {since:day}. (rests on: **Where a setting would stop it happening again,**)

**name**
- `name.orders_to`: Orders to {erp} (rests on: **The ERP by name:**)
- `name.orders`: Orders (rests on: **Written for the client,**)
- `name.emails`: Error emails (rests on: **Written for the client,**)

**left**
- `left.ship_to`: eCat started creating it in {erp} and the step failed on the blank ship-to code, so part of it may be there, but the order isn't complete. (rests on: **Written for the client,**)
- `left.never`: It isn't in {erp} unless someone entered it another way. (rests on: **Written for the client,**)
- `left.ecat`: eCat stopped it before sending, so it isn't in {erp} unless someone entered it another way. (rests on: **Written for the client,**)
- `left.no_answer`: It may or may not be in {erp}; if it isn't, it won't ship or be invoiced from there. (rests on: **Written for the client,**)
- `left.erp`: eCat sent it and {erp} didn't accept it, so it isn't there unless someone entered it another way. (rests on: **Written for the client,**)
- `left.locked`: eCat sent it and {erp} answered with that error; part of it may be in {erp}. (rests on: **Written for the client,**)
- `left.empty`: "{name}" (an empty file) (rests on: **Pictures under another name.**)
- `left.brackets`: "{name}" (brackets in its name) (rests on: **Pictures under another name.**)
- `left.failed`: "{name}" (eCat couldn't read it) (rests on: **Pictures under another name.**)
- `left.extension`: "{name}" (eCat doesn't read {ext}) (rests on: **Pictures under another name.**)

**rollup**
- `rollup.reason`: {count}: {say} (rests on: **Counts that show how we checked stay in the proof:**)
- `rollup.listed`: {noun:cap} {number}: {head}. (rests on: **Counts that show how we checked stay in the proof:**)
- `rollup.office`: Until each one is in {erp}, the office can't ship or invoice it from there. (rests on: **One reason per row.**)
- `rollup.short`: orders that didn't reach {erp} (rests on: **Counts that show how we checked stay in the proof:**)
- `rollup.unsaved`: orders sent from an iPad but not saved in eCat (rests on: **Counts that show how we checked stay in the proof:**)
- `rollup.unsaved_one`: an order sent from an iPad but not saved in eCat (rests on: **Counts that show how we checked stay in the proof:**)
- `rollup.zero`: whether {n?an order|orders} with no amount, sent from an iPad but not saved, {n?was|were} meant as {n?a real order|real orders} (rests on: **Counts that show how we checked stay in the proof:**)

**older**
- `older.count_kinds`: {orders??orders{quotes?? and quotes|}|quotes} (rests on: **Counts that show how we checked stay in the proof:**)
- `older.count_mixed`: {orders??{orders:n:order}{quotes?? and {quotes:n:quote}|}|{quotes:n:quote}} (rests on: **Counts that show how we checked stay in the proof:**)
- `older.after_live`: These aren't from before {erp} went live: {erp} answered each one itself, and it took {exported} orders from eCat in the last six months. (rests on: **A support note talks about the client, not to them:**)
- `older.count`: {quotes??{orders:n:order} and {quotes:n:quote}|{all} orders} (rests on: **Counts that show how we checked stay in the proof:**)

**zero**
- `zero.bit`: one{customer?? for {customer}|} on {day:day} (rests on: **The item:**)

**same**
- `same.more`: The same for {n:n:more line/more lines}{named??: {others??{named:comma} and {others:num} more|{named:list}}|}. (rests on: **Counts that show how we checked stay in the proof:**)

**script**
- `script.sets`: Your order item numbers are built from the options picked in {sets:list}, so a group with no choices leaves those item numbers without that part. (rests on: **Written for the client,**)
- `script.group_yes`: Your order item numbers use that group: {code} is in {sets:list}, which the item number script reads, so those item numbers miss that part. (rests on: **Written for the client,**)
- `script.group_no`: Your order item numbers don't use that group: {code} is in {gsets:list}, and the item number script reads {sets:list}. (rests on: **Written for the client,**)
- `script.group_unused`: No product uses that group ({code}), so no item number misses that part. (rests on: **Written for the client,**)
- `script.every`: Your order item numbers are built from the options picked. (rests on: **Written for the client,**)
- `script.other`: Your order item numbers are built by a script from the options picked. (rests on: **Written for the client,**)

**fixm**
- `fixm.client_auto`: Make the change in {source:your}: the {file:lower} file comes in from it {every}, so a change made only in eCat is overwritten by the next file. The next file is checked again. (rests on: **The fix follows how the file arrives.**)
- `fixm.client`: The {file:lower} file is a manual import: {value??give SuperCat the value in the answer below, or correct|correct} {where} in the {file:lower} file and upload the file again. (rests on: **The fix follows how the file arrives.**)
- `fixm.built`: SuperCat builds the {file:lower} file from your spreadsheet: {value??give SuperCat the value in the answer below, or correct|correct} it in your spreadsheet and send it to SuperCat, which builds the file again and brings it in. (rests on: **Built files are fixed in the spreadsheet.**)
- `fixm.support_1`: This is an error in eCat itself, not in your file: SuperCat support finds what caused it and loads the file again. (rests on: **Every row carries its fix.**)
- `fixm.support_2`: Pick it in the answer below; the next file is checked again. (rests on: **Every row carries its fix.**)
- `fixm.folder`: It shows on the iPad after the next pictures update. (rests on: **Written for the client,**)

**terms**
- `terms.option_code`: An option code is the short code each choice has in your options file, such as a fabric's code; Admin Console → Products → Options shows each group with the codes it holds. (rests on: **eCat terms in plain words.**)

**every**
- `every.day`: each day (rests on: **The fix follows how the file arrives.**)
- `every.weekday`: each weekday (rests on: **The fix follows how the file arrives.**)
- `every.many`: several times a day (rests on: **The fix follows how the file arrives.**)
- `every.week`: each week (rests on: **The fix follows how the file arrives.**)

**where**
- `where.line`: line {line} (rests on: **The fix follows how the file arrives.**)
- `where.that`: that line (rests on: **The fix follows how the file arrives.**)
- `where.pic_system`: in {source:your}; the next products file brings the names in (rests on: **Built files are fixed in the spreadsheet.**)
- `where.pic_built`: of your products spreadsheet and sends it to SuperCat, which builds the products file again (rests on: **Built files are fixed in the spreadsheet.**)
- `where.pic_upload`: of the products file and uploads it again (rests on: **Built files are fixed in the spreadsheet.**)
- `where.lines`: lines {lines:list} (rests on: **The fix follows how the file arrives.**)

**reply**
- `reply.head`: Your answer: (rests on: **Every row can be answered on the page.**)
- `reply.value`: SuperCat corrects the {file:lower} file with this value and brings it in again{what?? ({what})|}: (rests on: **Every row can be answered on the page.**)
- `reply.self_auto`: Your team fixes it in {source:your}; the next {file:lower} file brings the change in and is checked again. (rests on: **The fix follows how the file arrives.**)
- `reply.self_auto_all`: Your team fixes the {n:num} in {source:your} (Details lists them); the next {file:lower} file brings the changes in and is checked again. (rests on: **The fix follows how the file arrives.**)
- `reply.self_manual`: Your team corrects the {file:lower} file and uploads it again; it is checked again when it comes in. (rests on: **The fix follows how the file arrives.**)
- `reply.self_sheet`: Your team corrects it in your spreadsheet and sends it to SuperCat; SuperCat builds the {file:lower} file from it and brings it in. (rests on: **Built files are fixed in the spreadsheet.**)
- `reply.sheet_value`: SuperCat corrects it in your spreadsheet and builds the {file:lower} file again, with this value{what?? ({what})|}: (rests on: **Built files are fixed in the spreadsheet.**)
- `reply.self_folder`: Your team uploads them to the FTP pictures folder, each named the way the products file names it; they show on the iPad after the next pictures update. (rests on: **Every row can be answered on the page.**)
- `reply.right`: No change: {x} (rests on: **Every row can be answered on the page.**)
- `reply.right_default`: No change: this is right as it is; this page stops flagging it. (rests on: **Every row can be answered on the page.**)
- `reply.check_in`: No change: {n?it's|they're} already in {erp}; this page stops flagging {n?it|them}. (rests on: **Every row can be answered on the page.**)
- `reply.check_real`: No change: {n?it wasn't a real order|they weren't real orders}; this page stops flagging {n?it|them}. (rests on: **Every row can be answered on the page.**)
- `reply.recover`: SuperCat recovers {n?it|them} from Order Recovery; {n?it then goes|they then go} to {erp} like any new order. (rests on: **Every row can be answered on the page.**)
- `reply.resend`: SuperCat resends {n?it|them} to {erp}; the Export status on the order then says whether it went. (rests on: **Every row can be answered on the page.**)
- `reply.self_order`: Your team makes the change and clicks Resend order on the order in Admin Console. (rests on: **Every row can be answered on the page.**)
- `reply.self_orders`: Your team makes the fix on each one and clicks Resend order on each in Admin Console. (rests on: **Every row can be answered on the page.**)
- `reply.order_value`: SuperCat puts this {what} on the order and resends it: (rests on: **Every row can be answered on the page.**)
- `reply.not_wanted`: No change: {n?it isn't|they aren't} wanted in {erp} any more; this page stops flagging {n?it|them}. (rests on: **Every row can be answered on the page.**)
- `reply.bulk_value`: SuperCat uses one value for all {n:num}: (rests on: **Every row can be answered on the page.**)
- `reply.leave_off`: No change: leave {n?it|them} off the iPads; this page stops flagging {n?it|them}. (rests on: **One answer per row.**)
- `reply.name_pictures_sheet`: SuperCat puts {n?the name of the picture|the names of the {n:num} pictures} eCat already has in your products spreadsheet (Details lists {n?it|them}) and brings the products file in again. (rests on: **Built files are fixed in the spreadsheet.**)
- `reply.name_pictures_self`: Your team puts {n?the name of the picture|the names of the {n:num} pictures} eCat already has (Details lists {n?it|them}) in the picture column in {source:your}; the next products file brings them in. (rests on: **Pictures under another name.**)
- `reply.name_pictures_file`: Your team puts {n?the name of the picture|the names of the {n:num} pictures} eCat already has (Details lists {n?it|them}) in the picture column of the products file and uploads it again. (rests on: **Pictures under another name.**)
- `reply.rename_upload`: SuperCat renames {n?it|them} without brackets or slashes and uploads {n?it|them} again, to these names: (rests on: **Pictures under another name.**)
- `reply.rename_ftp`: SuperCat renames the {n:num} in the FTP pictures folder to the names the products file gives: (rests on: **Pictures under another name.**)
- `reply.email_add`: SuperCat adds this address: (rests on: **Every row can be answered on the page.**)
- `reply.self_emails`: Your team adds an address in Admin Console → Company Settings → Administrative → Error email recipients. (rests on: **Every row can be answered on the page.**)
- `reply.self_upload`: Your team uploads the {n:num} {n?picture|pictures} to the FTP pictures folder under the {n?name|names} the products file gives; they show on the iPad after the next pictures update. (rests on: **Pictures under another name.**)
- `reply.self_upload_name`: Your team uploads the {n:num} {n?picture|pictures} to the FTP pictures folder and names each in the picture column {where}. (rests on: **Pictures under another name.**)
- `reply.send_pictures`: Your team sends SuperCat the {n:num} {n?picture|pictures} (picture files, or web links to them), by item code; SuperCat uploads them under the {n?name|names} the products file gives. Attach the file: (rests on: **Send us a file.**)
- `reply.send_pictures_name`: Your team sends SuperCat the {n:num} {n?picture|pictures} (picture files, or web links to them), by item code; SuperCat uploads them, names each in the products file and brings it in again. Attach the file: (rests on: **Send us a file.**)
- `reply.send_pictures_auto`: Your team sends SuperCat the {n:num} {n?picture|pictures} (picture files, or web links to them), by item code; SuperCat uploads each named for its item code (such as "{ex}") and your team puts those names in the picture column in {source:your}. Attach the file: (rests on: **Send us a file.**)
- `reply.send_stories`: Your team sends SuperCat the story text, one per item code; SuperCat adds it to the product stories file and brings it in. Attach the file: (rests on: **Send us a file.**)
- `reply.send_codes`: Your team sends SuperCat the option codes each group should list; SuperCat corrects the option groups file and brings it in again. Attach the file: (rests on: **Send us a file.**)
- `reply.send_values`: Your team sends SuperCat the corrected {noun} ({what}); SuperCat corrects the {file:lower} file and brings it in again. Attach the file: (rests on: **Send us a file.**)
- `reply.self_link`: Your team puts a working web link to a picture of each in the picture column in {source:your}; the next products file brings them in. (rests on: **Pictures under another name.**)
- `reply.bulk_remove`: Your team takes these old {noun} out of the {file:lower} file before its next upload; this page stops flagging them. (rests on: **Every row can be answered on the page.**)
- `reply.bulk_right`: No change for all {n:num}: {x} (rests on: **Every row can be answered on the page.**)
- `reply.setting`: SuperCat {x} (rests on: **A setting that solves it is offered as a box.**)
- `reply.skip_quotes`: SuperCat turns on Skip Non-Confirmed Orders, so quotes stay in eCat and stop going to {erp}; this page stops flagging them. (rests on: **Quotes follow the setting.**)
- `reply.codes`: SuperCat lists these option codes in group {group??{group}|this group}: (rests on: **Option groups in plain words.**)
- `reply.codes_add`: SuperCat adds these options to the options file, each with its name: (rests on: **Option groups in plain words.**)
- `reply.self_reupload`: Your team saves {n?it|them} again as .jpg and uploads {n?it|them} to the FTP pictures folder under the same {n?name|names}; {n?it shows|they show} on the iPad after the next pictures update. (rests on: **Pictures under another name.**)
- `reply.feed_self_stopped`: Your team starts the export in your own system that sends the {file:lower} file again{source??|}; the next file is checked again. (rests on: **Every row carries its fix.**)
- `reply.feed_self_empty`: Your team fixes the export in your own system that makes the {file:lower} file, so it comes with its rows{source??|}; the next file is checked again. (rests on: **Every row carries its fix.**)
- `reply.support_order`: SuperCat finds why {erp} turned {n?it|them} down, fixes it on its side and resends {n?it|them}. (rests on: **Every row carries its fix.**)
- `reply.self_resend`: Your team clicks Resend order on the order in Admin Console. (rests on: **Every row can be answered on the page.**)
- `reply.support_fix`: SuperCat {todo} (rests on: **Every row can be answered on the page.**)

**todo**
- `todo.feed_empty`: finds why the job that makes the {file:lower} file sends it empty, and runs it again; the next file is checked again. (rests on: **Every row carries its fix.**)
- `todo.feed_stopped`: finds why the job that sends the {file:lower} file stopped, and starts it again; the next file is checked again. (rests on: **Every row carries its fix.**)

**val**
- `val.fields`: In the file: {pairs:list}. (rests on: **Show the failing value.**)
- `val.guess`: It has no ending after the company name: is it "{guess}"? (rests on: **Show the failing value.**)
- `val.guess_from`: The proposed address "{guess}" adds {file_??the ending the file's other addresses at that company use|".com", the usual ending; no other address in the file is at that company}. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `val.pair`: {field} "{value}" (rests on: **Show the failing value.**)
- `val.blank`: {field} blank (rests on: **Show the failing value.**)
- `val.cut`: The file has "{full}"; eCat kept "{kept}". (rests on: **Show the failing value.**)
- `val.short`: Shortened to fit: "{short}". (rests on: **Show the failing value.**)
- `val.email`: Corrected, it reads "{fixed}". (rests on: **Show the failing value.**)
- `val.line`: That line is {what}, with the quote marks in: {bad} (rests on: **Show the failing value.**)
- `val.what.order`: order {order}{cust?? for customer {cust}|}{day?? of {day:day}, {year}|} (rests on: **Show the failing value.**)
- `val.what.invoice`: invoice {invoice}{order?? (order {order})|}{cust?? for customer {cust}|}{day?? of {day:day}, {year}|} (rests on: **Show the failing value.**)
- `val.what.tracking`: the tracking for invoice {invoice} (rests on: **Show the failing value.**)
- `val.what.line`: line {line} (rests on: **Show the failing value.**)
- `val.next`: The line after line {line} in the saved file (of {day:day}) is a whole record{whole??|: it isn't, so eCat read on from the wrong place}. (rests on: **Show the failing value.**)
- `val.missing`: No value shown for line {line}{key?? ({key})|}: {note}. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `val.from`: Values on this row come from the saved file {file} (line {line}{how?? found by {how}|}). (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `val.rec`: {key} ({says}) (rests on: **Show the failing value.**)

**quotes**
- `quotes.reason_n`: {n:num}: {reason} (rests on: **Quotes follow the setting.**)
- `quotes.unread`: {n:n:quote} didn't reach the ERP, and whether the org sends quotes (Skip Non-Confirmed Orders) wasn't read: not flagged. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `quotes.skipped`: {n:n:quote} {n?is|are} in eCat only: Skip Non-Confirmed Orders is on, so eCat never sends a quote; not flagged. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**fixat2**
- `fixat2.system`:  in {source:your} (rests on: **Built files are fixed in the spreadsheet.**)
- `fixat2.built`:  of your products spreadsheet (rests on: **Built files are fixed in the spreadsheet.**)
- `fixat2.upload`:  of the products file (rests on: **Built files are fixed in the spreadsheet.**)

**fixat**
- `fixat.system`:  in {source:your}: the products file comes in from it {every}, so a change made only in eCat is overwritten by the next file (rests on: **Built files are fixed in the spreadsheet.**)
- `fixat.built`:  of your products spreadsheet, and send it to SuperCat, who builds the products file from it (rests on: **Built files are fixed in the spreadsheet.**)
- `fixat.upload`:  of the products file, and upload the file again (rests on: **Built files are fixed in the spreadsheet.**)

**fam**
- `fam.line`: {k?One of them is a version|{k:num} of them are versions} of {nb?one item|{nb:num} items} (the same item code with a different ending, such as a finish), and a version can show its item's picture: Details lists them. (rests on: **Versions share a picture.**)
- `fam.rec`: {base}: {codes:comma}{pic?? (could use "{pic}")|} (rests on: **Versions share a picture.**)

**rec**
- `rec.fam`: Versions of one item, each set able to use one picture: {items}. (rests on: **Versions share a picture.**)
- `rec.one`: {items:comma}. (rests on: **Every affected record in the toggle.**)
- `rec.all`: The {n:num} {noun}: {items:comma}. (rests on: **Every affected record in the toggle.**)
- `rec.some`: {k:num} of the {n:num} {noun}, by item code: {items:comma}. (rests on: **Every affected record in the toggle.**)
- `rec.short`: The reads name {k:num} of the {n:num} {noun} the row counts; the row's Details list shows those and says so. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**stories**
- `stories.files`: The saved products file {prodf} and stories file {storyf} give {k:n:product} without a story{same??, as the read does: Details lists every one| and the read {n:num}: Details keeps the read's list}. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**pic**
- `pic.hidden`: {n:n:product} without a picture are marked {how} in the products file: left off the page's picture rows, since reps don't see them. (rests on: **Pictures under another name.**)
- `pic.rec`: {code} → "{name}" (rests on: **Pictures under another name.**)
- `pic.rename`: rename "{have}" to "{want}" (rests on: **Pictures under another name.**)
- `pic.name`: name "{have}" in the products file (rests on: **Pictures under another name.**)
- `pic.again`: upload "{want}" again (rests on: **Pictures under another name.**)
- `pic.named`: named "{want}", not in eCat (rests on: **Pictures under another name.**)
- `pic.shared`: named "{want}", the same name as {k:num} of these products, not in eCat (rests on: **Pictures under another name.**)
- `pic.only_as`: named "{want}", only as "{have}" at SuperCat, which the iPad can't show (rests on: **Pictures under another name.**)
- `pic.nowhere`: no picture in the FTP pictures folder or in eCat (rests on: **Pictures by where they are.**)
- `pic.nolink`: no picture link in the products file, and no picture in eCat (rests on: **Pictures by where they are.**)
- `pic.badlink`: the link "{want}" gives no picture (rests on: **Pictures under another name.**)
- `pic.again_support`: {n:num} of the products name a picture eCat took under that very name before that isn't showing now: on the page they count with the pictures to upload again. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `pic.support`: Pictures checked against the products file {file} ({rows:n:product}), eCat's record of the pictures it took ({codes:num} of {without:n:product} without a picture have one whose name starts with their item code), and the FTP pictures folder ({left:num} left there unused). (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `pic.unused`: Left in the FTP pictures folder, not for a product without a picture: {names:comma}. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)
- `pic.not_in_file`: {n:n:product} without a picture aren't in the products file of {day:day}: {codes:comma}. (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**stopped**
- `stopped.came_with`: Its last import, on {day:day}, also brought in the {files} {many?files|file}. (rests on: **Written for the client,**)

**group**
- `group.fix_many`: List each group's option codes on its line ({lines:list}). (rests on: **No admin terms for option groups.**)
- `group.same`: The same for {n:num} more {n?group|groups}: {named:comma}{others?? and {others:num} more|}. (rests on: **Counts that show how we checked stay in the proof:**)
- `group.say_one`: Option group {code} (line {line} of the option groups file) has no choices listed, so it came in empty. (rests on: **No admin terms for option groups.**)
- `group.say_many`: Option groups {codes:list}{more?? and {more:num} more|} have no choices listed in the option groups file, so they came in empty. (rests on: **No admin terms for option groups.**)
- `group.say_codes`: Option group {code} (line {line} of the option groups file) lists options {codes}, which aren't in your options file, so it came in without them. (rests on: **No admin terms for option groups.**)
- `group.rec`: line {line}: {codes} (rests on: **No admin terms for option groups.**)
- `group.script`: For support, how the order item number script reads it: {x} (rests on: what couldn't be read goes in "What we couldn't check", in the support file)

**table**
- `table.head`: | Why | Orders | What to do (rests on: **The ERP backlog is a small table.**)
- `table.row`: | {reason} | {count} | {todo} (rests on: **The ERP backlog is a small table.**)
<!-- end of the pattern list -->

## What never changes

Every number comes from a fact, and the claim check still applies. No guessing a cause. One question and one reply per
card (LOCKED 43). No "because" on a card; use a colon or two sentences. The charter's "Never" list stands.
