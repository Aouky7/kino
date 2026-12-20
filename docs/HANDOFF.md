# Kore Own 会话交接与未完工程

更新于 2026-12-20。**build.20 第一阶段迁移与第二阶段 S1 源码化重放均已完成并交付。** 入口见 [build.20 第二阶段交接](<../reports/upstream-build20-20261215/phase2-release.md>)（历史见 [第一阶段交接](<../reports/upstream-build20-20261215/phase1-release.md>)）：第二阶段重建 17 批参考链并逐批重放，全量累积构建 `phase2-final1` 通过全部强制门禁，九套宿主回归 871 场景 / 14801 断言通过，封包签名与认证回读、独立只读审计（含参考链规范 DEX 对照）通过；本体与十个插件已交付到固定目录。尚无 Android 实机验收结论。源码化的目标、阶段顺序与门禁以[源码化总计划](<source-master-plan.md>)为准。

## 0. 当前进行中（2026-12-20）

- **主线：阶段 D（S3 native / JNI）。** 四库已全部源码构建并封入插件：`libmpvjni.so`（MPV `1.0.10`），`libmpv.so`/`libmpvffm.so`/`libmpv_cxx_rt.so`（MPV `1.1.4`）。1.1.4 起播闪退的根因是构建误加 `-L$SYS/usr/lib` 导致整个 bionic libc 静态混入，已在 **1.1.8** 修复（动态 `libc.so`、零 libc 导出、`.init_array` 2 项），**用户设备验证播放正常**。记录见[三库报告](<../reports/upstream-build20-20261215/phaseD-mpvcore.md>)与[根因报告](<../reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)。
- **Git 状态**：`main` 与 `sync/daily-20261206` 均到 `61d08ba`，已推送 `Aouky7/kore-own`。本机工作树 `.agents/worktrees/add-mpv-channel` 干净。
- **遗留**：1.1.4–1.1.8 的重编脚本原在 `/tmp/rev-kore-d/mpvlib/`，已被系统清理；重建按根因报告第 6 节的约束重写（链接参数不得出现 `-L$SYS/usr/lib/aarch64-linux-android*`）。
- **旁支（不属于源码化计划）**：`/root/workspace/koreplay-tv` 是 2026-11-29 留下的 FongMi/TV 定制版工作（去 MPV、换官方 Media3、独立 `applicationId`），60 个改动保持未提交状态；不要与本源化计划的阶段、门禁和交付混用。

下文保留 build.13 历史完成证据。**E1、E2、同机恢复的隔离 ARM64 用户空间构建（共享本机内核/PRoot 挂载）和 build.13 S1-0 至 S1-14 的计划范围已完成。** 历史工程候选为 `release13-s1-14d`；独立机器/VM 或跨环境备份恢复仍未执行。

## 1. 接手入口

