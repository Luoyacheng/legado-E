# Legado 书源开发流程

> 核心原则：先实际访问网站/接口，再写规则；不要凭想象编造选择器或接口参数。生成源后不需要模拟器验收。

## 0. 准备与命名

- 运行环境：Python 3（标准库即可）；验证 JS 时可用 Node 或 Java/Rhino。
- Legado 源文件：`sources/<源名>.json`。
- FlutterJSBridge / 轻悦时光源文件：`sources/<源名>.flutterjsbridge.json`，使用 `book-source-generator` skill，不要混用。
- 测试与调试产物：`.bxsk-work/<源名>/`，不要放入 `sources/`。
- 生成后**不需要模拟器验收**；不要为验收启动 Android 模拟器或导入阅读器。

## 1. 识别站点与类型

- 确认入口 URL、PC/手机版、是否需要登录、是否有独立 API。
- 选择 `bookSourceType`：`0` 文本、`1` 音频、`2` 图片、`3` 文件、`4` 视频。
- 先判断页面是服务端 HTML、JSON API，还是依赖前端 JS；不同情况规则不同。

## 2. 实测并保存样本

```bash
UA="Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
curl -sS -A "$UA" -e "https://example.com/" "https://example.com/" -o .bxsk-work/example/home.html
curl -sS -A "$UA" -e "https://example.com/" "https://example.com/search?q=测试" -o .bxsk-work/example/search.html
```

- 搜索：确认 GET/POST、参数名、分页参数、结果容器和字段。
- 详情：确认详情页 URL 形态、标题/作者/简介/封面/标签的位置；如果是内嵌 JSON，记录 `<script>` 的 id 和字段。
- 目录：确认章节/剧集容器、名称、链接、分页/倒序规则。
- 正文/播放：文本源确认正文容器；视频源确认播放接口的路径、方法、请求体、鉴权头和返回的流地址字段。
- 发现：记录分类 URL 和分页模板（用 `{{page}}`）。
- 封面：保存真实图片地址，检查响应头和文件头；加密图片先记录协议，见 `cover-decoding.md`。

## 3. 生成脚手架

```bash
python scripts/generate_legado_source.py https://example.com --type text -o sources -n example
python scripts/generate_legado_source.py https://example.com --type video -o sources -n example-video
```

脚手架只填基础字段和空规则，不包含猜测的选择器；必须按真实页面/接口填写。

## 4. 填写规则

- 通用字段与规则：`legado-format.md`。
- 视频源：`video-sources.md`。
- 封面解密：`cover-decoding.md`。
- JS/Rhino：`runtime-api.md`。

建议：

- 优先用 JSON API + JSONPath；字段需要拼接/条件处理时用 `@js:`。
- 相对链接返回相对路径或使用 `baseUrl`，不要到处硬编码域名。
- `coverDecodeJs` 写原始 JS，不带 `@js:`。
- 视频播放地址在播放时动态获取；不要缓存带签名的 URL。

## 5. 校验与测试

```bash
python scripts/validate_legado_source.py sources/example.json
```

校验通过后：

- 用 curl 或 Python 检查搜索/发现/详情/目录/播放接口的真实响应。
- 用 Rhino/Java 单测执行关键 JS（`ruleContent.content`、`coverDecodeJs`、`searchUrl`/`exploreUrl` 的 `@js:`），断言返回类型与关键字段。
- 检查封面：HTTP 200、`Content-Type` 为 `image/*`，下载后 `file` 识别为 JPEG/PNG/WebP/GIF。
- 检查视频播放地址：HTTP 200，内容为 m3u8/mp4/mpd，必要时检查 m3u8 的 `#EXTM3U`。
- **不需要模拟器验收**；不要为验收启动 Android 模拟器或导入阅读器。

## 6. 交付

- 将最终源放入 `sources/`，更新 `sources/README.md` 的文件清单。
- 将测试脚本/样本/日志保留在 `.bxsk-work/<源名>/`。
- 不提交 `.bxsk-work/`；除非用户明确要求，不自动提交或推送 git。
- 在说明中写明已验证的接口、测试范围和未覆盖项（如登录/付费内容）。
