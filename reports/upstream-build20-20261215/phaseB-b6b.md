# build.20 阶段 B：B6b 宿主 ApiConfig 直播配置物化大方法源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B6b：宿主 `ApiConfig` 最后两个大方法**——`loadLiveApi`（914 行 smali）与 `loadLives`（616 行）。**至此宿主 `ApiConfig` 全部方法已从源码接管。**

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 2 | `loadLiveApi(JsonObject)`、`loadLives(JsonArray)` |

类集合无增减；候选只有这两个方法正文变化，其余类与 owner 其余方法逐字节不变。

## 2. 源码与接缝

- `loadLiveApi`：先清 `liveChannelGroupList` 与两个 spider 键；`config.toString()` 命中 `proxy://` 时走代理分支（`checkReplaceProxy` → `Uri.getQueryParameter("ext")` → 非 http/clan 先 Base64 解码再统一重编码并替换），否则按 `api`/`type`（缺省 `isLiveSpiderApi(api) ? "3" : "0"`）判定，非 0/3 直接清空返回；`url` 缺省回退 `api`，非 `http://127.0.0.1` 的 http 地址 Base64 后拼到 `http://127.0.0.1:9978/proxy?do=live&type=txt&ext=`；type 3 时按 `.py`/`.js` 装 spider（ext 支持对象/数组的 `toString()`），再按 `jar` 或 `liveSpider` 调 `loadLiveJar` 并补 `currentLiveSpider`；随后写 `epg_url`/`live_play_type`/`live_connect_timeout`（`((max(5,min(30,t))+4)/5)-1`）/`live_web_header`（header 对象 → ua → null），最后重建一个以分组名为名的 group。
- `loadLives`：分组名按 `_` 切两段取密码；频道复制 10 个属性 + `parse`（异常吞掉）+ `catchup`（对象直取，字符串 shorthand 组 `type`/`source`/`replace`）+ `header`；`urls` 按 `$` 切两段，缺省名 `源N`（每个频道从 1 重新计数）；`mergeLiveChannel` 只在新增时分配 `channelIndex`/`channelNum`。
- 新增编译桩：`android.net.Uri`（parse/getQueryParameter）、`LiveChannelGroup`；`LiveChannelItem` 补 14 个 setter；`JsonObject` 补 `addProperty(String,String)` 与 `entrySet()`。
- **D8 合并白名单**：D8 会把 if/else 两臂尾部同形调用尾复制后合并，导致 `loadLiveApi` 少 2 个 `Hawk.put(String,Object)`、`loadLives` 少 1 个 `ArrayList.add`。新增 `b_host20.CALL_DELTAS`，只允许这两处精确增量（记入报告 `mergedCalls`），其它任何调用增量仍 fail closed；键名由 `check_literals` 钉住，分支行为由回放门禁驱动。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B6a 已验收产物 `60956a12…` |
| 候选 DEX | 同一 host20 构建加 B6b 的 serial 重建 `63a71d59…` |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 的 2 个方法变化，类集合无增减 |
| 替身 | 51 个桩类（新增 `android.net.Uri`、完整 `LiveChannelGroup`/`LiveChannelItem`、脚本化 `checkReplaceProxy`） |
| 用例 | 28 个夹具、27 项 sanity；`loadLiveApi` 17 例（proxy 三态、type 默认/非法、loopback、url 字段、js/json ext、jar、liveSpider 回退、settings、ua、无 header、timeout 上下界、header 非对象抛错被吞）、`loadLives` 11 例（简单、密码、`$` 源名、catchup 两态、header、全字段、parse 抛错、重复合并、空列表、多分组编号） |
| 差分 / 稳定性 / 负控 | 28 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`2fee9ae2…`）；7 个负控全部检出 |
| 已知限制 | `loadLiveApi` 的 `.py` spider 分支不驱动（`IPyLoader` 不在宿主 DEX，dex2jar 会译成 `invokevirtual`），由结构绑定与字面量/调用保真覆盖 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B6b/apiconfig-livedata-report.json`：`status=PASS`，28 用例、0 差异、7 负控（loopback 1、代理前缀 11、header 键 15、timeout 键 3、timeout 上限 1、分组分隔符 1、url 分隔符 1）。
- 官方 DEX：`classes.dex 63a71d59…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_livedata_check` 8 项、`test_b_host20` 23 项及历史批次共 92 项全过。
- 提交：`68ff36f`。