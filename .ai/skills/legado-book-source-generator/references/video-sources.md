# Legado 视频书源

`bookSourceType=4`。视频书源与文本源共用搜索、发现、详情、目录规则，区别是：

- 目录里的每个章节对应一集；
- `ruleContent.content` 必须返回**可直接播放的媒体地址**（m3u8/mp4/mpd），而不是详情页；
- 播放地址通常带时效签名，必须在播放时实时获取，不能缓存到书源里。

## 典型链路

1. 搜索/发现接口返回剧集 ID、标题、封面、集数。
2. `bookUrl` 指向详情页 `/video/<id>/`（或站点的等价页面）。
3. 详情页规则提取标题、作者、简介、标签、封面。
4. 目录规则提取每一集：集名、集号、剧集 URL（如 `/video/<id>/ep-<n>/`）。
5. `ruleContent.content` 根据剧集 URL 解析出剧集 ID 和集号，请求站点播放接口，返回 `streams.main`。

## 详情页内嵌 JSON

很多现代视频站把详情数据放在 `<script id="videoInitialData" type="application/json">` 中。可以先用 `init` 取出 JSON 文本：

```javascript
@js:(function () {
  var m = String(result).match(
    /<script[^>]+id=["']videoInitialData["'][^>]*>([\s\S]*?)<\/script>/
  );
  return m ? m[1] : "";
})()
```

之后 `name`、`author`、`intro`、`kind`、`coverUrl`、`updateTime` 使用 JSONPath 读取：

```json
{
  "name": "$.title",
  "author": "$.author",
  "intro": "$.description",
  "kind": "$.tags",
  "coverUrl": "$.coverSrc",
  "updateTime": "$.time"
}
```

实际字段名以页面内嵌 JSON 为准，不要直接照搬本示例。

## 目录（选集）

视频详情页通常直接包含全部剧集链接：

```json
{
  "chapterList": "a[data-ep-id]",
  "chapterName": "text",
  "chapterUrl": "href"
}
```

- 选集链接可能同时有第一集 `/video/<id>/` 和后续 `/video/<id>/ep-<n>/`；`chapterUrl` 返回相对地址，Legado 会按详情页补全。
- 如果详情页只显示部分集数或需要分页，使用 `nextTocUrl`。
- 如果页面使用 JS 渲染选集，先确认 `bookInfo.init` 取到的 JSON 是否包含剧集数组，优先用 JSON 数据而不是猜 HTML。

## 播放规则

`ruleContent.content` 的核心逻辑：

```javascript
@js:(function () {
  var pageUrl = String(baseUrl || "");
  var chapterUrl = String(chapter && chapter.url || "");
  var full = chapterUrl.indexOf("http") === 0 ? chapterUrl : pageUrl;

  var originMatch = String(baseUrl || chapterUrl).match(/^https?:\/\/[^\/]+/);
  var origin = originMatch ? originMatch[0] : String(source.getKey()).replace(/\/+$/, "");

  var m = full.match(/\/video\/(\d+)(?:\/ep-(\d+))?/);
  if (!m) {
    var m2 = String(baseUrl || "").match(/\/video\/(\d+)(?:\/ep-(\d+))?/);
    if (!m2) return "";
    m = m2;
  }
  var videoId = m[1];
  var ep = m[2] || "1";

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
  if (!raw) return "";

  try {
    var data = JSON.parse(raw);
    if (String(data.status) != "1" || !data.data || !data.data.streams) return "";
    var streams = data.data.streams;
    return String(streams.main || streams.preview || streams.hevc || "");
  } catch (e) {
    return "";
  }
})()
```

要点：

- 接口路径、请求方法、字段名必须来自真实抓包；上面的路径和字段只是示例。
- `java.connect("url," + JSON.stringify(options))` 是 Legado 中常用的带选项请求写法；也可以用 `java.ajax`，但复杂请求优先用 `java.connect`。
- 返回的播放地址必须能直接访问并返回 m3u8/mp4/mpd；用 curl 检查状态码和 `Content-Type`，必要时再检查 m3u8 内容。
- 播放地址带 `auth_key`/`token` 等时效参数时，每次播放都应重新请求，不要写入书源常量。
- 部分站点要求播放请求带 `Referer`/`Origin`/`x-cdn-auth`；先验证不加是否能播，不能播再在书源 `header` 或内容请求中补齐。
- 不要在 `ruleContent.content` 中返回播放页 HTML；Legado 视频播放器会把它当媒体地址。

## 封面

- 视频站的封面可能是普通 URL，也可能是 AES 加密二进制；检查实际响应头和文件头。
- 普通封面直接返回 `coverUrl`；加密封面使用 `coverDecodeJs`，见 `cover-decoding.md`。
- **不要**使用 FlutterJSBridge 的 `withCoverHeaders` 格式（`url,{"headers":...}`）；Legado 的 `coverUrl` 是图片 URL 字符串，请求头走书源 `header` 或封面解码逻辑。

## 校验

1. `python scripts/validate_legado_source.py sources/<源名>.json`。
2. 用 curl 实测搜索/发现、详情、目录、播放接口，保存样本到 `.bxsk-work/<源名>/`。
3. 用 Rhino/Java 单测执行 `ruleContent.content`，确认返回的是 m3u8/mp4/mpd 且可访问。
4. 检查封面 URL 或 `coverDecodeJs` 返回真实图片。
5. **不需要模拟器验收**；不要为验收启动 Android 模拟器或导入阅读器。
