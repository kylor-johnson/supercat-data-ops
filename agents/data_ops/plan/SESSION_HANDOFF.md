# Session handoff: data ops lead, moving to the Mac mini

Read this first in a new session on any machine. It holds the state, the links, the setup steps, and
the traps the lead has already hit. The lead's notes on the first machine (Claude Code memory) do
not travel; what matters from them is copied here.

## State

- **Main session: the Mac mini** (from 2026-10-29; the MacBook session is closed). It holds
  `~/scratch/dataops/private/`. Any other machine runs `plan/NEXT_SESSION_PROMPT.md` in PULL mode and never
  holds client data. **Always `git pull --rebase` before starting.**
- **Done 2026-10-29:** Step 2 and Tasks A1, B and C of `plan/NEXT_SESSION_PROMPT.md`.
  - A1, importer facts from code: `evals/incidents/FILE_LANDING_F14.md` (Code check, supercat_server `66c0651`).
    A `.failed` file still loads its non-fatal lines; taxonomy, inventory and products all replace.
  - B, decision 1 tested: `evals/incidents/F14_DECISION1_TEST.md`. DO-14 pair proposed on active orgs F15/F16,
    built on supercat-4.0's A1/B6/B7 checks. No rule changed.
  - C, data ops on Felix's R1-R6/C1-C3: `plan/FELIX_PARTS_MAP.md`. Release record and schema unchanged.
- **Kylor's calls, 2026-10-29:**
  - Task C yes: `releases/data-ops-v0.yaml` is re-keyed to R1-R6 and C1-C3, schema updated, pinned to golden
    set v0.7, supercat_server `66c0651`, agent-factory `2c175d8`.
  - Task B: DO-14 ("a file that shrinks the catalog") is an admin review flag with context (discontinued
    line or missed line?), never an alert or a fix. Written up in `evals/incidents/F14_DECISION1_TEST.md`.
    Not yet built; supercat-4.0 not yet pinned.
  - The integrator email is the client's business, not this agent's work. Build the agent; do not run the
    onboarding. Draft-the-ask stays a template job.
- **Later 2026-10-29:**
  - Ticket #15487 read from the HelpScout mirror in BigQuery (`helpscout.conversations`, threads in
    `_embedded.threads`; look up by `number`). Summary without names in `evals/incidents/FILE_LANDING_F14.md`.
    The integrator email work was already done in the ticket; the private draft is marked superseded.
  - DO-14 pair in the golden set: v0.8, PASS 57/57 (`evals/RESULT_v0.8.md`, `evals/extract/do14_build.py`).
    No rule yet.
  - Release record pins golden set v0.8 and, under a new `upstreams` field, supercat-4.0 `ca5e93e` (A1, B6,
    B7, pre-upload runner).
