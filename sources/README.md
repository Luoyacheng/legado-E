# 源仓库

本目录用于维护我创建和收集的书源文件。

## 文件清单

| 文件 | 类型 | 说明 |
| --- | --- | --- |
| `huangguoai.json` | Legado / 阅读Sigma JSON 书源 | 黄果短剧视频源（`bookSourceType=4`）。源站取自发布页最新地址列表，封面由 `coverDecodeJs` 解密。 |
| `bxsk.json` | Legado / 阅读Sigma JSON 书源 | 八叉书库文本源（`bookSourceType=0`）。由原 `bxsk.net.json` 移入并去掉 `.net` 中缀。 |
| `bxsk.flutterjsbridge.json` | FlutterJSBridge JSON 书源 | 八叉书库，供鸿蒙原生软件“轻悦时光”使用。规则位于 `html` 字段，来自 `D:\MH_WorkSpace\source-skills\bxsk.json`。 |

## 命名约定

- Legado / 阅读Sigma 书源：`<源名>.json`。
- FlutterJSBridge / 轻悦时光书源：`<源名>.flutterjsbridge.json`。

## 维护约定

- Legado 书源使用 `bookSourceUrl`、`bookSourceType`、`ruleSearch` 等字段；FlutterJSBridge 书源使用 `html` 字段，两者格式不同，不要混用规则。
- 生成或修复 Legado 书源时使用 `.dsh/skills/legado-book-source-generator`；生成或修复 FlutterJSBridge 书源时使用 `.dsh/skills/book-source-generator`。
- 新增或修改源后至少验证：搜索、详情、目录、正文或播放、封面；**不需要模拟器验收**。
- Legado 封面使用 `coverDecodeJs` 等书源规则处理；FlutterJSBridge 封面注意懒加载属性（`data-src`、`data-original`、`srcset`）、URL 补全和防盗链请求头。
- 测试与调试产物不放入本目录，统一按源保存到 `.bxsk-work/<源名>/`（例如 `huangguoai/`、`bxsk/`）。
- 本目录作为书源文件的统一存放位置，生成或修复书源时优先输出到这里。
