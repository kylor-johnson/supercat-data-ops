# Data Ops Agent: Where We Are

For Kjael. This answers the 23 October research board's request and brings you up to date on the data ops agent.

## The short version

A customer wrote 24 orders at its first trade show on our platform. None reached its ERP, and nobody at SuperCat or the customer was warned. That is not a one-off: across 7 real failures we tested, our existing warnings caught 2 before the customer noticed.

Your CEO System has ranked this problem in its top two for weeks. I've joined it with the onboarding tools I built into one plan: a data ops agent that tells a customer's admin when something they sent did not land. The groundwork is built and measured. The next steps need you, Kevin and Brent.

## What your CEO System found

The research board ranks Data Health Monitor second (50 points), behind pricing truth; it was first on 9 October. It has been flagged as unbuilt for 13 weeks. Its sharpest case is the trade-show customer above, who said re-keying orders by hand is exactly what they bought us to avoid.

The board asked which of five cases a customer's admin could be alerted to. The answer:

| What happened | Could the customer's admin be alerted? | What engineering would need to fix |
|---|---|---|
| 24 trade-show orders never reached the customer's ERP | Yes – each unsent order is recorded | Let the ERP connection create new customers and carry payment details |
| An order emailed but never on our server (#15450) | No – sent emails are not recorded | Record every order email; find where the order dropped |
| An order went missing (#15266) | Unknown – needs engineering | Unknown – needs engineering |
| A cart emptied itself (#15444) | No – nothing records a cart emptying | Record when and why carts empty; fix the cause |
| An import broke for every customer at once (SERV-2482) | No – alert SuperCat staff instead | Repair it; alert SuperCat when an import fails everywhere |

Only the unsent orders fit a customer-facing product. The other four are SuperCat engineering work.

Our own counts added two more alerts the board didn't list: rejected files nobody fixed, and order email nobody receives.

## What I built for onboarding

Four internal tools, used on real client work:

- **File checking.** Checks a client's files before they load. It runs end to end on six clients; three were stopped by real problems in their files, and two are waiting on a read-only database login.
- **Settings check.** Reads a customer's Admin settings and flags contradictions, such as order email switched on with nobody to receive it.
- **Support drafting.** Drafts HelpScout replies and never sends. About half the drafts in the latest batches were still wrong, so it stays a personal tool.
- **Call prep.** A brief before each client session.

## How they fold together

The onboarding tools already know what bad data looks like. Their checks become the agent's detection rules; the settings check's "order email with no recipient" finding becomes one of the three alerts. The file checker becomes the engine behind the $1,500 Data Assessment we already sell. Support drafting and call prep stay my own tools and are not part of the product.

One foundation serves both sides: SuperCat uses it internally, and customers buy the alerts. We build it once.

It copies Felix's standard and builds in two of Felix's lessons from day one: two approvers, and usefulness tested early.

## What I've done on the data ops agent

**Measured the problem across all 260 accounts on the platform, then recounted it on our 94 active customers**, read-only. Every number below is active customers only; 58 of them submitted an order in the last six months.

- 17 active customers send orders straight to their ERP. 36 confirmed orders (about $154,000) at 8 of them, and 66 quotes, failed to send and were never resent. Nothing retries a failed send, and the error email fires only after three failures. Unsent is not lost: some may have been keyed in by hand. Not yet confirmed.
- 28 active customers had a whole data file rejected in 90 days. At 5 or more of them, nothing loaded cleanly in the 24 hours after.
- 4 active customers have order email switched on with nobody receiving it, across 1,158 orders in six months.

**Built test cases from real failures at active customers.** Each pairs a failure the agent must flag with a normal case it must stay quiet on. All 45 checks pass.

**Measured today's warnings.** Across 7 real failures, existing warnings caught 2 before the customer noticed, both by email to the customer's own staff. The agent has to beat that.

**Wrote down the rules the agent works under.** Its job, what it may never say (another customer's data, staff names), and that a check it could not run is reported as not checked, never as a pass.

**Checked a possible duplicate-order problem.** Most repeats are the August incident or reps editing an old order, which the system allows on purpose. Since the August fix, 91 orders at 5 customers reached the ERP twice with the same total and customer; whether their ERP made two orders is not visible to us.

Nothing is in the Agent Factory repo yet. All of it is in a private repo, ready to move into the Agent Factory.

## Why you should see it now

- The groundwork is finished, and every next step needs someone besides me: a read-only database login from Brent, technical sign-off from Kevin, commercial sign-off from you.
- The board asked for this, and the numbers now come from every account, not a handful of tickets.
- Felix's lesson: settle approvers and price before building, not after.
- You, Kevin and Brent have not yet agreed to the plan, and it should not move further without that.

## Where this goes

The first product is three read-only alerts to the customer's admin:

1. An order that failed to send and nobody resent within 24 hours.
2. A data file rejected whole, with no clean file 24 hours later.
3. Order email switched on with nobody receiving it.

The order of work:

1. Detection rules running on the test cases, with a record of every check.
2. The three alerts as an Admin page and a daily email, with one partner customer chosen from the data. It counts as working when that admin gets a true alert on their own account, sees at most one false alert in 14 days, and says it saved them a check.
3. Package and price it, proven at a second partner.
4. Catalog work (checking uploads, mapping columns) once customers run their own uploads. Until then it stays the paid Data Assessment.
5. Later, possibly: Felix and this agent become one assistant covering sales and data. A direction, not a plan.

## Where you come in

- **Price tier.** The board leans T3. T2 makes sense if customers treat order tracking as standard. The order alert applies to 17 of the 58 active customers who order; the email alert to 4.
- **Sign-off before anything enters the Agent Factory repo.** I suggest Kevin for technical and you for commercial.
