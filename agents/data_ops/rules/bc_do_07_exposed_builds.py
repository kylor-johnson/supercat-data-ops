"""BC-DO-07 · Reps on an app build that can lose or duplicate orders. Meaning lines: RULES.md."""

from __future__ import annotations

import json
from pathlib import Path

from common import ALERT, NOT_CHECKED, NOTHING, Result, card2, check_banned, fill, internal_note, plural, template

RULE_ID = "OT7"
VERSION = "0.4"
CONTRACT = "BC-DO-07"
QUESTION = "Are my reps on an app build that can lose or duplicate orders?"
WINDOW_DAYS = 30

MAP_PATH = Path(__file__).resolve().parent / "build_defect_map.json"
MAP = json.loads(MAP_PATH.read_text(encoding="utf-8"))

# The live read, one org per run. Bind :org_id. One row per rep (user) with a login in the window;
# the build is the one on the rep's latest login. A rep on several devices may run another build on
# the others (devices > 1 is carried as a fact, not checked).
#
# v0.3, card v2 (plan/history/CARD_V2.md, Kylor: "call out the actual rep"): the reps on each old version are named (users
# joined to org_users for the org, NAMES_SQL); the admin's step names them. No client decision, so no question and
# no promise. When names were not read, the card gives counts per build and says so; never a partial list.
#
# v0.4 (Kylor 2026-11-03, "why does that matter to the client"): support only. The data gives no client
# consequence yet: F29's four unsaved orders came from a rep on the current build. It returns to the client only
# when tied to a real failure (a rep on an exposed build whose order was not saved).
LIVE_SQL = f"""
SELECT user_id, max(created_at) AS last_login,
       (array_agg(ipad_release ORDER BY created_at DESC))[1] AS latest_build,
       count(*) AS logins, count(DISTINCT device_id) AS devices
FROM login_events
WHERE organization_id = :org_id AND created_at >= now() - interval '{WINDOW_DAYS} days'
GROUP BY user_id ORDER BY last_login DESC LIMIT 500
"""

NAMES_SQL = """
SELECT u.id, u.first_name, u.last_name FROM users u
WHERE u.id = ANY(:user_ids) AND EXISTS (SELECT 1 FROM org_users ou WHERE ou.user_id = u.id AND ou.organization_id = :org_id)
LIMIT 500
"""


def exposure(build) -> tuple[str, list[str]]:
    """('exposed' | 'ok' | 'unknown', classes). Unknown is never safe (plan/history/BUILD_DEFECT_MAP.md)."""
    if not isinstance(build, str) or not build.strip():
        return "unknown", []
    entry = MAP["builds"].get(build)
    if entry is None:
        older = MAP["older_than_first_fix"]
        if build.isdigit() and len(build) == 8 and build < older["below"]:
            entry = older
        else:
            return "unknown", []
    classes = [k for k, v in entry["exposure"].items() if v in ("exposed", "conflicting")]
    return ("exposed" if classes else "ok"), classes


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _name(rep: dict) -> str:
    return " ".join(str(rep.get("name") or "").split())


def evaluate(fx: dict) -> Result:
    reps = fx["reps"]
    days = fx.get("window_days", WINDOW_DAYS)
    total = len(reps)
    facts: dict = {"window": {"days": days}, "builds": {"current": MAP["current_build"]},
                   "map": {"version": MAP["version"]}, "reps": {"total": total, "unknown_note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if total == 0:
        answer = card2("not_checked", F("headline_no_logins"), happened=[T("happened_no_logins")], checked=F("checked_no_logins"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, [f"map {MAP['version']}"])

    exposed: list[dict] = []
    unknown: list[dict] = []
    per_build: dict[str, list[dict]] = {}
    for rep in reps:
        state, classes = exposure(rep.get("latest_build"))
        if state == "unknown":
            unknown.append(rep)
        elif state == "exposed":
            exposed.append({**rep, "classes": classes})
            per_build.setdefault(rep["latest_build"], []).append(rep)
    checked = total - len(unknown)
    named = all(_name(r) for r in exposed + unknown)
    exposed_names = [_name(r) for r in exposed]
    facts["reps"].update({"exposed": len(exposed), "unknown": len(unknown), "checked": checked,
                          "fine": checked - len(exposed), "is": plural(len(exposed), "is", "are"),
                          "them": _and(exposed_names) if named and exposed else plural(len(exposed), "that rep", "these reps"),
                          "them_short": plural(len(exposed), "that rep", "each of them"),
                          "unknown_noun": plural(len(unknown), "rep is", "reps are"), "unknown_plain": plural(len(unknown), "rep", "reps"), "unknown_was": plural(len(unknown), "was", "were")})
    if unknown:
        facts["reps"]["unknown_note"] = " " + F("unknown_note")

    items = [{"rep": r["id"], "build": r["latest_build"], "classes": r["classes"], "last_login": r["last_login"],
              "devices": r.get("devices")} for r in exposed]
    base_facts = [f"map {MAP['version']}", f"exposed {len(exposed)}, unknown {len(unknown)}, checked {checked} of {total}"]

    if checked == 0:
        answer = card2("not_checked", F("headline_all_unknown"), happened=[T("happened_all_unknown")],
                       checked=F("checked_all_unknown"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, total, answer, base_facts, items)

    note = ""
    if not exposed:
        answer = card2("nothing", T("headline_nothing"), happened=[F("happened_nothing")], checked=F("checked"))
    else:
        ordered = sorted(per_build.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        facts["builds"]["that"] = plural(len(per_build), "That version", "These versions")
        found = []
        for b, rs in ordered:
            facts["build"] = {"name": b, "count": len(rs), "noun": plural(len(rs), "rep", "reps"),
                              "names": _and([_name(r) for r in rs]) if named else ""}
            found.append(F("found_build" if named else "found_build_unnamed"))
        tail = []
        if unknown and named:
            facts["reps"]["unknown_names"] = _and([_name(r) for r in unknown])
            tail.append(F("unknown_line"))
        if facts["reps"]["fine"]:
            tail.append(F("else_fine"))
        answer = card2("alert", F("headline_alert"), happened=[F("happened_alert")], found=found,
                       self_serve=[F("step_update"), F("step_check")], tail=tail, checked=F("checked"))
        lines = []
        for b, rs in ordered:
            entry = MAP["builds"].get(b) or MAP["older_than_first_fix"]
            classes = [k for k, v in entry["exposure"].items() if v in ("exposed", "conflicting")]
            lines.append(f"{b} {'/'.join(classes)}")
        facts["map"]["lines"] = "; ".join(lines)
        multi = sum(1 for r in exposed if (r.get("devices") or 1) > 1)
        facts["map"]["multi"] = multi
        note_lines = [F("note_map"), F("note_not_seen")] + ([F("note_devices")] if multi else [])
        if not named:
            note_lines.append("Rep names were not read for this run; the card gives counts only.")
        note = internal_note(CONTRACT, note_lines)
    outcome = ALERT if exposed else NOTHING
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, checked, total, answer, base_facts, items, note,
                  "support" if outcome == ALERT else "client")
