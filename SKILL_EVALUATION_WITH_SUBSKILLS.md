# 支持子 Skill 的评估算法设计

本文用于补充 Skill 评分流程中的一个重要场景：有些 Skill 会在 `references/` 目录中放置子 Skill。此时不能只评估父 Skill，还需要发现、递归评估子 Skill，并将结果合并到最终报告中。

## 核心结论

如果一个 Skill 包含子 Skill，评分系统应把它视为一个 Skill 组合包，而不是单个文档。父 Skill 负责路由、编排和说明，子 Skill 负责局部能力实现。最终报告既要给出父 Skill 总分，也要列出每个子 Skill 的独立得分和问题。

## 子 Skill 识别规则

| 识别对象 | 判断规则 | 说明 |
|:---|:---|:---|
| 父 Skill | 输入目录根部存在 `SKILL.md` 或兼容存在 `skill.md` | 标准入口 |
| 子 Skill | `references/` 下任意子目录存在 `SKILL.md` 或 `skill.md` | 推荐递归发现 |
| 嵌套子 Skill | 子 Skill 的 `references/` 下继续存在 Skill | 支持递归，但需要深度限制 |
| 非 Skill 参考材料 | 仅包含 `.md`、`.json`、图片、模板等，但没有 `SKILL.md` | 只作为引用材料检查，不单独评分 |

目录名只使用：

```text
references/
```

如果发现 `reference/`，应作为目录命名问题提示，不作为标准子 Skill 目录处理。

## 递归发现算法

| 步骤 | 处理逻辑 | 输出 |
|:---:|:---|:---|
| 1 | 从输入目录或解压目录定位父 Skill 根目录 | `root_skill_path` |
| 2 | 检查父 Skill 是否存在 `SKILL.md` | 父 Skill 基础合法性 |
| 3 | 扫描父 Skill 下的 `references/` | 候选参考目录列表 |
| 4 | 在候选目录中递归查找包含 `SKILL.md` 或 `skill.md` 的子目录 | 子 Skill 列表 |
| 5 | 对每个子 Skill 重复执行相同发现过程 | Skill 树 |
| 6 | 记录每个 Skill 的父子关系、相对路径和层级 | `skill_tree.json` |

推荐 Skill 树结构：

```json
{
  "path": ".",
  "name": "parent-skill",
  "level": 0,
  "children": [
    {
      "path": "references/sql-review-skill",
      "name": "sql-review-skill",
      "level": 1,
      "children": []
    }
  ]
}
```

## 递归限制与防护

| 限制项 | 建议规则 | 原因 |
|:---|:---|:---|
| 最大递归深度 | 默认不超过 3 层 | 防止无限递归和过深结构 |
| 最大子 Skill 数量 | 默认不超过 20 个 | 防止评估成本失控 |
| 路径逃逸 | 子 Skill 路径必须在父 Skill 根目录内 | 防止引用外部目录 |
| 符号链接 | 默认不跟随 symlink，或只允许指向 Skill 根目录内 | 防止循环和越权读取 |
| 重复路径 | 使用真实路径去重 | 防止同一 Skill 被重复评分 |
| 压缩包安全 | 解压时禁止 zip slip，如 `../evil.py` | 防止压缩包写出目标目录 |

如果超过限制：

- 不应中断整个评分。
- 应生成 `SUBSKILL_LIMIT_EXCEEDED` 或 `SUBSKILL_DEPTH_EXCEEDED` issue。
- 超出部分可以跳过评分，并在报告中说明。

## 子 Skill 评分流程

每个子 Skill 应当独立执行完整评分流程。

```text
父 Skill
  -> 确定性检查
  -> LLM 语义评估
  -> 生成父 Skill 局部报告

子 Skill A
  -> 确定性检查
  -> LLM 语义评估
  -> 生成子 Skill A 局部报告

子 Skill B
  -> 确定性检查
  -> LLM 语义评估
  -> 生成子 Skill B 局部报告

汇总器
  -> 合并父子报告
  -> 计算组合 Skill 总分
  -> 输出最终报告
```

## 父子 Skill 关系检查

除了对子 Skill 独立评分，还需要检查父 Skill 和子 Skill 之间的关系是否合理。

