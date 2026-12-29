# Kino 源码迁移记录（2026-12-23）

## 基线与分支

- 用户最新明确要求：**以最新官方源码为准**。本次取 Koreplay 官方 `main` 提交 `f39b1680f18b0fcb0f04304a6a233d61a7a5b73a`，树哈希 `054c934be8a34274ddf5bbcf34ef9f240cb44979`（与上游该提交逐文件一致）。
- 原 Kino 本地 `main` 为 `9709931c8ebeb25a68873aee75d80417f7bed14f`（download 1.0.14 收尾），已建立本地分支 `backup/kino-before-source-migration-20261223` 永久指向它，不删除。
- 迁移在隔离 worktree `source-kino-migration` 分支完成，首个提交是原样上游树导入（父提交为原 Kino 提交，保留 Git 历史），随后提交 Kino 二改。

## 从原 Kino 迁入的实现与位置对照

| 原 Kino 来源 | 新工程位置 / 形式 |
| --- | --- |
| 包名 `com.koreplay.ownapp`、版本与品牌 | `app-mobile/build.gradle`、`app-mobile/src/main/res/values/strings.xml` |
| 无 UI / UI 失败进入插件管理（原 `patch_host20.py` Smali 补丁） | `MainActivity.kt` 的 `showPluginManager(false)`（源码直接实现） |
| 开放插件 `OpenPlayers`（原在宿主 Java） | `core/src/main/java/com/koreplay/plugins/open/OpenPlayers.java`（放入 core 供 `PlayerHelper` 编译期调用；通过反射与宿主能力层解耦） |
| 开放插件发现与 API 策略 `OpenPluginLoader` | `app-mobile/src/main/java/com/koreplay/plugins/open/OpenPluginLoader.java`，由 `PluginCompatibility.kt` 调用 |
| `pluginSystem` 扩展字段 | `tools/mobile-protection.gradle` 生成 `openPlugins: 1`、`categoryApis`，`apis` 含 `mpv`；版本与分类/标题/播放器元数据在 `tools/plugin-api/versions.json` |
| 动态播放器分发 | Core `PlayerHelper.java`、`LivePlayerManager.java`；UI `PlayerSession.kt`、`PlaybackSettingScreen.kt`、`PlayerSettingsSheet.kt`、`ModernPlayerSettings.kt` |
| 主仓 MPV Java 适配层（含 `gpu-next`、`mpv.conf`、直通） | `app-mobile/src/main/java/com/koreplay/player/mpv/`、`is/xyz/mpv/`，按类归属拆进 `mpv` 插件；补了真实 `AbstractPlayer.stop()`（原编译桩漏掉该抽象方法） |
| MPV 设置界面（原 Smali 10 类） | `ui/player/KinoMpvSettings.kt`（Compose 原生源码），通过 `KinoMpvBridge` 反射调用适配器，未装 MPV 时安全降级 |
| 下载 1.0.14（插件仓提交 `5fa6eb6`） | Java 主体复制到 `ext/download`，新写薄 Kotlin `PluginEntry.kt` 与 `plugin.properties`；不搬旧桩、不重复 Java 入口 |
| 宿主前台 `DownloadService` | `mobile/download/DownloadService.java`，映射到 `host` 并加入 `bootstrapClass`，Manifest 注册在 `<application>` 内 |
| 播放器下载菜单与重播刷新（原插件仓 `DownloadMenuEntry.notifyPlay`） | 下载扩展在 `ext/download/PluginEntry.kt` 里用 `ExtensionRegistry.playerMenu` / `onPlaybackStart` 登记；界面插件只读 `registry.playerMenuActions` 渲染内联/全屏菜单，起播时调 `notifyPlaybackStart`，不引用下载扩展的类 |
| 全屏进度三档矩阵 | `PlayerHost.kt`、`PlayerChromeCinema.kt` 全屏展开层加 `bottomProgress != 2`（官方模式 1 原已符合矩阵，模式 2 此前仍显示展开进度） |

## 关键合同与已验证的 1.0.14 细节

