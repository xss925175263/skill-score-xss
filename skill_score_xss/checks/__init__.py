from __future__ import annotations

from pathlib import Path

from skill_score_xss.models import Issue, SkillNode

from .dependency_check import check_dependencies
from .markdown_check import check_markdown
from .metadata_check import check_metadata
from .path_check import check_paths
from .script_check import check_scripts
from .security_check import check_security
from .test_check import check_tests


def run_deterministic_checks(node: SkillNode, root_path: Path) -> list[Issue]:
    checks = [
        check_metadata,
        check_markdown,
        check_paths,
        check_dependencies,
        check_security,
        check_scripts,
        check_tests,
    ]
    issues: list[Issue] = []
    for check in checks:
        issues.extend(check(node, root_path))
    return issues
