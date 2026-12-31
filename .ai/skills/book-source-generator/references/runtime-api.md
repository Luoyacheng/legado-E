# 书源运行时 API 与函数契约

模板 `assets/template.html` 的代码分两段：第一段定义运行时桥接与工具函数，第二段创建全局实例并实现书源函数。外部 JS（如 jQuery）必须放在书源代码之前。

## 全局对象

```javascript
const flutterBridge = new FlutterJSBridge();
const cache = new Cache();
const http = new Http();
const cookie = new Cookie();
var baseurl = "{{BASE_URL}}";
var header = { "User-Agent": "...", "Referer": baseurl };
```

`isCookieJar`（默认 `true`）控制原生层是否维护 CookieJar；前台 webview 中必须删除 `FlutterJSBridge` 构造函数的 `this.init()`。

## FlutterJSBridge 常用方法

| 方法 | 说明 |
|---|---|
| `log(str)` | 输出调试日志（前台 webview 勿用） |
| `text(type, html)` | 把源码输出到前台调试：0 搜索、1 详情、2 目录、3 正文 |
| `showToast(str)` / `showLongToast(str)` | 弹窗提示 3 秒 / 10 秒 |
| `webview(url, js, html, body, headerJson)` | 用 WebView 访问网络；`body` 非空时为 POST，需带 content-type；`header` 为 JSON 字符串；`js` 为空返回整页源码 |
| `webViewGetOverrideUrl(url, js, html, body, header, overrideUrlRegex)` | 同上，但按正则提取返回内容 |
| `webViewGetSource(url, js, html, body, header, urlregex)` | 同上，提取资源 URL |
| `webViewGetAjax(url, html, body, header, ajaxregex)` | 拦截匹配的 AJAX 请求并返回其结果 |
| `startBrowser(url, title, headerJson)` | 打开前台 WebView 供用户手动过盾，返回结束时页面 HTML |
| `startBrowserWithShouldOverrideUrlLoading(url, title, header)` | 同上并拦截每次打开的 URL |
| `getVerificationCode(imgUrl, headerJson)` | 让用户输入验证码（可传图片链接或为空） |
| `htmlToText(str)` / `toTraditional` / `toSimplified` | 正文格式化与简繁转换 |
| `getWebViewUA()` / `getbuildNumber()` / `getversion()` / `getDevice()` / `getDeviceid()` / `getLoginUser()` | 环境信息 |
| `openurl(url)` / `openurlwithMimeType(url, mimeType)` / `back()` | 打开外部应用 / 返回上一页 |
| `addbook(bookUrl)` / `getdurChapterIndex(bookUrl)` | 加入书架 / 获取当前阅读章节索引 |
| `base64encode` / `base64decode` / `utf8ToGbkUrlEncoded` | 编解码工具（GBK 站点常用） |

完整实现见 `assets/template.html` 的 `FlutterJSBridge` 类。

## Http 类

全局实例 `http`，方法均为 `async`，失败时返回 `null`：

```javascript
http.Get(url, headers, followRedirects)
http.Head(url, headers, followRedirects)
http.Post(url, headers, body, contenttype, followRedirects)
```

- 返回对象字段：`method`、`body`（base64 字节）、`headers`、`statusCode`、`statusMessage`、`data`（格式化后的内容）。
- 模板实现中 `Http.Get/Post/Head` 内部会对 `headers` 执行 `JSON.stringify(headers)`；既有书源多数传入 `JSON.stringify(header)`（22biqu、1qxs 等），也有直接传对象（xmly）。新书源沿用模板写法，并通过实际请求/JS 检查验证，无需模拟器验收。
- 速率限制：`http.open = true` 开启，默认每 1000ms 最多 5 次请求（`http.rateLimit`、`http.rateLimitWindow` 可调）。
- 协议变体：把 URL 的 `https` 替换为 `http2`（或 `https2`）可绕过部分拦截，例如 `url.replaceAll("https", "http2")`。

## Cache 与 Cookie

```javascript
cache.get(key) / cache.set(key, value) / cache.remove(key)
cache.getLoginInfo() / cache.putLoginInfo(info)     // info 需 JSON.stringify
cache.getbookVariable(bookurl) / cache.setbookVariable(bookurl, value)

cookie.get(url) / cookie.remove(url) / cookie.set(url, value)
cookie.setCookie(url, key, value) / cookie.getCookie(url, key)
```

## 书源函数契约

### search(key, page)
返回 JSON 字符串数组（无结果返回 `"[]"`）。书籍对象字段：

```json
{
  "bookUrl": "书籍详情页绝对URL",
  "name": "书名",
  "author": "作者",
  "kind": "分类",
  "coverUrl": "封面URL",
  "intro": "简介",
  "tocUrl": "目录页URL（通常同 bookUrl）",
  "wordCount": "",
  "type": 0,
  "latestChapterTitle": "最新章节标题"
}
```

### 封面字段与请求头

`coverUrl` 优先从真实 `<img>` 的懒加载属性（`data-src`、`data-original`、`data-lazy-src`、`srcset`）或详情页的 `og:image` 提取，不能用 `loading.gif`、`blank.png`、`data:` 等占位图。相对地址用 `normalizeUrl` 补全，`//cdn...` 与 `../` 也要处理。

FlutterJSBridge 支持在封面地址后附带请求头：

```javascript
"coverUrl": withCoverHeaders(coverUrl, header)
// 生成结果形如：
// https://img.example.com/cover.jpg,{"headers":{"User-Agent":"...","Referer":"https://example.com"}}
```

模板的 `coverWithHeader` 默认开启；若目标阅读器不支持这种写法，将其改为 `false`，并确认封面域名允许直接访问。`http2`/`https2` 仅在确认阅读器支持且普通 HTTPS 被拦截时使用。若封面响应是加密二进制而不是图片，普通 `coverUrl` 无法显示，必须按目标阅读器支持的图片解密扩展实现并实测。

### info(bookurl)
返回 JSON 字符串（单个书籍对象，字段同上）；失败返回 `"{}"`。

### chapter(tocUrl)
返回 JSON 字符串数组（失败返回 `"[]"`）。章节对象字段：

```json
{
  "name": "章节名",
  "chapterId": "章节绝对URL",
  "index": 0,
  "isPay": false,
  "isVip": false,
  "isVolume": false,
  "tag": ""
}
```

`index` 从 0 递增；`isVolume` 用于卷标题项。

### content(url)
返回正文字符串（纯文本，段落用 `\r\n` 分隔）；失败返回 `""`。

### getfinds()
返回 JSON 字符串数组（失败返回 `"[]"`）：

```json
[{ "title": "分类名", "url": "/fenlei/1_{{page}}.html", "type": 0 }]
```

`url` 中用 `{{page}}` 表示页码占位。

### find(url, page)
返回 JSON 字符串数组，元素结构同 `search` 的书籍对象。实现时把 `url` 中的 `{{page}}` 替换为实际页码。

### getloginurl()
返回登录页 URL 字符串；无需登录时返回 `baseurl`。

## 其他约定

- 所有解析函数用 `try/catch` 包裹单个条目，单条失败不影响整体。
- 返回前调用 `removeHTMLSafely($tempContainer)` 释放临时 DOM。
- 请求前用 `flutterBridge.text(type, html)` 输出源码，便于在阅读器中核对真实 HTML。
- 模板提供的封面工具：`pickImageUrl($img)`、`findCoverUrl($root, selectors)`、`withCoverHeaders(url, header)`；`normalizeUrl(url, base)` 已兼容协议相对 URL 和 `../` 路径。
