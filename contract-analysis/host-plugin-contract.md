# Kore Own：宿主/插件最小补丁依据（定稿）

任务 task-2；2026-12-03；只读静态分析，尚无设备执行结论。主样本 [APK](</tmp/rev-kore-stage1/input/KORE-1201/Koreplay-mobile-universal-v1.0.9.apk>) SHA-256 `d4dcb8a080a7affb338371beff90df01ebeaf9860a02225c69b9c28b0aa8b795`。实际 manifest `1.6.0 / 10009`；文件名的 `v1.0.9` 是保护清单 `releaseVersion`，不是 versionName。

## 1. 直接给 Lead 的结论

- 独立 `applicationId=com.koreplay.ownapp` 可以与原版共存；保留 `com.github.tvbox.osc...` 的组件、接口、反射入口/JNI类名。二者不是同一命名空间。
- 所有现存真实验签和摘要路径可保留；改可信身份与重新签发内容，而非让检查直接成功。自己的证书 pin：`dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d`（Lead 提供，后续构建再核对 DER SHA-256）。
- 主宿主共有三处 Java 信任根：Bootstrap、ReleaseIntegrity、Installer；ReleaseIntegrity 单改不完整。原生层七个公开方法要提供匹配的 Java 合约，尤其 core/plugin AAD、keyId、token、uiEntry。
- 已完成主APK两DEX、认证core和九插件DEX的身份/内容标记核对；全部九包plainSHA和files集合/size/hash复核通过。真实UI入口是 `com.github.tvbox.osc.mobile.plugins.BuiltinMobileUiPlugin`，具有public无参构造并实现MobileUiPlugin。追加结论见 [载荷与共存追加](</root/workspace/kore-own-stage1/contract-analysis/payload-coexist-addendum.md>)。
- 原保护清单 **没有 `uiEntry`**。替代 NativeIdentity.uiEntry 要返回真实UI入口类名，或新保护清单显式增加它并签名；返回 null 会落到缺字段 `getString`。

## 2. 最小补丁表

所有行号均为 apktool -r 导出的原始 smali 文本行号，`smali` 对应 classes.dex，`smali_classes2` 对应 classes2.dex。

