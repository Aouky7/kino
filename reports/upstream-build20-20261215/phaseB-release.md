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

## 3. 交付件（2026-12-20 完成）

三份累积 DEX 已在本次重建并封包，交付件在 `out/upstream-build20-20261217/phaseB-release/`：

| 部件 | SHA-256 | 字节 | 批次 |
| --- | --- | ---: | --- |
| primary | `63a71d590ff68bfe…` | 9,283,472 | 宿主阶段 B 十批（B4–B6b） |
| secondary | `9283afb241c0c8c5…` | 7,389,224 | 同上 |
| core | `26661ac8309b0f56…` | 837,844 | Core 阶段 B 五批（B1a/B1b/B2/B3/B10） |
| ui | `2004e5bd3700caa9…` | 9,752,716 | UI 阶段 B 十六批（B7a–B9b3d） |

| 产物 | SHA-256 |
| --- | --- |
| `Kore-Own-build20-arm64.apk` | `ffd80159ba81c68a…` |
| `ui-…1.0.28.koreplugin` | `47f3d5e2a90bf083…` |
| `media3-…1.0.9.koreplugin` | `6fa77bcc74114c54…` |
| `zhuiju-…1.0.12.koreplugin` | `b5e8a2fe301ea470…` |
| `mpv-…1.0.9.koreplugin` | `853eb5075f8d4cb4…` |
| `ijk-…1.0.3.koreplugin` | `12c73b8a07db4d67…` |
| `java-…1.0.2.koreplugin` | `3f4c11a2b2122388…` |
| `node-…1.0.2.koreplugin` | `3e8e9a59ccda4d77…` |
| `nodeprojects-…1.0.2.koreplugin` | `917820285081735a…` |
| `python-…1.0.3.koreplugin` | `a777ae737d3903b2…` |
| `quickjs-…1.0.2.koreplugin` | `02a6bc8fbdb54589…` |

`package-record.json`、`SHA256SUMS`、`delivery-record.json` 与 `regression-summary.json` 一并归档。Core 构建报告在 `phaseB-delivery/core`、宿主在 `phaseB-delivery/host/host20-build.json`。

## 3b. 九套宿主回归（2026-12-20 补跑）

`regress_host20 --candidate-dir out/…/phaseB-delivery/host`：**9/9 PASS**，871 用例、14,801 断言，`observationsBoundToExactDex=true`（报告 SHA-256 `59e730cf…`）。

| 套件 | 结果 | 套件 | 结果 |
| --- | --- | --- | --- |
| compatibility | PASS | manager | PASS |
| plugin_system | PASS | downloader | PASS |
| installer | PASS | models | PASS |
| runtime | PASS | screen | PASS |
| bootstrap | PASS | | |

封包元数据：首次封包漏传 `s1_batches`，宿主 `ownBuild.feature` 被标成 `build20-phase1`、`phase1Only=true`、`s1SourcesUsed=false`；已重建 Core DEX（哈希不变）并以 phase-2 批次映射重新封包，现为 `build20-phase2-s1` / `phase1Only=false` / `s1SourcesUsed=true`，`s1Batches` 与上一版 `phase2-final1` 一致。APK 哈希由 `7c187b58…` 变为 `ffd80159…`（DEX 哈希未变）。

宿主累积构建这一轮有个小插曲：`build_host20.build_dex` 返回单个 report 字典（不是二元组），调用脚本按二元组解包报错，曾被误读为 OOM；构建本身一直是成功的。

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
| 打包与九套回归 | 已跑并 PASS | 见第 3 节与 3b |
