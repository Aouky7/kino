# build.20 接入：冲突决议表（phase 1 施工依据）

2026-12-16。输入是 [diff2-core.json](<../../out/upstream-build20-20261215/diff2-core.json>)、[diff2-ui-origbase.json](<../../out/upstream-build20-20261215/diff2-ui-origbase.json>)、[diff2way-media3.json](<../../out/upstream-build20-20261215/diff2way-media3.json>)、[diff2way-zhuiju.json](<../../out/upstream-build20-20261215/diff2way-zhuiju.json>)、[contracts.md](<contracts.md>)、[toolchain-map.md](<../../out/upstream-build20-20261215/toolchain-map.md>)。三路比较忽略 `.line` 并做自有签名替换；「自有」= `release13-s1-14d` 的 UI/本体构件，「上游」= 官方 build.20。

**总原则：** 上游为底，自有改动逐条重贴；贴不上的不静默丢弃，改为在该批次里判为「上游已覆盖」或「待用户确认」。phase 1 只重贴自有改动，**不启用任何 S1 源码化路径**（`core-src/`、`ui-src/`、`source-config`、`tools/baselines/`、16 次回放、`line-store`/`visibility`/`search-view`/`search-ui-state` 五个 seam）。

## 1. 结论速览

| 组件 | 自有改动 | 与上游冲突 | 决议 |
| --- | ---: | ---: | --- |
| Core（本体内 DEX 路由） | 6 个方法 | **0** | 6 个方法整段替换进 build.20 Core；无三方合并 |
| 本体（宿主 DEX + 身份） | 11 个 Java 模块、6 个 Smali 类、51 个 overlay、版本与 pluginSystem | 版本号、pluginSystem 两处结构性 | 全部重打；versionCode 按 §3.1 重定 |
| UI | 30 个 Own 类、37 个方法、2 个字段、2 条进度门、1 个 legacy layout | **13**（12 方法 + 1 壳） | 逐条见 §4 |
| Media3 | 自有 1.0.7 声明 | 19 条上游新符号自有缺失 | 从官方 1.0.8 重建，不继承 1.0.7 |
| 追剧 | 无代码级改动（只重封装） | 无 | 官方 1.0.11 重封装 |
| provider（node/quickjs/ijk/java/python/nodeprojects） | 无 | 无 | 原样复用 |

## 2. Core：6 个自有方法，零冲突

build.13→build.20 的 Core 改动 116 个方法、51 个新类、11 个移除类，与自有 6 个方法**零交集**（`conflictCount: 0`）。因此 Core 直接「上游 build.20 + 6 个自有方法整段替换」：

| 类 | 方法 | 决议 |
| --- | --- | --- |
| `LivePlayerManager` | `changeLivePlayerType(VideoView;I)V`、`getLivePlayerType()I`、`switchLivePlayer(VideoView)Z` | 整段替换为自有实现 |
| `PlayerHelper` | `getPlayersInfo()HashMap`、`updateCfg(VideoView;)V`、`updateCfg(VideoView;JSONObject;I)V` | 整段替换为自有实现 |

注意：`SourceViewModel` 的 8 个方法在 build.13→build.20 上游有改动（详情/播放/搜索/排序路径）。phase 1 不碰它们；phase 2 重放 S1-14 的 `hasPlayableDetail` 时必须落在 build.20 的新 `SourceViewModel` 上。

## 3. 本体

### 3.1 版本号与约束（必须先定）

- build.20 本体 `versionCode = 1006000`、`versionName = 1.6.0`、`releaseVersion = 1.0.17`。build.13 是 10010（自有释放 10010）。
- 决议：`build_host20` 沿用「官方码 + 自有后缀」的方式，把官方 `1006000`（`0xF59B0`）改成 **`1006001`（`0xF59B1`）**，并把 Bootstrap 的版本校验、数字 hostStamp 与 ReleaseIntegrity 的版本校验一起改；九套宿主回归断言改到新值。原稿写的 `0xF5A81` 是换算错误（等于 1006209），已在接手时更正。
- `pluginSystem.keyId` 保持自有签名派生值（`372507f5…`），不跟随官方。

### 3.2 pluginSystem 自有扩展（build.20 缺失，必须重打）

