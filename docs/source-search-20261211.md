# S1-4：搜索闭环盘点与源码化边界

更新：2026-12-11。状态：**搜索入口/调用/模型/存储/依赖盘点完成；Core 搜索源码实现尚未开始**。工作树另有 `SourceVisibilityKt.visibleSources` 的 UI 局部源码接入，runner、构建门禁与单测已完成，真实 DEX 差分与负控通过；该切片已完成：release13-final-2 完整重建通过，最终 UI DEX `12ea4443…` 与 `sourceVisibility` 绑定写入 build record，门禁 3 组用例/24 断言与负控在该记录上 PASS。本页把源配置批次之后的搜索闭环边界固定下来，避免把 `SourceBean.searchable` 或源配置 CRUD 检查误写成搜索链路已完成。

## 1. 当前实际入口

### Core 搜索 seam

最新 release13 core 候选的实际 `SourceViewModel` 位于：

[`SourceViewModel.smali`](<../out/source-s1-config-20261210/release13-final-3/release13/core-regression-evidence/reference-all-smali/com/github/tvbox/osc/viewmodel/SourceViewModel.smali>)。

已确认的入口和结果路径：

- `getSearch(String sourceKey, String searchWd, String requestTag, MutableLiveData result, String searchToken)`：按 source key 取得 `SourceBean`；源不存在时通过 `postEmptySearchResult` 返回空结果。
- `type == 3`：取得 `Spider`，调用 `Spider.searchContent(searchWd, false)`；返回非空时进入 JSON 解析，空值或异常进入空结果。
- `type == 0/1`：使用 `SourceBean.api` 发 HTTP GET，均带 `wd`；type 1 额外带 `ac=detail`；回调 `$17` 按 type 0 XML / type 1 JSON 解析。
- `type == 4`：在线程池中运行 `$18`，使用 `SourceBean.api` 发 HTTP GET，带 `wd`、`ac=detail`、`quick=false`；从 `ext` 经 `getFixUrlDirect` 处理后可选添加 `extend`，由 `$18$1` 走 JSON 解析。
- 其他 type：直接走空结果。
- `getDetailFallbackSearch(...)`：以 `detail_fallback_search` tag 复用 `getSearch(...)`，属于详情 fallback 的搜索调用，不应在普通搜索回归中静默漏掉。
- 结果解析通过 `json(...)` / `xml(...)`，并根据目标 LiveData 区分普通搜索、quick search、详情 fallback；普通搜索会发布 `RefreshEvent(6, AbsXml)`，quick search 会走 `postSearchResult` 并发布 `RefreshEvent(7, AbsXml)`。

对应实际字节码范围：

- `getDetailFallbackSearch`：`SourceViewModel.smali:3460-3478`
- `getSearch` 分支：`SourceViewModel.smali:5327-5594`
- 空结果发布：`SourceViewModel.smali:7374-7440`
- JSON 结果分流：`SourceViewModel.smali:6500-6689`
- XML 结果分流：`SourceViewModel.smali:8199-8580`
- HTTP 回调：`SourceViewModel$17.smali`（type 0/1）、`SourceViewModel$18.smali` 与 `SourceViewModel$18$1.smali`（type 4）；`$17` 自身是 OkGo `AbsCallback`，本批未发现 `$17$1` owner。

### UI 调度层

当前 UI DEX 的 `com/github/tvbox/osc/mobile/data/SearchViewModel` 位于 [`ui13/classes.dex`](<../out/source-s1-config-20261210/release13-final-3/release13/dex/ui13/classes.dex>)；本地盘点由该 DEX 提取的 smali 完成，完整反编译树不进入 Git。已确认：

