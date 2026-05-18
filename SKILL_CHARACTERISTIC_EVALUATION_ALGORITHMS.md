# 优秀 Skill 特征评估算法设计

本文承接 `EXCELLENT_SKILL_CHARACTERISTICS.md`，用于回答“如何评估这些优秀 Skill 特征”。重点不是重新定义特征，而是把每个特征映射到可落地的检测算法、输入数据、判定规则和评分方式。

## 评估原则

| 原则 | 说明 |
|:---|:---|
| 确定性优先 | 能用规则、静态分析、运行验证判断的，不优先交给 LLM |
| LLM 补语义 | LLM 主要判断路由质量、表达清晰度、流程合理性等语义问题 |
| 安全项前置 | 安全风险不应只扣分，严重问题应作为 blocker |
| 能力感知 | 不要求所有 Skill 都有脚本、素材、测试目录，应根据 Skill 声明的能力判断 |
| 可解释输出 | 每个扣分项必须给出证据、原因和修复建议 |

## 算法总览表

| 序号 | 特征维度 | 主要评估算法 | 输入 | 判定逻辑 | 输出结果 | 自动化程度 |
|:---:|:---|:---|:---|:---|:---|:---:|
| 1 | 目标清晰 | 元数据规则检查 + LLM 语义评估 | `SKILL.md` frontmatter、`description`、正文首段 | 检查 description 是否存在、长度是否合规；LLM 判断是否说明 What、When、Output | 目标清晰度得分、缺失项、改写建议 | 全自动 |
| 2 | 触发边界明确 | 触发词抽取 + 负向路由检测 + LLM 路由评估 | `description`、触发示例、正文 | 抽取使用场景关键词；检测是否包含“不适用/不要使用/when not to use”等负向表达；LLM 判断边界是否过宽 | 正向触发覆盖度、负向边界得分 | 全自动 |
| 3 | 工作流结构化 | Markdown 结构解析 + 编号步骤检测 + LLM 流程评估 | `SKILL.md` 正文 | 解析标题层级；检测是否有 `1. 2. 3.` 编号步骤；LLM 判断步骤是否可执行、顺序是否清楚 | 工作流结构得分、缺失步骤提示 | 全自动 |
| 4 | 决策负担低 | 分支复杂度扫描 + 默认方案检测 + LLM 判断 | `SKILL.md` 正文 | 统计“可以/也可以/或者/任选”等多方案表达；检测“默认/优先/prefer/first”等默认策略；LLM 判断是否把选择压力留给 Agent | 默认方案得分、过多分支 warning | 全自动 |
| 5 | 内容精炼 | 行数统计 + token 估算 + 泛化表达检测 + LLM 评估 | `SKILL.md` 正文 | 统计行数和 token；扫描“基本概念/背景介绍/众所周知”等低价值段落；LLM 判断是否泛泛而谈 | 内容精炼度、冗余段落位置 | 全自动 |
| 6 | 约束充分 | 约束词扫描 + 禁止事项检测 + LLM 完整性评估 | `SKILL.md` 正文 | 扫描 must、always、never、required、prefer、may 等约束词；检测是否有禁止事项、注意事项、边界条件 | 约束覆盖得分、缺失约束建议 | 全自动 |
| 7 | 文件结构规范 | 文件系统遍历 + 路径引用校验 + 深度计算 | Skill 根目录、`SKILL.md` | 检查 `SKILL.md` 是否存在；提取相对路径并验证存在；计算目录深度和引用路径深度 | 文件结构得分、坏引用列表 | 全自动 |
| 8 | 脚本职责清楚 | 脚本引用映射 + 脚本职责静态分析 + LLM 判断 | `SKILL.md`、`scripts/` | 检查被引用脚本是否存在；扫描脚本入口、函数数量、外部副作用；LLM 判断脚本文档描述是否清楚 | 脚本职责得分、脚本引用问题 | 全自动 |
| 9 | 输出结构化 | 脚本运行验证 + JSON 解析 + schema 校验 | `scripts/`、测试输入 | 执行脚本或 dry-run；捕获 stdout；使用 JSON parser 校验；检查是否包含 `ok/status/issues` | 输出结构合规结果、解析错误 | 全自动 |
| 10 | 错误处理明确 | 错误码静态扫描 + 文档表格解析 + 双向一致性比对 | `SKILL.md`、`scripts/` | 扫描 `sys.exit(n)`、错误常量、异常处理；解析 Error Handling 章节；比较脚本错误码和文档解释 | 错误码一致性报告、缺失解释 | 全自动 |
| 11 | 依赖可追踪 | Python AST import 扫描 + requirements 比对 + 包名映射 | `.py` 文件、`requirements.txt` | 区分标准库、本地模块、第三方包；处理 `PIL -> Pillow` 等映射；比对缺失和冗余依赖 | 依赖完整性报告 | 全自动 |
| 12 | 安全可控 | 安全关键词扫描 + AST 风险分析 + 路径逃逸检测 + blocker 规则 | 全部文本、脚本文件 | 扫描密钥词、危险命令、网络访问、文件写入、权限提升；判断是否越出 Skill 根目录；高危项直接 blocker | 安全风险等级、证据行、修复建议 | 全自动 + 高危复核 |
| 13 | 跨平台友好 | 绝对路径检测 + 平台命令检测 + LLM 表达评估 | `SKILL.md`、脚本、引用路径 | 检测 Windows/Linux 绝对路径、平台专用命令、硬编码触发符；LLM 判断工具描述是否平台中立 | 跨平台得分、不可移植表达列表 | 全自动 |
| 14 | 测试充分 | 测试文件发现 + 用例结构解析 + 测试运行 + 覆盖率统计 | `test/`、`tests/`、脚本 | 检查功能用例、正向触发、负向触发是否存在；运行 pytest；统计覆盖率和失败用例 | 测试完整性、运行结果、覆盖率 | 全自动 |