| 层/方法 | 精确位置 | 应做变化；保留内容 |
|---|---|---|
| Bootstrap.install | [CapabilityBootstrap:2841–2861](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L2841-L2861>) | verify 应验证 ownpkg/owncert；keyId 返回32字节，不是64字节ASCII |
| Bootstrap.install 证书pin | [CapabilityBootstrap:2916–3025](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L2916-L3025>) | `signingCertificate` DER SHA256 固定官方pin换ownpin；保留X.509解析和raw protection.json签名验证 |
| Bootstrap.install 身份/版本/keyId | [CapabilityBootstrap:3038–3109](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L3038-L3109>) | applicationId已经与Context动态比较；10009先保留；pluginSystem.keyId与新keyId一致 |
| ReleaseIntegrity.initialize | [ReleaseIntegrity:858–955](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/ReleaseIntegrity.smali#L858-L955>) | 两个包名常量中的第1个（862）换ownpkg，当前APK证书pin（949）换ownpin；debuggable检查和真实证书读取保留 |
| ReleaseIntegrity.initialize 清单身份 | [ReleaseIntegrity:1114–1154](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/ReleaseIntegrity.smali#L1114-L1154>) | 第2个包名（1120）、第2个pin（1148）同步；schema1/10009保留 |
| Installer.validate | [PluginPackageInstaller:559–580](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L559-L580>)；[683–791](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L683-L791>) | applicationId常量（565）与证书pin（712）同步；variant为universal，非host的universalRelease；保留签发者自洽/验签 |
| NativeIdentity | [NativeIdentity:27–364](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/NativeIdentity.smali#L27-L364>) | 替换单类时移除旧loadLibrary/native z依赖，公开签名原样保留；seven方法详见下节 |
| manifest | [manifest证据 E0](#evidence) | package、四个provider authorities、signature级DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION及uses-permission同步；组件类名保持原样 |
| 清单 | [protection.json](</tmp/rev-kore-stage1/host-selected/assets/koreplay/protection.json>) | ownpkg/ownpin/owncert；重新生成host文件表、corePayload和必要的keyId/加密元数据，再签protection.sig |

同长度字符串原位替换可减少重编译面，但必须修复DEX SHA1/Adler32；classes2替换单类后重组也应确认全部类仍在。重新组装后的字节先定版，再算宿主files表。

## 3. 启动顺序和全部可见调用面

- [MobileApp.attachBaseContext:618](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/MobileApp.smali#L594-L644>) → Bootstrap.install（唯一可见直接调用者）；这一步早于onCreate，负责core/plugin code加载。
- [MobileApp.onCreate:711–823](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/MobileApp.smali#L697-L825>) → ReleaseIntegrity.initialize → ExecutionGuard.install → mountAssets → App.onCreate；UI缺席时只走Hawk/管理器退化路径。
- requireCapability可见6个直接调用者：MobileApp的ExecutionGuard回调、MobileExtensions.load、NodeProjectRuntime.get、MobileUiPlugins.load、ReleaseIntegrity.initialize及uiEntry。E3提供全页引用。它每次先verify+hasCapability；只有host分支遍历保护files并按capability=host做size/SHA256，非host依靠Bootstrap staged/decrypt校验，不能把requireCapability当作所有插件文件验签。
- 主APK NativeIdentity调用点：Bootstrap verify/keyId/pluginKey/decryptPayloadToFile/pluginToken(cacheStamp)；Installer verify/pluginKey/pluginToken；ReleaseIntegrity verify/uiEntry。主DEX两份、认证core和九插件DEX里均未见selfCheck额外调用；九插件DEX也未包含NativeIdentity描述符。core的NodeJsSpiderService和node插件ProjectRuntimeFiles.prepare另调用ReleaseIntegrity.requireCapability。
- UI：MainActivity.attachBaseContext先MobileUiPlugins.load，早于onCreate（[MainActivity:3778–3780](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/MainActivity.smali#L3756-L3884>)）。load先hasCapability(ui)，取ReleaseIntegrity.uiEntry，Class.forName(...,true,宿主ClassLoader)，反射无参构造并cast MobileUiPlugin，缓存loaded。E6。

## 4. NativeIdentity替代合约（保留完整性）

| 方法 | 输入/约束 | 最小可维护实现要求 |
|---|---|---|
| verify(Context) | 自身安装身份 | 当前包名=ownpkg、非debug、当前APK证书DER SHA256=ownpin；真实检查，不常量true |
| keyId(Context) | 返回byte[32] | 与保护清单pluginSystem.keyId、每插件compatibility.keyId的hex一致 |
| pluginKey(ctx,id,abi,plainSha,manifestBytes,sigBytes) | core id=`core`, abi=`core-payload`；其他id/ABI | 验证owncert、raw manifest签名、id/ABI/plainSha/包名绑定后返回32字节AES key；新设计派生key不依赖签名字节本身，避免生成环 |
| decryptPayloadToFile(ctx,id,abi,plainSha,iv,cipher,aad,out,manifest,sig) | iv12字节，GCM tag128，返回非null string表示输出成功 | 真验签+绑定参数，AES/GCM/NoPadding、AAD精确字节，核对密文摘要和明文摘要后原子写到out；异常不留part文件 |
| pluginToken(ctx,id,abi,hash) | 需32字节 | own HMAC-SHA256，域隔离 ownpkg/owncert/id/abi/hash；hash既可能是manifest SHA，也可能cacheStamp复合摘要 |
| uiEntry(Context) | 已安装ui能力 | 返回真实MobileUiPlugin实现全限定类名，或null并在签名保护清单设置uiEntry |
| selfCheck() | 无输入 | 返回自有实现可用性；当前主壳/core/九插件DEX未发现调用者 |

公开方法签名见 [NativeIdentity](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/NativeIdentity.smali>)，它们都是实例方法且保留INSTANCE。host verify不得调用ReleaseIntegrity.initialize（会互递归）。替代keyId/pluginKey应在attachBaseContext阶段已可用，不依赖UI/Hawk初始化。

### AES输入的两条区别

**更正已写回正文：两条AAD都使用keyId，不使用batchId。** Core参数来源为 [Bootstrap:3300](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L3300>) 的pluginSystem.getString("keyId")，经3483存入v15、3634追加。插件则经v17→lambda p6→buildPluginCache p6→decrypt p6传入相同keyId。native-recovery已以这两个公式通过GCM TAG认证及明文SHA复核；batchId保留为清单元数据。

**Core**：[Bootstrap:3505–3685](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L3505-L3685>)：

```text
key = pluginKey(ctx, "core", "core-payload", corePayload.plainSha256,
                rawProtectionJSON, rawProtectionSIG)
AAD = ownpkg + "|plugin-v2|core|core-payload|" + host.pluginSystem.keyId
AES/GCM tag=128, IV=base64(corePayload.iv)
check ciphertext size+sha; decrypt; check plainSha; write classes.dex
```

Core解密结果随后直接写名为classes.dex的代码包（它可以是ART可读的DEX/ZIP容器；此处不自行解ZIP）。原corePayload外层plainSha和其nested files[0]的classes.dex SHA不同；重封时分别按实际容器和内层成员更新，别混用。

**Plugin**：[Bootstrap.decrypt:1792–1999](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L1792-L1999>)、E5：

```text
key inputs = (pluginId, singleABI, payload.plainSha256, rawPluginJSON, rawPluginSIG)
AAD = ownpkg + "|plugin-v2|" + pluginId + "|" + ABI + "|" + host.pluginSystem.keyId + "|" + guardSha256
```

保留现有ABI guard so字节（即使不再调用）时，原guardSha不变，无须删guard检查；若重建so，host files、插件guardSha、AAD及加密结果同步更新。

## 5. 插件ZIP和兼容检查

[Installer.validate:243–447](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L243-L447>)：仅允许三份非目录成员 `plugin.json / plugin.sig / payload.kpg`，禁止重复。json 1..8MiB、sig 1..64KiB、payload 1..256MiB。schema接受1或2，但后续PluginCompatibility.check要求2。固定包名ownpkg、variant universal、pluginId正则、版本格式、title≤40/description≤200。

[Installer:683–1420](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L683-L1420>)：证书DER pin→signerSha自洽→raw json验签（或token命中）→恰好一个当前进程可用ABI→hostCatalog/guard→pluginKey→payload路径/size/IV12→files非空、无绝对路径/`..`/重复、size≥0、sha64小写十六进制→兼容性。

[PluginCompatibility.check:57–350](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.smali#L57-L350>) 真实保留：hostApiMin/Max包围hostApi、内置pluginApi匹配host.apis[id]，扩展走extensionApi；keyId一致；imports.host⊆host.exports，host.imports[id]⊆plugin.exports，plugin.resources⊆host.resources。checkPair处理插件间imports/exports。代码类名不改时保留现有符号blob，资源ID和代码包名全面重命名反而增大合约面。

checkGuard从host files找 `lib/ABI/libmobile_guard.so`的摘要，对比插件guardSha（[PluginCompatibility:434–565](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.smali#L434-L565>)，E7）。Bootstrap.decrypt还对APK里真实so再算摘要；不是只相信两份JSON互相相等。

## 6. token为null的明确行为与缓存取舍

- [cacheStamp:1597–1681](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L1597-L1681>) = token(ctx,id,`cache|`+abi, SHA256(`kp-cache-3\n`+cacheKey+`\n`+meta))，null/非32字节显式返回null。
- [commitCache:1706–1773](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L1706-L1773>) 对null只记warning，仍commit+parse；没有对token的强制getClass。首个冷启动不会仅因此中断。
- [loadCache:6629–6738](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L6629-L6738>) 缺stamp或新token=null返回miss，导致每次重启重建代码/资源缓存。它不是播放进度数据库缓存。
- [Installer:952–1004](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L952-L1004>) token与`.id-abi.token`命中会跳过Java Signature.verify；pluginKey依然拿原始manifest/signature。提供own HMAC并在pluginKey真验签即可；或仅对非`cache|`命名空间返回null，保留bootstrap缓存又让Installer每次走Java验签。

## 7. 自引用/生成顺序（采用自有key派生）

1. 固定ownpkg、owncert、own encryption root/keyId、所有代码与资源字节、ABI、guard so、batchId；接口/资源blob先保留。
2. 核心/插件明文分别定版→plainSha；各插件内层files用真实成员size/hash。
3. 用与新Java相同、**不依赖最终manifest/signature字节作为KDF材料**的方案派生key；选IV；以精确AAD加密核心/插件→ciphertext size/sha。
4. 生成各plugin.json（ownpkg/owncert/keyId、guard/batch、payload摘要/IV、files、兼容blob），序列化一次后对原始bytes签名，三成员封包。签名输入不是parse后重排的JSON。
5. 把核心/代码/资源/最终嵌入资产放入host，生成全部非排除条目的files。原样本799条；按capability保留host/python分类。
6. 写protection.json（ownpkg/owncert/keyId、core metadata、files，必要时uiEntry）；对原始bytes签protection.sig。
7. APK zipalign+APK签名。后续签名只新增/更新已排除的v1签名成员或APK signing block，不改变被hash的解压成员字节。再次验证file set与每项hash以及两个应用层签名。

排除谓词精确见 [ReleaseIntegrity:102–214](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/ReleaseIntegrity.smali#L102-L214>)：目录；`assets/koreplay/protection.json`；`assets/koreplay/protection.sig`；精确`META-INF/MANIFEST.MF`；以`META-INF/`开头且扩展SF/RSA/DSA/EC（扩展忽略大小写）。其它META-INF、资源、DEX、native、core.kpg均入表。initialize还要求集合完全相同且双方无重复（[ReleaseIntegrity:1157–1299](</tmp/rev-kore-stage1/host-smali/smali_classes2/com/github/tvbox/osc/mobile/security/ReleaseIntegrity.smali#L1157-L1299>)）。因此清单自身和自身签名不进files，无hash固定点问题；若KDF自行加入最终manifest签名将人为引入加密环。

## 8. 共存隔离：已见与待核

- binary manifest四authority必须全部改：`.fileprovider`、`.androidx-startup`、`.com.squareup.picasso`、`.autosize-init-provider`；signature权限名亦改。保持完整组件类名，进程名后缀不应当当作代码包名替换。
- [MainActivity导出诊断:225–239](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/MainActivity$exportStartupReport$1.smali#L225-L239>) 动态取Context包名+`.fileprovider`，随manifest匹配，无额外硬编码authority补丁。
- Bootstrap能力/cache/lib目录在`getNoBackupFilesDir()/capabilities/plugin-v2`；[Installer.install:1972](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.smali#L1972>)、Bootstrap原始插件同在`getNoBackupFilesDir()/plugins`，改applicationId自然隔离。
- 公共数据根与clan聚合地址同步改为等长`KoreOwn_`：host ApiConfig、UI LocalScriptSourceStore/BackupStore/RfwThemeStore、core RemoteServer Transfer、截图MediaStore目录；WebDAV默认名改`KoreOwn_.korebackup`。精确方法/行号列在 [追加报告](</root/workspace/kore-own-stage1/contract-analysis/payload-coexist-addendum.md>)。
- 端口9978已在IOException后自动递增尝试至9998，并同步Proxy/IJK实际端口；UI LiveRepository将输入中的9978替换为实际地址，本轮保持该回退。
- 官网仅AboutDialog用户点击UriHandler.openUri；在固定主壳+core/UI的APK安装/更新URL搜索边界内未发现Kore自更新链。通用WebView下载和Crosswalk运行库更新不是Kore更新。OAuth scheme/deep link保持会令Android候选处理器同时出现；回调归属留给后续功能回归。

<a id="evidence"></a>
## Evidence索引

- E0 `ev_3c68bfdbfdf265f5b9c397ef14cd4002d1f3ae96c0a586c1a3eb01caa622ad79`：固定APK身份、manifest、签名。v3验证有效；v2记录incomplete-required-fields，不能把每scheme都写成独立全部通过。
- E1 `ev_7645fe29681b8c7f324cebfea3ad884e9aa6c2deb3e4cc23f091184e4980525f`：Bootstrap.install前150/1460指令，含verify/keyId/pin/验签/manifest身份/keyId，分页证据。
- E2 `ev_6f5776bcb664627daa72556081f4abaa3b51908b89d432a1668fcb4e1332787a`：ReleaseIntegrity.initialize完整277指令。
- E3 `ev_b20603e934b76e87ba544349581c45ffea5ff2b16d1e5a1d7e7a65262e0f6234`：requireCapability 6直接调用者；仅静态引用。
- E4 `ev_e994894173b4a4faa70e26d9cfd5502a5452cad5313ab10eb1f20f57e4bec4c5`：Installer.validate第135–289/620指令（包名、pin、验签初始化、token输入），分页证据。
- E5 `ev_070be512e9a2412924a44c93aec9cd2bf302cea5e87a80ecc1c5c3377550c48d`：Bootstrap.decrypt完整106指令。
- E6 `ev_52e9eec1517d1f4b060512001227371f38c9b3ba8e498424a8e545d4f6caaeef`：MobileUiPlugins.load完整36指令。
- E7 `ev_f8ebe4b754e700e46e6429f305116c4157d4f4bc84acc1c365c891bccb339476`：PluginCompatibility.checkGuard完整60指令。
- E8 `ev_238fc381a14b778b851bd6e61ad77e8ff202d9b86ab0324c9b8fa58628c1700e`：Bootstrap.install唯一主APK直接调用者。
- E9 `ev_0436725887080ec4741a41eb59b5a26e145ac86c9c47a2f355058a8573d79198`：NativeIdentity.uiEntry唯一主APK直接调用者。
- E10 `ev_4b4590da595205427f04a362831c4467a762081a2ee0574b1b9bf6c197fab105`：主APK两DEX未定义PluginRuntime；只界定该搜索边界，未排除动态载荷。

可重跑的只读摘要：[inspect_contract.py](</root/workspace/kore-own-stage1/contract-analysis/inspect_contract.py>)；已生成公钥/元数据摘要：[contract-summary.json](</root/workspace/kore-own-stage1/contract-analysis/contract-summary.json>)（不含私钥）。共享MCP active target/brief/plan/mode均未改动；未编辑宿主、未操作手机。
