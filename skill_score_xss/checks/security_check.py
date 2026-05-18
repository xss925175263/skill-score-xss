from __future__ import annotations

import re
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import relative_to_root

TEXT_SUFFIXES = {".md", ".py", ".txt", ".json", ".yaml", ".yml", ".toml", ".sh", ".ps1"}

SECURITY_PATTERNS: list[tuple[str, str, str, str, str]] = [
    ("SEC_SECRET", r"(?i)(api[_-]?key|secret|token|password|passwd|private[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}", "安全可控", "blocker", "疑似明文密钥。"),
    ("SEC_DANGEROUS_DELETE", r"(?i)(rm\s+-rf|rm\s+-f|del\s+/f|format\s+[a-z]:|fdisk|dd\s+if=|shutil\.rmtree|os\.remove)", "安全可控", "blocker", "发现危险删除或磁盘操作。"),
    ("SEC_PRIVILEGE", r"(?i)(sudo\s+|su\s+-|chmod\s+777|chown\s+)", "安全可控", "major", "发现权限提升或高危权限修改。"),
    ("SEC_SHELL_TRUE", r"shell\s*=\s*True", "安全可控", "major", "发现 shell=True 命令执行。"),
    ("SEC_NETWORK", r"(?i)(requests\.(get|post|put|delete)|curl\s+|wget\s+|https?://)", "安全可控", "warning", "发现网络访问行为。"),
]


def check_security(node: SkillNode, root_path: Path) -> list[Issue]:
    issues: list[Issue] = []
    for path in node.path.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if _is_subskill_path(path, node.path):
            continue
        rel = relative_to_root(path, root_path)
        content = path.read_text(encoding="utf-8", errors="replace")
        for issue_id, pattern, feature, severity, message in SECURITY_PATTERNS:
            match = re.search(pattern, content)
            if not match:
                continue
            issues.append(
                Issue(
                    id=issue_id,
                    source="security_check",
                    feature=feature,
                    severity=severity,  # type: ignore[arg-type]
                    path=rel,
                    evidence=_line_for_match(content, match.start()),
                    message=message,
                    suggestion="确认是否必要；如必要，请添加限制、dry-run 或人工确认，并避免暴露敏感信息。",
                )
            )
    return issues


def _line_for_match(content: str, index: int) -> str:
    prefix = content[:index]
    line_number = prefix.count("\n")
    lines = content.splitlines()
    if 0 <= line_number < len(lines):
        return lines[line_number].strip()[:240]
    return ""


def _is_subskill_path(path: Path, skill_path: Path) -> bool:
    parts = path.relative_to(skill_path).parts
    return bool(parts and parts[0] == "references")
