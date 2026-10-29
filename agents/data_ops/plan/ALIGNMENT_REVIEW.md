# Data ops agent: independent alignment review

Reviewer: one agent, read-only. No database queries. No customer names. Labels: **Confirmed** (I read it, source given), **Inferred**, **Not accessible**.

**My goal statement, written after the brief and Felix and before the two reviews:** the data ops agent should tell a customer's own admin, from that customer's own data and without writing anything, whether what was sent actually landed, and SuperCat should sell it the way it means to sell Felix. As built, it is four read-only alert rules with the action path switched off.

What I read: the brief; Felix at `origin/main` plus open PRs agent-factory #541 and #545 and supercat_server #2664; Execution Plan v2; the theme ranking; both strategy pages; the drift review; the L1 review; and `agents/data_ops/` (README, OVERVIEW, CONTRACT, RULES, RESULT_v0.7, LIVE_RUN, QUESTIONS_for_Brent, ORDER_LANDING_MEMO, ORCHESTRATOR_HANDOFF in part). I did not read SESSION_HANDOFF.md. I did not read the Confluence page (Not accessible, no login tried). HelpScout #15487 itself is Not accessible; I used only the facts in the prompt. ORCHESTRATOR_HANDOFF.md I only grepped.

---

## 1. Verdict

**Partly aligned, and drifting at the destination.** The foundation is real and good: a locked job definition, a contract, a test set with right-answer and wrong-answer cases (52 of 52 pass), a "NOT CHECKED, never a pass" rule, and a first run on two real customers. That is the Felix discipline, copied well. But the goal is an *agentic* product that SuperCat *sells*, and today's work is a read-only reporter whose no-gos forbid the one thing the exec team asked for (flag and fix). Its measured reach on active customers is small (36 confirmed unsent orders at 8 orgs; 4 orgs with no order-email recipient). Its lane (post-live alerts on established accounts) is not where the strategy thesis or the live ticket (#15487) point. The update Kylor sent also quotes fleet counts (141 orders, 17 orgs) as if they were customer reach. None of this is fatal. The fix is to choose the lane and design one approved action on paper before building more rules.

| Area | Verdict | Evidence | What would change it |
|---|---|---|---|
| **Goal** | Drifted | Goal says agentic ops, sold. `OVERVIEW.md:36` and `CONTRACT.md:154,174-175` forbid resend, void, import. First product reaches 8 orgs (A1, confirmed orders), 4 orgs (A3). `OVERVIEW.md:32` limits input to Postgres, but the live case is a file. | A decision from Kjael on monitor vs fixer; the lane choice in section C. |
| **Agentic** | Drifted | No model anywhere; every sentence is a fixed template (`rules/README.md:7`; `CONTRACT.md:304` Q14 still open). Observe only; no propose, approve, act or verify. Felix itself is also write-free in beta, but its model composes read tools. | One approved action on paper (A1 resend, section B) and a spec for who approves it. |
| **Commercial** | Unclear | Persona is named (ops or catalog lead); price is open (D3); reach is small; the Rails owner and design partner are unnamed. Felix has stages, gates, manifest, hosted plan; data ops has none of the hosted pieces. I found no pricing or packaging in Felix's plan either. | A named design partner chosen on data, a price call, and a Rails owner. |
| **Plan** | Drifted | L0 and the first half of L1 are real. L4 (the onboarding half) has an entry condition the work cannot meet (drift review, confirmed). The plan leans on Kylor for every live read and meaning line. | A lane decision; a Rails owner; the human steps given retirement conditions (CONTRACT Q10, Q11). |

---

## 2. The exec feedback, point by point

Exec feedback: "reads LLM-y and feels shaky; dig into what broken feeds mean to a business and why they tolerate it; or focus on agentic solutions (patch my inventory feed, make missing items 0); flag AND fix, not 'good luck'."

