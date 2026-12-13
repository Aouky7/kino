# S1-4b：Core 搜索 seam 契约、行为回放与源码接管

2026-12-11。**状态：已完成。** T1 结构契约与行为回放、T2 源码接管（`getSearch` 已由 Java 编译后拼接，`getDetailFallbackSearch` 编译结果与 reference 逐字节一致）、T3 探针 DEX 差分与负控均通过；T4 fresh release13 全量构建 `release13-final-4` PASS，最终 core/UI DEX、APK 与 runner 哈希已绑定见「T4」一节。

T1 不改 `SourceViewModel`，只交付三件独立输入：闭包盘点脚本、结构契约 runner、行为回放 runner，把「搜索 seam 到底依赖什么、哪些东西一旦变了就算契约破坏、每个分支实际发出什么请求和结果」固定下来，供 T2 的源码实现与 T3 的 DEX 差分直接对照。T2 起才引入生产源码输入。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`core_search_closure.py`](<../../host/tests/core_search_closure.py>) | 从 reference smali 出发，按 invoke 关系做传递闭包；输出方法、owner、外部依赖与字符串常量 |
| [`core_search_contract.py`](<../../host/tests/core_search_contract.py>) | 对比 reference/candidate：根方法签名、闭包方法集、外部依赖面、请求字面量、方法体哈希；支持负控 |
| [`core_search_check.py`](<../../host/tests/core_search_check.py>) | 行为回放：反汇编 → 重装 → dex2jar → 帧修复，把真实字节码装进隔离 JVM，用 26 个用例驱动两个搜索入口 |
| [`core_search_jvm/`](<../../host/tests/core_search_jvm/>) | `SearchHarness` 驱动 + 32 个 test-only 替身：`ApiConfig`/`Spider`/OkGo/OkHttp/LiveData/Handler/EventBus/`RefreshEvent`/`LOG`/`TextUtils`/`Base64`/`org.json` |
| [`test_core_search_contract.py`](<../../tools/test_core_search_contract.py>) | 4 项结构契约单测 |
| [`test_core_search_check.py`](<../../tools/test_core_search_check.py>) | 19 项回放 runner 单测（用例清单、请求字段、期望模型、观察归一、负控锚点） |
| [`SourceViewModel.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel.java>) | T2 生产源码输入：两个搜索方法的实现 + 编译期 ABI 声明 |
| [`compile-stubs/`](<../../core-src/compile-stubs/>) | T2 编译期替身：`MutableLiveData`、`ViewModel`、`Spider`、`ApiConfig`、`AbsXml`、OkGo 与两个 joint stub |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `compile_search` 三级编译 + 方法体拼接 + owner 集合校验 |
| [`test_patch_core13.py`](<../../tools/test_patch_core13.py>) | 搜索拼接 12 项单测（输入集合、编译顺序、class 集合、拼接边界） |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 门禁：`searchBaseline`/`searchSource`/`run_search_regression` 三段校验 |

根方法固定为：

- `SourceViewModel.getSearch(String,String,String,MutableLiveData,String)V`
- `SourceViewModel.getDetailFallbackSearch(String,String,String)V`

## 闭包结果（release13-final-2 reference smali）

| 指标 | 值 |
| --- | --- |
| 闭包方法数 | 66 |
| 闭包内 owner | 23（全部位于 core DEX） |
| 外部依赖 owner | 52 |
| 请求相关字面量 | `wd`、`ac`、`detail`、`search`、`method=searchContent wd=`、` quick=false requestTag=` |

外部依赖按性质分组（完整清单见 [`search-closure.json`](<search-closure.json>)）：

- **配置与源**：`ApiConfig.get()/getSource()/getCSP()`、`SourceBean`（已在 DEX 内）、`Hawk.get`
- **网络**：`OkGo.get()`、`Request.params()/tag()/execute()`、`AbsCallback`
- **解析**：`Gson`、`JsonParser`、`JsonElement/JsonObject/JsonArray`、`TypeToken`、`Base64`、`URLDecoder`、`DateFormat`
- **并发与生命周期**：`MutableLiveData.postValue`、`Handler.post`、`Executor.execute`、`ExecutorService.submit`、`CopyOnWriteArrayList`、`ThreadLocal`
- **事件与日志**：`EventBus.post`、`RefreshEvent`、`Log`、`DiagnosticLogger`
- **下载器**：`Thunder`、`XLTaskHelper`（经 `getFixUrlDirect` 与 ext 处理进入闭包，回放时必须给替身，不能真连）
- **平台**：`TextUtils`、`SharedPreferences`、`Context.getCacheDir`、`App.getInstance`

## 结构契约结果

reference 对 candidate（同为 release13-final-2 构建产物）：

| 检查 | 结果 |
| --- | --- |
| 根方法存在且签名一致 | PASS |
| 闭包方法集一致 | PASS（66/66） |
| owner 集合一致 | PASS（23/23） |
| 外部依赖面一致 | PASS（52 个 owner，未丢成员） |
| 请求字面量保留 | PASS |
| 方法体哈希 | 5 处不同，全部在 `Lcom/github/tvbox/osc/bean/SourceBean;`（`getApi`/`getKey`/`getName`/`getType`/`safeString`），即 S1-3 已接管的源码 owner；非白名单 owner 无差异 |
| 负控：删掉 `const-string "ac"` | 检出，报 `candidate lost request literals: ['ac']` 与 `changed non-migrated bodies: getSearch` |

机器结果见 [`search-contract.json`](<search-contract.json>)。

## 行为回放结果

真实字节码执行，其余全部替身。core 510 个 class、库 715 个 class（Gson/XStream 取自已发行 APK 的 `classes2.dex`，非替换第三方 jar）。

| 指标 | 值 |
| --- | --- |
| 用例数 | 26（source lookup、type 0/1/3/4/9、请求通道、空/null/malformed body、HTTP error、Spider 抛错、ext 空值） |
| 断言数 | 104（每个用例 3 个字段 + 1 条 reference/candidate 差分） |
| 结果 | PASS |
| reference DEX | `2241016d…8bced`（冻结 core DEX） |
| candidate DEX | 与 reference 同文件（本批无源码迁移） |
| 依赖 APK | `9828a8c5…f89e5` |

回放确认的 seam 行为（全部来自字节码，不是推断）：

- 缺源 / 空 key / 未知 type（2、5～9）→ `postEmptySearchResult`：AbsXml 带 `sourceKey`+`searchToken`、`movie` 为 null。
- 结果通道按目标 LiveData 分流：`searchResult` → `EventBus.post(RefreshEvent(6, xml))` 且不写 LiveData；`quickSearchResult` → `postValue` + `RefreshEvent(7)`；`detailFallbackSearchResult` → 主线程 `Handler.post` + `setValue`；其他目标 → `postValue`。
- type 0/1 请求：`params("wd", word)`，type 1 追加 `params("ac","detail")`，type 0 追加的是 `params(null,null)`（发行字节码原样如此），`tag(requestTag)`。
- type 4 走 `httpPrepareThreadPool` 异步，参数为 `wd`、`ac=detail`、`quick=false`，ext 非空时追加 `extend`。
- type 3 调 `spider.searchContent(word, false)`；结果为空、为 null 或抛异常时都回落到空 body 的 `json(...)`。
- `body()==null` 时 `convertResponse` 抛 `IllegalStateException("网络请求错误")`，OkGo 因此走 `onError` → 空结果，不会进入解析。
- 空 body 与 malformed JSON 在 `json(...)` 的 catch 里：三个搜索通道得到空 AbsXml，其他目标 `postValue(null)`。
- 解析成功时 `movie` 一定非 null；`list` 缺失或为空是 0 条视频，不是失败。
- 每次成功解析会再取一次 `ApiConfig.getSource(key)` 用于 trace，日志事件（含耗时）不计入契约。

机器结果见 [`search-behavior.json`](<search-behavior.json>)。

## 真实字节码负控

在 reference DEX 上单 owner 重装 4 个变异，每个都必须在回放中产生差异：

| 变异 | 检出 | 差异用例数 |
| --- | --- | --- |
| `search-no-source-guard`（`if-nez` → `if-eqz`） | 是 | 25 |
| `search-wd-parameter-renamed`（`"wd"` → `"word"`） | 是 | 14 |
| `search-detail-flag-dropped`（type 1 的 `"detail"` → `"detail2"`） | 是 | 11 |
| `search-empty-result-channel`（空结果 `RefreshEvent(6)` → `(7)`） | 是 | 1 |

## T2：源码接管

新增生产源码输入 [`SourceViewModel.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel.java>)（92 行）。它只提供两个迁移方法的生产实现，其余成员是 `throw new AssertionError("compile-only")` 的编译期声明，用途是让 javac 按发行类的真实 ABI 校验这两个方法体。

