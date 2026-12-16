# Kore Own build.20 第一阶段交接

当前状态：第一阶段完整发布构建 `final2` 已通过全部强制门禁并完成交付：四份 DEX、九套宿主回归（871 场景 / 14801 断言）、封包签名（v2/v3）、zipalign 与认证回读均通过，最终只读核验 PASS。首轮旧测试取类失败的报告仍保留为 FAIL。尚无 Android 实机验收结论。

本轮只完成第一阶段：在官方 build.20 基线上迁移既有 Own 宿主、Core、UI、Media3 和独立插件合同。第二阶段 S1 源码化重放保持暂停，原始大小非全屏字幕对齐问题也保持暂停。

## 版本与分发

| 组件 | 第一阶段目标 |
| --- | --- |
| 宿主 | `com.koreplay.ownapp`，versionName `1.6.0`，versionCode `1006001` |
| UI | Own `1.0.28`，基于官方 `1.0.19` |
| Media3 | Own `1.0.9`，使用官方 `1.0.8` 全量代码及资源 |
| 追剧 | Own `1.0.12`，重封官方 `1.0.11` |
| MPV | 保持 Own `1.0.9` |
| 其他 provider | 复用固定摘要的 ijk/java/node/nodeprojects/python/quickjs Own 包 |

发布使用独立 arm64 插件集；宿主按门禁保留官方归档的非目标成员，包括其既有原生库。宿主零内嵌插件、启动不播种；安装与插件导入不由构建脚本自动执行。

## 构建入口

在项目根目录运行：

```sh
python3 -B tools/build.py check release20
python3 -B tools/build.py build release20 \
  --work /tmp/rev-kore-release20-NEW \
  --out out/upstream-build20-20261215/release20-NEW
```

`--work` 和 `--out` 必须是新的独立路径。入口自动选择 [build-inputs20.json](../../tools/build-inputs20.json)。所有输入、编译工具、八项依赖库及 Own 签名身份都要通过固定摘要检查。签名材料只从批准的归档目录读取，不写入源码、证据归档或分发包。

[build_release20.py](../../tools/build_release20.py) 依次认证新准备输入，重新构建 host20/Core20/UI20，保存真实 DEX 与命令日志，再执行完整九套宿主回归。报告状态、真实字节、来源、独立预期及源码/依赖检查有任一失败时，不调用封包器。[package_build20.py](../../tools/package_build20.py) 在通过后重建实际导出/导入合同，检查跨提供方引用、资源与归档成员，重封 Core/UI/Media3/追剧，签名后执行 v2/v3、zipalign 和认证回读。

## 已独立确认的组件证据

下表是完整构建前已验收的候选证据，不替代完整构建内对新产物的九套回归。

| 范围 | 已确认结果 | 证据 |
| --- | --- | --- |
| 宿主 | 两份 DEX；公开 ABI、分包、版本/身份、不播种及完整语义回读通过 | [host20-build.json](../../out/upstream-build20-20261215/host20/manager-integration3/host20-build.json) |
| Core | 523 个类，9 个路由/品牌方法迁移，2964 个其他方法及 519 个非目标类保留 | [final1.json](../../out/upstream-build20-20261215/core20/final1.json) |
| UI | 9275 个类、42490 个非目标方法保留、60 个携带回调核验，27 个资源成员原字节保留 | [ui20-build.json](../../out/upstream-build20-20261215/ui20/full4/ui20-build.json) |
| 全屏进度门 | classic 与 cinema 入口/回调/渲染调用连接通过，模式 2 跳过进度子树 | [fullscreen-connectivity.json](../../out/upstream-build20-20261215/ui20/full4/fullscreen-connectivity.json) |
| 管理器实际回归 | 参考 53 + 候选 61 个场景，9870 项断言，独立预期和来源通过 | [manager.json](../../out/upstream-build20-20261215/host20/manager-replay3/manager.json) |
| 下载器实际回归 | 60 个场景、1307 项断言，完整 10 类/38 方法，4 项错误来源负控通过 | [downloader.json](../../out/upstream-build20-20261215/host20/downloader-replay1/downloader.json) |
| 跨组件合同预检 | 所有声明导入匹配真实 DEX，范围内跨提供方成员缺失为空 | [contract-precheck.json](../../out/upstream-build20-20261215/phase1-verification/contract-precheck.json) |
| 冻结前测试 | 90 项通过 | [测试日志](../../out/upstream-build20-20261215/phase1-verification/release20-source-freeze-controls.log) |

