# Legado 封面解密（coverDecodeJs）

## 什么时候需要

`coverUrl` 返回的不是图片文件，而是加密二进制/需要二次解密的图片时，需要在书源顶层添加 `coverDecodeJs`。先用 curl 检查：

```bash
curl -sS -A "<UA>" -e "<详情页>" "<coverUrl>" -o cover.bin
file cover.bin
xxd -l 16 cover.bin
```

如果文件头不是 JPEG（`ff d8 ff`）、PNG（`89 50 4e 47`）、GIF（`GIF8`）或 WebP（`RIFF...WEBP`），再考虑解密。不要因为封面显示失败就直接猜密钥。

## 规则约定

- `coverDecodeJs` 是**原始 JS**，不能写 `@js:` 前缀；它由 `ImageUtils.decode` 直接执行。
- Legado-E 中封面解码传入的 `result` 可能是 `InputStream`；最终必须返回 `byte[]`（Kotlin `ByteArray`）。
- 书源顶层 `coverUrl` 仍是图片 URL；`coverDecodeJs` 只负责把下载到的字节转成真实图片字节。
- 不要照搬 FlutterJSBridge 的 `withCoverHeaders` 或 `coverUrl,{"headers":...}` 格式。

## 可用的 AES-CBC 示例

以下模式在 Legado-E 的 Android Rhino 中验证可用：用 `ByteBuffer` 分配缓冲区，直接调用 Java `Cipher`，不依赖 Hutool 的 `decrypt(InputStream)` 重载。

```javascript
(function () {
  var data;
  if (result && typeof result.read === "function") {
    var out = new Packages.java.io.ByteArrayOutputStream();
    var buf = Packages.java.nio.ByteBuffer.allocate(8192).array();
    var n;
    while ((n = result.read(buf)) > 0) out.write(buf, 0, n);
    data = out.toByteArray();
  } else {
    data = result;
  }
  if (!data || data.length < 12) return data;

  // 已经是明文图片则直接返回，兼容未加密的 CDN。
  var b0 = data[0] & 0xff, b1 = data[1] & 0xff, b2 = data[2] & 0xff, b3 = data[3] & 0xff;
  var plain = (b0 === 0xff && b1 === 0xd8 && b2 === 0xff) ||
              (b0 === 0x89 && b1 === 0x50 && b2 === 0x4e && b3 === 0x47) ||
              (b0 === 0x47 && b1 === 0x49 && b2 === 0x46 && b3 === 0x38) ||
              (b0 === 0x52 && b1 === 0x49 && b2 === 0x46 && b3 === 0x46 &&
               (data[8] & 0xff) === 0x57 && (data[9] & 0xff) === 0x45 &&
               (data[10] & 0xff) === 0x42 && (data[11] & 0xff) === 0x50);
  if (plain) return data;

  // 替换为站点真实协议参数；密钥/IV 必须是 16 字节。
  var key = new Packages.java.lang.String("0123456789abcdef").getBytes("UTF-8");
  var iv = new Packages.java.lang.String("abcdef0123456789").getBytes("UTF-8");
  var cipher = Packages.javax.crypto.Cipher.getInstance("AES/CBC/NoPadding");
  cipher.init(
    2,
    new Packages.javax.crypto.spec.SecretKeySpec(key, "AES"),
    new Packages.javax.crypto.spec.IvParameterSpec(iv)
  );
  return cipher.doFinal(data);
})()
```

参数以站点实际协议为准：AES 模式/填充、密钥、IV、是否先做 Base64/反转/异或等预处理，都必须从真实页面 JS 或协议文档确认。

## Rhino 常见坑

- `coverDecodeJs` 带 `@js:` 会报“缺少 ;”或语法错误：去掉前缀。
- 在 Android Legado 的 Rhino 中，`Packages.java.lang.reflect.Array`、`Packages.cn.hutool.core.io.IoUtil` 等可能被解析成 `JavaPackage` 而不是类；不要依赖 `Array.newInstance` 或 `IoUtil.readBytes`。用 `Packages.java.nio.ByteBuffer.allocate(8192).array()` 获取可写字节数组。
- 不要直接用 `java.createSymmetricCrypto("AES/CBC/NoPadding", key, iv).decrypt(result)` 处理封面：Hutool 的转换字符串/密钥算法以及 `InputStream` 重载在 Legado 环境下可能不匹配。优先用 Java `Cipher`。
- `result.get('key')` 对 JSON 条目可用；`result.key` 对 Java Map 不可用。布尔值用 `String(result.get('flag')) == 'true'` 判断，不要把 Java Boolean 对象直接当 JS 布尔。
- 返回的字节数组由 Legado 的 `RhinoScriptEngine.unwrapReturnValue` 解包；不要返回 `ByteArrayInputStream`。

## 验证方法

1. 用 curl 下载密文，按相同参数用 Python/Java 解密，确认文件头是 JPEG/PNG/WebP/GIF。
2. 用 Rhino/Java 单测执行 `coverDecodeJs`，输入 `ByteArrayInputStream`，断言返回的 `byte[]` 文件头正确。
3. 将规则写回书源后，用实际 HTTP 请求和图片解码检查验证；**不需要模拟器验收**，不要为验收启动 Android 模拟器或导入阅读器。
4. 解密失败时先确认密钥/IV、模式、填充和预处理，不要用空 `catch` 掩盖错误。
