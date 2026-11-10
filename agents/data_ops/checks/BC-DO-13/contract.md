# BC-DO-13 · Every load, every file type (EL1)

**Situation.** Every file a client's data pipe delivers, whoever moves it (the client's FTP drop, an Admin upload, an
integrator, SuperCat's own pull job), lands in the org's drop under a fixed name and is logged as one block of one
import event (FUNDAMENTALS.md section 1; plan/LOCKED.md items 36 to 38). Before step 4 only customers, products (in
part), inventory, pictures and the order push had a line a reader could use. (Skill 1; main track step 4.)

**Identity and context.** One org; the shared load ledger with its text; the client data map in the context record
(context/L*.json, `data_in`), which alone can say who moved a file and how often.

**Permitted reads.** The load ledger (rules/load_ledger.py). No new read.

**Desired judgment.** One run-record line per load: when, the file type, landed / landed with warnings / landed with
refused lines / refused whole (with the server's own message), what that load did to the set (rules/every_load.py
FILE_TYPES, server code at 9a42cee9c: replaced the whole set; updated products and marked the left-out ones deleted,
or not on the original importer when the load had refused lines; added pictures; updated only), the counts, who moved
it from the data map or NOT CHECKED, and the type's own check or "no check of its own yet: NOT CHECKED beyond the log".
Three findings, support only: the null or empty file (LOCKED 35); options without option groups in the same run
(option_importer.rb:48-51); sales data rows dropped with no line after the first 50
(sales_data_importer.rb:10, 193-225).

**Forbidden.** Calling a refused file landed; naming who moved a file without a data-map line; a cause the log or code
doesn't state (a header-only file is NOT CHECKED, never "the file held no rows"); a client card.

**Golden cases.** LOAD-* (evals/extract/every_load_build.py): one pair per file type with a refusal rule, the
header-only pair, sales data, options, the null and empty files (frozen from L5), every load clean (frozen from L4).
