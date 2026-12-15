# S1-8：UI 搜索偏好（来源屏蔽 / 视图模式）源码接管

2026-12-13。**状态：已完成（本节范围）。** T1 行为回放（16 用例 / 288 断言，6 组真实字节码负控全部检出）、T2 源码接管（6 个偏好方法由 Java 编译回填，`SearchUiState` 类本体保持冻结）、T3 差分（链内 pre-search-view UI DEX `3bae78cd…` → 最终 UI，变化限定 `SearchViewModel` 一个 owner）、T4 全量构建与绑定（11 项门禁全通过，APK `cd108241…`）

本批把 UI 侧搜索偏好的读写换成可编辑源码。六个方法都走同一条形制：`Hawk` 落盘一次，再进 `_state` 的 compare-and-set 重试循环发布。差异只在落盘键、发布的字段位与 `copy$default` 掩码：

| 方法 | 落盘键 | 发布字段 | 掩码 |
| --- | --- | --- | --- |
| `blockedSources()` | 只读 `mobile_search_blocked_sources` | —— | —— |
| `toggleSourceBlocked(String)` | `mobile_search_blocked_sources` | `blockedSources` | `0x5ffff` |
| `setAllSourcesBlocked(boolean)` | `mobile_search_blocked_sources` | `blockedSources`（由 `keys` 转 set） | `0x5ffff` |
| `setOnlyDefaultSource(boolean)` | `mobile_search_only_default` | `onlyDefaultSource` | `0x3ffff` |
| `setTrendingViewMode(int)` | `mobile_trending_view_mode` | `trendingViewMode` | `0x7fdff` |
| `toggleResultViewMode()` | `mobile_search_view_mode` | `resultViewMode`（0/1 互换） | `0x7feff` |

`SearchUiState` 类本体、其余 16 个状态字段的写入者、Compose 渲染、真实 Hawk 存储与调度/历史/聚合方法都不在本批。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java#L254>) | 15 个迁移方法：5 个调度方法（S1-5）+ 3 个历史方法（S1-6b）+ 1 个聚合方法（S1-7b）+ 本批 6 个偏好方法 |
| [`SearchUiState.java`](<../../ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchUiState.java>) | 编译 stub（不进 DEX）：`copy$default` 的 19 个形参与掩码位 |
| [`ui_search_prefs_check.py`](<../../host/tests/ui_search_prefs_check.py>) | 行为回放 runner：裁切 `SearchViewModel`、`Companion`、`SearchTask`、`SearchUiState`、`TrendingState` 共 5 个 owner → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实 DEX 字节码；自带独立 Python 语义模型与 `mutate()` 负控 |
| [`ui_search_prefs_jvm/`](<../../host/tests/ui_search_prefs_jvm/>) | `PrefsHarness` + 替身：`Hawk`（可记录 get/put 轨迹、可注入 null、可抛错）、`ApiConfig`/`SourceBean`、`SourceVisibilityKt`、`MutableStateFlow`（可注入一次 CAS 失败）、Kotlin 集合 helper、`android.os.Build` 等 |
| [`SetsKt__SetsKt.java`](<../../ui-src/compile-stubs/kotlin/collections/SetsKt__SetsKt.java>)、[`CollectionsKt___CollectionsKt.java`](<../../ui-src/compile-stubs/kotlin/collections/CollectionsKt___CollectionsKt.java>) | 新增/补齐的编译 stub：`emptySet`、`toSet`、`toMutableSet`；不进 DEX |
| [`api/`](<../../ui-src/compile-stubs/com/github/tvbox/osc/api/>) | `ApiConfig`、`SourceBean` 编译 stub（`setAllSourcesBlocked` 的可见来源枚举链） |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | `SEARCH_VIEW_METHODS` 扩到 15 个；新增 `SourceVisibilityKt`、`SetsKt__SetsKt`、`api/*` 编译 stub（不进 DEX） |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`run_search_prefs_regression` / `verify_search_prefs_regression` |
| [actual-ui-search-prefs.json](actual-ui-search-prefs.json) | 本轮差分报告（reference/candidate 双回放、16 步观察、6 组负控） |

## T1 行为回放

