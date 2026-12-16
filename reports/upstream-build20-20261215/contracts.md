# build.20 声明合同比较（host / UI / Media3 / 追剧 / provider）

2026-12-16。数据来自 [contracts.json](<../../out/upstream-build20-20261215/contracts/contracts.json>)（1,889,952 字节，脚本 [compare_contracts.py](<../../out/upstream-build20-20261215/contracts/compare_contracts.py>)）与运行日志 `/tmp/contracts-run.log`。**这些是声明符号集与 DEX 声明的静态事实，不是运行时证据**；没有做插件装载、签名验签之后的运行或设备测试。

## 1. 结论

1. **build.20 本体内部版本号是 `1006000`（versionName 1.6.0，发布号 1.0.17），不是 10010/10011。** 自有的 Bootstrap/ReleaseIntegrity 版本约束、`builtWithHostVersion` 与九套宿主回归里的版本断言都必须按 1006000 重算，不能沿用 build.13 的 10009→10010 公式。
2. **build.20 UI 对本体与 Media3 的依赖全部闭合**：UI 1.0.19 的 4,416 条本体 import 在 build.20 本体声明里缺 0 条；54 条 Media3 import 在 Media3 1.0.8 声明里缺 0 条，且 19 条新增 Media3 依赖全部命中 1.0.8 的 DEX。
3. **Media3 1.0.8 是 phase 1 的硬约束**：UI 直接依赖 `ExoMediaPlayer$SeamlessTransitionListener`、`NextEpisodeMediaCache`（含 `$Usage`、`$PrecacheCallback`）、`ExoMediaPlayer.queueNextMediaSource/clearQueuedNextMediaSource/getBufferedPositionMs` 等 19 个新符号。自有 Media3 1.0.7 声明里这 19 条全部缺失，因此自有 Media3 必须从官方 1.0.8 重建，不能把 1.0.7 的声明照搬。
4. **自有声明重放量**：UI 1,146 条、本体 125 条（外加 build.13 有而 build.20 改掉的 473 条）、Media3 9,526 条（计数异常，见 §5）、provider 0 条。重放指在 build.20 基线上重新打出自有声明，不是上游差异。
5. **本体 pluginSystem 的自有扩展必须重打**：build.20 本体声明 7 个 pluginApi（无 `mpv`）、无 `openPlugins`、无 `categoryApis`；自有 Hotfix2 是 8 个 pluginApi（含 `mpv`）、`openPlugins=1`、`categoryApis={ui,runtime,player,extension}`。`keyId` 两侧不同（各自签名密钥），由自有签名决定，不是缺口。

## 2. 组件对照

| 组件 | 版本 | versionCode / builtWith | 声明 exports | 声明 imports 分布 | 实际 DEX 行 |
| --- | --- | --- | ---: | --- | ---: |
| 本体 build.13 官方 | 1.0.10 | 10010 | 171,705 | 7 个 pluginApi | 177,627 |
| 本体 Hotfix2 自有 | 1.0.9 | 10009 | 171,370 | 8（含 mpv）、`openPlugins`、`categoryApis` | 177,395 |
| **本体 build.20 官方** | **1.0.17** | **1006000** | **173,494** | 7（无 mpv） | **180,711** |
| UI build.13 官方 | 1.0.12 | 10010 | 45,328 | host 4,339 / media3 35 / ijk 11 / node 5 / quickjs 2 | 81,031 |
| UI 自有输入 | 1.0.26 | 10009 | 42,800 | host 4,240 / media3 27 / ijk 11 / mpv 22 / node 5 / quickjs 2 | 76,416 |
| **UI build.20 官方** | **1.0.19** | **1006000** | **47,998** | host 4,416 / media3 54 / ijk 11 / node 5 / quickjs 2 | **85,060** |
| Media3 build.13 官方 | 1.0.6 | 10010 | 30,740 | host 1,861 | — |
| Media3 自有 | 1.0.7 | 10010 | 40,266 | host 2,043 | 33,847 |
| **Media3 build.20 官方** | **1.0.8** | **1006000** | **30,954** | host 1,868 | **34,099** |
| 追剧 自有 | 1.0.7 | 10009 | 4,437 | host 888 / ui 130 | 6,922 |
| **追剧 build.20 官方** | **1.0.11** | 1006000 | **6,708** | host 1,108 / ui 163 | **10,192** |
| node 自有 / build.20 | 1.0.2 相同 | — | 1,164 | host 354 / ui 28 | 1,248 |

