# build.20 阶段 B：B3 播放/推送地址解析源码接管与双 DEX 回放

更新于 2026-12-18。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录第三批 **B3：播放结果与推送地址解析链路**。范围取[阶段 B 类级盘点](<phaseB-inventory.md>)的「播放/地址/推送 21」分组，加其直接实例化的 6 个内部类，共 34 个方法。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SourceViewModel` | 21 | `getPlay`、`postPlayResult`、`normalizePlayerResult`、`mergePushHeaders`、`parseMarkedHeaders`、`createDirectPlayResult`、`createPushPlayResult`、`createPushDetail`、`createPushUrl`、`parsePushUrl`、`decodePushUrl`、`getFixUrl`×2、`getFixUrlDirect`、`containsHttpPushUrl`、`isHttpPushUrl`、`isCastPushUrl`、`isDirectPushVideo`、`isPushFallback`、`shouldDirectPlay`、`shouldSniffPushUrl` |
| `SourceViewModel$PushUrl` | 1 | `<init>` |
| `SourceViewModel$21` | 2 | 构造器、`run()`（spider 工作线程） |
| `SourceViewModel$21$1` | 2 | 构造器、`call()`（`Spider.playerContent`） |
| `SourceViewModel$22` | 4 | 构造器、`convertResponse`、`onError`、`onSuccess`（type 4 OkGo 回调） |
| `SourceViewModel$23` | 2 | 构造器、`run()`（主线程投递与过期丢弃） |
| `SourceViewModel$24` | 2 | 构造器、`call()`（extend 配置取回） |

盘点中的副作用与固定依赖在此批全部出现：OkGo/OkHttp 网络、`Spider.playerContent`、`Handler.post`、`LiveData.setValue`、`LOG`、`Hawk` 无关、`Md5`/`FileUtils`/`DefaultConfig`（见 §3）。宿主 `ApiConfig`、UI 调用点均未改动，本批只改 Core DEX 载荷。

## 2. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B2 已验收产物 `e8bce446…`（批次 `B1a+B1b+B2`，838,508 字节） |
| 候选 DEX | B3 源码构建 `0e319b4f…`（批次 `B1a+B1b+B2+B3`，838,044 字节） |
| 转换 | 两侧各自完整反汇编、dex2jar、FrameFix `interface-static`（class 49 无 StackMapTable），各自成 JAR |
| 受控执行 | `SourceViewModel`、`$21`、`$21$1`、`$22`、`$23`、`$24`、`$PushUrl`、`DefaultConfig` 与 `AbsXml`/`Movie` 系列 bean 从各自 JAR 加载；Gson 用固定 APK 库 JAR |
| 影类 | `Thunder`、catvod OkHttp、`android.net.Uri`、`ApiConfig`、`LOG`、`Spider` 是 harness 影类，并断言它们不从任一侧 JAR 加载 |
| 用例 | 46 个，146 条断言，冻结在 `PlayHarness` 内，两侧同一契约判分 |
| 差分 | 每个用例的每个观察字段必须逐字节相同 |
| 线程角色 | spider 应答发生在 `spThreadPool` 并经 handler 回到主线程，跨线程到达顺序是真竞态；事件按 `events.main`（回放驱动线程）与 `events.pool` 分组，HTTP 记录同样分 `requestsMain`/`requestsPool`，只比较各组自身的顺序 |
| 稳定性 | 两侧各回放 5 次，10 份观察文件必须逐字节一致 |
| 负控 | 5 项，只改反汇编出来的参考树，不动任一输入 DEX |

`elapsedMs=<digits>` 这类墙钟值在观察里归一为 `elapsedMs=*`；`playRequestSeq` 每例新建 view-model 从 0 起，`seq=` 因此仍可比。

## 3. 替身修正（B3 首次要求真实语义）

B3 的方法体解析 JSON、解码 Base64、按正则判断地址，原有替身会把行为「透传」掉，因此本批同时修正了三类替身：

- `android/util/Base64`：`push://b64:` 用 flag 2（NO_WRAP）解码，替身改为按真实字母表、填充与换行规则实现；透传替身会让 `decodePushUrl` 原样返回编码文本。
- `org/json/JSONObject` / `JSONArray`：新增 `new JSONObject(String)`、`new JSONArray(String)`、`optString`/`optInt`/`optJSONObject`/`keys` 与 JSON 渲染；新增最小解析器 `org/json/Json`。原替身只建 map，无法执行 `normalizePlayerResult` 与 type 4 解析。
- 编译桩与 fixture 替身：`Spider.playerContent`、`ApiConfig.getVipParseFlags`、`FileUtils.getRootPath`/`readFileToString`，以及 `SpiderDouble.playerContent` 的返回/抛错/vip flags 开关。

## 4. 用例覆盖

