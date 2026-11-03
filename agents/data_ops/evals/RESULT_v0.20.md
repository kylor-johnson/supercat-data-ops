# Data ops golden set: result v0.20

**Date:** 2026-11-03. **Results:** `PASS (148/148)` (47 pass, 101 trip); rule output `PASS (36/36)`. v0.19 kept in
`history/`.

## What changed: pictures the import did not attach (BC-DO-05, PX1 v0.1)

Kylor, 2026-11-03: "we should only be flagging pictures or images if they fail during an import"; every card needs a
"so what"; "you need to be certain also how images get imported via the supercat-server codebase, as there are
sometimes weird default settings that require image names" (the Require Photos setting at an onboarding org).

**How pictures attach** (Verified, supercat_server `origin/master` `314cafcf0`):

| Fact | Source |
|---|---|
| A product shows its main picture when the first name in its picture list matches an uploaded file, ignoring letter case | `UpdatesProductImageAttributes.update_product` (sets `image_exists` from the first name) |
| A name with / ( or ) is refused at every products load, with a warning only | `Product::VALID_IMAGE_REGEX`, `ProductImporterLib::Transforms#filter_valid_image_file_names` |
| Every products-file name is read as .jpg; an uploaded .png or .tif keeps its own name, so it never matches | `Images.force_jpg_extension`, `ProductImage.create_or_update_product_image` |
| Require Photos on: a product with no main picture is not sent to the iPad; empty categories and collections drop too | `Products::QueryForApi`, `Products::GetForOrganization`, `Categories::GetCategories`, `TradeNames::GetTradeNames` |
| Picture links (https) in the products file are downloaded in the background and log a "Product Image Downloads" event | `Importer::Concerns::CdnImages`, `CdnImageSync` |
| An sRGB warning does not stop a picture from loading | the Oct 29 F20 image loads read: each warned picture checked is also listed as imported |

**The check.** A client card only when an import failed a picture on a product that sold in 365 days or is new
(uploaded under a name a little off, or a name the import refuses), or when Require Photos keeps products off the iPad.
Refused or near names on products nobody sold: support only. Pictures that were never uploaded: support note only.
The near match is strict on purpose (dash for underscore, extension, hidden character or space): a looser key paired
an item's "<number>.jpg" with "<num>-<ber>_7.jpg", another item's seventh photo.

## Reads (private, 2026-11-03, SELECT only, one org each)

7 reads: F20 summary; F20 near-name pairing in SQL (timed out at 30 s, so the pairing runs in the rule); F20 lists;
HelpScout #15551 and #15485 (BigQuery); F17 lists; F20 and F17 context (Require Photos, items ordered in 365 days,
new and category codes, image and products import logs of 45 days, cut at 30,000 characters per event).

| Org | Active | Main picture shows | Import failed a picture | Never uploaded (note only) | Require Photos |
|---|---|---|---|---|---|
| F20 | 3,353 | 1,798 | 19 uploaded a little off (17 dash for underscore, all on items with a / in the number; 1 .png; 1 hidden character); 12 sold in 365 days | 1,491 (1,459 ask for "_Front"; 1,417 of those have an older photo on the server under the item number, unused: Inferred to be the pictures from before the products file changed) | off |
| F17 | 6,749 | 1,792 | 1 uploaded as .tif, sold in 365 days; 21 names refused at every load (/ or ( ) in the item number), all unsold samples | 4,933 (4,848 in one category; 7 sold in 365 days) | off |

Support's own reply on F20's ticket said names are case-sensitive; the server ignores case. That is a trip now and a
line in the support note. F17's two ticket items (Oct 14) still have no picture: never uploaded, so note only.

## Cases

| Case | Fixture | Expect |
|---|---|---|
| `BC-DO-05-failure` | F20 real read | client card: 19 pictures, 18 we can re-upload under the asked name, the hidden character is the client's |
| `BC-DO-05-tif` | F17 real read | client card: 1 picture (.tif) |
| `BC-DO-05-counterexample` | F17 without its .tif (derived, one file removed) | support only: 21 refused names, none sold |
| `BC-DO-05-hidden` | built from Kylor's report (no read) | client card: 43 new products not on the iPad; offer to untick Require Photos |

Trips: never-uploaded flagged, "case-sensitive", hidden character offered as renamable, cause, no count, loose match,
a miss, refused names shown to the client, prefix match (found while building: item "X-BLUE" got the refused name of
"X-BLUE/NATURAL"), Require Photos worded as an empty picture, "missing products".

Fixtures: item numbers and picture names have every digit substituted the same way (`evals/extract/px1_fixtures.py`);
letters, punctuation and hidden characters are kept, counts are real.

**Not built** (no real case yet): a picture lost in a load (needs the previous run's counts, so it starts from the
second run) and picture links that failed to download.
