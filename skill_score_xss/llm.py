from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .config import LLMConfig
from .models import Issue, SkillNode
from .utils import read_text, relative_to_root

RUBRIC = [
    "目标是否清晰说明 Skill 做什么、什么时候使用、输出什么",
    "触发边界是否明确，是否包含不适用场景或负向路由",
    "工作流是否结构化，步骤是否可执行",
    "是否降低 Agent 决策负担，是否给出默认方案",
    "内容是否精炼，是否避免泛泛背景和基础概念",
    "约束是否充分，是否包含必须、禁止、优先和可选事项",
    "脚本职责是否清楚，文档是否说明何时调用脚本",
    "跨平台表达是否友好，是否避免绝对路径和平台专用工具名",
]


def evaluate_with_llm(
    node: SkillNode,
    root_path: Path,
    issues: list[Issue],
    config: LLMConfig,
) -> tuple[list[dict[str, Any]], list[Issue]]:
    if not node.skill_file:
        return [], []
    if not config.enabled:
        return [], [
            Issue(
                id="LLM_CONFIG_MISSING",
                source="llm",
                feature="目标清晰",
                severity="warning",
                path=node.relative_path,
                message="LLM 配置不完整，已跳过语义评估。",
                suggestion="在 env/.env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL。",
            )
        ]

    prompt = build_prompt(node, root_path, issues)
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": "你是一个严格的 Agent Skill 质量评估器，只输出 JSON。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": config.temperature,
    }

    try:
        response_text = _post_chat_completions(config, payload)
        parsed = _parse_llm_json(response_text)
        results = parsed.get("results", [])
        if not isinstance(results, list):
            raise ValueError("LLM JSON missing results list")
        return results, []
    except Exception as exc:  # noqa: BLE001 - downgrade model failures to report issues
        return [], [
            Issue(
                id="LLM_PARSE_ERROR",
                source="llm",
                feature="目标清晰",
                severity="warning",
                path=relative_to_root(node.skill_file, root_path),
                message=f"LLM 语义评估失败或返回非 JSON：{exc}",
                suggestion="检查模型 API 兼容性，确保返回符合 schema 的 JSON。",
            )
        ]


def build_prompt(node: SkillNode, root_path: Path, issues: list[Issue]) -> str:
    skill_markdown = read_text(node.skill_file) if node.skill_file else ""
    findings = [issue.to_dict() for issue in issues[:30]]
    return f"""请评估下面的 SKILL.md。

要求：
1. 只评估 rubric 中的语义质量，不重复确定性事实检查。
2. 每个结果必须包含 id、feature、status、score、max_score、evidence、reason、suggestion。
3. evidence 必须引用 SKILL.md 的原文片段。
4. 只能输出 JSON，不要输出 Markdown 或额外解释。

输出 JSON schema：
{{
  "results": [
    {{
      "id": "LLM_ROUTE_001",
      "feature": "触发边界明确",
      "status": "pass|warning|fail",
      "score": 4,
      "max_score": 5,
      "evidence": "...",
      "reason": "...",
      "suggestion": "..."
    }}
  ]
}}

Skill 路径：
{node.relative_path}

评分 rubric：
{json.dumps(RUBRIC, ensure_ascii=False, indent=2)}

确定性检查摘要：
{json.dumps(findings, ensure_ascii=False, indent=2)}

SKILL.md 内容：
```markdown
{skill_markdown}
```
"""


def _post_chat_completions(config: LLMConfig, payload: dict[str, Any]) -> str:
    url = config.base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url = f"{url}/chat/completions"
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"LLM HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')[:500]}") from exc

    parsed = json.loads(body)
    content = parsed["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("LLM response content is not a string")
    return content


def _parse_llm_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)