| Exec point | Work supports, conflicts, or doesn't touch | Why |
|---|---|---|
| **"LLM-y, shaky"** | **Partly supports the worry, for a different reason than the exec thinks.** | The code is the opposite of LLM-y: no model, fixed sentences, N-of-M, NOT CHECKED (Confirmed, `rules/README.md:7`, `RULES.md`). What reads shaky is the *update*: it says 141 orders and 17 orgs. On active customers the brief's own recount is 120 stuck orders, of which only **36 are confirmed orders at 8 orgs**; 70 are quotes, 8 hold-for-confirmation, 5 wish lists, 9 refused by a SuperCat setting; and **4 orgs**, not 17, for order email (Confirmed, brief §3 "Active customers only"; drift review query 1). Also "never fixes anything" and "Felix's sibling" are framing the code does not need. |
| **"Understand what broken feeds mean to a business and why they tolerate it"** | **Doesn't touch.** | No document measures cost or tolerance. The memo has dollars stuck ($154k confirmed, $689k quotes) and one customer's quote that re-keying by hand is what they bought us to avoid, but the source of that quote was not checked. Brief §3 says "unpushed is not unshipped" and that is Not accessible. See answer A. |
| **"Agentic solutions to these problems (patch my feed)"** | **Conflicts.** | `OVERVIEW.md:36`: "auto-resubmit, auto-void or auto-import ... selling the hand-patching." `CONTRACT.md:154`: "an empty alert never triggers a resend, void or import." `CONTRACT.md:243-245`: the admin does the resend, the agent never does it for them. Confirmed. |
| **"Flag AND fix, not 'good luck'"** | **Conflicts, but the plan could bend.** | Today the loop stops at "flag." The factory's own ladder is Read-only, Notify, Human-approve, Protected-path, and a golden set is the entry ticket (Confirmed, `context/09_agent_factory.md` near line 290, "No eval, no autonomy"). So human-approve is allowed once tests pass; the no-go is the plan's choice, not the factory's rule. The strategy thesis says "read first, write later," so "later" needs a place in the plan. It has none through L4 (themes doc ranks order recovery T13 as a "later rung"). |

The two facts you asked me to check: **both hold.** Fleet vs active counts: Confirmed above. No-gos opposite the exec ask: Confirmed above. One more: even 120 overstates what A1 alerts on, because A1 v0.2 excludes order types the ERP never accepted (`RULES.md`, A1 row).

---

## A. Here and now: what each failure costs, and why customers live with it

| Failure | What it costs the customer | Why they live with it | Settled? |
|---|---|---|---|
| **Order stuck before the ERP (A1)** | The order exists in eCat but not in the ERP, so it is not picked, shipped or billed unless someone keys it in. 36 confirmed orders (about $154k) at 8 active orgs sit that way. Unsent is not unlost: some may have been keyed by hand (Not accessible). | Inferred: they mostly do not know. Nothing retries; the error email fires only on the third failure (3 orders in 180 days, Confirmed brief §3). 135 of 141 fleet orders failed exactly once. One customer was told nothing during a 24-order trade show (memo). "Tolerate" may be "unaware." | Cost: Inferred. Awareness: Inferred. |
| **File rejected whole (A2)** | Data in the org goes stale until a good file arrives (Inferred). 46% clear within an hour, 64% within a day, 90% within 7 days; 3 of 45 older episodes never cleared in 30 days (Confirmed). So most are self-healing and only the slow third matters. | Most are fixed fast by whoever sent them. Who sends is unknown: 122 rejections at 9 orgs came from feeds on a regular schedule (customer systems); 278 at 23 orgs from irregular uploads, sender unknown (Confirmed, QUESTIONS_for_Brent). | Who fixes: Not settled (D6). |
| **Rows refused inside an accepted file (R1)** | Missing customers or items with no message. One live org in 30 days: 50 customer rows (blank city/state, duplicate codes) and 73 product rows (item not found) refused (Confirmed, LIVE_RUN item 2; L1 review). | The file shows "accepted." Nobody is told a part was dropped. Row totals are not stored, so "50 of how many" cannot be said. | Cost: Inferred. |
| **Order email to nobody (A3)** | For an org with no ERP, order email may be the only way an order reaches anyone (drift review). 4 active orgs, 1,158 orders in 180 days. | It is a setting. Once someone types a recipient it never fires again (drift review). | Reach: Confirmed. Cost: Inferred. |

