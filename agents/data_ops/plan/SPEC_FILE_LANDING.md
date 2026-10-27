# Spec: file landing, propose and draft only

One page. Labels: Confirmed (read in supercat_server `origin/master` 69181e6, or in the facts Kylor gave for #15487), Inferred, Not accessible. No writes of any kind.

**What it does.** When a third party (an integrator) sends a data file for a customer, the agent profiles it against what is live in eCat, says in plain sentences what loading it would do, and drafts the exact reply to the sender. Kylor sends the reply. Design case: HelpScout #15487 (an onboarding customer whose integrator builds and sends every file by SFTP). One agent, two jobs: this is the file job; the monitor (A1, A2, RV1) is the other.

## The turn

1. **Receive.** The file at `<shortname>/data/<file_type>` in the FTP bucket, or a local copy. A new file overwrites the old one at the same key (`tools_controller.rb:432-455`), so the agent copies each file on arrival.
2. **Profile the file.** Rows, unique keys, brands and collections present, blank image filenames, zero or blank prices, duplicate rows.
3. **Read what is live.** SELECT-only counts for that org: products, brands, collections, price rows per level, image coverage, customers.
4. **Predict the effect**, per file type (table below).
5. **Say it** in fixed sentences with "profiled N of M". NOT CHECKED when the file type is unknown or the org's catalog is empty (a first import is not a replace).
6. **Draft the reply** to the sender: what was found, what to send instead, and what is already answered.

## What a load would do, by file type (from code)

| File type | Importer behaviour | Source |
|---|---|---|
| Inventory | Full replace: the org's rows are deleted, then the file loads. Items left out have no row (NULL quantities, not 0). | `active_record_importer.rb:195-198`; `with_inventories.rb` (Confirmed) |
| Taxonomy (brands, collections) | Cleans and rebuilds; keeps only the restrict-to-admin and user-type maps. A live collection not in the file is gone. | `taxonomy_importer.rb:21-23` (Confirmed) |
| Products | Delta importer with its own `before_import`; the legacy path soft-deletes untouched products only when the file has no errors. | `product_importer.rb:97-112`; QUESTIONS_for_Brent DO-09 (Confirmed) |
| Contract prices, sales quotas | Full replace (no `before_import` override, so the base delete-all runs). | `contract_price_importer.rb`, `sales_quota_importer.rb` (Confirmed by keyword search) |

## What #15487 would have produced

| Fact (as Kylor read it) | Sentence the agent would say |
|---|---|
| 4,161 rows, 1,387 unique items | "The products file has 4,161 rows but only 1,387 different items; each appears three times." |
| 2 of 5 brands | "It covers 2 of the 5 brands in your catalog. Items from the other 3 are not in it." |
| Blank images, all prices zero | "No row names an image file. Every price is 0." |
| 28 collections in the file, 170 live | "Loading this taxonomy file would replace your brands and collections with the 28 in the file. You have 170 now. Any not in the file would be removed." |
| Exception pricing asked again | Draft line: "Exception pricing was answered on [date]: the contract price file. Please send that file." |

## Draft reply (template)

> Hi [name]. We checked the file you sent on [date] against the live catalog. We have not loaded it, because: [1 to 3 findings, each one sentence with its number]. To move forward please send: [exact file, columns, and what to keep]. Already answered: [link or date]. The promised taxonomy fix has not arrived yet.

## Does a preview come before the load?

**No.** Files import automatically. FTP uploads sync to S3 every 10 seconds, are staged once the file count is stable across two snapshots, and `CronTask.run_data_import2` imports them about every 60 seconds with no hold (`docs/IMPORT_PIPELINE_INFRASTRUCTURE.md`, `cron_task.rb`; Confirmed). No importer has a dry run (keyword search). So today the agent can only report after the load, and a taxonomy file that replaces 170 collections would already have applied. Options: a holding folder for the integrator that is not watched, or a server-side hold. Both are changes outside this repo; the profile can run the moment a file lands, within the same minute.

## What is missing to run it on that customer's next file

1. A copy of the file on arrival (S3 read access, or versioning on the bucket). Access item.
2. A holding point before the load (an unwatched folder for the integrator, or a hold flag). Files import automatically today (above). Access item.
3. The file profiler as rules with fixtures. The ingestion harness already profiles files internally; its de-identified file fixtures are unchecked.
4. The five #15487 findings as golden pairs, each with a counterexample (a declared full-replace file; a first import into an empty org).
5. The live-count queries per org (SELECT only; the read-only route exists).
6. The draft template and the earlier answer in the HelpScout thread (Kylor pastes it; the agent has no HelpScout read).
7. A way to reach the integrator: they are not a SuperCat user, so the reply goes by email from Kylor.
