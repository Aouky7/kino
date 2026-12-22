# Kino 离线下载功能（宿主 1.6.2 / UI 1.0.35 / download 1.0.4）

日期：2026-12-22。目标：在 Kino（Koreplay 自有签名 1.6.0）上新增完整离线下载能力：宿主前台 DownloadService、download 扩展插件（直链 + HLS）、UI 插件播放器菜单下载入口与下载管理界面。

## 基线

- 宿主 APK：`Kore-Own-build20-arm64.apk`，1.6.0 / 1006001，SHA-256 `73bc751214338ee87c604c6211fbe8a60480ffefe6e3159c02e6e386096f22c8`（GitHub Release v1.6.0-kino）。
- UI 插件：`ui-arm64-v8a-own-1.0.33.koreplugin`，SHA-256 `e8e685d408888b0e0d96d98fc9066e6991ea836e9e44e5e88d183b7896d82aa4`。
- 旧 `out/` 固定输入已清理，本轮采用“对已发布 APK 增量改包”的路线（baksmali/smali + 二进制 AXML 编辑 + 重签 protection）。

## 产物

| 产物 | 版本 | SHA-256 | 字节 |
| --- | --- | --- | ---: |
| `Kore-Own-download-arm64.apk` | 1.6.2 / 1006003 | `8881e2393e46503bb25b7e82851fab454f0012852ed810e854f8ae337e1c12f3` | 17,304,540 |
| `download-arm64-v8a-own-1.0.4.koreplugin` | 1.0.4 | `00a0031f49273e3b000881f89ea2aa5a8b6636e501781b37787e7fca98321f18` | 29,442 |
| `ui-arm64-v8a-own-1.0.35.koreplugin` | 1.0.35 | `6f8ae7806d3d763ce14715c2ad9e91847a11364e58a6856fe14bf4a9faf441a3` | 6,411,313 |

## 宿主 1.6.1

- `classes.dex`（primary）：`CapabilityBootstrap.install` 版本常量 `0xf59b1→0xf59b2`、hostStamp `":1006001"→":1006002"`。DEX SHA-256 `475c405112a37a20070dcd54d191e50ac8d98f934b5e63cc641c3d8e9c99b8b1`。
- `classes2.dex`（secondary）：`ReleaseIntegrity.initialize` 版本常量同上；新增 `com.github.tvbox.osc.mobile.download.DownloadService`（前台服务，通知栏进度，反射调用下载插件 `DownloadCore`）。DEX SHA-256 `2a8a58d37157fb31c9ca036e8335ee47d223ea5c884b2487fca8d6d024a35d74`。
- `AndroidManifest.xml`：versionCode 1006003、versionName 1.6.2；新增 `<uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC"/>`、`<service android:name="com.github.tvbox.osc.mobile.download.DownloadService" android:exported="false" android:foregroundServiceType="0x1"/>`、`<activity android:name="com.github.tvbox.osc.mobile.ext.download.DownloadActivity" android:exported="false"/>`。
- `assets/koreplay/protection.json`：同步 versionCode/versionName 与 `AndroidManifest.xml`、`classes.dex`、`classes2.dex` 三项大小/摘要；`ownBuild.feature=build20-download`；`protection.sig` 用原证书（`dc00781f…`）SHA256withRSA 重签。
- APK 用原证书 v2+v3 重签（v1 关闭），zipalign 通过；`apksigner verify` 与 protection 签名、806 条 files 逐项核对通过。
- `core.kpg` 未改动（ReleaseIntegrity 在宿主 secondary DEX，不在 core）。

## download 插件 1.0.2（extension）

