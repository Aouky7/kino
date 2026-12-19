# build.20 阶段 B：B5c1 宿主 ApiConfig jar 加载流程源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B5c1：宿主 `ApiConfig` 的 jar 加载流程**，即把配置里的 jar 地址变成可用的 `JarLoader`：`jarLoader`、`readConfigFile`、`replaceCache` 与 `loadJar` 的两个重载。B5 拆分的第一块。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 5 | `jarLoader()`、`readConfigFile(File)`、`replaceCache(File, File)`、`loadJar(boolean, String, LoadConfigCallback)`、`loadJar(boolean, String, LoadConfigCallback, int)` |

原流程经四个匿名类回调（`ApiConfig$6`、`$7`、`$7$1`、`$7$2`）。Java 载体无法命名匿名类，本批**退役这四个类、改发四个具名内部类**（`JarCacheLoadCallback`、`JarDownloadCallbackImpl`、`JarDownloadedCallback`、`JarCacheFallbackCallback`），宿主 DEX 内类集合净变化 0（4 出 4 进），其余类逐字节不变。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 新增 5 个方法正文（约 200 行）、4 个具名内部类与 `JarLoadCallback`/`JarDownloadCallback` 接口声明。
- 新增编译桩 `JarLoader`、`ExecutionGuard`、`LocalConfigSources`、`App`，补齐 `MD5.getFileMd5`、`LOG.e`。
- `tools/b_host20.py` 增加 `added`（同批 dex 并整类落盘）与 `retired`（白名单删除，其它类集合变动 fail closed）两类能力，并新增三项保真检查：
  - **声明保真**：载体编译出的每个成员必须以相同 descriptor 与相同 static/instance 种类存在。该项当场检出既有缺陷：`getLiveGroupIndex` 被声明成实例方法而封装体是 `static`，B5a/B5b 正文因此发出 `invoke-virtual`；已改回 `static`。
  - **字面量保真**：载体与封装体的 `const-string` 多重集必须相等（抓错误文案/键名）。
  - **调用图保真**：按操作多重集比对（顺序差异只记录）；`StringBuilder`/`concat`/`String.valueOf`/`toString` 折叠为一类，R8 下移调用目标按同签名归一。
- 载体必须拼写封装体被 R8 抹掉的 checked exception，故 `Throws` 注解在拼接时丢弃并计入报告（`readConfigFile` 1 处）。
- `build_host20` 集成：退役类从 Smali 树删除、新增类写到所属容器目录、宿主 DEX 由最终放置表解析、退役类在公开 ABI 校验中豁免。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5b 已验收产物 `7b2d2a93…` |
| 候选 DEX | 同一 host20 构建加 B5c1 的 serial 重建 `2b736039…` |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 的 5 个方法变化；类集合增减恰为声明的 4+4；`parseJson` 因 B5b 载体同步为 `!list.isEmpty()` 列入 `RESYNCED` 唯一豁免，并以 B5b 物化 harness 在旧/新 owner JAR 上回放 16 用例确认观察一致 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，重新装配 / dex2jar / FrameFix |
| 替身 | `App`/`Context`、`LocalConfigSources`、`MD5`、`LOG`、`FileUtils`、`ExecutionGuard`、`JarLoader`、`Handler`/`Looper`/`TextUtils`、`AdBlocker`/`DefaultConfig` 等 18 个桩类，全部断言 CodeSource |
| 执行器 | `jarLoadExecutor` 替换为记录式执行器：**不执行下载 Runnable**（不碰 OkHttp），只读出 url / img 标志 / 缓存路径并驱动其下载回调 |
| 用例 | 24 个夹具，16 项 sanity；覆盖 managed/unmanaged、md5 空/匹配/不匹配/带空格、`img+` 前缀、缓存命中/未命中、下载成功/失败/重试/重试耗尽、`readConfigFile`、`replaceCache`、`jarLoader` 懒加载 |
| 差分 / 稳定性 / 负控 | 24 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`4a2eb286…`）；7 个负控全部检出 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B5c1/apiconfig-loader-report.json`：`status=PASS`，24 用例、0 差异、7 负控（md5 分隔符 5、缓存目录 19、refresh 标签 13、img 前缀 1、start 标签 15、`.jar` 后缀 19、`readConfigFile` 编码 2）。
- 官方 DEX：`classes.dex 2b736039…`（9,283,904 字节），`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_b_host20` 23 项、`test_host_apiconfig_loader_check` 7 项、`test_build_host20` 11 项全过。
- 提交：`2fde032`（源码接管）与 `cf8ad15`（语义修正 + 门禁）。
