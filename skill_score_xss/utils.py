from __future__ import annotations

import re
from pathlib import Path


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def find_skill_file(path: Path) -> tuple[Path | None, bool]:
    canonical = path / "SKILL.md"
    if canonical.exists():
        return canonical, False
    lowercase = path / "skill.md"
    if lowercase.exists():
        return lowercase, True
    return None, False


def relative_to_root(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def grade_for_score(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def extract_field(markdown: str, field: str) -> str:
    pattern = re.compile(rf"^\s*{re.escape(field)}\s*:\s*(.+?)\s*$", re.MULTILINE)
    match = pattern.search(markdown)
    if not match:
        return ""
    return match.group(1).strip().strip('"').strip("'")


def clamp_score(score: int) -> int:
    return max(0, min(100, score))
