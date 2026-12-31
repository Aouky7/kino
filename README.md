# Kino

Kino 是基于 Koreplay 官方开源源码独立维护的 Android 二改媒体客户端。包名 `com.koreplay.ownapp`，当前源码工程版本 `2.0.0`，显示名 **Kino**，图标沿用原 Kino 设计。

它不再是“以原版 APK 为输入改 DEX/Smali”的逆向工程，而是标准的 Kotlin / Java / C++ Gradle 源码工程：直接修改源码、正常编译宿主 APK，并按组件拆包出独立 `.koreplugin` 插件。

## 上游基线与许可

- 上游仓库：`https://github.com/ingriddaleusag-dotcom/Koreplay`
- 当前源码基线：官方 `main` 提交 `f39b1680f18b0fcb0f04304a6a233d61a7a5b73a`
- 许可证：继承上游 **AGPL-3.0**（保留 `LICENSE`、`NOTICE` 及第三方声明）。Kino 的修改同样按 AGPL-3.0 提供源码。
- 详细迁移清单与已知边界见 [docs/kino/SOURCE-MIGRATION.md](docs/kino/SOURCE-MIGRATION.md)，构建说明见 [docs/kino/BUILD.md](docs/kino/BUILD.md)。

## 已保留的 Kino 二改

- **独立身份**：包名 `com.koreplay.ownapp`、Kino 名称与原图标、自有签名（由本地 `keystore.properties` 指定 RSA 私钥，不入库）。
- **零内嵌插件、独立分发**：宿主 APK 不内嵌 `.kpg` 插件包、启动不播种、不自动覆盖已安装插件；无 UI 或 UI 挂载失败都进入宿主插件管理页。
- **开放插件机制**：动态插件发现、坏包隔离、依赖剪枝与诊断；保留签名、证书、`libmobile_guard.so` 摘要、导入/导出符号和资源合同校验。原生 guard 与身份密钥由源码 `mobile-protection.gradle` 在每次构建时根据签名私钥生成。
- **播放器体系**：点播 IJK=1、EXO=2、MPV=3，新播放器 `engineId >= 100`；动态工厂 `OpenPlayers`；直播独立 0..3 编号与轮换（仅已装 MPV 时包含第 4 项），短剧保持 EXO。
- **MPV 二改**：采用原 Kino 主仓较新的 Java 适配层（解码三档、`gpu`/`gpu-next`、`mpv.conf` 先读后适配器覆盖、`audio-spdif` 直通及 PCM 回退、音轨/字幕/音频延时/解码诊断），界面在设置与播放器面板提供入口。UI 对 MPV 使用反射桥，未装 MPV 不崩界面。
- **离线下载（1.0.14）**：直链分段/回退、HLS、断点续传、重播刷新失效链接（不自动恢复人为暂停）、实时摘要、深色卡片管理页；已完成任务经 `push://` 空头标记协议进入 Kino 自带播放器（`push_fallback`），不回退成旧的 `标题$file://` 路由。
- **全屏进度三档矩阵**：模式 1 仅收起细条在全屏隐藏，展开仍可拖动；模式 2 全屏收起与展开都不显示进度区。
- **数据兼容**：保留 `koreplay.v3.db` 与 Hawk 键名、线路顺序和备份恢复行为（覆盖升级实机回归另列）。

## 与旧插件仓库的关系

早期旧插件仓 `Aouky7/kore-own-plugins` 已完成源码迁移使命并归档删除，不再使用。本源码仓内置源码化的 UI、Media3、IJK、Java、Python、Node、QuickJS 与 MPV native 编译链；其中 **4 个扩展插件（download、zhuiju、nodeprojects、demo）与 MPV Java 适配层源码**维护在市场库 `Aouky7/kino-market` 的 `plugins-src/` 目录，本体通过 `sourceSets` 读取并排检出的 `../kino-market/plugins-src`（可用 `-PkinoMarketPluginsDir` 或 `KINO_MARKET_PLUGINS_DIR` 覆盖），仍在同一 `:app-mobile` 中编译切片封包。克隆 `kino` 后请确保 `kino-market` 主分支也已检出，或运行 `tools/kino/sync-market-plugins.sh`。

## 快速验证与构建

```bash
# 纯标准库契约检查与 Python CI 测试
python3 -B tools/kino/source-contract-check.py
python3 -B tools/kino/open-player-contract-check.py

# 一键编译（Python 3.11；自动准备 jsonpath 和两个 ARM 架构的 ujson wheel）
PYTHON_EXE=/path/to/python3.11 bash tools/kino/build.sh
```

正式打包需要 RSA 私钥配置的 `keystore.properties`（参考 `keystore.properties.example`）。私钥、密码和本地路径绝不提交 Git。

## 原工程历史与回滚

原逆向/补丁工程分支在本地提交 `9709931c8ebeb25a68873aee75d80417f7bed14f`，本地分支 `backup/kino-before-source-migration-20261223` 指向该提交，Git 历史完整保留。
