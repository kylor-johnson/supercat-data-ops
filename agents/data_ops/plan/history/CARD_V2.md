# Admin card v2: from Kylor's two rounds of feedback (the next build step)

Written 2026-11-03 at the end of the session that built the first cards (OT6 v0.4, OT7 v0.2, OT1-L4 v0.2;
golden set v0.14). **Built later on 2026-11-03** (OT6 v0.5, OT7 v0.3, OT1-L4 v0.3; golden set v0.15, `../evals/RESULT_v0.15.md`).
Left: Kyla's answers on the F29 page as cases; Kylor's read of the v2 page (private `reports/card_v2_review_2026-11-03.html`). Client names appear only as pseudonyms; the key is private.

## What Kylor said (his words, in order)

1. On the v0.3 sentence for F29 (four orders received and never saved): "this makes no sense to me and if I
   was an admin who got this update, I would be so confused. Also I thought this was meant to provide a solve
   as well and not just show the issue." → v1 cards: plain headline, fix as numbered steps, "What we checked".
   He then called the hand-made F29 page "fantastic" and is sharing it with support (Kyla) for feedback.
2. On the v1 cards: "a bit tone deaf"; "call out the actual rep or more concrete things"; "decent but a bit
   tone deaf and lack actionable shit"; **"SOME OF THESE THINGS NEED CLIENT INPUT OR NEEDS THEM TO DO IT,
   ESPECIALLY WHEN DEALING WITH ORDERS."** "A decent start."
3. On the held-from-ERP card: "what does this mean?"; "are all of these clients pushing orders to an ERP? how
   do we know that?"; "if it is marked as do not send to the ERP, why would we call that out?"
4. Where it ends up (also in `plan/history/NORTH_STAR_v2.md`, "Where flag-and-fix ends up"): spot it before the client
   knows; send a note (email or HelpScout) proposing the fix and asking to confirm; fix on their reply and
   verify; an outstanding list and a done list (audit trail) they can see; full autonomy only after it is
   tested and hardened to the limit. **Not now**: do not fix current issues; test and harden first.

## Answers to his questions (Verified unless marked)

- **"Held back from your ERP" means**: the order is saved in SuperCat with `to_export = false`, so the exporter
  never sends it. At submit, `Orders::Create#hold_from_export` sets it when a submission looks like a replay
  (its uuid matches an order stored more than 30 days ago, or its submit date is more than 90 days old); the
  reason goes only to Rollbar, never onto the order. The two held Quotes (F37 $10,029, F38 $506) fit neither
  rule: a batch created them 15 ms apart on 14 Aug (Inferred). The F34 one is a $0, typeless `-1` of an order
  its ERP took in 2018: very likely a correct hold of a replay (Inferred).
- **Not every client pushes**: 18 of 93 active orgs. `export_type` other than blank and Pull = push; code
  check done 2026-11-03 (supercat_server `e9ef59a`): every exporter except Pull has `push? true`; an unknown
  type gets no exporter. The held check runs only on those 18; the others get "Not checked".
- **Why call out a hold at all**: a hold is SuperCat's server guessing, not the client deciding. When the guess
  is right (a replay), there is nothing to say. When it is wrong, a real order sits in SuperCat, the rep thinks
  it went, and nobody is told. So **only flag a hold that looks like a real order** (non-zero total; a type the
  ERP takes; no earlier copy of the same order already sent to the ERP), and frame it as a question: "is this a
  real order that should go to your ERP?" A hold that looks like a correct replay (F34's) goes to the internal
  note, not to the client. Rewrite L4's cases accordingly (F34 earlier-copy becomes silent to the client, with
  an internal line).

## What is wrong with the v1 cards

1. **No names.** "Check with the rep": which rep, which customer, which order? The reads can give the rep's
   name, the customer (bill-to) and the order number; the card hides them.
