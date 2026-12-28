# Changelog

记录本仓库的版本变更及随模型更新移除的过时约束（Retired Rules）。

## [1.0.0] - 2026-12-28
### Added
- 提供中英文双语 README（`README.md` / `README_zh.md`）与支持明暗双色的二维马赛克针筒图标（`assets/booster-logo.png`、`assets/booster-icon.png`）与明暗双色 SVG 视觉资产（`assets/`）。
- 初始公开发布 **BOOSTER** 协作协议（`SKILL.md`，符合 Agent Skills 小写 `name: booster` 规范）及网页端自包含指令版（`references/WEB_SINGLE_PROMPT.md`）。
- 提供面向日常文档与工程任务的双轨交付约定、按可逆性分档的澄清路由及顶部 3 行核验摘要。
- 新增零外部依赖的本地返工记录与脱敏 CLI（`scripts/booster_retro.py`）、确定性校验脚本（`scripts/run_oracles.py`）及带 `--strict-no-pii` 检查的 Issue 解析脚本（`scripts/intake_issue.py`）。
- 补齐 `SECURITY.md`、`CONTRIBUTING.md`（MIT 双向授权）、`LICENSE` 及最小权限 GitHub Actions 工作流。

### Retired Rules
- 未使用硬性正文数字字数上限（在多轮对照中容易诱发模型省略验收说明或边界条件）；
- 未引入独立的同级 LLM 二次审校环节，改由确定性校验脚本处理可机检规则；
- 移除易随模型版本失效的硬编码数值路由阈值，简化为按操作可逆性分档。
