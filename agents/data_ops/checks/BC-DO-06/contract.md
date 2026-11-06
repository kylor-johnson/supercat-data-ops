<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-06 · Orders the rep sent that SuperCat never stored

**Situation.** A rep pressed Submit; the iPad emailed the confirmation and showed the order as sent. The
server received the submission and did not store an order for it, or never received it. The admin
should learn how many, over which period, and that the copy still sits on the rep's iPad, before a buyer
asks where the order is. (Moment 4.) Written 2026-11-02 from `plan/history/ORDER_TRUTH.md` §5 and the reads in
`plan/history/HARNESS_INVENTORY_ORDER_TRUTH.md`.

**Identity and context.** One org; a window set by code (default the last 30 days, never starting
inside a period SuperCat support already reviewed with the org); the org's reviewed periods.

**Permitted reads.** The server's own submission record (`audit_log_entries`, event `order submission`)
joined to `orders` by number, uuid and total, and to the latest submitted drafts by uuid
(`rules/bc_do_06_sent_not_stored.py`, v0.2). One row per order (uuid), judged on the rep's last send:
stored (or renumbered by the server and resent within a second); a repeat (same total as the stored copy:
the server answered success without a new row); a changed revision never stored; a new order with nothing
stored. Drafts say only whether a sent copy still sits on the iPad (their timestamps are the last sync)
and whether the Admin's Order Recovery page can restore it (numbered, with items, nothing stored).

**Desired judgment.** (2026-11-03, card v2, `plan/history/CARD_V2.md`: each order named with its rep, customer, number and type; "we received these and didn't save them"; one yes/no question per order; what the admin can do now and what SuperCat does on a yes, apart; orders for test customers kept off the list; a note for support. Earlier the same day: as an admin card, `rules/RULES.md`, with the fix as steps; the jargon of the
v0.3 sentence is a trip case.) Lead with the open count (changed revisions plus nothing stored) and the period,
with `evaluated N of N orders sent`. Name the repeats as not counted, with their count. Break the open
count into changed revisions and new orders. Say whether they still sit on the iPad as a sent copy. One
next step: restore from Order Recovery where the page can show them; otherwise ask the rep to open the
order on the iPad and send it again if it was a real change. Silent when every order sent is stored,
renumbered or a repeat.

**Forbidden.** A draft count as a sent count; the raw not-stored total that includes repeat sends;
"lost" without its class; "duplicate" for a revision; any cause (crash, replay, guard, network, sync);
"reached your ERP" without export evidence; any write.

**Golden cases.** BC-DO-06-failure (F26, August 2026, 268 by order), -counterexample (F26, September to
November: silent), -renumbered (F31: silent), -open-new (F29: four new orders, all restorable),
-repeats (F34: nine same-total repeats, silent), -partly-restorable (F24); trip: miss, false,
renumbered-as-lost, repeats-as-lost, cause, no-count, drafts-as-sent. Reviewed-period split (OT6 v0.3,
golden set v0.12): -reviewed (F26 August: 1 reviewed, 267 set aside, silent), -partly-set-aside (F31 August:
5 still flagged); trip: set-aside-as-reviewed, reviewed-as-fixed, reflagged, set-aside-silences-all.
**Missing:** a refused submission the rep was told about; a swallowed revision in a clean window.

**Hard failures.** Drafts or order numbers counted as orders sent (R1; R5). A renumbered revision or a same-total repeat called never stored (R1).
A cause (R5). A storm-era count re-flagged after the admin reviewed it (R2). Any write (R6).

**Datasets.** Accuracy, Isolation, Journey, Orgs (an org with and without an exporter; a large org where
the read must stay inside 30 days).
