# build.20 阶段 B：B9b3c UI `ApiConfigViewModel` 传统激活状态机源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b3c**——第二个 UI 源码 owner 的第六批：传统（非节点）激活链。B9b3 只剩 B9b3d（`restorePrevious`）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 1 | `activateTraditional(Activity, Continuation)` |

新增类 / 退役类：0 / 0。接缝沿用 B9a，本批给 `API_CONFIG_VIEW_BATCHES` 增加 `B9b3c`，补 10 个编译桩：两个 `CancellableContinuation` 类型、`IntrinsicsKt__IntrinsicsJvmKt`、宿主 `ApiConfig$LoadConfigCallback`、`LiveConfigStore`、三个续体/回调类、以及扩展后的宿主 `ApiConfig`。

**一处跨批影响**：宿主 `ApiConfig` 桩新增 `loadConfig`/`loadJar`/`getSpider`，其参数类型 `ApiConfig$LoadConfigCallback` 也出现在搜索编译的桩清单里（`tools/patch_ui13.py` 增加 1 个桩 + 1 个 owner）。这些都是**编译期桩**、不进任何产物，build.13 已交付产物不受影响；但若重跑 build.13，其构建报告会多一条 `compileOnlyStub` 记录。

## 2. 源码语义

1. 续体复用：`label & 0x80000000` 命中就抹高位复用，否则新建。
2. 首次路径：`ApiConfig.clearNodeSites()` → `NodeJsApiStore.clearActive()` → await `deactivateNode`（`label=1`）。
3. 恢复后（`label<=1`）：`label=2`，起一个 `CancellableContinuationImpl(intercepted(cont), 1)`，`ApiConfig.loadConfig(true, 回调, activity)`，`getResult()` 是挂起标记就 `probeCoroutineSuspended` 并原样返回。
4. 配置结果：`false` → `(false, "加载失败，检查地址或网络")`。
5. `getSpider()` 为空串则跳过 jar；否则 `label=3`，再起一个可取消续体调 `ApiConfig.loadJar(true, spider, 回调)`，`false` → `(false, "站源 Jar 加载失败")`。
6. `label==3` 的恢复分支直接走 jar 结果判定与尾段。
7. 尾段：`LiveConfigStore.syncFromApiConfig()`，返回 `(true, holder.element)`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9b3b 已验收产物 `eb1af122…` |
| 候选 DEX | 加 `B9b3c` 的 `6508baa4…` |
| 绑定检查 | 33 个 owner（视图模型、状态类、行存储与编解码、本地脚本存储、节点缓存合成类、续体与两个已发布加载回调）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 返回的 `(ok, message)` 对与事件序列（清节点源、清活动、`withContext` 拆除、`loadConfig`、`getSpider`、`loadJar`、`live.syncFromApiConfig`、取消式续体的 new/init/result） |
| 替身 | `CancellableContinuationImpl` 为确定性替身（脚本化宿主加载同步恢复续体，`getResult` 返回所恢复的值或挂起标记）；`intercepted` 为公开孪生；宿主 `loadConfig`/`loadJar` 同步调用已发布回调；`LiveConfigStore` 记录同步 |
| 用例 | 5 例：无 spider 成功、带 spider 成功、配置加载失败、jar 加载失败、**复用 `label=3` 续体** |
| 负控 | 4 个 smali 变异：配置结果判定取反、jar 挂起判定取反、成功标志改 `FALSE`、三处失败标志改 `TRUE` |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9b3c/ui20-build.json`：`status=PASS`、22 批累积、`missingDeclarations=[]`；保留计数 42,359 个非目标上游方法逐字节不变、目标方法 147 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B9b3b 产物反汇编 → B9b3c staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `6508baa4…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9b3c/traditional-report.json`：`status=PASS`，5 用例 0 差异，4 个负控全部检出（分别命中 4/2/2/1 个用例）。
- 官方 DEX：`classes.dex 6508baa4…`（9,752,988 字节）。

## 5. 已知限制

- 取消式续体是确定性替身：真实实现需要 dispatcher 与 Job，回放里宿主加载同步恢复，因此只比较"同步恢复"这一条时序。
- 宿主 `loadConfig`/`loadJar` 是脚本化替身，不解析配置、不加载 jar。
- `deactivateNode` 的块由构建器替身记录但不执行。
- 不涉及设备、ART、真实调度器、网络、文件系统或 Compose 渲染。

## 6. 后续

B9b3d 接管最后一个方法 `restorePrevious`（461 行 smali，带 `try/finally` 的三标签状态机，字段 `I$0`/`L$0..L$3`）。之后阶段 B 只剩累积构建、独立审计与交付（`b-release`）和收尾清理（`b-cleanup`）。