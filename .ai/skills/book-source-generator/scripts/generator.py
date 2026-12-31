#!/usr/bin/env python3
"""
书源生成器
根据用户提供的网址快速生成书源文件（模板脚手架）。
重要：必须先使用 analyze_website.py 分析网站结构！
"""

import sys
import argparse
from pathlib import Path
from urllib.parse import urlparse


class BookSourceGenerator:
    def __init__(self, template_path):
        self.template_path = template_path
        self.load_template()

    def load_template(self):
        with open(self.template_path, 'r', encoding='utf-8') as f:
            self.template = f.read()

    def extract_site_info(self, url):
        """从URL中提取站点信息"""
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        # 提取站点名称
        hostname = parsed.netloc.replace('www.', '')
        parts = hostname.split('.')
        if len(parts) >= 2:
            site_name = parts[-2]  # 使用主域名部分
        else:
            site_name = hostname
        site_name = site_name.capitalize()

        return {
            'BASE_URL': base_url,
            'SITE_NAME': site_name,
            'FULL_URL': url,
            'HOSTNAME': hostname
        }

    def generate_filename(self, hostname):
        """生成文件名"""
        parts = hostname.split('.')
        if len(parts) >= 2:
            filename = parts[-2]
        else:
            filename = hostname.replace('.', '')
        filename = filename.lower()
        return f"{filename}.html"

    def generate(self, url, output_dir=None, custom_name=None):
        """生成书源文件"""
        site_info = self.extract_site_info(url)

        # 替换模板中的占位符
        content = self.template
        for key, value in site_info.items():
            content = content.replace(f"{{{{{key}}}}}", value)

        # 确定输出路径
        if output_dir is None:
            output_dir = Path.cwd() / "sources"
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # 生成文件名
        if custom_name:
            filename = custom_name if custom_name.endswith('.html') else f"{custom_name}.html"
        else:
            filename = self.generate_filename(site_info['HOSTNAME'])

        output_path = output_dir / filename

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return {
            'path': str(output_path),
            'site_info': site_info,
            'filename': filename
        }


def print_instructions(url):
    """打印操作指南"""
    print("\n" + "=" * 60)
    print("重要！书源开发步骤")
    print("=" * 60)
    print("1. 分析网站结构（必须先做！）")
    print(f"   python analyze_website.py {url}")
    print("\n2. 根据分析结果，编辑生成的文件")
    print("   - 修改 search() 函数的搜索URL和解析逻辑")
    print("   - 修改 info() 函数的书籍详情解析")
    print("   - 修改 chapter() 函数的章节列表解析")
    print("   - 修改 content() 函数的章节内容解析")
    print("   - 完善 getfinds() 与 find() 函数的分类逻辑")
    print("\n3. 测试书源")
    print("   将生成的HTML文件导入书源应用中测试")
    print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(description='书源生成器')
    parser.add_argument('url', help='网站URL')
    parser.add_argument('-o', '--output', help='输出目录')
    parser.add_argument('-n', '--name', help='自定义文件名（不含后缀）')
    parser.add_argument('-t', '--template', help='模板文件路径')
    parser.add_argument('-a', '--analyze', action='store_true', help='先运行网站分析')

    args = parser.parse_args()

    if args.template:
        template_path = Path(args.template)
    else:
        # 默认使用技能根目录下 assets/template.html
        template_path = Path(__file__).resolve().parent.parent / "assets" / "template.html"

    if not template_path.exists():
        print(f"错误：模板文件不存在: {template_path}", file=sys.stderr)
        sys.exit(1)

    if args.analyze:
        print("先运行网站分析...")
        from subprocess import call
        analyze_script = Path(__file__).resolve().parent / "analyze_website.py"
        call([sys.executable, str(analyze_script), args.url])
        print("\n" + "=" * 60)

    generator = BookSourceGenerator(template_path)
    result = generator.generate(args.url, args.output, args.name)

    print("书源生成成功！")
    print(f"\n文件路径: {result['path']}")
    print(f"站点名称: {result['site_info']['SITE_NAME']}")
    print(f"基础URL: {result['site_info']['BASE_URL']}")
    print(f"文件名: {result['filename']}")

    print_instructions(args.url)


if __name__ == '__main__':
    main()
