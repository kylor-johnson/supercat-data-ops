"""The path gate (PATH.md section 4): a task note must say what on the path it serves.

Checks two things and exits 1 on either failure:
1. PATH.md marks exactly one step as **NOW**.
2. plan/NEXT_SESSION_PROMPT.md has a "**Serves**" block with all five fields filled:
   Path step, Skill or job, Harness gap, Wedge, Board case or account.

Run from anywhere: python3 -I agents/data_ops/plan/check_path.py
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FIELDS = ["Path step", "Skill or job", "Harness gap", "Wedge", "Board case or account"]


def main() -> int:
    problems = []
    path = (ROOT / "PATH.md").read_text(encoding="utf-8")
    now = len(re.findall(r"\*\*NOW\*\*", path))
    if now != 1:
        problems.append(f"PATH.md marks {now} steps as **NOW**; it must mark exactly one")

    note = (HERE / "NEXT_SESSION_PROMPT.md").read_text(encoding="utf-8")
    m = re.search(r"\*\*Serves\*\*(.*?)(?:\n\s*\n)", note, flags=re.S)
    if not m:
        problems.append('NEXT_SESSION_PROMPT.md has no "**Serves**" block (PATH.md section 4)')
    else:
        block = m.group(1)
        for f in FIELDS:
            hit = re.search(rf"{re.escape(f)}:\s*(\S.*)", block)
            if not hit:
                problems.append(f'Serves block is missing "{f}:" or leaves it empty')

    if problems:
        print("PATH GATE: FAIL")
        for p in problems:
            print(" -", p)
        return 1
    print("PATH GATE: PASS (one NOW step; the task note's Serves block names all five)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