新一轮完整构建 `final2` 的宿主、Core 和 UI 组件均已通过并由主代理核对实际字节：[完整组件核验](../../out/upstream-build20-20261215/release20-phase1-final2/release20/reports/components-lead-verification.json) 绑定四份 DEX、组件报告、9275 个 UI 类、27 个原样资源与全部 690 份冻结源码；宿主另见 [host20 核验](../../out/upstream-build20-20261215/release20-phase1-final2/release20/components/host20/lead-verification.json)，Core 另见 [Core 核验](../../out/upstream-build20-20261215/release20-phase1-final2/release20/components/core20/lead-verification.json)。本轮九套回归与封包均已通过，见下节。

## 最终发布结果（final2）

以独立工作/输出目录完整重建并通过全部强制门禁；记录见 [release20-gates.json](../../out/upstream-build20-20261215/release20-phase1-final2/release20/release20-gates.json)、[package-record.json](../../out/upstream-build20-20261215/release20-phase1-final2/release20/package-record.json) 与 [最终只读核验](../../out/upstream-build20-20261215/final-review/final2-independent-audit.json)（SHA-256 `8c202fb5eb28aeefd8662ec9102dab64d2906800490ea9270dcc7b919e8b20e8`）。

- 版本身份：`com.koreplay.ownapp`，versionName `1.6.0`，versionCode `1006001`，签名证书 `dc00781f…`，宿主零内嵌插件、启动不播种。
- 四份 DEX：primary `46d707f8…`（9284264 字节）、secondary `1a53b28d…`（7389224 字节）、Core `92a5bcbb…`（839456 字节）、UI `a827f56d…`（9752232 字节）。
- 九套宿主回归全部 PASS：兼容性 106/376、插件系统 55/110、安装器 65/689、运行时 49/868、Bootstrap 138/591、管理器 114/9870、下载器 60/1307、模型 48/161、屏幕 236/829；合计 871 场景 / 14801 断言，全部绑定本轮精确双 DEX，失败套件数为 0。
- 封包：11 份产物通过真实字节/摘要绑定、认证回读、v2+v3 签名与 `zipalign -c -p 4`；`actualContracts=PASS`，跨提供方缺失成员为空，`phase1Only=true`、`s1SourcesUsed=false`。
- 交付：本体 `Kore-Own-build20-arm64.apk`（17385739 字节，`010519b8…`）放入 `/sdcard/Download/DSH-Go/kore/`；UI `1.0.28`（`1392b7ef…`）、Media3 `1.0.9`（`66f922bc…`）、追剧 `1.0.12`（`bfc81a3d…`）以及其余七个摘要未变插件放入 `/sdcard/Download/DSH-Go/kore插件/`。按 2026-12-09 用户确认的只保留最新约定，被替代的旧本体 build.13、UI 1.0.27、Media3 1.0.7、追剧 1.0.7 在复制并逐字节核验后清理；记录见 [交付核验](../../out/upstream-build20-20261215/phase1-verification/final2-delivery-verification.json)。
- 证据清理：[final2 工作目录清理](../../out/upstream-build20-20261215/takeover-cleanup/final2-work-cleanup.json) 逐文件归档并回读 1001 个文件后清理临时目录，回收 25740291 字节；产物、日志与报告保留在 `out/`。

独立核验脚本由只读核验代理编写；代理执行时两次遇到服务限流未运行，由主代理原样执行并修正了一处报告比较假设（适配套件独立报告与汇总行的 `archive` 字段语义不同），首轮失败记录保留为 `final2-independent-audit-failed1.json`。这只修正核验脚本，未改任何产物或生产源码。

## 测试适配与历史失败

管理器第一次实际回归因 dex2jar 生成的 `InnerClasses` 元数据同时带有 `final`/`abstract` 而失败。官方与候选 DEX 类标志一致。复用已有 JVM 适配器，只修改测试 JAR 中三个已限定元数据行的一个标志位；逐字节断言确认其他类头、成员与 Code 字节不变。实际 DEX 未改。

第二次管理器回归跑完 114 个场景，只发现一个从旧版复制的预期：build.20 的下载进度回调在状态不是 `DOWNLOADING` 时忽略晚到进度。官方和候选回调方法体一致；因此只修正候选测试预期，保留旧版参考预期及原失败报告，第三次重新完整运行后通过。两项归因见 [元数据归因](../../out/upstream-build20-20261215/host20/manager-replay1/metadata-attribution.json) 和 [进度保护归因](../../out/upstream-build20-20261215/host20/manager-replay2/late-progress-attribution.json)。

下载器先完成未改官方/参考校准，校准明确标注 `calibrationOnly=true,candidateExecution=false`。正式候选运行另有完整报告。校准发现 `$download$5$1` 是新超时路径的必要闭包成员，正式覆盖包含真实 1500ms 清理超时与晚到回调。

