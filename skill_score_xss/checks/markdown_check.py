from __future__ import annotations

import re
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import read_text, relative_to_root


def check_markdown(node: SkillNode, root_path: Path) -> list[Issue]:
    if not node.skill_file:
        return []
    content = read_text(node.skill_file)
    rel_file = relative_to_root(node.skill_file, root_path)
    issues: list[Issue] = []
    lines = content.splitlines()

    if len(lines) > 500:
        issues.append(
            Issue(
                id="MD_TOO_LONG",
                source="markdown_check",
                feature="内容精炼",
                severity="minor",
                path=rel_file,
                message="SKILL.md 超过 500 行。",
                suggestion="压缩正文，删除通用背景和重复说明。",
            )
        )

    headings = [(len(match.group(1)), line) for line in lines if (match := re.match(r"^(#{1,6})\s+", line))]
    previous = 0
    for level, line in headings:
        if previous and level > previous + 1:
            issues.append(
                Issue(
                    id="MD_HEADING_JUMP",
                    source="markdown_check",
                    feature="工作流结构化",
                    severity="minor",
                    path=rel_file,
                    evidence=line,
                    message="Markdown 标题层级存在跳级。",
                    suggestion="调整标题层级，避免从低层级直接跳到更深层级。",
                )
            )
            break
        previous = level

    numbered_steps = len(re.findall(r"(?m)^\s*\d+\.\s+", content))
    if numbered_steps < 3:
        issues.append(
            Issue(
                id="MD_WORKFLOW_STEPS_MISSING",
                source="markdown_check",
                feature="工作流结构化",
                severity="major",
                path=rel_file,
                message="未发现足够的编号工作流步骤。",
                suggestion="添加 1. 2. 3. 形式的结构化执行步骤。",
            )
        )

    if not re.search(r"(?i)(error handling|错误处理|错误码|fallback|回退)", content):
        issues.append(
            Issue(
                id="MD_ERROR_HANDLING_MISSING",
                source="markdown_check",
                feature="错误处理明确",
                severity="major",
                path=rel_file,
                message="未发现错误处理或错误码说明。",
                suggestion="添加 Error Handling 章节，说明失败码和回退动作。",
            )
        )

    return issues
