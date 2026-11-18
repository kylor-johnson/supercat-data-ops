# How the agent talks: communication standards

Adopted 2026-11-11, written by the orchestrator after Kylor's grades on the rerun (LOCKED 45, 46). Kylor: "just do
whatever you believe is the most ELITE". Change it only through a LOCKED item.
Every client card, support note and import account page answers to this page, and `evals/charter_lint.py` enforces its word list.
Today the cards come from templates, so this page is the spec for the templates and the lint's word list. If a model
later writes or rewords cards, this same page is its instructions, and the same lint checks what it writes. Keep it
short enough for a model to follow whole.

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
table in `rules/import_account.py` cites a line here. Where a call of Nov 18 differs from one of Nov 17, Nov 18 wins.

**How a row reads**
- **The issue leads.** Every row opens with the issue in one plain sentence (customer, amount, date). Then why it
  matters. Then the fix as numbered steps, each saying where to click. A count of orders sent, or any line that names
  no issue, is never the opener: it goes in the details. (Nov 18)
- **Where a setting would stop it happening again,** the row has two fixes: this one, and the setting. ("wouldnt the
  fix be to suggest requiring order fields", Nov 17)
- **Written for the client,** not a SuperCat admin: "it still reads like only a supercat admin could understand"
  (Nov 17). Order numbers, reps and import messages go in the details.
- **An open ticket on the same issue** is named on the row, with its date and where it stands. Where neither tickets
  nor HubSpot have anything, the row says **"nothing on record"**, never that nobody asked. (Nov 18)

**Status words**
- **Needs attention** only for what costs the client an order or data. **Confirm** for anything else that needs a yes
  or no, with what happens on yes. (Nov 18)
- Products without a main picture or a story are **Confirm**, never Needs attention; "these are right as they are"
  stops the flag for those products. (Nov 18)
- **Up to date** and **Not set up** stand. "Can't see" is never a status: "what does 'cant see' even mean?" (Nov 17);
  what couldn't be read goes in "What we couldn't check", for support.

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

## Two rewrites, from the rerun page

- Before: "Your ERP refused 4 orders from your reps."
  After: "4 orders from November didn't get into Business Central. We sent each one, and Business Central sent it
  back with an error, so they won't ship until they're fixed."
- Before: "1 order your reps sent isn't in your Orders list."
  After: "An order Sam sent from their iPad on November 3 didn't save in SuperCat. It isn't in Admin Console → Orders,
  and it hasn't gone to Business Central."

## When a model writes or rewords

- It gets the facts (each number, name and date with its source) and this page, and nothing else to write from.
- It may change words and order, never a fact: every number, name and date in its text must be one it was given.
- What it writes passes the same gates as a template: the claim check, the word list above, one question and one reply.
  If it fails, the template's text ships instead.

## What never changes

Every number comes from a fact, and the claim check still applies. No guessing a cause. One question and one reply per
card (LOCKED 43). No "because" on a card; use a colon or two sentences. The charter's "Never" list stands.
