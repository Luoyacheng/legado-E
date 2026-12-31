#!/usr/bin/env python3
"""生成 Legado / 阅读Sigma 书源脚手架（仅替换模板占位符，不编造站点规则）。"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

TYPE_MAP = {"text": 0, "audio": 1, "image": 2, "file": 3, "video": 4}
GROUP_MAP = {"text": "小说", "audio": "音频", "image": "图片", "file": "文件", "video": "视频"}
TWO_PART_TLDS = {
    "com.cn", "net.cn", "org.cn", "gov.cn", "edu.cn",
    "com.hk", "com.tw", "com.au", "co.uk", "co.jp", "com.sg",
}


def derive_site_key(host: str) -> str:
    host = host.lower().strip(".")
    host = re.sub(r"^(www|m|mobile)\.", "", host)
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in TWO_PART_TLDS:
        return parts[-3]
    if len(parts) >= 2:
        return parts[-2]
    return parts[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 Legado JSON 书源脚手架")
    parser.add_argument("url", help="站点入口 URL，例如 https://example.com")
    parser.add_argument("-o", "--output", default="sources", help="输出目录，默认 sources")
    parser.add_argument("-n", "--name", help="输出文件名（不含 .json），默认取域名主体")
    parser.add_argument("--source-name", help="书源显示名，默认取域名主体首字母大写")
    parser.add_argument("--type", choices=sorted(TYPE_MAP), default="text", help="书源类型，默认 text")
    parser.add_argument("--group", help="书源分组，默认按类型选择")
    parser.add_argument("--comment", help="书源注释")
    parser.add_argument("--force", action="store_true", help="覆盖已存在文件")
    args = parser.parse_args()

    parsed = urlparse(args.url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        print("错误：URL 必须是 http(s) 地址", file=sys.stderr)
        return 1

    base_url = f"{parsed.scheme}://{parsed.netloc}"
    site_key = derive_site_key(parsed.netloc)
    stem = (args.name or site_key).strip()
    if stem.endswith(".json"):
        stem = stem[:-5]
    if not stem or "/" in stem or "\\" in stem:
        print("错误：文件名不合法", file=sys.stderr)
        return 1

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{stem}.json"
    if output_path.exists() and not args.force:
        print(f"错误：文件已存在：{output_path}（使用 --force 覆盖）", file=sys.stderr)
        return 1

    template_path = Path(__file__).resolve().parent.parent / "assets" / "template-legado.json"
    data = json.loads(template_path.read_text(encoding="utf-8"))
    source = data[0]
    site_name = args.source_name or site_key.capitalize()
    group = args.group or GROUP_MAP[args.type]
    comment = args.comment or (
        f"TODO: 按真实页面/接口填写规则；测试产物保存到 .bxsk-work/{stem}/；"
        "生成后无需模拟器验收。"
    )

    source["bookSourceName"] = site_name
    source["bookSourceUrl"] = base_url
    source["bookSourceType"] = TYPE_MAP[args.type]
    source["bookSourceGroup"] = group
    source["bookSourceComment"] = comment
    source["lastUpdateTime"] = int(time.time() * 1000)

    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"已生成脚手架：{output_path}")
    print(f"书源名称：{site_name}")
    print(f"源站：{base_url}")
    print(f"类型：{args.type}（bookSourceType={TYPE_MAP[args.type]}）")
    print("下一步：")
    print("1. 实测搜索/详情/目录/正文或播放接口，并保存样本到 .bxsk-work/<源名>/。")
    print("2. 按 references/legado-format.md、video-sources.md、cover-decoding.md 填写规则。")
    print(f"3. 运行：python scripts/validate_legado_source.py {output_path}")
    print("4. 无需模拟器验收；用真实 HTTP/JSON/JS 检查验证。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
