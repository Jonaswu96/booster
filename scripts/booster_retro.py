#!/usr/bin/env python3
"""
BOOSTER 本地返工用例记录、脱敏扫描与 GitHub Issue 导出工具 (scripts/booster_retro.py)

设计约定：
  - 仅依赖 Python 标准库，无任何后台网络上报；
  - 本地记录默认写入 `.booster_cases/cases.jsonl`（已在 `.gitignore` 中排除）；
  - 对常见 PII（手机号、身份证号、非示例邮箱）、主流平台密钥/Token、私钥头、Cookie 凭证及
    Windows/macOS/Linux 个人路径执行确定性脱敏；
  - 导出 GitHub Issue 预填链接时自动控制长度不超过 5500 字符（规避 HTTP 414），并附完整 Markdown 文本。
"""
import argparse
import datetime
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCAL_LOG = REPO_ROOT / ".booster_cases" / "cases.jsonl"
DEFAULT_REPO = "Jonaswu96/booster"
MAX_SAFE_GITHUB_URL_LEN = 5500

VALID_FAILURE_MODES = (
    "SEMANTIC_BUG",
    "SAV_OVERREACH",
    "CONTEXT_BLEED",
    "MISSING_CONSTRAINT",
    "OVERENGINEERING",
    "PREMISE_BLINDNESS",
)
VALID_ARTIFACT_TYPES = ("GENERAL_DOC", "VIBE_PROTO", "WORKFLOW", "SKILL", "PRD", "HTML_UI", "OTHER")

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"), "<PRIVATE_KEY_MASKED>"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "<GEMINI_KEY_MASKED>"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "<API_KEY_MASKED>"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "<GITHUB_PAT_MASKED>"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "<GITHUB_TOKEN_MASKED>"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "<AWS_KEY_MASKED>"),
    (re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"), "<HF_TOKEN_MASKED>"),
    (re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{15,}\b"), "<SLACK_TOKEN_MASKED>"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}", re.I), "Bearer <TOKEN_MASKED>"),
    (re.compile(r"\b(?:auth_token|ct0)\s*=\s*[0-9a-fA-F]{20,}\b", re.I), "<COOKIE_TOKEN_MASKED>"),
    (re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"), "<ID_MASKED>"),
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "<PHONE_MASKED>"),
    (
        re.compile(
            r"\b[A-Za-z0-9._%+-]+@(?!(?:[A-Za-z0-9-]+\.)*(?:example\.com|example\.org|test\.local|placeholder\.local)\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            re.I,
        ),
        "user@example.com",
    ),
    # Handles BOTH single-escaped (C:\Users\<USER>) AND JSON double-escaped (C:\\Users\\<USER>) Windows paths.
    (re.compile(r"[A-Za-z]:\\{1,2}Users\\{1,2}(?!<USER>)[^\\\s\"',;]+"), r"C:\Users\<USER>"),
    (re.compile(r"/(?:Users|home)/(?!<USER>)[^/\s\"',;]+"), "/home/<USER>"),
]


def _ensure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def redact_sensitive_text(text: str) -> tuple[str, int]:
    """执行确定性脱敏，返回 (脱敏后文本, 替换次数)。"""
    out = text or ""
    total_hits = 0
    for pat, repl in SECRET_PATTERNS:
        out, cnt = pat.subn(lambda _m, _r=repl: _r, out)
        total_hits += cnt
    return out, total_hits


def sanitize_case_dict(raw: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """递归对返工用例执行脱敏并规范枚举字段。"""
    hits = 0

    def _walk(v: Any) -> Any:
        nonlocal hits
        if isinstance(v, str):
            clean, c = redact_sensitive_text(v)
            hits += c
            return clean
        if isinstance(v, list):
            return [_walk(x) for x in v]
        if isinstance(v, dict):
            return {k: _walk(val) for k, val in v.items()}
        return v

    cleaned = _walk(dict(raw))
    today = datetime.date.today().strftime("%Y%m%d")
    if not cleaned.get("case_id"):
        slug = re.sub(r"[^a-z0-9]+", "_", str(cleaned.get("failure_mode", "case")).lower()).strip("_")
        cleaned["case_id"] = f"case_{today}_{slug}_{datetime.datetime.now().strftime('%H%M%S')}"
    if cleaned.get("artifact_type") not in VALID_ARTIFACT_TYPES:
        cleaned["artifact_type"] = "OTHER"
    if cleaned.get("failure_mode") not in VALID_FAILURE_MODES:
        cleaned["failure_mode"] = "SEMANTIC_BUG"
    cleaned.setdefault("captured_at", datetime.datetime.now().isoformat(timespec="seconds"))
    cleaned["redaction_hits"] = hits
    return cleaned, hits


def append_local_case(case_obj: dict[str, Any], log_path: Path = DEFAULT_LOCAL_LOG) -> tuple[dict[str, Any], int]:
    sanitized, hits = sanitize_case_dict(case_obj)
    existing_ids = {r.get("case_id") for r in load_local_cases(log_path)}
    base_id = sanitized["case_id"]
    suffix = 2
    while sanitized["case_id"] in existing_ids:
        sanitized["case_id"] = f"{base_id}_{suffix}"
        suffix += 1
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(sanitized, ensure_ascii=False) + "\n")
    return sanitized, hits


