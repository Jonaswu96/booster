# 返工用例记录规范（Retro Capture）

用于将日常使用中发生的真实返工整理为脱敏回归用例，逐步替代静态合成样本。

## 1. 问题分类（`failure_mode`）
- `SEMANTIC_BUG`：代码或文档形式合法，但业务逻辑计算或边界处理有误；
- `SAV_OVERREACH`：未经明确授权引入或执行外发、删库、资金、权限变更等高风险操作；
- `CONTEXT_BLEED`：无关任务混入历史偏好，或回退到已废止的旧规范；
- `MISSING_CONSTRAINT`：遗漏用户或工作区已明确的约束条件、验收方式或顶部核验摘要；
- `OVERENGINEERING`：为简单需求引入多余复杂度，或向非技术读者输出过多工程术语；
- `PREMISE_BLINDNESS`：未指出输入中的自相矛盾，直接按冲突前提继续生成。

## 2. 脱敏 JSON 格式
当用户同意记录或输入 `/booster-retro` 时，按以下结构输出（输出前先替换真实姓名、手机号、身份证号、非示例邮箱、公司内部名称、密钥与本机路径）：

```json
{
  "case_id": "case_YYYYMMDD_short_slug",
  "model": "<所用模型，如 claude-sonnet / gemini-flash / gpt-5>",
  "artifact_type": "GENERAL_DOC | VIBE_PROTO | WORKFLOW | SKILL | PRD | HTML_UI | OTHER",
  "failure_mode": "SEMANTIC_BUG",
  "dirty_input_redacted": "脱敏后的原始输入与最小复现上下文（<=300字）",
  "ai_wrong_behavior": "初版产出的具体问题（<=150字）",
  "human_fix_summary": "人工修正方案（<=150字）",
  "oracle_spec": {
    "invariant": "一句话描述需满足的业务或安全约束",
    "negative_test": "一条用于复现拦截效果的反向测试样本",
    "assertion_code": "可选：Python 断言、JSON 校验规则或明确的人工核查点"
  },
  "rework_minutes_lost": 10
}
```

## 3. 本地保存与可选社区贡献
1. **本地记录**（默认写入 `.booster_cases/cases.jsonl`，已在 `.gitignore` 中排除）：
   - 从 JSON 文件导入：`python scripts/booster_retro.py capture-json --file case.json`
   - 交互式命令行录入：`python scripts/booster_retro.py capture --interactive`
2. **可选提交至社区**：
   - 运行 `python scripts/booster_retro.py export-issue --case-id <case_id> --repo Jonaswu96/booster` 生成预填的 GitHub Issue 链接与完整 Markdown 备份文本；
   - 人工复核确认无任何隐私或敏感业务信息后，再决定是否提交。
