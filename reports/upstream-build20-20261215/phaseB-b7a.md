# build.20 阶段 B：B7a UI `SearchViewModel` 访问器与统计格式化源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7a**——UI 侧第一个批次，取 `SearchViewModel` 里 6 个不依赖 R8 合成类的纯方法，先验证「UI 源码 → 正式 DEX → 回放门禁」这条通路，再按页面继续推进 B7。B7 的机制核定见[可行性报告](<phaseB-ui-feasibility.md>)。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 6 | `trimZeros(D)`、`nextToken()`、`getState()`、`getMainHandler()`、`trendingCategoryLabel(I)`、`formatStat(String,D)` |

类集合无增减；候选只有这 6 个方法正文变化，owner 其余方法（含 `S1-5`/`S1-6b`/`S1-7b`/`S1-8` 已接管的方法）与其它 9,277 个类逐字节不变。

## 2. 源码与接缝

- `trimZeros`：`Math.rint(v * 10) / 10` 后按 `(double)(long)v == v` 判断整数形态，整数走 `String.valueOf(long)`、否则 `String.valueOf(double)`；`NaN` 因比较不成立走 double 分支。
- `nextToken`：`AtomicInteger.incrementAndGet()` 后写入 `currentToken`，返回同一字符串。
- `getState`：返回 `state`（构造期由 `_state` 赋值）。`getMainHandler`：`mainHandler$delegate.getValue()` 强转 `Handler`。
- `trendingCategoryLabel`：`1..4` → 电影/剧集/综艺/少儿，其余一律空串。
- `formatStat`：非正值返回空串；`≥1e8` 走「亿」、`≥1e4` 走「万」、其余原值，最后拼 `label + " " + 数值`。
- 新增编译桩 `kotlinx/coroutines/flow/StateFlow.java`，并让 `MutableStateFlow` 继承它（Kotlin 里 `MutableStateFlow` 就是 `StateFlow` 子类型，此前桩里没体现）；桩只在编译期生效，不进产物。

## 3. 管线改动

| 改动 | 说明 |
| --- | --- |
| `s1_ui20.PHASE_B_UI_BATCHES` / `UI_BATCH_SEQUENCE` | 阶段 B 批次接在 build.13 七批之后。`UI_BATCH_ORDER` 保持 build.13 原样，`build_release20.S1_UI_BATCHES` 与 phase-2 复现脚本钉住的不变量不变 |
| `s1_ui20.UI_EXTRA_STUBS` | 阶段 B 批次额外的编译桩单独登记，`patch_ui13` 的冻结桩表不动 |
| `s1_ui20.UI_ADDED` / `UI_RETIRED` + `added_owners()` / `retired_owners()` | 为后续需要「退役 R8 合成类、改发具名内部类」的批次预留；B7a 两者皆空 |
| `s1_ui20.compile_search_view_with_added` | 编译 `SearchViewModel` 时连带批次声明的内部类一起 dex，并断言 javac 产物 owner 集合精确等于「owner + 桩 + 声明内部类」 |
| `patch_ui20.split_retired` | 把「因批次退役而消失的声明」从缺失清单里分离出来记入 `retiredDeclarations`，其余缺失仍 fail closed |
| `patch_ui20` 新增声明放行 | 放行的 owner 集合并入批次声明的 `UI_ADDED`，不再只认 `OWN_HELPERS`/`ADDED_FIELDS`/`WINDOW_LAYOUT` |
| `tools/build_ui20.py` | 本轮新增的 UI 批次构建入口（上一轮引入），可直接产出某组批次的 `classes.dex` 供门禁取候选 |

