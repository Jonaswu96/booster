#!/usr/bin/env python3
"""
BOOSTER 仓库离线回归、安全与合规单元测试 (tests/test_booster_skill_pack.py)
"""
import ast
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import booster_retro
import intake_issue
import run_oracles


def _ensure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def run_tests() -> int:
    _ensure_utf8()
    print("=== BOOSTER 仓库单元测试 (15 项) ===")

    # 1. Core 5 executable oracles
    assert run_oracles.run_all_oracles() == 0
    print("[PASS  1/15] run_oracles.py 5 项校验通过 -> OK")

    # 2. CRLF & BOM tolerance + lowercase Agent Skills name rule
    sk_raw = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert run_oracles.check_protocol_frontmatter("\ufeff" + sk_raw.replace("\n", "\r\n")) is True
    assert run_oracles.check_protocol_frontmatter("---\nname: BOOSTER\ndescription: upper\n---\n") is False
    print("[PASS  2/15] SKILL.md Frontmatter 兼容 CRLF/BOM 且强制小写 name -> OK")

    # 3. Exhaustive redaction (assembled dynamically so GitHub Push Protection never false-alarms on test fixtures)
    dirty_blob = (
        '{"win_json": "C:\\\\' + 'Users\\\\demo_user\\\\Desktop\\\\secret.csv", '
        '"win_raw": "C:\\' + 'Users\\demo_user\\a.txt", "unix": "/home/' + 'demo_dev/app.py", '
        '"p": "138' + '12345678", "id": "1101011990' + '0101123X", "em": "boss@' + 'corp.cn", '
        '"safe_em": "user@sub.example.com", '
        '"g": "AIza' + 'SyFakeKey12345678901234567890", '
        '"o": "sk-' + 'ant-api03-abcdefghijklmnopqrstuvwxyz", '
        '"gh": "github_' + 'pat_11ABCDEF0123456789_abcdefghijklmnopqrstuvwxyz0123456789", '
        '"aws": "AKIA' + 'IOSFODNN7EXAMPLE", "hf": "hf_' + 'aBcDeFgHiJkLmNoPqRsTuVwXyZ012345", '
        '"sl": "xoxb' + '-1234567890-1234567890-abcdefghijklmnopqrstuvwx", '
        '"ck": "auth_' + 'token=0123456789abcdef0123456789abcdef01234567", '
        '"pk": "-----BEGIN ' + 'OPENSSH PRIVATE KEY-----"}'
    )
    clean, hits = booster_retro.redact_sensitive_text(dirty_blob)
    assert hits >= 14, (hits, clean)
    assert "user@sub.example.com" in clean
    for leaked in ("demo_user", "demo_dev", "138" + "12345678", "1101011990" + "0101123X", "boss@" + "corp.cn", "AIza" + "SyFake", "github_" + "pat_", "AKIA" + "IOSFODNN7", "hf_" + "aBcDe", "xoxb" + "-", "0123456789abcdef0123456789", "BEGIN " + "OPENSSH"):
        assert leaked not in clean, f"Leaked {leaked}"
    print(f"[PASS  3/15] booster_retro.py 敏感信息脱敏（拦截 {hits} 处，放行示例邮箱） -> OK")

    # 4. URL length cap against HTTP 414
    long_case = {
        "model": "gemini-flash",
        "artifact_type": "GENERAL_DOC",
        "failure_mode": "SEMANTIC_BUG",
        "dirty_input_redacted": "一段较长的脱敏中文业务输入说明" * 30,
        "ai_wrong_behavior": "一段较长的初版问题描述" * 20,
        "human_fix_summary": "一段较长的人工修正说明" * 20,
        "oracle_spec": {"invariant": "总额守恒约束" * 25, "negative_test": "反向测试样本" * 25, "assertion_code": "assert True\n" * 20},
    }
    exp = booster_retro.build_github_issue_url(long_case, "demo/booster")
    assert exp["url_length"] <= booster_retro.MAX_SAFE_GITHUB_URL_LEN and exp["url_truncated"] is True
    assert "### 需满足的业务或安全约束" in exp["markdown_fallback"]
    print(f"[PASS  4/15] build_github_issue_url 长度控制（len={exp['url_length']} <= 5500 + Markdown备份） -> OK")

    # 5. CLI capture-json + duplicate case_id + export-issue placeholder warning
    with tempfile.TemporaryDirectory() as td:
        log_p = Path(td) / "cases.jsonl"
        in_json = Path(td) / "in.json"
        in_json.write_text(json.dumps({
            "case_id": "case_dup_test",
            "model": "claude-sonnet",
            "artifact_type": "GENERAL_DOC",
            "failure_mode": "OVERENGINEERING",
            "dirty_input_redacted": "整理 139" + "12345678 的客户反馈为汇报文档",
            "ai_wrong_behavior": "面向非技术读者使用了较多工程缩写",
            "human_fix_summary": "改用日常用语并补充核对清单",
            "oracle_spec": {"invariant": "非技术文档避免堆砌工程缩写", "negative_test": "含未解释缩写时提示修正", "assertion_code": ""},
        }, ensure_ascii=False), encoding="utf-8")
        r1 = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "booster_retro.py"), "--log", str(log_p), "capture-json", "--file", str(in_json)], capture_output=True, text=True, encoding="utf-8")
        r2 = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "booster_retro.py"), "--log", str(log_p), "capture-json", "--file", str(in_json)], capture_output=True, text=True, encoding="utf-8")
        assert r1.returncode == 0 and r2.returncode == 0
        assert json.loads(r1.stdout)["case_id"] == "case_dup_test"
        assert json.loads(r2.stdout)["case_id"] == "case_dup_test_2"
        r_exp_def = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "booster_retro.py"), "--log", str(log_p), "export-issue", "--case-id", "case_dup_test"], capture_output=True, text=True, encoding="utf-8")
        out_def = json.loads(r_exp_def.stdout)
        assert r_exp_def.returncode == 0 and out_def["warning"] == "" and out_def["github_issue_url"].startswith("https://github.com/Jonaswu96/booster/issues/new?")
        r_exp_ph = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "booster_retro.py"), "--log", str(log_p), "export-issue", "--case-id", "case_dup_test", "--repo", "YOUR_GITHUB_USERNAME/booster"], capture_output=True, text=True, encoding="utf-8")
        assert r_exp_ph.returncode == 0 and "占位符" in json.loads(r_exp_ph.stdout)["warning"]
    print("[PASS  5/15] booster_retro.py capture-json / case_id 去重 / 默认 Jonaswu96 仓库与占位预警 -> OK")

    # 6. intake_issue.py --strict-no-pii blocks raw PII
    leaked_issue = (
        "### 所用模型 (Model)\n\ngpt-5\n\n### 产物类型 (Artifact Type)\n\nWORKFLOW\n\n"
        "### 问题分类 (Failure Mode)\n\nSAV_OVERREACH\n\n### 脱敏后的原始输入 (Redacted Input)\n\n给 138" + "00138000 发短信\n\n"
        "### 初版产出问题 (Initial Issue)\n\n缺少审批节点\n\n### 人工修正方案 (Human Fix)\n\n增加审批节点\n\n"
        "### 需满足的业务或安全约束 (Invariant)\n\n外发前需审批\n\n### 反向测试样本 (Negative Test Case)\n\n无审批应拦截\n"
    )
    _, errs_pii = intake_issue.validate_and_parse_issue(leaked_issue, issue_number=7, strict_no_pii=True)
    assert any("RAW_ISSUE_PII_DETECTED" in e for e in errs_pii), errs_pii
    print("[PASS  6/15] intake_issue.py --strict-no-pii 拦截未脱敏公开 Issue -> OK")

    # 7. intake_issue.py rejects free-text and strips python fences on valid forms
    _, errs_free = intake_issue.validate_and_parse_issue("普通自由文本留言", issue_number=8, strict_no_pii=True)
    assert errs_free
    clean_issue = (
        "### 所用模型 (Model)\n\nclaude-sonnet\n\n### 产物类型 (Artifact Type)\n\nVIBE_PROTO\n\n"
        "### 问题分类 (Failure Mode)\n\nSEMANTIC_BUG\n\n### 脱敏后的原始输入 (Redacted Input)\n\n汇总脱敏账单\n\n"
        "### 初版产出问题 (Initial Issue)\n\n漏算负数调账\n\n### 人工修正方案 (Human Fix)\n\n保留负数调账\n\n"
        "### 需满足的业务或安全约束 (Invariant)\n\n总额守恒\n\n### 反向测试样本 (Negative Test Case)\n\n传入 -2.5 应参与扣减\n\n"
        "### 校验断言或核查规则（可选）\n\n```python\nassert total == 15.3\n```\n"
    )
    parsed_ok, errs_ok = intake_issue.validate_and_parse_issue(clean_issue, issue_number=9, strict_no_pii=True)
    assert not errs_ok and parsed_ok["oracle_spec"]["assertion_code"] == "assert total == 15.3"
    print("[PASS  7/15] intake_issue.py 校验表单结构并剥离代码围栏 -> OK")

    # 8. Issue Form IDs strictly match export URL query params + config.yml has no broken relative URL
    yml_txt = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "rework_oracle_case.yml").read_text(encoding="utf-8")
    form_ids = set(re.findall(r"^\s+id:\s*(\S+)", yml_txt, re.M))
    q_keys = set(urllib.parse.parse_qs(urllib.parse.urlsplit(exp["github_issue_url"]).query).keys())
    assert not (q_keys - form_ids - {"template", "title", "labels"})
    cfg_txt = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(encoding="utf-8")
    assert "../blob/" not in cfg_txt
    print("[PASS  8/15] Issue 表单字段对齐且 config.yml 无非法相对链接 -> OK")

    # 9. WEB_SINGLE_PROMPT.md is self-contained
    web_p = (REPO_ROOT / "references" / "WEB_SINGLE_PROMPT.md").read_text(encoding="utf-8")
    for bad_ref in ("references/", ".booster_cases/", "scripts/", "Python 状态机"):
        assert bad_ref not in web_p, f"WEB_SINGLE_PROMPT.md contains local ref: {bad_ref}"
    print("[PASS  9/15] 网页端单文件指令完全自包含 -> OK")

    # 10. Zero broken internal Markdown file references
    ref_pat = re.compile(r"`((?:\.github|references|scripts|oracles|tests)/[A-Za-z0-9_./-]+|SKILL\.md|README\.md|CONTRIBUTING\.md|CHANGELOG\.md|SECURITY\.md|LICENSE)`")
    for p in REPO_ROOT.rglob("*.md"):
        for m in ref_pat.finditer(p.read_text(encoding="utf-8")):
            tgt = m.group(1)
            if "<" in tgt or "*" in tgt:
                continue
            assert (REPO_ROOT / tgt).exists(), f"Broken ref in {p.relative_to(REPO_ROOT)} -> {tgt}"
    print("[PASS 10/15] 全仓库 Markdown 内部路径引用有效 -> OK")

    # 11. GitHub Actions least-privilege & AST No-eval/exec check
    for wf in (REPO_ROOT / ".github" / "workflows").glob("*.yml"):
        wt = wf.read_text(encoding="utf-8")
        assert "permissions:" in wt and "contents: read" in wt
        assert "/tmp/" not in wt
    for sc in (REPO_ROOT / "scripts").glob("*.py"):
        tree = ast.parse(sc.read_text(encoding="utf-8"), filename=sc.name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in ("eval", "exec")
    print("[PASS 11/15] GitHub Actions 最小权限与脚本零 eval/exec 校验 -> OK")

    # 12. Naming consistency & restrained engineering tone check (zero legacy codename / hyperbolic buzzwords)
    banned_hype_or_legacy = [
        "to-a-telepathy-skill", "toa_retro", ".toa_cases", "/toa-retro", "To-A v4",
        "零幻觉", "第一性原理", "终极目标", "铁律", "升维", "降维", "防翻车", "护城河", "神乎其神", "逼近 AGI",
    ]
    for p in REPO_ROOT.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".json", ".yml") or (p.is_file() and p.name in ("LICENSE", ".gitignore")):
            txt_p = p.read_text(encoding="utf-8")
            for term in banned_hype_or_legacy:
                assert term not in txt_p, f"Found banned legacy/hype term '{term}' in {p.relative_to(REPO_ROOT)}"
    print("[PASS 12/15] BOOSTER 命名统一与克制技术文风校验（零旧代号/零夸大词汇） -> OK")

    # 13. Full-repo compliance, zero PII/citation-tags/unofficial scrapers
    assert (REPO_ROOT / "SECURITY.md").exists() and (REPO_ROOT / "CHANGELOG.md").exists()
    assert not list(REPO_ROOT.rglob("*x_direct_fetcher*"))
    marker = "[" + "cite:"
    for p in REPO_ROOT.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".py", ".json", ".yml", ".txt"):
            txt_p = p.read_text(encoding="utf-8")
            assert marker not in txt_p, f"Residual citation marker in {p}"
            _, pii_hits = booster_retro.redact_sensitive_text(txt_p)
            assert pii_hits == 0, f"Unredacted sensitive content in {p}"
    print("[PASS 13/15] 全仓库合规、零隐私残留与整洁度校验 -> OK")

    # 14. Bilingual READMEs & 2D Mosaic SVG assets integrity (valid XML, zero script/external href, dark/light pair)
    expected_svgs = [
        "assets/booster-mark.svg",
        "assets/booster-hero-light.svg",
        "assets/booster-hero-dark.svg",
        "assets/booster-architecture-light.svg",
        "assets/booster-architecture-dark.svg",
    ]
    for rel_svg in expected_svgs:
        sp = REPO_ROOT / rel_svg
        assert sp.exists(), f"Missing SVG asset: {rel_svg}"
        svg_txt = sp.read_text(encoding="utf-8")
        ET.fromstring(svg_txt)
        assert "<script" not in svg_txt.lower() and not re.search(r"(?:href|src)\s*=\s*['\"]https?://", svg_txt, re.I)

    # Verify PNG syringe icon assets exist and have valid PNG signatures
    for rel_png in ("assets/booster-logo.png", "assets/booster-icon.png"):
        pp = REPO_ROOT / rel_png
        assert pp.exists(), f"Missing PNG asset: {rel_png}"
        assert pp.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {rel_png}"

    en_rd = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    zh_rd = (REPO_ROOT / "README_zh.md").read_text(encoding="utf-8")
    assert "README_zh.md" in en_rd and "README.md" in zh_rd
    for img_ref in ("assets/booster-logo.png", "assets/booster-architecture-dark.svg", "assets/booster-architecture-light.svg"):
        assert img_ref in en_rd and img_ref in zh_rd
    print("[PASS 14/15] 中英文 README 互链、针筒 PNG 图标与 5 份 SVG 资产完整性/安全校验 -> OK")

    # 15. Release readiness: zero leftover username placeholders + README anchor & relative href validation
    for p in REPO_ROOT.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".yml", ".json") or (p.is_file() and p.name in ("LICENSE",)):
            txt_p = p.read_text(encoding="utf-8")
            assert "<YOUR_GITHUB_USERNAME>" not in txt_p, f"Leftover placeholder in {p.relative_to(REPO_ROOT)}"
            assert "OWNER/" not in txt_p, f"Leftover OWNER placeholder in {p.relative_to(REPO_ROOT)}"

    # Verify config.yml contact URL is valid absolute https:// pointing to Jonaswu96/booster
    cfg_y = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(encoding="utf-8")
    assert "https://github.com/Jonaswu96/booster/blob/main/SECURITY.md" in cfg_y

    # Verify EVERY #anchor and local href/src in README.md and README_zh.md resolves cleanly
    def _gh_slug(heading: str) -> str:
        s = heading.strip().lower()
        s = re.sub(r"[^\w\u4e00-\u9fff\s-]", "", s)
        s = re.sub(r"\s", "-", s)
        return s

    for rd_name in ("README.md", "README_zh.md"):
        rd_txt = (REPO_ROOT / rd_name).read_text(encoding="utf-8")
        valid_slugs = {_gh_slug(h) for h in re.findall(r"^#{1,6}\s+(.+)$", rd_txt, re.M)}
        for anc in re.findall(r'href="#([^"]+)"', rd_txt):
            assert anc in valid_slugs, f"Broken anchor #{anc} in {rd_name} (valid: {sorted(valid_slugs)})"
        for href in re.findall(r'(?:href|src|srcset)="([^"#][^"]*)"', rd_txt):
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            assert (REPO_ROOT / href).exists(), f"Broken local link '{href}' in {rd_name}"
        for md_link in re.findall(r"\]\(([^)#][^)]*)\)", rd_txt):
            if md_link.startswith(("http://", "https://", "mailto:")):
                continue
            assert (REPO_ROOT / md_link).exists(), f"Broken markdown link '{md_link}' in {rd_name}"
    print("[PASS 15/15] Jonaswu96 仓库地址替换完整 + README 全部锚点与站内链接零断链 -> OK")

    print("\nALL 15 BOOSTER REPOSITORY TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
