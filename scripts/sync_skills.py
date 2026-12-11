#!/usr/bin/env python3
"""Keep .claude/skills/ an exact copy of skills/.

skills/ is the one source to edit. .claude/skills/ is the project-local install
Claude Code reads when you open this repo, and is generated from skills/.

    python3 scripts/sync_skills.py          # copy skills/ over .claude/skills/
    python3 scripts/sync_skills.py --check  # report drift, exit 1 if any
"""
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills"
DST = ROOT / ".claude" / "skills"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
SKIP = {"__pycache__", ".DS_Store"}


def files(base):
    if not base.is_dir():
        return set()
    return {
        p.relative_to(base)
        for p in base.rglob("*")
        if p.is_file() and not SKIP.intersection(p.parts) and p.suffix != ".pyc"
    }


def drift():
    src, dst = files(SRC), files(DST)
    out = [f"missing from .claude/skills: {p}" for p in sorted(src - dst)]
    out += [f"extra in .claude/skills: {p}" for p in sorted(dst - src)]
    out += [
        f"differs: {p}"
        for p in sorted(src & dst)
        if not filecmp.cmp(SRC / p, DST / p, shallow=False)
    ]
    return out


def main():
    if "--check" in sys.argv[1:]:
        problems = drift()
        for line in problems:
            print(line)
        if problems:
            print("Run: python3 scripts/sync_skills.py")
            return 1
        print("skills/ and .claude/skills/ match.")
        return 0
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=IGNORE)
    print(f"Synced {len(files(SRC))} files from skills/ to .claude/skills/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
