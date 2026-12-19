# build.20 阶段 B：B7g UI `SearchViewModel` 运行时创建、定时回调与三个挂起入口源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7g**——把搜索运行时「建池/建定时器」、两个定时回调体，以及三个把已发布续体类交给协程构建器的挂起入口从源码接管；同时退役两个 R8 合成 `ThreadFactory`。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 6 | `ensureSearchRuntime()`、`scheduleAdvance$lambda$0$0(…)`、`scheduleTimeout$lambda$0$0$0(…)`、`request(LiveData,Function1,Continuation)`、`fetchIqiyiSuggestions(String,Continuation)`、`fetchTencentSuggestions(String,Continuation)` |

| 退役（R8 合成 ThreadFactory） | 新增（具名） | 线程名 |
| --- | --- | --- |
| `$$ExternalSynthetic$kp$90cbe277…` | `SearchViewModel$SearchWorkerFactory` | `mobile-search`（daemon） |
| `$$ExternalSynthetic$kp$6010ddd6…` | `SearchViewModel$SearchTimerFactory` | `mobile-search-timer`（daemon） |

新增编译桩：`LiveData`、`CoroutineDispatcher`、`Dispatchers`、`TimeoutKt`、`ExecutorsKt`，并给 `BuildersKt` 补 `withContext`；另有三个**镜像已发布续体类**的编译桩（`SearchViewModel$request$2`、`$fetchIqiyiSuggestions$2`、`$fetchTencentSuggestions$2`），它们的正文不进产物，只用于编译期签名核对。

## 2. 源码语义

- `ensureSearchRuntime`：池不存在或已 shutdown → `new ThreadPoolExecutor(0, SEARCH_MAX_THREADS, 30s, SynchronousQueue, workerFactory)` 并 `ExecutorsKt.from(pool)` 得 dispatcher；定时器不存在或已 shutdown → `Executors.newSingleThreadScheduledExecutor(timerFactory)`。两者独立判定。
- `scheduleAdvance$lambda$0$0`：`pendingKeys` 含该源 → `releasedKeys.add` 成功才 `startNextTask(token)`。
- `scheduleTimeout$lambda$0$0$0`：整体 `runCatching`；`markFinished` 为真时移除并取消 `runningJobs` 里的 Job、移出 `startedTasks`、`publishResult(task, emptyList())`、`startNextTask(token)`、`finishIfDone(token)`。
- `request`：`withTimeoutOrNull(25000ms, SearchViewModel$request$2(start, source, null), continuation)`。
- `fetchIqiyiSuggestions` / `fetchTencentSuggestions`：`withContext(Dispatchers.IO, $fetchIqiyiSuggestions$2 / $fetchTencentSuggestions$2, continuation)`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7f 已验收产物 `d364a063…` |
| 候选 DEX | 加 `B7g` 的 `f44f8a77…` |
| 绑定检查 | 参考侧带 2 个退役类、候选侧带 2 个新增类；公共 owner 里只有 `SearchViewModel` 变化 |
| 关键点 | 池与定时器是**真实 JDK 对象**：用公开配置（corep/max/keepalive/队列类型/shutdown）核对，并用 `--add-opens java.base/java.util.concurrent` 读 `threadFactory` 生产出的线程名与 daemon 位；`newSingleThreadScheduledExecutor` 返回的委托包装会被解包到内部池 |
| 替身 | 协程构建器（`launch$default`/`withContext`）、`Dispatchers.getIO`、`ExecutorsKt.from`、`TimeoutKt.withTimeoutOrNull` 记录调用并返回脚本值，不派发；`Handler`/`FakeStateFlow`/`Job` 沿用既有替身 |
| 用例 | 14 例：ensure 五例（初次/两者存活/两者已 shutdown/仅池存活/仅定时器存活）、advance 四例（pending 命中、不命中、已释放、触发 startNextTask）、timeout 两例（markFinished 为假、完整收尾）、三个挂起入口各一例 |
| 观察项 | 池与定时器配置、工厂线程名/daemon、dispatcher 是否设置、预设对象是否被复用、四个集合/任务的规模、副作用事件、返回值、19 个状态字段、异常 |
| 负控 | 5 个 smali 变异：池 core 0→1、keepAlive 30→31、`isShutdown`→`getMaximumPoolSize`、`request` 超时 25000→25001、advance 体里 `releasedKeys`→`pendingKeys`（线程名在新增类里，本 harness 只改 owner，故不作为变异点） |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7g/ui20-build.json`：`status=PASS`、14 批累积、`missingDeclarations=[]`；`retiredDeclarations` 39 行；保留计数 42,395 个非目标上游方法逐字节不变、目标方法 111 个、退役类方法 18 个；`classCounts.candidate=9,278`。
- **可复现**：独立装配路径（B7f 反汇编 → B7g staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `f44f8a77…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7g/runtime-lifecycle-report.json`：`status=PASS`，14 用例 0 差异，5 负控全检出。
- 官方 DEX：`classes.dex f44f8a77…`（9,753,916 字节）。
- 单测：`test_patch_ui20` 18 项、`test_patch_ui13` 22 项、`test_build_release20`、`test_package_build20` 通过。

## 5. 已知限制

- 协程构建器与 dispatcher 是替身：`withContext`/`withTimeoutOrNull` 不执行 block，只核对「传进去的是哪个续体类、掩码/超时是否正确」。
- 池与定时器虽然是真的 JDK 对象，但回放不提交任务、不跑线程，只读取配置并在工厂上现造一个线程来读名字。
- view model 仍用 `Unsafe` 分配跳过构造。
- 不涉及设备、ART、真实线程调度或网络。

## 6. B7 剩余

`beginSearch`、`resumeSearch`、`onInput`、`loadTrending`、`fetchSuggestions`、`fetchSourceItems`、`quickSearch`、`runSource` 及其续体类仍是上游体；本批已把它们依赖的续体类镜像成编译桩，后续批次可直接复用这套做法。