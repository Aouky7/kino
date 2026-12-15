# S1-9：`SearchUiState` 类本体源码接管

2026-12-14。**状态：已完成（本节范围）。** T1 行为回放（50 用例 / 200 断言，9 组真实字节码负控全部检出）、T2 源码接管（3 个 owner 的 20 个字段与 26 个方法由 Java 编译回填，`<clinit>`、默认参数桥与 `copy$default` 三个合成成员保持冻结）、T3 差分（S1-8 链内 UI DEX `065fdfea…` → 最终 UI `50fb7444…`，变化限定 `SearchUiState` 一个 owner）、T4 全量构建与绑定（release13-s1-9d 一次通过，APK `06516958…`，签名 v2/v3 + zipalign 读回）

`SearchUiState` 是搜索闭环里最后一块固定实现：19 个只读属性、全属性构造器、`copy` / `equals` / `hashCode` / `toString`、`getHasKeyword`、`entryOf` 与 19 个 getter。此前 S1-4b 到 S1-8 把 Core 搜索 seam 与 UI 侧的调度、历史、聚合、偏好都换成了可编辑源码，但每次改动状态都要经过这个冻结类；本批把它换成源码，同时保持发放字节码的反射面与调用约定不变。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`SearchUiState.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java>) | 26 个迁移方法：`<init>`、`copy`、`equals`（[:219](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java#L219>)）、`hashCode`（[:285](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java#L285>)）、`toString`（[:308](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java#L308>)）、`getHasKeyword`（[:187](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java#L187>)）、`entryOf` 与 19 个 getter |
| [`TrendingState.java`](<../../ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/TrendingState.java>)、[`SourceSearchEntry.java`](<../../ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SourceSearchEntry.java>)、[`VodItem.java`](<../../ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/VodItem.java>) | 编译 stub（不进 DEX）：`entryOf` 的返回类型与构造入参 |
| [`ui_search_state_check.py`](<../../host/tests/ui_search_state_check.py>) | 行为回放 runner：裁切 `SearchUiState`、`TrendingState`、`SourceSearchEntry` 三个 owner → 重装 → dex2jar → 帧修复，在隔离 JVM 里执行真实 DEX 字节码；自带独立 Python 语义模型与 9 个 `mutate()` 定点变异 |
| [`StateHarness.java`](<../../host/tests/ui_search_state_jvm/StateHarness.java>) | 隔离 JVM 内的探针：50 个用例的构造、取值、`copy`/`equals`/`hashCode`/`toString` 调用与异常捕获 |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | `compile_search_ui_state`：三段 javac（源码 + stub → class → d8 → smali）只拼接 26 个方法体；`UI_STATE_FROZEN` 显式列出三个不动成员 |
| [`build_release13.py`](<../../tools/build_release13.py>) | T4 闸门：`run_search_ui_state_regression` / `verify_search_ui_state_regression` |
| [actual-ui-search-state.json](actual-ui-search-state.json) | 本轮差分报告（reference/candidate 双回放、50 步观察、9 组负控） |
| [release13-s1-9d-binding.json](release13-s1-9d-binding.json) | 本次全量构建的绑定摘要（DEX/APK/插件哈希、门禁结果、限制） |

## T1 行为回放

reference（S1-8 链内 UI DEX `065fdfea…`）与 candidate（最终 UI DEX `50fb7444…`）各自用独立 classloader 执行真实字节码。50 个用例各产一个观察步，每步核对 `returned`、`thrown` 两个字段，两侧合计 200 条断言，观察序列完全一致：

| 组 | 用例 |
| --- | --- |
| 19 个 getter + 身份 | `getter-input` … `getter-only-default-source`、`getter-identity`（20 步，含 `trendingViewMode` / `trendingCat` / `trendingGroupKey` / `trendingSwitching`） |
| `getHasKeyword` | 非空、空串、纯空白三种输入 |
| `entryOf` | 命中、未命中、空键（NPE） |
| 构造器空值 | 10 个可空槽位各传 null 先抛 NPE：`input` / `keyword` / `tabs` / `results` / `aggregated` / `history` / `trendingGroupKey` / `trending` / `suggestions` / `blockedSources` |
| `copy` | 单字段改动、19 个槽位逐位保真（`copy-field-fidelity` 19 步）、10 个空字段先抛 NPE、内容相同 |
| `equals` | 自反、同内容、17 个字段各自不同（`equals-field-set`）、`keyword` 差异、`input` 差异、null 与异类、`copy` 后相等 |
| `hashCode` / `toString` | 空心实例、相等实例同值、带键 map 的贡献、`SearchUiState(input=…, keyword=…, …)` 全文 |

Python 侧模型独立实现同一语义（原始类型 `hashCode`、`Map`/`Set`/`List` 的 Java 集合哈希、`toString` 拼接顺序），先自检 reference（模型与真实字节码一致），再比对 candidate。

9 组负控都是对 candidate 切片做的真实字节码变异，回放全部检出：

| 断言 | 变异 |
| --- | --- |
| G1 每个字段都被 `equals` 读到 | `equals-history-field-swapped`：`history` 引用改成 `aggregated` |
| G2 每个 getter 读自己的字段 | `input-getter-field-swapped`、`trending-getter-field-swapped` |
| G3 `copy` 逐字段搬运 | `copy-aggregated-field-swapped`：把喂给 `aggregated` 构造槽的参数加载改成 `history` |
| G4 `hashCode` 的乘子与 map 贡献 | `hash-multiplier-changed`（`0x1f`→`0x20`）、`hash-results-field-swapped`（`Map.hashCode`→`Map.size`） |
| G5 条件跳转方向 | `has-keyword-inverted`（`if-*` 全族互换） |
| G6 `toString` 文案 | `to-string-separator-renamed`（`", keyword="`→`", keywordX="`） |
| G7 `equals` 的输入字段 | `equals-input-field-swapped` |

未覆盖项如实保留：设备、ART、Compose 渲染、真实存储与调度器、网络与插件爬虫均未执行；`StateHarness` 的 `record()` 仍把非 `String`/`Number`/`Boolean` 返回值折成字符串，集合内容靠 19 步逐位保真与 `toString` 全文间接核对。

## T2 源码接管

`SearchUiState` 的 26 个方法由 [`SearchUiState.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java>) 编译回填，三个成员保持发放字节码：