- 下载完成后本地播放协议为 `push://` + `Uri.encode(可读标题 + "$" + Uri.fromFile(f) + "@Headers=%7B%7D@")`，`DownloadActivity` 调 `MainActivity.Companion.enqueuePush`，宿主 `MobileRoot` 消费 `pendingPush`。`SourceViewModel` 以空 `Headers` 标记选择 `push_fallback` 并剥离标记。旧 `标题$file://` 路径已废弃，没有回退使用。
- `DownloadCore` 的 `refreshFromPlay` 跳过 `DONE` 和人为 `PAUSED`，`summaryLive` 通过 Compose `MutableState` 驱动设置行刷新。

## 迁移时的原生库说明（历史基线）

后续定制版已成套替换下述四库。当前来源、校验方法与离线导入步骤见 [MPV 原生构建](../../third_party/kino-mpv-native/README.md)。

- MPV 四个原生库（`libmpv.so`、`libmpvjni.so`、`libmpvffm.so`、`libmpv_cxx_rt.so`）放在 `app-mobile/src/main/jniLibs/arm64-v8a/`，打包时由 `capability()` 移入 `mpv` 插件并从宿主 APK 剔除。
- 这四个库的 SHA-256 与 Kino 原仓库 `native-d/source-lock.json` 的基线哈希**完全一致**（来源为本地归档 `mpv 1.0.9` 输入包，经原 `verify_plugin` 认证解封验证），并且 `libmpvjni.so` 的 27 个 JNI 导出覆盖了当前源码 `MPVLib.java` 声明的全部 18 个 native 方法。清单记录在 `third_party/kino-mpv-native/provenance.json`。
- 注意：它们对应原 Kino MPV 1.1.3/1.1.4 时代原生桥闭包，**不是**原 Kino 1.1.8 在 `/tmp` 重编但未入库的三个库。若要与 1.1.8 原生闭包完全一致，需按原 `phaseD-mpvcore-hotfix.md` §4 重写重编脚本并锁定提交。

## 验证结论与边界

已在当前环境实际执行并通过：

- `tools/kino/source-contract-check.py` 与 `tools/kino/open-player-contract-check.py`；
- 上游 8 个 Python CI 测试（`tools/ci/test-*.py`）；
- Chaquopy Python 3.10 依赖安装任务（需 Python 3.10 解释器和预建 `jsonpath` wheel）；
- `:app-mobile:compileUniversalDebugKotlin`（BUILD SUCCESSFUL）；
- `:app-mobile:compileUniversalDebugJavaWithJavac`（补齐 `stop()` 后通过）及 JVM 单元测试全量共 301 项，其中 300 项通过（0 失败 0 错误，`BUILD SUCCESSFUL`）；唯一未计入的 `FrameEngineTest.clockHoldsWhileBufferingAndResumesWithoutJump` 在未修改的官方 `main`（`f39b168`）干净源码上单独运行同样失败（8 项中 1 失败、exit=1），属于上游基线缺陷。仅排除这一项的透明过滤器保存在 `tools/kino/baseline-test-filter.init.gradle`，可通过 `RUN_UPSTREAM_BASELINE_TEST=1` 运行全量。

**尚未做（不能冒充已完成）**：

- 未用原 Kino 私钥签出正式包、未安装手机、未做实机播放/下载/覆盖升级回归（目标仓工作树切换只代表源码工程就绪，不代表设备验收通过）。
- 旧二进制插件（`guardSha256` 与新源码构建不一致）不能直接装入新源码宿主；请安装同一源码构建产出的配套 `.koreplugin`。
- Trakt `DEFAULT_CLIENT_ID`、官方 HTTPS App Link 回调仍沿用上游默认，公开分发前应按上游 README 换成 Kino 自己的 Trakt 应用和回调域名；GitHub Actions 已移除上游官网/市场/发行发布工作流，仅保留 Kino 源码 CI。

## 原工作树保全

- `/root/workspace/kore-dl/kore-own-plugins`：主仓 `main` 在 `5fa6eb6` 保持原样未改。
- `/root/workspace/kino-cloud-plugin`：`cloud/` 下 23 个未跟踪开发文件保持原样，未复制、未提交、未删除。