说明：自有 UI 输入是 1.0.26；`package_build13.py` 在封包时再签成 1.0.27，两者不是冲突。追剧自有 1.0.7 由 [package_split.py](<../../mpv-channel/open-plugins/package_split.py>) 把官方 1.0.7 重封装（身份、签名、`requires=ui`），没有代码级自有改动，因此 build.20 追剧可以直接用官方 1.0.11 重封装。

## 3. 跨组件合同

### 3.1 UI → 本体

- build.20 UI 的 4,416 条本体 import：在 build.20 本体声明里缺 **0** 条；在 build.20 本体 DEX 里缺 **0** 条（[gaps.newUiHostImportsVsBuild20HostExports](<../../out/upstream-build20-20261215/contracts/contracts.json>)）。
- 自有 UI 输入对本体有 8 条 import 在 build.20 本体声明里找不到，全部是自有新增：`Lcom/koreplay/plugins/open/OpenPlayers;`、`RoomDataManger.getAllVodCollect()Ljava/util/List;`、`RoomDataManger.isVodCollect(...)Z`、`PluginManagerScreenKt.PluginManagerScreen(...)` 等。这些正是 phase 1 要把自有本体改动（`OpenPlayers`、`RoomDataManger` 声明、插件管理页）重打到 build.20 本体上的清单。

### 3.2 UI → Media3

build.13→build.20 的 UI 侧 Media3 import 从 35 增到 54，新增 19 条全部在 Media3 1.0.8 声明与 DEX 中：

| 新符号 | 类型 |
| --- | --- |
| `ExoMediaPlayer$SeamlessTransitionListener` | 类（无缝衔播监听） |
| `NextEpisodeMediaCache`、`$Usage`、`$PrecacheCallback` | 类（下一集预缓存） |
| `NextEpisodeMediaCache$Usage.bytes:J`、`.items:I` | 字段 |
| `ExoMediaPlayer.clearQueuedNextMediaSource()V` | 方法 |
| `ExoMediaPlayer.getBufferedPositionMs()J` | 方法 |
| `ExoMediaPlayer.queueNextMediaSource(String,String,Map,String,String)Z` | 方法 |
| 其余 8 条（`DiscDolbyVision`、`BdmvTsExtractor$Profile7Policy`、`MobileDecodeTrackSelector` 等） | 类/方法 |

自有 Media3 1.0.7 对这 19 条全部为 false（声明与 DEX 都没有）。

### 3.3 Media3 → 本体

1.0.6（1,861 条）→ 1.0.8（1,868 条）的 import 差异尚未逐条列；声明侧 build.20 本体比 build.13 多 2,139 条 export、少 350 条，Media3 1.0.8 需要的符号没有落在缺失侧（见 §4 的 host 对比）。

### 3.4 provider ↔ UI / 本体

| provider | UI import | 在 provider 声明缺失 | 在 DEX |
| --- | ---: | ---: | --- |
| node（build.20 1.0.2） | 5 | 0 | 命中 |
| quickjs（自有 1.0.2） | 2 | 0 | 2/2 命中 |
| ijk（自有 1.0.3） | 11 | 0 | 11/11 命中 |
| mpv（自有 1.0.9） | 22 | 0 | 22/22 命中 |

自有 MPV 对本体 71 条 import：声明缺失 0，但其中 22 条不在 build.20 本体 DEX 的类表里（`missingFromBuild20HostDex: 22`）。这 22 条要么是自有本体改动新增的类/成员（phase 1 重打后即可解析），要么是 build.20 真正删掉的符号，需在 p1-media3-providers 逐条核对。

