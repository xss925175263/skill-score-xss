from __future__ import annotations

from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import relative_to_root


def check_tests(node: SkillNode, root_path: Path) -> list[Issue]:
    tests_dir = node.path / "tests"
    test_dir = node.path / "test"
    if tests_dir.exists() or test_dir.exists():
        return []

    return [
        Issue(
            id="TESTS_MISSING",
            source="test_check",
            feature="测试充分",
            severity="minor",
            path=relative_to_root(node.path, root_path),
            message="未发现 tests/ 或 test/ 目录。",
            suggestion="添加功能用例、触发用例和临近负向用例。",
        )
    ]
