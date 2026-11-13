"""The path gate (PATH.md section 4; plan/LOCKED.md item 8): a task note must say what on the path it serves and who
reads each output it changes.

Checks three things and exits 1 on any failure:
1. PATH.md marks exactly one step as **NOW**.
2. Every task note (plan/tasks/*.md) has a "**Serves**" block with all five fields filled: Path step, Skill or job,
   Harness gap, Wedge, Board case or account.
3. Every task note has a "**Who reads it**" table: one row per output the task creates or changes, each naming the
   output, its reader and the charter line that allows it (LOCKED.md item 8). A row with an empty cell, a reader
   outside the charter's readers, or no rows at all is refused.

Run from anywhere: python3 -I agents/data_ops/plan/check_path.py
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FIELDS = ["Path step", "Skill or job", "Harness gap", "Wedge", "Board case or account"]
# The charter's readers ("Who reads what, and how it sounds"), plus the sessions that read docs and prompts. A client
# card names Kylor: today it is a design only he reads (CHARTER.md: "Every client card goes through Kylor").
READERS = ("run record", "support", "kylor", "sessions", "private page")


def who_reads_problems(note: str) -> list[str]:
    m = re.search(r"\*\*Who reads it\*\*[^\n]*\n(.*?)(?:\n\s*\n|\Z)", note, flags=re.S)
    if not m:
        return ['no "**Who reads it**" table (plan/LOCKED.md item 8)']
    rows = [r for r in m.group(1).splitlines() if r.strip().startswith("|")]
    body = [r for r in rows[2:]] if len(rows) >= 2 and re.match(r"^\|\s*:?-", rows[1]) else []
    if not body:
        return ['"**Who reads it**" has no table rows (header, separator, then one row per output)']
    out = []
    for r in body:
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        if len(cells) < 3 or not all(cells[:3]):
            out.append(f'"Who reads it" row needs output, reader and charter line: {r.strip()[:80]}')
            continue
        if not any(x in cells[1].lower() for x in READERS):
            out.append(f'"Who reads it" reader is not one the charter allows ({", ".join(READERS)}): {cells[1][:60]}')
    return out


def main() -> int:
    problems = []
    path = (ROOT / "PATH.md").read_text(encoding="utf-8")
    now = len(re.findall(r"\*\*NOW\*\*", path))
    if now != 1:
        problems.append(f"PATH.md marks {now} steps as **NOW**; it must mark exactly one")

    # LOCKED 51: the NOW task note names its north-star stage (CHARTER.md "Where this is going"), so a session that
    # works one card without moving a client's import account is caught before it starts.
    nowrow = next((ln for ln in path.splitlines() if "**NOW**" in ln), "")
    m_note = re.search(r"plan/tasks/([A-Z_]+\.md)", nowrow)
    if not m_note:
        problems.append("the NOW row in PATH.md names no task note (plan/tasks/<NAME>.md)")
    else:
        now_note = (HERE / "tasks" / m_note.group(1))
        stage = re.search(r"North star stage:\s*(1\.0|2\.0a|2\.0b|3\.0)\b[^\n]*", now_note.read_text(encoding="utf-8")) \
            if now_note.exists() else None
        if not stage:
            problems.append(f"{m_note.group(1)} (the NOW note) has no \"North star stage: 1.0|2.0a|2.0b|3.0 ...\" line (LOCKED 51)")

    notes = sorted((HERE / "tasks").glob("*.md"))
    for path_ in notes:
        note = path_.read_text(encoding="utf-8")
        name = path_.relative_to(ROOT)
        m = re.search(r"\*\*Serves\*\*(.*?)(?:\n\s*\n)", note, flags=re.S)
        if not m:
            problems.append(f'{name} has no "**Serves**" block (PATH.md section 4)')
        else:
            block = m.group(1)
            for f in FIELDS:
                if not re.search(rf"{re.escape(f)}:\s*(\S.*)", block):
                    problems.append(f'{name}: Serves block is missing "{f}:" or leaves it empty')
        problems += [f"{name}: {p}" for p in who_reads_problems(note)]

    if problems:
        print("PATH GATE: FAIL")
        for p in problems:
            print(" -", p)
        return 1
    print(f"PATH GATE: PASS (one NOW step; {len(notes)} task notes, each with a full Serves block and a Who reads it "
          f"table)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
