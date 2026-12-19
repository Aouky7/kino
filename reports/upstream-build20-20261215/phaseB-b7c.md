# build.20 阶段 B：B7c UI `SearchViewModel` 调度分发源码接管与合成 Runnable 退役

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7c**——把 `SearchViewModel` 的定时调度从源码接管，并**首次启用「退役 R8 合成类 + 改发具名内部类」机制**：参考体里两个调度方法和一个超时转发方法都 `new-instance` 了 Java 无法声明的 `$$ExternalSynthetic$kp$…` Runnable。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 3 | `scheduleAdvance(SearchTask)`、`scheduleTimeout(SearchTask)`、`scheduleTimeout$lambda$0$0(SearchViewModel,SearchTask)` |

同时：**退役 3 个合成类、新增 3 个具名内部类**。

| 退役（R8 合成） | 新增（具名） | 作用 |
| --- | --- | --- |
| `$$ExternalSynthetic$kp$8d52c23d…` | `SearchViewModel$AdvanceRunnable` | `run()` → `scheduleAdvance$lambda$0$0` |
| `$$ExternalSynthetic$kp$fc82335c…` | `SearchViewModel$TimeoutRunnable` | `run()` → `scheduleTimeout$lambda$0$0` |
| `$$ExternalSynthetic$kp$a960c1e2…` | `SearchViewModel$TimeoutDispatch` | `run()` → `scheduleTimeout$lambda$0$0$0` |

另外 2 个被调用的 lambda 体（`scheduleAdvance$lambda$0$0`、`scheduleTimeout$lambda$0$0$0`）仍保留上游正文，本批不改。

## 2. 源码与语义

- `scheduleAdvance`：`searchScheduler == null` 直接返回；否则 `runCatching { scheduler.schedule(runnable, 3000ms, MILLISECONDS) }`，异常被吞掉。
- `scheduleTimeout`：同上，延迟 `15000ms`（`0x3a98`）。
- `scheduleTimeout$lambda$0$0`：`getMainHandler().post(new TimeoutDispatch(this, task))`。

Java 里 `runCatching` 写成 `try { … } catch (Throwable ignored) { }`（语义相同；上游把失败包装成 `Result` 后丢弃）。延迟常量、`if (scheduler == null) return` 的短路位置、`TimeUnit.MILLISECONDS` 都与参考体一致。

## 3. 退役安全核定

退役前对**整份候选 DEX（9,278 个类）完整反汇编扫描**：三个合成类各自只被「自身文件 + `SearchViewModel.smali`」引用，且在 owner 内分别只被本批迁移的那一个方法引用。因此迁移这三个方法后不存在悬空引用——构建的 `referenceClosure` 也确认 `newUnresolvedInternalReferences=[]`。

## 4. 管线改动

| 改动 | 说明 |
| --- | --- |
| `s1_ui20.declared_added_owners()` | javac 会无条件编译源码里声明的内部类，所以编译检查改为「必需 owner 齐全 + 额外 owner 必须属于某批次声明过的 added 集合」，只把本批声明的类放进 seam JAR |
| `s1_ui20.stage_search_view_subset` | 修正 `untouched` 集合用 owner 名与 `.smali` 键混算的旧 bug（退役类非空时会 `KeyError`） |
| `patch_ui13.check_preservation(..., retired=())` | 允许批次有意退役的类：其方法计入 `retiredClassMethods`，其余仍逐字节比对 |
| `patch_ui20.build_dex` | 把批次声明的退役 owner 传给保留性检查 |

## 5. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7b 已验收产物 `a2cd267d…`（合成 Runnable 形态） |
| 候选 DEX | 加 `B7c` 的 `d5184a9a…`（具名内部类形态） |
| 绑定检查 | 两侧用**不同 owner 集合**选类：参考侧带 3 个退役类、候选侧带 3 个新增类；断言两侧公共 16 个类里只有 `SearchViewModel` 变化，且退役/新增集合精确相等 |
| 替身 | `RecordingScheduler`（记录 `schedule(delay)` 并保留最后一条命令）、`ThrowingScheduler`（拒绝并抛 `RejectedExecutionException`）、`Handler`（内联执行 `post`）、`LazyValue`（`mainHandler$delegate`）、`FakeStateFlow` |
| 用例 | 9 例：advance/timeout 各「无调度器 / 已排程 / 执行回调 / 调度被拒」，其中 advance 的回调分「任务在等待集合内」与「不在」两种 |
| 观察项 | 调度调用与延迟、`releasedKeys` 变化、副作用事件序列、状态字段、抛出的异常 |
| 负控 | 5 个 smali 变异：两个延迟常量、三个 Runnable 类互换（类名同时改 `new-instance` 与 `invoke-direct` 以保证变体可汇编），全部检出 |

## 6. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7c/ui20-build.json`：`status=PASS`、10 批累积、`missingDeclarations=[]`、`fullSmaliReadbackMatches=true`、`retiredDeclarations` 15 行（3 类 × 5 行）；保留计数 42,424 个非目标上游方法逐字节不变、目标方法 94 个、退役类方法 6 个；`classCounts.candidate=9,278`（−3 +3）。
- **可复现**：另一条独立路径（直接用 B7b 的完整反汇编做 staging 后单独装配）产出与正式管线**逐字节相同**的 `d5184a9a…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7c/scheduler-dispatch-report.json`：`status=PASS`，9 用例 0 差异，5 负控全检出；参考子集 `e4b1d9f4…`、候选子集 `fb9ad397…`。
- 官方 DEX：`classes.dex d5184a9a…`（9,754,108 字节，比 B7b 小 8 字节）。
- 单测：`test_patch_ui20` 18 项（新增 staging 的 added/retired 正反例 2 项）、`test_patch_ui13` 22 项、`test_build_release20`、`test_package_build20` 通过。

## 7. 已知限制

- 只有这 3 个方法与两个回调类执行真实字节码；调度器与 Handler 是替身，`post` 内联执行，不验证真实线程/定时行为。
- view model 仍用 `Unsafe` 分配（跳过构造），容器字段由替身预置。
- `scheduleTimeout$lambda$0$0$0` 的正文未迁移（仍是上游体），它调用的 `markFinished`/`publishResult` 等已是源码方法，回放中一并执行。
- 不涉及设备、ART、真实线程池、网络或 Compose 渲染。

## 8. 对 B7 的推进

B7 只剩 **B7d**：请求与协程续体（`request`、`runSource`、`fetch*`、`quickSearch`、`beginSearch`、`resumeSearch`、`search`、`pauseSearch`、`cancelNetwork`、`ensureSearchRuntime`、`stopSearchRuntime`、`stopScheduler`、`startBatch`、`onCleared`、`loadTrending` 等），涉及 `Continuation`、`$1` 续体内部类与协程桥，是目前最大的一组。