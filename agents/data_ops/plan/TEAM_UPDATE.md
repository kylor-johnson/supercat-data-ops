# Data ops agent: where it stands

**The idea.** An assistant in the Admin Console that checks whether the data a customer sent actually landed, tells their admin in plain sentences, and, when something fell through, proposes the fix. The person whose data it is clicks yes, the assistant does it, then checks that it worked. Felix helps reps sell. This one keeps the data Felix and the reps rely on true.

**What it watches first**, from the customer's own data. All counts are active customers, re-run on 27 Oct.
- **Orders that did not reach the ERP.** 36 confirmed orders (about $151,000) at 8 customers failed to send and were never resent. The oldest is 146 days old. Nothing retries them, and the error email only fires after the third failure. Some may have been keyed in by hand; we are asking.
- **Files rejected whole that stayed broken.** 25 active customers had a whole file rejected in the last 90 days, leaving out the platform incident of 11 to 14 September. Most recover fast. 11 of them had at least one rejection with no clean file of the same type within 24 hours, across 14 file types. One customer's Sales Data file was rejected 69 times over 72 days and never recovered. Another's Products file, 42 times. Another 12 customers always recovered within a day. For 2 customers the log entries were too large to read.
- **Accepted files with rows refused inside them.** One customer's files lost 50 customer rows and 73 product rows in 30 days, with a "file accepted" message each time.

Order email switched on with nobody receiving it is real but narrow: 4 customers. It moves to our internal go-live check.

**What changed in the plan.**
- It is no longer a report that says "good luck." The agent observes, proposes a fix, the person whose data it is approves, it acts, and it verifies. For now that person is me; later it is the customer's admin.
- **First fix: orders.** Resend alone helps few of the 36: 3 clearly (the ERP was unreachable), 4 with a duplicate warning. Most need something fixed first: 18 hit a data refusal such as a customer missing in the ERP or a required field, and 10 returned an unclear error from the ERP. So the proposal for most is "fix this, then resend." Only NetSuite is safe against a double order, and none of the 36 is NetSuite.
- **Next capability: file landing.** When an integrator sends a file, the agent compares it with what is live and says what loading it would do ("this would replace your 170 collections with 28"), then drafts the exact reply to the sender. The first design case is a live onboarding ticket where an integrator's files have been the blocker for weeks.
- One agent, two jobs: watching after go-live, and getting data in right.

**What exists.** Four read-only checks with fixed sentences, each saying how many records it looked at. A test set with right answers and wrong answers (52 of 52 pass). A first run on two real customers. Two one-page specs: the resend and file landing. No customer has seen an alert yet.

**One thing we learned.** Files import automatically: an FTP upload reaches the importer within about a minute, with no hold and no preview. So today the agent can warn only after a file loads. A holding folder for integrators would let it warn before.

**What I need.** Access only: a read-only database credential, a deploy path for the scheduled job, and S3 logs or bucket versioning, so we can see who sent a file and recover an earlier one.

**Your feedback, please.** On the direction (fix with the customer's approval, file landing next), on whether order recovery and file landing are the right first two fixes, on a holding folder for integrator files, and on price. I am building this as far as I can and will show it working.
