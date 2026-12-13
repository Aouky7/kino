# Kore Own：会话交接与未完工程

更新：2026-12-13。E1、E2、S1-0、S1-1、S1-2、S1-3 已完成；S1-4 搜索入口、调用点、模型、存储和外部依赖盘点/实现设计已完成。S1-4a `SourceVisibilityKt.visibleSources` 已完成：release13-final-2 完整重建通过，最终 UI DEX `12ea4443…` 与 `sourceVisibility` 绑定写入 build record，门禁与负控在该记录上 PASS；S1-4b 已完成：Core `getSearch` 源码接管、26 用例/104 断言行为回放、4 组真实字节码负控，以及 fresh release13 `release13-final-4` 全量构建（core `9fde403c…`、UI `5d202c5e…`、APK `f373e0be…`）。S1-5 已完成：UI `SearchViewModel` 5 个调度方法源码接管、75 用例/840 断言行为回放与 4 组负控、fresh release13 `release13-final-5` 全量构建（core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`）。S1-6 Core 侧已完成：`SourceViewModel` 10 个方法与 `$17`/`$18`/`$18$1` 三个回调 owner（共 17 个方法）源码接管、51 用例/222 断言回放、12 组负控全部检出、fresh release13 `release13-final-6` 全量构建（core `56acdd6d…`、UI `c7074f0f…`、APK `cfe7e4e9…`）。S1-6b 已完成：UI `SearchViewModel` 搜索历史三个方法源码接管、10 用例/120 断言回放、4 组负控、fresh release13 `release13-final-7` 全量构建（core `56acdd6d…`、UI `9141ffa4…`、APK `02db9519…`）。S1-7b 已完成：UI `SearchViewModel.publishResult` 聚合回填源码接管、13 用例/870 断言回放、6 组负控全部检出、fresh release13 `release13-final-8` 全量构建（core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`）。S1-6 搜索闭环至此收尾；下一步其余偏好持久化、详情 fallback 与 S2/S3/P2-E 排期。

## 1. 接手入口

当前目标是将 Koreplay 逐步变成可维护、可独立构建的自有软件。已完成自有身份、插件接入和部分源码接管；完整业务、高层界面与 native 源码仍有固定二进制依赖。