reference 与 candidate 各自用独立 classloader 执行真实字节码，16 个用例各产一个观察步，每步核对 9 个字段（`returned`、`thrown`、`hawkTraffic`、`apiCalls`、`visibilityCalls`、`casAttempts`、`statePublished`、`store`、`changed`），合计 288 条断言，两侧观察序列完全一致：

| 用例 | 覆盖 |
| --- | --- |
| `blocked-empty` | 存储未命中：返回 `emptySet()`，只读一次、不写 |
| `blocked-three` | 存三个键：转 set 返回，顺序无关 |
| `blocked-null-store` | 存储返回 null：回落到 `emptySet()`，不抛 |
| `toggle-block-add` / `toggle-block-remove` | 未屏蔽→屏蔽、已屏蔽→解除，落盘与发布同步 |
| `toggle-block-cas-retry` | 连续两次 CAS 失败后重读重试成功，`casAttempts=3` |
| `toggle-null-key` | 空键：`getClass()` 先抛 NPE，Hawk 未被触碰、状态未发布 |
| `set-all-blocked` | 屏蔽全部可见来源：`visibleSources` 一次、`apiCalls=1`、掩码写 `blockedSources` |
| `set-all-unblocked` | 传 false：仍枚举一次可见来源（`visible:2`），随后把 `keys` 换成空列表并发布空 set |
| `set-all-api-throws` | `ApiConfig` 抛错：catch-all 吞掉，落空列表 |
| `set-all-cas-retry` | 全屏蔽时一次 CAS 失败后重试成功，`casAttempts=2` |
| `set-only-default-true` / `-false` | `mobile_search_only_default` 落盘与对应掩码位 |
| `set-trending-mode` | `mobile_trending_view_mode` 落盘与对应掩码位 |
| `toggle-result-view-0` / `-1` | 0→1、1→0 的互换与落盘 |

Python 侧模型独立实现同一语义，先自检 reference（模型与真实字节码一致），再比对 candidate。

## T2 源码接管

