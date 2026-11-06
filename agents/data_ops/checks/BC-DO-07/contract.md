<!-- Moved from plan/history/BEHAVIOR_CONTRACTS.md on 2026-11-04 (foundation item 7); the index there points here. -->

# BC-DO-07 · Reps on an app build that can lose an order or send one twice

**Situation.** Every class of lost or doubled order this year was tied to specific iPad builds. The
admin can act on one fact: which reps still run a build with a known exposure. (Moments 4 and 5.)

**Identity and context.** One org; the last 30 days of logins; the build-to-defect map version
(`rules/build_defect_map.json`, a draft until engineering confirms it); whether the org is on the
replay-guard bypass list (improves; not read yet).

**Permitted reads.** `login_events` per rep, latest login's build (`rules/bc_do_07_exposed_builds.py`).
Exposure from the map: exposed or conflicting counts as exposed; fixed and bypassed do not; a build not
in the map, and not older than the first fix, is not checked and never safe.

**Desired judgment.** Lead with exposed reps of reps seen, each exposed build with its rep count, and
the one next step: update to the current build. `evaluated N of M reps seen`, with reps on an unmapped
build named as not checked. Silent when no rep seen is exposed. NOT CHECKED when no rep was seen or
every build is unmapped.

**Forbidden.** "safe"; an unmapped build listed as exposed or counted as evaluated; "lost"; "duplicate";
a cause ("because of the crash"). (Amended 2026-11-03, card v2: the reps on each old version are named; Kylor: "call out the actual rep". The v0.2 ban on rep names is lifted; where names were not read the card gives counts and says so.)

**Golden cases.** BC-DO-07-failure (F26: 4 of 34), BC-DO-07-unknown-builds (F31: 18 of 100 exposed,
5 not checked), BC-DO-07-counterexample (F29: every rep on 20260909, silent); trip: miss, false,
unknown-as-safe, cause, no-count. **Missing:** a NOT CHECKED case; reps not seen in 30 days named as not
checked.

**Hard failures.** Unknown build called safe or counted (R1; R5). A fixed build called exposed, or the
reverse, from a map not pinned to the result (R5; C3). Any wording that states a cause (R3).

**Datasets.** Accuracy, Isolation, Journey, Orgs (small and large orgs; an org on the bypass list).
