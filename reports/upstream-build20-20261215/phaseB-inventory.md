# build.20 阶段 B（S1 剩余业务）类级盘点

更新于 2026-12-17。本文是[源码化总计划](<../docs/source-master-plan.md>)阶段 B 动代码前的类级清单：目标类、剩余方法、调用点、副作用、固定依赖和所属分发件，并据此给出批次与用例设计。盘点只读：对 `phase2-final1` 最终产物反汇编并扫描直接 `invoke-*` 引用，不构建、不重放、不签名，也不代表 Android/ART、真实网络或播放验收。

## 1. 盘点基线

基线是已交付的 build.20 第二阶段候选 `phase2-final1`（[第二阶段交接](<phase2-release.md>)）：

| 产物 | 路径 | SHA-256 |
| --- | --- | --- |
| 本体 APK | `out/upstream-build20-20261217/phase2-final1/release20/Kore-Own-build20-arm64.apk` | `ec2b3dc6c58fad3abdd1fecdc3562bcd1271e635f10e2175cff689ab4821f8db` |
| Core DEX | `out/upstream-build20-20261217/phase2-final1/release20/components/core20/classes.dex` | `db15885ad8c10b52a39fae1cef886d38a01642df5b515eb4298cba48a9d0dac4` |
| UI DEX | `out/upstream-build20-20261217/phase2-final1/release20/components/ui20/classes.dex` | `0de3c571967da3a17ea9b5141a2c3ffb0b3222f44e669e97f69deb5947c3be7d` |
| 宿主主 DEX | `out/upstream-build20-20261217/phase2-final1/release20/components/host20/classes.dex` | `0474607f87bb842a7152bea35940751fcb536a0332c7095d9affe3cb9c93d421` |
| 宿主次 DEX | `out/upstream-build20-20261217/phase2-final1/release20/components/host20/classes2.dex` | `65cd8ee326e800910c74b97cec88cf80d3dee0f489a232e4df3b90e823e65db6` |

反汇编使用 `baksmali 2.5.2`。类数：Core 525、UI 9,278、宿主主 DEX 10,709、宿主次 DEX 7,968。机器可读清单见 [inventory.json](<../out/upstream-build20-20261217/phaseB-inventory/inventory.json>)（SHA-256 `cc84d8887e4fe87d47f9af7d5233055a6449c50315b894fa1f3fba493cfa188a`）与 [callers.json](<../out/upstream-build20-20261217/phaseB-inventory/callers.json>)（SHA-256 `19642551296d915dc02b4b7cd5eb4b7bc7a32598e2da1a48d598f151f44a3458`）。只统计直接引用；反射、JNI 和运行时装载不在统计内。

## 2. 已接管与剩余总览

| 组件 | 来源 | 已完整接管的类 | 部分接管的类 | 阶段 B 剩余目标 |
| --- | --- | --- | --- | --- |
| Core（本体 Core DEX） | `s1-src20/core-src`、`tools/s1_core20.py` | 5：`VodCollect`、`VodCollectStore`、`VodRecord`、`VodHistoryStore`、`SourceBean` | 10：`SourceViewModel`（11/100）、`$17`、`$18`、`$18$1`、`AppDataManager`（5/7）、`$1`、`$2`、`HistoryHelper`（10/10）、`RoomDataManger`（13/15）、`VodInfo`（4/6） | `SourceViewModel` 主类与 33 个内部类；`VodInfo` 两个构造/初始化成员；候选：`AbsJson$AbsJsonVod` |
| UI（UI 插件 DEX） | `ui-src`、`source-config`、`tools/s1_ui20.py` | 3：`ApiLineStore`、`ApiLine`、`ApiLineCodec` | 3：`SourceVisibilityKt`（1/1）、`SearchViewModel`（15/83）、`SearchUiState`（26/29） | `SearchViewModel` 68 个方法与 24 个内部类；`SearchUiState` 3 个 Kotlin 合成成员保持冻结；候选：`ApiConfigViewModel` 剩余方法 |
| 宿主（本体主/次 DEX） | `host/src`、`host/smali`、`host/smali-screen` | 11 个 Java Module 的 42 个 Java 类 + 6 个 Smali 类（插件体系与移动端管理） | 无 | `com/github/tvbox/osc/api/ApiConfig`（114 方法 + 17 个内部类） |

