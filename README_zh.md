<p align="center">
  <img alt="BOOSTER" src="assets/booster-logo.png" width="220">
</p>

<h1 align="center">BOOSTER</h1>

<p align="center">
  用简短大白话获得结构化、专业级产出的轻量协作协议与本地返工校验工具集。
</p>

<p align="center">
  <a href="README.md">English</a> | <b>简体中文</b>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-0F172A?style=flat-square"></a>
  <a href="SKILL.md"><img alt="Skill Spec" src="https://img.shields.io/badge/Spec-SKILL.md-0284C7?style=flat-square"></a>
  <a href="scripts/run_oracles.py"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-334155?style=flat-square"></a>
  <a href="scripts/booster_retro.py"><img alt="Dependencies: Zero" src="https://img.shields.io/badge/Dependencies-Zero-475569?style=flat-square"></a>
  <a href=".github/workflows/oracle_ci.yml"><img alt="Oracles CI" src="https://img.shields.io/badge/Checks-Oracles%20%26%20Privacy-059669?style=flat-square"></a>
</p>

<p align="center">
  <a href="#项目概览">项目概览</a> •
  <a href="#工作流架构">工作流架构</a> •
  <a href="#安装与配置">安装与配置</a> •
  <a href="#返工记录与确定性校验">返工校验</a> •
  <a href="#协议定期精简">定期精简</a> •
  <a href="#参与贡献与安全政策">参与贡献</a>
</p>

---

## 项目概览

**BOOSTER** 是一套零外部依赖的轻量协作 Skill（`SKILL.md`）与本地校验工具集，目标是让不熟悉复杂提示词技巧的普通人，也能通过一句简短描述拿到结构清晰、可直接复用的专业级初稿（同时兼容 **Claude Code**、**Cursor**、**Codex** 与 **Gemini Gem**、**Claude Project**、**Custom GPT**）。

项目聚焦于日常人机协作中的两个实际问题：

| 关注方向 | BOOSTER 的处理方式 |
|---|---|
| **沟通与核对成本** | 按操作可逆性分档路由：不可逆外部动作最多先确认 1 轮简洁 A/B 选项；可逆但约束较少的输入直接输出默认初稿与 2 个调整方向；交付顶部附 3 行核验摘要（默认假设、未覆盖边界、高危需拍板）。 |
| **回归沉淀与规则膨胀** | 通过零后台上报的本地 CLI（`booster_retro.py`）对真实返工记录执行确定性脱敏，配合 `run_oracles.py` 校验核心不变量，并在基础模型迭代时通过 `Deletion Sweep` 定期移除过时规则。 |

<details>
<summary>查看一句话输入效果对比（普通描述 vs 挂载 BOOSTER）</summary>

- **输入**：`帮我把上周客户吐槽整理成能发给老板的改进建议`
- **常见裸输出**：泛泛列出 3 条道理，缺少优先级、影响范围与下一步负责人，发出去还得自己改一遍。
- **挂载 BOOSTER 后**：顶部先给 3 行核验摘要（默认假设 / 未覆盖边界 / 高危需拍板），正文按“结论与优先级、问题归因、可执行动作、待确认项”排版，末尾附 1 条关键核对点、1 个常见遗漏点以及 2 个微调方向。

</details>

> **适用边界说明**：本仓库仅为协作规范与轻量本地校验工具，不保证消除所有模型幻觉或业务逻辑偏差；涉及外部发送、数据删除、资金或权限变更的操作，仍应由最小权限凭证与人工审批机制把关。

---

## 工作流架构

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/booster-architecture-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/booster-architecture-light.svg">
    <img alt="BOOSTER 工作流架构" src="assets/booster-architecture-light.svg" width="820">
  </picture>
</p>

---

## 安装与配置

提供两种常用接入方式，按你的使用环境二选一即可。

### 方式 1：本地 Skill 挂载（Claude Code / Cursor / Codex）

本地目录名请保持全小写 `booster`，与 `SKILL.md` 中的 `name: booster` 保持一致：

```bash
# Claude Code 用户级技能目录
git clone https://github.com/Jonaswu96/booster.git ~/.claude/skills/booster

# Cursor / 项目级技能目录
git clone https://github.com/Jonaswu96/booster.git .cursor/skills/booster
```

运行本地校验与测试（零第三方依赖）：

```bash
cd ~/.claude/skills/booster
python scripts/run_oracles.py
python tests/test_booster_skill_pack.py
```

### 方式 2：网页端配置（Gemini Gem / Claude Project / Custom GPT）

1. 打开自包含的单文件指令 [`references/WEB_SINGLE_PROMPT.md`](references/WEB_SINGLE_PROMPT.md)。
2. 将全文粘贴至对应平台的 **系统指令栏（Instructions）**（不建议直接粘贴到普通对话输入框）。
3. 平台配置注意事项见 [`references/WEB_DEPLOYMENT_GUIDE.md`](references/WEB_DEPLOYMENT_GUIDE.md)。

---

## 核验摘要示例

除 `SKILL` 文件（核验摘要紧接 YAML Frontmatter 之后）外，每次交付在顶部提供 3 行核验摘要，便于快速复核：

<details>
<summary>展开查看 3 行核验摘要示例</summary>

```markdown
- **默认假设**：输入为本地单份 CSV（UTF-8 / UTF-8-BOM），仅做只读汇总处理。
- **未覆盖边界**：不连接外部在线接口，也不直接修改原始源文件。
- **高危需拍板**：无（仅输出本地汇总草稿）。
```

