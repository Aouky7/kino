# build.20 阶段 B：B5a 宿主 ApiConfig 配置文本解析源码接管与双 DEX 回放

更新于 2026-12-18。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录第六批 **B5a：宿主 `ApiConfig` 的配置文本解析与地址换算**。这是盘点里 B5（配置加载/解析 24 个方法 + 回调）的第一个子批：先做不碰线程、网络和文件的那一半，便于在同一套受控 JVM 回放下先固化解析语义。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 13 | `trimJsonObject`、`extractQuotedAttr`、`clanToAddress`、`clanContentFix`、`fixContentPath`、`configUrl`、`parseApiCollection`、`FindResult`、`switchApiCollectionIfNeeded`、`clearApiLinesIfUnmatched`、`resetConfigData`、`closeQuietly`、`jarLoadWarning` |

候选相对参考的规范化对照（门禁 `batchBinding`）：1 个 owner 变化、13 个方法正文变化、非目标 owner 逐字节相同。B5 剩下的 `parseJson`（1756 行 smali）、`loadDefaultConfig`、`loadConfig`、`loadJar`×2、`loadJarAsync`、`jarLoader`、`downloadJarAsync`、`fetchConfigAsync`、`readConfigFile`、`replaceCache` 与 `$1`–`$7`、四个回调接口留到 B5b/B5c。

## 2. 接缝扩展

- `tools/b_host20.py` 增加批次 `B5a`（同一 owner、13 个方法、同一源码文件），`BATCH_ORDER = ('B4', 'B5a')`；B4 与 B5a 的方法集合互不相交（有单测固定）。
- 新增「编译期嵌套类型」规则：批次源码可以声明 shipped 类里已存在的嵌套类型（本批是 `ApiConfig$LoadConfigCallback`，13 个方法的签名要引用它），但这些类型**只用于编译**——被 DEX 化的仍然只有 `spec['sources']` 里的 owner；`stage_batch` 再核对每个嵌套类型都出现在参考 Smali 树里，防止用假的空壳顶替真实接口。
- 因此本批改动了宿主构建的第二个参数点，同时保持 `b_batches` 默认空时 phase-one 行为不变（`tools/test_build_host20.py`、`tools/test_b_release20.py` 仍全绿）。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B4 已验收产物 `00292cd1…`（9,284,124 字节） |
| 候选 DEX | 同一 host20 构建加 B5a 的 serial 重建 `f01d9757…`（9,284,036 字节） |
| 绑定检查 | 两侧完整反汇编后做结构化对照：只有 `ApiConfig` 变化、只有这 13 个方法正文变化 |
| 执行 JAR | 从各自 DEX 里切出 `ApiConfig` 与它的嵌套类型，重新装配、dex2jar、FrameFix `interface-static`，成为该侧的 side JAR；harness 断言 `ApiConfig` 的 CodeSource 就是这一个 JAR |
| 依赖来源 | Gson 来自固定 own 宿主 APK（`9828a8c5…`）的库 JAR；`LiveChannelGroup` 来自 phase 2 交付 core20（`db15885a…`）的 JAR |
| 替身 | `AES`、`DefaultConfig`、`HistoryHelper`、`RegexUtils`、`ControlManager`、`MediaUriResolver`、`android.util.Base64` 以及 B4 已有的 `SourceBean`/`IJKCode`/`MD5`/`LOG`/`AdBlocker`/`SourceViewModel`/`Hawk`/`Handler`/`Looper`/`TextUtils` 全部编译进 harness 目录并逐一声言 CodeSource；前七个是确定性替身，调用参数进观察字段 |
| 用例 | 50 个，129 条断言，冻结在 `ApiConfigConfigHarness` 内（观察值先按 smali 语义人工核对，再作为 `EXPECTATIONS` 常量固化） |
| 差分 | 每个用例的每个观察字段逐字节相同 |
| 稳定性 | 两侧各回放 5 次，10 份观察文件逐字节一致 |
| 负控 | 5 项，只改反汇编出来的参考树；另加未变异单类转换基线 |
| 无事件流 | 被测方法体是纯字符串/集合变换加 Hawk 记账：不建线程、不发网络、不碰 Android UI，因此没有 `events.main`/`events.pool` 分组和静默期 |

与 B4 的差异：B4 用整份宿主 DEX 的 JAR 回放；本批改用「只切被接管的 owner」的 JAR。理由是宿主主 DEX 有 1 万多类，整份 dex2jar + FrameFix 单侧约十分钟，而本批只执行 `ApiConfig` 一个类，其余被执行到的类型都是 harness 替身或固定 JAR；CodeSource 断言保证被执行的 `ApiConfig` 确实来自该侧 DEX。宿主 `ApiConfig` 还引用 Android/插件类型（`android.content.Context`、`com.github.catvod.crawler.JsLoader` 等），harness 仍以 `-noverify` 运行，每条实际执行路径照样在运行期解析自己的类。

## 4. 用例覆盖

