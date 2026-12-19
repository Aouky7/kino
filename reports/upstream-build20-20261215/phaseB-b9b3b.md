# build.20 阶段 B：B9b3b UI `ApiConfigViewModel` 节点激活与拆除源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b3b**——第二个 UI 源码 owner 的第五批：节点激活状态机与 IO 拆除跳转。B9b3 现拆为 b9b3a（入口判定）、b9b3b（节点半链）、b9b3c（传统/回退两个大状态机）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 2 | `activateNodeJs(Activity, String, Continuation)`、`deactivateNode(Continuation)` |

新增类 / 退役类：0 / 0。接缝沿用 B9a，本批给 `API_CONFIG_VIEW_BATCHES` 增加 `B9b3b`，补 6 个编译桩（两个续体、`okio` 的 resume 断言类、`IntrinsicsKt__IntrinsicsKt`、`Dispatchers`、`CoroutineDispatcher`），并扩展 `NodeJsApiStore`、`NodeJsSpiderService`、宿主 `ApiConfig` 三个桩。

## 2. 源码语义

- `activateNodeJs`：真挂起状态机。先按 `label & 0x80000000` 判断是否复用续体（复用就抹掉高位），`label==0` 走首次路径——`setActive(api)`、把 Activity/api 存进 `L$0`/`L$1`、`label=1`、`await fetchAndMergeSites`（合并计数丢弃）；两条路径共用尾段——读 `preferredSource`，非空就 `ApiConfig.setSourceBean`，返回 `(true, "")`；`CancellationException` 重抛，其余异常记 `Log.w("ApiConfigVM", "node activate failed", e)` 并返回 `(false, e.message ?: "Node 服务启动失败")`。
- `deactivateNode`：`withContext(Dispatchers.IO) { }`；拿到 `COROUTINE_SUSPENDED` 就原样返回，否则返回 `Unit`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9b3a 已验收产物 `a4ea7179…` |
| 候选 DEX | 加 `B9b3b` 的 `eb1af122…` |
| 绑定检查 | 30 个 owner（视图模型、状态类、行存储与编解码、本地脚本存储、节点缓存合成类、六个续体/上送器）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 返回的 `(ok, message)` 对、事件序列（`node.setActive`、`node.fetchAndMergeSites`、`node.preferredSource`、`apiconfig.setSourceBean`、`log.w`、`withContext`）、是否抛异常 |
| 替身 | 节点服务（脚本化合并计数与异常）、节点存储（`setActive`/`preferredSource`）、`ApiConfig.setSourceBean`、`android.util.Log`、`android.content.Context`、协程构建器（不执行块） |
| 用例 | 6 例：激活成功、激活采纳首选源、激活抛错、激活抛错且消息为空、**复用已恢复续体**（`label` 已带高位）、`deactivateNode` |
| 负控 | 6 个 smali 变异：`setActive`→`clearActive`、挂起判定取反、首选源守卫取反、成功标志改 `FALSE`、默认消息改名、拆除的挂起判定取反 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9b3b/ui20-build.json`：`status=PASS`、21 批累积、`missingDeclarations=[]`；保留计数 42,360 个非目标上游方法逐字节不变、目标方法 146 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B9b3a 产物反汇编 → B9b3b staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `eb1af122…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9b3b/node-report.json`：`status=PASS`，6 用例 0 差异，6 个负控全部检出（分别命中 1/1/3/4/3/2 个用例）。
- 官方 DEX：`classes.dex eb1af122…`（9,753,036 字节）。

## 5. 已知限制

- 节点抓取是脚本化替身（返回计数值或抛出脚本异常），不跑真实 node 运行时、文件系统或网络。
- `deactivateNode` 的块由构建器替身记录但不执行；`withContext` 不切线程。
- 复用续体用例直接构造续体并置 `label` 高位，覆盖的是恢复分支的取数与尾段，不是真实挂起-恢复时序。
- 不涉及设备、ART、真实调度器、网络或 Compose 渲染。

## 6. 后续

B9b3c 接管 `activateTraditional`（340 行，两个 `suspendCancellableCoroutine` 点）与 `restorePrevious`（461 行，带 `try/finally` 的状态机）。两者都用到 `CancellableContinuationImpl`：回放类路径将加入 kotlinx-coroutines 真实 jar，并为包级私有的 `IntrinsicsKt__IntrinsicsJvmKt.intercepted` 提供公开孪生。