# build.20 阶段 B：B8 UI `SearchViewModel` 构造与类初始化源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B8**——把 `SearchViewModel` 最后两个具名方法（构造函数与类初始化）从源码接管，完成该类的源码化收尾。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 2 | `<init>()V`、`<clinit>()V` |

**范围收敛说明**：阶段 B 盘点时 B8 写的是「16 个请求/热榜方法 + 24 个内部类」，但这些请求体（`request`、建议、三个榜单、两个 XML 取数、快速搜索、单源执行）与它们的续体类已由 B7e–B7h 接管；B7h 明确选择**继续驱动已发布的续体类**而不是重编译它们。因此 B8 实际只剩构造与类初始化两项：接管后该 owner 的**全部具名方法**都在源码里，剩下 25 个成员是 R8 合成 lambda、`access$` 桥与 `$default` 桥，按本阶段对其他 owner 的同一策略冻结。

编译桩新增 5 个：`StateFlowKt`、`FlowKt`、`LazyKt__LazyJVMKt`、`SearchViewModel$Companion`、`$$ExternalSynthetic$kp$79bba7b3a48b136c1696c9bfbdaa4018`（主线程 Handler 的 R8 初始化器，正文仍在产物里）；`SearchUiState` 与 `TrendingState` 的桩补上构造器。

## 2. 源码语义

- `<clinit>`：先建 `SearchViewModel$Companion` 单例并写入 `Companion`，`$stable` 置 8，再按 `Build.VERSION.SDK_INT` 选工作线程上限——≥35 取 24、≥30 取 18、否则 12。
- `<init>`：先取两个持久化的视图模式（`mobile_search_view_mode`、`mobile_trending_view_mode`，缺省 0），用它们与数据类默认值（空串、空表、`trendingCat=1`、`TrendingState(loading=true)`）构造初始状态并经 `StateFlowKt.MutableStateFlow` 发布；随后依次建立只读视图、结果顺序表、序号计数器、热榜缓存、**全部同步视图队列**（`synchronizedSet`/`synchronizedList`/`synchronizedMap`）、token 序号、主线程 Handler 的 `lazy` 委托与空 token；最后在 CAS 重试环里把持久化历史、阻断源集合与「仅默认源」标志写回初始状态，并触发一次热榜刷新。
- 为保证编译出的 `<init>` 只含发布体的语句，源码里所有字段改为在构造器中赋值（不再有字段初始化器），`SEARCH_MAX_THREADS`、`Companion`、`$stable` 同样只在类初始化块中赋值。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7h 已验收产物 `07c8a4b8…` |
| 候选 DEX | 加 `B8` 的 `f354027f…` |
| 绑定检查 | 12 个 owner（owner、`Companion`、`SearchTask`、`$$ExternalSynthetic$kp$79bba…`、`$loadTrending$1` 与状态数据类）；两侧集合相同，只有 `SearchViewModel` 变化 |
| 关键点 | 本批**真实构造对象**（不用 `Unsafe`）：构造后对比 19 个状态字段、18 个字段的运行时类型（同步包装类可见）、静态量（`SEARCH_MAX_THREADS`/`$stable`/`Companion`）、构造触发的热榜刷新块与其参数，以及 `getMainHandler()` 的惰性解析（解析前后 `isInitialized`、两次返回同一实例） |
| 替身 | `StateFlowKt`/`FlowKt`/`LazyKt`/协程构建器为口岸替身；`Hawk` 用内存存储；`Handler`/`Looper`、`Build` 沿用既有替身 |
| 用例 | 3 例：全新构造、预置持久化值（两个视图模式、历史、阻断、仅默认源）后构造、读取主线程 Handler |
| 负控 | 5 个 smali 变异：平台阈值 35→33（选到 24 档）、`$stable` 8→9、`synchronizedSet`→`unmodifiableSet`（同描述符不同类）、持久化键改名、初始 token 空串→`"x"` |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B8/ui20-build.json`：`status=PASS`、16 批累积、`missingDeclarations=[]`；保留计数 42,385 个非目标上游方法逐字节不变、目标方法 121 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B7h 产物反汇编 → B8 staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `f354027f…`（`out/.../phaseB-ui/B8/repro-summary.json`）。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B8/bootstrap-report.json`：`status=PASS`，3 用例 0 差异，5 个负控全部检出（分别命中 3/1/3/3/3 个用例）。
- 官方 DEX：`classes.dex f354027f…`（9,753,296 字节）。

## 5. 已知限制

- 只在一个平台级别（`Build.VERSION.SDK_INT=34` → 取 18）回放；三档分支的其余两档只做源码审查。
- `getMainHandler()` 解析到的是桌面 `Handler` 替身；真实 Looper/线程不参与。
- 状态初始值里的两个视图模式来自 `Hawk` 替身，真实持久化读写在 S1-10/S1-11 已另行验证。
- 不涉及设备、ART、真实调度器、网络或 Compose 渲染。

## 6. 后续

`SearchViewModel` 至此源码化收尾（具名方法全部接管，合成成员冻结）。阶段 B UI 侧只剩 **B9**：`ApiConfigViewModel` 剩余的 26 个具名方法，计划拆成 B9a（状态/列表/本地脚本读方法）与 B9b（激活/应用/保存/删除链与挂起方法）两批。
