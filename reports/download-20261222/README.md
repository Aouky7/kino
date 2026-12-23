# Kino 离线下载功能（宿主 1.6.2 / UI 1.0.36 / download 1.0.10）

日期：2026-12-22。目标：在 Kino（Koreplay 自有签名 1.6.0）上新增完整离线下载能力：宿主前台 DownloadService、download 扩展插件（直链 + HLS）、UI 插件播放器菜单下载入口与下载管理界面。

## 基线

- 宿主 APK：`Kore-Own-build20-arm64.apk`，1.6.0 / 1006001，SHA-256 `73bc751214338ee87c604c6211fbe8a60480ffefe6e3159c02e6e386096f22c8`（GitHub Release v1.6.0-kino）。
- UI 插件：`ui-arm64-v8a-own-1.0.33.koreplugin`，SHA-256 `e8e685d408888b0e0d96d98fc9066e6991ea836e9e44e5e88d183b7896d82aa4`。
- 旧 `out/` 固定输入已清理，本轮采用“对已发布 APK 增量改包”的路线（baksmali/smali + 二进制 AXML 编辑 + 重签 protection）。

## 产物

| 产物 | 版本 | SHA-256 | 字节 |
| --- | --- | --- | ---: |
| `Kore-Own-download-arm64.apk` | 1.6.2 / 1006003 | `8881e2393e46503bb25b7e82851fab454f0012852ed810e854f8ae337e1c12f3` | 17,304,540 |
| `download-arm64-v8a-own-1.0.10.koreplugin` | 1.0.10 | `9eab1592b24836fe3d8819e41415ca17d2128c3cb8f6aa997d757bb6abc43b6e` | 35,223 |
| `ui-arm64-v8a-own-1.0.36.koreplugin` | 1.0.36 | `27d103efacd154756970ac561b7f2253ee3c8726b72a8a04467a2d8f97e9b8e8` | 6,411,635 |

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

## 1.0.5（真机反馈：本地代理链接 404 + 大文件单连接慢/断流）

- 新增 `Segmented`：直链总长 ≥ 8MB 时切成 4 段并行 Range 下载（`bytes=a-b`），各段独立 `.part` 文件与 `seg/state.txt` 进度；支持暂停/继续/重启续跑，全部完成后合并为 `video.part` 再走 `directOutput`；服务器忽略 Range（返回 200）或 Content-Range 起点不符时抛 `Unsupported`，调用方清空分段状态并退回单连接。
- 新增 `DownloadTask.WAITING`（状态 5，「等待链接」）：本地代理地址（127.0.0.1/localhost）返回 403/404/410 等致命错误时不再直接失败，改为每 15 秒重试一次、最多 60 次（约 15 分钟）；期间用户重播该视频并重新点「下载」会刷新链接并立即接上（同标题匹配 → `generation++` → 重新排队）。
- `downloadDirect` 续传入口先探总长（`probeTotal`，`bytes=0-0` 读 Content-Range），写回 `t.total`；旧任务已有 `video.part` 时仍走单连接续传，不打断。
- DEX SHA-256 `2cc8d2e6cacac73a147cb5574c3f3df31fe236fc36f76fb84393b007bbcb938b`；exports 285、imports 17；已替换手机目录里的 1.0.2/1.0.4。

## 1.0.5 本地验证（JVM 21，java.net + 本地 Range 服务器）

- 12,595,257 B 随机文件，4 段全新下载 → 合并后 SHA-256 与原文件一致。
- 预置 0.part(1000 B)/1.part(500,000 B) + state.txt 后再次下载 → 断点续传完成，SHA-256 一致。
- 限速服务器下 400ms 后置 `pauseFlag` → 抛 `stopped`，4 个分片与 state.txt 保留；再次调用续跑 → SHA-256 一致。
- 服务器忽略 Range 返回 200 → 抛 `Segmented.Unsupported`（调用方回退单连接）；返回 403 → `FatalException: HTTP 403（下载地址已失效…）`。

## 待验证