**Evidence that would settle it (Kylor can pull):**
1. **Time to fix.** For every rejected-file episode and every stuck order, days from first failure to first success, split by org. (Rejection episodes exist already; stuck-order age is in the data.)
2. **Who fixes.** For the 278 irregular rejections, the sender (S3 or FTP logs, or a source column). Also who clicked resend and when, if anything records it (Not accessible).
3. **Tickets.** HelpScout threads from the last 180 days that mention a stuck order, a rejected file, a missing item or order-email silence: count, org, days open, who resolved.
4. **Customer answers.** For the 36 confirmed orders at 8 orgs, ask the customer: did you key these in by hand? That single question turns "unsent" into a dollar cost or a non-event.
5. **Integrator share.** How many active orgs get files from a third party like #15487's integrator. That decides who the operator is.

---

## B. Flag and fix: what "fix it for me" would mean

Server facts I read (read-only, `supercat_server` `origin/master` 69181e6): the admin resend action `orders_controller.rb:221-236` sets `is_exported` false and queues `OrderExporting.export_order` (sandbox orgs excluded). The base importer `active_record_importer.rb:195-198` runs `model.where(organization: organization).delete_all` before each import. `InventoryImporter < ActiveRecordImporter` and defines no `before_import` (Confirmed by grep, not a full read of the file). `ProductImporter < DeltaImporter` and defines its own `before_import` (`product_importer.rb:97`). An admin draft-recovery page exists (`shared_order_draft_recoveries_controller.rb`).

**The exec example: "make anything missing in my inventory feed 0."**
- **Replace or merge?** Inventory import is a **full replace** per org (Confirmed above): rows are wiped, then the file is loaded. Items left out of the file end up with **no inventory row**.
- **What does the app show for an item with no row?** Not accessible from what I read. It may display unknown, not zero. This is a question for the Rails owner.
- **So "make missing = 0" means:** generate a file containing a zero-quantity row for every product the broken feed omitted, then import it through the normal upload or FTP path (Admin upload and FTP land in the same S3 folder, per QUESTIONS_for_Brent, `tools_controller.rb:432-455`). Because the import replaces everything, the file must also carry every row the feed *did* send, or those rows vanish.
- **Risk:** if the feed is only partly broken, zeros wipe stock that was real; items showing 0 can stop selling; two feeds overwriting each other on alternating days (DO-07, NOT CHECKED, no daily counts stored) would make it worse. Distribution centers and option columns must match or the zero rows will not match any item.
- **Approver:** the customer's admin, shown a preview ("this will set 312 items to 0, keep 4,180 as sent").

| Check | "Fix it for me" would be | Who approves | Server path that exists | What could go wrong | Value | Risk |
|---|---|---|---|---|---|---|
| **A1 order stuck** | Resend the order | Customer admin, per order or batch | **Yes**: `resend_order` (admin action, one order at a time) | Duplicate order in ERP if the ERP did receive it (transport failures: 88 of 429, Inferred keyword classification). Resend fails again if the customer is missing in the ERP (294 orders, 248 in one org). Quotes refused by `skip_nonconfirmed_orders` are not fixable by resend, only by a SuperCat setting. Whether each ERP connector upserts on uuid is open (91 repeat orders reached the ERP twice at 5 orgs). | High for the 8 orgs | Medium |
| **A2 file rejected** | (a) Draft the message to the sender; (b) re-apply the last good file | (a) none needed; (b) admin | (a) none; (b) not found: file S3 keys exist, a "last clean file" pointer was not confirmed | Re-applying an old file replaces fresh data with stale data (full replace). | (a) Medium, (b) Medium | (a) Very low, (b) High |
| **R1 refused rows** | List the refused rows and draft the corrected rows | Admin | None; fixed rows would re-import through the importer | A corrected file that is partial replaces everything. | Medium | Medium |
| **A3 order email** | Set the recipient | Admin | Org setting, an Admin Console form | Wrong person emailed. | Low (4 orgs) | Low |
| **Inventory "missing = 0"** | Generate and import a zero-filled file | Admin | Via the same import path | See above. | High if feeds are common (Not measured) | High |