说明：阶段 A 已把 build.13 的 17 批 S1 源码重放进 build.20；阶段 B 是新源码接管，不是重放。`SearchUiState` 的 `<clinit>`、默认参数构造桥和 `copy$default` 无法由 javac 生成，按既有决定保持冻结。

## 3. 目标类清单

### 3.1 Core `SourceViewModel`（本体 Core DEX）

主类 100 个方法：已接管 11 个（搜索 10 + `hasPlayableDetail`），剩余 **62 个真实方法 + 27 个 R8 合成/桥接方法**。另有 36 个内部类共 112 个方法：已接管 `$17`、`$18`、`$18$1` 的 7 个方法，剩余 **33 个内部类、105 个方法（86 真实 + 19 合成）**。

主类剩余方法按用途分组：

| 分组 | 数量 | 方法 |
| --- | ---: | --- |
| 详情/回退/可播 | 7 | `getDetail`×2、`postDetailResponse`、`postDetailError`、`resolvePushDetail`、`checkPush`、`checkThunder` |
| 播放/地址/推送 | 21 | `getPlay`、`postPlayResult`、`getFixUrl`×2、`getFixUrlDirect`、`normalizePlayerResult`、`mergePushHeaders`、`parseMarkedHeaders`、`createDirectPlayResult`、`createPushPlayResult`、`createPushDetail`、`createPushUrl`、`decodePushUrl`、`parsePushUrl`、`shouldDirectPlay`、`shouldSniffPushUrl`、`isHttpPushUrl`、`isCastPushUrl`、`isDirectPushVideo`、`isPushFallback`、`containsHttpPushUrl` |
| 列表/分类/首页/缓存 | 30 | `getSort`、`sortJson`、`sortXml`、`postSortResult`、`getList`×3、`getHomeRecList`、`getSortFilter`、`cacheSort`、`attachSortSource`、`clearSortCache`、`clearRuntimeCache`、`cancelList`、`cancelSort`、`cancelHomeRequests`、`hasActionSort`、`hasActionVideo`、`hasHomeRecVideos`、`appendVideoSummary`、`summarizeSort`、`summarizeXml`、`containsDouban`、`isDoubanSource`、`sourceName`、`isFirstSource`、`usesSpider`、`shouldBypassSortCache`、`setResolvePushDetails`、`onCleared` |
| 工具/初始化 | 4 | `<clinit>`、`<init>`、`safe`、`trace` |

27 个剩余合成成员包括 2 个 R8 lambda（`$r8$lambda$ZVptfUr…` 调 `resolvePushDetail`、`$r8$lambda$hIBuFaq…` 调 `checkPush`/`checkThunder`）和 25 个 `-$$Nest$m…` / `-$$Nest$fget…` 访问桥；它们随所属方法一起处理，不单独写业务源码。

内部类按角色分组（33 个未接管）：

| 角色 | 内部类 | 备注 |
| --- | --- | --- |
| OkGo 回调（`AbsCallback`） | `$3`、`$4`、`$7`、`$8`、`$10`、`$11`、`$13`、`$15`、`$22` | 分别由 `getSort`、`getList`、`getHomeRecList`、`getDetail`、`getPlay` 实例化；各 5 方法（构造器 + `convertResponse`×2 + `onError` + `onSuccess`） |
| 线程/任务（`Runnable`、`Callable`） | `$2`、`$2$1`、`$2$2`、`$6`、`$6$1`、`$9`、`$9$1`、`$12`、`$12$1`、`$14`、`$14$1`、`$21`、`$21$1`、`$23`、`$24` | 由 `getSort`、`getList`、`getHomeRecList`、`getDetail`、`getPlay`、`postPlayResult`、`getFixUrl` 实例化 |
| 其他回调 | `$26`（`Thunder.ThunderCallback`，`checkThunder` 使用）、`$28`（`Runnable`，由已接管的 `postSearchResult` 实例化） | `$28` 的 `run()` 仍为固定字节码 |
| Gson `TypeToken` | `$25`（`sortJson` 使用） | `$27` 已随 `json` 编译；`$25` 未接管 |
| 数据/接口 | `$PushUrl`、`$HomeRecCallback` | `PushUrl` 两个构造器；`HomeRecCallback` 1 个方法 |
| LRU 缓存 | `$1` | `<clinit>` 实例化；`<init>(IFZ)` 与 `removeEldestEntry` |

