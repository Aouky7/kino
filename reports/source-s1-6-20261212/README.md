# S1-6：Core 搜索回调与 `json(...)`/`xml(...)` 解析链源码接管与全量构建绑定

2026-12-12。**状态：已完成。** T1 行为回放（4 owner / 17 方法 / 51 用例 / 222 断言，12 组真实字节码负控全部检出）、T2 源码接管（`SourceViewModel` 与 3 个回调 owner 的 17 个方法体由 Java 编译回填，其中 2 个与冻结 smali 字节一致，其余 15 个为目标改动）、T3 差分（链内 pre-search core DEX → 最终 core `56acdd6d…`，变化限定在 4 个 owner / 15 个方法，保留 96 个方法）、T4 fresh release13 全量构建 `release13-final-6` PASS 并完成签名封包与回读。

本批只把 Core 的搜索回调与解析通路换成可编辑源码：`getSearch`、`getDetailFallbackSearch` 的请求/响应分支，`json(...)`、`xml(...)` 的解析链，`absXml` 溯源赋值，`tryMinifyJson`、`postSearchResult`、`postEmptySearchResult` 的结果发布，以及 `$17`、`$18`、`$18$1` 三个回调类的响应/`run()` 体。UI 侧 `SearchUiState` 聚合回填、搜索历史与偏好持久化不在本批；真实网络、Android/ART、插件与 Compose 渲染均未执行。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SourceViewModel.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel.java>) | 10 个迁移方法实现（308 行）+ 6 个仅编译声明 |
| [`SourceViewModel$17.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$17.java>) / [`$18.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$18.java>) / [`$18$1.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$18$1.java>) | 回调 owner 的 `convertResponse` / `onSuccess` / `onError` / `run()` 体（64 + 54 + 45 行） |
| [`SourceViewModelShape.java`](<../../core-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModelShape.java>) | 编译期 owner 形状校验（字段类型、修饰符、方法签名） |
| [`core_search_check.py`](<../../host/tests/core_search_check.py>) | 行为回放 runner：裁切 owner 子集 → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实 DEX 字节码 |
| [`core_search_jvm/`](<../../host/tests/core_search_jvm/>) | `SearchHarness` + 替身：OkGo/OkHttp 请求与响应、`ApiConfig`、`MutableLiveData`/`Handler`、`EventBus`/`RefreshEvent`、`Spider`、`LOG` |
| [`core_search_contract.py`](<../../host/tests/core_search_contract.py>) | owner/方法清单与契约检查（迁移集合、声明集合、保留集合） |
| [`test_core_search_check.py`](<../../tools/test_core_search_check.py>) | 19 项 runner 单测（用例构造、观察归一、负控锚点） |
| [`test_core_search_contract.py`](<../../tools/test_core_search_contract.py>) | 4 项契约单测 |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | T2 `compile_search` / `stage_search`：javac 三段编译（model classpath、owner shape、stub）→ d8 → 反汇编 → 只拼接 17 个方法体 |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`sourceSearchCore` 绑定 + `run_search_regression` / `verify_search_regression` |
| [t1-replay.json](t1-replay.json) / [t3-negative-controls.json](t3-negative-controls.json) / [t3-search-baseline.json](t3-search-baseline.json) | 阶段回放、12 组负控、链内差分基线 |

迁移方法固定为 17 个，分布在 4 个 owner：

- `SourceViewModel`（10）：`getSearch`、`getDetailFallbackSearch`、`json(3)`、`json(4)`、`xml(3)`、`xml(4)`、`absXml`、`tryMinifyJson`、`postSearchResult`、`postEmptySearchResult`
- `SourceViewModel$17`（3）：`convertResponse`、`onSuccess`、`onError`
- `SourceViewModel$18`（1）：`run()`
- `SourceViewModel$18$1`（3）：`convertResponse`、`onSuccess`、`onError`

`<init>`、`<clinit>`、`safe`、`trace`、`checkPush`、`checkThunder`、`summarizeXml`、`getFixUrlDirect` 只做编译声明；编译器 stub 共 36 个（Android、Lifecycle、CatVod、Gson、OkGo、okhttp/okio、XStream、EventBus、`SourceViewModel$27/$28`），全部排除在最终 DEX 之外。

## T1 行为回放结果

reference 与 candidate 分别用独立 classloader 执行真实字节码，51 个用例、222 条断言一致（[actual-search-regression.json](actual-search-regression.json)）：

| 组 | 用例数 | 覆盖 |
| --- | --- | --- |
| lookup | 4 | 缺源、空 key、缺 search/quick 通道 |
| type1 | 11 | JSON 搜索请求：search/quick/own-target/fallback 两条入口、null body、空 body、坏 JSON、空列表、缺列表、HTTP 错误 |
| type0 | 3 | XML 源：全限定根、rss 根、坏 XML |
| type3 | 4 | Spider 搜索：正常、null、空、抛异常 |
| type4 | 3 | 详情扩展搜索：带 extend、空 extend、请求失败 |
| type9 | 1 | 未知类型 |
| parse | 18 | `json`/`xml` 四参与三参通道、坏 JSON/坏 XML、空 body、空 token、`AbsXml` URL 切分、空视频列表、`tryMinifyJson` 正常/坏输入 |
| post | 7 | `postSearchResult` 三条通道、`postEmptySearchResult` 四条通道（含 quick 双发布） |

观察维度固定为事件序列（`apiConfig.getSource`、`body.string`、`postValue`、`handler.post`、`setValue`、`eventBus.post:RefreshEvent`）、请求序列（URL、`wd`/`ac`/`quick`/`extend` 参数、tag、execute）与结果结构（`sourceKey`、`searchToken`、`movie` 是否为 null、视频数）。

负控为真实字节码变异，12 组全部检出：

| 负控 | 差异用例数 |
| --- | --- |
| `search-no-source-guard` | 25 |
| `json-search-channel-branch` | 16 |
| `search-wd-parameter-renamed` | 14 |
| `post-empty-search-channel` | 14 |
| `search-detail-flag-dropped` | 11 |
| `post-result-fallback-direct` | 6 |
| `search-empty-result-channel` | 4 |
| `dispatch-quick-flag` | 3 |
| `json-static-token` / `absxml-split-limit` / `minify-fallback-value` / `success-xml-uses-json` | 1 / 1 / 1 / 1 |

边界：只有这 17 个方法执行真实 DEX 字节码；Android、OkGo/OkHttp、LiveData、Handler、EventBus、`RefreshEvent`、`Spider` 与 `LOG` 都是替身；Gson 与 XStream 用发放 APK `classes2.dex` 转换出的真实副本（715 个库类），不替换成第三方 jar（报告内 `deviceTestsExecuted`/`networkExecuted`/`pluginExecuted` 均为 `false`）。

## T2 源码接管

| 检查 | 结果 |
| --- | --- |
| owner 集合 | 编译产物与参考完全一致（4 个 owner，无 stub/嵌套/无关类漏进 DEX） |
| 方法清单 | 17 个迁移方法来自 Java 编译；8 个声明方法 + 17 个迁移方法外的成员保持冻结 smali 文本 |
| 字段与类壳 | 字段类型/修饰符/顺序与参考一致；注解与类壳未被改写 |
| 编译期 stub | 36 个 stub 排除在最终 DEX 之外（`compileStubExcludedFromDex=true`） |
| 与参考的字节一致 | `getDetailFallbackSearch`、`postSearchResult` 编译结果与冻结 smali 字节完全相同，说明源码复现了原语义 |

## T3 DEX 差分

链内 pre-search core DEX（S1-4b/S1-6 前的冻结切片，构建后回收）对最终 core `56acdd6d…`（[t3-search-baseline.json](t3-search-baseline.json)）：

| 检查 | 结果 |
| --- | --- |
| 比对类数 | 512（既有类全量比对） |
| 变化 owner | 4 个：`SourceViewModel`、`$17`、`$18`、`$18$1` |
| 变化方法 | 15 个（迁移 17 个中 2 个与参考字节一致） |
| 保留方法 | 96 个 |
| 类壳/字段/注解 | 全部保留 |
| owner 集合 | 与参考相等 |
| DEX 事实 | `symbolsEqual` / `referencesEqual` / `budgetEqual`（types 1195、protos 1533、fields 5153、methods 4426、classes 512） |

## T4 全量构建与绑定

fresh release13（宿主 + core + UI + MPV + Media3 + 封包 + 签名 + 回读）全部通过，记录见 [`release13-final-6-binding.json`](release13-final-6-binding.json)：

| 项 | 值 |
| --- | --- |
| APK | `cfe7e4e9a275be7bc5d4f7464730e946ce8270abf087208676538a1b016853fc`（17,139,814 B） |
| core DEX | `56acdd6d10a39491f9c1bac5cf3b4a55362f616306774ca141db10ec8e8ed028`（512 类，变化 10 类） |
| UI DEX | `c7074f0fcdd0493901a7a290e160fe6b48d10e7716d1a68c42cd8ac01ea9d2ba`（8,867 类） |
| ui 插件 | `399fe9720dd0b5ee09b6d1f5b7643044c94fff76b255c7de4093b8e011f2ba3b`（1.0.27） |
| media3 插件 | `5ef7877d13ca35f2faa9483ef9ef452af1512956ba133fad988ad664cf644632`（1.0.7） |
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
| **Core 搜索** | **PASS，51 用例 / 222 断言，12 负控** |
| 源配置 | PASS，23 项行为检查，5 负控 |
| UI 可见源 | PASS，3 用例 / 24 项检查，1 负控 |
| UI 搜索调度 | PASS，75 用例 / 840 断言，4 负控 |
| 工具测试 | 18 个文件全部通过，`unittest discover` 合计 **265 项**（新增 `test_core_search_check.py` 19 项、`test_core_search_contract.py` 4 项），见 [日志](tool-tests-current.log) |
| 篡改面 | core DEX 只改 4 个搜索 owner；APK 侧改动成员与 S1-5 同集合（`AndroidManifest.xml`、两个 DEX、`resources.arsc`、`assets/koreplay/{core.kpg,protection.json,protection.sig}`） |

### 拒收构建

`out/source-s1-6-20261212-rejected-1/`（22:0x 首次 fresh 构建）：在 `release13-core-regression` 被拒，报 `ValueError: Non-search method changed: absXml(Lcom/github/tvbox/osc/bean/AbsXml;Ljava/lang/String;Ljava/lang/String;)V`。原因是闸门的基线分类把 `absXml` 当成“非搜索方法”，而 `stage_search` 已按迁移集合拼接了它。

核对结果：该次构建留下的 core DEX 与最终 core DEX 反汇编逐文件比较 `diff -rq` 为 0 差异，即拒收不是产物内容问题，而是闸门期望清单漏了一项。把 `absXml` 补进 `SEARCH_METHODS` 后 22:5x 重跑全量 PASS。该次目录产物已回收，只保留拒收报告 [`failed-builds/gate-rejected-1-core-regression.json`](failed-builds/gate-rejected-1-core-regression.json) 与构建日志 [`failed-builds/final6-gate-rejected-1.log`](failed-builds/final6-gate-rejected-1.log)；未写 build record。

## 局限

- 静态 DEX、归档、签名与声明契约闸门；Android/ART 装载与渲染、真实网络、插件 Provider、协程调度器与 Compose 渲染都未执行，本批不声明设备验收。
- 解析链只用发放 APK 内的 Gson/XStream 真实副本与夹具 body 验证，未接真实站点响应；`Spider` 搜索用替身，不跑插件内爬虫。
- `checkPush` / `checkThunder` 仍是冻结 smali，只有声明参与编译校验，未被本批源码接管。
- UI 的 `SearchUiState` 聚合回填、搜索历史与偏好持久化仍属 S1-6 后半段。
- 大字号/原始尺寸内嵌字幕问题仍挂起，本批无修改、无设备结论。

## 下一步

S1-6 后半段：UI `SearchUiState` 聚合回填与搜索历史/偏好持久化（按同一套「回放器 → 源码 → 差分 → 全量构建绑定」推进）；随后 S2/S3、E3 第二环境复现与 P2-E 各自排期。
