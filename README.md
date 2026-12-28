<p align="center">
  <img alt="BOOSTER" src="assets/booster-logo.png" width="220">
</p>

<h1 align="center">BOOSTER</h1>

<p align="center">
  Turn brief everyday prompts into structured, professional outputs—with a lightweight SKILL.md protocol and local rework checks.
</p>

<p align="center">
  <b>English</b> | <a href="README_zh.md">简体中文</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-0F172A?style=flat-square"></a>
  <a href="SKILL.md"><img alt="Skill Spec" src="https://img.shields.io/badge/Spec-SKILL.md-0284C7?style=flat-square"></a>
  <a href="scripts/run_oracles.py"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-334155?style=flat-square"></a>
  <a href="scripts/booster_retro.py"><img alt="Dependencies: Zero" src="https://img.shields.io/badge/Dependencies-Zero-475569?style=flat-square"></a>
  <a href=".github/workflows/oracle_ci.yml"><img alt="Oracles CI" src="https://img.shields.io/badge/Checks-Oracles%20%26%20Privacy-059669?style=flat-square"></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#installation">Installation</a> •
  <a href="#rework-capture--oracles">Rework Oracles</a> •
  <a href="#deletion-sweep">Deletion Sweep</a> •
  <a href="#contributing--security">Contributing</a>
</p>

---

## Overview

**BOOSTER** is a minimal, zero-dependency collaboration skill (`SKILL.md`) and local verification toolkit designed to turn plain, brief requests into structured, review-ready outputs without heavy prompt engineering. Compatible with **Claude Code**, **Cursor**, **Codex**, **Gemini Gem**, **Claude Projects**, and **Custom GPTs**.

It addresses two practical failure modes in day-to-day human-AI collaboration:

| Focus Area | Approach in BOOSTER |
|---|---|
| **Communication & Review Overhead** | Routes tasks by reversibility rather than fixed heuristics: asks at most one concise A/B turn for irreversible external actions, delivers a usable draft with two adjustment options for reversible brief prompts, and places a 3-line verification header at the top of outputs. |
| **Regression & Protocol Bloat** | Captures real rework cases locally via a zero-telemetry CLI (`booster_retro.py`) with deterministic PII/secret redaction, validates invariants with `run_oracles.py`, and provides a `Deletion Sweep` workflow to prune obsolete prompt rules when base models improve. |

<details>
<summary>View brief-prompt comparison (plain request vs. with BOOSTER)</summary>

- **Prompt**: `Turn last week's customer complaints into an improvement note I can send to my manager.`
- **Typical unguided output**: Generic advice missing severity, owner, and next steps—requiring manual restructuring before sending.
- **With BOOSTER**: Starts with a 3-line verification header (assumptions, uncovered scope, approval needed), organizes findings into priorities, actions, and open items, and ends with a short check, a common pitfall, and two quick refinement options.

</details>

> **Scope note:** BOOSTER is a collaboration specification and lightweight local checking utility. It does not guarantee the elimination of model hallucinations or domain-logic defects; external writes, deletions, financial actions, and permission changes should still be enforced by least-privilege credentials and explicit human approval.

---

## Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/booster-architecture-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/booster-architecture-light.svg">
    <img alt="BOOSTER Workflow Architecture" src="assets/booster-architecture-light.svg" width="820">
  </picture>
</p>

---

## Installation

We provide two ways to use BOOSTER depending on your runtime environment.

### Method 1: Local Agent Skill (Claude Code / Cursor / Codex)

Keep the local folder name lowercase (`booster`) to match `name: booster` in `SKILL.md`:

```bash
# Claude Code (user-level skill directory)
git clone https://github.com/Jonaswu96/booster.git ~/.claude/skills/booster

# Cursor / project-level skill directory
git clone https://github.com/Jonaswu96/booster.git .cursor/skills/booster
```

Run the local verification suite (zero external dependencies):

```bash
cd ~/.claude/skills/booster
python scripts/run_oracles.py
python tests/test_booster_skill_pack.py
```

### Method 2: Web Platforms (Gemini Gem / Claude Project / Custom GPT)

1. Open the self-contained single-file prompt at [`references/WEB_SINGLE_PROMPT.md`](references/WEB_SINGLE_PROMPT.md).
2. Paste its full contents into the platform's **System Instructions** field (avoid pasting long meta-instructions into a regular user chat box).
3. See [`references/WEB_DEPLOYMENT_GUIDE.md`](references/WEB_DEPLOYMENT_GUIDE.md) for platform-specific notes.

---

## Output Format Example

Every deliverable (except `SKILL` files, where the header immediately follows YAML frontmatter) starts with a compact 3-line summary for rapid review:

<details>
<summary>View 3-line verification header example</summary>

```markdown
- **Default Assumptions**: Single local CSV input (UTF-8 / UTF-8-BOM), read-only processing.
- **Uncovered Scope**: Does not connect to external APIs or modify source files in place.
- **Approval Required**: None (local draft output only).
```

</details>

---

## Rework Capture & Oracles

BOOSTER contains **no background telemetry or automatic upload logic**. All rework logging is local-first and opt-in:

