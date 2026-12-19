# build.20 阶段 B：B5e 宿主 ApiConfig 配置加载链源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B5e：宿主 `ApiConfig` 的配置加载链**——`loadConfig`/`loadLiveConfig` 两个入口、spider 选择 `getCSP`/`getPyCSP`/`getJsCSP`/`getLiveCSP`，以及 `setNodeSpiderFactory`/`getParseBeanList`，并把两个匿名 fetch 回调换成具名内部类。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 8 | `loadConfig(boolean, LoadConfigCallback, Activity)`、`loadLiveConfig(boolean, LoadConfigCallback)`、`getCSP(SourceBean)`、`getPyCSP(String)`、`getJsCSP(String)`、`getLiveCSP(String)`、`setNodeSpiderFactory(NodeSpiderFactory)`、`getParseBeanList()` |

类集合变化：**退役 `ApiConfig$1`、`ApiConfig$2`**，**新增 `ApiConfig$ConfigLoadCallbackImpl`、`ApiConfig$LiveConfigLoadCallbackImpl`**（2 增 2 退）；其余类逐字节不变，owner 只有这 8 个方法正文变化。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 新增 8 个方法正文、2 个具名内部类（非静态内部类，构造签名与匿名类一致，别名表 `B5E_ALIASES` 让调用图对照通过），以及 `ConfigFetchCallback`、`NodeSpiderFactory` 两个嵌套接口声明与 `volatile nodeSpiderFactory` 字段（参考字段为 `public volatile`，声明少了 `volatile` 会被字段修饰符保真检查拦下）。
- `fetchConfigAsync` 仍是编译桩（真实现用匿名类 `ApiConfig$3`，留待后续批次）；补齐 `MD5.encode`、`FileUtils.saveCache` 两个编译桩方法。
- `tools/b_host20.py` 增加批次 `B5e`，`BATCH_ORDER = ('B4','B5a','B5b','B5c1','B5c2','B5d','B5e')`；`ADDED_CLASSES` 扩为 B5c1 + B5e 两批的具名类。
- 保真：8 个方法 84 次调用 0 差异，字面量 0 差异。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5d 已验收产物 `609a159e…` |
| 候选 DEX | 同一 host20 构建加 B5e 的 serial 重建 `a8643401…` |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 的 8 个方法变化，类集合增减恰为声明的 2+2 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，重新装配 / dex2jar / FrameFix |
| 替身 | 40 个桩类（含新增的 `android.app.Activity`、`LocalConfigSources`、`FileUtils`、`MD5.encode`） |
| 执行器 | `configLoadExecutor` 经反射替换为记录式执行器：**不执行 Runnable**（不碰 OkHttp），从被捕获的 `ApiConfig$3` 里取出 `val$callback` 再驱动其 `success`/`error` 分支——两侧 `$3` 是同一个冻结类，被测回调即本批的具名类 |
| 已知限制 | `IPyLoader` 不在宿主 DEX，dex2jar 对未知接口会发 `invokevirtual`，因此夹具不触发参考侧的 `IPyLoader` 调用（`getPyCSP` 与 `getCSP` 的 `.py` 分支不直接跑；`getLiveCSP` 只测 `.js` 分支）；`loadConfig` 的 api 集合切换分支因 `HistoryHelper` 桩抛错而走到 `配置解析失败` 分支 |
| 用例 | 24 个夹具、22 项 sanity；覆盖空 url 快速失败、缓存命中、fetch 交接、回调 success/切换/切换 api/error、缓存回退、managed 源跳过缓存、`getCSP` 四路（node/js/js?/jar）、`getJsCSP`、`getLiveCSP`、`getParseBeanList`、`setNodeSpiderFactory` |
| 差分 / 稳定性 / 负控 | 24 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`0c9ac2ae…`）；8 个负控全部检出 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B5e/apiconfig-configload-report.json`：`status=PASS`，24 用例、0 差异、8 负控（api_url 键 8、`-1` 1、live_api_url 键 8、日志 7、`.js` 1、`.js?` 1、`""` 2、`.js` 1）。
- 官方 DEX：`classes.dex a8643401…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_configload_check` 8 项、`test_b_host20` 23 项全过。
- 提交：`d136705`。