**Rank, by value and risk, and what to do first.**
1. **First fix to build: A1 resend, on admin approval, for orders whose last error is a transport failure,** with the same rule re-running afterward to verify it landed. It is the only fix with an existing server action, a measured dollar figure, and bounded damage. Gate it on one answer from the Rails owner: does each connector upsert on uuid? If not, offer it only per order with a duplicate warning.
2. **Next: draft-the-ask for A2 and R1** (no write, near zero risk): the agent writes the exact message to the sender. That is already half of what #15487 needed.
3. **Later, with preview and approval: zero-fill and file re-apply.** They need a dry run (does the importer have one? Not accessible) and are the highest risk.
4. **Order email:** an internal go-live check, not a fix.

---

## The smallest agentic loop (Question 2)

Observe, decide, propose, approve, act, verify, built on A1:
1. **Observe:** A1 fires (exists).
2. **Decide:** classify the last error text deterministically: transport, customer-missing, refused-type (the keyword classification exists in the analysis; not as a rule yet).
3. **Propose:** the admin page says "3 orders failed on a connection error; resend?" and names the cause it can prove.
4. **Approve:** the admin clicks. A human step with a retirement condition.
5. **Act:** a service call to the existing resend, with a rate limit and one try per order.
6. **Verify:** the next run re-evaluates "evaluated N of M"; a second failure becomes a different alert; DO-11 checks for a duplicate.

**Does today's plan reach it?** No. L2 is observe only; L3 and L4 never add a write. The themes doc places order recovery on a later rung with no layer. **Comparison with Felix:** Felix is read-only in beta too (HARNESS: "no writes"; ADR 006 lists write capabilities as "Not decided"). Felix is agentic in a different way: a model composes registered read tools under deterministic scope and gates (OVERVIEW "How an answer is made"; ADR 005 amendment). Data ops has the deterministic half only. That is the right half for a monitor, but there is no model in the loop and Q14 (does a model write any text?) is still open.

---

## C. The lane

**Verdict: a mix, in this order.** Keep a small monitor (A1, A2, R1) as the core, add the file-landing agent as the *next* capability, and drop order email from the first product.