调用点（直接引用）：

- UI 调用 `getDetail`：`DetailViewModel$fetch$1$xml$1$1`、`DetailViewModel$loadLinkedDisplayDetail$3$xml$1$1`、`TmdbDetailViewModel$loadInlineVod$2$xml$1$1`（各 1 处）。
- UI 调用 `getPlay`：`DetailViewModel$resolveEpisodePayload$result$1$1`、`TmdbDetailViewModel$resolvePlayPayload$result$1$1`（各 1 处）。
- Core 内部：`getDetail(2 参)` → `getDetail(3 参)`；`postDetailResponse` 经 `-$$Nest$mpostDetailResponse` 被回调类调用；`checkPush`/`checkThunder` 由 `json`/`xml` 和 R8 lambda 调用；`resolvePushDetail` 由 R8 lambda 调用；`clearRuntimeCache` 还被宿主 `ApiConfig` 的 `applyNodeConfig`、`clearAllSources`、`clearNodeSites` 调用，UI `CacheCenter.clear` 也调用。
- 其余 81 个方法只被 Core 内部或 UI 单点调用；完整清单见 `callers.json`。

副作用与固定依赖：

- 副作用标签：网络（`OkGo`/`OkHttp`、`Spider.detailContent`/`Spider`）、存储（`Hawk`、文件、`RoomDataManger`/`HistoryHelper` 已接管入口）、`EventBus`（`RefreshEvent`）、`LOG`、线程（`Handler`、`Executor`、`Thread`）、`LiveData.postValue`、Gson/`org.json`、spider/插件装载（`ApiConfig.getCSP`、`Thunder`）。
- 依赖 101 个类：Core 49（含 `SourceBean`、`AbsXml`/`AbsJson`/`AbsSortXml`、`Movie` 系列、`DefaultConfig`、`FileUtils`、`LOG`、`MD5`、`Thunder`、`RemoteTVBox` 及 33 个内部类）、宿主主 DEX 5（`ApiConfig`、`MutableLiveData`、`ViewModel`、`App`、`RefreshEvent`）、宿主次 DEX 14（Gson 5 个、OkGo/OkHttp/Okio、Hawk、XStream、EventBus）、外部 JDK/Android 33。
- 关键固定依赖：`ApiConfig.get()/getSource/getPushSourceBean/getCSP`、`OkGo.get/execute`、`Gson`/`JsonParser`、`Hawk`、`EventBus`、`Thunder.parse`、`DefaultConfig.isVideoFormat`、`FileUtils`、`MD5`、`RemoteTVBox`。这些在阶段 B 只作为固定调用目标，除非另立批次。

### 3.2 Core 其他目标与候选

| 类 | 总方法 | 已接管 | 剩余 | 说明 |
| --- | ---: | ---: | ---: | --- |
| `VodInfo` | 6 | 4 | 2（`<clinit>`、`<init>`） | 构造/初始化成员保持固定；业务四方法已接管 |
| `AppDataManager` / `$1` / `$2` | 7 / 2 / 3 | 5 / 1 / 2 | 2 / 1 / 1 | 剩余均为构造或初始化成员 |
| `RoomDataManger` | 15 | 13 | 2 个 R8 lambda 桥 | 合成桥，保持冻结 |
| `AbsJson$AbsJsonVod` | 12 | 0 | 12 | 详情 JSON 解析（`toXmlVideo`、`applyPlayDetailTargets`、`applyVodFlagEpisodes` 等）；`absXml` 链路候选 |