- 真机覆盖安装 1.6.1、插件导入/启用、播放页“下载”入口、设置页“下载管理”、后台/锁屏下载、杀进程重启续跑、断网本地播放。
- 1.0.4 真机日志（`Download/Kino/.debug.log`，22:12–22:15）：旧任务 404 提示正常；2GB 夸克直链走本地代理 5266 下载，单连接约 259MB 后断流（ProtocolException），随后 404。1.0.5 的分段下载与 WAITING 状态针对此场景，待用户导入 1.0.5 后复测。
- 未做真机验收前，不宣称功能可用；回滚包 `Kore-Own-build20-1.6.0-rollback.apk` 已放到 `/sdcard/Download/DSH-Go/kore/`。

## 1.0.6（真机反馈：1.0.5 四线程分段不可靠）

- 回退 `Segmented` 分段实现，恢复单连接直链下载（`video.part` + Range 续传），保留 `DownloadTask.WAITING` 与失效链接提示。
- 真机日志：23:35 单连接首次读到 66,560 B 后 `unexpected end of stream`，第 3 次尝试连续写到 50 MB，说明本地转发代理会间歇断流，重试 + 续传能继续。

## 1.0.7（真机反馈：下载中出现失败原因 / 重启后要重新下载）

- `runAttempts` 每次尝试开头清空 `t.error`，`finish` 也清空；`attach()` 不再重置本进程内正在运行（`RUNNING`）的任务状态，修复「打开下载管理后运行中的任务显示排队中并残留上次错误」。
- `listTasks` / `hasActive` / `summaryShort` 先 `loadLocked()`，避免进程重启后首次读取为空。
- `saveLocked` 改为「先 rename 成功再删旧文件」，避免写一半崩溃导致 `tasks.json` 丢失。
- `DownloadActivity`：详情只在 `FAILED` 时显示失败原因，`WAITING` 时提示等待新链接；`WAITING` 任务菜单新增「继续 / 重试」。
- 失效链接提示改为「下载地址已失效，重播该视频会自动续上」。

## UI 1.0.36（播放时刷新下载链接）

- `DownloadMenuEntry` 新增 `notifyPlay(Object request)`：反射取 `getUrl/getHeaders/getTitle`，调用 download 插件 `DownloadCore.refreshFromPlay(url, headers, title)`。
- 在 `PlayerSession.play(PlayRequest)` 里 `mediaRequest` 赋值后插入 `invoke-static {p1}, ...DownloadMenuEntry;->notifyPlay(Ljava/lang/Object;)V`。
- `refreshFromPlay` 按标题匹配未完成任务，更新 url/headers、`generation++`、置回 `QUEUED` 并 `scheduleLocked()`；`waitForLink` 的旧工作线程在下一次检查（≤15 秒）发现 generation 变化后让位，新任务从 `video.part` 断点续传。
- DEX SHA-256 `cc8f2b8606e6bb70aec85f540332191bf834205d4104e9bb706d60a8df459de5`（基线 UI 1.0.35）。

## 1.0.8 / UI 1.0.36 待验证

- 1.0.8：`refreshFromPlay` 跳过用户手动暂停（`PAUSED`）的任务，只刷新等待链接/已失败/排队中任务。
- 导入 UI 1.0.36 + download 1.0.8 后：下载中打开下载管理不再显示「排队中 + 上次失败原因」；杀进程重启后任务进度保留；重播同一视频自动刷新链接并从断点续传。
- 手动暂停的任务在重播同一视频时保持暂停，不被自动恢复。
- 仍受外部限制：播放地址是内容源给出的本地转发链接（`127.0.0.1:5266/fishplay/...`），只在那次播放会话内有效；Kino 自身无法在重启后重建该链接，只能等用户重播同一视频后自动续上。

## 1.0.9（本机代理地址上的内容级错误立即失败）