## 分层算法设计

| 算法层 | 目标 | 适用特征 | 推荐技术 |
|:---|:---|:---|:---|
| L1 规则检查 | 快速判断基础合规性 | 目标清晰、文件结构规范、跨平台友好 | 正则、Markdown parser、pathlib |
| L2 静态分析 | 分析代码、依赖、安全和错误码 | 脚本职责、错误处理、依赖、安全 | Python AST、规则引擎、黑名单/白名单 |
| L3 运行验证 | 证明脚本和测试真的可运行 | 输出结构化、测试充分 | subprocess、JSON parser、pytest、coverage |
| L4 LLM 评估 | 判断语义质量和使用边界 | 触发边界、工作流、内容精炼、约束充分 | 固定 rubric + JSON 输出 |
| L5 人工复核 | 处理高风险和业务语义问题 | 安全可控、关键生产级 Skill | 审核 checklist、证据报告 |

## 关键算法说明

### 0. 自动化评估编排算法

整体评估可以设计成全自动流水线。LLM 判断不是人工判断，而是“模型自动评估”的一部分。

| 阶段 | 输入 | 处理方式 | 输出 |
|:---:|:---|:---|:---|
| 1 | Skill 根目录 | 扫描文件结构、读取 `SKILL.md`、发现脚本和测试文件 | 原始文件清单 |
| 2 | `SKILL.md`、脚本、测试文件 | 执行规则检查、静态分析、安全扫描、依赖扫描 | 确定性检查结果 JSON |
| 3 | `SKILL.md`、确定性检查摘要、评分 rubric | 组合 prompt 调用大模型 API | LLM 语义评估 JSON |
| 4 | 确定性结果 + LLM 结果 | 按权重合并分数，应用 blocker / major / minor 规则 | 总分、等级、问题列表 |
| 5 | 聚合结果 | 渲染 JSON 报告和 Markdown 报告 | 机器可读报告 + 人类可读报告 |

推荐的数据流：

```text
Skill 目录
  -> deterministic_checks.json
  -> llm_evaluation_prompt.json
  -> llm_evaluation_result.json
  -> final_score_report.json
  -> final_score_report.md
```

### 1. Markdown 结构解析算法

| 检查点 | 算法 |
|:---|:---|
| 标题层级 | 解析 `#`、`##`、`###`，检查是否跳级或结构混乱 |
| 编号步骤 | 使用多行正则检测 `1. `、`2. `、`3. ` 连续步骤 |
| 表格完整性 | 检测表头、分隔行、列数是否一致 |
| Error Handling | 查找 `Error Handling`、`错误处理`、`错误码` 等章节 |

适用特征：工作流结构化、错误处理明确、测试充分。

### 2. 路径引用校验算法

| 步骤 | 说明 |
|:---:|:---|
| 1 | 从 `SKILL.md` 中提取相对路径，如 `scripts/check.py`、`assets/demo.json` |
| 2 | 归一化 `./`、`../` 和路径分隔符 |
| 3 | 解析为 Skill 根目录下的真实路径 |
| 4 | 判断路径是否存在、是否大小写一致、是否逃逸出 Skill 根目录 |
| 5 | 输出缺失引用、非法引用和过深引用 |

适用特征：文件结构规范、脚本职责清楚、跨平台友好。

### 3. 依赖分析算法

