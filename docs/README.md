# 文档导航

先从[项目首页](<../README.md>)查看当前状态，精确版本和验收引用以 [LATEST.json](<../LATEST.json>) 为准。以下按维护任务分组；历史候选和未通过场景不等于当前已验收版本。

## 开发与构建

| 文档 | 内容 |
| --- | --- |
| [12 月 8 日成果汇总](<daily-summary-2026-12-08.md>) / [本轮精简报告](<../reports/build13-20261208/README.md>) | 自上次上传以来的 build.13 功能与工程变更、精确证据来源、复现前提 |
| [build.13 集成与独立分发](<build13.md>) / [验证记录](<build13-validation.json>) | `release13` 完整重建、新宿主10010/UI1.0.27/Media3 1.0.7、124项测试与fresh九套651/3858、分离交付和设备挂起边界 |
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
