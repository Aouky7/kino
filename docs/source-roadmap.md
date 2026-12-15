# 后续开发计划：源码化与可复现构建

更新于 2026-12-15。E1、E2、同机恢复的隔离 ARM64 用户空间构建和 S1-0 至 S1-14 的计划范围已完成。[当前工程候选](<../reports/source-s1-14-20261215/release13-s1-14d-binding.json>)为 `release13-s1-14d`。[本次 E3 构建](<../reports/source-e3-20261215/README.md>)与宿主共享内核/PRoot 挂载，独立机器/VM 仍待执行；后续可先推进 S1 详情/播放业务盘点，再按需安排 S2、S3、P2-E。

用户本轮反馈“当前功能都没什么问题”。据此将后续主线确定为：**保持现有使用行为，逐模块把固定业务实现替换为可编辑、可编译并进入正式产物的源码**。该反馈记录当前使用感受；具体安装版本尚未核对，原候选及历史验收身份继续以 [LATEST.json](<../LATEST.json>) 为准。

## 接手顺序

先按[交接入口](<HANDOFF.md#1-接手入口>)核对工作树、Git 状态和材料。主控按依赖拆批，给每个执行者限定材料、修改范围和完成标准；独立任务并行，集成后记录证据再推进下一个依赖节点。

## 执行组织

用户要求后续由主控规划并分发子代理或智能体团队。主控负责取舍、任务依赖、写范围协调、审阅最终 diff 和集成验收；实施、分析与验证按独立任务分发。

- E2 实施代理只修改夹具工具及其自包含测试；S1-0 分析代理只输出收藏闭环证据，两路并行。
- 独立审查成员检查构建配置与回归门禁，产出问题及证据；主控汇总文档。
- S1-0 锁定目标后，分别分发业务源码实现与原行为/合成数据回归准备；两者共享已冻结 Interface，写目录分离。集成和完整构建在两路输入稳定后执行。
- 同一生产文件由单一执行者负责。构建执行前冻结被绑定源码；运行期间的其他任务限于不影响该构建快照的材料。审查发现的问题先收敛再派修复，不让多个代理同时改同一处。
- 每项回报须包含实际改动、执行命令、产物/来源摘要、验证结果与剩余边界。未执行的设备验证保持原状态。

## 批次与完成标准

| 顺序 | 批次 | 本批交付 | 完成标准 |
| --- | --- | --- | --- |
| 1 | E1：贯通路径配置 | 父构建、回归器、九套测试、依赖快照与续跑检查使用同一份最终解析配置 | 非默认位置运行 fresh 九套实际 DEX 回归；默认路径仍可用；报告记录实际路径与摘要，配置或依赖变化时停止复用旧结果 |
| 2 | E2：测试夹具独立生成 | 自包含工具测试与真实装配检查分组，后者有可指定位置、可复现的生成入口 | 无历史生成目录时自包含测试可运行；固定输入备齐后装配检查可生成并执行；缺依赖准确报告，原负向语义检查仍检出差异 |
| 3 | S1-0：业务盘点 | 首个业务闭环的入口、实际调用点、模型、存储、外部依赖及目标/保留类清单 | 形成可实施的类级范围、原行为对照和回归设计，明确产物属于宿主、core 还是 UI；下一批目标唯一确定 |
| 4 | S1-1：首个业务闭环源码化 | 首选收藏读写闭环；依赖盘点后锁定实际范围 | 当前源码进入正确最终 DEX；增删读、重复项、空数据及失败行为与原实现对照；旧数据可读取，非目标内容保持 |
| 5 | S1-2：历史与播放位置 | `VodRecord` / `VodHistoryStore` 与历史 wrapper | 当前源码进入 core；历史 JSON、续播字段、同名清理及异常行为对照通过 |
| 6 | S1-3：SourceBean 与源配置 | `SourceBean`、`ApiLine` / `ApiLineCodec` / `ApiLineStore` 与两个 UI 委派方法 | 当前源码进入 core/UI；62/62 SourceBean、23 项源配置检查、负控、release13 封包通过 |
| 7a | S1-4a：UI 搜索可见源过滤 | **已完成**：`SourceVisibilityKt.visibleSources` Java owner、compile stub、`patch_ui13.py` 编译替换、`build_release13.py` 契约校验与 `run_visibility_regression` 门禁、actual UI DEX runner、harness 与两组单测；release13-final-2 完整重建把最终 UI DEX `12ea4443…` 绑定进 build record | null/空列表、hide=1/0/其他值、顺序/对象同一性差分通过（3 组用例/24 断言）；反转 hide 判断的真实 DEX 负控被检出；九套宿主 651/3858、core 70/104、历史 41、SourceBean 62、源配置 23 项 + 5 负控、APK v2/v3 与 zipalign 均通过；设备/ART/真实网络未执行 |
| 7b | [S1-4b Core 搜索请求](<../reports/source-s1-4b-20261211/README.md>) | **已完成** `SourceViewModel.getSearch` 与 `getDetailFallbackSearch`。依赖盘点覆盖 66 个方法、23 个类和 52 项外部依赖 | T1 至 T4 均完成。双 DEX 回放通过 26 用例、104 断言，检出 4 组负控。`release13-final-4` 全量构建及绑定通过 |
| 8 | [S1-5 UI 搜索调度](<../reports/source-s1-5-20261212/README.md>) | **已完成** `SearchViewModel` 的 `submitTask`、`takeNextTask`、`startNextTask`、`markFinished` 和 `finishIfDone` | `release13-final-5` 通过 75 用例、840 断言，检出 4 组负控。覆盖容量、过期令牌、队列和 CAS 重试。搜索历史、聚合和偏好见 S1-6b、S1-7b、S1-8 |
| 9 | [S1-6 Core 搜索回调与解析链](<../reports/source-s1-6-20261212/README.md>) | **已完成** `SourceViewModel` 的 10 个方法与 `$17`、`$18`、`$18$1` 三个回调类的 7 个方法。覆盖四种源类型、详情回退搜索、JSON/XML 解析、结果发布及异常分支 | `release13-final-6` 通过 51 用例、222 断言，检出 12 组负控。17 个源码方法中 2 个与原字节码一致。UI 状态类见 S1-9 |
| 9b | S1-6b：UI 搜索历史 seam | **已完成**：`SearchViewModel` 的 `searchHistory` / `deleteHistoryItem` / `clearHistory` 三个方法 Java 源码、`SEARCH_VIEW_METHODS` 扩到 8 个、actual UI DEX 历史回放 runner（10 用例 / 120 断言 / 4 负控）、`run_search_history_regression` 门禁；release13-final-7 完整重建把 UI DEX `9141ffa4…`（变化 1 owner）、core `56acdd6d…`、APK `02db9519…` 绑定进 build record | 三条通路（缺省空表、删除并回填 `0x7ff7f` 掩码、清空经 `HistoryHelper` 落库）与 CAS 重试、删除不存在项、null 项、坏存储类型差分通过；4 组真实字节码负控全部检出；调度 75/840 仍通过；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-6b 记录](<../reports/source-s1-7-20261212/README.md>) |
| 9c | S1-7b：UI 搜索聚合回填 | **已完成**：`SearchViewModel.publishResult` Java 源码、`SEARCH_VIEW_METHODS` 扩到 9 个、actual UI DEX 聚合回放 runner（7 owner / 13 用例 / 870 断言 / 6 负控）、`run_search_aggregate_regression` 门禁；release13-final-8 完整重建把 UI DEX `e3b82efc…`（变化 1 owner）、core `fd0398a4…`、APK `75e2f1e1…` 绑定进 build record | 来源登记顺序、tab 去重、空来源跳过、CAS 重试与恒失败、其余 16 字段保留、null 条目抛异常差分通过；比较器保持发放字节码、`copy$default` 掩码 `0x7ff97` 一致；6 组真实字节码负控（含 `copy-mask-widened`）全部检出；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>) |
| 9d | S1-8：UI 搜索偏好（来源屏蔽 / 视图模式） | **已完成**：`SearchViewModel` 6 个偏好方法（`blockedSources` / `toggleSourceBlocked` / `setAllSourcesBlocked` / `setOnlyDefaultSource` / `setTrendingViewMode` / `toggleResultViewMode`）Java 源码、`SEARCH_VIEW_METHODS` 扩到 15 个、actual UI DEX 偏好回放 runner（5 owner / 16 用例 / 288 断言 / 6 负控）、`run_search_prefs_regression` 门禁；release13-s1-8-final 完整重建把 UI DEX `b84c3943…`（变化 1 owner）、core `292fdec9…`、APK `cd108241…` 绑定进 build record | `mobile_search_blocked_sources` / `mobile_search_only_default` / `mobile_trending_view_mode` / `mobile_search_view_mode` 四个落盘键的读、写、CAS 重试、`copy$default` 掩码 `0x5ffff`/`0x3ffff`/`0x7fdff`/`0x7feff` 位与 null 键 NPE、`ApiConfig` 抛错回落差分通过；6 组真实字节码负控全部检出；冻结参考 DEX 恢复记录同批入档；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-8 记录](<../reports/source-s1-8-20261213/README.md>) |
| 9e | S1-9：`SearchUiState` 类本体 | **已完成**：`SearchUiState` 26 个方法（构造器 / `copy` / `equals` / `hashCode` / `toString` / `getHasKeyword` / `entryOf` / 19 个 getter）Java 源码，`<clinit>`、默认参数桥与 `copy$default` 三个合成成员冻结、actual UI DEX 状态回放 runner（3 owner / 20 字段 / 50 用例 / 200 断言 / 9 负控）、`run_search_ui_state_regression` 门禁；release13-s1-9d 完整重建把 UI DEX `50fb7444…`（变化 1 owner）、core `5fda2392…`、APK `06516958…` 绑定进 build record | 19 个 getter、`getHasKeyword`（空串 / 空白）、`entryOf`（命中 / 未命中 / 空键）、10 个可空槽位的构造器与 `copy` NPE、19 槽位逐位保真、17 字段 `equals` 位图、`hashCode` 的 `31 *` 链与集合贡献、`toString` 全文差分通过；9 组真实字节码负控全部检出；最终 UI DEX 全扫描无 `Intrinsics.checkNotNullParameter` 引用，封装后插件成员表与 build record 逐字节一致；设备/ART/Compose/真实存储未执行，见 [S1-9 记录](<../reports/source-s1-9-20261214/README.md>) |
| 9f | S1-10：`AppDataManager` 数据库生命周期 | **已完成**：`AppDataManager`、`AppDataManager$1`、`AppDataManager$2` 三个 owner 共 8 个方法（`init` / `get` / `dbPath` / `backup` / `restore` / `migrate` / `onCreate` / `onOpen`）Java 源码，4 个构造器与 `<clinit>` 冻结、11 个编译 stub 不进 DEX、actual core DEX 行为回放 runner（12 用例 / 77 断言 / 7 负控）、`run_appdata_regression` 门禁；release13-s1-10d 完整重建把 core DEX `3abcd9c6…`（变化 3 owner）、UI DEX `28f03bd6…`、APK `f667d462…` 绑定进 build record | 数据库名、未初始化报错、单例一次性构建、`TRUNCATE` / 迁移 1→2 / 回调透传、缺失/已存在/目录/缺父目录/已打开实例下的 backup/restore 差分通过；7 组真实字节码负控全部检出；`actualChangedExistingOwners` 仅 3 个 AppData owner，509 个非目标 owner 与 4 个冻结成员保持；APK v2/v3 与 zipalign 读回通过；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-10 记录](<../reports/source-s1-10-20261214/README.md>) |
| 9g | S1-11：`HistoryHelper` 搜索/线路历史与 API 线路工具 | **已完成**：`HistoryHelper` 1 个 owner 的 10 个声明方法（`<clinit>` / 搜索历史 / API 历史 / 直播 API 历史 / 线路编解码与合并 / 清空）Java 源码，1 个编译 stub 不进 DEX，actual core DEX 行为回放 runner（16 用例 / 175 断言 / 11 负控）、`run_historyhelper_regression` 门禁；release13-s1-11b 完整重建把 core DEX `3e95f2cc…`（变化 1 owner）、UI DEX `918e648a…`、APK `6241a4bb…` 绑定进 build record | 30/50/100 上限数组、历史项前移/去重/30 条裁剪、空值与错误存储类型、API 线路 trim/分隔符/按 URL 去重/清空键差分通过；11 组真实字节码负控全部检出；类壳与 `hisNumArray` 字段保持，511 个非目标 owner 逐字节一致；APK v2/v3、zipalign 与插件成员表读回通过；设备/ART/真实 Hawk 存储/网络未执行，见 [S1-11 记录](<../reports/source-s1-11-20261214/README.md>) |
| 9h | S1-12：`RoomDataManger` 收藏/历史门面与公共源工具 | **已完成**：`RoomDataManger` 1 个 owner 的 13 个业务方法（`<clinit>` / `currentHistoryApi` / `getVodInfoGson` / `getVodRecordName` / `setVodCollect` / 四个收藏 wrapper / `insertVodRecord` / 三个历史 wrapper）Java 源码，2 个 R8 合成 lambda 桥与类壳/字段冻结，22 个编译 stub 不进 DEX，actual core DEX 行为回放 runner（17 用例 / 67 断言 / 8 负控）、`run_roomdata_regression` 门禁；release13-s1-12e 完整重建把 core DEX `9bcf0a3f…`（变化 1 owner）、UI DEX `11843b3d…`、APK `e39decc4…` 绑定进 build record | 事务内收藏/历史写入与异常路径、Gson 策略字段读取、`api_url` 缺省/trim/null/错误类型、记录名 trim、四个收藏与三个历史 wrapper 委派、`AppDataManager.get()` 返回 null 的 NPE 差分通过；8 组真实字节码负控全部检出；类壳与 `vodInfoStrategy` 字段保持，511 个非目标 owner 逐字节一致；APK v2/v3、zipalign 与插件成员表读回通过；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-12 记录](<../reports/source-s1-12-20261214/README.md>) |
| 9i | S1-13：`VodInfo` 剧集排序与播放资料 | **已完成**：`VodInfo` 1 个 owner 的四个业务方法（`extractNumber` / `isReverse` / `reverse` / `setVideo`）Java 源码，`<clinit>`、`<init>`、28 个实例字段、类壳与 511 个其余 owner 冻结；7 个编译 stub 仅编译不进 DEX；`core_vodinfo_check.py` 双 DEX 回放（48 用例 / 869 断言 / 7 负控）；release13-s1-13c 完整重建把 core `43dadb8c…`（规范化仅 `VodInfo` 变化）、UI `93556299…`（8867 类规范化不变）、APK `a018e796…` 绑定进 build record | 四个方法的数字/倒序/反转/14 字段与部分异常写入通过；7 组真实字节码负控全部检出；修正搜索工具对最终 Core 51/222 与 12 负控通过；独立绑定 551 项通过；源码编译时过滤 javac `Signature` 元数据引用并保留最终 DEX 实际引用校验；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-13 记录](<../reports/source-s1-13-20261215/README.md>) |
| 9j | S1-14：`SourceViewModel.hasPlayableDetail` 可播详情判断 | **已完成**：`SourceViewModel` 的 `hasPlayableDetail(AbsXml)` 方法体 Java 源码，与搜索 owner 同批编译后按 `PLAYABLEDETAIL_METHODS` 单独拼接；`SourceViewModel` 其余 98 个成员、`VodInfo`、类壳字段与 511 个其余 owner 冻结；`core_playabledetail_check.py` 双 DEX 回放（33 用例 / 198 断言 / 8 负控）；release13-s1-14d 完整重建把 core `11b486ad…`（规范化仅 `SourceViewModel` 变化）、UI `f75dbdd0…`（8867 类规范化不变）、APK `fadf0017…` 绑定进 build record | 空链、首条视频、空项跳过、空白 URL 与异常传播通过；8 组真实字节码负控全部检出；独立绑定 561 项通过；三次失败构建（收藏门禁允许清单、用例名比较、Gson 来源路径）均修正后重跑通过；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-14 记录](<../reports/source-s1-14-20261215/README.md>) |
| 按需穿插 | S2：高层界面 | 为业务接管或持续编辑确有需要的一页恢复 Kotlin / Compose 及构建配置 | 从高层源码生成并落入实际使用的 UI 插件或宿主 fallback；入口、回调、资源和合同检查通过，渲染结论单独记录 |
| 独立验证 | [E3 环境恢复](<source-e3-recovery.md>) | 同机恢复的隔离 ARM64 用户空间已完成预检、测试、完整构建和产物绑定；共享本机内核/PRoot 挂载。见[本次记录](<../reports/source-e3-20261215/README.md>) | 在独立机器或独立 VM 恢复运行时重跑并记录共享层；不把同机用户空间结果扩大为跨设备验收 |
| 长期批次 | S3：native / JNI | 每次选定一个确需编辑或替换的固定库，建立锁定源码构建 | 来源版本、ABI、JNI、依赖、封包回读及必要设备装载/播放结论分别成立 |
| 后续 | P2-E：品牌与界面统一 | 名称/图标 → 关于与版本信息 → 关键页面一致性 | 改动进入正确分发目标，覆盖更新及用户数据按实际结果记录 |

