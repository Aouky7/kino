# S1-6b：UI `SearchViewModel` 搜索历史持久化 seam 源码接管与全量构建绑定

2026-12-13。**状态：已完成（本节范围）。** T1 行为回放（10 用例 / 120 断言，4 组真实字节码负控全部检出）、T2 源码接管（`searchHistory`、`deleteHistoryItem`、`clearHistory` 三个方法由 Java 编译回填）、T3 差分（链内 pre-search-view UI DEX `76ff6356…` → 最终 UI `9141ffa4…`，变化限定 `SearchViewModel` 一个 owner）、T4 fresh release13 全量构建 `release13-final-7` PASS，签名封包与回读通过。

本批把 UI 侧搜索历史的三条通路换成可编辑源码：读取 Hawk 里的 `search_history`（缺省空表）、删除一条并把缩短后的列表经 `copy$default` 掩码 `0x7ff7f` 回填 `SearchUiState.history`、清空并经 `HistoryHelper.clearSearchHistory()` 落库后再回填空表。`SearchUiState` 类本身、调度方法、Compose 渲染与真实 Hawk 存储都不在本批。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SearchViewModel.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java>) | 8 个迁移方法：5 个调度方法（S1-5 已收尾）+ 本批 3 个历史方法 |
| [`ui_search_history_check.py`](<../../host/tests/ui_search_history_check.py>) | 行为回放 runner：裁切 `SearchViewModel` 与其状态 companion → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实 DEX 字节码；自带独立 Python 语义模型与 `mutate()` 负控 |
| [`ui_search_history_jvm/`](<../../host/tests/ui_search_history_jvm/>) | `HistoryHarness` + 24 个替身：`Hawk`、`HistoryHelper`、`MutableStateFlow`/`StateFlow`、`CollectionsKt__CollectionsKt`、`ViewModel`/`LiveData`、`Handler`/`Looper`、`Job`/协程、`OkGo`、`JsLoader` 等 |
| [`test_ui_search_history_check.py`](<../../tools/test_ui_search_history_check.py>) | 11 项 runner 单测（用例表、Python 模型自洽、`compare` 报错路径、4 组负控锚点、固定清单） |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | `SEARCH_VIEW_METHODS` 扩到 8 个；`compile_search_view` 用 javac + d8 汇回，编译 stub 不进 DEX |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`run_search_history_regression` / `verify_search_history_regression`，并把调度闸门的期望方法集拆成 `SEARCH_SCHEDULER_METHODS` |
| [actual-ui-search-history.json](actual-ui-search-history.json) | 本轮差分报告（reference/candidate 双回放、方法摘要、4 组负控） |

## T1 行为回放

reference 与 candidate 各自用独立 classloader 执行真实字节码，10 个用例、6 个观察字段（`returned`、`thrown`、`store`、`casAttempts`、`statePublished`、`changed`），合计 120 条断言，两侧观察序列完全一致：

| 用例 | 覆盖 |
| --- | --- |
| `empty-read` | Hawk 无 `search_history` 键 → 空表 |
| `read-three` | 读到 3 条关键词 |
| `delete-middle` | 删除中间项：CAS 1 次、发布缩短列表 |
| `delete-missing` | 删除不存在项：仍重写存储并发布，列表不变 |
| `read-after-delete` | 删除后重读一致 |
| `delete-cas-retry` | `compareAndSet` 前 2 次失败 → 3 次尝试后成功 |
| `clear` | 清空：调 `HistoryHelper.clearSearchHistory()`，发布空表 |
| `read-after-clear` | 清空后重读为空 |
| `delete-null-item` | `word.getClass()` 抛 `NullPointerException`，存储不变 |
| `read-wrong-store-type` | 存储值非列表 → `ClassCastException`，不发布 |

负控为真实字节码变异，4 组全部检出（差异用例见报告）：

| 负控 | 差异用例数 |
| --- | --- |
| `search-history-key` | 6（`delete-cas-retry`、`delete-middle`、`delete-missing`、`read-after-delete`、`read-three`、`read-wrong-store-type`） |
| `delete-history-mask` | 2（`delete-cas-retry`、`delete-middle`） |
| `clear-history-mask` | 1（`clear`） |
| `delete-null-check` | 1（`delete-null-item`） |

边界：只有这三个方法与 `SearchUiState.copy$default` 执行真实 DEX 字节码；Hawk、`HistoryHelper`、`CollectionsKt.emptyList`、`MutableStateFlow` 都是替身；不跑设备、ART、真实存储、协程调度器、网络或 Compose 渲染，类校验关闭（报告内 `deviceTestsExecuted`/`networkExecuted`/`pluginExecuted`/`dispatcherExecuted`/`androidArtExecuted` 均为 `false`）。

