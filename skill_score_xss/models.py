from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

Severity = Literal["blocker", "major", "minor", "warning"]
Status = Literal["pass", "warning", "fail"]


SEVERITY_DELTAS: dict[Severity, int] = {
    "blocker": -30,
    "major": -8,
    "minor": -3,
    "warning": -1,
}


@dataclass
class Issue:
    id: str
    source: str
    feature: str
    severity: Severity
    message: str
    suggestion: str = ""
    evidence: str = ""
    path: str = ""
    score_delta: int | None = None

    def __post_init__(self) -> None:
        if self.score_delta is None:
            self.score_delta = SEVERITY_DELTAS[self.severity]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "feature": self.feature,
            "severity": self.severity,
            "path": self.path,
            "evidence": self.evidence,
            "message": self.message,
            "suggestion": self.suggestion,
            "score_delta": self.score_delta,
        }


@dataclass
class SkillNode:
    path: Path
    relative_path: str
    level: int
    skill_file: Path | None = None
    name: str = ""
    children: list["SkillNode"] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.relative_path,
            "name": self.name,
            "level": self.level,
            "skill_file": str(self.skill_file) if self.skill_file else "",
            "children": [child.to_dict() for child in self.children],
        }


@dataclass
class SkillReport:
    path: str
    name: str
    score: int
    grade: str
    status: Status
    issues: list[Issue] = field(default_factory=list)
    feature_scores: dict[str, int] = field(default_factory=dict)
    llm_results: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "name": self.name,
            "score": self.score,
            "grade": self.grade,
            "status": self.status,
            "feature_scores": self.feature_scores,
            "issues": [issue.to_dict() for issue in self.issues],
            "llm_results": self.llm_results,
        }


@dataclass
class EvaluationContext:
    input_path: Path
    root_path: Path
    output_path: Path
    input_type: str
    temp_path: Path | None = None
    keep_temp: bool = False
    llm_enabled: bool = True
    include_subskills: bool = True
    max_subskill_depth: int = 3
    max_subskills: int = 20
    subskill_weight: float = 0.3


@dataclass
class FinalReport:
    score: int
    grade: str
    status: Status
    root_skill: SkillReport
    subskills: list[SkillReport]
    relationship_issues: list[Issue]
    issues: list[Issue]
    skill_tree: SkillNode
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "grade": self.grade,
            "status": self.status,
            "root_skill": self.root_skill.to_dict(),
            "subskills": [report.to_dict() for report in self.subskills],
            "relationship_issues": [issue.to_dict() for issue in self.relationship_issues],
            "issues": [issue.to_dict() for issue in self.issues],
            "skill_tree": self.skill_tree.to_dict(),
            "metadata": self.metadata,
        }