`patch_core13.py` 的 `compile_search` 分三级编译，产物集合逐个校验后只取 owner class：

1. `SourceBean` → `search-model.jar`（搜索分支要用 `getType()`/`getApi()`/`getCSP` 等模型访问器）；
2. `SEARCH_STUBS`（`MutableLiveData`、`ViewModel`、`Spider`、`ApiConfig`、`AbsXml`、OkGo `OkGo`/`Callback`/`GetRequest`/`Request`）→ `search-stubs.jar`；
3. owner + 两个 joint stub（`SourceViewModel$17.java`、`SourceViewModel$18.java`）→ `search-joint.jar`，编译后断言只产出这三份 class。

随后 `d8` 生成 `search-source-dex`，从 reference smali 中摘出 `SEARCH_METHODS` 两个方法体替换，其余 98 个方法、字段、注解与类壳保持原样。

拼接后的结构事实（探针构建 `/tmp/rev-kore-core13-probe-1`，`out/search-baseline.json`）：

| 检查 | 结果 |
| --- | --- |
| 变更 owner | 仅 `com/github/tvbox/osc/viewmodel/SourceViewModel.smali` |
| 变更方法 | 仅 `getSearch(String,String,String,MutableLiveData,String)V` |
| `getDetailFallbackSearch` | 编译结果与 reference 逐字节一致（`migratedMethodsIdenticalToReference`） |
| 保留方法数 | 98 |
| 类壳/注解/字段保留 | PASS |
| owner 集合一致 | PASS（510 class） |
| DEX 事实 | symbols/references/budget 全等（types 1195、protos 1533、fields 5153、methods 4426、classes 512） |

