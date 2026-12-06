# 本体与插件分离交付约定

2026-12-06，用户再次明确：以后本体和插件分开，不做一体包。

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

## 当前变更

- 本体仍为 [Hotfix2](<../LATEST.json>)，用户已确认仅本体可启动。
- 本轮原生音频同步面板发布为独立 UI 1.0.23，见 [实现与构建说明](<../mpv-channel/native-panel/README.md>)。
- 当前组合为本体 Hotfix2、UI 1.0.23、**MPV 1.0.8**。用户已确认本地视频返回打开后恢复记忆进度，见 [用户验收](<../mpv-channel/local-resume/reports/user-acceptance.json>)、[修复与验证](<../mpv-channel/local-resume/README.md>)。MPV 1.0.7 保留为回退材料；本体和 UI 不变，仅替换过 MPV 载荷 DEX，native、资源、音频写入通道、用户数据、字幕和其他播放引擎保持。
