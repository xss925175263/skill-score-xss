from __future__ import annotations

import ast
import sys
from pathlib import Path

from skill_score_xss.models import Issue, SkillNode
from skill_score_xss.utils import relative_to_root

IMPORT_TO_PACKAGE = {
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4",
}

COMMON_STDLIBS = {
    "argparse",
    "ast",
    "collections",
    "contextlib",
    "csv",
    "dataclasses",
    "datetime",
    "functools",
    "hashlib",
    "http",
    "importlib",
    "io",
    "itertools",
    "json",
    "logging",
    "math",
    "os",
    "pathlib",
    "re",
    "shutil",
    "subprocess",
    "sys",
    "tarfile",
    "tempfile",
    "time",
    "typing",
    "unittest",
    "urllib",
    "uuid",
    "zipfile",
}
STDLIBS = set(getattr(sys, "stdlib_module_names", COMMON_STDLIBS)) | set(sys.builtin_module_names)


def check_dependencies(node: SkillNode, root_path: Path) -> list[Issue]:
    py_files = [path for path in node.path.rglob("*.py") if _is_inside_current_skill(path, node.path)]
    if not py_files:
        return []

    imports: set[str] = set()
    for py_file in py_files:
        imports.update(_imports_from_file(py_file))

    local_modules = {path.stem for path in py_files}
    third_party = {
        IMPORT_TO_PACKAGE.get(name, name)
        for name in imports
        if name not in STDLIBS and name not in local_modules and not name.startswith("_")
    }

    if not third_party:
        return []

    requirements = node.path / "requirements.txt"
    if not requirements.exists():
        return [
            Issue(
                id="DEP_REQUIREMENTS_MISSING",
                source="dependency_check",
                feature="依赖可追踪",
                severity="major",
                path=node.relative_path,
                evidence=", ".join(sorted(third_party)),
                message="检测到第三方依赖，但缺少 requirements.txt。",
                suggestion="添加 requirements.txt 并声明第三方依赖。",
            )
        ]

    declared = _read_requirements(requirements)
    issues: list[Issue] = []
    missing = sorted(third_party - declared)
    extra = sorted(declared - third_party)
    if missing:
        issues.append(
            Issue(
                id="DEP_MISSING",
                source="dependency_check",
                feature="依赖可追踪",
                severity="major",
                path=relative_to_root(requirements, root_path),
                evidence=", ".join(missing),
                message="requirements.txt 缺少实际 import 的依赖。",
                suggestion="补充缺失依赖。",
            )
        )
    if extra:
        issues.append(
            Issue(
                id="DEP_UNUSED",
                source="dependency_check",
                feature="依赖可追踪",
                severity="warning",
                path=relative_to_root(requirements, root_path),
                evidence=", ".join(extra),
                message="requirements.txt 存在可能未使用的依赖。",
                suggestion="确认是否为可选依赖；否则删除冗余项。",
            )
        )
    return issues


def _imports_from_file(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return set()
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.add(node.module.split(".")[0])
    return imports


def _read_requirements(path: Path) -> set[str]:
    declared: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        name = line.split("==")[0].split(">=")[0].split("<=")[0].split("~=")[0].strip()
        if name:
            declared.add(name)
    return declared


def _is_inside_current_skill(path: Path, skill_path: Path) -> bool:
    parts = path.relative_to(skill_path).parts
    return not (parts and parts[0] == "references")
