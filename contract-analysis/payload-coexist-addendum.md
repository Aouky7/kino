# 已认证载荷与共存追加（task-2定稿）

固定输入不变；以native-recovery交接的 [core.classes.dex](</tmp/rev-kore-stage1/native-worker/core.classes.dex>)（SHA `37626c5ab1faf9e43d6412f07f35544231f4193dc065a7473f97976e94e4bb3f`）、[ui.classes.dex](</tmp/rev-kore-stage1/native-worker/ui.classes.dex>)（SHA `3ac63f851ebd491db12711bbd04deae4f8dd58238eb7c542eb787a2a402071c0`）及同目录九个*.plain.zip为只读目标。GCM认证由native-recovery完成；本成员另核对九包plainSHA和每个manifested file的集合/大小/摘要，9/9通过。结果：[payload-audit.json](</root/workspace/kore-own-stage1/contract-analysis/payload-audit.json>)。

## 必须写回构建的字段

1. 两条AAD均为 **keyId，不是batchId**（首稿错误已从原文替换）：

```text
core: ownpkg|plugin-v2|core|core-payload|keyIdHex
plugin: ownpkg|plugin-v2|pluginId|ABI|keyIdHex|guardSha256
```

core keyId从 [Bootstrap:3300](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali#L3300>) 取出，3483移到v15，3634拼接；普通插件从v17经4982传lambda p6，继续buildPluginCache/decrypt p6。恢复成员用该格式逐包TAG验证通过。Core解密结果是ZIP（310915字节），内含804216字节classes.dex；Bootstrap原样将ZIP容器存为`classes.dex`，ART仍按容器内容加载。

2. `uiEntry=com.github.tvbox.osc.mobile.plugins.BuiltinMobileUiPlugin`。MCP class_show确认public final、implements MobileUiPlugin、public无参构造、mount/fontScale等10方法。原生恢复值与此相同。证据 `ev_0fda85a3d663b37e520982b15871c10b0990b8aafbbb54822b104ea176f5d24f`。

3. ownapp包名替换应覆盖UI媒体Intent action：`com.koreplay.mobile.playback.{START,STOP,TOGGLE,NEXT,PREVIOUS}`和`com.koreplay.mobile.pip.CONTROL`；宿主组件/接口的`com.github.tvbox...`继续保留。Lead的payload DEX等长包名替换覆盖这些常量。

## 公共数据写入：等长KoreOwn_隔离

下面是实际路径语义，替换前缀`Koreplay/`→`KoreOwn_/`；clan URL内路径也同步。不要替换官网`/Koreplay-site`。

| 层/方法 | 原路径或名字 | 定位 |
|---|---|---|
| core RemoteServer.getTransferDirectory | 外部根/Koreplay/Transfer，存在则沿用，否则mkdirs | [RemoteServer:262](</tmp/rev-kore-stage1/contract-worker/core-smali/com/github/tvbox/osc/server/RemoteServer.smali#L262>)；MCP `ev_cfb78fa86703cf039209aac506789379c9095f1c59a60a925987b9ff0ebff0d1` |
| UI LocalScriptSourceStore.managedDirectory / aggregateApi | 外部根/Koreplay/peekpro_sources；clan://localhost/Koreplay/peekpro_sources/sources.json | [managedDirectory:1781](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/data/LocalScriptSourceStore.smali#L1781>)；[aggregateApi:572](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/data/LocalScriptSourceStore.smali#L572>)；MCP `ev_08ffac1451a557d46f295ca2ab3b01c436cb1332df56d2efcbd9c51afb335d94` |
| host ApiConfig | 同上clan聚合地址 | [ApiConfig:3966](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/api/ApiConfig.smali#L3966>) |
| UI BackupStore.Companion.create | scriptsDir指向同一个peekpro_sources公共根；备份和恢复都依赖它 | [BackupStore$Companion:274](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/data/backup/BackupStore$Companion.smali#L274>) |
| UI RfwThemeStore.externalDirectory | 外部根/Koreplay/home_themes | [RfwThemeStore:1931](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/home/rfw/RfwThemeStore.smali#L1931>)；MCP `ev_e92c6282f92dcba0026470f6e6b08d892cbc37d43d7a6c7bfec6651dc8d628e1` |
| UI截图+core图片保存 | MediaStore目录/Koreplay或Koreplay | [PlayerSession:8845](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali#L8845>)；[ImgUtil:193](</tmp/rev-kore-stage1/contract-worker/core-smali/com/github/tvbox/osc/util/ImgUtil.smali#L193>)和899 |
| WebDAV默认文件 | Koreplay.korebackup→KoreOwn_.korebackup | [WebDavBackupClient$Connection:190](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/data/backup/WebDavBackupClient$Connection.smali#L190>)，防未来相同账号目录的同名覆盖 |

内部Room库`koreplay.v3.db`、Hawk/SharedPrefs、filesDir、cacheDir、getExternalFilesDir(local_configs)都在Context沙箱，独立applicationId自然隔离，无需全改名称。FileUtils.getRootPath仍是用户外部存储根，服务于用户选择的本地文件协议；不要为根路径再套KoreOwn_，会破坏既有file:/和clan路径语义。默认/管理写入根已由上表隔离。

## 端口9978碰撞已有回退

[ControlManager.startServer:152](</tmp/rev-kore-stage1/contract-worker/core-smali/com/github/tvbox/osc/server/ControlManager.smali#L152>) 用RemoteServer.serverPort初值9978创建NanoHTTPD；IOException后port++、stop当前实例、重建并重试，尝试范围9978…9998（新值到9999时停止）。成功后调用Proxy.set(actualPort)及IjkMediaPlayer.setDotPort(...,actualPort)。证据 `ev_aee7a178010abcd6267f298f058502220d1ba33dddb78fd0a223c2a8c04ceea8`。

[LiveRepository:1334](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/data/live/LiveRepository.smali#L1334>) 首先从ControlManager.getAddress(true)取得实际地址，再把来源中的`http://127.0.0.1:9978`重写成该地址。两处9978是兼容已有来源的匹配常量，保留。已有碰撞回退满足本轮最小共存，无端口补丁必要；设备回归仍应观察实端口。

## 官网、自更新与通用下载边界

在固定主宿主两DEX、core和UI的应用包路径中，检查了`ingriddaleusag`、APK后缀/安装MIME、INSTALL_PACKAGE、setDataAndType、DownloadManager、release/update URL及Update类。未发现Kore应用自身自动取官方APK并安装的链。

- AboutDialog的官网/项目/LICENSE/NOTICE来自用户点击lambda（[AboutDialog:1207](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/settings/AboutDialogKt.smali#L1207>)）；最终是UriHandler.openUri外部打开。MCP `ev_e8d1e2cbfb0cbe6b51701c66eaa8dd53dc53a420c975f4dcd2db1bba64746728`。本轮保留这些链接。
- UI唯一DownloadManager在[NodeWebviewScreen:10370](</tmp/rev-kore-stage1/contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/node/NodeWebviewScreenKt.smali#L10370>)通用WebView下载回调：URLUtil.guessFileName→公共Downloads→enqueue，没有自动APK安装。这是显式网页下载流程，冷启动不触发。公共Downloads仍是用户共享下载目录，未改为私有目录以保留原功能。
- 主宿主Crosswalk XWalkUpdater是浏览器运行库通用升级类；FileBrowser的APK MIME用于按用户选择打开文件；均不等于Kore应用自身静默更新。
- OAuth `koreplay://`与https回调保留会同时出现两个候选处理器，属于后续登录回归。未执行网页请求、登录或手机操作。

## 插件内部身份与contentSha256

九个DEX全量字节标记扫描（每个ZIP全部.dex）：均无NativeIdentity描述符、官方证书pin、`contentSha256`、`PluginRuntime`、`verifyEntry`字符串。UI只有ownapp需替换的媒体action包名；node插件ProjectRuntimeFiles.prepare调用ReleaseIntegrity.requireCapability，MCP `ev_eb9015e2564aa35517db2ebefdf81ca1998f754114d690571a1a9630bd800461`。core全量smali无NativeIdentity/官方pin/contentSha，只有NodeJsSpiderService调用requireCapability。限定静态标记覆盖不包括反射动态构造或native内部字符串重建。

`contentSha256`原算法 **未正向恢复**：用原ijk清单检验2012种常见files排序/序列化/串接格式无匹配；九个认证ZIP又检验实际文件bytes排序拼接、文件名+bytes等4类，仍无匹配。脚本与结果：[test_content_hash.py](</root/workspace/kore-own-stage1/contract-analysis/test_content_hash.py>)、[content-hash-results.json](</root/workspace/kore-own-stage1/contract-analysis/content-hash-results.json>)。不把任一猜测写成官方算法。

目前主壳/core/九插件DEX没有该字段的runtime读取者；真正token输入是SHA256(raw plugin.json)，Bootstrap的cacheKey含id/ABI/plainSha/SHA256(raw manifest)/包长mtime/APK属性/keyId。因此Lead采用new plainSHA作自有content ID不会跳过已观察到的加载完整性检查；更新plain/files/payload/raw JSON会使token/cacheKey变化。这是自有内容ID设计，不声称复刻了官方生成算法。

## bundle seed时序与restore

host保护清单的旧`plugins`数组不是当前加载入口；Bootstrap从pluginSystem.apis迭代noBackup/plugins/{id}-{abi}.koreplugin，再扫描不在apis中的extension。改数组本身不会复制内置包。

seed挂在NativeIdentity.keyId的verify成功后符合实际启动时序：MobileApp.attachBaseContext→Bootstrap.verify→keyId(seed)→保护清单/core加载→原插件validate。保持verify纯校验，省去大量重复写动作。仅缺marker首次seed、目标存在保留、所有copy/fsync/rename成功后marker。因为seed早于Bootstrap原文件锁，采用独立跨进程noBackup文件锁并锁内重查marker/target；不能仅靠Java synchronized。

[MobileApp:607](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/MobileApp.smali#L607>)在`:restore_restart`进程跳过Bootstrap；[RestoreRestartActivity:30](</tmp/rev-kore-stage1/host-smali/smali/com/github/tvbox/osc/mobile/bootstrap/RestoreRestartActivity.smali#L30>)用Context.package动态拼接进程后缀，改包后仍一致。ProfileInstaller receiver等冷启可能再次走Application，但跨进程锁+marker将其做成幂等。noBackup marker与插件目录同生命周期；用户主动卸载插件后不自动seed，符合一次性种包意图。手工恢复若只清plugins而保留marker，就保持未装并由原管理器恢复；不把它误报为新首装。

范围在此关闭：无宿主编辑、无安装、无手机操作。相关临时反汇编仅用于本次Lead后续初启定位；本成员输出均位于contract-analysis。