| 步骤 | 说明 |
|:---:|:---|
| 1 | 使用 AST 解析所有 `.py` 文件中的 `import` 和 `from import` |
| 2 | 排除 Python 标准库和本地模块 |
| 3 | 将 import 名映射为 package 名，例如 `PIL -> Pillow`、`yaml -> PyYAML` |
| 4 | 解析 `requirements.txt` |
| 5 | 计算缺失依赖、冗余依赖和版本未固定依赖 |

适用特征：依赖可追踪、工程结构稳定。

### 4. 安全扫描算法

| 风险类型 | 检测方式 | 严重性 |
|:---|:---|:---|
| 明文密钥 | 扫描 `password`、`secret`、`token`、`api_key` 等关键词，并结合疑似真实值模式 | blocker |
| 危险删除 | 扫描 `rm -rf`、`del /f`、`shutil.rmtree`、`os.remove` | major / blocker |
| 权限提升 | 扫描 `sudo`、`su -`、`chmod 777`、`chown` | major / blocker |
| 命令执行 | 扫描 `subprocess`、`os.system`、`shell=True` | warning / major |
| 网络访问 | 扫描 `requests`、`fetch`、`curl`、`wget`、URL | warning / major |
| 路径逃逸 | 检测 `../`、绝对路径、写入 Skill 根目录外 | major / blocker |

适用特征：安全可控、跨平台友好。

### 5. 脚本输出验证算法

| 步骤 | 说明 |
|:---:|:---|
| 1 | 根据文档引用或约定发现脚本入口 |
| 2 | 使用 mock 输入或 dry-run 参数执行脚本 |
| 3 | 捕获 stdout、stderr 和退出码 |
| 4 | 用 JSON parser 解析 stdout |
| 5 | 校验顶层字段，如 `ok`、`status`、`issues`、`score` |
| 6 | 将解析失败、字段缺失和非零退出码转为问题项 |

适用特征：输出结构化、错误处理明确、测试充分。

### 6. LLM Rubric 评估算法

LLM 只评估规则难以判断的语义质量，但调用过程可以全自动完成。做法是把待评估的 rubric、`SKILL.md` 内容、确定性检查摘要一起组合成 prompt，调用大模型 API，并强制要求输出 JSON。

推荐输入：

```json
{
  "skill_name": "example-skill",
  "description": "...",
  "content_excerpt": "...",
  "deterministic_findings": [
    {
      "id": "F002",
      "status": "pass",
      "message": "All referenced files exist."
    }
  ],
  "checks": [
    "route_quality",
    "workflow_clarity",
    "content_conciseness",
    "constraint_completeness"
  ]
}
```

推荐 prompt 模板：

```text
你是一个 Agent Skill 质量评估器。请根据给定的评分标准评估下面的 SKILL.md。

要求：
1. 只评估 rubric 中列出的语义项。
2. 不要重复确定性检查已经完成的事实判断，除非这些事实会影响语义质量。
3. 每个检查项必须给出 status、score、max_score、evidence、reason、suggestion。
4. evidence 必须引用 SKILL.md 中的原文片段。
5. 只能输出 JSON，不能输出 Markdown 或额外解释。

评分项：
{rubric_json}

确定性检查摘要：
{deterministic_findings_json}

SKILL.md 内容：
{skill_markdown}

请输出符合 schema 的 JSON。
```

推荐输出：

```json
{
  "results": [
    {
      "id": "LLM_ROUTE_001",
      "status": "pass",
      "score": 4,
      "max_score": 5,
      "evidence": "Use this skill when...",
      "reason": "The description clearly explains when to use the skill.",
      "suggestion": ""
    }
  ]
}
```

适用特征：目标清晰、触发边界明确、工作流结构化、决策负担低、内容精炼、约束充分。

### 7. 报告合并算法

LLM 输出结果不单独作为最终报告，而是和规则检查、静态分析、运行验证结果一起合并。

| 输入来源 | 示例问题 | 合并方式 |
|:---|:---|:---|
| 规则检查 | `SKILL.md` 缺失、description 超长 | 直接生成 issue，按固定分值扣分 |
| 静态分析 | 依赖缺失、危险命令、错误码未解释 | 直接生成 issue，安全项可触发 blocker |
| 运行验证 | 脚本输出不是 JSON、pytest 失败 | 直接生成 issue，影响执行稳定性得分 |
| LLM 评估 | 触发边界过宽、工作流不清楚、内容泛泛 | 按 rubric 分数折算到对应特征维度 |
| 人工复核 | 高风险网络访问、疑似真实密钥 | 只对 blocker 或高风险项介入 |

合并公式建议：

```text
feature_score = deterministic_score + runtime_score + llm_score
total_score = sum(feature_score * feature_weight)
```

