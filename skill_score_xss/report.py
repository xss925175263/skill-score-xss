from __future__ import annotations

import json
from pathlib import Path

from .models import FinalReport, Issue, SkillReport


def write_reports(final_report: FinalReport, output_path: Path, fmt: str) -> list[Path]:
    output_path.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    if fmt in {"json", "both"}:
        json_path = output_path / "report.json"
        json_path.write_text(
            json.dumps(final_report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tree_path = output_path / "skill_tree.json"
        tree_path.write_text(
            json.dumps(final_report.skill_tree.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        written.extend([json_path, tree_path])
    if fmt in {"markdown", "both"}:
        md_path = output_path / "report.md"
        md_path.write_text(render_markdown(final_report), encoding="utf-8")
        written.append(md_path)
    return written


def render_markdown(final_report: FinalReport) -> str:
    lines = [
        "# Skill Evaluation Report",
        "",
        f"Score: {final_report.score} / 100",
        f"Grade: {final_report.grade}",
        f"Status: {final_report.status}",
        "",
        "## Root Skill",
        "",
        "| Path | Name | Score | Status |",
        "|:---|:---|---:|:---|",
        _skill_row(final_report.root_skill),
        "",
    ]
    if final_report.subskills:
        lines.extend(
            [
                "## Sub Skills",
                "",
                "| Path | Name | Score | Status | Major Issues |",
                "|:---|:---|---:|:---|---:|",
            ]
        )
        for report in final_report.subskills:
            major_count = sum(1 for issue in report.issues if issue.severity in {"blocker", "major"})
            lines.append(
                f"| `{report.path}` | {report.name} | {report.score} | {report.status} | {major_count} |"
            )
        lines.append("")

    blockers = [issue for issue in final_report.issues if issue.severity == "blocker"]
    majors = [issue for issue in final_report.issues if issue.severity == "major"]
    others = [issue for issue in final_report.issues if issue.severity in {"minor", "warning"}]
    lines.extend(_issue_section("Blockers", blockers))
    lines.extend(_issue_section("Major Issues", majors))
    lines.extend(_issue_section("Other Issues", others[:30]))

    if final_report.relationship_issues:
        lines.extend(
            [
                "## Relationship Issues",
                "",
                "| ID | Severity | Message | Suggestion |",
                "|:---|:---|:---|:---|",
            ]
        )
        for issue in final_report.relationship_issues:
            lines.append(
                f"| {issue.id} | {issue.severity} | {issue.message} | {issue.suggestion} |"
            )
        lines.append("")

    lines.extend(
        [
            "## Metadata",
            "",
            "```json",
            json.dumps(final_report.metadata, ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _skill_row(report: SkillReport) -> str:
    return f"| `{report.path}` | {report.name} | {report.score} | {report.status} |"


def _issue_section(title: str, issues: list[Issue]) -> list[str]:
    if not issues:
        return []
    lines = [
        f"## {title}",
        "",
        "| ID | Feature | Severity | Path | Message | Suggestion |",
        "|:---|:---|:---|:---|:---|:---|",
    ]
    for issue in issues:
        lines.append(
            f"| {issue.id} | {issue.feature} | {issue.severity} | `{issue.path}` | {issue.message} | {issue.suggestion} |"
        )
    lines.append("")
    return lines