- 入口类：`com.github.tvbox.osc.mobile.ext.download.PluginEntry`（`MobileExtension`），注册 `onAppStart`（保存 Context、恢复任务）与设置项“服务与存储 → 下载管理”（`SettingsEntry`，图标 `Icons.Rounded.Download`）。
- 引擎 `DownloadCore`：任务队列/持久化（`files/kino-download/tasks.json`）、暂停/继续/删除、直接下载（Range 续传）、HLS（m3u8/master 变体选择、并发 4 分片、AES-128 CBC、fMP4 init 分片、TS 合并）、MediaScanner 扫描。
- `DownloadActivity`：原生 Android 界面（任务列表、进度、全部暂停/继续、单项暂停/继续/删除/播放）。
- 保存目录：优先 `Download/Kino`（有存储权限或 MANAGE_EXTERNAL_STORAGE 时），否则 `Android/data/com.koreplay.ownapp/files/Download/Kino`。
- 1.0.2：首包探测改用 `Range: bytes=0-`（与播放器一致），并记录续传响应。
- 1.0.1：调试日志写入 `Download/Kino/.debug.log`（含响应码/长度/错误栈）；旧本体缺 Activity 时弹提示。
- 元数据：`builtWithHostVersion=1006002`、`guardSha256`=宿主 `libmobile_guard.so` 摘要、`keyId=sha(payload-root)`、`exports` 由实际 DEX 生成、`imports.host` 覆盖宿主导出（17 项）；`requires=["ui"]`。

## UI 1.0.34

- 基线 UI 1.0.33，仅替换 `classes.dex`（新增 13 个符号）。
- 新增 `com.github.tvbox.osc.mobile.ui.player.DownloadMenuEntry`（反射读 `PlayerSession.mediaRequest` 的 `url/headers/title`，调用下载插件 `DownloadCore.enqueue`），并在 `PlayerChromeCinemaKt` 的两处播放器菜单构建点插入 `invoke-static {v10, v0}, ...DownloadMenuEntry;->add(Ljava/lang/Object;Ljava/util/List;)V`：内联菜单（`:goto_5d2`）与全屏菜单（`:goto_a58`，1.0.35 补）。
- 插件元数据：`pluginVersion=1.0.35`、`builtWithHostVersion=1006002`、`compatibility.exports` 按新 DEX 重建（旧导出全部保留）、`imports.host` 增补 4 个新引用；payload 重新加密封装，回读通过。

## 复现命令（源码在 `native-d/download/`）

1. `baksmali d <base apk>/classes.dex -o host-primary-smali -j 4`、`baksmali d classes2.dex -o host-secondary-smali -j 4`。
2. 用 `patch_manifest.py` 生成新 manifest；`DownloadService.java` 编译为 smali 放入 `host-secondary-smali/.../download/`；改版本常量。
3. `smali assemble -a 26 -j 4 -o classes.dex host-primary-smali`（secondary 同理）。
4. `build_host_download.py --manifest … --dex … --dex2 … --out …` 重封并签名。
5. `seal_download.py`（下载插件）、`seal_ui1034.py`（UI）分别产出 `.koreplugin`。

## 1.6.2 修复记录

- 1.6.1 的 `patch_manifest.py` 把新增 `<service>`/`<activity>` 追加在 `</application>` 之后（根层级），PackageManager 忽略，导致「下载管理」点开报 ActivityNotFound、DownloadService 也未注册。
- 1.6.2 改为在 `</application>` 之前插入；已用 androguard 与 aapt 确认组件位于 `<application>` 内。

## 1.0.3 修复记录（真机反馈：任务失败 HTTP 404）

- 真机：1.6.2 安装后「下载管理」可打开；旧任务（21:52 创建，`.parts` 已有 1024 B）重试时 `Range: bytes=1024-` 返回 HTTP 404。
- 1.0.3：续传遇到 403/404/410 自动回退为 `bytes=0-` 从头下载；若仍 4xx 则报“HTTP 4xx（下载地址已失效，请回到播放页重新点「下载」）”并停止重试；4xx 属致命错误不再重试 3 次。
- 同标题、同路径（忽略 query）再次入队时刷新链接并复用分片，避免产生重复任务；日志里记录去参 URL 与请求头键名。
- 下载管理点击任务新增「详情」（状态/大小/失败原因/地址/文件路径）。

- 1.0.4：重新入队匹配改为「同去参 URL 或同标题（非默认“视频”）」，链接路径变化时也复用已有分片。

## 待验证

- 真机覆盖安装 1.6.1、插件导入/启用、播放页“下载”入口、设置页“下载管理”、后台/锁屏下载、杀进程重启续跑、断网本地播放。
- 未做真机验收前，不宣称功能可用；回滚包 `Kore-Own-build20-1.6.0-rollback.apk` 已放到 `/sdcard/Download/DSH-Go/kore/`。
