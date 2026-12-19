# build.20 阶段 B：B7h UI `SearchViewModel` 搜索主链源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7h**——把搜索主链的八个方法（分发、恢复、输入、榜单刷新、两个 XML 取数、快速搜索、单源执行）从源码接管。这批**不新增也不退役任何类**：八个方法都复用已发布的续体类与比较器类，是本阶段第一次在「零类变化」的前提下接管挂起状态机。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 8 | `beginSearch(String,String)`、`resumeSearch()`、`onInput(String)`、`loadTrending(Z)`、`fetchSuggestions(String,Continuation)`、`fetchSourceItems(String,String,String,Continuation)`、`quickSearch(String,String,Continuation)`、`runSource(SearchTask,Continuation)` |

| 新增类 | 退役类 | 复用（不重编译）的已发布类 |
| --- | --- | --- |
| 0 | 0 | `$loadTrending$1`、`$onInput$3`、`$fetchSuggestions$1`/`$3`、`$fetchSourceItems$1`/`$xml$1`、`$quickSearch$1`/`$xml$1`、`$runSource$1`、`$beginSearch$$inlined$sortedByDescending$1` |

编译桩新增 21 个：`MutableLiveData`、`AbsXml`、`Movie`、`Movie$Video`、`VodStyle`、`SourceViewModel`、`Unit`、`ResultKt`、`IntrinsicsKt__IntrinsicsKt`、`CollectionsKt__IterablesKt`、`RangesKt___RangesKt`、`CoroutineScopeKt`、`okio` 抛错合成类（其正文仍在产物里），以及 10 个**镜像已发布续体类**的桩（只提供构造器与 `label`/`result`/`L$k` 槽位，正文不进产物）。`VodItem` 的 12 参构造放在 `ui-src/compile-stubs/b7h/` 的副本里，因为 build.13 的 `SearchUiState` 编译只用到该类型、且那一侧的桩清单保持冻结；两份副本从不一起编译。

## 2. 源码语义

- `beginSearch`：先拆运行时并清空五组队列，把 `searchPaused` 复位；可见源经 `runCatching{}.getOrElse{empty}` 取回后按 `isSearchable()` 过滤。分组键非空按 key 精确匹配；否则若 `onlyDefaultSource` 为真只留首页源，再否则按阻断集合过滤并以「首页源优先」比较器排序。空结果只把 `searching` 置假；否则重建结果映射（`SourceSearchEntry(key,name,loading=true,items=[])`）并 CAS 写回，随后 `nextToken()`、按序生成任务、登记 `pendingKeys` 与 `waitingTasks`、建运行时并 `startBatch`。
- `resumeSearch`：未暂停直接返回；清暂停位后取 `pendingKeys` 快照，空则只把 `searching` 置假。否则换新 token、清三组已启动/已释放集合，按当前 keyword 与结果表里的源名重建 `waitingTasks`，把 `searching` 置真后建运行时并 `startBatch`。
- `onInput`：先写回 `input`，再判空白。空白时取消建议 Job 并把 `suggestions` 置空、`suggestionsLoading`/`showSuggestions` 置假；非空白时取消旧 Job 并在 view-model 作用域启动建议块。
- `loadTrending`：取消上一次刷新，读当前分类，`hasData` 取「存在非空的榜单组」——这个值与 `$loadTrending$1` 里的 `loading = !hasData` 配对；随后在作用域里启动刷新块。
- `fetchSuggestions`：先置 `suggestionsLoading`/`showSuggestions`，用一个作用域块并发取爱奇艺与腾讯建议并合并进 `LinkedHashSet`；恢复后取前 15 条写回并把 loading 置假。
- `fetchSourceItems`：有搜索调度器时用它、否则用 IO 调度器；请求详情回退结果，把 `movie.videoList` 过滤掉空/空白 id、按 id 去重后映射成 `VodItem`（`sourceKey` 用本次源键，`yearText` 默认空串、样式默认空）。取消异常原样抛出，其余异常返回空表。
- `quickSearch`：关键字或分组键空白直接返回空表；请求详情回退结果后走与上一支相同的过滤/去重/映射，`sourceKey` 用分组键（即语种/源键）。
- `runSource`：token 不符或源键不在待办里直接返回；否则挂起取本源码条目，取回后再次校验 token、`markFinished` 成功才摘除运行 Job 与已启动任务、发布结果、推进下一任务并收尾。

