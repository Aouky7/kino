# build.20 阶段 B：B9b2 UI `ApiConfigViewModel` 自定义源 CRUD 与节点缓存源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b2**——第二个 UI 源码 owner 的第三批：八个自定义源/节点缓存入口。这八个方法都只是"取视图模型作用域 + 启动一个已发布续体"，真正的写在续体里，本批接管调用方并把捕获值逐项钉住。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 8 | `addCustomHttpSource`、`updateCustomSource`、`deleteCustomSource`、`importLocalScripts`、`syncLocalScriptSources`、`removeCustomSources`、`reorderCustomSources`、`clearNodeCache` |

新增类 / 退役类：0 / 0。接缝沿用 B9a 的 `compile_api_config_view` / `stage_api_config_view`，本批给 `API_CONFIG_VIEW_BATCHES` 增加 `B9b2`，并补 16 个编译桩（`ViewModelKt`、`BuildersKt`、`CoroutineScope`、`CoroutineStart`、`Job`、`CoroutineContext`、`LocalScriptSourceStore$Record`、八个已发布续体类）。

## 2. 源码语义

八个方法形状一致：按 Kotlin 参数断言逐个空检查（布尔与无解引用参数不检查），`ViewModelKt.getViewModelScope(this)` 取作用域，`new ApiConfigViewModel$…$2(...)` 携带捕获值，再 `BuildersKt.launch$default(scope, null, null, block, 3, null)`。

- `addCustomHttpSource`：续体捕获回调、视图模型、Activity、名称/地址/类型、站点类型、扩展、api 地址，顺序与发布体逐位一致。
- `updateCustomSource` / `deleteCustomSource`：分别捕获 `LocalScriptSourceStore$Record` 与键字符串。
- `importLocalScripts`：捕获待导入的 `List`。
- `syncLocalScriptSources`：两个布尔在续体里的位置是 `(dropMissing, prune)`，与入参顺序相反——这是本批最容易写错的一处。
- `removeCustomSources` / `reorderCustomSources`：续体顺序是 `(模型, 回调/键列表, …)`，没有 Activity。
- `clearNodeCache`：先按 `ApiLine.isNode()` 早退；只有 node 行才取作用域并启动，续体顺序是 `(Activity, ApiLine, Function0, Function1)`——两个函数参数与入参顺序相反。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9b1 已验收产物 `c5437f1d…` |
| 候选 DEX | 加 `B9b2` 的 `eed463a1…` |
| 绑定检查 | 21 个 owner（视图模型、状态类、行存储与编解码、本地脚本存储与 `$Record`、三个上送器、八个续体）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 每个入口后的**启动事实**：块类名、块字段的捕获值（反射读回，按字段名排序）、启动标志、作用域与 Job、事件序列；`clearNodeCache` 另有 node/非 node 两条分支（后者必须不启动） |
| 替身 | 流/互斥器/作用域/协程构建器为口岸替身（构建器只记录不执行块）；`Hawk` 内存存储；`HistoryHelper`、`NodeJsApiStore` 桌面移植（后者含 `isNodeUrl`） |
| 用例 | 10 例：七个入口各 1 例、`syncLocalScriptSources` 两种布尔组合各 1 例、`clearNodeCache` 的 node 与普通行各 1 例 |
| 负控 | 6 个 smali 变异：`addCustomHttpSource` 启动标志 3→2、同步布尔槽位互换、node 守卫取反、`reorderCustomSources`/`removeCustomSources`/`deleteCustomSource` 的启动标志改写 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9b2/ui20-build.json`：`status=PASS`、19 批累积、`missingDeclarations=[]`；保留计数 42,366 个非目标上游方法逐字节不变、目标方法 140 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B9b1 产物反汇编 → B9b2 staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `eed463a1…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9b2/launch-report.json`：`status=PASS`，10 用例 0 差异，6 个负控全部检出（分别命中 1/1/1/1/2/2 个用例）。
- 官方 DEX：`classes.dex eed463a1…`（9,753,160 字节）。

## 5. 已知限制

- 只接管启动方；八个 `invokeSuspend` 体、`LocalScriptSourceStore` 的真写盘、对话框与回调仍为发布体，回放不执行它们（构建器替身不运行块）。
- 因此本批证明的是"作用域、块类型、捕获值、启动标志"逐项一致，不是续体内部行为。
- `NodeJsApiStore.isNodeUrl` 与 `HistoryHelper` 是桌面移植；`android.net.Uri` 不进回放。
- 不涉及设备、ART、真实调度器、网络、文件系统或 Compose 渲染。

## 6. 后续

B9b3 接管激活与回退链 8 个方法：`activate`、`apply`、`save`、`remove`、`activateNodeJs`、`activateTraditional`、`deactivateNode`、`restorePrevious`。这批含真正的挂起状态机（`restorePrevious` 461 行、`activateTraditional` 340 行）与 `access$` 桥，规模最大。