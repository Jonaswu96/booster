#!/usr/bin/env python3
"""
BOOSTER 社区返工 Issue 校验与转换工具 (scripts/intake_issue.py)

设计约定：
  1. 不会对社区提交的 `assertion_code` 调用 eval() 或 exec()；
  2. 开启 `--strict-no-pii`（CI 默认启用）时，先检查原始 Issue 正文，若命中疑似未脱敏隐私、密钥或本机路径，
     立即返回非 0 退出码阻断流程；
  3. 自动剥离 GitHub Issue Form 附加的代码围栏，校验必填字段与合法枚举值。
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import booster_retro as br

CASES_DIR = REPO_ROOT / "oracles" / "cases"


def _ensure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def parse_issue_form_markdown(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    cur_key = ""
    buf: list[str] = []
    for line in (body or "").replace("\r\n", "\n").splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            if cur_key:
                sections[cur_key] = "\n".join(buf).strip()
            cur_key = m.group(1).strip()
            buf = []
        else:
            buf.append(line)
    if cur_key:
        sections[cur_key] = "\n".join(buf).strip()
    return sections


def _strip_code_fence(text: str) -> str:
    t = (text or "").strip()
    m = re.match(r"^```[A-Za-z0-9_-]*[ \t]*\n(.*?)\n```$", t, re.S)
    return m.group(1).strip() if m else t


def _pick(sec: dict[str, str], *keywords: str, default: str = "") -> str:
    for k, v in sec.items():
        kl = k.lower()
        if any(kw.lower() in kl for kw in keywords):
            val = v.strip()
            if val and val != "_No response_":
                return val
    return default


def validate_and_parse_issue(body: str, issue_number: int = 0, strict_no_pii: bool = False) -> tuple[dict, list[str]]:
    errors: list[str] = []
    raw_body = (body or "").strip()
    if not raw_body:
        return {}, ["EMPTY_ISSUE_BODY: Issue 正文为空"]

    _, raw_pii_hits = br.redact_sensitive_text(raw_body)
    if strict_no_pii and raw_pii_hits > 0:
        errors.append(
            f"RAW_ISSUE_PII_DETECTED: 原始 Issue 正文命中 {raw_pii_hits} 处疑似未脱敏隐私、密钥或路径，请先清理公开正文与编辑历史后再处理。"
        )

    sec = parse_issue_form_markdown(raw_body)
    if not sec:
        errors.append("INVALID_ISSUE_FORMAT: 未检测到结构化 Issue 表单分节")
        return {}, errors

    raw_atype_val = _pick(sec, "产物类型", "产物形态", "artifact")
    raw_fmode_val = _pick(sec, "问题分类", "失败模式", "failure")
    raw_atype = raw_atype_val.split()[0].strip() if raw_atype_val else ""
    raw_fmode = raw_fmode_val.split()[0].strip() if raw_fmode_val else ""
    dirty_in = _pick(sec, "脱敏后的原始输入", "脱敏后的真实脏输入", "redacted input", "dirty input")
    ai_wrong = _pick(sec, "初版产出问题", "AI 首版错在哪里", "initial issue", "wrong")
    human_fix = _pick(sec, "人工修正方案", "人类最终如何修正", "human fix")
    inv = _pick(sec, "需满足的业务或安全约束", "核心业务或安全不变量", "invariant")
    neg = _pick(sec, "反向测试样本", "反向失败样本", "negative")
    code = _strip_code_fence(_pick(sec, "校验断言", "可执行断言", "assertion"))

    if raw_atype not in br.VALID_ARTIFACT_TYPES:
        errors.append(f"INVALID_ARTIFACT_TYPE: '{raw_atype}' 不在允许枚举 {br.VALID_ARTIFACT_TYPES} 内")
    if raw_fmode not in br.VALID_FAILURE_MODES:
        errors.append(f"INVALID_FAILURE_MODE: '{raw_fmode}' 不在允许枚举 {br.VALID_FAILURE_MODES} 内")
    for fname, fval in (
        ("dirty_input_redacted", dirty_in),
        ("ai_wrong_behavior", ai_wrong),
        ("human_fix_summary", human_fix),
        ("oracle_spec.invariant", inv),
        ("oracle_spec.negative_test", neg),
    ):
        if not fval:
            errors.append(f"MISSING_REQUIRED_FIELD: 缺少必填字段 {fname}")

    today = datetime.date.today().strftime("%Y%m%d")
    cid = f"case_gh_{issue_number}" if issue_number > 0 else f"case_{today}_community"

    raw_case = {
        "case_id": cid,
        "source": f"github_issue#{issue_number}" if issue_number > 0 else "community_issue",
        "model": _pick(sec, "模型", "model", default="unknown"),
        "artifact_type": raw_atype if raw_atype in br.VALID_ARTIFACT_TYPES else "OTHER",
        "failure_mode": raw_fmode if raw_fmode in br.VALID_FAILURE_MODES else "SEMANTIC_BUG",
        "dirty_input_redacted": dirty_in,
        "ai_wrong_behavior": ai_wrong,
        "human_fix_summary": human_fix,
        "oracle_spec": {
            "invariant": inv,
            "negative_test": neg,
            "assertion_code": code,
        },
        "oracle_type": "community_spec",
    }
    sanitized, _ = br.sanitize_case_dict(raw_case)
    return sanitized, errors


def main() -> int:
    _ensure_utf8()
    p = argparse.ArgumentParser(description="Validate and parse a GitHub rework case issue into JSON")
    p.add_argument("--issue-body-file", required=True)
    p.add_argument("--issue-number", type=int, default=0)
    p.add_argument("--out-dir", default=str(CASES_DIR))
    p.add_argument("--strict-no-pii", action="store_true", help="原始 Issue 含未脱敏敏感信息时返回非 0 退出码")
    args = p.parse_args()

    body = Path(args.issue_body_file).read_text(encoding="utf-8-sig")
    case, errors = validate_and_parse_issue(body, issue_number=args.issue_number, strict_no_pii=args.strict_no_pii)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_p = out_dir / f"{case['case_id']}.json"
    out_p.write_text(json.dumps(case, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "written": str(out_p), "case_id": case["case_id"], "redaction_hits": case["redaction_hits"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
