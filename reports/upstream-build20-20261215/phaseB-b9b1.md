# build.20 阶段 B：B9b1 UI `ApiConfigViewModel` 持久化刷新、行排序与首页记忆源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B9b1**——第二个 UI 源码 owner 的第二批：`refresh`、`move`、`ensureCustomSourceLine`、`rememberHome`、`restoreHome`。B9b 原计划一次接管 20 个方法，实际按规模拆成 B9b1 / B9b2 / B9b3 三批，逐批过同一门禁。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfigViewModel` | 5 | `refresh()`、`move(II)`、`ensureCustomSourceLine(Z)`、`rememberHome(String)`、`restoreHome(String)` |

新增类 / 退役类：0 / 0。接缝沿用 B9a 的 `s1_ui20.compile_api_config_view` 与 `stage_api_config_view`，本批只往 `API_CONFIG_VIEW_BATCHES` 增加 `B9b1` 并补 7 个编译桩。

编译桩 7 个：`ApiLine`、`LocalScriptSourceStore`、`NodeJsApiStore`、`HistoryHelper`（补 `getApiLineName`/`getApiLineUrl`/`buildApiLine`）、`Hawk`、两个 `$$ExternalSynthetic$kp$…`（行排序与本地脚本行上送器）。

## 2. 源码语义

- `refresh`：用 `Hawk.get("api_url", "")` 回填当前地址单元（含空值 NPE 语义），再把 `readLines()` 得到的每行原始串经 `HistoryHelper` 拆成名称与地址，构成 `ApiLine` 列表写回源列表单元。
- `move(from, to)`：越界或同位直接返回，否则把本批上送器（携带两个下标）交给已发布 `writeLines`；真正的搬移在发布体 `$r8$lambda$HWUmuFl13SO…`（先 `remove(from)` 再 `add(to)`）。
- `ensureCustomSourceLine(replace)`：取本地脚本聚合地址与配置名，拼成一行后交给上送器；发布体 `$r8$lambda$IrP3SkASN8MANgbF6OpXpm…` 按地址定位——命中且 `replace` 就整行覆盖，否则先删同地址再插到首位。
- `rememberHome`：非空 api 才写 `api_home_<md5(api)>`，值取当前 `home_api`。
- `restoreHome`：读 `api_home_<md5(api)>`（缺省空串）写回 `home_api`。

三个上送器与两个 lambda 体都留在发布体里，本批只接管调用方，因此类与方法集合不变。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B9a 已验收产物 `cd429f0b…` |
| 候选 DEX | 加 `B9b1` 的 `c5437f1d…` |
| 绑定检查 | 13 个 owner（视图模型、`Companion`、`ApiStatus`/`$Idle`、`ApiLine`、`ApiLineStore`、`LocalScriptSourceStore`/`$Record`、源配置的 `ApiLine`/`ApiLineCodec`、三个 `$$ExternalSynthetic$kp$…` 上送器）；两侧相同，只有 `ApiConfigViewModel` 变化 |
| 关键点 | 真实构造对象后执行五个方法：持久化地址回填、行重建后的 `ApiLine` 值、每次写入留给 `Hawk` 的 `api_line_list`（含名称/地址/顺序）、`api_home_*` 与 `home_api` 的键值，以及三个单元的写值次数 |
| 替身 | 流与互斥器为口岸替身；`Hawk` 内存存储；`HistoryHelper` 桌面移植（拆行/拼行与发布体同形）；`NodeJsApiStore` 桌面移植（直接格式化 MD5，绕开包级私有的 Kotlin 数组门面）；`CollectionsKt__MutableCollectionsKt` 公开孪生（发布体调的是包级私有门面）；本地脚本聚合存储与行存储、编解码和三个上送器都是已发布类 |
| 用例 | 14 例：空构造、预置构造、脏单元后刷新、四个方向/越界的 `move`、三种本地脚本行写入、首页记忆（含空串跳过）与恢复 |
| 负控 | 6 个 smali 变异：`refresh` 的 `api_url` 键改名、`refresh` 的取名改用取地址、`move` 下界改成 `if-lez`（跳过首元素）、`move` 同位判定取反、本地脚本行的名称改用聚合地址、首页键前缀改名 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B9b1/ui20-build.json`：`status=PASS`、18 批累积、`missingDeclarations=[]`；保留计数 42,374 个非目标上游方法逐字节不变、目标方法 132 个、退役类方法 18 个、`classCounts.candidate=9,278`；回读一致。
- **可复现**：独立装配路径（B9a 产物反汇编 → B9b1 staging → 单独 smali 装配）与正式管线产出**逐字节相同**的 `c5437f1d…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B9b1/state-store-report.json`：`status=PASS`，14 用例 0 差异，6 个负控全部检出（分别命中 1/2/3/13/13/3 个用例）。
- 官方 DEX：`classes.dex c5437f1d…`（9,753,224 字节）。

## 5. 已知限制

- `readLines`/`writeLines` 仍是 S1-3 的委托体；两个 `$r8$lambda$…` 体与三个上送器保持发布体。
- `NodeJsApiStore.md5` 与 `HistoryHelper` 的拆行/拼行在回放里是桌面移植，不是发布字节码；MD5 结果与发布体同为小写十六进制，但两条通道都由替身提供，故只证明"调用方传参正确"，不证明发布实现的字节。
- 不涉及设备、ART、真实调度器、网络或 Compose 渲染。

## 6. 后续

B9b2 接管自定义源 CRUD 与节点缓存 8 个方法（`addCustomHttpSource`、`updateCustomSource`、`deleteCustomSource`、`importLocalScripts`、`syncLocalScriptSources`、`removeCustomSources`、`reorderCustomSources`、`clearNodeCache`）；B9b3 接管激活与回退链 8 个方法（`activate`、`apply`、`save`、`remove`、`activateNodeJs`、`activateTraditional`、`deactivateNode`、`restorePrevious`）。