`build_release13.py` 对这两份报告设了硬门禁：`searchBaseline` 必须只改这一个 owner、方法集合必须正好是 `SEARCH_METHODS`、`preservedMethodCount == 98`、三项 `dexFacts` 全为 true；`searchSource` 必须 `completeSourceOwners == [SEARCH_OWNER]`、`partialSourceOwner`、`compileOnlyStubsExcluded`、`missingReferences == []`。

## T3：探针 DEX 差分与门禁接线

探针构建 `classes.dex` 为 `c429a7481d323bde…`（`t3-reports/rev-kore-search-t3-final-report.json` 为 T3 收尾时那份差分报告；构建结束后 /tmp 工作目录已按空间纪律清理），reference 为冻结的 S1-0 core `2241016d0f1f30e6…`。用同一批 26 用例/104 断言分别装进隔离 JVM 回放：

| 报告 | 用途 | 结果 |
| --- | --- | --- |
| [`t3-1-report.json`](<t3-reports/rev-kore-search-t3-1-report.json>) | reference vs 探针 candidate 差分 | PASS，26/26 用例，104 断言 |
| [`t3-neg-report.json`](<t3-reports/rev-kore-search-t3-neg-report.json>) | 4 个字节码变异负控 | PASS，全部检出 |

负控在 candidate 上重放的检出数与 T1 在 reference 上一致：`search-no-source-guard` 25、`search-wd-parameter-renamed` 14、`search-detail-flag-dropped` 11、`search-empty-result-channel` 1。

`build_release13.py` 的 `run_search_regression` 把该 runner 接进门禁：候选必须与最终 APK 消费的 core 字节相同（`sha(candidate) == sha(core)`），reference 必须等于 `S1_BASELINE_SHA`，用例数/断言数固定 26/104，且 `deviceTestsExecuted`、`networkExecuted`、`pluginExecuted` 全为 false；任一不满足即构建失败。工作目录用 `/tmp/rev-kore-search-final-*`，结束后整目录复制到 `out/…/search-regression-evidence/`。

## 门禁自检：首个 fresh 构建被拒

第一次 fresh 全量构建在 core13 阶段通过拼接与回读，但被 `verify_core_source` 拦下：`Core search baseline delta differs from the frozen contract`。产物目录保留为 `out/source-s1-4b-20261211/release13-gate-rejected-1`。

原因是门禁常量写错形式：`SEARCH_OWNER` 是 DEX 描述符 `Lcom/github/tvbox/osc/viewmodel/SourceViewModel;`，而 `searchBaseline.changedOwners` 报的是 Smali 路径 `com/github/tvbox/osc/viewmodel/SourceViewModel.smali`；两者比较必然不等，报告本身是 PASS。