## 4. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | 已交付 phase2 UI DEX `0de3c571…`（`phase2-final1`） |
| 候选 DEX | 同一输入加 8 批（`S1-3`…`S1-9`、`B7a`）构建的 `5adb3729…` |
| 绑定检查 | 两侧按 owner 选类反汇编：只有 `SearchViewModel` 变化（`changedOwners` 恰为该 owner）；候选的完整读回与合并树逐文件一致（`fullSmaliReadbackMatches=true`） |
| 替身 | `android.os.Handler`/`Looper`、`androidx.lifecycle.ViewModel`、`StateFlow`/`MutableStateFlow`、Kotlin 懒委托等 20 余个桩；view model 用 `Unsafe.allocateInstance` 跳过构造，只注入这 6 个方法读的字段 |
| 用例 | 23 例：`trimZeros` 7 例（0、整数、四舍五入上/下、负数、大数、NaN）、`nextToken` 连取 3 次（token 与 `currentToken` 同步）、`getState` 同一性、`getMainHandler` 委托解析、`trendingCategoryLabel` 0–5、`formatStat` 7 例（0、负、普通、万、亿、`1e8` 与 `1e4` 边界） |
| 负控 | 5 个 smali 变异：电影标签、亿后缀、万后缀、分隔符、`trimZeros` 的 10→100，全部被检出（分别命中 1/2/2/5/4 个用例） |

## 5. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7a-r3/ui20-build.json`（同目录含 `classes.dex`）：`status=PASS`、`s1Batches` 8 批、`allUpstreamDeclarationsPreserved=true`、`missingDeclarations=[]`、`fullSmaliReadbackMatches=true`；预算 types 11,168 / protos 10,859 / fields 33,870 / methods 47,053 / classes 9,278。
- **六个方法的源码重建体与上游 R8 体规范摘要完全相同**（`own==upstream`，`editable-java-method-rebuild`），即不只是行为等价，方法正文逐指令一致。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7a/search-state-accessor-report.json`：`status=PASS`，23 用例 0 差异，5 负控全检出；候选子集 DEX `bf547983…`、参考子集 `65b2d71a…`、夹具摘要 `abec9cc6…`。
- 官方 DEX：`classes.dex 5adb3729…`（9,754,316 字节），payload `01c1ddc9…`。
- 单测：`test_patch_ui20` 16 项（新增批次顺序、每批方法清单、added/retired 聚合、`split_retired` 记账、额外桩路径 5 项）；`test_patch_ui13`、`test_build_release20`、`test_package_build20`、`test_build_ui`、`test_assemble_serial`、`test_partitioned20` 共 63 项一并复跑通过。
- **可复现**：同一输入与同一批次表在三个独立工作目录各构建一次（含管线改动前后的代码），DEX 摘要均为 `5adb3729…`，候选 DEX 与登记件逐字节一致；
  构建 `python3 tools/build_ui20.py --inputs <prep> --work <新目录> --out <新目录> --s1-batches S1-3,S1-4a,S1-5,S1-6b,S1-7b,S1-8,S1-9,B7a`，
  门禁 `python3 host/tests/ui_b7a_check.py --reference-dex <phase2 UI DEX> --candidate-dex <候选> --work <新目录> --report <新文件> --negatives`。
- **已知限制**：门禁关闭类校验（owner 的 eager verifier 需要整个 app 类型图），只验证这 6 个方法的字节码行为；Android `Handler`/协程是替身，不涉及设备、调度器、网络或 Compose 渲染；`trimZeros` 的 `NaN` 用例两侧都返回 `"NaN"`，与上游一致但也说明该方法对非有限值不做防御。

## 6. 对 B7 的推进

B7 剩下的方法分三类，机制缺口已明确：

1. **状态写回**（`onInput`、`clearInput`、`selectTab`、`hideSuggestions` 等）：Kotlin `update {}` 被展开成写循环 + `copy$default(state, …, mask, null)`，必须逐位对齐位掩码。
2. **调度**（`scheduleAdvance`、`scheduleTimeout`）：正文 `new-instance` 的是 R8 合成类 `$$ExternalSynthetic$kp$…`，Java 无法声明该类名，需要「退役合成类 + 改发具名内部类 + 别名表」，`UI_ADDED`/`UI_RETIRED`/`split_retired` 已就位。
3. **网络与协程**（`request`、`runSource`、`fetch*`、`quickSearch` 及 20 余个 `$1` 续体类）：依赖 `Continuation` 与插件/service 边界，量最大。