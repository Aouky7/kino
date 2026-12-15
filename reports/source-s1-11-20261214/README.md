# S1-11：`HistoryHelper` 搜索/线路历史与 API 线路工具源码接管

2026-12-14。**状态：已完成（本节范围）。** S1-11 把 Core 的 `HistoryHelper` 从固定 DEX 迁到可编辑 Java：1 个 owner 的全部 10 个声明方法（含 `<clinit>`）由源码编译回填，类壳、字段与类元数据保持冻结；双 DEX 行为回放 16 用例 / 175 断言 PASS，11 组真实字节码负控全部检出；一次全量 `release13` 重建通过，最终 core DEX、UI DEX、APK 与插件完成读回绑定。

`HistoryHelper` 是搜索历史、API 历史、直播 API 历史、API 线路字符串编解码/合并及清理的静态工具类，底层通过 `Hawk` 读写 `search_history`、`api_history`、`live_api_history`、`api_line_list`、`api_line_source`。此前整个类固定在 core DEX 中；本批把它换成源码输入，保持 owner 名、方法描述符、字段、类壳与所有调用 owner 不变。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`HistoryHelper.java`](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java>) | 10 个迁移方法：`setSearchHistory`（[:17](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L17>)）、`clearSearchHistory`（[:27](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L27>)）、`setLiveApiHistory`（[:31](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L31>)）、`setApiHistory`（[:42](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L42>)）、`buildApiLine`（[:53](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L53>)）、`getApiLineName`（[:68](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L68>)）、`getApiLineUrl`（[:79](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L79>)）、`mergeApiLines`（[:90](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L90>)）、`clearApiLineList`（[:105](<../../core-src/java/com/github/tvbox/osc/util/HistoryHelper.java#L105>)）与 `<clinit>`（`hisNumArray = {30, 50, 100}`） |
| [`Hawk.java`](<../../core-src/compile-stubs/com/orhanobut/hawk/Hawk.java>) | 仅编译用 stub，不进 DEX：`Hawk.get(String, T)` / `Hawk.put(String, T)`；已按参考类收窄到静态声明 |
| [`core_historyhelper_check.py`](<../../host/tests/core_historyhelper_check.py>) | 双 DEX 行为回放 runner：在隔离 JVM 中加载 reference/candidate 真实 DEX 字节码，独立 Python 语义模型自检，并带 11 个定点字节码负控 |
| [`HistoryHelperHarness.java`](<../../host/tests/core_historyhelper_jvm/HistoryHelperHarness.java>) | 16 个用例的探针与记录事件；`fixtures/` 提供记录型 `Hawk` 替身 |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `compile_historyhelper` / `stage_historyhelper`：javac（1 个 compile stub）→ d8 → baksmali，`HISTORYHELPER_METHODS` 的 10 个方法全部从源码拼接；javac 生成的私有构造器作为编译脚手架丢弃 |
| [`build_release13.py`](<../../tools/build_release13.py>) | 门禁 `run_historyhelper_regression` / `verify_historyhelper_regression`：绑定 reference/candidate 精确字节、案件与断言清单、11 组负控、来源摘要 |
| [actual-historyhelper-regression.json](actual-historyhelper-regression.json) | 本轮差分报告（reference/candidate 双回放、16 步观察、11 组负控） |
| [release13-s1-11b-binding.json](release13-s1-11b-binding.json) | 本次全量构建绑定摘要（DEX/APK/插件哈希、门禁结果、限制） |

## T1 行为回放

| 侧 | DEX | 说明 |
| --- | --- | --- |
| reference | `3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4` | `tools/baselines/core-historyhelper-s1.dex`，S1-10 最终 core，即 HistoryHelper 接管前的冻结基线；规范重建相等性由 `historyHelperBaseline.referenceMatchesPreHistoryHelperRebuild=true` 确认 |
| candidate | `3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0` | 本批最终 core DEX（821 560 字节，512 类） |

两侧各自用独立 classloader 执行真实字节码。16 个用例各产 1 个观察步，每步核对返回值、异常与记录事件，合计 175 条断言：

| 用例 | 覆盖点 |
| --- | --- |
| `static-init` | `hisNumArray` 为 `[30, 50, 100]` |
| `build-api-line` | null/空白、前导尾随空格、空 name 回退 url、行内多 tab 保留 |
| `parse-api-line` | null、无 tab、多 tab、空名/空 URL，name 与 url 均 trim |
| `merge-api-lines` | 按 URL 去重、首组优先保留原行、跳过空 URL、保持顺序 |
| `search-history-default` | 缺省空表、`search_history` 读取与写回事件 |
| `search-history-move-front` | 已存在项移除后移到最前 |
| `search-history-cap` | 超过 30 条裁到 30 条 |
| `search-history-null` | 允许 null 项并落盘 |
| `clear-search-history` | 只写入空 `ArrayList`，不读取 |
| `api-history` | 新增项插入最前并写回 |
| `api-history-existing-no-move` | 已存在项不移动，只读后写回原列表 |
| `api-history-cap` | 超过 30 条裁到 30 条 |
| `live-api-history` | 新增项插入最前并写回 |
| `live-api-history-cap` | 超过 30 条裁到 30 条 |
| `clear-api-line-list` | `api_line_list` 写入空 `ArrayList`，`api_line_source` 写入空串 |
| `hawk-wrong-type` | `Hawk.get` 返回错误类型时抛 `ClassCastException` |

`independentExpected`、`differential`、`completeDexReplay`、`targetOriginsVerified` 均为 `true`；reference 与 candidate 的观察序列差异为空。`convertedBytecodeIdentical=false` 符合预期：该 owner 由源码重新编译，再按方法拼接进冻结类壳，字节不等于参考字节但行为差分一致。`targetBytecode` 中 reference/candidate 的类与 Smali 摘要分别记录在报告中。

11 组负控只变异冻结 reference 的 Smali（不改 candidate DEX），回放全部检出：

| 负控 | 变异 |
| --- | --- |
| `historyhelper-clinit-limits` | `<clinit>` 上限常量被改（`0x1e` → `0x1f`） |
| `historyhelper-build-separator` | `buildApiLine` 分隔符由 `\t` 改为 `:` |
| `historyhelper-parse-name-chop` | `getApiLineName` 截取起点被改（0 → 1） |
| `historyhelper-parse-url-no-trim` | `getApiLineUrl` 不再 trim |
| `historyhelper-merge-overwrites-duplicates` | `mergeApiLines` 取消 URL 去重判断 |
| `historyhelper-search-history-append` | 搜索历史改为追加而非插到最前 |
| `historyhelper-search-history-cap-threshold` | 搜索历史上限判断阈值被改（30 → 31） |
| `historyhelper-api-history-key` | API 历史读写键被改（`api_history_x`） |
| `historyhelper-live-api-history-key` | 直播 API 历史读写键被改（`live_api_history_x`） |
| `historyhelper-clear-search-key` | 清空搜索历史写入键被改（`search_history_x`） |
| `historyhelper-clear-api-line-source` | 清空线路时 `api_line_source` 写入值改为 `"x"` |

## T2 源码接管

`HistoryHelper` 的全部 10 个声明方法（含 `<clinit>`）由源码编译回填，无冻结方法；`hisNumArray` 字段与类壳、修饰符、`<source>` 元数据保持参考形态。javac 为该抽象类生成的私有 `<init>()V` 只是编译脚手架，拼接时丢弃，不进入最终 owner。

编译链为 `javac`（1 个编译 stub `Hawk`）→ `javac`（`HistoryHelper.java`）→ `d8` → `baksmali`；source DEX `54d5698ac83eb8e2a093921a1d59e20208ce02d4b8d70e01978c8005454727e7`，只含 `Lcom/github/tvbox/osc/util/HistoryHelper;` 一个 owner，编译 stub 不进入 source DEX 或最终 core。source JAR `55d8f68b…`，compile-stub JAR `6f621705…`，编译出的类 `ac908762…`。

拼接方式为「冻结类壳 + 逐方法替换全部 10 个声明方法体」，每个方法声明与参考完全一致，并校验解析到的成员引用集合在迁移前后相同；类壳与字段元数据不被改写。

## T3 差分

| 项 | 值 |
| --- | --- |
| reference core | `3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4`（512 类） |
| candidate core | `3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0`（512 类，821 560 字节） |
| 变更 owner | 仅 `Lcom/github/tvbox/osc/util/HistoryHelper;` |
| 变更方法 | 10 个（`<clinit>` + 9 个静态方法） |
| 冻结方法 | 0 个 |
| 非目标 owner | 511 个保持逐字节一致；无新增、无删除 owner |
| 类壳/字段 | `classShellAndFieldMetadataPreserved=true`，`hisNumArray` 字段保持参考字节码 |

相对 HistoryHelper 接管前的冻结基线，变更 owner 仅 `HistoryHelper`；`core13.json` 里的 `changedClassCount=14` 是相对官方上游的累计值，包含 S1-1/S1-2/S1-3/S1-4b/S1-6/S1-10 等前序批次已接管的源码 owner，本批未在 HistoryHelper 之外引入差异。

## T4 全量构建与读回

`release13-s1-11b` 完整重建一次通过（`out/source-s1-11-20261214/release13-s1-11b`）：

| 项 | 值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`，ui `1.0.27`，media3 `1.0.7`，mpv `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17 139 814 字节，`6241a4bbd602dc344f93c705e7d0597505e92867377b18109776fab2931278b6` |
| 签名 | `dc00781f…`，`apksigner` 读回 v2 + v3（`apkSignaturesVerified [2, 3]`） |
| 对齐 | `zipalign -c -p 4` 通过（`zipalignVerified true`） |
| core DEX | `3e95f2cc…`，821 560 字节，512 类；APK `assets/koreplay/core.kpg` 337 024 字节 `4d59375f…`，其 `protection.json.corePayload` 明文摘要 `3104b7a1…`，`files[0]` 指向 `classes.dex` 大小 821 560 / 摘要 `3e95f2cc…` |
| UI DEX | `918e648a…`，9 334 276 字节；本轮 fresh 重建的 S1-10 UI 源码产物，UI 源码范围未变 |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6 160 267 字节，`6239c502…`，成员表 `classes.dex` 大小 9 334 276 / 摘要 `918e648a…` |
| media3 / mpv 插件 | `a0671df2…`（14 343 770 字节）/ `853eb507…`（20 754 072 字节，未变化） |
| 引用闭合 | `actualReferenceClosure.missingMembers = []`（跨 provider 实际成员检查缺失 0） |
| 变更 APK 成员 | `AndroidManifest.xml`、`assets/koreplay/core.kpg`、`assets/koreplay/protection.json`、`assets/koreplay/protection.sig`、`classes.dex`、`classes2.dex`、`resources.arsc` |

打包读回（直接读取最终文件，不只看构建日志）：

1. 对最终目录的 `SHA256SUMS` 四个产物重算摘要，全部匹配。
2. 读取 APK 内 `assets/koreplay/protection.json`：`corePayload.size=337024`、`corePayload.sha256=4d59375f…`、`corePayload.plainSha256=3104b7a1…`，`corePayload.files[0].sha256=3e95f2cc…`；APK 内实际 `core.kpg` 摘要与长度一致，`protection.sig` 存在（384 字节）。
3. 读取最终 UI 插件 `plugin.json`：`pluginVersion=1.0.27`，成员表 `classes.dex` 大小 9 334 276 / 摘要 `918e648a…` 与最终 UI DEX 一致；`contentSha256` 与 `payload.plainSha256` 均为 `e777500e…`，`payload.kpg` 实际摘要 `3f3812ac…` 与清单一致。
4. 对 `dex/core13/classes.dex` 单独 `baksmali` 确认 `HistoryHelper` owner 存在；对最终 APK 重跑 `apksigner verify --verbose --print-certs`（v2/v3 为 true，证书 `dc00781f…`）与 `zipalign -c -p 4`（通过）。
5. `build-record.json` 中 `release13-regression`、`core`、`history`、`sourcebean`、`appdata`、`historyhelper`、`search`、`sourceLine`、UI 各门禁均 exit 0；`historyHelperRegression.status=PASS`、`candidateCoreSha256=3e95f2cc…`、`referenceCoreSha256=3abcd9c6…`。

同批门禁汇总：host 九套 651 用例 / 3858 断言 PASS；core 70/104（5 负控）；history 41 用例（6 负控）；SourceBean 62 用例（6 负控）；AppData 12/77（7 负控）；HistoryHelper 16/175（11 负控）；search 51/222（12 负控）；sourceLine 23 项（5 负控）；UI 可见来源 3/24（1 负控）、调度 75/840（4 负控）、历史 10/120（4 负控）、聚合 13/870（6 负控）、偏好 16/288（6 负控）、`SearchUiState` 50/200（9 负控）全部 PASS。工具单测 378 项全部 OK（含 `test_core_historyhelper_check.py` 16 项、`test_build_release13.py` 31 项、`test_patch_core13.py` 32 项）。

构建命令：

```bash
python3 -B tools/build.py build release13 \
  --work /tmp/rev-kore-release13-s1-11b \
  --out out/source-s1-11-20261214/release13-s1-11b
```

归档目录另有 [build-release13-s1-11b-final.log](build-release13-s1-11b-final.log)（完整构建日志）与 [SHA256SUMS](SHA256SUMS)。

## 限制

- 静态 DEX、归档、签名与声明契约门禁；Android/ART 未执行。
- 行为回放中的 `Hawk` 是隔离 JVM 记录替身；没有 Android 代码、真实 Hawk 磁盘存储或 SharedPreferences；`HistoryHelper` 的 UI/Compose 调用方未在本批动态执行。
- 11 组负控只改冻结 reference Smali，验证的是回放器检出能力，不修改最终 candidate DEX。
- 设备安装、真实网络与插件爬虫未运行（`deviceTestsExecuted=false`、`networkExecuted=false`）。
- 原始体积内嵌字幕问题仍在暂停状态，本批不声称新的修复或设备验收。
- `RoomDataManger` 完整类仍未恢复为源码；此前 S1-1/S1-2 只接管了收藏/历史 wrapper 方法与对应 Store owner。