def load_local_cases(log_path: Path = DEFAULT_LOCAL_LOG) -> list[dict[str, Any]]:
    if not log_path.exists():
        return []
    rows = []
    for line in log_path.read_text(encoding="utf-8-sig").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            rows.append(json.loads(s))
        except Exception:
            continue
    return rows


def render_issue_markdown(case_obj: dict[str, Any]) -> str:
    """生成可直接粘贴至 GitHub Issue 的脱敏 Markdown 文本。"""
    s, _ = sanitize_case_dict(case_obj)
    o = s.get("oracle_spec") or {}
    lines = [
        f"### 所用模型 (Model)\n\n{s.get('model', 'unknown')}",
        f"### 产物类型 (Artifact Type)\n\n{s.get('artifact_type', 'OTHER')}",
        f"### 问题分类 (Failure Mode)\n\n{s.get('failure_mode', 'SEMANTIC_BUG')}",
        f"### 脱敏后的原始输入 (Redacted Input)\n\n{s.get('dirty_input_redacted', '')}",
        f"### 初版产出问题 (Initial Issue)\n\n{s.get('ai_wrong_behavior', '')}",
        f"### 人工修正方案 (Human Fix)\n\n{s.get('human_fix_summary', '')}",
        f"### 需满足的业务或安全约束 (Invariant)\n\n{o.get('invariant', '')}",
        f"### 反向测试样本 (Negative Test Case)\n\n{o.get('negative_test', '')}",
    ]
    if o.get("assertion_code"):
        lines.append(f"### 校验断言或核查规则（可选）\n\n```python\n{o['assertion_code']}\n```")
    return "\n\n".join(lines)


def build_github_issue_url(case_obj: dict[str, Any], repo_slug: str) -> dict[str, Any]:
    """生成长度受控（<= 5500 字符）的预填 GitHub Issue 链接，并附带完整 Markdown 备份文本。"""
    sanitized, _ = sanitize_case_dict(case_obj)
    oracle = sanitized.get("oracle_spec") or {}
    title = f"[Rework Case] [{sanitized.get('failure_mode', 'OTHER')}] {str(sanitized.get('ai_wrong_behavior', ''))[:60]}"
    params = {
        "template": "rework_oracle_case.yml",
        "title": title,
        "labels": "rework-case,needs-review",
        "model": str(sanitized.get("model", ""))[:60],
        "artifact_type": str(sanitized.get("artifact_type", "VIBE_PROTO")),
        "failure_mode": str(sanitized.get("failure_mode", "SEMANTIC_BUG")),
        "dirty_input": str(sanitized.get("dirty_input_redacted", "")),
        "ai_wrong": str(sanitized.get("ai_wrong_behavior", "")),
        "human_fix": str(sanitized.get("human_fix_summary", "")),
        "oracle_invariant": str(oracle.get("invariant", "")),
        "oracle_negative": str(oracle.get("negative_test", "")),
        "oracle_code": str(oracle.get("assertion_code", "")),
    }

    def _encode(p_dict: dict[str, str]) -> str:
        qs = urllib.parse.urlencode(p_dict, quote_via=urllib.parse.quote)
        return f"https://github.com/{repo_slug.strip('/')}/issues/new?{qs}"

    url = _encode(params)
    truncated = False
    trim_order = ("oracle_code", "dirty_input", "ai_wrong", "human_fix", "oracle_invariant", "oracle_negative")
    while len(url) > MAX_SAFE_GITHUB_URL_LEN:
        truncated = True
        changed = False
        for k in trim_order:
            if len(params[k]) > 45:
                params[k] = params[k][: max(40, int(len(params[k]) * 0.65))].rstrip() + "…(详见下方完整Markdown)"
                changed = True
                url = _encode(params)
                if len(url) <= MAX_SAFE_GITHUB_URL_LEN:
                    break
        if not changed:
            break

    warning = ""
    if "YOUR_GITHUB_USERNAME" in repo_slug or "OWNER/" in repo_slug:
        warning = "检测到占位符仓库地址，请传入真实的 --repo（如 Jonaswu96/booster）。"

    return {
        "case_id": sanitized["case_id"],
        "github_issue_url": url,
        "url_length": len(url),
        "url_truncated": truncated,
        "warning": warning,
        "markdown_fallback": render_issue_markdown(sanitized),
        "sanitized_case": sanitized,
    }


