# S1-7b：UI `SearchViewModel.publishResult` 聚合回填源码接管

2026-12-13。**状态：已完成（本节范围）。** T1 行为回放（13 用例 / 870 断言，6 组真实字节码负控全部检出）、T2 源码接管（`publishResult` 由 Java 编译回填，排序比较器保持冻结 DEX）、T3 差分（链内 pre-search-view UI DEX `e96b81e1…` → 最终 UI，变化限定 `SearchViewModel` 一个 owner）、T4 全量构建与绑定（13 步门禁全通过）

本批把 UI 侧搜索结果的聚合回填换成可编辑源码：`publishResult` 先给来源登记顺序号（`resultOrder` + `AtomicInteger.getAndIncrement`），再进 `_state` 的 compare-and-set 重试循环，改写 `results`（每源一条 `SourceSearchEntry`）、`tabs`（非空新来源追加），最后按已登记顺序把非空来源的条目扁平化成 `aggregated`，经 `SearchUiState.copy$default` 掩码 `0x7ff97` 发布。排序仍交给发放 APK 里的 `SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1` 比较器，`SearchUiState` 类本体、调度与历史方法、Compose 渲染、真实 Hawk 存储都不在本批。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java>) | 9 个迁移方法：5 个调度方法（S1-5）+ 3 个历史方法（S1-6b）+ 本批 `publishResult` |
| [`ui_search_aggregate_check.py`](<../../host/tests/ui_search_aggregate_check.py>) | 行为回放 runner：裁切 `SearchViewModel`、其状态 companion 与比较器共 7 个 owner → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实 DEX 字节码；自带独立 Python 语义模型与 `mutate()` 负控 |
| [`ui_search_aggregate_jvm/`](<../../host/tests/ui_search_aggregate_jvm/>) | `AggregateHarness` + 25 个替身：`AggregateFlow`（`MutableStateFlow` 替身，可注入一次 CAS 失败）、`TracingOrderMap`、`SearchItem`、`CollectionsKt___CollectionsKt`/`MapsKt__MapsKt`/`CollectionsKt__MutableCollectionsKt`/`ComparisonsKt__ComparisonsKt`、`OkGo`、`JsLoader`、`Handler`/`Looper`、`Job`/协程 等 |
| [`test_ui_search_aggregate_check.py`](<../../tools/test_ui_search_aggregate_check.py>) | 14 项 runner 单测（用例表、Python 模型自洽、`compare` 报错路径、6 组负控锚点、固定清单） |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | `SEARCH_VIEW_METHODS` 扩到 9 个；新增 `SourceSearchEntry`、比较器、`CollectionsKt___CollectionsKt`、`CollectionsKt__MutableCollectionsKt` 四个编译 stub（不进 DEX） |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`run_search_aggregate_regression` / `verify_search_aggregate_regression` |
| [actual-ui-search-aggregate.json](actual-ui-search-aggregate.json) | 本轮差分报告（reference/candidate 双回放、方法摘要、6 组负控） |

## T1 行为回放

reference 与 candidate 各自用独立 classloader 执行真实字节码，13 个用例产 15 个观察步，每个观察步核对 29 个字段（`returned`、`thrown`、`statePublished`、`casAttempts`、`casTrace`、`orderCounter`、`resultOrder`、`sortLookups`，以及 `SearchUiState` 的 19 个字段），合计 870 条断言，两侧观察序列完全一致：