四个挂起体都按发布体的状态机写：`completion is $X$1 && (label and MIN_VALUE) != 0` 时把最高位减掉并复用该续体，否则新建；`label != 1` 时调已发布的 `okio` 抛错类给出同一句提示；恢复值经 `ResultKt.throwOnFailure` 后落到与首发相同的汇合点。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7g 已验收产物 `f44f8a77…` |
| 候选 DEX | 加 `B7h` 的 `07c8a4b8…` |
| 绑定检查 | 两侧 owner 集合完全相同（28 个类），公共 owner 里只有 `SearchViewModel` 变化；无新增/退役类 |
| 关键点 | 挂起状态机由发布体的续体类驱动：`label` 最高位、`L$0..L$4` 槽位、恢复值与「恢复后重走校验」的次序都逐项对比；`loadTrending` 的 `hasData` 通过已发布块对象的 `$hasData` 字段观察；`beginSearch` 的结果映射与任务表通过真实 `SearchUiState`/`SearchTask` 的对象值观察 |
| 替身 | 协程构建器、作用域构建器、超时助手、调度器查找、执行器转换记录调用并返回脚本值（不执行块）；`ApiConfig`、可见源接缝、`AbsXml`/`Movie`/`Movie$Video`/`SourceBean`、`SourceViewModel` 为桌面 JVM 口岸；`Hawk`/`OkGo`/`JsLoader`/`HistoryHelper`/`Handler` 沿用既有替身 |
| 用例 | 31 例：榜单 2、输入 3、建议 3（收集/挂起/恢复）、单源取数 5（IO 调度器/搜索调度器/空响应/异常/取消）、快速搜索 4、单源执行 6（token 不符/未登记/完整/取回后 token 变动/挂起/恢复）、恢复队列 3、分发 5（分组键/仅默认源/排序/全阻断/可见源为空） |
| 观察项 | 19 个状态字段、被构造的块对象字段、续体 `label` 与槽位、建议/榜单 Job 身份与取消、待办与已启动集合、运行 Job、等待队列（源键/源名/关键字/token）、当前 token、暂停位、调度器与执行器是否被创建、事件与网络调用、返回值、异常 |
| 负控 | 5 个 smali 变异：分发结果掩码 `0x7ffdf→0x7f7df`、输入建议掩码 `0x63fff→0x77fff`、`searching` 掩码 `0x7fffb→0x7f7fb`、把可搜索判定换成 `getKey()`、把空 id 判定从 `isBlank` 换成 `trim` |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7h/ui20-build.json`：`status=PASS`、15 批累积、`missingDeclarations=[]`；`retiredDeclarations` 仍为 39 行；保留计数 42,387 个非目标上游方法逐字节不变、目标方法 119 个、退役类方法 18 个；`classCounts.candidate=9,278`；回读一致、上游声明全保留。
- **可复现**：独立装配路径（B7g 产物反汇编 → B7h staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `07c8a4b8…`（`out/.../phaseB-ui/B7h/repro-summary.json`）。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7h/main-chain-report.json`：`status=PASS`，31 用例 0 差异，5 个负控全部检出（分别命中 2/1/1/2/2 个用例）。
- 官方 DEX：`classes.dex 07c8a4b8…`（9,753,196 字节）。
- 单测：`test_patch_ui20` 18 项、`test_patch_ui13` 22 项、`test_build_ui` 5 项、`test_build_release20` 8 项、`test_build_release13` 38 项、`test_package_build20` 11 项，全部通过。

## 5. 已知限制

- 协程构建器与调度器是替身：块对象只被构造与观察，从不执行；`withTimeoutOrNull`/`coroutineScope` 返回脚本值，真实挂起点不会被调度。
- 发布体里 `beginSearch` 的可见源查询包在 Kotlin `runCatching` 里，其失败支路要用 `Result.constructor-impl`/`Result.isFailure-impl`/`ResultKt.createFailure` 这组值类内建方法；这些方法名含 `-`，桌面 JVM 无法用 Java 源提供同名桩，因此回放改用「可见源为空」用例覆盖空结果支路，捕获支路只做编译与源码审查（源码里等价为 `catch (Throwable)`）。
- view model 仍用 `Unsafe` 分配跳过构造；调度器在分发用例里用记录型替身，避免延时任务串到另一侧的事件日志。
- 不涉及设备、ART、真实线程调度、网络或 Compose 渲染。

## 6. B7 完成与后续

B7a–B7h 至此全部接管：`SearchViewModel` 的 119 个目标方法已进入源码化集合，剩余未接管的是 **B8**（请求封装与内部类）与 **B9**（UI `ApiConfigViewModel` 剩余 49 方法）。
