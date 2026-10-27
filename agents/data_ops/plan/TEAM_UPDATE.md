# Data ops agent: where it stands

**The idea.** An assistant in the Admin Console that checks whether the data a customer sent actually landed, tells their admin in plain sentences, and, when something fell through, proposes the fix. The admin clicks yes, the assistant does it, then checks that it worked. Felix helps reps sell. This one keeps the data Felix and the reps rely on true.

**What it watches first**, all from the customer's own data:
- **Orders that did not reach the ERP.** Across our active customers, 36 confirmed orders (about $154,000) at 8 customers failed to send and were never resent. Nothing retries them, and the error email only fires after three failures. Some may have been keyed in by hand; we are asking.
- **A data file rejected whole**, with no good file after it. 28 active customers had one in the last 90 days. At least 5 had no clean import of any kind in the 24 hours that followed. Most clear within a day; the slow ones are the problem.
- **Accepted files with rows refused inside them.** One customer's files lost 50 customer rows and 73 product rows in 30 days, with a "file accepted" message each time.

Order email switched on with nobody receiving it is real but narrow: 4 active customers. It moves to our internal go-live check.

**What changed in the plan.**
- It is no longer a report that says "good luck." The agent observes, proposes a fix, the person whose data it is approves, it acts, and it verifies. For now that person is me; later it is the customer's admin.
- **First fix:** resend a stuck order on approval, through the resend action that already exists. For NetSuite a second send is safe, because the order carries its own id and is skipped if present. For other ERPs we propose one order at a time with a duplicate warning.
- **Next capability: file landing.** When an integrator sends a file, the agent compares it with what is live and says what loading it would do ("this would replace your 170 collections with 28"), then drafts the exact reply to the sender. The first design case is a live onboarding ticket where an integrator's files have been the blocker for weeks.
- One agent, two jobs: watching after go-live, and getting data in right.

**What exists.** Four read-only checks with fixed sentences, each saying how many records it looked at. A test set with right answers and wrong answers (52 of 52 pass). A first run on two real customers. Two one-page specs: the resend and the file landing. No customer has seen an alert yet.

**What I need.** Two access items: a read-only database credential and a deploy path for the scheduled job. One fact the code cannot answer: whether a file in the FTP folder loads the moment it arrives, because that decides whether we can warn before the load or only after.

**Your feedback, please.** On the direction (fix with approval, file landing next), on whether order recovery and file landing are the right first two fixes, and on price. I am building this as far as I can and will show it working.
