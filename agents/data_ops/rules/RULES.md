# Detection rules: what each one means

Draft written by the lead from the code and fixtures. Kylor edits every meaning line; the Rails owner
reads each rule against the server seams. Each rule is a module in this folder with a version, a live
read (`LIVE_SQL`, one org per run) and `evaluate()`, which turns the read into one fixed sentence.

Run: `python3 -I agents/data_ops/rules/run_rules.py` from the repo root. It scores the rule output
with the factory runner on the frozen fixtures. Result on 2026-10-27: PASS 6/6, exit 0.

| Rule | Case | Question the admin asks | Fires when | Silent when | NOT CHECKED when | Evaluated N of M |
| --- | --- | --- | --- | --- | --- | --- |
| A1 v0.1 | DO-01 | Did my submitted orders reach my ERP? | An active submitted order in a push org had a failed send, is still unexported, and was submitted 24 hours to 180 days ago | Every order with a failed send was exported later | Export type is blank or Pull (no push); no failed send in the window | Orders with at least one failed send in the window |
| A2 v0.1 | DO-06 | Did the data files I sent load? | A file type was rejected whole and no clean file of that type arrived within 24 hours | Every whole-file rejection was followed by a clean file within 24 hours; nothing rejected | No import in the window | Imports of that file type, out of all imports in the window |
| A3 v0.1 | DO-10 | Is anyone receiving my order emails? | Order email is on (device setting, or the web flag) and no recipient is set at the account, backup or any user group, with orders submitted in 180 days | A recipient is set; order email is off; no orders in 180 days | Never: every input is a stored setting | Recipient settings: account, backup, one per user group |

## Sources

- A1: push = an export type other than `''` and `Pull` (`supercat_server` `app/services/order_exporting.rb:2-12`,
  `:116-118`). Inferred that every custom exporter pushes; confirm `exporter.push?` with the Rails owner.
- A2: `import_events.data` is serialized; decoding as in `evals/extract/do06_extract.rb`. Severities from
  `app/models/importer.rb`.
- A3: recipients per `app/models/order_builder.rb:186-191`; web flag fallback per
  `app/models/mobile_site.rb:171-179`.

## Open, per rule

- A1: D16 answered (`../evals/QUESTIONS_for_Brent.md`). "Must be Confirmed" refusals are Wish List and
  Quote orders sent to an ERP that takes only Confirmed, because `skip_nonconfirmed_orders` is off.
  Resending cannot fix them. **v0.2 must** exclude refused order types and hold-for-confirmation and
  keep quotes where the org's ERP accepts them. The DO-01 failure fixture is all refused-type orders,
  so under v0.2 it becomes a silent counterexample; a new failure fixture of stuck Confirmed orders is
  needed (36 exist at 8 active orgs).
- A2: D6, who sends the files. Until it is answered, A2 runs in the internal lane only.
- A3: an org with no account recipient but a recipient on some user groups is silent today. Reps in the
  other groups send email to nobody. Not yet a case; needs a fixture before the rule changes.

## Not yet a rule

DO-04, DO-11 and DO-13 have fixtures but no rule. DO-03, DO-05, DO-07, DO-08 and DO-09 are NOT CHECKED
(`../evals/QUESTIONS_for_Brent.md`). The rules have run on fixtures only; no live org has been read
through `LIVE_SQL` yet.