- 真机与 JVM 测试台发现：播放地址是 `127.0.0.1` 本地转发时，HLS 直播流、空播放列表、不支持的加密方式、密钥长度异常、无法创建/写入下载目录这些**内容或存储本身的问题**会落进「等待链接」，每 15 秒重试一次、最长挂 15 分钟才判失败。
- 1.0.9：新增 `DownloadCore.ContentException`（内容/存储级错误，换新链接也不会好）；`Hls` 的空列表、直播流（无 `EXT-X-ENDLIST`）、加密方式、密钥长度、写盘失败以及 `downloadOnce` 建目录失败改抛它。`runAttempts` 与 `waitForLink` 在重试前先判 `ContentException` → 立即 `FAILED` 并保留原因；403/404/410 等链接失效仍走 `WAITING`，等待重播刷新。
- DEX SHA-256 `2259f9b74f8650b1828b95edf838162a2c7a2015a757d026a1d8ca8805d0ee97`（47,024 B）；元数据 `builtWithHostVersion=1006003`，exports 242、imports 17，独立验签通过。
- 已放 `/sdcard/Download/DSH-Go/kore插件/`，删除 1.0.8；`kore-own-plugins` 源码镜像、catalog、README 同步到 1.0.9（提交 d911fa4）。

## 1.0.10（直链多连接分段下载）

- 瓶颈：真机日志里直链只开一条连接，经本地代理约 1.4–3.5 MB/s，而线路可达 12 MB/s。
- 1.0.10：直链文件总长 ≥ 8 MB、服务器支持 Range 时，把文件切成 4 段各开一条连接并发拉取（`SEG_PARTS=4`、`SEG_MIN_TOTAL=8MB`）。每段进度写在任务目录 `segs.json`，暂停/杀进程后 `loadSegs` 校验分片表与 `video.part` 长度后从各自断点续传；每段单独重试 4 次（退避 0.8s×次数）。
- 回退：任一分片收到 200（不支持 Range）或 `Content-Range` 起始不符 → `SegUnsupported`；分段整体失败时按「从 0 起连续完成的前缀」截断 `video.part`，删 `segs.json`，把任务标记 `segOff` 后回退单连接续传，后续重试不再走分段。
- 单连接路径不变（含 1.0.6 起保留的 403/404 回退与等待链接逻辑）；小文件（< 8 MB）与 HLS 不走分段。
- DEX SHA-256 `c94b7081493ccdabec3287820ff565cc15435d7c12ff74e1b4b91f65de5dadec`（54,908 B）；元数据 `builtWithHostVersion=1006003`，exports 242、imports 17，独立验签通过。
- 已放 `/sdcard/Download/DSH-Go/kore插件/`，删除 1.0.9；`kore-own-plugins` 源码镜像、catalog、README 同步到 1.0.10。

## JVM 测试台（download-plugin/test，27 个场景全部通过）

- 用本地 HTTP 固定件服务器 + 最小 Android 桩在 JVM 上直接跑 `Http/DownloadTask/Hls/DownloadCore`：直链、暂停/继续、杀进程重启恢复、HLS（普通/master 变体/AES-128/fMP4/直播/空列表）、本机地址内容级错误、403 等待链接后刷新续传、去重、批量排队、全部暂停/继续、取消删除、请求头、存储目录（三种回退）、文件名净化与重名、m3u8 嗅探、重定向、日志脱敏。
- 复现：`cd /root/workspace/kore-dl/download-plugin/test && python3 run_tests.py [场景名]`；构建 DEX：`python3 /root/workspace/kore-dl/tools/build_download.py`。
- 1.0.10 改动后 `27/27 scenarios passed`；新增 `segmented`（4 段并发下完 10 MB，校验内容一致）、`segmented_fallback`（服务器忽略 Range 时回退单连接）、`segmented_pause`（分段下载中暂停再继续，从各段断点续传）。

## 真机验收步骤（待解锁手机后执行）

产物都在 `/sdcard/Download/DSH-Go/`：宿主 `kore/Kore-Own-download-arm64.apk`，插件 `kore插件/ui-arm64-v8a-own-1.0.36.koreplugin` 与 `kore插件/download-arm64-v8a-own-1.0.10.koreplugin`（摘要见上表）。