6 个方法由 [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java#L254>) 编译回填：

- `blockedSources()` 用 `Hawk.get(key, new ArrayList())` 取列表，`CollectionsKt___CollectionsKt.toSet` 转集合，null 时回落 `SetsKt__SetsKt.emptySet()`。
- 三个 setter 与 `toggleResultViewMode()` 都是「先 `Hawk.put`、再 `getValue`/`compareAndSet` 重试」，`copy$default` 每处只改一个字段位，其余 18 个形参与其后的尾随实参保持 `null`/`0`/`false` 占位，掩码与发放字节码逐位相同。
- `setAllSourcesBlocked` 的可见来源枚举在 `try` 里完成（`SourceVisibilityKt.visibleSources(ApiConfig.get().getSourceBeanList())` 逐项 `getKey()`），`catch (Throwable)` 退化成 `emptyList()`；`blocked == false` 时同样退化成空列表。
- `toggleSourceBlocked` 的键先 `getClass()` 做空检查，再用 `toMutableSet` 复制、`add`/`remove` 翻转。

`compile_search_view` 用 javac + d8 汇回；合并后 `SearchViewModel` 共 83 个方法（15 个迁移 + 68 个冻结），`stage_search_view` 只拼接 15 个迁移方法体，类壳、字段、注解与其余 68 个方法体保持冻结 smali。

## T3 差分与负控

| 项 | reference | candidate |
| --- | --- | --- |
| 输入 DEX | 链内 `pre-search-view.dex` `3bae78cd…` | 本批重建 `classes.dex` `b84c3943…` |
| 裁剪子集 DEX | `9415cd86…` | `4984c87d…` |
| 变化 owner | — | `SearchViewModel` 一个（5 个 owner 子集内） |
| 编译产物 | — | `compilerDexSha256 0e043e7c…`，source jar `75fbefeb…`，stub jar `81f037e8…` |

6 组负控只改冻结 reference 的 smali（candidate 不动），全部被检出：

| 变异 | 命中用例 |
| --- | --- |
| `blocked-key-renamed` | 6 个（`blockedSources` 全部读取路径） |
| `toggle-always-add` | 2 个（add 分支不再翻转） |
| `toggle-blocked-key-renamed` | 3 个（落盘键改名） |
| `all-blocked-ignores-arg` | 1 个（`set-all-unblocked`） |
| `only-default-key-renamed` | 2 个 |
| `result-view-mask-widened` | 2 个（掩码多写一位） |

## T4 全量构建与门禁

`python3 -B tools/build.py build release13 --work /tmp/rev-kore-release13-s1-8-final3 --out out/source-s1-8-20261213-final`，全部步骤 exit 0：

| 门禁（11 项） | 结果 |
| --- | --- |
| 宿主九套实际回归 | 651 场景 / 3858 断言，`candidateDexPatched=false` |
| core 收藏 | 70 场景 / 104 步，5 组负控 |
| core 历史 | 41 场景 / 792 断言，6 组负控，参考 `6f871f27…` |
| core SourceBean | 62 场景 / 62 步，6 组负控 |
| core 搜索源 | 51 场景 / 222 断言 |
| UI 线路存储 | 23 项检查，5 组负控 |
| UI 可见来源 | 3 场景 / 24 项检查 |
| UI 搜索调度 | 75 场景 / 840 断言，4 组负控 |
| UI 搜索历史 | 10 场景 / 120 断言，4 组负控 |
| UI 搜索聚合 | 13 场景 / 870 断言，6 组负控 |
| **UI 搜索偏好（本批）** | **16 场景 / 288 断言，6 组负控** |
| 工具单测 | 316 项 OK |
| 封包 / 签名 / zipalign / 回读 | 通过 |

产物（`SHA256SUMS` 同为归档内文件）：

| 文件 | 字节 | SHA256 |
| --- | --- | --- |
| `Kore-Own-build13-arm64.apk` | 17139814 | `cd108241ec988254e58dec2c67548cd6e53ecd746e9fdba77fc09ba02cf339d3` |
| `ui-arm64-v8a-own-1.0.27.koreplugin` | 6160257 | `e3656287c8c040c577c34323420f88423aa1f2cff00d1917bece6e8c3887628d` |
| `media3-arm64-v8a-own-1.0.7.koreplugin` | 14343768 | `9caf5bfefc09ab05447dfbab2587997745159047b234323a040ae99707e1784d` |
| `mpv-arm64-v8a-own-1.0.9.koreplugin` | 20754072 | `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401` |

DEX 摘要：primary `4bb70b37…`、secondary `75077e2d…`、core `292fdec9…`、ui `b84c3943…`。完整绑定见 [release13-s1-8-binding.json](release13-s1-8-binding.json)。

## 冻结基线恢复（同批处理）

2026-12-13 的 `out/` 清理删掉了放在 `out/` 里的三份冻结参考 DEX（S1-0 路由、S1-1 历史、S1-3 SourceBean）与 S1-1 规范行。本批按[恢复记录](frozen-baseline-restore.json)与[恢复输入](restored-inputs.json)、[恢复证据](restore-evidence/)重建了同规范行的替代文件，落在 `tools/baselines/`（不再进入会被清理的 `out/`）：

- 替代文件按规范行重建，**不是**原字节逐字节复制（d8 输出顺序与 debug 数据会变），所以历史门禁同时校验「参考文件的规范行/聚合摘要」与「文件本身没被替换」两项；`host/tests/core_history_check.py` 与 `core_collect_check.py` 接受原摘要或重建摘要，两者之外一律拒绝。
- `patch_core13.py` 的 `S1_BASELINE_PATH`、`S1_HISTORY_BASELINE_PATH`、`S1_SOURCE_BEAN_BASELINE_PATH`、`S1_HISTORY_CANONICAL_PATH` 负责解析并以 SHA 钉住；二进制不入 Git，新克隆按该记录恢复同摘要文件。

## 已知边界

- 只执行 6 个偏好方法与 `SearchUiState` 的真实 DEX 字节码；Hawk、`ApiConfig`、`SourceVisibilityKt`、Kotlin 集合 helper、`MutableStateFlow` 都是替身。
- 不跑设备、ART、真实存储、协程调度、网络与 Compose 渲染；类校验关闭，只有迁移方法被执行。
- `SearchUiState` 类本体仍未源码化；重启后从 Hawk 读回初始状态的构造链也不在本批。
