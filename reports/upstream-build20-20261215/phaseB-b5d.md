# build.20 阶段 B：B5d 宿主 ApiConfig 辅助方法源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B5d：宿主 `ApiConfig` 的 31 个辅助方法**——loader/spider 访问器、直播文本解析、代理与节点规则、配置视图 getter。B5c 之后把该类其余小方法一次收口。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 31 | `pyLoader()`、`jsLoader()`、`clearLoader()`、`clearSpiderCache()`、`addSuperParse()`、`setDefaultParse(ParseBean)`、`loadProxyRules(JsonObject)`、`getDanmaku()`、`jsonExt(String, LinkedHashMap, String)`、`jsonExtMix(String, String, String, LinkedHashMap, String)`、`getIJKCodec(String)`、`getCurrentIJKCode()`、`getImgJar(String)`、`getChannelGroupList()`、`getConfigLives()`、`getDefaultParse()`、`getIjkCodes()`、`getMyHost()`、`getSpider()`、`getVipParseFlags()`、`parseLiveText(String, String)`、`setLiveJar(String)`、`getCurrentPyKey()`、`findLiveChannel(ArrayList, String)`、`groupSites(JsonObject, String)`、`mergeLiveChannel(ArrayList, LiveChannelItem)`、`mergeLiveChannelUrls(LiveChannelItem, LiveChannelItem)`、`extractLiveTextEpg(String)`、`getPySiteKeys()`、`parseLiveConfigContent(String, File)`、`parseLiveConfigContent(String, String)` |

候选相对参考：1 个 owner 变化、**31 个**方法正文变化、非目标 owner 逐字节相同；无新增/退役类。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 新增 31 个方法正文（约 330 行），并补齐 3 个字段（`currentLiveSpider`、`jsLoader`、`pyLoader`，按参考字段顺序插入）。
- 新增 8 个编译桩：`IPyLoader`、`pyLoader`、`JsLoader`、`Spider`、`LiveChannelItem`、`TxtSubscribe`、`ProxyRule`、`org.json.JSONObject`；补齐 `JarLoader`（`jsonExt`/`jsonExtMix`/`setRecentJarKey`/`getSpider`/`loadLiveJar`）、`OkGoHelper.setProxyList`、`IJKCode.getName`。
- `tools/b_host20.py` 增加批次 `B5d`，`BATCH_ORDER = ('B4', 'B5a', 'B5b', 'B5c1', 'B5c2', 'B5d')`；六批方法集合两两不交（单测固定）。
- 保真检查：31 个方法 183 次调用 0 差异、字面量 0 差异；`parseLiveConfigContent(String, File)` 的 `Throws` 注解按既有规则丢弃并计入报告。
- `mergeLiveChannelUrls` 的 `ArrayList.add` 次数在 D8 下会被分支合并吞掉一处，改写为布尔标记分支后与参考多重集一致。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5c2 已验收产物 `29b7f938…` |
| 候选 DEX | 同一 host20 构建加 B5d 的 serial 重建 `609a159e…`（9,283,9xx 字节） |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 变化、只有这 31 个方法正文变化 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，重新装配 / dex2jar / FrameFix |
| 依赖来源 | Gson 来自固定 own 宿主 APK 的库 JAR |
| 替身 | 37 个桩类：`Hawk`、`LOG`、`MD5`、`RegexUtils`、`Base64`、`TextUtils`、`DefaultConfig`、`OkGoHelper`、`ProxyRule`、`ParseBean`、`IJKCode`、`SourceBean`、`LiveChannelItem/Group`、`TxtSubscribe`、`JarLoader`、`JsLoader`、`pyLoader`、`ExecutionGuard`、`Handler`/`Looper` 等 |
| 已知限制 | `IPyLoader` 不在宿主 DEX（属 python 插件），dex2jar 对未知接口会发出 `invokevirtual`，因此夹具不触发参考侧的 `IPyLoader` 调用（`clearLoader` 只置 jar/js loader，`setLiveJar` 只走 `.js`/jar 分支，`getCurrentPyKey` 只走非 `.py` 源）；`pyLoader()` 本身的构造与缓存仍被覆盖 |
| 同批冻结方法 | `parseLiveText` / `parseLiveConfigContent` 调用的 `loadLives`、`loadLiveApi` 仍是冻结字节码，两侧相同；夹具只喂空列表或无 `lives` 的文档 |
| 用例 | 48 个夹具、45 项 sanity；覆盖 loader 构造/缓存/清理、super parse、默认解析、代理规则三态、danmaku、jsonExt/jsonExtMix、IJK codec、img jar、7 个 getter、直播文本、setLiveJar 三分支、getCurrentPyKey、findLiveChannel、groupSites、mergeLiveChannel×2、EPG 属性四级、getPySiteKeys、配置文本/文件解析 |
| 差分 / 稳定性 / 负控 | 48 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`161cf3c1…`）；12 个负控全部检出 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B5d/apiconfig-helpers-report.json`：`status=PASS`，48 用例、0 差异、12 负控（pyLoader 守卫 1、jsLoader 守卫 2、super parse 名 1、parse_default 1、proxy 键 2、tvg-url 1、`.js` 1、img 正则 2、直播文本日志 3、`源` 前缀 1、ijk_codec 键 1、`.py` 键 1）。
- 官方 DEX：`classes.dex 609a159e…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_helpers_check` 7 项、`test_b_host20` 23 项与其余批次单测共 60 项全过。
- 提交：`272bef5`。
