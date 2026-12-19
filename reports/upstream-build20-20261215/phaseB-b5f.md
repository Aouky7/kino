# build.20 阶段 B：B5f 宿主 ApiConfig 异步取配置与 jar 下载源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B5f：宿主 `ApiConfig` 的异步入口**——`fetchConfigAsync`、`loadJarAsync`、`downloadJarAsync` 三个提交方法，以及承接它们的 6 个匿名 Runnable 改成具名内部类。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 3 | `fetchConfigAsync(String, String, String, ConfigFetchCallback)`、`loadJarAsync(File, JarLoadCallback)`、`downloadJarAsync(String, boolean, File, JarDownloadCallback)` |

类集合变化：**退役 `ApiConfig$3`、`$3$1`、`$4`、`$4$1`、`$5`、`$5$1`**，**新增 `ConfigFetchRunnable`、`ConfigFetchResult`、`JarLoadRunnable`、`JarLoadResult`、`JarDownloadRunnable`、`JarDownloadResult`**（6 增 6 退）；其余类逐字节不变，owner 只有这 3 个方法正文变化。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java`：三个提交方法由编译桩改为真实实现，并新增 6 个具名内部类（非静态，构造签名与匿名类一致；`B5F_ALIASES` 让调用图对照通过）。
- 6 个内部类正文：`ConfigFetchRunnable`（OkHttp 请求、状态码与 managed 本地源提示、`FindResult`、`clanToAddress`/`clanContentFix`/`fixContentPath`、catch 取 message 或 toString、finally `closeQuietly(response.body())`、`mainHandler.post(ConfigFetchResult)`）；`JarLoadRunnable`（`file != null && exists` 才 `jarLoader().load`，异常记 `LOG.e("echo---jar Loader threw exception: " + msg)`，post 结果）；`JarDownloadRunnable`（`cache + ".tmp"`、`parent.mkdirs()`、删除已有 tmp、`User-Agent: okhttp/3.15`、img 分支 `getImgJar` + `LOG.i("echo---jar Response: " + text)`、字节流 16 KB 缓冲、`replaceCache(tmp, cache)`、finally 关流与失败删 tmp、post `(result, error)`）。
- 修正点：下载成功时 sealed 代码把 error 初始化为 `""`（不是 null），首次门禁因此出现 `complete:downloaded.jar:null` 对比 `complete:downloaded.jar:` 的差异；改为 `String error = ""` 后重建 DEX 通过。
- 新增编译桩：`okhttp3.Request`、`okhttp3.OkHttpClient`、`okhttp3.Call.execute`、`Response.code/isSuccessful`、`ResponseBody implements Closeable + byteStream()`、`OkHttp.client()`、`OkGoHelper.getDefaultClient()`。
- `tools/b_host20.py` 增加批次 `B5f`，`BATCH_ORDER` 扩到八批；`ADDED_CLASSES` 含 B5c1/B5e/B5f 三批的具名类。
- 保真：3 个方法 9 次调用 0 差异，字面量 0 差异。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5e 已验收产物 `a8643401…` |
| 候选 DEX | 同一 host20 构建加 B5f 的 serial 重建 `f30f1cc1…` |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 的 3 个方法变化，类集合增减恰为声明的 6+6 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，并从库 DEX 取 `okhttp3.Call` 一起装配（否则 dex2jar 会把 `invoke-interface` 错译成类调用），dex2jar + FrameFix |
| 替身 | 45 个桩类（新增 okhttp3 请求/响应链与 `OkHttp.client`、`OkGoHelper.getDefaultClient`） |
| 执行器 | 两个 executor 反射换成内联执行器（提交后立刻 `run()`），Handler 桩同步 `post()`，于是 runnable 的最终回调直接可见；okhttp3 双打按夹具给出状态码/正文/异常，**不连网** |
| 用例 | 17 个夹具、15 项 sanity；覆盖 fetch 成功/404/managed 404/空 body/异常/`clan://`、loadJar 成功/false/缺失/抛异常、download 成功/404/空 body/img 分支/img 无标记/异常/已有 tmp |
| 差分 / 稳定性 / 负控 | 17 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`4ea196dd…`）；5 个负控全部检出（executor 互换 6/4/7、参数互换 6、img 标志 2） |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B5f/apiconfig-async-report.json`：`status=PASS`，17 用例、0 差异、5 负控全检出。
- 官方 DEX：`classes.dex f30f1cc1…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_async_check` 8 项、`test_b_host20` 23 项及历史批次单测共 76 项全过。
- 提交：`974a632`。
