from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import read_text, relative_to_root

SCRIPT_PATTERN = re.compile(r"(?P<path>(?:\.?/)?scripts/[A-Za-z0-9._/\-]+\.py)")
EXIT_PATTERN = re.compile(r"sys\.exit\((\d+)\)|ERROR_[A-Z0-9_]+\s*=\s*(\d+)")


def check_scripts(node: SkillNode, root_path: Path) -> list[Issue]:
    if not node.skill_file:
        return []
    content = read_text(node.skill_file)
    rel_file = relative_to_root(node.skill_file, root_path)
    issues: list[Issue] = []
    script_refs = sorted({match.group("path").lstrip("./") for match in SCRIPT_PATTERN.finditer(content)})

    for script_ref in script_refs:
        script_path = (node.path / script_ref).resolve()
        try:
            script_path.relative_to(node.path.resolve())
        except ValueError:
            issues.append(
                Issue(
                    id="SCRIPT_PATH_ESCAPE",
                    source="script_check",
                    feature="安全可控",
                    severity="blocker",
                    path=rel_file,
                    evidence=script_ref,
                    message="脚本引用路径逃逸出 Skill 目录。",
                    suggestion="使用当前 Skill 内的 scripts/ 相对路径。",
                )
            )
            continue

        if not script_path.exists():
            issues.append(
                Issue(
                    id="SCRIPT_MISSING",
                    source="script_check",
                    feature="脚本职责清楚",
                    severity="blocker",
                    path=rel_file,
                    evidence=script_ref,
                    message="SKILL.md 引用了不存在的脚本。",
                    suggestion="补齐脚本文件或修正文档引用。",
                )
            )
            continue

        script_content = script_path.read_text(encoding="utf-8", errors="replace")
        exit_codes = {int(code) for pair in EXIT_PATTERN.findall(script_content) for code in pair if code}
        if exit_codes and not re.search(r"(?i)(error handling|错误处理|错误码)", content):
            issues.append(
                Issue(
                    id="SCRIPT_ERROR_CODES_UNDOCUMENTED",
                    source="script_check",
                    feature="错误处理明确",
                    severity="major",
                    path=relative_to_root(script_path, root_path),
                    evidence=", ".join(str(code) for code in sorted(exit_codes)),
                    message="脚本使用了错误码，但 SKILL.md 未说明错误码含义。",
                    suggestion="在 Error Handling 章节列出错误码及回退动作。",
                )
            )

        if "--dry-run" in script_content or "dry_run" in script_content:
            _check_json_output(script_path, root_path, issues)

    return issues


def _check_json_output(script_path: Path, root_path: Path, issues: list[Issue]) -> None:
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), "--dry-run"],
            cwd=str(script_path.parent),
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except Exception as exc:  # noqa: BLE001 - report runtime failures as issues
        issues.append(
            Issue(
                id="SCRIPT_DRY_RUN_FAILED",
                source="script_check",
                feature="输出结构化",
                severity="warning",
                path=relative_to_root(script_path, root_path),
                message=f"脚本 dry-run 执行失败：{exc}",
                suggestion="确保 dry-run 不依赖外部环境且输出 JSON。",
            )
        )
        return

    if result.returncode != 0:
        issues.append(
            Issue(
                id="SCRIPT_DRY_RUN_NONZERO",
                source="script_check",
                feature="输出结构化",
                severity="warning",
                path=relative_to_root(script_path, root_path),
                evidence=result.stderr.strip()[:240],
                message="脚本 dry-run 返回非 0 退出码。",
                suggestion="确保 dry-run 可稳定执行。",
            )
        )
        return

    try:
        parsed = json.loads(result.stdout)
    except json.JSONDecodeError:
        issues.append(
            Issue(
                id="SCRIPT_OUTPUT_NOT_JSON",
                source="script_check",
                feature="输出结构化",
                severity="major",
                path=relative_to_root(script_path, root_path),
                evidence=result.stdout.strip()[:240],
                message="脚本 dry-run 输出不是 JSON。",
                suggestion="让脚本 stdout 输出可解析的 JSON。",
            )
        )
        return

    if not isinstance(parsed, dict) or not ({"ok", "status", "issues"} & set(parsed)):
        issues.append(
            Issue(
                id="SCRIPT_OUTPUT_SCHEMA_WEAK",
                source="script_check",
                feature="输出结构化",
                severity="minor",
                path=relative_to_root(script_path, root_path),
                message="脚本 JSON 输出缺少 ok/status/issues 等推荐字段。",
                suggestion="补充 ok、status、issues 或 score 字段。",
            )
        )