- `search(String, String)` / `beginSearch(String, String)`：启动按源搜索。
- `SearchTask`、`pendingKeys`、`startedKeys`、`releasedKeys`、`runningJobs`、`resultOrder`：管理并发源任务、顺序和释放状态。
- `runSource(SearchTask)` → `fetchSourceItems(sourceKey, wd, token)`：为每个源创建 `SourceViewModel` 并观察其 `detailFallbackSearchResult`。
- `quickSearch(...)`：同样创建 `SourceViewModel`，实际观察 `detailFallbackSearchResult`；它不是读取 Core `quickSearchResult`。
- `SEARCH_BATCH_SIZE = 6`、`SEARCH_ADVANCE_MILLIS = 3000`、`SEARCH_SITE_TIMEOUT_MILLIS = 15000`、请求 tag `detail_fallback_search` 等都是当前 UI 调度语义的一部分。
- `searchable` 过滤通过 `SourceBean.isSearchable()`；源列表来自 `ApiConfig.getSourceBeanList()`。
- 另外还有输入建议、热榜、屏蔽源、仅默认源、暂停/恢复和历史，它们属于 UI 扩展面，不默认并入第一搜索源码批次。

### 当前可编辑源码状态

- `SourceViewModel`、UI `SearchViewModel`、Core 搜索 callback 与 `SearchUiState` 尚无可编辑 owner；搜索请求、解析和 UI 调度仍由固定 DEX 提供。
- 工作树现有 [`SourceVisibilityKt.java`](<../ui-src/java/com/github/tvbox/osc/mobile/data/SourceVisibilityKt.java>) 与 compile stub 是 `visibleSources(...)` 的 UI 生产源码输入；`patch_ui13.py` 从 Java 编译后只替换目标方法体，`build_release13.py` 已接入契约校验与专项回归。runner [`ui_source_visibility_check.py`](<../host/tests/ui_source_visibility_check.py>) 已能对 actual reference/candidate UI DEX 做差分并检出 `hide-branch-inverted` 负控；单测见 [`test_ui_source_visibility_check.py`](<../tools/test_ui_source_visibility_check.py>) 与 `test_build_release13.SourceVisibilityGateTests`。仍缺 fresh release13 重建与最终 UI DEX 哈希绑定，因此不计作已接管模块，也不表示搜索闭环源码已完成。证据见 [`S1-4a 记录`](<../reports/source-s1-4a-20261211/README.md>)。
- 已接管的 [`SourceBean.java`](<../core-src/java/com/github/tvbox/osc/bean/SourceBean.java>) 只覆盖字段、访问器、超时和 `searchable` / `push` 判定。
- 已接管的 [`ApiLineCodec.java`](<../source-config/java/com/koreplay/sourceconfig/ApiLineCodec.java>) 只覆盖 `api_line_list` 的纯列表转换。
- 因此当前生产搜索请求、解析与聚合仍由固定 core/UI DEX 提供；`visibleSources(...)` 的局部源码变更尚未验证实际进入最终 UI DEX。

## 1.1 UI 入口、调用关系与数据模型

本节以 release13-final-3 的 UI DEX（`reports/ui13.json` 中 `dexSha256=dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`）为冻结依据；对该 DEX 的临时 baksmali 展开只用于盘点，展开目录不作为仓库输入。

调用链：

1. `SearchScreenKt`、`ModernSearchKt`、`ModernSearchTrendingKt`、`ModernSearchResultsKt` 与 `MobileRootKt` 向 `SearchViewModel` 调用 `onInput(...)`、`search(...)`、`loadTrending(...)`；键盘提交、历史/建议选择和多个搜索入口最终复用 `search(...)`。
2. `SearchViewModel.search(...)` 更新 token 与 `SearchUiState`，进入 `beginSearch(...)`；从 `ApiConfig.get().getSourceBeanList()` 取源，先经过 `SourceVisibilityKt.visibleSources(...)`，再按 `SourceBean.isSearchable()`、仅默认源和屏蔽源设置筛选，生成每源一个 `SearchTask`。
3. `SearchTask` 包含 `sourceKey`、`sourceName`、`word`、`token`。任务经过 pending/started/released 集合、waitingTasks、runningJobs 和 resultOrder 管理；每源任务观察 Core `SourceViewModel.detailFallbackSearchResult`，由 `publishResult(...)` 回填 `SourceSearchEntry`、来源结果映射和聚合 `VodItem` 列表。
4. `SearchViewModel.quickSearch(...)` 也建立 `SourceViewModel` 并观察 `detailFallbackSearchResult`；Core 的 `getDetailFallbackSearch(...)` 使用 tag `detail_fallback_search` 转发到 `getSearch(...)`。另有 `DetailViewModel.quickSearchSource(...)` 直接调用同一 fallback 入口，因此它是独立调用方，不能只测搜索页。
5. `getSearch(...)` 接收调用者传入的 LiveData 并原样作为结果目标。当前 release13 UI DEX 中，`SearchViewModel.fetchSourceItems(...)`、`SearchViewModel.quickSearch(...)` 与 `DetailViewModel.quickSearchSource(...)` 实际观察的是 `detailFallbackSearchResult`；在这份 UI DEX 中未发现对 Core `searchResult` / `quickSearchResult` 字段的读取。Core 保留的三个结果出口仍属 ABI/行为面，当前批以实际 caller 作为回归入口，不假设 UI 消费所有通道。
6. Core 将 JSON/XML 解析为 `AbsXml`（含 `sourceKey`、`searchToken`、`Movie` 结果），由 LiveData 与 `RefreshEvent` 分流；UI 再将条目归一到 `VodItem`，按 `SourceSearchEntry(key,name,loading,items)` 持有每源结果。

