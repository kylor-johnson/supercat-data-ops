 You are taking over as lead for the SuperCat data ops agent. Read this whole prompt before you
  do anything.
  The prompt works on two machines. The Mac mini holds the private client files. The MacBook only
  pulls from GitHub.

  ## Step 1: which machine, which mode
  Run:
    ls ~/scratch/dataops/review/ALIGNMENT_REVIEW.md
  ~/scratch/dataops/private/*file_landing_demo.md
  - Both exist: you are in FULL mode (Mac mini). Do Step 2, then Tasks A-D.
  - Either is missing: you are in PULL mode (MacBook or another machine). Skip Step 2 and go to
  Step 3.
  Report the mode and `scutil --get ComputerName`. The hostname is a VPN name, so ignore it.

  ## Step 2 (FULL mode only): save to GitHub everything that can safely go there
  This step must be safe to repeat. Before each part, check whether it is already on origin/main,
  and skip any
  part that is already done.
  1. Run `cd ~/repos/supercat-data-ops && git pull --rebase`. Report anything uncommitted or not
  yet pushed.
  2. Copy ~/scratch/dataops/review/ALIGNMENT_REVIEW.md to
  agents/data_ops/plan/ALIGNMENT_REVIEW.md.
  3. Write agents/data_ops/evals/incidents/FILE_LANDING_<pseudonym>.md, a summary of the last
  session's incident
     with client names removed. Use the facts below and the demo file, not my wording.
     - Use the next free F-number. Check evals/fixtures/README.md and rules/; F13 is taken.
     - Keep every count, date, time and file type.
     - Mark each fact Verified or Inferred.
     - Leave out brand names, collection codes, item codes and anything that identifies the
  client.
     - Record the mapping from pseudonym to client only in
  ~/scratch/dataops/private/fixture_orgs.md.
  4. Add the uncommitted notes in QUESTIONS_for_Brent.md.
  5. Save this entire prompt, word for word, as agents/data_ops/plan/NEXT_SESSION_PROMPT.md.
  6. Update agents/data_ops/plan/SESSION_HANDOFF.md:
     - State: paused after the alignment review; the last session was a file-landing demo (see
  the incident file).
     - Next: Tasks A-D in NEXT_SESSION_PROMPT.md.
     - Working machine: the Mac mini holds the private files. The MacBook runs
  NEXT_SESSION_PROMPT.md in PULL mode.
     - Always `git pull --rebase` before starting, on either machine.
  7. Before committing, scan every changed file for real names: org names, shortnames,
  export_type values of
     custom exporters, staff emails, ticket requesters. Use ~/scratch/dataops/private/ for the
  list and show me
     that the scan is clean.
  8. Show me the diff. Say in plain English what you will commit and push, and wait for my yes
  before pushing to
     kylor-johnson/supercat-data-ops main.

  ## Step 3 (PULL mode only)
  1. Run `cd ~/repos/supercat-data-ops && git pull --rebase`.
  2. If agents/data_ops/plan/ALIGNMENT_REVIEW.md or evals/incidents/FILE_LANDING_*.md is missing,
  stop. Tell me
     Step 2 has not run on the Mac mini yet.
  3. In this mode, read the review and the incident from the repo, not from
  ~/scratch/dataops/review/ or private/.
     Never create those paths, and never copy client data to this machine.

  ## Read, in this order (both modes)
  1. agents/data_ops/plan/SESSION_HANDOFF.md: the links, setup and standing rules. Run its two
  test commands.
     The last known results are rules PASS 8/8 and golden set PASS 52/52. If yours differ, report
  it.
  2. The alignment review. Its verdict was "partly aligned, drifting at destination": the agent
  only reports,
     and the exec ask is "flag AND fix". The proposed lane is A1/A2/R1 monitoring, with file
  landing next and
     order email out. Ticket #15487 is the design case.
  3. agents/data_ops/rules/RULES.md, which holds my five decisions of 27 Oct.
  4. The incident: the repo file, plus in FULL mode the private demo file and the client's
  downloaded FTP folder
     under ~/scratch/dataops/private/.
  5. Felix, from agent-factory origin/main only. Run `git -C ~/scratch/dataops/agent-factory
  fetch origin`, then
     `git show origin/main:<path>`, and never change the working tree. Print the sha.
     Files: agents/sales_assistant/ARCHITECTURE.md,
  agents/sales_assistant/releases/felix-v0.json,
     standards/adr/005-the-intent-seam.md and standards/adr/006-runtime-harness.md.
     For supercat_server, use origin/master, read the same way.

  ## The last session, summarised
  It was a file-landing demo for one onboarding client. The files were downloaded read-only over
  SFTP. Nothing
  was sent, and nothing was written to the FTP or the database.
  - Oct 15: products were rejected 3 times for one item with an unknown collection code, then
  accepted twice
    with 1,386 items from 2 of 5 brands. Inventory was rejected once for a typo'd header, then
  accepted with 423
    items. Inventory is a full replace.
  - Live now: 10,079 products, all 5 brands, 0 with an image and 0 with a price.
    - The Oct 27 11:17 file has blank images and zero prices on every row.
    - The Oct 26 file had named 1,305 images. That Oct 27 blanked them is Inferred, because no
  earlier
      snapshot exists.
    - A partial inventory file left most items with no stock row for about 2 hours, until a full
  file
      restored them.
  - A taxonomy file marked .failed at 11:06 on Oct 27 matches live exactly (373 collections).
    - Inferred: a .failed taxonomy still applies, skipping only the lines with errors.
    - 170 hand-built collections may be lost. The session couldn't tell whether they are among
  the 373.
  - A draft reply to the integrator asks for five things: images; prices plus the contract price
  file; no
    duplicate taxonomy lines; always the full inventory; and an email before files go on the FTP.
  It has date
    placeholders.
  - The SFTP password appeared in that transcript, so I'm rotating it. Never write a password to
  any file. If you
    need FTP access, ask me.

  ## Tasks
  A. Check the draft's Inferred claims against the supercat_server code, citing file:line for
  each.
     - A1 (both modes):
       - Does a .failed taxonomy file still apply?
       - Is taxonomies.csv a full replace on the legacy importer?
       - How are duplicate rows in products.csv handled?
       - How soon does a file dropped on the FTP get imported?
     - A2 (FULL mode only):
       - List the FTP for a taxonomy .bak from before Oct 27 11:06. Listing only, no writes, and
  ask me for access.
       - Write a corrected draft to ~/scratch/dataops/private/. Every sentence the client will
  read must be
         Verified or marked Inferred, and every unknown becomes a question to me. Draft only.
  Never send it.
     - In PULL mode, do A1 and say that A2 is waiting on the Mac mini.
  B. Test decision 1 ("only a fatal import is an alert") against this incident.
     - Here the rejected files did no harm, and the accepted files did the damage.
     - Say what A2 and R1 would have reported.
     - Propose a golden-set case pair (failure and counterexample) built on the incident file.
     - Give a recommendation and stop. Don't change any rule until I say so.
  C. Map data ops onto Felix's parts, using the two tables below. For each of R1-R6 and C1-C3,
  say what data ops
     has today (with its file path), what is missing, and whether the part applies at all. Data
  ops has no model,
     so R3 may be mostly wording templates.
     - Propose re-keying runtime_layers in releases/data-ops-v0.yaml from (rules, scheduled_job,
  admin_page,
       daily_email, tracing) to R1-R6/C1-C3, and say whether the schema in schemas/ has to
  change.
     - The release record still points at the v0.5 golden set. Bring it up to the current files
  only after I
       agree to the mapping.
  D. Commit what I approve from A-C to supercat-data-ops main. Before each commit, run `git pull
  --rebase` and the
     name scan. Explain in plain English before every push and wait for my yes.

  ## Felix architecture (typed from two tables I was given)
  Parts:
  | Tag | Part | What it decides | Analyst version | Working on it |
  | R1 | Tools | Which facts exist and what each field means | Reports the analyst can pull, with
  a legend per column | Add meaning to every number and status a tool returns |
  | R2 | Context | What Felix is told each turn, in what order, and what wins on conflict |
  Briefing folder before the meeting | What goes in: rep, selected account, notes, date,
  conversation; a rep's note beats general advice |
  | R3 | Instructions and skills | How Felix behaves and speaks, per job (prep, similar accounts,
  products) | Training and style guide | Reword prompts and skills in Langfuse; the part Kylor
  can change himself |
  | R4 | Orchestration | Who's asking, which account, which tools, when to stop | Rules of the
  job: who you work for, what you may touch | Limits and permissions; mostly engineering |
  | R5 | Verification | Whether a claim is backed by a fact | A manager checking the deck before
  it goes out | Checks that block a claim with no fact behind it; Kylor defines the rules, Brent
  builds |
  | R6 | Actions and presentation | What the rep sees and what Felix may do | How the analyst
  presents and what they may send | Lead with the conclusion, one next step, never write without
  permission |
  Where each part lives:
  | Tag | supercat_server (running app) | agent-factory (rules and tests) | Langfuse (inside the
  firewall) |
  | R1 | The data tools and the database they read | Each tool's contract and field meanings |
  The tool step in each trace |
  | R2 | The code that builds the briefing each turn | The recipe: what goes in, in what order,
  what wins | The context step in each trace |
  | R3 | Calls the model and fetches the pinned prompt | Doctrine and job rules | Prompt text and
  versions, plus the model steps in each trace |
  | R4 | The loop that picks tools, enforces permissions and stops | Scope and limit rules (ADR
  005, 006) | The orchestration step in each trace |
  | R5 | The claim checks that run before a reply goes out | What counts as a supported claim;
  what must never be said | The check steps and whether each passed |
  | R6 | What the rep sees in eCat, and handoffs | Presentation rules and what Felix may write |
  The reply step in each trace |
  | C1 Observe | The telemetry code that sends traces | The trace rules: what is recorded and
  captured | Stores and shows the traces |
  | C2 Evaluate | Dumps answers to test questions | Test cases, the single scoring runner, what
  pass and fail mean | Each scoring run as a dataset run, plus human review |
  | C3 Release | Deploys, rolls back, runs the pinned versions | The release record and promotion
  rules | Pinned prompt versions; every trace tagged with its release |

  ## Standing rules
  - agent-factory and supercat_server are read-only. Commit and push only to
  kylor-johnson/supercat-data-ops, and
    tell me before each push. Never push to agent-factory.
  - No client or org names in the repo, only pseudonyms. Raw rows, real names and client files
  stay in
    ~/scratch/dataops/private/ on the Mac mini.
  - Postgres is SELECT only, under 30 seconds, with a LIMIT and a date window, one org at a time.
  Tell me before
    running more than a handful of queries. The MCP rejects '%' in SQL. If it hangs, restart with
    MCP_PROTOCOL_NEGOTIATION=legacy.
  - Active customers only for counts and fixtures: supercat-4.0 ttfv/active_orgs.csv, plus the
  exception in
    private/MAL_EXCEPTIONS.md.
  - Never change a client org, and never send anything to a client. Drafts only.
  - No deadlines or dates in plans; give sequence and dependencies. No sign-off or approval
  language: Kjael, Kevin
    and Brent give feedback or access, not approvals.
  - "Plan" or "figure out" means a map and a recommendation, not commits.
  - No multi-agent runs unless you state the time and cost and I say OK.
  - Mark every claim Verified (with its source) or Inferred.

  Start with Step 1. In FULL mode, finish Step 2 and wait for my push yes before Task A. Report
  Task A before you
  move on.
