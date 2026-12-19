# build.20 阶段 B：UI `ApiConfigViewModel` 源码化交付记录

更新于 2026-12-20。本文汇总[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 里 **UI 第二 owner**（`ApiConfigViewModel`）的七批接管结果，并说明整阶段交付还差什么。所有批次都在 `out/upstream-build20-20261217/phaseB-ui/` 留了 DEX、构建报告与复现摘要，回放报告在 `phaseB-replay/`。

## 1. 批次与产物

| 批次 | 方法 | DEX SHA-256（前 8） | 字节 | 报告 |
| --- | ---: | --- | ---: | --- |
| B8（基线） | `SearchViewModel` 构造/类初始化 | `f354027f` | 9,753,296 | [b8](<phaseB-b8.md>) |
| B9a | 类初始化、构造、三访问器、状态复位 | `cd429f0b` | 9,753,264 | [b9a](<phaseB-b9a.md>) |
| B9b1 | `refresh`/`move`/`ensureCustomSourceLine`/首页记忆 | `c5437f1d` | 9,753,224 | [b9b1](<phaseB-b9b1.md>) |
| B9b2 | 自定义源 CRUD 与节点缓存 8 入口 | `eed463a1` | 9,753,160 | [b9b2](<phaseB-b9b2.md>) |
| B9b3a | `activate`/`apply`/`save`/`remove` | `a4ea7179` | 9,753,088 | [b9b3a](<phaseB-b9b3a.md>) |
| B9b3b | `activateNodeJs`/`deactivateNode` | `eb1af122` | 9,753,036 | [b9b3b](<phaseB-b9b3b.md>) |
| B9b3c | `activateTraditional` | `6508baa4` | 9,752,988 | [b9b3c](<phaseB-b9b3c.md>) |
| B9b3d | `restorePrevious` | `2004e5bd` | 9,752,716 | [b9b3d](<phaseB-b9b3d.md>) |

最终累积件：`out/upstream-build20-20261217/phaseB-ui/B9b3d/classes.dex`，23 批（S1 七批 + B7a–B9b3d 十六批），`status=PASS`，`missingDeclarations=[]`。

## 2. 每批的门禁与保留性

| 批次 | 回放用例 | 差异 | 负控 | 保留（非目标方法） | 目标方法 | 独立装配 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| B9a | 3 | 0 | 5/5 | 42,379 | 127 | 逐字节相同 |
| B9b1 | 14 | 0 | 6/6 | 42,374 | 132 | 逐字节相同 |
| B9b2 | 10 | 0 | 6/6 | 42,366 | 140 | 逐字节相同 |
| B9b3a | 14 | 0 | 6/6 | 42,362 | 144 | 逐字节相同 |
| B9b3b | 6 | 0 | 6/6 | 42,360 | 146 | 逐字节相同 |
| B9b3c | 5 | 0 | 4/4 | 42,359 | 147 | 逐字节相同 |
| B9b3d | 6 | 0 | 3/3 | 42,358 | 148 | 逐字节相同 |

七批合计：`ApiConfigViewModel` 的 21 个具名方法 + 类初始化全部由源码重建，零类变化；每批都做了"非目标方法逐字节不变 + 目标声明行一致 + 独立装配复现管线 DEX"三件事。

## 3. 交付边界（重要）

本记录覆盖的是**本次工作流的 UI 链**。阶段 B 的其它部分由各自批次单独交付：

- Core（`SourceViewModel` 详情/播放/推送、`AbsJson$AbsJsonVod`）与宿主 `ApiConfig`（B1a–B10）在更早的批次完成并各自出报告（[b3](<phaseB-b3.md>)…[b10](<phaseB-b10.md>)）；它们的累积 DEX 由 `patch_core20.build_dex(b_batches=…)` 与宿主接缝产出，产物当时落在批次临时目录，**当前 workspace 只有报告、没有对应 DEX 归档**。
- 因此"一条命令产出完整 APK"的封包步骤（`tools/package_build20.py`，需要三份 DEX 同时在位）与九套宿主回归**尚未在本次执行**。

补齐方式（下一轮最小步骤）：

1. `patch_core20.build_dex(ctx, prep, s1_batches=BATCH_ORDER, b_batches=('B1a','B1b','B2','B3','B10'))` 重建 Core 累积 DEX。
2. 用宿主阶段 B 接缝（`b_host20.py` 注册的批次）重建宿主主/次 DEX。
3. 三份 DEX 与本次 UI 累积件一起交给 `tools/package_build20.py` 封包，再跑九套回归与签名覆盖安装记录。

## 4. 已确认的质量属性

- **保留性**：每批只看得到目标方法变化；非目标上游方法从 42,379 递减到 42,358，每次递减恰好等于本批目标数。
- **可复现**：七批的独立装配路径（上一批产物反汇编 → 本批 staging → 单独 smali 装配）全部与管线 DEX 逐字节相同。
- **可回放**：58 个 JVM 用例覆盖构造、持久化、排序、本地脚本、两类激活、节点预热与回退；负控 36 个全部检出。
- **单测**：`tools/test_patch_ui13.py`、`tools/test_patch_ui20.py` 共 22 项全绿（含批次顺序、桩清单对齐、拼接保守性）。
- **边界**：全部为宿主 JVM 行为回放，不是设备/ART 验收；替身清单与限制逐批写在各自报告里。

## 5. 已知风险与处置

| 风险 | 现状 | 处置 |
| --- | --- | --- |
| `patch_ui13.py` 桩清单新增 1 条 | 编译期桩，不进产物 | 若重跑 build.13，报告会多一条 `compileOnlyStub`；已记录 |
| `remove` 用 `firstOrNull(Iterable)` 而非 `List` 重载 | 语义相同 | 替身同时提供两个重载；已记录 |
| `runCatching` 失败分支不可回放 | 参考侧缺 `ResultKt.createFailure` | 只用例结构覆盖；已记录 |
| 打包与九套回归未跑 | 缺 Core/宿主累积 DEX | 见第 3 节补齐步骤 |
