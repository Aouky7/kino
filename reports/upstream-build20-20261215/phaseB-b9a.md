# build.20 阶段 B：B9a UI `ApiConfigViewModel` 类初始化、构造与状态单元源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9a**——第二个 UI 源码 owner（源配置视图模型）的第一批：类初始化、构造与三个状态访问器加一个状态复位。这批同时把「编译并拼接另一个 owner」的接缝补进管线。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 6 | `<init>()V`、`<clinit>()V`、`getActiveUrl()`、`getLines()`、`getStatus()`、`clearStatus()` |

新增类 / 退役类：0 / 0。新增接缝：`s1_ui20.compile_api_config_view`（第二个 owner 的编译）与 `s1_ui20.stage_api_config_view`（单 owner 方法拼接），与 `SearchViewModel` 的接缝并列、互不影响。

编译桩 10 个：`ViewModel`、`MutableStateFlow`（补 `setValue`）、`StateFlow`、`CollectionsKt__CollectionsKt`、`StateFlowKt`、`FlowKt`、`Mutex`、`MutexKt`、`ApiStatus$Idle`、`ApiConfigViewModel$Companion`。

## 2. 源码语义

- `<clinit>`：建 `ApiConfigViewModel$Companion` 单例写入 `Companion`，`$stable` 置 8，再用默认参数（fair=false、mask=1）建一枚类级 `activationMutex`。
- `<init>`：依次建三个状态单元并各自发布只读视图——源列表（空表）、当前地址（空串）、状态（`ApiStatus$Idle.INSTANCE`）——随后调用 `refresh()` 从持久化配置回填。
- `getLines`/`getActiveUrl`/`getStatus`：各自返回对应的只读视图（不是可变单元本身）。
- `clearStatus`：把状态单元置回 `ApiStatus$Idle.INSTANCE`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B8 已验收产物 `f354027f…` |
| 候选 DEX | 加 `B9a` 的 `cd429f0b…` |
| 绑定检查 | 10 个 owner（视图模型、`Companion`、`ApiStatus`/`$Idle`、`ApiLine`、`ApiLineStore`、`LocalScriptSourceStore`/`$Record` 与源配置的 `ApiLine`/`ApiLineCodec`）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 真实构造对象：对比三个状态单元的值与「写值次数」、单元与只读视图的**对象区别**、三个访问器与字段的同一性、`Companion`/`$stable`/`activationMutex` 的静态值，以及构造触发的 `refresh()` 从 `Hawk` 读到的持久化值（`api_url` 与经 `ApiLineCodec` 归一化的 `api_line_list`） |
| 替身 | `StateFlowKt`/`FlowKt`/`MutexKt` 为口岸替身（`asStateFlow` 返回独立包装对象，和发布体一致）；`Hawk` 内存存储；`Activity` 仅作为签名类型 |
| 用例 | 3 例：空存储构造、预置两行源与地址后构造、脏状态后 `clearStatus()` |
| 负控 | 5 个 smali 变异：`$stable` 8→9、`getActiveUrl` 改装 `lines`（名称与描述符同改）、`getLines` 改装 `_lines`、`clearStatus` 的 `setValue` 目标寄存器改成自身、构造尾部 `refresh()` 换成 `clearStatus()` |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9a/ui20-build.json`：`status=PASS`、17 批累积、`missingDeclarations=[]`；保留计数 42,379 个非目标上游方法逐字节不变、目标方法 127 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B8 产物反汇编 → B9a staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `cd429f0b…`（`out/.../phaseB-ui/B9a/repro-summary.json`）。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9a/state-cells-report.json`：`status=PASS`，3 用例 0 差异，5 个负控全部检出（分别命中 1/3/3/3/3 个用例）。
- 官方 DEX：`classes.dex cd429f0b…`（9,753,264 字节）。

## 5. 已知限制

- `refresh()` 仍是发布体（计划在 B9b 接管），本批只验证它被构造调用并从持久化值回填；`readLines()`/`writeLines()` 是 S1-3 的委托体。
- `asStateFlow` 用独立包装替身；真实 Kotlin 的只读包装行为未在此验证。
- 不涉及设备、ART、真实调度器、网络或 Compose 渲染。

## 6. 后续

B9b 接管剩下的 20 个具名方法：`refresh`、`move`、`ensureCustomSourceLine`、`rememberHome`/`restoreHome`、自定义源 CRUD（`addCustomHttpSource`/`updateCustomSource`/`deleteCustomSource`/`importLocalScripts`/`syncLocalScriptSources`/`removeCustomSources`/`reorderCustomSources`）、`clearNodeCache` 与激活链（`activate`/`apply`/`save`/`remove`/`activateNodeJs`/`activateTraditional`/`deactivateNode`/`restorePrevious`）。
