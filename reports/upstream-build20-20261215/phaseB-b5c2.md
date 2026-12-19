# build.20 阶段 B：B5c2 宿主 ApiConfig 直播配置物化源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B5c2：宿主 `ApiConfig` 的直播配置物化**，即把直播配置 JSON 变成 `liveSettingGroupList`、`liveSiteMap`、`myHosts`、`liveSpider` 等运行期状态的一组方法。B5 拆分的第三块（B5c 的后半）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 12 | `initLiveSettings()`、`refreshLiveApiHistoryItems()`、`parseLiveSites(JsonObject)`、`parseLiveJson(String, String)`、`liveSite(String)`、`hasLiveConfigResult()`、`isLiveJsonContent(String)`、`isLiveSpiderApi(String)`、`getLiveConnectTimeoutSeconds()`、`getLiveGroupIndexKey()`、`getLiveGroupIndex()`、`setLiveGroupIndex(int)` |

候选相对参考：1 个 owner 变化、**12 个**方法正文变化、非目标 owner 逐字节相同；无新增/退役类。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 新增 12 个方法正文（约 170 行；`parseLiveJson` 40 次调用、`initLiveSettings` 51 次调用），并替换原先两个 compile-only 桩（`getLiveGroupIndex`、`initLiveSettings`）。
- `tools/b_host20.py` 增加批次 `B5c2`，`BATCH_ORDER = ('B4', 'B5a', 'B5b', 'B5c1', 'B5c2')`；五批方法集合两两不交（单测固定）。
- 调用图与字面量保真检查全部通过（12 个方法 0 处差异）。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5c1 已验收产物 `2b736039…` |
| 候选 DEX | 同一 host20 构建加 B5c2 的 serial 重建 `29b7f938…`（9,283,904 字节） |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 变化、只有这 12 个方法正文变化 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，重新装配 / dex2jar / FrameFix；harness 断言 CodeSource |
| 依赖来源 | Gson 来自固定 own 宿主 APK 的库 JAR |
| 替身 | `Hawk`、`LOG`、`TextUtils`、`Base64`、`DefaultConfig`、`AdBlocker`、`OkGoHelper`、`VideoParseRuler`、`WebSniffRules`、`SourceViewModel`、`LiveSettingGroup`、`LiveSettingItem`、`LiveChannelGroup`、`Handler`/`Looper` 等 15 个桩类 |
| 同批冻结方法 | `parseLiveJson` 调用的 `loadLiveApi` 仍为冻结字节码，两侧完全相同；夹具只走它的 type "0" 路径（不碰播放器、插件与网络） |
| 用例 | 33 个夹具，29 项 sanity；覆盖 7 组设置项、历史项、站点索引、直播 JSON 全量/无 lives/越界索引/非法 lives、`liveSite` 精确/后缀/空、`hasLiveConfigResult`、`isLiveJsonContent`（对象/BOM/数组/空/null）、`isLiveSpiderApi`、超时换算、分组索引键与读写 |
| 差分 / 稳定性 / 负控 | 33 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`b0373d69…`）；8 个负控全部检出 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B5c2/apiconfig-live-report.json`：`status=PASS`，33 用例、0 差异、8 负控（init 比例 7、站点 key 9、lives key 4、hosts key 4、BOM 1、`.py` 1、timeout key 2、history key 7）。
- 官方 DEX：`classes.dex 29b7f938…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_live_check` 7 项、`test_b_host20` 23 项全过。
- 提交：`be1bade`。