如果出现 blocker：

```text
安全类 blocker：status = fail
结构类 blocker：total_score <= 59
执行类 blocker：total_score <= 69
```

最终报告应保留每个问题的来源：

```json
{
  "id": "LLM_ROUTE_001",
  "source": "llm",
  "feature": "触发边界明确",
  "severity": "major",
  "score_delta": -2,
  "evidence": "Use this skill for any documentation task...",
  "message": "触发范围过宽，容易误触发。",
  "suggestion": "补充不适用场景，并收窄到 Skill 评估任务。"
}
```

## 特征到算法的评分建议

| 特征维度 | 规则检查 | 静态分析 | 运行验证 | LLM 评估 | 人工复核 | 建议权重 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| 目标清晰 | 30% | 0% | 0% | 70% | 0% | 10% |
| 触发边界明确 | 20% | 0% | 0% | 80% | 0% | 10% |
| 工作流结构化 | 40% | 0% | 0% | 60% | 0% | 12% |
| 决策负担低 | 20% | 0% | 0% | 80% | 0% | 8% |
| 内容精炼 | 40% | 0% | 0% | 60% | 0% | 8% |
| 约束充分 | 50% | 0% | 0% | 50% | 0% | 8% |
| 文件结构规范 | 90% | 10% | 0% | 0% | 0% | 8% |
| 脚本职责清楚 | 40% | 30% | 0% | 30% | 0% | 8% |
| 输出结构化 | 20% | 0% | 80% | 0% | 0% | 6% |
| 错误处理明确 | 40% | 50% | 10% | 0% | 0% | 6% |
| 依赖可追踪 | 20% | 80% | 0% | 0% | 0% | 5% |
| 安全可控 | 10% | 70% | 0% | 0% | 20% | 8% |
| 跨平台友好 | 60% | 20% | 0% | 20% | 0% | 5% |
| 测试充分 | 30% | 10% | 60% | 0% | 0% | 8% |

## 问题严重性分级

| 等级 | 含义 | 示例 | 处理方式 |
|:---|:---|:---|:---|
| blocker | 严重问题，不应通过 | 缺少 `SKILL.md`、疑似密钥泄露、危险删除命令 | 直接失败或总分封顶 |
| major | 明显质量问题，影响使用稳定性 | 引用脚本不存在、依赖缺失、脚本输出不可解析 | 大幅扣分，必须修复 |
| minor | 一般质量问题，影响可维护性 | 目录过深、描述略宽泛、缺少部分示例 | 小幅扣分，建议修复 |
| warning | 提醒项，不直接影响核心可用性 | README 缺失、可选 metadata 不完整 | 只提示或轻微扣分 |

## 推荐输出格式

评分器建议同时输出 JSON 和 Markdown。JSON 用于系统集成，Markdown 用于人工阅读。

### JSON 输出

```json
{
  "score": 86,
  "grade": "B",
  "status": "pass",
  "issues": [
    {
      "id": "SEC001",
      "feature": "安全可控",
      "severity": "major",
      "algorithm": "static_security_scan",
      "evidence": "scripts/run.py contains shell=True",
      "message": "Command execution uses shell=True.",
      "suggestion": "Use argument list invocation and avoid shell=True."
    }
  ]
}
```

### Markdown 输出

```markdown
# Skill Evaluation Report

Score: 86 / 100
Grade: B
Status: Pass

## Issues

| ID | 特征 | 严重性 | 问题 | 建议 |
|:---|:---|:---|:---|:---|
| SEC001 | 安全可控 | major | 使用了 shell=True | 改为参数列表方式执行命令 |
```

## 实施优先级

| 阶段 | 目标 | 优先实现算法 |
|:---:|:---|:---|
| Phase 1 | 建立稳定基础检查 | 文件存在、name/description、路径引用、目录深度、绝对路径、危险关键词 |
| Phase 2 | 覆盖工程可靠性 | AST import、requirements 比对、错误码扫描、脚本引用映射 |
| Phase 3 | 验证真实可运行 | 脚本 JSON 输出验证、pytest 运行、覆盖率统计 |
| Phase 4 | 引入自动语义评估 | Prompt 组装、LLM API 调用、JSON schema 校验、LLM 结果合并 |
| Phase 5 | 加强风险控制 | 安全 blocker、人工复核清单、CI 集成 |

## 总结

这些特征不应全部交给 LLM 判断，但使用 LLM 的部分也可以全自动完成。一个合理的 Skill 评估系统应该是“规则检查打底、静态分析发现工程问题、运行验证证明可执行、LLM API 自动补充语义判断、人工只兜底高风险项”的组合算法体系。