## 1.2 存储和偏好边界

- 源列表/`SourceBean` 由 `ApiConfig.getSourceBeanList()` 与 `getSource(key)` 提供；搜索只消费当前配置，不拥有源配置写入。S1-3 的 `ApiLineStore` / `api_line_list` 是线路配置列表，不应当作搜索源 Bean 列表或搜索历史存储。
- 搜索结果、当前输入、任务队列、每源结果、聚合结果和 trending cache 位于 `SearchViewModel` 的 `MutableStateFlow<SearchUiState>`、集合与进程内缓存；本批未发现它们写入 Room。
- 跨会话用户状态由 Hawk 键存取：`search_history`、`mobile_search_blocked_sources`、`mobile_search_only_default`、`mobile_search_view_mode`、`mobile_trending_view_mode`。`SearchViewModel` 调用 Core `HistoryHelper.setSearchHistory(...)` 将新词去重后置顶并最多保留 30 项；`searchHistory()` 读取列表，`deleteHistoryItem()` 回写移除项，`clearHistory()` 经 `HistoryHelper.clearSearchHistory()` 清空。该 helper 是当前固定 Core DEX 的存储边界，源码化当前搜索 seam 时保留原键与更新规则。
- `ApiConfig` 如何加载/持久化源列表属于配置管理边界；当前 evidence 只确认搜索的 getter 调用，不据此推断具体文件、网络或迁移语义。

## 1.3 外部依赖闭包

| 分支/功能 | 观察到的依赖 | 测试替身建议 |
| --- | --- | --- |
| type 0 | OkGo GET `SourceBean.api`，参数 `wd`；回调 `$17` 走 `xml(...)` | 捕获请求 URL、参数、tag；合成 String/错误响应 |
| type 1 | OkGo GET，参数 `wd` 与 `ac=detail`；回调 `$17` 走 `json(...)` | 同上，核对请求和 JSON 结果通道 |
| type 3 | `ApiConfig.getCSP(sourceBean)` → `Spider.searchContent(wd,false)`；非空值 JSON 解析 | 可控 Spider/provider double，涵盖空串、返回值、抛错 |
| type 4 | `httpPrepareThreadPool` 执行 `$18`；OkGo GET 加 `wd`、`ac=detail`、`quick=false`；对 `ext` 经 `getFixUrlDirect(...)` 后可选添加 `extend`；`$18$1` 回调进入 JSON 解析 | 捕获执行器与 HTTP 请求；固定 `ext` resolver，区分空/非空 extend |
| 建议/热榜 | UI `SearchViewModel` 内另有 Tencent、iQiyi 建议和 Douban、Komect、Quark 热榜请求 | 与源搜索分离，首次 core 搜索源码批次不迁移；需要 UI 调度源码化时再做独立 provider contract |
| 公共运行时 | `MutableLiveData`、`Handler`/主线程投递、EventBus `RefreshEvent`、OkGo/OkHttp、`Spider`、JSON `AbsJson`/Gson、XML `AbsXml`/XStream 解析 | JVM harness 注入 adapter/doubles；不得据此宣称真实 Android、Socket/TLS 或插件执行通过 |

`getSearch(...)` 分支事实已更正：type 0/1、type 3 与 type 4 均有路径；只有剩余类型进入空结果。HTTP `$17` 针对 type 0 使用 XML、type 1 使用 JSON；type 4 的 `$18$1` 使用 JSON。实际网络和 Spider provider 均未在本次执行。

