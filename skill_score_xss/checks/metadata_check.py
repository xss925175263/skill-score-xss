from __future__ import annotations

import re
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import extract_field, read_text, relative_to_root

NAME_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")


def check_metadata(node: SkillNode, root_path: Path) -> list[Issue]:
    issues: list[Issue] = []
    if not node.skill_file:
        return [
            Issue(
                id="META_SKILL_MISSING",
                source="metadata_check",
                feature="文件结构规范",
                severity="blocker",
                path=node.relative_path,
                message="缺少 SKILL.md。",
                suggestion="在 Skill 根目录新增 SKILL.md。",
            )
        ]

    content = read_text(node.skill_file)
    rel_file = relative_to_root(node.skill_file, root_path)
    name = extract_field(content, "name")
    description = extract_field(content, "description")

    if not name:
        issues.append(
            Issue(
                id="META_NAME_MISSING",
                source="metadata_check",
                feature="目标清晰",
                severity="blocker",
                path=rel_file,
                message="缺少 name 字段。",
                suggestion="在 SKILL.md 元数据中添加 name。",
            )
        )
    elif not NAME_PATTERN.match(name):
        issues.append(
            Issue(
                id="META_NAME_INVALID",
                source="metadata_check",
                feature="目标清晰",
                severity="blocker",
                path=rel_file,
                evidence=name,
                message="name 格式不合法。",
                suggestion="name 仅允许小写字母、数字和连字符，且不能以连字符开头或结尾。",
            )
        )
    elif name != node.path.name:
        issues.append(
            Issue(
                id="META_NAME_FOLDER_MISMATCH",
                source="metadata_check",
                feature="目标清晰",
                severity="major",
                path=rel_file,
                evidence=f"name={name}, folder={node.path.name}",
                message="name 与所在文件夹名不一致。",
                suggestion="保持 name 与 Skill 文件夹名一致。",
            )
        )

    if not description:
        issues.append(
            Issue(
                id="META_DESCRIPTION_MISSING",
                source="metadata_check",
                feature="目标清晰",
                severity="blocker",
                path=rel_file,
                message="缺少 description 字段。",
                suggestion="添加描述 Skill 做什么以及何时使用的 description。",
            )
        )
    elif len(description) > 1024:
        issues.append(
            Issue(
                id="META_DESCRIPTION_TOO_LONG",
                source="metadata_check",
                feature="内容精炼",
                severity="major",
                path=rel_file,
                message="description 超过 1024 字符。",
                suggestion="压缩 description，仅保留 What 和 When。",
            )
        )

    for field_name in ("version", "stability", "owner", "created"):
        if not extract_field(content, field_name):
            issues.append(
                Issue(
                    id=f"META_{field_name.upper()}_MISSING",
                    source="metadata_check",
                    feature="文件结构规范",
                    severity="warning",
                    path=rel_file,
                    message=f"缺少可选 metadata 字段 {field_name}。",
                    suggestion=f"如用于生产评估，建议补充 {field_name}。",
                )
            )

    return issues
