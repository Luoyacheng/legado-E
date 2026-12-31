# Legado JS 运行时与常见坑

## 可用变量

规则中的 JS 由 Rhino 执行，常用绑定：

| 变量 | 说明 |
|---|---|
| `result` | 当前规则的上一步结果（字符串、DOM/JSON 条目、字节数组或输入流，取决于规则位置） |
| `baseUrl` | 当前页面/请求的绝对地址 |
| `chapter` | 当前章节对象（视频源包含 `chapter.url`、`chapter.title` 等） |
| `source` | 当前书源对象，可 `source.getKey()`、`source.get/put` |
| `book` | 当前书籍对象 |
| `java` | Legado 提供的 Java 扩展对象，如 `java.connect`、`java.ajax`、`java.getElements`、`java.get/put` |
| `cookie` / `cache` | Cookie 与缓存工具 |
| `title` | 当前章节标题 |

`@js:` 规则中的代码可以直接使用这些变量；`coverDecodeJs` 只保证有 `result`/`src`/`book` 等图片解码绑定，不要假设存在 `chapter`。

## JSONPath 与列表项

- `bookList: "$.data.items"` 选中后，每个条目作为 `result` 传给字段规则。
- JSONPath 条目在 Rhino 中是 Java Map：JS 用 `result.get("id")`，不要用 `result.id`。
- `result.get("is_finished")` 返回 Java Boolean 对象；需要判断值时用 `String(result.get("is_finished")) == "true"`，不要直接 `result.get("is_finished") ? ...`。
- 字符串拼接字段用 `@js:`，例如：

```javascript
@js:'/video/' + result.get('id') + '/'
```

## 发起请求

### `java.connect`

适合需要自定义方法/请求体的接口：

```javascript
var api = origin + "/api/videos/" + videoId + "/episodes/" + ep + "/playback";
var options = {
  method: "POST",
  body: "{}",
  headers: {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Origin": origin,
    "Referer": origin + "/video/" + videoId + "/"
  }
};
var response = java.connect(api + "," + JSON.stringify(options));
var raw = response.body();
```

- `java.connect` 的参数是“URL + 逗号 + 选项 JSON”的字符串；不要直接传对象。
- 响应通常用 `response.body()` 取字符串；不同 Legado 版本/请求类型可能返回不同对象，先用最小请求验证。
- 也可以用 `java.ajax(url)` 发简单 GET；需要 Cookie/复杂头时优先 `java.connect`。

### 简单 GET 示例

```javascript
@js:JSON.parse(java.ajax("https://example.com/api/search?q=" + encodeURIComponent(key))).data.items
```

## 相对 URL 与来源

- 详情/目录规则返回的相对地址会按当前页面/`bookSourceUrl` 解析；返回 `/video/123/` 通常可用。
- 需要绝对地址时，从 `baseUrl` 提取 origin，或使用 `source.getKey()`：

```javascript
var origin = String(baseUrl).match(/^https?:\/\/[^\/]+/)[0];
```

- 不要把域名硬编码在多个规则里；如果源站地址可能变化，集中使用 `source.getKey()` 或 `baseUrl`。

## 字符串、JSON 与异常

- 接口返回可能是空串、HTML 验证页或错误 JSON；解析前先检查 `if (!raw) return "";`，并用 `try/catch` 返回空串/空数组。
- JSON 解析用 `JSON.parse(raw)`；不要把已经解析的对象再 `JSON.parse`。
- JS 规则返回的列表要能被 Legado 识别；不确定时返回 JSON 字符串或 Java 列表，按对应字段契约测试。
- 动态签名地址每次播放重新请求；不要把签名 URL 写死到规则里。

## 封面解码

- `coverDecodeJs` 是原始 JS，不带 `@js:`；通常需要返回 `byte[]`。
- 不要用 FlutterJSBridge 的 `withCoverHeaders`、`coverWithHeader` 等变量；Legado 没有这些约定。
- 详见 `cover-decoding.md`。

## 测试建议

- 用 curl 验证接口的 HTTP 状态、`Content-Type` 和响应体，再写规则。
- 用 Rhino/Java 单测执行 JS（尤其是 `ruleContent.content` 和 `coverDecodeJs`），断言返回值类型和关键字段。
- 用 Node/Python 校验 JSON 结构和 `exploreUrl`/`header` 的 JSON 字符串。
- **不需要模拟器验收**；不要为验收启动 Android 模拟器或导入阅读器。
