# 自有改动清单与上游重叠表（build.20）

2026-12-16。机器可读清单：[own-changes.json](<../../out/upstream-build20-20261215/own-changes.json>)。冲突处置见 [decisions.md](<decisions.md>)，合同见 [contracts.md](<contracts.md>)。

比较口径：自有 = `release13-s1-14d`；上游 = 官方 build.20；三路比较忽略 `.line`、替换自有签名，比较单位为「类 → 方法」。`overlap` 指上游 build.13→build.20 是否改了同一个类/方法；`conflict` 指同一方法两侧都改。

## 1. 汇总

| 面 | 自有改动 | 与上游重叠 | 其中冲突 | 处置 |
| --- | ---: | ---: | ---: | --- |
| Core 方法体 | 6 个方法 / 2 个类 | 0 | 0 | 整段替换 |
| UI 方法 | 37 个方法 / 10 个类 | 21 | **12** | 逐条重贴（decisions §4） |
| UI 类 | 30 个自有类 | 0（上游无同名类） | 0 | 整包拷贝；`$$ExternalSynthetic$kp$…` 除外 |
| UI 字段 | 2 个 | 0 | 0 | 插入到上游壳 |
| UI 壳 | `PlayerSession` | 1 | **1** | 取上游壳 + 追加自有 |
| 全屏进度门 | 2 条（两套全屏入口） | 2（签名都变） | 2 | 在新签名方法上重锚 |
| 本体宿主 | 28 个 Java 源（11 模块）、6 个 Smali 类、51 个 overlay、身份/版本/pluginSystem | 版本号、pluginSystem | 2 | 重打（decisions §3） |
| Media3 | 自有声明（1.0.7） | 19 条上游新符号 | 19 | 从 1.0.8 重建 |
| 追剧 | 仅重封装 | — | 0 | 官方 1.0.11 重封装 |
| provider | 无 | 0 | 0 | 复用 |

## 2. Core：零重叠

| 类 | 方法 | 上游 build.20 是否改 |
| --- | --- | --- |
| `bean/LivePlayerManager` | `changeLivePlayerType(VideoView;I)V`、`getLivePlayerType()I`、`switchLivePlayer(VideoView)Z` | 否 |
| `util/PlayerHelper` | `getPlayersInfo()HashMap`、`updateCfg(VideoView;)V`、`updateCfg(VideoView;JSONObject;I)V` | 否 |

build.13→build.20 的 Core 改动（116 个方法 / 51 个新类 / 11 个移除类）与这 6 个方法零交集，因此 Core 的 phase 1 施工就是「上游整体 + 6 个方法整段替换」，不需要三方合并逻辑。

## 3. UI：21 个重叠、12 个冲突

### 3.1 冲突（12 方法 + 1 壳）

| 类 | 方法 | 两侧都改的内容 |
| --- | --- | --- |
| `PlayerSession` | `<init>(Context;)V` | 上游：`externalSubtitleUrl$delegate` 等新状态；自有：`mpvTracksRevision$delegate` |
| `PlayerSession` | `bindSubtitle()V` | 上游：`setExternalSubtitleUrl`、audioOnly/Media3 分支；自有：`bindMpvTracks` + `MpvSubtitleHost.bind` |
| `PlayerSession` | `clearSubtitleOutput()V` | 上游：只清 `externalSubtitleUrl`；自有：`MpvSubtitleHost.clear` |
| `PlayerSession` | `diagnosticReport()String` | 上游：预载摘要；自有：`OpenPlayers.name` + MPV 解码段 |
| `PlayerSession` | `play(PlayRequest)` | 上游：预载/无缝状态重置；自有：`MpvAudioHost.clear`、MPV 播放 try/catch |
| `PlayerSession` | `playerInfo()List` | 上游：本集起播/预载行；自有：引擎名 + MPV 解码行 |
| `PlayerSession` | `releasePlayer()V` | 上游：播放中保存 position；自有：3 个清理调用 |
| `PlayerSession` | `selectTrack(TrackKind;TrackInfoBean)` | 上游：寄存器重排；自有：MPV 字幕/音轨选择分支 |
| `PlayerSession` | `syncVideoSize()V` | 上游：audioOnly 字幕几何 + 宽高比；自有：`CaptionViewport.update` |
| `PlayerSession` | `updateSubtitleVisibility()V` | 上游：改用 `externalSubtitleUrl`；自有：`MpvSubtitleHost.visibility` |
| `PlayerSettingsSheetKt` | `PlayerSettingsPanel_fPzlwME$lambda$5$1` | 上游：仅「底部→迷你」文案；自有：播放内核行重排 |
| `PlayerSheetsKt` | `SubtitleSheetContent` | 上游：外挂字幕轨列表（+269 行）；自有：`MpvSubtitleRow.render` |
| `PlayerSession` | 类壳 | 上游：新增 10+ 字段；自有：1 个字段 + 3 个方法 |

