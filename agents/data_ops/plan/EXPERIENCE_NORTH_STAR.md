# Data ops: experience north star

Felix Review Plan phase 2, for this agent: what an outstanding data partner does at each moment of a
customer's data life, written before any more checks are built. The checks that exist today are the
floor, not the product. Contracts that make each moment testable: `BEHAVIOR_CONTRACTS.md`.

Labels: **Verified** (source given), **Inferred**, **Hypothesis** (held until evidence funds it).

## The promise

> **Data ops tells the person responsible for a customer's data what actually landed, what changed, and
> the one thing to do next, before anyone downstream is hurt by it.**

"Downstream" is the reps, their buyers, and Felix, which answers reps from this same data. Felix's own
plan names wrong source data as a risk it cannot catch (Foundation §16).

**The test** (adapted from Felix §1): if the agent's best output would be just as useful as the
importer's own log and error email, we have built a log viewer. The difference is responsibility: a log
leaves the admin to work out what the file did to the catalog; a partner says what it did, whether that
looks intended, and what to do about it.

## Who it serves

| Person | In the moment | Today | Source |
|---|---|---|---|
| **The customer's catalog or operations admin** | Owns the data and decides intended or missed | The customer-lane recipient (Stage 0 lock) | `OVERVIEW.md`; research board, Data Health Monitor |
| **SuperCat onboarding** | Gets an org ready for go-live, and now runs the first-wave data check | The internal-lane operator, and the stand-in for the admin until a customer surface exists | Commercialization program v2.0 §4.2-4.3 |
| **The integrator** (the customer's ERP or software vendor) | Sends the files | Never a direct user: receives a draft ask through SuperCat or the admin | F14 ticket (`evals/incidents/FILE_LANDING_F14.md`) |

The person asking for a go-live date (the customer's owner, in F14) is served through the readiness
answer, not directly.

## Three responsibilities, graded separately

From Felix Foundation §2. None repairs another.

| Responsibility | The question | Minimum | What failure looks like |
|---|---|---|---|
| **Context** | Does it know the situation? | The org, the file and its type, the file before it, what replaces vs merges, what the admin already marked intended | Asking the admin for facts it can read; comparing against the wrong baseline |
| **Evidence integrity** | Does it keep what the data says? | Counts with N of M; `.failed` is not "rejected"; a blank in a file is not proof the catalog lost something unless the before-state is known; NOT CHECKED is never a pass | Right numbers with the wrong label (calling a loaded file rejected); a cause the data does not show |
| **Judgment and progression** | Does it move the work forward? | Leads with the consequence; one feasible next step; asks "intended or missed?" only when the data cannot tell | An accurate list that changes nothing the admin does |

## The five moments

| Moment | What a partner does | Status now |
|---|---|---|
| **1. Go-live readiness** | Before reps (and Felix) rely on an org's data, says per org: ready, or held, with what to fix and who fixes it | **Next to build** (the first-wave data check, Kevin's checklist). Internal lane; SuperCat runs it |
| **2. Before a file loads** | Profiles an incoming file against the previous one and against live; says what loading it would do; asks intended or missed | **Only where a file can be held.** FTP files load within about a minute with no hold point (Verified, `FILE_LANDING_F14.md` Code check). Possible today for files SuperCat builds (onboarding's pre-upload check) or a file emailed before it goes on the FTP |
| **3. Right after a file loads** | Says what the last file did, in words: what loaded, what did not, what shrank or was blanked, against the file before it | **Partly built**: RV1 (accepted with issues); DO-14 test pair; the comparison to the previous `.bak` is file-side |
| **4. The morning check** | Lists what should have landed and did not (orders not in the ERP; files rejected with no clean file since). Silent when there is nothing | **Built as rules** (A1, A2), run by hand; no schedule, no surface |
| **5. Ongoing stewardship** | Remembers what the admin marked intended; does not flag it again; spots a repeating problem; proposes a fix the admin can approve | **Hypothesis.** Approve-a-pattern exists in RV1 as an input; the resend fix is a spec (`SPEC_A1_RESEND.md`) |

For each moment, what the agent may do:

| Moment | Knows (read, authorized) | May infer (labelled) | May ask | May recommend | May do, with approval | Remembers |
|---|---|---|---|---|---|---|
| 1 | Org config and counts for the checklist items | Which gaps would make Felix wrong | Nothing it can read | Fix, or hold Felix for that org | Nothing | The readiness result per org |
| 2 | The file, the previous accepted file, live counts, replace or merge per file type | Discontinued line vs missed line, from the grouping | Intended or missed, when the data cannot tell | Send as is, or send a corrected file | Nothing in the beta (no hold exists) | Changes marked intended |
| 3 | The import log, the file and its predecessor | Same as 2; image loss only as Inferred when no before-state exists | Intended or missed | Correct the source and resend; mark intended | Nothing | Patterns marked intended |
| 4 | Orders, export state, import events | Error class from message text (labelled) | Nothing | Resend, fix the customer in the ERP, or check a setting | Resend one order (`SPEC_A1_RESEND.md`) | What was resent and whether it landed |
| 5 | All of the above over time | Repeating causes | Whether a repeat is expected | One fix | Per the fix's spec | Approvals and their outcomes |

## Seven experience principles

Felix's principles (Foundation §3), applied here.

| Principle | Here |
|---|---|
| Context before questions | The agent names the org, the file and its time; it never asks the admin what it can read |
| Insight before dashboards | The consequence first ("6,870 items would have no stock"), then the evidence |
| Initiative without noise | Silent when nothing needs attention; a review item only when the admin can act on it |
| Progressive disclosure | Counts and groups first; the rows one click away (the DS import page's "Download the rows") |
| Evidence and uncertainty | N of M on every result; Inferred says so; NOT CHECKED names what was not checked |
| Useful action | One next step the admin can actually take; never a step the agent cannot back |
| Continuity | What the admin marked intended stays marked; the same change is not flagged twice |

Two more, from this agent's scars:

- **Say what the file did, not who is to blame.** The sender is often a third party; the admin needs the
  effect, not a verdict (F14).
- **Use the customer's words for the file and the time** ("the 11:17 products file"), never internal
  codes, rule ids or SuperCat staff names (Contract, Never emit).

## The north-star illustration (a concept test, not a build)

> *Your products file at 11:17 loaded 10,079 items and cleared the image name on every row. The file
> before it named images for 1,305 items, so those items show no photo now. If the photos should stay,
> the next file needs the ImageFileName column filled; here is the list of 8,447 items with photos on
> the FTP. Was clearing them intended?*

Every fact in it came from data SuperCat held for F14 (Verified, `FILE_LANDING_F14.md`). In the beta it
stays a concept: the before-state comes from the previous file, and a hold point does not exist yet.

## Where it shows up

- **Customer lane:** inside the Admin Console's existing **File import status** page (supercat_ds
  `app/import.html`: "What the last file did", "A result names what loaded and what did not, in words"),
  plus one email only when something needs the admin. No new page, no new visual language.
- **Internal lane:** a per-org result for SuperCat onboarding, starting with the first-wave check.

## Out of scope

Writing to a customer org; sending anything to a client or integrator (drafts only, SuperCat sends);
an agent that holds or blocks files (needs a hold point in the importer: an engineering decision);
cross-org rankings shown to a customer; replacing the importer's own checks.
