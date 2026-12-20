# 文档导航

先从[项目首页](<../README.md>)查看当前状态，精确版本和验收引用以 [LATEST.json](<../LATEST.json>) 为准。以下按维护任务分组；历史候选和未通过场景不等于当前已验收版本。

**当前入口（2026-12-20）**：名称 **Kino**（1.6.0 / 1006001）；源码化阶段 A/B/D 完成、C 取消、E 部分完成，详见[源码化总计划](<source-master-plan.md>)与[会话交接](<HANDOFF.md>)。阶段 D 的 native 证据见[三库报告](<../reports/upstream-build20-20261215/phaseD-mpvcore.md>)、[1.1.8 根因报告](<../reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)、[media3 七库报告](<../reports/upstream-build20-20261215/phaseD-media3ffmpeg.md>)与[盘点](<../reports/upstream-build20-20261215/phaseD-inventory.md>)。

## 开发与构建

| 文档 | 内容 |
| --- | --- |
| [源码化总计划](<source-master-plan.md>) | 目标、不变量、完成标准与门禁、阶段 A–E 顺序与状态、阶段 A 施工要点、待用户决定事项；源码化的唯一总入口 |
| [会话交接与未完工程](<HANDOFF.md>) | 新会话接手入口、构建复现缺口、后续源码接管及暂停/条件任务；继续项目时先读 |
| [build.20 第二阶段交接](<../reports/upstream-build20-20261215/phase2-release.md>) | 当前 build.20 阶段 A（17 批 S1 重放）的参考链、逐批回放、累积构建、独立审计与交付；[第一阶段交接](<../reports/upstream-build20-20261215/phase1-release.md>)保留 host/Core/UI/Media3 迁移证据 |
| [build.20 阶段 B 类级盘点](<../reports/upstream-build20-20261215/phaseB-inventory.md>) | S1 剩余业务的目标类、剩余方法、调用点、副作用、固定依赖与分发件；建议批次 B1a–B10；机器可读清单在 `out/upstream-build20-20261217/phaseB-inventory/` |
| [后续开发计划：源码化与可复现构建](<source-roadmap.md>) | 主控规划、并行代理执行、任务依赖与集中集成；源码接管顺序和完成标准 |
| [E1 路径配置贯通](<source-e1.md>) / [交叉核验](<../reports/source-e1-20261208/validation.json>) | 默认与非默认各九套 651/3858 通过，非默认完整签包通过；独立于旧冻结基线 |
| [S1-1 收藏闭环源码化与 release13 验收](<../out/source-s1-20261208/implementation/s1-1-implementation.md>) / [最终摘要](<../out/source-s1-20261208/verification/final-summary.md>) | 2 个 core 源码 owner、4 个收藏 wrapper；release13 core/hash 绑定、70 场景差分、SQLite 合成探针、5 个负控及 143 项工具测试 |
| [S1-3 SourceBean 与源配置源码归档](<../reports/source-s1-20261210/README.md>) / [S1-4 搜索闭环盘点与实施设计](<source-search-20261211.md>) / [S1-4a 可见源切片证据](<../reports/source-s1-4a-20261211/README.md>) / [S1-4b 搜索契约](<../reports/source-s1-4b-20261211/README.md>) / [S1-5 调度 seam 与全量构建](<../reports/source-s1-5-20261212/README.md>) / [S1-6 搜索回调与解析链](<../reports/source-s1-6-20261212/README.md>) / [S1-6b UI 搜索历史](<../reports/source-s1-7-20261212/README.md>) / [S1-7b UI 搜索聚合](<../reports/source-s1-7b-20261213/README.md>) | SourceBean、ApiLine/Codec/Store 的实际 DEX 绑定；搜索入口/调用点/模型/存储/外部依赖、Core 类级范围与回归任务；可见源过滤已完成：release13-final-2 完整重建把最终 UI DEX `12ea4443…` 绑定进 build record，门禁与负控通过；S1-4b Core `getSearch` 源码接管已完成：26 用例 / 104 断言 PASS、4 个真实字节码变异检出，fresh `release13-final-4` 全量构建 PASS（core `9fde403c…`、UI `5d202c5e…`、APK `f373e0be…`）；S1-5 UI `SearchViewModel` 调度 seam 已完成：5 方法源码接管、75 用例 / 840 断言 PASS、4 组负控检出，fresh `release13-final-5` 全量构建 PASS（core `4729dc0c…`、UI `5fffde9d…`、APK `cdf6dcdd…`）；S1-6 Core 搜索回调与 `json(...)`/`xml(...)` 解析链已完成：4 owner / 17 方法源码接管、51 用例 / 222 断言 PASS、12 组负控检出，fresh `release13-final-6` 全量构建 PASS（core `56acdd6d…`、UI `c7074f0f…`、APK `cfe7e4e9…`）；S1-6b UI 搜索历史 seam 已完成：3 方法源码接管、10 用例 / 120 断言 PASS、4 组负控检出，fresh `release13-final-7` 全量构建 PASS（core `56acdd6d…`、UI `9141ffa4…`、APK `02db9519…`）；S1-7b UI 搜索聚合回填已完成：`publishResult` 源码接管、13 用例 / 870 断言 PASS、6 组负控检出，fresh `release13-final-8` 全量构建 PASS（core `fd0398a4…`、UI `e3b82efc…`、APK `75e2f1e1…`） |
| [12 月 9 日日报](<daily-summary-2026-12-09.md>) / [S1-2 验证归档](<../reports/source-s1-20261209/README.md>) | 完成/待办两块；源码归档、173 项工具测试、历史/收藏回归、最终容器与交付摘要 |
| [S1-8 至 S1-12 报告与绑定](<HANDOFF.md#s1-8-至-s1-12-的新增范围>) | 搜索偏好、状态类、数据库生命周期、历史工具、收藏与历史门面、`VodInfo` 剧集转换和 `hasPlayableDetail` 可播详情判断；S1-14 详见 [S1-14 报告](<../reports/source-s1-14-20261215/README.md>)。每批均有双 DEX 回放和完整构建记录 |
| [E3 第二环境恢复清单](<source-e3-recovery.md>) / [本次恢复记录](<../reports/source-e3-20261215/README.md>) / [本机复测](<../reports/source-e3-20261215/readiness.json>) | 同机恢复 ARM64 用户空间完成预检、工具测试、重建与产物绑定；共享本机内核/PRoot 挂载，独立机器/VM 待执行 |
| [12 月 8 日成果汇总](<daily-summary-2026-12-08.md>) / [本轮精简报告](<../reports/build13-20261208/README.md>) | 自上次上传以来的 build.13 功能与工程变更、精确证据来源、复现前提 |
| [build.13 集成与独立分发](<build13.md>) / [历史验证记录](<build13-validation.json>) | 当前候选见 [S1-14 报告](<../reports/source-s1-14-20261215/README.md>)。保留原 build.13 的 124 项工具测试及九套宿主回归记录 |
| [统一构建与源码边界](<p2d-build.md>) | 原宿主 / UI / MPV 目标的复现入口、锁定输入、工具链与验证范围 |
| [P2-D 验证记录](<p2d-validation.json>) | 三目标工程重建的产物身份、测试结果和设备验证边界 |
| [宿主源码化成果汇总（12 月 7 日）](<host-source-progress-20261207.md>) | 累计十一个 Java 模块、42 Java 类和6 Smali 类、九套实际 DEX 回归、最新候选身份与下一步 |
| [本体模块图](<host-modules.md>) | 本体职责、插件体系六个 Module、源码状态与接管顺序 |
| [宿主源码模块](<../host/README.md>) / [插件体系验证](<plugin-system-validation.json>) | 兼容、播放器注册、发现与目录源码，实际 DEX 差分及宿主工程候选；[首轮兼容验证](<host-source-validation.json>)保留 |
| [安装器源码化验证](<installer-validation.json>) | 主 DEX 三类源码、真实 JCA / 文件操作差分、大小限制、失败清理与原替换语义 |
| [运行入口源码化验证](<runtime-validation.json>) | UI / 扩展实际 DEX、真实反射与固定外部 Kotlin Lazy、缓存校验和失败隔离；保留该批范围 |
| [能力引导源码化验证](<bootstrap-validation.json>) | Bootstrap 五个完整类、缓存 / 打包 / 文件 / 反射差分与精确 ABI 恢复；Android / JNI 和完整装载另列验证边界 |
| [管理状态源码化验证](<manager-validation.json>) | 15 个完整状态 / 协程类、实际 DEX 挂起恢复与累计六套回归；保留该批历史结果和清理状态 |
| [下载器源码化验证](<downloader-validation.json>) | 六个完整下载 / 进度 / 协程类、真实 HTTP 库与受控回调差分、累计七套回归的历史候选与清理状态 |
| [管理模型源码化验证](<models-validation.json>) | Group / Spec 两完整模型、原引用及可变 List、实际 Catalog 创建和 Screen ABI 静态检查；累计八套回归的历史工程候选 |
| [管理界面源码边界](<screen-source.md>) / [界面验证](<screen-validation.json>) | 五完整类 raw Smali、原双入口与 helper、受控 Composer / 回调差分；累计九套回归与最新工程候选 |
| [P2 计划](<p2-plan.md>) | 已完成项目、暂停问题与后续工作范围 |
| [仓库维护与备份](<repository.md>) | 目录职责、上传范围、本地路径配置与恢复所需材料 |
| [播放器模块导航](<../mpv-channel/README.md>) | 源码、宿主桥、定向补丁及各模块的复现入口 |

## 使用、身份与验收

| 文档 | 内容 |
| --- | --- |
| [验收记录](<acceptance.md>) | 区分用户手测、夹具回放、静态检查和暂停场景 |
| [分发约定](<distribution.md>) | 本体与插件始终独立分发 |
| [安装说明](<../mpv-channel/open-plugins/INSTALL.md>) | 宿主、独立插件及无 UI 时的入口 |
| [回滚说明](<rollback.md>) | 签名、插件匹配、数据和版本边界 |
| [Hotfix2 修正](<../mpv-channel/open-plugins/HOTFIX2.md>) | 已交付宿主的两个入口修正与验证 |

## 结构与功能记录

- [宿主播放器结构](<player-architecture.md>)：原 EXO / IJK 及固定宿主的研究记录；新增 MPV 和开放注册结合[插件协议](<../mpv-channel/open-plugins/README.md>)阅读。
- [本地文件续播](<../mpv-channel/local-resume/README.md>)：MPV 1.0.8 的定向修复及用户确认。
- [全屏进度条](<../mpv-channel/progress-controls/README.md>)：UI 1.0.26 的实现、正式方法回放和用户确认。
- [原生音频面板](<../mpv-channel/native-panel/README.md>)：UI 侧原生面板实现与验证。
- [字幕首轮候选](<../mpv-channel/portrait-subtitles/README.md>)、[视口刷新候选](<../mpv-channel/viewport-refresh/README.md>)：保留源码和检查；原始大小非全屏字幕场景仍未解决、暂停。

## 历史材料

- [2026-12-06 成果汇总](<daily-summary-2026-12-06.md>)：该次汇总时的进展与反馈范围；后续进度条与 P2-D 结果见上方当前记录。
- [整理前首页归档](<history/development-log.md>)：第一阶段、MPV v8 与各轮交付的完整历史说明。
- [第一阶段目标与验收](<../GOAL.md>)：保留原目标及固定样本身份，顶部补充当前阶段入口。
- [早期 MPV 构建基线](<../mpv-channel/docs/decoder-baseline.md>)、[能力清单](<../mpv-channel/docs/capability-inventory.md>)：历史固定输入下的观察与复现依据。

按用户要求，旧累计工程 APK 及回退副本在新候选验证后清理，固定构建输入、源码、文档和证据保留；最新状态见[界面记录](<screen-validation.json>)及其 retention 清单。历史文档中的本机绝对路径和临时目录只说明当时的执行环境，目录可能已清理。新重建以统一入口、固定摘要和当前配置为准，不以路径存在与否推导验收结论。
