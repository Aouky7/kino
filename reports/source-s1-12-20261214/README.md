# S1-12：`RoomDataManger` 收藏/历史门面与公共源工具源码接管

2026-12-15。**状态：已完成（本节范围）。** S1-12 把 Core 的 `RoomDataManger` 从固定 DEX 迁到可编辑 Java：1 个 owner 的 13 个声明方法（含 `<clinit>`）由源码编译回填，2 个 R8 合成 lambda 桥保持字节冻结；类壳、字段与类元数据保持冻结；双 DEX 行为回放 17 用例 / 67 断言 PASS，8 组真实字节码负控全部检出；一次全量 `release13` 重建通过，最终 core DEX、UI DEX、APK 与插件完成读回绑定。

`RoomDataManger` 是收藏与历史的静态门面：它持有 `vodInfoStrategy`（`RoomDataManger$1`，供 Gson 序列化时跳过指定字段）、读取 `Hawk` 的 `api_url` 当前历史 API、构造 Gson、规范化记录名，并把收藏/历史操作委派给 S1-1/S1-2 已接管的 `VodCollectStore` / `VodHistoryStore`；两个 D8 生成的 lambda 桥负责在 Room 事务里执行收藏写入/删除与历史写入。此前只有 4 个收藏 wrapper 与 3 个历史 wrapper 由源码接管，其余方法仍固定在 core DEX 中；本批把整个类的业务方法（13 个）换成源码输入，只保留 2 个合成 lambda 桥字节冻结。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`RoomDataManger.java`](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java>) | 13 个迁移方法：`<clinit>`（`vodInfoStrategy = new RoomDataManger$1()`）、`currentHistoryApi`（[:19](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L19>)）、`getVodInfoGson`（[:23](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L23>)）、`getVodRecordName`（[:27](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L27>)）、`setVodCollect`（[:34](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L34>)）、`insertVodCollect`（[:39](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L39>)）、`deleteVodCollect(I)`（[:43](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L43>)）、`deleteVodCollect(String, VodInfo)`（[:47](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L47>)）、`deleteVodCollectAll`（[:51](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L51>)）、`insertVodRecord`（[:55](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L55>)）、`getVodInfo`（[:61](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L61>)）、`saveHistory`（[:65](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L65>)）、`removeSameNameVodRecords`（[:69](<../../core-src/java/com/github/tvbox/osc/cache/RoomDataManger.java#L69>)） |
| `core-src/compile-stubs/`（22 个类） | 仅编译用 stub，不进 DEX：`VodInfo`、`VodCollectDao`、`VodRecordDao`、`VodCollectStore`、`VodHistoryStore`、`RoomDataManger$1`、两个 `$$ExternalSynthetic$kp$…` lambda 桥、`AppDataBase`、`AppDataManager`、`LiveData`、`RoomDatabase`、`Migration`、`SupportSQLiteDatabase`、`Gson`/`GsonBuilder`/`ExclusionStrategy`/`JsonElement`、`Hawk` 等；编译模型来源为已接管的 `VodCollect.java` 与 `VodRecord.java` |
| [`core_roomdata_check.py`](<../../host/tests/core_roomdata_check.py>) | 双 DEX 行为回放 runner：在隔离 JVM 中加载 reference/candidate 真实 DEX 字节码，独立 Python 语义模型自检，并带 8 个定点字节码负控 |
| [`RoomDataMangerHarness.java`](<../../host/tests/core_roomdata_jvm/RoomDataMangerHarness.java>) | 17 个用例的探针与记录事件；`fixtures/` 提供记录型 `VodCollectStore` / `VodHistoryStore` / Room / Gson / Hawk 替身 |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `compile_roomdata` / `stage_roomdata` / `verify_roomdata_reference`：javac（22 个 compile stub）→ d8 → baksmali，`ROOMDATA_SOURCE_METHODS` 的 13 个方法从源码拼接，`ROOMDATA_FROZEN_METHODS` 的 2 个 lambda 桥保持冻结；javac 生成的私有构造器作为编译脚手架丢弃 |
| [`build_release13.py`](<../../tools/build_release13.py>) | 门禁 `run_roomdata_regression` / `verify_roomdata_regression`：绑定 reference/candidate 精确字节、案件与断言清单、8 组负控、来源摘要 |
| [actual-roomdata-regression.json](actual-roomdata-regression.json) | 本轮差分报告（reference/candidate 双回放、17 步观察、8 组负控） |
| [release13-s1-12e-binding.json](release13-s1-12e-binding.json) | 本次全量构建绑定摘要（DEX/APK/插件哈希、门禁结果、限制） |

## T1 行为回放

| 侧 | DEX | 说明 |
| --- | --- | --- |
| reference | `3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0` | `tools/baselines/core-roomdata-s1.dex`，S1-11 最终 core，即 RoomDataManger 业务方法接管前的冻结基线；规范重建相等性由 `roomDataBaseline.referenceMatchesPreRoomDataRebuild=true` 确认 |
| candidate | `9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f` | 本批最终 core DEX（821528 字节，512 类） |

两侧各自用独立 classloader 执行真实字节码。17 个用例各产 1 个观察步，每步核对返回值、异常与记录事件，合计 67 条断言：

| 用例 | 覆盖点 |
| --- | --- |
| `static-init` | `<clinit>` 创建 `RoomDataManger$1` 并赋给 `vodInfoStrategy`，字段/类跳过位图符合参考 |
| `gson-build` | `getVodInfoGson` 以 `vodInfoStrategy` 调用 `GsonBuilder.addSerializationExclusionStrategy` 后 `create` |
| `gson-alt-strategy` | 替换静态字段后 `getVodInfoGson` 使用新策略，证明读取字段而非硬编码 |
| `current-api-default` | `api_url` 缺省值返回空串 |
| `current-api-trim` | `api_url` 前后空白被 trim |
| `current-api-null` | `Hawk.get` 返回 null 时抛 `NullPointerException` |
| `current-api-wrong-type` | `Hawk.get` 返回错误类型时抛 `ClassCastException` |
| `vod-record-name` | `info`/`name` 为 null、空白、前后空白、普通文本、含 emoji 名称的 trim 结果 |
| `collect-delegation` | 4 个收藏 wrapper（insert / delete by id / delete by info / delete all）委派 `VodCollectStore`，含 null 参数透传 |
| `history-delegation` | `getVodInfo` / `saveHistory` / `removeSameNameVodRecords` 委派 `VodHistoryStore` |
| `set-collect-true` | `collect=true` 时在 Room 事务中插入收藏并结束事务 |
| `set-collect-false` | `collect=false` 时在 Room 事务中按信息删除收藏并结束事务 |
| `set-collect-failure` | 事务体抛 `IllegalStateException` 时不结束事务，异常原样抛出 |
| `insert-record` | `AppDataBase.runInTransaction` 内取 `VodRecordDao` 并调用 `saveHistory`，事务结束 |
| `insert-record-failure` | 事务体异常时不结束事务，异常原样抛出 |
| `null-database-set` | `AppDataManager.get()` 返回 null 时 `setVodCollect` 抛 NPE |
| `null-database-record` | `AppDataManager.get()` 返回 null 时 `insertVodRecord` 抛 NPE |

`independentExpected`、`differential` 均为 `true`；reference 与 candidate 的观察序列差异为空。`convertedBytecodeIdentical=false` 符合预期：该 owner 由源码重新编译，再按方法拼接进冻结类壳，字节不等于参考字节但行为差分一致。

8 组负控只变异冻结 reference 的 Smali（不改 candidate DEX），回放全部检出：

| 负控 | 变异 |
| --- | --- |
| `roomdata-current-api-key` | `currentHistoryApi` 读取键由 `api_url` 改为 `api_url_x` |
| `roomdata-current-api-no-trim` | `currentHistoryApi` 不再 trim |
| `roomdata-record-name-no-trim` | `getVodRecordName` 不再 trim |
| `roomdata-collect-delete-all-dropped` | `deleteVodCollectAll` 不再委派 `VodCollectStore` |
| `roomdata-history-lookup-dropped` | `getVodInfo` 直接返回 null |
| `roomdata-set-collect-inverted` | `setVodCollect` 的 `collect` 分支取反 |
| `roomdata-insert-record-skips-transaction` | `insertVodRecord` 跳过 `runInTransaction` |
| `roomdata-gson-drops-field-strategy` | `getVodInfoGson` 传入 null 策略 |

## T2 源码接管

`RoomDataManger` 的 13 个业务方法（含 `<clinit>`）由源码编译回填，2 个 R8 合成 lambda 桥（`$r8$lambda$kdFnrFZuvtm9gAt8hE5269Fujk0` 与 `$r8$lambda$oGIzWxFQVFGXnchyW_rIXWwakDA`）保持参考字节；`vodInfoStrategy` 字段与类壳、修饰符、`<source>` 元数据保持参考形态。参考类没有构造器，javac 为 `private RoomDataManger()` 生成的 `<init>()V` 只是编译脚手架，拼接时丢弃，不进入最终 owner。

编译链为 `javac`（22 个 compile stub）→ `javac`（`RoomDataManger.java`）→ `d8` → `baksmali`；source DEX `e6832b31f030398761b7451d3997a5b31ba6c82057789ee2e492f94aa46572bc`，只含 `Lcom/github/tvbox/osc/cache/RoomDataManger;` 一个 owner，compile stub 不进入 source DEX 或最终 core。source JAR `aa1b300e8134698d9e9414e80a64b4f04f903c9bb0fe255caeac8c5b911bbbf6`，compile-stub JAR `61d6cbe9025840754202a3e33e2f9afd6ebff4580979fe3738ddbb2836fc084f`，编译出的类 `2b4aed17f982b0da62755ba838032ef91f57d50b632ee7dd649dacefa6db52b0`。

拼接方式为「冻结类壳 + 逐方法替换 13 个业务方法体」，每个方法声明与参考完全一致，并校验解析到的成员引用集合在迁移前后相同；2 个冻结 lambda 桥逐字节比对，类壳与字段元数据不被改写。13 个源码方法中 7 个编译结果与参考方法字节一致，6 个字节不同但行为差分一致。

## T3 差分

| 项 | 值 |
| --- | --- |
| reference core | `3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0`（512 类） |
| candidate core | `9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f`（512 类，821528 字节） |
| 变更 owner | 仅 `Lcom/github/tvbox/osc/cache/RoomDataManger;` |
| 源码方法 | 13 个（`<clinit>` + 12 个静态方法），其中 7 个与参考字节一致、6 个字节不同 |
| 冻结方法 | 2 个（R8 合成 lambda 桥，逐字节一致） |
| 非目标 owner | 511 个保持逐字节一致；无新增、无删除 owner |
| 类壳/字段 | `classShellAndFieldMetadataPreserved=true`，`vodInfoStrategy` 字段保持参考形态 |

相对 RoomDataManger 接管前的冻结基线，变更 owner 仅 `RoomDataManger`；`core13.json` 里的 `changedClassCount` 是相对官方上游的累计值，包含 S1-1/S1-2/S1-3/S1-4b/S1-6/S1-10/S1-11 等前序批次已接管的源码 owner，本批未在 RoomDataManger 之外引入差异。

## T4 全量构建与读回

`release13-s1-12e` 完整重建一次通过（`/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/out/source-s1-12-20261214/release13-s1-12e`）：

| 项 | 值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`，ui `1.0.27`，media3 `1.0.7`，mpv `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17139814 字节，`e39decc456d3be34585789c6123bb99cf0f72975b63c2aa2fcab467eb74f96f5` |
| 签名 | `dc00781f…`，`apksigner` 读回 v2 + v3（`apkSignaturesVerified [2, 3]`） |
| 对齐 | `zipalign -c -p 4` 通过（`zipalignVerified true`） |
| core DEX | `9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f`，821528 字节，512 类；APK `assets/koreplay/core.kpg` 336992 字节 `f577a82c1d0e274ff46f7b9ed8effab7f50d6e810f158bd34a762cd09ea6df98`，其 `protection.json.corePayload` 明文摘要 `e43be6c2946b9906cf03cea7c835e6b243fa0ab93c2e713b7ada739dce3a9849`，`files[0]` 指向 `classes.dex` 大小 821528 / 摘要 `9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f` |
| UI DEX | `11843b3d62b3a3a00c7c44602cd72e17a3cf3b1ef3e7300ecc515976f2da8f79`，9334276 字节；本轮 fresh 重建的 UI 源码产物，UI 源码范围未变 |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6160282 字节，`b194ab5516ad6326a068e77d8da1197ce60371c3dc53c7392d8d28fe8e8308c4`，成员表 `classes.dex` 大小 9334276 / 摘要 `11843b3d62b3a3a00c7c44602cd72e17a3cf3b1ef3e7300ecc515976f2da8f79` |
| media3 / mpv 插件 | `c1a068e8bdffb399eb5fcf88e835fa21cb52d50308bad0a03e8d197fbded1b2a`（14343772 字节）/ `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`（20754072 字节，未变化） |
| 引用闭合 | `actualReferenceClosure.missingMembers = []`（跨 provider 实际成员检查缺失 0） |
| 变更 APK 成员 | `AndroidManifest.xml`、`assets/koreplay/core.kpg`、`assets/koreplay/protection.json`、`assets/koreplay/protection.sig`、`classes.dex`、`classes2.dex`、`resources.arsc` |

打包读回（直接读取最终文件，不只看构建日志）：

1. 对最终目录的 `SHA256SUMS` 四个产物重算摘要，全部匹配。
2. 读取 APK 内 `assets/koreplay/protection.json`：`corePayload.size=336992`、`corePayload.sha256=f577a82c…`、`corePayload.plainSha256=e43be6c2…`，`corePayload.files[0].sha256=9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f`；APK 内实际 `core.kpg` 摘要与长度一致，`protection.sig` 存在（384 字节）。
3. 读取最终 UI 插件 `plugin.json`：`pluginVersion=1.0.27`，成员表 `classes.dex` 大小 9334276 / 摘要 `11843b3d62b3a3a00c7c44602cd72e17a3cf3b1ef3e7300ecc515976f2da8f79` 与最终 UI DEX 一致。
4. 对 `dex/core13/classes.dex` 单独 `baksmali` 确认 `RoomDataManger` owner 存在；对最终 APK 重跑 `apksigner verify --verbose --print-certs`（v2/v3 为 true，证书 `dc00781f…`）与 `zipalign -c -p 4`（通过）。
5. `build-record.json` 中 `release13-regression`、`core`、`history`、`sourcebean`、`appdata`、`historyhelper`、`roomdata`、`search`、`sourceLine`、UI 各门禁均 exit 0；`roomDataRegression.status=PASS`、`candidateCoreSha256=9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f`、`referenceCoreSha256=3e95f2cc…`。

同批门禁汇总：host 九套 651 用例 / 3858 断言 PASS；core 70/104（5 负控）；history 41 用例（6 负控）；SourceBean 62 用例（6 负控）；AppData 12/77（7 负控）；HistoryHelper 16/175（11 负控）；RoomDataManger 17/67（8 负控）；search 51/222（12 负控）；sourceLine 23 项（5 负控）；UI 可见来源 3/24（1 负控）、调度 75/840（4 负控）、历史 10/120（4 负控）、聚合 13/870（6 负控）、偏好 16/288（6 负控）、`SearchUiState` 50/200（9 负控）全部 PASS。工具单测 397 项全部 OK。

构建命令：

```bash
python3 -B tools/build.py build release13 \
  --work /tmp/rev-kore-release13-s1-12e \
  --out out/source-s1-12-20261214/release13-s1-12e
```

归档目录另有 [build-release13-s1-12e.log](build-release13-s1-12e.log)（完整构建日志）与 [SHA256SUMS](SHA256SUMS)。

## 限制

- 静态 DEX、归档、签名与声明契约门禁；Android/ART 未执行。
- 行为回放中的 Room、Gson、Hawk、Store 都是隔离 JVM 记录替身；没有 Android 代码、真实 Room/SQLite、真实 Hawk 磁盘存储或 SharedPreferences；`RoomDataManger` 的 UI/Compose 调用方未在本批动态执行。
- 8 组负控只改冻结 reference Smali，验证的是回放器检出能力，不修改最终 candidate DEX。
- 设备安装、真实网络与插件爬虫未运行（`deviceTestsExecuted=false`、`networkExecuted=false`）。
- 原始体积内嵌字幕问题仍在暂停状态，本批不声称新的修复或设备验收。
- 本批接管的是 `RoomDataManger` 的业务方法；其 2 个 R8 合成 lambda 桥仍冻结，`RoomDataManger$1`（Gson 排除策略）与 Room 生成的 `AppDataBase_Impl` / DAO 实现仍未源码化。
