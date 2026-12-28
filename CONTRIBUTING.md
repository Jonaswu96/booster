# 贡献指南

欢迎以下两类实用贡献：

1. **真实返工用例与校验规则**：
   - 可使用 `python scripts/booster_retro.py export-issue --case-id <id> --repo Jonaswu96/booster` 生成脱敏内容，或直接通过 GitHub Issue 表单提交；
   - 建议附带至少 1 条可复现的反向测试样本。
2. **协议规则精简反馈（Deletion Sweep）**：
   - 在新一代模型上验证某条约束已无需保留时，欢迎提交实测说明与精简建议。

---

## 贡献许可约定（Inbound = Outbound）

* 向本仓库提交 Issue、脱敏用例、测试代码或 Pull Request，即表示您确认对该内容享有合法提交权限，并同意其默认按本仓库的 [MIT License](./LICENSE) 开源纳入公共测试集与仓库文档。
* 请勿直接复制无许可或受限许可（如 GPL/AGPL）的第三方源码或提示词原段；如受外部思路启发，请独立改写并注明参考来源。

---

## 隐私与敏感信息注意事项

* 提交前请确认不包含真实个人身份信息（姓名、手机号、身份证号、真实邮箱）、雇主或客户商业机密、内部代码片段、本机路径或 API 密钥。可在本地先运行检查：
  ```bash
  python scripts/booster_retro.py redact-check --file <待检查文件>
  ```
* 本地脱敏脚本与 CI 扫描无法覆盖所有业务上下文保密要求，提交者需对所提交内容的合规性负责。如不慎公开提交了敏感信息，请立即清空正文并按 [SECURITY.md](./SECURITY.md) 联系维护者删除及清理编辑历史。