追剧 1.0.7（自有）对本体有 1 条 import 缺失（`CollectionsKt___CollectionsKt.minus(Iterable,Iterable)List`），对 UI 有 4 条缺失（`TmdbApi.getMovieImages$default` 等）；官方 1.0.11 是重新编译的版本，重封装后以官方声明为准，这 5 条不构成阻塞。

## 4. 自带声明重放清单（phase 1 输入）

| 对象 | 数量 | 含义 |
| --- | ---: | --- |
| UI 声明 | 1,146 | 自有 UI 相对 build.13 UI 新增的 export 行（`replay.ui`），必须在 build.20 UI 1.0.19 上重新打出 |
| 本体声明 | 125 | 自有本体相对 build.13 新增的 export 行 |
| 本体声明（build.13 独有） | 473 | 自有构件里有、build.20 已移除或改写的声明行；需确认是自有新增还是上游改名 |
| Media3 声明 | 9,526 | 计数异常，见 §5 |
| provider | 0 | node/quickjs/ijk/java/python/nodeprojects/mpv 声明与 build.20 侧契约无缺口 |

`replay.ui` 里大量条目是 `$$ExternalSynthetic$kp$…` 合成 lambda 类与 Kotlin 协程内部类（例如 `LibraryViewModel$loadFavorites$1$invokeSuspend$$inlined$sortedByDescending$1`）。这些是 R8 产物，不是自有源码；phase 1 以「重新构建 UI DEX 后与官方 1.0.19 逐类规范化对照」为准，不逐条手工重放。

## 5. Media3 9,526 条重放计数异常

`ownMedia3_1_0_7Exports = 40,266`，`build13Media3_1_0_6Exports = 30,740`，差 9,526。逐条看，差异里包含 `androidx/activity/$$ExternalSynthetic$kp$…`、`androidx/compose/animation/core/$$ExternalSynthetic$kp$…`、`androidx/lifecycle/$$ExternalSynthetic$kp$…` 等**不属于 media3 的类**。也就是说这份自有 1.0.7 的声明集比官方 1.0.6 多出了一批 UI/宿主侧合成类，不能解释成「自有 Media3 改动」。

对 phase 1 的处理：Media3 一律从**官方 1.0.8** 重建（自有声明按 Media3 实际需要的 19 条新增与既有自有声明重打），不继承这份 1.0.7 的 40,266 条声明。本条留到 p1-media3-providers 用官方 1.0.8 的 DEX 与自有的 `prepare_media3_13.py` 复核后再定稿。

## 6. 复现

```bash
cd <worktree>
python3 out/upstream-build20-20261215/contracts/compare_contracts.py \
  --inputs tools/build-inputs.json \
  --out out/upstream-build20-20261215/contracts/contracts.json
```

读结果：

```python
import json
d = json.load(open('out/upstream-build20-20261215/contracts/contracts.json'))
d['metadata']['hosts']['build20']['versionCode']        # 1006000
d['metadata']['plugins']['build20-ui']['pluginVersion'] # 1.0.19
d['gaps']['newUiMedia3ImportDeltaBuild13ToBuild20']['rightOnlyCount']  # 19
d['replay']['ui']['count']                              # 1146
d['actualDex']['newUiDeclaredExports']                  # declared vs dex
```

## 7. 边界

- 声明行格式：`kind|identity|flags|super/interfaces`，kind 为 `C`/`M`/`F`；identity 为 DEX owner/member。方法掩码 `0x41f`，字段掩码 `0x1f`。
- 只解析 `classes.dex`/`classes2.dex` 的 class_data，不含代码与校验；没有运行或装载插件。
- build.20 UI 1.0.19 的明文 ZIP 成员数、build.20 本体的 DEX 分区与 65,535 上限余量由 p1-toolchain 负责重测。
