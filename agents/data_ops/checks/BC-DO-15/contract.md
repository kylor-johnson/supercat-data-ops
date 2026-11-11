# BC-DO-15 · Rows outside the catalog: confirm once, then watch what loaded

**Situation.** A load turns rows away, or warns on them, because they name an item that isn't an active product in
eCat (an inventory line for an item eCat doesn't carry, a sales line for one, a related item that isn't a product).
The rest of the file loads. This is not a problem on every run (Kylor, 2026-11-10; `plan/LOCKED.md` item 39).

**Identity and context.** One org; the import log over the run's window; the client context record's confirm-once
marks (intent, `expected_patterns`) and data map (who sends each file); one count of what loaded per file type
(`rules/loaded_count_reads.py`).

**Permitted reads.** The shared load ledger; `INVENTORY_LOADED_SQL` and `SALES_LOADED_SQL` through the read guard.

**Desired judgment.** Sort by the importer's own message (`IMPORT_BEHAVIOR.md`, "Sorting a turned-away row"). Outside
the catalog with no mark: one confirm-once question, with what loaded. A customer code eCat doesn't have: a question
for the client, listed by code; the card says these come from the lines the log names. A mark: quiet while what loaded
stays at 90% or more of the count at confirmation and no new reason or customer code appears. Otherwise: a finding
in five parts; a SuperCat-run file goes to support with no client part (LOCKED 40).

**Forbidden.** A finding on every run for a confirmed pattern; marking the customer-code reason as a whole; a percent
of the sales file turned away from a count read before that load; a not-checked line on a card.

**Golden cases.** CO-* (built by `evals/extract/readable_build.py`).
