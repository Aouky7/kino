# 本体与插件分离交付约定

2026-12-06 约定，2026-12-09 用户再次确认：以后本体和插件分别构建、分别交付，不做一体包。本体 APK 固定放入下方 `kore/`，独立插件固定放入 `kore插件/`。

## 固定目录

- 本体 APK：`/sdcard/Download/DSH-Go/kore/`。
- 独立 `.koreplugin`：`/sdcard/Download/DSH-Go/kore插件/`。
- 源码、脚本、定向测试与校验报告保存在本仓库；构建产物进入 `out/`，中间件进入 `build/` 或项目专用 `/tmp/rev-*`。

## 发布规则

1. 本体只发布宿主与其必要核心，零内嵌插件；启动不播种、不补装、不覆盖已安装插件。
2. UI、MPV、Media3、IJK 及运行时/扩展插件各自发布、各自递增版本、各自导入。
3. 只改插件时只交付对应插件，本体 APK 保持原文件。只改本体时保持其他插件原文件。
4. 本体和插件分别记录摘要、签名、兼容范围和验证结果；覆盖安装与插件导入分别说明。
5. 已验收基线与新候选分别标记。静态/JVM检查通过不等于已完成实机验收。
6. 历史一体包与播种脚本仅用于溯源复现；后续正式分发沿用 [开放插件构建流程](<../mpv-channel/open-plugins/BUILD.md>)，不回退到历史分发方式。
7. **只保留最新交付版本（2026-12-09 用户确认）。** `kore/` 只留一个最新本体 APK，`kore插件/` 按插件 ID 各留一个最新版。新版复制并核对摘要后清除被替代的旧版，不额外保留历史安装包或回退副本。

## 当前变更

- **build.20 第二阶段（S1 重放）已完成分离交付（2026-12-17）：** 本体 `Kore-Own-build20-arm64.apk`（`com.koreplay.ownapp`，1.6.0/1006001，`ownBuild.feature=build20-phase2-s1`，SHA `ec2b3dc6c58fad3abdd1fecdc3562bcd1271e635f10e2175cff689ab4821f8db`）放入 `kore/`；UI 1.0.28（`489c6e77…`）、Media3 1.0.9（`bd55aa3c…`）、追剧 1.0.12（`e8f8d575…`）及七个摘要未变插件放入 `kore插件/`。发布前两目录快照为空，本次复制 11 份产物并逐字节校验；逐文件摘要见 [交付核验](<../out/upstream-build20-20261217/phase2-audit/phase2-delivery-verification.json>)。该候选未进行 Android 实机验收。
- **build.20 第一阶段已完成分离交付（2026-12-16）：** 本体 `Kore-Own-build20-arm64.apk`（`com.koreplay.ownapp`，1.6.0/1006001，SHA `010519b8e15347d89c6b43db91bd9911a087e678f5c66f76c8c20593876ac127`）放入 `kore/`；UI 1.0.28（`1392b7ef…`）、Media3 1.0.9（`66f922bc…`）、追剧 1.0.12（`bfc81a3d…`）按插件 ID 覆盖为本次构建产物，其余七个插件摘要未变保持原文件；按只保留最新约定清理了被替代的旧本体 build.13、UI 1.0.27、Media3 1.0.7、追剧 1.0.7。逐文件摘要见 [交付核验](<../out/upstream-build20-20261215/phase1-verification/final2-delivery-verification.json>)。该候选未进行 Android 实机验收。
- **S1-7b fresh release13 已完成分离交付（2026-12-13）：** 本体 `Kore-Own-build13-arm64.apk`（`com.koreplay.ownapp`，1.6.0/10010，SHA `75e2f1e138f2452de1abea535bf21f95dd3ba3785a3c4e3a0acd351d1da671d6`）放入 `kore/`；UI 1.0.27（`0ec58e2a…`）、Media3 1.0.7（`9181ab51…`）、MPV 1.0.9（`853eb507…`）按插件 ID 覆盖为本次构建产物，其余插件保持原文件。逐文件摘要与签名绑定见 [S1-7b 绑定记录](<../reports/source-s1-7b-20261213/release13-final-8-binding.json>)。该候选仍未进行 Android 实机验收。
- **S1-2 fresh release13 已完成分离交付：** 本体 `Kore-Own-build13-arm64.apk`（`com.koreplay.ownapp`，1.6.0/10010，SHA `acbee40fbe8ceecf4a0c5189cf719a3b3a042516beb215f1789544b60479738d`）已放入 `kore/`；UI 1.0.27、Media3 1.0.7、MPV 1.0.9 和 IJK/Java/Node/NodeProjects/Python/QuickJS/Zhuiju 七个提供方已按插件 ID 放入 `kore插件/`。逐文件摘要见本批 [交付核验](<../out/source-s1-history-20261209/release13-final-1/delivery-verification.json>)。该候选仍未进行 Android 实机验收。
- 原生音频同步面板首轮发布为独立 UI 1.0.23，见 [实现与构建说明](<../mpv-channel/native-panel/README.md>)。
- 历史验收组合为本体 Hotfix2、UI 1.0.23、**MPV 1.0.8**。用户已确认本地视频返回打开后恢复记忆进度，见 [用户验收](<../mpv-channel/local-resume/reports/user-acceptance.json>)、[修复与验证](<../mpv-channel/local-resume/README.md>)。MPV 1.0.7 保留为回退材料；该轮本体和 UI 不变，仅替换过 MPV 载荷 DEX，native、资源、音频写入通道、用户数据、字幕和其他播放引擎保持。