- **Strategy fit (Confirmed):** the thesis names Product Ingestion & Normalization (W01) and Catalog QA & Governance (W06) as root wedges, with "read first, write later," review state, and confidence-scored output for review. The research board ranks Data Health Monitor at 48.4 and Product Ingestion at 37.4 (the board's own ranking). The post-live alerts fit DHM; file landing fits W01. The board scores ingestion lower because the operator is SuperCat staff, a failure on its own operator test (`agent_research.md:112-118`, "Is the day-to-day OPERATOR ... a persona at the customer's company"). #15487 shows a **third operator**, the customer's integrator, which neither the customer-admin nor the SuperCat-staff lens covers. I did not find that in any of the documents.
- **Does order email belong?** No. 4 active orgs, a one-time setting, and it fails "recurs" (drift review). Keep the rule as an internal go-live check; it costs nothing. (Dropping it is a different question from the drift review's "swap it for DO-13," which the full count rejected.)
- **By the lock's own rule this is a second agent folder.** A job that differs on two or more slots is a new folder (`standards/market_facing_agents.md:175`; brief §4a). File landing differs on input authority (files, not Postgres) and operator (staff or integrator, not the admin). The brief says Profile, Gate, Map and Accept are "later layers of this same agent" and, in the same section, that they "wait" because they differ on input authority and operator. Those two statements need reconciling (D1).
- **What carries over:** the fixed-sentence-plus-"evaluated N of M"-plus-NOT CHECKED law (becomes "profiled N of M rows"); the golden-set runner and pair format (a failure and a counterexample per case); the contract's never-emit and honest-empty; R1's approve-a-pattern step (the natural home for "bless this mapping"); the release record.
- **What would be thrown away or rebuilt:** the live-SQL readers (A1, A3 stay with the monitor); the database-only input authority; the fixtures (they are database snapshots, and file fixtures are slow to de-identify and unchecked, plan §6 optional note); the Admin-page-and-daily-email surface (a file preview must appear *before* the file lands).
- **Naming collision (worth fixing now):** the data ops rule "R1" (accepted-with-issues) clashes with ADR 006's "R1 Sources and tool contracts" (R1 to R6). Rename one before any manifest cites both.

**Would #15487 make a good first design case? Yes, as a design case, not as the launch customer.** It contains five clean scar pairs: the same 1,387 items three times (4,161 rows); 2 of 5 brands; blank image names and every price zero; a taxonomy file that would replace 170 hand-built collections with 28; a promised fix that never arrived. Each has an obvious counterexample (a declared full-replace file; a first import into an empty org).

**What is missing to run the agent on that customer's next file:**
1. A place to receive the file *before* it applies. Whether the importer has a dry run or a hold is Not accessible; the ingestion harness works file-side only (DO-08 is "NOT CHECKED in Postgres").
2. A table of which importer replaces and which merges, per file type (taxonomy replacing all collections is stated in the prompt; inventory is a full replace, Confirmed; products are a delta importer, Confirmed).
3. The live catalog counts for that org, read through the existing read-only route (exists).
4. The five cases as fixtures and golden pairs; de-identified.
5. A template that drafts the ask to the integrator.
6. Consent and a channel to the integrator, who is not a SuperCat user.

---

## Commercial (Question 3)

- **What a paying admin values:** A1 for the 17 active push orgs, and most of all the 8 with confirmed unsent orders. A2 only once the sender is known; most rejections self-heal. R1 would matter to anyone loading customers and items (50 and 73 rows in one org in 30 days). A3 is low.
- **Persona:** the manufacturer's operations, catalog or systems lead (lock). For #15487 the person who feels the pain is the CEO asking for a go-live date; the person who acts is the integrator.
- **Felix has, data ops lacks:** staged lifecycle with exit criteria; ADRs 005 and 006 (both still open PRs); a pinned release manifest (`releases/felix-v0.yaml`); a seven-gate scorecard; a Rails runtime with a rollout runbook PR (#2664); named owners per runtime layer. Felix is also not proven: "No Felix behavior is yet proven" (`FOUNDATION_AND_BETA.md`, status). I found no pricing or packaging in Felix's plan (a keyword search, so Inferred).
- **Data ops has, Felix lacks:** production-measured failure counts; a test set that runs with counterexamples; a live run on two real customers; an explicit "NOT CHECKED" law.
- **Is Felix the right comparable?** For process, yes. For product shape, partly: Felix is a conversation for reps; this is a scheduled exception report for admins. Closer categories, **Inferred, no source checked:** data observability and integration monitoring (alerts on failed feeds), and integration platforms' error-replay features (the "fix" half).

---

## Plan and process (Question 4)

- **Layers:** L0 done in substance. L1 half done (A1, A2, A3, R1 rules; DO-04, DO-11, DO-13 not written). L2 needs a Rails owner (D10 open; Q15), a credential (not issued), a spec, and a partner. L4's entry condition is unreachable (drift review).
- **ADR 006 and data ops:** ADR 006 says it covers "Conversational, Platform-hosted agents" (PR #541 text). A scheduled alert agent with no model is not obviously inside it; Kevin should say. R2 (context assembly) and R3 (prompts) would not apply to a rules-only agent. The L2 launch checks D1 to D7 are adapted from Felix's G1 to G7 and are the right spirit.
- **Felix moved?** Nothing under `agents/sales_assistant/` changed on `origin/main` since `762c84c` (empty diff). All movement is in open PRs #541, #545, #2664. They are proposals.
- **Reliance on Kylor that will not survive selling:** every live read runs through Kylor's session, one org per query ("Today every live read goes through me", L1 review); every meaning line is Kylor's (CONTRACT Q10 retirement open); false-alert-to-case is Kylor's (Q11); "agents" are Claude sessions under Kylor's direction; the baseline came from tickets Kylor labeled; the release owner is Kylor. A customer product needs a service credential and a named owner.
- **Process volume:** the brief's own risk list opens with "a fifth strategy document." There are now brief, plan v2, themes, drift, L1 review and this one, and nothing has reached a customer.

---

## 4. Stop / continue / start

**Stop**
1. Quoting fleet counts (141, 17) as customer reach in the update; replace with the active numbers.
2. Writing DO-04, DO-11, DO-13 rules before the lane is chosen.
3. Treating order email as a first-product alert.
4. Producing more review documents; the next artifact should be a spec or a decision.
5. Describing it as "Felix's sibling" until there is a model in the loop or an action.

**Continue**
1. The golden set with counterexamples and the NOT CHECKED law.
2. A1 as the monitor core, run live on unlike orgs.
3. The contract's never-emit and honest-empty rules.
4. Asking the Rails owner the concrete questions (uuid upsert, sender, no-row inventory).
5. Reach counted on active customers only.

**Start**
1. Pull the five evidence items in answer A (time to fix, who fixes, tickets, customer answers, integrator share).
2. Write a one-page spec for the A1 resend on admin approval (propose, approve, act, verify).
3. Make #15487 the first file-landing design case: five scar pairs, a draft-the-ask template, and the replace-or-merge table.
4. Name the Rails owner and issue the read-only credential.
5. Decide, with Kjael, whether file landing is a second agent folder or a layer, and rename the colliding "R1."

---

## 5. Top five risks (most likely first)

1. **It never leaves the laptop.** No Rails owner (D10, Q15), no read-only credential, no design partner. Every L2 entry condition depends on someone other than Kylor.
2. **The first product is too narrow to sell.** 8 orgs with confirmed unsent orders, 4 with order-email gaps, and a sender question on A2. The design-partner trial may produce no true alert in the trial window.
3. **"Flag only" is read as "good luck."** The exec team has said so. With no approved action, the value is information a customer may already half-tolerate.
4. **Process outruns product.** Many documents and 52 cases, no customer exposure. Felix "passed engineering and was rejected on usefulness" (brief §4f). The same could happen here.
5. **The valuable lane fails the factory's operator test.** File landing is run by SuperCat staff or a third-party integrator, so the factory discards it as service work and the $1,500 Data Assessment stays Kylor's hand work. Plus a credibility cost if exec numbers keep mixing fleet and active counts.

---

## 6. Questions only Kylor, Kjael or Kevin can answer

**Kylor**
- Can you pull the five evidence items in answer A, starting with tickets and time-to-fix?
- Do you want the lane to be monitor first, file-landing first, or both with a split lock?
- For the 36 confirmed unsent orders at 8 orgs: will you ask those customers whether the orders were keyed by hand?

**Kjael (CEO)**
- Is this product a monitor you can sell, or must it fix? What approval level (human-approve) would you accept for a resend?
- Which customer is the exec's "no choice" example, and who should be the design partner?
- T2 or T3? Is about $979k stuck a sales story or one support case (D2, D3)?
- Is a customer's third-party integrator a persona SuperCat sells to, or only the customer's admin?

**Kevin (acting CTO)**
- Does ADR 006 bind a scheduled, no-model agent, or only conversational ones?
- Who owns data ops' Rails work (Kevin or Brent)?
- Where may a write action live: Rails service identity calling the existing resend, or only the admin's own click?

**Rails owner (Brent or Kevin), from the exec question**
- Does each ERP connector replace on the same uuid, or add a copy?
- What does the app show for an inventory item with no row: zero, unknown, or hidden?
- Is there a dry run or a hold for incoming files? Can import events record who sent a file?

**Open numbers, because I ran no queries:** time-to-fix distributions; ticket counts; how many active orgs receive third-party feeds; transport vs customer-missing share among the 36 confirmed active orders; how many orgs use inventory feeds.