## 2. 第一搜索批次的最小范围

第一批只接管一个生产 seam：**core `SourceViewModel.getSearch` 及其必要结果分流/回调闭包**。UI `SearchViewModel` 继续使用固定实现，避免把 Kotlin 协程调度、Compose 状态和建议功能同时引入。

类/方法范围分层冻结：

- **目标方法**：`SourceViewModel.getDetailFallbackSearch(...)` 与 `SourceViewModel.getSearch(...)`。优先只源码化这两个方法；不整类重写 8,580 行级的 `SourceViewModel`。
- **保留并纳入差分检查的现有 helper**：`postEmptySearchResult(...)`、`postSearchResult(...)`、`json(...)`、`xml(...)`、`absXml(...)` 与 `getFixUrlDirect(...)`。若某 helper 的 ABI/可访问性令编译不可行，先记录证据再提出最小扩展，不预先重构全类。
- **回调/并发 owner**：保留并验证现有 `SourceViewModel$17`（type 0/1 OkGo callback）、`SourceViewModel$18`（type 4 请求 Runnable）、`SourceViewModel$18$1`（type 4 callback）以及 `SourceViewModel$28`（LiveData result post lambda）。只有候选执行路径需要修改这些类时才纳入源 owner；每个纳入 owner 都须逐类绑定 source hash 与 DEX 差分。
- **固定依赖**：`ApiConfig`/`SourceBean`、`Spider`、OkGo/OkHttp、`AbsJson`/`AbsXml`/`Movie`、Gson/XStream、AndroidX LiveData、Handler、EventBus 与协程运行时。UI `SearchViewModel`、`SearchTask`、`SearchUiState`、`SourceSearchEntry`、`VodItem` 暂不迁移。

纳入范围：

1. `getSearch` 的 source lookup、type 0/1/3/4 分支、请求参数、tag 和错误发布。
2. type 3 Spider 搜索与 type 0/1/4 HTTP 搜索的回调入口；type 4 的 `extend` 解析和参数不可漏测。
3. 空结果、成功解析、空/null body、解析异常、HTTP error 的统一发布。
4. 普通搜索、quick search 与 detail fallback 的 LiveData / `RefreshEvent` 分流。
5. `getDetailFallbackSearch(...)` 的固定 tag 转发。
6. 只有编译闭包强制要求时，才把最小 UI `fetchSourceItems(...)` adapter 作为后续子批次；不得默认接管整个 SearchViewModel。

暂不纳入：

- `SearchViewModel` 的批调度、并发、建议、热榜、搜索历史、屏蔽源设置和 Compose 页面。
- `ApiConfig` 源列表加载/写入、源配置编辑以及 `ApiLineStore`。
- 真实 Spider 插件、真实 HTTP、Android LiveData/Handler/ART 和设备线程。
- 详情主体、播放地址、排序/分类、`SourceViewModel` 其他方法。

## 3. 必须冻结的行为矩阵

| 类别 | 最小场景 |
| --- | --- |
| source lookup | 有效 source key、缺失 source key、空 key、配置列表更新后的 key 可见性 |
| searchable | searchable=0 被 UI 过滤的记录、searchable 非零记录；core seam 本身保留调用者传入结果对象 |
| type | type 0 HTTP/XML、type 1 detail HTTP/JSON、type 3 Spider/JSON、type 4 detail+extend HTTP/JSON、未知 type 空结果 |
| response | 非空成功、空 body、null body、解析异常、HTTP error、HTTP 200 但空 payload |
| result channel | 普通 `searchResult`、quick `quickSearchResult`、detail fallback；Core LiveData 发布与 UI `SearchUiState`/`SourceSearchEntry` 回填分别验证 |
| request identity | search token、request tag、同源旧结果与新 token 的顺序/过期处理；取消和超时后迟到结果不得改写新 token |
| payload | `wd`、type 1/4 的 `ac=detail`、type 4 的 `quick=false` / 可选 `extend`、type 3 的 `quick=false` |
| failure | 缺源、Spider 抛异常、HTTP error、null response body、JSON/XML 解析失败均产生约定空结果/失败状态 |
| preferences | `search_history` add/remove duplicate-to-front/max 30/delete/clear；屏蔽源、仅默认源和两种视图模式 Hawk key 不变 |
| ordering/aggregate | 每源结果 key/name/loading/items 对齐；并发返回乱序仍按 resultOrder 排列；超时/取消/重复完成只结算一次 |

