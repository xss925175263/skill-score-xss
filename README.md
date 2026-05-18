# skill-score-xss

对 Agent Skill 进行静态评分并输出报告的工具。

## 使用方式

第一版不依赖打包配置，直接运行脚本：

```bash
python scripts/score_skill.py ./my-skill --out ./reports
python scripts/score_skill.py ./my-skill.zip --out ./reports
python scripts/score_skill.py ./my-skill.tar.gz --out ./reports --no-llm
```

输出文件：

- `report.json`：机器可读完整报告
- `report.md`：人工阅读报告
- `skill_tree.json`：父 Skill 与 `references/` 子 Skill 结构

## LLM 配置

复制 `env/.env.example` 为 `env/.env`，并配置：

```env
LLM_BASE_URL=https://example.com/v1
LLM_API_KEY=replace-me
LLM_MODEL=gpt-4.1
LLM_TIMEOUT_SECONDS=60
LLM_TEMPERATURE=0
```

不需要 LLM 语义评估时可使用 `--no-llm`。
