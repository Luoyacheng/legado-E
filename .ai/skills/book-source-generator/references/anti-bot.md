# 反爬与验证处理

## 先判断是否被盾

模板提供：

```javascript
function isCloudflareChallenge(html) {
    return html && html.indexOf('Just a moment') !== -1;
}
```

其他拦截页（验证码、人机校验、跳转页）标题不一定是 `Just a moment`，需按实际返回内容补充判断；不要只依赖该函数。

## 方案一：让用户提供真实 HTML（首选）

直接在浏览器中访问需要的页面（搜索、详情、目录、正文），右键“查看页面源代码”，全选复制并保存为 `.html` 文件（如 `search.html`、`book_detail.html`、`catalog.html`、`content.html`）。拿到真实 HTML 后即可准确分析 class/id 与结构，无需绕过验证。

## 方案二：webview + startBrowser 让用户手动验证

```javascript
var htmlContent = await flutterBridge.webview(url, "", "", "", JSON.stringify(header));

if (!htmlContent || isCloudflareChallenge(htmlContent)) {
    flutterBridge.showToast("如果没有出现验证请手动操作");
    var s = await flutterBridge.startBrowser(url, "验证", JSON.stringify(header));
    if (s) {
        htmlContent = s;
    }
}
```

模板中的 `search/info/chapter/content/find` 已内置该回退链；简单站点应优先使用 `http.Get/Post`（注释掉 webview 行），避免无谓的前台弹窗。

## 方案三：http2 / https2

```javascript
// 把 https 换成 http2 或 https2
var u = url.replaceAll("https", "http2");
var get = await http.Get(u, JSON.stringify(header), true);
```

适用于部分 Cloudflare 拦截；与 `http.Get/Post` 配合使用（参考 `sources/69.html`、`sources/taiwan.html`）。

## 验证码

```javascript
var code = await flutterBridge.getVerificationCode(imgUrl, JSON.stringify(header));
```

图片链接为空时直接让用户输入验证码；处理验证码的完整示例见 `sources/bh.html`。

## 其他要点

- 请求头：带真实浏览器 UA、Referer、Accept；需要时携带 Cookie（`cookie.get/set`）。
- 编码：GBK 站点可用 `flutterBridge.utf8ToGbkUrlEncoded(str)` 处理搜索词，或 `http.Get` 返回的 `data` 由原生层解码。
- 频率：遵守站点规则；必要时开启 `http.open = true` 限速。
- 分析阶段抓不到页面时，优先改用方案一，而不是在书源里堆叠猜测逻辑。
