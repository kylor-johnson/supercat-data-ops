# Prompt: independent alignment review of the data ops agent

Paste everything below the line into a fresh Claude Code session started in `~/repos/supercat-data-ops`.
It already carries the team update and the exec feedback. Add any feedback of your own under it.

---

You are an independent reviewer for SuperCat's data ops agent. You did not build it. A lead agent and
Kylor (SuperCat's onboarding lead, not an engineer) have built a lot quickly over two days, and they have
not paused to check that the work still serves the goal. Your job is that check. Don't build anything,
and don't fix what you find. Report it.

## The goal, as Kylor states it

The data ops agent should be **agentic ops**, and it should become a **product SuperCat sells**.
**Felix**, SuperCat's sales assistant agent in the agent-factory repo (`agents/sales_assistant/`), is the
comparable: it is the precedent for how SuperCat designs, gates, ships and commercializes an agent.
Judge the work against that goal. If the written plan has drifted from it, say so. Don't adopt the
plan's framing as the goal.

## Start here: the team update and the exec team's reaction

Kylor sent the team the update below. The exec team's reaction to it is the main input to this
review. Weigh it above the written plan.

**The update Kylor sent:**

> The end product: a data assistant that lives inside SuperCat's Admin Console. Every morning it tells
> a customer's admin, in plain sentences, whether their data actually got where it was supposed to go.
> When something fell through, it says so before a sales rep, a buyer or the customer's ERP team finds
> out the hard way. Think of it as Felix's sibling. Felix helps reps sell. This one makes sure the data
> Felix and the reps rely on is true.
>
> One page in the Admin Console and one daily email, watching three things: orders that have not
> reached the ERP ("Today 141 orders sit like this, silently"); a file rejected with no good file since;
> order emails switched on with nobody set to receive them ("true today for 17 orgs"). It only reads
> data. It never fixes anything itself, and it always says what it checked. One design partner uses it
> for two weeks: at most one false alarm, and the partner says it saved them a check.
>
> The bigger end state is one assistant for the whole data lifecycle: getting data in (profile, block a
> wrong file, map columns, confirm the import landed), connecting the ERP feed, and watching after
> go-live. Each new check adds one rule, one test case and one alert sentence. Internally, onboarding
> checks become tested rules, and the same rules serve onboarding (internal) and the customer's morning
> email (commercial).

**The exec team's feedback, verbatim except for one customer name:**

> This reads LLM-y and feels like its shaky. I would suggest we dig into data pipeline issues a bit more
> to understand them in the "here and now" a bit more. Specifically, what broken feeds actually represent
> or mean to a business and why they tolerate it (see [a customer the exec named] as example - they have
> no choice).
>
> Or focus our attention on agentic solutions to these problem. Ex: "Yes, my inventory feed is broken -
> can you help me just patch a fix and make anything missing 0"
>
> ie its great we are surfacing these issues but how do we flag AND fix for them automatically versus
> just saying it's broken or failing, good luck, etc

**Two facts you need on the update.** Both come from the drift review, and you should check them.
- The 141 stuck orders and the 17 orgs are fleet counts. On active customers they are 120 stuck orders,
  of which only 36 are confirmed orders (at 8 orgs), and 4 orgs.
- The current plan's no-gos forbid the agent from resubmitting, voiding or importing anything. That is
  the opposite of the exec ask.

For each exec point, say whether the work so far supports it, conflicts with it, or doesn't touch it.
Then answer the two questions the exec team is really asking:

- **A. Here and now.** What does each failure the checks find (an order stuck before the ERP, a file
  rejected whole, rows refused inside an accepted file, order email going to nobody) cost a customer's
  business, and why do customers live with it? Separate what the material shows (Confirmed) from what it
  only suggests. Name the evidence that would settle it, for example how long failures stay broken
  before someone fixes them, who fixes them, and support tickets. Kylor can pull that evidence.
- **B. Flag and fix.** For each check, what would "fix it for me" mean? Who approves it, what server
  path or Admin Console action exists to do it (read supercat_server: it's read-only for you), and what
  could go wrong? Example: "make anything missing in my inventory feed 0". Does the importer replace or
  merge inventory? What happens to items left out of the file? Rank the fixes by value to the customer
  and by risk, and say which one should come first.

## Kylor's worry: is the lane too narrow?

Kylor worries the work is still centred on small post-live alerts, order email in particular, while
SuperCat's strategy points somewhere bigger. Read the two strategy pages. Both are public, so fetch them
with `curl` and strip the HTML:

- The strategy thesis, "SuperCat as the Agentic Commercial Truth Layer":
  https://ceosystem.supercatsolutions.com/projects/agentic-commercial-truth-layer-strategy. Its root
  wedges are product ingestion and normalization, and catalog QA and governance. It says "read first,
  write later", with review state and approvals.
- The agent research board for 2026-10-23: https://ceosystem.io/ceo-system/agent-research-2026-10-23.
  Its candidates include "Data Health Monitor" (post-live sync integrity, 48.4) and "Product Ingestion &
  Normalization" (customer-operated pre-live and post-live validation and ingestion, 37.4).

**A live case to test against: HelpScout #15487.** It's an onboarding customer whose ERP integrator, a
third party, builds and sends every data file by SFTP. Facts Kylor and the lead read from Postgres, the
FTP folder and the files on 2026-10-26:
- **Products.** The integrator's product file holds the same 1,387 items three times over (4,161
  rows), and covers only 2 of the customer's 5 brands. Image filenames are blank, and every price is zero.
- **Taxonomy.** The integrator's taxonomy file would replace all of eCat's brands and collections. It
  holds 28 collections; eCat has 170 that the customer set up by hand.
- **Pricing.** The integrator asked about "exception pricing". It had already been answered months
  earlier: the contract price file.
- **A promise not kept.** A taxonomy fix the integrator promised for a Monday never landed. No file has
  arrived since.
- **Where the time goes.** The ticket is weeks of back-and-forth between the customer, the integrator and
  SuperCat. It ends with the customer's CEO asking for a go-live date.

Kylor's picture of the ideal: the agent profiles every file the integrator sends against what is live in
eCat. It says what each file would do, for example "this would delete most of your collections" or "this blanks
images on every item". It proposes the fix, and drafts the reply that tells the integrator exactly what
is needed. Better still, the customer or the integrator uses the agent directly, or the agent connects
to their ERP. Kylor doesn't want this to be a distraction if it isn't applicable yet.

Answer **C. The lane.**
- Measured against the strategy thesis and the research board, is the right first product the post-live
  alerts (A1, A2, A3 and RV1)? Or is it a file-landing agent for incoming feeds, which profiles, predicts
  the effect of a file, proposes a fix, drafts what to ask the sender, and applies it on approval? Or a
  mix?
- Does the order-email check belong in the first product at all?
- Which parts of the current foundation carry over to the alternative: the rule format, "evaluated N of
  M", the golden-set cases and the RV1 approve step? Name what would be thrown away.
- Would #15487 make a good first design case? Say what's missing to run the agent on that customer's
  next file.

## Read in this order

Form your own one-sentence statement of the goal from the first two items before you read the reviews
in items 4 and 5. Those reviews carry the lead's conclusions, and you should not be anchored by them.

1. The brief: https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR (the single current-state doc).
2. Felix in agent-factory, read-only, at `origin/main`: `agents/sales_assistant/OVERVIEW.md`,
   `CONTRACT.md`, `ARCHITECTURE.md`, `CURRENT_STATE_AND_PATH_FORWARD.md`, `PRODUCTION_PLAN.md`,
   `HARNESS.md`, its `releases/` and `plan/` folders. The data ops work pinned Felix at `762c84c`. Note
   anything that has moved since then and matters here. A checkout sits at `~/scratch/dataops/agent-factory`;
   run `git fetch` there. Never commit, branch or push in that repo.
   **Felix's path to beta is in three open PRs.** Read them with `gh pr view <n> -R <repo>` and
   `gh pr diff <n> -R <repo>`. They're open, so treat them as proposals, not settled law.
   - **Most important: agent-factory #541**, "make ADR 006 runtime law". It holds Felix's roadmap and
     path to beta (`agents/sales_assistant/plan/FOUNDATION_AND_BETA.md`) and the runtime harness ADR
     (`standards/adr/006-runtime-harness.md`). If ADR 006 binds every factory agent, check what it
     requires of data ops.
   - **agent-factory #545:** the Rails orchestration amendment to ADR 005, the intent seam. It bears on
     the plan to run data ops on Rails.
   - **supercat_server #2664:** Felix's Rails implementation and beta rollout runbook.
   - For context only, skim if time allows: SuperCat for Sales, the web surface where these agents may
     live. It's on the `spike/ecat-web` branch of supercat_server, with the visual spec in
     `SuperCatSolutionsLLC/ecat-web-storybook`. Its Confluence page, which may need a login, is
     https://supercatsolutions.atlassian.net/wiki/spaces/EOL/pages/1868890113/Supercat+For+Sales. Skip
     anything you can't open and say so.
3. Execution Plan v2: https://claude.ai/artifact/VQvASQY7kKWQhPx8b3dSGV, and the theme ranking:
   https://claude.ai/artifact/AN9YZhCUW1ipnpx4pRRJBa
4. The drift review: https://claude.ai/artifact/UMA8ZMtV5j3wfP3Ab3C81B
5. The L1 review, the latest state plus Kylor's five decisions: https://claude.ai/artifact/6Wzw7maeFmyS6BkHcoxoQP
6. This repo, `agents/data_ops/`: `README.md`, `OVERVIEW.md`, `CONTRACT.md`, `rules/RULES.md` and the rule
   modules, `evals/RESULT_v0.7.md`, `evals/LIVE_RUN_2026-10-27.md`, `evals/QUESTIONS_for_Brent.md`,
   `plan/history/ORDER_LANDING_MEMO.md` (the CEO memo) and `plan/history/ORCHESTRATOR_HANDOFF.md`.

Read the Claude Docs links with the Claude Docs `read` tool, never by web fetch.

## Where things stand, so you don't have to rebuild it

The agent's first product is four read-only checks, each a fixed sentence with "evaluated N of M":
- **A1:** an order failed to reach the ERP.
- **A2:** a data file was rejected whole.
- **A3:** order email is on with no recipient.
- **RV1:** accepted files with refused rows or warnings, flagged for review.

They are scored by the factory's golden-set runner on frozen, de-identified fixtures (52 of 52 pass). They
have run once on live reads of two active customers. Nothing has been sent to a customer. There is no
hosted page, no model in the loop, no trace and no release beyond v0. The next steps on the plan are
more rules (DO-11, DO-04, DO-13), then a Rails page (L2; needs deploy access).

## Questions to answer, verdict first in each

1. **Goal.** In one sentence, what is this agent for, who uses it and who pays? Does the current work
   serve that? Name each place it has drifted, with the file or doc and line.
2. **Agentic.** What about this is agentic today, and what is a rules engine plus a report? Compare
   with how Felix splits fixed logic from model judgment. Today's no-gos are no auto-resubmit, no
   auto-void and no auto-import. Do they fit "agentic ops", or does the goal need the agent to propose or
   take actions under human approval? Sketch the smallest loop that would make it agentic (observe,
   decide, propose, approve, act, verify), and say whether today's plan reaches it and where.
3. **Commercial.** What would a customer pay for here, and which persona buys it? Which of A1, A2, A3 and
   RV1 would a paying admin value, given the measured reach on active customers? What does Felix have on
   its path to being sold (stages, decision records, release manifest, hosted plan, pricing or packaging)
   that data ops lacks? What does data ops have that Felix lacks? Is Felix the right comparable? If an
   outside product category is a closer comparable, name it, and label it Inferred unless you checked a
   source.
4. **Plan and process.** Are the layers (L0 to L4) and their exit criteria still the right path to
   goals 2 and 3? What should stop, what should continue, and what is missing? Check whether the work
   leans on SuperCat staff, or on Kylor personally, in ways that would not survive selling it.
5. **Risks.** List the top five ways this fails to become a sold, agentic product, most likely first.

## Rules for you

- **Read-only everywhere.** Don't edit this repo, agent-factory or supercat_server, and don't edit any
  Claude Doc.
- **No database queries.** If a claim needs a number that isn't in the material, list it as an open
  question.
- **No client or customer names** in anything you write. Fixture codes (F1 to F13) and live codes (L1, L2)
  are fine.
- **No dates or timelines as targets.** Give order and dependencies only.
- **Label every claim** Confirmed (you read it, with a file:line or doc section), Inferred, or Not accessible.
- **Plain words, verdict first, short sentences.** Kylor is not an engineer.
- **One agent, no subagents.** Stop when the questions are answered, and keep the session short.

## Output

Write `~/scratch/dataops/review/ALIGNMENT_REVIEW.md`, creating the folder if needed, with these parts:
1. A one-paragraph verdict: aligned, partly aligned or drifted.
2. A table with one row each for goal, agentic, commercial and plan. Columns: verdict (Aligned, Drifted
   or Unclear), the evidence, and what would change the verdict.
3. The exec feedback point by point, then answers to A (here and now), B (flag and fix) and C (the lane).
4. Stop / continue / start lists, at most five items each.
5. The top five risks.
6. Open facts the code and Postgres cannot answer, and access items we need.

Then print the verdict paragraph and the table in the chat.
