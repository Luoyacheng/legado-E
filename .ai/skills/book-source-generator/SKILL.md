---
name: book-source-generator
description: 生成、修复和调试 FlutterJSBridge / 轻悦时光（鸿蒙原生）小说阅读器的 HTML 书源（书源文件，不是 DSH 插件）。当用户给出小说网站 URL 要求生成 FlutterJSBridge 书源、分析站点的搜索/详情/目录/正文结构、适配 PC 或手机版页面、处理 Cloudflare 验证、封面懒加载或防盗链，或修改现有 FlutterJSBridge 书源文件（如 sources/*.html、sources/*.flutterjsbridge.json）时使用。辅助脚本需要 Python 3；未检查真实 HTML 前不得编造选择器。Legado 书源请使用 legado-book-source-generator skill。
---

# FlutterJSBridge 书源生成器（轻悦时光）

根据小说网站 URL 生成可导入 FlutterJSBridge 阅读器的 HTML 书源，或修复、调试现有书源。

本技能只处理 FlutterJSBridge / 轻悦时光书源；Legado / 阅读Sigma JSON 书源请使用 `legado-book-source-generator`。

## 关键约束（先读）

- **必须实际访问站点并检查真实 HTML**；选择器（class/id/URL 规则）只能来自真实页面，不得凭想象编造。
- 先确认 PC 版还是手机版：`www.` 开头通常是 PC 版，`m.` 开头通常是手机版；使用对应的 User-Agent 与 Referer。
- 生成脚本只做模板占位符替换，产物是**带 TODO 的脚手架**，必须逐函数实现并测试。
- 修改现有书源时先读文件再改；保持未涉及的函数与运行时桥接代码（FlutterJSBridge/Http/Cache/Cookie）不变。
- 辅助脚本仅依赖 Python 3 标准库；抓取站点前确认合规，控制请求频率。
- 封面不能只读 `img@src`：懒加载站点要优先检查 `data-src`、`data-original`、`data-lazy-src`、`srcset`，并排除 `data:`/loading/blank 占位图；详情页可回退 `og:image`。模板已提供 `pickImageUrl`、`findCoverUrl`。
- 封面 URL 必须用 `normalizeUrl` 补全（兼容 `//` 与 `../`）。图片域名有防盗链时用模板 `withCoverHeaders(coverUrl, header)`；若目标阅读器不支持该格式，将模板的 `coverWithHeader` 改为 `false`。必须实际请求封面 URL 验证返回的是图片。
- **生成源后不需要模拟器验收**；不要为了验收启动 Android 模拟器或导入阅读器。以真实 HTTP/HTML 解析、JS 语法/逻辑检查和封面 URL 实测为准。

## 工作流程

1. 识别站点类型与入口 URL。
2. 分析真实页面结构：`python scripts/analyze_website.py <URL> [关键词]`
   - 自动抓取主页、表单、分类链接、class 频次、图片懒加载属性并尝试搜索。
   - 若站点有 Cloudflare 验证或抓取失败，请用户在浏览器中保存真实 HTML（搜索、详情、目录、正文）再分析，见 `references/anti-bot.md`。
3. 生成脚手架：`python scripts/generator.py <URL> [-o 输出目录] [-n 文件名] [-a]`
   - 默认输出到当前目录的 `sources/<域名>.html`；`-a` 会先运行分析。
   - 简化入口：`python scripts/generate_book_source.py <URL> [文件名]`（固定输出到当前目录 `sources/`）。
4. 依据真实 HTML 实现或修正 `search`、`info`、`chapter`、`content`、`getfinds`、`find`；封面字段按真实 `<img>` 懒加载属性或 `og:image` 提取，返回结构见 `references/runtime-api.md`。
5. 测试（无需模拟器验收）：用真实 HTTP 请求、HTML 解析和 JS 语法/逻辑检查验证搜索、详情、目录、正文、分类发现和封面；可用 `flutterBridge.text(type, html)` 输出源码调试。

## 资源导航

| 资源 | 用途 |
|---|---|
| `references/workflow.md` | 详细开发流程：curl 实测命令、字段提取、调试方法与交付检查清单 |
| `references/runtime-api.md` | FlutterJSBridge/Http/Cache/Cookie API、书源函数契约与返回 JSON 结构 |
| `references/anti-bot.md` | Cloudflare 验证、验证码、webview/startBrowser、http2/https2 处理 |
| `references/cases.md` | 22biqu（PC）与 1qxs（手机）对照案例、常见错误与修复 |
| `assets/template.html` | 完整书源模板（运行时桥接 + 解析工具 + 封面 helper + TODO 函数） |
| `scripts/analyze_website.py` | 网站结构分析工具 |
| `scripts/generator.py` | 书源脚手架生成器（命令行） |
| `scripts/generate_book_source.py` | 简化生成入口 |

工作区 `sources/` 目录中的真实书源（如 `69.html`、`qiufengshuwu.html`、`22biqu.html`、`1qxs.html`）可作为参考样例；若技能被单独复制到别处，以 `assets/template.html` 与 `references/` 为准。本技能生成 FlutterJSBridge / 轻悦时光书源（HTML，或包含 `html` 字段的 `sources/<源名>.flutterjsbridge.json`）；不要与 Legado JSON 书源（`sources/<源名>.json`，使用 `bookSourceType`、`coverDecodeJs` 等字段）混用。

## 交付前检查

- [ ] 搜索（GET/POST 与参数名）、详情、目录、正文规则均来自实测。
- [ ] 相对链接已用 `normalizeUrl` 或 `baseurl` 补全。
- [ ] 封面从真实 `<img>`（含 `data-src`/`data-original`/`srcset`）或 `og:image` 提取，没有取到 loading/blank 占位图。
- [ ] 已用带 Referer/UA 的请求实测封面 URL，确认返回 200 且内容为图片；需要防盗链时已使用 `withCoverHeaders`，或已关闭 `coverWithHeader`。
- [ ] 各函数返回类型正确（JSON 字符串或纯文本）；异常时返回空数组/空对象/空串，不抛错。
- [ ] 反爬处理不阻塞普通请求：简单站点优先 `http.Get/Post`，需要时再回退 `webview`/`startBrowser`。
- [ ] 生成文件结构完整，函数返回类型与封面 URL 已通过静态/HTTP/JS 检查；无需模拟器验收。