- 当前工作树：`/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel`。
- 本地分支：`sync/daily-20261206`；远端主分支：[`Aouky7/kore-own/main`](https://github.com/Aouky7/kore-own/tree/main)。
- 最新上传代码提交：[`8c1dc6f`](https://github.com/Aouky7/kore-own/commit/8c1dc6f339c2b8181893afd940fb506400088187)；对应 [S1-3 源配置归档摘要](<../reports/source-s1-20261210/README.md>)，摘要/validation.json 已在当前工作树整理，但不在 `8c1dc6f` 的 Git tree 中；推送后曾核对 `origin/main` 与本地提交一致。
- `8c1dc6f` 收录 E1/E2 工具收尾、收藏/历史与 SourceBean core owner、源配置 UI owner、实际 DEX 测试和构建门禁；APK、插件、私有签名材料和完整构建输出继续留在 Git 外。当前工作树另有 [S1-3 摘要](<../reports/source-s1-20261210/README.md>) 与 validation.json，供核对后随文档变更一并正式入库。

新会话先做以下三步，完成后才选择任务：

1. 核对 `pwd`、`git status --short --branch`、`git log -1`，保留本地未提交的交接文档变更。
2. 读取 [LATEST.json](<../LATEST.json>)、[build.13 构建说明](<build13.md>)和[本轮报告索引](<../reports/build13-20261208/README.md>)。完成标准：能区分工程候选、历史用户验收和暂停事项。
3. 从第 3 节选择一个小批次；E1、E2 和收藏 S1-1 已收尾，下一批按 S1 后续、S2、S3 或用户明确需求选择。只加载所选方向材料。

## 2. 已完成基线

| 范围 | 当前事实 | 依据 |
| --- | --- | --- |
| 自有包与分发 | 包名 `com.koreplay.ownapp`，沿用归档签名；本体与插件独立分发，零内嵌插件、启动不播种 | [分发约定](<distribution.md>) |
| 最新工程候选 | release13 / S1-7b final-8，宿主 `1.6.0 / 10010`、UI `1.0.27`、Media3 `1.0.7`、MPV `1.0.9`；完整重建、9 套宿主回归、收藏/历史/SourceBean/搜索/源配置/UI 可见源/UI 搜索调度/UI 搜索历史/UI 搜索聚合差分、签名封包与独立插件回读均通过；APK `75e2f1e1…`、core `fd0398a4…`、UI `e3b82efc…` | [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>)、[绑定记录](<../reports/source-s1-7b-20261213/release13-final-8-binding.json>) |
| 宿主源码接管 | 十一个逻辑 Java Module，31 份 Java 文件编为 42 个 class，另有六个 Smali class，其中五个是管理界面；已接入新版构建 | [宿主说明](<../host/README.md>)、[模块图](<host-modules.md>) |
| 数据与业务源码接管 | S1-1 收藏、S1-2 历史、S1-3 SourceBean/源配置、S1-4b Core `getSearch`、S1-5 UI `SearchViewModel` 调度、S1-6 Core 搜索回调/解析链、S1-6b UI 搜索历史、S1-7b UI 搜索聚合回填已完成；详情 fallback 与其余偏好持久化仍来自固定 core/UI DEX | [S1-3 归档](<../reports/source-s1-20261210/README.md>)、[搜索盘点](<source-search-20261211.md>) |
| 工具与实际 DEX 检查 | release13-final-3：173 项工具测试（沿用 S1-2 记录，未覆盖 S1-3 新增测试）；宿主 651/3858、收藏 70/104、历史 41 fixture/侧与 792 双侧断言合计、SourceBean 62/62、源配置 23 项；签名 APK 与 10 个插件认证回读、分离交付均通过。当前工作树在 S1-7b T4 完成后重新执行工具测试为 297 项通过（[日志](<../reports/source-s1-7b-20261213/tool-tests-current.log>)），并新增 UI 搜索调度 75 用例 / 840 断言 / 4 负控、UI 搜索历史 10 用例 / 120 断言 / 4 负控、UI 搜索聚合 13 用例 / 870 断言 / 6 负控 | [S1-3 归档](<../reports/source-s1-20261210/README.md>)、[S1-4a 记录](<../reports/source-s1-4a-20261211/README.md>)、[SourceBean 回归](<../out/source-s1-config-20261210/release13-final-3/release13/reports/actual-sourcebean-regression.json>)、[源配置回归](<../out/source-s1-config-20261210/release13-final-3/release13/reports/actual-sourceline-regression.json>) |
| 已有用户反馈 | Hotfix2 仅本体启动；MPV1.0.8 本地重选续播；UI1.0.26 全屏进度条定向修复；画面比例/缩放本身正常 | [验收记录](<acceptance.md>)、[P2 记录](<p2-plan.md>) |
| GitHub 整理 | 最新构建、测试、说明和精简证据共 46 个变更文件已上传；二进制和私有材料留在 Git 外 | [12 月 8 日汇总](<daily-summary-2026-12-08.md>) |

上述用户反馈属于各自历史版本和具体场景。P0/P1 已按用户整体确认记录完成，继续复用已有原生面板、音频同步等实现；build.13 尚无新的实机验收记录，当前手机实际安装组合也未在本轮核对。

## 3. 未完工程总表

“待修”是已查证的工程缺口；“待规划”是仍未完成、下一批范围尚待选定。排序是本次建议，不代表已经执行。

| 编号 | 工程 | 状态 | 建议顺序与最小交付 |
| --- | --- | --- | --- |
| E1 | `release13` 路径配置贯通 | 已完成，独立审查通过 | 非默认完整签包、默认与非默认各九套 651/3858 通过，见[本批记录](<source-e1.md>) |
| E2 | 工具测试去除历史生成目录依赖 | 已完成 | 自包含语义检查与可指定位置的真实 host13 DEX roundtrip 已分离，当前 checkout pair 通过；见 `out/source-e2-20261208/` 与 release13 记录 |
| E3 | 跨机器环境恢复 | 材料与运行时清单已整理，第二环境待执行 | [恢复清单](<source-e3-recovery.md>)已区分同机路径、干净源码副本与独立环境；实际恢复另留记录 |
| S1 | 数据与业务源码接管 | S1-0～S1-3 已完成；S1-4 盘点/设计完成；S1-4a 已完成（完整 release13 重建 + 最终 UI DEX 绑定 + 门禁通过）；S1-4b～S1-7b 均已完成（Core `getSearch`、UI 调度、Core 搜索回调/解析链、UI 搜索历史、UI 搜索聚合；各自绑定一次 fresh release13） | 搜索模型、UI 调度、Core `getSearch`、搜索历史与结果聚合均已源码接管并各绑定一次 fresh release13；详情 fallback 与其余偏好持久化仍来自固定 core/UI DEX |
| S2 | 高层 Kotlin / Compose 工程 | 未恢复；现有管理页 raw Smali 已接管 | 需要持续编辑页面时优先选一页恢复，不重做已有 Smali 接管 |
| S3 | native / JNI 的独立源码构建 | 未完成，仍复用固定库 | 独立长期批次；先锁定一个库及其来源、ABI、依赖和构建方案 |
| P2-E | 自有品牌与界面统一 | 未启动 | 能力和发布方式稳定后做名称、图标、关于页及关键页面 |

### E1：路径配置贯通

**完成结果：** 已实现最终解析配置的父子进程传递、执行前后真实依赖核验和报告一致性检查；非默认位置完整签包通过，默认与非默认各 fresh 九套 651 场景 / 3858 断言通过。archive 路径或协程库身份变化时续跑停止。实现与本批摘要以[E1 记录](<source-e1.md>)为准，下面保留的是修复前缺口及其验收标准。

**当前推进：** E1、E2、S1-0、S1-1、S1-2、S1-3 已收尾；S1-4 搜索入口/调用/模型/存储/外部依赖盘点及实现设计已完成。S1-4a `SourceVisibilityKt.visibleSources` 已完成：release13-final-2 完整重建、最终 UI DEX `12ea4443…` 绑定、门禁 3 组用例/24 断言与负控通过（见 [S1-4a 记录](<../reports/source-s1-4a-20261211/README.md>)）；之后处理 S1-4b Core `SourceViewModel.getSearch`：T1 已完成，结构契约（66 方法 / 23 owner / 52 外部依赖）与 JVM doubles 行为回放（26 用例 / 104 断言 PASS、4 个真实字节码变异全部检出）均交付，T2 已按该契约完成最小 core owner 实现，T3 差分与负控、T4 fresh `release13-final-4` 全量构建与哈希绑定均已通过；S1-5 也已完成：`SearchViewModel` 5 个调度方法源码接管、75 用例 / 840 断言回放与 4 组负控、fresh `release13-final-5` 全量构建与哈希绑定（[S1-5 记录](<../reports/source-s1-5-20261212/README.md>)）。S1-6 Core 侧也已完成：搜索回调与 `json(...)`/`xml(...)` 解析链 17 个方法源码接管、51 用例 / 222 断言回放与 12 组负控、fresh `release13-final-6` 全量构建与哈希绑定（[S1-6 记录](<../reports/source-s1-6-20261212/README.md>)）。S1-6b UI 搜索历史也已完成：3 个方法源码接管、10 用例 / 120 断言与 4 组负控、fresh `release13-final-7` 全量构建与哈希绑定（[S1-6b 记录](<../reports/source-s1-7-20261212/README.md>)）。S1-7b UI 搜索聚合也已完成：`publishResult` 源码接管、13 用例 / 870 断言与 6 组负控、fresh `release13-final-8` 全量构建与哈希绑定（[S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>)）。下一步其余偏好持久化、详情 fallback 与 S2/S3/P2-E 排期。host ApiConfig 和插件合同留在各自边界内。

**完成标准：** 输入与工具搬到非默认位置后，fresh 九套实际 DEX 回归通过；报告能核对实际消费路径与摘要；默认路径模式仍可运行；配置/依赖变化使不匹配的续跑停止。生产源码或冻结测试变化后，另存新构建记录与实际 DEX 结果。

### E2：历史测试夹具

**现象与依据：** [canonical 测试](<../tools/test_build_host13.py#L18>)在类级初始化中读取历史下载器编译 Smali、`second-build` DEX 与原报告。它们不是固定输入清单的一部分，当前 fresh 构建也不生成那些旧目录。新克隆即使备齐清单，标准全量工具测试仍缺这组夹具。

**完成结果：** 自包含 canonical 语义测试与真实装配/回读检查已分离；当前 checkout 的 host13 roundtrip pair 通过，primary 11/11、secondary 37/37 owner 完整回读，负向寄存器 mutation 被门禁拒绝，输入、工具和源码摘要前后稳定。release13 集成又对 9 套宿主回归做了 fresh 复核。

**完成标准：** 没有历史 `out/` 的新工作目录可运行全部自包含测试；固定输入准备后可显式生成并执行装配检查；缺依赖会准确列出；原有负向语义检查继续检出变更。新的测试计数据实记录，124 项是旧基线的实际结果。

### E3：环境恢复与备份

**当前边界：** [锁定清单](<../tools/build-inputs.json>)固定了输入和部分工具身份，不是完整环境安装器。Git 克隆以外仍需原始 RAR、官方/Own APK 和插件、重建快照、工具与类库、独立签名归档；E2 的 roundtrip 夹具可由当前源码生成。[恢复说明](<repository.md#仓库之外还需备份>)列出备份类别；尚无第二套干净环境的完整通过记录。

**完成标准：** 按文档在干净源目录和另一套匹配环境中完成预检、构建和必要回归；报告列出实际输入、工具、路径与边界。只复制源码或在原工具环境另建工作目录，分别记录其范围。

### S1：主要业务仍是固定代码

**当前边界：** [模块图](<host-modules.md#本体总图>)中的搜索、详情仍主要来自固定 core/UI DEX；S1-1/S1-2 已接管收藏与历史，S1-3 已接管 `SourceBean` 和 `api_line_list` 的 `ApiLine` / `ApiLineCodec` / `ApiLineStore`。S1-4 已完成搜索调用、模型、存储与依赖盘点；S1-4a `SourceVisibilityKt.visibleSources` 已完成：release13-final-2 完整重建把最终 UI DEX `12ea4443…` 绑定进 build record，门禁与负控通过；`SourceViewModel.getSearch` / `getDetailFallbackSearch` 已完成源码接管并绑定进 fresh `release13-final-4`，S1-6 又把回调 `$17`/`$18`/`$18$1` 与 `json(...)`/`xml(...)` 解析链、`absXml`、`postSearchResult`/`postEmptySearchResult` 接管并绑定进 `release13-final-6`；S1-6b 接着把 `SearchViewModel` 的 `searchHistory`/`deleteHistoryItem`/`clearHistory` 接管并绑定进 `release13-final-7`；`checkPush`/`checkThunder` 仍是冻结 smali，host `ApiConfig` 不接管。

**已完成结果：** 收藏与历史闭环已完成：`VodCollect`/`VodCollectStore`、`VodRecord`/`VodHistoryStore` 四个源码 owner，以及 `RoomDataManger` 四个收藏 wrapper、三个历史 wrapper。S1-3 新增 `SourceBean`、`ApiLine`、`ApiLineCodec`、`ApiLineStore`；release13-final-3 core SHA 为 `586b2818813f2dfff6cab66f41a2ec4ea94c5d7a42c322a7541e59cbaa01cc74`，UI SHA 为 `dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`；宿主 651/3858、收藏 70/104、历史 41/792、SourceBean 62/62、源配置 23 项检查及负控通过。Room DAO_Impl、Android Room/LiveData/Flow/Compose、真实网络/Spider、设备与 ART 仍是边界。S1-4 搜索盘点及任务设计见[搜索设计](<source-search-20261211.md>)；S1-4a 已完成（完整 release13 重建、最终 UI DEX 绑定、门禁与负控通过），证据见 [S1-4a 记录](<../reports/source-s1-4a-20261211/README.md>)；S1-4b 已完成（`getSearch` 源码接管、差分与负控、`release13-final-4` 全量构建绑定），见 [S1-4b 记录](<../reports/source-s1-4b-20261211/README.md>)。

**完成标准：** 选中的模块由当前可编辑源码进入 `release13`，实际产物类来源可核对；同一接口的回归覆盖行为与失败路径；非目标、数据格式、包身份和插件合同保持或有明确迁移记录。只把完成的这一模块计入接管范围。

### S2：可持续编辑的高层界面

**当前边界：** [管理页](<screen-source.md>)五个完整类已可编辑、装配和回归；原始 Kotlin、Compose/Gradle 工程仍未恢复。UI 插件多数页面也仍以新版固定载荷为基础。[MainActivity 的双入口](<screen-source.md#保留的依赖和入口>)是 UI 插件优先、宿主 fallback，改变宿主页面未必改变用户当前看到的插件页面。

**下一小步：** 若目标是界面编辑，先确定改宿主 fallback 还是 UI 插件，再恢复一页的高层源码与可用构建配置；保留现有入口及回调约束。

**完成标准：** 该页从高层源码生成并进入正确分发目标，ABI/资源/合同与既定行为核对，实际 DEX 回归和非目标检查通过；真实布局、点击、重组结果继续单列，等待用户恢复专项验证或提供日常反馈。

### S3：native 源码与构建

**当前边界：** MPV Java 适配器可重编，[MPV native 库及资源仍来自固定输入](<../mpv-channel/README.md#可维护实现>)；宿主身份/完整性链和其他保留实现也有底层固定二进制依赖。现有自有封包和签名流程已工作，native 全源码恢复是另一项工程。

**下一小步：** 先选一个确需修改或替换固定依赖的库，锁定来源版本、JNI 符号、ABI、SONAME/NEEDED、工具链、许可和构建输入，证明最小替换可接入后再扩大范围。

**完成标准：** 选定库由锁定源码构建、ABI/JNI/依赖符合当前合同，封包回读通过；新库装载和真实播放/认证的设备结论另记。逐库推进，不用单个库成功代表全部 native 接管。

### P2-E：品牌与界面统一

沿用[P2-E 原计划](<p2-plan.md#p2-e品牌与界面统一>)：先名称/图标，再关于与版本信息，再关键页面一致性。当前暂用 Kore Own，正式名称尚未另行确定。

**完成标准：** 改动落入正确本体或 UI 分发目标，保持包名、自有签名、Provider、数据位置与插件稳定编号，保留必要署名；覆盖更新后配置、历史、收藏和已装插件的结果按实际反馈记录。

## 4. 暂停、条件触发与未排期项目

| 项目 | 当前状态 | 继续条件 / 依据 |
| --- | --- | --- |
| MPV 原始大小非全屏字幕 | 用户反馈仍失败，暂停 | 用户明确重开该项；[原反馈](<../mpv-channel/viewport-refresh/reports/user-feedback.json>)。已有候选和夹具通过记录保留 |
| build.13 专项实机验收 | 挂起，仍有未验证边界 | 用户恢复专项或日常反馈出现具体问题；[验收约定](<acceptance.md>)。不是继续开发的前置任务 |
| SAF / 有界 AFD 视频输入桥 | 条件任务，尚未实施完整适配 | 出现具体 URI/provider 读取失败时先核对路径；[AFD 当前实现](<../mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java#L320>)、[Stream 接口](<../mpv-channel/src/is/xyz/mpv/MPVLib.java#L111>)。普通本地视频和续播已有通过反馈 |
| 最近本地文件 / 一键继续 | 体验需求，未启动、未排期 | 单独明确需求；[P2-B](<p2-plan.md#p2-b本地视频与-saf-输入>)。不与重选同文件续播混为一项 |
| 其他插件新功能 / 全量源码化 | 当前非主线 | 用户此前选择“先编辑本体”；按明确需求分批，build.13 配套 Media3 更新已完成 |
| P2-A 日志与诊断扩展 | 已取消 | [原计划调整](<p2-plan.md#计划调整p2-a-已移出排期>)；已有日志和崩溃记录保留 |
| DRM、ISO/蓝光、32 位、双会话、插帧/复杂滤镜 | 当前阶段未纳入 | [原范围](<p2-plan.md#本阶段暂不加入>)，不列为完成当前阶段的条件 |

真实 Socket/TLS、完整新版依赖图、真实加密插件/JNI 解密、ART 装载、Compose 渲染和设备线程仍是明确验证边界。受控 JVM 成功不补写这些结果；专项挂起期间按已约定方式记录并继续其他工程。

安装器保留原 `Files.move(REPLACE_EXISTING)` 和失败语义，没有新增备份回滚。这是现状记录，另行改变安装事务语义需独立提出目标；详见[安装器说明](<../host/README.md#installer-差分>)。

## 5. 建议的下一轮

用户随后反馈“当前功能都没什么问题”，主线确定为逐模块源码化；又要求后续由主控规划并行执行。E1、E2、S1-0、S1-1、S1-2、S1-3 已完成；S1-4a 的 UI 可见源切片已交付；S1-4b 全部完成——T1 闭包/契约/行为回放、T2 Core `getSearch` 源码接管、T3 探针 DEX 差分与四组负控、T4 fresh release13 全量构建 `release13-final-4` PASS 并把最终 core `9fde403c…`、UI `5d202c5e…`、APK `f373e0be…` 与 runner 哈希绑定（[S1-4b 记录](<../reports/source-s1-4b-20261211/README.md>)、[绑定记录](<../reports/source-s1-4b-20261211/release13-final-4-binding.json>)）。S1-5 已完成：UI `SearchViewModel` 调度 seam 回放/源码/差分与 `release13-final-5` 全量构建（core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`），见 [S1-5 记录](<../reports/source-s1-5-20261212/README.md>)。S1-6 Core 侧已完成：回调 `$17`/`$18`/`$18$1` 与 `json(...)`/`xml(...)` 解析链回放/源码/差分与 `release13-final-6` 全量构建（core `56acdd6d…`、UI `c7074f0f…`、APK `cfe7e4e9…`），见 [S1-6 记录](<../reports/source-s1-6-20261212/README.md>)。S1-6b UI 搜索历史也已完成并绑定 `release13-final-7`（core `56acdd6d…`、UI `9141ffa4…`、APK `02db9519…`），见 [S1-6b 记录](<../reports/source-s1-7-20261212/README.md>)。S1-7b UI 搜索聚合已完成并绑定 `release13-final-8`（core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`），见 [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>)。下一轮做其余偏好持久化与详情 fallback；E3 第二环境复现、S2/S3/P2-E 分别排期。

新批次交付时记录：选定范围、修改源码、实际产物、必要测试与各自边界。保留原 build.13 冻结记录；新结果绑定新源码与 DEX，使用全新工作/产物目录。本体和插件继续分开交付，日常入口仍是[统一构建器](<../tools/build.py>)。

## 6. 环境与材料交接

- 固定二进制及工具按[清单](<../tools/build-inputs.json>)恢复；配置示例见[路径样例](<local-paths.example.json>)。私有材料只从既有归档使用，Git 和交接文档仅保存公开身份与摘要。
- 原工程交付位置见[交付记录](<../reports/build13-20261208/delivery-record.json>)，本地原始证据主要在 `out/upstream-build13-20261207/`。部分 `/tmp` 已清理。历史手机存储路径在上一轮整理环境未出现，使用时先核对挂载和实际文件，按摘要认定身份。
- GitHub 上轮通过官方 Git database API 快进到 `48c40d3`，本地和远端 tree/commit 完全一致；原因是普通 Git HTTPS 多次 TLS 中断。后续先查远端实际提交，避免重复上传；配置凭据保持现有存储方式。
- 修改产物后的清理按既有空间纪律进行：保留固定输入和验收基线，先检查进程占用，保留必要摘要与证据，签名归档单独保管。本批 release13 封包、回归报告、冻结摘要和最终空间审计均已留在 `out/source-s1-20261208/`；未自动安装或执行 Git 提交/推送。

新会话可直接使用：

```text
继续 Kore Own 项目。工作目录：
/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel
先读 docs/HANDOFF.md，核对 Git 状态并保留未提交文档。
已上传代码基线 `8c1dc6f`；S1-3 与 S1-4a 记录在当前工作树归档，先核对 Git 状态。S1-4a 已完成（release13-final-2、UI DEX `12ea4443…` 绑定）。S1-4b 已完成：T1 闭包 66 方法 / 23 owner / 52 外部依赖 + 26 用例 / 104 断言 + 4 组真实字节码变异全部检出；T2 `getSearch` 源码接管；T3 探针差分与负控；T4 fresh release13 `release13-final-4` PASS（core `9fde403c…`、UI `5d202c5e…`、APK `f373e0be…`），工具测试 242 项通过。见 [S1-4b 记录](<../reports/source-s1-4b-20261211/README.md>)。S1-5 已完成：`SearchViewModel` 5 个调度方法源码接管、75 用例 / 840 断言 + 4 组负控、fresh `release13-final-5` PASS（core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`），工具测试 259 项通过，见 [S1-5 记录](<../reports/source-s1-5-20261212/README.md>)。S1-6 Core 侧已完成：4 owner / 17 方法源码接管、51 用例 / 222 断言 + 12 组负控、fresh `release13-final-6` PASS（core `56acdd6d…`、UI `c7074f0f…`、APK `cfe7e4e9…`），工具测试 265 项通过，见 [S1-6 记录](<../reports/source-s1-6-20261212/README.md>)。S1-7b UI 搜索聚合已完成：`publishResult` 源码接管、13 用例 / 870 断言 + 6 组负控、fresh `release13-final-8` PASS（core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`），工具测试 297 项通过，见 [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>)。下一步其余偏好持久化与详情 fallback。字幕暂停、专项实机挂起；不要把未执行的网络/设备/ART验证记为通过。
```

## 7. S1-5 完成记录（2026-12-12）

UI `SearchViewModel` 调度 seam 已收尾，记录与绑定见 [S1-5 记录](<../reports/source-s1-5-20261212/README.md>)、[绑定记录](<../reports/source-s1-5-20261212/release13-final-5-binding.json>)：

- **T1 回放器**：`host/tests/ui_search_scheduler_check.py` + `host/tests/ui_search_scheduler_jvm/`，8 个 owner / 5 方法 / 25 用例 × SDK 29·34·35 = 75 用例 / 840 断言。自检（reference 对自身）PASS，证明 Python 镜像与真实字节码语义一致。
- **T2 源码**：`ui-src/.../SearchViewModel.java` 只实现 5 个迁移方法（`submitTask`、`takeNextTask`、`startNextTask`、`markFinished`、`finishIfDone`），`stage_search_view` 用 javac + d8 汇回 UI DEX，保留 78 个既有成员，编译期 stub 不进 DEX。
- **T3 差分**：reference 链内 `pre-search-view.dex`（`da6da8b4…`）对 candidate `5fffde9d…` PASS，75 用例 / 840 断言，只有目标 owner 变化；四组真实字节码负控（`capacity-inverted`、`take-token-not-compared`、`mark-finished-adds`、`finish-keeps-searching`）全部检出。
- **T4 全量构建**：fresh `release13-final-5` PASS——宿主九套回归 651/3858、收藏 70/104、历史 41、SourceBean 62、搜索 26/104、源配置 23、UI 可见源 3/24、UI 搜索调度 75/840，签名 v2+v3 与 `zipalign` 独立复核通过；core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`（17,139,814 B）。
- 拒收构建 `release13-gate-rejected-1`（16:37）在调度闸门被拒（`Scheduler owner/method inventory differs`）；留下的调度报告参考 DEX 为中间产物 `ed152bbd…`、候选 `64f6c568…`，与最终链不一致。对齐后 17:56 重跑通过；该目录产物已回收，只留报告与日志作证据，未写 build record。
- 中间目录 `build/s1-5-stage/stage-work` 已在 T4 完成后回收；设备/网络/ART/Compose 验证仍属挂起边界，不得记为通过。

搜索闭环已在第 8、9、10 节收尾（Core 侧 §8、UI 搜索历史 §9、UI 聚合回填 §10）；下一步其余偏好持久化与详情 fallback。

## 8. S1-6 Core 侧完成记录（2026-12-12）

Core 搜索回调与 `json(...)`/`xml(...)` 解析链已收尾，记录与绑定见 [S1-6 记录](<../reports/source-s1-6-20261212/README.md>)、[绑定记录](<../reports/source-s1-6-20261212/release13-final-6-binding.json>)：

- **T1 回放器**：`host/tests/core_search_check.py` + `host/tests/core_search_jvm/`，4 个 owner / 17 个迁移方法 / 51 用例 / 222 断言；观察事件、请求参数与结果结构。Gson/XStream 用发放 APK `classes2.dex` 的真实副本，OkGo/OkHttp/LiveData/Handler/EventBus/Spider 为替身。
- **T2 源码**：`core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel.java` 与 `$17`、`$18`、`$18$1` 三份回调源码；`compile_search` 三段 javac（model classpath / owner shape / 36 个 stub）+ d8 + 反汇编，`stage_search` 只拼接 17 个方法体，其余 96 个成员与类壳、字段、注解保持冻结 smali。
- **T3 差分**：链内 pre-search core DEX 对最终 core `56acdd6d…` PASS——变化限定 4 个 owner / 15 个方法，`getDetailFallbackSearch` 与 `postSearchResult` 编译结果与冻结 smali 字节一致；DEX 事实 `symbolsEqual`/`referencesEqual`/`budgetEqual`。
- **负控**：12 组真实字节码变异全部检出（`search-no-source-guard` 25、`json-search-channel-branch` 16、`search-wd-parameter-renamed` 14、`post-empty-search-channel` 14、`search-detail-flag-dropped` 11、`post-result-fallback-direct` 6、`search-empty-result-channel` 4、`dispatch-quick-flag` 3，其余四组各 1）。
- **T4 全量构建**：fresh `release13-final-6` PASS——宿主九套回归 651/3858、收藏 70/104、历史 41/792、SourceBean 62、源配置 23 项、Core 搜索 51/222（12 负控）、UI 可见源 3/24、UI 搜索调度 75/840；工具测试 265 项；签名 v2+v3 与 `zipalign` 复核通过；core `56acdd6d…`（512 类，变化 10 类）、UI `c7074f0f…`、APK `cfe7e4e9…`（17,139,814 B）。
- 拒收构建 `out/source-s1-6-20261212-rejected-1`：`release13-core-regression` 报 `Non-search method changed: absXml(...)`，是闸门基线分类漏了该迁移方法；两次构建的 core DEX 反汇编 `diff -rq` 为 0 差异。补进 `SEARCH_METHODS` 后重跑通过；该目录产物已回收，只留拒收报告与日志，未写 build record。
- 剩余边界：`checkPush`/`checkThunder` 仍是冻结 smali；设备/ART、真实网络、插件爬虫与 Compose 渲染未执行；UI `SearchUiState` 聚合回填与搜索历史/偏好持久化留给 S1-6 后半段。

## 9. S1-6b 完成记录（2026-12-13）

UI `SearchViewModel` 搜索历史 seam 已收尾，记录与绑定见 [S1-6b 记录](<../reports/source-s1-7-20261212/README.md>)、[绑定记录](<../reports/source-s1-7-20261212/release13-final-7-binding.json>)：

- **T1 回放器**：`host/tests/ui_search_history_check.py` + `host/tests/ui_search_history_jvm/`，5 个 owner / 3 个迁移方法 / 10 用例 / 120 断言；`Hawk`、`HistoryHelper`、`MutableStateFlow`、`CollectionsKt` 等 24 个替身，真实 DEX 字节码在隔离 JVM 里执行，自带独立 Python 语义模型自检。
- **T2 源码**：`ui-src/.../SearchViewModel.java` 新增 `searchHistory`、`deleteHistoryItem`、`clearHistory`（缺省空表、删除后以 `0x7ff7f` 掩码回填、清空经 `HistoryHelper.clearSearchHistory()` 落库），`SEARCH_VIEW_METHODS` 扩到 8 个，编译 stub 不进 DEX。
- **T3 差分**：链内 pre-search-view UI DEX `76ff6356…` 对 candidate `9141ffa4…` PASS，变化限定 `SearchViewModel` 一个 owner 的 3 个方法；四组真实字节码负控（`search-history-key` 6、`delete-history-mask` 2、`clear-history-mask` 1、`delete-null-check` 1）全部检出；5 个调度方法仍通过 75/840。
- **T4 全量构建**：fresh `release13-final-7` PASS——宿主九套回归 651/3858、收藏 70/104、历史 41/792、SourceBean 62、Core 搜索 51/222、源配置 23 项、UI 可见源 3/24、UI 搜索调度 75/840、UI 搜索历史 10/120（4 负控）；工具测试 278 项；签名 v2+v3 与 `zipalign` 复核通过；core `56acdd6d…`（未变化）、UI `9141ffa4…`、APK `02db9519…`（17,139,814 B）。
- 本批首个完整构建即通过，无拒收构建；`build/s1-7` 与 `/tmp/rev-kore-release13-s1-7` 中间目录在 T4 后回收。
- 剩余边界：其余偏好项仍是冻结 DEX；设备/ART、真实 Hawk 存储、Compose 渲染未执行。

## 10. S1-7b 完成记录（2026-12-13）

UI `SearchViewModel.publishResult` 聚合回填 seam 已收尾，记录与绑定见 [S1-7b 记录](<../reports/source-s1-7b-20261213/README.md>)、[绑定记录](<../reports/source-s1-7b-20261213/release13-final-8-binding.json>)：

- **T1 回放器**：`host/tests/ui_search_aggregate_check.py` + `host/tests/ui_search_aggregate_jvm/`，7 个 owner / 1 个迁移方法 / 13 用例 / 15 观察步 / 870 断言 / 29 字段；`AggregateFlow`（可注入一次 CAS 失败）、`TracingOrderMap` 观察比较器查询，真实 DEX 字节码在隔离 JVM 里执行，自带独立 Python 语义模型自检。
- **T2 源码**：`ui-src/.../SearchViewModel.java` 的 `publishResult` 先按 `resultOrder` 登记序号，再在 `_state` 的 compare-and-set 重试循环里改写 `results`/`tabs`，按登记顺序扁平化 `aggregated`，经 `copy$default` 掩码 `0x7ff97` 发布；排序仍委托发放的 `sortedBy` 比较器（编译 stub 不进 DEX），`SearchUiState` 类本体不在本批。
- **T3 差分**：链内 pre-search-view UI DEX `e96b81e1…` 对 candidate `1a9d1691…` PASS，变化限定 `SearchViewModel` 一个 owner（7 个 owner 子集内）；比较器方法摘要 `43c54521…` 两侧一致；6 组真实字节码负控（`tab-dedup-removed` 2、`aggregated-sort-neutralized` 5、`items-filter-removed` 2、`order-counter-read-only` 15、`empty-items-tab-guard-removed` 1、`copy-mask-widened` 14）全部检出。
- **T4 全量构建**：fresh `release13-final-8` PASS——宿主九套回归 651/3858、收藏 70/104、历史 41/792、SourceBean 62、Core 搜索 51/222、源配置 23 项、UI 可见源 3/24、UI 搜索调度 75/840、UI 搜索历史 10/120、UI 搜索聚合 13/870（6 负控）；工具测试 297 项；签名 v2+v3 与 `zipalign` 复核通过；core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`（17,139,814 B）。
- 拒收构建：`out/source-s1-7b-20261213/release13-gate-rejected-1/`（日志同名 `build-release13-final-8.log`）在聚合闸门以 `Aggregate bytecode negative controls did not detect every mutation` 拒收——九套回归当时已 PASS，但 `build_release13.py` 的 `SEARCH_AGGREGATE_NEGATIVES` 仍写 5 组而本批为 6 组；补齐第 6 组 `copy-mask-widened` 后重跑通过，该目录只留拒收报告与日志，未写 build record。
- core 与上一批逐字节比对：同为 821,708 字节，仅 38 字节差异（`checksum`/`signature` 24 字节 + 6 处 debug 元数据），索引表计数与内容全同，本批未触碰 core。
- 剩余边界：`SearchUiState` 类本体、其余偏好项仍是冻结 DEX；设备/ART、真实 Hawk 存储、Compose 渲染未执行。

恢复用语：

```text
继续 Kore Own 项目。工作目录：
/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel
先读 docs/HANDOFF.md 第 10 节：S1-7b 已完成（release13-final-8，core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`，工具测试 297 项）。S1-6 搜索闭环已收尾；下一步其余偏好持久化、详情 fallback 与 S2/S3/P2-E 排期。字幕暂停、专项实机挂起；不要把未执行的网络/设备/ART验证记为通过。
```
