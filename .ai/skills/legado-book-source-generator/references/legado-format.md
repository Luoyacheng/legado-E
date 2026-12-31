# Legado 书源 JSON 格式

## 顶层结构

书源文件是一个 JSON 数组，每个元素对应一个书源。通常一个文件放一个书源：

```json
[
  {
    "bookSourceName": "示例书源",
    "bookSourceUrl": "https://example.com",
    "bookSourceType": 0,
    "enabled": true
  }
]
```

## 基础字段

| 字段 | 说明 |
|---|---|
| `bookSourceUrl` | 源站主域名，必须带 `http://` 或 `https://`；也是相对 URL 的解析基准 |
| `bookSourceName` | 书源显示名 |
| `bookSourceGroup` | 分组，如“小说”“视频” |
| `bookSourceType` | `0` 文本、`1` 音频、`2` 图片、`3` 文件、`4` 视频 |
| `bookUrlPattern` | 详情页 URL 正则；用于识别详情页，非空时要能编译 |
| `bookSourceComment` | 说明/维护提示；不要在注释里写未验证的规则 |
| `header` | 请求头的 JSON 字符串，例如 `{"User-Agent":"...","Referer":"https://example.com/"}` |
| `enabled` / `enabledExplore` | 是否启用 / 是否启用发现 |
| `enabledCookieJar` | 是否使用 CookieJar |
| `searchUrl` | 搜索地址，通常包含 `{{key}}` 和可选的 `{{page}}`；也可以写 `@js:` |
| `exploreUrl` | 发现分类 JSON 字符串，每项含 `title` 和 `url`，分页用 `{{page}}` |
| `ruleSearch` / `ruleExplore` | 搜索/发现列表规则 |
| `ruleBookInfo` | 详情规则 |
| `ruleToc` | 目录规则 |
| `ruleContent` | 正文/播放规则 |
| `coverDecodeJs` | 封面二次解密 JS；**原始 JS，不能带 `@js:` 前缀** |
| `lastUpdateTime` | 毫秒时间戳；修改源后更新 |
| `respondTime` | 超时时间，常用 `180000` |
| `weight` / `customOrder` | 排序字段 |

## 规则对象常用字段

### 搜索 / 发现

```json
{
  "bookList": "$.data.items",
  "name": "$.title",
  "author": "$.author.name",
  "intro": "$.description",
  "kind": "$.tags",
  "lastChapter": "$.latest_chapter",
  "updateTime": "$.updated_at",
  "coverUrl": "$.cover",
  "bookUrl": "@js:'/book/' + result.get('id') + '/'"
}
```

- `bookList` 可以用 JSONPath（如 `$.data.items`）或 CSS 选择器；选中后每条记录作为 `result` 传给字段规则。
- JSONPath 选出的条目在 Rhino 里是 Java Map：JS 中用 `result.get('id')`，不要用 `result.id`。
- 字符串字段可以直接用 JSONPath；需要拼接 URL、处理条件或格式化时用 `@js:`。
- 相对 `bookUrl` 会按源站/当前页面解析；返回 `/video/123/` 通常即可。

### 详情

```json
{
  "init": "",
  "name": "$.title",
  "author": "$.author",
  "intro": "$.description",
  "kind": "$.tags",
  "lastChapter": "",
  "updateTime": "$.updated_at",
  "coverUrl": "$.cover",
  "tocUrl": ""
}
```

- `init` 用于在详情页 HTML 中先抽取一个子内容（例如内嵌 JSON），后续字段再基于它解析。
- `tocUrl` 为空时默认使用详情页 URL；详情页和目录页不同时才填写。
- 列表页返回的详情 URL 必须能访问；不要把 API 地址当成 `bookUrl`，除非该 API 能作为详情页。

### 目录

```json
{
  "chapterList": "a[data-ep-id]",
  "chapterName": "text",
  "chapterUrl": "href",
  "nextTocUrl": ""
}
```

- `chapterList` 是 CSS/JSONPath 列表规则；`chapterName`、`chapterUrl` 相对每个列表节点求值。
- 分页目录用 `nextTocUrl` 返回下一页 URL；不要重复抓取同一页。
- 目录顺序按页面顺序写入；Legado 会按自身设置处理倒序。

### 正文 / 播放

```json
{
  "content": ""
}
```

- 文本源：`content` 返回正文 HTML 或纯文本；为空时 Legado 会把章节 URL 当内容，通常不适用。
- 视频源：`content` 必须返回可直接播放的 m3u8/mp4/mpd URL（或返回该 URL 的 `@js:`），不能返回详情页。
- `webJs`、`sourceRegex` 等高级字段只在确认需要时使用。

## `@js:` 与 JS 规则

- 规则字符串以 `@js:` 开头时，后面的代码在 Legado 的 Rhino 环境中执行，`result` 是上一步结果，`baseUrl`、`chapter`、`source`、`book`、`java` 等变量可用。
- `coverDecodeJs` 是例外：它由图片解码器直接 `evalJS`，**不能写 `@js:`**；写了会报“缺少 ;”或语法错误。
- JS 返回类型要和字段匹配：字符串字段返回字符串，列表规则返回数组/列表，图片解码返回字节数组。
- 字符串拼接 URL 时优先使用相对路径或 `baseUrl`，避免把源站域名硬编码在多个规则里；必须硬编码时至少集中在一个变量。

## 发现 JSON 示例

`exploreUrl` 字段本身是字符串，内容例如：

```json
[
  {"title": "最新", "url": "https://example.com/list?page={{page}}"},
  {"title": "热门", "url": "https://example.com/hot?page={{page}}"}
]
```

写入书源时用 `json.dumps` 或 JSON 转义，保证它是合法字符串。

## 校验命令

```bash
python scripts/validate_legado_source.py sources/<源名>.json
```

校验通过后，仍需用真实 HTTP 请求检查搜索、详情、目录、正文/播放、发现和封面；**不需要模拟器验收**。
