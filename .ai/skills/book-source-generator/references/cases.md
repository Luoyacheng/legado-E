# 真实案例与常见错误

## 22biqu（PC 版）与 1qxs（手机版）对照

| 特性 | 22biqu（PC 版） | 1qxs（手机版） |
|---|---|---|
| 基础 URL | https://www.22biqu.com | https://m.1qxs.com |
| 搜索方式 | POST /ss/ | GET /search |
| 搜索参数名 | searchkey | kw |
| 搜索结果选择器 | `.txt-list.txt-list-row5 li`（`.txt-list li` 为同类列表） | `a` 包含 `/xs_` |
| 书籍 URL 格式 | /biqu{数字}/ | /xs_1/{数字} |
| 目录 URL 格式 | /catalog_{数字}.html | /catalog_1/{数字} |
| 分类 URL 格式 | /fenlei/{数字}_{{page}}.html | /type/0/{数字}/1/{{page}} |
| 书籍详情选择器 | `.book-detail` / `.info h1` | `.book-intro` |
| 章节内容选择器 | `#content` | `#content` |

对应完整书源见工作区 `sources/22biqu.html` 与 `sources/1qxs.html`。注意：这些是既有站点的成功样例，站点改版后需重新实测，不要直接照搬选择器。

## 常见错误与修复

### 1. 搜索返回 0 本书

原因：选择器不正确，或 URL/参数名/请求方式错误。

```bash
# 查看搜索结果中实际存在的 class
grep -E 'class="[^"]*"' search_result.html | sort | uniq
```

对照真实 HTML 修改容器与字段选择器，并确认返回的是搜索结果页而非验证页/首页。

### 2. 404 或访问失败

原因：缺少正确的 Referer/User-Agent，或使用了错误的协议。

```javascript
var header = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)...",
    "Referer": baseurl,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
};
```

### 3. 书籍链接是相对路径

```javascript
if (!bookUrl.startsWith('http')) {
    bookUrl = baseurl + bookUrl;
}
```

模板的 `normalizeUrl(url, base)` 已处理 `//` 开头、`../` 路径、相对路径和 `http2`/`https2` 协议；自行实现时不要只判断 `startsWith('http')` 和 `startsWith('/')`。

### 4. 章节列表获取不到

原因：目录 URL 不正确，或章节链接/名称过滤规则过严。

修复：从书籍详情页 HTML 中查找目录链接；在阅读器中用 `flutterBridge.text(2, html)` 查看目录页源码，再调整 `linkMatcher`、`minMatchCount` 与章节名判断。

### 5. 正文抓取为空或混入广告

修复：先用 `flutterBridge.text(3, html)` 确认正文容器选择器；检查内容是否在 `<p>` 中、是否被懒加载/分段；在 `content()` 中过滤广告关键词（广告、APP、最新网址等），并保证兜底文本长度阈值合理。

### 6. 封面不显示、显示占位图或请求 403

按顺序排查：

1. **只读了 `src`**：站点用懒加载，真实地址在 `data-src`、`data-original`、`data-lazy-src`、`srcset`，`src` 只是 loading/blank 占位图。用模板 `pickImageUrl($img)` 或 `findCoverUrl($root, selectors)`。
2. **URL 没补全**：封面是 `//img.example.com/...` 或 `../cover.jpg`。用 `normalizeUrl(coverUrl)`，不要手工拼接。
3. **图片防盗链**：图片域名校验 Referer/UA。用 `withCoverHeaders(coverUrl, header)`；若阅读器不支持该写法，关闭模板 `coverWithHeader`，并测试普通 URL 是否可访问。必要时再尝试 `http2`/`https2`。
4. **取到的是非图片**：封面响应为 HTML、验证页或加密二进制。用 curl 检查状态码、`Content-Type` 和文件头（`file cover.bin`）；加密图片需按目标阅读器的图片解密扩展处理，不能当普通 URL 返回。

检查时不要只检查 `coverUrl` 非空，要实际请求并确认返回 200、`image/*`，且文件头是 JPEG/PNG/WebP/GIF 之一。