1. 在目标仓库执行 `pwd`、`git status --short --branch`、`git log -1`，确认提交与本地改动。本机工作树为 `/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel`，分支 `sync/daily-20261206` 跟踪 [origin/main](<https://github.com/Aouky7/kore-own/tree/main>)。S1-14 及此前代码与报告已入库（提交 `7105e13`）。后续提交以实际 Git 状态为准。
2. 核对 [LATEST.json](<../LATEST.json>) 的 `release20Phase2EngineeringBuild`（当前工程候选）及 [独立审计](<../out/upstream-build20-20261217/phase2-audit/phase2-independent-audit.json>)。顶层 `baseline` 记录用户验收过的 Hotfix2，历史工程候选另列；当前手机安装组合未核对。
3. 继续 build.20 工作先读第二阶段交接，核对源码冻结与最新产物后再操作；阶段 A 已完成，阶段 B 的[类级盘点](<../reports/upstream-build20-20261215/phaseB-inventory.md>)已完成，按[源码化总计划](<source-master-plan.md#4-阶段与顺序>)从 B1a 起分批源码化。复现历史 build.13 时再读 [E3 恢复清单](<source-e3-recovery.md>)与[源码化路线图](<source-roadmap.md>)。

## 2. 已完成基线

**工程候选** `release13-s1-14d` 已完整重建。宿主 `1.6.0 / 10010`，UI `1.0.27`，Media3 `1.0.7`，MPV `1.0.9`。包名 `com.koreplay.ownapp` 和自有签名保持不变。本体与插件[独立分发](<distribution.md>)，本体不内嵌插件，启动不播种。

- [S1-14 报告](<../reports/source-s1-14-20261215/README.md>)记录了 463 项工具测试、16 项构建门禁通过。宿主九套回归覆盖 651 个场景、3858 条断言；Core/UI 回放包含新增 `hasPlayableDetail` 33 用例 / 198 断言和 8 组负控；独立绑定核验 561 项断言通过。
- APK `fadf0017…`，Core DEX `11b486ad…`，UI DEX `f75dbdd0…`；见 [S1-14 构建绑定](<../reports/source-s1-14-20261215/release13-s1-14d-binding.json>)。S1-14 最终 Core 相对 S1-13 只改变 `SourceViewModel` 一个 owner，UI 的 8,867 个 owner 规范化逐类一致；详见 [规范化对照](<../reports/source-s1-14-20261215/s1-14-vs-s1-13-canonical.json>)。
- [E3 恢复记录](<../reports/source-e3-20261215/README.md>)：同机恢复的 ARM64 用户空间完成预检、397/399 项工具测试、两次宿主回读、完整 `release13` 重建、15 项回归、修正搜索补验和绑定核验。与宿主共享内核、PRoot 挂载及设备节点，不是独立机器/VM。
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
| [S1-13](<../reports/source-s1-13-20261215/README.md>) | `VodInfo` 四个业务方法：数字提取、剧集倒序判断、原地反转和 14 个资料字段转换 | 48 / 869 | 7/7 | [release13-s1-13c](<../reports/source-s1-13-20261215/release13-s1-13c-binding.json>) |
| [S1-14](<../reports/source-s1-14-20261215/README.md>) | `SourceViewModel.hasPlayableDetail`：首条视频可播详情判断 | 33 / 198 | 8/8 | [release13-s1-14d](<../reports/source-s1-14-20261215/release13-s1-14d-binding.json>) |

### 仍依赖固定实现的部分

- 详情回退**搜索入口**已接管，`VodInfo` 四个剧集/播放资料方法和 `SourceViewModel.hasPlayableDetail` 已接管；完整详情业务、`checkPush`、`checkThunder`、宿主 `ApiConfig` 及页面仍需单独盘点。
- `SearchViewModel` 的 83 个方法中 15 个来自 Java，68 个保持冻结。聚合排序仍复用原比较器。`SearchUiState` 保留 `<clinit>`、默认参数构造桥和 `copy$default`。源码范围见 [UI 构建器](<../tools/patch_ui13.py>)。
- `AppDataManager` 相关类保留 4 个构造或初始化成员。`RoomDataManger` 保留两个 R8 合成桥及类壳、字段，`RoomDataManger$1`、`AppDataBase_Impl` 和 Room 生成的 DAO 实现仍来自固定字节码。S1-12 对比 S1-11 只改变了一个类，另外 511 个类保持一致。见 [Core 构建器](<../tools/patch_core13.py>)及[回放记录](<../reports/source-s1-12-20261214/actual-roomdata-regression.json>)。

## 3. 未完工程总表

| 项目 | 当前状态 | 下一步与完成依据 |
| --- | --- | --- |
| **build.20 第一阶段** | 已完成并交付：构建、九套回归、封包签名、认证回读与最终只读核验通过；原失败、校准及历史任务记录保留 | [第一阶段交接](<../reports/upstream-build20-20261215/phase1-release.md>)列出实际报告、版本、产物摘要与交付记录 |
| **build.20 第二阶段** | 已完成并交付：17 批 S1 重放（参考链 + 逐批差分/负控）、累积构建 `phase2-final1`、九套回归、封包签名、独立审计与规范 DEX 对照、固定目录交付均通过 | [第二阶段交接](<../reports/upstream-build20-20261215/phase2-release.md>)列出参考链、回放、构建、审计与交付证据 |
| **build.20 阶段 B（S1 剩余业务）** | 类级盘点已完成（[报告](<../reports/upstream-build20-20261215/phaseB-inventory.md>)），尚未开工 | 从 B1a 起按批实现、编译拼接、双 DEX 回放与负控，全部完成后累积构建、审计与交付 |
| **E3 环境恢复** | 同机恢复的隔离 ARM64 用户空间已完成预检、回归、全量构建和产物绑定；未在独立机器/VM 执行 | [本次记录](<../reports/source-e3-20261215/README.md>)；后续若需跨设备证明，在第二环境按[恢复清单](<source-e3-recovery.md>)重跑并记录共享层 |
| 其余业务源码 | 按需选择 | 先列目标类、调用点和固定依赖，再用[源码化完成标准](<source-master-plan.md#2-完成标准与门禁>)验证最终产物与行为；阶段顺序见[源码化总计划](<source-master-plan.md>) |
| S2 高层界面 | Kotlin / Compose 工程未恢复 | 先确认 [UI 插件优先与宿主后备入口](<screen-source.md#保留的依赖和入口>)，按页恢复高层源码和构建配置。渲染与交互单独验收 |
| S3 native / JNI | 首个库已做：`libmpvjni.so`（mpv-android `1d94206`，MIT）由锁定源码构建，JNI 合同 7 项 + 4 负控通过，封入 `mpv 1.0.10` 插件回读一致；`libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so` 仍为固定输入；设备装载/播放未执行 | 见[阶段 D 报告](<../reports/upstream-build20-20261215/phaseD-libmpvjni.md>)与[盘点](<../reports/upstream-build20-20261215/phaseD-inventory.md>)；后续库逐库核对来源、许可、ABI、JNI 与依赖，设备装载与播放另记 |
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

## 5. 下一轮安排

当前 build.20 阶段 A（S1 重放）已完成并交付；阶段 B（S1 剩余业务）的类级盘点已完成，下一步从 B1a 起按批开工。下面 E3、后续源码化与页面/native 项待用户指定相应范围后执行。

1. 同机恢复环境已提供完整构建证据，但它仍共享本机内核/PRoot 挂载；若需要独立机器/VM 结论，按[E3 清单](<source-e3-recovery.md>)在第二环境重跑并如实记录共享层。不能把当前结果扩大为跨设备或 Android/ART 验收。
2. 阶段 B 的类级盘点见[阶段 B 盘点](<../reports/upstream-build20-20261215/phaseB-inventory.md>)：目标为 `SourceViewModel` 主类 62 个真实方法 + 33 个内部类（86 真实方法）、宿主 `ApiConfig` 98 个真实方法 + 17 个内部类、`SearchViewModel` 68 个方法 + 24 个内部类，另列 `AbsJson$AbsJsonVod` 与 `ApiConfigViewModel` 候选；建议批次 B1a–B10。页面级 S2 按[路线图](<source-roadmap.md#s1-详情与播放之后的安排>)评估宿主后备插件管理页高层源码；S3 native/JNI 首选 MPV JNI 桥；P2-E 名称与图标待用户确定。
3. 继续沿用[仓库外备份说明](<repository.md#仓库之外还需备份>)：Core 参考 DEX 现为八份（含 `core-vodinfo-s1.dex` 与 `core-playabledetail-s1.dex`）并单独备份，`tools/baselines/` 在 Git 外；只跑顶层预检覆盖不到这些文件。构建不自动安装或覆盖用户数据。
4. 上游 `v1.6.0-build.20`（本体 1.0.17、UI 1.0.19、Media3 1.0.8）已下载认证并进入第一阶段；[最初发行说明核对](<upstream-build20-review-20261215.md>)保留为历史盘点，当前执行状态以顶部第一阶段交接为准。
