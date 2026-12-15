# S1-10：`AppDataManager` 数据库生命周期源码接管

2026-12-14。**状态：已完成（本节范围）。** S1-10 把 Core 应用数据库生命周期与备份/恢复 seam 从固定 DEX 迁到可编辑 Java：`AppDataManager`、`AppDataManager$1`、`AppDataManager$2` 三个 owner 共 8 个方法由源码编译回填，4 个构造器/`<clinit>` 与字段、类壳保持冻结；双 DEX 行为回放 12 用例 / 77 断言 PASS，7 组真实字节码负控全部检出；一次全量 `release13` 重建通过，最终 core DEX、APK 与插件完成读回绑定。

`AppDataManager` 是应用 Room 数据库的唯一入口：双重检查单例初始化、`Room.databaseBuilder` 构建与 `TRUNCATE` 日志模式、1→2 迁移、透传 `RoomDatabase.Callback`、数据库文件名、备份关闭后复制、恢复关闭/删除/建目录/复制。此前这些成员固定在 core DEX 中；本批把它们换成源码输入，同时保持既有 owner 名、方法描述符、字段与调用 owner 不变。

## 输入

| 文件 | 作用 |
| --- | --- |
| [`AppDataManager.java`](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java>) | 5 个迁移方法：`init`（[:35](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java#L35>)）、`get`（[:45](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java#L45>)）、`dbPath`（[:61](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java#L61>)）、`backup`（[:65](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java#L65>)）、`restore`（[:83](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager.java#L83>)） |
| [`AppDataManager$1.java`](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager$1.java>) | 1→2 `Migration.migrate`（[:17](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager$1.java#L17>)）：`ALTER TABLE vodRecord ADD COLUMN apiUrl` 与 `(apiUrl, sourceKey, vodId)` 唯一索引 |
| [`AppDataManager$2.java`](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager$2.java>) | 构建器回调 `onCreate`（[:16](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager$2.java#L16>)）与 `onOpen`（[:21](<../../core-src/java/com/github/tvbox/osc/data/AppDataManager$2.java#L21>)），两者透传 `super` |
| `core-src/compile-stubs/` 下 11 个 stub | 仅编译用，不进 DEX：`Room`、`RoomDatabase`（含 `JournalMode`/`Builder`/`Callback`）、`Migration`、`SupportSQLiteDatabase`、`App`、`AppDataBase` / `AppDataBaseShape`、`FileUtils`、`LOG`、`org.xwalk.core.$$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad`（冻结日志合成类） |
| [`core_appdata_check.py`](<../../host/tests/core_appdata_check.py>) | 双 DEX 行为回放 runner：在隔离 JVM 中加载 reference/candidate 真实 DEX 字节码，独立 Python 语义模型自检，并带 7 个定点字节码负控 |
| [`AppDataHarness.java`](<../../host/tests/core_appdata_jvm/AppDataHarness.java>) | 12 个用例的探针与记录事件；`fixtures/`、`shapes/` 提供 Room / Context / App / FileUtils / DAO 记录替身 |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `compile_appdata` / `stage_appdata`：两段 javac（stub 与源码）→ d8 → baksmali，只拼接 8 个方法体；`APPDATA_FROZEN_METHODS` 显式冻结 4 个成员 |
| [`build_release13.py`](<../../tools/build_release13.py>) | 门禁 `run_appdata_regression` / `verify_appdata_regression`：绑定 reference/candidate 精确字节、案件与断言清单、负控、来源摘要 |
| [actual-appdata-regression.json](actual-appdata-regression.json) | 本轮差分报告（reference/candidate 双回放、12 步观察、7 组负控） |
| [release13-s1-10d-binding.json](release13-s1-10d-binding.json) | 本次全量构建绑定摘要（DEX/APK/插件哈希、门禁结果、限制） |

## T1 行为回放

| 侧 | DEX | 说明 |
| --- | --- | --- |
| reference | `2ccace53de39aa3f300ee59ca946acc3bd05b1257db0e11093e4429776196dcf` | `tools/baselines/core-appdata-s1.dex`，AppData 接管前的冻结 core 基线；其规范重建相等性由 `appdataBaseline.referenceMatchesPreAppDataRebuild=true` 确认 |
| candidate | `3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4` | 本批最终 core DEX（821 640 字节，512 类） |

两侧各自用独立 classloader 执行真实字节码。12 个用例各产 1 个观察步，每步核对返回值、异常与记录事件，合计 77 条断言：

| 用例 | 覆盖点 |
| --- | --- |
| `dbpath` | 常量文件名 `koreplay.v3.db` |
| `get-before-init` | 未 `init()` 时调用冻结日志合成类，该类抛出 `RuntimeException: AppDataManager is no init`；源码的 `return null` 分支保留在该调用之后 |
| `get-builds-once` | `Room.databaseBuilder(App, AppDataBase, dbPath)`、`TRUNCATE` 日志模式、迁移 1→2、回调注册、允许主线程查询；两个实例字段只构建一次，后续 `get()` 返回同一实例 |
| `migration` | 迁移起止版本 `1→2`，按顺序执行两条 SQL |
| `callback` | `onCreate` / `onOpen` 原样透传 `super` |
| `backup-missing` | 数据库文件不存在时不复制、返回 `false` |
| `backup-copies` | 文件存在时调用 `FileUtils.copyFile` 并返回 `true` |
| `backup-open` | 已打开实例先 `close()`，再复制 |
| `restore-existing` | 已打开实例先 `close()`，已存在的数据库文件先删除，再复制 |
| `restore-directory` | 现有数据库路径是目录时先删除，再复制 |
| `restore-missing-parent` | 父目录不存在时先 `mkdirs()`，再复制 |
| `restore-open` | 已打开实例先 `close()`，再走恢复 |

`independentExpected`、`differential`、`completeDexReplay`、`targetOriginsVerified` 均为 `true`；reference 与 candidate 的观察序列差异为空。

7 组负控只变异冻结 reference 的 Smali（不改 candidate DEX），回放全部检出：

| 负控 | 变异 |
| --- | --- |
| `appdata-db-path-suffix` | 数据库名后缀被改（`koreplay.v3x.db`） |
| `appdata-allow-uninitialized` | 未初始化时不再记录并报错，直接返回 `null` |
| `appdata-rebuild-each-get` | 取消实例缓存，每次 `get()` 重建数据库 |
| `appdata-skip-migration` | 跳过 1→2 迁移注册 |
| `appdata-backup-ignore-missing` | 数据库文件缺失时仍走复制/返回成功 |
| `appdata-restore-skip-copy` | 恢复时跳过复制步骤 |
| `appdata-callback-drops-super` | 回调不再透传 `super` |

## T2 源码接管

`AppDataManager` 的 5 个方法、`AppDataManager$1.migrate`、`AppDataManager$2.onCreate` / `onOpen` 共 8 个方法由源码编译回填。以下 4 个成员保持发放字节码，字段与类壳元数据也保持不变：

| 冻结成员 | 原因 |
| --- | --- |
| `AppDataManager.<clinit>()V` | 持有静态迁移实例与常量；保持与参考类相同的类初始化形态 |
| `AppDataManager.<init>()V` | 私有构造器，冻结类壳的一部分 |
| `AppDataManager$1.<init>(II)V` | 迁移构造器，仅转发 `super(start, end)` |
| `AppDataManager$2.<init>()V` | 回调默认构造器 |

编译链为 `javac`（11 个编译 stub）→ `javac`（3 个源码 owner）→ `d8` → `baksmali`；source DEX `318d189d9f10b635cac97fe69386d092b5bd38162c07e9a47e0e476d4ac56313`，只含 3 个目标 owner，编译 stub 不进入 DEX 或最终 core。`$1` 与 `$2` 的源码编译字节码与参考类逐字节相同（`convertedBytecodeIdentical=true`）；`AppDataManager` 主类采用「冻结类壳 + 只替换 8 个方法体」的拼接方式，方法体来自源码编译结果，类结构、字段与 4 个冻结成员保持参考形态。

两个形态要点：

- **方法调用 owner 按参考字节码显式收窄。** `backup` / `restore` 中把已打开实例赋给 `RoomDatabase`、把 `App.getInstance()` 赋给 `Context`，使 `close()` / `getDatabasePath()` 解析到参考类的声明 owner，而不是 `AppDataBase` / `App` 子类型；`get()` 中先调用冻结的 `$$ExternalSynthetic$kp$247f...` 日志合成方法（实际 DEX 中该方法抛出消息为 `AppDataManager is no init` 的 `RuntimeException`），并在其后保留 `return null` 分支。
- **`AppDataManager$1` / `$2` 以顶层类名编译。** 源码文件直接使用 `$1`、`$2` 类名，与参考 owner `Lcom/github/tvbox/osc/data/AppDataManager$1;`、`...$2;` 完全一致，避免 javac 嵌套类命名差异。

## T3 差分

| 项 | 值 |
| --- | --- |
| reference core | `2ccace53de39aa3f300ee59ca946acc3bd05b1257db0e11093e4429776196dcf`（512 类） |
| candidate core | `3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4`（512 类，821 640 字节） |
| 变更 owner | 仅 `AppDataManager`、`AppDataManager$1`、`AppDataManager$2` |
| 变更方法 | 8 个（`AppDataManager`: 5；`$1`: 1；`$2`: 2） |
| 非目标 owner | 509 个保持逐字节一致；无新增、无删除 owner |
| 冻结成员 | 4 个方法哈希与参考一致，`clinitFrozen=true` |

相对 AppData 接管前的冻结基线，变更 owner 仅上述 3 个；`core13.json` 里的 `changedClassCount=13` 是相对官方上游的累计值，包含 S1-1/S1-2/S1-3/S1-4b/S1-6 等前序批次已接管的源码 owner，本批未在 3 个 AppData owner 之外引入差异。

## T4 全量构建与读回

`release13-s1-10d` 完整重建一次通过（`out/source-s1-10-20261214/release13-s1-10d`）：

| 项 | 值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`，ui `1.0.27`，media3 `1.0.7`，mpv `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17 139 814 字节，`f667d4628e34610d580556e51caa3d2177a721364b4063f5174fb5665e9fac34` |
| 签名 | `dc00781f…`，`apksigner` 读回 v2 + v3（`apkSignaturesVerified [2, 3]`） |
| 对齐 | `zipalign -c -p 4` 通过（`zipalignVerified true`） |
| core DEX | `3abcd9c6…`，821 640 字节，512 类；APK `assets/koreplay/core.kpg` 337 115 字节 `0e350d1a…`，其 `protection.json.corePayload` 明文摘要 `c21104a4…`，`files[0]` 指向 `classes.dex` 大小 821 640 / 摘要 `3abcd9c6…` |
| UI DEX | `28f03bd6…`，9 334 276 字节；本轮 fresh 重建的 S1-9 UI 源码产物 |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6 160 272 字节，`40c23501…` |
| media3 / mpv 插件 | `78d19165…`（14 343 775 字节，新封包）/ `853eb507…`（20 754 072 字节，未变化） |
| 引用闭合 | `actualReferenceClosure.missingMembers = []`（跨 provider 实际成员检查缺失 0） |
| 变更 APK 成员 | `AndroidManifest.xml`、`assets/koreplay/core.kpg`、`protection.json`、`protection.sig`、`classes.dex`、`classes2.dex`、`resources.arsc` |

打包读回（直接读取最终文件，不只看构建日志）：

1. 对最终目录的 `SHA256SUMS` 四个产物重算摘要，全部匹配。
2. 读取 APK 内 `assets/koreplay/protection.json`：`corePayload.size=337115`、`corePayload.sha256=0e350d1a…`、`corePayload.plainSha256=c21104a4…`，`corePayload.files[0].sha256=3abcd9c6…`；APK 内实际 `core.kpg` 摘要与长度一致，`protection.sig` 存在（384 字节）。
3. 读取最终 UI 插件 `plugin.json`：`pluginVersion=1.0.27`，成员表 `classes.dex` 大小 9 334 276 / 摘要 `28f03bd6…` 与最终 UI DEX 一致；`contentSha256` 与 `payload.plainSha256` 均为 `919a0d5d…`，`payload.kpg` 实际摘要 `369b04b7…` 与清单一致。
4. 对 `dex/core13/classes.dex` 单独 `baksmali` 确认三个 AppData owner 存在；对最终 APK 重跑 `apksigner verify --verbose --print-certs`（v2/v3 为 true，证书 `dc00781f…`）与 `zipalign -c -p 4`（通过）。
5. `build-record.json` 中 `release13-regression`、`history`、`sourcebean`、`appdata`、`search`、`sourceLine`、UI 六套门禁均 exit 0；`appDataRegression.status=PASS`、`candidateCoreSha256=3abcd9c6…`、`referenceCoreSha256=2ccace53…`。

同批门禁汇总：host 九套 651 用例 / 3858 断言 PASS；core 70 / 104（5 负控）；history 41 用例（6 负控）；SourceBean 62 用例（6 负控）；AppData 12 / 77（7 负控）；search 51 / 222（12 负控）；sourceLine PASS；UI 可见来源 3 / 24、调度 75 / 840、历史 10 / 120、聚合 13 / 870、偏好 16 / 288、`SearchUiState` 50 / 200 全部 PASS。工具单测 357 项全部 OK（含 `test_core_appdata_check.py` 16 项、`test_build_release13.py` 31 项、`test_patch_core13.py` 29 项）。

归档目录另有 [build-release13-s1-10d-final.log](build-release13-s1-10d-final.log)（构建末尾）与 [SHA256SUMS](SHA256SUMS)。

## 限制

- 静态 DEX、归档、签名与声明契约门禁；Android/ART 未执行。
- 行为回放中的 Room、Context、App、FileUtils 与 DAO 都是隔离 JVM 记录替身；没有 Android 代码、真实 Room/SQLite 数据库文件 I/O 或真实 `App` 上下文。`get-before-init` 的异常由冻结 DEX 内的 `org.xwalk.core.$$ExternalSynthetic$kp$247f...` 合成类真实抛出；负控移除该调用后才会走到 `return null`。
- 7 组负控只改冻结 reference Smali，验证的是回放器检出能力，不修改最终 candidate DEX。
- 设备安装、真实网络与插件爬虫未运行（`deviceTestsExecuted=false`、`networkExecuted=false`）。
- 原始体积内嵌字幕问题仍在暂停状态，本批不声称新的修复或设备验收。
- `RoomDataManger` 完整类仍未恢复为源码；此前 S1-1/S1-2 只接管了收藏/历史 wrapper 方法与对应 Store owner。
