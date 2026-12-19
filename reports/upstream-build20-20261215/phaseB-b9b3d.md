# build.20 阶段 B：B9b3d UI `ApiConfigViewModel` 回退状态机源码接管

更新于 2026-12-20。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b3d**——第二个 UI 源码 owner 的最后一批：`restorePrevious`。至此 `ApiConfigViewModel` 的全部具名方法都在源码里。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 1 | `restorePrevious(Activity, String, String, Continuation)` |

新增类 / 退役类：0 / 0。接缝沿用 B9a，本批给 `API_CONFIG_VIEW_BATCHES` 增加 `B9b3d`，补 1 个续体桩（`I$0`/`L$0..L$3`），并扩展节点服务桩（`applyCachedSites`）。

## 2. 源码语义

1. 续体复用：`label & 0x80000000` 命中就抹高位复用，否则新建。
2. 首次路径：`target` 为空或等于 `current` 直接返回 `Unit`；读持久化行，若没有一行地址等于 `target` 也返回 `Unit`。
3. 命中后：`Hawk.put("api_url", target)` → `restoreHome(target)` → `refresh()`。
4. node 地址：`setActive(target)`，再 `runCatching { applyCachedSites(activity) }`（`label=1`）与 `runCatching { fetchAndMergeSites(activity,false) }`（`label=2`），两段结果都被丢弃，异常都被吞掉，最后返回 `Unit`。
5. 非 node 地址：`clearActive()`，`activateTraditional(activity)`（`label=3`），恢复后返回 `Unit`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9b3c 已验收产物 `6508baa4…` |
| 候选 DEX | 加 `B9b3d` 的 `2004e5bd…` |
| 绑定检查 | 34 个 owner；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 返回值、`Hawk` 存储（`api_line_list`/`api_url`/`home_api`）、事件序列（`isNodeUrl`、`setActive`/`clearActive`、`applyCachedSites`、`fetchAndMergeSites`、`withContext`） |
| 用例 | 6 例：空 target、同源、未持久化、node 目标、普通目标、复用 `label=3` 续体 |
| 负控 | 3 个 smali 变异：持久化判定取反、同源判定取反、node 分支取反 |

## 4. 结果

- 构建：`status=PASS`、23 批累积、`missingDeclarations=[]`；保留计数 42,358 个非目标方法逐字节不变、目标方法 148 个；仅该 1 个方法变化。
- **可复现**：独立装配路径与管线产出**逐字节相同**的 `2004e5bd…`。
- 回放：6 用例 0 差异，3 个负控全部检出。
- 官方 DEX：`classes.dex 2004e5bd…`（9,752,716 字节）。

## 5. 已知限制

- `runCatching` 的失败分支无法在回放里执行：发布体的 catchall 调 `kotlin.ResultKt.createFailure`，而回放 stdlib 没有该方法（参考侧会抛 `NoSuchMethodError`）。因此脚本化失败用例被移除，本批只验证成功路径与两处"异常被吞"的**结构**，失败语义未做行为对比。
- 单独重命名 `api_url` 常量的变异未能检出（`refresh` 与 `remove` 里也有同名字符串，替换位置不可靠），故未纳入负控。
- 节点两段宿主调用是替身；`activateTraditional` 只观察到启动事实。
- 不涉及设备、ART、真实调度器、网络或文件系统。

## 6. 后续

`ApiConfigViewModel` 源码化到此完成。阶段 B 剩余：累积构建、独立审计与交付（`b-release`），以及收尾清理与空间审计（`b-cleanup`）。