</details>

---

## 返工记录与确定性校验

本仓库**不包含任何后台遥测或自动上报代码**，所有返工记录均遵循本地优先与显式确认原则：

1. **会话中按需触发**：当产出出现计算偏差、遗漏约束或缺少审批节点时，先完成问题修复，随后可整理为脱敏复盘记录（或输入 `/booster-retro`）。
2. **本地脱敏保存**（默认写入 `.booster_cases/cases.jsonl`，已在 `.gitignore` 中排除）：

```bash
# 方式 A：导入会话生成的脱敏 JSON 文件
python scripts/booster_retro.py capture-json --file case.json

# 方式 B：交互式逐题录入
python scripts/booster_retro.py capture --interactive
```

3. **可选导出为 GitHub Issue**：

```bash
python scripts/booster_retro.py export-issue --case-id <case_id> --repo Jonaswu96/booster
```

导出工具会自动执行二次脱敏（覆盖手机号、身份证号、非示例邮箱、主流平台密钥与 PAT、私钥头、Cookie 及本机用户路径），限制 URL 长度以规避 HTTP 414 报错，同时生成完整 Markdown 备份文本，供人工确认无隐私后再决定是否提交。

4. **运行确定性校验脚本**：

```bash
python scripts/run_oracles.py
```

---

## 协议定期精简

部分提示词约束仅用于弥补特定阶段模型的短板。随着底层模型更新，建议在切换新一代主力模型时参考 [`references/deletion_sweep.md`](references/deletion_sweep.md) 执行精简评估：

1. 以 `oracles/cases/` 中沉淀的真实返工用例作为回归基准；
2. 临时移除 `SKILL.md` 中的候选冗余条款并在新模型上复测；
3. 若移除后无回归退化，则永久删除该条款并记录于 [`CHANGELOG.md`](CHANGELOG.md) 的 *Retired Rules* 中。

---

## 目录结构

<details>
<summary>展开查看完整目录结构</summary>

```text
booster/
├── SKILL.md                          # 主协作协议（name: booster）
├── README.md                         # 项目说明（英文）
├── README_zh.md                      # 项目说明（简体中文）
├── CHANGELOG.md                      # 版本变更与已移除规则记录
├── CONTRIBUTING.md                   # 贡献指南与 MIT 授权说明
├── SECURITY.md                       # 安全边界与隐私误传清理流程
├── LICENSE                           # MIT License
├── assets/
│   ├── booster-logo.png              # 项目主图标（含 BOOSTER v1.0 标识）
│   ├── booster-icon.png              # 方形针筒图标（512×512，适合作头像/徽标）
│   ├── booster-mark.svg              # 二维马赛克针筒矢量图标
│   ├── booster-hero-light.svg        # 顶部横幅（浅色模式）
│   ├── booster-hero-dark.svg         # 顶部横幅（深色模式）
│   ├── booster-architecture-light.svg# 工作流架构图（浅色模式）
│   └── booster-architecture-dark.svg # 工作流架构图（深色模式）
├── references/
│   ├── WEB_SINGLE_PROMPT.md          # 网页端自包含单文件指令
│   ├── WEB_DEPLOYMENT_GUIDE.md       # 网页端配置说明
│   ├── clarification.md              # 高风险/互斥方案单轮澄清细则
│   ├── retro_capture.md              # 返工用例记录格式与分类说明
│   ├── executable_oracles.md         # 确定性校验规则说明
│   └── deletion_sweep.md             # 协议定期精简流程
├── oracles/cases/                    # 脱敏回归用例样本（内置 3 份种子用例）
├── scripts/
│   ├── booster_retro.py              # 本地返工记录、脱敏扫描与 Issue 导出 CLI
│   ├── run_oracles.py                # 确定性校验与隐私检查脚本
│   └── intake_issue.py               # 社区 Issue 校验与 JSON 转换脚本
├── tests/
│   └── test_booster_skill_pack.py    # 仓库离线回归与合规单元测试
└── .github/
    ├── ISSUE_TEMPLATE/               # 返工用例与规则精简表单
    └── workflows/                    # GitHub Actions 自动化校验工作流
```

</details>

---

## 参与贡献与安全政策

- 欢迎提交已脱敏的真实返工用例（如 `SEMANTIC_BUG`、`SAV_OVERREACH`）以及模型换代后的 `Deletion Sweep` 精简反馈，详见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。
- 本地及 CI 校验脚本严格禁止对外部提交代码执行 `eval()` / `exec()`，并对原始公开 Issue 强制启用 `--strict-no-pii` 扫描；误传敏感信息的应急清理流程详见 [`SECURITY.md`](SECURITY.md)。

---

## 致谢与参考

本仓库内的协议文档、校验脚本与测试用例均为独立编写，未直接复制第三方仓库的源码或提示词原文。设计过程参考了公开的决策理论与工程实践，包括期望信息价值（EVOI）、最小权限安全设计、*The Bitter Lesson*，以及开源社区围绕 `SKILL.md`、`AGENTS.md`、上下文隔离与静态护栏的公开讨论（如 `cursor/plugins`、`obra/superpowers`、`mksglu/context-mode`、`paladini/harness-score`、`orwa-mahmoud/nightshift`、`shifulegend/claude-ready` 等项目带来的对比启发）。

> **独立性声明**：BOOSTER 为独立开源项目，与 Anthropic、Anysphere（Cursor）、OpenAI、Google 及上述第三方项目均无从属、赞助或背书关系；文中提及的产品名称仅用于说明兼容性。

---

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