1. **Capture during a session**: When an output has a calculation bug, missed constraint, or missing approval gate, have the assistant fix the issue first, then record a redacted case (or invoke `/booster-retro`).
2. **Store locally** (saved to `.booster_cases/cases.jsonl`, excluded via `.gitignore`):

```bash
# Option A: Import a redacted JSON case exported from your session
python scripts/booster_retro.py capture-json --file case.json

# Option B: Interactive prompt-by-prompt capture
python scripts/booster_retro.py capture --interactive
```

3. **Optionally export a GitHub Issue**:

```bash
python scripts/booster_retro.py export-issue --case-id <case_id> --repo Jonaswu96/booster
```

The exporter applies a second pass of deterministic redaction (phone numbers, IDs, non-example emails, common API keys/PATs, private key headers, cookies, and local user paths), caps URL length to avoid HTTP 414 errors, and outputs a full Markdown fallback block for manual review before submission.

4. **Run deterministic checks**:

```bash
python scripts/run_oracles.py
```

---

## Deletion Sweep

Prompt constraints that compensate for current model limitations tend to become redundant noise as newer models ship. When upgrading your primary model, follow [`references/deletion_sweep.md`](references/deletion_sweep.md):

1. Freeze your real rework cases in `oracles/cases/` as the regression baseline.
2. Temporarily remove a candidate rule from `SKILL.md` and re-evaluate on the newer model.
3. If the newer model passes without regression, remove the rule permanently and log it under *Retired Rules* in [`CHANGELOG.md`](CHANGELOG.md).

---

## Repository Structure

<details>
<summary>Expand directory layout</summary>

```text
booster/
├── SKILL.md                          # Primary protocol specification (name: booster)
├── README.md                         # Project documentation (English)
├── README_zh.md                      # Project documentation (Simplified Chinese)
├── CHANGELOG.md                      # Version history and retired rules log
├── CONTRIBUTING.md                   # Contribution guide and MIT inbound licensing
├── SECURITY.md                       # No-RCE policy and privacy cleanup process
├── LICENSE                           # MIT License
├── assets/
│   ├── booster-logo.png              # Primary syringe emblem with BOOSTER v1.0 mark
│   ├── booster-icon.png              # Square syringe icon (512x512, avatar/badge ready)
│   ├── booster-mark.svg              # 2D mosaic syringe vector emblem
│   ├── booster-hero-light.svg        # Hero banner (light mode)
│   ├── booster-hero-dark.svg         # Hero banner (dark mode)
│   ├── booster-architecture-light.svg# Workflow diagram (light mode)
│   └── booster-architecture-dark.svg # Workflow diagram (dark mode)
├── references/
│   ├── WEB_SINGLE_PROMPT.md          # Self-contained prompt for web Gems/Projects
│   ├── WEB_DEPLOYMENT_GUIDE.md       # Web platform deployment notes
│   ├── clarification.md              # Single-turn clarification guidelines
│   ├── retro_capture.md              # Rework case schema and failure modes
│   ├── executable_oracles.md         # Deterministic oracle check design
│   └── deletion_sweep.md             # Periodic rule pruning protocol
├── oracles/cases/                    # Redacted seed regression cases (JSON)
├── scripts/
│   ├── booster_retro.py              # Local rework capture, redaction, Issue export
│   ├── run_oracles.py                # Deterministic oracle & privacy checker
│   └── intake_issue.py               # Strict zero-PII GitHub Issue parser
├── tests/
│   └── test_booster_skill_pack.py    # Offline regression and compliance test suite
└── .github/
    ├── ISSUE_TEMPLATE/               # Structured rework & deletion-sweep forms
    └── workflows/                    # Least-privilege GitHub Actions CI
```

</details>

---

## Contributing & Security

- Contributions of redacted real-world rework cases (`SEMANTIC_BUG`, `SAV_OVERREACH`) and `Deletion Sweep` reports are welcome. Please review [`CONTRIBUTING.md`](CONTRIBUTING.md) before submitting.
- All CI and local oracle scripts enforce a strict **no-`eval`/no-`exec`** policy and `--strict-no-pii` checks on raw issue bodies. See [`SECURITY.md`](SECURITY.md) for privacy incident cleanup steps.

---

## Acknowledgments

All protocol text, scripts, and tests in this repository are written independently without copying third-party source code or prompt passages. The design draws conceptual reference from decision-theoretic literature (Expected Value of Information, capability-based least privilege, and *The Bitter Lesson*) as well as open-source community discussions around `SKILL.md`, `AGENTS.md`, context isolation, and deterministic guardrails (including projects such as `cursor/plugins`, `obra/superpowers`, `mksglu/context-mode`, `paladini/harness-score`, `orwa-mahmoud/nightshift`, and `shifulegend/claude-ready`).

> **Non-Affiliation:** BOOSTER is an independent open-source project and is not affiliated with, sponsored by, or endorsed by Anthropic, Anysphere (Cursor), OpenAI, Google, or any of the third-party projects mentioned above. Product names are referenced solely to indicate compatibility.

---

## License

This project is released under the [MIT License](LICENSE).