首轮完整发布构建重新生成了 host/Core/UI。其 [组件核验](../../out/upstream-build20-20261215/release20-phase1-final1/release20/reports/components-lead-verification.json) 绑定实际四份 DEX、27 个 UI 资源和全部 688 份冻结源码。完整九套中的兼容性、插件系统、Bootstrap、管理器、下载器、模型及屏幕通过。安装器和运行时在执行候选行为前被旧测试的主 DEX 假设挡住：build.20 把三个安装器目标类移到第二份 DEX，两个运行时入口分布在两份 DEX。其 [原始汇总](../../out/upstream-build20-20261215/host20/regression/run-l0h99xos/summary.json) 和 [失败归因](../../out/upstream-build20-20261215/phase1-verification/full1-failure-attribution.json) 保留；整体仍为 FAIL，没有签名封包。

双 DEX 适配只复用完整旧测试及其独立预期，将完整目标类按实际位置提取到测试 JAR，同时绑定两份输入摘要、类位置、原样复制记录和 JVM 来源。生产 DEX、分包与行为不因测试适配而修改。新的完整发布构建仍须重新执行全部九套。

适配后的单独实际回归通过：安装器 65 场景 / 689 项检查，运行时 49 场景 / 868 项检查；其中分别有 416、546 项两侧独立原预期检查。主代理验证了实际双 DEX、完整类、来源、依赖及源码摘要；原始/增强报告、完整测试 JAR、观察结果与类文件均保存在 [回归清单](../../out/host20/partition-replay1/partition-replay-summary.json) 和 [归档复核](../../out/host20/partition-replay1/lead-archive-verification.json)。这项通过证明测试适配可用，不替代新完整构建的九套回归。

失败报告、校准、通过结果、原始/适配 JAR 和日志均有保留。临时树完成逐文件摘要归档并复查进程命令行、工作目录和打开文件后才清理，完整构建的活动目录保持独立。

## 证据保留

- [修正后冻结清单](../../out/upstream-build20-20261215/phase1-verification/source-freeze2/verification.json)：690 个文件，归档 SHA-256 `ca69be580d25f8172ea4c5e903d1e81404b613c75f0f5d3e3c7c1c80158cd908`，105 项工具测试通过。首轮 688 文件[历史归档](../../out/upstream-build20-20261215/phase1-verification/frozen-source-archive.json)也保留。为重复构建保留旧源文件不表示启用第二阶段路径；各组件报告记录实际消费的文件。
- [组件证据清单](../../out/upstream-build20-20261215/takeover-cleanup/verified-components-evidence.json)：33515 个文件，归档 SHA-256 `68121e382ae29f978f60efa1d1c68731f474a46e1d0be4fe466f5a234220a59a`。组件报告内旧 `/tmp` 路径现为历史位置，内容在对应归档成员中。
- [管理器归档清单](../../out/upstream-build20-20261215/host20/manager-replay3/evidence-archive.json) 与 [下载器归档清单](../../out/upstream-build20-20261215/host20/downloader-replay1/evidence-archive.json) 绑定各次执行与清理记录。
- [逐轮接手记录](takeover-20261216.md) 保留历次失败、协调与进度；以顶部最新检查点为准。
- [团队任务原始盘点](../../out/upstream-build20-20261215/takeover-cleanup/team-task-inventory.json)：task-1 至 task-43 全文保留，SHA-256 `46c813c92a155c1f3d724aca699f2b12671771ceb8d07e561946573b9445e01e`。历史 37 条中 27 条已完成、10 条已删除，没有需补标的旧活跃任务；当前回归适配任务已由 lead 接管。
- [旧 S1 探针清理](../../out/upstream-build20-20261215/takeover-cleanup/prior-s1-probes-cleanup.json)：3072 个历史比较与调用点探针文件完整归档并逐项回读核验，SHA-256 `9aaffeb6ebc1cefc7b8c0a9d19927eeac11256096c9987334a891d784a807c07`；检查无进程占用后清理五个旧临时目录，回收 26635561 字节。这次维护不恢复第二阶段工作。
- [旧计划去重记录](../../out/upstream-build20-20261215/takeover-cleanup/timeline-duplicate-cleanup.json)：核对正式 S1-12e 报告、绑定与已完成的权威任务树后，将另一任务树残留的旧“release13-s1-12b 构建中”叶子退役。未把早期失败改为通过，未重跑历史 S1。

## 验证边界

已执行的 JVM 回归选取真实 DEX 的完整目标类并核对来源；Android、Compose、安装 IO、部分平台服务和下载传输使用明确记录的测试边界。它们不建立 Android/ART 装载、设备生命周期、实际渲染、真实网络或媒体播放的验收结果。

最终发布同时满足：完整构建成功、全部九套宿主回归通过、精确 DEX/组件报告/最终容器摘要一致、签名与认证回读通过；正式产物已按固定目录交付，剩余临时目录已核验后清理。以上均为静态与 JVM 证据，不建立设备验收。
