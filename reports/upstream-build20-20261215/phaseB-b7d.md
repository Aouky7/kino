# build.20 阶段 B：B7d UI `SearchViewModel` 运行时拆除与搜索入口源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7d**——B7 里第一批「不构造续体类、不引用合成类」的方法：运行时拆除链（调度器/线程池/协程调度器/在跑任务）与搜索入口（`search`、`pauseSearch`、`startBatch`）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 7 | `stopScheduler()`、`stopSearchRuntime()`、`cancelNetwork()`、`onCleared()`、`startBatch(String)`、`pauseSearch()`、`search(String,String)` |

类集合无增减；候选只有这 7 个方法正文变化。为编译新增 3 个编译桩（`ExecutorCoroutineDispatcher`、`OkGo`、`JsLoader`）并给 `CollectionsKt___CollectionsKt` 桩补 `toList`，源码里补 3 个与上游同名的字段（`searchExecutor`、`searchDispatcher`、`searchPaused`；字段不参与拼接，只为 javac 通过）。

## 2. 源码语义

- `stopScheduler`：调度器非空先 `shutdownNow()`，再置空。
- `stopSearchRuntime`：`stopScheduler()` → 在 `synchronized (runningJobs)` 内取 `toList(values())` → 逐个 `runCatching { job.cancel(null) }` → 清空 `runningJobs` → 关闭并置空 `searchExecutor`（`shutdownNow`）与 `searchDispatcher`（`close()`）。
- `cancelNetwork`：两段独立 `runCatching`，分别 `OkGo.getInstance().cancelTag("detail_fallback_search")` 与 `JsLoader.stopSearch()`。
- `onCleared`：`stopSearchRuntime()` → `cancelNetwork()` → `super.onCleared()`；上游声明是 `public`（非 final），源码照此声明，否则拼接前的声明行比对会失败。
- `startBatch`：最多 6 轮，`startNextTask(token)` 返回 false 立即停止。
- `pauseSearch`：已暂停直接返回；记下 `pendingKeys` 是否为空 → 拆除运行时并取消网络 → 为空则返回；否则置 `searchPaused=true`、`currentToken=""`，并按掩码 `0x7fffb` 写回状态（只替换 `searching=false`）。
- `search`：`keyword ?: _state.value.input` 取词、`trim` 后为空直接返回；取消 `suggestJob`、写历史、清 `resultOrder`、`orderCounter=0`；再按掩码 `0x6bf00` 写回状态（`input` 与 `keyword` **都**替换为去空白的词，`searching=true`，`tabs=[Pair("__all__","全部")]`，`results` 空表、`aggregated`/`suggestions` 空表、`history=searchHistory()`、`showSuggestions=false`），CAS 成功后 `beginSearch(word, groupKey)`。

掩码是从参考体直接读出的；`search` 把 `keyword` 也置成搜索词这一点由回放门禁抓出来（初版误把 `groupKey` 当第二参数，`search-run` 用例的状态比对立即报差异）。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7c 已验收产物 `d5184a9a…` |
| 候选 DEX | 加 `B7d` 的 `9600ffbb…` |
| 绑定检查 | 两侧裁到 16 个 owner 反汇编：只有 `SearchViewModel` 变化 |
| 替身 | `RecordingScheduler`（记录 `shutdownNow`/`schedule`）、`DispatcherDouble`（记录 `close`）、`JobDouble`、`FakeStateFlow`、内存 `Hawk`、记录型 `HistoryHelper`/`OkGo`/`JsLoader`、`Handler`（内联执行） |
| 用例 | 14 例：调度器空/非空、运行时拆除空/满（2 个在跑任务 + 线程池 + 调度器）、取消网络、`onCleared`、批量空闲/满载（8 个待跑任务）、暂停已暂停/无待跑/有待跑、搜索空白/空输入/正常 |
| 观察项 | 调度器调用、副作用事件与网络事件、`searchPaused`/`currentToken`/三个运行时字段是否置空、`runningJobs` 与 `waitingTasks`/`startedKeys` 规模、19 个状态字段、异常 |
| 负控 | 5 个 smali 变异：`pauseSearch` 掩码、`search` 掩码、`"__all__"` 标签、批量上限 6→1、取消标签串，全部检出 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7d/ui20-build.json`：`status=PASS`、11 批累积、`missingDeclarations=[]`、`fullSmaliReadbackMatches=true`；保留计数 42,417 个非目标上游方法逐字节不变、目标方法 101 个、退役类方法 6 个（B7c 的三类）；`classCounts.candidate=9,278`。
- **可复现**：另一条独立装配路径（B7b 反汇编 → B7c staging → B7d staging → 单独 smali 装配）产出与正式管线**逐字节相同**的 `9600ffbb…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7d/search-runtime-report.json`：`status=PASS`，14 用例 0 差异，5 负控全检出。
- 官方 DEX：`classes.dex 9600ffbb…`（9,753,880 字节，比 B7c 大 8 字节）。
- 单测：`test_patch_ui20` 18 项、`test_patch_ui13` 22 项、`test_build_release20`、`test_package_build20` 通过。

## 5. 已知限制

- 只有这 7 个方法执行真实字节码；调度器/线程池/协程调度器/HTTP 客户端/Spider 加载器都是替身，`close()`、`shutdownNow()` 只记录不真正关闭线程。
- view model 仍用 `Unsafe` 分配跳过构造函数，容器字段由替身预置。
- `search` 之后的 `beginSearch` 仍是上游体（未迁移），回放中真实执行并可能止步于未替身的门面；两侧记录同一个终点。
- 不涉及设备、ART、真实线程池、网络或 Compose 渲染。

## 6. 对 B7 的推进

B7 还剩两组：

1. **B7e**：`fetchTrending`、`fetchDoubanTrending`、`fetchKomectTrending`、`fetchQuarkTrending` 等 HTTP/JSON 取数方法（部分引用 R8 合成谓词类，需要同样的退役机制或改发具名类）。
2. **B7f**：`beginSearch`、`resumeSearch`、`onInput`、`loadTrending`、`request`、`runSource`、`fetchSuggestions`、`fetchSourceItems`、`quickSearch`、`fetchIqiyiSuggestions`、`fetchTencentSuggestions` —— 这些都要 `new-instance` 已有的续体类，需要在编译桩里镜像这些内部类并让编译期 owner 检查放行。