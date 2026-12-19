# build.20 阶段 B：B7b UI `SearchViewModel` 视图状态写回源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7b**——紧接着 [B7a](<phaseB-b7a.md>) 的第二个 UI 批次，把 `SearchViewModel` 里 7 个 Kotlin `update { }` 写回方法从源码接管。这类方法在 R8 之后是「`_state.getValue` → `SearchUiState.copy$default(…, mask, null)` → `compareAndSet` 失败重试」的循环，掩码位决定哪几个字段被替换，是 B7 里最容易写错的一组。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 7 | `hideSuggestions()`、`clearInput()`、`onSuggestionSelected(String)`、`selectTab(I)`、`selectTrendingGroup(String)`、`selectTrendingCat(I)`、`cycleTrendingViewMode()` |

类集合无增减；候选只有这 7 个方法正文变化，owner 其余 79 个方法与其余 9,277 个类逐字节不变。

## 2. 掩码与源码形状

每个方法的 `copy$default` 掩码直接从参考体读取，源码按同一掩码写回（掩码为「该位为 1 表示沿用旧值」，被清掉的位由实参提供）：

| 方法 | 掩码 | 被替换的字段 |
| --- | --- | --- |
| `hideSuggestions` | `0x6ffff` | `showSuggestions` |
| `clearInput` | `0x6bf80` | `input`、`keyword`、`searching`、`tabs`、`selectedTab`、`results`、`aggregated`、`suggestions`、`showSuggestions` |
| `onSuggestionSelected` | `0x6bffe` | `input`、`suggestions`、`showSuggestions` |
| `selectTab` | `0x7ffef` | `selectedTab` |
| `selectTrendingGroup` | `0x7f7ff` | `trendingGroupKey` |
| `selectTrendingCat` | `0x7f3ff` | `trendingCat`、`trendingGroupKey`（写空串） |

其余语义：`clearInput` 先对 `suggestJob` 调 `Job$DefaultImpls.cancel$default(job, null, 1, null)` 再写状态；`selectTab` 先做 `tab < 0 || tab >= tabs.size()` 的越界短路；`selectTrendingGroup` 先 `key.getClass()` 再 `Intrinsics.areEqual` 判等短路；`selectTrendingCat` 判等短路后写状态再调 `loadTrending(false)`；`onSuggestionSelected` 写状态后调 `search(keyword, null)`；`cycleTrendingViewMode` 走 `(mode + 1) % 4` → `setTrendingViewMode`。

## 3. 与参考体的差异

7 个方法**不是逐字节相同**（B7a 是），差异只有三类，都不改变语义：

1. javac 去掉了 `.line` 调试指令、寄存器分配不同（D8 重排）；
2. Kotlin 的默认参数桥 `loadTrending$default(this, true, 1, null)` 在源码里写成 `loadTrending(false)`；
3. `search$default(this, keyword, null, 2, null)` 写成 `search(keyword, null)`。

掩码常量、调用顺序、短路条件与上游一致；已由回放门禁逐字段验证。

## 4. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7a 已验收产物 `5adb3729…` |
| 候选 DEX | 同一管线加 `B7b` 构建的 `a2cd267d…` |
| 绑定检查 | 两侧裁到 16 个 owner（`SearchViewModel`、其 11 个可达内部类、`SearchUiState`、`TrendingState`、`TrendingGroup`、`SourceSearchEntry`）反汇编：只有 `SearchViewModel` 变化 |
| 替身 | `FakeStateFlow`（可注入 N 次 CAS 失败）、`JobDouble`、内存版 `Hawk`、记录型 `HistoryHelper`、`BuildersKt`/`ViewModelKt` 协程替身、`CollectionsKt*`/`MapsKt*`/`StringsKt*` 门面替身（stdlib 里这些门面是包私有，JVM 跨包不可访问，替身保持非 final 以免破坏 stdlib 子类链） |
| 用例 | 20 例：三个 `hide`（已显示/已隐藏/重试 2 次）、三个 `clear`（有 `suggestJob`/无 `suggestJob`/重试 2 次）、`onSuggestionSelected`、`selectTab` 五例（1、0、越界负、越界大、重试 2 次）、`selectTrendingGroup` 三例（切换/同值/重试）、`selectTrendingCat` 三例（切换/同值/重试）、`cycleTrendingViewMode` 两例（从 0、从 3） |
| 观察项 | 每次 CAS 尝试次数、结束后 19 个状态字段全量、调度/副作用事件序列、抛出的异常类与消息 |
| 负控 | 7 个 smali 变异：三个掩码位翻转（hide/clear/tab）、group 掩码、cat 掩码、cat 的空串组键、`cycle` 的模数 4→5，全部检出（分别命中 3/3/2/2/2/2/1 个用例） |

## 5. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7b/ui20-build.json`（同目录含 `classes.dex`）：`status=PASS`、9 批累积、`allUpstreamDeclarationsPreserved=true`、`missingDeclarations=[]`、`fullSmaliReadbackMatches=true`；预算 types 11,168 / protos 10,859 / fields 33,870 / methods 47,053 / classes 9,278。
- 保留计数：迁移之外的上游方法 42,433 个逐字节保持（B7a 为 42,440，差 7 即本批目标），`upstreamTargetMethods=91`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7b/search-state-write-report.json`：`status=PASS`，20 用例 0 差异（含 CAS 尝试次数与异常），7 负控全检出；参考子集 `ea308a2b…`、候选子集 `0a969620…`。
- 官方 DEX：`classes.dex a2cd267d…`（9,754,116 字节，比 B7a 小 200 字节，来源是 `.line` 与桥接调用形态差异）。
- 单测：`test_patch_ui20` 16 项；`test_patch_ui13`、`test_build_release20`、`test_package_build20` 一并复跑通过。
- 门禁命令：`python3 host/tests/ui_b7b_check.py --reference-dex <B7a DEX> --candidate-dex <B7b DEX> --work <新目录> --report <新文件> --negatives`。

## 6. 已知限制

- 只有这 7 个方法执行真实字节码；view model 用 `Unsafe` 分配并跳过构造，容器字段由替身预置，因此不覆盖构造期副作用。
- `onSuggestionSelected` 与 `selectTrendingCat` 的后续调用（`search`、`loadTrending`）会真正进入上游方法体，但止步于 stdlib 里未替身的包私有门面（两侧记录到同一个异常）。可验证的部分已足够：`search` 的入参被下游记录为 `history:kitten`，证明关键字传参正确；`loadTrending` 的协程启动被记为 `launch:SearchViewModel$loadTrending$1:3`。
- 不涉及设备、ART、真实调度器、网络、插件或 Compose 渲染。

## 7. 对 B7 的推进

B7 还剩两组：**B7c** 调度（`scheduleAdvance`/`scheduleTimeout`，正文 `new-instance` 的是 R8 合成 Runnable `$$ExternalSynthetic$kp$…`，需要「退役合成类 + 改发具名内部类 + 别名表」，`UI_ADDED`/`UI_RETIRED`/`split_retired` 已就位）与 **B7d** 请求/协程续体（`request`、`runSource`、`fetch*`、`quickSearch`、`beginSearch`、`resumeSearch` 等）。