| 类别 | 用例 | 关键检查 |
| --- | --- | --- |
| 直接推送禁用 | `play-direct-push-disabled` | `resolvePushDetails=false` 时 `push://` 原样投递、不查源 |
| push_fallback | `sniff`、`direct-flag`、`direct-flag-sniffable`、`default-parse`、`video-no-sniff` | 嗅探解析 `@Headers=`、直连先于嗅探、同一 URL 换 flag 改变 parse |
| 源缺失 / type 0、1 | `play-missing-source`、`type0-video-empty-player`、`type0-page-with-player`、`type1-player-url` | null 源投递 null；播放器地址与视频格式决定 parse |
| type 4 | `okgo-success`、`okgo-error`、`ext-fetch` | 回调正文解析、HTTP 500 异常投递、extend 取回并入请求参数 |
| spider | `spider-success`、`empty-falls-back`、`throws`、`array-url` | 工作线程应答、空回退、异常日志、JSON 数组 URL 规范化 |
| 推送地址解析 | `decode-push-url-{scheme,base64,percent}`、`parse-marked-headers{,-malformed}`、`create-push-url-{plain,null}` | 三者解码路径、header 提取与畸形保留 |
| 判断 | `should-sniff-{html,video}`、`is-cast-push-url`、`contains-http-push-url{,-none}`、`is-http-push-url{,-null}`、`is-direct-push-video`、`is-push-fallback-{key,agent,plain}`、`should-direct-play{,-null-bean}` | 各判断的边界 |
| 推送详情 | `create-push-detail-{multi-line,unrecognised,sniff-first}` | 多行拆分、未识别提示、嗅探项优先 |
| 取配置 | `fix-url-{fetch,timed,warm-cache,direct-fetch,direct-too-long}` | 有界等待、热缓存、直取与超长保持 |

## 5. 门禁结果

| 项 | 结果 |
| --- | --- |
| 用例 / 断言 | 46 / 146 |
| harness 自校验 | 参考 0 失败、候选 0 失败 |
| 差分 | 0 处不同 |
| 稳定性 | 5×2 次回放，10 份观察文件逐字节一致（`ce26ac7d4e5785fce55d3aebdc880b3b7b5175d35c4168fccad96aaa9f2ad5b5`） |
| 负控 | 5/5 各自在指定用例上分歧 |
| 绑定 | 7 个 owner / 34 个方法变更；非目标 owner 逐字节相同 |
| 输入绑定 | 报告 `sourceHashes` 覆盖 49 个源码/测试输入，与提交后的工作树逐一致（0 处不符） |

门禁在最终文件上重跑一次后替换报告：首次运行期间 `android/util/Base64.java` 与 `tools/test_core_play_check.py` 被继续修改，报告的输入哈希因此没绑到最终版本。重跑结果与首次运行**逐字节相同**（46 用例的观察与 `ce26ac7d…` 稳定性哈希都不变），说明这两处修改不影响回放结论；报告现已绑定最终输入。

负控明细：

| 变异 | 位置 | 检出用例 |
| --- | --- | --- |
| `play-push-scheme` | `getPlay` 的 `push://` 前缀 | `play-direct-push-disabled` |
| `play-direct-flag` | `createPushPlayResult` 的「直连」判断 | `play-push-fallback-direct-flag-sniffable` |
| `push-marked-headers` | `parseMarkedHeaders` 的 `@Headers=` | `play-push-fallback-sniff`、`parse-marked-headers` |
| `push-decode-base64` | `decodePushUrl` 的 `b64:` | `decode-push-url-base64` |
| `player-video-scheme` | `normalizePlayerResult` 的 `video://` | `play-spider-array-url` |

`play-push-fallback-direct-flag-sniffable` 是本批新增的用例：同一可嗅探 HTML 地址在 `flag=直连` 时 parse 必须为 0，而默认 flag 时为 1，用来把「直连先于嗅探」这条分支与默认分支分开；没有它，`play-direct-flag` 变异体在全部用例上行为不变。

## 6. 可复现性

同一输入（`/tmp/rev-kore-b1a/prep`、S1 十批、`B1a+B1b+B2+B3`）在三个互不相同的目录各构建一次：

| 构建目录 | SHA-256 | 字节数 |
| --- | --- | --- |
| `/tmp/rev-kore-b3/b3cand` | `0e319b4f55b371ef0d958b1b31f83fd48bfc439d9305f2ffb404b07e5e7eeddd` | 838,044 |
| `/tmp/rev-kore-b3/rep1` | 同左 | 838,044 |
| `/tmp/rev-kore-b3/rep2` | 同左 | 838,044 |

在当前 `tools/b_core20.py`（已包含 B3 定义）下重建 `B1a+B1b+B2`，仍得到 `e8bce446…`，说明新增批次没有改变前序阶段的产物。

## 7. 边界与限制

- 只做受控 JVM 回放：不执行 Android/ART、真实网络、播放器、插件提供方或 UI；`Handler`、`LiveData`、OkGo、Hawk、Spider 均为替身。
- 线程交错只比较各线程自身的事件顺序；扁平到达顺序是竞态，不进入判分。
- `elapsedMs` 归一化，`seq` 每例从 0 起，因此这两项不承担「跨用例唯一性」证据。
- 本批不改变 `ApiConfig`、`SearchViewModel` 或其他 owner；Core 其余 41 个主类方法与 27 个内部类仍在后续批次。
- 尚无 Android 实机播放结论。

## 8. 证据路径

- 门禁报告：`out/upstream-build20-20261217/phaseB-replay/B3/play-report.json`（`out/` 不入库，与既有做法一致）
- 用例 fixture SHA-256：`b3bea2ea3465ff1a3f1c86b26a57b47bc7cc30726e23136be0efac26d25f63f0`
- harness 源文件摘要、转换 JAR 摘要、负控与稳定性文件摘要均记录在同一报告的 `sourceHashes`、`replays`、`negativeControls`、`stability` 字段
- 工具自测：`tools/test_core_play_check.py`（15 项）