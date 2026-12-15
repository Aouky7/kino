# 后续开发计划：源码化与可复现构建

更新：2026-12-15。状态：E1、E2、S1-0、S1-1、S1-2、S1-3、S1-4a、S1-4b、S1-5、S1-6（Core 侧）、S1-6b（UI 搜索历史）、S1-7b（UI 搜索聚合回填）、S1-8（UI 搜索偏好）、S1-9（`SearchUiState` 类本体）、S1-10（`AppDataManager` 数据库生命周期）、S1-11（`HistoryHelper` 搜索/线路历史与 API 线路工具）、S1-12（`RoomDataManger` 收藏/历史门面）均已完成；S1-4 搜索入口/调用点/模型/存储/外部依赖盘点与类级实施设计已完成。S1-4a `SourceVisibilityKt.visibleSources` 已完成：完整 release13 重建通过，最终 UI DEX `12ea4443…` 与 `sourceVisibility` 绑定写入 build record，`verify_visibility_regression` 在该记录上 PASS。S1-4b Core `getSearch`、S1-5 UI `SearchViewModel` 调度 seam、S1-6 Core 搜索回调与 `json(...)`/`xml(...)` 解析链均已完成并各自绑定一次 fresh release13 全量构建；S1-6b UI 搜索历史 seam 已完成并绑定 release13-final-7（UI DEX `9141ffa4…`）；S1-7b 的聚合回填与 S1-8 的四个偏好落盘键（来源屏蔽、仅默认源、预告视图、结果视图）已完成，`SearchViewModel` 现有 15 个方法为源码、68 个方法保持冻结；`SearchUiState` 类本体已由 S1-9 接管，搜索链上不再有固定实现。S1-10 已接入 Core 应用数据库生命周期与备份/恢复 seam：release13-s1-10d 全量重建通过，最终 core DEX `3abcd9c6…`（3 owner / 8 个源码方法 / 4 个冻结构造器与 `<clinit>`，仅 3 个 AppData owner 变化）与 APK `f667d462…` 绑定写入 build record，`verify_appdata_regression` 在该记录上 PASS。S1-11 已接管 Core `HistoryHelper` 全部 10 个声明方法（含 `<clinit>`，无冻结方法）：release13-s1-11b 全量重建通过，最终 core DEX `3e95f2cc…`（1 owner / 10 源码方法 / 511 个非目标 owner 保持）与 APK `6241a4bb…` 绑定写入 build record，`verify_historyhelper_regression` 在该记录上 PASS。S1-12 已接管 Core `RoomDataManger` 的 13 个业务方法（含 `<clinit>`，2 个 R8 合成 lambda 桥保持冻结）：release13-s1-12e 全量重建通过，最终 core DEX `9bcf0a3f…`（1 owner / 13 源码方法 / 511 个非目标 owner 保持）与 APK `e39decc4…` 绑定写入 build record，`verify_roomdata_regression` 在该记录上 PASS。S1-3 的 SourceBean/源配置构建、实际 DEX 回归、封包认证有既有完成记录，不将设备/网络/ART 验证补写为通过。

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
| 7b | S1-4b：Core 搜索请求 seam | `SourceViewModel.getSearch` / `getDetailFallbackSearch` 与 type 0/1/3/4 callback/provider 闭包 | **T1 已完成**：闭包 66 方法 / 23 owner / 52 外部依赖、结构契约 runner、JVM doubles 行为回放（26 用例 / 104 断言 PASS）与 4 个真实字节码负控全部通过；**待做**T2 源码实现、T3 DEX 差分与 T4 门禁接线，见 [S1-4b 记录](<../reports/source-s1-4b-20261211/README.md>) |
| 8 | S1-5：UI 搜索调度 seam | **已完成**：`SearchViewModel` 5 个调度方法（`submitTask` / `takeNextTask` / `startNextTask` / `markFinished` / `finishIfDone`）Java owner、`stage_search_view` javac+d8 回填、actual UI DEX 调度回放 runner（8 owner / 75 用例 / 840 断言 / 4 负控）、`run_search_scheduler_regression` 门禁；release13-final-5 完整重建把 UI DEX `5fffde9d…`、core `4729dc0c…`、APK `cdf6dcdd…` 绑定进 build record | 容量上限（SDK 29/34/35 的 12/18/24 线程）、token 过期、已启动/已释放 key、乱序取队首、CAS 重试、submit→take→start→finish 全序列差分通过；`advance`/`timeout`/`publishResult` 只记录不执行，结果聚合与历史/偏好持久化留 S1-6；设备/ART/真实协程调度器未执行，见 [S1-5 记录](<../reports/source-s1-5-20261212/README.md>) |
| 9 | S1-6：Core 搜索回调与解析链 | **Core 侧已完成**：`SourceViewModel` 10 个方法（`getSearch` / `getDetailFallbackSearch` / `json(3)` / `json(4)` / `xml(3)` / `xml(4)` / `absXml` / `tryMinifyJson` / `postSearchResult` / `postEmptySearchResult`）与 `$17`、`$18`、`$18$1` 三个回调 owner（7 个方法）Java 源码、`compile_search` 三段 javac + d8 + 只拼接 17 个方法体、actual core DEX 回放 runner（51 用例 / 222 断言 / 12 负控）、`run_search_regression` 门禁；release13-final-6 完整重建把 core `56acdd6d…`（变化 10 类，搜索仅 4 owner / 15 方法）、UI `c7074f0f…`、APK `cfe7e4e9…` 绑定进 build record | 四种源类型（0/1/3/4）的搜索入口、detail fallback、`RefreshEvent(6/7)` 发布、空结果与异常分支、`AbsXml` URL 切分与最小化 JSON 差分通过；2 个迁移方法与冻结 smali 字节一致；UI 侧的聚合回填、搜索历史与其余偏好持久化已分别由 S1-7b、S1-6b、S1-8 完成，`SearchUiState` 类本体仍待接管；设备/ART/真实网络/插件爬虫未执行，见 [S1-6 记录](<../reports/source-s1-6-20261212/README.md>) |
| 9b | S1-6b：UI 搜索历史 seam | **已完成**：`SearchViewModel` 的 `searchHistory` / `deleteHistoryItem` / `clearHistory` 三个方法 Java 源码、`SEARCH_VIEW_METHODS` 扩到 8 个、actual UI DEX 历史回放 runner（10 用例 / 120 断言 / 4 负控）、`run_search_history_regression` 门禁；release13-final-7 完整重建把 UI DEX `9141ffa4…`（变化 1 owner）、core `56acdd6d…`、APK `02db9519…` 绑定进 build record | 三条通路（缺省空表、删除并回填 `0x7ff7f` 掩码、清空经 `HistoryHelper` 落库）与 CAS 重试、删除不存在项、null 项、坏存储类型差分通过；4 组真实字节码负控全部检出；调度 75/840 仍通过；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-6b 记录](<../reports/source-s1-7-20261212/README.md>) |
| 9c | S1-7b：UI 搜索聚合回填 | **已完成**：`SearchViewModel.publishResult` Java 源码、`SEARCH_VIEW_METHODS` 扩到 9 个、actual UI DEX 聚合回放 runner（7 owner / 13 用例 / 870 断言 / 6 负控）、`run_search_aggregate_regression` 门禁；release13-final-8 完整重建把 UI DEX `e3b82efc…`（变化 1 owner）、core `fd0398a4…`、APK `75e2f1e1…` 绑定进 build record | 来源登记顺序、tab 去重、空来源跳过、CAS 重试与恒失败、其余 16 字段保留、null 条目抛异常差分通过；比较器保持发放字节码、`copy$default` 掩码 `0x7ff97` 一致；6 组真实字节码负控（含 `copy-mask-widened`）全部检出；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>) |
| 9d | S1-8：UI 搜索偏好（来源屏蔽 / 视图模式） | **已完成**：`SearchViewModel` 6 个偏好方法（`blockedSources` / `toggleSourceBlocked` / `setAllSourcesBlocked` / `setOnlyDefaultSource` / `setTrendingViewMode` / `toggleResultViewMode`）Java 源码、`SEARCH_VIEW_METHODS` 扩到 15 个、actual UI DEX 偏好回放 runner（5 owner / 16 用例 / 288 断言 / 6 负控）、`run_search_prefs_regression` 门禁；release13-s1-8-final 完整重建把 UI DEX `b84c3943…`（变化 1 owner）、core `292fdec9…`、APK `cd108241…` 绑定进 build record | `mobile_search_blocked_sources` / `mobile_search_only_default` / `mobile_trending_view_mode` / `mobile_search_view_mode` 四个落盘键的读、写、CAS 重试、`copy$default` 掩码 `0x5ffff`/`0x3ffff`/`0x7fdff`/`0x7feff` 位与 null 键 NPE、`ApiConfig` 抛错回落差分通过；6 组真实字节码负控全部检出；冻结参考 DEX 恢复记录同批入档；设备/ART/真实 Hawk 存储/Compose 未执行，见 [S1-8 记录](<../reports/source-s1-8-20261213/README.md>) |
| 9e | S1-9：`SearchUiState` 类本体 | **已完成**：`SearchUiState` 26 个方法（构造器 / `copy` / `equals` / `hashCode` / `toString` / `getHasKeyword` / `entryOf` / 19 个 getter）Java 源码，`<clinit>`、默认参数桥与 `copy$default` 三个合成成员冻结、actual UI DEX 状态回放 runner（3 owner / 20 字段 / 50 用例 / 200 断言 / 9 负控）、`run_search_ui_state_regression` 门禁；release13-s1-9d 完整重建把 UI DEX `50fb7444…`（变化 1 owner）、core `5fda2392…`、APK `06516958…` 绑定进 build record | 19 个 getter、`getHasKeyword`（空串 / 空白）、`entryOf`（命中 / 未命中 / 空键）、10 个可空槽位的构造器与 `copy` NPE、19 槽位逐位保真、17 字段 `equals` 位图、`hashCode` 的 `31 *` 链与集合贡献、`toString` 全文差分通过；9 组真实字节码负控全部检出；最终 UI DEX 全扫描无 `Intrinsics.checkNotNullParameter` 引用，封装后插件成员表与 build record 逐字节一致；设备/ART/Compose/真实存储未执行，见 [S1-9 记录](<../reports/source-s1-9-20261214/README.md>) |
| 9f | S1-10：`AppDataManager` 数据库生命周期 | **已完成**：`AppDataManager`、`AppDataManager$1`、`AppDataManager$2` 三个 owner 共 8 个方法（`init` / `get` / `dbPath` / `backup` / `restore` / `migrate` / `onCreate` / `onOpen`）Java 源码，4 个构造器与 `<clinit>` 冻结、11 个编译 stub 不进 DEX、actual core DEX 行为回放 runner（12 用例 / 77 断言 / 7 负控）、`run_appdata_regression` 门禁；release13-s1-10d 完整重建把 core DEX `3abcd9c6…`（变化 3 owner）、UI DEX `28f03bd6…`、APK `f667d462…` 绑定进 build record | 数据库名、未初始化报错、单例一次性构建、`TRUNCATE` / 迁移 1→2 / 回调透传、缺失/已存在/目录/缺父目录/已打开实例下的 backup/restore 差分通过；7 组真实字节码负控全部检出；`actualChangedExistingOwners` 仅 3 个 AppData owner，509 个非目标 owner 与 4 个冻结成员保持；APK v2/v3 与 zipalign 读回通过；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-10 记录](<../reports/source-s1-10-20261214/README.md>) |
| 9g | S1-11：`HistoryHelper` 搜索/线路历史与 API 线路工具 | **已完成**：`HistoryHelper` 1 个 owner 的 10 个声明方法（`<clinit>` / 搜索历史 / API 历史 / 直播 API 历史 / 线路编解码与合并 / 清空）Java 源码，1 个编译 stub 不进 DEX，actual core DEX 行为回放 runner（16 用例 / 175 断言 / 11 负控）、`run_historyhelper_regression` 门禁；release13-s1-11b 完整重建把 core DEX `3e95f2cc…`（变化 1 owner）、UI DEX `918e648a…`、APK `6241a4bb…` 绑定进 build record | 30/50/100 上限数组、历史项前移/去重/30 条裁剪、空值与错误存储类型、API 线路 trim/分隔符/按 URL 去重/清空键差分通过；11 组真实字节码负控全部检出；类壳与 `hisNumArray` 字段保持，511 个非目标 owner 逐字节一致；APK v2/v3、zipalign 与插件成员表读回通过；设备/ART/真实 Hawk 存储/网络未执行，见 [S1-11 记录](<../reports/source-s1-11-20261214/README.md>) |
| 9h | S1-12：`RoomDataManger` 收藏/历史门面与公共源工具 | **已完成**：`RoomDataManger` 1 个 owner 的 13 个业务方法（`<clinit>` / `currentHistoryApi` / `getVodInfoGson` / `getVodRecordName` / `setVodCollect` / 四个收藏 wrapper / `insertVodRecord` / 三个历史 wrapper）Java 源码，2 个 R8 合成 lambda 桥与类壳/字段冻结，22 个编译 stub 不进 DEX，actual core DEX 行为回放 runner（17 用例 / 67 断言 / 8 负控）、`run_roomdata_regression` 门禁；release13-s1-12e 完整重建把 core DEX `9bcf0a3f…`（变化 1 owner）、UI DEX `11843b3d…`、APK `e39decc4…` 绑定进 build record | 事务内收藏/历史写入与异常路径、Gson 策略字段读取、`api_url` 缺省/trim/null/错误类型、记录名 trim、四个收藏与三个历史 wrapper 委派、`AppDataManager.get()` 返回 null 的 NPE 差分通过；8 组真实字节码负控全部检出；类壳与 `vodInfoStrategy` 字段保持，511 个非目标 owner 逐字节一致；APK v2/v3、zipalign 与插件成员表读回通过；设备/ART/真实 Room/SQLite/网络未执行，见 [S1-12 记录](<../reports/source-s1-12-20261214/README.md>) |
| 按需穿插 | S2：高层界面 | 为业务接管或持续编辑确有需要的一页恢复 Kotlin / Compose 及构建配置 | 从高层源码生成并落入实际使用的 UI 插件或宿主 fallback；入口、回调、资源和合同检查通过，渲染结论单独记录 |
| 独立验证 | E3：环境恢复 | [恢复材料与运行时清单](<source-e3-recovery.md>)已整理，本机公开材料盘点匹配；第二环境待执行 | 有独立匹配环境时完成恢复、工具启动与完整构建，记录共享层；同机替代路径、干净源码副本、第二环境分别认定 |
| 长期批次 | S3：native / JNI | 每次选定一个确需编辑或替换的固定库，建立锁定源码构建 | 来源版本、ABI、JNI、依赖、封包回读及必要设备装载/播放结论分别成立 |
| 后续 | P2-E：品牌与界面统一 | 名称/图标 → 关于与版本信息 → 关键页面一致性 | 改动进入正确分发目标，覆盖更新及用户数据按实际结果记录 |

