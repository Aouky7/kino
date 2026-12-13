# S1-5：UI `SearchViewModel` 调度 seam 回放、源码接管与全量构建绑定

2026-12-12。**状态：已完成。** T1 行为回放（8 owner / 5 方法 / 25 用例 × SDK 29·34·35 = 75 用例 / 840 断言）、T2 源码接管（5 个调度方法由 Java 编译回填，其余 78 个成员保持冻结 smali）、T3 DEX 差分（reference `da6da8b4…` → candidate `5fffde9d…`，只有目标 owner 变化，4 组真实字节码负控全部检出）、T4 fresh release13 全量构建 `release13-final-5` PASS 并完成签名封包与回读。

本批只做 UI 侧调度/聚合 seam。搜索请求 seam（Core `getSearch` / `getDetailFallbackSearch`）是 S1-4b 已交付部分；本批不改它，也不改 `SearchUiState`、`TrendingState`、`SearchTask` 的行为，只把调度方法体换成可编辑源码实现。真实协程调度器、Android Handler/Looper、网络、插件、Compose 渲染与设备/ART 均未执行。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java>) | T2 生产源码：5 个调度方法的实现 + 编译期 ABI 声明（其余成员为仅编译声明） |
| [`ui_search_scheduler_check.py`](<../../host/tests/ui_search_scheduler_check.py>) | 行为回放 runner：裁切 owner 子集 → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实字节码 |
| [`ui_search_scheduler_jvm/`](<../../host/tests/ui_search_scheduler_jvm/>) | `SchedulerHarness` + test-only 替身：`Handler`/`Looper`/`Build`、`ViewModel`/`ViewModelKt`、协程 `Job`/`Scope`/`Dispatcher`/`StateFlow`、OkGo、`JsLoader`、`RecordingScheduler`/`JobDouble`/`FakeStateFlow`/`Json`/`SchedulerBridge` |
| [`test_ui_search_scheduler_check.py`](<../../tools/test_ui_search_scheduler_check.py>) | 14 项 runner 单测（owner/方法清单、SDK 线程上限、用例构造、观察归一、负控锚点） |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | T2 `stage_search_view`：javac + d8 编译源码、方法体拼接、保留 78 个既有成员、编译期 stub 排除在 DEX 外 |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`sourceSearchView` 绑定 + `run_search_scheduler_regression` / `verify_search_scheduler_regression` |
| [t1-selfcheck.json](t1-selfcheck.json) / [t3-standalone-diff.json](t3-standalone-diff.json) | T1 自检（reference 对自身，`5d202c5e…`，PASS）与 T3 独立探针差分（`84f002f6…` → `883818c7…`，75 用例 / 840 断言）；正式结论以链内构建的 `da6da8b4…` → `5fffde9d…` 为准 |

迁移方法固定为：

- `submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z`
- `takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;`
- `startNextTask(Ljava/lang/String;)Z`
- `markFinished(Ljava/lang/String;Ljava/lang/String;)Z`
- `finishIfDone(Ljava/lang/String;)V`

owner 子集固定 8 个类：`SearchViewModel`、`$Companion`、`$SearchTask`、`$submitTask$1`、`SearchUiState`、`TrendingState` 与两个 `$$ExternalSynthetic$kp$…`。

## T1 行为回放结果

同一批 25 个用例在 SDK 29 / 34 / 35 三个线程上限（12 / 18 / 24）下各跑一遍，共 75 用例、840 断言，reference 与 candidate 分别用独立 classloader 执行：

| 组 | 覆盖 |
| --- | --- |
| submit | 缺 key、token 不匹配、接受、无调度器、等于上限、低于上限 |
| takeNext | 过期 token、已释放 key、已启动 key、空队列、乱序取队首 |
| startNext | token 不匹配、接受、容量满回队、空队列 |
| markFinished | 普通、重复、过期 token、空 key |
| finishIfDone | 仍有 pending、全部完成、无调度器、CAS 重试、过期 token |
| sequence | submit → takeNext → startNext → markFinished → finishIfDone 全序列 |

负控（真实字节码变异，全部检出）：`capacity-inverted`（7 用例差异）、`take-token-not-compared`（8）、`mark-finished-adds`（3）、`finish-keeps-searching`（4）。

边界：只有这 5 个方法执行真实 DEX 字节码；`advance` / `timeout` / `publishResult` 的调度只是被记录、不被执行；Android、协程调度器、网络、插件、ART 与 Compose 渲染都是替身或未触发（报告内 `deviceTestsExecuted`/`networkExecuted`/`pluginExecuted`/`dispatcherExecuted` 均为 `false`）。

## T2 源码接管

`SearchViewModel.java` 只实现 5 个迁移方法，其余成员写成编译期声明，`stage_search_view` 在拼接时丢弃这些声明体：

| 检查 | 结果 |
| --- | --- |
| owner | `com/github/tvbox/osc/mobile/data/SearchViewModel.smali`（部分源码 owner） |
| 源码成员 | 5 个方法来自 Java 编译 |
| 保留成员 | 78 个既有成员保持冻结 smali 文本 |
| 编译期 stub | 排除在最终 DEX 之外（`compileStubExcludedFromDex=true`） |
| 完整源码 owner | 仅 `Lcom/github/tvbox/osc/mobile/data/SearchViewModel;` 的这 5 个方法，其余仍是 reference 文本 |

