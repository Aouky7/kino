# Koreplay 固定 ARM64 guard 原生链恢复

任务 task-1；目标 guard SHA-256：`48e4270aab1f5072823e8766065991354a0c989897869ac71089eb519e5fd442`。
全部分析仅作用于工作副本；未 dlopen Android 库、未操作设备、未改宿主 smali 或 keystore。

## 已执行的结果

`recover_kore.py` 实际运行 exit 0：core + 9 个外部插件全部通过：

- 原清单 signingCertificate 证书 SHA-256 pin；原始清单字节 RSA-2048 / PKCS#1 v1.5 / SHA-256 签名。
- 加密载荷 size、SHA-256、AES-256-GCM 16-byte 标签。
- 解密载荷 plainSha256、ZIP CRC、成员集合、105 个成员的 size/SHA-256。
- core/UI 的 classes.dex magic 与 DEX 内置 SHA-1。

验证明细：[verification.json](/root/workspace/kore-own-stage1/native-recovery/verification.json)。
接口测试向量：[vectors.json](/root/workspace/kore-own-stage1/native-recovery/vectors.json)。

| 载荷 | 明文字节 | 明文 SHA-256 |
|---|---:|---|
| core | 310915 | e5113126ee892b3ddce5c154df08e2afa7a05f1b6b095fded59701eb47885d8f |
| ui | 4259103 | 3aebd305c8fa5334b2ea2a618d996b621fdb0b66f25f786598bc4364bf354825 |
| ijk | 6239325 | 48bb780af804d49c3ba111a98b1b8b6be4c7b2d85bdc77ad6d146c3df76fc3f7 |
| java | 11397 | 2ba21b0f13a9eb7bce0a4f05a6b039c8806eaac4d22026bc0796b9a29785705f |
| media3 | 13463250 | baa32bfeedd0ec0b91d7b848a91815b25067b19fd9b2927701fdae651eb04939 |
| node | 26766478 | 5567a8010d0d34d6e5fa2f26bc1bd12d421374ff233372546d8799dd43cc3592 |
| nodeprojects | 190528 | aa332758027ad117efd5e3161bf43c80d6d27cb26ef75399ce6824af70921a79 |
| python | 12935560 | 3b1cb232bbbf4742ca905b556dbd4e818d673b10cc0ec128c30de38bbc083f11 |
| quickjs | 916119 | 1d685be5c5415cf3705a23b8b777d0fbb3c50a20a18a82754f0fb683af354f1d |
| zhuiju | 367715 | a65f8dd3c663b1b44482054d8d23280e0edcce0080d3cf7f75a28eb1993a5f23 |

core 真实明文是 ZIP，其成员 classes.dex 为 804216 字节、SHA-256 `37626c5ab1faf9e43d6412f07f35544231f4193dc065a7473f97976e94e4bb3f`。
UI classes.dex 为 8729800 字节、SHA-256 `3ac63f851ebd491db12711bbd04deae4f8dd58238eb7c542eb787a2a402071c0`。

实际工作明文均在 `/tmp/rev-kore-stage1/native-worker/`：`core.plain.zip`、`ui.plain.zip`、其余 `<pluginId>.plain.zip`；已单独导出 `core.classes.dex`、`ui.classes.dex`。

## 恢复算法

```text
cert32 = SHA256(current signing certificate DER)    # raw32，不是ASCII hex
root32 = SHA256(seed96 || cert32)
keyId32 = SHA256(root32)
payloadKey = HMAC-SHA256(root32, UTF8("plugin/v3|" + id + "|" + abi + "|" + plainSha256))
cacheToken = HMAC-SHA256(root32, UTF8("plugin-token|" + id + "|" + abi + "|" + digest))
```

seed96 已仅在本地恢复脚本归档；前 64 字节为固定只读数据，后 32 字节由 `0x25f58` 对两个 16-byte 输入查表恢复。
原 keyId 精确等于 `419953a9b44464377f5ef65cce5a17928ccb346e87735692b199a045853b9402`，与已签名宿主和 9 个插件清单一致。

```text
core id="core", abi="core-payload"
core AAD = package + "|plugin-v2|core|core-payload|" + keyIdHex
plugin AAD = package + "|plugin-v2|" + id + "|" + abi + "|" + keyIdHex + "|" + guardSHAHex
```

注意两个版本域分离不同：KDF 使用 `plugin/v3`，AAD 使用 `plugin-v2`；AAD 身份字段是 **keyId**，不是 batchId。
全部 IV 为清单 Base64 解码的 12 字节；ciphertext 最后 16 字节为 GCM tag。

原生 UI 入口是纯常量：`com.github.tvbox.osc.mobile.plugins.BuiltinMobileUiPlugin`。

## 地址与证据

下列均为 ELF 虚拟地址；`.text` 文件偏移 = 地址减 `0x1000`，本目标 `.rodata` 地址等于文件偏移。

