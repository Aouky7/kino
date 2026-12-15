# Kore Own 会话交接与未完工程

更新于 2026-12-15。**E1、E2 和 S1-0 至 S1-12 的计划范围已完成。建议下一步验证 E3 独立环境恢复。** 当前工程候选是 `release13-s1-12e`。同机测试与公开材料核对已有结果，第二环境尚未重建。

## 1. 接手入口

1. 在目标仓库执行 `pwd`、`git status --short --branch`、`git log -1`，确认提交与本地改动。本机工作树为 `/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel`，分支 `sync/daily-20261206` 跟踪 [origin/main](<https://github.com/Aouky7/kore-own/tree/main>)。S1-12 代码与报告已随 [2e8bb26](<https://github.com/Aouky7/kore-own/commit/2e8bb26fc7780dfa5979cc261c12ecfd178cec75>) 入库。后续提交以实际 Git 状态为准。
2. 核对 [LATEST.json](<../LATEST.json>) 的 `release13EngineeringBuild` 与 [S1-12 构建绑定](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>)。顶层 `baseline` 记录用户验收过的 Hotfix2，工程候选另列。当前手机安装组合未核对。
3. 复现构建先读 [E3 恢复清单](<source-e3-recovery.md>)。继续源码化先查[下表](<#2-已完成基线>)与[路线图](<source-roadmap.md>)，确认目标方法、保留成员和分发位置。历史批次的待办以本页和后续绑定记录为准。

## 2. 已完成基线

**工程候选** `release13-s1-12e` 已完整重建。宿主 `1.6.0 / 10010`，UI `1.0.27`，Media3 `1.0.7`，MPV `1.0.9`。包名 `com.koreplay.ownapp` 和自有签名保持不变。本体与插件[独立分发](<distribution.md>)，本体不内嵌插件，启动不播种。

- [S1-12 报告](<../reports/source-s1-12-20261214/README.md>)记录了 397 项工具测试、15 项构建门禁通过。其中宿主九套回归覆盖 651 个场景、3858 条断言。APK v2/v3 签名、zipalign、跨插件成员引用及封包回读通过。
- APK `e39decc4…`，Core DEX `9bcf0a3f…`，UI DEX `11843b3d…`。本机复核了[四件产物摘要](<../reports/source-s1-12-20261214/SHA256SUMS>)及宿主主次 DEX、Core 和 UI DEX，均与本次绑定一致。交付前按完整摘要认定文件，不能只看版本号。
- [用户验收](<acceptance.md>)保留 Hotfix2 `10009` 仅本体启动、MPV `1.0.8` 本地重选续播、UI `1.0.26` 全屏进度条及 P0/P1 整体反馈。S1-12 未自动安装，未替换用户验收基线。

### 源码接管范围

[宿主](<../host/README.md>)已有 11 个 Java 模块，31 份 Java 源文件编成 42 个类，另有 6 个 Smali 类，其中 5 个为管理界面。以下批次的源码均进入相应的 Core 或 UI 产物。逐批实现、差分、拒收原因和构建记录见各行链接。

| 批次 | 已完成范围 |
| --- | --- |
| [S1-0 至 S1-2](<../reports/source-s1-20261209/README.md>) | 收藏盘点，`VodCollect`、`VodCollectStore`、`VodRecord`、`VodHistoryStore`，收藏读写、历史与续播委派 |
| [S1-3](<../reports/source-s1-20261210/README.md>) | `SourceBean`、`ApiLine`、`ApiLineCodec`、`ApiLineStore` 及两个 UI 源配置委派方法 |
| [S1-4 设计](<source-search-20261211.md>)、[S1-4a](<../reports/source-s1-4a-20261211/README.md>)、[S1-4b](<../reports/source-s1-4b-20261211/README.md>) | 搜索依赖盘点、UI 可见源过滤、Core `getSearch` 与 `getDetailFallbackSearch` 两个搜索入口 |
| [S1-5](<../reports/source-s1-5-20261212/README.md>)、[S1-6](<../reports/source-s1-6-20261212/README.md>) | UI 任务调度 5 个方法。Core 搜索入口、三个回调类、JSON/XML 解析与结果发布共 17 个方法，含 S1-4b 的两个入口 |
| [S1-6b](<../reports/source-s1-7-20261212/README.md>)、[S1-7b](<../reports/source-s1-7b-20261213/README.md>) | UI 搜索历史读取、删除、清空及 `publishResult` 聚合回填。`release13-final-8` 是这一批的历史构建 |

### S1-8 至 S1-12 的新增范围

每行的用例和断言来自参考与候选 DEX 的受控 JVM 回放。负控列为实际检出的变异数与总数。批次编号链接到报告，构建名链接到本批绑定。

| 批次 | 源码范围 | 用例 / 断言 | 负控 | 构建 |
| --- | --- | ---: | ---: | --- |
| [S1-8](<../reports/source-s1-8-20261213/README.md>) | `SearchViewModel` 的 6 个偏好方法，覆盖来源屏蔽、仅默认源、预告视图和结果视图 | 16 / 288 | 6/6 | [release13-s1-8-final](<../reports/source-s1-8-20261213/release13-s1-8-binding.json>) |
| [S1-9](<../reports/source-s1-9-20261214/README.md>) | `SearchUiState` 构造、复制、查询、相等性及访问器共 26 个方法 | 50 / 200 | 9/9 | [release13-s1-9d](<../reports/source-s1-9-20261214/release13-s1-9d-binding.json>) |
| [S1-10](<../reports/source-s1-10-20261214/README.md>) | `AppDataManager` 及两个回调类共 8 个方法，涵盖初始化、迁移、备份与恢复 | 12 / 77 | 7/7 | [release13-s1-10d](<../reports/source-s1-10-20261214/release13-s1-10d-binding.json>) |
| [S1-11](<../reports/source-s1-11-20261214/README.md>) | `HistoryHelper` 全部 10 个声明方法，覆盖搜索与 API 历史、线路编解码、合并与清空 | 16 / 175 | 11/11 | [release13-s1-11b](<../reports/source-s1-11-20261214/release13-s1-11b-binding.json>) |
| [S1-12](<../reports/source-s1-12-20261214/README.md>) | `RoomDataManger` 的 13 个业务方法，含先前的收藏与历史委派、事务写入、当前 API、Gson 与记录名处理 | 17 / 67 | 8/8 | [release13-s1-12e](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>) |

### 仍依赖固定实现的部分

- 详情回退**搜索入口**已接管，完整详情业务及页面仍需单独盘点。`SourceViewModel.checkPush`、`checkThunder` 和宿主 `ApiConfig` 保留原实现。
- `SearchViewModel` 的 83 个方法中 15 个来自 Java，68 个保持冻结。聚合排序仍复用原比较器。`SearchUiState` 保留 `<clinit>`、默认参数构造桥和 `copy$default`。源码范围见 [UI 构建器](<../tools/patch_ui13.py>)。
- `AppDataManager` 相关类保留 4 个构造或初始化成员。`RoomDataManger` 保留两个 R8 合成桥及类壳、字段，`RoomDataManger$1`、`AppDataBase_Impl` 和 Room 生成的 DAO 实现仍来自固定字节码。S1-12 对比 S1-11 只改变了一个类，另外 511 个类保持一致。见 [Core 构建器](<../tools/patch_core13.py>)及[回放记录](<../reports/source-s1-12-20261214/actual-roomdata-regression.json>)。

## 3. 未完工程总表

| 项目 | 当前状态 | 下一步与完成依据 |
| --- | --- | --- |
| **E3 独立环境恢复** | 优先建议。本机准备检查已开展，独立环境待落实 | 按[恢复清单](<source-e3-recovery.md>)恢复工具链与输入，跑预检、回归、全量构建和产物回读，记录共享层 |
| 其余业务源码 | 按需选择 | 先列目标类、调用点和固定依赖，再用[源码化完成标准](<source-roadmap.md#如何认定源码化完成>)验证最终产物与行为 |
| S2 高层界面 | Kotlin / Compose 工程未恢复 | 先确认 [UI 插件优先与宿主后备入口](<screen-source.md#保留的依赖和入口>)，按页恢复高层源码和构建配置。渲染与交互单独验收 |
| S3 native / JNI | [MPV Java 适配器](<../mpv-channel/README.md#可维护实现>)可编译，原生库仍是固定输入 | 逐库核对来源、许可、ABI、JNI 与依赖，再验证源码构建及封包。设备装载与播放另记 |
| [P2-E 品牌与界面](<p2-plan.md#p2-e品牌与界面统一>) | 未启动，暂用 Kore Own | 确定名称和图标，再统一关于页、版本与关键页面，维持包名、签名、数据位置和插件编号 |

### E1 路径配置贯通

[同机迁移已通过](<../reports/source-e1-20261208/validation.json>)。默认和替代路径各完成九套实际 DEX 回归，替代路径完成签包。原环境的 JDK 别名与实际路径启动表现不同，恢复时核对 [Java 环境说明](<source-e1.md#当前环境与边界>)。

### E2：历史测试夹具

自包含单测与真实 DEX 装配已分离。无历史输出时从仓库根目录运行 `python3 -B -m unittest discover -s tools -p 'test_*.py'`。真实装配另用 [check_host13_roundtrip.py](<../tools/check_host13_roundtrip.py>)，需要 `host_base` 与 `host` 两份 APK。已有主 DEX 11/11、次 DEX 37/37 个类回读通过和寄存器变异被拒记录。完整调用见 [E3 执行顺序](<source-e3-recovery.md#恢复执行顺序>)。

## 4. 暂停、条件触发与未排期项目

| 项目 | 当前状态与继续条件 |
| --- | --- |
| MPV 原始大小非全屏字幕 | [用户反馈仍失败](<../mpv-channel/viewport-refresh/reports/user-feedback.json>)，按要求暂停，明确重开后再处理 |
| build.13 专项实机验收 | [挂起](<acceptance.md>)，用户恢复专项或反馈具体问题时继续。开发可独立推进 |
| SAF / 有界 AFD 视频输入 | 出现具体 URI 或 provider 读取失败时，再核对 [AFD 读取](<../mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java#L320>)与 [Stream 接口](<../mpv-channel/src/is/xyz/mpv/MPVLib.java#L111>) |
| 最近本地文件 / 一键继续 | [P2-B](<p2-plan.md#p2-b本地视频与-saf-输入>) 未排期，已有用户反馈仅覆盖重选同文件续播 |
| 其他插件与高级播放能力 | 插件按明确需求分批。DRM、ISO/蓝光、32 位、双会话、插帧及复杂滤镜[未纳入本阶段](<p2-plan.md#本阶段暂不加入>) |
| P2-A 日志扩展 | [已取消](<p2-plan.md#计划调整p2-a-已移出排期>)，现有日志和崩溃记录保留 |

实际 Android/ART、Compose 渲染、设备线程、真实 Room/SQLite、Hawk 存储、网络、Spider、JNI 及播放仍需单独验证。安装器沿用原替换与失败语义，没有新增备份回滚，见[安装器说明](<../host/README.md#installer-差分>)。

## 5. 下一轮从 E3 开始

1. 先确认第二台匹配机器或独立 rootfs / VM，记录共享内核、挂载与工具来源。仅换目录、使用同一套工具链的结果归入 E1/E2。环境尚未落实时可以独立推进其他已选的源码任务。
2. 按[仓库外备份说明](<repository.md#仓库之外还需备份>)和[E3 清单](<source-e3-recovery.md>)核对目标输入、工具运行时、六份外部 Core 参考 DEX 与 Git 内的历史规范记录。私有签名归档独立管理。仅跑 `check release13` 覆盖不到这六份 DEX。
3. 以 `release13` 为目标，在新目录按[构建说明](<build13.md>)生成本轮记录。核对 15 项门禁、签名、对齐、最终文件和实际 DEX。保留旧批次证据，记录新环境的差异和未执行项。构建不自动安装或覆盖用户数据。