实际网络和 Spider 仍用可控 callback/provider double 证明参数与回调分支；报告必须明确这不是联网验收。

## 4. 源码化完成标准

- 可编辑 Java 源码进入 release13 core 的正确最终 DEX；实际 owner、编译输入、candidate SHA 和最终封包 SHA 全部绑定。
- reference/candidate 使用独立 classloader 和同一组 provider doubles，覆盖上表关键分支；每个关键分支至少一项真实字节码负控。
- 结果对象的 `sourceKey`、`searchToken`、类型分流、空结果和异常行为与 reference 对齐。
- UI 固定 `SearchViewModel`、非目标 SourceViewModel 方法、数据格式和插件合同保持；未纳入的协程/Compose/设备边界单独列出。
- 通过工具测试、宿主九套回归、搜索专项回归、最终 release13 封包、签名和容器回读。

## 5. 后续实施任务与执行顺序

S1-4 搜索入口与依赖盘点已完成。S1-4a UI 可见源过滤已完成：release13-final-2 完整重建把最终 UI DEX `12ea4443…` 绑定进 build record，runner、门禁与负控在该记录上通过。建议按下列任务顺序派发，写范围分离：

1. **S1-4a-T1：完成 UI 可见源切片门禁**（已完成）。已交付：`host/tests/ui_source_visibility_check.py`（actual reference/candidate UI DEX 差分，覆盖 `null`、空列表、hide=1/0/其他值、顺序、对象同一性）、`SourceVisibilityHarness` 隔离 URLClassLoader 回放、test-only Kotlin `emptyList()` shim、`tools/test_ui_source_visibility_check.py`、`test_build_release13.SourceVisibilityGateTests`，以及 `build_release13.py` 的 `run_visibility_regression` / `verify_visibility_regression` 接线。实测：3 组用例 / 24 项断言 / 差分一致，`if-eq`→`if-ne` 真实 DEX 负控被检出，当前工作树工具测试 211 项通过。**已完成**：release13-final-2 完整重建（宿主 + core + UI + MPV + 封包 + 签名 + 回读）通过，`uiSource.uiDexSha256=12ea4443…`、`candidateMethodCanonicalSha256=473d4937…` 写入 build record，`sourceVisibilityRegression.status=PASS`。证据见 [`reports/source-s1-4a-20261211`](<../reports/source-s1-4a-20261211/README.md>)。
2. **S1-4b-T1：冻结 Core 搜索 callback/provider contract**（已完成）。结构侧：`host/tests/core_search_closure.py`、`host/tests/core_search_contract.py`、`tools/test_core_search_contract.py`；66 方法 / 23 owner / 52 外部依赖、请求字面量与负控固定。行为侧：`host/tests/core_search_check.py` + `host/tests/core_search_jvm/`（32 个替身 + 驱动）+ `tools/test_core_search_check.py`；26 用例 / 104 断言 PASS，覆盖 source lookup、type 0/1/3/4/9 请求字段、结果通道、空/null/malformed body、HTTP error、Spider 抛错与 ext 空值，4 个真实字节码变异（25/14/11/1 个用例差异）全部检出。证据见 [S1-4b 记录](<../reports/source-s1-4b-20261211/README.md>)。
3. **S1-4b-T2：最小 core owner 实现**（contract 通过后；单一执行者负责生产文件）。优先迁移 `getSearch(...)` 与 `getDetailFallbackSearch(...)`，保留已存在 helper/ABI；仅在 Java 编译或闭包实证要求时增加最小 owner/helper。不得将整类 `SourceViewModel` 或 UI `SearchViewModel` 一并源码化。
4. **S1-4b-T3：绑定 candidate 并做 DEX 差分**。验证正确 core DEX 确实消费源码，目标方法和必要 owner 对比一致，非目标方法/类保持；reference/candidate 对每个输入运行同一批 provider doubles，逐项比较 `AbsXml` 字段、LiveData 发布和 `RefreshEvent`。
5. **S1-4b-T4：release13 集成与归档**。运行工具测试、9 套宿主回归、搜索专项回归、fresh release13、签名/容器回读；build record 绑定源码、runner、reference/candidate/final DEX 与 APK SHA。更新报告、HANDOFF、路线图；设备、真实网络、Spider 插件或 ART 未执行时仍明确记为未验证。
6. **S1-5：UI 调度 seam**（已完成）。`SearchViewModel` 的 5 个调度方法（`submitTask` / `takeNextTask` / `startNextTask` / `markFinished` / `finishIfDone`）已由 Java 源码接管，`host/tests/ui_search_scheduler_check.py` + `ui_search_scheduler_jvm/` 在 8 个 owner 子集上回放 25 用例 × SDK 29·34·35 = 75 用例 / 840 断言，4 组真实字节码负控全部检出；fresh `release13-final-5` 全量构建把 core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…` 绑定进 build record。`advance`/`timeout`/`publishResult` 只记录不执行，结果聚合、`SearchUiState` 回填与搜索历史/偏好持久化转入 S1-6。证据见 [S1-5 记录](<../reports/source-s1-5-20261212/README.md>)。

### 已确认的证据与未决项

- Core reference DEX：`2241016d0f1f30e6273110ce8f2abb54c1dc541cdef4a79c1961048b8bc8bced`；S1-3 candidate core DEX：`586b2818813f2dfff6cab66f41a2ec4ea94c5d7a42c322a7541e59cbaa01cc74`。
- UI release13-final-3 DEX：`dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`。后续搜索 batch 的 source/reference/candidate 分别生成独立摘要，不覆盖 S1-3 冻结工件。
- S1-4a 最终 UI DEX（release13-final-2）：`12ea44437ad994d5c968c1b075702cdaac08bfc0196be79517689e3fa90fac8f`；前置可见源 DEX：`13952dc338213b29dab19d9ed457381aaa11a88ecbc25020460a1d71688bfb55`；core DEX：`98d0e73425c75e9f7f74c6b5a3b602c2345a5d02e2dc269e07bc7d5efc22c71d`。三者均来自同一次完整构建记录。
- 早期 ui13 阶段单独验证产出过候选 `da6da8b4…`（前置 `b421ab7b…`），方法规范哈希与最终构建一致（`473d4937…`）；DEX 字节在两次运行间的差异只出现在头 `checksum`/`signature` 与 debug-info 流，故按构建记录绑定字节、按方法规范哈希绑定源码。
- `getSearch` 依赖 helper 目前保留在 `SourceViewModel`；仍需检查访问 flags、构造 ABI、D8/backsmali owner 约束，并证明不改写非目标源码/方法。
- 需以实际 DEX 核对 HTTP 200 空 body、`Response.body()==null` 与 parser 异常各自触发的 callback 语义；纯模拟网络错误不等同于真实网络验证。
- Core `json(...)` 对 `quickSearchResult` 发布 `postSearchResult` 并发 `RefreshEvent(7, AbsXml)`；`postSearchResult(...)` 对 `detailFallbackSearchResult` 经主线程 Handler 投递，其他 LiveData 用 `postValue`。当前 UI 1.0.27 观察 detail fallback；其他 caller 若出现再按其实际路径扩展范围。
- type 4 `$18$1.onError(...)` 静态分支发布空结果；`onSuccess(...)` 将 body 传入 `json(...)`。HTTP 200 空/null body 和 JSON 解析异常具体落到的 LiveData 值仍需由 reference/candidate runner 核对。
- S1-5 UI 调度链：pre-linestore `0ba1d09c…` → pre-source-visibility `dc87ceb9…` → pre-search-view `da6da8b4…` → final `5fffde9d…`；独立探针差分（`84f002f6…` → `883818c7…`）只作先期证据，正式结论以链内 `da6da8b4…` → `5fffde9d…` 为准。
- S1-5 release13-final-5：core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`、ui 插件 `05bb55a4…`；拒收构建 `release13-gate-rejected-1` 仅留报告与日志。
- 搜索建议/趋势、完整 UI token 丢弃、provider 可用性、真实网络、设备/ART、Compose 渲染和实际安装均未在本任务执行。