### 3.3 UI `SearchViewModel`（UI 插件 DEX）

主类 83 个方法：已接管 15 个，剩余 **68 个（46 真实 + 22 合成）**。24 个内部类共 99 个方法（82 真实 + 17 合成）全部未接管。

剩余真实方法按用途分组：

| 分组 | 数量 | 方法 |
| --- | ---: | --- |
| 搜索流程/调度/视图状态 | 30 | `<clinit>`、`<init>`、`beginSearch`、`search`、`onInput`、`onSuggestionSelected`、`selectTab`、`selectTrendingCat`、`selectTrendingGroup`、`cycleTrendingViewMode`、`clearInput`、`hideSuggestions`、`pauseSearch`、`resumeSearch`、`cancelNetwork`、`ensureSearchRuntime`、`stopSearchRuntime`、`stopScheduler`、`startBatch`、`scheduleAdvance`、`scheduleTimeout`、`nextToken`、`getState`、`getMainHandler`、`onCleared`、`formatStat`、`trimZeros`、`trendingCategoryLabel`、`search$default`、`loadTrending$default` |
| 来源请求/建议/热榜 | 16 | `runSource`、`request`、`quickSearch`、`fetchSourceItems`、`fetchSuggestions`、`fetchIqiyiSuggestions`、`fetchTencentSuggestions`、`fetchTrending`、`fetchDoubanTrending`、`fetchKomectTrending`、`fetchQuarkTrending`、`loadTrending`、`fetchTrending$lambda$0$0/1/2` |
| 合成成员 | 22 | `access$…` 9 个、`$r8$lambda$…` 10 个、默认参数桥 2 个等 |

内部类：`SearchTask`（5）、`Companion`（2）、`submitTask$1`、`fetchSourceItems$1`、`fetchSourceItems$xml$1`、`fetchSourceItems$xml$1$1`、`fetchSuggestions$1`、`fetchSuggestions$3`、`fetchSuggestions$3$iqiyi$1`、`fetchSuggestions$3$tencent$1`、`fetchIqiyiSuggestions$2`、`fetchTencentSuggestions$2`、`quickSearch$1`、`quickSearch$xml$1`、`quickSearch$xml$1$1`、`request$2`、`request$2$1`、`request$2$1$result$1`、`runSource$1`、`loadTrending$1`、`loadTrending$1$groups$1`、`onInput$3`、`beginSearch$$inlined$sortedByDescending$1`、`publishResult$lambda$1$$inlined$sortedBy$1`。

调用点：80 个已接管/剩余方法只被 UI 调用（Compose 搜索页、现代搜索页、`SearchScreenKt`、`ModernSearch*` 等）；`search$default` 20 处、`onInput` 9 处、`loadTrending` 4 处。固定依赖 109 个类：UI 36（含 10 个 `$$ExternalSynthetic` 类和内部类）、宿主主 DEX 3（`ApiConfig`、`ViewModel`、`ViewModelKt`）、宿主次 DEX 33（Kotlin stdlib/coroutines 29 + OkGo、Hawk）、Core 4（`SourceBean`、`HistoryHelper`、`SourceViewModel`、okio 合成类）、外部 33。副作用：网络（OkGo）、存储（Hawk）、线程（`Handler`/`ExecutorService`/`Thread`/`ScheduledExecutorService`）、`MutableStateFlow`、Gson/`org.json`。

`SearchUiState` 29 个方法中 26 个已接管，3 个 Kotlin 合成成员冻结；`ApiConfigViewModel` 51 个方法（31 真实）中只有 `readLines`/`writeLines` 两个委派方法接入 `ApiLineStore`，其余 49 个为源配置 UI 候选。

### 3.4 UI 详情/播放调用链（调用点，不在 S1 源码范围）

