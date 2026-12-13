# Kore Own

基于 Koreplay 的自有签名改造工程，保存可编辑实现、定向补丁、构建脚本、测试与验收记录。当前更新目标为官方 **build.13 / 1.6.0 / 10010**，使用同一入口的 `release13` 成套构建；原 Hotfix2 工程与用户验收记录保留。完整业务源码和 native 源码仍未恢复。新版范围和复现见 [build.13 说明](<docs/build13.md>)。

## 当前状态

| 范围 | 当前记录 |
| --- | --- |
| 本轮工程候选 | **build.13 / 10010**；UI **1.0.27**、Media3 **1.0.7**、MPV **1.0.9**；[迁移与构建](<docs/build13.md>)、[精确验证记录](<docs/build13-validation.json>) |
| 用户验收基线 | **Hotfix2**；包名 `com.koreplay.ownapp`，版本 `1.6.0` / `10009`，保持自有签名 |
| 分发方式 | 本体与插件独立分发；宿主零内嵌插件，启动不播种、不补装、不覆盖插件 |
| 已验收插件组合 | UI **1.0.23** + MPV **1.0.8**；本地文件返回后续播已有用户确认 |
| 后续定向验收 | UI **1.0.26** 的全屏进度条修复获用户确认，仅覆盖该场景 |
| P2-D 工程重建 | Hotfix2 + UI **1.0.26** + MPV **1.0.9**，三个独立目标在同一已配置工具链的干净目录构建通过 |
| 收藏源码接管 | S1-0/S1-1 已完成：`VodCollect`、`VodCollectStore` 两个 core 源码 owner，`RoomDataManger` 四个收藏 wrapper 接入；范围和最终行为验证见[实现报告](<out/source-s1-20261208/implementation/s1-1-implementation.md>) |
| 历史源码接管 | S1-2 已完成：`VodRecord`、`VodHistoryStore` 两个完整 core owner 与 `RoomDataManger` 三个历史 wrapper；fresh release 历史回归 41 场景/792 断言/6 个负控，最终容器同字节回读通过；详见[本批记录](<docs/source-s1-2.md>) |
| 源配置源码接管 | S1-3 已完成：`SourceBean`、`ApiLine`、`ApiLineCodec`、`ApiLineStore`；`ApiConfigViewModel` 两个读写方法委派；SourceBean 62/62、源配置 23 项检查通过；详见[S1-3 归档](<reports/source-s1-20261210/README.md>) |
| 搜索源码化 | S1-4 盘点与设计已完成；S1-4a `visibleSources` 已完成（UI DEX `12ea4443…` 绑定、3 用例 / 24 断言与负控）；S1-4b Core `getSearch` 已完成（26 用例 / 104 断言、4 负控、`release13-final-4` 全量构建）；S1-5 UI `SearchViewModel` 调度 seam 已完成（5 方法源码接管、75 用例 / 840 断言、4 负控、`release13-final-5` 全量构建）；S1-6 Core 搜索回调与 `json(...)`/`xml(...)` 解析链已完成（4 owner / 17 方法源码接管、51 用例 / 222 断言、12 负控、`release13-final-6` 全量构建）；S1-6b UI 搜索历史已完成（3 方法、10 用例 / 120 断言、4 负控、`release13-final-7`）；S1-7b UI 搜索聚合回填已完成（`publishResult`、13 用例 / 870 断言、6 负控、`release13-final-8`）；详见[搜索设计](<docs/source-search-20261211.md>)、[S1-5 记录](<reports/source-s1-5-20261212/README.md>)、[S1-6 记录](<reports/source-s1-6-20261212/README.md>)、[S1-6b 记录](<reports/source-s1-7-20261212/README.md>)、[S1-7b 记录](<reports/source-s1-7b-20261213/README.md>) |
| 暂停问题 | MPV 原始大小非全屏字幕问题仍未解决，按用户要求暂停 |

版本身份以 [LATEST.json](<LATEST.json>) 为准，用户反馈与自动检查分别见[验收记录](<docs/acceptance.md>)。已验收组合是记录基线，不代表已替用户回退安装；历史工程重建沿用其基线版本号，build.13 成套更新至宿主10010、UI1.0.27与Media3 1.0.7。新版尚无新的实机验收。