1. 若宿主还不是 1.6.2：安装 `Kore-Own-download-arm64.apk` 覆盖 1.6.0（不需卸载，不丢数据）；已装 1.6.2 可跳过。
2. Koreplay → 设置 → 插件管理：导入 UI 1.0.36 与 download 1.0.10，确认启用后重启应用。
3. 播放任意视频 → 播放器菜单点「下载」：应有已加入提示，通知栏出现下载进度。
4. 设置 → 服务与存储 → 下载管理：任务列表显示状态与百分比；点任务可看「详情」（状态、大小、失败原因、地址、文件路径）。
5. 暂停 / 继续各点一次；再杀掉应用进程重开，任务仍在并能从断点续跑。
6. 链接失效时任务显示「等待链接」：回到播放页重播同一视频，UI 1.0.36 会在播放开始时刷新链接，任务自动续上（手动暂停过的任务保持暂停，不被自动恢复）。
7. 完成后在下载管理点「播放」，或到 `Download/Kino` 取文件。
8. 需要排查时看 `Download/Kino/.debug.log`：每次探测/续传的响应码、长度、错误栈都在里面。

验收通过后：把 `LATEST.json` 的 `downloadFeatureCandidate` 标为已验收，并更新插件仓库 catalog 与 Release 附件。

## 1.0.11（真机反馈：下载完成点击播放调到别的应用 + 设置页进度不实时）

- `DownloadActivity`：已完成任务的「播放」改为应用内播放。不再用 `ACTION_VIEW` 调起外部播放器，改为在下载管理页内嵌 `VideoView` + `MediaController` 播放本地文件，顶部「返回」回到任务列表；`onBackPressed` 先退出播放；`onPause` 暂停、`onResume` 恢复；播放时保持屏幕常亮。仅当内置播放器报错（编码/格式不支持）时弹窗说明，并提供「用其他应用打开」和「返回列表」两个选项。
- `DownloadCore.summaryLive()` + `PluginEntry.Summary`：设置页「下载管理」行的摘要改为读取 Compose `MutableState`，主线程每秒刷新一次；设置页停留时进度/状态实时更新，不再停在打开页面那一刻的数值。`summaryShort()` 保留给通知与下载管理页头部。
- JVM 测试台 28/28 通过（新增 Android/Compose 最小测试桩）；DEX SHA-256 `0e2651c006df2f93ed80afe69e64809b2ae5b9025affea8a75859cc620c97d76`（61,256 B）；元数据 `builtWithHostVersion=1006003`，exports 355、imports 24，独立验签通过。
- 产物 `download-arm64-v8a-own-1.0.11.koreplugin`：38,683 B，SHA-256 `314449e819173a6573cec431f6ffa3a2a3d45050141dc5aa0142023a482ecb76`；已放 `/sdcard/Download/DSH-Go/kore插件/` 并删除 1.0.10。
- 真机待验证：导入 download 1.0.11 后，下载管理点已完成任务「播放」应在 Kino 内播放；停留在设置页时下载管理行摘要应每秒更新。

## 1.0.12（真机反馈：不要临时内嵌播放页，改用 Kino 自带播放器）