| 用例 | 覆盖 |
| --- | --- |
| `single-source` | 单源首次回填：登记序号 0、tab 追加、聚合等于条目 |
| `two-source-order` | 两源按登记顺序聚合（与结果表遍历顺序无关） |
| `empty-items-no-tab` | 空条目：不追加 tab、不参与聚合，仍登记序号并发布 |
| `duplicate-key-single-tab` | 同源二次回填：tab 不重复追加，序号前进 |
| `tabs-empty-add` / `tabs-present-no-add` | tab 列表为空 / 已有别的键时的追加分支 |
| `results-retain-old-source` | 旧来源条目保留，新来源追加 |
| `aggregated-skips-empty` | 聚合跳过空来源，只拼非空条目 |
| `three-source-shuffled` | 三源乱序返回仍按登记顺序聚合，并逐次记录 `sortedWith` 比较器查询 |
| `cas-retry-once` | 首次 CAS 失败后重读状态重试成功，`casAttempts=2` |
| `cas-identity-mismatch` | CAS 恒失败：状态不发布、`casTrace` 记录重试 |
| `other-fields-preserved` | 其余 16 个状态字段原样保留 |
| `null-items-throws` | 条目列表为 null：抛出 `NullPointerException`，不发布 |

Python 侧模型独立实现同一语义，先自检 reference（模型与真实字节码一致），再比对 candidate。

## T2 源码接管