| 类 | 方法数（真实） | 与 S1 的关系 |
| --- | ---: | --- |
| `DetailViewModel` | 93（51） | 调用 Core `getDetail`/`getPlay`；Kotlin 协程 ViewModel，属 S2/页面级 |
| `TmdbDetailViewModel` | 71（54） | 调用 Core `getDetail`/`getPlay`；同上 |
| `PlaybackHistoryKt` | 2（2） | `playbackHistoryInfo` 调用 `VodInfo.setVideo`（已接管） |

本阶段只把它们作为调用点和回归场景来源，不接管其源码。

### 3.5 宿主 `ApiConfig`（本体主 DEX）

`com/github/tvbox/osc/api/ApiConfig`：114 个方法（98 真实 + 16 合成），37 个字段；17 个内部类共 36 个方法（35 真实 + 1 合成）；当前 **0 个方法**来自源码。按用途分组：

| 分组 | 数量 | 方法 |
| --- | ---: | --- |
| 源管理与查询 | 12 | `getSource`、`getSourceBeanList`、`getHomeSourceBean`、`getPushSourceBean`、`getPushSourceBeanList`、`getSwitchSourceBeanList`、`copySources`、`clearAllSources`、`removeSource`、`reorderSources`、`setSourceBean`、`getCurrentProxySource` |
| 配置加载/解析 | 24 | `loadConfig`、`loadDefaultConfig`、`parseJson`、`parseApiCollection`、`loadJar`×2、`loadJarAsync`、`jarLoader`、`downloadJarAsync`、`fetchConfigAsync`、`readConfigFile`、`replaceCache`、`configUrl`、`jarLoadWarning`、`closeQuietly`、`switchApiCollectionIfNeeded`、`clearApiLinesIfUnmatched`、`resetConfigData`、`trimJsonObject`、`FindResult`、`fixContentPath`、`clanContentFix`、`clanToAddress`、`extractQuotedAttr` |
| 直播 | 25 | `loadLiveConfig`、`loadLiveApi`、`loadLives`、`parseLiveConfigContent`×2、`parseLiveJson`、`parseLiveText`、`parseLiveSites`、`liveSite`、`getConfigLives`、`getChannelGroupList`、`mergeLiveChannel`、`mergeLiveChannelUrls`、`findLiveChannel`、`initLiveSettings`、`refreshLiveApiHistoryItems`、`getLiveGroupIndex`、`setLiveGroupIndex`、`getLiveConnectTimeoutSeconds`、`hasLiveConfigResult`、`isLiveJsonContent`、`isLiveSpiderApi`、`extractLiveTextEpg`、`getLiveCSP`、`setLiveJar` |
| spider/代理/loader | 20 | `getCSP`、`getJsCSP`、`getPyCSP`、`getSpider`、`jsLoader`、`pyLoader`、`getCurrentPyKey`、`getPySiteKeys`、`clearSpiderCache`、`clearLoader`、`proxyLocal`、`proxyBySiteKey`、`proxyDirect`、`jsonExt`、`jsonExtMix`、`getVipParseFlags`、`getDefaultParse`、`setDefaultParse`、`getParseBeanList`、`addSuperParse` |
| node/其他 | 12 | `applyNodeConfig`、`clearNodeSites`、`setNodeSpiderFactory`、`isNodeJsSource`、`getImgJar`、`getDanmaku`、`getMyHost`、`getCurrentIJKCode`、`getIJKCodec`、`getIjkCodes`、`loadProxyRules`、`getLiveGroupIndexKey` |
| 杂项/合成 | 21 | `get()`、`<clinit>`、`<init>`、`appendNodeSites`、`groupSites`、`-$$Nest$…` 桥 16 个 |

内部类：`$1`–`$7` 回调/线程类（共 18 个方法）、`ConfigFetchCallback`、`JarDownloadCallback`、`JarLoadCallback`、`LoadConfigCallback`、`NodeSpiderFactory`（共 36 个方法）。