| 地址 | 作用 | 证据 |
|---|---|---|
| 0x2333c / size 0x2268 | JNI z 分派；先做本地帧和环境检查 | ev_b80cde46653c93b739f0cabc13322c1ac9f94e21268df871a8bc8be6438041c1 |
| 0x223c0 | pluginKey 共享实现；校验清单签名，再拼KDF消息 | ev_b5a0ce5d2b185a43b090891e2cff09f0bf593abe28d1a8a6855b05e79f8976c4 |
| 0x22884 / 0x228a4 | SHA256(manifest)；RSA2048 exponent65537 验签 | 同上 |
| 0x230c0 | 固定 seed96 + 证书 raw32，SHA256 得根材料 | ev_6515ad2ad05bc362adee5110f264fcbda3ce099aee4156c686a3d80300819fd3 |
| 0x23170 | 标准HMAC-SHA256；0x232a4 inner、0x23310 outer | 同上 |
| 0x25634 | 当前证书SHA与固定32字节pin比较 | ev_19e4cf8dd2e9b9c472f4447b21bf71b9468b996830fc7a4bc786688459f364e8 |
| 0x25a68 | 经 PackageManager 取单签名证书字节并SHA256；固定包名 | ev_1504f9338700e7daf66d596460129f3b588db6395589263ca94158355c79d72a |
| 0x24768..0x247d8 | keyId = SHA256(root32)，JNI返回32字节 | ev_b80cde46653c93b739f0cabc13322c1ac9f94e21268df871a8bc8be6438041c1 |
| 0x247dc..0x249f0 | 解码UI入口57字节，NewStringUTF返回 | 同上 + ui_token_probe.py CPU实测 |
| 0x249f8..0x25450 | pluginToken域分离字符串及HMAC返回 | 同上 + ui_token_probe.py CPU实测 |
| 0x25088 → 0x459c4 | 原生GCM解密调用；key32、iv12、tag16 | 同上；Python标准密码库解密认证独立通过 |
| 0x169f1 | 明文固定包名字串 com.koreplay.mobile | ELF只读数据扫描 |

`ev_42bc5fbf69fdcc4c4d970acf0bce07c3acf93aedc1a4f90752a6df09f43383a3` 记录节区映射；`ev_843ace28db8af0bea6dccfd939cefd4901aa6ca666061253eac181e48a87b250` 记录唯一JNI动态导出。

## 复现方法与证据边界

```bash
python3 /root/workspace/kore-own-stage1/native-recovery/recover_kore.py
```

依赖已装 `Crypto` 与 `cryptography`。输出默认指定临时目录。遇到已有不同输出时停止；已有相同输出直接复用。

离线 ARM64 探针 [probe.py](/root/workspace/kore-own-stage1/native-recovery/probe.py) 与 [ui_token_probe.py](/root/workspace/kore-own-stage1/native-recovery/ui_token_probe.py) 通过 Unicorn 执行原始机器码，加载 ELF 段和相对重定位；JNI证书、SHA、数组/字符串用最小Python桩，malloc/mmap仅虚拟内存。派生探针将RSA验签当作已知样本前置条件；交付恢复脚本对全部原始清单另行实际执行标准RSA验签。根哈希匹配、10份GCM标签和105成员哈希提供独立交叉验证。

探针需要可选 `unicorn`、`pyelftools`；最终恢复脚本完全独立于这些依赖。本轮已将紧凑原生trace归档为 [native-trace.json](/root/workspace/kore-own-stage1/native-recovery/native-trace.json) 和 [ui-token-trace.json](/root/workspace/kore-own-stage1/native-recovery/ui-token-trace.json)。完成后清除了61.7MB已用完依赖与大型汇编/trace副本；保留75.1MB工作载荷与少量中间件供Lead构建使用。

这不是原APK在Android上的运行测试；NativeIdentity的启动环境检查/selfCheck完整成功路径、原生RSA/GCM内部每条指令、32位guard独立执行均未验证。`contentSha256` 生成公式由 contract-analysis 独立跟进；本脚本核对所有已签名真实成员hash，不猜该字段的生成公式。

## 改签路径评估 / patch 候选

推荐 Lead 的标准Java兼容层：保留证书/RSA/摘要/GCM检查和7个公开接口，使用自有签名、root/keyId重新封装全部载荷，并正确生成cacheToken。原UI入口类名可直接保持，不依赖新增清单字段。

原生更小补丁需同时处理以下候选，单改verify不足以保功能：

- `0x25634` 证书pin（只读16字节块在0xac50、0xadb0）及 `0x25a68` 固定包名路径。
- `0x223c0` 内清单RSA modulus的混淆生成器/验签实现；模数须与自有证书对应。
- `0x230c0` 取新证书会自然生成新root/keyId，因此 core、全部插件AAD与密文需按新身份重新封装。
- 原生分派前的环境检查与私有查表还会增加补丁面；新包名较长，原址字符串替换也涉及布局。

没有应用这些原生候选；已完成真实解密路径，交给Lead进行自签构建与独立运行回归。