`publishResult` 由 [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java#L186>) 编译回填：

- 顺序登记在 `synchronized (resultOrder)` 内完成，`AtomicInteger.getAndIncrement()` 取号，`HashMap.put` 写键。
- 回填在 `MutableStateFlow` 的 `getValue` / `compareAndSet` 重试循环里，`results` 用 `MapsKt__MapsKt.toMutableMap` 复制，`tabs` 用 `CollectionsKt___CollectionsKt.toMutableList` 复制，聚合列表用 `CollectionsKt__MutableCollectionsKt.addAll` 扁平化。
- tab 去重用 `Intrinsics.areEqual(pair.getFirst(), sourceKey)` 线性查找，只对非空条目、非空 tab 列表生效。
- 排序委托发放的比较器类；该类在 `SEARCH_VIEW_STUB_OWNERS` 内，编译 stub 不进 DEX，candidate 的比较器方法摘要与 reference 逐字节相同（`43c54521…`）。
- `copy$default` 只改 `tabs`、`results`、`aggregated` 三个位置，掩码 `0x7ff97` 与其后 16 个字段的 `null`/`0`/`false` 占位与发放字节码一致。

`compile_search_view` 用 javac + d8 汇回；合并后 `SearchViewModel` 共 83 个方法，`stage_search_view` 只拼接 9 个迁移方法体，其余 74 个方法体、类壳、字段与注解保持冻结 smali。

## T3 差分与负控

| 项 | reference | candidate |
| --- | --- | --- |
| 输入 DEX | 链内 `pre-search-view.dex` `e96b81e1…` | 本批重建 `classes.dex` `1a9d1691…` |
| 选中子集 DEX | `531b66e6…` | `6d1dae55…` |
| `publishResult` 方法摘要 | `9c0bbb83…` | `f70714dc…` |
| 比较器方法摘要 | `43c54521…` | `43c54521…`（未变） |
| 变化 owner | — | `SearchViewModel` 一个（7 个 owner 子集内） |

6 组真实字节码变异（`mutate()` 直接改写 smali 再重装，reference/candidate 两侧各取一半）全部被回放检出：

| 负控 | 检出步数 | 命中字段 |
| --- | --- | --- |
| `tab-dedup-removed`（reference） | 2 | `changed`、`state.tabs` |
| `aggregated-sort-neutralized`（candidate） | 5 | `changed`、`state.aggregated` |
| `items-filter-removed`（reference） | 2 | `sortLookups` |
| `order-counter-read-only`（candidate） | 15 | `orderCounter`、`resultOrder` |
| `empty-items-tab-guard-removed`（reference） | 1 | `changed`、`state.tabs` |
| `copy-mask-widened`（candidate，掩码 `0x7ff97`→`0x7ffff`） | 14 | `changed`、`sortLookups`、`state.aggregated`、`state.results`、`state.tabs` |

## T4 全量构建与绑定

- 构建 `build-release13-final-8` 全门禁通过：13 个步骤全 `exit 0`（9 套回归 + `zipalign` + `sign` + `verify-signature` + `verify-alignment` + `keep-latest`）。
- 其间有一次门禁拒收：`out/source-s1-7b-20261213/release13-gate-rejected-1/` 那轮九套回归已全 PASS，但聚合闸门以 `Aggregate bytecode negative controls did not detect every mutation` 拒收——`build_release13.py` 的 `SEARCH_AGGREGATE_NEGATIVES` 仍写 5 组而本批为 6 组；补齐第 6 组 `copy-mask-widened` 后重跑通过。该目录只留拒收报告与日志，未写 build record。
- 回归汇总：9 套 / 651 用例 / 3858 断言 / 165 份 harness 源；两侧读的是实际 candidate DEX 字节（未改动、未重打包），观察绑定到确切 DEX。
- 本批聚合回归：13 用例 / 870 断言 / 6 组负控全检出；`candidateUiSha256` `e3b82efc…`，`referenceUiSha256`（链内 pre-search-view）`ac20788d…`。

| 产物 | 字节 | sha256 |
| --- | --- | --- |
| `Kore-Own-build13-arm64.apk` | 17,139,814 | `75e2f1e138f2452de1abea535bf21f95dd3ba3785a3c4e3a0acd351d1da671d6` |
| `ui-arm64-v8a-own-1.0.27.koreplugin` | 6,160,708 | `0ec58e2a62eb155a3ee9131cd54a28fd2d53ce6c3af04b2d5a32e99974ddab2b` |
| `media3-arm64-v8a-own-1.0.7.koreplugin` | 14,343,772 | `9181ab5128a931288b345c684dac9e23f43e5aa820e92310a36dfb7e90171b60` |
| `mpv-arm64-v8a-own-1.0.9.koreplugin` | 20,754,072 | `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401` |

- APK 签名 `dc00781f…`，v2 + v3 双方案通过；`zipalign` 通过；成品内无私有签名材料。
- 版本：宿主 `build.13 / 1.6.0 (10010)`、ui `1.0.27`、media3 `1.0.7`、mpv `1.0.9`。

| DEX | sha256 | 类数 |
| --- | --- | --- |
| primary | `b7f95c33…` | 10,713 |
| secondary | `c561140f…` | 7,621 |
| core13 | `fd0398a4…` | 512 |
| ui13 | `e3b82efc…` | 8,867 |

`core13` 与上一批（`reports/source-s1-7-20261212`）逐字节比对：同为 821,708 字节，仅 38 字节差异（头 `checksum`/`signature` 24 字节 + 6 处 debug 元数据），`string_ids`/`type_ids`/`proto_ids`/`field_ids`/`method_ids`/`class_defs` 计数与内容全同 → 本批未触碰 core 内容。

## 局限

- 静态 DEX、归档、签名与声明契约闸门；Android/ART 装载、真实 Hawk/SharedPreferences 存储、Compose 渲染、真实网络与插件爬虫都未执行，本批不声明设备验收。
- `MutableStateFlow` 用 `AggregateFlow` 替身（可注入一次 CAS 失败），`resultOrder` 用 `TracingOrderMap` 观察比较器查询；`SearchUiState.copy$default` 的参数语义来自 stub 与掩码比对，不是 Kotlin 编译产物。
- `SearchUiState` 类本体、`scheduleAdvance`/`scheduleTimeout`/`stopScheduler`、`callRefresh`/`getDetailFallbackSearch` 等其余成员仍是冻结 DEX。
- 偏好持久化仍只覆盖 `search_history` 一个键；其余偏好项未接管。
- 大字号/原始尺寸内嵌字幕问题仍挂起，本批无修改、无设备结论。

## 下一步

S1-6 收尾后的 UI 聚合已完成；随后 S2/S3、E3 第二环境复现与 P2-E 各自排期，下一块固定 DEX 源码化按路线图选择。