E1/E2 已完成业务源码化前的工程收尾；S1-0 至 S1-3 已完成收藏、历史、SourceBean 与源配置。S1-4 的搜索入口/调用/模型/存储/依赖盘点与类级回归设计已完成。S1-4a UI 可见源过滤已完成（完整 release13 重建 + 最终 UI DEX 绑定 + 门禁通过）；S1-4b 再处理 Core `SourceViewModel.getSearch`；S1-5 已完成 SearchViewModel 调度 seam（75 用例 / 840 断言、4 负控、`release13-final-5` 全量构建），S1-6 Core 侧搜索回调与解析链已完成（51 用例 / 222 断言、12 负控、`release13-final-6` 全量构建），S1-6b UI 搜索历史已完成（10 用例 / 120 断言、4 负控、`release13-final-7` 全量构建），S1-7b UI 搜索聚合回填已完成（13 用例 / 870 断言、6 负控、`release13-final-8` 全量构建），S1-8 UI 搜索偏好已完成（16 用例 / 288 断言、6 负控、`release13-s1-8-final` 全量构建），S1-9 `SearchUiState` 类本体已完成（50 用例 / 200 断言、9 负控、`release13-s1-9d` 全量构建），搜索闭环至此全部为可编辑源码；S1-10 `AppDataManager` 数据库生命周期已完成（12 用例 / 77 断言、7 负控、`release13-s1-10d` 全量构建），S1-11 `HistoryHelper` 已完成（16 用例 / 175 断言、11 负控、`release13-s1-11b` 全量构建）。S1-12 `RoomDataManger` 已完成（17 用例 / 67 断言、8 负控、`release13-s1-12e` 全量构建）。余下 S2/S3/P2-E。E3 的第二环境复现单列状态，不将其等待时间扩大成业务接管的阻塞条件。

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

