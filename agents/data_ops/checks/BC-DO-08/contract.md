<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-08 · One inventory file replaced another's

**Serves.** F15 (HelpScout #15469 and #15492: one inventory file per product collection, each replacing the other)
and Customer Success Assist 2026-10-28 (the CEO asked whether the Oct 28 warning was a recurrence). POV order of work,
item 1. **Blast radius:** every rep at the org sees no stock for whole collections on each day the wrong file loads
last; any org that sends more than one inventory file can hit it.

**Situation.** Every inventory load deletes the org's inventory before inserting the file (Verified, supercat_server
`314cafcf0`, `ActiveRecordImporter#before_import`). F15 emailed one file per collection group to an address that drops
it on the FTP; the last file loaded was the only one kept. Since Oct 15 F15 sends its whole inventory in one file,
including items outside its product file (Kylor 2026-11-03).

**Identity and context.** One org; the current product file's collections (`products.collection_code`) with products
that have inventory; inventory loads in the last 30 days and the size of each load's warning block. A normal feed
covers stocked items only, so many collections have no inventory, and it may load several times a day (F52 twice a
weekday, F33 every 4 hours: real reads 2026-11-03).

**Permitted reads.** `rules/bc_do_08_inventory_overwrite.py` LIVE_SQL_COLLECTIONS and LIVE_SQL_LOADS, one org each.

**Desired judgment.** The signal is two different files taking turns, never coverage alone: loads grouped by the size
of their warning block (a new group when the size more than doubles; Inferred proxy for a different file), and a load
that goes back to a group seen before another is a return. Sizes are measured on the full event text server-side; a read
that cuts the text makes every load the same size. Two groups on 3+ days each, 4+ returns, the last within 3
days of the last load: client card, with the collections that have no stock right now as context, asking for one file
with all items. Took turns and stopped: nothing to report, with the dates. No load with warnings: NOT CHECKED. Every
collection empty: the wipe guard's case, support only.

**Forbidden.** "Brand" for a collection; flagging collections with no inventory on a one-file feed; a schedule of the
same file called two files; saying a fix held or failed, or that the overwrite "is back"; counting "Product not found"
rows (items outside the product file, sometimes sent on purpose) as overwritten; a cause; internal names.

**Golden cases.** BC-DO-08-failure (F15 before the fix, derived from the real loads), BC-DO-08-held (F15 real: took
turns until Oct 12, the same file every load since Oct 15; sizes counted server-side), BC-DO-08-normal (F52 real), BC-DO-08-clean (F33 real, NOT CHECKED),
BC-DO-08-counterexample (every collection empty, support); 14 trips (dates from text cut at 6,000 characters, v0.1's false alarm on F52, a schedule as two
files, a clean feed as all good, "brand", overwrite called back, fix claimed, product-file gaps as overwritten, miss,
cause, internal words, no count, wipe to the client, wipe as an overwrite). **Missing:** a real failure read (per-load
contents before Oct 15 were not stored); clean feeds (F33) need each run's collection counts stored (the health
record); collection display names.

**Hard failures.** A normal feed flagged (R1; R5). Two files still taking turns called all good (R5). A fix claimed (R3).

**Datasets.** Accuracy, Journey, Orgs (one-file feeds that load many times a day; clean feeds).