- 1.0.11 的 `VideoView` 临时播放页只是「不再跳外部应用」的权宜方案；真机反馈要使用 Kino 自带播放器。
- 调研结论：Kino 本地视频走「推送」通道（`LocalVideoKt.localVideoItem` 构造 `sourceKey=push_fallback`、`id=名称$uri`），宿主 `MainActivity.Companion.enqueuePush(String)` 是导出的公共入口；UI 插件在 `repeatOnLifecycle` 中读取 `pendingPush`，配置就绪后调用 `MobileRoot$playPush` 打开播放页。
- `DownloadActivity`：移除内嵌 `VideoView`/`MediaController` 播放页与 `inPlayer` 状态；已完成任务点「播放」时，构造 `标题$file:///绝对路径`（名称清洗掉 `$`、`#`、控制符；若路径含 `$` 或换行则只传裸 `file://` URI），调用 `MainActivity.Companion.enqueuePush(content)` 后 `finish()` 回到主界面，由 Kino 播放页接管；调用失败才退回 `DownloadCore.playLocal`。
- `DownloadCore.pushContent(title, file)` / `safePushName`：纯函数，便于 JVM 回归；`MainActivity` 编译桩加入 `stubs.list`。
- 限制：该通道经过宿主推送源；默认 `push_agent`（type=-1）会走 `createPushDetail` 直接播放 `file://`，若用户配置了非兜底推送站点则可能被该站点处理（与外部推送本地文件行为一致）。
- JVM 测试台 29/29 通过（新增 `push_content`）；DEX SHA-256 `58b9ef6f87a4f95c8943ce1fe04bcb8aa40b8b94afb3d3f454c8703fd1c98ae7`（57,264 B）；元数据 `builtWithHostVersion=1006003`，exports 307、imports 28，独立验签通过。
- 产物 `download-arm64-v8a-own-1.0.12.koreplugin`：36,764 B，SHA-256 `7d21ea8ee307db35b3507ddc103eccedde9c77c85a395d022b79fd343e2d8683`；待部署到 `/sdcard/Download/DSH-Go/kore插件/` 替换 1.0.11。
- 真机待验证：导入 download 1.0.12 后，下载管理里已完成任务点「播放」应离开下载页并进入 Kino 自带播放器播放该本地文件；暂停/返回正常。

## 1.0.13（下载文件名和播放显示）

- 直链和 HLS 保存前去掉标题末尾已有的媒体后缀，保留集号、大小等文本。直链优先用 URL 后缀，无后缀时参考标题；HLS 按输出容器选 TS 或 MP4。不改旧任务的路径或用于链接刷新的原始标题。
- 下载管理点播放时，将可读名称和原文件 URI 分开传递。带空头标记的 `push://` 请求经 `SourceViewModel.getDetail` 选择 `push_fallback`，播放前 `parseMarkedHeaders` 移除标记。与手动文件选择器无关；页面线路可能变为「直连 / 嗅探」。
- `python3 download-plugin/test/run_tests.py`：31/31 场景通过。另在 JVM 中使用 Kino 源码的路由、详情和播放解析方法，3 种源 × 3 个标题均还原正确的名称、选集和文件地址。未验证实际安装版的界面、续播和设置进度。
- `download-arm64-v8a-own-1.0.13.koreplugin`：37,293 B，SHA-256 `6f400df4681a5cb673b9dae0498d956d39bdbcc8ea86e58aaed9ea24b7d31a1f`，宿主版本码 1006003；待真机验收。

## 1.0.14（下载管理界面重做）

- 真机反馈旧下载管理页「太简陋原始」。`DownloadActivity` 保留原生 View 实现，重做为深色卡片列表：标题/状态标签/百分比/进度条/大小与格式、详情与主操作按钮；新增「全部 / 未完成 / 已完成」筛选、活动任务优先排序、空状态插画、保存位置提示和删除二次确认。
- 保留全部原有行为：每秒刷新进度、全部暂停/继续、单项暂停/继续/重试/播放/详情、删除任务与文件、本地推送 Kino 内置播放器、存储权限请求。
- 只改动 download 插件，不需要重装宿主或 UI 1.0.36。JVM 测试台 `31/31 scenarios passed`；DEX SHA-256 `193c2754c777a9479df23599654edf91a19380e8f7588cb3ab105ab6172efc4a`（79,972 B），`exports=513`、`imports=28`，独立验签通过。
- 产物 `download-arm64-v8a-own-1.0.14.koreplugin`：49,838 B，SHA-256 `3f27f5ce1cc9c2af3dddeaff0a5b8b30007772cf6a978731ad76596afab57ba8`，宿主版本码 1006003；已放入 `/sdcard/Download/DSH-Go/kore插件/` 并替换 1.0.13。
- 真机反馈（2026-12-23）：用户导入 1.0.14 后确认「可以 界面看的还行」，并要求收尾、同步到插件仓库。源码镜像、catalog 与 README 已同步；未由助手执行真机自动化测试。
