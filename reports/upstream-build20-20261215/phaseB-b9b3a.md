# build.20 阶段 B：B9b3a UI `ApiConfigViewModel` 激活入口源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b3a**——第二个 UI 源码 owner 的第四批：四个激活入口。B9b3 原定一批完成，实际拆成 B9b3a（入口判定与启动）与 B9b3b（三个挂起状态机加 `deactivateNode`）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 4 | `activate`、`apply`、`save`、`remove` |

新增类 / 退役类：0 / 0。接缝沿用 B9a，本批给 `API_CONFIG_VIEW_BATCHES` 增加 `B9b3a`，补 12 个编译桩（`NodePhase`、`NodeServiceState`、`NodeJsSpiderService`、宿主 `ApiConfig`、`SourceBean`、`CollectionsKt___CollectionsKt`、四个续体、两个合成上送器）。

## 2. 源码语义

- `activate`：取作用域后启动已发布续体 `$activate$1`，捕获（模型、api、Activity、回调）。
- `apply`：聚合地址（`LocalScriptSourceStore.isAggregate`）走 `$apply$1`；否则若"地址等于当前活动地址且非强制"——node 行且节点运行时不在 `Ready` 就 `activate`，其余直接回调；地址不同则 `activate`。服务状态只在 node 行上读取（与发布体短路顺序一致）。
- `save`：先算 `active`（行非空且地址等于活动地址）；行非空、地址与该行不同、行为 node 且新地址也是 node url 时，把旧行的缓存时长复制给新地址；随后 `writeLines` 交给已发布上送器；最后 `line == null || active` 就 `activate`，否则回调。
- `remove`：用一个空表接住"幸存行"，`writeLines` 交给已发布上送器；若删的是当前活动行——没有幸存行就清空 `api_url`、`NodeJsApiStore.clearActive()`、`ApiConfig.clearNodeSites()` 并启动 `$remove$2`，有幸存行就 `activate` 它的地址；删的不是活动行且是 node 行时启动 `$remove$3`，否则静默。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9b2 已验收产物 `eed463a1…` |
| 候选 DEX | 加 `B9b3a` 的 `a4ea7179…` |
| 绑定检查 | 28 个 owner（视图模型、状态类、行存储与编解码、本地脚本存储与 `$Record`、四个上送器/编辑上送器、四个续体、节点缓存合成类）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 每个用例后的启动事实（块类、捕获字段、事件序列）、`Hawk` 存储（`api_line_list` 与 `api_url`）、回调是否被调用、是否抛异常 |
| 替身 | 流/互斥器/作用域/协程构建器为口岸替身（不执行块）；`Hawk` 内存存储；`HistoryHelper`、`NodeJsApiStore`（含缓存时长与清活动项）、节点 phase/state/service 为桌面移植；本地脚本存储与行存储为已发布类 |
| 用例 | 14 例：`activate` 1 例；`apply` 5 例（聚合、强制、活动+节点就绪、活动+节点未就绪、非活动）；`save` 4 例（空行、活动、非活动、node 缓存复制）；`remove` 4 例（删最后一行、删后切下一行、删非活动 node、删非活动普通行） |
| 负控 | 6 个 smali 变异：`activate` 启动标志 3→2、聚合门取反、强制门取反、`save` 的 active 标志取反、`remove` 后继判定取反、`remove` 的 node 门取反 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9b3a/ui20-build.json`：`status=PASS`、20 批累积、`missingDeclarations=[]`；保留计数 42,362 个非目标上游方法逐字节不变、目标方法 144 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B9b2 产物反汇编 → B9b3a staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `a4ea7179…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9b3a/activation-report.json`：`status=PASS`，14 用例 0 差异，6 个负控全部检出（分别命中 7/5/3/2/2/3 个用例）。
- 官方 DEX：`classes.dex a4ea7179…`（9,753,088 字节）。

## 5. 已知限制

- 只接管入口判定与启动；四个续体的 `invokeSuspend` 体仍是发布体，构建器替身不执行块，所以本批证明的是"判定结果 + 启动参数"，不是续体内部行为。
- `remove` 里取首个幸存行改用 `firstOrNull(Iterable)`（发布体走 `firstOrNull(List)`）：对 `List` 语义相同，回放替身为此同时提供两个重载；这是本批唯一的调用形态差异。
- `NodeJsApiStore` 的缓存时长键与 `isNodeUrl` 是桌面移植，`android.net.Uri` 不进回放。
- 不涉及设备、ART、真实调度器、网络、文件系统或 Compose 渲染。

## 6. 后续

B9b3b 接管 `activateNodeJs`、`activateTraditional`、`deactivateNode`、`restorePrevious`——这四个含真正的挂起状态机（合计约 1000 行 smali），是本阶段最重的一批。