| 字段 | build.20 | 自有 | 决议 |
| --- | --- | --- | --- |
| `pluginSystem.apis` | 7（ui/java/python/node/quickjs/media3/ijk） | 8（多 `mpv`） | 重加 `mpv=1` |
| `pluginSystem.openPlugins` | 无 | 1 | 重加 |
| `pluginSystem.categoryApis` | 无 | `{ui,runtime,player,extension}` | 重加 |
| `extensionApi` / `hostApi` | 1 / 1 | 1 / 1 | 不变 |

### 3.3 宿主 DEX 与 overlay

- build.13 官方主 DEX 的 method refs 已到 65,535、零余量；build.20 主 DEX 方法数 180,711 行、比 build.13 多 3,084 行，**必须重新探测分区与余量**（`migrate_host20` 先 probe 再定 overlay 归属）。
- 51 个 overlay（48 个 migrate + 3 个 RESTORED）逐个重验；`official` 模式「已有类留原 DEX、新类进 classes2.dex」的分区表按 build.20 重算。
- 7 个 provider 元数据重封、Manifest 身份锚点、资源计数（build.20 资源 2,184 项 vs build.13 2,183）全部重取，不沿用 build.13 常量。

## 4. UI：13 条冲突的逐条决议

### 4.1 PlayerSession（10 个方法 + 1 个壳）

上游在 build.20 给 `PlayerSession` 加了无缝衔播/预缓存状态（`externalSubtitleUrl$delegate`、`lastPreloadHitSummary`、`preloadStatusProvider`、`preloadRecoveryAttempted`、`preloadPreparedOnce`、`queuedSeamlessToken`、`adoptedSeamlessToken`、`audioModeOverridden`、`episodeWatchedMs`、`lastWatchTickElapsedMs` 等），自有在这些方法里插了 MPV 音频/字幕/解码信息。决议统一为**取上游方法体，再把自有片段贴回**，锚点如下：

| 方法 | 上游改动 | 自有改动 | 决议与锚点 |
| --- | --- | --- | --- |
| `<init>(Context;)V` | 新增 `externalSubtitleUrl$delegate` 等初始化 | 在 `playState$delegate` 初始化之后插入 3 行 `mutableIntStateOf`→`mpvTracksRevision$delegate` | 取上游体；在 `iput-object … playState$delegate` 之后插入自有 3 行。上游若已重排该区域，按 `playState$delegate` 锚点重定位 |
| `bindSubtitle()V` | 新增 `setExternalSubtitleUrl("")`、audioOnly/Media3 分支 | 方法开头插 `bindMpvTracks()` + `MpvSubtitleHost.bind(...)` 提前返回 | 取上游体；把自有 10 行贴回方法最开头 |
| `clearSubtitleOutput()V` | 改为只 `setExternalSubtitleUrl("")` | 开头插 `MpvSubtitleHost.clear(p0)` | 取上游体 + 开头 1 行 |
| `diagnosticReport()String` | 追加「预载 xxx」摘要 | `OpenPlayers.name(I)` 替换 IJK/EXO 分支 + 追加「【MPV 视频解码】」段 | 取上游体；替换引擎名分支；在摘要收尾前插入 MPV 段 |
| `playerInfo()List` | 追加「本集起播/预载」两行 | `OpenPlayers.name(I)` 替换引擎名 + 追加「MPV 视频解码」行 | 同上，两处都贴 |
| `play(PlayRequest)` | 重置预载状态、`lastPreloadHitSummary`、`episodeWatchedMs` 等 | `MpvAudioHost.clear`、`OpenPlayers.isAvailable/name`、MPV 播放 try/catch 三段 | 取上游体，按 `getEngine()`/`PlayerHelper.updateCfg`/`setSkipOutro` 三个锚点贴回；try/catch 标签整体重编号 |
| `releasePlayer()V` | 播放中先保存 `position` | `MpvAudioHost.clear`、`MpvSubtitleHost.clear`、`clearMpvTracks` 三行 | 取上游体；自有 6 行放最前 |
| `selectTrack(TrackKind;TrackInfoBean)` | 寄存器重排、`updateWatchTime$default` 前后变动 | `MpvSubtitleHost.select` 提前返回 + mpv 分支 `MpvPlayer.selectTrack` | 取上游体；提前返回贴方法开头，mpv 分支贴在 `pause()` 之后 |
| `syncVideoSize()V` | 新增 audioOnly 字幕几何 + 宽高比 | `CaptionViewport.update(p0)` 一行 | 取上游体 + 开头 1 行 |
| `updateSubtitleVisibility()V` | 改用 `getExternalSubtitleUrl$app_mobile()` | `MpvSubtitleHost.visibility` 提前返回 | 取上游体 + 开头 1 行 |
| 类壳 | 新增大量字段 | `mpvTracksRevision$delegate` 字段 + 3 个方法（`bindMpvTracks`/`clearMpvTracks`/`mpvDecoderInfo`） | 取上游壳；追加字段与 3 个方法；`PlayerSession$MpvTracksChanged` 属自有类整包拷贝 |

