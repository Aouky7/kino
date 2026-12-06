# 播放器与插件模块导航

本目录包含 MPV Java 适配器、宿主桥、UI 定向补丁与验证材料。当前版本和设备验收状态见[项目首页](<../README.md>)及 [LATEST.json](<../LATEST.json>)，日常构建统一使用[P2-D 入口](<../docs/p2d-build.md>)。

## 可维护实现

| 位置 | 职责 |
| --- | --- |
| `src/` | MPV 适配器的 Java 实现 |
| `compile-stubs/` | 编译时宿主 / UI 接口桩，与正式实现分离 |
| `host/` | 历史宿主播放器、音轨、音频同步、字幕和解码入口补丁 |
| `audio-host-src/`、`subtitle-host-src/` | 音频同步与字幕相关宿主桥 |
| `tests/` | 适配器、桥接、封包及回归检查和夹具 |
| `instrumentation/` | 保留的 Android 侧探针源码，不代表本轮执行了设备测试 |

适配器可重新编译，MPV native 库和相关资源仍取自固定输入。宿主和 UI 也仍有固定二进制依赖，具体源码化边界见[构建说明](<../docs/p2d-build.md#源码边界与复用>)。

## 功能模块与状态

| 模块 | 说明与入口 |
| --- | --- |
| [开放插件](<open-plugins/README.md>) | Hotfix2 宿主基线、零内嵌插件、元数据目录、动态播放器注册；宿主桥 Java 位于 `open-plugins/player-src/` |
| [本地文件续播](<local-resume/README.md>) | MPV 1.0.8 起播位置等待与提交确认，定向场景已有用户确认 |
| [全屏进度条](<progress-controls/README.md>) | UI 1.0.26 的定向修复，正式方法回放及用户反馈已记录 |
| [原生音频面板](<native-panel/README.md>) | UI 侧原生侧栏面板实现与验证 |
| [字幕首轮候选](<portrait-subtitles/README.md>) | UI 1.0.24 + MPV 1.0.9；原始大小场景用户反馈未通过 |
| [字幕视口刷新候选](<viewport-refresh/README.md>) | UI 1.0.25 的后续尝试；用户反馈仍未解决，继续暂停 |

各模块保留当时的封包和检查脚本，供统一入口复用或定向复现。不要把历史候选 README 中的版本、路径或测试结论当作整个当前版本的验收。

## 构建与检查

在项目根目录执行：

```bash
python3 -B tools/build.py check all
python3 -B tools/build.py build host
python3 -B tools/build.py build ui
python3 -B tools/build.py build mpv
```

三个目标独立分发。固定输入、工具链和签名归档配置见[构建说明](<../docs/p2d-build.md>)，本轮三目标结果见[验证记录](<../docs/p2d-validation.json>)。本轮构建没有执行手机安装或设备验收。

## 历史结构与材料

- [宿主路由](<docs/host-routing.md>)、[MPV 适配器](<docs/mpv-adapter.md>)：接口、编号与桥接的研究及实现说明。
- [解码基线](<docs/decoder-baseline.md>)、[能力清单](<docs/capability-inventory.md>)：早期固定版本的能力和复现记录。
- [历史材料导出](<docs/rebuild-materials.md>)：当时的交付与归档约定。
- `reports/` 及各功能目录的 `reports/`：必要的精简验证和用户反馈；原始本地证据与产物不进入 Git。

源码、测试和历史脚本保持原位置，避免路径整理破坏既有构建链。需要继续源码化时，逐块迁移实现与同一接口上的检查，再移除对应二进制依赖。
