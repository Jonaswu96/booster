# 安全与隐私说明（Security & Privacy Policy）

## 1. 禁止动态执行外部提交代码
`scripts/run_oracles.py` 与 `scripts/intake_issue.py` 仅运行仓库内置的确定性检查逻辑，不会对社区提交的 `assertion_code` 字符串调用 `eval()`、`exec()` 或 `subprocess`。新增自动化断言函数需通过 Pull Request 经人工代码审查后合入。

## 2. 本地优先与零后台上报
- 本仓库不包含任何后台网络上报、统计埋点或遥测代码；
- `scripts/booster_retro.py` 默认将本地记录写入 `.booster_cases/cases.jsonl`（已在 `.gitignore` 中排除）；
- Issue 入库检查工作流默认开启 `--strict-no-pii`：若原始公开 Issue 正文命中疑似明文手机号、身份证号、非示例邮箱、常见平台密钥、私钥头或本机路径，CI 将返回非 0 退出码并阻断流程。

## 3. 误传隐私或敏感信息的处理步骤
如不慎在公开 Issue 或 PR 中提交了未脱敏隐私、密钥或商业机密：
1. 若涉及 API Key、Token 或 Cookie，请立即在对应平台吊销并轮换；
2. 立即编辑清空公开正文，并在该条目下留言通知维护者；
3. 维护者将尽快删除相关记录，并在必要时联系 GitHub Support 清理编辑历史。