| 入口 | 用例数 | 关键检查 |
| --- | ---: | --- |
| `trimJsonObject` | 5 | null、纯文本、前后缀、`}{`、嵌套对象 |
| `extractQuotedAttr` | 5 | 两个属性、缺失、未闭合引号、空白值 trim |
| `clanToAddress` | 3 | `clan://localhost/` 走 `ControlManager.getAddress(true)`、带主机名/端口、嵌套路径 |
| `clanContentFix` | 2 | `file://` 与 `clan://localhost/` 同时替换、无引用原样返回 |
| `fixContentPath` | 3 | `"../`、`"./` 触发替换与两次 `MediaUriResolver.resolve` 顺序、无相对引用直接返回 |
| `configUrl` | 7 | http 原样、裸地址补 `http://`、`file://`→`clan://`、`;pk;` 三段分支、`TempKey` 落值 |
| `parseApiCollection` | 8 | 混合数组（name+url、name+api、纯字符串、只有 name、空串、数字）、前后缀、`sites` 优先跳过、非数组、非法 JSON、空/null、对象/数组/null 混排 |
| `FindResult` | 5 | 已是 JSON 直返、无 key 走 trim、有 key 走 `AES.ECB`、base64 `**` 分支、`2423…2324…` 的 CBC 分支（含 `$#`/`#$` 切片与两处 `rightPadding`） |
| `switchApiCollectionIfNeeded` | 4 | 命中切换（写 api_line_list/api_url/api_history/live_api_url）、首行 URL 与当前一致返回 false、空集合返回 false、`live_api_url` 是别的地址时不改写 |
| `clearApiLinesIfUnmatched` | 3 | 命中保留、未命中清空并清 `api_line_source`、空列表直接返回 |
| `resetConfigData` | 1 | 七个字段、搜索表是否换新对象、Hawk `live_group_list` 重建 |
| `closeQuietly` | 3 | null、正常关闭、close 抛异常被吞 |
| `jarLoadWarning` | 1 | 日志文本、回调 notice/success 顺序 |

## 5. 门禁结果

| 项 | 结果 |
| --- | --- |
| 用例 / 断言 | 50 / 129 |
| harness 自校验 | 参考 0 失败、候选 0 失败 |
| 差分 | 0 处不同 |
| 稳定性 | 5×2 次回放，10 份观察文件逐字节一致（`7f962ef7876676ef62b81bcf16a4bafde994e421789afad911dcad822ebe3a3a`） |
| 负控 | 5/5 各自在指定用例上分歧；未变异单类转换基线与参考回放一致 |
| 绑定 | 1 个 owner / 13 个方法正文变化；非目标 owner 逐字节相同 |
| 输入绑定 | 报告 `sourceHashes` 覆盖 114 个源码/测试输入，与该批次提交时的树一致 |

负控明细：

| 变异 | 位置 | 检出用例 |
| --- | --- | --- |
| `apiconfig-parse-urls-key` | `parseApiCollection` 的 `"urls"` 键 | `parseApiCollection-*` 4 例、`switchApiCollection-*` 2 例 |
| `apiconfig-findresult-prefix` | `FindResult` 的 `"2423"` 前缀 | `FindResult-2423` |
| `apiconfig-clan-scheme` | `clanToAddress` 的 `clan://localhost/` | `clanToAddress-localhost`、`fixContentPath-relative`、`configUrl-file`、`configUrl-clan-local` 等 5 例 |
| `apiconfig-fixpath-clan` | `fixContentPath` 的 `clan://` 判定 | `fixContentPath-relative` |
| `apiconfig-jar-warning` | `jarLoadWarning` 的日志文本 | `jarLoadWarning-plain` |

## 6. 可复现性

同一输入（`/tmp/rev-kore-b1a/prep`、`B4+B5a`）在两个互不相同的目录各构建一次：

| 构建目录 | primary SHA-256 | 字节数 |
| --- | --- | --- |
| `/tmp/rev-kore-b5/build1-out` | `f01d9757ffeeb34908f45826e21facf9ccf47b469c1e80fcd8c2d8e693bf2fd5` | 9,284,036 |
| `/tmp/rev-kore-b5/build2-out` | 同左 | 同左 |

两次构建的 `host20-build.json`（去掉路径与命令字段）完全相同。secondary DEX 两次都是 `9283afb241c0c8c5629801803a26b3953407121b9e0b6d37322c02dd9017d2bd`（7,389,224 字节），与 B4 相同：B4/B5a 只改宿主主 DEX 里的 `ApiConfig`。

## 7. 边界与遗留

- 执行 JAR 是「被接管 owner 的子集」，不是整份宿主 DEX；绑定检查另外用完整反汇编覆盖全部 owner。
- `-noverify` 的原因同 B4：宿主类引用了不在 harness classpath 上的 Android/插件类型。
- 未执行 Android/ART、真实 Hawk、真实 AES、网络、插件装载或 UI；`AES`/`ControlManager`/`MediaUriResolver` 等是记录调用的确定性替身，验证的是「调用哪个方法、用什么参数、按什么顺序」。
- `parseJson`、`loadConfig`、jar 装载与四个回调接口仍是固定字节码（B5b/B5c）。
- 每个批次报告绑定的是**该批次提交时**的树；`b-src20/host-src/java/.../ApiConfig.java` 会随 B5b/B5c 继续增长，B4 报告的绑定对应提交 `e339e37`。
- 门禁报告存档：`out/upstream-build20-20261217/phaseB-replay/B5a/apiconfig-config-report.json`（`out/` 不入库）。