# Data Ops Agent

The data ops agent tells a customer's admin, each morning, whether the data
they sent actually landed. It reads that customer's own SuperCat data. When it
cannot check something, it says NOT CHECKED. It never reports a pass for a
check that did not run.

Authority: this file governs identity, the lock and the two objectives.
[`CONTRACT.md`](CONTRACT.md) governs lane, never-emit, decline, honest-empty
and human steps. This split copies Felix's authority order
(`agents/sales_assistant/CANON.md:14-23`).

## Sources and how they are cited

- Felix files: `agent-factory` at `762c84c` (origin/main), paths under
  `agents/sales_assistant/` unless stated.
- Brief: "Data Ops Agent: Final Brief and Execution Plan",
  https://claude.ai/artifact/XEYKKSpqtiEn2a34M63mFR. It is a Claude Doc with no
  line numbers. It is cited by section and row, for example "brief §4a, Buyer".
- Rails: `supercat_server` at `69181e6` (master).

## Stage 0 lock

The eight slots come from `standards/market_facing_agents.md:166-173`. Each
lock is brief §4a, the row of the same name.

| Slot | Lock |
|---|---|
| **Buyer** | The manufacturer's operations, catalog or systems lead; T2 and T3 first. |
| **Recipient** | That admin, on their own instance, in the Admin Console. |
| **Moment** | The morning after something should have landed. |
| **Input authority** | The tenant's own Postgres: orders, import events, export and push state, organization configuration. Source files only once a customer operates uploads. |
| **Never emit** | SuperCat staff names; other tenants; rule or query ids; a pass from a check that did not run; a cause the data does not show. |
| **Decline** | Live state not queried; zero denominator; push not configured; two competing feeds with neither declared. Say what was not checked and stop. |
| **Surface** | One Admin page and one daily email. Not the iPad, not a CEO report, not Slack to Kylor. |
| **No-gos** | Building inside Felix's chat; auto-resubmit, auto-void or auto-import; Windmill or eve as the customer runtime; selling the hand-patching; HelpScout or meeting prep as jobs of this agent. |

If a later job differs from this lock on two or more slots, it is a new agent
folder (`standards/market_facing_agents.md:175`; brief §4a, note under the
table).

## Two objectives

From brief §4a, "Two objectives". The shape (two objectives in one identity)
copies Felix (`OVERVIEW.md:32-36`).

- **A — Land the truth.** The next file or feed into this org is the right one,
  and every stored reference resolves.
- **B — Keep it from rotting.** Something sent that did not land as believed is
  named to the admin before a rep or buyer finds it.

The three first alerts serve objective B first. Profile, Gate, Map and Accept
serve objective A. They are later layers of this same agent, not a second
agent (brief §4a, "Two objectives").

## The first product: three alerts

All read-only on existing columns (brief §4b). Each states "evaluated N of M".
Each says NOT CHECKED when it cannot check.

| ID | Alert | Rule (brief §4b) |
|---|---|---|
| **A1** | Push failed once, not resent | An order submitted in a push-type org, with a failed push, still unexported after 24 hours. Excludes quotes, hold-for-confirmation orders, blank export types and pull orgs. |
| **A2** | Rejected file, no recovery | A whole-file fatal import of a file type, with no clean import of that type in the next 24 hours. Reads the serialized `import_events.data` column (`app/models/import_event.rb:13`). |
| **A3** | Order email with no recipient | `send_order_email_on_submit` is on (for web orders, the mobile site flag `send_confirmation_email_to_order_email_recipient`, `app/models/order_builder.rb:38`), and neither the organization nor any user group has a recipient (`app/models/order_builder.rb:186-191`). |

## Scope boundary

Word for word from brief §4a, "Scope boundary":

> This is a data ops agent for the whole data lifecycle: getting a customer's data onto the platform (from raw files now, later from a website or an ERP), connecting the ERP feed, and keeping landed data trustworthy after go-live. It is not a bug tracker, a feature backlog or a Jira triage tool. Incidents and tickets are evidence for test cases and alert rules, never backlog items for the agent. Product features (pricing logic, variants, territory rules, quote-to-order) and bug fixes belong to product and engineering; the agent detects when their effects show up in data and nothing more. A platform-wide failure (the September importer incident hit 36 orgs) is an internal alert, never a customer alert.

## Where it runs

- **Runtime: Rails (`supercat_server`).** Brief §4e, "Rails for the hosted
  jobs". Same split as Felix (`OVERVIEW.md:125-128`;
  `standards/market_facing_agents.md:386-390`).
- **Rules, test cases and release records: `agent-factory`.** Brief §4e,
  "Agent Factory for rules, fixtures, golden sets, release records".
- Not Windmill and not eve as the customer runtime (brief §4a, No-gos;
  brief §4e).
- v0 reads app Postgres only. No warehouse (brief §4f, Adapt, "store
  separation").
- Rails owner: Rails owner (Kevin or Brent, open). See brief §8, D10.

## Lines I am unsure of

<!-- Left empty for Kylor. -->
