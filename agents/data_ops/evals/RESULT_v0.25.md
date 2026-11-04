# Data ops golden set: result v0.25

**Date:** 2026-11-04. **Results:** `PASS (190/190)` (60 pass, 130 trip); rule output `PASS (49/49)`. v0.24 kept in
`history/`.

## What changed: CR1 v0.2 cards, after Kylor's read of v0.1

**Kylor's read:** v0.1 made "zero sense ... especially if i was a client", read as tone-deaf and AI-generated, and its
steps ("Correct the value named above ... in the system your customers file comes from") left a client with "no clue
what to do". He pointed to the approved order and picture cards.

**What the approved cards do, now applied:** the headline names the real thing (the customer, or "None of the 363
customers ... are on your reps' iPads"); one line says what it means for reps; one question that is a real action;
steps naming the system (Business Central), the column (BillToCountry, BillToShortName, DefaultPriceCode,
buyer last name) and the Admin Console path (Tools → Upload Data → Customers; Products → Price Levels); what we do on
"Do it for me", or why we can't (a Business Central update would replace any change we made); "Everything else is
fine"; dates in words. Support-only cards use the same plain words ("left out", "turned away whole").

**Three reads (2026-11-04, SELECT, one org each):** F51's left-out customer (K0001) by name (its buyer last name is 18
characters now, loaded Nov 4: corrected at the source); F54's price levels (all 389 customers on 'net', which exists
now: the Apr 27 fix was adding the level, not changing the file, so the card offers both); the names of F53's six
short-name customers still in the list. Names are pseudonymized in fixtures (Customer A..G; key private).

**New trips:** BC-DO-11-timestamps (a UTC timestamp where the client reads a date) and BC-DO-11-vague-steps (v0.1's steps).