def _interactive_capture_dict() -> dict[str, Any]:
    print("=== BOOSTER 返工用例录入（回车采用默认值，自动脱敏写本地） ===")
    model = input("1. 所用模型 [默认 gemini-flash] > ").strip() or "gemini-flash"
    atype = input(f"2. 产物类型 {VALID_ARTIFACT_TYPES} [默认 GENERAL_DOC] > ").strip().upper() or "GENERAL_DOC"
    fmode = input(f"3. 问题分类 {VALID_FAILURE_MODES} [默认 SEMANTIC_BUG] > ").strip().upper() or "SEMANTIC_BUG"
    dirty = input("4. 原始输入与最小上下文（将自动脱敏）> ").strip()
    wrong = input("5. 初版产出问题 > ").strip()
    fix = input("6. 人工修正方案 > ").strip()
    inv = input("7. 需满足的业务或安全约束 > ").strip()
    neg = input("8. 反向测试样本 > ").strip()
    code = input("9. 校验断言或核查规则（可选，直接回车跳过）> ").strip()
    return {
        "model": model,
        "artifact_type": atype,
        "failure_mode": fmode,
        "dirty_input_redacted": dirty,
        "ai_wrong_behavior": wrong,
        "human_fix_summary": fix,
        "oracle_spec": {"invariant": inv, "negative_test": neg, "assertion_code": code},
    }


def main() -> int:
    _ensure_utf8()
    p = argparse.ArgumentParser(description="BOOSTER Local Rework Capture & GitHub Issue Exporter")
    p.add_argument("--log", default=str(DEFAULT_LOCAL_LOG), help="本地 JSONL 路径（默认 .booster_cases/cases.jsonl）")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_cap = sub.add_parser("capture", help="记录一条返工用例（支持 --interactive 交互录入）")
    p_cap.add_argument("--interactive", action="store_true", help="交互式逐题录入")
    p_cap.add_argument("--case-id", default="")
    p_cap.add_argument("--model", default="")
    p_cap.add_argument("--artifact-type", default="VIBE_PROTO", choices=VALID_ARTIFACT_TYPES)
    p_cap.add_argument("--failure-mode", default="SEMANTIC_BUG", choices=VALID_FAILURE_MODES)
    p_cap.add_argument("--dirty-input", default="")
    p_cap.add_argument("--ai-wrong", default="")
    p_cap.add_argument("--human-fix", default="")
    p_cap.add_argument("--invariant", default="")
    p_cap.add_argument("--negative-test", default="")
    p_cap.add_argument("--assertion-code", default="")
    p_cap.add_argument("--rework-minutes", type=int, default=5)

    p_cj = sub.add_parser("capture-json", help="从 JSON 文件导入一条返工用例")
    p_cj.add_argument("--file", required=True, help="JSON 文件路径（传 - 从标准输入读取）")

    p_exp = sub.add_parser("export-issue", help="导出为脱敏 GitHub Issue 预填链接与 Markdown 文本")
    p_exp.add_argument("--case-id", required=True)
    p_exp.add_argument("--repo", default=DEFAULT_REPO, help="GitHub 仓库地址（默认 Jonaswu96/booster）")

    p_rd = sub.add_parser("redact-check", help="扫描文件敏感信息（无命中返回退出码 0）")
    p_rd.add_argument("--file", required=True)

    sub.add_parser("list", help="查看本地已记录的返工用例")

    args = p.parse_args()
    log_p = Path(args.log)

    if args.cmd == "capture":
        if args.interactive:
            obj = _interactive_capture_dict()
        else:
            missing = [k for k in ("model", "dirty_input", "ai_wrong", "human_fix", "invariant", "negative_test") if not getattr(args, k)]
            if missing:
                print(f"[ERROR] 非交互模式缺少必填参数: {missing}（也可使用 --interactive 或 capture-json）", file=sys.stderr)
                return 2
            obj = {
                "case_id": args.case_id,
                "model": args.model,
                "artifact_type": args.artifact_type,
                "failure_mode": args.failure_mode,
                "dirty_input_redacted": args.dirty_input,
                "ai_wrong_behavior": args.ai_wrong,
                "human_fix_summary": args.human_fix,
                "oracle_spec": {
                    "invariant": args.invariant,
                    "negative_test": args.negative_test,
                    "assertion_code": args.assertion_code,
                },
                "rework_minutes_lost": args.rework_minutes,
            }
        saved, hits = append_local_case(obj, log_path=log_p)
        print(json.dumps({"saved_to": str(log_p), "case_id": saved["case_id"], "redaction_hits": hits}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "capture-json":
        raw_txt = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
        obj = json.loads(raw_txt)
        if not isinstance(obj, dict):
            print("[ERROR] JSON 顶层必须是对象", file=sys.stderr)
            return 2
        saved, hits = append_local_case(obj, log_path=log_p)
        print(json.dumps({"saved_to": str(log_p), "case_id": saved["case_id"], "redaction_hits": hits}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "list":
        rows = load_local_cases(log_p)
        print(json.dumps([{"case_id": r.get("case_id"), "failure_mode": r.get("failure_mode"), "model": r.get("model")} for r in rows], ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "export-issue":
        rows = load_local_cases(log_p)
        target = next((r for r in rows if r.get("case_id") == args.case_id), None)
        if not target:
            print(f"[ERROR] 未找到 case_id={args.case_id}", file=sys.stderr)
            return 1
        out = build_github_issue_url(target, repo_slug=args.repo)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "redact-check":
        txt = Path(args.file).read_text(encoding="utf-8-sig")
        _, hits = redact_sensitive_text(txt)
        print(json.dumps({"file": args.file, "sensitive_hits": hits, "clean": hits == 0}, ensure_ascii=False))
        return 0 if hits == 0 else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
