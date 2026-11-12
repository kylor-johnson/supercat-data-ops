# How the agent talks: communication standards

Adopted 2026-11-11, written by the orchestrator after Kylor's grades on the rerun (LOCKED 45, 46). Kylor: "just do
whatever you believe is the most ELITE". Change it only through a LOCKED item.
Every client card and support note answers to this page, and `evals/charter_lint.py` enforces its word list.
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
