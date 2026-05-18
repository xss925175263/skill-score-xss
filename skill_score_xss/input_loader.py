from __future__ import annotations

import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

from .models import EvaluationContext, Issue
from .utils import find_skill_file


ARCHIVE_SUFFIXES = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz"}


class InputError(ValueError):
    pass


def load_input(
    input_path: Path,
    output_path: Path,
    *,
    keep_temp: bool = False,
    llm_enabled: bool = True,
    include_subskills: bool = True,
    max_subskill_depth: int = 3,
    max_subskills: int = 20,
    subskill_weight: float = 0.3,
) -> tuple[EvaluationContext, list[Issue]]:
    input_path = input_path.resolve()
    output_path = output_path.resolve()
    issues: list[Issue] = []

    if not input_path.exists():
        raise InputError(f"Input path does not exist: {input_path}")

    temp_path: Path | None = None
    input_type = "directory"

    if input_path.is_dir():
        root_path = input_path
    elif _is_archive(input_path):
        input_type = "archive"
        temp_path = Path(tempfile.mkdtemp(prefix="skill-score-"))
        _extract_archive(input_path, temp_path)
        root_path = _collapse_single_top_directory(temp_path)
    else:
        raise InputError("Input must be a directory, .zip, .tar, .tar.gz, .tgz, .tar.bz2, or .tar.xz")

    skill_file, lowercase = find_skill_file(root_path)
    if skill_file is None:
        raise InputError(f"No SKILL.md found at root: {root_path}")
    if lowercase:
        issues.append(
            Issue(
                id="META_SKILL_CASE",
                source="input_loader",
                feature="文件结构规范",
                severity="warning",
                path="skill.md",
                message="根 Skill 使用了 skill.md，建议统一为 SKILL.md。",
                suggestion="将 skill.md 重命名为 SKILL.md。",
            )
        )

    context = EvaluationContext(
        input_path=input_path,
        root_path=root_path.resolve(),
        output_path=output_path,
        input_type=input_type,
        temp_path=temp_path,
        keep_temp=keep_temp,
        llm_enabled=llm_enabled,
        include_subskills=include_subskills,
        max_subskill_depth=max_subskill_depth,
        max_subskills=max_subskills,
        subskill_weight=subskill_weight,
    )
    return context, issues


def cleanup_context(context: EvaluationContext) -> None:
    if context.temp_path and context.temp_path.exists() and not context.keep_temp:
        shutil.rmtree(context.temp_path)


def _is_archive(path: Path) -> bool:
    name = path.name.lower()
    return (
        name.endswith(".zip")
        or name.endswith(".tar")
        or name.endswith(".tar.gz")
        or name.endswith(".tgz")
        or name.endswith(".tar.bz2")
        or name.endswith(".tar.xz")
    )


def _extract_archive(archive_path: Path, destination: Path) -> None:
    if archive_path.name.lower().endswith(".zip"):
        with zipfile.ZipFile(archive_path) as archive:
            for member in archive.infolist():
                target = (destination / member.filename).resolve()
                _ensure_within_directory(destination, target)
            archive.extractall(destination)
        return

    with tarfile.open(archive_path) as archive:
        for member in archive.getmembers():
            target = (destination / member.name).resolve()
            _ensure_within_directory(destination, target)
        archive.extractall(destination)


def _ensure_within_directory(root: Path, target: Path) -> None:
    root = root.resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise InputError(f"Archive entry escapes extraction directory: {target}") from exc


def _collapse_single_top_directory(path: Path) -> Path:
    entries = [entry for entry in path.iterdir() if entry.name not in {".DS_Store"}]
    if len(entries) == 1 and entries[0].is_dir():
        return entries[0].resolve()
    return path.resolve()