调用点（475 个直接调用，111 个不同目标方法）：UI 35 个方法、Core 11 个方法、宿主内部 74 个方法。高频：`get()` 137 处、`getSource` 47 处（43 调用方）、`getCSP` 13 处、`getSourceBeanList` 13 处、`isNodeJsSource` 13 处、`getHomeSourceBean` 10 处、`setSourceBean` 9 处。已接管的 S1 源码直接使用 `ApiConfig.get().getSource`（6 处）、`getSourceBeanList`（2 处）、`getCSP`（2 处）。

副作用与依赖：91 个依赖类（Core 29、宿主主 DEX 12、宿主次 DEX 7、外部 42、UI 1）；网络/文件（`FileUtils`、`readConfigFile`、`replaceCache`）、Hawk、Gson/JsonParser、`Handler`/`Executor`、spider/插件装载（`JarLoader`/`JsLoader`/`pyLoader`/`IPyLoader`、`Spider`）、`ExecutionGuard`、`ControlManager`、`AdBlocker`、`Proxy`、`M3u8`、`VideoParseRuler`、`WebSniffRules`、`TxtSubscribe` 等。`ApiConfig` 是阶段 B 中依赖面最大的目标，建议拆成 3 个批次（见下）。

## 4. 调用链

```
UI DetailViewModel / TmdbDetailViewModel
  └─ SourceViewModel.getDetail(key, flag)            [3 个 UI 调用点]
       └─ getDetail(key, flag, z)
            ├─ OkGo → SourceViewModel$15 (AbsCallback) ─→ postDetailResponse / postDetailError
            ├─ SourceViewModel$14 (Runnable)
            ├─ createPushDetail / decodePushUrl / isCastPushUrl / isPushFallback / getFixUrl
            └─ postDetailResponse ─→ hasPlayableDetail(已接管) / createPushDetail / json|xml(已接管)
                  ├─ json/xml → checkPush / checkThunder (R8 lambda)
                  └─ resolvePushDetail → ApiConfig.getCSP/getPushSourceBean/getSource、Spider.detailContent、OkGo
UI DetailViewModel / TmdbDetailViewModel
  └─ SourceViewModel.getPlay(key, flag, id, name, url)  [2 个 UI 调用点]
       ├─ parsePushUrl / createPushUrl / isDirectPushVideo / isPushFallback / shouldDirectPlay
       ├─ getFixUrl / getFixUrlDirect / mergePushHeaders / normalizePlayerResult
       ├─ SourceViewModel$21 / $22 (OkGo 回调) / $23 (Runnable) → postPlayResult
       └─ createDirectPlayResult / createPushPlayResult
SourceViewModel.getSort/getList/getHomeRecList
  ├─ OkGo 回调 $3/$4/$7/$8/$10/$11/$13，线程 $2/$6/$9/$12
  ├─ sortJson/sortXml → $25 TypeToken；postSortResult → cacheSort/attachSortSource
  └─ 摘要/缓存工具（summarizeSort/summarizeXml/containsDouban/usesSpider/safe/trace）
```

## 5. 建议批次与用例设计

原则：先小后大；每批只动计划内 owner 的方法体，类壳、字段和未列入的方法保持固定字节码；每批沿用阶段 A 的门禁（双 DEX 差分回放 + 负控、源码冻结、非目标类规范化对照），里程碑和最终候选再跑九套宿主回归、封包签名回读、独立审计。新源码放 `b-src20/`（Core/UI 分目录），不改写 `s1-src20/`；构建接缝在 `tools/patch_core20.py` / `patch_ui20.py` 增加按批选择，默认路径保持阶段 A/一阶段行为。