### 3.2 重叠但非冲突（上游改了类、自有改的是别的方法）

上游改了类壳或其它方法、自有目标方法本身未被上游改动的，共 9 个方法（`PlayerSession` 8 个 carry + `PlaybackSettingScreenKt.playbackSubtitle`），直接整段替换即可。完整机器清单在 `own-changes.json → ui.methods[].carry`。

### 3.3 无重叠（上游未改）

`LivePlayerKt.<clinit>`、`MobileSubtitleView.onMeasure`、`ModernPlayerSettingsKt` 2 个 lambda、`PlayerSettingsSheetKt$lambda$5$8`、`PlayerSheet.$values/<clinit>`、`PlayerSheetsKt` 2 个 lambda。

### 3.4 两套全屏入口（签名变更 → 必须重锚）

| build.13 自有改动落在 | build.20 对应方法 |
| --- | --- |
| `PlayerHostKt.FullscreenChrome-4y9YqzQ` | `PlayerHostKt.FullscreenChrome-U_3PxOE`（多一个 `Function2`） |
| `PlayerChromeCinemaKt.CinemaFullscreenChrome-JLIJb5c` | `PlayerChromeCinemaKt.CinemaFullscreenChrome-0g9nyZo`（多一个 `Function2`） |
| `ProSlider-L0HNiyM` | `ProSlider-tKpqrxE`（`Lambda` 回调多一个 `List` 参数） |
| `Scrubber-TxD2sAc` | `Scrubber-xI7PXdU` |

同一次上游改动还把设置文案「底部进度条展示」改成「迷你进度条展示」，说明第三档语义已变。进度门的判定值必须在 p1-ui 开工时按 `PlaybackPrefs` 实际档位重核，不能照抄 `add-int/lit8 v0, v0, -0x2`。

## 4. 本体：两处结构性重叠

| 项 | 上游 build.20 | 自有 | 重叠性质 |
| --- | --- | --- | --- |
| `versionCode` | 1006000（versionName 1.6.0） | 10010 | 上游换了编号体系（10010 → 1006000），自有的「官方码 + 自有后缀」公式失效，需重定 |
| `pluginSystem.apis` | 7 个（无 mpv） | 8 个（含 mpv） | 自有扩展，需重加 |
| `pluginSystem.openPlugins` / `categoryApis` | 无 | 1 / 4 类 | 自有扩展，需重加 |
| `pluginSystem.keyId` | `419953a9…` | `372507f5…` | 各自签名派生，不冲突 |

宿主源码与 Smali 类（`host/src` 28 个 Java 源文件 = 11 个模块、`host/smali` 1 个类 + `host/smali-screen` 5 个类）、51 个 overlay、Manifest 锚点、7 个 provider 元数据重封属于「自有替换上游对应区域」，上游 build.20 的宿主 DEX 成员变化是 +2/−0 与 12 处变更（`package-compare.json`），需在 `migrate_host20` 里逐类重验。

## 5. Media3 与追剧

- Media3：自有 1.0.7 的声明集比官方 1.0.6 多 9,526 行，其中包含与 media3 无关的合成类（`androidx/activity`、`androidx/compose/animation/core` 等），不能作为「自有改动」继承。自有 1.0.7 的真实自有改动需以「官方 1.0.6 → 自有 1.0.7」的 DEX 三方比较补齐（当前树里没有官方 1.0.6 之外的中间件），列为 p1-media3-providers 的第一件事。
- 追剧：自有 1.0.7 = 官方 1.0.7 重封装（身份、签名、`requires=ui`），无代码改动；build.20 追剧 1.0.11 同样重封装即可。

## 6. 复核方式

```python
import json
d = json.load(open('out/upstream-build20-20261215/own-changes.json'))
d['core']['methods']            # 6 条，upstreamChanged 全 False
d['ui']['methods']              # 10 个类，含 carry / conflicts / shellConflict
d['ui']['ownClasses']           # 30 个自有类
d['host']['javaModules']        # 28 个 Java 源
```

## 7. 边界

- 重叠判定来自 [diff2-core.json](<../../out/upstream-build20-20261215/diff2-core.json>) 与 [diff2-ui-origbase.json](<../../out/upstream-build20-20261215/diff2-ui-origbase.json>)；`$$ExternalSynthetic$kp$` 类按 R8 产物处理，不做逐条语义判定。
- 本体宿主没有做 build.13→build.20 的逐类三方 DEX 比较（只有包成员与声明层面），这一条留给 p1-host-core。
- 所有结论都是静态的，没有运行或设备测试。
