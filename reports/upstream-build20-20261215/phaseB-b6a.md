# build.20 阶段 B：B6a 宿主 ApiConfig node 配置与代理分发源码接管与双 DEX 回放

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B6a：宿主 `ApiConfig` 的 node 配置与代理分发**——`clearNodeSites`、`appendNodeSites`、`applyNodeConfig`、`proxyDirect`、`proxyBySiteKey`、`proxyLocal`。B6 拆分的前半（直播大方法留待 B6b）。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 6 | `clearNodeSites()`、`appendNodeSites(LinkedHashMap, JsonElement)`、`applyNodeConfig(String)`、`proxyDirect(Map)`、`proxyBySiteKey(SourceBean, String, Map)`、`proxyLocal(Map)` |

类集合变化：**退役 shipped 合成谓词类 `$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93`**，**新增 `ApiConfig$NodeJsSourcePredicate`**（1 增 1 退，名字里带 `$` 所以是 ApiConfig 的静态内部类）；其余类逐字节不变。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 新增 6 个方法正文与静态内部类 `NodeJsSourcePredicate`（`implements java.util.function.Predicate`，委托 `ApiConfig.isNodeJsSource`）。
- 新增编译桩：`Proxy.itv(Map)`、`coil3.$$ExternalSynthetic$kp$41e302…`（Kotlin `error()` → `IllegalArgumentException`）、`okio.$$ExternalSynthetic$kp$b9fadf2…`（Kotlin `require()`/`error()` → `IllegalStateException`）；补齐 `JarLoader.proxyInvoke`、`JsLoader.proxyInvoke`、`Spider.proxy`、`IPyLoader.proxyInvoke`、`pyLoader.proxyInvoke`、`JsonArray.add`、`JsonObject.add`，并把 `JsonParser` 加入批次桩列表。
- `tools/b_host20.py` 增加批次 `B6a`，`BATCH_ORDER` 扩到九批；`ADDED_CLASSES` 增加 B6a 的具名类。
- 保真：6 个方法 176 次调用 0 差异、字面量 0 差异（调用顺序差异 42 处，均为重建顺序，已记录不比较）。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5f 已验收产物 `f30f1cc1…` |
| 候选 DEX | 同一 host20 构建加 B6a 的 serial 重建 `60956a12…` |
| 绑定检查 | 两侧完整反汇编：只有 `ApiConfig` 的 6 个方法变化，类集合增减恰为声明的 1+1 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，dex2jar + FrameFix |
| 替身 | 47 个桩类。**参考侧的 `clearNodeSites` 仍调用 shipped 合成谓词**，因此 harness 在 `com.github.tvbox.osc.api` 包内提供同名谓词桩，转调两侧共用的 `ApiConfig.isNodeJsSource`；候选侧走新具名类 |
| 用例 | 31 个夹具、29 项 sanity；覆盖 node 源清理（含 home source 保持/清空）、`appendNodeSites` 九类输入（null/非数组/非对象/缺 key/空 key/缺 type/缺 api/非原始类型/hide+push 组合）、`applyNodeConfig`（空/空白/null → 「node 配置为空」；无站点 → 「接口返回 0 个站点」；正常/video 分组/nodejs_ 前缀 home）、`proxyDirect` 五态、`proxyBySiteKey` 五态、`proxyLocal` 九态（js/jar/直播 js/直播 jar/siteKey 四级回退） |
| 差分 / 稳定性 / 负控 | 31 用例逐字段 0 差异；两侧各 5 次共 10 份观察逐字节一致（`e2cf4d97…`）；6 个负控全部检出 |
| 已知限制 | `.py` 分支不驱动：`IPyLoader` 属 python provider 不在宿主 DEX，dex2jar 会把它译成 `invokevirtual`，参考侧会以 ICCE 失败（与 B5d 同一限制）。该分支由结构绑定与字面量/调用保真检查覆盖 |

## 4. 结果

- 门禁 `out/upstream-build20-20261217/phaseB-replay/B6a/apiconfig-proxy-report.json`：`status=PASS`，31 用例、0 差异、6 负控（home 字段 1、hide 键 1、parses 键 2、`go` 键 2、`api` 键 2、`player_is_live` 8）。
- 官方 DEX：`classes.dex 60956a12…`，`classes2.dex` 仍为 `9283afb2…`。
- 单测：`test_host_apiconfig_proxy_check` 8 项、`test_b_host20` 23 项及历史批次共 84 项全过。
- 提交：`3d2a3bd`。