| 检查项 | 算法 | 问题示例 | 严重性 |
|:---|:---|:---|:---|
| 子 Skill 是否被父 Skill 提及 | 在父 `SKILL.md` 中搜索子 Skill 目录名、name 或相对路径 | 子 Skill 存在但父文档未说明何时使用 | warning / minor |
| 父 Skill 是否说明编排关系 | LLM 判断父文档是否解释子 Skill 的触发条件和分工 | 父文档只是堆放子 Skill，没有说明如何选择 | major |
| 子 Skill 名称是否唯一 | 遍历 Skill 树中的 `name` 字段 | 多个子 Skill 同名，报告和路由容易混乱 | major |
| 子 Skill 引用路径是否稳定 | 检查父文档引用的子 Skill 路径是否真实存在 | 父 Skill 引用了不存在的子 Skill | major |
| 子 Skill 是否独立可用 | 子 Skill 自身是否具备 `SKILL.md`、description、工作流 | 子 Skill 只能依赖父上下文，无法独立理解 | minor / major |

## 总分合并策略

建议使用“父 Skill 为主，子 Skill 作为组合质量因子”的评分方式。

### 方案 A：父子加权平均

适合子 Skill 是能力组成部分的场景。

```text
final_score = parent_score * 70% + average(child_scores) * 30%
```

如果子 Skill 数量较多，可以使用加权平均：

```text
child_average = sum(child_score * child_weight) / sum(child_weight)
```

权重可根据父 Skill 中引用频率、子 Skill 是否必需、是否被标记为核心能力决定。

### 方案 B：父 Skill 主分 + 子 Skill 扣分

适合子 Skill 是补充材料或可选能力的场景。

```text
final_score = parent_score - child_penalty
```

扣分建议：

| 子 Skill 问题 | 扣分建议 |
|:---|:---:|
| 子 Skill blocker | 每个扣 10-20 分，或总分封顶 |
| 子 Skill major | 每个扣 3-8 分 |
| 子 Skill minor | 每个扣 1-3 分 |
| 子 Skill warning | 可不扣分，只提示 |

### 推荐默认策略

默认使用方案 A：

```text
final_score = parent_score * 70% + child_average_score * 30%
```

如果父 Skill 明确标记子 Skill 为可选参考材料，则使用方案 B。

## Blocker 传递规则

子 Skill 的严重问题需要影响父 Skill 组合包的最终结果。

| 子 Skill 问题 | 是否传递到父报告 | 处理方式 |
|:---|:---:|:---|
| 安全类 blocker | 是 | 整体 `status = fail` |
| 引用路径逃逸 | 是 | 整体 `status = fail` |
| 明文密钥泄露 | 是 | 整体 `status = fail` |
| 子 Skill 缺少 `SKILL.md` | 是 | 如果被父 Skill 明确引用，按 major 或 blocker |
| 子 Skill description 缺失 | 是 | 影响子 Skill 得分，并在父报告汇总 |
| 子 Skill 测试不足 | 是 | 影响子 Skill 得分，通常不直接 fail |

原则：

- 安全类 blocker 必须向上传递。
- 执行类 blocker 如果子 Skill 是必需能力，应向上传递。
- 可选子 Skill 的普通质量问题不应直接导致父 Skill 失败，但应在报告中展示。

## LLM 评估中的子 Skill Prompt 设计

LLM 不应一次性评估整个 Skill 树的全文，否则上下文过大且难以定位问题。推荐分两类 prompt。

### 1. 单个 Skill 语义评估 Prompt

每个父 Skill 和子 Skill 都单独调用一次。

输入：

```json
{
  "skill_path": "references/sql-review-skill",
  "skill_markdown": "...",
  "deterministic_findings": [],
  "rubric": ["目标清晰", "触发边界明确", "工作流结构化", "内容精炼"]
}
```

输出：

```json
{
  "skill_path": "references/sql-review-skill",
  "results": [
    {
      "id": "LLM_ROUTE_001",
      "feature": "触发边界明确",
      "status": "pass",
      "score": 4,
      "max_score": 5,
      "evidence": "...",
      "reason": "...",
      "suggestion": ""
    }
  ]
}
```

### 2. 父子关系评估 Prompt

只把父 Skill 摘要、子 Skill 列表和引用片段传给 LLM，判断编排关系。

输入：