按方法统计接管范围。`SearchViewModel` 已迁移 15 个方法，保留 68 个固定方法。其他类的合成成员、数据库生成代码及详情业务边界见[交接说明](<HANDOFF.md#仍依赖固定实现的部分>)。

## 第一里程碑：构建与测试可搬迁

**范围：E1、E2，已完成。**

- E1 的新版构建后端、回归器及九套子测试已在默认与非默认路径完成 fresh 实际 DEX 回归；输入、版本、摘要和签名身份均已锁定。
- E2 已分离自包含检查与真实 Smali 装配/反汇编回读；当前 checkout 的 host13 roundtrip pair 通过，负向 mutation 被门禁拒绝。
- 结果写入全新工作/产物目录，与历史 build.13 冻结证据分开；release13 又对宿主九套回归进行了 fresh 复核。

具体实现与原始依据见 [E1 记录](<source-e1.md>)、[E2 交接说明](<HANDOFF.md#e2历史测试夹具>)与[当前构建限制](<build13.md#复现前提与已知限制>)。

## 第二里程碑：首个业务闭环由源码构建

**范围：S1-0、S1-1、S1-2、S1-3 收藏、历史、SourceBean 与源配置，已完成。**

- 收藏闭环恢复 `VodCollect` 与 `VodCollectStore` 两个源码 owner，并将 `RoomDataManger` 的四个收藏方法接入 Store；历史闭环恢复 `VodRecord` 与 `VodHistoryStore` 两个源码 owner，并将三个历史方法接入 Store。
- S1-3 恢复 `SourceBean`、`ApiLine`、`ApiLineCodec`、`ApiLineStore`，保持 `api_line_list`、两个 `ApiConfigViewModel` 委派方法和源配置行为。
- release13-final-3 core SHA-256 为 `586b2818813f2dfff6cab66f41a2ec4ea94c5d7a42c322a7541e59cbaa01cc74`，UI SHA-256 为 `dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`；宿主 651/3858、收藏 70/104、历史 41/792、SourceBean 62/62、源配置 23 项检查及负控均通过。
- Android Room/LiveData/Flow/Compose、设备/ART、真实网络和 Spider/JNI 仍是边界。

## 后续里程碑

[S1-4 设计](<source-search-20261211.md>)划分了 UI 调度与 Core 请求、解析的职责。S1-4a 至 S1-9 完成表中所列的搜索方法。S1-10 至 S1-12 继续接管数据库生命周期、历史与线路工具、收藏与历史门面；S1-13 接管 `VodInfo` 剧集排序与播放资料转换；S1-14 接管 `SourceViewModel.hasPlayableDetail` 可播详情判断。逐批产物和验证链接见[交接表](<HANDOFF.md#2-已完成基线>)。

## S1 详情与播放之后的安排

[详情、选集与历史调用图](<source-detail-playback.md>)记录此次选择 `VodInfo` 的依据。接下来的三个阶段按下列顺序评估。本节是排期建议，尚未更改页面、原生库或显示身份。

1. **S2 先验证一页高层界面。** 建议从[宿主后备插件管理页](<screen-source.md>)开始，已有五个 Smali 类、28 个字段、173 个方法及[受控回归](<../host/README.md#screen-管理界面源码与差分>)。有 UI 插件时仍进插件页面，缺少插件才进宿主后备页。先锁 Kotlin、Compose 编译器、运行依赖与构建配置，将新增源码和资源纳入快照。保留主次 DEX 分区、回调、`groups` 与 `specs` 的调用顺序。核对高层源码确实进入该入口，复跑 127 个场景、514 条断言与负控，另做真实渲染、点击和重组验收。
2. **S3 按实际修改需求选择一份原生库。** 首选评估 MPV 的 JNI 桥。[门面注释](<../mpv-channel/src/is/xyz/mpv/MPVLib.java#L11>)写 1.1.3，[播放器注释](<../mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java#L26>)写 1.1.4。[对照记录](<../mpv-channel/reports/updates-20261204/native-compatibility.md#来源与层次>)中的 1.1.4 是运行时 APK 版本。先按实际库摘要核定来源提交和许可，补齐 NDK、编译参数与依赖。按 [JNI 合同](<../mpv-channel/docs/mpv-adapter.md#L36>)检查 18 个 native 声明、9 个必需回调、5 个 Stream 方法及 ARM64 四库装载关系，独立验证封包和设备播放。维持[当前 MPV 构建检查](<../tools/build_mpv.py#L55-L58>)，具体替换另立审阅范围。
3. **P2-E 等名称与图标确定后实施。** 暂用 Kore Own。现有[资源检查](<../tools/package_build13.py#L343-L352>)要求等长修改及原资源 ID 集合。先建立可编辑的图标和名称输入，确认资源、签名和覆盖更新，再按[品牌计划](<p2-plan.md#p2-e品牌与界面统一>)处理关于页、独立版本信息和关键页面。保持包名、Provider、签名、数据位置、插件编号和必要署名。图标与数据显示需另做设备验收。

## 如何认定源码化完成

当前已接管范围以[本体模块图](<host-modules.md>)和 [build.13 说明](<build13.md#接管范围>)为准；已有 Java 模块、raw Smali、高层 Kotlin / Compose 和 native 源码分别统计。

一个模块计为完成，须同时具备：

- **可编辑实现**：目标范围明确，源码是生产构建的实际输入；需要人工编辑的业务优先恢复为可维护的 Java/Kotlin，高层界面需求按页推进。
- **进入真实产物**：记录编译、目标分发件和最终 DEX/库来源；将反编译文本导出、定向方法补丁和完整类接管分别标注。
- **行为和数据兼容**：检查现有 Interface、受影响调用点、成功/失败路径、数据格式以及非目标内容，记录真实变化。
- **可复现证据**：新源码摘要、实际产物摘要、执行命令与回归结果对应到同一批次；既有基线单独保留。

进度以“已完成业务闭环、已接管目标类、剩余固定依赖”记录。全项目业务范围盘点完成前，用实际完成项报告进度。第三方通用依赖可继续按锁定版本复用，自有业务与需要修改的底层库分别制定源码构建目标。

## 稳定使用与交付约定

包名、自有签名、用户数据格式/位置、插件稳定编号和本体/插件独立分发继续沿用[现有约定](<distribution.md>)。源码化以保持现有用户行为为本批目标；实际发生的数据迁移或合同变化另列方案和结果。

专项实机验收继续沿用[验收约定](<acceptance.md>)，工程回归与用户日常反馈分别记录。原始大小非全屏字幕保持暂停；SAF 输入桥按具体读取失败触发；日志扩展维持取消状态，其他功能按[交接表](<HANDOFF.md#4-暂停条件触发与未排期项目>)处理。本轮反馈不补记任何未执行的安装或设备测试。

构建与验证不自动安装、提交或推送。