2. **SuperCat does not own its own failures.** "Never made it into your account" reads like the client's side.
   For OT6 the server received the order and did not save it. Say so plainly ("we received these and didn't
   save them"), without a cause the data does not show.
3. **Every action is blurred into "How to fix it".** These cases split three ways, and the card must say which:
   - **Only you can decide**: is this order still wanted? should this Quote go to your ERP? which order type?
   - **You (or your rep) can do it now**: restore in Order Recovery; resend from the iPad; update the app.
   - **We will do it once you say yes**: release a held order; restore on your behalf. (Phase 1: support does
     it by hand after the yes. Later: the agent, per the end state above.)
4. **No question to answer.** A card that needs client input ends with one yes/no question per order.
5. **Internal facts mixed in.** "We don't know why it was held" and "check Rollbar first" are for SuperCat.

## The v2 design

Each result produces two outputs:

**A. The client card** (admin-facing; later the note in the email or HelpScout thread, and a row in the
"outstanding" list):

1. Status tag + headline in plain words, owning SuperCat's part.
2. **What we found**: per order (or per rep for app versions): order number, rep name, customer, date, total,
   order type. Never a partial list: if the read did not list them all, say how many and where to see them.
3. **What we need from you**: one yes/no question per order, only where a client decision is needed.
4. **What you can do now**: self-serve steps, with names ("Ask Jordan Lee to open order 1001 on the iPad...").
5. **What we'll do once you confirm**: the staff action, stated as a promise only for actions that exist
   (Order Recovery restore, release of a held order via engineering, export resend).
6. Everything else is fine (count). 7. What we checked: N of M.

**B. The internal note** (support-facing): the class, the technical trail (audit rows, hold rule or "not
explained by the submit-path rule", builds, Rollbar to check), the ticket it answers if one is open
(e.g. F29's result answers support's open ticket for that client), and what was not checked.

## Per check

| Check | v2 headline (example) | Client decision | Self-serve | We do on yes |
|---|---|---|---|---|
| OT6 new orders, restorable | "We received 4 orders from [rep] and didn't save them" | "Do you want these in your Orders list?" (default yes) and which order type | Orders → Order Recovery, tick, Restore as [type], Restore selected | Restore them for you |
| OT6 new order, not restorable (no items) | "...one came through with no items" | "Was this a real order?" | Rep resends from the iPad | none |
| OT6 changed revisions | "[n] changes [rep] made to existing orders didn't save" | "Are these changes still wanted?" (per order) | Rep reopens and resends from the iPad | none (Order Recovery cannot show revisions) |
| OT7 old app versions | "[n] reps are on an app version that can drop or double-send orders" | none | Named reps update from the App Store | none |
| OT1-L4 held, looks real | "A $10,029 Quote from [rep] for [customer] is saved but never went to your ERP" | "Should it go to your ERP?" | none (Resend does not send a held order) | Release it (engineering, today) |
| OT1-L4 held, looks like a replay | silent to the client; internal note only | | | |

## Reads and data to add (one org at a time, SELECT, LIMIT, window)

- Rep name per open order: `org_users` → `users` (name fields; check columns first).
- Customer per order: from the draft content (bill-to name or code) for OT6; from `orders` for L4.
- Order type the iPad sent (draft content) so "Restore as" can be pre-named.
- Fixture pseudonyms must not contain F-codes (the shared tenant ban trips on "F29-O1"): use neutral made-up
  names and numbers in fixtures ("Jordan Lee", "Order 1001"); live runs show real values (private records).

## Tests (before the rule changes; HC-DO-01 obligation 4)

- Kylor's own complaints as trip cases: a card with no rep name; no question where a decision is needed;
  blurred owner (no "we need from you" vs "you can do"); a hold flagged with no sign it is a real order; jargon.
- Kyla's answers (when they come back) as cases.
- Keep every v0.14 invariant: no cause, no "lost"/"duplicate", no internal vocabulary, "What we checked: N of M",
  NOT CHECKED never a pass, `card()` refuses an unfilled fact, never a partial list.
