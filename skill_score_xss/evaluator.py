from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .checks import run_deterministic_checks
from .config import LLMConfig
from .llm import evaluate_with_llm
from .models import EvaluationContext, FinalReport, Issue, SkillReport
from .scoring import build_skill_report, merge_final_report, relationship_issues
from .skill_tree import build_skill_tree, flatten_tree


def evaluate(
    context: EvaluationContext,
    config: LLMConfig,
    input_issues: list[Issue],
) -> FinalReport:
    tree, tree_issues = build_skill_tree(
        context.root_path,
        include_subskills=context.include_subskills,
        max_depth=context.max_subskill_depth,
        max_subskills=context.max_subskills,
    )
    node_reports: dict[str, SkillReport] = {}
    for node in flatten_tree(tree):
        deterministic = run_deterministic_checks(node, context.root_path)
        llm_results = []
        llm_issues: list[Issue] = []
        if context.llm_enabled:
            llm_results, llm_issues = evaluate_with_llm(
                node,
                context.root_path,
                deterministic,
                config,
            )
        report = build_skill_report(node, [*deterministic, *llm_issues], llm_results)
        node_reports[node.relative_path] = report

    root_report = node_reports["."]
    subskill_reports = [report for path, report in node_reports.items() if path != "."]
    relation_issues = relationship_issues(tree)
    metadata = {
        "input_path": str(context.input_path),
        "root_path": str(context.root_path),
        "input_type": context.input_type,
        "llm_enabled": context.llm_enabled,
        "llm_model": config.model if config.enabled else "",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "subskill_weight": context.subskill_weight,
    }
    return merge_final_report(
        tree,
        root_report,
        subskill_reports,
        tree_issues,
        input_issues,
        relation_issues,
        metadata,
        subskill_weight=context.subskill_weight,
    )
