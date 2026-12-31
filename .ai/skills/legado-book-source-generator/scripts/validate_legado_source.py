#!/usr/bin/env python3
"""校验 Legado / 阅读Sigma JSON 书源的结构与规则完整性。"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

VALID_TYPES = {0, 1, 2, 3, 4}
PLACEHOLDERS = ("__SITE_NAME__", "__BASE_URL__", "__COMMENT__", "__GROUP__")


def check_source(source, index, allow_incomplete, errors, warnings):
    prefix = f"[{index}]"
    if not isinstance(source, dict):
        errors.append(f"{prefix} 不是 JSON 对象")
        return

    if "html" in source and "bookSourceType" not in source:
        errors.append(
            f"{prefix} 含 html 字段且缺少 bookSourceType，可能是 FlutterJSBridge/轻悦时光书源；"
            "请使用 book-source-generator skill"
        )
        return

    serialized = json.dumps(source, ensure_ascii=False)
    for token in PLACEHOLDERS:
        if token in serialized:
            errors.append(f"{prefix} 仍有模板占位符 {token}")

    name = source.get("bookSourceName")
    if not isinstance(name, str) or not name.strip():
        errors.append(f"{prefix} bookSourceName 为空")

    url = source.get("bookSourceUrl")
    parsed = urlparse(url) if isinstance(url, str) else None
    if not parsed or parsed.scheme not in ("http", "https") or not parsed.netloc:
        errors.append(f"{prefix} bookSourceUrl 不是合法的 http(s) 地址")

    source_type = source.get("bookSourceType")
    if not isinstance(source_type, int) or isinstance(source_type, bool) or source_type not in VALID_TYPES:
        errors.append(f"{prefix} bookSourceType 必须是 0-4 的整数")

    header = source.get("header")
    if header:
        try:
            parsed_header = json.loads(header) if isinstance(header, str) else header
            if not isinstance(parsed_header, dict):
                raise ValueError("header 不是对象")
        except Exception as exc:
            errors.append(f"{prefix} header 不是合法 JSON 对象：{exc}")

    explore_url = source.get("exploreUrl")
    explore_entries = []
    if explore_url:
        try:
            parsed_explore = json.loads(explore_url) if isinstance(explore_url, str) else explore_url
            if not isinstance(parsed_explore, list):
                raise ValueError("exploreUrl 不是数组")
            for entry in parsed_explore:
                if not isinstance(entry, dict) or not entry.get("title") or not entry.get("url"):
                    raise ValueError("每个发现项都需要 title 和 url")
                explore_entries.append(entry)
        except Exception as exc:
            errors.append(f"{prefix} exploreUrl 不是合法发现列表 JSON：{exc}")

    pattern = source.get("bookUrlPattern")
    if pattern:
        try:
            re.compile(pattern)
        except re.error as exc:
            errors.append(f"{prefix} bookUrlPattern 不是合法正则：{exc}")

    cover_js = source.get("coverDecodeJs")
    if isinstance(cover_js, str) and cover_js.lstrip().startswith("@js:"):
        errors.append(f"{prefix} coverDecodeJs 必须是不带 @js: 前缀的原始 JS")

    search_url = source.get("searchUrl")
    if isinstance(search_url, str) and search_url and "{{key}}" not in search_url:
        if not search_url.lstrip().startswith(("@js:", "<js>")):
            warnings.append(f"{prefix} searchUrl 未包含 {{{{key}}}}，请确认关键词处理方式")

    if explore_entries:
        for entry in explore_entries:
            if "{{page}}" not in str(entry.get("url", "")):
                warnings.append(f"{prefix} 发现项“{entry.get('title')}”的 URL 未使用 {{{{page}}}}")
                break
    elif source.get("enabledExplore", True):
        warnings.append(f"{prefix} enabledExplore=true 但 exploreUrl 为空")

    rule_sections = ("ruleSearch", "ruleExplore", "ruleBookInfo", "ruleToc", "ruleContent")
    for section in rule_sections:
        value = source.get(section)
        if value is not None and not isinstance(value, dict):
            errors.append(f"{prefix} {section} 必须是对象")

    if not allow_incomplete:
        if not search_url:
            errors.append(f"{prefix} searchUrl 为空")
        required = {
            "ruleSearch": ("bookList", "name", "bookUrl"),
            "ruleBookInfo": ("name",),
            "ruleToc": ("chapterList", "chapterName", "chapterUrl"),
            "ruleContent": ("content",),
        }
        for section, fields in required.items():
            obj = source.get(section)
            if not isinstance(obj, dict):
                errors.append(f"{prefix} 缺少 {section}")
                continue
            for field in fields:
                value = obj.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{prefix} {section}.{field} 为空")


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 Legado JSON 书源")
    parser.add_argument("file", help="书源 JSON 文件")
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="允许脚手架中的空规则（仅做结构校验）",
    )
    args = parser.parse_args()

    path = Path(args.file)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"错误：无法读取或解析 {path}：{exc}", file=sys.stderr)
        return 1

    errors = []
    warnings = []
    if not isinstance(data, list) or not data:
        errors.append("顶层必须是非空 JSON 数组")
    else:
        for i, source in enumerate(data, 1):
            check_source(source, i, args.allow_incomplete, errors, warnings)

    print(f"文件：{path}")
    print(f"书源数量：{len(data) if isinstance(data, list) else 0}")
    for i, source in enumerate(data if isinstance(data, list) else [], 1):
        if isinstance(source, dict):
            print(
                f"  [{i}] {source.get('bookSourceName', '?')} | "
                f"type={source.get('bookSourceType', '?')} | {source.get('bookSourceUrl', '?')}"
            )
    for message in warnings:
        print(f"警告：{message}")
    for message in errors:
        print(f"错误：{message}", file=sys.stderr)

    if errors:
        print(f"校验失败：{len(errors)} 个错误，{len(warnings)} 个警告", file=sys.stderr)
        return 1
    print(f"校验通过：0 个错误，{len(warnings)} 个警告")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
