#!/usr/bin/env python3
"""简化生成入口：python generate_book_source.py <URL> [文件名]"""

import sys
from pathlib import Path

# 添加当前目录到路径
current_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(current_dir))

from generator import BookSourceGenerator


def main():
    if len(sys.argv) < 2:
        print("错误: 请提供URL参数", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]
    custom_name = sys.argv[2] if len(sys.argv) > 2 else None

    # 输出目录 - 当前工作目录下的 sources 文件夹
    output_dir = Path.cwd() / "sources"

    # 模板位于技能根目录的 assets 目录
    template_path = current_dir.parent / "assets" / "template.html"

    generator = BookSourceGenerator(template_path)
    result = generator.generate(url, output_dir, custom_name)

    print("书源生成成功！")
    print(f"文件路径: {result['path']}")
    print(f"站点名称: {result['site_info']['SITE_NAME']}")
    print(f"基础URL: {result['site_info']['BASE_URL']}")
    print("\n下一步：")
    print("1. 打开生成的文件")
    print("2. 根据网站结构实现 search, info, chapter, content 等函数")
    print("3. 测试书源功能")


if __name__ == '__main__':
    main()