累计接管 **11 个 Java Module、42 个 Java class、6 个 Smali class**；另外已有 5 个 core 业务 owner、3 个源配置/存储 owner 与 4 个 Core 搜索 owner 进入 release13。管理界面五类由当前 raw Smali 装配。最新 build.13 已从干净目录完整重建并通过：宿主 9 套 fresh 回归 **651 场景 / 3858 断言**、收藏 **70 / 104**、历史 **41 / 792**、SourceBean **62 / 62**、源配置 **23 项**、Core 搜索 **51 / 222**、UI 搜索调度 **75 / 840**、UI 搜索历史 **10 / 120**、UI 搜索聚合 **13 / 870**（各自负控全检出）；当前工作树工具测试 **297 项**通过（S1-3 记录里的 173 项为承接的历史门禁结果）。最终本体与 10 个独立插件已分开交付；摘要见[S1-3 归档](<reports/source-s1-20261210/README.md>)。

## 从这里开始

- **新会话接手 / 未完工程**：[会话交接](<docs/HANDOFF.md>)，包含真实缺口、建议下一批、暂停与条件任务；继续项目时先读这里。
- **本次工程批次**：[S1-3 源配置归档](<reports/source-s1-20261210/README.md>)、[S1-4 搜索盘点与设计](<docs/source-search-20261211.md>)、[S1-6b 搜索历史](<reports/source-s1-7-20261212/README.md>)、[S1-7b 搜索聚合](<reports/source-s1-7b-20261213/README.md>)、[源码化路线](<docs/source-roadmap.md>)。
- **构建与源码边界**：[P2-D 构建说明](<docs/p2d-build.md>)、[固定输入清单](<tools/build-inputs.json>)、[精简验证记录](<docs/p2d-validation.json>)。
- **开发与进度**：[本体模块图](<docs/host-modules.md>)、[文档导航](<docs/README.md>)、[播放器模块导航](<mpv-channel/README.md>)、[P2 计划](<docs/p2-plan.md>)。
- **使用与验收**：[固定分发约定](<docs/distribution.md>)、[安装说明](<mpv-channel/open-plugins/INSTALL.md>)、[回滚说明](<docs/rollback.md>)。
- **仓库维护与备份**：[目录、提交范围和恢复说明](<docs/repository.md>)。

## 日常构建

在项目根目录运行：

```bash
python3 -B tools/build.py check release13
python3 -B tools/build.py build release13
```

`release13` 重建当前新宿主、core、兼容 UI 并重封配套 Media3，MPV1.0.9保持原容器。`build host`、`build ui`、`build mpv` 和 `build all` 保留旧三目标的工程复现行为。先准备[锁定的输入、工具链和签名归档](<docs/build13.md#当前构建入口>)；本地路径可通过未跟踪的 `local-paths.json` 覆盖。已有机器的配置示例见[仓库维护说明](<docs/repository.md#本地路径配置>)。

构建中间文件默认位于 `/tmp/rev-kore-p2d/`，产物及完整命令日志位于 `out/p2d/`。构建不会自动安装或导入插件，也不修改用户数据。

入口及后端测试（当前完整命令包含历史生成夹具，先恢复[测试前提](<docs/build13.md#复现前提与已知限制>)）：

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
| `reports/` | 各阶段精简记录；最新 [build.13 报告索引](<reports/build13-20261208/README.md>)包含回归、源码冻结、独立审阅和交付证据 |
| `public/` | 公开签名证书；不含签名私钥 |
| `contract-analysis/`、`native-recovery/` | 历史研究材料和复现依据 |
| 根目录 Python 脚本、`NativeIdentity.java.in` | 第一阶段及历史构建链；保留原路径供现有后端复用 |

源码路径保持稳定，历史脚本不作为新的日常入口。已整理的验证报告进入 Git；原始证据、反编译树、缓存和构建产物留在本地。

## 构建与备份边界

仓库保存源码、补丁、测试、固定输入身份及必要记录。原始 RAR、APK、插件、重建 ZIP、签名私钥、密码和载荷 root 不进入 Git。固定二进制输入与 `/root/archive/kore-own-stage1/` 中的私有材料需分别备份，公开证书不能代替签名私钥。

当前可在同一已配置工具链上重建；仅克隆仓库不足以完成构建，也尚未实现跨机器环境自动安装或 native 源码重编。具体依赖和比较范围见[构建说明](<docs/p2d-build.md>)。

## 历史与来源

整理前的完整首页保存在[开发记录归档](<docs/history/development-log.md>)，包含第一阶段、MPV v8 和各轮候选的原始说明；旧版本的播种、一体包及安装方式只适用于当时版本。当前始终使用本体与插件分离的分发方式。

原有组件、API 类名及相关许可说明见 [NOTICE.md](<NOTICE.md>)。
