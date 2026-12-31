---
name: legado-book-source-generator
description: 生成、修复和调试 Legado / 阅读Sigma 的 JSON 书源（bookSourceType 0 文本、4 视频等）。当用户要求制作 Legado 书源、阅读书源、视频书源，或修改 sources/*.json 中的 Legado 书源时使用。与 FlutterJSBridge / 轻悦时光的 book-source-generator 区分；本技能不生成带 html 字段的 FlutterJSBridge 书源。
---

# Legado 书源生成器

根据小说或视频网站 URL 生成可导入 Legado / 阅读Sigma 的 JSON 书源，或修复、调试现有 Legado 书源。

## 与其它 skill 的边界

- 本技能只处理 **Legado / 阅读Sigma JSON 书源**：`bookSourceUrl`、`bookSourceType`、`searchUrl`、`ruleSearch`、`ruleBookInfo`、`ruleToc`、`ruleContent` 等字段，文件名为 `sources/<源名>.json`。
- **FlutterJSBridge / 轻悦时光（鸿蒙原生）书源**使用 `book-source-generator` skill，产物是 HTML 或带 `html` 字段的 `sources/<源名>.flutterjsbridge.json`。不要把两种格式混用。
- 遇到 `bookSourceType` 或 `ruleSearch` 不存在的“书源”，先确认它是不是 FlutterJSBridge 源，不要按 Legado 规则硬改。

## 关键约束

- **必须实际访问站点或接口并检查真实 HTML/JSON**；选择器和接口参数只能来自实测，不得编造。
- 搜索、详情、目录、正文/播放、发现、封面都要通过真实 HTTP 请求或本地 Rhino/JS 单测验证；**生成源后不需要模拟器验收**，不要为了验收启动 Android 模拟器或导入阅读器。
- 书源文件统一输出到 `sources/`；测试与调试产物按源保存到 `.bxsk-work/<源名>/`，不要放入 `sources/`。
- 生成的文件必须是合法 JSON 数组；`exploreUrl` 是 JSON 字符串，`header` 是 JSON 字符串，`coverDecodeJs` 是**不带 `@js:` 前缀的原始 JS**。
- 封面不能只依赖普通 URL：懒加载取真实 `src`/`data-src`/`srcset`，加密图片按 `references/cover-decoding.md` 处理；不要照搬 FlutterJSBridge 的 `withCoverHeaders`。
- 不提交 `.bxsk-work/`；除非用户明确要求，不自动提交或推送 git。

## 工作流程

1. 识别站点、入口 URL 和书源类型（文本 `0`、音频 `1`、图片 `2`、文件 `3`、视频 `4`）。
2. 实测站点/API：用 curl 或浏览器抓取搜索、详情、目录、正文/播放接口，把样本和日志保存到 `.bxsk-work/<源名>/`。先确认是服务端 HTML、JSON API，还是需要 JS 执行。
3. 生成脚手架：`python scripts/generate_legado_source.py <URL> --type text|video -o sources -n <源名>`。
4. 按真实页面/接口填写规则：
   - 通用字段和规则契约见 `references/legado-format.md`。
   - 视频源见 `references/video-sources.md`。
   - 封面解密见 `references/cover-decoding.md`。
   - Legado JS 运行时和 Rhino 注意事项见 `references/runtime-api.md`。
5. 验证：`python scripts/validate_legado_source.py sources/<源名>.json`，再用真实请求、JSON 解析和 Rhino/JS 单测检查搜索、详情、目录、正文/播放、发现、封面；无需模拟器验收。
6. 更新 `sources/README.md` 的文件清单和测试目录约定。

## 资源导航

| 资源 | 用途 |
|---|---|
| `references/legado-format.md` | Legado JSON 结构、字段、规则契约和 `bookSourceType` |
| `references/video-sources.md` | 视频书源：详情、选集、动态播放地址和流地址校验 |
| `references/cover-decoding.md` | `coverDecodeJs` 解密、Rhino 注意事项和验收方法 |
| `references/runtime-api.md` | Legado JS 绑定、`java.connect`、JSONPath/JS 规则和常见坑 |
| `references/workflow.md` | 详细实测流程、curl 示例、测试目录与命名约定 |
| `scripts/generate_legado_source.py` | 生成 Legado 书源脚手架 |
| `scripts/validate_legado_source.py` | 校验 Legado JSON 结构与规则完整性 |
| `assets/template-legado.json` | Legado 书源模板（由生成脚本填充） |

## 交付前检查

- [ ] `bookSourceUrl`、`bookSourceName`、`bookSourceType` 正确，文件是合法 JSON 数组。
- [ ] 搜索、详情、目录、正文/播放规则均来自真实页面或接口；相对链接已补全。
- [ ] `exploreUrl` 可被 `json.loads` 解析，分页使用 `{{page}}`；搜索 URL 使用 `{{key}}`。
- [ ] 视频源返回的是可直接播放的 m3u8/mp4/mpd 地址，不是详情页或带时效的空地址。
- [ ] 封面 URL 或 `coverDecodeJs` 已实测返回真实图片；`coverDecodeJs` 没有 `@js:` 前缀。
- [ ] 测试产物在 `.bxsk-work/<源名>/`，`sources/README.md` 已更新；无需模拟器验收。