| 批次 | 目标 | 范围 | 关键用例/负控方向 |
| --- | --- | --- | --- |
| **B1a** | Core `SourceViewModel` 列表/分类/首页主链 | `getSort`、`sortJson`、`sortXml`、`postSortResult`、`getList`×3、`getHomeRecList`、`getSortFilter`、`cacheSort`、`attachSortSource`、`clearSortCache`、`clearRuntimeCache`、`cancelList`、`cancelSort`、`cancelHomeRequests`；内部类 `$2`、`$2$1`、`$2$2`、`$3`、`$3$1`、`$4`、`$5`、`$6`、`$6$1`、`$7`、`$8`、`$9`、`$9$1`、`$10`、`$11`、`$12`、`$12$1`、`$13`、`$25` | 缓存命中/过期/清理、排序解析、列表分支、首页推荐；负控：缓存键、分支顺序、异常路径 |
| **B1b** | Core `SourceViewModel` 摘要/判断/工具与初始化 | `hasActionSort`、`hasActionVideo`、`hasHomeRecVideos`、`appendVideoSummary`、`summarizeSort`、`summarizeXml`、`containsDouban`、`isDoubanSource`、`sourceName`、`isFirstSource`、`usesSpider`、`shouldBypassSortCache`、`setResolvePushDetails`、`onCleared`、`safe`、`trace`、`<init>`、`<clinit>`；内部类 `$1` | 摘要文本、来源判断、缓存旁路判断；负控：摘要拼接、边界值、静态初始化 |
| **B2** | Core `SourceViewModel` 详情/回退与 `checkPush`/`checkThunder` | `getDetail`×2、`postDetailResponse`、`postDetailError`、`resolvePushDetail`、`checkPush`、`checkThunder`；`$14`、`$14$1`、`$15`、`$26`、2 个 R8 lambda | 详情空/成功/失败、回退搜索、push 详情、超时/中断、Thunder 回调；负控：分支/回调/超时参数 |
| **B3** | Core `SourceViewModel` 播放与推送地址解析 | `getPlay`、`postPlayResult`、`getFixUrl`×2、`getFixUrlDirect`、`normalizePlayerResult`、`mergePushHeaders`、`parseMarkedHeaders`、`createDirectPlayResult`、`createPushPlayResult`、`createPushDetail`、`createPushUrl`、`decodePushUrl`、`parsePushUrl`、`shouldDirectPlay`、`shouldSniffPushUrl`、`isHttpPushUrl`、`isCastPushUrl`、`isDirectPushVideo`、`isPushFallback`、`containsHttpPushUrl`；`$21`、`$21$1`、`$22`、`$23`、`$24`、`$PushUrl` | URL 编码/解码、推送头合并、播放结果归一、直连/嗅探分支；负控：编码顺序、头字段、错误结果 |
| **B4** | 宿主 `ApiConfig` 源管理与查询 | `get`、`<init>`、`<clinit>`、字段/类壳；`getSource`、`getSourceBeanList`、`getHomeSourceBean`、`getPushSourceBean`、`getPushSourceBeanList`、`getSwitchSourceBeanList`、`copySources`、`clearAllSources`、`removeSource`、`reorderSources`、`setSourceBean`、`getCurrentProxySource`、`isNodeJsSource` | 源查找/过滤、push/home/switch 分组、增删改序；负控：列表视图、null、`isNodeJsSource` 判定 |
| **B5** | 宿主 `ApiConfig` 配置加载/解析 | 24 个配置加载/解析方法 + `$1`–`$7` 回调、`ConfigFetchCallback`、`JarDownloadCallback`、`JarLoadCallback`、`LoadConfigCallback` | JSON/API 集合解析、文件/缓存替换、jar 加载回调、错误/重试；负控：解析顺序、缓存路径、异常分支 |
| **B6** | 宿主 `ApiConfig` 直播、spider/代理、node 与其余 | 直播 25 + spider/代理/loader 20 + node/其他 12 + 杂项 5；`NodeSpiderFactory` | 直播合并、spider 选择、代理规则、node 配置；负控：合并顺序、超时、代理分支 |
| **B7** | UI `SearchViewModel` 调度与视图状态 | 30 个流程/状态方法（含 `<init>`/`<clinit>`、`beginSearch`、`search`、`onInput`、`selectTab`、`pauseSearch`、`resumeSearch`、`scheduleAdvance`、`scheduleTimeout` 等）+ 22 个合成成员 | 输入/提交/暂停/恢复/切 tab/热榜切换、调度令牌与超时；负控：令牌、队列、状态字段 |
| **B8** | UI `SearchViewModel` 请求、建议、热榜与 24 个内部类 | 16 个请求/热榜方法 + 24 个内部类（99 方法） | 各来源请求、建议/热榜聚合、协程恢复、异常；负控：来源顺序、缓存键、结果发布。**实际执行时**请求体与续体类已由 B7e–B7h 覆盖，本批收敛为构造与类初始化 2 个方法（见[报告](<phaseB-b8.md>)） |
| **B9** | UI `ApiConfigViewModel` 源配置剩余方法（候选） | 49 个剩余方法 | 源配置读写、激活/删除/排序、本地脚本源；负控：列表/状态。**实际执行时**拆为 B9a（接缝 + 类初始化/构造/三个状态访问器 + 状态复位，见[报告](<phaseB-b9a.md>)）、B9b1（持久化刷新/行排序/本地脚本行同步/首页记忆 5 个方法，见[报告](<phaseB-b9b1.md>)）、B9b2（自定义源 CRUD 与节点缓存 8 个方法，全部只是启动已发布续体，见[报告](<phaseB-b9b2.md>)）、B9b3a（四个激活入口，见[报告](<phaseB-b9b3a.md>)）、B9b3b（节点激活状态机与 deactivateNode，见[报告](<phaseB-b9b3b.md>)）、B9b3c（传统激活状态机，见[报告](<phaseB-b9b3c.md>)）、B9b3d（回退状态机，见[报告](<phaseB-b9b3d.md>)）——该类全部具名方法已源码化 |
| **B10** | Core `AbsJson$AbsJsonVod` 详情 JSON 解析（候选） | 12 个方法 | 字段别名、剧集标志、播放目标、数字/年份文本；负控：字段优先级 |