| 冻结成员 | 原因 |
| --- | --- |
| `<clinit>()V` | Kotlin 空静态初始化块，javac 不产 |
| `<init>(…;ILkotlin/jvm/internal/DefaultConstructorMarker;)V` | 默认参数桥，`copy$default` 的唯一入口 |
| `copy$default(SearchUiState;…;ILjava/lang/Object;)SearchUiState;` | 掩码驱动的默认填充 |

接管时的两个形态要点：

- **可空性检查用发放形态，不用 Kotlin 编译器形态。** 发放的 R8 字节码对 10 个可空槽位做的是 `Object.getClass()` 触发 NPE（构造器内 23 处 `getClass`），而不是 `Intrinsics.checkNotNullParameter`。源码显式写成 `input.getClass();` 这一形式，最终 UI DEX 里 `Intrinsics.checkNotNullParameter` 的引用数为 **0**（全 DEX 扫描），与冻结参考一致；`Intrinsics` 只用到 `areEqual`、`asMutableMap`、`throwUninitializedPropertyAccessException`。
- **`equals` 走 `Intrinsics.areEqual`，`hashCode` 保留 `31 * result + member` 链。** 源码 [`equals`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java#L219>) 对 10 个对象字段逐个 `Intrinsics.areEqual`（最终方法体内 10 处 `areEqual`），`hashCode` 对 map/set/list 走集合哈希，`toString` 保留 `SearchUiState(input=…, …)` 的字段顺序与措辞，两侧运行时可互换。

## T3 差分

| 侧 | UI DEX | 说明 |
| --- | --- | --- |
| reference | `065fdfea66c39e4848c655b2730d6cd3941b24a9a51de584dd524378e6ef627d` | S1-8 链内冻结 UI DEX |
| candidate | `50fb744450b888c8c74542488cfcbb8e0214ceb380bec76289e3c1c8af11fab4` | 本批最终 UI DEX |

`changedOwners` 只有 `com/github/tvbox/osc/mobile/data/SearchUiState`，`classCount=3`（三个裁切 owner 一起重装以保持帧完整），core DEX 为 `5fda239260a7327123bb6d8e1e0bf6e9e074e320f27329ddeae5f593dc6f989e`，与 S1-4b/S1-6 的 core 源码产物一致。

## T4 全量构建与读回

`release13-s1-9d` 完整重建一次通过（`out/source-s1-9-20261214-r2`）：

| 项 | 值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`，ui `1.0.27`，media3 `1.0.7`，mpv `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17 139 814 字节，`0651695830a28798bad0fa840293bd28293398d71654ff3ace2db96df2271905` |
| 签名 | `dc00781f…`，`apksigner` 读回 v2 + v3（`apkSignaturesVerified [2, 3]`） |
| 对齐 | `zipalign -c -p 4` 通过（`zipalignVerified true`） |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6 160 269 字节，`11c26591…` |
| 引用闭合 | `actualReferenceClosure.missingMembers = []`（host 22 / ui 3194 / media3 1594 / mpv 18 个跨 provider 成员全部命中；平台父类 API 显式列为边界） |
| 回归 | `sourceBeanRegression` 62 用例 PASS、`searchUiStateRegression` 50 用例 / 200 断言 / 9 负控 PASS，其余搜索链门禁同批 PASS |
| 变更成员 | `AndroidManifest.xml`、`assets/koreplay/core.kpg`、`protection.json`、`protection.sig`、`classes.dex`、`classes2.dex`、`resources.arsc` |

打包读回（不是只看构建日志）：

1. 从最终 `.koreplugin` 读 `plugin.json`，`pluginVersion=1.0.27`，成员表 `classes.dex` 的 `sha256` 前缀 `50fb7444`、`size` 9 334 276，与 `uiSource.uiDexSha256` 逐字节一致；`payload.plainSha256` 与 `contentSha256` 同值，说明封装前后明文未变。
2. 对 `dex/ui13/classes.dex` 重新 `baksmali` 后全 DEX `grep`：`Intrinsics.checkNotNullParameter` 命中 0 个文件；`SearchUiState` 内 `getClass` 23 处、`areEqual` 10 处，与参考侧形态一致。
3. `apksigner verify --print-certs` 与 `zipalign -c -p 4` 在最终 APK 上重跑，签名证书 `dc00781f…`，对齐通过。

归档目录另有 [build-release13-s1-9d-final.log](build-release13-s1-9d-final.log)（构建末尾）与 [SHA256SUMS](SHA256SUMS)。

## 工具测试

`python3 tools/test_ui_search_state_check.py` 14 项、`python3 tools/test_patch_ui13.py` 22 项，全部 OK（契约、用例名序、冻结哈希、变异检出、拼接方法与冻结清单）。

## 限制

- 静态 DEX、归档、签名与声明契约门禁；Android/ART、Compose 渲染、真实 Hawk 存储、协程调度与播放未执行。
- 原始体积内嵌字幕问题仍在暂停状态，本批不声称新的修复或设备验收。
- 设备安装、真实网络与插件爬虫均未运行（`deviceTestsExecuted=false`）。

## 搜索闭环现状

`SourceViewModel`（Core）、`SearchViewModel`（15 个方法）、`SearchUiState`（26 个方法）现均为可编辑源码，搜索链上不再有固定实现。余下 S2/S3/P2-E 与 E3 第二环境复现。