## T2 源码接管

| 检查 | 结果 |
| --- | --- |
| owner 集合 | 编译产物与参考一致（`SearchViewModel` 与 20 个 stub owner），无漏进 DEX 的类 |
| 方法清单 | 8 个迁移方法来自 Java 编译；`scheduleAdvance`、`cancelTask` 等其余成员保持冻结 smali |
| 编译期 stub | `SearchViewModel` 的 20 个 stub 排除在最终 DEX 之外（`compileStubExcludedFromDex=true`） |
| 磁盘/字节变化 | 只改 `SearchViewModel` 的 3 个方法体，类壳、字段、注解与 5 个调度方法保持不变 |

## T3 DEX 差分

链内 pre-search-view UI DEX（`76ff6356…`）对最终 UI `9141ffa4…`：

| 检查 | 结果 |
| --- | --- |
| 变化 owner | 1 个：`com/github/tvbox/osc/mobile/data/SearchViewModel` |
| 变化方法 | 3 个（本批历史方法） |
| 调度方法 | 5 个方法仍通过 75 用例 / 840 断言调度回放，行为与 S1-5 冻结契约一致 |
| 非目标 owner | 无变化（companion 与 `SearchUiState` 类文本一致） |

## T4 全量构建与绑定

fresh release13（宿主 + core + UI + MPV + Media3 + 封包 + 签名 + 回读）全部通过，记录见 [`release13-final-7-binding.json`](release13-final-7-binding.json)：

| 项 | 值 |
| --- | --- |
| APK | `02db9519e1e20c219e227bfced691761b7180bc22ebdbde4df9b908cf862bb41`（17,139,814 B） |
| core DEX | `56acdd6d10a39491f9c1bac5cf3b4a55362f616306774ca141db10ec8e8ed028`（512 类，未变化） |
| UI DEX | `9141ffa48a994792e612ac6e2ef15007b3fe18c843d44fa614c5c9b92f505970`（8,867 类，变化 1 类） |
| ui 插件 | `30929feb306f6d338943b206dbe362409528727bc79798a571ffc2ad60662c0c`（1.0.27） |
| media3 插件 | `a01a9a32f1249191dca03f8645ebf04e59fd06cfe244a1b0a3a13ae6d5e7c7b3`（1.0.7） |
| mpv 插件 | `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`（1.0.9，容器未变） |
| 签名 | APK Signature Scheme v2 + v3（`apksigner verify` 独立复核通过），签名者 `dc00781f…` |
| 对齐 | `zipalign -c -p 4` 通过 |

门禁：

| 门 | 结果 |
| --- | --- |
| 宿主九套回归 | PASS，651 用例 / 3858 断言 |
| Core 收藏 | PASS，70 用例 / 104 步，5 负控 |
| Core 历史 | PASS，41 用例 / 792 断言，6 负控 |
| SourceBean | PASS，62 用例，6 负控 |
| Core 搜索 | PASS，51 用例 / 222 断言，12 负控 |
| 源配置 | PASS，23 项行为检查，5 负控 |
| UI 可见源 | PASS，3 用例 / 24 项检查，1 负控 |
| UI 搜索调度 | PASS，75 用例 / 840 断言，4 负控 |
| **UI 搜索历史** | **PASS，10 用例 / 120 断言，4 负控** |
| 工具测试 | `unittest discover` 合计 **278 项**（新增 `test_ui_search_history_check.py` 11 项、`SearchHistoryGateTests` 2 项），见 [日志](tool-tests-current.log) |
| 篡改面 | core DEX 与上批一致；UI DEX 只改 1 个 owner 的 3 个方法；APK 侧改动成员与 S1-5 同集合 |

## 局限

- 静态 DEX、归档、签名与声明契约闸门；Android/ART 装载、真实 Hawk/SharedPreferences 存储、Compose 渲染都未执行，本批不声明设备验收。
- `SearchUiState` 聚合回填（`copy$default` 的参数语义之外的整体聚合）仍是冻结 DEX，没有本批源码。
- 偏好持久化只覆盖 `search_history` 这一个键；`api_line_list` 由源配置 seam 单独负责，其余偏好项未接管。
- 大字号/原始尺寸内嵌字幕问题仍挂起，本批无修改、无设备结论。

## 下一步

S1-6 收尾：`SearchUiState` 聚合回填；随后 S2/S3、E3 第二环境复现与 P2-E 各自排期。
