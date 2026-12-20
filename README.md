# Kino

Kino 是基于 Koreplay 的自有签名改造工程（仓库目录沿用 `kore-own`），保存可编辑实现、定向补丁、构建脚本、测试与验收记录。已完成官方 **build.20 / 1.6.0** 的第一阶段 host/Core/UI/Media3 与独立插件封包，以及第二阶段 17 批 S1 源码化重放；下一阶段 B（S1 剩余业务）待用户安排。当前门禁及构建入口见 [build.20 第二阶段交接](<reports/upstream-build20-20261215/phase2-release.md>)。历史 build.13、Hotfix2 与用户验收记录保留；完整业务源码和 native 源码仍未恢复。

## 当前状态

| 范围 | 当前记录 |
| --- | --- |
| 当前 build.20 | 第二阶段（S1 重放）累积构建 `phase2-final1` 通过并已交付：17 批参考链与逐批回放 PASS、负控 117/117 检出；宿主 **1.6.0 / 1006001**（`ownBuild.feature=build20-phase2-s1`）、UI **1.0.28**、Media3 **1.0.9**、追剧 **1.0.12**；九套宿主回归 871 场景 / 14801 断言通过，封包签名、认证回读、独立只读审计及参考链规范 DEX 对照通过。尚无 Android 实机验收；见[第二阶段交接](<reports/upstream-build20-20261215/phase2-release.md>)（[第一阶段交接](<reports/upstream-build20-20261215/phase1-release.md>)保留迁移证据） |
| 历史 build.13 工程候选 | [release13-s1-14d](<reports/source-s1-14-20261215/release13-s1-14d-binding.json>)，宿主 **10010**，UI **1.0.27**、Media3 **1.0.7**、MPV **1.0.9**。见[build.13 构建](<docs/build13.md>) |
| 用户验收基线 | **Hotfix2**；包名 `com.koreplay.ownapp`，版本 `1.6.0` / `10009`，保持自有签名 |
| 分发方式 | 本体与插件独立分发；宿主零内嵌插件，启动不播种、不补装、不覆盖插件 |
| 已验收插件组合 | UI **1.0.23** + MPV **1.0.8**；本地文件返回后续播已有用户确认 |
| 后续定向验收 | UI **1.0.26** 的全屏进度条修复获用户确认，仅覆盖该场景 |
| P2-D 工程重建 | Hotfix2 + UI **1.0.26** + MPV **1.0.9**，三个独立目标在同一已配置工具链的干净目录构建通过 |
| 收藏源码接管 | S1-0/S1-1 已完成 `VodCollect`、`VodCollectStore` 和四个收藏委派方法，见[收藏与历史累计验证](<reports/source-s1-20261209/README.md>) |
| 历史源码接管 | S1-2 已完成：`VodRecord`、`VodHistoryStore` 两个完整 core owner 与 `RoomDataManger` 三个历史 wrapper；fresh release 历史回归 41 场景/792 断言/6 个负控，最终容器同字节回读通过；详见[本批记录](<docs/source-s1-2.md>) |
| 源配置源码接管 | S1-3 已完成：`SourceBean`、`ApiLine`、`ApiLineCodec`、`ApiLineStore`；`ApiConfigViewModel` 两个读写方法委派；SourceBean 62/62、源配置 23 项检查通过；详见[S1-3 归档](<reports/source-s1-20261210/README.md>) |
| 搜索源码化 | S1-4 至 S1-9 已接管可见源过滤、搜索与详情回退搜索、回调解析、调度、历史、聚合、偏好和状态类的指定方法。见[逐批证据及固定实现](<docs/HANDOFF.md#2-已完成基线>) |
| 数据库、历史与剧集 | S1-10 至 S1-12 已接管 `AppDataManager` 的生命周期、备份与恢复，`HistoryHelper` 的历史与线路工具，以及 `RoomDataManger` 的 13 个业务方法；S1-13 接管 `VodInfo` 的剧集排序与播放资料四个方法，S1-14 接管 `SourceViewModel.hasPlayableDetail` 可播详情判断。见[最新构建报告](<reports/source-s1-14-20261215/README.md>) |
| E3 环境恢复 | [同机恢复 ARM64 用户空间](<reports/source-e3-20261215/README.md>)已通过预检、工具测试、完整重建与产物绑定；共享本机内核/PRoot 挂载，独立机器/VM 待执行 |
| 暂停问题 | MPV 原始大小非全屏字幕问题仍未解决，按用户要求暂停 |

版本身份以 [LATEST.json](<LATEST.json>) 为准，用户反馈与自动检查分别见[验收记录](<docs/acceptance.md>)。已验收组合是记录基线，不代表已替用户回退安装；历史工程重建沿用其基线版本号，build.13 成套更新至宿主10010、UI1.0.27与Media3 1.0.7。新版尚无新的实机验收。

宿主已接管 11 个 Java 模块、42 个 Java 类和 6 个 Smali 类，其中 5 个为管理界面。S1-14 通过 **463 项工具测试和 16 项构建门禁**，其中宿主九套回归覆盖 651 个场景、3858 条断言；新增 `hasPlayableDetail` 回放 33 场景 / 198 断言和 8 组负控，独立绑定核验 561 项通过。本体与 10 个独立插件的历史交付见 [S1-3 归档](<reports/source-s1-20261210/README.md>)。

## 从这里开始

- **新会话接手 / 未完工程**：[会话交接](<docs/HANDOFF.md>)，包含真实缺口、建议下一批、暂停与条件任务；继续项目时先读这里。
- [源码化路线](<docs/source-roadmap.md>)列出各批完成标准。换机器或恢复工具链时先看 [E3 恢复清单](<docs/source-e3-recovery.md>)。
- **构建与源码边界**：[P2-D 构建说明](<docs/p2d-build.md>)、[固定输入清单](<tools/build-inputs.json>)、[精简验证记录](<docs/p2d-validation.json>)。
- **开发与进度**：[本体模块图](<docs/host-modules.md>)、[文档导航](<docs/README.md>)、[播放器模块导航](<mpv-channel/README.md>)、[P2 计划](<docs/p2-plan.md>)。
- **使用与验收**：[固定分发约定](<docs/distribution.md>)、[安装说明](<mpv-channel/open-plugins/INSTALL.md>)、[回滚说明](<docs/rollback.md>)。
- **仓库维护与备份**：[目录、提交范围和恢复说明](<docs/repository.md>)。

## 日常构建

当前 build.20 第二阶段使用[第二阶段构建说明](<reports/upstream-build20-20261215/phase2-release.md#构建入口>)中的 `phase2_release.py` 入口，要求新的工作/输出目录及全部发布门禁通过；第一阶段 `release20` 入口保持可用，见[第一阶段构建说明](<reports/upstream-build20-20261215/phase1-release.md#构建入口>)。历史 build.13 在项目根目录运行：

```bash
python3 -B tools/build.py check release13
python3 -B tools/build.py build release13
```

`release13` 重建当前新宿主、core、兼容 UI 并重封配套 Media3，MPV1.0.9保持原容器。`build host`、`build ui`、`build mpv` 和 `build all` 保留旧三目标的工程复现行为。先准备[锁定的输入、工具链和签名归档](<docs/build13.md#当前构建入口>)；本地路径可通过未跟踪的 `local-paths.json` 覆盖。已有机器的配置示例见[仓库维护说明](<docs/repository.md#本地路径配置>)。

构建中间文件默认位于 `/tmp/rev-kore-p2d/`，产物及完整命令日志位于 `out/p2d/`。构建不会自动安装或导入插件，也不修改用户数据。

以下工具测试可直接在配置好工具链的干净源码副本运行。真实宿主装配另按 [E2 检查步骤](<docs/source-e3-recovery.md#恢复执行顺序>)准备两份 APK。

```bash
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
```

## 仓库结构

| 位置 | 用途 |
| --- | --- |
| `tools/` | 统一构建入口、各目标后端、固定输入清单及入口测试 |
| [host/](<host/README.md>) | 宿主源码模块构建说明、兼容 Java/Smali、编译 ABI 夹具与实际 DEX 差分测试 |
| [mpv-channel/](<mpv-channel/README.md>) | MPV 适配器、宿主桥、UI 定向补丁、插件合同及相关检查 |
| [docs/](<docs/README.md>) | 当前计划、构建说明、验收、分发、回滚及历史导航 |
| `reports/` | [早期 build.13 报告](<reports/build13-20261208/README.md>)、[S1-14 绑定](<reports/source-s1-14-20261215/release13-s1-14d-binding.json>)、[E3 恢复记录](<reports/source-e3-20261215/README.md>)与分批验证摘要 |
| `public/` | 公开签名证书；不含签名私钥 |
| `contract-analysis/`、`native-recovery/` | 历史研究材料和复现依据 |
| 根目录 Python 脚本、`NativeIdentity.java.in` | 第一阶段及历史构建链；保留原路径供现有后端复用 |

源码路径保持稳定，历史脚本不作为新的日常入口。已整理的验证报告进入 Git；原始证据、反编译树、缓存和构建产物留在本地。

## 构建与备份边界

仓库保存源码、补丁、测试、固定输入身份及必要记录。原始 RAR、APK、插件、重建 ZIP、签名私钥、密码和载荷 root 不进入 Git。固定二进制输入与 `/root/archive/kore-own-stage1/` 中的私有材料需分别备份，公开证书不能代替签名私钥。

当前可在同一已配置工具链上重建。完整构建还需单独备份 `tools/baselines/` 中的八份 Core 参考 DEX（S1-13 起还需 `core-vodinfo-s1.dex`，S1-14 起还需 `core-playabledetail-s1.dex`）。准备方法见[复现前提](<docs/build13.md#复现前提与已知限制>)。

## 历史与来源

整理前的完整首页保存在[开发记录归档](<docs/history/development-log.md>)，包含第一阶段、MPV v8 和各轮候选的原始说明；旧版本的播种、一体包及安装方式只适用于当时版本。当前始终使用本体与插件分离的分发方式。

原有组件、API 类名及相关许可说明见 [NOTICE.md](<NOTICE.md>)。
