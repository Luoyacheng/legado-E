#!/usr/bin/env python3
"""
网站分析工具
用于分析小说网站的HTML结构，帮助生成书源
纯Python内置库实现，无需额外安装依赖
"""

import re
import sys
import urllib.request
import urllib.parse
from html.parser import HTMLParser


class HTMLAnalyzer(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.links = []
        self.images = []
        self.current_form = None

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if tag == 'form':
            self.current_form = {
                'action': attrs_dict.get('action', ''),
                'method': attrs_dict.get('method', 'get').upper(),
                'inputs': []
            }

        elif tag == 'input' and self.current_form is not None:
            name = attrs_dict.get('name')
            if name:
                self.current_form['inputs'].append(name)

        elif tag == 'a' and 'href' in attrs_dict:
            self.links.append({
                'href': attrs_dict['href'],
                'text': ''
            })

        elif tag == 'img':
            self.images.append(attrs_dict)

    def handle_endtag(self, tag):
        if tag == 'form' and self.current_form:
            self.forms.append(self.current_form)
            self.current_form = None

    def handle_data(self, data):
        if self.links:
            self.links[-1]['text'] = data.strip()


class WebsiteAnalyzer:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')
        self.results = {}

    def get_page(self, url, method='GET', data=None, headers=None):
        """获取页面内容"""
        try:
            if method == 'POST' and data:
                encoded_data = urllib.parse.urlencode(data).encode('utf-8')
                req = urllib.request.Request(url, data=encoded_data)
            else:
                req = urllib.request.Request(url)

            # 使用PC浏览器的User-Agent
            req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
            req.add_header('Accept', 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8')
            req.add_header('Accept-Language', 'zh-CN,zh;q=0.9,en;q=0.8')
            req.add_header('Cache-Control', 'max-age=0')
            req.add_header('Connection', 'keep-alive')
            req.add_header('Upgrade-Insecure-Requests', '1')

            if headers:
                for key, value in headers.items():
                    req.add_header(key, value)

            with urllib.request.urlopen(req, timeout=10) as response:
                raw = response.read()
                status = response.status
                charset = response.headers.get_content_charset()
                for enc in (charset, 'utf-8', 'gb18030'):
                    if not enc:
                        continue
                    try:
                        return raw.decode(enc), status
                    except (UnicodeDecodeError, LookupError):
                        continue
                return raw.decode('utf-8', errors='ignore'), status
        except Exception as e:
            print(f"请求失败: {e}")
            return None, None

    def analyze_homepage(self):
        """分析主页结构"""
        print(f"\n{'='*60}")
        print(f"分析主页: {self.base_url}")
        print(f"{'='*60}")

        html, status = self.get_page(self.base_url)
        if not html:
            print("无法获取主页内容")
            return

        parser = HTMLAnalyzer()
        parser.feed(html)

        # 查找搜索表单
        print(f"\n找到 {len(parser.forms)} 个表单:")
        for i, form in enumerate(parser.forms):
            action = form['action']
            method = form['method']
            inputs = form['inputs']
            print(f"\n表单 {i+1}:")
            print(f"  - action: {action}")
            print(f"  - method: {method}")
            print(f"  - inputs: {inputs}")

            if 'search' in action.lower() or any('search' in inp.lower() for inp in inputs):
                full_url = urllib.parse.urljoin(self.base_url, action)
                self.results['search'] = {
                    'url': full_url,
                    'method': method,
                    'params': inputs
                }

        # 查找分类链接
        print("\n分类链接:")
        categories = []
        for link in parser.links[:30]:
            href = link['href']
            text = link['text']
            if href and text and ('/' in href or '?' in href):
                full_url = urllib.parse.urljoin(self.base_url, href)
                if self.base_url in full_url:
                    print(f"  - {text}: {href}")
                    categories.append({
                        'name': text,
                        'url': href,
                        'full_url': full_url
                    })

        self.results['categories'] = categories

        # 统计常见的class
        print("\n分析页面中的列表结构:")
        class_pattern = re.compile(r'class=["\']([^"\']+)["\']')
        classes = re.findall(class_pattern, html)
        class_counts = {}
        for cls in classes:
            for c in cls.split():
                class_counts[c] = class_counts.get(c, 0) + 1

        print("\n常见的class（可能是书籍容器）:")
        sorted_classes = sorted(class_counts.items(), key=lambda x: x[1], reverse=True)
        for cls, count in sorted_classes[:15]:
            if count > 1:
                print(f"  - .{cls}: 出现 {count} 次")

        self.print_image_hints(parser, "主页")

        return html

    def print_image_hints(self, parser, label="页面"):
        """输出图片属性与懒加载提示，避免封面只取 src。"""
        print(f"\n{label}图片分析（共 {len(parser.images)} 个 <img>）:")
        if not parser.images:
            print("  未找到 <img>；封面可能由 JS 渲染，需检查 webview 或 og:image。")
            return
        attr_counts = {}
        for img in parser.images:
            for key in img:
                attr_counts[key] = attr_counts.get(key, 0) + 1
        print("  图片属性: " + ", ".join(f"{k}={v}" for k, v in sorted(attr_counts.items())))
        lazy_keys = (
            "data-src", "data-original", "data-original-src", "data-lazy-src",
            "data-lazy", "data-echo", "data-url", "data-backsrc",
            "data-actualsrc", "data-ks-lazyload", "data-srcset", "srcset"
        )
        lazy = [img for img in parser.images if any(img.get(k) for k in lazy_keys)]
        if lazy:
            print("  ⚠ 检测到懒加载/响应式图片：封面优先读 data-src/data-original/srcset，并过滤占位图")
            for img in lazy[:5]:
                sample = {k: img[k] for k in lazy_keys if img.get(k)}
                if img.get("src"):
                    sample["src"] = img["src"]
                print("  样本: " + ", ".join(f"{k}={v}" for k, v in sample.items()))
        else:
            for img in parser.images[:3]:
                if img.get("src"):
                    print(f"  样本 src={img['src']}")

    def analyze_search(self, keyword="测试"):
        """测试搜索功能"""
        print(f"\n{'='*60}")
        print(f"测试搜索: {keyword}")
        print(f"{'='*60}")

        searched = False

        if 'search' in self.results:
            search_info = self.results['search']
            url = search_info['url']
            method = search_info['method']
            params = search_info['params']

            if params:
                param_name = params[0]
                searched = True

                if method == 'POST':
                    data = {param_name: keyword}
                    html, status = self.get_page(url, 'POST', data)
                else:
                    url = f"{url}?{urllib.parse.urlencode({param_name: keyword})}"
                    html, status = self.get_page(url)

                if html:
                    print(f"\n搜索结果 (状态码: {status}):")
                    print(f"URL: {url}")
                    self.analyze_search_results(html)
                    return html

        if not searched:
            # 尝试常见的搜索URL
            common_searches = [
                (f"{self.base_url}/search?key={urllib.parse.quote(keyword)}", 'GET', None),
                (f"{self.base_url}/search.html?keyword={urllib.parse.quote(keyword)}", 'GET', None),
                (f"{self.base_url}/ss/?searchkey={urllib.parse.quote(keyword)}", 'GET', None),
                (f"{self.base_url}/modules/article/search.php?searchkey={urllib.parse.quote(keyword)}", 'GET', None),
            ]

            for url, method, data in common_searches:
                print(f"\n尝试: {url}")
                html, status = self.get_page(url, method, data)
                if html and status == 200 and len(html) > 1000:
                    print(f"成功! (状态码: {status})")
                    self.analyze_search_results(html)
                    return html

        print("搜索失败，请手动检查")
        return None

    def analyze_search_results(self, html):
        """分析搜索结果"""
        search_parser = HTMLAnalyzer()
        search_parser.feed(html)
        self.print_image_hints(search_parser, "搜索结果页")

        li_pattern = re.compile(r'<li[^>]*>(.*?)</li>', re.DOTALL)
        lis = re.findall(li_pattern, html)

        print(f"\n找到 {len(lis)} 个 <li> 标签")

        if lis:
            first_li = lis[0]
            print("\n第一个li标签内容预览:")
            print(first_li[:300])

            link_pattern = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<]*)</a>')
            links = re.findall(link_pattern, first_li)
            if links:
                print(f"\n找到 {len(links)} 个链接:")
                for href, text in links[:5]:
                    print(f"  - {href}: {text[:30]}")

        for i, li in enumerate(lis):
            if len(li.strip()) > 50:
                class_match = re.search(r'class=["\']([^"\']+)["\']', li)
                if class_match:
                    print(f"\n第{i+1}个li的class: {class_match.group(1)}")
                    self.results['li_class'] = class_match.group(1)
                print("\n该li内容预览:")
                print(li[:400])
                break

        span_pattern = re.compile(r'<span[^>]*>([^<]*)</span>')
        spans = re.findall(span_pattern, html)
        if spans:
            print("\n找到的span内容示例:")
            for span in spans[:10]:
                if span.strip():
                    print(f"  - {span.strip()[:50]}")

    def generate_analysis_report(self):
        """生成分析报告"""
        report = []
        report.append("\n" + "=" * 60)
        report.append("网站分析报告")
        report.append("=" * 60)
        report.append(f"网站: {self.base_url}")
        report.append("")

        if 'search' in self.results:
            s = self.results['search']
            report.append("搜索功能:")
            report.append(f"  URL: {s['url']}")
            report.append(f"  方法: {s['method']}")
            report.append(f"  参数: {s['params']}")
            report.append("")

        if 'categories' in self.results:
            cats = self.results['categories']
            report.append(f"分类数量: {len(cats)}")
            for cat in cats[:5]:
                report.append(f"  - {cat['name']}: {cat['url']}")
            report.append("")

        if 'li_class' in self.results:
            report.append(f"书籍列表class: {self.results['li_class']}")

        return "\n".join(report)


def main():
    if len(sys.argv) < 2:
        print("用法: python analyze_website.py <网站URL> [搜索关键词]")
        print("示例: python analyze_website.py https://www.22biqu.com 凡人修仙传")
        sys.exit(1)

    base_url = sys.argv[1]
    keyword = sys.argv[2] if len(sys.argv) > 2 else "凡人修仙传"

    analyzer = WebsiteAnalyzer(base_url)
    analyzer.analyze_homepage()
    analyzer.analyze_search(keyword)
    print(analyzer.generate_analysis_report())


if __name__ == '__main__':
    main()
