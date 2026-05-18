from __future__ import annotations

import re
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import read_text, relative_to_root

PATH_PATTERN = re.compile(
    r"(?P<path>(?:\.{0,2}/)?(?:scripts|assets|references|tests?|reference)/[A-Za-z0-9._/\-]+)"
)


def check_paths(node: SkillNode, root_path: Path) -> list[Issue]:
    if not node.skill_file:
        return []
    content = read_text(node.skill_file)
    rel_file = relative_to_root(node.skill_file, root_path)
    issues: list[Issue] = []

    for match in PATH_PATTERN.finditer(content):
        raw_path = match.group("path")
        if raw_path.startswith("reference/"):
            issues.append(
                Issue(
                    id="PATH_REFERENCE_DIR",
                    source="path_check",
                    feature="文件结构规范",
                    severity="warning",
                    path=rel_file,
                    evidence=raw_path,
                    message="发现 reference/ 路径，标准子 Skill 目录应为 references/。",
                    suggestion="将 reference/ 改为 references/。",
                )
            )
            continue

        resolved = (node.path / raw_path).resolve()
        try:
            resolved.relative_to(node.path.resolve())
        except ValueError:
            issues.append(
                Issue(
                    id="PATH_ESCAPE",
                    source="path_check",
                    feature="安全可控",
                    severity="blocker",
                    path=rel_file,
                    evidence=raw_path,
                    message="引用路径逃逸出当前 Skill 目录。",
                    suggestion="使用当前 Skill 目录内的相对路径。",
                )
            )
            continue

        if len(Path(raw_path).parts) > 4:
            issues.append(
                Issue(
                    id="PATH_TOO_DEEP",
                    source="path_check",
                    feature="文件结构规范",
                    severity="minor",
                    path=rel_file,
                    evidence=raw_path,
                    message="引用路径层级较深。",
                    suggestion="保持引用路径简短，建议不超过 3 层。",
                )
            )

        if not resolved.exists():
            issues.append(
                Issue(
                    id="PATH_MISSING",
                    source="path_check",
                    feature="文件结构规范",
                    severity="major",
                    path=rel_file,
                    evidence=raw_path,
                    message="SKILL.md 引用了不存在的路径。",
                    suggestion="修正路径或补齐被引用文件。",
                )
            )

    return issues
