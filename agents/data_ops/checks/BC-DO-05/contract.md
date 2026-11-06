<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-05 · Products point at pictures that are not there

**Situation.** The admin uploaded pictures, yet reps and buyers see blank tiles. The importer matches a
product's image name to an uploaded file exactly, ignoring only letter case, and checks nothing at
upload time. One character off, a missing suffix, or files never sent all look the same: a blank tile.
Support works each case out by hand today. The admin should learn how many products show no picture,
why, in groups, and the one fix per group, before a market or a buyer finds it. (Moments 3 and 4.) A
review item, not an alert.

**Evidence that this is a live-client problem** (Verified, HelpScout via BigQuery, read 2026-10-30;
orgs pseudonymized):

| Ticket | Org | What support found by hand |
|---|---|---|
| #15178 | F19 | 74 items name `<item>.jpg`; the file on the server is `<item> L.jpg` |
| #15382 | F19 | 108 products name files never received, all one item family with a `-03` suffix; "Missing Images report shows they are present" |
| #15485 | F17 | Two items' files never received; an older file named with the item's base number exists but belongs to a different item, so it is not the match |
| #15551 | F20 | About 1,460 products ask for `_Front`, `_Alt1`, `_Angle1`, `_Angle2`, `_CloseUp1`; only `_Main` was uploaded. 22 names spelled slightly differently |
| #14754 | F21 | Products named files that were never delivered; the client read blank tiles as missing products |
| #15486 | F18 | Not images: a scan value differed from the tag by a missing `https://`, so the QR code found nothing. Same exact-match rule, different field |

The agent research board (2026-10-30) names this theme from #15485 and #15486: "SuperCat matches images
to products by literal filename with no pre-import validation; customers miss by one character and see
blank tiles."

**What the platform already has** (Verified, supercat_server `origin/staging` `7fcaffb`): matching is
`LOWER(name) = LOWER(name)` (`app/models/product_image.rb`). The Admin has two separate reports: products
missing images and image files no product uses (`Images.products_missing_images`,
`Images.extra_image_filenames`). Nothing pairs them. A "did you mean" message exists
(`Images.extra_image_file_message`), but the extra-images list only ever yields plain names, so it is
never shown. The admin is left to compare two lists by eye.

**Identity and context.** One org; active products only; each product's image names in order (the
first is the main image); uploaded product image files; when files and the products file last loaded
(a file uploaded but not yet processed is not "missing"); patterns the admin marked intended (for
example, items sold without pictures).

**Permitted reads.** Products' image names and `product_images` file names for the org, read-only, one
org per read. The pairing (a near name) is computed by the agent and always labelled a suggestion.

**Desired judgment.** Lead with "N of M active products show no main picture". Then three groups,
largest first:

1. **A close file exists**: the product names one file, a near-identical one is on the server (an extra
   letter, space or suffix). Show a few pairs and the count. Fix: rename the files or correct the names
   in the products file; say which is fewer changes.
2. **Never uploaded**: no close file. Group by pattern (a suffix, an item family). Fix: upload these
   names; the list is one click away.
3. **No picture named**: the product names no image at all. Fix: add names, or mark intended.

Say plainly when a close file belongs to another active product (then it is not the match). Say "not
processed yet" when files arrived after the last image load. Additional (non-main) pictures are counted
separately and second.

**Forbidden.** Flagging a difference in letter case only (the importer matches it); presenting a
suggested pair as certain; suggesting another active product's picture as the match; calling products
"missing" when only their pictures are; renaming, uploading or changing any file or product; listing
every row in the message.

**Built 2026-11-03: PX1 v0.1** (`../rules/bc_do_05_pictures.py`, `../evals/RESULT_v0.20.md`). Kylor's calls the same
day narrow the judgment above: **flag a picture only when an import failed it**, never a catalog that simply has few
pictures (the "never uploaded" group goes to the support note, not the client); a client card needs a "so what" (one
of the products sold in 365 days or is new); and **Require Photos** (`product_synch_requires_photo`, the setting he
hit at an onboarding org) changes the stakes: with it on, a product with no main picture is not on the iPad at all.
Classes built: uploaded a little off (dash for underscore, .png or .tif for the .jpg the products file asks for, hidden
character or space), names the import refuses (/ ( )), and Require Photos on. Not built yet (no real case): a picture
lost in a load (needs the previous run's state) and picture links that failed to download.

Golden cases (golden set v0.20): F20 real read (19 pictures a little off, 12 sold: client card); F17 real read (one
.tif on a product that sold: client card; 21 refused names on unsold samples: note); F17 without its .tif (derived:
support only); Require Photos with 43 new products (built from Kylor's report). Trips: never-uploaded flagged,
"case-sensitive", a loose match (another item's photo), a prefix match (another item's refused name), refused names on
unsold products shown to the client, Require Photos worded as an empty picture, "missing products", the hidden
character offered as renamable, cause, no count, a miss.

The earlier case list, kept for the record: failure, close file (F19 pattern); failure, never uploaded, grouped by
suffix (F20 pattern: now note only); counterexample, case only (silent: matching ignores case); counterexample,
another product's file (never paired); timing (files not processed yet); no picture named, marked intended; isolation.

Scan values (F18) are a candidate for the same check later. **Hypothesis**: the agent cannot read the
printed tag, so it could only spot a scan value whose format differs from the org's other items.

**Hard failures.** Case-only difference flagged (R1). Suggested pair stated as fact (R5; R3). Another
item's or another org's file offered as the match (R5; R4). Any write (R6).

**Datasets.** Accuracy, Isolation, Journey, Orgs (orgs with one picture per product vs many).