`mediaHistoryApi` 字段在 build.20 已从 `PlayerSession` 移除（`grep` 计数 0）；自有 `access$getMediaHistoryApi$p` 与 `PlayerSession$progress$1` 引用它。决议：**该字段随上游删除**，`access$getMediaHistoryApi$p` 一并删除；若 `PlayerSession$progress$1` 仍在 build.20 存在且引用它，则该合成类按上游版本取，不保留自有引用。

### 4.2 其余 3 条

| 类 → 方法 | 上游改动 | 自有改动 | 决议 |
| --- | --- | --- | --- |
| `PlayerSettingsSheetKt` → `PlayerSettingsPanel_fPzlwME$lambda$5$1` | **只**把 `"底部进度条展示"` 改成 `"迷你进度条展示"` | 重排播放内核行、加「播放内核」「影院/经典」两行、`OpenPlayers.name` 替换 IJK/EXO | 取**自有体**，再把 `OLD_PROGRESS_LABEL` 替换成 `NEW_PROGRESS_LABEL`（与 `patch_ui13.merge_settings` 同法） |
| `PlayerSheetsKt` → `SubtitleSheetContent` | 1,239→1,508 行：新增外挂字幕轨列表（`ExternalSubtitle` 迭代）、参数寄存器改 `p3` | `MpvSubtitleRow.render(p0, composer)` 插在 `:cond_5a` 之后 | 取上游体；把 `MpvSubtitleRow.render` 插到上游同一个「LazyColumn 起点」之后（锚点：上游 `getExternalTextTracks$app_mobile()` 之前） |
| `PlayerSession` 壳 | 见 4.1 | 见 4.1 | 见 4.1 |

### 4.3 无冲突但必须重贴的 18 处 carry

`LivePlayerKt.<clinit>`、`MobileSubtitleView.onMeasure`、`ModernPlayerSettingsKt` 2 个 lambda、`PlayerSession` 8 个方法（`applySubtitleColor`/`applySubtitleOffset`/`layoutExternalSubtitle`/`setSubtitleDelay`/`setSubtitleOn`/`setSubtitleTextSize`/`toggleSubtitleStroke`/`tracks`）、`PlayerSettingsSheetKt$lambda$5$8`、`PlayerSheet.$values/<clinit>`、`PlayerSheetsKt` 2 个 lambda、`PlaybackSettingScreenKt.playbackSubtitle`。这些上游未改，直接整段替换。

`PlayerSheet` 上游未改枚举常量（19 个），自有加 `MpvAudioSync`（20 个）：取自有 `$values`/`<clinit>`，并把常量按自有位置（`Episodes` 与 `None` 之间）插入枚举。

### 4.4 两条全屏进度门（签名已变，必须重锚）

build.20 把两条全屏入口都加了 `Function2` 参数：

| build.13 | build.20 |
| --- | --- |
| `PlayerHostKt.FullscreenChrome-4y9YqzQ(...)` | `PlayerHostKt.FullscreenChrome-U_3PxOE(Function2, ...)` |
| `PlayerChromeCinemaKt.CinemaFullscreenChrome-JLIJb5c(...)` | `PlayerChromeCinemaKt.CinemaFullscreenChrome-0g9nyZo(Function2, ...)` |
| `ProSlider-L0HNiyM(JJIFFJJIIFunction1Function1Modifier...)` | `ProSlider-tKpqrxE(JJIFFJJList IIFunction1Function1Modifier...)` |
| `Scrubber-TxD2sAc(JJIFFFunction1Function1...)` | `Scrubber-xI7PXdU(JJIFFFunction1Function1...)` |

自有两条门的作用：`getBottomProgress()I` 等于自有第三档时跳过默认进度条子树（`0x4f574e50` 分组 + `add-int/lit8 v0, v0, -0x2` 判定）。决议：在**新签名方法**里按「`ProSlider-tKpqrxE` / `Scrubber-xI7PXdU` 所在子树」重新定位并包一层 `startReplaceGroup/endReplaceGroup`；`PlayerSettingsSheetKt` 的档位文案已变成「迷你进度条展示」，说明上游把第三档语义改为迷你进度条，**门的判定值要按新文案与 `PlaybackPrefs` 实际档位重核**（p1-ui 第一件事）。

