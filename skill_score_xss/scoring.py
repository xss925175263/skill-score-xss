from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from .models import FinalReport, Issue, SkillNode, SkillReport, Status
from .utils import clamp_score, grade_for_score, read_text


def build_skill_report(
    node: SkillNode,
    issues: list[Issue],
    llm_results: list[dict[str, Any]],
) -> SkillReport:
    score = 100
    for issue in issues:
        score += issue.score_delta or 0
    for result in llm_results:
        score += _llm_score_delta(result)
    score = clamp_score(score)
    status = status_for(score, issues)
    return SkillReport(
        path=node.relative_path,
        name=node.name,
        score=score,
        grade=grade_for_score(score),
        status=status,
        issues=issues,
        feature_scores=_feature_scores(issues, llm_results),
        llm_results=llm_results,
    )


def relationship_issues(root: SkillNode) -> list[Issue]:
    issues: list[Issue] = []
    all_nodes = _flatten(root)
    names = Counter(node.name for node in all_nodes if node.name)
    for name, count in names.items():
        if count > 1:
            issues.append(
                Issue(
                    id="SUBSKILL_DUPLICATE_NAME",
                    source="scoring",
                    feature="子 Skill 编排关系",
                    severity="major",
                    evidence=name,
                    message="Skill 树中存在重复 name。",
                    suggestion="确保父 Skill 和子 Skill 的 name 唯一。",
                )
            )

    for parent in all_nodes:
        if not parent.children or not parent.skill_file:
            continue
        content = read_text(parent.skill_file)
        for child in parent.children:
            if child.name not in content and child.relative_path not in content and child.path.name not in content:
                issues.append(
                    Issue(
                        id="SUBSKILL_UNMENTIONED",
                        source="scoring",
                        feature="子 Skill 编排关系",
                        severity="minor",
                        path=parent.relative_path,
                        evidence=child.relative_path,
                        message="父 Skill 未明确提及该子 Skill。",
                        suggestion="在父 Skill 工作流中说明何时使用该子 Skill。",
                    )
                )
    return issues


def merge_final_report(
    root: SkillNode,
    root_report: SkillReport,
    subskill_reports: list[SkillReport],
    tree_issues: list[Issue],
    input_issues: list[Issue],
    relation_issues: list[Issue],
    metadata: dict[str, Any],
    *,
    subskill_weight: float,
) -> FinalReport:
    if subskill_reports:
        average_subskill = round(sum(report.score for report in subskill_reports) / len(subskill_reports))
        score = round(root_report.score * (1 - subskill_weight) + average_subskill * subskill_weight)
    else:
        score = root_report.score

    all_issues = [
        *input_issues,
        *tree_issues,
        *root_report.issues,
        *(issue for report in subskill_reports for issue in report.issues),
        *relation_issues,
    ]
    score += sum(issue.score_delta or 0 for issue in input_issues + tree_issues + relation_issues)
    score = clamp_score(score)
    if any(issue.severity == "blocker" and issue.feature == "安全可控" for issue in all_issues):
        status: Status = "fail"
        score = min(score, 59)
    elif any(issue.severity == "blocker" for issue in all_issues):
        status = "fail"
        score = min(score, 69)
    else:
        status = status_for(score, all_issues)

    return FinalReport(
        score=score,
        grade=grade_for_score(score),
        status=status,
        root_skill=root_report,
        subskills=subskill_reports,
        relationship_issues=relation_issues,
        issues=all_issues,
        skill_tree=root,
        metadata=metadata,
    )


def status_for(score: int, issues: list[Issue]) -> Status:
    if any(issue.severity == "blocker" for issue in issues) or score < 60:
        return "fail"
    if issues or score < 80:
        return "warning"
    return "pass"


def _llm_score_delta(result: dict[str, Any]) -> int:
    try:
        score = float(result.get("score", 0))
        max_score = float(result.get("max_score", 5))
    except (TypeError, ValueError):
        return -1
    if max_score <= 0:
        return 0
    ratio = score / max_score
    if ratio >= 0.8:
        return 0
    if ratio >= 0.6:
        return -2
    if ratio >= 0.4:
        return -5
    return -8


def _feature_scores(issues: list[Issue], llm_results: list[dict[str, Any]]) -> dict[str, int]:
    scores: dict[str, int] = {}
    for issue in issues:
        scores.setdefault(issue.feature, 100)
        scores[issue.feature] = clamp_score(scores[issue.feature] + (issue.score_delta or 0))
    for result in llm_results:
        feature = str(result.get("feature", "LLM 语义评估"))
        scores.setdefault(feature, 100)
        scores[feature] = clamp_score(scores[feature] + _llm_score_delta(result))
    return scores


def _flatten(node: SkillNode) -> list[SkillNode]:
    nodes = [node]
    for child in node.children:
        nodes.extend(_flatten(child))
    return nodes