S1-4 盘点确认搜索链路分层为 UI `SearchViewModel` 调度与 Core `SourceViewModel.getSearch` 请求/解析。UI 可见源过滤已完成：release13-final-2 完整重建把最终 UI DEX `12ea4443…` 绑定进 build record，门禁 3 组用例/24 断言与负控通过，九套宿主回归与封包签名回读同时通过；Core `getSearch` / detail fallback 作为后续独立源码化任务。完整调用、数据、存储、provider 与差分矩阵见 [S1-4 设计](<source-search-20261211.md>)。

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

本轮已完成：E1 配置贯通、E2 自包含/真实装配检查、S1-0 收藏盘点、S1-1 收藏源码、S1-2 历史源码、S1-3 SourceBean/源配置源码及 release13 封包验收；S1-4 搜索入口、调用点、模型、存储、外部依赖与类级回归设计盘点完成。S1-4a UI 可见源过滤已完成（完整 release13 重建、最终 UI DEX `12ea4443…` 绑定、门禁与负控通过）；S1-4b 至 S1-7b 已把 Core 搜索、UI 调度、Core 解析链、UI 搜索历史与 UI 聚合回填全部源码化并各自绑定一次 fresh release13（最新 `release13-final-8`）。搜索闭环之后按路线图选择下一块固定实现。S1-3 源配置归档见 [S1-3 记录](<../reports/source-s1-20261210/README.md>)。不自动安装、提交或推送。
