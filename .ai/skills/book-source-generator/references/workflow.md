# 书源开发详细流程

> 核心原则：先实际访问网站拿到真实 HTML，再写选择器；不要猜测 URL、参数名或 class。

## 0. 准备

- 运行环境：Python 3（仅标准库），无需安装依赖。
- 判断站点版本：
  - `https://www.example.com` → PC 版
  - `https://m.example.com` → 手机版
- 使用真实浏览器 UA：

```
# PC 浏览器 UA（推荐用于 www 开头的网站）
Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0

# 手机浏览器 UA（推荐用于 m. 开头的网站）
Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1
```

`scripts/analyze_website.py` 固定使用 PC UA，只分析主页与搜索；手机站或复杂站点建议用 curl/浏览器手机 UA 抓取真实 HTML 后人工分析，或把保存的 HTML 提供给助手。

## 1. 抓取真实页面

```bash
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
UA_MOBILE="Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1"

# PC 主页
curl -s -A "$UA" -e "https://www.22biqu.com" "https://www.22biqu.com" > home.html

# 手机主页
curl -s -A "$UA_MOBILE" -e "https://m.1qxs.com" "https://m.1qxs.com" > home.html

# 查看 HTML / class
head -200 home.html
grep -E 'class="[^"]*"' home.html | sort | uniq
```

遇到 Cloudflare 拦截、验证码或请求失败，按 `anti-bot.md` 处理（首选让用户在浏览器中保存真实 HTML）。

## 2. 分析搜索

```bash
# 查找搜索表单：action、method、input name
grep -A 5 "<form" home.html

# 查找搜索相关 JS
grep -E "search|keyword" home.html | head -20

# 查看链接
grep -o 'href="[^"]*"' home.html | head -30
```

测试搜索（必须实际执行，确认返回状态码、长度与结果条目）：

```bash
# POST 示例（22biqu）
curl -s -X POST "https://www.22biqu.com/ss/" \
  -A "$UA" -e "https://www.22biqu.com" \
  -d "searchkey=凡人修仙传" > search_result.html

# GET 示例（1qxs）
curl -s -A "$UA_MOBILE" -e "https://m.1qxs.com" \
  "https://m.1qxs.com/search?kw=凡人修仙传" > search_result.html
```

要点：确认 GET 还是 POST、URL 路径、参数名、编码方式（必要时 GBK）、是否需要分页；从结果 HTML 中确定书籍条目容器与字段位置。

## 3. 书籍详情页

从搜索结果拿到书籍链接并访问：

```bash
curl -s -A "$UA" -e "https://www.22biqu.com" "https://www.22biqu.com/biqu105084/" > book_detail.html
grep -E 'class="[^"]*"' book_detail.html | sort | uniq
```

提取：书名、作者、分类、封面、简介、最新章节、目录链接（`tocUrl`）；若目录在单独页面，从详情页找到其 URL 格式。

### 封面验证（容易漏掉）

```bash
# 查看真实 img 标签，确认封面是 src 还是 data-src/data-original/srcset
grep -o '<img[^>]*>' book_detail.html | head -20

# 用页面 Referer 和真实 UA 实测封面，不能只看 URL 非空
curl -I -A "$UA" -e "https://www.example.com/book/123" "https://img.example.com/cover.jpg"
curl -s -A "$UA" -e "https://www.example.com/book/123" "https://img.example.com/cover.jpg" -o cover.bin
file cover.bin
```

- 懒加载站点优先读取 `data-src`、`data-original`、`data-lazy-src`、`srcset`，不要只取 `src` 占位图；模板用 `pickImageUrl` / `findCoverUrl`。
- 封面是 `//cdn...` 或 `../cover.jpg` 时用 `normalizeUrl` 补全。
- 图片 403/防盗链时用 `withCoverHeaders(coverUrl, header)`；若阅读器不支持，关闭模板的 `coverWithHeader`。
- 封面返回 HTML、占位图或加密二进制时不要当普通 URL 交付；加密图片需按目标阅读器的图片解密扩展实现并实测。

## 4. 目录与章节列表

```bash
curl -s -A "$UA" -e "https://www.22biqu.com" "https://www.22biqu.com/catalog_105084.html" > catalog.html
```

提取：章节列表容器、章节链接规则、章节名规则、是否有分页/倒序/卷；过滤“最新章节”等重复区块。

## 5. 正文页

```bash
curl -s -A "$UA" -e "https://www.22biqu.com" "https://www.22biqu.com/biqu105084/1042013.html" > content.html
```

提取：正文容器（常见 `#content`、`.content`、`#chapterContent` 等）、段落结构（`<p>`/`<br>`）、广告或无关文本；保留段落换行（`\r\n`）。

## 6. 分类 / 发现

查看主页分类导航，记录每个分类的名称与 URL 模板，分页位置用 `{{page}}` 表示（例如 `/fenlei/1_{{page}}.html`）；`find(url, page)` 复用搜索结果解析逻辑。

## 7. 编辑生成文件

`assets/template.html` 已包含完整运行时桥接（FlutterJSBridge/Http/Cache/Cookie）与通用解析工具：

- `parseHTMLSafely(html)` / `removeHTMLSafely(container)`：安全解析并释放临时 DOM。
- `removeHTMLTags(html)`：去除 `<script>`、`<style>`。
- `findBestContainer($root, linkMatcher, minMatchCount)`：按链接匹配数定位列表容器。
- `findContainerByMarker($root, markerTexts, maxDepth)`：按标记文本定位容器。
- `normalizeUrl(url)`：相对链接补全。
- `pickImageUrl($img)`：按懒加载属性优先提取可用图片地址，过滤占位图。
- `findCoverUrl($root, selectors)`：从指定选择器、`og:image` 和通用 `img` 中提取封面。
- `withCoverHeaders(url, header)`：生成 FlutterJSBridge 的 `封面URL,{"headers":...}` 写法。
- `isCloudflareChallenge(html)`：检测 Cloudflare 验证页。

需要实现的函数：`search(key, page)`、`info(bookurl)`、`chapter(tocUrl)`、`content(url)`、`getfinds()`、`find(url, page)`、`getloginurl()`。模板中默认 URL、参数名、`linkMatcher`、`minMatchCount`、选择器均为 22biqu 风格示例，必须按目标站点改写。

调试：

```javascript
flutterBridge.log("找到 " + books.length + " 本书");
flutterBridge.text(0, html);   // 0 搜索源码，1 详情源码，2 目录源码，3 正文源码
flutterBridge.showToast("提示");
```

## 8. 交付前检查（无需模拟器验收）

- **不需要模拟器验收**；不要启动 Android 模拟器或导入阅读器。用真实 HTTP 请求、HTML 解析和 JS 语法/逻辑检查验证：搜索 → 详情 → 目录 → 正文 → 分类发现。
- 校验每个函数返回类型与字段（见 `runtime-api.md`）；空结果/异常时返回 `"[]"`、`"{}"` 或 `""`。
- 相对链接全部补全为绝对 URL。
- 封面 URL 已实际请求验证为图片（200 + `image/*` + 文件头正确），不是占位图或 HTML。
- 懒加载封面使用 `data-src`/`data-original`/`srcset`；需要防盗链时已带 headers 或确认阅读器可访问。
- 反爬逻辑只在失败时触发，不阻塞普通请求。
- 修改现有书源时，只改目标函数，保持桥接代码与其余函数不变。
