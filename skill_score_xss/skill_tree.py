from __future__ import annotations

from pathlib import Path

from .models import Issue, SkillNode
from .utils import extract_field, find_skill_file, read_text, relative_to_root


def build_skill_tree(
    root_path: Path,
    *,
    include_subskills: bool = True,
    max_depth: int = 3,
    max_subskills: int = 20,
) -> tuple[SkillNode, list[Issue]]:
    issues: list[Issue] = []
    seen: set[Path] = set()
    counter = {"count": 0}
    root_node = _build_node(
        root_path.resolve(),
        root_path.resolve(),
        level=0,
        include_subskills=include_subskills,
        max_depth=max_depth,
        max_subskills=max_subskills,
        seen=seen,
        counter=counter,
        issues=issues,
    )
    return root_node, issues


def flatten_tree(node: SkillNode) -> list[SkillNode]:
    nodes = [node]
    for child in node.children:
        nodes.extend(flatten_tree(child))
    return nodes


def _build_node(
    path: Path,
    root_path: Path,
    *,
    level: int,
    include_subskills: bool,
    max_depth: int,
    max_subskills: int,
    seen: set[Path],
    counter: dict[str, int],
    issues: list[Issue],
) -> SkillNode:
    resolved = path.resolve()
    seen.add(resolved)
    skill_file, lowercase = find_skill_file(resolved)
    name = resolved.name
    if skill_file:
        content = read_text(skill_file)
        name = extract_field(content, "name") or name
    if lowercase:
        issues.append(
            Issue(
                id="SUBSKILL_SKILL_CASE",
                source="skill_tree",
                feature="文件结构规范",
                severity="warning",
                path=relative_to_root(skill_file or resolved, root_path),
                message="Skill 使用了 skill.md，建议统一为 SKILL.md。",
                suggestion="将 skill.md 重命名为 SKILL.md。",
            )
        )

    node = SkillNode(
        path=resolved,
        relative_path="." if resolved == root_path else relative_to_root(resolved, root_path),
        level=level,
        skill_file=skill_file,
        name=name,
    )

    wrong_reference_dir = resolved / "reference"
    if wrong_reference_dir.exists():
        issues.append(
            Issue(
                id="SUBSKILL_REFERENCE_DIR",
                source="skill_tree",
                feature="文件结构规范",
                severity="warning",
                path=relative_to_root(wrong_reference_dir, root_path),
                message="发现 reference/ 目录，但标准子 Skill 目录只使用 references/。",
                suggestion="如需放置子 Skill，请将目录命名为 references/。",
            )
        )

    if not include_subskills or level >= max_depth:
        if include_subskills and (resolved / "references").exists() and level >= max_depth:
            issues.append(
                Issue(
                    id="SUBSKILL_DEPTH_EXCEEDED",
                    source="skill_tree",
                    feature="文件结构规范",
                    severity="minor",
                    path=relative_to_root(resolved / "references", root_path),
                    message=f"子 Skill 递归深度超过限制 {max_depth}，后续节点已跳过。",
                    suggestion="减少子 Skill 嵌套层级，或调大 --max-subskill-depth。",
                )
            )
        return node

    references = resolved / "references"
    if not references.exists() or not references.is_dir():
        return node

    for child_path in _top_level_skill_dirs(references):
        if counter["count"] >= max_subskills:
            issues.append(
                Issue(
                    id="SUBSKILL_LIMIT_EXCEEDED",
                    source="skill_tree",
                    feature="文件结构规范",
                    severity="minor",
                    path=relative_to_root(references, root_path),
                    message=f"子 Skill 数量超过限制 {max_subskills}，后续节点已跳过。",
                    suggestion="减少子 Skill 数量，或调大 --max-subskills。",
                )
            )
            break

        child_resolved = child_path.resolve()
        try:
            child_resolved.relative_to(root_path)
        except ValueError:
            issues.append(
                Issue(
                    id="SUBSKILL_PATH_ESCAPE",
                    source="skill_tree",
                    feature="安全可控",
                    severity="blocker",
                    path=str(child_resolved),
                    message="子 Skill 路径逃逸出根 Skill 目录。",
                    suggestion="确保 references/ 下的子 Skill 都位于当前 Skill 根目录内。",
                )
            )
            continue

        if child_resolved in seen:
            continue

        counter["count"] += 1
        child = _build_node(
            child_resolved,
            root_path,
            level=level + 1,
            include_subskills=include_subskills,
            max_depth=max_depth,
            max_subskills=max_subskills,
            seen=seen,
            counter=counter,
            issues=issues,
        )
        node.children.append(child)

    return node


def _top_level_skill_dirs(references: Path) -> list[Path]:
    candidates = sorted(
        {path.parent for path in references.rglob("*") if path.name in {"SKILL.md", "skill.md"}},
        key=lambda item: len(item.parts),
    )
    top_level: list[Path] = []
    for candidate in candidates:
        if any(_is_relative_to(candidate, existing) for existing in top_level):
            continue
        top_level.append(candidate)
    return top_level


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return path != parent
    except ValueError:
        return False