不纳入阶段 B：`SearchUiState` 3 个合成成员（冻结）；`RoomDataManger` 2 个 R8 lambda 桥（冻结）；`VodInfo`、`AppDataManager` 构造/初始化成员（冻结）；`DetailViewModel`、`TmdbDetailViewModel`、`HomeViewModel`、`PlaybackHistoryKt` 等 Kotlin 高层 ViewModel（S2/页面级）；`SearchViewModel$28`（由已接管的 `postSearchResult` 实例化）仍为固定字节码，可在 B7/B8 一并处理或保持冻结。

## 6. 限制与风险

- 盘点基于静态反汇编和直接引用扫描，不含反射、JNI、运行时装载与设备行为；Android/ART、Compose 渲染、真实网络、Room/SQLite、Hawk 存储、Spider/JNI 和播放均未执行。
- 本阶段不改变包名、签名、数据位置、插件编号和本体/插件独立分发；不自动安装或覆盖用户数据。
- `ApiConfig` 依赖面最大（91 个依赖类、37 个字段、17 个内部类），拆分批次时需先建立 Java 编译 shape 和冻结字段核对，避免一个批次触及过多 owner。
- `SourceViewModel` 主类与内部类存在互相引用（回调类引用主类方法，主类 `new-instance` 内部类）；批次之间以“先主类后回调/内部类”或同批编译的方式处理，具体在 B1 试点后固化接缝。
- 本报告只完成盘点，不改代码；批次开工前需确认 `b-src20/` 目录与 `patch_core20.py`/`patch_ui20.py` 的按批接缝命名。

## 7. 证据与下一步

- 机器可读清单：[inventory.json](<../out/upstream-build20-20261217/phaseB-inventory/inventory.json>)、[callers.json](<../out/upstream-build20-20261217/phaseB-inventory/callers.json>)。
- 下一步：按第 5 节顺序从 B1 开工；每批先写 `b-src20/` 源码、编译拼接、双 DEX 回放与负控，再更新报告和绑定；阶段 B 全部批次完成后做累积构建、九套回归、独立审计与交付。
