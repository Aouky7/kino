# build.20 阶段 B：UI 侧批次可行性核定（B7 前置）

更新于 2026-12-19。宿主 `ApiConfig` 十批完成后，按计划转向 UI 侧批次（B7/B8/B9）。本文记录开工前的管线核定结果，以及 B7 实际需要补的机制。

## 1. 新增的构建入口

新增 `tools/build_ui20.py`：从 build 准备目录调用 `patch_ui20.build_dex(ctx, inputs, s1_batches=...)`，把结果 DEX 复制到 `--out/classes.dex` 供回放门禁取作候选。此前 `patch_ui20` 只有不带批次的 CLI 入口，S1 UI 批次只能由整个发布脚本驱动。

```sh
python3 tools/build_ui20.py --inputs /tmp/rev-kore-b5/prep \
  --work /tmp/rev-kore-b7/base --out out/upstream-build20-20261217/phaseB-ui/B7-base \
  --s1-batches S1-3,S1-4a,S1-5,S1-6b,S1-7b,S1-8,S1-9
```

## 2. 重建结果与已交付产物的关系

| 项 | 值 |
| --- | --- |
| 已交付 UI DEX（`phase2-final1`） | `0de3c571…`（9,754,280 字节） |
| 本次用当前管线重建 | `21ffabe0…`（同尺寸） |
| 完整反汇编逐文件对比 | **0 处差异**（9,278 个类全部一致） |
| 结论 | 差异只来自装配方式：交付件由串行修复（`2c81e19`）之前的并行装配产生，当前的串行装配产物**语义完全相同、字节不同** |

这条同时确认了两件事：当前 UI 管线可用；`0de3c571` 可以直接作为 B7 回放门禁的参考树（结构对比基于反汇编文本，与字节布局无关）。

## 3. B7 的机制缺口（开工前必须补）

对参考 UI DEX 中 B7 目标方法的抽样显示，`SearchViewModel` 的 Kotlin 实现形态与宿主批次差别很大：

- **R8 合成 Runnable 类**：`scheduleAdvance` 直接 `new-instance Lcom/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$8d52c23d3fe8407334e8d3738e536788;`，`scheduleTimeout` 同理（`…$fc82335ca2f766847841fb6db3fc2284`）。Java 源码无法声明这些类名，必须像 B5c1/B5e/B5f 那样「退役合成类 + 改发具名内部类 + 别名表」。
- **`MutableStateFlow` 内联 update + `SearchUiState.copy$default` 位掩码**：`selectTab`、`clearInput`、`onInput` 等方法把 `update {}` 展开成 `getValue` 循环加 `copy$default(state, …, 0x7ffef, null)`。这类位掩码必须逐位对齐，否则状态字段会错位。
- **UI 管线缺 `added` 机制**：`s1_ui20.stage_search_view_subset` 只做「同 owner 的方法替换」，并断言类壳与非目标方法不变；`patch_ui20.build_dex` 对新增声明只放行 `OWN_HELPERS | ADDED_FIELDS | WINDOW_LAYOUT`。要引入具名内部类，这两处都要扩展（宿主侧 `b_host20` 已有同类能力可参照）。

## 4. 对预估的影响

原估 B7 5–7h 偏低：机制扩展（added class + 别名 + 新增方法放行）约 2–4h，28 个方法的 Kotlin→Java 转写（含位掩码对齐）约 6–10h，加上每轮 30–45 分钟构建与 12–20 分钟门禁、预计 2–3 轮返工，**B7 实际约 10–16h**。B8/B9 同量级偏上。

## 5. 建议

宿主层（业务逻辑）已经全源码化并十套门禁通过，可直接进入累积构建与交付。UI 层源码化建议单独立项：先补 UI 管线的 added/alias 机制并做一个最小批次（如 `trimZeros`/`nextToken`/`getState` 这类无合成类的纯函数方法）验证通路，再按页面推进。这样每一次投入都能独立交付，不必先付几个月的账。