```json
{
  "parent_skill_path": ".",
  "parent_description": "...",
  "parent_relevant_sections": "...",
  "children": [
    {
      "path": "references/sql-review-skill",
      "name": "sql-review-skill",
      "description": "..."
    }
  ],
  "rubric": [
    "父 Skill 是否说明子 Skill 分工",
    "父 Skill 是否说明何时调用哪个子 Skill",
    "是否存在未被提及的子 Skill"
  ]
}
```

输出：

```json
{
  "results": [
    {
      "id": "SUBSKILL_ORCH_001",
      "feature": "子 Skill 编排关系",
      "status": "warning",
      "severity": "minor",
      "evidence": "references/sql-review-skill exists but is not mentioned in parent SKILL.md",
      "message": "父 Skill 未说明该子 Skill 的使用场景。",
      "suggestion": "在父 Skill 工作流中补充何时调用该子 Skill。"
    }
  ]
}
```

## 报告结构设计

最终报告应同时包含整体结果、父 Skill 结果和子 Skill 结果。

### JSON 报告

```json
{
  "score": 84,
  "grade": "B",
  "status": "pass",
  "root_skill": {
    "path": ".",
    "score": 88,
    "status": "pass"
  },
  "subskills": [
    {
      "path": "references/sql-review-skill",
      "score": 76,
      "status": "pass",
      "issues": [
        {
          "id": "LLM_ROUTE_001",
          "severity": "minor",
          "message": "触发边界不够清晰。"
        }
      ]
    }
  ],
  "relationship_issues": [
    {
      "id": "SUBSKILL_ORCH_001",
      "severity": "minor",
      "message": "父 Skill 未说明子 Skill 的使用场景。"
    }
  ],
  "issues": []
}
```

### Markdown 报告

```markdown
# Skill Evaluation Report

Score: 84 / 100
Grade: B
Status: Pass

## Root Skill

| Path | Score | Status |
|:---|---:|:---|
| . | 88 | pass |

## Sub Skills

| Path | Score | Status | Major Issues |
|:---|---:|:---|:---|
| references/sql-review-skill | 76 | pass | 0 |

## Relationship Issues

| ID | Severity | Message | Suggestion |
|:---|:---|:---|:---|
| SUBSKILL_ORCH_001 | minor | 父 Skill 未说明子 Skill 的使用场景 | 在父 Skill 工作流中补充调用条件 |
```

## CLI 行为建议

新增或保留以下参数：

| 参数 | 说明 |
|:---|:---|
| `--include-subskills` | 是否递归评估 `references/` 下的子 Skill，默认开启 |
| `--max-subskill-depth` | 最大递归深度，默认 3 |
| `--max-subskills` | 最大子 Skill 数量，默认 20 |
| `--subskill-weight` | 子 Skill 平均分在最终分中的权重，默认 0.3 |
| `--no-subskill-llm` | 子 Skill 只做确定性检查，不调用 LLM |

推荐默认行为：

```text
默认递归评估 `references/` 下的子 Skill。
默认父 Skill 权重 70%，子 Skill 平均分权重 30%。
默认安全 blocker 向上传递到整体报告。
```

## 实施优先级

| 阶段 | 实现内容 | 目标 |
|:---:|:---|:---|
| Phase 1 | 子 Skill 发现、去重、深度限制、Skill 树输出 | 能识别父子结构 |
| Phase 2 | 对每个 Skill 节点复用现有评分流程 | 能生成每个 Skill 的独立报告 |
| Phase 3 | 父子关系检查和 LLM 编排关系评估 | 能判断子 Skill 是否被合理使用 |
| Phase 4 | 总分合并、blocker 向上传递、Markdown 汇总 | 能生成组合 Skill 总报告 |
| Phase 5 | CLI 参数、测试用例、压缩包场景覆盖 | 能稳定用于自动化评测 |

## 与原评估流程的关系

原流程：

```text
单个 Skill -> 确定性检查 -> LLM 评估 -> 报告
```

支持子 Skill 后：

```text
Skill 输入
  -> 构建 Skill 树
  -> 对每个 Skill 节点执行原评分流程
  -> 检查父子编排关系
  -> 合并父子报告
  -> 输出组合报告
```

因此，子 Skill 支持不需要重写原有评分器，而是在输入加载和报告合并之间增加一层 Skill 树编排器。
