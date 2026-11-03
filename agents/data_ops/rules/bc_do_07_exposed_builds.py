"""BC-DO-07 · Reps on an app build that can lose or duplicate orders. Meaning lines: RULES.md."""

from __future__ import annotations

import json
from pathlib import Path

from common import ALERT, NOT_CHECKED, NOTHING, Result, card, check_banned, fill, plural, template

RULE_ID = "OT7"
VERSION = "0.2"
CONTRACT = "BC-DO-07"
QUESTION = "Are my reps on an app build that can lose or duplicate orders?"
WINDOW_DAYS = 30

MAP_PATH = Path(__file__).resolve().parent / "build_defect_map.json"
MAP = json.loads(MAP_PATH.read_text(encoding="utf-8"))

# The live read, one org per run. Bind :org_id. One row per rep (user) with a login in the window;
# the build is the one on the rep's latest login. A rep on several devices may run another build on
# the others (devices > 1 is carried as a fact, not checked).
LIVE_SQL = f"""
SELECT user_id, max(created_at) AS last_login,
       (array_agg(ipad_release ORDER BY created_at DESC))[1] AS latest_build,
       count(*) AS logins, count(DISTINCT device_id) AS devices
FROM login_events
WHERE organization_id = :org_id AND created_at >= now() - interval '{WINDOW_DAYS} days'
GROUP BY user_id ORDER BY last_login DESC LIMIT 500
"""


def exposure(build) -> tuple[str, list[str]]:
    """('exposed' | 'ok' | 'unknown', classes). Unknown is never safe (BUILD_DEFECT_MAP.md)."""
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


def evaluate(fx: dict) -> Result:
    reps = fx["reps"]
    days = fx.get("window_days", WINDOW_DAYS)
    total = len(reps)
    facts: dict = {"window": {"days": days}, "builds": {"current": MAP["current_build"]},
                   "map_version": MAP["version"], "reps": {"total": total, "unknown_note": ""}}
    T = lambda name: template(CONTRACT, name)  # noqa: E731
    F = lambda name: fill(T(name), facts)[0]  # noqa: E731

    if total == 0:
        answer = card("not_checked", F("headline_no_logins"), [T("body_no_logins")], checked=F("checked_no_logins"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, 0, answer, [f"map {MAP['version']}"])

    exposed: list[dict] = []
    unknown = 0
    per_build: dict[str, int] = {}
    for rep in reps:
        state, classes = exposure(rep.get("latest_build"))
        if state == "unknown":
            unknown += 1
        elif state == "exposed":
            exposed.append({**rep, "classes": classes})
            per_build[rep["latest_build"]] = per_build.get(rep["latest_build"], 0) + 1
    checked = total - unknown
    facts["reps"].update({"exposed": len(exposed), "unknown": unknown, "checked": checked,
                          "fine": checked - len(exposed), "is": plural(len(exposed), "is", "are"),
                          "them": plural(len(exposed), "that rep", "these reps"),
                          "unknown_noun": plural(unknown, "rep is", "reps are"), "unknown_was": plural(unknown, "was", "were")})
    if unknown:
        facts["reps"]["unknown_note"] = " " + F("unknown_note")

    items = [{"rep": r["id"], "build": r["latest_build"], "classes": r["classes"], "last_login": r["last_login"],
              "devices": r.get("devices")} for r in exposed]
    base_facts = [f"map {MAP['version']}", f"exposed {len(exposed)}, unknown {unknown}, checked {checked} of {total}"]

    if checked == 0:
        answer = card("not_checked", F("headline_all_unknown"), [T("body_all_unknown")], checked=F("checked_all_unknown"))
        return Result(RULE_ID, VERSION, NOT_CHECKED, 0, total, answer, base_facts, items)

    if not exposed:
        answer = card("nothing", T("headline_nothing"), [F("body_nothing")], checked=F("checked"))
    else:
        ordered = sorted(per_build.items(), key=lambda kv: (-kv[1], kv[0]))
        facts["builds"]["exposed_list"] = ", ".join(f"{n} on build {b}" for b, n in ordered)
        facts["builds"]["that"] = plural(len(per_build), "That version", "These versions")
        steps = [fill(x, facts)[0] for x in T("steps_alert")]
        tail = [F("else_fine")] if facts["reps"]["fine"] else []
        answer = card("alert", F("headline_alert"), [F("body_alert")], steps, tail=tail, checked=F("checked"))
    outcome = ALERT if exposed else NOTHING
    hits = check_banned(answer, CONTRACT)
    if hits:
        raise ValueError(f"banned claim in {CONTRACT} card: {hits}")
    return Result(RULE_ID, VERSION, outcome, checked, total, answer, base_facts, items)
