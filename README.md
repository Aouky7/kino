# Kino

Kino 是基于 Koreplay 的自有签名改造工程（包名保留 `com.koreplay.ownapp`，GitHub 仓库 `Aouky7/kino`，本地目录沿用 `kore-own-stage1`）。保存可编辑实现、定向补丁、构建脚本、测试与验收记录；本体与插件独立分发，本体零内嵌插件、启动不播种。

**当前版本：1.6.0 / 1006001（第一版正式版，显示名 Kino）**，版本与分发身份以 [LATEST.json](<LATEST.json>) 为准。

## 源码化状态（2026-12-20）

| 阶段 | 状态 | 说明 |
| --- | --- | --- |
| A. build.20 二阶段重放 | 已完成 | 17 批 S1 源码在 build.20 基线重放并交付（`phase2-final1`），九套宿主回归 871 场景 / 14801 断言 |
| B. S1 剩余业务 | 已完成 | `ApiConfigViewModel`、`SearchViewModel` 等全部具名方法源码化；累积交付 `Kore-Own-build20-arm64.apk` |
| C. S2 高层界面 | 已取消 | Kotlin/Compose 工具链与反编译还原代价不划算，用户决定不做 |
| D. S3 native / JNI | 已完成 | MPV 四库源码构建（`libmpvjni` 1.0.10、`libmpv`/`libmpvffm`/`libmpv_cxx_rt` 1.1.8，设备验证可播放）；media3 七库源码构建（1.0.10，导出/NEEDED/SONAME 与基线逐库一致） |
| E. 品牌与界面 | 部分完成 | 名称 **Kino** 已写入 APK（`app_name`/`mobile_title`）；图标按用户决定不改；关于页核对未做 |

未源码化成员（ijk 三库、media3 私有 `libffmpegJNI`/`libkoreDovi`/`librtmp-jni`、node/python 运行时、宿主 guard/conceal）保留固定输入，逐项原因见[阶段 D 盘点第 6 节](<reports/upstream-build20-20261215/phaseD-inventory.md>)。

## 当前发布（2026-12-20）

目录约定见[分发约定](<docs/distribution.md>)：本体 `kore/`，插件 `kore插件/`。GitHub 同步发布：本体见 [kino Release v1.6.0-kino](https://github.com/Aouky7/kino/releases/tag/v1.6.0-kino)，插件见 [kore-own-plugins Release v1.6.0-kino-plugins](https://github.com/Aouky7/kore-own-plugins/releases/tag/v1.6.0-kino-plugins)。

| 产物 | 版本 | 说明 |
| --- | --- | --- |
| `Kore-Own-build20-arm64.apk` | 1.6.0 / 1006001 | 显示名 Kino；自有签名 `dc00781f…`，覆盖安装保留数据；SHA-256 `73bc7512…`（完整性校验修复版） |
| `mpv` | 1.1.8 | 源码构建四库 + 起播闪退根因修复，用户设备验证可播放 |
| `media3` | 1.0.10 | 七个 FFmpeg 库源码构建，合同与 1.0.9 逐库一致 |
| `ui` / `zhuiju` | 1.0.33 / 1.0.12 | 1.0.33 在 phase2 1.0.28 上补回 mpv.conf、MPV 渲染器与渲染方式改名 |
| `ijk` / `java` / `node` / `nodeprojects` / `python` / `quickjs` | 1.0.3 / 1.0.2 / 1.0.2 / 1.0.2 / 1.0.3 / 1.0.2 | 固定输入 |

逐字节发布校验见 `out/upstream-build20-20261217/phaseD-delivery/publish-record.json`。

## 从这里开始

- **接手 / 未完工程**：[会话交接](<docs/HANDOFF.md>)——当前状态、遗留事项与重编要点。
- **阶段与门禁**：[源码化总计划](<docs/source-master-plan.md>)、[路线图](<docs/source-roadmap.md>)。
- **阶段 D 证据**：[三库报告](<reports/upstream-build20-20261215/phaseD-mpvcore.md>)、[1.1.8 根因报告](<reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)、[media3 七库报告](<reports/upstream-build20-20261215/phaseD-media3ffmpeg.md>)、[盘点](<reports/upstream-build20-20261215/phaseD-inventory.md>)。
- **构建入口**：[第二阶段构建](<reports/upstream-build20-20261215/phase2-release.md>)。历史 build.13 入口保留：`python3 -B tools/build.py check release13`。
- **验收与回滚**：[验收记录](<docs/acceptance.md>)、[回滚说明](<docs/rollback.md>)、[安装说明](<mpv-channel/open-plugins/INSTALL.md>)。
- **文档导航**：[docs/README.md](<docs/README.md>)、[P2 计划](<docs/p2-plan.md>)、[本体模块图](<docs/host-modules.md>)。

## 仓库结构

| 位置 | 用途 |
| --- | --- |
| `tools/` | 统一构建入口、各目标后端、固定输入清单及入口测试 |
| `host/` | 宿主源码模块、兼容 Java/Smali、编译 ABI 夹具与 DEX 差分测试 |
| `mpv-channel/` | MPV 适配器、宿主桥、UI 定向补丁、插件合同与检查 |
| `native-d/` | 阶段 D native 封包脚本（`package_media3ffmpeg.py`、`package_mpvlibs.py`） |
| `docs/` | 计划、构建说明、验收、分发、品牌记录与历史导航 |
| `reports/` | 各阶段报告与绑定（构建产物、摘要与回归证据） |
| `public/` | 公开签名证书；不含私钥 |

清理后的环境（`/tmp` 构建中间件已删除）重建 native 时，按[1.1.8 根因报告第 6 节](<reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)与[media3 报告第 7 节](<reports/upstream-build20-20261215/phaseD-media3ffmpeg.md>)重写脚本；宿主与插件构建不依赖这些中间件。

## 边界

仓库只保存源码、补丁、测试、固定输入身份与必要记录；原始 RAR/APK/插件、签名私钥、密码和载荷 root 不进入 Git。固定二进制输入与私有材料需单独备份（`/root/archive/kore-own-stage1/`）。历史首页见 [开发记录归档](<docs/history/development-log.md>)。
