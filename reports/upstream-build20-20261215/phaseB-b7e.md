# build.20 阶段 B：B7e UI `SearchViewModel` 趋势榜分发源码接管与合成 Function0 退役

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7e**——把趋势榜分发 `fetchTrending(int)` 从源码接管，并第二次使用「退役 R8 合成类 + 改发具名内部类」：参考体把三个榜单的惰性取数做成了三个 `$$ExternalSynthetic$kp$…` 的 `Function0` 类。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 1 | `fetchTrending(I)List` |

| 退役（R8 合成 Function0） | 新增（具名） | 对应榜单 |
| --- | --- | --- |
| `$$ExternalSynthetic$kp$a4e9450c…` | `SearchViewModel$KomectBoard` | `alpha`（聚好看） |
| `$$ExternalSynthetic$kp$1046e744…` | `SearchViewModel$DoubanBoard` | `beta`（豆瓣） |
| `$$ExternalSynthetic$kp$e0778ea8…` | `SearchViewModel$QuarkBoard` | `gamma`（夸克） |

## 2. 源码语义

- 榜单表：`listOf("alpha" to {fetchKomectTrending(cat)}, "beta" to {fetchDoubanTrending(cat)}, "gamma" to {fetchQuarkTrending(cat)})`；标签表 `mapOf("alpha" to "榜单A", "beta" to "榜单B", "gamma" to "榜单C")`。
- 逐榜单：`runCatching { fetch() }` 失败或为空 → 跳过；否则 `TrendingGroup(name, label ?: name, items.take(60))` 收进列表。
- 整体再包一层 `runCatching`，异常返回 `emptyList()`。
- 具名类实现 `kotlin.jvm.functions.Function0`，`invoke()` 直接调 `fetch*Trending(cat)`（跳过 `$r8$lambda$…` 转发层，等价）。

新增编译桩：`TrendingGroup(String,String,List)`，并给集合桩补 `listOf(Object[])`、`mapOf(Pair[])`、`take(Iterable,int)`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7d 已验收产物 `9600ffbb…`（合成 Function0 形态） |
| 候选 DEX | 加 `B7e` 的 `cc398565…`（具名类形态） |
| 绑定检查 | 两侧不同 owner 集合：参考带 3 个退役类、候选带 3 个新增类；公共 owner 里只有 `SearchViewModel` 变化，退役/新增集合精确相等 |
| 关键替身 | `SearchViewModelKt` 桩替换 HTTP 入口（记录 URL、回放脚本化 JSON、可切换为抛错）；**org.json 用真实实现**（`/usr/share/java/com.android.json.jar`），三个榜单解析器跑真实 JSON 解析；`MapsKt__MapsJVMKt`/`RangesKt___RangesKt`/集合门面为公开桩 |
| 用例 | 4 例：三榜皆空（`{}`）、豆瓣 3 条、豆瓣 80 条（验证 `take(60)` 截断）、HTTP 抛错 |
| 观察项 | 产出榜单的 `key/label/条目数/首条字段`、请求过的 URL 序列、异常 |
| 负控 | 3 个 smali 变异：`take` 上限 60→61、`榜单B` 标签、`beta` 榜名，全部检出 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7e/ui20-build.json`：`status=PASS`、12 批累积、`missingDeclarations=[]`；`retiredDeclarations` 30 行（B7c 3 类 + B7e 3 类）；保留计数 42,410 个非目标上游方法逐字节不变、目标方法 102 个、退役类方法 12 个；`classCounts.candidate=9,278`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7e/trending-dispatch-report.json`：`status=PASS`，4 用例 0 差异，3 负控全检出。
- 官方 DEX：`classes.dex cc398565…`（9,753,812 字节，比 B7d 小 68 字节）。
- 单测：`test_patch_ui20` 18 项、`test_patch_ui13` 22 项、`test_build_release20`、`test_package_build20` 通过。

## 5. 已知限制

- 只有分发方法来自源码；三个榜单取数方法仍是上游体，回放中用脚本化 HTTP + 真实 org.json 执行，因此**只覆盖豆瓣榜单的完整解析路径**，聚好看/夸克的解析器在回放里只走到「无数据」分支。
- HTTP 入口是替身，不做真实网络；`Function0` 的调用是同步的，不验证线程或调度。
- view model 仍用 `Unsafe` 分配跳过构造。

## 6. 对 B7 的推进

B7 只剩 **B7f**：`beginSearch`、`resumeSearch`、`onInput`、`loadTrending`、`request`、`runSource`、`fetchSuggestions`、`fetchSourceItems`、`quickSearch`、`fetchIqiyiSuggestions`、`fetchTencentSuggestions`、`fetchDoubanTrending`、`fetchKomectTrending`、`fetchQuarkTrending` 等 —— 前者要 `new-instance` 已有的续体类（需在编译桩里镜像内部类并让编译期 owner 检查放行），后者是三个榜单取数体的源码化（可用本批的脚本化 HTTP + 真实 org.json 组合做门禁）。