修法与防回归：

- `build_release13.py` 新增 `SEARCH_SMALI_OWNER = patch_core13.SEARCH_OWNER`，基线比较改用该形式，描述符形式只用于 `searchSource` 的 `completeSourceOwners` / `compilation.owners`。
- `verify_core_source` 返回值补 `searchOwners` / `searchMethods` / `searchBaseline` / `searchSource`，便于记录与断言。
- `test_build_history_release` 新增 `test_search_baseline_and_source_owner_form_drift_fail`：覆盖描述符形式 owner、空 owner、多一个方法、丢一个迁移方法、`preservedMethodCount=97`、`symbolsEqual=false`、`completeSourceOwners` 用 Smali 形式共 7 种漂移，全部必须被拒。

该负向用例证明门禁确实能区分「拼接没发生」与「拼接发生了但报告形式不对」，不是靠人工核对。

## T4：fresh release13 全量构建与最终绑定

`out/source-s1-4b-20261211/release13-final-4` 是本批唯一有效交付。全部阶段 PASS：input-preparation、host13、core13、ui13，以及 `actual-` 前缀的 dex/core/history/sourcebean/search/sourceline/ui-source-visibility 七份回归。

| 产物 | 值 |
| --- | --- |
| APK | `17,139,814` 字节，sha256 `f373e0be…b904c` |
| 签名 | v2+v3 校验通过；signer `dc00781f…579d`；zipalign 通过；产物内无私钥材料 |
| core DEX | `9fde403c…75aca`，`821,928` 字节，483→512 class（变更 7 个 class） |
| UI DEX | `5d202c5e…7bea2b` |
| 封包内 DEX | primary `e6cc9d8c…`、secondary `d9fa79b1…`、core `9fde403c…`、ui `5d202c5e…` |
| 插件 | ui 1.0.27 `3a88cb52…`、media3 1.0.7 `54588073…`、mpv 1.0.9 `853eb507…` |
| 版本 | host build.13 / 1.6.0 (10010)、ui 1.0.27、media3 1.0.7、mpv 1.0.9 |

搜索专项绑定（`reports/actual-search-regression.json` + `search-regression-evidence/rev-kore-search-final-mdacs_0e`）：

- reference 仍是冻结的 S1-0 core `2241016d…8bced`；candidate 是本次构建的 core `9fde403c…75aca`，且断言 `sha(candidate) == sha(packaged core)` 成立。
- 26 用例 / 104 断言 PASS；`deviceTestsExecuted`、`networkExecuted`、`pluginExecuted` 全为 false。
- 证据目录含 candidate fixtures/results、core/harness/libraries/frame class 集、四组变异目录与 26 份阶段日志。
- runner 哈希：`core_search_check.py` `440622a4…`、`core_search_contract.py` `82ee1c64…`、`core_search_closure.py` `407a3715…`。

当前工作树工具测试 242 项 PASS（[日志](<tool-tests-current.log>)），含 T4 门禁漂移负向用例。

本批 4 次失败尝试（`release13-final-1` core 回归、`release13-final-2` core 回归、`release13-final-3` history 回归、`release13-gate-rejected-1` 搜索基线门禁）的产物目录已按空间纪律回收，`build-record.json` 各自归档在 [`failed-builds/`](<failed-builds/>)，只作过程记录，不进入任何绑定。

机器结果见 [`release13-final-4-binding.json`](<release13-final-4-binding.json>)。

## 未执行与边界

- 真实 HTTP、真实 Spider 插件、Android/ART、设备与网络、协程调度、Compose 渲染均未执行；替身成功不补写这些结果。
- 回放的是 core DEX 的 `getSearch`/`getDetailFallbackSearch`，UI `SearchViewModel` 调度与聚合属于 S1-5。
- 帧修复与库转换：core jar 用 `interface-static`，库 jar 用 `interface-static8`（Gson/XStream 的接口含静态成员），两处都不能省，否则 JVM 会以 `IncompatibleClassChangeError` 拒绝加载。
- `SourceViewModel$17`/`$18` 仍是编译期 stub，运行期使用 DEX 内原有 class；这两个 callback 的源码化不在本批范围。

## 下一步

1. **S1-5**：UI `SearchViewModel` 调度与聚合（`SearchTask`/批次/超时/`publishResult`）。
2. **S1-6**：`SourceViewModel$17`/`$18` 回调与 `json(...)`/`xml(...)` 解析链源码化。