- **B7 taxonomy fix (supercat-4.0):** landed. On supercat-4.0 main as
  `db8affc` (pushed 2026-10-29 on Kylor's go-ahead); the release record's `upstreams` pin moved to it. The fix compares
  taxonomy columns on code OR name (standard orgs send codes, X6-method orgs send names);
  measured on F14's file, brand agreed 0 of 20 before and 20 of 20 after.
- **Front door:** root `README.md` and `AGENTS.md` (plus `CLAUDE.md`) say where to start; `plan/README.md`
  marks current vs historical files; `PORTING.md` lists what blocks a clean move to agent-factory.
- **Where this stands against Felix** (`plan/FELIX_FOUNDATION_CHECK.md`, read 2026-10-29): Explore done,
  Repeat in part; before Felix's M0; Felix Review Plan phase 2 (experience north star) not done.
- **Step 1 revised 2026-10-30** (Kylor's review): phase 1 is current clients, the customer admin reads;
  phase 2 is onboarding, same agent. "Did my files load" split into BC-DO-02 (rejected whole) and BC-DO-03
  (loaded with issues); DO-14 is now BC-DO-04. Go-live readiness dropped: go-live documents and the
  commercialization program's first-wave check are stale for this agent. New BC-DO-05, products point at
  pictures that are not there, from the agent research board's image-to-SKU theme and six HelpScout
  tickets (F17-F21; key in private `fixture_orgs.md`). Code check: matching is exact except letter case;
  the Admin's missing-images and extra-images reports are never paired; its "did you mean" message is
  never produced (supercat_server staging `7fcaffb`, `app/models/images.rb`). Step 1 ends when Kylor has
  reviewed this version.
- **Order truth 2026-10-30** (`plan/ORDER_TRUTH.md`, the current plan): "lost order" is six classes (L1-L6),
  "duplicate" five (D1-D5). SERV-2435's 942 are drafts that never became orders (L2), not BC-DO-01. The replay
  guard and export hold in production code still create silent cases (L3, L4); A1 misses L4. Proposed BC-DO-06
  (sent, never stored), BC-DO-07 (reps on a build that can lose orders), BC-DO-08 (parked DO-11). Order truth
  moves ahead of pictures, Kylor's call. Fleet counts need Kylor's OK. F26 queried read-only (3 queries).
- **Build-to-defect map drafted 2026-10-30** (`plan/BUILD_DEFECT_MAP.md`; step 1 of the fresh-agent prompt).
  From sarreid_ios release branches (blobless clone, read-only, at `~/scratch/dataops/sarreid_ios`), Jira and
  HelpScout. Main findings: 20260909 is the only build with every fix; 20260808 lacks the July failure
  notice; the stuck-order re-queue is on no build after 20260728; 20260828 is Conflicting for the crash
  fix (branch has it, field reports say it crashes). Questions 1a-1g in `evals/QUESTIONS_for_Brent.md` for
  Kylor to send. **Not done:** builds seen in `login_events` at the ticket orgs (needs Kylor's OK on the
  query count), and engineering feedback. Fleet count (step 2) not run.
- **Research board read 2026-10-30** (`plan/RESEARCH_BOARD_REVIEW.md`): the board's Data Health Monitor is
  this agent. Superseded in part by `ORDER_TRUTH.md`. Pages saved in `~/scratch/dataops/review/research/`.
- **2026-11-02:** three pieces of the "Felix skills" doc (30 Oct) added to Take and to the fresh-agent prompt: harness inventory per contract, named-fact templates, three-column test lines.
- **Kylor's calls, 2026-10-30, end of session** (all recorded in `ORDER_TRUTH.md` §6):
  - Order truth before pictures.
  - One read-only count of L2 to L4 across active orgs is approved, once; say the query count first.
  - No model in phase 1: fixed rules and sentence templates.
  - Read-only in phase 1. The A1 resend fixer is parked until a decision on writes.
  - Run records stay in the private folder until there is a capture policy.
  - Engineering questions are in `evals/QUESTIONS_for_Brent.md` ("Order truth") for Kylor to send. Kylor
    alone holds every part in phase 1 until he says otherwise.
  - **Felix is the foundation, not the template.** Take its plumbing where it fits a read-only data
    agent with no model; skip what is about a sales assistant and don't cite it. The list is in
    `plan/FELIX_PARTS_MAP.md`, "Take and skip".
- **Next, in order** (`plan/ORDER_TRUTH.md` §6): (1) the build-to-defect map, then send the engineering
  questions; (2) the one fleet count of L2 to L4; (3) order truth as the first real use: golden pairs for
  BC-DO-06 and BC-DO-07 first, then read-only checks org by org on the ticket orgs, ending when they
  reproduce support's summer findings at F26 and F31 and one admin has acted on a BC-DO-07 result;
  then BC-DO-01's L4; (4) pictures (BC-DO-05); (5) owners and gates, Gate 3, first observable run. Then
  onboarding (phase 2). Not now: wiring DO-14, the Admin page, the resend fixer. Vendoring A1/B6/B7 waits
  for step 5.
- **FTP:** listed read-only on 2026-10-29 (`evals/incidents/FILE_LANDING_F14.md`). Kylor shares access in
  chat when needed; pass it through an environment variable, never into a file.
- **Private folder state:** `fixture_orgs.md` holds F14-F21 and the X1-X6 exporter key. The F1-F13 key and
  `MAL_EXCEPTIONS.md` are not on the Mac mini; rebuild from Postgres or GitHub if needed. The MacBook zip
  was skipped.
- **Reading supercat-4.0:** `~/repos/supercat-4.0` or `git show origin/main:<path>` only. Never
  `~/supercat-4.0` or any iCloud copy (stale).
- The alignment review is done. Direction (Kylor, 2026-10-27): a fixer under approval; the person
  whose data it is approves a fix, then the agent acts and verifies. Monitor core is A1, A2 and RV1;
  order email is an internal go-live check; file landing is next, with HelpScout #15487 as the design
  case. One agent, two jobs. No new rules: DO-11, DO-04 and DO-13 are parked.
  Specs: `plan/SPEC_FILE_LANDING.md`, `plan/SPEC_A1_RESEND.md`.
- **Rules:** A1 v0.2, A2 v0.2, A3 v0.1 and RV1 v0.1 (renamed from R1, which clashed with ADR 006). Meaning lines and Kylor's five decisions are in
  `rules/RULES.md`.
- **Tests:** golden set v0.8 passes 57/57, and the rule output passes 8/8 (`evals/RESULT_v0.8.md`).
- **Live run:** two active orgs, L1 and L2 (`evals/LIVE_RUN_2026-10-27.md`).
- **GitHub:** `main` and `l1-rules` are at the same commit. Work on `main`. The release record
  `releases/data-ops-v0.yaml` still pins v0.5 on purpose.

## Links (Claude Docs, on Kylor's claude.ai account; read with the Claude Docs `read` tool)

| Doc | Link |
| --- | --- |
| Brief (single current-state doc) | https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR |
| Execution Plan v2 | https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV |
| Theme ranking | https://claude.ai/artifact/AN9YZhCUW1ipnpx4pRRJBa |
| Drift review | https://claude.ai/artifact/UMA8ZMtV5j3wfP3Ab3C81B |
| L1 review (latest state and decisions) | https://claude.ai/artifact/6Wzw7maeFmyS6BkHcoxoQP |
| CEO memo (order landing) | https://claude.ai/artifact/XFTtWcGtdRDRW1BhK73AC7 |

These open on any machine signed in to the same claude.ai account, provided the Claude Docs
connector is enabled in Claude Code there.

## Setup on a new machine

```
mkdir -p ~/repos ~/scratch/dataops
git clone https://github.com/kylor-johnson/supercat-data-ops ~/repos/supercat-data-ops
git clone https://github.com/SuperCatSolutionsLLC/agent-factory ~/scratch/dataops/agent-factory    # read-only
git clone https://github.com/SuperCatSolutionsLLC/supercat_server ~/scratch/dataops/supercat_server  # read-only
cd ~/repos/supercat-data-ops
python3 -I agents/data_ops/rules/run_rules.py     # expect PASS (8/8), exit 0
python3 -I ~/scratch/dataops/agent-factory/standards/evals/run_golden_set.py agents/data_ops/evals/golden_set.json   # expect PASS (52/52)
```

- **Private folder.** `~/scratch/dataops/private/` holds the real org key, the raw rows and the
  active-customer list. It is never on GitHub. Copy it across by hand (AirDrop or a USB stick) to the
  same path. The tests and both runners above work without it. The extractors and `run_live.py` need it.
- **Database.** The Postgres MCP (`supercat-postgres-vpn`) needs the VPN and the same MCP config as the
  first machine. If it hangs, start Claude Code with `MCP_PROTOCOL_NEGOTIATION=legacy`. Don't retry blind.
- **Tools.** Python 3 (standard library only) and Ruby 3 (for the `import_events` decoders), plus the
  `gh` CLI logged in to an account that can read the SuperCatSolutionsLLC repos.

## Standing rules (from Kylor)

- **Company repos are read-only.** agent-factory and supercat_server: commit and push only in this
  repo. Never push to agent-factory or supercat_server.
- **Database:** SELECT only, under 30 seconds, with a LIMIT and a date window, one org at a time where
  possible. Tell Kylor before running more than a handful of queries.
- **Active customers only**, for fixtures, samples and counts: the 93 orgs in supercat-4.0
  `ttfv/active_orgs.csv`, plus one exception held in the private folder.
- **No client names** in anything committed or shared. Fixtures use F codes; live runs use L codes.
  Before every commit, scan the changed files against the active-customer names and shortnames.
- **No timelines or dates as targets.** Give order and dependencies only. Keep process light, use plain
  words, verdict first, and label claims Confirmed, Inferred or Not accessible.
- **Subagents:** state the time and cost, and get Kylor's OK, before running more than one.

## Traps already hit

- **Custom export types are client names.** An org's `export_type` for a custom exporter can carry
  the customer's own name. The name scan matches only full names and shortnames, so never write a
  custom `export_type` value into a committed file.
- **The MCP rejects SQL containing `%`.** Use `left()`, `position()` or concatenation instead.
- **Per-row LATERAL counts over `import_events` time out.** Group in CTEs instead.
- **`import_events.data` is serialized Ruby YAML.** Decode it with the Ruby extractors; don't regex-parse
  it in committed rules.
- **The table is `login_events`.** `ecat_login_events` does not exist.
- **`golden_set.json` has a fixed format.** Write it with `json.dumps(d, indent=2, ensure_ascii=False) + "\n"`,
  or the diff explodes.
- **Samples mislead.** A newest-N products sample overstated unpriced price levels (new items aren't
  priced yet). Use full counts before you call something missing.