- **build.20 源码化收尾交付（2026-12-20）：** 本体 `Kore-Own-build20-arm64.apk`（`ec2b3dc6…`，1.6.0/1006001）与十个插件放入固定目录：`mpv 1.1.8`（`b91fdfc4…`，源码构建 + 闪退修复，用户设备验证可播放）、`media3 1.0.10`（`5a2a6a43…`，七个 FFmpeg 库源码构建）、`ui 1.0.28`（`489c6e77…`）、`zhuiju 1.0.12`（`e8f8d575…`）、`ijk 1.0.3`、`java 1.0.2`、`node 1.0.2`、`nodeprojects 1.0.2`、`python 1.0.3`、`quickjs 1.0.2`。11 份产物逐字节校验通过，记录见 `out/upstream-build20-20261217/phaseD-delivery/publish-record.json`。该次发布为源码化收尾（阶段 C 取消），载入/播放结果以用户实机为准。

- **Kino 正式版（2026-12-20）：** 本体 `Kore-Own-build20-arm64.apk` 的显示名改为 **Kino**（`app_name`/`mobile_title` 字符串池替换，包名与版本不变，签名证书 `dc00781f…` 与原一致，覆盖安装可用），SHA-256 `6ab491cd…`；十个插件同上一版不变。这是源码化收尾后的第一版正式发布。

- **GitHub Release 同步（2026-12-20）：** 本体发布到 `Aouky7/kino` 的 [v1.6.0-kino](https://github.com/Aouky7/kino/releases/tag/v1.6.0-kino)（`Kore-Own-build20-arm64.apk`，17,370,275 B）；十个插件发布到 `Aouky7/kore-own-plugins` 的 [v1.6.0-kino-plugins](https://github.com/Aouky7/kore-own-plugins/releases/tag/v1.6.0-kino-plugins)，插件 catalog 同步更新为发布版摘要。本地固定目录副本保留。

- **完整性校验修复（2026-12-20 晚）：** 重签名 APK 后本体完整性校验失败（`ReleaseIntegrity` 比对 zip 条目与 `assets/koreplay/protection.json` 的 806 条清单，`resources.arsc` 改动导致 size/sha 不符）。修复方式：更新清单中 `resources.arsc` 的 size/sha256，用签名密钥重签 `protection.sig`，再重打包签名；本地模拟校验 806 条全部匹配。新 APK SHA-256 `73bc7512…`（17,370,275 B），GitHub Release 附件已替换。

- **UI 1.0.33 补发（2026-12-20 晚）：** 收尾发布把 UI 停在 phase2 的 `1.0.28`，遗漏了当天 1.0.29–1.0.32 的三块设置页迭代。以 `1.0.28`（`489c6e77…`）为基线重打 **UI 1.0.33**（`e8e685d4…`，6,409,160 B）：补回「MPV 渲染器 gpu/gpu-next」选项、「mpv.conf」块（编辑/导入/清空）与「Exo 渲染方式」→「渲染方式」改名；新增 10 个类、2 处调用，其余成员不变。`mpv 1.1.8` 适配器 DEX 核对含 `setRendererMode`/`renderer_mode`/`audio-spdif`/`applyConfig`，插件侧无需重发。交付到 `kore插件/`，插件仓库 catalog 与 Release 同步更新为 1.0.33。未实机验证，记录见[报告](<../reports/upstream-build20-20261215/ui1033.md>)。