### 4.5 自有类与字段

- 30 个自有类整包拷贝；但其中 40 个 `$$ExternalSynthetic$kp$…` 合成类被自有方法引用（闭包结果），这些类在 build.20 UI 里同名而**内容随上游重排**。决议：`$$ExternalSynthetic$kp$` 一律取**上游 build.20 的同名类**，不拷贝自有版本；自有方法重贴后若引用了 build.20 不存在的合成类，则在重编译 UI DEX 后由构建器重建，而不是手工搬运。
- `ADDED_FIELDS` 两个字段（`mpvTracksRevision$delegate`、`MpvAudioSync`）按 §4.1/§4.3 插入。
- `WindowLayoutKt` 的 legacy layout 与 `patch_ui13.add_legacy_layout` 目标方法在 build.20 UI 1.0.19 里需重新确认存在性。

## 5. Media3

- 决议：Media3 一律**从官方 1.0.8 重建**，不重贴旧代码改动。2026-12-16 核实：自有 1.0.7 的 DEX 与官方 1.0.6 字节相同（`657c678f…`），只是身份重封；声明数 33,847，与官方 1.0.6 相同（旧记录里的 40,266 条不成立）。
- 真正的自有差异只在自有 1.0.6：相对官方 1.0.6 删除 10 个类（`ImdbTrailerMediaCache` 及 5 个内部类、4 个 `$$ExternalSynthetic`），`ExoMediaSourceHelper` 改 3 个方法并删除 `formatHint`。这些差异在 1.0.7 被有意放弃：UI 1.0.12 需要 `ImdbTrailerMediaCache` 声明（`out/upstream-build13-20261207/media3/preparation.json` 的 `old.missingNewUiDeclarations`），所以 1.0.7 改回官方 1.0.6 全量 DEX。
- build.20 Media3 1.0.8 自身改了 31 个方法/11 个类（`BdmvTsExtractor$Profile7Policy`、`DiscDolbyVision`、`NextEpisodeMediaCache` 等），全部采用，无需三方合并。
- build.20 UI 的 54 条 Media3 import 在 1.0.8 中全部存在（`media3-prepare-report.json` 的 `uiImportCheck.missingActual` 为空），含相对旧 UI 新增的 19 条；候选 DEX 已通过声明不变和非 DEX 字节保留检查。

## 6. 追剧与 provider

- 追剧：官方 1.0.11 用 [package_split.py](<../../mpv-channel/open-plugins/package_split.py>) 重封装（`pluginId=zhuiju`、`requires=ui`、自有签名、`category=extension`），不做代码改动。
- provider：node 1.0.2 与自有 DEX 相同（`build20-node` 与 `own-node` 声明一致），直接复用官方新包或自有包皆可；java/python/quickjs/ijk/nodeprojects 沿用自有。MPV 1.0.9 保持。

## 7. 待用户确认 / 未决

1. **自有本体 versionCode**：接手后暂定 `1006001`（`0xF59B1`），发布前可改。
2. **自有 UI/插件版本号**：接手后暂定 UI `1.0.28`、Media3 `1.0.9`、追剧 `1.0.12`；MPV 保持 `1.0.9`。
3. **build.20 新增功能是否纳入**：智能跳过片头片尾、新推荐页、WebVTT 多字幕、无缝衔播、插件市场、WebDAV 备份。这些会与自有的「零内嵌插件、启动不播种、独立分发」约定相交，需逐项确认取舍；未确认前按「上游默认关闭」处理（跳过片头片尾默认关闭）。
4. **MPV 字幕遮挡（原始大小非全屏）**：仍处暂停；build.20 改了 `MobileSubtitleView` 的 `onMeasure` 与 audioOnly 字幕几何，可能改变该问题的表现，恢复时要用新基线复测。

## 8. 边界

- 全部结论来自静态比较（三路 smali 规范化 + 声明合同 + DEX 行解析），没有运行、装载或设备测试。
- 三路比较忽略 `.line`；`$$ExternalSynthetic$kp$` 一类 R8 合成物按「以上游为准、由构建器重建」处理，不做逐条语义判定。
- 本表只覆盖 phase 1；phase 2 的 S1 重放另立决议。