## T3 DEX 差分

该链的 pre-search-view UI DEX `da6da8b4…`（`dex/ui13/pre-search-view.dex`，链内重建的 final-4 语义等价件）对最终 UI DEX `5fffde9d…`：

| 检查 | 结果 |
| --- | --- |
| 变化的 owner | 只有 `com/github/tvbox/osc/mobile/data/SearchViewModel`（`changedOwners` 单元素） |
| 8 类子集 DEX | reference `c78aeca3…` → candidate `92934781…` |
| 行为差分 | 75 用例 / 840 断言一致 |
| 负控 | 4 组全部检出 |

同一链上更早的两个切片仍成立：pre-linestore `0ba1d09c…` → pre-source-visibility `dc87ceb9…` → pre-search-view `da6da8b4…`；源配置 `ApiLineStore` 与可见源 `SourceVisibilityKt` 的差分与负控在本次记录中保持 PASS。

## T4 全量构建与绑定

fresh release13（宿主 + core + UI + MPV + Media3 + 封包 + 签名 + 回读）全部通过，记录见 [`release13-final-5-binding.json`](release13-final-5-binding.json)：

| 项 | 值 |
| --- | --- |
| APK | `cdf6dcdd963bfce0ed5208468b418279ff23334709c86c63635b203210a28573`（17,139,814 B） |
| core DEX | `4729dc0c0bdfa9682304541f486a899b53a128808b479e95aee017b3a3bfabe5`（512 类） |
| UI DEX | `5fffde9dda01c92855ac558b88c0c6ca56adfcb0758681b4194658670b208e0c`（8,867 类，9,334,712 B） |
| ui 插件 | `05bb55a484685c9bfdca29a57d40591718fa8df520a9d40f1a14e9b269bfbf9d`（1.0.27） |
| media3 插件 | `c7ef9c58fc5f923e658a1fe1e6382d09b786ea0505d653f87b951804a39f2461`（1.0.7） |
| mpv 插件 | `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`（1.0.9，容器未变） |
| 签名 | APK Signature Scheme v2 + v3（`apksigner verify` 独立复核通过），签名者 `dc00781f…` |
| 对齐 | `zipalign -c -p 4` 通过 |

门禁：

| 门 | 结果 |
| --- | --- |
| 宿主九套回归 | PASS，651 用例 / 3858 断言，candidate DEX 字节未改 |
| Core 收藏 | PASS，70 用例 / 104 步，5 负控 |
| Core 历史 | PASS，41 用例，6 负控 |
| SourceBean | PASS，62 用例，6 负控 |
| Core 搜索 | PASS，26 用例 / 104 断言，4 负控 |
| 源配置 | PASS，23 项行为检查，5 负控 |
| UI 可见源 | PASS，3 用例 / 24 项检查，1 负控 |
| UI 搜索调度 | PASS，75 用例 / 840 断言，4 负控 |
| 工具测试 | 259 项通过（[日志](tool-tests-current.log)） |
| 篡改面 | APK 只改了 `AndroidManifest.xml`、`classes.dex`、`classes2.dex`、`resources.arsc`、`assets/koreplay/{core.kpg,protection.json,protection.sig}`；media3 10 成员、UI 非 DEX 27 成员、655 个资源成员保持 |

### 拒收构建

`out/source-s1-5-20261212/release13-gate-rejected-1/`（16:37）：一次 fresh 构建在 `verify_search_scheduler_regression` 被拒，报 `Scheduler owner/method inventory differs`。留下的那次调度报告参考 DEX 是链内中间产物 `ed152bbd…`、候选 `64f6c568…`，与最终链（`da6da8b4…` → `5fffde9d…`）不一致。把调度报告与参考 DEX 对齐到本链后，17:56 重跑全量 PASS。该次目录的产物已回收，只保留拒收时的调度报告 [`failed-builds/gate-rejected-1-scheduler.json`](failed-builds/gate-rejected-1-scheduler.json) 与构建日志 [`failed-builds/final5-gate-rejected-1.log`](failed-builds/final5-gate-rejected-1.log)；未写 build record。

## 局限

- 静态 DEX、归档、签名与声明契约闸门；Android/ART 渲染与播放仍未执行，本批不声明设备验收。
- 调度器的 `advance` / `timeout` / `publishResult` 通路只被记录，不执行；真实协程调度器、OkGo、`JsLoader` 与网络均为替身。
- UI 的 `SearchUiState` / `TrendingState` / `SearchTask` 聚合与回填、搜索历史与偏好持久化仍属 S1-6 范围。
- 大字号/原始尺寸内嵌字幕问题仍挂起，本批无修改、无设备结论。

## 下一步

S1-6：搜索回调与 `json(...)`/`xml(...)` 解析链（Core `searchResult`/`quickSearchResult` 发布、`RefreshEvent`、UI `SearchUiState` 回填与历史/偏好持久化），按同一套「回放器 → 源码 → 差分 → 全量构建绑定」推进；E3 第二环境复现、S2/S3、P2-E 仍各自排期。
